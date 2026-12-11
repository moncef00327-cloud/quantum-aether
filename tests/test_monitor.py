import json
import os
import shutil
import tempfile
import re
import unittest
from contextlib import closing

import analytics_db
import guides
import monitor
import monitor_db
import monitor_job
import quantum_saas_app
import quantum_vuln_scanner
import sales_db
from tests.test_app import RESULT

PLAN_IDS = {"PAYPAL_PLAN_STARTER": "P-STARTER", "PAYPAL_PLAN_BUSINESS": "P-BUSINESS"}
# Company billing form (same fields and boxes as the audit checkout); required for subscriptions and packs.
COMPANY = {"org": "Example GmbH", "name": "Eva Muster", "street": "Ringstrasse 1", "postal_code": "1010",
           "city": "Wien", "country": "Austria", "domain": "example.com",
           "company_buyer": True, "agb_consent": True, "contact_consent": True}


def company(**kw):
    return dict(COMPANY, **kw)


def result_for(domain, grade="A", pq=True, days=60, group="X25519MLKEM768"):
    r = dict(RESULT, domain=domain, grade=grade)
    r["key_exchange"] = dict(RESULT["key_exchange"], pq=pq, group=group)
    r["certificate"] = dict(RESULT["certificate"], days_left=days)
    return r



def view(client, url, headers=None, remote_addr="198.51.100.10"):
    """يحاكي متصفحاً: يطلب الصفحة ثم يرسل app.js إشارة الزيارة."""
    headers = dict(headers or {})
    env = {"REMOTE_ADDR": remote_addr}
    client.get(url, headers=headers, environ_base=env)
    path, _, search = url.partition("?")
    return client.post("/api/pv", data=json.dumps({"path": path, "search": "?" + search if search else "",
                                                    "ref": headers.pop("Referer", "")}),
                       headers=headers, content_type="text/plain", environ_base=env)

class FakeScanner:
    def __init__(self):
        self.results = {}

    def __call__(self, raw):
        domain = quantum_vuln_scanner.normalize_domain(raw)
        outcome = self.results.get(domain, result_for(domain))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class FakePayPal:
    def __init__(self):
        self.subscriptions = {}
        self.cancelled = []

    def get_subscription(self, subscription_id):
        return self.subscriptions[subscription_id]

    def cancel_subscription(self, subscription_id, reason):
        self.cancelled.append(subscription_id)
        self.subscriptions[subscription_id]["status"] = "CANCELLED"
        return {}


class FakeMailer:
    enabled = True

    def __init__(self):
        self.sent = []

    def send(self, to, subject, text, html=None, attachments=None):
        self.sent.append((to, subject, text))
        self.attachments = getattr(self, "attachments", []) + [(to, attachments)]
        return True


class MigrationPrioritiesTest(unittest.TestCase):
    def test_latest_observation_and_action_order(self):
        uncertain = result_for("uncertain.example", pq=False, group=None)
        uncertain["key_exchange"]["version"] = "TLSv1.3"
        mixed = result_for("mixed.example", days=0)
        mixed["endpoint_summary"] = {"mixed": True}
        rows = [
            {"domain": "classical.example", "result": result_for("classical.example", pq=False, group="X25519")},
            {"domain": "healthy.example", "result": result_for("healthy.example")},
            {"domain": "uncertain.example", "pq": 1, "result": uncertain},
            {"domain": "mixed.example", "result": mixed},
            {"domain": "unreachable.example", "error": "timeout", "result": mixed},
        ]
        self.assertEqual(monitor.migration_priorities(rows), [
            ("renew", "mixed.example", 0),
            ("align", "mixed.example", None),
            ("verify", "uncertain.example", None),
            ("verify", "unreachable.example", None),
            ("migrate", "classical.example", None),
        ])


class MonitoringTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.scanner, self.paypal, self.mailer = FakeScanner(), FakePayPal(), FakeMailer()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://example.test",
             "PAYPAL_CLIENT_ID": "cid", "OWNER_EMAIL": "owner@example.com", **PLAN_IDS},
            scanner=self.scanner, paypal=self.paypal, mailer=self.mailer)
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def conn(self):
        return closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db")))

    def subscribe(self, plan="starter", email="ops@example.com", status="ACTIVE", plan_id=None):
        r = self.client.post("/api/monitor/signup", json=company(email=email, plan=plan))
        self.assertEqual(r.status_code, 201)
        account_id = r.get_json()["account_id"]
        self.assertEqual(r.get_json()["plan_id"], PLAN_IDS[f"PAYPAL_PLAN_{plan.upper()}"])
        sub_id = f"I-{account_id}"
        self.paypal.subscriptions[sub_id] = {"id": sub_id, "status": status, "custom_id": account_id,
                                             "plan_id": plan_id or PLAN_IDS[f"PAYPAL_PLAN_{plan.upper()}"]}
        return account_id, self.client.post("/api/monitor/activate", json={"account_id": account_id, "subscription_id": sub_id})

    def token_from(self, response):
        url = response.get_json()["dashboard_url"]
        return url.split("/monitor/")[1].split("?")[0]

    # ------------------------------------------------------------ الاشتراك

    def test_dashboard_shows_measurement_and_verified_recheck(self):
        account_id, response = self.subscribe()
        token = self.token_from(response)
        domain = "tls.example.com"
        with self.conn() as conn:
            monitor_db.add_domain(conn, account_id, domain)
            row = next(row for row in monitor_db.list_domains(conn, account_id) if row["domain"] == domain)
            before = result_for(domain, pq=False, group="X25519", days=5)
            monitor_db.save_check(conn, row["id"], result=before)

        url = f"/monitor/{token}?lang=en"
        body = self.client.get(url).get_data(as_text=True)
        self.assertIn("Check certificate renewal now", body)
        self.assertIn("X25519", body)
        self.assertNotIn("Improvements verified on the latest recheck", body)

        after = result_for(domain)
        after["endpoint_summary"] = {"total": 2, "pq": 2, "mixed": False}
        self.scanner.results[domain] = after
        response = self.client.post(f"/monitor/{token}/scan?lang=en", follow_redirects=True)
        body = response.get_data(as_text=True)
        self.assertIn("Improvements verified on the latest recheck", body)
        self.assertIn("Post-quantum key exchange was observed across the measured endpoints", body)
        self.assertIn("2/2", body)
        self.assertNotIn("Check certificate renewal now", body)

    def test_pricing_page_shows_both_plans(self):
        body = self.client.get("/monitoring?lang=en").get_data(as_text=True)
        self.assertIn("Starter", body)
        self.assertIn("Business", body)
        self.assertIn("intent=subscription", body)

    def test_pricing_page_without_plans_disables_checkout(self):
        app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp}, scanner=self.scanner, paypal=None)
        body = app.test_client().get("/monitoring?lang=en").get_data(as_text=True)
        self.assertNotIn("intent=subscription", body)
        self.assertEqual(app.test_client().post("/api/monitor/signup", json={}).status_code, 503)

    def test_signup_validates_email_and_plan(self):
        self.assertEqual(self.client.post("/api/monitor/signup", json=company(email="bad", plan="starter")).status_code, 400)
        self.assertEqual(self.client.post("/api/monitor/signup", json=company(email="a@b.co", plan="gold")).status_code, 400)

    def test_activation_verifies_with_paypal_and_sends_welcome(self):
        account_id, r = self.subscribe()
        self.assertEqual(r.status_code, 200)
        token = self.token_from(r)
        with self.conn() as c:
            self.assertEqual(monitor_db.get_account(c, account_id)["status"], "ACTIVE")
        self.assertEqual([m[0] for m in self.mailer.sent], ["ops@example.com", "owner@example.com"])
        self.assertIn(token, self.mailer.sent[0][2])
        self.assertIn("New subscription", self.mailer.sent[1][1])
        self.assertNotIn(token, self.mailer.sent[1][2])  # رابط العميل السري لا يصل لصاحب الموقع
        self.assertEqual(self.client.get(f"/monitor/{token}").status_code, 200)

    def test_activation_rejects_wrong_plan_or_inactive(self):
        _, r = self.subscribe(plan="business", plan_id="P-STARTER")  # دفع خطة أرخص لحساب أغلى
        self.assertEqual(r.status_code, 402)
        _, r = self.subscribe(status="APPROVAL_PENDING")
        self.assertEqual(r.status_code, 402)
        self.assertEqual(self.mailer.sent, [])

    def test_activation_cannot_be_replayed(self):
        account_id, _ = self.subscribe()
        r = self.client.post("/api/monitor/activate", json={"account_id": account_id, "subscription_id": f"I-{account_id}"})
        self.assertEqual(r.status_code, 409)

    def test_pending_account_has_no_dashboard(self):
        r = self.client.post("/api/monitor/signup", json=company(email="x@example.com", plan="starter"))
        with self.conn() as c:
            token = monitor_db.rotate_token(c, r.get_json()["account_id"])
        self.assertEqual(self.client.get(f"/monitor/{token}").status_code, 404)
        self.assertEqual(self.client.get("/monitor/not-a-token").status_code, 404)

    # ------------------------------------------------------------ لوحة التحكم

    def test_add_domains_respects_plan_limit_and_dedupes(self):
        _, r = self.subscribe()
        token = self.token_from(r)
        domains = "\n".join(f"site{i}.example.com" for i in range(12)) + "\nsite0.example.com"
        r = self.client.post(f"/monitor/{token}/domains", data={"domains": domains})
        self.assertIn("n=limit", r.headers["Location"])
        body = self.client.get(f"/monitor/{token}?lang=en").get_data(as_text=True)
        self.assertIn("10 / 10", body)

    def test_invalid_domain_is_skipped(self):
        _, r = self.subscribe()
        token = self.token_from(r)
        r = self.client.post(f"/monitor/{token}/domains", data={"domains": "localhost, ok.example.com"})
        self.assertIn("n=invalid", r.headers["Location"])
        self.assertIn("ok.example.com", self.client.get(f"/monitor/{token}").get_data(as_text=True))

    def test_manual_scan_is_rate_limited(self):
        _, r = self.subscribe()
        token = self.token_from(r)
        self.client.post(f"/monitor/{token}/domains", data={"domains": "a.example.com"})
        self.assertIn("n=scanned", self.client.post(f"/monitor/{token}/scan").headers["Location"])
        self.assertIn("n=wait", self.client.post(f"/monitor/{token}/scan").headers["Location"])

    def test_cancel_calls_paypal_and_stops_service(self):
        account_id, r = self.subscribe()
        token = self.token_from(r)
        self.client.post(f"/monitor/{token}/cancel")
        self.assertEqual(self.paypal.cancelled, [f"I-{account_id}"])
        self.assertIn("Cancelled by customer", self.mailer.sent[-1][1])
        self.assertEqual(self.mailer.sent[-1][0], "owner@example.com")
        customer = [m for m in self.mailer.sent if m[0] == "ops@example.com"][-1]
        self.assertIn("cancelled", customer[1].lower())  # تأكيد الإلغاء للعميل
        self.assertIn("/monitoring", customer[2])
        r = self.client.post(f"/monitor/{token}/domains", data={"domains": "a.example.com"})
        self.assertIn("n=inactive", r.headers["Location"])

    def test_subscription_emails_are_in_customer_language(self):
        import monitor
        expect = {
            "ar": ("شكراً", "تم إلغاء"),
            "en": ("thank you", "cancelled"),
            "de": ("Danke", "gekündigt"),
        }
        for lang, (w, c) in expect.items():
            acc = {"plan": "starter", "lang": lang, "email": "c@x.test", "id": "acc_x", "subscription_id": "I-x"}
            self.assertIn(w.lower(), monitor.welcome_email(acc, "https://x/monitor/T")[1].lower())
            self.assertIn(c.lower(), monitor.cancel_email(acc, "https://x/monitoring?lang=" + lang)[1].lower())
        # لغة غير مدعومة ترجع للإنجليزية
        acc = {"plan": "starter", "lang": "fr", "email": "c@x.test", "id": "a", "subscription_id": "I"}
        self.assertIn("thank you", monitor.welcome_email(acc, "u")[1].lower())
        # خطة الشركات بنبرة رسمية
        biz = {"ar": "مؤسست", "en": "organization", "de": "Unternehmen"}
        for lang, word in biz.items():
            acc = {"plan": "business", "lang": lang, "email": "it@corp.test", "id": "b", "subscription_id": "I-b"}
            body = monitor.welcome_email(acc, "https://x/monitor/T")[1]
            self.assertIn(word, body)
            self.assertIn("100", body)  # حتى 100 نطاق

    def test_dashboard_is_private(self):
        _, r = self.subscribe()
        r = self.client.get(f"/monitor/{self.token_from(r)}")
        self.assertEqual(r.headers["Cache-Control"], "no-store")
        self.assertEqual(r.headers["Referrer-Policy"], "no-referrer")
        self.assertIn("noindex", r.headers["X-Robots-Tag"])

    def test_login_link_is_emailed_only_to_active_subscribers(self):
        self.subscribe(email="ops@example.com")
        self.mailer.sent.clear()
        self.client.post("/monitoring/login", data={"email": "nobody@example.com"})
        self.assertEqual(self.mailer.sent, [])
        r = self.client.post("/monitoring/login", data={"email": "OPS@example.com"})
        self.assertEqual(r.status_code, 303)
        self.assertEqual([m[0] for m in self.mailer.sent], ["ops@example.com"])

    # ------------------------------------------------------------ المهمة اليومية والتنبيهات

    def test_daily_job_detects_regressions_and_emails_once(self):
        account_id, r = self.subscribe()
        token = self.token_from(r)
        self.client.post(f"/monitor/{token}/domains", data={"domains": "a.example.com b.example.com c.example.com"})
        monitor_job.run(self.app)  # أول فحص: خط الأساس، بلا تنبيهات
        self.mailer.sent.clear()

        self.scanner.results["a.example.com"] = result_for("a.example.com", grade="B", pq=False, group="x25519")
        self.scanner.results["b.example.com"] = result_for("b.example.com", days=10)
        self.scanner.results["c.example.com"] = OSError("connection refused")
        monitor_job.run(self.app)

        with self.conn() as c:
            kinds = sorted(a["kind"] for a in monitor_db.recent_alerts(c, account_id))
        self.assertEqual(kinds, ["CERT_EXPIRING", "GRADE_CHANGED", "PQ_LOST", "UNREACHABLE"])
        self.assertEqual(len(self.mailer.sent), 1)
        self.assertIn("a.example.com", self.mailer.sent[0][2])

        monitor_job.run(self.app)  # لا تغيير جديد: لا رسالة ثانية
        self.assertEqual(len(self.mailer.sent), 1)

    def test_daily_job_deactivates_cancelled_subscriptions(self):
        account_id, _ = self.subscribe()
        self.paypal.subscriptions[f"I-{account_id}"]["status"] = "SUSPENDED"
        monitor_job.run(self.app)
        with self.conn() as c:
            self.assertEqual(monitor_db.get_account(c, account_id)["status"], "SUSPENDED")
        self.assertIn("suspended", self.mailer.sent[-1][1])
        self.assertEqual(self.mailer.sent[-1][0], "owner@example.com")

    def test_cert_alert_fires_once_per_threshold(self):
        prev = {"grade": "A", "pq": 1, "days_left": 20, "error": None}
        r10 = result_for("x.example.com", days=10)
        self.assertEqual([k for k, _ in monitor.diff(prev, r10)], ["CERT_EXPIRING"])
        self.assertEqual(monitor.diff(dict(prev, days_left=10), result_for("x.example.com", days=9)), [])
        self.assertEqual([k for k, _ in monitor.diff(dict(prev, days_left=9), result_for("x.example.com", days=3))],
                         ["CERT_EXPIRING"])


