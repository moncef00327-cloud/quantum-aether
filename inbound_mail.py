"""Replies to our mail: Resend receives everything sent to *@mail.ather-quantum.com (MX on that subdomain only;
the apex ather-quantum.com has no MX) and posts an "email.received" webhook here.

POST /hooks/resend/inbound
  * signature checked (Svix scheme Resend uses: svix-id, svix-timestamp, svix-signature; secret QS_RESEND_WEBHOOK_SECRET),
  * stores sender, recipient, subject and Resend's email id (the body stays in Resend: dashboard -> Emails -> Receiving),
  * auto-suppresses opt-outs ("stop"/"unsubscribe"/"abmelden"/Arabic equivalents in subject or unquoted body),
  * optionally sends an RFC 3834 loop-safe acknowledgement when QS_INBOUND_AUTO_REPLY=1 (strictly skipping noreply,
    ticketing/OOO auto-responders, opt-outs, own/owner addresses, and rate-limited to 1 reply per sender per 24h),
  * emails the owner a short notice. A QA message ("[qa-test]" in the subject, sent from one of our own domains)
    is stored as a test and does not notify or reply to anyone.
"""
import base64
import datetime as dt
import hashlib
import hmac
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request

from flask import current_app, request

import outreach_suppress
import owner_telegram

