import os
import tempfile
import unittest

import chrome_p256_tracker
import quantum_saas_app as app_mod
import sales_db


class TestChromeP256Tracker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = app_mod.create_app({"TESTING": True, "DATA_DIR": self.tmp.name, "PUBLIC_URL": "https://ather-quantum.com"})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _seed(self):
        with self.app.app_context():
            conn = app_mod.db()
            sales_db.create_scan(
                conn,
                "scan-ok-1",
                "tok-ok-1",
                {
                    "domain": "ather-quantum.com",
                    "grade": "A",
                    "key_exchange": {"pq": True, "group": "X25519MLKEM768", "version": "TLSv1.3"},
                    "certificate": {
                        "issuer": "Let's Encrypt",
                        "key_algorithm": "ECDSA",
                        "key_bits": 384,
                        "p256_ca_in_chain": False,
                        "p256_ca_subjects": [],
                        "ca_keys": [{"role": "intermediate_ca", "subject": "YE2", "algorithm": "ECDSA", "curve": "secp384r1", "bits": 384}],
                    },
                },
                "hash1",
                is_test=False,
                source="chrome_p256_tracker",
            )
            sales_db.create_scan(
                conn,
                "scan-risk-1",
                "tok-risk-1",
                {
                    "domain": "cloudflare.com",
                    "grade": "A",
                    "key_exchange": {"pq": True, "group": "X25519MLKEM768", "version": "TLSv1.3"},
                    "certificate": {
                        "issuer": "Google Trust Services",
                        "key_algorithm": "ECDSA",
                        "key_bits": 256,
                        "p256_ca_in_chain": True,
                        "p256_ca_subjects": ["WE1"],
                    },
                },
                "hash2",
                is_test=False,
                source="chrome_p256",
            )

    def test_auto_record_pages_datasets_and_badges(self):
        self._seed()

        for lang, needle in [
            ("en", "Chrome 2027 P-256 CA Readiness Tracker"),
            ("ar", "متتبّع ومجتمع جاهزية Chrome 2027"),
            ("de", "Chrome 2027 P-256 CA Readiness-Tracker"),
        ]:
            r = self.client.get(f"/adoption/chrome-2027?lang={lang}")
            self.assertEqual(r.status_code, 200)
            body = r.get_data(as_text=True)
            self.assertIn(needle, body)
            self.assertIn("ather-quantum.com", body)
            self.assertIn("cloudflare.com", body)
            self.assertIn("WE1", body)

        rj = self.client.get("/adoption/chrome-2027.json")
        self.assertEqual(rj.status_code, 200)
        data = rj.get_json()
        self.assertEqual(data["totals"]["measured"], 2)
        self.assertEqual(data["totals"]["ready"], 1)
        self.assertEqual(data["totals"]["at_risk"], 1)
        self.assertEqual(data["affected_cas"][0]["ca"], "WE1")

        rc = self.client.get("/adoption/chrome-2027.csv")
        self.assertEqual(rc.status_code, 200)
        csv_text = rc.get_data(as_text=True)
        self.assertIn("chrome_2027_ready", csv_text)
        self.assertIn("ather-quantum.com", csv_text)

        b_ok = self.client.get("/badge/chrome-2027/ather-quantum.com.svg")
        self.assertEqual(b_ok.status_code, 200)
        self.assertEqual(b_ok.mimetype, "image/svg+xml")
        self.assertIn("READY · PQ", b_ok.get_data(as_text=True))

        b_risk = self.client.get("/badge/chrome-2027/cloudflare.com.svg")
        self.assertEqual(b_risk.status_code, 200)
        self.assertIn("P-256 CA RISK", b_risk.get_data(as_text=True))

        b_un = self.client.get("/badge/chrome-2027/unscanned-example.org.svg")
        self.assertEqual(b_un.status_code, 200)
        self.assertIn("CHECK NOW", b_un.get_data(as_text=True))

    def test_test_scans_not_recorded(self):
        with self.app.app_context():
            conn = app_mod.db()
            sales_db.create_scan(
                conn,
                "scan-test-1",
                "tok-test-1",
                {
                    "domain": "test-only.example",
                    "grade": "A",
                    "certificate": {"p256_ca_in_chain": False, "p256_ca_subjects": []},
                },
                "hash3",
                is_test=True,
                source="api",
            )
            st = chrome_p256_tracker.summary(conn)
            self.assertEqual(st["total"], 0)

    def test_mcp_chrome_p256_tools_resource_and_prompt(self):
        from unittest.mock import Mock
        import json

        fake_scan = {
            "domain": "foliosouq.com",
            "scanned_at": "2026-12-04T21:00:00Z",
            "grade": "A",
            "key_exchange": {"pq": True, "group": "X25519MLKEM768", "version": "TLSv1.3"},
            "certificate": {
                "chain_valid": True,
                "days_left": 39,
                "issuer": "Google Trust Services",
                "key_algorithm": "ECDSA",
                "key_bits": 256,
                "curve": "secp256r1",
                "p256_ca_in_chain": True,
                "p256_ca_subjects": ["WE1"],
                "ca_keys": [
                    {"role": "intermediate_ca", "subject": "WE1", "algorithm": "ECDSA", "curve": "secp256r1", "bits": 256},
                    {"role": "root_ca", "subject": "GTS Root R4", "algorithm": "ECDSA", "curve": "secp384r1", "bits": 384},
                ],
            },
            "findings": [{"code": "KX_PQ_HYBRID", "status": "ok"}, {"code": "CA_P256_CHROME_2027", "status": "warning"}],
        }
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        scanner = Mock(return_value=fake_scan)
        app = app_mod.create_app(
            {"TESTING": True, "DATA_DIR": tmp.name, "PUBLIC_URL": "https://ather-quantum.com"},
            scanner=scanner,
        )
        c = app.test_client()

        def rpc(method, params=None, path="/mcp"):
            return c.post(path, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})

        # 1. Tools visible on both /mcp and /mcp/free
        for path in ("/mcp", "/mcp/free"):
            names = {t["name"] for t in rpc("tools/list", path=path).json["result"]["tools"]}
            self.assertIn("check_chrome_p256_ca", names)
            self.assertIn("get_chrome_2027_tracker", names)

        # 2. Active check_chrome_p256_ca tool returns structured Chrome 2027 risk + Cloudflare fix
        res = rpc("tools/call", {"name": "check_chrome_p256_ca", "arguments": {"domain": "foliosouq.com"}}).json["result"]
        self.assertFalse(res["isError"])
        sc = res["structuredContent"]
        self.assertEqual(sc["domain"], "foliosouq.com")
        self.assertIs(sc["chrome_2027_ready"], False)
        self.assertIs(sc["p256_ca_in_chain"], True)
        self.assertEqual(sc["p256_ca_subjects"], ["WE1"])
        self.assertIn("lets_encrypt", sc["remediation"]["cloudflare_free_api"])
        self.assertIn("/badge/chrome-2027/foliosouq.com.svg", sc["badge_svg_url"])
        self.assertEqual(scanner.call_count, 1)

        # 3. Read-only get_chrome_2027_tracker never scans
        tr = rpc("tools/call", {"name": "get_chrome_2027_tracker", "arguments": {"status": "at_risk", "limit": 10}}, path="/mcp/free").json["result"]
        self.assertFalse(tr["isError"])
        self.assertEqual(tr["structuredContent"]["deadline"], "2027-03-15")
        self.assertEqual(scanner.call_count, 1)

        # 4. Resource qa://chrome-2027-tracker and prompt check_chrome_2027_p256
        rr = rpc("resources/read", {"uri": "qa://chrome-2027-tracker"}).json["result"]
        parsed = json.loads(rr["contents"][0]["text"])
        self.assertEqual(parsed["deadline"], "2027-03-15")

        pr = rpc("prompts/get", {"name": "check_chrome_2027_p256", "arguments": {"domain": "foliosouq.com"}}).json["result"]
        self.assertIn("check_chrome_p256_ca", pr["messages"][0]["content"]["text"])
        self.assertIn("foliosouq.com", pr["messages"][0]["content"]["text"])


if __name__ == "__main__":
    unittest.main()
