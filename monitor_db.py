# monitor_db.py
# تخزين اشتراكات المراقبة الشهرية: الحسابات والنطاقات المراقبة والتنبيهات (في ملف SQLite نفسه).
import hashlib
import json
import adoption
import secrets

SCHEMA = """
CREATE TABLE IF NOT EXISTS monitor_accounts (
    id                  TEXT PRIMARY KEY,
    email               TEXT NOT NULL,
    plan                TEXT NOT NULL,
    status              TEXT NOT NULL,               -- PENDING, TRIAL, TRIAL_ENDED, ACTIVE, CANCELLED, SUSPENDED, EXPIRED
    subscription_id     TEXT UNIQUE,
    token_hash          TEXT NOT NULL UNIQUE,        -- رابط لوحة التحكم السري؛ نحفظ بصمته فقط
    lang                TEXT NOT NULL DEFAULT 'en',
    last_manual_scan    TEXT,
    trial_ends_at       TEXT,                        -- نهاية التجربة المجانية (حسابات TRIAL فقط)
    trial_notice        INTEGER NOT NULL DEFAULT 0,  -- 1 = أُرسل تذكير اقتراب النهاية
    client_hash         TEXT,                        -- بصمة الاتصال الذي طلب التجربة (حد الطلبات)
    acquisition_variant TEXT,                        -- A/B offer arm; no visitor identity
    psa_email           TEXT,                        -- عنوان اختياري لفتح تذاكر PSA بالبريد
    webhook_url         TEXT,                        -- عنوان HTTPS اختياري لإشعارات Standard Webhooks
    webhook_endpoint_id TEXT,                        -- معرّف نقطة الاستقبال للتوقيع غير المتماثل Ed25519 (v2a)
    webhook_failures    INTEGER NOT NULL DEFAULT 0,  -- عدد حالات الفشل المتتالية لإيقاف النقطة المعطّلة تلقائياً
    webhook_disabled_at TEXT,                        -- وقت الإيقاف التلقائي عند الفشل المتكرر
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS monitor_accounts_email ON monitor_accounts (email);

CREATE TABLE IF NOT EXISTS monitor_domains (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id   TEXT NOT NULL REFERENCES monitor_accounts (id) ON DELETE CASCADE,
    domain       TEXT NOT NULL,
    customer     TEXT NOT NULL DEFAULT '',
    grade        TEXT,
    pq           INTEGER,
    days_left    INTEGER,
    error        TEXT,
    result_json  TEXT,
    checked_at   TEXT,
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (account_id, domain)
);

CREATE TABLE IF NOT EXISTS monitor_alerts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id  TEXT NOT NULL REFERENCES monitor_accounts (id) ON DELETE CASCADE,
    domain      TEXT NOT NULL,
    kind        TEXT NOT NULL,
    params_json TEXT NOT NULL,
    emailed     INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS monitor_alerts_account ON monitor_alerts (account_id, created_at);

-- رأي مستخدم التجربة من اللوحة (هل أفادته، هل ينوي الاشتراك، ملاحظة حرة). يُحذف مع الحساب.
CREATE TABLE IF NOT EXISTS trial_feedback (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id  TEXT NOT NULL REFERENCES monitor_accounts (id) ON DELETE CASCADE,
    liked       TEXT NOT NULL,
    subscribe   TEXT NOT NULL,
    note        TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- سجل كل فحص (دليل مؤرَّخ للمدققين). اسم النطاق محفوظ نصاً فيبقى السجل بعد حذف النطاق من اللوحة.
CREATE TABLE IF NOT EXISTS monitor_checks (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id       TEXT NOT NULL,
    domain           TEXT NOT NULL,
    checked_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    grade            TEXT,
    pq               INTEGER,               -- 1 مقاوم للكم، 0 تقليدي، NULL غير حاسم أو خطأ
    grp              TEXT,
    tls              TEXT,
    days_left        INTEGER,
    endpoints_total  INTEGER,
    endpoints_pq     INTEGER,
    mixed            INTEGER,
    error            TEXT,
    scanner_version  TEXT
);
CREATE INDEX IF NOT EXISTS monitor_checks_account ON monitor_checks (account_id, checked_at);

CREATE TABLE IF NOT EXISTS monitor_webhook_deliveries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id  TEXT NOT NULL REFERENCES monitor_accounts (id) ON DELETE CASCADE,
    msg_id      TEXT NOT NULL,
    event_type  TEXT NOT NULL,
    domain      TEXT NOT NULL,
    status_code INTEGER,
    ok          INTEGER NOT NULL DEFAULT 0,
    error       TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS monitor_webhook_deliveries_account ON monitor_webhook_deliveries (account_id, created_at);
"""


