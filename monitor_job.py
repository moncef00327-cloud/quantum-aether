# monitor_job.py
# المهمة اليومية: يتحقق من حالة كل اشتراك في PayPal، ثم يفحص نطاقات المشتركين الفعّالين ويرسل التنبيهات.
# التشغيل: python monitor_job.py   (يشغله مؤقت systemd: deploy/quantum_monitor.timer)
import datetime as dt
import logging
import os
import sys

import requests

import analytics_db
import assets
import discovery
import free_alerts
import monitor
import monitor_db
import monitor_webhooks
import quantum_saas_app
import sales_db
from paypal_client import SUBSCRIPTION_LIVE_STATUSES, PayPalError

log = logging.getLogger("quantum_saas.monitor_job")


def sync_subscriptions(conn, paypal, mailer=None, owner="", base_url="https://ather-quantum.com"):
    """يوقف الحسابات التي ألغيت أو عُلّقت في PayPal (مثلاً من حساب المشترك أو لفشل الدفع)، ويعيد تفعيل المعلّقة
    حين يستأنفها PayPal. Each transition is notified once."""
    if paypal is None:
        return
    for account in monitor_db.accounts_with_subscription(conn):
        try:
            status = paypal.get_subscription(account["subscription_id"]).get("status") or "UNKNOWN"
        except (PayPalError, requests.RequestException) as exc:
            log.warning("could not check subscription of %s: %s", account["id"], exc)
            continue  # لا نوقف أحداً بسبب عطل مؤقت في PayPal
        if status in SUBSCRIPTION_LIVE_STATUSES:
            if account["status"] == "SUSPENDED":  # PayPal resumed it: monitoring resumes, owner told once
                log.info("account %s: PayPal status %s, resuming", account["id"], status)
                monitor_db.set_status(conn, account["id"], "ACTIVE")
                if mailer is not None:
                    monitor.notify_owner(mailer, owner, "Subscription resumed in PayPal", dict(account, status="ACTIVE"),
                                         f"PayPal status: {status}")
            continue
        new_status = status if status in ("CANCELLED", "SUSPENDED", "EXPIRED") else "SUSPENDED"
        if new_status == account["status"]:
            continue  # already recorded (still suspended): no repeated notifications
        log.info("account %s: PayPal status %s, deactivating", account["id"], status)
        monitor_db.set_status(conn, account["id"], new_status)
        if mailer is not None:
            if new_status in ("CANCELLED", "EXPIRED"):  # إلغاء نهائي: أكّد للعميل بلغته
                subj, body = monitor.cancel_email(account, f"{base_url}/monitoring?lang={account.get('lang') or 'en'}")
                mailer.send(account["email"], subj, body)
            monitor.notify_owner(mailer, owner, f"Subscription {new_status.lower()} in PayPal", account,
                                 f"PayPal status: {status}")


