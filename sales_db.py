# sales_db.py
# تخزين الفحوصات والطلبات في SQLite (بدل CSV): آمن مع عدة عمّال gunicorn بفضل WAL والمعاملات.
import datetime as dt
import fcntl
import json
import os
import re
import sqlite3
import zlib
from contextlib import contextmanager
from decimal import Decimal

import access_links
import crypto_pay
import conversion_queue

import adoption
import analytics_db
import free_alerts
import audit
import audit_checkout
import company_billing
import discovery
import scan_insights
import packs
import assets
import monitor_db
import dach_hosting
import inbound_mail
import outreach_suppress
import receipts

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id            TEXT PRIMARY KEY,
    report_token  TEXT NOT NULL UNIQUE,
    domain        TEXT NOT NULL,
    grade         TEXT NOT NULL,
    result_json   TEXT NOT NULL,
    client_hash   TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS scans_client_time ON scans (client_hash, created_at);

CREATE TABLE IF NOT EXISTS scan_evidence (
    scan_id       TEXT PRIMARY KEY REFERENCES scans(id) ON DELETE CASCADE,
    cbom_json     TEXT NOT NULL,
    sha256        TEXT NOT NULL,
    preview_jws   TEXT NOT NULL,
    ready_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS scan_evidence_ready_at ON scan_evidence(ready_at);

CREATE TABLE IF NOT EXISTS orders (
    order_id    TEXT PRIMARY KEY,
    scan_id     TEXT NOT NULL REFERENCES scans (id),
    status      TEXT NOT NULL,
    amount      TEXT NOT NULL,
    currency    TEXT NOT NULL,
    capture_id  TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS orders_scan ON orders (scan_id);

CREATE TABLE IF NOT EXISTS scan_attempts (
    client_hash  TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS attempts_client_time ON scan_attempts (client_hash, created_at);

-- اتصالات المالك (بصمة IP مملّحة): لتصنيف فحوصه عبر CLI/MCP/API كاختبارات
CREATE TABLE IF NOT EXISTS owner_clients (
    client_hash TEXT PRIMARY KEY,
    last_seen   TEXT NOT NULL
);

-- 2026-11-30: leads captured by the Sulafa voice agent (web or phone calls), via the qa-voice bridge.
CREATE TABLE IF NOT EXISTS voice_leads (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT,
    company    TEXT,
    email      TEXT,
    phone      TEXT,
    need       TEXT,
    summary    TEXT,
    channel    TEXT,
    call_time  TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS scan_summary_leads (
    id                  INTEGER PRIMARY KEY,
    email               TEXT NOT NULL,
    domain              TEXT NOT NULL,
    scan_id             TEXT NOT NULL,
    grade               TEXT NOT NULL,
    lang                TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    consent             INTEGER NOT NULL,
    unsubscribe_token   TEXT NOT NULL,
    day1_sent           INTEGER NOT NULL DEFAULT 0,
    day1_sent_at        TEXT,
    day3_sent           INTEGER NOT NULL DEFAULT 0,
    day3_sent_at        TEXT,
    day6_sent           INTEGER NOT NULL DEFAULT 0,
    day6_sent_at        TEXT,
    unsubscribed_at     TEXT,
    report_purchased_at TEXT,
    trial_started_at    TEXT,
    superseded_at       TEXT
);
CREATE INDEX IF NOT EXISTS scan_summary_leads_email ON scan_summary_leads (email);
CREATE INDEX IF NOT EXISTS scan_summary_leads_created ON scan_summary_leads (created_at);
CREATE INDEX IF NOT EXISTS scan_summary_leads_email_domain ON scan_summary_leads (lower(email), lower(domain));
-- 2026-12-17: free comparison PDF (several domains in one table): the session's checked domains or one country's banks.
CREATE TABLE IF NOT EXISTS compare_leads (
    id                  INTEGER PRIMARY KEY,
    email               TEXT NOT NULL,
    kind                TEXT NOT NULL,
    ref                 TEXT NOT NULL,
    domains             TEXT NOT NULL,
    lang                TEXT NOT NULL,
    consent             INTEGER NOT NULL,
    unsubscribe_token   TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS compare_leads_created ON compare_leads (created_at);
"""


_SCHEMA_MODULES = (monitor_db, assets, free_alerts, discovery, scan_insights, audit, audit_checkout, company_billing,
                   packs, analytics_db, adoption, access_links, dach_hosting, inbound_mail, outreach_suppress,
                   receipts, conversion_queue)


def _schema_version():
    """PRAGMA user_version for this code: a checksum of every module that defines tables or migrations. Any change to
    those files runs the (idempotent) migrations once more on the next connection; nobody has to remember a bump."""
    digest = 0
    for path in (__file__,) + tuple(m.__file__ for m in _SCHEMA_MODULES):
        with open(path, "rb") as f:
            digest = zlib.crc32(f.read(), digest)
    return (digest & 0x7FFFFFFF) or 1


SCHEMA_VERSION = _schema_version()


@contextmanager
def _migration_lock(path):
    """One migrating connection at a time, across threads and gunicorn workers (flock on a file next to the DB)."""
    if path == ":memory:" or path.startswith("file:"):
        yield
        return
    try:
        handle = open(path + ".migrate-lock", "a")
    except OSError:  # read-only location (e.g. a backup opened for inspection): migrate without the lock
        yield
        return
    with handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        with _migration_lock(path):
            if conn.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:  # another worker may have done it
                initialize(conn)
                conn.execute(f"PRAGMA user_version = {int(SCHEMA_VERSION)}")
    return conn


def initialize(conn):
    """All tables and migrations. Runs only when user_version differs from SCHEMA_VERSION (see connect)."""
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    monitor_db.init(conn)
    assets.init(conn)
    free_alerts.init(conn)
    discovery.init(conn)
    scan_insights.init(conn)
    audit.init(conn)
    audit_checkout.init(conn)
    company_billing.init(conn)
    packs.init(conn)
    analytics_db.init(conn)
    analytics_db.init_events(conn)
    adoption.init(conn)
    access_links.init(conn)
    dach_hosting._init(conn)  # 2026-11-21: correction-request table exists before the first request (review job reads it)
    inbound_mail.init(conn)
    outreach_suppress.init(conn)  # 2026-11-23: outreach opt-outs + sent log (one-click unsubscribe)
    receipts.init(conn)  # 2026-11-24: signed TLS receipts v1
    _migrate(conn)
    conversion_queue.init(conn)


def _migrate(conn):
    """ترحيلات صغيرة للقواعد الموجودة: أعمدة أضيفت بعد الإطلاق."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(scans)")}
    if "is_test" not in cols:
        with conn:
            conn.execute("ALTER TABLE scans ADD COLUMN is_test INTEGER NOT NULL DEFAULT 0")
            conn.execute("UPDATE scans SET is_test = 1")  # كل ما سبق الإطلاق اختبارات
    if "source" not in {r[1] for r in conn.execute("PRAGMA table_info(scans)")}:
        with conn:  # من أين بدأ الفحص (home/example/site/scanbox/compare/api): نعرف أي مسار يبيع
            conn.execute("ALTER TABLE scans ADD COLUMN source TEXT")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(orders)")}
    if "email" not in cols:
        with conn:
            conn.execute("ALTER TABLE orders ADD COLUMN email TEXT")
    if "consent_at" not in cols:
        with conn:
            conn.execute("ALTER TABLE orders ADD COLUMN consent_at TEXT")
    if "is_test" not in cols:
        with conn:
            conn.execute("ALTER TABLE orders ADD COLUMN is_test INTEGER NOT NULL DEFAULT 0")
            conn.execute("UPDATE orders SET is_test = 1")  # كل الطلبات السابقة اختبارات
    cols = {r[1] for r in conn.execute("PRAGMA table_info(monitor_accounts)")}
    if "consent_at" not in cols:
        with conn:
            conn.execute("ALTER TABLE monitor_accounts ADD COLUMN consent_at TEXT")
    # معاملة العملات الرقمية الواحدة لا تفتح أكثر من طلب واحد
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS orders_crypto_tx ON orders (capture_id)"
                 " WHERE currency IN ('USDT', 'USDC') AND capture_id IS NOT NULL")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(pageviews)")}
    if "is_test" not in cols:
        with conn:
            conn.execute("ALTER TABLE pageviews ADD COLUMN is_test INTEGER NOT NULL DEFAULT 0")
            conn.execute("UPDATE pageviews SET is_test = 1")

    voice_columns = {row[1] for row in conn.execute("PRAGMA table_info(voice_leads)")}
    with conn:
        for name, definition in (
            ("intent", "TEXT NOT NULL DEFAULT 'other'"),
            ("service", "TEXT"),
            ("follow_up", "INTEGER"),
            ("status", "TEXT NOT NULL DEFAULT 'new'"),
            ("call_id", "TEXT"),
            ("country", "TEXT"),
            ("device", "TEXT"),
            ("duration_sec", "INTEGER"),
            ("domains_checked", "TEXT"),
            ("questions", "TEXT"),
            ("page", "TEXT"),
            ("lang", "TEXT"),
        ):
            if name not in voice_columns:
                conn.execute(f"ALTER TABLE voice_leads ADD COLUMN {name} {definition}")
        if "intent" not in voice_columns:
            previous_rows = conn.execute("SELECT id, need FROM voice_leads WHERE need IS NOT NULL")
            conn.executemany("UPDATE voice_leads SET intent = ? WHERE id = ?",
                             [(voice_intent(None, row["need"]), row["id"]) for row in previous_rows])
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS voice_leads_call_id ON voice_leads(call_id)")

    summary_columns = {row[1] for row in conn.execute("PRAGMA table_info(scan_summary_leads)")}
    with conn:
        for name, definition in (
            ("day1_sent", "INTEGER NOT NULL DEFAULT 0"),
            ("day1_sent_at", "TEXT"),
            ("day3_sent", "INTEGER NOT NULL DEFAULT 0"),
            ("day3_sent_at", "TEXT"),
            ("day6_sent", "INTEGER NOT NULL DEFAULT 0"),
            ("day6_sent_at", "TEXT"),
            ("unsubscribed_at", "TEXT"),
            ("report_purchased_at", "TEXT"),
            ("trial_started_at", "TEXT"),
            ("superseded_at", "TEXT"),
        ):
            if name not in summary_columns:
                conn.execute(f"ALTER TABLE scan_summary_leads ADD COLUMN {name} {definition}")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS scan_summary_leads_email_domain "
            "ON scan_summary_leads (lower(email), lower(domain))"
        )


def create_scan(conn, scan_id, report_token, result, client_hash, is_test=False, source=None):
    with conn:
        conn.execute(
            "INSERT INTO scans (id, report_token, domain, grade, result_json, client_hash, is_test, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (scan_id, report_token, result["domain"], result["grade"], json.dumps(result, ensure_ascii=False), client_hash,
             int(is_test), source),
        )
        if not is_test:
            try:
                import chrome_p256_tracker
                chrome_p256_tracker.record_scan_result(conn, result, source=source or "community")
            except Exception:
                pass


