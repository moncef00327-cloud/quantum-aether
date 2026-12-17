"""Gulf banks guide reflects the CBUAE / UAE Cyber Security Council post-quantum initiative of 11 December 2026
(official press release), in English and Arabic, body and FAQ (2026-12-17)."""
import unittest

import guide_faq
import guides

SLUG = "gulf-banks-post-quantum-cryptography-requirements"


class GulfGuideCBUAETests(unittest.TestCase):
    def test_body_cites_initiative_and_source(self):
        g = guides.GUIDES[SLUG]
        self.assertEqual(g["updated"], "2026-12-17")
        self.assertIn("11 December 2026", g["en"]["body"])
        self.assertIn("11 ديسمبر 2026", g["ar"]["body"])
        for lang in ("en", "ar"):
            self.assertIn("cbuae-and-uae-csc-strengthen-financial-sector-readiness", g[lang]["body"], lang)
        self.assertNotIn("we found no post-quantum requirement in public reporting", g["en"]["body"])
        self.assertNotIn("ولم نجد فيما نُشر عنها متطلباً خاصاً بما بعد الكم", g["ar"]["body"])

    def test_faq_no_longer_says_no_uae_initiative(self):
        f = guide_faq.FAQ[SLUG] if hasattr(guide_faq, "FAQ") else guide_faq.GUIDE_FAQ[SLUG]
        self.assertIn("11 December 2026", f["en"]["short"])
        self.assertIn("11 ديسمبر 2026", f["ar"]["short"])


if __name__ == "__main__":
    unittest.main()
