"""Best-effort, non-blocking Telegram owner notifications for high-value events.

Credentials live exclusively in /etc/quantum_telegram.env (TG_BOT_TOKEN, TG_CHAT_ID),
loaded into the service environment by systemd (EnvironmentFile=-/etc/quantum_telegram.env).
Pause anytime with: touch /var/lib/quantum_saas/telegram_alerts.paused
"""
from __future__ import annotations

import logging
import os
import threading

import requests

log = logging.getLogger("quantum_saas.telegram")

PAUSE_FILE = "/var/lib/quantum_saas/telegram_alerts.paused"
MAX_CHUNK = 4000


def _split_chunks(text: str, limit: int = MAX_CHUNK) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    chunks: list[str] = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    if text:
        chunks.append(text)
    return chunks


def is_paused(pause_file: str = PAUSE_FILE) -> bool:
    return bool(pause_file and os.path.exists(pause_file))


def send_sync(
    text: str,
    *,
    timeout: float = 6.0,
    pause_file: str = PAUSE_FILE,
    post_fn=None,
) -> list[int]:
    """Send text to the owner Telegram chat in <=4000-char chunks. Returns message IDs."""
    if is_paused(pause_file):
        return []
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if not token or not chat_id:
        return []
    sender = post_fn or requests.post
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    msg_ids: list[int] = []
    for chunk in _split_chunks(text):
        try:
            resp = sender(
                url,
                json={"chat_id": chat_id, "text": chunk, "disable_web_page_preview": True},
                timeout=timeout,
            )
            data = resp.json() if getattr(resp, "ok", False) else {}
            if isinstance(data, dict) and data.get("ok"):
                mid = (data.get("result") or {}).get("message_id")
                if isinstance(mid, int):
                    msg_ids.append(mid)
            else:
                log.warning("Owner Telegram alert failed (HTTP %s)", getattr(resp, "status_code", "?"))
        except Exception:
            log.warning("Owner Telegram alert request error", exc_info=True)
    return msg_ids


def notify_async(text: str, *, is_test: bool = False) -> bool:
    """Fire-and-forget daemon thread so HTTP responses and x402 settlements are never delayed."""
    if is_test or is_paused():
        return False
    if not (os.environ.get("TG_BOT_TOKEN", "").strip() and os.environ.get("TG_CHAT_ID", "").strip()):
        return False
    t = threading.Thread(target=send_sync, args=(text,), name="owner-tg-alert", daemon=True)
    t.start()
    return True