def get_scan_evidence(conn, scan_id):
    return conn.execute("SELECT * FROM scan_evidence WHERE scan_id = ?", (scan_id,)).fetchone()


def save_scan_evidence(conn, scan_id, cbom_json, sha256, preview_jws):
    with conn:
        conn.execute(
            "INSERT INTO scan_evidence (scan_id, cbom_json, sha256, preview_jws) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(scan_id) DO NOTHING", (scan_id, cbom_json, sha256, preview_jws))
    return get_scan_evidence(conn, scan_id)


def funnel_by_source(conn, since_iso):
    """فحوص ومبيعات حقيقية حسب مصدر الفحص."""
    cur = conn.execute(
        "SELECT COALESCE(s.source, '(unknown)') AS source, COUNT(DISTINCT s.id) AS scans, "
        "COUNT(DISTINCT CASE WHEN o.status = 'COMPLETED' THEN o.order_id END) AS sales "
        "FROM scans s LEFT JOIN orders o ON o.scan_id = s.id AND o.is_test = 0 "
        "WHERE s.is_test = 0 AND s.created_at >= ? GROUP BY 1 ORDER BY scans DESC", (since_iso,))
    return [dict(r) for r in cur]


def _scan_from_row(row):
    if row is None:
        return None
    scan = dict(row)
    scan["result"] = json.loads(scan.pop("result_json"))
    return scan


