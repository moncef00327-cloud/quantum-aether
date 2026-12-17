"""The post-quantum TLS checker page (top ChatGPT landing page) offers the comparison PDF and,
while the free trial is open, a free-trial button directly under the scanner (2026-12-17)."""
import tempfile
import unittest
from unittest import mock

import quantum_saas_app


class CheckerNextStepsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp.name})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _body(self, lang, query=""):
        r = self.client.get(f"/tools/post-quantum-tls-checker?lang={lang}{query}")
        self.assertEqual(r.status_code, 200, lang)
        return r.get_data(as_text=True)

    def test_compare_hint_and_trial_button_in_every_language(self):
        with mock.patch.object(quantum_saas_app, "free_trial_open", return_value=True):
            for lang, words in (("en", "one comparison PDF"), ("de", "Vergleichs-PDF"), ("ar", "جدول مقارنة PDF")):
                body = self._body(lang)
                self.assertIn('id="checker-next"', body)
                self.assertIn(words, body)
                self.assertIn("/monitoring", body)
                self.assertIn("#trial", body)
                self.assertLess(body.index('id="scanner"'), body.index('id="checker-next"'))

    def test_chatgpt_banner_mentions_trial_only_when_open(self):
        with mock.patch.object(quantum_saas_app, "free_trial_open", return_value=True):
            self.assertIn("14-day free trial", self._body("en", "&utm_source=chatgpt.com"))
        with mock.patch.object(quantum_saas_app, "free_trial_open", return_value=False):
            body = self._body("en", "&utm_source=chatgpt.com")
            self.assertNotIn("14-day free trial", body)
            self.assertNotIn("Try daily monitoring free", body)
            self.assertIn('id="checker-next"', body)


if __name__ == "__main__":
    unittest.main()
