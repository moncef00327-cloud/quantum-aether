"""Grade F from a missing intermediate certificate (2026-12-17): grade unchanged, but the copy must not promise a browser
warning (desktop browsers often repair the chain) and must say apps / API clients fail and how to fix it."""
import shutil
import tempfile
import unittest

import quantum_saas_app
import quantum_vuln_scanner
import scan_summary_pdf
from tests.test_app import RESULT, FakeMailer, FakePayPal


def _cert(**kw):
    return dict(RESULT["certificate"], **kw)


INCOMPLETE = _cert(verified=False, verify_error="unable to get local issuer certificate", hostname_match=True, days_left=16)
BROKEN = _cert(verified=False, verify_error="certificate signature failure", hostname_match=True, days_left=90)
EXPIRED = _cert(verified=False, verify_error="certificate has expired", hostname_match=True, days_left=-3)


class ChainIssueTests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(scan_summary_pdf.chain_issue({"certificate": INCOMPLETE}), "incomplete")
        self.assertEqual(scan_summary_pdf.chain_issue({"certificate": BROKEN}), "broken")
        self.assertIsNone(scan_summary_pdf.chain_issue({"certificate": EXPIRED}))
        self.assertIsNone(scan_summary_pdf.chain_issue({"certificate": dict(INCOMPLETE, hostname_match=False)}))
        self.assertIsNone(scan_summary_pdf.chain_issue({"certificate": RESULT["certificate"]}))

    def test_fault_detail(self):
        self.assertIn("intermediate", scan_summary_pdf.compute_fault_detail({"certificate": INCOMPLETE}, "en"))
        self.assertIn("الوسيطة", scan_summary_pdf.compute_fault_detail({"certificate": INCOMPLETE}, "ar"))
        self.assertIn("signature", scan_summary_pdf.compute_fault_detail({"certificate": BROKEN}, "en"))
        self.assertIn("expired", scan_summary_pdf.compute_fault_detail({"certificate": EXPIRED}, "en"))

    def test_pdf_fix_step_names_the_full_chain(self):
        scan = {"id": "x", "result": dict(RESULT, grade="F", certificate=INCOMPLETE)}
        ctx = scan_summary_pdf.build_pdf_context(scan, lang="en")
        self.assertIn("full certificate chain", str(ctx))


class ChainPageTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.data_dir, ignore_errors=True)

    def page(self, cert, lang="en"):
        def scanner(raw):
            return dict(RESULT, domain=quantum_vuln_scanner.normalize_domain(raw), grade="F", certificate=cert,
                        findings=[{"code": "CERT_INVALID", "status": "critical", "params": {"error": cert["verify_error"]}}])
        app = quantum_saas_app.create_app({"DATA_DIR": self.data_dir, "TESTING": True, "TRUSTED_PROXIES": 0},
                                          scanner=scanner, paypal=FakePayPal())
        app.extensions["mailer"] = FakeMailer()
        client = app.test_client()
        scan = client.post("/api/scan", json={"domain": "bank.example"}).get_json()
        return client.get(f"/scan/{scan['scan_id']}?lang={lang}").get_data(as_text=True)

    def test_missing_intermediate_copy(self):
        body = self.page(INCOMPLETE)
        self.assertIn("Incomplete certificate chain (Grade F)", body)
        self.assertIn("Desktop browsers often fill the gap", body)
        self.assertNotIn("Visitors may already see a browser warning", body)
        self.assertNotIn("Urgent: Immediate HTTPS", body)
        self.assertIn("سلسلة الشهادة ناقصة", self.page(INCOMPLETE, "ar"))

    def test_expired_keeps_the_urgent_copy(self):
        body = self.page(EXPIRED)
        self.assertIn("Urgent: Immediate HTTPS", body)
        self.assertIn("Visitors may already see a browser warning", body)
        self.assertNotIn("Incomplete certificate chain", body)


if __name__ == "__main__":
    unittest.main()
