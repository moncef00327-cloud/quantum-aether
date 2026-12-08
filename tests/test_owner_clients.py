"""فحوص المالك عبر CLI/MCP/API (بلا كوكي) تُصنَّف اختبارات إن جاءت من اتصال استعمل كوكي المدير خلال 24 ساعة."""
import base64
import shutil
import tempfile
import unittest

from werkzeug.security import generate_password_hash

import discovery
import quantum_saas_app
import sales_db
from tests.test_app import fake_scanner


class OwnerClientTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com", "HASH_SALT": "s",
             "SCANS_PER_HOUR": 1, "ADMIN_PASSWORD_HASH": generate_password_hash("secret-pass")},
            scanner=fake_scanner, paypal=None)
        with self.app.test_request_context():
            self.cookie = quantum_saas_app.admin_cookie_value()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def conn(self):
        return sales_db.connect(f"{self.tmp}/quantum_saas.db")

    def api_scan(self, ip, domain):
        client = self.app.test_client()
        res = client.get(f"/api/v1/scan?domain={domain}", environ_base={"REMOTE_ADDR": ip},
                         headers={"User-Agent": "quantum-aether-cli/1.0.0"})
        self.assertEqual(res.status_code, 200)
        return self.conn().execute("SELECT is_test FROM scans WHERE domain = ?", (domain,)).fetchone()[0]

    def test_owner_connection_api_scans_are_tests(self):
        browser = self.app.test_client()
        browser.set_cookie(quantum_saas_app.ADMIN_COOKIE, self.cookie)
        browser.get("/?lang=en", environ_base={"REMOTE_ADDR": "203.0.113.7"})
        self.assertEqual(self.api_scan("203.0.113.7", "owner.test"), 1)   # نفس الاتصال، بلا كوكي
        self.assertEqual(self.api_scan("198.51.100.9", "visitor.test"), 0)  # زائر آخر

    def test_expires_after_24_hours(self):
        browser = self.app.test_client()
        browser.set_cookie(quantum_saas_app.ADMIN_COOKIE, self.cookie)
        browser.get("/", environ_base={"REMOTE_ADDR": "203.0.113.7"})
        conn = self.conn()
        with conn:
            conn.execute("UPDATE owner_clients SET last_seen = '2020-01-01T00:00:00Z'")
        self.assertEqual(self.api_scan("203.0.113.7", "later.test"), 0)

    def test_synthetic_monitor_scans_are_tests(self):
        res = self.app.test_client().get("/api/v1/scan?domain=monitor.test", environ_base={"REMOTE_ADDR": "34.96.45.183"},
                                         headers={"User-Agent": "SealKeeperBot/1.0 (+https://sealkeeper.run/checks)"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.conn().execute("SELECT is_test FROM scans WHERE domain = 'monitor.test'").fetchone()[0], 1)

    def test_no_cookie_no_record(self):
        self.app.test_client().get("/", environ_base={"REMOTE_ADDR": "203.0.113.7"})
        self.assertEqual(self.conn().execute("SELECT COUNT(*) FROM owner_clients").fetchone()[0], 0)

    def test_owner_bypasses_scan_rate_limit_cookie_and_basic_auth(self):
        # Regular visitor hits 429 after SCANS_PER_HOUR=1
        visitor = self.app.test_client()
        r1 = visitor.post("/scan?lang=en", data={"domain": "one.test", "src": "home"},
                          environ_base={"REMOTE_ADDR": "198.51.100.10"})
        self.assertEqual(r1.status_code, 303)
        r2 = visitor.post("/scan?lang=en", data={"domain": "two.test", "src": "home"},
                          environ_base={"REMOTE_ADDR": "198.51.100.10"})
        self.assertEqual(r2.status_code, 429)

        # Cookie-authenticated owner has no scan rate limit
        owner_cookie = self.app.test_client()
        owner_cookie.set_cookie(quantum_saas_app.ADMIN_COOKIE, self.cookie)
        for dom in ("a.test", "b.test", "c.test"):
            res = owner_cookie.post("/scan?lang=en", data={"domain": dom, "src": "home"},
                                    environ_base={"REMOTE_ADDR": "198.51.100.20"})
            self.assertEqual(res.status_code, 303)

        # Basic Auth authenticated admin has no scan rate limit; invalid password still hits 429
        good_auth = "Basic " + base64.b64encode(b"admin:secret-pass").decode()
        owner_basic = self.app.test_client()
        for dom in ("d.test", "e.test", "f.test"):
            res = owner_basic.post("/scan?lang=en", data={"domain": dom, "src": "home"},
                                   headers={"Authorization": good_auth},
                                   environ_base={"REMOTE_ADDR": "198.51.100.30"})
            self.assertEqual(res.status_code, 303)

        bad_auth = "Basic " + base64.b64encode(b"admin:wrong-pass").decode()
        b1 = visitor.post("/scan?lang=en", data={"domain": "g.test", "src": "home"},
                          headers={"Authorization": bad_auth},
                          environ_base={"REMOTE_ADDR": "198.51.100.40"})
        self.assertEqual(b1.status_code, 303)
        b2 = visitor.post("/scan?lang=en", data={"domain": "h.test", "src": "home"},
                          headers={"Authorization": bad_auth},
                          environ_base={"REMOTE_ADDR": "198.51.100.40"})
        self.assertEqual(b2.status_code, 429)

    def test_owner_bypasses_discovery_rate_limit(self):
        conn = self.conn()
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS discoveries (base TEXT PRIMARY KEY, status TEXT NOT NULL, client_hash TEXT, started_at TEXT, finished_at TEXT, names INTEGER DEFAULT 0, responding INTEGER DEFAULT 0, pq INTEGER DEFAULT 0, not_pq INTEGER DEFAULT 0, unknown INTEGER DEFAULT 0, error TEXT, hosts_json TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS discovery_runs (client_hash TEXT NOT NULL, created_at TEXT NOT NULL)")
            now = discovery._now()
            for _ in range(discovery.RUNS_PER_CLIENT_PER_DAY):
                conn.execute("INSERT INTO discovery_runs VALUES ('ch1', ?)", (now,))
        self.assertEqual(discovery.start(conn, "blocked.test", "ch1", bypass_rate_limit=False), "rate_limited")
        self.assertEqual(discovery.start(conn, "allowed.test", "ch1", bypass_rate_limit=True), "started")


if __name__ == "__main__":
    unittest.main()