def get_scan(conn, scan_id):
    return _scan_from_row(conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone())


def get_scan_by_report_token(conn, token):
    return _scan_from_row(conn.execute("SELECT * FROM scans WHERE report_token = ?", (token,)).fetchone())


def latest_scan_for_domain(conn, domain, since_iso, *, exclude_tests=False):
    """آخر فحص لنطاق منذ تاريخ معيّن (للشارة)، أو None."""
    filter_test = " AND is_test = 0" if exclude_tests else ""
    row = conn.execute(f"SELECT * FROM scans WHERE domain = ? AND created_at >= ?{filter_test}"
                       " ORDER BY created_at DESC LIMIT 1", (domain, since_iso)).fetchone()
    return _scan_from_row(row)


def latest_scan(conn, domain):
    """Most recent scan for this exact hostname. Prefers a non-test row, then any row."""
    row = conn.execute("SELECT * FROM scans WHERE domain = ? AND is_test = 0 ORDER BY created_at DESC LIMIT 1",
                       (domain,)).fetchone()
    if not row:
        row = conn.execute("SELECT * FROM scans WHERE domain = ? ORDER BY created_at DESC LIMIT 1",
                           (domain,)).fetchone()
    return _scan_from_row(row)


def record_attempt(conn, client_hash):
    """كل محاولة فحص تُحسب، حتى الفاشلة، كي لا يُستعمل الخادم لإجراء اتصالات بلا حد."""
    with conn:
        conn.execute("INSERT INTO scan_attempts (client_hash) VALUES (?)", (client_hash,))
        conn.execute("DELETE FROM scan_attempts WHERE created_at < strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-1 day')")