TRIAL_COLUMNS = (
    ("trial_ends_at", "TEXT"),
    ("trial_notice", "INTEGER NOT NULL DEFAULT 0"),
    ("client_hash", "TEXT"),
    ("acquisition_variant", "TEXT"),
    ("psa_email", "TEXT"),
    ("webhook_url", "TEXT"),
    ("webhook_endpoint_id", "TEXT"),
    ("webhook_failures", "INTEGER NOT NULL DEFAULT 0"),
    ("webhook_disabled_at", "TEXT"),
)

DOMAIN_EXTRA_COLUMNS = (("customer", "TEXT NOT NULL DEFAULT ''"),)


def init(conn):
    # قواعد أقدم: نضيف الأعمدة الجديدة دون المساس بأي بيانات حالية
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_accounts'").fetchone():
        cols = {r[1] for r in conn.execute("PRAGMA table_info(monitor_accounts)")}
        with conn:
            for name, decl in TRIAL_COLUMNS:
                if name not in cols:
                    conn.execute(f"ALTER TABLE monitor_accounts ADD COLUMN {name} {decl}")
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='monitor_domains'").fetchone():
        dcols = {r[1] for r in conn.execute("PRAGMA table_info(monitor_domains)")}
        with conn:
            for name, decl in DOMAIN_EXTRA_COLUMNS:
                if name not in dcols:
                    conn.execute(f"ALTER TABLE monitor_domains ADD COLUMN {name} {decl}")
    conn.executescript(SCHEMA)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_account(conn, email, plan, lang, consent_at=None, acquisition_variant=None):
    """ينشئ حساباً معلقاً حتى يؤكد PayPal الاشتراك. يعيد (المعرّف، الرمز السري).
    consent_at: وقت طلب المشترك الصريح لبدء الخدمة فوراً (§ 16 FAGG)."""
    account_id, token = "acc_" + secrets.token_urlsafe(12), secrets.token_urlsafe(32)
    with conn:
        conn.execute("INSERT INTO monitor_accounts (id, email, plan, status, token_hash, lang, consent_at, acquisition_variant)"
                     " VALUES (?, ?, ?, 'PENDING', ?, ?, ?, ?)",
                     (account_id, email, plan, hash_token(token), lang, consent_at, acquisition_variant))
    import partners; partners.attribute(conn, 'monitor', account_id)  # partner referral (2026-11-21)
    return account_id, token


def create_trial(conn, email, lang, consent_at, client_hash, trial_ends_at, plan="starter", acquisition_variant=None):
    """حساب تجربة مجانية بلا دفع. الرمز السري يُرسل بالبريد فقط (إثبات أن البريد لصاحبه)."""
    account_id, token = "acc_" + secrets.token_urlsafe(12), secrets.token_urlsafe(32)
    with conn:
        conn.execute("INSERT INTO monitor_accounts (id, email, plan, status, token_hash, lang, consent_at, client_hash, trial_ends_at, acquisition_variant)"
                     " VALUES (?, ?, ?, 'TRIAL', ?, ?, ?, ?, ?, ?)",
                     (account_id, email, plan, hash_token(token), lang, consent_at, client_hash, trial_ends_at, acquisition_variant))
    import partners; partners.attribute(conn, 'monitor', account_id)  # partner referral (2026-11-21)
    return account_id, token


