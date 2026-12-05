"""Free-tier changes (2026-12-05): subdomain teaser (counts only, auto), findings count only, no CBOM link on the
free result, weekly drift alert = teaser, grade-A 'prove it to your auditor' copy. Paid /sample-report is unaffected."""
import shutil
import tempfile
import unittest

import free_alerts
import quantum_saas_app
from tests.test_discovery import FakeHTTP, FakeMailer, fake_probe
from tests.test_discovery import _result as discovery_result
from tests.test_app import RESULT


class FreeTierTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.outcome = dict(discovery_result())
        self.app = quantum_saas_app.create_app(
            {"DATA_DIR": self.dir, "TESTING": True, "TRUSTED_PROXIES": 0, "OWNER_EMAIL": "owner@example.org"},
            scanner=lambda raw: dict(self.outcome, domain=raw), mailer=FakeMailer(),
            discovery_http=FakeHTTP(), discovery_probe=fake_probe)
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def scan_id(self, domain="www.example.com"):
        return self.client.post("/api/scan", json={"domain": domain}).get_json()["scan_id"]

    def page(self, sid, lang="en"):
        return self.client.get(f"/scan/{sid}?lang={lang}").get_data(as_text=True)

    @staticmethod
    def discovery_msg(html):
        import html as htmllib
        import json
        import re
        raw = re.search(r"id=\"discovery\".*?data-msg='([^']*)'", html, re.S).group(1)
        return json.loads(htmllib.unescape(raw))

    # 1) subdomain teaser
    def test_discovery_card_is_automatic_and_counts_only(self):
        sid = self.scan_id()
        html = self.page(sid)
        self.assertIn('id="discovery"', html)
        self.assertIn('data-auto="1"', html)
        self.assertIn("responding subdomains have no post-quantum key exchange", html)  # message template, filled in by JS
        self.assertIn("plan=starter#subscribe", html.split('id="discovery"')[1][:4000])
        self.assertNotIn("old.example.com", html)
        started = self.client.post(f"/api/discovery/{sid}").get_json()
        self.assertEqual((started["status"], started["responding"], started["not_pq"]), ("DONE", 5, 1))
        again = self.client.get(f"/api/discovery/{sid}").get_json()
        self.assertTrue(again["fresh"])
        self.assertNotIn("hosts", again)
        self.assertNotIn("old.example.com", self.client.get(f"/api/discovery/{sid}").get_data(as_text=True))

    def test_teaser_texts_in_all_languages(self):
        sid = self.scan_id()
        for lang, expected in (("en", "Your main site is grade"), ("de", "Ihre Hauptseite hat Note"), ("ar", "موقعك الرئيسي بدرجة")):
            msg = self.discovery_msg(self.page(sid, lang))
            self.assertIn(expected, msg["but"])
            self.assertIn(expected, msg["and"])
            self.assertIn("{not_pq}", msg["but"])
            self.assertIn("{responding}", msg["but"])

    def test_excluded_domains_are_never_probed(self):
        sid = self.scan_id("www.example.com")
        orig = quantum_saas_app.search_indexing.is_sensitive
        quantum_saas_app.search_indexing.is_sensitive = lambda host: True
        try:
            self.assertEqual(self.client.get(f"/api/discovery/{sid}").get_json()["status"], "EXCLUDED")
            self.assertEqual(self.client.post(f"/api/discovery/{sid}").get_json()["status"], "EXCLUDED")
        finally:
            quantum_saas_app.search_indexing.is_sensitive = orig
        self.assertEqual(self.client.get(f"/api/discovery/{sid}").get_json()["status"], "NONE")

    def test_cross_site_post_cannot_start_a_run(self):
        sid = self.scan_id()
        res = self.client.post(f"/api/discovery/{sid}", headers={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(res.status_code, 403)

    # 2) findings count only, no CBOM preview link on the free result
    def test_free_result_shows_count_not_titles_or_cbom_link(self):
        sid = self.scan_id()
        en = self.page(sid)
        self.assertRegex(en, r"\d+ findings? in the full report")
        self.assertNotIn('class="findings-list"', en)
        self.assertNotIn("cbom-preview", en)
        self.assertNotIn("Download signed CBOM preview", en)
        self.assertRegex(self.page(sid, "de"), r"\d+ Befunde? im vollständigen Bericht")
        self.assertIn("في التقرير الكامل", self.page(sid, "ar"))
        self.assertEqual(self.client.get("/sample-report").status_code, 200)  # paid sample unaffected
        self.assertIn('id="report-findings"', self.client.get("/sample-report").get_data(as_text=True))

    # 4) grade A copy
    def test_grade_a_copy_en_de_ar(self):
        self.outcome = dict(self.outcome, grade="A", key_exchange=dict(self.outcome["key_exchange"], pq=True, group="X25519MLKEM768"))
        sid = self.scan_id()
        en, de, ar = self.page(sid, "en"), self.page(sid, "de"), self.page(sid, "ar")
        self.assertIn("Prove it to your auditor: a dated NIS2/DORA evidence report from your monitoring, whenever you need it.", en)
        self.assertIn("Subscribe — evidence report", en)
        self.assertIn("Belegen Sie es Ihrem Prüfer: ein datierter NIS2/DORA-Nachweisbericht aus Ihrem Monitoring – jederzeit abrufbar.", de)
        self.assertIn("أثبت ذلك لمدقّقك: تقرير أدلة NIS2/DORA مؤرَّخ من المراقبة، جاهز وقت ما تحتاجه.", ar)
        self.assertNotIn("Grade A is live on", en)

    def test_common_hosts_are_counts_only_on_the_free_result(self):
        sid = self.scan_id()
        for lang, needle in (("en", "common hosts have no post-quantum key exchange"),
                             ("de", "üblichen Hosts haben keinen Post-Quanten-Schlüsselaustausch"),
                             ("ar", "مضيفاً شائعاً بلا تبادل مفاتيح ما بعد كمومي")):
            page = self.page(sid, lang)
            msg = self.discovery_msg(page) if False else None
            import html as htmllib, json, re
            raw_msg = re.search(r'id="common-hosts".*?data-msg=\'([^\']*)\'', page, re.S)
            if raw_msg is None:
                raw_msg = re.search(r'id="common-hosts".*?data-msg="([^"]*)"', page, re.S)
            data_msg = json.loads(htmllib.unescape(raw_msg.group(1)))
            self.assertIn(needle, data_msg["teaser"])
            self.assertIn("{not_pq}", data_msg["teaser"])
            self.assertIn("{responding}", data_msg["teaser"])
            self.assertIn("plan=starter#subscribe", page.split('id="common-hosts"')[1][:3000])
            self.assertNotIn('<ul class="ins-hosts"', page)
        data = self.client.post(f"/api/scan/{sid}/insights?lang=en").get_json()
        self.assertNotIn("hosts", data)
        raw = self.client.post(f"/api/scan/{sid}/insights?lang=en").get_data(as_text=True)
        self.assertNotIn("old.example.com", raw)
        self.assertNotIn("www.example.com", raw)

    # 3) weekly drift alert = teaser
    def test_alert_email_is_a_teaser(self):
        changes = [("GRADE_CHANGED", {"old": "A", "new": "B"}), ("PQ_LOST", {"group": "secp256r1"}), ("CERT_EXPIRING", {"days": 3})]
        for lang in ("en", "de", "ar"):
            subject, body = free_alerts.alert_email({"lang": lang, "domain": "example.com"}, changes, "https://x.test", "https://x.test/alerts/stop/T")
            self.assertIn("A", body)
            self.assertIn("B", body)
            for leak in ("secp256r1", "3 days", "SILENT", "/guides", "/site/"):
                self.assertNotIn(leak, body)
            self.assertIn("/monitoring?lang=%s&domain=example.com&plan=starter#subscribe" % lang, body)
            self.assertNotIn("#trial", body)  # no founding link while no seat is open
            self.assertIn("/alerts/stop/T", body)
        _, body = free_alerts.alert_email({"lang": "en", "domain": "example.com"}, [("PQ_LOST", {"group": "secp256r1"})], "https://x.test", "s", True)
        self.assertNotIn("grade changed", body)
        self.assertNotIn("secp256r1", body)
        self.assertIn("status changed", body)
        self.assertIn("#trial", body)  # founding seat open


if __name__ == "__main__":
    unittest.main()
