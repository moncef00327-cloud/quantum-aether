#!/usr/bin/env python3
"""Refresh outreach_sent.last_event from Resend.

Senders insert rows with last_event NULL or 'sent' and never look again, so
delivered/bounced/complained stayed invisible in the DB (and the daily report's
bounce count read 0). This polls Resend GET /emails/<id> for rows still in
NULL/'sent'/'queued'/'delivery_delayed' sent within --days and stores the
current last_event. A bounced or complained address is added to
outreach_suppress so no sender mails it again.

Read-only towards recipients: it sends nothing.
"""
import argparse
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

PENDING = (None, "", "sent", "queued", "scheduled", "delivery_delayed")
SUPPRESS_ON = ("bounced", "complained")
DB_DEFAULT = "/var/lib/quantum_saas/quantum_saas.db"


def fetch_last_event(resend_id, api_key, timeout=10.0):
    req = urllib.request.Request(
        f"https://api.resend.com/emails/{resend_id}",
        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "qa-outreach-status/1"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (json.loads(r.read().decode("utf-8")) or {}).get("last_event") or None
    except (urllib.error.URLError, ValueError, TimeoutError):
        return None


def pending_rows(conn, days, now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = conn.execute(
        "SELECT rowid, email, resend_id, last_event FROM outreach_sent "
        "WHERE resend_id IS NOT NULL AND resend_id != '' AND sent_at >= ?", (cutoff,)
    ).fetchall()
    return [r for r in rows if r[3] in PENDING]


def _suppress(conn, email, reason):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(outreach_suppress)")}
    if not cols or "email" not in cols:
        return
    data = {"email": email.strip().lower()}
    if "domain" in cols:
        data["domain"] = data["email"].rsplit("@", 1)[-1]
    if "reason" in cols:
        data["reason"] = reason
    if "created_at" in cols:
        data["created_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    keys = ", ".join(data)
    marks = ", ".join("?" for _ in data)
    conn.execute(f"INSERT OR IGNORE INTO outreach_suppress ({keys}) VALUES ({marks})", tuple(data.values()))


def sync(conn, api_key, days=30, pause=0.25, fetch=fetch_last_event):
    counts = {}
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for rowid, email, resend_id, old in pending_rows(conn, days):
        ev = fetch(resend_id, api_key)
        if not ev or ev == old:
            counts["unchanged"] = counts.get("unchanged", 0) + 1
        else:
            conn.execute("UPDATE outreach_sent SET last_event = ?, checked_at = ? WHERE rowid = ?",
                         (ev, now_iso, rowid))
            counts[ev] = counts.get(ev, 0) + 1
            if ev in SUPPRESS_ON and email:
                _suppress(conn, email, f"resend_{ev}")
        conn.commit()
        if pause:
            time.sleep(pause)
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.environ.get("QS_DB_PATH", DB_DEFAULT))
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--pause", type=float, default=0.25)
    a = ap.parse_args(argv)
    key = os.environ.get("RESEND_API_KEY", "")
    if not key:
        print("RESEND_API_KEY not set; nothing done", file=sys.stderr)
        return 0
    conn = sqlite3.connect(a.db, timeout=30)
    try:
        counts = sync(conn, key, days=a.days, pause=a.pause)
    finally:
        conn.close()
    print("outreach_status_sync:", json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
