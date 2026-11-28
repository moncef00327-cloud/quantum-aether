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
        ):
            self.assertFalse(msp.is_valid_b2b_email(bad, "example.at"), bad)

    def test_render_austria_nisg2026_email(self):
        lead = {
            "country": "AT",
            "domain": "beispiel-it.at",
            "handshake_host": "beispiel-it.at",
            "email": "office@beispiel-it.at",
            "tls_version": "TLSv1.3",
            "group": "x25519",
            "pq": False,
            "pq_supported_not_preferred": False,
            "pq_supported_group": "",
        }
        mail = msp.render_msp_email(lead, "test-secret")
        self.assertIn("NISG 2026", mail["subject"])
        self.assertIn("31.12.", mail["subject"])
        self.assertIn("NISV 2026", mail["text"])
        self.assertIn("31. Dezember 2026", mail["text"])
        self.assertIn("290 €", mail["text"])
        self.assertIn("/u/", mail["text"])
        self.assertIn("List-Unsubscribe", mail["headers"])

    def test_render_germany_email_keeps_standard_copy(self):
        lead = {
            "country": "DE",
            "domain": "beispiel-it.de",
            "handshake_host": "beispiel-it.de",
            "email": "info@beispiel-it.de",
            "tls_version": "TLSv1.3",
            "group": "x25519",
            "pq": False,
            "pq_supported_not_preferred": False,
            "pq_supported_group": "",
        }
        mail = msp.render_msp_email(lead, "test-secret")
        self.assertIn("Post-Quanten-Check", mail["subject"])
        self.assertNotIn("NISG 2026", mail["subject"])
        self.assertIn("290 €", mail["text"])


if __name__ == "__main__":
    unittest.main()
