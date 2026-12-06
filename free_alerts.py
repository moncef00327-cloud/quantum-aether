# free_alerts.py
# «نبّهني مجاناً»: تنبيه بريدي لنطاق واحد عند تغيّر وضعه (فقدان/كسب تبادل المفاتيح ما بعد الكمومي، تغيّر الدرجة،
# اقتراب انتهاء الشهادة). فحص أسبوعي. تأكيد مزدوج للبريد (DSGVO): لا رسائل قبل الضغط على رابط التأكيد.
# كل رسالة فيها رابط إلغاء بنقرة واحدة. الإلغاء يحذف البريد فوراً. الطلبات غير المؤكدة تُحذف بعد 7 أيام.
import datetime as dt
import hashlib
import secrets
from urllib.parse import quote

import monitor
import adoption

FREE_DOMAINS_PER_EMAIL = 1  # تأكيد نطاق جديد يستبدل القديم
REQUESTS_PER_CLIENT_PER_DAY = 5
CONFIRMATIONS_PER_EMAIL_PER_DAY = 3
CHECK_EVERY_DAYS = 7
PENDING_TTL_DAYS = 7

SCHEMA = """
CREATE TABLE IF NOT EXISTS free_alerts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL,
    domain        TEXT NOT NULL,
    lang          TEXT NOT NULL DEFAULT 'en',
    token_hash    TEXT NOT NULL UNIQUE,
    status        TEXT NOT NULL DEFAULT 'PENDING',   -- PENDING / ACTIVE
    client_hash   TEXT,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    confirmed_at  TEXT,
    consent_at    TEXT NOT NULL,
    last_checked  TEXT,
    last_grade    TEXT,
    last_pq       INTEGER,
    last_days_left INTEGER,
    last_error    TEXT
);
CREATE INDEX IF NOT EXISTS free_alerts_email ON free_alerts (email, status);
"""