def handle_trials(conn, mailer, owner="", base_url="https://ather-quantum.com", now=None):
    """تذكير واحد قبل نهاية التجربة بثلاثة أيام، ثم إيقافها عند النهاية (النطاقات تبقى محفوظة)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    for account in monitor_db.trial_accounts(conn):
        login_url = f"{base_url}/monitoring?lang={account.get('lang') or 'en'}#login"
        subscribe_url = monitor._trial_subscribe_url(account, base_url=base_url)
        left = monitor.trial_days_left(account, now)
        end = dt.datetime.strptime(account["trial_ends_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        if end <= now:
            monitor_db.set_status(conn, account["id"], "TRIAL_ENDED")
            log.info("account %s: trial ended", account["id"])
            if mailer is not None and mailer.enabled:
                mailer.send(account["email"], *monitor.trial_ended_email(account, login_url, subscribe_url=subscribe_url))
                monitor.notify_owner(mailer, owner, "Free trial ended", dict(account, status="TRIAL_ENDED"),
                                     f"Domains: {', '.join(d['domain'] for d in monitor_db.list_domains(conn, account['id']))}")
        elif left <= monitor.TRIAL_REMIND_DAYS and not account["trial_notice"]:
            if mailer is not None and mailer.enabled and mailer.send(account["email"], *monitor.trial_reminder_email(account, left, login_url, subscribe_url=subscribe_url)):
                monitor_db.mark_trial_notice(conn, account["id"])
    cutoff = (now - dt.timedelta(days=monitor.TRIAL_RETENTION_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    purged = monitor_db.purge_ended_trials(conn, cutoff)
    if purged:
        log.info("deleted %d ended trials past retention", purged)


def send_alerts(conn, account, mailer, base_url, *, data_dir=None, webhook_sender=None):
    alerts = monitor_db.unsent_alerts(conn, account["id"])
    if not alerts:
        return 0
    has_webhook = bool(account.get("webhook_url") and not account.get("webhook_disabled_at"))
    if not mailer.enabled and not has_webhook:
        return 0
    # الرابط في البريد يحتاج رمزاً صالحاً؛ الرمز الأصلي لا نعرفه (نحفظ بصمته فقط)، فلا نضعه.
    login_url = f"{base_url}/monitoring?lang={account['lang']}#login"
    customer_by_domain = {d["domain"]: d.get("customer") or "" for d in monitor_db.list_domains(conn, account["id"])}

    email_ok = False
    if mailer.enabled:
        subject, text = monitor.alert_email(account, alerts, login_url)
        email_ok = bool(mailer.send(account["email"], subject, text))
        psa_email = (account.get("psa_email") or "").strip()
        if psa_email:
            for a in alerts:
                ticket = monitor_webhooks.psa_ticket_email(
                    account, a, login_url, customer=customer_by_domain.get(a["domain"], "")
                )
                if ticket:
                    mailer.send(psa_email, *ticket)

    webhook_ok = False
    if has_webhook:
        endpoint_id = account.get("webhook_endpoint_id") or f"ep_{account['id']}"
        for a in alerts:
            payload = monitor_webhooks.build_webhook_payload(
                account, a, customer=customer_by_domain.get(a["domain"], ""), base_url=base_url
            )
            try:
                body, headers, msg_id = monitor_webhooks.sign_webhook(
                    endpoint_id, payload, data_dir=data_dir
                )
                ok, status_code, err = monitor_webhooks.deliver_webhook(
                    account["webhook_url"], body, headers, sender=webhook_sender
                )
            except Exception as exc:
                log.warning("webhook dispatch failed for %s: %s", account["id"], exc)
                msg_id = payload["id"]
                ok, status_code, err = False, None, (str(exc) or type(exc).__name__)[:200]
            monitor_db.record_webhook_delivery(
                conn, account["id"], msg_id, payload["type"], a["domain"], ok, status_code=status_code, error=err
            )
            just_disabled = monitor_db.mark_webhook_result(
                conn, account["id"], ok, disable_threshold=monitor_webhooks.WEBHOOK_FAIL_DISABLE_THRESHOLD
            )
            if ok:
                webhook_ok = True
            if just_disabled:
                if mailer.enabled:
                    mailer.send(
                        account["email"],
                        "Quantum Aether: webhook paused after repeated delivery failures",
                        f"Your webhook ({account['webhook_url']}) failed "
                        f"{monitor_webhooks.WEBHOOK_FAIL_DISABLE_THRESHOLD} times in a row and has been paused.\n"
                        f"Last error: {err or 'unknown'}\n\n"
                        f"Re-save the webhook URL from your dashboard to re-enable it:\n{login_url}",
                    )
                break

    if email_ok or (not mailer.enabled and webhook_ok):
        monitor_db.mark_alerts_sent(conn, [a["id"] for a in alerts])
    return len(alerts)


def _founding_seat_open(conn):
    """Free-alert emails mention the founding trial only while its seat is open (same rule as the site)."""
    try:
        import quantum_saas_app as site
        return bool(site.FREE_TRIAL_LIMIT) and bool(site.free_trial_open(conn))
    except Exception:  # noqa: BLE001 - never block the job over copy
        return False


def run(app):
    cfg = app.config
    conn = sales_db.connect(os.path.join(cfg["DATA_DIR"], "quantum_saas.db"))
    try:
        base_url = cfg["PUBLIC_URL"] or "https://ather-quantum.com"
        sync_subscriptions(conn, app.extensions["paypal"], app.extensions["mailer"], cfg["OWNER_EMAIL"], base_url)
        handle_trials(conn, app.extensions["mailer"], cfg["OWNER_EMAIL"], base_url)
        for seed in assets.due_seeds(conn):  # جرد الأصول قبل الفحص: الأصل الجديد يُفحص في نفس اليوم
            assets.run_seed(conn, seed["account_id"], seed, app.extensions["asset_discover"])
        accounts = conn.execute("SELECT * FROM monitor_accounts WHERE status IN ('ACTIVE', 'TRIAL')").fetchall()
        total_domains = total_alerts = 0
        for row in accounts:
            account = dict(row)
            total_domains += monitor.check_account(conn, account, scanner=app.extensions["scanner"])
            total_alerts += send_alerts(
                conn,
                account,
                app.extensions["mailer"],
                base_url,
                data_dir=cfg["DATA_DIR"],
                webhook_sender=app.extensions.get("webhook_sender"),
            )
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=monitor.CHECK_RETENTION_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
        monitor_db.prune_checks(conn, cutoff)
        free_checked, free_sent = free_alerts.run(conn, app.extensions["scanner"], app.extensions["mailer"], base_url,
                                                  founding_open=_founding_seat_open(conn))
        discovery.prune(conn)
        log.info("free alerts: checked %d, emailed %d", free_checked, free_sent)
        analytics_db.prune(conn, (dt.date.today() - dt.timedelta(days=180)).isoformat())  # نحتفظ بستة أشهر
        log.info("checked %d accounts, %d domains, %d alerts", len(accounts), total_domains, total_alerts)
    finally:
        conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
    run(quantum_saas_app.create_app())
