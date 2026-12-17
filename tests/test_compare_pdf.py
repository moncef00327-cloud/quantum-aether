"""Free comparison PDF (2026-12-17): the domains checked in one session, or one country's banks in a bank report."""
import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing, contextmanager
from unittest import mock

import compare_pdf
import quantum_saas_app
from tests.test_app import FakeMailer, FakePayPal, fake_scanner


@contextmanager
def pdf_stub():
    if os.path.exists(compare_pdf.WEASYPRINT_BIN):
        yield
        return
    fake = mock.Mock(stdout=b"%PDF-1.4\n%stub\n%%EOF\n", returncode=0)
    with mock.patch.object(compare_pdf.subprocess, "run", return_value=fake):
        yield


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app({"DATA_DIR": self.data_dir, "TESTING": True, "TRUSTED_PROXIES": 0},
                                               scanner=fake_scanner, paypal=FakePayPal())
        self.mailer = FakeMailer()
        self.app.extensions["mailer"] = self.mailer
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.data_dir, ignore_errors=True)

    def view_scan(self, domain):
        scan = self.client.post("/api/scan", json={"domain": domain}).get_json()
        path = scan["scan_url"].split("?")[0]
        return scan, path, self.client.get(path + "?lang=en").get_data(as_text=True)

    def leads(self):
        db = os.path.join(self.data_dir, "quantum_saas.db")
        with closing(sqlite3.connect(db)) as conn:
            return conn.execute("SELECT email, kind, ref, domains, consent FROM compare_leads").fetchall()

    def test_one_domain_keeps_the_single_box(self):
        _, _, body = self.view_scan("example.org")
        self.assertIn('id="scan-summary"', body)
        self.assertNotIn('id="scan-compare"', body)
        self.assertIn('placeholder="name@company.com"', body)  # no you@<scanned domain>: anyone may ask
        self.assertNotIn("Your domain is exposed", body)

    def test_second_domain_offers_one_comparison_pdf_and_sends_it(self):
        self.view_scan("example.org")
        scan, path, body = self.view_scan("example.net")
        self.assertIn('id="scan-compare"', body)
        self.assertNotIn('id="scan-summary"', body)
        self.assertIn("Compare the 2 domains you checked", body)
        self.assertIn("example.org", body)
        url = "/compare/summary?lang=en"
        form = {"kind": "session", "scan_id": scan["scan_id"], "email": "analyst@corp.example"}
        self.assertEqual(self.client.post(url, data=dict(form, consent="1"),
                                          headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)
        self.assertIn("compare=consent", self.client.post(url, data=form).location)
        self.assertIn("compare=invalid", self.client.post(url, data=dict(form, email="x", consent="1")).location)
        self.assertEqual(self.mailer.sent, [])
        with pdf_stub():
            sent = self.client.post(url, data=dict(form, consent="1"))
        self.assertEqual(sent.status_code, 303)
        self.assertIn("compare=sent", sent.location)
        self.assertIn("#scan-compare", sent.location)
        full = self.mailer.sent_full[0]
        self.assertEqual(full["to"], "analyst@corp.example")
        self.assertIn("2 domains", full["subject"])
        self.assertIn("example.org", full["text"])
        self.assertIn("example.net", full["text"])
        self.assertIn("/u/", full["text"])
        self.assertIn("Quantum Aether Team", full["text"])
        self.assertTrue(full["attachments"][0]["content"].startswith(b"%PDF-"))
        self.assertEqual(self.leads(), [("analyst@corp.example", "session", scan["scan_id"],
                                         "example.org,example.net", 1)])
        self.assertIn("✓ Comparison PDF sent", self.client.get(sent.location).get_data(as_text=True))

    def test_session_needs_two_results(self):
        scan, _, _ = self.view_scan("example.org")
        resp = self.client.post("/compare/summary?lang=en", data={"kind": "session", "scan_id": scan["scan_id"],
                                                                  "email": "a@corp.example", "consent": "1"})
        self.assertIn("compare=few", resp.location)
        self.assertEqual(self.mailer.sent, [])

    def test_bank_report_sends_one_country(self):
        body = self.client.get("/banks/arab-banks-2026-11?lang=en").get_data(as_text=True)
        self.assertIn('id="bank-compare"', body)
        self.assertIn('<option value="QA"', body)
        with pdf_stub():
            sent = self.client.post("/compare/summary?lang=en", data={
                "kind": "bank", "report_id": "arab-banks-2026-11", "country": "qa",
                "email": "analyst@corp.example", "consent": "1"})
        self.assertIn("compare=sent", sent.location)
        self.assertIn("/banks/arab-banks-2026-11", sent.location)
        full = self.mailer.sent_full[0]
        self.assertIn("Qatar", full["subject"])
        for dom in ("qnb.com", "cbq.qa", "qib.com.qa"):
            self.assertIn(dom, full["text"])
        self.assertNotIn("adcb.com", full["text"])
        self.assertEqual(full["attachments"][0]["filename"], "QuantumAether_Banks_QA.pdf")
        self.assertEqual(self.leads()[0][1:3], ("bank", "arab-banks-2026-11:QA"))

    def test_pdf_html_lists_every_row(self):
        html = compare_pdf.render_compare_html(
            [{"domain": "a.example", "grade": "A", "pq": True, "group": "X25519MLKEM768"},
             {"domain": "b.example", "grade": "B", "pq": False, "label": "<B & Co>"}],
            title="T", lang="ar")
        self.assertIn('dir="rtl"', html)
        self.assertIn("1 من 2", html)
        self.assertIn("&lt;B &amp; Co&gt;", html)


if __name__ == "__main__":
    unittest.main()
