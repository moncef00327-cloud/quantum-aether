"""Tests for unreachable-domain diagnostics, negative cache, and instant email/DNS review."""
import shutil
import tempfile
import unittest

import quantum_saas_app
import quantum_vuln_scanner
import unreachable_diagnostics


class UnreachableDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        unreachable_diagnostics._FAIL_CACHE.clear()

    def tearDown(self):
        unreachable_diagnostics._FAIL_CACHE.clear()

    def test_lamaa_style_profile(self):
        def fake_dig(qname, rtype):
            if (qname, rtype) == ("lamaa.sa", "A"):
                return ["148.251.138.151"]
            if (qname, rtype) == ("lamaa.sa", "MX"):
                return ["1 aspmx.l.google.com."]
            if (qname, rtype) == ("lamaa.sa", "TXT"):
                return ['"v=spf1 include:_spf.google.com ~all"']
            if (qname, rtype) == ("_dmarc.lamaa.sa", "TXT"):
                return ['"v=DMARC1; p=quarantine; pct=100"']
            return []

        diag = unreachable_diagnostics.inspect_domain("lamaa.sa", "connect_failure", lang="ar", dig_runner=fake_dig)
        by_id = {c["id"]: c for c in diag["checks"]}
        self.assertEqual(diag["ips"], ["148.251.138.151"])
        self.assertEqual(by_id["https"]["status"], "critical")
        self.assertEqual(by_id["spf"]["status"], "warn")
        self.assertEqual(by_id["dmarc"]["status"], "warn")
        self.assertEqual(by_id["caa"]["status"], "warn")
        self.assertIn("mailto:sales@ather-quantum.com", diag["mailto_url"])
        self.assertIn("443", diag["headline"])

    def test_wildcard_dmarc_cname_counts_as_missing_dmarc(self):
        def fake_dig(qname, rtype):
            if (qname, rtype) == ("_dmarc.khazna.app", "TXT"):
                return ["khazna.app.", '"google-site-verification=xyz"', '"v=spf1 include:_spf.google.com ~all"']
            if (qname, rtype) == ("khazna.app", "TXT"):
                return ['"v=spf1 include:_spf.google.com ~all"']
            return []

        diag = unreachable_diagnostics.inspect_domain("khazna.app", "tls_failure", lang="en", dig_runner=fake_dig)
        by_id = {c["id"]: c for c in diag["checks"]}
        self.assertEqual(diag["code"], "tls_failure")
        self.assertEqual(by_id["dmarc"]["status"], "critical")
        self.assertEqual(diag["dmarc_record"], "")

    def test_hardened_dns_and_de_localization(self):
        def fake_dig(qname, rtype):
            if (qname, rtype) == ("hard.example", "TXT"):
                return ['"v=spf1 -all"']
            if (qname, rtype) == ("_dmarc.hard.example", "TXT"):
                return ['"v=DMARC1; p=reject; pct=100"']
            if (qname, rtype) == ("hard.example", "CAA"):
                return ['0 issue "letsencrypt.org"']
            return []

        diag = unreachable_diagnostics.inspect_domain("hard.example", "connect_failure", lang="de", dig_runner=fake_dig)
        by_id = {c["id"]: c for c in diag["checks"]}
        self.assertEqual(by_id["https"]["status"], "critical")
        self.assertEqual(by_id["spf"]["status"], "ok")
        self.assertEqual(by_id["dmarc"]["status"], "ok")
        self.assertEqual(by_id["caa"]["status"], "ok")
        self.assertIn("Port 443", diag["headline"])

    def test_dns_failure_timeout_skips_dig_and_formats_all_langs(self):
        called = False

        def unexpected_dig(qname, rtype):
            nonlocal called
            called = True
            return []

        diag = unreachable_diagnostics.inspect_domain(
            "lucky.app", "dns_failure", "DNS lookup for lucky.app timed out after 8s",
            lang="ar", skip_network=True,
        )
        self.assertEqual(diag["code"], "dns_failure")
        self.assertIn("DNS", diag["headline"])
        self.assertIn("DNS", diag["urgent_actions"][0])
        self.assertFalse(called)

        for lang in ("en", "de", "ar"):
            d2 = unreachable_diagnostics.inspect_domain("missing.example", "dns_failure", "no address", lang=lang, dig_runner=unexpected_dig)
            self.assertEqual(d2["code"], "dns_failure")
            self.assertEqual(d2["checks"][0]["status"], "critical")

    def test_dns_failure_suggests_live_multi_tld_variants(self):
        def fake_valu_dig(qname, rtype):
            if (qname, rtype) == ("valu.com.eg", "A"):
                return ["102.212.67.51"]
            return []

        d_valu = unreachable_diagnostics.inspect_domain("valu.eg", "dns_failure", "no address", lang="ar", dig_runner=fake_valu_dig)
        self.assertEqual(d_valu["suggestions"], ["valu.com.eg"])

        def fake_lucky_dig(qname, rtype):
            if (qname, rtype) == ("thelucky.io", "A"):
                return ["20.126.173.70"]
            if (qname, rtype) == ("thelucky.app", "A"):
                return ["198.202.211.1"]
            return []

        d_lucky = unreachable_diagnostics.inspect_domain("lucky.app", "dns_failure", "DNS timed out", lang="en", dig_runner=fake_lucky_dig)
        self.assertEqual(d_lucky["suggestions"], ["thelucky.io", "thelucky.app"])

    def test_redact_for_free_strips_raw_records_and_steps(self):
        def fake_dig(qname, rtype):
            if (qname, rtype) == ("lamaa.sa", "A"):
                return ["148.251.138.151"]
            if (qname, rtype) == ("lamaa.sa", "TXT"):
                return ['"v=spf1 ~all"']
            if (qname, rtype) == ("_dmarc.lamaa.sa", "TXT"):
                return ['"v=DMARC1; p=quarantine"']
            return []

        full = unreachable_diagnostics.inspect_domain("lamaa.sa", "connect_failure", lang="ar", dig_runner=fake_dig)
        redacted = unreachable_diagnostics.redact_for_free(full, lang="ar")
        self.assertFalse(redacted["unlocked"])
        self.assertEqual(redacted["ips"], [])
        self.assertEqual(redacted["spf_record"], "")
        self.assertEqual(redacted["dmarc_record"], "")
        self.assertEqual(redacted["urgent_actions"], [])
        self.assertEqual(redacted["issue_count"], 4)
        self.assertEqual(redacted["checks"][0]["status"], "critical")
        self.assertFalse(redacted["checks"][0]["blurred"])
        self.assertEqual(redacted["checks"][0]["verdict"], "مشكلة حرجة تحتاج إصلاحاً فورياً — التفاصيل الكاملة للمشتركين فقط.")
        self.assertIn("للمشتركين فقط", redacted["checks"][0]["detail"])
        for c in redacted["checks"][1:]:
            self.assertEqual(c["status"], "locked")
            self.assertTrue(c["blurred"])
            for secret_word in ("quarantine", "~all", "p=none", "148.251.138.151"):
                self.assertNotIn(secret_word, c["verdict"])
                self.assertNotIn(secret_word, c["detail"])

    def test_negative_failure_cache(self):
        self.assertIsNone(unreachable_diagnostics.get_cached_failure("down.test"))
        unreachable_diagnostics.remember_failure("down.test", "connect_failure", "timed out")
        self.assertEqual(unreachable_diagnostics.get_cached_failure("down.test"), ("connect_failure", "timed out"))
        unreachable_diagnostics.clear_failure("down.test")
        self.assertIsNone(unreachable_diagnostics.get_cached_failure("down.test"))


class UnreachableWebFlowTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.mkdtemp()

        def failing_scanner(domain):
            if "dns" in domain or "lucky" in domain:
                raise quantum_vuln_scanner.ScanError("dns_failure", f"DNS lookup for {domain} timed out after 8s")
            raise quantum_vuln_scanner.ScanError("connect_failure", f"could not connect to {domain}:443")

        self.app = quantum_saas_app.create_app(
            {"DATA_DIR": self.data_dir, "TESTING": True, "SCANS_PER_HOUR": 10, "HASH_SALT": "s"},
            scanner=failing_scanner,
            paypal=None,
        )
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.data_dir, ignore_errors=True)

    def test_post_scan_renders_unreachable_warning_and_keeps_api_400(self):
        for target in ("lamaa.sa", "lucky.app"):
            for lang, marker in (("ar", "المراجعة الفورية"), ("en", "Urgent Warning")):
                res = self.client.post(f"/scan?lang={lang}", data={"domain": target, "src": "home"})
                self.assertEqual(res.status_code, 422)
                html = res.get_data(as_text=True)
                self.assertIn("noindex, nofollow", html)
                self.assertIn(marker, html)
                self.assertIn("/monitoring", html)
                self.assertIn("mailto:sales@ather-quantum.com", html)
                self.assertIn('name="recheck" value="1"', html)
                self.assertIn('name="src" value="scanbox"', html)
                self.assertNotIn('<ol class="qa-unreach-list"', html)
                self.assertIn("qa-blur-overlay", html)
                self.assertIn("#ffffff!important", html)
                if lang == "ar":
                    self.assertIn("للمشتركين فقط", html)

        with self.app.test_request_context():
            admin_cookie = quantum_saas_app.admin_cookie_value()
        admin_client = self.app.test_client()
        admin_client.set_cookie(quantum_saas_app.ADMIN_COOKIE, admin_cookie)
        unlocked = admin_client.post("/scan?lang=ar", data={"domain": "lamaa.sa", "src": "home"})
        self.assertEqual(unlocked.status_code, 422)
        unlocked_html = unlocked.get_data(as_text=True)
        self.assertIn('<ol class="qa-unreach-list"', unlocked_html)
        self.assertIn("صلاحية مشترك / مالك", unlocked_html)
        self.assertNotIn('class="qa-blur-overlay"', unlocked_html)

        bad = self.client.post("/scan?lang=en", data={"domain": "localhost", "src": "home"})
        self.assertEqual(bad.status_code, 400)

        api = self.client.post("/api/scan", json={"domain": "lamaa.sa"})
        self.assertEqual(api.status_code, 400)


if __name__ == "__main__":
    unittest.main()