def trials_by_client_since(conn, client_hash, since):
    return conn.execute("SELECT COUNT(*) FROM monitor_accounts WHERE client_hash = ? AND created_at >= ?",
                        (client_hash, since)).fetchone()[0]


def trials_since(conn, since):
    """عدد الحسابات (غير PENDING) المُنشأة منذ وقت معيّن — لحدّ التجربة التأسيسية. بلا وقت = كل الحسابات."""
    if since:
        return conn.execute("SELECT COUNT(*) FROM monitor_accounts WHERE status != 'PENDING' AND created_at >= ?",
                            (since,)).fetchone()[0]
    return conn.execute("SELECT COUNT(*) FROM monitor_accounts WHERE status != 'PENDING'").fetchone()[0]


def accounts_for_login(conn, email):
    """من يحق له استلام رابط لوحة التحكم: المشترك الفعّال، ومن في التجربة أو انتهت تجربته (ليشترك من اللوحة)."""
    rows = conn.execute("SELECT * FROM monitor_accounts WHERE email = ? AND status IN ('ACTIVE', 'TRIAL', 'TRIAL_ENDED')",
                        (email,)).fetchall()
    return [dict(r) for r in rows]


def has_account(conn, email):
    """أي حساب سابق بهذا البريد غير المعلّق (تجربة واحدة لكل بريد)."""
    return conn.execute("SELECT 1 FROM monitor_accounts WHERE email = ? AND status != 'PENDING' LIMIT 1", (email,)).fetchone() is not None


def has_trial_for_domain(conn, domain):
    """True if this domain is already attached to any non-pending trial or active monitoring account."""
    return conn.execute(
        "SELECT 1 FROM monitor_domains d JOIN monitor_accounts a ON a.id = d.account_id "
        "WHERE d.domain = ? AND a.status IN ('TRIAL', 'TRIAL_ENDED', 'ACTIVE') LIMIT 1",
        (domain,),
    ).fetchone() is not None


