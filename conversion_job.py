"""Process durable internal events and consented conversion deliveries."""
from contextlib import closing
import hashlib
import html as html_lib
import logging
import os
from pathlib import Path
import signal
from threading import Event
from urllib.parse import quote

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


def _summary_html(lang, paragraphs, *, cta_url=None, cta_label=None, unsub_url=None,
                  cta_bg="#0f766e", note_line=None):
    is_ar = lang == "ar"
    direction = "rtl" if is_ar else "ltr"
    align = "right" if is_ar else "left"
    body_parts = [
        f'<p style="margin:0 0 12px;line-height:1.6;color:#1e293b">{html_lib.escape(p)}</p>'
        for p in paragraphs
    ]
    if note_line:
        body_parts.append(
            f'<p style="margin:12px 0;padding:10px 12px;background:#f8fafc;border-radius:6px;'
            f'border:1px solid #e2e8f0;font-size:13px;line-height:1.55;color:#475569">'
            f'{html_lib.escape(note_line)}</p>'
        )
    if cta_url and cta_label:
        body_parts.append(
            f'<p style="margin:16px 0">'
            f'<a href="{html_lib.escape(cta_url, quote=True)}" '
            f'style="display:inline-block;background:{cta_bg};color:#ffffff;text-decoration:none;'
            f'font-weight:700;padding:11px 18px;border-radius:8px">{html_lib.escape(cta_label)}</a></p>'
        )
    unsub_label = "إلغاء الاشتراك" if is_ar else "Unsubscribe"
    footer_unsub = (
        f'<br><a href="{html_lib.escape(unsub_url, quote=True)}" '
        f'style="color:#64748b">{unsub_label}</a>'
        if unsub_url else ""
    )
    return (
        f'<div dir="{direction}" style="font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;'
        f'max-width:600px;margin:0 auto;padding:20px;text-align:{align};background:#ffffff;color:#0f172a">'
        f'{"".join(body_parts)}'
        f'<hr style="border:none;border-top:1px solid #e2e8f0;margin:18px 0 12px">'
        f'<p style="margin:0;font-size:12px;color:#64748b;line-height:1.6">'
        f'Quantum Aether &mdash; ather-quantum.com{footer_unsub}</p></div>'
    )


