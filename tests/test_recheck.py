"""Tests for live re-verify (`recheck=1`) bypassing scan reuse cache."""
import tempfile
import unittest
from quantum_saas_app import create_app


class RecheckTest(unittest.TestCase):
    def test_recheck_bypasses_reuse_cache(self):
        calls = []

        def fake_scanner(domain):
            calls.append(domain)
            pq = len(calls) > 1
            grade = "A" if pq else "B"
            kx = "X25519MLKEM768" if pq else "X25519"
            return {
                "domain": domain, "ip": "93.184.216.34", "grade": grade,
                "scanned_at": "2026-12-06T00:00:00Z", "elapsed_ms": 42,
                "key_exchange": {"version": "TLSv1.3", "group": kx, "pq": pq, "hrr": False,
                                 "pq_supported_not_preferred": False, "pq_supported_group": None},
                "certificate": {"verified": True, "chain_valid": True, "hostname_match": True,
                                "days_left": 60, "issuer": "Let's Encrypt", "key_algorithm": "ECDSA",
                                "key_bits": 256, "p256_ca_in_chain": False},
                "findings": [], "address_results": [],
            }

        app = create_app({"TESTING": True, "DATA_DIR": tempfile.mkdtemp(), "SCAN_REUSE_SECONDS": 600},
                         scanner=fake_scanner, paypal=None)
        client = app.test_client()

        r1 = client.post("/scan", data={"domain": "example.com", "src": "home"}, follow_redirects=True)
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(len(calls), 1)
        self.assertIn("recheck", r1.get_data(as_text=True))

        # Normal scan within 600s reuses cached scan
        client.post("/scan", data={"domain": "example.com", "src": "home"}, follow_redirects=False)
        self.assertEqual(len(calls), 1)

        # recheck=1 forces a fresh live scan and sees Grade A
        r2 = client.post("/scan", data={"domain": "example.com", "src": "recheck", "recheck": "1"}, follow_redirects=True)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
