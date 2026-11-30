# sales_db.py
# تخزين الفحوصات والطلبات في SQLite (بدل CSV): آمن مع عدة عمّال gunicorn بفضل WAL والمعاملات.
import datetime as dt
import fcntl
import json
import os
import sqlite3
import zlib
from contextlib import contextmanager
from decimal import Decimal

import access_links
import crypto_pay

import adoption
import analytics_db
import free_alerts
import audit
import audit_checkout
import company_billing
import discovery
import scan_insights
import packs
import prooflab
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
"""


_SCHEMA_MODULES = (monitor_db, assets, free_alerts, discovery, scan_insights, audit, audit_checkout, company_billing,
                   packs, analytics_db, adoption, access_links, prooflab, dach_hosting, inbound_mail, outreach_suppress,
                   receipts)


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
    prooflab.init(conn)
    dach_hosting._init(conn)  # 2026-11-21: correction-request table exists before the first request (review job reads it)
    inbound_mail.init(conn)
    outreach_suppress.init(conn)  # 2026-11-23: outreach opt-outs + sent log (one-click unsubscribe)
    receipts.init(conn)  # 2026-11-24: signed TLS receipts v1
    _migrate(conn)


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


def create_scan(conn, scan_id, report_token, result, client_hash, is_test=False, source=None):
    with conn:
        conn.execute(
            "INSERT INTO scans (id, report_token, domain, grade, result_json, client_hash, is_test, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (scan_id, report_token, result["domain"], result["grade"], json.dumps(result, ensure_ascii=False), client_hash,
             int(is_test), source),
        )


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


def latest_scan_for_domain(conn, domain, since_iso):
    """آخر فحص لنطاق منذ تاريخ معيّن (للشارة)، أو None."""
    row = conn.execute("SELECT * FROM scans WHERE domain = ? AND created_at >= ? ORDER BY created_at DESC LIMIT 1",
                       (domain, since_iso)).fetchone()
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


def create_voice_lead(conn, name=None, company=None, email=None, phone=None,
                      need=None, summary=None, channel=None, call_time=None):
    """Store a lead captured by the Sulafa voice agent (web or phone). Returns the row id."""
    with conn:
        cur = conn.execute(
            "INSERT INTO voice_leads (name, company, email, phone, need, summary, channel, call_time)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (name, company, email, phone, need, summary, channel, call_time))
    return cur.lastrowid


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