def claim_scan_attempt(conn, client_hash, since_iso, per_client, global_limit):
    """Checks both hourly limits and records the attempt in one write transaction (BEGIN IMMEDIATE), so parallel
    requests from the same client cannot all pass the check before any of them is counted. True when allowed."""
    if conn.in_transaction:
        conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        mine = conn.execute("SELECT COUNT(*) FROM scan_attempts WHERE client_hash = ? AND created_at >= ?",
                            (client_hash, since_iso)).fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM scan_attempts WHERE created_at >= ?", (since_iso,)).fetchone()[0]
        if mine >= per_client or total >= global_limit:
            conn.rollback()
            return False
        conn.execute("INSERT INTO scan_attempts (client_hash) VALUES (?)", (client_hash,))
        conn.execute("DELETE FROM scan_attempts WHERE created_at < strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-1 day')")
        conn.commit()
        return True
    except BaseException:
        conn.rollback()
        raise


def count_attempts_since(conn, since_iso, client_hash=None):
    if client_hash is None:
        row = conn.execute("SELECT COUNT(*) FROM scan_attempts WHERE created_at >= ?", (since_iso,)).fetchone()
    else:
        row = conn.execute("SELECT COUNT(*) FROM scan_attempts WHERE client_hash = ? AND created_at >= ?",
                           (client_hash, since_iso)).fetchone()
    return row[0]


