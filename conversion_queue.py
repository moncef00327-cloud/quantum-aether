"""Durable scan-to-conversion events and internal follow-up."""
import datetime as dt
import time

import outreach_suppress

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversion_queue (
    kind TEXT NOT NULL CHECK(kind IN ('preview', 'trial', 'paid')),
    reference TEXT NOT NULL,
    channel TEXT NOT NULL,
    scan_id TEXT,
    occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    processed_at TEXT,
    follow_up TEXT,
    PRIMARY KEY (kind, reference)
);
CREATE INDEX IF NOT EXISTS conversion_pending ON conversion_queue(occurred_at) WHERE processed_at IS NULL;
CREATE INDEX IF NOT EXISTS conversion_occurred ON conversion_queue(occurred_at);

CREATE TABLE IF NOT EXISTS conversion_delivery (
    route TEXT NOT NULL CHECK(route IN ('webhook', 'trial_followup')),
    kind TEXT NOT NULL,
    reference TEXT NOT NULL,
    due TEXT NOT NULL,
    available TEXT NOT NULL,
    expires TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    confirmed_at TEXT,
    state TEXT NOT NULL DEFAULT 'pending' CHECK(state IN ('pending', 'sent', 'skipped', 'failed')),
    PRIMARY KEY (route, kind, reference),
    FOREIGN KEY (kind, reference) REFERENCES conversion_queue(kind, reference)
);
CREATE INDEX IF NOT EXISTS conversion_delivery_ready ON conversion_delivery(available) WHERE state = 'pending';

CREATE TRIGGER IF NOT EXISTS conversion_capture_preview AFTER INSERT ON scan_evidence
BEGIN
    INSERT OR IGNORE INTO conversion_queue(kind, reference, channel, scan_id, occurred_at)
    SELECT 'preview', s.id, COALESCE(s.source, 'unattributed'), s.id, NEW.ready_at
    FROM scans s WHERE s.id = NEW.scan_id AND s.is_test = 0;
END;

CREATE TRIGGER IF NOT EXISTS conversion_capture_completed_order AFTER UPDATE OF status ON orders
WHEN NEW.status = 'COMPLETED' AND OLD.status <> 'COMPLETED' AND NEW.is_test = 0
BEGIN
    INSERT OR IGNORE INTO conversion_queue(kind, reference, channel, scan_id, occurred_at)
    SELECT 'paid', 'order:' || NEW.order_id, COALESCE(s.source, 'unattributed'), s.id, NEW.updated_at
    FROM scans s WHERE s.id = NEW.scan_id AND s.is_test = 0;
END;
"""


def init(conn):
    conn.executescript(SCHEMA)
    with conn:
        conn.execute("""
            INSERT OR IGNORE INTO conversion_queue(kind, reference, channel, scan_id, occurred_at)
            SELECT 'preview', s.id, COALESCE(s.source, 'unattributed'), s.id, e.ready_at
            FROM scan_evidence e JOIN scans s ON s.id = e.scan_id
            WHERE s.is_test = 0 AND e.ready_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
        """)
        conn.execute("""
            INSERT OR IGNORE INTO conversion_queue(kind, reference, channel, scan_id, occurred_at)
            SELECT 'paid', 'order:' || o.order_id, COALESCE(s.source, 'unattributed'), s.id, o.updated_at
            FROM orders o JOIN scans s ON s.id = o.scan_id
            WHERE s.is_test = 0 AND o.is_test = 0 AND o.status = 'COMPLETED'
              AND o.updated_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
        """)


def enqueue(conn, kind, reference, channel, scan_id=None):
    """Use the caller's transaction when enqueueing alongside a business write."""
    conn.execute(
        "INSERT OR IGNORE INTO conversion_queue(kind, reference, channel, scan_id) VALUES (?, ?, ?, ?)",
        (kind, reference, channel, scan_id),
    )


