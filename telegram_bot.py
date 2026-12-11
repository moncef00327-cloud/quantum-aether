"""Public Telegram scan bot (2026-12-11).

A NEW, separate bot from the owner-alert bot (owner_telegram.py / TG_BOT_TOKEN).
A user messages the bot a domain; the bot runs the same scan engine and replies with
the grade, the HNDL verdict, a link to the signed receipt / full report, and the
conversion next step. Opt-in only (the user starts the chat) — never cold outreach.

Telegram delivers updates to  POST /hooks/telegram/<secret>  (we set the webhook with
a secret_token, so Telegram also sends the X-Telegram-Bot-Api-Secret-Token header; we
check both, constant-time). The bot stays completely inert until a token is configured.

Credentials (NEVER committed): /etc/quantum-aether/telegram_bot.json  {"token": "...",
"webhook_secret": "..."}  (0600), or env QS_TELEGRAM_BOT_TOKEN / QS_TELEGRAM_WEBHOOK_SECRET.
"""
import datetime as dt
import hmac
import json
import logging
import os
import re

import requests
from flask import abort, current_app, render_template_string, request, Response
from werkzeug.security import check_password_hash

log = logging.getLogger("quantum_saas.telegram_bot")

CONFIG_PATH = "/etc/quantum-aether/telegram_bot.json"
PER_CHAT_HOURLY = 12  # on-demand scans per chat per hour (abuse guard; bot does its own limiting)
SEND_URL = "https://api.telegram.org/bot{token}/sendMessage"

SCHEMA = """
CREATE TABLE IF NOT EXISTS telegram_scans (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id TEXT NOT NULL,
  domain TEXT NOT NULL DEFAULT '',
  scanned_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
CREATE INDEX IF NOT EXISTS telegram_scans_chat ON telegram_scans (chat_id, scanned_at);
CREATE TABLE IF NOT EXISTS telegram_starts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id TEXT NOT NULL,
  payload TEXT NOT NULL DEFAULT '',
  started_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
CREATE INDEX IF NOT EXISTS telegram_starts_payload ON telegram_starts (payload, started_at);
CREATE TABLE IF NOT EXISTS telegram_monitors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id TEXT NOT NULL,
  domain TEXT NOT NULL,
  last_grade TEXT NOT NULL DEFAULT '',
  lang TEXT NOT NULL DEFAULT 'en',
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  checked_at TEXT,
  UNIQUE(chat_id, domain));
CREATE INDEX IF NOT EXISTS telegram_monitors_active ON telegram_monitors (active, domain);
"""

MAX_MONITORS_PER_CHAT = 20

GRADE_EMOJI = {"A+": "\U0001F7E2", "A": "\U0001F7E2", "B": "\U0001F7E0", "C": "\U0001F7E0", "F": "\U0001F534"}

# A domain label like example.com / sub.example.co.uk (no scheme, no path).
DOMAIN_RE = re.compile(r"((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63})", re.I)


def init(conn):
    with conn:
        conn.executescript(SCHEMA)


def file_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _resolve(cfg_key, env_name, file_key):
    val = os.environ.get(env_name, "").strip()
    if val:
        return val
    try:
        # If the key is present in config (even if empty), it is authoritative — this keeps tests
        # isolated from a real /etc/quantum-aether/telegram_bot.json on the host.
        if cfg_key in current_app.config:
            return (current_app.config.get(cfg_key) or "").strip()
    except Exception:
        pass
    return str(file_config().get(file_key, "")).strip()


def bot_token():
    return _resolve("TELEGRAM_BOT_TOKEN", "QS_TELEGRAM_BOT_TOKEN", "token")


def webhook_secret():
    return _resolve("TELEGRAM_WEBHOOK_SECRET", "QS_TELEGRAM_WEBHOOK_SECRET", "webhook_secret")