def create_order(conn, order_id, scan_id, amount, currency, consent_at=None, is_test=False, email=None):
    """consent_at: وقت موافقة المشتري الصريحة على التسليم الفوري وفقدان حق التراجع (§ 18 FAGG)."""
    with conn:
        conn.execute("INSERT INTO orders (order_id, scan_id, status, amount, currency, consent_at, is_test, email)"
                     " VALUES (?, ?, 'CREATED', ?, ?, ?, ?, ?)",
                     (order_id, scan_id, amount, currency, consent_at, int(is_test), email))
    import partners; partners.attribute(conn, 'report', order_id)  # partner referral (2026-11-21)


VOICE_INTENTS = {
    "subscription": "طلب اشتراك", "pricing": "استفسار عن السعر",
    "quote": "طلب عرض سعر", "other": "استفسار آخر",
}
VOICE_STATUSES = {
    "new": "جديد", "in_progress": "قيد المتابعة", "replied": "تم الرد", "closed": "مغلق",
}
VOICE_URGENT = ("subscription", "quote")
_VOICE_INTENT_PATTERNS = (
    ("quote", r"\bquote\b|\bangebot\b|عرض\s+سعر|عرض\s+أسعار"),
    ("pricing", r"\bpric(?:e|es|ing)\b|\bpreis(?:e)?\b|\bkosten\b|السعر|الأسعار|كم\s+سعر|التكلفة"),
    ("subscription", r"\bsubscri(?:be|ption)\b|\babonn(?:ement|ieren)\b|اشتراك|اشترك"),
)


def voice_intent(intent, need):
    explicit = intent.strip().lower() if isinstance(intent, str) else ""
    if explicit in VOICE_INTENTS:
        return explicit
    for value, pattern in _VOICE_INTENT_PATTERNS:
        if re.search(pattern, need or "", re.IGNORECASE):
            return value
    return "other"


def create_voice_lead(conn, name=None, company=None, email=None, phone=None,
                      need=None, summary=None, channel=None, call_time=None,
                      *, intent=None, service=None, follow_up=None, call_id=None,
                      country=None, device=None, duration_sec=None,
                      domains_checked=None, questions=None, page=None, lang=None):
    """Return the record ID and whether it was newly created."""
    with conn:
        cur = conn.execute(
            """INSERT INTO voice_leads
               (name, company, email, phone, need, summary, channel, call_time,
                intent, service, follow_up, call_id,
                country, device, duration_sec, domains_checked, questions, page, lang)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(call_id) DO NOTHING""",
            (name, company, email, phone, need, summary, channel, call_time,
             voice_intent(intent, need), service, follow_up, call_id,
             country, device, duration_sec, domains_checked, questions, page, lang))
        if cur.rowcount:
            return cur.lastrowid, True
        return conn.execute("SELECT id FROM voice_leads WHERE call_id = ?", (call_id,)).fetchone()["id"], False


def list_voice_leads(conn, *, intent, status, follow_up, limit, offset):
    where = []
    params = []
    if intent:
        where.append("intent = ?")
        params.append(intent)
    if status:
        where.append("status = ?")
        params.append(status)
    if follow_up:
        where.append("follow_up = 1 AND (email IS NOT NULL OR phone IS NOT NULL)"
                     " AND status IN ('new', 'in_progress')")
    filters = " AND ".join(where) if where else "1=1"
    return conn.execute(
        f"""SELECT id, name, company, email, phone, need, summary, channel, call_time, created_at,
                   intent, service, follow_up, status,
                   country, device, duration_sec, domains_checked, questions, page, lang
            FROM voice_leads WHERE {filters}
            ORDER BY (status = 'new' AND intent IN ('subscription', 'quote')) DESC, id DESC
            LIMIT ? OFFSET ?""", (*params, limit, offset)).fetchall()


def set_voice_lead_status(conn, lead_id, status):
    if status not in VOICE_STATUSES:
        raise ValueError("Invalid voice lead status")
    with conn:
        changed = conn.execute("UPDATE voice_leads SET status = ? WHERE id = ?", (status, lead_id))
    return bool(changed.rowcount)


def get_order(conn, order_id):
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    return dict(row) if row else None