def process_batch(conn, limit=100, *, webhook=False):
    """Persist internal follow-up and completion in one idempotent update."""
    if not conn.execute("SELECT 1 FROM conversion_queue WHERE processed_at IS NULL LIMIT 1").fetchone():
        return 0
    with conn:
        rows = conn.execute("""
            UPDATE conversion_queue
            SET processed_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now'),
                follow_up = CASE kind
                    WHEN 'preview' THEN 'review_evidence'
                    WHEN 'trial' THEN 'check_onboarding'
                    WHEN 'paid' THEN 'review_delivery'
                END
            WHERE rowid IN (SELECT rowid FROM conversion_queue WHERE processed_at IS NULL
                            ORDER BY occurred_at, rowid LIMIT ?)
              AND processed_at IS NULL
            RETURNING kind, reference
        """, (limit,)).fetchall()
        if webhook:
            conn.executemany("""
                INSERT OR IGNORE INTO conversion_delivery(route, kind, reference, due, available, expires)
                VALUES ('webhook', ?, ?, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'),
                        strftime('%Y-%m-%dT%H:%M:%SZ', 'now'),
                        strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '+12 hours'))
            """, [(row["kind"], row["reference"]) for row in rows])
    return len(rows)


def schedule_trial_followup(conn, account_id):
    """Call in the same transaction that records the explicitly opted-in trial."""
    conn.execute("""
        INSERT OR IGNORE INTO conversion_delivery(route, kind, reference, due, available, expires)
        VALUES ('trial_followup', 'trial', ?,
                strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '+48 hours'),
                strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '+48 hours'),
                strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '+60 hours'))
    """, (account_id,))


def confirm_trial_followup(conn, account_id):
    sql = "FROM conversion_delivery WHERE route = 'trial_followup' AND kind = 'trial' AND reference = ? AND state = 'pending' AND confirmed_at IS NULL"
    if conn.execute("SELECT 1 " + sql, (account_id,)).fetchone():
        with conn:
            conn.execute("""
                UPDATE conversion_delivery SET confirmed_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                WHERE route = 'trial_followup' AND kind = 'trial' AND reference = ? AND confirmed_at IS NULL
            """, (account_id,))


def claim_delivery(conn):
    if not conn.execute("""SELECT 1 FROM conversion_delivery WHERE state = 'pending'
                         AND available <= strftime('%Y-%m-%dT%H:%M:%SZ', 'now') LIMIT 1""").fetchone():
        return None
    with conn:
        return conn.execute("""
            UPDATE conversion_delivery SET attempts = attempts + 1,
                available = strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '+3 minutes')
            WHERE rowid = (SELECT rowid FROM conversion_delivery WHERE state = 'pending'
                           AND available <= strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                           ORDER BY available LIMIT 1)
            RETURNING route, kind, reference, attempts, confirmed_at,
                      expires <= strftime('%Y-%m-%dT%H:%M:%SZ', 'now') AS expired
        """).fetchone()


def finish_delivery(conn, job, state):
    retry_seconds = min(1800, 30 * (2 ** min(job["attempts"], 6)))
    with conn:
        conn.execute("""
            UPDATE conversion_delivery SET state = ?,
                available = strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?)
            WHERE route = ? AND kind = ? AND reference = ? AND attempts = ?
        """, (state, f"+{retry_seconds} seconds",
              job["route"], job["kind"], job["reference"], job["attempts"]))