def detect_lang(message):
    code = str(((message or {}).get("from") or {}).get("language_code") or "").lower()
    if code.startswith("ar"):
        return "ar"
    if code.startswith("de"):
        return "de"
    return "en"


def start_payload(text):
    """The deep-link attribution token in '/start <payload>' (t.me/<bot>?start=<payload>), or ''."""
    m = re.match(r"/start(?:@\w+)?(?:\s+(\S+))?", (text or "").strip(), re.I)
    return (m.group(1) if (m and m.group(1)) else "")[:64]


def extract_domain(text):
    """Pull a single domain out of free text; return it lowercased, or None."""
    if not text:
        return None
    t = text.strip()
    m = re.match(r"/scan(?:@\w+)?\s+(.+)", t, re.I)
    if m:
        t = m.group(1).strip()
    t = re.sub(r"^\s*https?://", "", t, flags=re.I)
    t = t.split("/")[0].split("?")[0].split("@")[-1].strip()
    m = DOMAIN_RE.search(t)
    return m.group(1).lower().rstrip(".") if m else None


def welcome(lang):
    if lang == "ar":
        return ("مرحباً بك في Quantum Aether 🛡️\n"
                "أرسل لي اسم نطاق (مثال: example.com) وأفحص فوراً حالة TLS وتبادل المفاتيح ما بعد الكمّ، "
                "وأعطيك درجة + إيصالاً موقّعاً يمكن التحقّق منه.\n"
                "اكتب /help للمساعدة.")
    if lang == "de":
        return ("Willkommen bei Quantum Aether 🛡️\n"
                "Senden Sie mir eine Domain (z. B. example.com) und ich prüfe sofort TLS und Post-Quanten-"
                "Schlüsselaustausch — mit Note und signiertem, prüfbarem Beleg.\n"
                "/help für Hilfe.")
    return ("Welcome to Quantum Aether 🛡️\n"
            "Send me a domain (e.g. example.com) and I'll check its TLS and post-quantum key exchange right away — "
            "with a grade and a signed, verifiable receipt.\n"
            "Type /help for help.")


def help_text(lang):
    if lang == "ar":
        return ("أرسل اسم نطاق فقط، مثل: example.com\n"
                "أو: /scan example.com\n"
                "الفحص مجاني وبلا تسجيل. النتيجة تشمل الدرجة ورابط الإيصال الموقّع.\n"
                "راقب نطاقاً: /monitor example.com — أنبّهك فور تغيّر الدرجة (/list لعرض مراقباتك).")
    if lang == "de":
        return ("Senden Sie einfach eine Domain, z. B. example.com\n"
                "oder: /scan example.com\n"
                "Der Scan ist kostenlos und ohne Anmeldung. Das Ergebnis enthält die Note und einen signierten Beleg.\n"
                "Domain überwachen: /monitor example.com — Alarm bei Notenänderung (/list zum Anzeigen).")
    return ("Just send a domain, e.g. example.com\n"
            "or: /scan example.com\n"
            "The scan is free and needs no signup. The result includes the grade and a signed-receipt link.\n"
            "Monitor a domain: /monitor example.com — I alert you on grade change (/list to see them).")


def ask_domain(lang):
    if lang == "ar":
        return "أرسل اسم نطاق صالحاً، مثل: example.com"
    if lang == "de":
        return "Bitte senden Sie eine gültige Domain, z. B. example.com"
    return "Please send a valid domain, e.g. example.com"


def rate_limited(lang):
    if lang == "ar":
        return "لقد أجريت عدداً كبيراً من الفحوص خلال الساعة الأخيرة. جرّب بعد قليل 🙏"
    if lang == "de":
        return "Zu viele Scans in der letzten Stunde. Bitte versuchen Sie es etwas später 🙏"
    return "You've run a lot of scans this hour. Please try again a little later 🙏"


