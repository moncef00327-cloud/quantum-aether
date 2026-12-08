"""Tests for spend-capped, expiring x402 review credit API keys."""
from contextlib import closing
import base64
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

from werkzeug.security import generate_password_hash

import quantum_saas_app as app_mod
import sales_db
import x402_pay
from tests.test_x402_micro import FAKE_SCAN, PAY_TO


class X402CreditKeyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db_path = os.path.join(self.tmp.name, "quantum_saas.db")
        self.app = app_mod.create_app({
            "TESTING": True,
            "DATA_DIR": self.tmp.name,
            "USDC_BASE_ADDR": PAY_TO,
            "PUBLIC_URL": "https://ather-quantum.com",
            "ADMIN_PASSWORD_HASH": generate_password_hash("s3cret"),
        })
        self.client = self.app.test_client()

    def _conn(self):
        return sales_db.connect(self.db_path)

    def test_valid_key_unlocks_paid_endpoints_tracks_spend_and_enforces_cap(self):
        with closing(self._conn()) as conn:
            issued = x402_pay.issue_credit_key(conn, label="logan-test", budget_usd="0.30", days=30)
        key = issued["key"]
        self.assertTrue(key.startswith("qa_cr_"))
        self.assertEqual(issued["budget_usd"], "0.30")

        # 1) Unauthenticated request still returns normal 402 x402 USDC challenge
        self.assertEqual(self.client.get("/api/v1/x402/scan?domain=cloudflare.com").status_code, 402)

        # 2) $0.02 scan via X-API-Key
        with mock.patch.dict(self.app.extensions, {"scanner": mock.Mock(return_value=FAKE_SCAN)}):
            r_scan = self.client.get(
                "/api/v1/x402/scan?domain=cloudflare.com",
                headers={"X-API-Key": key},
            )
        self.assertEqual(r_scan.status_code, 200)
        self.assertEqual(r_scan.headers["X-QA-Credit-Budget-USD"], "0.30")
        self.assertEqual(r_scan.headers["X-QA-Credit-Remaining-USD"], "0.28")
        self.assertEqual(r_scan.get_json()["sku"], "x402_scan_v1")

        # 3) $0.25 live CBOM via Authorization: Bearer qa_cr_...
        with mock.patch.dict(self.app.extensions, {"scanner": mock.Mock(return_value=FAKE_SCAN)}):
            r_cbom = self.client.get(
                "/api/v1/x402/cbom?domain=cloudflare.com",
                headers={"Authorization": f"Bearer {key}"},
            )
        self.assertEqual(r_cbom.status_code, 200)
        self.assertEqual(r_cbom.headers["X-QA-Credit-Remaining-USD"], "0.03")
        self.assertEqual(r_cbom.get_json()["cbom"]["bomFormat"], "CycloneDX")

        # 4) $0.10 batch-scan exceeds remaining $0.03 -> 402 credit_limit_exceeded without deducting
        with mock.patch.dict(self.app.extensions, {"scanner": mock.Mock(return_value=FAKE_SCAN)}):
            r_over = self.client.post(
                "/api/v1/x402/batch-scan",
                json={"domains": ["cloudflare.com"]},
                headers={"X-API-Key": key},
            )
        self.assertEqual(r_over.status_code, 402)
        over_body = r_over.get_json()
        self.assertEqual(over_body["error"], "credit_limit_exceeded")
        self.assertEqual(over_body["remaining_usd"], "0.03")

        # Confirm x402_payments untouched and usage log recorded exactly 2 calls
        with closing(self._conn()) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM x402_payments").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM x402_credit_usage WHERE key_id = ?", (issued["id"],)).fetchone()[0], 2)
            spent = conn.execute("SELECT spent_units FROM x402_credit_keys WHERE id = ?", (issued["id"],)).fetchone()[0]
            self.assertEqual(spent, 270000)

    def test_expired_revoked_and_unknown_keys_rejected(self):
        past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=31)
        with closing(self._conn()) as conn:
            expired = x402_pay.issue_credit_key(conn, label="old", budget_usd="10.00", days=30, now=past)
            active = x402_pay.issue_credit_key(conn, label="revoke-me", budget_usd="10.00", days=30)

        r_exp = self.client.get("/api/v1/x402/scan?domain=cloudflare.com", headers={"X-API-Key": expired["key"]})
        self.assertEqual(r_exp.status_code, 403)
        self.assertEqual(r_exp.get_json()["error"], "api_key_expired")

        r_bad = self.client.get("/api/v1/x402/scan?domain=cloudflare.com", headers={"X-API-Key": "qa_cr_nonexistent"})
        self.assertEqual(r_bad.status_code, 401)
        self.assertEqual(r_bad.get_json()["error"], "invalid_or_revoked_api_key")

        with closing(self._conn()) as conn:
            self.assertEqual(x402_pay.revoke_credit_key(conn, active["prefix"]), 1)
        r_rev = self.client.get("/api/v1/x402/scan?domain=cloudflare.com", headers={"X-API-Key": active["key"]})
        self.assertEqual(r_rev.status_code, 401)
        self.assertEqual(r_rev.get_json()["error"], "invalid_or_revoked_api_key")

    def test_admin_credit_keys_tracker_and_one_click_revoke(self):
        self.assertEqual(self.client.get("/admin/credit-keys").status_code, 401)
        self.assertEqual(self.client.get("/admin/credit-keys.json").status_code, 401)

        with closing(self._conn()) as conn:
            issued = x402_pay.issue_credit_key(conn, label="logan-independent-review-v2", budget_usd="25.00", days=30)

        with mock.patch.dict(self.app.extensions, {"scanner": mock.Mock(return_value=FAKE_SCAN)}):
            self.client.get("/api/v1/x402/scan?domain=cloudflare.com", headers={"X-API-Key": issued["key"]})

        auth = {"Authorization": f"Basic {base64.b64encode(b'admin:s3cret').decode()}"}
        page = self.client.get("/admin/credit-keys", headers=auth)
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertIn("logan-independent-review-v2", html)
        self.assertIn(issued["prefix"], html)
        self.assertNotIn(issued["key"], html)
        self.assertIn("cloudflare.com", html)

        js = self.client.get("/admin/credit-keys.json", headers=auth).get_json()
        self.assertEqual(js["keys"][0]["spent_usd"], "0.02")
        self.assertEqual(js["keys"][0]["remaining_usd"], "24.98")
        self.assertEqual(js["usage"][0]["target"], "cloudflare.com")
        self.assertNotIn("key_hash", js["keys"][0])

        rev = self.client.post(f"/admin/credit-keys/{issued['prefix']}/revoke", headers=auth)
        self.assertEqual(rev.status_code, 303)
        r_after = self.client.get("/api/v1/x402/scan?domain=cloudflare.com", headers={"X-API-Key": issued["key"]})
        self.assertEqual(r_after.status_code, 401)


if __name__ == "__main__":
    unittest.main()
