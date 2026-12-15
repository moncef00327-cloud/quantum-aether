import datetime as dt
import os
import tempfile
import unittest

import monitor
import monitor_db
import monitor_job
import quantum_saas_app


class FakeMailer:
    def __init__(self):
        self.enabled = True
        self.sent = []

    def send(self, to, subject, body, **_kw):
        self.sent.append((to, subject, body))
        return True


class OpenTrial14DayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.orig_limit = quantum_saas_app.FREE_TRIAL_LIMIT
        self.orig_intro = os.environ.get("QS_MONITOR_INTRO_OFFER")
        quantum_saas_app.FREE_TRIAL_LIMIT = 0
        os.environ["QS_MONITOR_INTRO_OFFER"] = "0"
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "TRUSTED_PROXIES": 0, "OWNER_EMAIL": ""},
        )
        self.mailer = FakeMailer()
        self.app.extensions["mailer"] = self.mailer
        self.client = self.app.test_client()

    def tearDown(self):
        quantum_saas_app.FREE_TRIAL_LIMIT = self.orig_limit
        if self.orig_intro is None:
            os.environ.pop("QS_MONITOR_INTRO_OFFER", None)
        else:
            os.environ["QS_MONITOR_INTRO_OFFER"] = self.orig_intro
        self.tmp.cleanup()

    def test_starter_and_business_trials_limits_and_duplicate_domain(self):
        # 1) Starter trial (up to 10 domains)
        r1 = self.client.post("/monitoring/trial?lang=en", data={
            "email": "sec@alpha-corp.org", "domain": "alpha-corp.org", "plan": "starter", "consent": "1",
        })
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(len(self.mailer.sent), 1)
        self.assertIn("Quantum Aether Team", self.mailer.sent[0][2])
        self.assertIn("10 domains", self.mailer.sent[0][2])

        # Duplicate domain with a second work email must be rejected
        r_dup = self.client.post("/monitoring/trial?lang=en", data={
            "email": "other@alpha-corp.org", "domain": "alpha-corp.org", "plan": "starter", "consent": "1",
        })
        self.assertEqual(r_dup.status_code, 409)

        # 2) Business trial (up to 100 domains)
        r2 = self.client.post("/monitoring/trial?lang=en", data={
            "email": "sec@beta-corp.org", "domain": "beta-corp.org", "plan": "business", "consent": "1",
        })
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(len(self.mailer.sent), 2)
        self.assertIn("100 domains", self.mailer.sent[1][2])

        # Verify DB domain limits and exceeding rejection
        with self.app.app_context():
            conn = quantum_saas_app.db()
            a1 = monitor_db.accounts_for_login(conn, "sec@alpha-corp.org")[0]
            a2 = monitor_db.accounts_for_login(conn, "sec@beta-corp.org")[0]
            self.assertEqual(monitor.domain_limit(a1), 10)
            self.assertEqual(monitor.domain_limit(a2), 100)
            for i in range(2, 11):
                monitor_db.add_domain(conn, a1["id"], f"s{i}.alpha-corp.org")
            self.assertEqual(len(monitor_db.list_domains(conn, a1["id"])), 10)
            # 11th domain via dashboard add route must be rejected
            # Rotate token to a known value to hit dashboard add endpoint
            monitor_db.set_token(conn, a1["id"], "tok-starter")
            for i in range(2, 101):
                monitor_db.add_domain(conn, a2["id"], f"b{i}.beta-corp.org")
            self.assertEqual(len(monitor_db.list_domains(conn, a2["id"])), 100)
            monitor_db.set_token(conn, a2["id"], "tok-business")

        add_11 = self.client.post("/monitoring/dashboard/tok-starter/domains", data={"domain": "s11.alpha-corp.org"})
        self.assertNotEqual(add_11.status_code, 200)
        add_101 = self.client.post("/monitoring/dashboard/tok-business/domains", data={"domain": "b101.beta-corp.org"})
        self.assertNotEqual(add_101.status_code, 200)

        # Verify no card prompt on trial page
        mon_html = self.client.get("/monitoring?lang=en").get_data(as_text=True)
        self.assertIn("14-day trial", mon_html)
        self.assertIn("no card", mon_html.lower())
        self.assertNotIn("80% off", mon_html.lower())

    def test_day_12_reminder_and_day_14_expiry_once_only(self):
        r = self.client.post("/monitoring/trial?lang=en", data={
            "email": "sec@gamma-corp.org", "domain": "gamma-corp.org", "plan": "business", "consent": "1",
        })
        self.assertEqual(r.status_code, 200)
        self.mailer.sent.clear()

        with self.app.app_context():
            conn = quantum_saas_app.db()
            acc = monitor_db.accounts_for_login(conn, "sec@gamma-corp.org")[0]
            end_dt = dt.datetime.strptime(acc["trial_ends_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)

            # Day 12 (2 days left): reminder sent once
            day12 = end_dt - dt.timedelta(days=2)
            monitor_job.handle_trials(conn, self.mailer, now=day12)
            self.assertEqual(len(self.mailer.sent), 1)
            self.assertIn("Business", self.mailer.sent[0][2])
            self.assertIn("Quantum Aether Team", self.mailer.sent[0][2])
            self.assertIn("https://ather-quantum.com/monitoring?plan=business&lang=en#subscribe", self.mailer.sent[0][2])

            # Running again on Day 12/13 must NOT send a duplicate reminder
            monitor_job.handle_trials(conn, self.mailer, now=day12 + dt.timedelta(hours=12))
            self.assertEqual(len(self.mailer.sent), 1)

            # Day 14 (ended): status becomes TRIAL_ENDED, email sent once, monitoring stops
            day14 = end_dt + dt.timedelta(minutes=5)
            monitor_job.handle_trials(conn, self.mailer, now=day14)
            self.assertEqual(len(self.mailer.sent), 2)
            self.assertIn("Quantum Aether Team", self.mailer.sent[1][2])
            self.assertIn("https://ather-quantum.com/monitoring?plan=business&lang=en#subscribe", self.mailer.sent[1][2])
            acc_after = monitor_db.get_account(conn, acc["id"])
            self.assertEqual(acc_after["status"], "TRIAL_ENDED")
            self.assertFalse(monitor.is_live(acc_after))

            # Running again after Day 14 must NOT send a duplicate ended email
            monitor_job.handle_trials(conn, self.mailer, now=day14 + dt.timedelta(days=1))
            self.assertEqual(len(self.mailer.sent), 2)

    def test_honeypot_and_nxdomain_rejected(self):
        from unittest.mock import patch
        r_hp = self.client.post("/monitoring/trial?lang=en", data={
            "email": "bot@example.com", "domain": "example.com", "consent": "1", "qa_hp_check": "http://spam.invalid",
        })
        self.assertEqual(r_hp.status_code, 400)

        self.app.config["TESTING"] = False
        try:
            with patch.object(quantum_saas_app, "_domain_resolves_dns", return_value=False):
                r_nx = self.client.post("/monitoring/trial?lang=en", data={
                    "email": "bot@gmail.com", "domain": "nonexistent-faker-bot.com", "consent": "1",
                })
                self.assertEqual(r_nx.status_code, 400)
        finally:
            self.app.config["TESTING"] = True


if __name__ == "__main__":
    unittest.main()