def scan_error(lang, domain):
    if lang == "ar":
        return f"تعذّر فحص {domain} الآن (قد يكون غير متاح أو لا يستجيب على 443). تحقّق من الاسم وأعد المحاولة."
    if lang == "de":
        return f"{domain} konnte gerade nicht geprüft werden (evtl. nicht erreichbar auf Port 443). Bitte Name prüfen und erneut versuchen."
    return f"Couldn't scan {domain} right now (it may be unreachable on port 443). Check the name and try again."


def format_reply(summary, lang):
    """Build the trilingual result message from a scan_summary() dict."""
    grade = summary.get("grade", "?")
    domain = summary.get("domain", "")
    tls = summary.get("tls_version") or "?"
    kex = summary.get("key_exchange_group") or "?"
    url = summary.get("scan_url", "")
    emoji = GRADE_EMOJI.get(grade, "⚪")
    safe = grade in ("A", "A+")
    head = f"{emoji} {domain}"
    tech = f"TLS: {tls} · KX: {kex}"
    if lang == "ar":
        verdict = ("الدرجة A — تبادل مفاتيح ما بعد الكمّ مُلاحَظ. محميّ ضدّ «احصد الآن، فكّ لاحقاً» (HNDL)."
                   if safe else
                   f"الدرجة {grade} — تبادل مفاتيح كلاسيكي. معرّض لـ HNDL (احصد الآن، فكّ لاحقاً).")
        receipt = f"الإيصال الموقّع والتقرير الكامل:\n{url}"
        nxt = ("" if safe else
               "الخطوة التالية: تقرير الإصلاح الكامل ($49) · تدقيق كل النطاقات الفرعية (490 €) · مراقبة يومية.")
    elif lang == "de":
        verdict = ("Note A — Post-Quanten-Schlüsselaustausch beobachtet. Geschützt gegen Harvest-Now-Decrypt-Later (HNDL)."
                   if safe else
                   f"Note {grade} — klassischer Schlüsselaustausch. Anfällig für HNDL (Harvest Now, Decrypt Later).")
        receipt = f"Signierter Beleg & vollständiger Bericht:\n{url}"
        nxt = ("" if safe else
               "Nächster Schritt: vollständiger Fix-Bericht ($49) · Audit aller Subdomains (490 €) · tägliche Überwachung.")
    else:
        verdict = ("Grade A — post-quantum key exchange observed. Protected against Harvest Now, Decrypt Later (HNDL)."
                   if safe else
                   f"Grade {grade} — classical key exchange. Exposed to Harvest Now, Decrypt Later (HNDL).")
        receipt = f"Signed receipt & full report:\n{url}"
        nxt = ("" if safe else
               "Next step: full fix report ($49) · audit all subdomains (490 €) · daily monitoring.")
    return "\n".join(p for p in (head, verdict, tech, receipt, nxt) if p)


def send_message(token, chat_id, text, *, timeout=6.0, post_fn=None):
    if not token:
        return None
    sender = post_fn or requests.post
    try:
        resp = sender(SEND_URL.format(token=token),
                      json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
                      timeout=timeout)
        data = resp.json() if getattr(resp, "ok", False) else {}
        if isinstance(data, dict) and data.get("ok"):
            return (data.get("result") or {}).get("message_id")
        log.warning("telegram sendMessage failed (HTTP %s)", getattr(resp, "status_code", "?"))
    except Exception:
        log.warning("telegram sendMessage request error", exc_info=True)
    return None


def _within_limit(conn, chat_id):
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    n = conn.execute("SELECT COUNT(*) FROM telegram_scans WHERE chat_id=? AND scanned_at>=?",
                     (str(chat_id), since)).fetchone()[0]
    return n < PER_CHAT_HOURLY


def _record(conn, chat_id, domain):
    with conn:
        conn.execute("INSERT INTO telegram_scans (chat_id, domain) VALUES (?, ?)", (str(chat_id), domain))


def _record_start(conn, chat_id, payload):
    with conn:
        conn.execute("INSERT INTO telegram_starts (chat_id, payload) VALUES (?, ?)", (str(chat_id), payload or ""))


