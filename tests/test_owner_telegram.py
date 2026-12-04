"""Tests for owner_telegram.py (chunking, pause file, env guard, non-blocking send)."""
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

import owner_telegram


class OwnerTelegramTests(unittest.TestCase):
    def test_split_chunks_respects_limit(self):
        long_text = "\n".join(f"line {i} " + ("x" * 80) for i in range(60))
        chunks = owner_telegram._split_chunks(long_text, limit=1000)
        self.assertGreater(len(chunks), 2)
        for c in chunks:
            self.assertLessEqual(len(c), 1000)

    def test_pause_file_blocks_send(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "telegram_alerts.paused")
            open(p, "w").close()
            mock_post = Mock()
            with patch.dict(os.environ, {"TG_BOT_TOKEN": "tok", "TG_CHAT_ID": "123"}):
                ids = owner_telegram.send_sync("hello", pause_file=p, post_fn=mock_post)
            self.assertEqual(ids, [])
            mock_post.assert_not_called()

    def test_send_sync_posts_json_without_preview(self):
        resp = Mock(ok=True, status_code=200)
        resp.json.return_value = {"ok": True, "result": {"message_id": 777}}
        mock_post = Mock(return_value=resp)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "not_paused")
            with patch.dict(os.environ, {"TG_BOT_TOKEN": "tok", "TG_CHAT_ID": "123"}):
                ids = owner_telegram.send_sync("hello alert", pause_file=p, post_fn=mock_post)
        self.assertEqual(ids, [777])
        args, kwargs = mock_post.call_args
        self.assertIn("api.telegram.org/bottok/sendMessage", args[0])
        self.assertEqual(kwargs["json"]["chat_id"], "123")
        self.assertEqual(kwargs["json"]["text"], "hello alert")
        self.assertTrue(kwargs["json"]["disable_web_page_preview"])

    def test_notify_async_skips_when_is_test(self):
        with patch.dict(os.environ, {"TG_BOT_TOKEN": "tok", "TG_CHAT_ID": "123"}):
            self.assertFalse(owner_telegram.notify_async("test", is_test=True))

    def test_inbound_telegram_filter_and_notice(self):
        import inbound_mail

        human_row = {
            "is_test": 0,
            "from_addr": "Brigitte Rumpold <office@authenta.at>",
            "to_addr": "sales@ather-quantum.com",
            "subject": "Re: Ihre Domain authenta.at, P-256-Befund",
        }
        self.assertTrue(inbound_mail.should_notify_telegram(human_row, "Ja, bitte schicken Sie den Einseiter."))
        msg = inbound_mail.telegram_notice(human_row, "Ja, bitte schicken Sie den Einseiter.\n> old quote")
        self.assertIn("office@authenta.at", msg)
        self.assertIn("Ja, bitte schicken Sie den Einseiter.", msg)
        self.assertNotIn("old quote", msg)

        # Noise must be skipped
        self.assertFalse(inbound_mail.should_notify_telegram({**human_row, "is_test": 1}, "hi"))
        self.assertFalse(inbound_mail.should_notify_telegram({**human_row, "to_addr": "dmarc@mail.ather-quantum.com"}, "xml"))
        self.assertFalse(inbound_mail.should_notify_telegram({**human_row, "from_addr": "noreply@example.at"}, "hi"))
        self.assertFalse(inbound_mail.should_notify_telegram({**human_row, "subject": "Out of Office: Re: test"}, "away"))
        self.assertFalse(inbound_mail.should_notify_telegram(human_row, "Bitte abmelden"))


if __name__ == "__main__":
    unittest.main()
