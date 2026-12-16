"""A HEAD request must never run the paid work or settle a payment (2026-12-16 conformance finding)."""
import base64
import json
import os
import tempfile
import unittest
from unittest import mock

import quantum_saas_app as app_mod
from tests.test_x402_micro import FAKE_SCAN, PAY_TO, _make_payment_sig


class X402HeadNoPayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = app_mod.create_app({
            "TESTING": True, "DATA_DIR": self.tmp.name, "DB_PATH": os.path.join(self.tmp.name, "test.db"),
            "USDC_BASE_ADDR": PAY_TO, "PUBLIC_URL": "https://ather-quantum.com"})
        self.calls = []

        def fake_facilitator(path, body):
            self.calls.append(path)
            if path == "/verify":
                return {"isValid": True}
            return {"success": True, "network": "eip155:8453", "transaction": "0x" + "1" * 64}

        self.app.extensions["x402_facilitator"] = fake_facilitator
        self.client = self.app.test_client()
        self.url = "/api/v1/x402/cbom?domain=cloudflare.com"

    def _sig(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 402)
        return _make_payment_sig(json.loads(base64.b64decode(r.headers["PAYMENT-REQUIRED"]).decode()))

    def test_unpaid_head_gets_same_offer(self):
        r = self.client.head(self.url)
        self.assertEqual(r.status_code, 402)
        self.assertIn("PAYMENT-REQUIRED", r.headers)

    def test_paid_head_is_refused_without_scan_or_settlement(self):
        sig = self._sig()
        scanner = mock.Mock(return_value=FAKE_SCAN)
        with mock.patch.dict(self.app.extensions, {"scanner": scanner}):
            r = self.client.head(self.url, headers={"PAYMENT-SIGNATURE": sig})
        self.assertEqual(r.status_code, 402)
        self.assertNotIn("PAYMENT-RESPONSE", r.headers)
        ch = json.loads(base64.b64decode(r.headers["PAYMENT-REQUIRED"]).decode())
        self.assertEqual(ch.get("error"), "payment_not_accepted_on_head")
        self.assertEqual(self.calls, [])
        scanner.assert_not_called()

    def test_paid_get_still_settles(self):
        sig = self._sig()
        with mock.patch.dict(self.app.extensions, {"scanner": mock.Mock(return_value=FAKE_SCAN)}):
            r = self.client.get(self.url, headers={"PAYMENT-SIGNATURE": sig})
        self.assertEqual(r.status_code, 200)
        self.assertIn("PAYMENT-RESPONSE", r.headers)
        self.assertEqual(self.calls, ["/verify", "/settle"])


if __name__ == "__main__":
    unittest.main()