log = logging.getLogger("quantum_saas.inbound")

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbound_mail (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  webhook_id TEXT UNIQUE, email_id TEXT, received_at TEXT,
  from_addr TEXT NOT NULL DEFAULT '', to_addr TEXT NOT NULL DEFAULT '', subject TEXT NOT NULL DEFAULT '',
  is_test INTEGER NOT NULL DEFAULT 0, notified INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS inbound_mail_created ON inbound_mail (created_at);
CREATE TABLE IF NOT EXISTS inbound_auto_replies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sender TEXT NOT NULL,
  inbound_id INTEGER,
  sent_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX IF NOT EXISTS inbound_auto_replies_sender ON inbound_auto_replies (sender, sent_at);
"""
TOLERANCE_SECONDS = 300
OWN_DOMAINS = ("ather-quantum.com", "mail.ather-quantum.com", "ather-quatum.cloud")
TEST_MARK = "[qa-test]"
AUTO_REPLY_COOLDOWN_HOURS = 24
AUTO_REPLY_INBOX_PREFIXES = ("sales", "contact", "reply", "info", "partners", "partner", "hello", "support")
# A reply whose subject or unquoted body says stop/unsubscribe suppresses the sender for all outreach.
STOP_RE = re.compile(
    r"\b(stop|unsubscribe|remove me|opt[- ]?out|abmelden|do not contact|do not email|do not write|"
    r"no further emails?|nicht mehr kontaktieren)\b|إيقاف|ايقاف|الغاء|إلغاء",
    re.I,
)
AUTO_SENDER_RE = re.compile(
    r"^(no[-_.]?reply|do[-_.]?not[-_.]?reply|mailer[-_.]?daemon|postmaster|bounces?|return|notifications?|"
    r"alerts?|automated|auto[-_.]?reply|autoreply|daemon|newsletter|digest|marketing|noreply-.*|"
    r"tickets?|support[-_.]?bot|jira|zendesk|freshdesk|intercom|mailgun|sendgrid|resend|dmarc|rua|ruf|"
    r"calendar|invites?|webmaster|hostmaster|abuse|concierge|care|customer[-_.]?care|helpdesk|"
    r"service[-_.]?desk|kundenservice|servicecenter|supportdesk|cases?)$",
    re.I,
)
AUTO_SUBJECT_RE = re.compile(
    r"(\b(out of office|abwesenheitsnotiz|abwesend|automatische antwort|auto[- ]?reply|automatic reply|"
    r"undeliverable|delivery status|mail delivery|returned mail|failure notice|in bearbeitung|"
    r"auto-response|vacation|ooo:|auto:|info\s+ticket|case[- ]?nr\.?|e-mail-id:\s*\d+|"
    r"ticket\s*(created|received|opened|erstellt|eingegangen)|"
    r"thank you for contacting|we have received your|your request has been received|"
    r"vielen dank für ihre nachricht|ihre anfrage ist eingegangen|"
    r"eingangsbestätigung|empfangsbestätigung)\b|تم استلام طلبك|شكراً لتواصلك|شكرا لتواصلك|"
    r"\[[^\]]*(?:#|nr\.?:?\s*)\d{3,}[^\]]*\]|\[[A-Z]{2,8}-[A-Z0-9-]*\d{3,}[A-Z0-9-]*\])",
    re.I,
)
_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_GERMAN_RE = re.compile(
    r"[äöüßÄÖÜ]|\b(guten\s+tag|hallo|sehr\s+geehrte|vielen\s+dank|anfrage|bericht|angebot|"
    r"mit\s+freundlichen|rückmeldung|kunde|prüfung|überwachung|nis2|nisg)\b",
    re.I,
)
_QUOTE_HEADER_RE = re.compile(
    r"^(on .+ wrote:|am .+ schrieb .*:|el .+ escribi[oó]:|-{2,}\s*(original message|forwarded message|ursprüngliche nachricht)|"
    r"(from|de|von):\s+.+@.+|sent from my )",
    re.I,
)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def unquoted_reply_text(text):
    """Return only the sender's own reply lines (strip quoted original messages so our own footer never triggers STOP_RE)."""
    if not text:
        return ""
    lines = []
    for raw_line in str(text).splitlines():
        line = raw_line.strip()
        if line.startswith(">"):
            continue
        if _QUOTE_HEADER_RE.match(line):
            break
        lines.append(line)
    return "\n".join(lines).strip()


def _fetch_received_text(email_id, api_key, timeout=5.0):
    """Fetch received email plain text from Resend when webhook metadata omits body text."""
    if not (email_id and api_key):
        return ""
    req = urllib.request.Request(
        f"https://api.resend.com/emails/receiving/{email_id}",
        headers={"Authorization": f"Bearer {api_key}", "User-Agent": "QuantumAetherInbound/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, OSError, ValueError):
        return ""
    if not isinstance(payload, dict):
        return ""
    body = payload.get("text") or ""
    if not body and payload.get("html"):
        body = _HTML_TAG_RE.sub(" ", str(payload.get("html") or ""))
    return str(body)


def is_stop_reply(subject, body_text=""):
    """True if the subject or unquoted reply body requests opting out."""
    if STOP_RE.search(subject or ""):
        return True
    reply = unquoted_reply_text(body_text)
    return bool(reply and STOP_RE.search(reply))


def init(conn):
    conn.executescript(SCHEMA)


def verify(secret, msg_id, timestamp, signature_header, body, now=None):
    """True when one of the v1 signatures matches HMAC-SHA256(secret, "id.timestamp.body") and the time is fresh."""
    if not (secret and msg_id and timestamp and signature_header):
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    if abs((now if now is not None else time.time()) - ts) > TOLERANCE_SECONDS:
        return False
    raw = secret.split("_", 1)[1] if secret.startswith("whsec_") else secret
    try:
        key = base64.b64decode(raw)
    except (ValueError, TypeError):
        return False
    if isinstance(body, str):
        body = body.encode()
    expected = base64.b64encode(hmac.new(key, f"{msg_id}.{timestamp}.".encode() + body, hashlib.sha256).digest()).decode()
    for part in signature_header.split():
        version, _, sig = part.partition(",")
        if version == "v1" and hmac.compare_digest(sig, expected):
            return True
    return False


def sign(secret, msg_id, timestamp, body):
    """Test helper: the header value Resend would send."""
    raw = secret.split("_", 1)[1] if secret.startswith("whsec_") else secret
    if isinstance(body, str):
        body = body.encode()
    digest = hmac.new(base64.b64decode(raw), f"{msg_id}.{timestamp}.".encode() + body, hashlib.sha256).digest()
    return "v1," + base64.b64encode(digest).decode()


def _addr(value):
    if isinstance(value, list):
        return ", ".join(_addr(v) for v in value)[:500]
    if isinstance(value, dict):
        return str(value.get("email") or value.get("address") or "")[:254]
    return str(value or "")[:254]


def _extract_email(addr):
    raw = str(addr or "").strip()
    if "<" in raw and ">" in raw:
        raw = raw.rsplit("<", 1)[-1].split(">", 1)[0]
    return raw.strip().lower()


def is_test_mail(from_addr, subject):
    sender = _extract_email(from_addr)
    return TEST_MARK in (subject or "").lower() and sender.rpartition("@")[2] in OWN_DOMAINS


def is_own_mail(from_addr):
    """Our own notices and reports can land in this inbox: notifying about them would loop forever."""
    sender = _extract_email(from_addr)
    return sender.rpartition("@")[2] in OWN_DOMAINS


def _is_auto_headers(headers_obj):
    if not isinstance(headers_obj, dict):
        return False
    norm = {str(k).lower(): str(v).strip().lower() for k, v in headers_obj.items() if v is not None}
    auto_sub = norm.get("auto-submitted", "")
    if auto_sub and auto_sub != "no":
        return True
    if norm.get("precedence", "") in ("bulk", "junk", "list", "auto_reply", "auto-reply"):
        return True
    if norm.get("x-auto-response-suppress") or norm.get("x-autoreply") or norm.get("x-autorespond"):
        return True
    if norm.get("list-id") or norm.get("list-unsubscribe"):
        return True
    return False


def _recipient_allows_auto_reply(to_addr):
    for part in str(to_addr or "").split(","):
        email = _extract_email(part)
        if "@" not in email:
            continue
        local, _, dom = email.partition("@")
        if dom in OWN_DOMAINS and local in AUTO_REPLY_INBOX_PREFIXES:
            return True
    return False


def should_auto_reply(conn, row, body_text="", *, owner="", headers_obj=None, now=None):
    """Strict RFC 3834 loop-proof check before sending an inbound acknowledgement."""
    if not row or row.get("is_test"):
        return False, "test"
    sender = _extract_email(row.get("from_addr", ""))
    if "@" not in sender:
        return False, "invalid_sender"
    local, _, dom = sender.partition("@")
    if dom in OWN_DOMAINS:
        return False, "own_domain"
    if owner and sender == _extract_email(owner):
        return False, "owner"
    if not _recipient_allows_auto_reply(row.get("to_addr", "")):
        return False, "non_business_inbox"
    if AUTO_SENDER_RE.match(local):
        return False, "auto_sender"
    if AUTO_SUBJECT_RE.search(row.get("subject", "") or ""):
        return False, "auto_or_ticket_subject"
    if _is_auto_headers(headers_obj):
        return False, "auto_headers"
    if is_stop_reply(row.get("subject", ""), body_text):
        return False, "stop_reply"
    try:
        if outreach_suppress.is_suppressed(conn, sender):
            return False, "suppressed"
    except Exception:
        pass
    cutoff = (
        (now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(hours=AUTO_REPLY_COOLDOWN_HOURS)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent_hit = conn.execute(
        "SELECT 1 FROM inbound_auto_replies WHERE sender = ? AND sent_at >= ? LIMIT 1",
        (sender, cutoff),
    ).fetchone()
    if recent_hit:
        return False, "cooldown_24h"
    return True, "ok"


def detect_reply_lang(subject, body_text=""):
    blob = f"{subject or ''}\n{unquoted_reply_text(body_text)}"
    if _ARABIC_RE.search(blob):
        return "ar"
    if _GERMAN_RE.search(blob):
        return "de"
    return "en"


def build_auto_reply(row, body_text=""):
    """Build a concise, helpful, non-promotional acknowledgement in the sender's language (DE/AR/EN)."""
    lang = detect_reply_lang(row.get("subject", ""), body_text)
    raw_subj = (row.get("subject") or "").strip()
    clean_subj = re.sub(r"^(re|aw|fwd|wg)\s*:\s*", "", raw_subj, flags=re.I).strip()[:100]
    if lang == "de":
        subject = f"Re: {clean_subj}" if clean_subj else "Ihre Nachricht an Quantum Aether ist eingegangen"
        text = (
            "Guten Tag,\n\n"
            "vielen Dank für Ihre Nachricht an Quantum Aether. Wir haben Ihre Anfrage erhalten und melden uns "
            "persönlich innerhalb eines Werktags bei Ihnen.\n\n"
            "Falls Sie direkt prüfen oder Musterunterlagen ansehen möchten:\n"
            "- Kostenloser Live-TLS-1.3-/ML-KEM-Check (mit signierter Ed25519-Quittung): https://ather-quantum.com/?lang=de\n"
            "- Signierter Musterbericht: https://ather-quantum.com/sample-report?lang=de\n"
            "- Vollständiges Subdomain-Audit (490 €, PayPal / SEPA / EPS / Karte): https://ather-quantum.com/audit?lang=de\n"
            "- IT-Dienstleister / MSP White-Label-Pilot (290 €, bis 50 Hostnamen): https://ather-quantum.com/partners/msp-offer?lang=de\n\n"
            "Mit freundlichen Grüßen\n"
            "Quantum Aether Team\n"
            "https://ather-quantum.com"
        )
    elif lang == "ar":
        subject = f"Re: {clean_subj}" if clean_subj else "تم استلام رسالتك — Quantum Aether"
        text = (
            "مرحباً،\n\n"
            "شكراً لتواصلك مع Quantum Aether. تم استلام رسالتك وسيردّ عليك أحد أعضاء فريقنا شخصياً خلال يوم عمل واحد.\n\n"
            "إذا رغبت في تجربة الفحص الفوري أو الاطلاع على التفاصيل مباشرة:\n"
            "- فحص TLS 1.3 / ML-KEM الحيّ (بإيصال Ed25519 موقّع): https://ather-quantum.com/?lang=ar\n"
            "- نموذج التقرير الموقّع: https://ather-quantum.com/sample-report?lang=ar\n"
            "- تدقيق كامل للنطاقات الفرعية (490 € — PayPal / SEPA / Card): https://ather-quantum.com/audit?lang=ar\n"
            "- باقة الشركاء MSP White-Label Pilot (290 € حتى 50 نطاقاً): https://ather-quantum.com/partners/msp-offer?lang=ar\n\n"
            "مع التحية،\n"
            "Quantum Aether Team\n"
            "https://ather-quantum.com"
        )
    else:
        subject = f"Re: {clean_subj}" if clean_subj else "We received your message — Quantum Aether"
        text = (
            "Hello,\n\n"
            "Thank you for contacting Quantum Aether. We have received your message and a team member will "
            "follow up personally within one business day.\n\n"
            "In the meantime, if you would like to run a check or review our sample evidence:\n"
            "- Free live TLS 1.3 / X25519MLKEM768 check (Ed25519-signed receipt): https://ather-quantum.com\n"
            "- Signed sample report: https://ather-quantum.com/sample-report\n"
            "- Single-client organization audit (490 EUR, PayPal / SEPA / EPS / Card): https://ather-quantum.com/audit\n"
            "- MSP / IT-Partner white-label pilot (290 EUR, up to 50 hostnames): https://ather-quantum.com/partners/msp-offer\n\n"
            "Best regards,\n"
            "Quantum Aether Team\n"
            "https://ather-quantum.com"
        )
    return subject, text


def _send_auto_reply(mailer, sender_email, subject, text, inbound_id):
    hdrs = {"Auto-Submitted": "auto-replied", "X-Auto-Response-Suppress": "All"}
    try:
        return bool(mailer.send(
            sender_email, subject, text,
            message_headers=hdrs,
            idempotency_key=f"inbound-autoreply-{inbound_id}",
        ))
    except TypeError:
        return bool(mailer.send(sender_email, subject, text))


def store(conn, webhook_id, data):
    """Insert once per webhook delivery id; returns the row dict, or None if it was already stored."""
    row = {"webhook_id": webhook_id, "email_id": str(data.get("email_id") or data.get("id") or "")[:80],
           "received_at": str(data.get("created_at") or "")[:40], "from_addr": _addr(data.get("from")),
           "to_addr": _addr(data.get("to")), "subject": str(data.get("subject") or "")[:300]}
    row["is_test"] = int(is_test_mail(row["from_addr"], row["subject"]))
    with conn:
        cur = conn.execute("INSERT OR IGNORE INTO inbound_mail (webhook_id, email_id, received_at, from_addr, to_addr,"
                           " subject, is_test) VALUES (:webhook_id, :email_id, :received_at, :from_addr, :to_addr,"
                           " :subject, :is_test)", row)
    if not cur.rowcount:
        return None
    row["id"] = cur.lastrowid
    return row


def should_notify_telegram(row, body_text="", headers_obj=None):
    """True only for genuine human replies (skip test, own, DMARC, stop, OOO, ticketing, bots)."""
    if row.get("is_test"):
        return False
    sender = _extract_email(row.get("from_addr", ""))
    if "@" not in sender or is_own_mail(sender):
        return False
    local = sender.partition("@")[0]
    if AUTO_SENDER_RE.match(local):
        return False
    to_local = _extract_email(row.get("to_addr", "")).partition("@")[0]
    if to_local in ("dmarc", "postmaster", "abuse", "bounces", "rua", "ruf"):
        return False
    if AUTO_SUBJECT_RE.search(row.get("subject", "") or ""):
        return False
    if _is_auto_headers(headers_obj):
        return False
    if is_stop_reply(row.get("subject", ""), body_text):
        return False
    return True


def telegram_notice(row, body_text=""):
    """Concise Telegram alert for real human inbound email replies."""
    preview = unquoted_reply_text(body_text)[:600].strip()
    lines = [
        "📩 ردّ بريد بشري جديد!",
        f"من: {row.get('from_addr', '')}",
        f"إلى: {row.get('to_addr', '')}",
        f"الموضوع: {row.get('subject', '') or '(بدون موضوع)'}",
    ]
    if preview:
        lines.extend(["", preview])
    return "\n".join(lines)


def owner_notice(row, auto_replied=False, auto_reply_reason=""):
    subject = f"New reply: {row['subject'][:120] or '(no subject)'}"
    if auto_replied:
        status_line = "An automatic acknowledgement (RFC 3834) was sent to the sender."
    elif auto_reply_reason:
        status_line = f"Nothing was answered automatically (skipped: {auto_reply_reason})."
    else:
        status_line = "Nothing was answered automatically."
    text = (f"A reply arrived at {row['to_addr']}.\n\nFrom: {row['from_addr']}\nSubject: {row['subject']}\n"
            f"Received: {row['received_at']} (UTC)\nResend email id: {row['email_id']}\n\n"
            "Read the full message in the Resend dashboard: Emails > Receiving.\n"
            f"{status_line}\n\nQuantum Aether Team")
    return subject, text


def recent(conn, limit=20):
    try:
        return conn.execute("SELECT received_at, from_addr, to_addr, subject FROM inbound_mail WHERE is_test = 0 "
                            "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    except Exception:  # table missing on an old database: admin page still renders
        return []


def _auto_reply_enabled(deps):
    fn = deps.get("auto_reply_enabled")
    if callable(fn):
        return bool(fn())
    return os.environ.get("QS_INBOUND_AUTO_REPLY", "").strip().lower() in ("1", "true", "yes", "on")


def register(bp, deps):
    """deps: db, mailer (callable), owner (callable), secret (callable), optional resend_api_key, auto_reply_enabled."""

    @bp.post("/hooks/resend/inbound")
    def resend_inbound():
        secret = deps["secret"]()
        if not secret:
            return {"error": "not_configured"}, 503
        body = request.get_data(cache=False)
        h = request.headers
        if not verify(secret, h.get("svix-id", ""), h.get("svix-timestamp", ""), h.get("svix-signature", ""), body):
            log.warning("inbound webhook: bad signature")
            return {"error": "bad_signature"}, 401
        try:
            event = json.loads(body or b"{}")
        except ValueError:
            return {"error": "bad_json"}, 400
        if not isinstance(event, dict) or event.get("type") != "email.received":
            return {"ok": True, "ignored": True}
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        conn = deps["db"]()
        init(conn)
        row = store(conn, h.get("svix-id", "")[:100], data)
        if row is None:
            return {"ok": True, "duplicate": True}
        log.info("inbound mail stored: id=%s test=%s", row["id"], row["is_test"])
        body_text = ""
        if not row["is_test"] and not is_own_mail(row["from_addr"]):
            body_text = str(data.get("text") or "")
            if not body_text and data.get("html"):
                body_text = _HTML_TAG_RE.sub(" ", str(data.get("html") or ""))
            if not body_text and not STOP_RE.search(row["subject"] or "") and row["email_id"]:
                api_key_fn = deps.get("resend_api_key")
                api_key = api_key_fn() if callable(api_key_fn) else ""
                body_text = _fetch_received_text(row["email_id"], api_key)
            if is_stop_reply(row["subject"], body_text):
                try:
                    outreach_suppress.suppress(conn, row["from_addr"], "reply-stop")
                except Exception:  # never lose the reply because of the opt-out write
                    log.exception("inbound mail: could not record reply-stop")
        owner = deps["owner"]()
        auto_replied = False
        auto_reason = ""
        if _auto_reply_enabled(deps):
            ok_reply, auto_reason = should_auto_reply(
                conn, row, body_text, owner=owner, headers_obj=data.get("headers")
            )
            if ok_reply:
                sender_email = _extract_email(row["from_addr"])
                try:
                    ar_subj, ar_text = build_auto_reply(row, body_text)
                    if _send_auto_reply(deps["mailer"](), sender_email, ar_subj, ar_text, row["id"]):
                        with conn:
                            conn.execute(
                                "INSERT INTO inbound_auto_replies (sender, inbound_id) VALUES (?, ?)",
                                (sender_email, row["id"]),
                            )
                        auto_replied = True
                        log.info("inbound auto-reply sent: id=%s sender=%s", row["id"], sender_email)
                except Exception:
                    log.exception("inbound auto-reply failed: id=%s", row["id"])
            else:
                log.info("inbound auto-reply skipped: id=%s reason=%s", row["id"], auto_reason)
        if not row["is_test"] and owner and not is_own_mail(row["from_addr"]):
            subject, text = owner_notice(row, auto_replied=auto_replied, auto_reply_reason=auto_reason)
            if deps["mailer"]().send(owner, subject, text):
                with conn:
                    conn.execute("UPDATE inbound_mail SET notified = 1 WHERE id = ?", (row["id"],))
        if should_notify_telegram(row, body_text, headers_obj=data.get("headers")):
            try:
                is_testing = bool(current_app.config.get("TESTING"))
            except RuntimeError:
                is_testing = False
            owner_telegram.notify_async(telegram_notice(row, body_text), is_test=is_testing)
        return {"ok": True, "auto_replied": auto_replied}