def render_summary_followup(lead, day, base, secret):
    """Render Day 1/3/6 follow-up email (EN or AR) strictly from the lead's stored lang and grade."""
    track = conversion_queue.summary_followup_track(lead["grade"])
    if track == "A" and day == 6:
        raise ValueError("Grade A leads never receive a Day 6 follow-up email")
    if day not in (1, 3, 6):
        raise ValueError(f"Unsupported follow-up day: {day}")

    base_url = base.rstrip("/")
    domain = lead["domain"]
    grade = (lead["grade"] or "").strip().upper() or "B"
    scan_id = lead["scan_id"]
    email = lead["email"]
    lang = "ar" if (lead.get("lang") or "").strip().lower() == "ar" else "en"

    unsub_url = (
        f"{base_url}/u/{lead['unsubscribe_token']}"
        if lead.get("unsubscribe_token")
        else (outreach_suppress.unsubscribe_url(base_url, email, secret) if secret else "")
    )
    headers = outreach_suppress.list_unsubscribe_headers(base_url, email, secret) if secret else {}
    buy_url = f"{base_url}/scan/{scan_id}?lang={lang}#buy"
    f_subject_param = f"Urgent F-grade fix — {domain}"
    f_body_param = f"Domain: {domain}\nScan ID: {scan_id}\nGrade: F"
    f_mailto = f"mailto:sales@ather-quantum.com?subject={quote(f_subject_param)}&body={quote(f_body_param)}"

    cta_url = None
    cta_label = None
    cta_bg = "#0f766e"
    note_line = None

    if track == "BC":
        cta_url = buy_url
        cta_label = "احصل على تقرير الإصلاح الكامل — 49 دولاراً لمرة واحدة ←" if lang == "ar" else "Get the full fix report — $49 one-time →"
        if day == 1:
            if lang == "ar":
                subject = f"نتيجة فحص {domain}: ماذا يحدث إذا لم يتغير شيء؟"
                paragraphs = [
                    "مرحباً،",
                    f"نتيجة فحص {domain} هي الدرجة {grade}. موقعك يعمل، لكنه ما زال يتفاوض على TLS قديم وتشفير ضعيف — وهذا بالضبط ما يرصده المدقّق أولاً.",
                    "وبموجب NIS2 / DORA، «الموقع يعمل» ليس دفاعاً: المطلوب إظهار المشكلة والإصلاح ودليل تطبيقه.",
                ]
            else:
                subject = f"Your {domain} result: what happens if nothing changes"
                paragraphs = [
                    "Hi,",
                    f"Your scan of {domain} came back grade {grade}. Your site still works — but it negotiates old TLS and weak ciphers, and that is exactly what auditors flag first.",
                    'Under NIS2 / DORA, “it still loads” is not a defence: you need to show the finding, the fix, and the proof it was applied.',
                ]
        elif day == 3:
            if lang == "ar":
                subject = "داخل تقرير الـ 49 دولاراً: ما الذي يحصل عليه المدقّق بالضبط"
                paragraphs = [
                    "مرحباً،",
                    f"إليك ما يحتويه تقرير الإصلاح الكامل لـ {domain} مقابل 49 دولاراً: كل نتيجة من الفحص بلغة واضحة، والتغيير الدقيق في إعدادات خادمك، وإصدارات TLS والتشفير التي تُبقيها والتي تعطّلها، وإعادة فحص بعد الإصلاح كدليل.",
                ]
                note_line = (
                    "عينة من بنية التقرير (عينة توضيحية — ليست تقرير عميل حقيقي): "
                    "1. ملخص تنفيذي (الدرجة، التاريخ، النطاق) · 2. النتائج (المشكلة، الشدة، الدليل) · "
                    "3. تغييرات الإعداد المطلوبة جاهزة للنسخ · 4. قائمة TLS / التشفير المسموح والمحظور · "
                    "5. نتيجة إعادة الفحص بعد الإصلاح (إثبات) · 6. قائمة تدقيق المدقّق — ربط NIS2 / DORA."
                )
            else:
                subject = "Inside the $49 report: exactly what your auditor gets"
                paragraphs = [
                    "Hi,",
                    f"Here is exactly what the $49 full fix report for {domain} contains:\n"
                    "• Every finding from your scan, in plain language\n"
                    "• The exact configuration change for your server\n"
                    "• The TLS versions and ciphers to keep — and to disable\n"
                    "• A re-scan after the fix, as written proof",
                ]
                note_line = (
                    "Sample report structure (illustrative only — not a real client report): "
                    "1. Executive summary (grade, date, domain) · 2. Findings (issue, severity, evidence) · "
                    "3. Required configuration changes — copy-paste ready · 4. TLS / cipher allow- and deny-list · "
                    "5. Re-scan result after the fix (proof) · 6. Auditor checklist — NIS2 / DORA mapping."
                )
        else:  # day == 6
            if lang == "ar":
                subject = f"النداء الأخير: تقرير الإصلاح بـ 49 دولاراً لـ {domain}"
                paragraphs = [
                    "مرحباً،",
                    f"هذا آخر بريد في هذه السلسلة. فحص {domain} (الدرجة {grade}) وتقرير الإصلاح الكامل بـ 49 دولاراً يبقيان متاحين على الموقع — لكننا لن نراسلك مجدداً بشأنهما. شكراً لاستخدامك الفحص.",
                ]
            else:
                subject = f"Last call: your $49 fix report for {domain}"
                paragraphs = [
                    "Hi,",
                    f"This is the last email in this series. Your scan of {domain} (grade {grade}) and the $49 full fix report stay available on the site — but we will not write again about it.",
                    "Thank you for scanning with us.",
                ]
    elif track == "F":
        cta_url = f_mailto
        cta_bg = "#b91c1c"
        cta_label = "راسلنا الآن لحل الخطأ اليوم ←" if lang == "ar" else "Write to sales@ather-quantum.com →"
        if day == 1:
            if lang == "ar":
                subject = f"عاجل: {domain} ما زال فيه خطأ HTTPS — الزوّار يرون تحذيراً"
                paragraphs = [
                    "مرحباً،",
                    f"وجدنا أمس خطأ HTTPS فعلياً في {domain} — شهادة منتهية أو عدم تطابق النطاق أو فشل في المصافحة. المتصفحات تحذّر الزوار أو تمنعهم حتى يُصلح.",
                    f'راسل sales@ather-quantum.com بعنوان «{f_subject_param}» (Scan ID: {scan_id}, Grade: F) وسنصلحه معك اليوم.',
                ]
            else:
                subject = f"URGENT: {domain} still has an HTTPS fault — visitors see a warning"
                paragraphs = [
                    "Hi,",
                    f"Yesterday we found a live HTTPS fault on {domain} — expired certificate, domain mismatch, or failed handshake. Browsers warn or block visitors until it is fixed.",
                    f'Write to sales@ather-quantum.com with subject “{f_subject_param}” (Scan ID: {scan_id}, Grade: F) and we will fix it with you today.',
                ]
        elif day == 3:
            if lang == "ar":
                subject = f"{domain} ما زال يظهر تحذير متصفح — لنصلحه في 15 دقيقة"
                paragraphs = [
                    "مرحباً،",
                    f"وجدنا قبل ثلاثة أيام خطأ HTTPS فعلياً في {domain}. وحتى يُصلح، تستمر المتصفحات في تحذير زوارك — وبعضهم سيغادر.",
                    f'احجز مكالمة مجانية 15 دقيقة: راسل sales@ather-quantum.com بعنوان «{f_subject_param}» (Scan ID: {scan_id}, Grade: F).',
                ]
            else:
                subject = f"{domain} is still showing a browser warning — let us fix it in 15 minutes"
                paragraphs = [
                    "Hi,",
                    f"We found a live HTTPS fault on {domain} three days ago. Until it is fixed, browsers keep warning your visitors — and some will simply leave.",
                    f'Book a free 15-minute call: write to sales@ather-quantum.com with subject “{f_subject_param}” (Scan ID: {scan_id}, Grade: F).',
                ]
        else:  # day == 6
            if lang == "ar":
                subject = f"إشعار أخير: خطأ HTTPS في {domain} ما زال مفتوحاً"
                paragraphs = [
                    "مرحباً،",
                    f"إشعار أخير: خطأ HTTPS الفعلي في {domain} ما زال مفتوحاً، والمتصفحات ما زالت تحذّر زوارك.",
                    f'إن أردت إصلاحه، راسل sales@ather-quantum.com بعنوان «{f_subject_param}» (Scan ID: {scan_id}, Grade: F). بعد اليوم سنتوقف عن المراسلة — أما الخطأ فلن يتوقف من تلقاء نفسه.',
                ]
            else:
                subject = f"Final notice: the HTTPS fault on {domain} is still open"
                paragraphs = [
                    "Hi,",
                    f"Final notice: the live HTTPS fault on {domain} is still open, and browsers are still warning your visitors.",
                    f'If you want it fixed, write to sales@ather-quantum.com with subject “{f_subject_param}” (Scan ID: {scan_id}, Grade: F). After today we stop writing — the fault will not stop itself.',
                ]
    else:  # track == "A"
        if day == 1:
            if lang == "ar":
                subject = f"نتيجة {domain} هي الدرجة A — هذا إثباتك"
                paragraphs = [
                    "مرحباً،",
                    f"نتيجة {domain} هي الدرجة A — لا شيء لإصلاحه. إيصالك اليومي الموقَّع (Ed25519) وشارة NIS2 / DORA جاهزان متى طلبها مدقّق.",
                ]
            else:
                subject = f"Your {domain} result is Grade A — here is your proof"
                paragraphs = [
                    "Hi,",
                    f"Your scan of {domain} came back Grade A. Nothing to fix — your daily signed (Ed25519) receipt and NIS2 / DORA badge are ready whenever an auditor asks.",
                ]
        else:  # day == 3
            if lang == "ar":
                subject = "ما زال بالدرجة A — إثباتك اليومي يعمل"
                paragraphs = [f"ما زال {domain} بالدرجة A — إيصالك اليومي الموقَّع يعمل في الخلفية."]
            else:
                subject = "Still Grade A — your daily proof is running"
                paragraphs = [f"Hi — {domain} is still Grade A. Your signed daily receipt keeps running in the background; nothing for you to do."]

    text_lines = list(paragraphs)
    if note_line:
        text_lines.append("")
        text_lines.append(note_line)
    if cta_url and cta_label:
        text_lines.append("")
        text_lines.append(f"{cta_label}: {cta_url}")
    text_lines.append("")
    text_lines.append("Quantum Aether — ather-quantum.com")
    if unsub_url:
        text_lines.append(f"{'إلغاء الاشتراك' if lang == 'ar' else 'Unsubscribe'}: {unsub_url}")
    text = "\n".join(text_lines)
    html = _summary_html(lang, paragraphs, cta_url=cta_url, cta_label=cta_label, unsub_url=unsub_url,
                         cta_bg=cta_bg, note_line=note_line)
    return subject, text, html, headers


