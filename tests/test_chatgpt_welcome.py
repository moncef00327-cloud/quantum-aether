"""People arriving from ChatGPT on /adoption, sector pages and /site pages see a short welcome that points to the
free comparison PDF (and the trial while it is open); nobody else sees it. llms.txt tells assistants where
multi-organisation comparisons live (2026-12-17)."""
import tempfile
import unittest
from unittest import mock

import quantum_saas_app


class ChatGPTWelcomeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp.name})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_adoption_banner_only_for_chatgpt_visitors(self):
        with mock.patch.object(quantum_saas_app, "free_trial_open", return_value=True):
            for lang, words in (("en", "one free comparison PDF"), ("de", "Vergleichs-PDF"), ("ar", "جدول مقارنة PDF")):
                body = self.client.get(f"/adoption?lang={lang}&utm_source=chatgpt.com").get_data(as_text=True)
                self.assertIn('id="chatgpt-welcome"', body, lang)
                self.assertIn(words, body, lang)
                self.assertIn("#trial", body, lang)
            via_ref = self.client.get("/adoption?lang=en", headers={"Referer": "https://chatgpt.com/"}).get_data(as_text=True)
            self.assertIn('id="chatgpt-welcome"', via_ref)
            plain = self.client.get("/adoption?lang=en").get_data(as_text=True)
            self.assertNotIn('id="chatgpt-welcome"', plain)

    def test_trial_link_hidden_when_trial_closed(self):
        with mock.patch.object(quantum_saas_app, "free_trial_open", return_value=False):
            body = self.client.get("/adoption?lang=en&utm_source=chatgpt.com").get_data(as_text=True)
            self.assertIn('id="chatgpt-welcome"', body)
            self.assertNotIn("monitor your domain daily, free for 14 days", body)

    def test_llms_txt_points_to_sector_pages_and_comparison_pdf(self):
        body = self.client.get("/llms.txt").get_data(as_text=True)
        self.assertIn("Comparing several organisations", body)
        self.assertIn("/adoption/sector/banks-europe", body)
        self.assertIn("free comparison PDF", body)


if __name__ == "__main__":
    unittest.main()