def init(conn):
    conn.executescript(SCHEMA)


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def subscribe(conn, email, domain, lang, client_hash):
    """يعيد (token, None) أو (None, سبب الرفض). البريد والنطاق مُتحقق منهما مسبقاً."""
    email = email.strip().lower()
    day_ago = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent = conn.execute("SELECT COUNT(*) FROM free_alerts WHERE client_hash = ? AND created_at >= ?",
                          (client_hash, day_ago)).fetchone()[0]
    to_email = conn.execute("SELECT COUNT(*) FROM free_alerts WHERE email = ? AND status = 'PENDING' AND created_at >= ?",
                            (email, day_ago)).fetchone()[0]
    # حدّان: لكل اتصال، ولكل بريد (حتى لا يُستعمل النموذج لإغراق بريد شخص آخر برسائل التأكيد)
    if recent >= REQUESTS_PER_CLIENT_PER_DAY or to_email >= CONFIRMATIONS_PER_EMAIL_PER_DAY:
        return None, "rate_limited"
    active = conn.execute("SELECT domain FROM free_alerts WHERE email = ? AND status = 'ACTIVE'", (email,)).fetchall()
    if any(d == domain for (d,) in active):
        return None, "already_active"
    token = secrets.token_urlsafe(24)
    with conn:
        conn.execute("INSERT INTO free_alerts (email, domain, lang, token_hash, client_hash, consent_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (email, domain, lang, _hash(token), client_hash, _now()))
    return token, None


def get(conn, token):
    row = conn.execute("SELECT * FROM free_alerts WHERE token_hash = ?", (_hash(token),)).fetchone()
    return dict(row) if row else None


def confirm(conn, token, latest=None):
    """يفعّل التنبيه. latest = آخر نتيجة معروفة للنطاق (لتكون أساس المقارنة الأولى)، أو None."""
    alert = get(conn, token)
    if not alert:
        return None
    if alert["status"] != "ACTIVE":
        with conn:
            # التنبيه المجاني لنطاق واحد: تأكيد نطاق جديد يحلّ محل القديم (لا رفض مزعج)
            conn.execute("DELETE FROM free_alerts WHERE email = ? AND status = 'ACTIVE' AND id <> ?", (alert["email"], alert["id"]))
            conn.execute("DELETE FROM free_alerts WHERE email = ? AND status = 'PENDING' AND id <> ?", (alert["email"], alert["id"]))
            conn.execute("UPDATE free_alerts SET status = 'ACTIVE', confirmed_at = ? WHERE id = ?", (_now(), alert["id"]))
            if latest:
                _store(conn, alert["id"], latest)
    return get(conn, token)


def stop(conn, token):
    """إلغاء بنقرة: نحذف الصف كله (لا نحتفظ بالبريد)."""
    alert = get(conn, token)
    if alert:
        with conn:
            conn.execute("DELETE FROM free_alerts WHERE id = ?", (alert["id"],))
    return alert


def _store(conn, alert_id, result=None, error=None):
    if result is not None:
        kx = result['key_exchange']
        pq = None if adoption.is_unsure(kx, kx.get('version') or result['certificate'].get('negotiated_version')) else int(bool(kx.get('pq')))
        conn.execute("UPDATE free_alerts SET last_checked = ?, last_grade = ?, last_pq = ?, last_days_left = ?, last_error = NULL "
                     "WHERE id = ?", (_now(), result["grade"], pq,
                                      result["certificate"].get("days_left"), alert_id))
    else:
        conn.execute("UPDATE free_alerts SET last_checked = ?, last_error = ? WHERE id = ?", (_now(), str(error)[:200], alert_id))


def due(conn, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    cutoff = (now - dt.timedelta(days=CHECK_EVERY_DAYS) + dt.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cur = conn.execute("SELECT * FROM free_alerts WHERE status = 'ACTIVE' AND (last_checked IS NULL OR last_checked < ?)", (cutoff,))
    return [dict(r) for r in cur]


def prune_pending(conn, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    cutoff = (now - dt.timedelta(days=PENDING_TTL_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with conn:
        return conn.execute("DELETE FROM free_alerts WHERE status = 'PENDING' AND created_at < ?", (cutoff,)).rowcount


def check(conn, alert, scanner):
    """يفحص نطاق تنبيه واحد ويعيد قائمة التغييرات [(النوع، المعاملات)]. فشل الفحص لا يُنبّه (المجاني لا يراقب التوقف)."""
    previous = {"grade": alert["last_grade"], "pq": alert["last_pq"], "days_left": alert["last_days_left"]}
    try:
        result = scanner(alert["domain"])
    except Exception as exc:  # noqa: BLE001 — أي فشل يُسجَّل فقط
        with conn:
            _store(conn, alert["id"], error=exc)
        return []
    changes = monitor.diff(previous, result)
    with conn:
        _store(conn, alert["id"], result)
    return [c for c in changes if c[0] != "RECOVERED"]


# ---------------------------------------------------------------- الرسائل
_CONFIRM = {
    "en": ("Confirm your free alert for {domain}",
           "Hello,\n\nplease confirm that you want an email when the post-quantum TLS status of {domain} changes "
           "(we check it once a week):\n\n{confirm_url}\n\n"
           "Your dynamic PQC readiness badge (stays green while your alert or monitoring is active):\n"
           "[![Post-quantum TLS grade by Quantum Aether]({base}/badge/{domain}.svg)]({base}/verify/{domain})\n\n"
           "If you did not ask for this, ignore this email; "
           "nothing will be sent and the request is deleted after 7 days.\n\nQuantum Aether · {base}"),
    "ar": ("أكّد تنبيهك المجاني لـ {domain}",
           "مرحباً،\n\nأكّد من فضلك أنك تريد رسالة حين يتغيّر وضع TLS ما بعد الكمومي لـ {domain} "
           "(نفحصه مرة كل أسبوع):\n\n{confirm_url}\n\n"
           "شارتك الديناميكية الجاهزة لملف README أو موقعك (تبقى خضراء ونشطة طالما التنبيه أو الاشتراك مفعّل):\n"
           "[![Post-quantum TLS grade by Quantum Aether]({base}/badge/{domain}.svg)]({base}/verify/{domain})\n\n"
           "إن لم تطلب هذا فتجاهل الرسالة؛ لن نرسل شيئاً ويُحذف الطلب بعد 7 أيام.\n\n"
           "الأثير الكمومي · {base}"),
    "de": ("Bestätigen Sie Ihre kostenlose Benachrichtigung für {domain}",
           "Guten Tag,\n\nbitte bestätigen Sie, dass Sie eine E-Mail erhalten möchten, wenn sich der Post-Quanten-TLS-Status von "
           "{domain} ändert (wir prüfen einmal pro Woche):\n\n{confirm_url}\n\n"
           "Ihr dynamisches Post-Quanten-TLS-Badge für README oder Website:\n"
           "[![Post-quantum TLS grade by Quantum Aether]({base}/badge/{domain}.svg)]({base}/verify/{domain})\n\n"
           "Falls Sie das nicht angefordert haben, ignorieren "
           "Sie diese E-Mail; es wird nichts gesendet und die Anfrage nach 7 Tagen gelöscht.\n\nQuantum Aether · {base}"),
}

# Weekly drift alert = TEASER (2026-12-05): it says only THAT something changed (old grade -> new grade at most).
# What changed, why and how to fix it sit behind the Starter checkout (or the founding trial while its seat is open).
_ALERT = {
    "en": ("{domain}: post-quantum TLS status changed",
           "Hello,\n\nour weekly check of {domain} found a change: {change}\n\n"
           "What changed, why, and the exact fix come with monitoring (daily checks, certificate-expiry warnings, full details of every change — 80% off your first month, 5.80 € instead of 29 €):\n{subscribe_url}\n\n"
           "{founding}Stop these emails (one click, deletes your address): {stop_url}"),
    "ar": ("{domain}: تغيّر وضع TLS ما بعد الكمومي",
           "مرحباً،\n\nوجد فحصنا الأسبوعي لـ {domain} تغييراً: {change}\n\n"
           "ما الذي تغيّر ولماذا وخطوات الإصلاح الدقيقة ضمن المراقبة (فحص يومي، تحذير قبل انتهاء الشهادة، تفاصيل كاملة لكل تغيير — خصم 80% على أول شهر، 5.80 € بدل 29 €):\n{subscribe_url}\n\n"
           "{founding}أوقف هذه الرسائل (نقرة واحدة، يحذف بريدك): {stop_url}"),
    "de": ("{domain}: Post-Quanten-TLS-Status geändert",
           "Guten Tag,\n\nunsere wöchentliche Prüfung von {domain} hat eine Änderung festgestellt: {change}\n\n"
           "Was sich geändert hat, warum und die genaue Behebung sind Teil des Monitorings (tägliche Prüfung, Warnung vor Zertifikatsablauf, vollständige Details jeder Änderung — 80 % Rabatt im ersten Monat, 5,80 € statt 29 €):\n{subscribe_url}\n\n"
           "{founding}Diese E-Mails abbestellen (ein Klick, löscht Ihre Adresse): {stop_url}"),
}
_CHANGE_GRADE = {
    "en": "the grade changed from {old} to {new}.",
    "ar": "تغيّرت الدرجة من {old} إلى {new}.",
    "de": "die Note hat sich von {old} auf {new} geändert.",
}
_CHANGE_GENERIC = {
    "en": "the post-quantum TLS status changed.",
    "ar": "تغيّر وضع TLS ما بعد الكمومي.",
    "de": "der Post-Quanten-TLS-Status hat sich geändert.",
}
_FOUNDING = {
    "en": "Try daily monitoring free for 14 days (no card): {trial_url}\n\n",
    "ar": "جرّب المراقبة اليومية 14 يوماً مجاناً (بلا بطاقة): {trial_url}\n\n",
    "de": "Tägliches Monitoring 14 Tage gratis testen (ohne Karte): {trial_url}\n\n",
}


def _lang(lang):
    return lang if lang in ("en", "ar", "de") else "en"


def confirm_email(lang, domain, confirm_url, base):
    subject, body = _CONFIRM[_lang(lang)]
    return subject.format(domain=domain), body.format(domain=domain, confirm_url=confirm_url, base=base)


def alert_email(alert, changes, base, stop_url, founding_open=False):
    lang = _lang(alert["lang"])
    subject, body = _ALERT[lang]
    grade = next((params for kind, params in changes if kind == "GRADE_CHANGED"), None)
    change = (_CHANGE_GRADE[lang].format(old=grade["old"], new=grade["new"]) if grade else _CHANGE_GENERIC[lang])
    domain = alert["domain"]
    sub_q = f"?lang={lang}&domain={quote(domain, safe='')}"
    subscribe_url = f"{base}/monitoring{sub_q}&plan=starter#subscribe"
    founding = _FOUNDING[lang].format(trial_url=f"{base}/monitoring{sub_q}#trial") if founding_open else ""
    return subject.format(domain=domain), body.format(
        domain=domain, change=change, subscribe_url=subscribe_url, founding=founding, stop_url=stop_url)


def run(conn, scanner, mailer, base, founding_open=False):
    """للمهمة اليومية: يحذف الطلبات غير المؤكدة القديمة ويفحص ما حان موعده. يعيد (فُحص، أُرسل)."""
    prune_pending(conn)
    checked = sent = 0
    for alert in due(conn):
        changes = check(conn, alert, scanner)
        checked += 1
        if changes:
            # رمز الإلغاء مخزّن مجزّأً فقط: نصدر رمزاً جديداً لكل رسالة
            token = secrets.token_urlsafe(24)
            with conn:
                conn.execute("UPDATE free_alerts SET token_hash = ? WHERE id = ?", (_hash(token), alert["id"]))
            subject, text = alert_email(alert, changes, base, f"{base}/alerts/stop/{token}", founding_open)
            if mailer.send(alert["email"], subject, text):
                sent += 1
    return checked, sent
