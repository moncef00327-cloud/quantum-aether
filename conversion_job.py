"""Process durable internal events and consented conversion deliveries."""
from contextlib import closing
import hashlib
import logging
import os
from pathlib import Path
import signal
from threading import Event

import conversion_queue
from mailer import Mailer
import monitor_webhooks
import outreach_suppress
import sales_db

log = logging.getLogger(__name__)
EVENT_TYPES = {"preview": "scan.evidence_ready", "trial": "monitoring.trial_created", "paid": "payment.confirmed"}
COPY = {
    "ar": ("هل تحتاج مساعدة في تجربة المراقبة؟",
           "بدأت تجربة المراقبة قبل يومين. افتح لوحة المراقبة لمراجعة نتائجك، أو رد على هذه الرسالة إذا احتجت مساعدة.",
           "لوحة المراقبة", "إلغاء المتابعة"),
    "de": ("Benötigen Sie Hilfe beim Monitoring-Test?",
           "Ihr Monitoring-Test hat vor zwei Tagen begonnen. Öffnen Sie das Dashboard, um Ihre Ergebnisse zu sehen, oder antworten Sie auf diese E-Mail.",
           "Monitoring-Dashboard", "Weitere Nachrichten abbestellen"),
    "en": ("Need help with your monitoring trial?",
           "Your monitoring trial started two days ago. Open the dashboard to review your results, or reply to this email if you need help.",
           "Monitoring dashboard", "Unsubscribe"),
}


def deliver_trial_followup(conn, job, mailer, base, secret):
    if not job["confirmed_at"]:
        return "skipped"
    account = conn.execute("SELECT email, lang, status FROM monitor_accounts WHERE id = ?", (job["reference"],)).fetchone()
    if not account or account["status"] != "TRIAL" or outreach_suppress.is_suppressed(conn, email=account["email"]):
        return "skipped"
    if not mailer.enabled or not secret:
        return "pending"
    email = account["email"]
    lang = account["lang"] if account["lang"] in COPY else "en"
    subject, intro, dashboard, unsubscribe = COPY[lang]
    text = (f"{intro}\n\n{dashboard}: {base}/monitoring?lang={lang}#login\n"
            f"{unsubscribe}: {outreach_suppress.unsubscribe_url(base, email, secret)}")
    sent = mailer.send(
        email, subject, text,
        message_headers=outreach_suppress.list_unsubscribe_headers(base, email, secret),
        idempotency_key=f"trial-followup/{job['reference']}",
    )
    return "sent" if sent else "pending"


def deliver_conversion_webhook(conn, job, url, base, data_dir, *, sender=None):
    if not url:
        return "skipped"
    event = conn.execute("""
        SELECT channel, scan_id, occurred_at FROM conversion_queue WHERE kind = ? AND reference = ?
    """, (job["kind"], job["reference"])).fetchone()
    if not event:
        return "skipped"
    event_id = "qa_conversion_" + hashlib.sha256(f"{job['kind']}:{job['reference']}".encode()).hexdigest()[:32]
    endpoint_id = "qa_conversion"
    payload = {
        "id": event_id, "type": EVENT_TYPES[job["kind"]], "timestamp": event["occurred_at"],
        "endpoint_id": endpoint_id, "issuer": base, "jwks_uri": f"{base}/.well-known/jwks.json",
        "data": {"source": event["channel"], "scan_id": event["scan_id"]},
    }
    try:
        body, headers, _ = monitor_webhooks.sign_webhook(
            endpoint_id, payload, data_dir=data_dir, msg_id=event_id,
            key_path=os.getenv("QA_SIGNING_KEY_PATH"), kid=os.getenv("QA_SIGNING_KID"),
        )
        ok, status, error = monitor_webhooks.deliver_webhook(url, body, headers, sender=sender, max_attempts=1)
    except Exception:
        log.warning("Unable to sign or send conversion webhook %s", event_id)
        return "pending"
    if ok:
        return "sent"
    if error == "blocked_or_invalid_webhook_url" or (status and 400 <= status < 500 and status not in (408, 429)):
        return "failed"
    return "pending"


def main():
    logging.basicConfig(level=logging.INFO)
    stop = Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    data_dir = Path(os.environ["QS_DATA_DIR"])
    base = os.getenv("QS_PUBLIC_URL", "https://ather-quantum.com").rstrip("/")
    webhook_url = os.getenv("QS_CONVERSION_WEBHOOK_URL", "").strip()
    mailer = Mailer(os.getenv("RESEND_API_KEY", ""), os.getenv("QS_MAIL_FROM", ""),
                    os.getenv("QS_REPLY_TO", ""), fallback_sender=os.getenv("QS_MAIL_FROM_FALLBACK", ""),
                    site_url=base)
    with closing(sales_db.connect(str(data_dir / "quantum_saas.db"))) as conn:
        def deliver(job):
            if job["route"] == "webhook":
                return deliver_conversion_webhook(conn, job, webhook_url, base, data_dir)
            return deliver_trial_followup(conn, job, mailer, base, os.getenv("QS_HASH_SALT", ""))

        log.info("Conversion worker ready (external webhook configured: %s)", bool(webhook_url))
        conversion_queue.run(conn, stop, webhook=bool(webhook_url), deliver=deliver)


if __name__ == "__main__":
    main()