# ---- monitoring (v2): a chat subscribes to a domain; a daily worker alerts on grade change ----

def monitor_command(text):
    """Return (action, domain) for /monitor, /unmonitor, /list; else (None, None)."""
    t = (text or "").strip()
    m = re.match(r"/(monitor|unmonitor|watch|unwatch|list|monitors)(?:@\w+)?(?:\s+(.*))?$", t, re.I)
    if not m:
        return None, None
    cmd = m.group(1).lower()
    if cmd in ("list", "monitors"):
        return "list", None
    action = "monitor" if cmd in ("monitor", "watch") else "unmonitor"
    return action, extract_domain(m.group(2) or "")


def add_monitor(conn, chat_id, domain, grade, lang):
    cur = conn.execute("SELECT COUNT(*) FROM telegram_monitors WHERE chat_id=? AND active=1 AND domain<>?",
                       (str(chat_id), domain)).fetchone()[0]
    exists = conn.execute("SELECT active FROM telegram_monitors WHERE chat_id=? AND domain=?",
                          (str(chat_id), domain)).fetchone()
    if cur >= MAX_MONITORS_PER_CHAT and not exists:
        return "full"
    with conn:
        conn.execute(
            "INSERT INTO telegram_monitors (chat_id, domain, last_grade, lang, active, checked_at) "
            "VALUES (?,?,?,?,1,strftime('%Y-%m-%dT%H:%M:%SZ','now')) "
            "ON CONFLICT(chat_id, domain) DO UPDATE SET active=1, last_grade=excluded.last_grade, "
            "lang=excluded.lang, checked_at=excluded.checked_at",
            (str(chat_id), domain, grade or "", lang))
    return "added"


def remove_monitor(conn, chat_id, domain):
    with conn:
        cur = conn.execute("UPDATE telegram_monitors SET active=0 WHERE chat_id=? AND domain=? AND active=1",
                           (str(chat_id), domain))
    return cur.rowcount > 0


def list_monitors(conn, chat_id):
    return [(r[0], r[1]) for r in conn.execute(
        "SELECT domain, last_grade FROM telegram_monitors WHERE chat_id=? AND active=1 ORDER BY domain",
        (str(chat_id),))]


def monitor_added(lang, domain, grade):
    g = grade or "?"
    if lang == "ar":
        return (f"✅ أراقب {domain} (الدرجة الحالية {g}). سأنبّهك هنا فور تغيّرها.\n"
                f"أوقف بأي وقت: /unmonitor {domain}")
    if lang == "de":
        return (f"✅ Ich überwache {domain} (aktuelle Note {g}). Ich melde mich hier, sobald sie sich ändert.\n"
                f"Jederzeit stoppen: /unmonitor {domain}")
    return (f"✅ Monitoring {domain} (current grade {g}). I'll alert you here if it changes.\n"
            f"Stop anytime: /unmonitor {domain}")


def monitor_removed(lang, domain, ok):
    if ok:
        return {"ar": f"تم إيقاف مراقبة {domain}.", "de": f"Überwachung von {domain} gestoppt."}.get(lang, f"Stopped monitoring {domain}.")
    return {"ar": f"لم تكن تراقب {domain}.", "de": f"{domain} wurde nicht überwacht."}.get(lang, f"You weren't monitoring {domain}.")


def monitor_full(lang):
    return {"ar": f"بلغت الحدّ الأقصى ({MAX_MONITORS_PER_CHAT} نطاقاً). أوقف واحداً بـ /unmonitor.",
            "de": f"Limit erreicht ({MAX_MONITORS_PER_CHAT} Domains). Stoppen Sie eine mit /unmonitor.",
            }.get(lang, f"Limit reached ({MAX_MONITORS_PER_CHAT} domains). Remove one with /unmonitor.")