def snapshot(conn):
    rows = conn.execute("""
        SELECT CASE
              WHEN channel IN ('mcp', 'mcp_scan') THEN 'mcp'
              WHEN channel IN ('a2a', 'acp', 'ucp', 'api', 'x402', 'unattributed') THEN channel
              WHEN channel = 'pack' THEN 'pack'
              ELSE 'web'
            END AS source,
            SUM(kind = 'preview') AS previews,
            SUM(kind = 'trial') AS trials,
            SUM(kind = 'paid') AS payments
        FROM conversion_queue
        WHERE processed_at IS NOT NULL AND occurred_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
        GROUP BY source ORDER BY previews DESC, trials DESC, payments DESC, source
    """).fetchall()
    counts = conn.execute("SELECT COUNT(*) FROM conversion_queue WHERE processed_at IS NULL").fetchone()[0]
    deliveries = [dict(row) for row in conn.execute("""
        SELECT route, state, COUNT(*) AS count FROM conversion_delivery
        WHERE due >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
        GROUP BY route, state ORDER BY route, state
    """)]
    recent = [dict(row) for row in conn.execute("""
        WITH latest AS (
            SELECT kind, channel, scan_id, occurred_at, processed_at
            FROM conversion_queue
            WHERE occurred_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-30 days')
            ORDER BY occurred_at DESC, rowid DESC LIMIT 20
        )
        SELECT l.kind, l.channel, l.occurred_at, l.processed_at IS NOT NULL AS processed, s.domain
        FROM latest l LEFT JOIN scans s ON s.id = l.scan_id
        ORDER BY l.occurred_at DESC
    """)]
    return {"rows": [dict(row) for row in rows], "pending": counts, "deliveries": deliveries,
            "recent": recent}


def _utc_iso(now=None, *, offset_hours=0):
    if now is None:
        base = dt.datetime.now(dt.timezone.utc)
    elif isinstance(now, str):
        base = dt.datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    elif now.tzinfo is None:
        base = now.replace(tzinfo=dt.timezone.utc)
    else:
        base = now.astimezone(dt.timezone.utc)
    if offset_hours:
        base = base + dt.timedelta(hours=offset_hours)
    return base.strftime("%Y-%m-%dT%H:%M:%SZ")


def summary_followup_track(grade):
    g = (grade or "").strip().upper()
    if g == "A":
        return "A"
    if g == "F":
        return "F"
    return "BC"


def lead_stop_reason(conn, lead, *, now=None):
    """Evaluate all stop conditions right before sending a Day 1/3/6 follow-up."""
    if int(lead["consent"] or 0) != 1:
        return "no_consent"
    if lead["superseded_at"]:
        return "superseded"
    ts = _utc_iso(now)
    if lead["unsubscribed_at"] or outreach_suppress.is_suppressed(conn, email=lead["email"]):
        if not lead["unsubscribed_at"]:
            with conn:
                conn.execute(
                    "UPDATE scan_summary_leads SET unsubscribed_at = ? WHERE id = ? AND unsubscribed_at IS NULL",
                    (ts, lead["id"]),
                )
        return "unsubscribed"
    purchased = lead["report_purchased_at"] or conn.execute(
        """
        SELECT 1 FROM orders o
        LEFT JOIN scans s ON s.id = o.scan_id
        WHERE o.status = 'COMPLETED'
          AND (
            o.scan_id = ?
            OR lower(COALESCE(s.domain, '')) = lower(?)
          )
        LIMIT 1
        """,
        (lead["scan_id"], lead["domain"]),
    ).fetchone()
    if purchased:
        if not lead["report_purchased_at"]:
            with conn:
                conn.execute(
                    "UPDATE scan_summary_leads SET report_purchased_at = ? WHERE id = ? AND report_purchased_at IS NULL",
                    (ts, lead["id"]),
                )
        return "purchased"
    trial_started = lead["trial_started_at"] or conn.execute(
        "SELECT 1 FROM monitor_accounts WHERE lower(email) = lower(?) AND status IN ('TRIAL', 'ACTIVE') LIMIT 1",
        (lead["email"],),
    ).fetchone()
    if trial_started:
        if not lead["trial_started_at"]:
            with conn:
                conn.execute(
                    "UPDATE scan_summary_leads SET trial_started_at = ? WHERE id = ? AND trial_started_at IS NULL",
                    (ts, lead["id"]),
                )
        return "trial_started"
    return None


