"""SAMA circular page and NISG/SAMA countdown boxes (2026-12-17)."""
import datetime
import tempfile
import unittest
from unittest import mock

import adoption
import deadline_offers
import quantum_saas_app


class DeadlineOffersTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp.name})
        self.client = self.app.test_client()
        with self.app.app_context():
            c = quantum_saas_app.db()
            adoption.init(c)
            for i, (d, pq) in enumerate((("www.alahli.com", 0), ("www.sama.gov.sa", 1), ("www.alinma.com", 0),
                                          ("www.riyadbank.com", 0), ("www.sab.com", 1))):
                c.execute("INSERT INTO adoption_results (week, domain, sector, ok, grade, grp, tls, pq, scanned_at, as_name) "
                          "VALUES ('2026-W51', ?, 'banks-mena', 1, 'B', 'x', 'TLSv1.3', ?, '2026-12-14T04:00:00+00:00', 'N')", (d, pq))
            c.commit()

    def tearDown(self):
        self.tmp.cleanup()

    def _today(self, day):
        return mock.patch.object(deadline_offers, "today", return_value=day)

    def test_sama_page_arabic(self):
        with self._today(datetime.date(2026, 12, 17)):
            body = self.client.get("/sama-482021280?lang=ar").get_data(as_text=True)
        self.assertIn("متبقٍ 14 يوماً", body)
        self.assertIn("104 يوماً", body)
        self.assertIn("2 من أصل 5", body)
        self.assertIn("rulebook.sama.gov.sa", body)
        self.assertIn("لا يغطي", body)
        self.assertIn("/audit", body)

    def test_sama_page_english_and_sitemap(self):
        with self._today(datetime.date(2026, 12, 17)):
            self.assertIn("14 days left", self.client.get("/sama-482021280?lang=en").get_data(as_text=True))
        self.assertIn("/sama-482021280?lang=ar", self.client.get("/sitemap-pages.xml").get_data(as_text=True))

    def test_countdown_boxes(self):
        with self._today(datetime.date(2026, 12, 17)):
            de = self.client.get("/guides/nisg-2026-registrierung?lang=de").get_data(as_text=True)
            ar = self.client.get("/guides/gulf-banks-post-quantum-cryptography-requirements?lang=ar").get_data(as_text=True)
        self.assertIn("Noch 14 Tage bis zur NISG-Zielmarke", de)
        self.assertIn('id="deadline-box"', ar)
        self.assertIn("/sama-482021280", ar)
        with self._today(datetime.date(2027, 1, 1)):
            de = self.client.get("/guides/nisg-2026-registrierung?lang=de").get_data(as_text=True)
        self.assertNotIn('id="deadline-box"', de)
        other = self.client.get("/guides/enable-x25519mlkem768-nginx").get_data(as_text=True)
        self.assertNotIn('id="deadline-box"', other)


if __name__ == "__main__":
    unittest.main()
