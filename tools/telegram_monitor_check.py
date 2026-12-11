#!/usr/bin/env python3
"""Daily Telegram monitoring check (2026-12-11).

Re-scans every domain a Telegram chat opted into via /monitor and sends that chat an alert
only when the grade CHANGED since last check. Runs standalone (no Flask app): reads
/var/lib/quantum_saas/quantum_saas.db directly and scans via quantum_vuln_scanner, like the
A2A workers. Credentials come from /etc/quantum-aether/telegram_bot.json (the public scan bot).
Opt-in only — users subscribe themselves; pause with /var/lib/quantum_saas/telegram_monitor.paused.
"""
from __future__ import annotations

import argparse
import json
import os
import pwd
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root on path
import quantum_vuln_scanner  # noqa: E402
import telegram_bot  # noqa: E402  (reuse send_message + GRADE_EMOJI; its flask imports load fine without an app)

DATA_DIR = os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
DB_PATH = os.path.join(DATA_DIR, "quantum_saas.db")
PAUSE_FILE = os.path.join(DATA_DIR, "telegram_monitor.paused")
BASE = os.environ.get("QS_PUBLIC_URL", "https://ather-quantum.com").rstrip("/")


def alert_text(lang, domain, old, new):
    emoji = telegram_bot.GRADE_EMOJI.get(new, "⚪")
    link = f"{BASE}/verify/{domain}"
    if lang == "ar":
        return f"{emoji} تنبيه مراقبة: {domain}\nتغيّرت الدرجة من {old} إلى {new}.\nتحقّق: {link}"
    if lang == "de":
        return f"{emoji} Monitoring-Alarm: {domain}\nNote von {old} auf {new} geändert.\nPrüfen: {link}"
    return f"{emoji} Monitoring alert: {domain}\nGrade changed from {old} to {new}.\nVerify: {link}"


def _token():
    try:
        with open("/etc/quantum-aether/telegram_bot.json", encoding="utf-8") as fh:
            return str(json.load(fh).get("token", ""))
    except Exception:
        return ""


def _chown_db():
    try:
        u = pwd.getpwnam("quantum")
        for ext in ("", "-wal", "-shm"):
            p = DB_PATH + ext
            if os.path.exists(p):
                os.chown(p, u.pw_uid, u.pw_gid)
    except Exception:
        pass


def run(limit=None, pause=1.0, dry=False):
    tok = _token()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    telegram_bot.init(conn)  # ensure telegram_* tables exist (no-op if already created by the app)
    rows = conn.execute(
        "SELECT id, chat_id, domain, last_grade, lang FROM telegram_monitors "
        "WHERE active=1 ORDER BY COALESCE(checked_at,'') ASC").fetchall()
    if limit:
        rows = rows[:limit]
    alerts = 0
    for r in rows:
        dom = r["domain"]
        try:
            result = quantum_vuln_scanner.scan_full(quantum_vuln_scanner.normalize_domain(dom))
            grade = result.get("grade") or ""
        except Exception as exc:
            print(f"scan failed {dom}: {exc}")
            continue
        old = r["last_grade"] or ""
        changed = bool(old) and bool(grade) and grade != old
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with conn:
            conn.execute("UPDATE telegram_monitors SET last_grade=?, checked_at=? WHERE id=?",
                         (grade, now, r["id"]))
        if changed and not dry:
            if telegram_bot.send_message(tok, r["chat_id"], alert_text(r["lang"] or "en", dom, old, grade)):
                alerts += 1
            time.sleep(pause)
        print(f"{dom}: {old or '-'} -> {grade or '-'}{' ALERT' if changed else ''}")
    conn.close()
    _chown_db()
    print(f"done: {len(rows)} checked, {alerts} alert(s) sent{' [dry-run]' if dry else ''}")


def main():
    ap = argparse.ArgumentParser(description="Telegram monitoring: alert chats on domain grade change")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--pause", type=float, default=1.0)
    ap.add_argument("--dry-run", action="store_true", help="scan and update baseline, but send no alerts")
    a = ap.parse_args()
    if os.path.exists(PAUSE_FILE):
        print("telegram_monitor paused; exiting")
        return
    run(limit=a.limit, pause=a.pause, dry=a.dry_run)


if __name__ == "__main__":
    main()
