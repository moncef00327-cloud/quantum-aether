#!/usr/bin/env python3
"""Weekly Partner Digest & Ready-to-Share Brief Sender for ACTIVE Quantum Aether partners.

Sends each ACTIVE partner (human affiliates and AI-agent operators) a short, polite weekly digest containing:
  * Their live click & referral summary + private live stats URL (/partners/live/<CODE>/<TOKEN>),
  * 2-3 fresh ready-to-share posts with live PQC/TLS telemetry and their ?ref=<CODE> link pre-attached,
  * Their machine-readable weekly JSON feed URL (/api/v1/partners/brief?code=<CODE>) for autonomous agents,
  * Strict one-click RFC 8058 unsubscribe (/u/<token>) so any partner can opt out of digest emails anytime
    without deactivating their partner code.

Usage:
  python3 tools/partner_digest.py --dry-run
  python3 tools/partner_digest.py --send [--code CODE] [--pause 10]
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import pwd
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import outreach_suppress as osup  # noqa: E402
import partners  # noqa: E402

ENV_FILE = "/etc/quantum_saas.env"
DATA_DIR = os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
DB_PATH = os.path.join(DATA_DIR, "quantum_saas.db")
PAUSE_FILE = os.path.join(DATA_DIR, "partner_digest.paused")
SITE = "https://ather-quantum.com"
FROM = "Quantum Aether Team <sales@ather-quantum.com>"
REPLY_TO = "reply@mail.ather-quantum.com"
USER_AGENT = "QuantumAetherPartnerDigest/1.0 (+https://ather-quantum.com/partners)"


def load_env(path: str = ENV_FILE) -> None:
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


def keep_owner(path: str) -> None:
    try:
        pw = pwd.getpwnam("quantum")
        uid, gid = pw.pw_uid, pw.pw_gid
    except KeyError:
        return
    for suffix in ("", "-wal", "-shm", "-journal"):
        p = path + suffix
        if os.path.exists(p):
            try:
                os.chown(p, uid, gid)
            except OSError:
                pass


def ensure_activity_table(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS agent_platform_activity (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                platform   TEXT NOT NULL,
                kind       TEXT NOT NULL,
                ref_key    TEXT NOT NULL,
                summary    TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE(platform, kind, ref_key)
            )"""
        )


def already_sent_this_week(conn: sqlite3.Connection, week_key: str, code: str) -> bool:
    ensure_activity_table(conn)
    row = conn.execute(
        "SELECT 1 FROM agent_platform_activity WHERE platform = 'partner_digest' AND kind = 'weekly' AND ref_key = ?",
        (f"{week_key}:{code}",),
    ).fetchone()
    return bool(row)


def record_sent(conn: sqlite3.Connection, week_key: str, code: str, summary: str) -> None:
    ensure_activity_table(conn)
    now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO agent_platform_activity (platform, kind, ref_key, summary, created_at) VALUES (?, ?, ?, ?, ?)",
            ("partner_digest", "weekly", f"{week_key}:{code}", summary[:220], now_iso),
        )


def load_active_partners(conn: sqlite3.Connection, code_filter: str = "") -> list[dict]:
    partners.init(conn)
    sql = "SELECT id, code, name, email, channel, lang FROM partners WHERE status = 'ACTIVE' AND code IS NOT NULL"
    args: tuple = ()
    if code_filter:
        sql += " AND upper(code) = ?"
        args = (code_filter.strip().upper(),)
    sql += " ORDER BY id ASC"
    out = []
    for pid, code, name, email, channel, lang in conn.execute(sql, args).fetchall():
        total_clicks = conn.execute(
            "SELECT COALESCE(SUM(n), 0) FROM partner_clicks WHERE code = ?", (code,)
        ).fetchone()[0]
        refs_count = conn.execute(
            "SELECT COUNT(*) FROM referrals WHERE code = ?", (code,)
        ).fetchone()[0]
        out.append({
            "id": pid,
            "code": code,
            "name": name,
            "email": email,
            "channel": channel or "",
            "lang": "ar" if (lang or "").lower() == "ar" else "en",
            "total_clicks": int(total_clicks or 0),
            "referrals_count": int(refs_count or 0),
        })
    return out


