"""Tests for MSP / Ops monitoring additions: customer tags, PSA email-to-ticket, and Ed25519 Standard Webhooks."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from contextlib import closing

import monitor_db
import monitor_job
import monitor_webhooks
import quantum_saas_app
import receipts
import sales_db
from tests.test_monitor import PLAN_IDS, FakeMailer, FakePayPal, FakeScanner, result_for
from tools import qa_verify


class MspOpsIntegrationsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.scanner = FakeScanner()
        self.paypal = FakePayPal()
        self.mailer = FakeMailer()
        self.webhooks_sent = []
        self.webhook_status = 200

        def fake_webhook_sender(url, body, headers):
            self.webhooks_sent.append((url, body, dict(headers)))
            return self.webhook_status

        self.app = quantum_saas_app.create_app(
            {
                "TESTING": True,
                "DATA_DIR": self.tmp,
                "PUBLIC_URL": "https://ather-quantum.com",
                "PAYPAL_CLIENT_ID": "cid",
                "OWNER_EMAIL": "owner@example.com",
                **PLAN_IDS,
            },
            scanner=self.scanner,
            paypal=self.paypal,
            mailer=self.mailer,
            webhook_sender=fake_webhook_sender,
        )
        self.client = self.app.test_client()
        self.client.post(
            "/monitoring/trial?lang=en",
            data={"email": "msp@alpen-it.at", "domain": "mail.acme.at", "consent": "1"},
        )
        welcome = next(m for m in self.mailer.sent if m[0] == "msp@alpen-it.at")
        self.token = welcome[2].split("/monitor/")[1].split("?")[0].split()[0]
        self.mailer.sent.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def conn(self):
        return closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db")))

    def account(self):
        with self.conn() as c:
            return dict(c.execute("SELECT * FROM monitor_accounts").fetchone())

    def test_ssrf_and_invalid_webhook_urls_are_rejected(self):
        bad_urls = [
            "http://hooks.example.at/qa",
            "https://localhost/hook",
            "https://127.0.0.1/hook",
            "https://169.254.169.254/latest/meta-data",
            "https://10.0.0.5/hook",
            "https://[::1]/hook",
            "https://intranet.local/hook",
            "https://service.internal/hook",
            "https://user:pass@hooks.example.at/qa",
        ]
        for url in bad_urls:
            _, err = monitor_webhooks.validate_webhook_url(url, resolve_dns=False)
            self.assertEqual(err, "invalid_webhook_url", f"expected rejection for {url}")
        ok_url, err = monitor_webhooks.validate_webhook_url("https://hooks.alpen-it.at/qa", resolve_dns=False)
        self.assertIsNone(err)
        self.assertEqual(ok_url, "https://hooks.alpen-it.at/qa")

    def test_customer_tag_psa_ticket_and_signed_webhook_end_to_end(self):
        # 1. Tag existing domain with customer name and add a second domain with customer tag
        with self.conn() as c:
            dom = monitor_db.list_domains(c, self.account()["id"])[0]
        r = self.client.post(
            f"/monitor/{self.token}/domains/{dom['id']}/customer?lang=en",
            data={"customer": "Acme GmbH"},
        )
        self.assertEqual(r.status_code, 303)
        self.assertIn("n=customer_saved", r.headers["Location"])

        r = self.client.post(
            f"/monitor/{self.token}/domains?lang=en",
            data={"domains": "portal.beta.at", "customer": "Beta AG"},
        )
        self.assertEqual(r.status_code, 303)
        with self.conn() as c:
            by_dom = {d["domain"]: d["customer"] for d in monitor_db.list_domains(c, self.account()["id"])}
        self.assertEqual(by_dom, {"mail.acme.at": "Acme GmbH", "portal.beta.at": "Beta AG"})

        # 2. Save PSA ticket email + HTTPS webhook URL
        r = self.client.post(
            f"/monitor/{self.token}/integrations?lang=en",
            data={"psa_email": "tickets@alpen-it.at", "webhook_url": "https://hooks.alpen-it.at/qa"},
        )
        self.assertEqual(r.status_code, 303)
        self.assertIn("n=integrations_saved", r.headers["Location"])
        acct = self.account()
        self.assertEqual(acct["psa_email"], "tickets@alpen-it.at")
        self.assertEqual(acct["webhook_url"], "https://hooks.alpen-it.at/qa")
        self.assertTrue(acct["webhook_endpoint_id"].startswith("ep_"))

        # 3. Send signed test webhook from dashboard
        r = self.client.post(f"/monitor/{self.token}/integrations/test-webhook?lang=en")
        self.assertEqual(r.status_code, 303)
        self.assertIn("n=webhook_test_ok", r.headers["Location"])
        self.assertEqual(len(self.webhooks_sent), 1)
        url, body, hdrs = self.webhooks_sent[0]
        self.assertEqual(url, "https://hooks.alpen-it.at/qa")
        self.assertTrue(hdrs["webhook-signature"].startswith("v2a,"))

        # Verify offline against JWKS via monitor_webhooks AND standalone qa_verify CLI
        jwks_doc = receipts.jwks_document(data_dir=self.tmp)
        self.assertTrue(monitor_webhooks.verify_webhook(acct["webhook_endpoint_id"], hdrs, body, jwks_doc=jwks_doc))

        jwks_file = Path(self.tmp) / "jwks.json"
        jwks_file.write_text(json.dumps(jwks_doc), encoding="utf-8")
        body_file = Path(self.tmp) / "body.json"
        body_file.write_text(body, encoding="utf-8")
        rc = qa_verify.main([
            "--verify-webhook",
            "--endpoint-id", acct["webhook_endpoint_id"],
            "--webhook-id", hdrs["webhook-id"],
            "--webhook-timestamp", hdrs["webhook-timestamp"],
            "--webhook-signature", hdrs["webhook-signature"],
            "--kid", hdrs["X-QA-Kid"],
            "--file", str(body_file),
            "--jwks-file", str(jwks_file),
        ])
        self.assertEqual(rc, 0)

        # Tampered body and stale timestamp must fail verification
        with self.assertRaises(monitor_webhooks.WebhookVerifyError):
            monitor_webhooks.verify_webhook(acct["webhook_endpoint_id"], hdrs, body + " ", jwks_doc=jwks_doc)
        with self.assertRaises(monitor_webhooks.WebhookVerifyError):
            monitor_webhooks.verify_webhook(
                acct["webhook_endpoint_id"], hdrs, body, jwks_doc=jwks_doc, now=int(hdrs["webhook-timestamp"]) + 600
            )

        # 4. Baseline scan (PQ=True, A), then regression on mail.acme.at (PQ_LOST + GRADE_CHANGED A->B)
        self.webhooks_sent.clear()
        self.mailer.sent.clear()
        monitor_job.run(self.app)
        self.assertEqual(self.mailer.sent, [])
        self.assertEqual(self.webhooks_sent, [])

        self.scanner.results["mail.acme.at"] = result_for("mail.acme.at", grade="B", pq=False, group="x25519")
        monitor_job.run(self.app)

        # Regular summary email sent to account owner
        owner_mails = [m for m in self.mailer.sent if m[0] == "msp@alpen-it.at"]
        self.assertEqual(len(owner_mails), 1)

        # Discrete PSA ticket emails sent to tickets@alpen-it.at with deterministic [QA][HIGH][Acme GmbH] subject
        psa_mails = [m for m in self.mailer.sent if m[0] == "tickets@alpen-it.at"]
        self.assertTrue(any("[QA][HIGH][Acme GmbH] mail.acme.at: X25519MLKEM768 lost" == m[1] for m in psa_mails))
        self.assertTrue(any("Customer: Acme GmbH" in m[2] and "NIS2" in m[2] for m in psa_mails))

        # Signed webhooks dispatched and logged
        self.assertGreaterEqual(len(self.webhooks_sent), 1)
        for _, wbody, whdrs in self.webhooks_sent:
            self.assertTrue(monitor_webhooks.verify_webhook(acct["webhook_endpoint_id"], whdrs, wbody, jwks_doc=jwks_doc))
            parsed = json.loads(wbody)
            self.assertEqual(parsed["type"], "scan.regressed")
            self.assertEqual(parsed["data"]["customer"], "Acme GmbH")
            self.assertEqual(parsed["data"]["domain"], "mail.acme.at")

        # Non-regression event (PQ_GAINED) does NOT open a PSA ticket
        self.mailer.sent.clear()
        self.webhooks_sent.clear()
        self.scanner.results["mail.acme.at"] = result_for("mail.acme.at", grade="A", pq=True, group="X25519MLKEM768")
        monitor_job.run(self.app)
        psa_after_fix = [m for m in self.mailer.sent if m[0] == "tickets@alpen-it.at"]
        self.assertEqual(psa_after_fix, [])
        self.assertGreaterEqual(len(self.webhooks_sent), 1)

    def test_webhook_auto_pauses_after_consecutive_failures(self):
        self.client.post(
            f"/monitor/{self.token}/integrations?lang=en",
            data={"psa_email": "", "webhook_url": "https://hooks.alpen-it.at/failing"},
        )
        self.webhook_status = 500
        acct = self.account()
        with self.conn() as c:
            for i in range(monitor_webhooks.WEBHOOK_FAIL_DISABLE_THRESHOLD):
                just_disabled = monitor_db.mark_webhook_result(
                    c, acct["id"], ok=False, disable_threshold=monitor_webhooks.WEBHOOK_FAIL_DISABLE_THRESHOLD
                )
                if i + 1 < monitor_webhooks.WEBHOOK_FAIL_DISABLE_THRESHOLD:
                    self.assertFalse(just_disabled)
                else:
                    self.assertTrue(just_disabled)
        self.assertIsNotNone(self.account()["webhook_disabled_at"])
        # Re-saving re-enables and clears failures
        self.client.post(
            f"/monitor/{self.token}/integrations?lang=en",
            data={"psa_email": "", "webhook_url": "https://hooks.alpen-it.at/failing"},
        )
        refreshed = self.account()
        self.assertIsNone(refreshed["webhook_disabled_at"])
        self.assertEqual(refreshed["webhook_failures"], 0)


if __name__ == "__main__":
    unittest.main()
