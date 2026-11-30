"""The privacy policy must honestly disclose that voice calls are not audio-recorded
but a written summary is kept (owner decision 2026-11-30)."""
import tempfile
import unittest

import quantum_saas_app


class PrivacyVoiceLineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "PAYPAL_CLIENT_ID": "", "PAYPAL_CLIENT_SECRET": ""}
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_privacy_de_has_written_summary_line(self):
        html = self.client.get("/datenschutz?lang=de").get_data(as_text=True)
        self.assertIn("schriftliche Zusammenfassung", html)

    def test_privacy_en_has_written_summary_line(self):
        html = self.client.get("/datenschutz?lang=en").get_data(as_text=True)
        self.assertIn("written summary", html)

    def test_privacy_ar_shows_binding_german_line(self):
        html = self.client.get("/datenschutz?lang=ar").get_data(as_text=True)
        self.assertIn("schriftliche Zusammenfassung", html)


if __name__ == "__main__":
    unittest.main()