def next_due_summary_followups(conn, *, now=None, limit=50):
    """Return due (lead_dict, day) pairs from scan_summary_leads ordered oldest-first."""
    cut24 = _utc_iso(now, offset_hours=-24)
    cut72 = _utc_iso(now, offset_hours=-72)
    cut144 = _utc_iso(now, offset_hours=-144)
    rows = conn.execute(
        """
        SELECT *,
               CASE
                 WHEN day1_sent = 0 AND created_at <= ? THEN 1
                 WHEN day1_sent = 1 AND day3_sent = 0 AND created_at <= ?
                      AND (day1_sent_at IS NULL OR day1_sent_at <= ?) THEN 3
                 WHEN upper(grade) != 'A' AND day3_sent = 1 AND day6_sent = 0 AND created_at <= ?
                      AND (day3_sent_at IS NULL OR day3_sent_at <= ?) THEN 6
                 ELSE NULL
               END AS due_day
        FROM scan_summary_leads
        WHERE consent = 1
          AND superseded_at IS NULL
          AND unsubscribed_at IS NULL
          AND report_purchased_at IS NULL
          AND trial_started_at IS NULL
          AND (
            (day1_sent = 0 AND created_at <= ?)
            OR (day1_sent = 1 AND day3_sent = 0 AND created_at <= ?
                AND (day1_sent_at IS NULL OR day1_sent_at <= ?))
            OR (upper(grade) != 'A' AND day3_sent = 1 AND day6_sent = 0 AND created_at <= ?
                AND (day3_sent_at IS NULL OR day3_sent_at <= ?))
          )
        ORDER BY created_at ASC, id ASC
        LIMIT ?
        """,
        (cut24, cut72, cut24, cut144, cut24, cut24, cut72, cut24, cut144, cut24, limit),
    ).fetchall()
    out = []
    for row in rows:
        item = dict(row)
        due_day = item.pop("due_day", None)
        if due_day in (1, 3, 6):
            out.append((item, due_day))
    return out


def mark_summary_followup_sent(conn, lead_id, day, *, now=None):
    if day not in (1, 3, 6):
        raise ValueError(f"Unsupported follow-up day: {day}")
    ts = _utc_iso(now)
    with conn:
        conn.execute(
            f"UPDATE scan_summary_leads SET day{day}_sent = 1, day{day}_sent_at = ? "
            f"WHERE id = ? AND day{day}_sent = 0",
            (ts, lead_id),
        )


def summary_sent_today(conn, *, now=None):
    day_prefix = _utc_iso(now)[:10]
    row = conn.execute(
        """
        SELECT
          (SELECT COUNT(*) FROM scan_summary_leads WHERE day1_sent = 1 AND substr(day1_sent_at, 1, 10) = ?)
          + (SELECT COUNT(*) FROM scan_summary_leads WHERE day3_sent = 1 AND substr(day3_sent_at, 1, 10) = ?)
          + (SELECT COUNT(*) FROM scan_summary_leads WHERE day6_sent = 1 AND substr(day6_sent_at, 1, 10) = ?)
        """,
        (day_prefix, day_prefix, day_prefix),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def run(conn, stop, interval=2, *, webhook=False, deliver=None, on_tick=None, tick_interval=3600):
    last_tick = None
    while not stop.is_set():
        try:
            count = process_batch(conn, webhook=webhook)
            job = claim_delivery(conn) if deliver else None
            if job:
                state = "failed" if job["expired"] else deliver(job)
                finish_delivery(conn, job, state)
                count += 1
            if on_tick:
                now_mono = time.monotonic()
                if last_tick is None or (now_mono - last_tick) >= tick_interval:
                    last_tick = now_mono
                    on_tick()
        except Exception:
            conn.rollback()
            raise  # systemd restarts the worker; pending rows remain durable
        if not count:
            stop.wait(interval)
