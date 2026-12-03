"""Trial funnel (2026-11-14): every server rejection is logged with its reason (domain only) and counted,
fixable errors re-show the filled form, personal addresses work with a domain, CTAs carry the trial form."""
import shutil
import tempfile
import unittest

import analytics_db
import quantum_saas_app
import sales_db
from tests.test_crawlers import seed


class FakeMailer:
    enabled = True

    def __init__(self, ok=True):
        self.ok, self.sent = ok, []

    def send(self, to, subject, text, html=None, attachments=None):
        self.sent.append((to, subject))
        return self.ok


class TrialFunnelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com", "HASH_SALT": "s"},
            scanner=lambda raw: None, paypal=None)
        self.mailer = FakeMailer()
        self.app.extensions["mailer"] = self.mailer
        self.client = self.app.test_client()
        conn = sales_db.connect(f"{self.tmp}/quantum_saas.db")
        seed(conn)
        conn.close()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def conn(self):
        return sales_db.connect(f"{self.tmp}/quantum_saas.db")

    def post(self, lang="en", **form):
        return self.client.post(f"/monitoring/trial?lang={lang}", data=form, headers={"User-Agent": "Mozilla/5.0 (X11)"})

    def accounts(self):
        return self.conn().execute("SELECT COUNT(*) FROM monitor_accounts").fetchone()[0]

    def test_legacy_trial_post_redirects_to_paid_plans_without_creating_account(self):
        for lang in ("ar", "en", "de"):
            with self.subTest(lang=lang):
                response = self.post(lang=lang, email="it@firma-test.example",
                                     domain="firma-test.example", consent="1")
                self.assertEqual(response.status_code, 303)
                self.assertTrue(response.location.endswith("#subscribe"))
                self.assertIn(f"lang={lang}", response.location)
                self.assertIn("domain=firma-test.example", response.location)
        self.assertEqual(self.accounts(), 0)
        self.assertEqual(self.mailer.sent, [])

    def test_paid_monitoring_uses_subscription_currency_in_each_language(self):
        for currency, price in (("EUR", "29 €"), ("USD", "29 $")):
            self.app.config["SUBSCRIPTION_CURRENCY"] = currency
            for lang in ("ar", "en", "de"):
                with self.subTest(currency=currency, lang=lang):
                    response = self.client.get(f"/monitoring?lang={lang}")
                    self.assertEqual(response.status_code, 200)
                    body = response.get_data(as_text=True)
                    self.assertIn(price, body)
                    self.assertNotIn("/monitoring/trial", body)
                    self.assertNotIn("Free trial", body)

    def test_new_event_names_are_accepted(self):
        for name in ("trial_submit", "trial_invalid", "trial_failed"):
            self.assertIn(name, analytics_db.EVENT_NAMES)


if __name__ == "__main__":
    unittest.main()


class ScanErrorTrackingTests(unittest.TestCase):
    """Scan rejections (2026-11-14): code + domain (no IP, no email) in the log, the 'error' event and the admin page."""
    setUp, tearDown, conn = TrialFunnelTests.setUp, TrialFunnelTests.tearDown, TrialFunnelTests.conn

    def failing_scanner(self, raw):
        import quantum_vuln_scanner
        raise quantum_vuln_scanner.ScanError("dns_failure", "could not resolve")

    def test_form_scan_error_is_logged_and_counted_with_code_and_domain(self):
        self.app.extensions["scanner"] = self.failing_scanner
        with self.assertLogs("quantum_saas", "WARNING") as logs:
            r = self.client.post("/scan?lang=en", data={"domain": " https://Missing-Host.example/path "},
                                 headers={"User-Agent": "Mozilla/5.0 (X11)"})
        self.assertGreaterEqual(r.status_code, 400)
        self.assertTrue(any("scan rejected: code=dns_failure domain=missing-host.example" in m for m in logs.output),
                        logs.output)
        rows = analytics_db.error_details(self.conn(), "2000-01-01")
        self.assertEqual([(row["detail"], row["n"]) for row in rows], [("dns_failure:missing-host.example", 1)])

    def test_api_invalid_domain_is_counted_with_its_code(self):
        with self.assertLogs("quantum_saas", "WARNING") as logs:
            r = self.client.post("/api/scan", json={"domain": "localhost"}, headers={"User-Agent": "Mozilla/5.0 (X11)"})
        self.assertEqual(r.status_code, 400)
        self.assertTrue(any("code=invalid_domain domain=localhost" in m for m in logs.output), logs.output)
        details = [row["detail"] for row in analytics_db.error_details(self.conn(), "2000-01-01")]
        self.assertEqual(details, ["invalid_domain:localhost"])

    def test_scan_page_is_a_tracked_path(self):
        self.assertEqual(analytics_db.normalize_path("/scan"), "/scan")
        for p in ("/prooflab", "/banks/arab-banks-2026-11", "/reports/2026-11", "/analytics", "/exposure",
                  "/gravity", "/tools/pq-tls-config", "/agents", "/press", "/transparency"):
            self.assertEqual(analytics_db.normalize_path(p), p)
        self.assertIsNone(analytics_db.normalize_path("/exposure/claim/secret-token"))

    def test_homepage_offers_a_scan_without_the_trial_form(self):
        for lang in ("ar", "en"):
            body = self.client.get(f"/?lang={lang}").get_data(as_text=True)
            self.assertIn(f'action="/scan?lang={lang}"', body)
            self.assertIn('id="domain" name="domain"', body)
            self.assertNotIn('action="/monitoring/trial', body)
            self.assertIn(f'href="/audit?lang={lang}"', body)

    def test_invisible_characters_from_copy_paste_do_not_reject_a_valid_domain(self):
        import quantum_vuln_scanner as qs
        for raw in ("\u200bexample.com", "example.com\u200e", "\"example.com\"", "<example.com>", "example.com,", "\u00a0example.com"):
            with self.subTest(raw=raw):
                self.assertEqual(qs.normalize_domain(raw), "example.com")