def update_order(conn, order_id, status, capture_id=None):
    """Changes an order's status. A COMPLETED order is final: it is never downgraded, its capture never replaced,
    and completing it twice reports False so receipts and notifications go out once. True when the row changed."""
    with conn:
        return conn.execute(
            "UPDATE orders SET status = ?, capture_id = COALESCE(?, capture_id),"
            " updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE order_id = ? AND status != 'COMPLETED'",
            (status, capture_id, order_id),
        ).rowcount > 0


CRYPTO_AMOUNT_DAYS = 30  # a stablecoin amount identifies one order: not reused for this long, paid or open


def _recent_crypto_amounts(conn, currency, exclude_order=None):
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=CRYPTO_AMOUNT_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = conn.execute("SELECT order_id, amount FROM orders WHERE currency = ? AND status IN ('CREATED', 'COMPLETED')"
                        " AND created_at >= ?", (currency, since)).fetchall()
    return [Decimal(r["amount"]) for r in rows if r["order_id"] != exclude_order]


def create_crypto_order(conn, order_id, scan_id, price, currency, consent_at=None, is_test=False, email=None):
    """Picks a unique amount (price + random 0.0001-0.0999) and stores the order in the same write transaction, so
    two parallel checkouts cannot get the same amount, and an amount already paid is not handed out again."""
    if conn.in_transaction:
        conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        taken = {str(a) for a in _recent_crypto_amounts(conn, currency)}
        taken |= {str(Decimal(a).normalize()) for a in taken}
        amount = str(crypto_pay.unique_amount(price, taken))
        conn.execute("INSERT INTO orders (order_id, scan_id, status, amount, currency, consent_at, is_test, email)"
                     " VALUES (?, ?, 'CREATED', ?, ?, ?, ?, ?)",
                     (order_id, scan_id, amount, currency, consent_at, int(is_test), email))
        conn.commit()
        import partners; partners.attribute(conn, "report", order_id)  # partner referral (2026-11-21)
        return amount
    except BaseException:
        conn.rollback()
        raise


def crypto_amount_is_unique(conn, order):
    """False when another open or paid order has the same amount (legacy orders from before atomic reservation)."""
    return Decimal(order["amount"]) not in _recent_crypto_amounts(conn, order["currency"], exclude_order=order["order_id"])


def open_amounts(conn, currency, days=7):
    """مبالغ طلبات العملات الرقمية المفتوحة حديثاً، حتى لا يتكرر المبلغ الفريد."""
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = conn.execute("SELECT amount FROM orders WHERE currency = ? AND status = 'CREATED' AND created_at >= ?",
                        (currency, since)).fetchall()
    return {r["amount"] for r in rows}


def order_by_capture(conn, capture_id):
    row = conn.execute("SELECT * FROM orders WHERE capture_id = ?", (capture_id,)).fetchone()
    return dict(row) if row else None


def is_scan_paid(conn, scan_id):
    row = conn.execute("SELECT 1 FROM orders WHERE scan_id = ? AND status = 'COMPLETED' LIMIT 1", (scan_id,)).fetchone()
    return row is not None


def stats(conn):
    scans = conn.execute("SELECT COUNT(*) FROM scans WHERE is_test = 0").fetchone()[0]
    paid = conn.execute("SELECT amount, currency FROM orders WHERE status = 'COMPLETED' AND is_test = 0").fetchall()
    incomplete = conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'CREATED' AND is_test = 0 AND created_at < ?",
                              (_hours_ago(INCOMPLETE_AFTER_HOURS),)).fetchone()[0]
    revenue = {}
    for row in paid:
        revenue[row["currency"]] = revenue.get(row["currency"], Decimal("0")) + Decimal(row["amount"])
    pack_count, _ = packs.revenue(conn)
    for row in conn.execute("SELECT amount, currency FROM packs WHERE status = 'COMPLETED' AND is_test = 0"):
        revenue[row["currency"]] = revenue.get(row["currency"], Decimal("0")) + Decimal(row["amount"])
    return {"scans": scans, "paid_orders": len(paid), "incomplete_orders": incomplete, "packs_sold": pack_count,
            "revenue": {k: f"{v:.2f}" for k, v in revenue.items()}}


