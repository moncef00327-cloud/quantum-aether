"""Arab country pages built from the weekly tracker (2026-12-17)."""
import tempfile
import unittest

import adoption
import arab_countries
import quantum_saas_app


def _row(c, week, domain, sector, pq, ok=1):
    c.execute("INSERT INTO adoption_results (week, domain, rank, sector, ok, grade, grp, tls, pq, scanned_at, as_name) "
              "VALUES (?, ?, NULL, ?, ?, ?, ?, 'TLSv1.3', ?, ?, 'NET')",
              (week, domain, sector, ok, "A" if pq else "B", "X25519MLKEM768" if pq else "x25519", pq,
               adoption.week_monday(week).isoformat() + "T04:00:00+00:00"))


class ArabCountriesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp.name})
        self.client = self.app.test_client()
        with self.app.app_context():
            c = quantum_saas_app.db()
            adoption.init(c)
            for week in ("2026-W50", "2026-W51"):
                _row(c, week, "www.alahli.com", "banks-mena", 0)
                _row(c, week, "www.sama.gov.sa", "banks-mena", 1)
                _row(c, week, "www.my.gov.sa", "government-gcc", 1)
                _row(c, week, "www.stc.com.sa", "telecom", 1 if week == "2026-W51" else 0)
                _row(c, week, "www.neom.com", "government-gcc", 0)
                _row(c, week, "www.qnb.com", "banks-mena", 1)  # Qatar: below the minimum, no page
                _row(c, week, "www.example.com", "", 1)          # not Arab
            c.commit()

    def tearDown(self):
        self.tmp.cleanup()

    def test_country_mapping(self):
        self.assertEqual(arab_countries.country_of("www.alahli.com"), "sa")
        self.assertEqual(arab_countries.country_of("www.stc.com.sa"), "sa")
        self.assertEqual(arab_countries.country_of("www.centralbank.ae"), "ae")
        self.assertEqual(arab_countries.country_of("qnb.com"), "qa")
        self.assertIsNone(arab_countries.country_of("www.example.com"))

    def test_snapshot_counts_and_minimum(self):
        with self.app.app_context():
            snap = arab_countries.snapshot(quantum_saas_app.db())
        codes = [e["code"] for e in snap["entries"]]
        self.assertEqual(codes, ["sa"])  # Qatar has 1 measured site < MIN_MEASURED
        sa = snap["entries"][0]
        self.assertEqual((sa["measured"], sa["pq"], sa["pct"]), (5, 3, 60))
        self.assertEqual((sa["rank"], sa["flag"], sa["delta_pp"]), (1, "🇸🇦", 20))
        self.assertEqual((sa["previous"]["pq"], sa["previous"]["measured"]), (2, 5))
        self.assertEqual([g["key"] for g in sa["groups"]], ["finance", "government", "telecom"])

    def test_pages_in_arabic_and_english(self):
        hub = self.client.get("/adoption/arab-countries?lang=ar").get_data(as_text=True)
        self.assertIn("جاهزية الدول العربية", hub)
        self.assertIn("/adoption/arab-countries/sa", hub)
        self.assertIn("🇸🇦", hub)
        self.assertIn("arab-table", hub)
        self.assertNotIn('<table class="kv">', hub)
        r = self.client.get("/adoption/arab-countries/sa?lang=ar")
        self.assertEqual(r.status_code, 200)
        body = r.get_data(as_text=True)
        self.assertIn("هل مؤسسات السعودية جاهزة", body)
        self.assertIn("🇸🇦", body)
        self.assertIn("pq-on", body)
        self.assertIn("pq-off", body)
        self.assertNotIn('<table class="kv">', body)
        self.assertIn("3 من أصل 5", body)
        self.assertIn("482021280", body)
        self.assertIn("FAQPage", body)
        en = self.client.get("/adoption/arab-countries/sa?lang=en").get_data(as_text=True)
        self.assertIn("3 of 5 measured", en)
        self.assertEqual(self.client.get("/adoption/arab-countries/qa").status_code, 404)
        self.assertEqual(self.client.get("/adoption/arab-countries/xx").status_code, 404)

    def test_sitemap_and_llms(self):
        sm = self.client.get("/sitemap-pages.xml").get_data(as_text=True)
        self.assertIn("/adoption/arab-countries/sa", sm)
        self.assertIn("/adoption/arab-countries/sa?lang=ar", sm)
        self.assertIn("/adoption/arab-countries", self.client.get("/llms.txt").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()


class ArabCountryMappingTests(unittest.TestCase):
    def test_domain_hacks_are_not_national(self):
        self.assertIsNone(arab_countries.country_of("bit.ly"))
        self.assertEqual(arab_countries.country_of("cbl.gov.ly"), "ly")
