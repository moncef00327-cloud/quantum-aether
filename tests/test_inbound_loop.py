"""The owner's notice can land in the inbound address itself: it must not trigger another notice (loop 2026-11-22)."""
import json
import sqlite3
import time
import unittest

from flask import Blueprint, Flask

import inbound_mail

SECRET = "whsec_" + "c2VjcmV0c2VjcmV0c2VjcmV0c2VjcmV0"
INBOX = "contact@mail.ather-quantum.com"


class InboundLoopTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.addCleanup(self.conn.close)
        self.sent = []
        outer = self

        class Mailer:
            def send(self, *args):
                outer.sent.append(args)
                return True

        bp = Blueprint("inbound", __name__)
        inbound_mail.register(bp, {"db": lambda: self.conn, "mailer": Mailer, "owner": lambda: INBOX,
                                   "secret": lambda: SECRET})
        app = Flask(__name__)
        app.register_blueprint(bp)
        self.client = app.test_client()

    def receive(self, sender, msg_id):
        body = json.dumps({"type": "email.received", "data": {"from": sender, "to": [INBOX], "subject": "hello"}})
        stamp = str(int(time.time()))
        headers = {"svix-id": msg_id, "svix-timestamp": stamp,
                   "svix-signature": inbound_mail.sign(SECRET, msg_id, stamp, body)}
        self.assertEqual(self.client.post("/hooks/resend/inbound", data=body, headers=headers).status_code, 200)

    def test_own_mail_is_stored_but_never_notified(self):
        for n, domain in enumerate(inbound_mail.OWN_DOMAINS):
            self.receive(f"Quantum Aether <alerts@{domain}>", f"own{n}")
        self.assertEqual(self.sent, [])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM inbound_mail").fetchone()[0], len(inbound_mail.OWN_DOMAINS))

    def test_external_mail_still_notifies_once(self):
        self.receive("Someone <someone@example.org>", "ext")
        self.assertEqual(len(self.sent), 1)


class InboundAutoReplyTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.addCleanup(self.conn.close)
        self.sent = []
        outer = self

        class Mailer:
            def send(self, to, subject, text, *args, **kwargs):
                outer.sent.append({"to": to, "subject": subject, "text": text, "kwargs": kwargs})
                return True

        bp = Blueprint("inbound_ar", __name__)
        inbound_mail.register(bp, {
            "db": lambda: self.conn,
            "mailer": Mailer,
            "owner": lambda: "owner@example.net",
            "secret": lambda: SECRET,
            "auto_reply_enabled": lambda: True,
        })
        app = Flask(__name__)
        app.register_blueprint(bp)
        self.client = app.test_client()

    def receive(self, sender, msg_id, *, to="sales@mail.ather-quantum.com", subject="Question about audit", text="", headers=None):
        data = {"from": sender, "to": [to], "subject": subject, "text": text}
        if headers is not None:
            data["headers"] = headers
        body = json.dumps({"type": "email.received", "data": data})
        stamp = str(int(time.time()))
        hdrs = {"svix-id": msg_id, "svix-timestamp": stamp,
                "svix-signature": inbound_mail.sign(SECRET, msg_id, stamp, body)}
        res = self.client.post("/hooks/resend/inbound", data=body, headers=hdrs)
        self.assertEqual(res.status_code, 200)
        return res.get_json()

    def test_auto_replies_once_with_rfc3834_headers_and_24h_cooldown(self):
        r1 = self.receive("Alice <alice@company.de>", "m1", subject="Anfrage zum NIS2-Bericht", text="Guten Tag, bitte senden Sie uns Infos.")
        self.assertTrue(r1["auto_replied"])
        self.assertEqual(len(self.sent), 2)
        ar = self.sent[0]
        self.assertEqual(ar["to"], "alice@company.de")
        self.assertIn("Guten Tag", ar["text"])
        self.assertEqual(ar["kwargs"]["message_headers"]["Auto-Submitted"], "auto-replied")
        self.assertEqual(ar["kwargs"]["message_headers"]["X-Auto-Response-Suppress"], "All")
        self.assertEqual(self.sent[1]["to"], "owner@example.net")

        # Second message within 24h from same sender must NOT trigger a second auto-reply
        self.sent.clear()
        r2 = self.receive("Alice <alice@company.de>", "m2", subject="Follow up")
        self.assertFalse(r2["auto_replied"])
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0]["to"], "owner@example.net")

    def test_skips_noreply_tickets_ooo_stop_headers_owner_and_non_business_inbox(self):
        cases = [
            ("noreply@example.org", "Hello", "", "sales@mail.ather-quantum.com", None),
            ("mailer-daemon@example.org", "Delivery failure", "", "sales@mail.ather-quantum.com", None),
            ("info@kapper.net", "[kapper.net #351968] In Bearbeitung: Bericht", "", "reply@mail.ather-quantum.com", None),
            ("sales@hostpoint.ch", "[Case-Nr.: 34092222] Hostpoint Info Ticket - NIS2", "", "reply@mail.ather-quantum.com", None),
            ("concierge@namecheap.com", "[NC-ZNJ-8958] Namecheap: public post-quantum TLS measurement", "", "reply@mail.ather-quantum.com", None),
            ("support@vendor.example", "[INC-2026-4812] Public TLS report", "", "reply@mail.ather-quantum.com", None),
            ("care@alrajhibank.com.sa", "Re: ملخّص فحص www.alrajhibank.com.sa (الدرجة B)", "", "contact@mail.ather-quantum.com", None),
            ("hello@bank.example", "Thank you for contacting Example Bank.", "", "contact@mail.ather-quantum.com", None),
            ("bob@example.org", "Automatische Antwort: Abwesend", "", "contact@mail.ather-quantum.com", None),
            ("carol@example.org", "Re: Hello", "Please unsubscribe me", "contact@mail.ather-quantum.com", None),
            ("dave@example.org", "Re: Hi", "Normal text", "contact@mail.ather-quantum.com", {"Auto-Submitted": "auto-replied"}),
            ("owner@example.net", "Self note", "", "contact@mail.ather-quantum.com", None),
            ("eve@example.org", "DMARC report", "", "dmarc@mail.ather-quantum.com", None),
        ]
        for idx, (sender, subj, txt, to_addr, hdrs) in enumerate(cases):
            self.sent.clear()
            r = self.receive(sender, f"skip{idx}", to=to_addr, subject=subj, text=txt, headers=hdrs)
            self.assertFalse(r["auto_replied"], f"should skip {sender} / {subj}")
            self.assertTrue(all(m["to"] == "owner@example.net" for m in self.sent), f"unexpected reply to {sender}")

    def test_arabic_detection_and_reply(self):
        r = self.receive("Kareem <kareem@zinad.net>", "ar1", subject="استفسار حول التقرير", text="السلام عليكم")
        self.assertTrue(r["auto_replied"])
        self.assertEqual(self.sent[0]["to"], "kareem@zinad.net")
        self.assertIn("مرحباً", self.sent[0]["text"])


if __name__ == "__main__":
    unittest.main()