def trial_accounts(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM monitor_accounts WHERE status = 'TRIAL'").fetchall()]


def purge_ended_trials(conn, before_iso):
    """يحذف بيانات التجارب المنتهية بلا اشتراك بعد مدة الاحتفاظ (سياسة الخصوصية: 90 يوماً)."""
    ids = [r[0] for r in conn.execute("SELECT id FROM monitor_accounts WHERE status = 'TRIAL_ENDED' AND updated_at < ?",
                                      (before_iso,)).fetchall()]
    with conn:
        for account_id in ids:
            conn.execute("DELETE FROM monitor_webhook_deliveries WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM monitor_alerts WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM trial_feedback WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM monitor_checks WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM monitor_seeds WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM monitor_domains WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM monitor_accounts WHERE id = ?", (account_id,))
    return len(ids)


FEEDBACK_PER_DAY = 3


def add_feedback(conn, account_id, liked, subscribe, note):
    """يعيد False إن تجاوز الحساب حد الرسائل اليومي (حماية بريد صاحب الموقع من الإغراق)."""
    recent = conn.execute("SELECT COUNT(*) FROM trial_feedback WHERE account_id = ? AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-1 day')",
                          (account_id,)).fetchone()[0]
    if recent >= FEEDBACK_PER_DAY:
        return False
    with conn:
        conn.execute("INSERT INTO trial_feedback (account_id, liked, subscribe, note) VALUES (?, ?, ?, ?)",
                     (account_id, liked, subscribe, note))
    return True


def last_feedback(conn, account_id):
    row = conn.execute("SELECT * FROM trial_feedback WHERE account_id = ? ORDER BY id DESC LIMIT 1", (account_id,)).fetchone()
    return dict(row) if row else None


def mark_trial_notice(conn, account_id):
    with conn:
        conn.execute("UPDATE monitor_accounts SET trial_notice = 1 WHERE id = ?", (account_id,))


def set_plan(conn, account_id, plan, consent_at):
    with conn:
        conn.execute("UPDATE monitor_accounts SET plan = ?, consent_at = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')"
                     " WHERE id = ?", (plan, consent_at, account_id))


def set_token(conn, account_id, token, *, on_saved=None):
    """Stores a token that was already delivered (e.g. emailed successfully); the previous link stops working."""
    with conn:
        conn.execute("UPDATE monitor_accounts SET token_hash = ? WHERE id = ?", (hash_token(token), account_id))
        if on_saved:
            on_saved(conn)


def rotate_token(conn, account_id):
    token = secrets.token_urlsafe(32)
    with conn:
        conn.execute("UPDATE monitor_accounts SET token_hash = ? WHERE id = ?", (hash_token(token), account_id))
    return token


def get_account(conn, account_id):
    row = conn.execute("SELECT * FROM monitor_accounts WHERE id = ?", (account_id,)).fetchone()
    return dict(row) if row else None


def get_account_by_token(conn, token):
    row = conn.execute("SELECT * FROM monitor_accounts WHERE token_hash = ?", (hash_token(token),)).fetchone()
    return dict(row) if row else None


def active_accounts_by_email(conn, email):
    rows = conn.execute("SELECT * FROM monitor_accounts WHERE email = ? AND status = 'ACTIVE'", (email,)).fetchall()
    return [dict(r) for r in rows]


def accounts_with_subscription(conn):
    # SUSPENDED too: PayPal may resume a subscription (e.g. after a failed payment is retried), and the account must follow
    rows = conn.execute("SELECT * FROM monitor_accounts WHERE subscription_id IS NOT NULL"
                        " AND status IN ('ACTIVE', 'SUSPENDED')").fetchall()
    return [dict(r) for r in rows]


def set_status(conn, account_id, status, subscription_id=None):
    with conn:
        conn.execute("UPDATE monitor_accounts SET status = ?, subscription_id = COALESCE(?, subscription_id),"
                     " updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
                     (status, subscription_id, account_id))


def mark_manual_scan(conn, account_id, when_iso):
    with conn:
        conn.execute("UPDATE monitor_accounts SET last_manual_scan = ? WHERE id = ?", (when_iso, account_id))


def list_domains(conn, account_id):
    rows = conn.execute("SELECT * FROM monitor_domains WHERE account_id = ? ORDER BY domain", (account_id,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["result"] = json.loads(d.pop("result_json")) if d["result_json"] else None
        out.append(d)
    return out


def count_domains(conn, account_id):
    return conn.execute("SELECT COUNT(*) FROM monitor_domains WHERE account_id = ?", (account_id,)).fetchone()[0]


def add_domain(conn, account_id, domain, source="manual", customer=""):
    """يعيد True إن أُضيف، وFalse إن كان موجوداً. source: manual (يدوي، لا يُسحب أبداً) أو discovered (من جرد الأصول)."""
    with conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO monitor_domains (account_id, domain, source, customer) VALUES (?, ?, ?, ?)",
            (account_id, domain, source, customer or ""),
        )
    return cur.rowcount == 1


def set_domain_customer(conn, account_id, domain_id, customer):
    with conn:
        cur = conn.execute(
            "UPDATE monitor_domains SET customer = ? WHERE account_id = ? AND id = ?",
            (customer or "", account_id, domain_id),
        )
    return cur.rowcount == 1


def update_integrations(conn, account_id, *, psa_email="", webhook_url=""):
    """Save optional PSA ticket email and Standard Webhooks HTTPS URL for an account."""
    acct = get_account(conn, account_id)
    if not acct:
        return None
    endpoint_id = acct.get("webhook_endpoint_id")
    if webhook_url and not endpoint_id:
        endpoint_id = "ep_" + secrets.token_hex(8)
    elif not webhook_url:
        endpoint_id = acct.get("webhook_endpoint_id")
    with conn:
        conn.execute(
            "UPDATE monitor_accounts SET psa_email = ?, webhook_url = ?, webhook_endpoint_id = ?,"
            " webhook_failures = 0, webhook_disabled_at = NULL,"
            " updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
            (psa_email or None, webhook_url or None, endpoint_id if webhook_url else None, account_id),
        )
    return get_account(conn, account_id)


def record_webhook_delivery(conn, account_id, msg_id, event_type, domain, ok, status_code=None, error=None):
    with conn:
        conn.execute(
            "INSERT INTO monitor_webhook_deliveries (account_id, msg_id, event_type, domain, status_code, ok, error)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (account_id, msg_id, event_type, domain, status_code, 1 if ok else 0, (error or None)),
        )


def mark_webhook_result(conn, account_id, ok, disable_threshold=10):
    """Update consecutive failure count; returns True if the webhook was just auto-disabled."""
    if ok:
        with conn:
            conn.execute(
                "UPDATE monitor_accounts SET webhook_failures = 0, webhook_disabled_at = NULL WHERE id = ?",
                (account_id,),
            )
        return False
    row = conn.execute("SELECT webhook_failures, webhook_disabled_at FROM monitor_accounts WHERE id = ?", (account_id,)).fetchone()
    if not row:
        return False
    failures = int(row["webhook_failures"] or 0) + 1
    just_disabled = (failures >= disable_threshold) and not row["webhook_disabled_at"]
    with conn:
        if just_disabled:
            conn.execute(
                "UPDATE monitor_accounts SET webhook_failures = ?,"
                " webhook_disabled_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
                (failures, account_id),
            )
        else:
            conn.execute("UPDATE monitor_accounts SET webhook_failures = ? WHERE id = ?", (failures, account_id))
    return just_disabled


def recent_webhook_deliveries(conn, account_id, limit=15):
    rows = conn.execute(
        "SELECT * FROM monitor_webhook_deliveries WHERE account_id = ? ORDER BY id DESC LIMIT ?",
        (account_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def remove_domain(conn, account_id, domain_id):
    with conn:
        conn.execute("DELETE FROM monitor_domains WHERE account_id = ? AND id = ?", (account_id, domain_id))


CHECK_LOG = ("INSERT INTO monitor_checks (account_id, domain, grade, pq, grp, tls, days_left, endpoints_total, endpoints_pq,"
             " mixed, error, scanner_version) SELECT account_id, domain, ?, ?, ?, ?, ?, ?, ?, ?, ?, ? FROM monitor_domains WHERE id = ?")


def save_check(conn, domain_id, result=None, error=None):
    with conn:
        if result is not None:
            kx = result['key_exchange']
            tls = kx.get('version') or result['certificate'].get('negotiated_version')
            pq = None if adoption.is_unsure(kx, tls) else int(bool(kx.get('pq')))
            es = result.get("endpoint_summary") or {}
            conn.execute(CHECK_LOG, (result["grade"], pq, kx.get("group"), tls, result["certificate"].get("days_left"),
                                     es.get("total"), es.get("pq"), None if not es else int(bool(es.get("mixed"))),
                                     None, result.get("scanner_version"), domain_id))
            conn.execute(
                # pq keeps the last *determined* answer: an undetermined probe (None) must not erase it, otherwise
                # a later classical result could never raise PQ_LOST. The check log above keeps the raw None.
                "UPDATE monitor_domains SET grade = ?, pq = COALESCE(?, pq), days_left = ?, error = NULL, fail_streak = 0, result_json = ?,"
                " checked_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?",
                (result["grade"], pq, result["certificate"].get("days_left"),
                 json.dumps(result, ensure_ascii=False), domain_id))
        else:
            conn.execute(CHECK_LOG, (None, None, None, None, None, None, None, None, error, None, domain_id))
            conn.execute("UPDATE monitor_domains SET error = ?, fail_streak = fail_streak + 1,"
                         " checked_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE id = ?", (error, domain_id))


def check_history(conn, account_id, limit=None):
    """سجل الفحوص الأحدث أولاً."""
    sql = "SELECT * FROM monitor_checks WHERE account_id = ? ORDER BY checked_at DESC, id DESC"
    rows = conn.execute(sql + (" LIMIT ?" if limit else ""), (account_id, limit) if limit else (account_id,)).fetchall()
    return [dict(r) for r in rows]


def recent_domain_checks(conn, account_id):
    """Return the two latest measurements for each currently monitored domain."""
    rows = conn.execute("""
        SELECT * FROM (
            SELECT c.*, ROW_NUMBER() OVER (
                PARTITION BY c.domain ORDER BY c.checked_at DESC, c.id DESC
            ) AS position
            FROM monitor_checks c JOIN monitor_domains d
              ON d.account_id = c.account_id AND d.domain = c.domain
            WHERE c.account_id = ? AND d.checked_at IS NOT NULL AND c.checked_at >= d.created_at
        ) WHERE position <= 2 ORDER BY domain, position
    """, (account_id,))
    checks = {}
    for row in rows:
        checks.setdefault(row["domain"], []).append(dict(row))
    return checks


def prune_checks(conn, before_iso):
    with conn:
        return conn.execute("DELETE FROM monitor_checks WHERE checked_at < ?", (before_iso,)).rowcount


def add_alert(conn, account_id, domain, kind, params):
    with conn:
        conn.execute("INSERT INTO monitor_alerts (account_id, domain, kind, params_json) VALUES (?, ?, ?, ?)",
                     (account_id, domain, kind, json.dumps(params)))


def recent_alerts(conn, account_id, limit=50):
    rows = conn.execute("SELECT * FROM monitor_alerts WHERE account_id = ? ORDER BY id DESC LIMIT ?",
                        (account_id, limit)).fetchall()
    return [dict(r, params=json.loads(r["params_json"])) for r in rows]


def unsent_alerts(conn, account_id):
    rows = conn.execute("SELECT * FROM monitor_alerts WHERE account_id = ? AND emailed = 0 ORDER BY id",
                        (account_id,)).fetchall()
    return [dict(r, params=json.loads(r["params_json"])) for r in rows]


def mark_alerts_sent(conn, alert_ids):
    if not alert_ids:
        return
    with conn:
        conn.executemany("UPDATE monitor_alerts SET emailed = 1 WHERE id = ?", [(i,) for i in alert_ids])


def stats(conn, plans):
    """عدد المشتركين الفعّالين لكل خطة والدخل الشهري المتكرر المتوقع (MRR)."""
    rows = conn.execute("SELECT plan, COUNT(*) AS n FROM monitor_accounts WHERE status = 'ACTIVE' GROUP BY plan").fetchall()
    active = {r["plan"]: r["n"] for r in rows}
    mrr = sum(float(plans[p]["price"]) * n for p, n in active.items() if p in plans)
    cancelled = conn.execute("SELECT COUNT(*) FROM monitor_accounts WHERE status IN ('CANCELLED', 'SUSPENDED', 'EXPIRED')").fetchone()[0]
    trials = conn.execute("SELECT COUNT(*) FROM monitor_accounts WHERE status = 'TRIAL'").fetchone()[0]
    trials_ended = conn.execute("SELECT COUNT(*) FROM monitor_accounts WHERE status = 'TRIAL_ENDED'").fetchone()[0]
    return {"active": active, "active_total": sum(active.values()), "mrr": f"{mrr:.2f}", "churned": cancelled,
            "trials": trials, "trials_ended": trials_ended}


def recent_accounts(conn, limit=50):
    rows = conn.execute(
        "SELECT a.id, a.email, a.plan, a.status, a.created_at, a.updated_at,"
        " (SELECT COUNT(*) FROM monitor_domains d WHERE d.account_id = a.id) AS domains"
        " FROM monitor_accounts a WHERE a.status != 'PENDING' ORDER BY a.created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]