def monitor_list_reply(lang, rows):
    if not rows:
        return {"ar": "لا تراقب أي نطاق بعد. أرسل /monitor example.com",
                "de": "Noch keine Überwachung. Senden Sie /monitor example.com",
                }.get(lang, "No monitors yet. Send /monitor example.com")
    head = {"ar": "نطاقاتك المراقَبة:", "de": "Überwachte Domains:"}.get(lang, "Your monitored domains:")
    return head + "\n" + "\n".join(f"• {d} ({g or '?'})" for d, g in rows)


ADMIN_TEMPLATE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow"><title>Telegram bot — Quantum Aether admin</title>
<style>body{background:#0b1220;color:#e0eefc;font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.3rem}h2{font-size:1.05rem;margin-top:1.8rem;border-bottom:1px solid #21314a;padding-bottom:.3rem}
table{border-collapse:collapse;width:100%}td,th{padding:.35rem .6rem;border-bottom:1px solid #1b2740;text-align:left}
th{color:#8ae5f7}.big{font-size:1.6rem;font-weight:700;color:#67e8f9}.muted{color:#88a}</style></head><body>
<h1>Telegram bot activity</h1>
<p><span class="big">{{ total_starts }}</span> starts · <span class="big">{{ total_scans }}</span> scans · <span class="big">{{ monitors }}</span> active monitors</p>
<h2>Starts by channel (?start= attribution)</h2>
<table><tr><th>channel</th><th>count</th><th>last</th></tr>
{% for p,n,last in starts %}<tr><td>{{ p }}</td><td>{{ n }}</td><td class="muted">{{ last }}</td></tr>{% endfor %}
{% if not starts %}<tr><td colspan="3" class="muted">no starts yet</td></tr>{% endif %}</table>
<h2>Scans per day (last 30)</h2>
<table><tr><th>day</th><th>scans</th></tr>
{% for d,n in scans_by_day %}<tr><td>{{ d }}</td><td>{{ n }}</td></tr>{% endfor %}
{% if not scans_by_day %}<tr><td colspan="2" class="muted">no scans yet</td></tr>{% endif %}</table>
<h2>Top scanned domains</h2>
<table><tr><th>domain</th><th>scans</th></tr>
{% for d,n in top_dom %}<tr><td>{{ d }}</td><td>{{ n }}</td></tr>{% endfor %}
{% if not top_dom %}<tr><td colspan="2" class="muted">none</td></tr>{% endif %}</table>
</body></html>"""


def register(bp, deps):
    """deps: db, perform_scan, scan_summary (callables); optional admin gate:
    is_admin_visitor, admin_cookie_name, admin_cookie_value."""
    is_admin = deps.get("is_admin_visitor")
    cookie_name = deps.get("admin_cookie_name")
    cookie_value = deps.get("admin_cookie_value")

    @bp.post("/hooks/telegram/<secret>")
    def telegram_webhook(secret):
        want = webhook_secret()
        token = bot_token()
        if not want or not token:
            # Inert until the owner configures a bot: acknowledge so Telegram does not retry.
            return {"ok": True, "ignored": "not_configured"}
        header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not (hmac.compare_digest(str(secret), want) and hmac.compare_digest(header, want)):
            log.warning("telegram webhook: bad secret")
            return {"error": "bad_secret"}, 401
        update = request.get_json(force=True, silent=True) or {}
        message = update.get("message") or update.get("edited_message") or {}
        chat_id = (message.get("chat") or {}).get("id")
        text = (message.get("text") or "").strip()
        if chat_id is None or not text:
            return {"ok": True}
        lang = detect_lang(message)
        conn = deps["db"]()
        init(conn)
        low = text.lower()
        if low.startswith("/start"):
            _record_start(conn, chat_id, start_payload(text))
            send_message(token, chat_id, welcome(lang))
            return {"ok": True}
        if low.startswith("/help"):
            send_message(token, chat_id, help_text(lang))
            return {"ok": True}
        action, mdomain = monitor_command(text)
        if action == "list":
            send_message(token, chat_id, monitor_list_reply(lang, list_monitors(conn, chat_id)))
            return {"ok": True}
        if action in ("monitor", "unmonitor"):
            if not mdomain:
                send_message(token, chat_id, ask_domain(lang))
                return {"ok": True}
            if action == "unmonitor":
                send_message(token, chat_id, monitor_removed(lang, mdomain, remove_monitor(conn, chat_id, mdomain)))
                return {"ok": True}
            if not _within_limit(conn, chat_id):
                send_message(token, chat_id, rate_limited(lang))
                return {"ok": True}
            try:
                scan_id, result = deps["perform_scan"](mdomain, source="telegram", skip_rate_limit=True)
                _record(conn, chat_id, mdomain)
                grade = result.get("grade")
                if add_monitor(conn, chat_id, mdomain, grade, lang) == "full":
                    send_message(token, chat_id, monitor_full(lang))
                else:
                    send_message(token, chat_id, monitor_added(lang, mdomain, grade))
            except Exception as exc:
                log.info("telegram monitor scan failed for %s: %s", mdomain, exc)
                send_message(token, chat_id, scan_error(lang, mdomain))
            return {"ok": True}
        domain = extract_domain(text)
        if not domain:
            send_message(token, chat_id, ask_domain(lang))
            return {"ok": True}
        if not _within_limit(conn, chat_id):
            send_message(token, chat_id, rate_limited(lang))
            return {"ok": True}
        try:
            scan_id, result = deps["perform_scan"](domain, source="telegram", skip_rate_limit=True)
            summary = deps["scan_summary"](scan_id, result)
            _record(conn, chat_id, domain)
            send_message(token, chat_id, format_reply(summary, lang))
        except Exception as exc:
            log.info("telegram scan failed for %s: %s", domain, exc)
            send_message(token, chat_id, scan_error(lang, domain))
        return {"ok": True}

    @bp.get("/admin/telegram")
    def admin_telegram():
        set_cookie = False
        if not (is_admin and is_admin()):
            ph = current_app.config.get("ADMIN_PASSWORD_HASH")
            if not ph:
                abort(404)
            auth = request.authorization
            if not (auth and auth.username == "admin" and check_password_hash(ph, auth.password or "")):
                return Response(status=401, headers={
                    "WWW-Authenticate": 'Basic realm="Quantum Aether admin", charset="UTF-8"',
                    "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
            set_cookie = True
        conn = deps["db"]()
        init(conn)
        starts = conn.execute("SELECT COALESCE(NULLIF(payload,''),'(none)') p, COUNT(*) n, MAX(started_at) last "
                              "FROM telegram_starts GROUP BY p ORDER BY n DESC").fetchall()
        scans_by_day = conn.execute("SELECT substr(scanned_at,1,10) d, COUNT(*) n FROM telegram_scans "
                                    "GROUP BY d ORDER BY d DESC LIMIT 30").fetchall()
        top_dom = conn.execute("SELECT domain, COUNT(*) n FROM telegram_scans WHERE domain<>'' "
                               "GROUP BY domain ORDER BY n DESC LIMIT 15").fetchall()
        resp = current_app.make_response(render_template_string(
            ADMIN_TEMPLATE, starts=starts, scans_by_day=scans_by_day, top_dom=top_dom,
            monitors=conn.execute("SELECT COUNT(*) FROM telegram_monitors WHERE active=1").fetchone()[0],
            total_scans=conn.execute("SELECT COUNT(*) FROM telegram_scans").fetchone()[0],
            total_starts=conn.execute("SELECT COUNT(*) FROM telegram_starts").fetchone()[0]))
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        if set_cookie and cookie_name and cookie_value:
            resp.set_cookie(cookie_name, cookie_value(), max_age=365 * 24 * 3600,
                            httponly=True, secure=request.is_secure, samesite="Lax")
        return resp

    return telegram_webhook