if __name__ == "__main__":
    unittest.main()


class MailerTest(unittest.TestCase):
    def test_reply_to_is_sent_to_resend(self):
        import mailer as mailer_module

        class Session:
            def post(self, url, json, timeout, headers):
                self.body = json

                class R:
                    status_code = 200
                    text = ""
                return R()

        session = Session()
        m = mailer_module.Mailer("key", "QA <a@example.com>", "owner@example.com", session=session)
        self.assertTrue(m.send("c@example.com", "s", "t"))
        self.assertEqual(session.body["reply_to"], "owner@example.com")
        self.assertFalse(mailer_module.Mailer("", "x").send("c@example.com", "s", "t"))


class BadgeAndAdminTest(unittest.TestCase):
    def setUp(self):
        from werkzeug.security import generate_password_hash
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "ADMIN_PASSWORD_HASH": generate_password_hash("pw"),
             "PAYPAL_CLIENT_ID": "cid", **PLAN_IDS},
            scanner=lambda raw: result_for(quantum_vuln_scanner.normalize_domain(raw)),
            paypal=FakePayPal(), mailer=FakeMailer())
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_badge_unscanned_then_graded(self):
        r = self.client.get("/badge/example.com.svg")
        self.assertEqual(r.mimetype, "image/svg+xml")
        self.assertIn("not scanned", r.get_data(as_text=True))
        self.client.post("/api/scan", json={"domain": "example.com"})
        body = self.client.get("/badge/example.com.svg").get_data(as_text=True)
        self.assertIn("A · ML-KEM", body)
        self.assertEqual(self.client.get("/badge/localhost.svg").status_code, 404)

    def test_scan_page_offers_badge_for_grade_a(self):
        scan_url = self.client.post("/api/scan", json={"domain": "example.com"}).get_json()["scan_url"]
        body = self.client.get(scan_url.split("example.test")[-1].replace("http://localhost", "")).get_data(as_text=True)
        self.assertIn("/badge/example.com.svg", body)

    def test_index_prefills_domain(self):
        self.assertIn('value="example.com"', self.client.get("/?domain=example.com").get_data(as_text=True))

    def test_admin_shows_mrr(self):
        import base64
        with closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db"))) as c:
            a, _ = monitor_db.create_account(c, "x@example.com", "business", "en")
            monitor_db.set_status(c, a, "ACTIVE", "I-1")
            b, _ = monitor_db.create_account(c, "y@example.com", "starter", "en")
            monitor_db.set_status(c, b, "ACTIVE", "I-2")
        auth = {"Authorization": "Basic " + base64.b64encode(b"admin:pw").decode()}
        body = self.client.get("/admin?lang=en", headers=auth).get_data(as_text=True)
        self.assertIn("€128.00", body)  # plans are 29 € + 99 €
        self.assertIn("y@example.com", body)


