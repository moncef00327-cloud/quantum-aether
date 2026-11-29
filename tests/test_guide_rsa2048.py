import tempfile
import unittest

import guide_faq
import guides
import quantum_saas_app

SLUG = "is-rsa-2048-broken"

NEEDLES = {
    "en": (
        "Still unconfirmed" if False else "still unconfirmed",
        "scottaaronson.blog/?p=10387",
        "Vinod_MIT/status/2127039884200468856",
        "coinbase.com/blog/ai-and-cryptography-what-we-know-and-how-we-protect-client-assets",
        "cirg.org/statements/1/",
        "coindesk.com/tech/2026/11/29/top-cryptographers-form-review-group-as-rumors-swirl-over-ai-breakthroughs-in-encryption",
        "franzbruckhoff/status/2125947141730251005",
        "franzbruckhoff/status/2126472666718613584",
        "elonmusk/status/2127095392907248028",
        "X25519MLKEM768",
        "490",
        "This page will be updated",
        "harvest-now-decrypt-later",
        "nis2-dora-post-quantum-cryptography",
    ),
    "de": (
        "unbestätigt",
        "scottaaronson.blog/?p=10387",
        "cirg.org/statements/1/",
        "X25519MLKEM768",
        "490",
        "Diese Seite wird aktualisiert",
        "nis2-dora-post-quantum-cryptography?lang=de",
    ),
    "ar": (
        "غير مؤكدة",
        "scottaaronson.blog/?p=10387",
        "cirg.org/statements/1/",
        "X25519MLKEM768",
        "490",
        "سنحدّث هذه الصفحة",
        "nis2-dora-post-quantum-cryptography?lang=ar",
    ),
}


class Rsa2048GuideTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp.name}).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_guide_registered_first_with_three_languages(self):
        self.assertEqual(next(iter(guides.GUIDES)), SLUG)
        self.assertEqual(guides.GUIDES[SLUG]["updated"], "2026-11-30")
        for lang in ("en", "ar", "de"):
            self.assertIn(lang, guides.GUIDES[SLUG])
            self.assertTrue(guides.GUIDES[SLUG][lang]["title"])
            self.assertTrue(guides.GUIDES[SLUG][lang]["description"])
            self.assertIn("X25519MLKEM768", guides.GUIDES[SLUG][lang]["body"])
        self.assertTrue(guide_faq.for_page(SLUG, "en")["short"])

    def test_three_languages_render_sources_and_cta(self):
        for lang, needles in NEEDLES.items():
            response = self.client.get(f"/guides/{SLUG}?lang={lang}")
            self.assertEqual(response.status_code, 200, lang)
            body = response.get_data(as_text=True)
            self.assertIn(f'<html lang="{lang}"', body)
            self.assertIn('property="og:title"', body)
            self.assertIn('property="og:description"', body)
            self.assertIn("2026-11-30", body)
            for needle in needles:
                self.assertIn(needle, body, f"{lang}: missing {needle}")

    def test_guides_index_and_sitemap_include_page(self):
        for lang in ("en", "ar"):
            body = self.client.get(f"/guides?lang={lang}").get_data(as_text=True)
            self.assertIn(f"/guides/{SLUG}?lang={lang}", body)
            self.assertIn("Is RSA-2048 broken" if lang == "en" else "هل كُسر RSA-2048", body)
        sitemap = self.client.get("/sitemap-pages.xml").get_data(as_text=True)
        for lang in ("en", "ar", "de"):
            self.assertIn(f"/guides/{SLUG}?lang={lang}", sitemap)
        llms = self.client.get("/llms.txt").get_data(as_text=True)
        self.assertIn(f"/guides/{SLUG}", llms)

    def test_existing_guides_still_listed(self):
        body = self.client.get("/guides?lang=en").get_data(as_text=True)
        self.assertIn("enable-x25519mlkem768-nginx", body)
        self.assertIn("nis2-dora-post-quantum-cryptography", body)


if __name__ == "__main__":
    unittest.main()
