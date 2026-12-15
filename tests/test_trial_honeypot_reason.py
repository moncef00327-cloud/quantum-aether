"""Trial honeypot: rejected like a bad domain, but logged as its own reason; form fields avoid autofill/spellcheck."""
import os
import tempfile
import unittest

import quantum_saas_app


class FakeMailer:
    enabled = True

    def __init__(self):
        self.sent = []

    def send(self, to, subject, body, **_kw):
        self.sent.append((to, subject, body))
        return True


class TrialHoneypotReasonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_limit = quantum_saas_app.FREE_TRIAL_LIMIT
        self.orig_intro = os.environ.get("QS_MONITOR_INTRO_OFFER")
        quantum_saas_app.FREE_TRIAL_LIMIT = 0
        os.environ["QS_MONITOR_INTRO_OFFER"] = "0"
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "TRUSTED_PROXIES": 0, "OWNER_EMAIL": ""})
        self.mailer = FakeMailer()
        self.app.extensions["mailer"] = self.mailer
        self.client = self.app.test_client()

    def tearDown(self):
        quantum_saas_app.FREE_TRIAL_LIMIT = self.orig_limit
        if self.orig_intro is None:
            os.environ.pop("QS_MONITOR_INTRO_OFFER", None)
        else:
            os.environ["QS_MONITOR_INTRO_OFFER"] = self.orig_intro
        self.tmp.cleanup()

    def test_honeypot_logged_as_honeypot(self):
        with self.assertLogs(quantum_saas_app.log, level="WARNING") as logs:
            r = self.client.post("/monitoring/trial?lang=en", data={
                "email": "a@example.com", "domain": "example.com", "consent": "1", "qa_hp_check": "x"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.mailer.sent, [])
        self.assertTrue(any("reason=honeypot" in m for m in logs.output), logs.output)

    def test_real_bad_domain_still_logged_as_bad_domain(self):
        with self.assertLogs(quantum_saas_app.log, level="WARNING") as logs:
            r = self.client.post("/monitoring/trial?lang=en", data={
                "email": "a@gmail.com", "domain": "not a domain", "consent": "1"})
        self.assertEqual(r.status_code, 400)
        self.assertTrue(any("reason=bad_domain" in m for m in logs.output), logs.output)

    def test_valid_trial_unaffected(self):
        r = self.client.post("/monitoring/trial?lang=en", data={
            "email": "it@example.com", "domain": "example.com", "consent": "1", "qa_hp_check": ""})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(self.mailer.sent), 1)

    def test_form_markup(self):
        html = self.client.get("/monitoring?lang=en").get_data(as_text=True)
        self.assertNotIn(">Website</label>", html)
        self.assertIn('name="qa_hp_check"', html)
        self.assertIn('data-lpignore="true"', html)
        self.assertIn('name="email" type="email" autocomplete="email" spellcheck="false"', html)


if __name__ == "__main__":
    unittest.main()