class AnalyticsTest(unittest.TestCase):
    def setUp(self):
        from werkzeug.security import generate_password_hash
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com",
             "ADMIN_PASSWORD_HASH": generate_password_hash("pw")},
            scanner=lambda raw: result_for(quantum_vuln_scanner.normalize_domain(raw)), paypal=None, mailer=FakeMailer())
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_tracks_humans_sources_and_skips_private_pages(self):
        self.app.testing = False
        browser = {"User-Agent": "Mozilla/5.0 Firefox/140"}
        view(self.client, "/", dict(browser, Referer="https://news.ycombinator.com/item?id=1"))
        view(self.client, "/guides", dict(browser, Referer="https://ather-quantum.com/"))
        view(self.client, "/", {"User-Agent": "Mozilla/5.0 (compatible; bingbot/2.0)"})
        self.client.get("/monitoring", headers=browser)  # HTML بلا JavaScript: لا يُحسب
        self.client.get("/robots.txt", headers=browser)
        view(self.client, "/admin", browser)
        import base64
        auth = {"Authorization": "Basic " + base64.b64encode(b"admin:pw").decode()}
        body = self.client.get("/admin?lang=en", headers=auth).get_data(as_text=True)
        self.assertIn("news.ycombinator.com", body)
        with closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db"))) as c:
            rows = c.execute("SELECT path, referrer, is_bot FROM pageviews ORDER BY rowid").fetchall()
        self.assertEqual([tuple(r) for r in rows],
                         [("/", "news.ycombinator.com", 0), ("/guides", "(internal)", 0), ("/", "(direct)", 1)])


