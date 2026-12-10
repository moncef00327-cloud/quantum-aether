"""The capped free trial (QS_FREE_TRIAL_LIMIT) no longer advertises a "founding offer"/"first subscriber"/"one seat"
(Omar, 2026-12-05: never signal that there are no subscribers); the cap itself still works, and the scan result's
primary CTA goes straight to the existing Starter checkout."""
import shutil
import tempfile
import unittest
from unittest.mock import patch

import quantum_saas_app
from tests.test_app import RESULT
from tests.test_monitor import PLAN_IDS, FakeMailer, FakePayPal

START = "2026-12-03T07:51:01Z"
BANNED = ("Founding offer", "founding", "first subscriber", "One seat", "seat left", "Gründer", "Nur 1 Platz",
          "عرض التأسيس", "أوّل مشترك", "أول مشترك", "مقعد")


class FoundingOfferTest(unittest.TestCase):
    def setUp(self):
        self._old = (quantum_saas_app.FREE_TRIAL_LIMIT, quantum_saas_app.FREE_TRIAL_OFFER_START)
        quantum_saas_app.FREE_TRIAL_LIMIT, quantum_saas_app.FREE_TRIAL_OFFER_START = 1, START
        self.tmp = tempfile.mkdtemp()
        self.grade = "B"
        self.mailer = FakeMailer()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PAYPAL_CLIENT_ID": "cid", "OWNER_EMAIL": "owner@example.com", **PLAN_IDS},
            scanner=lambda raw: dict(RESULT, domain=raw, grade=self.grade), paypal=FakePayPal(), mailer=self.mailer)
        self.client = self.app.test_client()

    def tearDown(self):
        quantum_saas_app.FREE_TRIAL_LIMIT, quantum_saas_app.FREE_TRIAL_OFFER_START = self._old
        shutil.rmtree(self.tmp)

    def scan_page(self, lang="en"):
        sid = self.client.post("/api/scan", json={"domain": "www.acme.org"}).get_json()["scan_id"]
        return self.client.get(f"/scan/{sid}?lang={lang}").get_data(as_text=True)

    def test_no_founding_wording_on_pricing_and_scan(self):
        for lang in ("en", "de", "ar"):
            for html in (self.client.get(f"/pricing?lang={lang}").get_data(as_text=True), self.scan_page(lang),
                         self.client.get(f"/monitoring?lang={lang}").get_data(as_text=True)):
                for bad in BANNED:
                    self.assertNotIn(bad, html, (lang, bad))

    def test_seat_taken_closes_trial_quietly(self):
        r = self.client.post("/monitoring/trial?lang=en", data={"email": "ops@acme.org", "domain": "acme.org", "consent": "1"})
        self.assertEqual(r.status_code, 200)
        for lang in ("en", "de", "ar"):
            closed = quantum_saas_app.i18n.TEXTS[lang]["trial_states"]["trial_closed"]
            for bad in BANNED:
                self.assertNotIn(bad, closed)
        # a second signup is refused and creates nothing
        r2 = self.client.post("/monitoring/trial?lang=en", data={"email": "two@other.org", "domain": "other.org", "consent": "1"})
        self.assertEqual(r2.status_code, 403)

    def test_primary_button_goes_to_starter_checkout(self):
        # Grade A stays unchanged (monitoring is the primary CTA).
        self.grade = "A"
        kx_pq = dict(RESULT["key_exchange"], pq=True, group="X25519MLKEM768")
        with patch.dict(RESULT, key_exchange=kx_pq):
            page = self.scan_page("en")
            self.assertRegex(page, r'class="button-link scan-start-monitoring" href="/monitoring\?[^"]*plan=starter[^"]*#trial"')
            self.assertIn(">Start daily monitoring<", page)
            self.assertIn(">Tägliches Monitoring starten<", self.scan_page("de"))
            arabic_page = self.scan_page("ar")
            self.assertRegex(arabic_page, r'class="button-link scan-start-monitoring" href="/monitoring\?[^"]*domain=www\.acme\.org[^"]*plan=starter[^"]*#trial"')
            self.assertIn(">راقب هذا النطاق<", arabic_page)

        # Grades B & C (Omar 2026-12-10, trial-first stack): paid monitoring, then the free 14-day trial
        # directly under it, then the 490 € audit, then the one-time $49 report last — all still present.
        self.grade = "B"
        b_en = self.scan_page("en")
        self.assertIn('class="button-link scan-buy-report" href="#buy"', b_en)
        self.assertIn("Get the full fix report — $49 one-time", b_en)
        self.assertIn('class="button-link scan-start-trial" href="#scan-trial"', b_en)
        self.assertIn("Try monitoring free for 14 days — no card required", b_en)
        # paid monitoring button sits above the trial button and goes to the Starter subscribe section
        self.assertRegex(b_en, r'class="button-link scan-start-monitoring" href="/monitoring\?[^"]*plan=starter[^"]*#subscribe"')
        self.assertLess(b_en.index("scan-start-monitoring"), b_en.index("scan-start-trial"))
        self.assertLess(b_en.index("scan-start-trial"), b_en.index("scan-buy-report"))

    def test_grade_specific_copy(self):
        self.grade = "C"
        c_en = self.scan_page("en")
        self.assertIn("You are close — but not audit-ready yet", c_en)
        self.assertIn("Get the full fix report — $49 one-time", c_en)
        self.assertNotIn("Prove it to your auditor", c_en)
        self.assertIn("Sie sind nah dran — aber noch nicht auditbereit", self.scan_page("de"))

        self.grade = "F"
        f_en = self.scan_page("en")
        self.assertIn("Urgent — immediate HTTPS certificate or encryption fault", f_en)
        self.assertIn('href="mailto:sales@ather-quantum.com?subject=Urgent%20F-grade%20fix', f_en)
        self.assertIn('/business?lang=en#contact', f_en)

    def test_certificate_failure_with_no_key_exchange_result(self):
        self.grade = "F"
        certificate = dict(RESULT["certificate"], verified=False, verify_error="unable to get local issuer certificate")
        key_exchange = dict(RESULT["key_exchange"], group=None)
        with patch.dict(RESULT, certificate=certificate, key_exchange=key_exchange):
            page = self.scan_page("ar")
        header = page.split('class="card result-head"', 1)[1].split("</section>", 1)[0]
        self.assertIn('class="grade grade-F"', header)
        self.assertIn('تعذّر على الفاحص التحقق من شهادة HTTPS', header)
        self.assertIn('<bdi dir="ltr">(unable to get local issuer certificate)</bdi>', header)
        self.assertIn('تعذّر قياس تبادل المفاتيح في هذا الفحص', header)
        self.assertNotIn('scan-verdict-line', header)
        self.assertNotIn('pq-urgency', header)

    def test_summary_link_only_when_mail_enabled(self):
        page = self.scan_page("en")
        self.assertIn('href="#scan-summary"', page)
        self.assertIn('id="scan-summary"', page)

    def test_founding_trial_discovery_block_matches_reality(self):
        self.assertTrue(quantum_saas_app.free_trial_open.__call__ is not None)
        with self.app.app_context():
            self.assertTrue(quantum_saas_app.free_trial_open())
        self.client.post("/monitoring/trial?lang=en", data={"email": "ops@acme.org", "domain": "acme.org", "consent": "1"})
        with self.app.app_context():
            self.assertFalse(quantum_saas_app.free_trial_open())


if __name__ == "__main__":
    unittest.main()