INCOMPLETE_AFTER_HOURS = 3


def _hours_ago(hours):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def recent_orders(conn, limit=50):
    """الطلبات الأخيرة. الطلب الذي بقي CREATED أكثر من 3 ساعات يُعرض كـ INCOMPLETE (لم يكتمل)."""
    rows = conn.execute(
        "SELECT o.*, s.domain FROM orders o JOIN scans s ON s.id = o.scan_id ORDER BY o.created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    cutoff = _hours_ago(INCOMPLETE_AFTER_HOURS)
    out = []
    for r in rows:
        order = dict(r)
        order["display_status"] = ("INCOMPLETE" if order["status"] == "CREATED" and order["created_at"] < cutoff
                                   else order["status"])
        out.append(order)
    return out


def scans_per_day(conn, since_day):
    rows = conn.execute("SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS n FROM scans"
                        " WHERE created_at >= ? AND is_test = 0 GROUP BY day ORDER BY day DESC", (since_day,)).fetchall()
    return {r["day"]: r["n"] for r in rows}


def recent_scans(conn, limit=50):
    rows = conn.execute("SELECT id, domain, grade, created_at, is_test FROM scans WHERE is_test = 0 "
                        "ORDER BY created_at DESC LIMIT ?",
                        (limit,)).fetchall()
    return [dict(r) for r in rows]


def remember_owner_client(conn, client_hash):
    """يسجّل اتصال المالك؛ لا يكتب إن سُجّل خلال آخر 10 دقائق."""
    recent = _hours_ago(1 / 6)
    row = conn.execute("SELECT last_seen FROM owner_clients WHERE client_hash = ?", (client_hash,)).fetchone()
    if row and row[0] >= recent:
        return
    with conn:
        conn.execute("INSERT INTO owner_clients (client_hash, last_seen) VALUES (?, strftime('%Y-%m-%dT%H:%M:%SZ', 'now')) "
                     "ON CONFLICT(client_hash) DO UPDATE SET last_seen = excluded.last_seen", (client_hash,))
        conn.execute("DELETE FROM owner_clients WHERE last_seen < ?", (_hours_ago(24 * 30),))


def is_owner_client(conn, client_hash, hours):
    row = conn.execute("SELECT 1 FROM owner_clients WHERE client_hash = ? AND last_seen >= ?",
                       (client_hash, _hours_ago(hours))).fetchone()
    return row is not None


def save_summary_lead(conn, *, email, domain, scan_id, grade, lang, consent, unsubscribe_token):
    """Persist an explicitly consented scan-report email request for follow-ups (Day 0/1/3/6)."""
    with conn:
        conn.execute(
            "UPDATE scan_summary_leads "
            "SET superseded_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') "
            "WHERE lower(email) = lower(?) AND lower(domain) = lower(?) AND superseded_at IS NULL",
            (email, domain),
        )
        cur = conn.execute(
            "INSERT INTO scan_summary_leads "
            "(email, domain, scan_id, grade, lang, created_at, consent, unsubscribe_token) "
            "VALUES (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'), ?, ?)",
            (email, domain, scan_id, grade, lang, 1 if consent else 0, unsubscribe_token),
        )
        return cur.lastrowid


def save_compare_lead(conn, *, email, kind, ref, domains, lang, unsubscribe_token):
    """Persist a consented comparison-PDF request (no follow-up sequence is attached to it)."""
    with conn:
        cur = conn.execute(
            "INSERT INTO compare_leads (email, kind, ref, domains, lang, consent, unsubscribe_token) "
            "VALUES (?, ?, ?, ?, ?, 1, ?)",
            (email, kind, ref, ",".join(domains), lang, unsubscribe_token),
        )
        return cur.lastrowid