class AdminExclusionAndSeoTest(unittest.TestCase):
    def setUp(self):
        import base64
        from werkzeug.security import generate_password_hash
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com",
             "ADMIN_PASSWORD_HASH": generate_password_hash("pw"), "HASH_SALT": "salt"},
            scanner=lambda raw: result_for(quantum_vuln_scanner.normalize_domain(raw)), paypal=None, mailer=FakeMailer())
        self.auth = {"Authorization": "Basic " + base64.b64encode(b"admin:pw").decode()}
        self.browser = {"User-Agent": "Mozilla/5.0 Firefox/140"}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def db(self):
        return closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db")))

    def test_admin_cookie_excludes_visits_and_scans(self):
        admin = self.app.test_client()
        r = admin.get("/admin", headers=self.auth)
        cookie = r.headers["Set-Cookie"]
        self.assertIn("qa_admin=", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("Max-Age=31536000", cookie)
        view(admin, "/", self.browser)
        view(admin, "/monitoring", self.browser)
        admin.post("/api/scan", json={"domain": "example.com"})
        visitor = self.app.test_client()
        visitor.environ_base["REMOTE_ADDR"] = "198.51.100.20"  # زائر من اتصال آخر (اتصال المالك يُعدّ اختباراً 24 ساعة)
        view(visitor, "/", self.browser)
        visitor.post("/api/scan", json={"domain": "example.org"})
        with self.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM pageviews").fetchone()[0], 1)
            self.assertEqual(sales_db.stats(c)["scans"], 1)
            self.assertEqual(c.execute("SELECT is_test FROM scans WHERE domain = 'example.com'").fetchone()[0], 1)
        body = admin.get("/admin?lang=en", headers=self.auth).get_data(as_text=True)
        self.assertIn("excluded from all statistics", body)

    def test_cross_site_beacon_is_ignored(self):
        client = self.app.test_client()
        client.post("/api/pv", data='{"path": "/"}', headers=dict(self.browser, **{"Sec-Fetch-Site": "cross-site"}))
        client.post("/api/pv", data="not json", headers=self.browser)
        with self.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM pageviews").fetchone()[0], 0)

    def test_forged_cookie_is_ignored(self):
        client = self.app.test_client()
        client.set_cookie("qa_admin", "forged")
        view(client, "/", self.browser)
        with self.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM pageviews").fetchone()[0], 1)

    def test_migration_marks_existing_rows_as_tests(self):
        import sqlite3
        path = os.path.join(self.tmp, "old.db")
        old = sqlite3.connect(path)
        old.executescript(sales_db.SCHEMA)
        old.execute("INSERT INTO scans (id, report_token, domain, grade, result_json, client_hash) VALUES ('s','t','a.com','A','{}','h')")
        old.commit(); old.close()
        with closing(sales_db.connect(path)) as c:
            self.assertEqual(c.execute("SELECT is_test FROM scans").fetchone()[0], 1)
            self.assertEqual(sales_db.stats(c)["scans"], 0)

    def test_hreflang_on_pages(self):
        body = self.app.test_client().get("/guides?lang=ar").get_data(as_text=True)
        for lang in ("en", "ar", "x-default"):
            self.assertIn(f'hreflang="{lang}"', body)
        self.assertIn('hreflang="x-default" href="https://ather-quantum.com/guides?lang=en"', body)

    def test_legal_pages_in_both_languages_with_placeholders(self):
        client = self.app.test_client()
        for slug in ("impressum", "datenschutz", "agb"):
            for lang in ("de", "en"):
                r = client.get(f"/{slug}?lang={lang}")
                self.assertEqual(r.status_code, 200, (slug, lang))
                body = r.get_data(as_text=True)
                self.assertIn("Omer Alsaloum", body)
                if slug == "impressum":  # Impressum مكتمل: لا خانات فارغة
                    self.assertNotIn('class="placeholder"', body)
                self.assertIn(f'<html lang="{lang}" dir="ltr">', body)
                self.assertIn('hreflang="de"', body)
        # Legal links follow the visitor's language (Omar, 2026-11-14): en -> English version; ar -> the binding
        # German text with an Arabic note (no Arabic legal text exists, none is invented).
        home_en = client.get("/?lang=en").get_data(as_text=True)
        home_ar = client.get("/?lang=ar").get_data(as_text=True)
        for slug in ("impressum", "datenschutz", "agb"):
            self.assertIn(f"/{slug}?lang=en", home_en)
            self.assertIn(f"/{slug}?lang=ar", home_ar)
            page = client.get(f"/{slug}?lang=ar").get_data(as_text=True)
            self.assertIn('<html lang="de" dir="ltr">', page)
            self.assertIn("النص الملزم قانونياً هو النسخة الألمانية", page)
            self.assertIn(f'rel="canonical" href="https://ather-quantum.com/{slug}?lang=de"', page)
        self.assertNotIn("النسخة الألمانية", client.get("/agb?lang=en").get_data(as_text=True))

    def test_sitemap_has_xhtml_alternates(self):
        import xml.dom.minidom
        client = self.app.test_client()
        index = client.get("/sitemap.xml").get_data(as_text=True)
        xml.dom.minidom.parseString(index)
        self.assertIn("<sitemapindex", index)
        self.assertIn("https://ather-quantum.com/sitemap-pages.xml", index)
        self.assertIn("https://ather-quantum.com/sitemap-sites-1.xml", index)
        body = client.get("/sitemap-pages.xml").get_data(as_text=True)
        xml.dom.minidom.parseString(body)
        self.assertIn('xmlns:xhtml="http://www.w3.org/1999/xhtml"', body)
        self.assertIn('<xhtml:link rel="alternate" hreflang="x-default" href="https://ather-quantum.com/guides?lang=en"/>', body)
        self.assertIn("https://ather-quantum.com/impressum?lang=de", body)
        # Validate canonical URLs and reciprocal hreflang targets instead of
        # freezing the count of pages in a published, data-driven sitemap.
        locs = re.findall(r"<loc>([^<]+)</loc>", body)
        self.assertEqual(len(locs), len(set(locs)))
        from xml.etree import ElementTree as ET
        tree = ET.fromstring(body)
        sm = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        xhtml = "{http://www.w3.org/1999/xhtml}"
        hreflangs = {
            entry.findtext(f"{sm}loc"): {link.attrib["hreflang"]: link.attrib["href"]
                                      for link in entry.findall(f"{xhtml}link")}
            for entry in tree.findall(f"{sm}url")
        }
        for loc, alternatives in hreflangs.items():
            self.assertIn(loc, alternatives.values())
            self.assertIn("x-default", alternatives)
            for alternative in alternatives.values():
                self.assertEqual(hreflangs[alternative], alternatives)
        partners_url = "https://ather-quantum.com/partners"
        self.assertEqual(set(hreflangs[partners_url + "?lang=ar"]), {"ar", "en", "x-default"})
        self.assertIn("https://ather-quantum.com/partners/msp-offer?lang=en", body)
        self.assertIn("https://ather-quantum.com/partners/msp-offer?lang=ar", body)
        self.assertIn("https://ather-quantum.com/partners/msp-offer?lang=de", body)
        self.assertIn("https://ather-quantum.com/vs-censys?lang=en", body)
        self.assertIn("https://ather-quantum.com/vs-securitytrails?lang=de", body)
        self.assertIn("<loc>https://ather-quantum.com/index</loc>", body)
        self.assertIn("<loc>https://ather-quantum.com/pricing</loc>", body)
        self.assertIn("https://ather-quantum.com/compare?lang=en", body)
        import quantum_saas_app
        sites_xml = client.get("/sitemap-sites-1.xml").get_data(as_text=True)
        xml.dom.minidom.parseString(sites_xml)
        import search_indexing
        with self.app.test_request_context():  # same policy as the page: weekly rank/sector first, else study rank
            indexable = [s for s in quantum_saas_app.study_data()["sites"]
                         if quantum_saas_app.site_is_indexable(s["domain"])]  # infrastructure hosts left out
        self.assertLess(len(indexable), len(quantum_saas_app.study_data()["sites"]))
        self.assertEqual(sites_xml.count("<url>"), 2 * len(indexable))
        self.assertIn("https://ather-quantum.com/site/amazon.com?lang=en", sites_xml)
        self.assertEqual(client.get("/sitemap-sites-2.xml").status_code, 404)

    def test_robots_points_to_sitemap(self):
        self.assertIn("Sitemap: https://ather-quantum.com/sitemap.xml",
                      self.app.test_client().get("/robots.txt").get_data(as_text=True))


class ConsentTest(unittest.TestCase):
    def setUp(self):
        from tests.test_app import FakePayPal as OrdersPayPal
        self.tmp = tempfile.mkdtemp()
        paypal = OrdersPayPal()
        paypal.subscriptions = {}
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PAYPAL_CLIENT_ID": "cid", **PLAN_IDS},
            scanner=lambda raw: result_for(quantum_vuln_scanner.normalize_domain(raw)), paypal=paypal, mailer=FakeMailer())
        self.client = self.app.test_client()
        self.scan_id = self.client.post("/api/scan", json={"domain": "example.com"}).get_json()["scan_id"]

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_report_order_requires_consent_and_stores_it(self):
        for body in ({"scan_id": self.scan_id}, {"scan_id": self.scan_id, "consent": "yes"}):
            r = self.client.post("/api/paypal/orders", json=body)
            self.assertEqual((r.status_code, r.get_json()["error"]), (400, "consent_required"))
        r = self.client.post("/api/paypal/orders", json={"scan_id": self.scan_id, "consent": True})
        self.assertEqual(r.status_code, 201)
        with closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db"))) as c:
            self.assertRegex(sales_db.get_order(c, r.get_json()["id"])["consent_at"], r"^\d{4}-\d\d-\d\dT")

    def test_agent_order_requires_consent_flag(self):
        r = self.client.post("/api/v1/orders", json={"scan_id": self.scan_id})
        self.assertEqual(r.status_code, 400)
        self.assertIn("consent_immediate_delivery", r.get_json()["message"])

    def test_subscription_signup_requires_consent(self):
        for box in ("company_buyer", "agb_consent", "contact_consent"):
            r = self.client.post("/api/monitor/signup", json=company(email="a@example.com", plan="starter", **{box: False}))
            self.assertEqual((r.status_code, r.get_json()["error"]), (400, "consent_required"))

    def test_pages_show_consent_checkbox(self):
        scan_page = self.client.get(f"/scan/{self.scan_id}?lang=en").get_data(as_text=True)
        self.assertIn('id="consent"', scan_page)
        self.assertIn("lose my right of withdrawal", scan_page)
        monitoring = self.client.get("/monitoring?lang=ar").get_data(as_text=True)
        for box in ('name="sub_consent"', 'id="sub-company-form"'):  # light checkout: one combined consent box
            self.assertIn(box, monitoring)


