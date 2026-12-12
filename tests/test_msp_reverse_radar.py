import unittest

from tools import msp_reverse_radar as msp


class MspReverseRadarTests(unittest.TestCase):
    def test_valid_b2b_email_rejects_security_and_hr(self):
        self.assertTrue(msp.is_valid_b2b_email("office@example.at", "example.at"))
        self.assertTrue(msp.is_valid_b2b_email("vertrieb@example.at", "example.at"))
        for bad in (
            "security@example.at",
            "csirt@example.at",
            "abuse@example.at",
            "datenschutz@example.at",
            "bewerbung@example.at",
            "jobs@example.at",
            "support@example.at",
            "office@other.at",
            "henok.zerai@example.at",
            "mario@example.at",
        ):
            self.assertFalse(msp.is_valid_b2b_email(bad, "example.at"), bad)

    def _sample_lead(self, country, domain, email):
        return {
            "country": country,
            "domain": domain,
            "handshake_host": domain,
            "email": email,
            "tls_version": "TLSv1.3",
            "group": "x25519",
            "pq": False,
            "pq_supported_not_preferred": False,
            "pq_supported_group": "",
        }

    def test_render_uses_approved_short_german_pattern(self):
        for country, domain, email in (
            ("AT", "beispiel-it.at", "office@beispiel-it.at"),
            ("DE", "beispiel-it.de", "info@beispiel-it.de"),
            ("CH", "beispiel-it.ch", "info@beispiel-it.ch"),
        ):
            mail = msp.render_msp_email(self._sample_lead(country, domain, email), "test-secret")
            self.assertEqual(mail["subject"], f"Ihre Domain {domain} — X25519MLKEM768 fehlt noch")
            self.assertIn(f"wir haben heute {domain} geprüft.", mail["text"])
            self.assertIn("X25519MLKEM768", mail["text"])
            self.assertIn("NIS2 / NISG 2026", mail["text"])
            self.assertIn("Sollen wir Ihnen den Einseiter mit Befund und Fix schicken?", mail["text"])
            self.assertIn("/u/", mail["text"])
            self.assertIn("Quantum Aether Team", mail["text"])
            self.assertIn("List-Unsubscribe", mail["headers"])
            self.assertEqual(mail["headers"]["List-Unsubscribe-Post"], "List-Unsubscribe=One-Click")

        p256_lead = dict(
            self._sample_lead("DE", "kunde.de", "info@kunde.de"),
            p256_ca_in_chain=True,
            p256_ca_subjects="WE1",
        )
        p256_mail = msp.render_msp_email(p256_lead, "test-secret")
        self.assertEqual(p256_mail["subject"], "Ihre Domain kunde.de und der 15.03.2027")
        self.assertIn("P-256-CA (WE1)", p256_mail["text"])
        self.assertIn("Ab 15. März 2027 vertraut Chrome diesen Zertifikaten nicht mehr.", p256_mail["text"])
        self.assertIn("Quantum Aether Team", p256_mail["text"])

    def test_is_grade_a_always_excluded_unless_pq_downgrade_or_p256_ca(self):
        self.assertTrue(msp.is_grade_a("A"))
        self.assertTrue(msp.is_grade_a("A+"))
        self.assertTrue(msp.is_grade_a("B", pq=True))
        self.assertFalse(msp.is_grade_a("B", pq=False))
        self.assertFalse(msp.is_grade_a("C", pq=False))
        self.assertFalse(msp.is_grade_a("B", pq=False, pq_supported_not_preferred=True))
        self.assertFalse(msp.is_grade_a("A", pq=True, p256_ca_in_chain=True))

    def test_blocked_domains_are_already_contacted(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        from outreach_suppress import init as oinit
        oinit(conn)
        self.assertTrue(msp.already_contacted(conn, "office@nessus.at", "nessus.at"))
        self.assertTrue(msp.already_contacted(conn, "csirt@bde.es", "bde.es"))
        self.assertFalse(msp.already_contacted(conn, "office@beispiel-it.de", "beispiel-it.de"))


    def test_read_pool_reads_country_domain_and_skips_missing_file(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "pool.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("country,domain,name,source\nAT,Example-IT.at,Example IT GmbH,wko:it\nAT,,empty,x\n")
            self.assertEqual(msp.read_pool(path), [("AT", "example-it.at")])
            self.assertEqual(msp.read_pool(os.path.join(d, "missing.csv")), [])
            self.assertEqual(msp.read_pool(""), [])


if __name__ == "__main__":
    unittest.main()
