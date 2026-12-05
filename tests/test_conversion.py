"""دفعة التحويل: أحداث الصفحة، الأمثلة بنتائجها، الشارة من المتتبّع، صور المعاينة، صفحة المواعيد."""
import json
import shutil
import tempfile
import unittest
import xml.dom.minidom

import analytics_db
import og_image
import quantum_saas_app
import sales_db
from tests.test_app import RESULT
from tests.test_crawlers import seed


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com", "HASH_SALT": "s"},
            scanner=self.scanner, paypal=None)
        self.client = self.app.test_client()
        conn = sales_db.connect(f"{self.tmp}/quantum_saas.db")
        seed(conn)
        conn.close()

    @staticmethod
    def scanner(raw):
        import quantum_vuln_scanner
        quantum_vuln_scanner.normalize_domain(raw)  # يرفع ScanError لنطاق غير صالح
        raise quantum_vuln_scanner.ScanError("unreachable", "unreachable")

    def tearDown(self):
        # Close every connection first: in WAL mode the last close deletes -wal/-shm, and a connection left to the
        # garbage collector could do that in the middle of rmtree (FileNotFoundError, only in the full suite).
        for conn in getattr(self, "_conns", []):
            conn.close()
        shutil.rmtree(self.tmp)

    def conn(self):
        conn = sales_db.connect(f"{self.tmp}/quantum_saas.db")
        self.__dict__.setdefault("_conns", []).append(conn)
        return conn

    def ev(self, name, ua="Mozilla/5.0 (iPhone)", **headers):
        return self.client.post("/api/ev", data=json.dumps({"name": name, "page": "/", "lang": "ar"}),
                                headers={"User-Agent": ua, **headers})

    def test_events_recorded_once_and_filtered(self):
        for _ in range(3):
            self.assertEqual(self.ev("focus").status_code, 204)
        self.ev("submit")
        self.ev("evil<script>")                                   # اسم غير مسموح
        self.ev("focus", ua="Googlebot/2.1")                       # روبوت
        self.ev("type", **{"Sec-Fetch-Site": "cross-site"})        # من موقع آخر
        funnel = analytics_db.event_funnel(self.conn(), "2000-01-01")
        self.assertEqual(funnel["focus"], 0)                           # local test traffic is tagged and excluded
        self.assertEqual(funnel["submit"], 0)
        self.assertEqual(funnel["type"], 0)
        rows = self.conn().execute("SELECT COUNT(*) FROM events").fetchone()[0]
        self.assertEqual(rows, 3)                                  # focus + submit + focus(bot)
        self.assertEqual(self.conn().execute("SELECT COUNT(*) FROM events WHERE is_test = 1").fetchone()[0], 3)

    def test_conversion_events_keep_exact_names_and_variant_aggregate(self):
        conn = self.conn()
        for name in ("offer_impression", "trial_cta_clicked", "signup_completed", "monitoring_activated",
                     "checkout_started", "subscription_completed", "scan_started", "scan_completed"):
            analytics_db.record_event(conn, "2026-11-15", name, "/scan/*", "en", name, False,
                                      variant="treatment", is_test=False)
        funnel = analytics_db.conversion_funnel_by_variant(conn, "2026-11-01")
        self.assertEqual(funnel["treatment"]["subscription_completed"], 1)
        self.assertEqual(funnel["treatment"]["monitoring_activated"], 1)
        self.assertEqual(funnel["control"]["subscription_completed"], 0)
        row = conn.execute("SELECT name, variant FROM events WHERE name = 'subscription_completed'").fetchone()
        self.assertEqual(tuple(row), ("subscription_completed", "treatment"))

    def test_tagged_pageview_records_campaign_language_and_test_flag(self):
        response = self.client.post("/api/pv", json={
            "path": "/monitoring", "lang": "ar",
            "search": "?utm_source=x&utm_campaign=x_daily&utm_content=2026-12-03-slot2",
        }, headers={"User-Agent": "Mozilla/5.0"})
        self.assertEqual(response.status_code, 204)
        conn = self.conn()
        event = conn.execute("SELECT page, lang, detail, is_test FROM events").fetchone()
        self.assertEqual(tuple(event), ("/monitoring", "ar", "xpost:2026-12-03-slot2", 1))
        pageview = conn.execute("SELECT referrer, is_test FROM pageviews").fetchone()
        self.assertEqual(tuple(pageview), ("utm:x", 1))

    def test_x_post_funnel_attributes_only_later_actions_in_the_same_visitor_day(self):
        day = "2026-12-03"
        conn = self.conn()

        def event(name, page, detail="", visitor="human", date=day, test=False):
            analytics_db.record_event(conn, date, name, page, "ar", visitor, False,
                                      is_test=test, detail=detail)

        event("scan_completed", "/scan/*", visitor="before")
        event("page_view", "/", "xpost:2026-12-03-slot0", visitor="before")
        event("page_view", "/", "xpost:2026-12-03-slot0")
        event("page_view", "/monitoring")
        event("page_view", "/adoption", "xpost:2026-12-03-slot1")
        event("scan_completed", "/scan/*")
        event("subscription_start", "/monitoring")
        event("subscription_active", "/monitoring", test=True)
        event("subscription_active", "/monitoring", date="2026-12-04")
        self.assertEqual(analytics_db.monitoring_funnel(conn, day)["subscription_start"], 1)
        self.assertEqual(analytics_db.x_post_funnel(conn, day), [
            {"post": "2026-12-03-slot1", "landings": 1, "scans": 1,
             "monitoring": 0, "started": 1, "activated": 0},
            {"post": "2026-12-03-slot0", "landings": 2, "scans": 0,
             "monitoring": 1, "started": 0, "activated": 0},
        ])

    def test_variant_assignment_is_stable_for_a_day_and_balanced(self):
        variants = []
        for octet in range(1, 101):
            with self.app.test_request_context("/", environ_overrides={"REMOTE_ADDR": f"198.51.100.{octet}"},
                                               headers={"User-Agent": "Conversion test"}):
                first = quantum_saas_app.conversion_variant()
                self.assertEqual(first, quantum_saas_app.conversion_variant())
                variants.append(first)
        treatment = variants.count("treatment")
        self.assertGreaterEqual(treatment, 35)
        self.assertLessEqual(treatment, 65)

    def test_analytics_retention_prunes_events_and_pageviews(self):
        conn = self.conn()
        analytics_db.record(conn, "2026-01-01", "/", "(direct)", "oldvisitor", False)
        analytics_db.record_event(conn, "2026-01-01", "page_view", "/", "en", "oldvisitor", False,
                                  variant="control", is_test=False)
        analytics_db.record_event(conn, "2026-11-15", "page_view", "/", "en", "newvisitor", False,
                                  variant="treatment", is_test=False)
        analytics_db.prune(conn, "2026-05-19")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pageviews WHERE day < '2026-05-19'").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM events WHERE day < '2026-05-19'").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM events WHERE day = '2026-11-15'").fetchone()[0], 1)

    def test_domain_profile_offers_paid_monitoring_and_excluded_pages_stay_out(self):
        from unittest.mock import patch
        with patch("quantum_saas_app.conversion_variant", return_value="treatment"):
            response = self.client.get("/site/alpha.test?lang=en")
            body = response.get_data(as_text=True)
            self.assertIn("private", response.headers.get("Cache-Control", ""))
            self.assertIn("no-store", response.headers.get("Cache-Control", ""))
            self.assertIn("Subscribe to monitoring from", body)
            self.assertIn("domain=alpha.test", body)
            self.assertIn('action="/monitoring/trial', body)  # founding-offer form is back (2026-12-05)
            self.assertIn("Scan your own domain", body)
            excluded = self.client.get("/site/pornhub.com?lang=en")
            self.assertEqual(excluded.status_code, 410)
            self.assertNotIn("conversion-offer", excluded.get_data(as_text=True))

    def test_scanned_result_offers_paid_monitoring(self):
        import copy
        result = copy.deepcopy(RESULT)
        sales_db.create_scan(self.conn(), "conversion-scan", "conversion-report", result,
                             "local-test", is_test=True, source="home")
        from unittest.mock import patch
        with patch("quantum_saas_app.conversion_variant", return_value="treatment"):
            body = self.client.get("/scan/conversion-scan?lang=en").get_data(as_text=True)
        self.assertIn("Subscribe to monitoring from", body)
        self.assertIn("#subscribe", body)
        self.assertIn('action="/monitoring/trial', body)  # founding-offer form is back (2026-12-05)

    def test_admin_visitor_events_ignored(self):
        with self.app.test_request_context():
            cookie = quantum_saas_app.admin_cookie_value()
        self.client.set_cookie(quantum_saas_app.ADMIN_COOKIE, cookie)
        self.ev("focus")
        self.assertEqual(self.conn().execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)

    def test_homepage_examples_hooks_and_no_site_line(self):
        body = self.client.get("/?lang=en").get_data(as_text=True)
        self.assertIn('class="example-link example-chip', body)
        self.assertIn("No website of your own?", body)
        self.assertIn('data-ev="monitoring_cta"', body)
        self.assertIn("/deadlines?lang=en", body)
        ar = self.client.get("/?lang=ar").get_data(as_text=True)
        self.assertIn("لا تملك موقعاً؟", ar)

    def test_scan_error_page_keeps_examples(self):
        res = self.client.post("/scan", data={"domain": "not a domain!"})
        self.assertEqual(res.status_code, 400)
        body = res.get_data(as_text=True)
        self.assertIn('data-ev-load="error"', body)
        self.assertIn("example-chip", body)

    def test_badge_uses_weekly_tracker(self):
        import datetime as dt
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn = self.conn()
        with conn:
            conn.execute(
                "UPDATE adoption_results SET scanned_at = ? "
                "WHERE domain IN ('alpha.test', 'gamma.test') AND week = '2026-W45'",
                (now,),
            )
        svg = self.client.get("/badge/alpha.test.svg").get_data(as_text=True)
        self.assertNotIn("not scanned", svg)
        self.assertIn("A ·", svg)
        self.assertIn("undetermined", self.client.get("/badge/gamma.test.svg").get_data(as_text=True))  # observed but inconclusive, not absent

    def test_badge_stale_and_grade_version_own_their_dates(self):
        """Dedicated expiry & grade-version guard: owns every timestamp (relative to now) so it never rots."""
        import copy
        import datetime as dt
        now = dt.datetime.now(dt.timezone.utc)
        fresh_iso = (now - dt.timedelta(days=2)).isoformat(timespec="seconds")
        stale_iso = (now - dt.timedelta(days=40)).isoformat(timespec="seconds")
        conn = self.conn()

        # 1) Expired (>30d) observation reads as 'stale' (never 'not scanned') and hides grade/version.
        with conn:
            conn.execute("UPDATE adoption_results SET scanned_at = ? WHERE domain = 'beta.test'", (stale_iso,))
        stale_svg = self.client.get("/badge/beta.test.svg").get_data(as_text=True)
        self.assertIn("stale", stale_svg)
        self.assertNotIn("not scanned", stale_svg)
        stale_api = self.client.get("/api/v1/badge/beta.test").get_json()
        self.assertEqual(stale_api["state"], "stale")
        self.assertIsNone(stale_api["grade"])
        self.assertIsNone(stale_api["grade_version"])

        # 2) Fresh scan recorded under qa-grade-2 carries grade_version='qa-grade-2'.
        v2_res = copy.deepcopy(RESULT)
        v2_res.update({"domain": "fresh-v2.test", "scanned_at": fresh_iso, "grade": "B", "grade_version": "qa-grade-2"})
        sales_db.create_scan(conn, "scn_fresh_v2", "tok_fresh_v2", v2_res, "hash_v2")
        v2_api = self.client.get("/api/v1/badge/fresh-v2.test").get_json()
        self.assertEqual(v2_api["state"], "fresh")
        self.assertEqual(v2_api["grade"], "B")
        self.assertEqual(v2_api["grade_version"], "qa-grade-2")

        # 3) Fresh legacy scan stored without grade_version reports 'qa-grade-1' (never silently relabeled).
        v1_res = copy.deepcopy(RESULT)
        v1_res.pop("grade_version", None)
        v1_res.update({"domain": "fresh-v1.test", "scanned_at": fresh_iso, "grade": "A+"})
        sales_db.create_scan(conn, "scn_fresh_v1", "tok_fresh_v1", v1_res, "hash_v1")
        v1_api = self.client.get("/api/v1/badge/fresh-v1.test").get_json()
        self.assertEqual(v1_api["state"], "fresh")
        self.assertEqual(v1_api["grade"], "A+")
        self.assertEqual(v1_api["grade_version"], "qa-grade-1")

    def test_og_tags_point_to_images(self):
        body = self.client.get("/site/alpha.test?lang=en").get_data(as_text=True)
        self.assertIn('property="og:image" content="https://ather-quantum.com/og/site/alpha.test.png"', body)
        self.assertIn('content="summary_large_image"', body)
        home = self.client.get("/?lang=en").get_data(as_text=True)
        self.assertIn('content="https://ather-quantum.com/og/default.png"', home)

    @unittest.skipUnless(og_image.available(), "Pillow not installed")
    def test_og_images_render_and_cache(self):
        res = self.client.get("/og/site/alpha.test.png")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "image/png")
        self.assertTrue(res.data.startswith(b"\x89PNG"))
        self.assertEqual(self.client.get("/og/default.png").status_code, 200)
        self.assertEqual(self.client.get("/og/site/unknown-xyz.test.png").status_code, 404)

    def test_deadlines_page_all_languages(self):
        for lang, needle in (("en", "No law today forces"), ("ar", "لا يوجد اليوم قانون"), ("de", "Kein Gesetz")):
            body = self.client.get(f"/deadlines?lang={lang}").get_data(as_text=True)
            self.assertIn(needle, body)
            self.assertIn("https://csrc.nist.gov/pubs/fips/203/final", body)
            self.assertIn('"@type": "Article"', body)
        self.assertIn("/deadlines?lang=de", self.client.get("/sitemap-pages.xml").get_data(as_text=True))
        feed = self.client.get("/feed.xml").get_data(as_text=True)
        xml.dom.minidom.parseString(feed)
        self.assertIn("/deadlines", feed)
        self.assertIn("/deadlines", self.client.get("/llms.txt").get_data(as_text=True))

    def test_stealth_meta_crawler_and_owner_ip_analytics_filtering(self):
        import os
        import analytics_db

        for bot_ip in ("57.141.0.33", "69.63.184.15", "69.171.249.6", "173.252.87.47"):
            self.assertTrue(analytics_db.is_bot_ip(bot_ip), f"expected stealth bot IP: {bot_ip}")
        for human_ip in ("8.8.8.8", "185.12.34.56", ""):
            self.assertFalse(analytics_db.is_bot_ip(human_ip), f"unexpected bot IP: {human_ip}")

        ua = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
        res = self.client.post(
            "/api/pv",
            json={"path": "/monitoring", "search": "", "ref": "", "lang": "en"},
            headers={"User-Agent": ua, "Sec-Fetch-Site": "same-origin"},
            environ_base={"REMOTE_ADDR": "69.63.184.15"},
        )
        self.assertEqual(res.status_code, 204)
        row = self.conn().execute("SELECT is_bot, is_test FROM pageviews WHERE path='/monitoring' ORDER BY rowid DESC LIMIT 1").fetchone()
        self.assertEqual(row[0], 1)

        old_owner_ips = os.environ.get("QA_OWNER_IPS")
        os.environ["QA_OWNER_IPS"] = "213.225.12.247"
        try:
            self.app.testing = False
            res2 = self.client.post(
                "/api/pv",
                json={"path": "/pricing", "search": "", "ref": "", "lang": "en"},
                headers={"User-Agent": ua, "Sec-Fetch-Site": "same-origin"},
                environ_base={"REMOTE_ADDR": "213.225.12.247"},
            )
            self.assertEqual(res2.status_code, 204)
            row2 = self.conn().execute("SELECT is_bot, is_test FROM pageviews WHERE path='/pricing' ORDER BY rowid DESC LIMIT 1").fetchone()
            self.assertEqual(tuple(row2), (0, 1))
        finally:
            self.app.testing = True
            if old_owner_ips is None:
                os.environ.pop("QA_OWNER_IPS", None)
            else:
                os.environ["QA_OWNER_IPS"] = old_owner_ips


if __name__ == "__main__":
    unittest.main()
