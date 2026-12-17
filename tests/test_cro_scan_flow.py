import os
import tempfile
import unittest
from unittest import mock

import quantum_saas_app
import quantum_vuln_scanner


def _fake_scan_result(domain="example.org", grade="B"):
    is_a = grade == "A"
    is_f = grade == "F"
    return {
        "domain": domain,
        "ip": "93.184.216.34",
        "port": 443,
        "scanned_at": "2026-12-10T02:00:00+00:00",
        "scanner_version": "2.0",
        "grade": grade,
        "grade_version": "qa-grade-v2",
        "key_exchange": {
            "pq_hello_ok": not is_f,
            "version": "TLSv1.2" if is_f else "TLSv1.3",
            "cipher": "TLS_AES_128_GCM_SHA256",
            "group": "X25519MLKEM768" if is_a else ("—" if is_f else "X25519"),
            "pq": is_a,
            "hrr": False,
        },
        "certificate": {
            "verified": not is_f,
            "verify_error": "certificate has expired" if is_f else None,
            "key_algorithm": "ECDSA",
            "key_bits": 256,
            "days_left": -5 if is_f else 60,
            "negotiated_version": "TLSv1.2" if is_f else "TLSv1.3",
            "p256_ca_in_chain": False,
            "p256_ca_subjects": [],
        },
        "findings": [
            {"code": "KX_PQ_HYBRID" if is_a else "KX_CLASSICAL", "status": "ok" if is_a else "warn",
             "params": {"group": "X25519MLKEM768" if is_a else "X25519"}}
        ],
    }


class CroScanFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.grade_by_domain = {}
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "TRUSTED_PROXIES": 0},
            scanner=lambda raw: _fake_scan_result(
                quantum_vuln_scanner.normalize_domain(raw),
                self.grade_by_domain.get(quantum_vuln_scanner.normalize_domain(raw), "B"),
            ),
        )
        self.app.extensions["mailer"] = type("FakeMailer", (), {"enabled": True})()
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _create_scan(self, domain, grade):
        self.grade_by_domain[domain] = grade
        r = self.client.get(f"/api/v1/scan?domain={domain}")
        self.assertEqual(r.status_code, 200)
        return r.get_json()

    def test_summary_above_the_fold_for_b_and_f_only(self):
        # Each page in a fresh browser session: since 2026-12-17 a session with 2+ checked domains gets the
        # comparison PDF box (#scan-compare) in place of the single-domain box.
        b_data = self._create_scan("b-acme.org", "B")
        html_b = self.app.test_client().get(f"/scan/{b_data['scan_id']}?lang=ar").get_data(as_text=True)
        self.assertLess(html_b.index('id="scan-summary"'), html_b.index('scan-conv-banner'))
        self.assertIn("HNDL", html_b)

        f_data = self._create_scan("f-acme.org", "F")
        html_f = self.app.test_client().get(f"/scan/{f_data['scan_id']}?lang=en").get_data(as_text=True)
        self.assertLess(html_f.index('id="scan-summary"'), html_f.index('scan-conv-banner'))
        self.assertIn("Urgent: Immediate HTTPS", html_f)

        a_data = self._create_scan("a-acme.org", "A")
        html_a = self.app.test_client().get(f"/scan/{a_data['scan_id']}?lang=en").get_data(as_text=True)
        self.assertGreater(html_a.index('id="scan-summary"'), html_a.index('scan-conv-banner'))

    def test_multi_scan_prompt_after_three_distinct_domains(self):
        s1 = self._create_scan("one.acme.org", "B")
        s2 = self._create_scan("two.acme.org", "B")
        s3 = self._create_scan("three.acme.org", "B")

        h1 = self.client.get(f"/scan/{s1['scan_id']}?lang=ar").get_data(as_text=True)
        self.assertNotIn('id="multi-scan-prompt"', h1)

        h2 = self.client.get(f"/scan/{s2['scan_id']}?lang=ar").get_data(as_text=True)
        self.assertNotIn('id="multi-scan-prompt"', h2)

        h3 = self.client.get(f"/scan/{s3['scan_id']}?lang=ar").get_data(as_text=True)
        self.assertIn('id="multi-scan-prompt"', h3)
        self.assertIn("490 €", h3)
        self.assertIn("290 €", h3)

    def test_api_scan_next_step_prompt_no_free_trial(self):
        b_data = self._create_scan("api-b.acme.org", "B")
        self.assertIn("next_step_prompt", b_data)
        self.assertIn("/audit", b_data["next_step_prompt"])
        self.assertNotIn("free trial", b_data["next_step_prompt"].lower())


if __name__ == "__main__":
    unittest.main()
