"""Crawlers and AI agents see the free trial, every-address checks and the check history."""
import json
import re
import shutil
import tempfile
import unittest

import quantum_saas_app
from tests.test_app import fake_scanner


class CrawlerUpdateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.client = quantum_saas_app.create_app({
            "TESTING": True,
            "DATA_DIR": self.tmp,
            "PUBLIC_URL": "https://ather-quantum.com",
            "PAYPAL_PLAN_STARTER_EUR": "P-S-EUR",
            "PAYPAL_PLAN_BUSINESS_EUR": "P-B-EUR",
            "PAYPAL_PLAN_STARTER_EUR_INTRO": "P-S-INTRO",
            "PAYPAL_PLAN_BUSINESS_EUR_INTRO": "P-B-INTRO",
        }, scanner=fake_scanner).test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_monitoring_title_description_and_offers(self):
        for lang, word in (("en", "monitoring"), ("ar", "مراقبة"), ("de", "monitoring")):
            html = self.client.get(f"/monitoring?lang={lang}").get_data(as_text=True)
            title = re.search(r"<title>([^<]*)</title>", html).group(1)
            self.assertIn(word.lower(), title.lower())
            desc = re.search(r'<meta name="description" content="([^"]*)"', html).group(1)
            self.assertTrue(len(desc) >= 40)
            ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
            self.assertEqual(ld["@type"], "Service")
            self.assertEqual([o["price"] for o in ld["offers"]], ["29.00", "99.00"])

    def test_llms_feed_and_manifest(self):
        llms = self.client.get("/llms.txt").get_data(as_text=True)
        for phrase in ("80% off the first month", "IPv4/IPv6 address", "CSV export"):
            self.assertIn(phrase, llms)
        self.assertNotIn("ounding", llms)  # no "founding"/"first subscriber" wording (2026-12-05)
        self.assertIn("80% off the first month", self.client.get("/llms-full.txt").get_data(as_text=True))
        self.assertIn("80% off your first month", self.client.get("/feed.xml").get_data(as_text=True))
        m = self.client.get("/.well-known/agent-service.json").get_json()
        self.assertIn("all_address_observation", m["capabilities"])
        self.assertEqual(m["pricing"]["monitoring"]["first_month_discount"]["percent_off"], 80)


if __name__ == "__main__":
    unittest.main()