def process_summary_followups(conn, mailer, base, secret, *, pause_path=None, daily_cap=10, now=None):
    """Send due Day 1 / Day 3 / Day 6 follow-up emails for consented scan_summary_leads."""
    if pause_path and Path(pause_path).exists():
        return {"sent": 0, "skipped": 0, "failed": 0, "paused": True}
    sent_today = conversion_queue.summary_sent_today(conn, now=now)
    remaining = max(0, int(daily_cap) - sent_today)
    if remaining <= 0:
        return {"sent": 0, "skipped": 0, "failed": 0, "paused": False, "capped": True}

    due = conversion_queue.next_due_summary_followups(conn, now=now, limit=remaining * 3)
    sent = skipped = failed = 0
    for lead, day in due:
        if sent >= remaining:
            break
        reason = conversion_queue.lead_stop_reason(conn, lead, now=now)
        if reason:
            skipped += 1
            log.info("summary_followup skipped lead_id=%s day=%s reason=%s", lead["id"], day, reason)
            continue
        if not mailer.enabled:
            break
        subject, text, html, headers = render_summary_followup(lead, day, base, secret)
        send_kwargs = {"html": html, "attachments": None}
        if headers:
            send_kwargs["message_headers"] = headers
        send_kwargs["idempotency_key"] = f"summary-followup/{lead['id']}/day{day}"
        try:
            ok = mailer.send(lead["email"], subject, text, **send_kwargs)
        except TypeError:
            ok = mailer.send(lead["email"], subject, text, html=html, attachments=None)
        if ok:
            conversion_queue.mark_summary_followup_sent(conn, lead["id"], day, now=now)
            sent += 1
            log.info(
                "summary_followup sent lead_id=%s day=%s grade=%s lang=%s domain=%s",
                lead["id"], day, lead["grade"], lead["lang"], lead["domain"],
            )
        else:
            failed += 1
    return {"sent": sent, "skipped": skipped, "failed": failed, "paused": False}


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
    pause_path = data_dir / "summary_followup.paused"
    daily_cap = int(os.getenv("QS_SUMMARY_FOLLOWUP_DAILY_CAP", "10"))
    tick_interval = int(os.getenv("QS_SUMMARY_FOLLOWUP_INTERVAL_SEC", "3600"))
    hash_salt = os.getenv("QS_HASH_SALT", "")
    with closing(sales_db.connect(str(data_dir / "quantum_saas.db"))) as conn:
        def deliver(job):
            if job["route"] == "webhook":
                return deliver_conversion_webhook(conn, job, webhook_url, base, data_dir)
            return deliver_trial_followup(conn, job, mailer, base, hash_salt)

        log.info(
            "Conversion worker ready (external webhook configured: %s, followup_daily_cap=%s)",
            bool(webhook_url), daily_cap,
        )
        conversion_queue.run(
            conn, stop, webhook=bool(webhook_url), deliver=deliver,
            on_tick=lambda: process_summary_followups(
                conn, mailer, base, hash_salt, pause_path=pause_path, daily_cap=daily_cap,
            ),
            tick_interval=tick_interval,
        )


if __name__ == "__main__":
    main()
