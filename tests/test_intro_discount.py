"""80% first-month discount (2026-12-05): intro PayPal plans with a TRIAL cycle (5.80/19.80 EUR) are offered to new EUR
subscribers when configured; activation accepts them; pages and machine-readable pricing say it honestly."""
import json
import os
import shutil
import tempfile
import unittest
from contextlib import closing

import company_billing
import quantum_saas_app
import sales_db
from tests.test_monitor import COMPANY, PLAN_IDS, FakeMailer, FakePayPal, FakeScanner

EUR_IDS = {"PAYPAL_PLAN_STARTER_EUR": "P-STARTER-EUR", "PAYPAL_PLAN_BUSINESS_EUR": "P-BUSINESS-EUR"}
INTRO_IDS = {"PAYPAL_PLAN_STARTER_EUR_INTRO": "P-STARTER-INTRO", "PAYPAL_PLAN_BUSINESS_EUR_INTRO": "P-BUSINESS-INTRO"}


class IntroDiscountTest(unittest.TestCase):
    def setUp(self, intro=True):
        self.tmp = tempfile.mkdtemp()
        self.paypal = FakePayPal()
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp, "PUBLIC_URL": "https://example.test", "PAYPAL_CLIENT_ID": "cid",
             "OWNER_EMAIL": "owner@example.com", **PLAN_IDS, **EUR_IDS, **INTRO_IDS},
            scanner=FakeScanner(), paypal=self.paypal, mailer=FakeMailer())
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def signup(self, plan="starter"):
        return self.client.post("/api/monitor/signup", json=dict(COMPANY, email="ops@example.com", plan=plan))

    def activate(self, account_id, plan_id):
        sub_id = f"I-{account_id}"
        self.paypal.subscriptions[sub_id] = {"id": sub_id, "status": "ACTIVE", "custom_id": account_id, "plan_id": plan_id}
        return self.client.post("/api/monitor/activate", json={"account_id": account_id, "subscription_id": sub_id})

    def test_signup_offers_intro_plan_and_activation_accepts_it(self):
        for plan, pid, amount in (("starter", "P-STARTER-INTRO", "5.80"), ("business", "P-BUSINESS-INTRO", "19.80")):
            r = self.signup(plan)
            self.assertEqual(r.status_code, 201)
            self.assertEqual(r.get_json()["plan_id"], pid)
            account_id = r.get_json()["account_id"]
            with closing(sales_db.connect(os.path.join(self.tmp, "quantum_saas.db"))) as c:
                self.assertEqual(company_billing.get(c, "subscription", account_id)["amount"], amount)
            self.assertEqual(self.activate(account_id, pid).status_code, 200)

    def test_intro_signup_rejects_other_plan(self):
        account_id = self.signup("starter").get_json()["account_id"]
        self.assertEqual(self.activate(account_id, "P-BUSINESS-INTRO").status_code, 402)

    def test_pages_show_discount_honestly(self):
        for lang, needle in (("en", "80% off your first month: 5.80 € instead of 29 €, then 29 €/month, cancel any time."),
                             ("ar", "خصم 80% على أول شهر: \u20665.80 €\u2069 بدل \u206629 €\u2069، بعدها \u206629 €\u2069/شهر، إلغاء في أي وقت.")):
            mon = self.client.get(f"/monitoring?lang={lang}").get_data(as_text=True)
            self.assertIn(needle, mon)
            self.assertIn(needle, self.client.get(f"/pricing?lang={lang}").get_data(as_text=True))
            sid = self.client.post("/api/scan", json={"domain": "acme.org"}).get_json()["scan_id"]
            page = self.client.get(f"/scan/{sid}?lang={lang}").get_data(as_text=True)
            self.assertIn(needle, page)
            self.assertIn("scan-more-options", page)
            for bad in ("ounding", "first subscriber", "seat left", "أول مشترك", "أوّل مشترك", "مقعد"):
                self.assertNotIn(bad, mon + page)
        self.assertIn("Start daily monitoring — 80% off first month", self.client.get(f"/scan/{sid}?lang=en").get_data(as_text=True))

    def test_machine_readable_pricing(self):
        llms = self.client.get("/llms.txt").get_data(as_text=True)
        self.assertIn("80% off the first month", llms)
        mon = self.client.get("/monitoring?lang=en").get_data(as_text=True)
        self.assertIn("first month 5.80 EUR (80% off)", mon)


if __name__ == "__main__":
    unittest.main()
