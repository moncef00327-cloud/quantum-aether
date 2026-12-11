"""Public Telegram scan bot: webhook auth, command handling, scan reply (2026-12-11)."""
import copy
import tempfile
import unittest
from unittest.mock import Mock

import quantum_saas_app
import telegram_bot
from tests.test_app import RESULT

SECRET = "test-webhook-secret"
TOKEN = "123:test-token"


class TelegramBotUnitTests(unittest.TestCase):
    def test_extract_domain(self):
        self.assertEqual(telegram_bot.extract_domain("example.com"), "example.com")
        self.assertEqual(telegram_bot.extract_domain("  https://Sub.Example.CO.uk/path?x=1 "), "sub.example.co.uk")
        self.assertEqual(telegram_bot.extract_domain("/scan iana.org"), "iana.org")
        self.assertEqual(telegram_bot.extract_domain("check mail@example.org please"), "example.org")
        self.assertIsNone(telegram_bot.extract_domain("hello there"))
        self.assertIsNone(telegram_bot.extract_domain(""))

    def test_detect_lang(self):
        self.assertEqual(telegram_bot.detect_lang({"from": {"language_code": "ar"}}), "ar")
        self.assertEqual(telegram_bot.detect_lang({"from": {"language_code": "de-DE"}}), "de")
        self.assertEqual(telegram_bot.detect_lang({"from": {"language_code": "en-US"}}), "en")
        self.assertEqual(telegram_bot.detect_lang({}), "en")

    def test_format_reply_grade_a_is_safe(self):
        summary = {"grade": "A", "domain": "safe.example", "tls_version": "TLS 1.3",
                   "key_exchange_group": "X25519MLKEM768", "scan_url": "https://ather-quantum.com/scan/abc"}
        for lang in ("en", "de", "ar"):
            msg = telegram_bot.format_reply(summary, lang)
            self.assertIn("safe.example", msg)
            self.assertIn("https://ather-quantum.com/scan/abc", msg)
            self.assertIn("HNDL", msg)  # the acronym appears in all three languages
            self.assertNotIn("$49", msg)  # no upsell when already post-quantum

    def test_format_reply_grade_b_has_next_step(self):
        summary = {"grade": "B", "domain": "weak.example", "tls_version": "TLS 1.3",
                   "key_exchange_group": "x25519", "scan_url": "https://ather-quantum.com/scan/xyz"}
        msg = telegram_bot.format_reply(summary, "en")
        self.assertIn("Grade B", msg)
        self.assertIn("$49", msg)
        self.assertIn("490", msg)


class TelegramBotWebhookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.scanner = Mock(return_value=copy.deepcopy(RESULT))
        self.app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "PUBLIC_URL": "https://ather-quantum.com",
             "SCANS_PER_HOUR": 1, "GLOBAL_SCANS_PER_HOUR": 2,
             "TELEGRAM_BOT_TOKEN": TOKEN, "TELEGRAM_WEBHOOK_SECRET": SECRET},
            scanner=self.scanner)
        self.client = self.app.test_client()
        self.sent = []
        self._orig_send = telegram_bot.send_message
        telegram_bot.send_message = lambda token, chat_id, text, **kw: (self.sent.append((chat_id, text)) or 1)

    def tearDown(self):
        telegram_bot.send_message = self._orig_send
        self.tmp.cleanup()

    def post(self, update, secret=SECRET, header=SECRET):
        headers = {"X-Telegram-Bot-Api-Secret-Token": header} if header is not None else {}
        return self.client.post(f"/hooks/telegram/{secret}", json=update, headers=headers)

    def msg(self, text, lang="en", chat_id=555):
        return {"message": {"chat": {"id": chat_id}, "from": {"language_code": lang}, "text": text}}

    def test_bad_path_secret_rejected(self):
        r = self.post(self.msg("example.com"), secret="wrong")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(self.sent, [])

    def test_bad_header_secret_rejected(self):
        r = self.post(self.msg("example.com"), header="wrong")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(self.sent, [])

    def test_start_sends_welcome(self):
        r = self.post(self.msg("/start", lang="ar"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("Quantum Aether", self.sent[0][1])
        self.scanner.assert_not_called()

    def test_start_payload_is_recorded(self):
        self.post(self.msg("/start web_scanbox", chat_id=909))
        with self.app.app_context():
            row = quantum_saas_app.db().execute(
                "SELECT payload FROM telegram_starts WHERE chat_id='909'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "web_scanbox")

    def test_non_domain_asks_for_domain(self):
        self.post(self.msg("hello"))
        self.assertEqual(len(self.sent), 1)
        self.scanner.assert_not_called()

    def test_domain_scans_and_replies(self):
        r = self.post(self.msg("example.com"))
        self.assertEqual(r.status_code, 200)
        self.scanner.assert_called_once_with("example.com")
        self.assertEqual(len(self.sent), 1)
        chat_id, text = self.sent[0]
        self.assertEqual(chat_id, 555)
        self.assertIn("example.com", text)
        self.assertIn("/scan/", text)  # signed-receipt / report link

    def test_per_chat_rate_limit(self):
        telegram_bot.PER_CHAT_HOURLY = 2
        try:
            for _ in range(2):
                self.post(self.msg("example.com", chat_id=777))
            # 3rd scan in the same chat is rate-limited (no new scanner call)
            self.scanner.reset_mock()
            self.post(self.msg("example.com", chat_id=777))
            self.scanner.assert_not_called()
        finally:
            telegram_bot.PER_CHAT_HOURLY = 12

    def test_monitor_command_parse(self):
        self.assertEqual(telegram_bot.monitor_command("/monitor example.com"), ("monitor", "example.com"))
        self.assertEqual(telegram_bot.monitor_command("/unmonitor example.com"), ("unmonitor", "example.com"))
        self.assertEqual(telegram_bot.monitor_command("/list"), ("list", None))
        self.assertEqual(telegram_bot.monitor_command("example.com"), (None, None))

    def test_monitor_add_list_remove(self):
        # /monitor runs a baseline scan and stores an active monitor
        self.post(self.msg("/monitor example.com", chat_id=4242))
        self.scanner.assert_called_once_with("example.com")
        with self.app.app_context():
            rows = telegram_bot.list_monitors(quantum_saas_app.db(), 4242)
        self.assertEqual(rows, [("example.com", "B")])  # RESULT grade is B
        self.assertTrue(any("example.com" in t for _, t in self.sent))
        # /list reflects it
        self.sent.clear()
        self.post(self.msg("/list", chat_id=4242))
        self.assertIn("example.com", self.sent[-1][1])
        # /unmonitor deactivates it
        self.post(self.msg("/unmonitor example.com", chat_id=4242))
        with self.app.app_context():
            self.assertEqual(telegram_bot.list_monitors(quantum_saas_app.db(), 4242), [])

    def test_admin_page_gated_without_password(self):
        # no ADMIN_PASSWORD_HASH configured and no admin cookie -> 404 (hidden)
        r = self.client.get("/admin/telegram")
        self.assertEqual(r.status_code, 404)

    def test_inert_without_token(self):
        app = quantum_saas_app.create_app(
            {"TESTING": True, "DATA_DIR": self.tmp.name, "PUBLIC_URL": "https://ather-quantum.com",
             "TELEGRAM_BOT_TOKEN": "", "TELEGRAM_WEBHOOK_SECRET": ""},
            scanner=self.scanner)
        r = app.test_client().post("/hooks/telegram/anything", json=self.msg("example.com"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json().get("ignored"), "not_configured")


if __name__ == "__main__":
    unittest.main()
