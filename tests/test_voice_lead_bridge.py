"""Phase 1 bridge: qa-voice posts a finished call here; we store it + email the owner.

The endpoint is internal (Caddy never routes it publicly); it is guarded by a shared
bridge secret. No payment or existing behaviour changes.
"""
import os
import tempfile
import unittest
from unittest.mock import Mock

import quantum_saas_app
import sales_db

BRIDGE_SECRET = "bridgesecret"


def _lead(source="web"):
    return {
        "name": "Sara", "company": "Acme", "email": "s@acme.com", "phone": None,
        "need": "pricing", "summary": "wants MSP pilot", "source": source,
        "call_time": "2026-11-30T20:00:00Z",
    }


class VoiceLeadBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mailer = Mock()
        self.mailer.enabled = True
        self.app = quantum_saas_app.create_app(
            {
                "TESTING": True,
                "DATA_DIR": self.tmp.name,
                "QA_BRIDGE_SECRET": BRIDGE_SECRET,
                "OWNER_EMAIL": "owner-private@example.test",  # decoy: voice leads must NOT use this (D1)
                "PAYPAL_CLIENT_ID": "",
                "PAYPAL_CLIENT_SECRET": "",
            },
            mailer=self.mailer,
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _conn(self):
        return sales_db.connect(os.path.join(self.tmp.name, "quantum_saas.db"))

    def test_voice_lead_requires_bridge_secret(self):
        self.assertEqual(self.client.post("/api/internal/voice-lead", json=_lead()).status_code, 401)
        self.assertEqual(
            self.client.post("/api/internal/voice-lead", json=_lead(), headers={"X-Bridge-Secret": "wrong"}).status_code,
            401,
        )
        self.assertEqual(self._conn().execute("SELECT COUNT(*) FROM voice_leads").fetchone()[0], 0)
        self.mailer.send.assert_not_called()

    def test_voice_lead_inserts_subscription_and_emails(self):
        r = self.client.post("/api/internal/voice-lead", json=dict(_lead(source="phone"), intent="subscription"), headers={"X-Bridge-Secret": BRIDGE_SECRET})
        self.assertEqual(r.status_code, 201)
        rows = self._conn().execute("SELECT name, channel FROM voice_leads").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Sara")
        self.assertEqual(rows[0]["channel"], "phone")
        self.mailer.send.assert_called_once()
        # D1: voice-lead notifications go to the public contact inbox, not QS_OWNER_EMAIL.
        self.assertEqual(self.mailer.send.call_args[0][0], "contact@mail.ather-quantum.com")

    def test_pricing_question_is_saved_without_notification(self):
        headers = {"X-Bridge-Secret": BRIDGE_SECRET}
        response = self.client.post("/api/internal/voice-lead", json=_lead(), headers=headers)
        self.assertEqual(response.status_code, 201)
        row = self._conn().execute("SELECT intent, follow_up FROM voice_leads").fetchone()
        self.assertEqual(tuple(row), ("pricing", None))
        self.mailer.send.assert_not_called()

    def test_duplicate_and_owner_calls_do_not_create_extra_rows_or_notifications(self):
        headers = {"X-Bridge-Secret": BRIDGE_SECRET}
        lead = dict(_lead(), intent="quote", follow_up=False, call_id="qa-web-test")
        first = self.client.post("/api/internal/voice-lead", json=lead, headers=headers)
        again = self.client.post("/api/internal/voice-lead", json=lead, headers=headers)
        owner = self.client.post("/api/internal/voice-lead", json=dict(lead, call_id="qa-owner-test"), headers=headers)
        self.assertEqual((first.status_code, again.status_code), (201, 200))
        self.assertEqual(first.get_json()["id"], again.get_json()["id"])
        self.assertTrue(owner.get_json()["excluded"])
        rows = self._conn().execute("SELECT email, intent FROM voice_leads").fetchall()
        self.assertEqual([tuple(row) for row in rows], [(None, "quote")])
        self.mailer.send.assert_called_once()

    def test_voice_leads_table_exists_after_init(self):
        tables = {r[0] for r in self._conn().execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("voice_leads", tables)

    def test_madar_rich_telemetry_fields_stored_and_returned(self):
        headers = {"X-Bridge-Secret": BRIDGE_SECRET}
        payload = {
            "call_id": "qa-web-telemetry-1",
            "source": "web",
            "call_time": "2026-12-03 19:10 UTC",
            "country": "Germany (DE)",
            "device": "mobile",
            "duration_sec": 135,
            "domains_checked": "example.com (Grade B · X25519)",
            "questions": ["Is example.com quantum safe?", "How much is monitoring?"],
            "page": "Post-Quantum TLS Checker",
            "lang": "en",
            "need": "Is example.com quantum safe?",
            "summary": "Caller checked example.com",
        }
        r = self.client.post("/api/internal/voice-lead", json=payload, headers=headers)
        self.assertEqual(r.status_code, 201)
        rows = sales_db.list_voice_leads(self._conn(), intent="", status="", follow_up="", limit=10, offset=0)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["country"], "Germany (DE)")
        self.assertEqual(row["device"], "mobile")
        self.assertEqual(row["duration_sec"], 135)
        self.assertIn("example.com", row["domains_checked"])
        self.assertIn("Is example.com quantum safe?", row["questions"])
        self.assertEqual(row["page"], "Post-Quantum TLS Checker")
        self.assertEqual(row["lang"], "en")


if __name__ == "__main__":
    unittest.main()
