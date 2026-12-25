"""ما يجذب الزواحف: صفحات نطاقات من المتتبّع الأسبوعي، Last-Modified/304، llms-full.txt، security.txt."""
import shutil
import tempfile
import unittest
import xml.dom.minidom
from urllib.robotparser import RobotFileParser

import adoption
import bank_report
import quantum_saas_app
import sales_db


def seed(conn):
    # Ranks inside search_indexing.REFERENCE_MAX_RANK (50 since 2026-11-21): only those /site/ pages are indexed and listed.
    rows = [
        ("2026-W44", "alpha.test", 12, 1, "B", "X25519", "TLSv1.3", 0, 0, "CLOUDFLARENET", "2026-10-27T01:00:00Z"),
        ("2026-W45", "alpha.test", 12, 1, "A", "X25519MLKEM768", "TLSv1.3", 1, 0, "CLOUDFLARENET", "2026-11-02T01:00:00Z"),
        ("2026-W45", "beta.test", 13, 1, "B", "X25519", "TLSv1.3", 0, 0, "CLOUDFLARENET", "2026-11-02T01:00:00Z"),
        ("2026-W45", "gamma.test", 14, 1, "B", None, "TLSv1.3", 0, 1, "AMAZON-02", "2026-11-02T01:00:00Z"),
        ("2026-W45", "down.test", 15, 0, None, None, None, 0, 0, None, "2026-11-02T01:00:00Z"),
    ]
    with conn:
        conn.executemany("INSERT INTO adoption_results (week, domain, rank, ok, grade, grp, tls, pq, unsure, as_name, scanned_at) "
                         "VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)


class CrawlerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com", "HASH_SALT": "s"},
            scanner=lambda d: None, paypal=None)
        self.client = self.app.test_client()
        conn = sales_db.connect(f"{self.tmp}/quantum_saas.db")
        seed(conn)
        conn.close()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_weekly_domain_page_has_answer_history_and_links(self):
        res = self.client.get("/site/alpha.test?lang=en")
        self.assertEqual(res.status_code, 200)
        body = res.get_data(as_text=True)
        self.assertIn("Yes. As of 2026-11-02, alpha.test negotiates the hybrid post-quantum key exchange X25519MLKEM768", body)
        self.assertIn("weekly tracker", body)
        self.assertIn("2026-W44", body)            # السجل الأسبوعي
        self.assertIn("CLOUDFLARENET", body)       # الشبكة
        self.assertIn('href="/site/beta.test"', body)  # رابط داخلي لنطاق على الشبكة نفسها
        self.assertNotIn("/site/down.test", body)  # لم يُجب: لا رابط له
        self.assertIn('"FAQPage"', body)
        self.assertIn('"dateModified": "2026-11-02"', body)
        self.assertNotIn("noindex", body)

    def test_classical_and_undetermined_answers(self):
        self.assertIn("No. As of 2026-11-02, beta.test does not negotiate post-quantum key exchange",
                      self.client.get("/site/beta.test?lang=en").get_data(as_text=True))
        self.assertIn("could not determine whether gamma.test",
                      self.client.get("/site/gamma.test?lang=en").get_data(as_text=True))

    def test_unknown_domain_is_404_noindex(self):
        res = self.client.get("/site/wp-login.php")
        self.assertEqual(res.status_code, 404)
        self.assertIn("noindex", res.get_data(as_text=True))

    def test_last_modified_and_304(self):
        res = self.client.get("/site/alpha.test?lang=en")
        stamp = res.headers["Last-Modified"]
        self.assertEqual(stamp, "Mon, 02 Nov 2026 01:00:00 GMT")
        again = self.client.get("/site/alpha.test?lang=en", headers={"If-Modified-Since": stamp})
        self.assertEqual(again.status_code, 304)
        self.assertEqual(again.data, b"")
        older = self.client.get("/site/alpha.test?lang=en", headers={"If-Modified-Since": "Sun, 01 Nov 2026 00:00:00 GMT"})
        self.assertEqual(older.status_code, 200)

    def test_sitemap_includes_weekly_domains_with_scan_dates(self):
        index = self.client.get("/sitemap.xml").get_data(as_text=True)
        xml.dom.minidom.parseString(index)
        body = self.client.get("/sitemap-sites-1.xml").get_data(as_text=True)
        xml.dom.minidom.parseString(body)
        self.assertIn("<loc>https://ather-quantum.com/site/alpha.test?lang=en</loc><lastmod>2026-11-02</lastmod>", body)
        self.assertNotIn("down.test", body)
        self.assertEqual(body.count("/site/alpha.test?lang=en</loc>"), 1)

    def test_llms_full_has_guides_and_live_figures(self):
        body = self.client.get("/llms-full.txt").get_data(as_text=True)
        self.assertIn("Live adoption figures (week 2026-W45", body)
        self.assertIn("## 1. Check your OpenSSL version", body)
        self.assertIn("```", body)
        self.assertIn("https://ather-quantum.com/guides/harvest-now-decrypt-later", body)
        self.assertIn("## Every public page", body)
        self.assertIn("/analytics/feed.xml", body)
        self.assertIn("/analytics/news.json", body)
        self.assertNotIn("<p>", body)
        self.assertIn("llms-full.txt", self.client.get("/robots.txt").get_data(as_text=True))
        self.assertIn("llms-full.txt", self.client.get("/llms.txt").get_data(as_text=True))

    def test_llms_reference_gives_citation_and_freshness_guidance(self):
        body = self.client.get("/llms.txt").get_data(as_text=True)
        section = body.split("## What this reference answers", 1)[1].split("## Monitoring subscriptions", 1)[0]
        self.assertIn("not a certification", section)
        self.assertIn("measurement date", section)
        self.assertIn("/analytics/feed.xml", section)
        self.assertIn("/analytics/news.json", section)

    def test_openseo_audit_skips_high_volume_domain_pages_only(self):
        robots = RobotFileParser()
        robots.parse(self.client.get("/robots.txt").get_data(as_text=True).splitlines())
        self.assertFalse(robots.can_fetch("OpenSEO-Audit", "/site/example.com"))
        self.assertFalse(robots.can_fetch("OpenSEO-Audit", "/admin"))
        self.assertFalse(robots.can_fetch("OpenSEO-Audit", "/exposure/example.com"))
        report_id = bank_report.ids()[0]
        self.assertFalse(robots.can_fetch("OpenSEO-Audit", f"/banks/{report_id}/adcb.com"))
        self.assertTrue(robots.can_fetch("OpenSEO-Audit", "/guides"))
        self.assertTrue(robots.can_fetch("OpenSEO-Audit", "/exposure"))
        self.assertTrue(robots.can_fetch("OpenSEO-Audit", f"/banks/{report_id}"))
        self.assertTrue(robots.can_fetch("Googlebot", "/site/example.com"))
        self.assertTrue(robots.can_fetch("GPTBot", "/site/example.com"))
        self.assertTrue(robots.can_fetch("Googlebot", "/exposure/example.com"))
        self.assertTrue(robots.can_fetch("GPTBot", f"/banks/{report_id}/adcb.com"))

    def test_duplicate_domain_query_params_blocked_but_canonical_pages_allowed(self):
        robots = RobotFileParser()
        robots.parse(self.client.get("/robots.txt").get_data(as_text=True).splitlines())
        disallowed = (
            "/?domain=so.com",
            "/?lang=ar&domain=so.com",
            "/audit?domain=census.gov",
            "/audit?lang=de&domain=census.gov",
            "/monitoring?domain=so.com&plan=starter",
            "/monitoring?lang=de&domain=so.com",
            "/api/v1/madar/domain?query=example.com&lang=en",
        )
        allowed = (
            "/",
            "/?lang=ar",
            "/audit",
            "/audit?lang=en",
            "/monitoring",
            "/monitoring?lang=de",
            "/api/v1/scan",
            "/site/example.com",
            "/verify/example.com",
            "/site/example.com",
            "/llms.txt",
            "/llms-full.txt",
            "/agents",
            "/partners",
            "/guides",
        )
        for agent in ("GPTBot", "Meta-ExternalAgent", "Googlebot", "*"):
            for path in disallowed:
                self.assertFalse(robots.can_fetch(agent, path), f"{agent} should disallow {path}")
            for path in allowed:
                self.assertTrue(robots.can_fetch(agent, path), f"{agent} should allow {path}")

    def test_security_txt_and_touch_icon(self):
        for path in ("/.well-known/security.txt", "/security.txt"):
            body = self.client.get(path).get_data(as_text=True)
            self.assertIn("Contact: mailto:", body)
            self.assertNotIn("<a", body)
            self.assertIn("Expires: ", body)
        icon = self.client.get("/apple-touch-icon.png")
        self.assertEqual(icon.status_code, 200)
        self.assertEqual(icon.mimetype, "image/png")


if __name__ == "__main__":
    unittest.main()