class OrdersUtmScanBoxGermanTest(unittest.TestCase):
    def setUp(self):
        import base64
        from werkzeug.security import generate_password_hash
        from tests.test_app import FakePayPal as OrdersPayPal
        self.tmp = tempfile.mkdtemp()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://ather-quantum.com", "HASH_SALT": "salt",
             "ADMIN_PASSWORD_HASH": generate_password_hash("pw"), "PAYPAL_CLIENT_ID": "cid", **PLAN_IDS},
            scanner=lambda raw: result_for(quantum_vuln_scanner.normalize_domain(raw)), paypal=OrdersPayPal(),
            mailer=FakeMailer())
        self.auth = {"Authorization": "Basic " + base64.b64encode(b"admin:pw").decode()}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def db(self):
        return closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db")))

    # البند 2
    def test_admin_orders_are_tests_and_old_created_orders_are_incomplete(self):
        admin, visitor = self.app.test_client(), self.app.test_client()
        visitor.environ_base["REMOTE_ADDR"] = "198.51.100.20"  # زائر من اتصال آخر
        admin.get("/admin", headers=self.auth)
        scan_id = visitor.post("/api/scan", json={"domain": "example.com"}).get_json()["scan_id"]
        admin_order = admin.post("/api/paypal/orders", json={"scan_id": scan_id, "consent": True}).get_json()["id"]
        scan2 = visitor.post("/api/scan", json={"domain": "example.org"}).get_json()["scan_id"]
        real_order = visitor.post("/api/paypal/orders", json={"scan_id": scan2, "consent": True}).get_json()["id"]
        with self.db() as c:
            self.assertEqual(sales_db.get_order(c, admin_order)["is_test"], 1)
            self.assertEqual(sales_db.get_order(c, real_order)["is_test"], 0)
            self.assertEqual(sales_db.stats(c)["incomplete_orders"], 0)  # عمره دقائق فقط
            with c:
                c.execute("UPDATE orders SET created_at = '2020-01-01T00:00:00Z'")
            stats = sales_db.stats(c)
            self.assertEqual(stats["incomplete_orders"], 1)  # طلب المدير لا يُحسب
            statuses = {o["order_id"]: o["display_status"] for o in sales_db.recent_orders(c)}
            self.assertEqual(statuses[real_order], "INCOMPLETE")
        body = admin.get("/admin?lang=en", headers=self.auth).get_data(as_text=True)
        self.assertIn("Incomplete orders", body)
        self.assertIn("Incomplete", body)

    # البند 4
    def test_utm_source_is_recorded_as_source(self):
        self.app.testing = False
        client = self.app.test_client()
        view(client, "/study/top-1000-post-quantum-tls?lang=en&utm_source=LinkedIn",
             {"User-Agent": "Mozilla/5.0 Firefox/140", "Referer": "https://www.linkedin.com/feed/"})
        view(client, "/?utm_source=<script>", {"User-Agent": "Mozilla/5.0 Firefox/140"})
        with self.db() as c:
            sources = [r[0] for r in c.execute("SELECT referrer FROM pageviews ORDER BY rowid")]
        self.assertEqual(sources, ["utm:linkedin", "utm:script"])
        body = self.app.test_client().get("/admin?lang=en", headers=self.auth).get_data(as_text=True)
        self.assertIn("<td>LinkedIn</td><td>1</td>", body)  # utm:linkedin يُعرض ضمن LinkedIn
        self.assertNotIn("utm:linkedin", body)

    def test_linkedin_sources_merged_without_double_counting(self):
        self.app.testing = False
        ff = {"User-Agent": "Mozilla/5.0 Firefox/140"}
        client = self.app.test_client()
        view(client, "/?lang=en&utm_source=linkedin", ff)
        view(client, "/study/top-1000-post-quantum-tls?lang=en", {**ff, "Referer": "https://www.linkedin.com/"})
        view(self.app.test_client(), "/?utm_source=linkedi", {"User-Agent": "Mozilla/5.0 Safari/2", "Referer": "https://lnkd.in/abc"})
        view(self.app.test_client(), "/", {"User-Agent": "Mozilla/5.0 Chrome/3", "Referer": "https://linkedin.com/feed"})
        with self.db() as c:
            refs = {r["referrer"]: r["visitors"] for r in analytics_db.summary(c, "2000-01-01")["referrers"]}
        self.assertEqual(refs.get("LinkedIn"), 3)  # ثلاثة زوار، الأول بصيغتين يُحسب مرة
        self.assertFalse([k for k in refs if "linked" in k.lower() and k != "LinkedIn"])

    # البند 5
    def test_scan_box_on_guides_and_study(self):
        client = self.app.test_client()
        pages = [f"/guides/{slug}?lang=en" for slug in guides.GUIDES] + ["/study/top-1000-post-quantum-tls?lang=ar"]
        for url in pages:
            body = client.get(url).get_data(as_text=True)
            self.assertIn('class="card scan-box"', body, url)
            self.assertIn('action="/scan?lang=', body, url)
        r = client.post("/scan?lang=en", data={"domain": "example.com"})
        self.assertEqual(r.status_code, 303)
        self.assertIn("/scan/", r.headers["Location"])

    # البند 6
    def test_german_pages_switcher_and_hreflang(self):
        client = self.app.test_client()
        for url, text in [("/?lang=de", "Prüfen Sie die Domain Ihres Unternehmens"), ("/monitoring?lang=de", "Für Unternehmen"),
                          ("/study/top-1000-post-quantum-tls?lang=de", "Methodik")]:
            body = client.get(url).get_data(as_text=True)
            self.assertIn('<html lang="de" dir="ltr">', body, url)
            self.assertIn(text, body, url)
            self.assertIn('hreflang="de"', body, url)
            self.assertIn(">English</a>", body, url)
            self.assertIn(">العربية</a>", body, url)
        # صفحة بلا نسخة ألمانية: ?lang=de يُحوَّل إلى الإنجليزية ولا يُعرض الألماني في المبدّل
        response = client.get("/guides?lang=de", follow_redirects=False)
        self.assertEqual(response.status_code, 301)
        self.assertIn("lang=en", response.headers.get("Location", ""))
        body = client.get("/guides?lang=en").get_data(as_text=True)
        self.assertIn('<html lang="en"', body)
        self.assertNotIn('hreflang="de"', body)
        self.assertNotIn(">Deutsch</a>", body)
        self.assertIn(">Deutsch</a>", client.get("/?lang=en").get_data(as_text=True))
        sitemap = client.get("/sitemap-pages.xml").get_data(as_text=True)
        self.assertIn("<loc>https://ather-quantum.com/study/top-1000-post-quantum-tls?lang=de</loc>", sitemap)
        self.assertIn('hreflang="de" href="https://ather-quantum.com/monitoring?lang=de"', sitemap)
        self.assertNotIn("guides?lang=de", sitemap)

    def test_german_form_error_is_german(self):
        client = self.app.test_client()
        app = quantum_saas_app.create_app({"TESTING": True, "DATA_DIR": self.tmp},
                                          scanner=quantum_vuln_scanner.scan, paypal=None, mailer=FakeMailer())
        body = app.test_client().post("/scan?lang=de", data={"domain": "localhost"}).get_data(as_text=True)
        self.assertIn("öffentliche", body)