def render_digest_email(
    partner: dict,
    *,
    secret: str,
    data_dir: str = DATA_DIR,
    base_url: str = SITE,
    now: dt.datetime | None = None,
) -> dict:
    now_dt = now or dt.datetime.now(dt.timezone.utc)
    code = partner["code"]
    lang = partner["lang"]
    brief = partners.build_partner_brief(code, base_url, lang=lang, data_dir=data_dir, now=now_dt)
    live_url = partners.live_stats_url(code, base_url, data_dir=data_dir)
    unsub_url = osup.unsubscribe_url(base_url, partner["email"], secret)
    posts = brief["ready_to_share"]

    if lang == "ar":
        subject = f"تحديث الشريك الأسبوعي ({brief['week']}) — {code} · منشورات جاهزة للنشر"
        posts_block = "\n\n".join(f"{i}. {p['title']}:\n{p['text']}" for i, p in enumerate(posts, 1))
        text = (
            f"مرحباً {partner['name']}،\n\n"
            f"إليك ملخصك الأسبوعي كشريك نشط في Quantum Aether ({code}) مع منشورات جديدة جاهزة للنسخ والمشاركة برابط الإحالة الخاص بك:\n\n"
            f"• إجمالي النقرات حتى الآن: {partner['total_clicks']}\n"
            f"• الإحالات المنسوبة: {partner['referrals_count']}\n"
            f"• لوحة إحصاءاتك الحية: {live_url or (base_url + '/partners?lang=ar')}\n"
            f"• عمولتك: 30% من اشتراكات المراقبة لمدة 12 شهراً، و20% من التقارير والتدقيقات (كوكي 60 يوماً).\n\n"
            f"منشورات جاهزة للنشر هذا الأسبوع (انسخ وشارك في قنواتك المناسبة):\n\n"
            f"{posts_block}\n\n"
            f"ملاحظة: يُنصح بمشاركة تحديث مفيد واحد أو اثنين أسبوعياً فقط دون سبام.\n\n"
            f"مع التحية،\n"
            f"Quantum Aether Team\n"
            f"https://ather-quantum.com/partners?lang=ar\n\n"
            f"لإيقاف نشرات الشريك الأسبوعية (دون تعطيل كودك): {unsub_url} (أو أجب بكلمة \"إيقاف\")."
        )
    else:
        subject = f"Quantum Aether Weekly Partner Brief ({brief['week']}) — {code} · Fresh PQC Copy & JSON Feed"
        posts_block = "\n\n".join(f"{i}. {p['title']}:\n{p['text']}" for i, p in enumerate(posts, 1))
        text = (
            f"Hi {partner['name']},\n\n"
            f"Here is your weekly Quantum Aether partner update ({code}) with fresh live PQC/TLS metrics and ready-to-share copy:\n\n"
            f"- Total clicks so far: {partner['total_clicks']}\n"
            f"- Attributed referrals: {partner['referrals_count']}\n"
            f"- Live stats dashboard: {live_url or (base_url + '/partners?lang=en')}\n"
            f"- Weekly JSON brief feed (for automated polling): {brief['poll_url']}\n"
            f"- Commission: 30% of monitoring payments for 12 months / 20% one-time reports & audits (60-day cookie).\n\n"
            f"Recommended cadence: share 1-2 factual updates per week where relevant (no spam or unsolicited cold email).\n\n"
            f"Ready-to-share angles for {brief['week']}:\n\n"
            f"{posts_block}\n\n"
            f"Best regards,\n"
            f"Quantum Aether Team\n"
            f"https://ather-quantum.com/partners?lang=en\n\n"
            f"Stop weekly partner digests (keeps your partner code active): {unsub_url} (or reply \"stop\")."
        )

    return {
        "week": brief["week"],
        "subject": subject,
        "text": text,
        "headers": osup.list_unsubscribe_headers(base_url, partner["email"], secret, mailto=REPLY_TO),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="preview weekly partner digest emails (sends nothing)")
    mode.add_argument("--send", action="store_true", help="send weekly partner digest via Resend")
    ap.add_argument("--code", default="", help="optional single partner code filter")
    ap.add_argument("--pause", type=float, default=10.0)
    ap.add_argument("--db", default=DB_PATH)
    ap.add_argument("--data-dir", default=DATA_DIR)
    a = ap.parse_args(argv)

    load_env()
    secret = os.environ.get("QS_HASH_SALT", "")
    if not secret:
        sys.exit("QS_HASH_SALT missing")
    if a.send:
        if not os.environ.get("RESEND_API_KEY"):
            sys.exit("RESEND_API_KEY missing")
        if os.path.exists(PAUSE_FILE):
            sys.exit(f"paused: {PAUSE_FILE} exists")

    conn = sqlite3.connect(a.db, timeout=30)
    osup.init(conn)
    ensure_activity_table(conn)
    keep_owner(a.db)

    try:
        active = load_active_partners(conn, code_filter=a.code)
        import requests
        http = requests.Session()
        done = 0
        for p in active:
            email = osup.normalize(p["email"])
            if not email or osup.is_suppressed(conn, email, email.partition("@")[2]):
                print(f"skip {p['code']} ({email}): suppressed")
                continue
            mail = render_digest_email(p, secret=secret, data_dir=a.data_dir)
            if a.send and already_sent_this_week(conn, mail["week"], p["code"]):
                print(f"skip {p['code']}: already sent for {mail['week']}")
                continue
            if a.dry_run:
                print("=" * 72)
                print(f"To: {email} ({p['code']} · lang={p['lang']})\nSubject: {mail['subject']}\n\n{mail['text']}")
                done += 1
                continue
            r = http.post(
                "https://api.resend.com/emails",
                timeout=20,
                headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}", "User-Agent": USER_AGENT},
                json={"from": FROM, "to": [email], "subject": mail["subject"], "text": mail["text"],
                      "reply_to": REPLY_TO, "headers": mail["headers"]},
            )
            if r.status_code >= 300:
                print(f"error {p['code']}: resend HTTP {r.status_code}")
                continue
            rid = r.json().get("id")
            record_sent(conn, mail["week"], p["code"], f"to={email} resend_id={rid}")
            keep_owner(a.db)
            done += 1
            print(f"sent {p['code']} -> {email} ({mail['week']}) id={rid}")
            time.sleep(a.pause)
        print(f"done: {done} {'rendered' if a.dry_run else 'sent'}")
        return 0
    finally:
        conn.close()
        keep_owner(a.db)


if __name__ == "__main__":
    sys.exit(main())
