"""Tests for Chrome March 15, 2027 P-256 CA distrust detection."""
import datetime as dt
import tempfile
import unittest

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

import quantum_saas_app
import sales_db
import quantum_vuln_scanner as qvs


def _make_cert(cn: str, key, issuer_cn: str, issuer_key, is_ca: bool):
    now = dt.datetime.now(dt.timezone.utc)
    builder = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)]))
        .issuer_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, issuer_cn)]))
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=60))
        .add_extension(x509.BasicConstraints(ca=is_ca, path_length=None), critical=True)
    )
    return builder.sign(issuer_key, hashes.SHA256())


class ChromeP256CATests(unittest.TestCase):
    def test_detects_p256_intermediate_ca_and_ignores_p256_leaf_with_p384_ca(self):
        p256_ca_key = ec.generate_private_key(ec.SECP256R1())
        p384_ca_key = ec.generate_private_key(ec.SECP384R1())
        leaf_p384_key = ec.generate_private_key(ec.SECP384R1())
        leaf_p256_key = ec.generate_private_key(ec.SECP256R1())

        # Case 1: P-384 leaf signed by P-256 Intermediate CA -> AFFECTED
        ca_p256 = _make_cert("Test P-256 Intermediate CA", p256_ca_key, "Root P-384", p384_ca_key, is_ca=True)
        root_p384 = _make_cert("Root P-384", p384_ca_key, "Root P-384", p384_ca_key, is_ca=True)
        leaf_1 = _make_cert("affected.example", leaf_p384_key, "Test P-256 Intermediate CA", p256_ca_key, is_ca=False)
        res1 = qvs._inspect_ca_keys([leaf_1, ca_p256, root_p384])
        self.assertTrue(res1["p256_ca_in_chain"])
        self.assertEqual(res1["p256_ca_subjects"], ["Test P-256 Intermediate CA"])

        # Case 2: P-256 leaf signed by pure P-384 CA chain -> NOT affected by CA key policy
        ca_p384 = _make_cert("Test P-384 Intermediate CA", p384_ca_key, "Root P-384", p384_ca_key, is_ca=True)
        leaf_2 = _make_cert("clean.example", leaf_p256_key, "Test P-384 Intermediate CA", p384_ca_key, is_ca=False)
        res2 = qvs._inspect_ca_keys([leaf_2, ca_p384, root_p384])
        self.assertFalse(res2["p256_ca_in_chain"])
        self.assertEqual(res2["p256_ca_subjects"], [])
        self.assertEqual(len(res2["ca_keys"]), 2)

    def test_assess_adds_warning_without_changing_grade_a(self):
        kx = {"version": "TLSv1.3", "group": "X25519MLKEM768", "pq": True, "hrr": False, "error": None}
        cert = {
            "verified": True,
            "days_left": 60,
            "key_algorithm": "ECDSA",
            "key_bits": 256,
            "signature_algorithm": "ecdsa-with-SHA256",
            "p256_ca_in_chain": True,
            "p256_ca_subjects": ["WE1"],
        }
        out = qvs.assess(kx, cert)
        self.assertEqual(out["grade"], "A")
        codes = [f["code"] for f in out["findings"]]
        self.assertIn("CA_P256_CHROME_2027", codes)

    def test_scan_page_and_api_surface_p256_ca_status(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        def fake_scan(domain):
            affected = domain == "affected.example"
            cert = {
                "verified": True, "verify_error": None, "chain_valid": True, "hostname_match": True,
                "key_algorithm": "ECDSA", "key_bits": 384, "curve": "secp384r1",
                "signature_algorithm": "ecdsa-with-SHA384", "subject": domain, "issuer": "Test CA",
                "not_after": "2027-06-01T00:00:00+00:00", "days_left": 180,
                "san_count": 1, "sans": [domain],
                "negotiated_version": "TLSv1.3", "negotiated_cipher": "TLS_AES_128_GCM_SHA256",
                "ca_keys": [{"role": "intermediate_ca", "subject": "WE1" if affected else "YE2",
                             "algorithm": "ECDSA", "curve": "secp256r1" if affected else "secp384r1",
                             "bits": 256 if affected else 384}],
                "p256_ca_in_chain": affected,
                "p256_ca_subjects": ["WE1"] if affected else [],
            }
            kx = {"version": "TLSv1.3", "group": "X25519MLKEM768", "pq": True, "pq_hello_ok": True,
                  "hrr": False, "error": None, "cipher": "TLS_AES_128_GCM_SHA256", "kx": "TLS1.3"}
            a = qvs.assess(kx, cert)
            return {"domain": domain, "ip": "93.184.215.14", "port": 443,
                    "scanned_at": "2026-12-04T18:00:00+00:00", "scanner_version": "2.0",
                    "key_exchange": kx, "certificate": cert, **a}

        app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": tmp.name}, scanner=fake_scan)
        client = app.test_client()

        r1 = client.post("/api/scan", json={"domain": "affected.example"})
        self.assertEqual(r1.status_code, 201)
        j1 = r1.get_json()
        self.assertTrue(j1["p256_ca_in_chain"])
        self.assertEqual(j1["p256_ca_subjects"], ["WE1"])
        html1_ar = client.get(f"/scan/{j1['scan_id']}?lang=ar").get_data(as_text=True)
        self.assertIn("chrome-p256-alert", html1_ar)
        # Free: generic warning, no CA name
        self.assertNotIn("WE1", html1_ar)
        self.assertIn("المراقبة والتقرير الكامل", html1_ar)
        html1_en = client.get(f"/scan/{j1['scan_id']}?lang=en").get_data(as_text=True)
        self.assertNotIn("WE1", html1_en)
        self.assertIn("The CA name and the step-by-step fix are in monitoring and the full report.", html1_en)
        # Paid view keeps the full detail
        with app.app_context():
            conn = quantum_saas_app.db()
            sales_db.create_order(conn, "ord-p256", j1["scan_id"], "49.00", "USD")
            sales_db.update_order(conn, "ord-p256", "COMPLETED")
        html1_paid = client.get(f"/scan/{j1['scan_id']}?lang=en").get_data(as_text=True)
        self.assertIn("WE1", html1_paid)

        r2 = client.post("/api/scan", json={"domain": "clean.example"})
        self.assertEqual(r2.status_code, 201)
        j2 = r2.get_json()
        self.assertFalse(j2["p256_ca_in_chain"])
        html2_en = client.get(f"/scan/{j2['scan_id']}?lang=en").get_data(as_text=True)
        self.assertIn("chrome-p256-ok", html2_en)
        self.assertNotIn("chrome-p256-alert", html2_en)


if __name__ == "__main__":
    unittest.main()
