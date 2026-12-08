"""An unprotected result offers the free monitoring trial first, with an inline form (no extra page)."""
import shutil
import tempfile
import unittest

import quantum_saas_app
from tests.test_app import RESULT
from tests.test_monitor import PLAN_IDS, FakeMailer, FakePayPal


def result(grade, pq, group):
    r = dict(RESULT, grade=grade)
    r["key_exchange"] = dict(RESULT["key_exchange"], pq=pq, group=group)
    return r


class ScanTrialCardTest(unittest.TestCase):
    def setUp(self):
        self._old_limit = quantum_saas_app.FREE_TRIAL_LIMIT
        quantum_saas_app.FREE_TRIAL_LIMIT = 0
        self.tmp = tempfile.mkdtemp()
        self.outcome = result("B", False, "x25519")
        self.mailer = FakeMailer()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PAYPAL_CLIENT_ID": "cid", "OWNER_EMAIL": "owner@example.com", **PLAN_IDS},
            scanner=lambda raw: dict(self.outcome, domain=raw), paypal=FakePayPal(), mailer=self.mailer)
        self.client = self.app.test_client()

    def tearDown(self):
        quantum_saas_app.FREE_TRIAL_LIMIT = self._old_limit
        shutil.rmtree(self.tmp)

    def page(self, domain="www.acme.org", lang="en"):
        sid = self.client.post("/api/scan", json={"domain": domain}).get_json()["scan_id"]
        return self.client.get(f"/scan/{sid}?lang={lang}").get_data(as_text=True)

    def test_classical_result_shows_trial_form_before_everything_else(self):
        html = self.page()
        self.assertIn('id="scan-trial"', html)
        self.assertIn('action="/monitoring/trial', html)
        self.assertIn('id="scan-trial-domain"', html)
        self.assertIn('value="acme.org"', html)  # editable suggestion, not an ownership assumption
        self.assertIn('data-ev="trial_cta_clicked"', html)
        self.assertNotIn('data-ev="fix_unlock_trial"', html)  # duplicate founding-offer button removed (2026-12-05)
        self.assertNotIn('id="consent" name="consent"', html)  # does not clash with the checkout's #consent
        # result pages exist in en/ar (German visitors get English)
        self.assertIn("مجان", self.page(lang="ar").split('id="scan-trial"')[1][:600])

    def test_grade_a_offers_monitoring_without_fear_claims(self):
        self.outcome = result("A", True, "X25519MLKEM768")
        html = self.page()
        self.assertIn('id="scan-trial"', html)
        self.assertNotIn("silently drop", html.split('id="scan-trial"')[1][:1500])
        self.assertLess(html.index('scan-start-monitoring'), html.index('id="discovery"'))
        self.assertIn('plan=starter#subscribe', html)
        self.assertIn('Your site is ready today. Keep the proof', html)
        self.assertIn('Start daily monitoring', html)
        self.assertLess(html.index('id="alert"'), html.index('id="buy"'))  # the paid report comes last for A

    def test_inline_form_starts_a_trial(self):
        r = self.client.post("/monitoring/trial?lang=en", data={"email": "it@acme.org", "domain": "acme.org", "consent": "1"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("it@acme.org", [m[0] for m in self.mailer.sent])

    def test_free_pdf_summary_funnel_is_instrumented(self):
        """The free 1-page-PDF capture is the entry of the Day 1/3/6 nurture sequence, yet it was the
        only conversion surface with no analytics: we could not tell whether 0 leads meant nobody saw
        it, nobody clicked, or submits failed. Instrument impression -> CTA click -> submit, with names
        the /api/ev allowlist (analytics_db.record_event) actually accepts, or every event is dropped."""
        import analytics_db
        for name in ("summary_impression", "summary_cta", "summary_submit"):
            self.assertIn(name, analytics_db.EVENT_NAMES)
        html = self.page()  # grade B -> the #scan-summary block renders
        self.assertIn('id="scan-summary"', html)
        self.assertIn('data-ev-impression="summary_impression"', html)
        self.assertIn('data-ev="summary_cta"', html)
        self.assertIn('data-ev="summary_submit"', html)


if __name__ == "__main__":
    unittest.main()
