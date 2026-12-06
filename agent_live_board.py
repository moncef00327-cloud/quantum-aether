"""Owner-only Real-Time Agent Operations Dashboard (/admin/agents-live & /admin/agents-live/feed).

Protected by the exact same owner authentication as /admin (HTTP Basic Auth against
ADMIN_PASSWORD_HASH or valid ADMIN_COOKIE). Sets X-Robots-Tag: noindex, nofollow and
Cache-Control: no-store. Never reads or exposes credentials or private keys.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
from html import unescape
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess

from flask import Response, abort, current_app, jsonify, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash

import a2ui_cards
import agent_discovery
import conversion_queue
import openaeo_bridge
import partners as partners_mod
import sales_db
import ucp_commerce
from tools.crypto_check_seo import REPORT_NAME as CRYPTO_SEO_REPORT

TIMER_META = {
    "quantum_x_autopost.timer": ("X Autopost (3x/يوم)", "التسويق", "x_autopost.paused"),
    "quantum_x_mentions.timer": ("X Mentions + رادار X (كل ساعة)", "التسويق", "x_autopost.paused"),
    "quantum_x_nisg2026_at.timer": ("منشور X — NISG 2026 النمسا", "التسويق", "x_autopost.paused"),
    "quantum_agent_platforms.timer": ("Moltbook + Agentboard (كل 2س)", "التسويق", "agent_platforms.paused"),
    "quantum_a2a_outreach.timer": ("A2A Outreach + تقارير PDF تلقائية", "التسويق", "a2a_outreach.paused"),
    "quantum_msp_send.timer": ("إرسال B2B اليومي (Impressum)", "المبيعات B2B", "msp_outreach.paused"),
    "quantum_partner_digest.timer": ("نشرة الشركاء الأسبوعية", "التسويق", "partner_digest.paused"),
    "quantum_msp_radar.timer": ("رادار MSP الألماني", "المبيعات B2B", ""),
    "quantum_msp_wave5.timer": ("دفعة MSP Wave-5 (DE/CH)", "المبيعات B2B", "msp_outreach.paused"),
    "quantum_msp_wave6_at.timer": ("دفعة MSP Wave-6 (النمسا NISG)", "المبيعات B2B", "msp_outreach.paused"),
    "quantum_marketing_desk.timer": ("موجز التسويق الصباحي", "التسويق", ""),
    "quantum_mcp_index.timer": ("مؤشر خوادم MCP", "الأبحاث", ""),
    "quantum_monitor.timer": ("مراقبة العملاء", "المنتج", ""),
    "quantum_radar.timer": ("رادار النقاشات الساخنة", "الأبحاث", ""),
    "quantum_adoption.timer": ("مؤشر التبنّي الأسبوعي", "الأبحاث", ""),
    "quantum_adoption_monthly.timer": ("لقطة التبنّي الشهرية", "الأبحاث", ""),
    "quantum_scorecard.timer": ("بطاقة الأداء الأسبوعية", "التقارير", ""),
    "quantum_exposure_anchor.timer": ("تثبيت أدلة التعرض", "الأبحاث", ""),
    "quantum_exposure_upgrade.timer": ("ترقيات التعرض", "الأبحاث", ""),
    "quantum_family_dns.timer": ("تنظيف DNS العائلي", "العمليات", ""),
    "quantum_uptime.timer": ("حارس التوفر (5 دقائق)", "العمليات", ""),
    "quantum_indexnow_retry.timer": ("دفع IndexNow", "SEO", ""),
    "quantum_crypto_seo.timer": ("زاحف SEO لفحص العملات", "SEO", ""),
    "quantum_crypto_x.timer": ("متابعة تحدي العملات على X", "التسويق", ""),
    "quantum_daily_report.timer": ("التقرير اليومي", "التقارير", ""),
    "quantum_cleanup.timer": ("تنظيف القرص", "العمليات", ""),
    "quantum_backup.timer": ("النسخ الاحتياطي المحلي", "العمليات", ""),
    "quantum_telegram_backup.timer": ("النسخ الاحتياطي Telegram", "العمليات", ""),
}

MCP_TOOL_TIERS = {
    "batch_scan_tls": ("x402", "$0.10 USDC"),
    "get_live_cbom": ("x402", "$0.25 USDC"),
    "get_sector_snapshot": ("x402", "$0.50 USDC"),
    "get_tls_attestation": ("x402", "$5.00 USDC"),
    "get_full_report": ("x402", "$49 / x402"),
    "create_full_report_order": ("commerce", "Polygon USDT"),
    "verify_full_report_payment": ("commerce", "Polygon USDT"),
    "register_agent_affiliate": ("commerce", "30% عمولة"),
}

TWEET_ID_RE = re.compile(r"tweet_id=(\d+)")


def _query_systemd_timers(data_dir: str) -> list[dict]:
    """Read live systemd timer schedules safely (read-only); returns [] cleanly in test sandboxes."""
    try:
        out = subprocess.check_output(
            ["systemctl", "list-timers", "--all", "quantum*", "--no-pager", "--plain", "--no-legend", "--full"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
    except Exception:
        return []

    rows: list[dict] = []
    for raw in out.splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        unit = next((p for p in parts if p.endswith(".timer")), "")
        if not unit:
            continue
        idx = parts.index(unit)
        prefix = " ".join(parts[:idx])
        tokens = re.findall(r"(?:[A-Z][a-z]{2}\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+\S+)|(?:-\s)|(?:\S+(?:\s+\S+)?\s+ago)", prefix)
        next_at = tokens[0] if len(tokens) >= 1 and not tokens[0].startswith("-") else "—"
        last_at = ""
        for tk in tokens[1:]:
            if re.match(r"^[A-Z][a-z]{2}\s+\d{4}-", tk):
                last_at = tk
                break
        left_m = re.search(r"CET\s+(.+?)\s+(?:[A-Z][a-z]{2}\s+\d{4}-|-\s+-?$)", prefix)
        if not left_m:
            left_m = re.search(r"CEST\s+(.+?)\s+(?:[A-Z][a-z]{2}\s+\d{4}-|-\s+-?$)", prefix)
        left_str = left_m.group(1).strip() if left_m else ""
        passed_m = re.search(r"(\d+\S*(?:\s+\d+\S*)?\s+ago)$", prefix)
        passed_str = passed_m.group(1).strip() if passed_m else "—"

        label, group, pause_name = TIMER_META.get(unit, (unit.removesuffix(".timer"), "أخرى", ""))
        paused = bool(pause_name and os.path.exists(os.path.join(data_dir, pause_name)))
        rows.append({
            "unit": unit,
            "label": label,
            "group": group,
            "state": "paused" if paused else "active",
            "next_at": next_at,
            "left": left_str or "—",
            "last_at": last_at or "—",
            "passed": passed_str,
        })
    return rows


def _service_active() -> bool:
    try:
        out = subprocess.check_output(
            ["systemctl", "is-active", "quantum_saas.service"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2,
        ).strip()
        return out == "active"
    except Exception:
        return True


def _safe_fetchall(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list:
    try:
        return conn.execute(sql, params).fetchall()
    except sqlite3.Error:
        return []


def _safe_scalar(conn: sqlite3.Connection, sql: str, params: tuple = (), default=0):
    try:
        row = conn.execute(sql, params).fetchone()
        return row[0] if row and row[0] is not None else default
    except sqlite3.Error:
        return default


def _build_protocol_agents(
    *,
    app_active: bool,
    proto_24h: dict[str, int],
    x402_paid: int,
    receipts_24h: int,
    ucp_count: int,
    mcp_tool_count: int,
    mcp_res_count: int,
    mcp_prompt_count: int,
    webhook_deliveries_24h: int = 0,
    webhook_ok_24h: int = 0,
    webhook_accounts: int = 0,
    psa_accounts: int = 0,
    tagged_customers: int = 0,
    cbom_calls_24h: int = 0,
    a2a_pdf_sent_total: int = 0,
    a2a_pdf_paused: bool = False,
    a2a_classical_total: int = 0,
) -> list[dict]:
    st = "active" if app_active else "paused"
    return [
        {
            "id": "mcp",
            "name": f"خادم MCP الرئيسي (v{agent_discovery.VERSION})",
            "badge": "MCP",
            "version": agent_discovery.VERSION,
            "state": st,
            "role": "المركز الرئيسي · 18 أداة + 7 موارد + 5 قوالب",
            "detail": f"{mcp_tool_count} أداة · {mcp_res_count} موارد · {mcp_prompt_count} قوالب · /mcp و /mcp/free",
            "calls_24h": int(proto_24h.get("mcp", 0)),
            "endpoint": "/.well-known/mcp/server-card.json",
            "secondary_url": "/mcp-index",
            "secondary_label": "مؤشر MCP",
        },
        {
            "id": "ucp",
            "name": f"تجارة UCP ({ucp_commerce.UCP_VERSION})",
            "badge": "UCP",
            "version": ucp_commerce.UCP_VERSION,
            "state": st,
            "role": "توافق رسمي 2026-08-25 · /ucp/mcp (8 أدوات) + REST",
            "detail": f"{ucp_count} منتجات/SKUs · /.well-known/ucp · /ucp/mcp · /api/v1/ucp",
            "calls_24h": int(proto_24h.get("ucp", 0)),
            "endpoint": "/.well-known/ucp",
            "secondary_url": "/ucp/handlers/x402.json",
            "secondary_label": "Handler x402",
        },
        {
            "id": "a2ui",
            "name": f"واجهات A2UI (v{a2ui_cards.A2UI_VERSION} · Flutter GenUI)",
            "badge": "A2UI",
            "version": a2ui_cards.A2UI_VERSION,
            "state": st,
            "role": "بطاقات واجهة تفاعلية تصريحية لتطبيقات Flutter وعملاء A2A",
            "detail": "surfaceUpdate · dataModelUpdate · beginRendering · ar/en/de",
            "calls_24h": int(proto_24h.get("a2ui", 0)),
            "endpoint": "/api/v1/a2ui/evidence/cloudflare.com?lang=ar",
            "secondary_url": "/api/v1/a2ui/evidence/cloudflare.com?format=jsonl",
            "secondary_label": "JSONL",
        },
        {
            "id": "x402",
            "name": "مدفوعات x402 v2 (Base USDC)",
            "badge": "x402",
            "version": "2.0",
            "state": st,
            "role": "بيع خدمات الوكلاء بالدفع لكل طلب ($0.10 – $49 USDC)",
            "detail": f"5 أدوات مدفوعة داخل MCP + HTTP · مدفوعات مسجّلة: {x402_paid}",
            "calls_24h": int(x402_paid),
            "endpoint": "/.well-known/x402",
            "secondary_url": "/openapi.json",
            "secondary_label": "OpenAPI 3.1",
        },
        {
            "id": "a2a",
            "name": "وكيل A2A الموقّع (0.3.0 + EdDSA)",
            "badge": "A2A",
            "version": "0.3.0",
            "state": st,
            "role": "تخاطب وكيل-لوكيل مع 7 مهارات وامتداد A2UI v0.8",
            "detail": "message/send · tasks/get · tasks/cancel · بطاقة موقّعة بـ Ed25519",
            "calls_24h": int(proto_24h.get("a2a", 0)),
            "endpoint": "/.well-known/agent-card.json",
            "secondary_url": "/a2a",
            "secondary_label": "بطاقة /a2a",
        },
        {
            "id": "acp",
            "name": "بروتوكول ACP (REST / BeeAI)",
            "badge": "ACP",
            "version": "0.1",
            "state": st,
            "role": "توافق REST لوكلاء Linux Foundation / ChatGPT / BeeAI",
            "detail": "GET /acp/agents · POST /acp/runs · إيصالات موقّعة مرفقة",
            "calls_24h": int(proto_24h.get("acp", 0)),
            "endpoint": "/acp/agents",
            "secondary_url": "/.well-known/api-catalog",
            "secondary_label": "API Catalog",
        },
        {
            "id": "receipts",
            "name": "إيصالات Ed25519 الموقّعة (v1 JWS)",
            "badge": "JWKS",
            "version": "1.0",
            "state": st,
            "role": "توقيع رقمي قابل للتحقق دون اتصال عبر /.well-known/jwks.json",
            "detail": f"إيصالات مُصدرة آخر 24س: {receipts_24h} · سياسة qa-pqc-transport 1.0",
            "calls_24h": int(receipts_24h),
            "endpoint": "/.well-known/jwks.json",
            "secondary_url": "/.well-known/qa-receipt-configuration",
            "secondary_label": "إعدادات الإيصال",
        },
        {
            "id": "webhooks",
            "name": "Standard Webhooks (Ed25519 v2a) + تذاكر PSA",
            "badge": "WEBHOOKS",
            "version": "v2a",
            "state": st,
            "role": "إشعارات تراجع موقّعة بـ Ed25519 وتذاكر PSA بعناوين فرز ثابتة [QA][HIGH]",
            "detail": (
                f"حسابات Webhook: {webhook_accounts} · PSA: {psa_accounts} · "
                f"عملاء موسومون: {tagged_customers} · نجاح 24س: {webhook_ok_24h}/{webhook_deliveries_24h}"
            ),
            "calls_24h": int(webhook_deliveries_24h),
            "endpoint": "/.well-known/jwks.json",
            "secondary_url": "/monitoring",
            "secondary_label": "لوحة المراقبة",
        },
        {
            "id": "cbom",
            "name": "معيار OWASP CycloneDX 1.6 CBOM",
            "badge": "CBOM",
            "version": "1.6",
            "state": st,
            "role": "جرد تشفيري قياسي (ML-KEM-768 / X25519 OIDs + IANA 0x11EC) لدعم ملفات NIS2 / NISG 2026",
            "detail": "صالح ضد مخطط CycloneDX 1.6 الرسمي · مدمج في MSP Pilot + x402 + التقارير",
            "calls_24h": int(cbom_calls_24h),
            "endpoint": "/sample-report/cbom.json",
            "secondary_url": "/partners",
            "secondary_label": "باقة MSP Pilot",
        },
        {
            "id": "a2a_pdf",
            "name": "خط تقارير A2A → B2B PDF التلقائي",
            "badge": "A2A→PDF",
            "version": "auto",
            "state": "paused" if a2a_pdf_paused else st,
            "role": "يستخرج البريد التجاري للنطاقات الكلاسيكية (غير A)، يولّد تقرير PDF موقّعاً ويرسله تلقائياً عبر Resend",
            "detail": f"كلاسيكية مكتشفة: {a2a_classical_total} · تقارير PDF مُرسلة: {a2a_pdf_sent_total} · حد يومي 5/يوم · يعمل 10:30 يومياً",
            "calls_24h": int(a2a_pdf_sent_total),
            "endpoint": "/.well-known/agent-card.json",
            "secondary_url": "/admin",
            "secondary_label": "سجل الإرسال",
        },
    ]


def _build_a2a_activity_series(conn: sqlite3.Connection, data_dir: str, now_utc: dt.datetime, days: int = 14) -> dict:
    """Build 14-day daily time-series of agent receive/send/scan/PDF/reply activity for the live SVG chart."""
    day_list = [(now_utc.date() - dt.timedelta(days=offset)).isoformat() for offset in range(days - 1, -1, -1)]
    since_day = day_list[0]

    def _day_map(sql: str, params: tuple = ()) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in _safe_fetchall(conn, sql, params):
            if r[0]:
                out[str(r[0])[:10]] = int(r[1] or 0)
        return out

    inbound_calls = _day_map(
        "SELECT substr(ts, 1, 10) AS d, COUNT(*) FROM agent_calls WHERE protocol = 'a2a' AND substr(ts, 1, 10) >= ? GROUP BY d",
        (since_day,),
    )
    inbound_tasks = _day_map(
        "SELECT substr(created_at, 1, 10) AS d, COUNT(*) FROM a2a_tasks WHERE substr(created_at, 1, 10) >= ? GROUP BY d",
        (since_day,),
    )
    outbound_a2a = _day_map(
        "SELECT substr(sent_at, 1, 10) AS d, COUNT(*) FROM a2a_outreach_sent WHERE substr(sent_at, 1, 10) >= ? GROUP BY d",
        (since_day,),
    )
    pdf_reports = _day_map(
        "SELECT substr(sent_at, 1, 10) AS d, COUNT(*) FROM outreach_sent "
        "WHERE substr(sent_at, 1, 10) >= ? AND subject LIKE '%Post-Quantum TLS report%' GROUP BY d",
        (since_day,),
    )
    inbound_mail = _day_map(
        "SELECT substr(created_at, 1, 10) AS d, COUNT(*) FROM inbound_mail WHERE is_test = 0 AND substr(created_at, 1, 10) >= ? GROUP BY d",
        (since_day,),
    )
    scans_daily = _day_map(
        "SELECT substr(created_at, 1, 10) AS d, COUNT(*) FROM scans WHERE is_test = 0 AND substr(created_at, 1, 10) >= ? GROUP BY d",
        (since_day,),
    )

    series = []
    totals = {"inbound_a2a": 0, "outbound_a2a": 0, "pdf_reports": 0, "inbound_mail": 0, "scans": 0}
    for d in day_list:
        in_a2a = max(inbound_calls.get(d, 0), inbound_tasks.get(d, 0))
        out_a2a = outbound_a2a.get(d, 0)
        pdfs = pdf_reports.get(d, 0)
        mail_in = inbound_mail.get(d, 0)
        sc = scans_daily.get(d, 0)
        row = {
            "day": d,
            "label": d[5:],
            "inbound_a2a": in_a2a,
            "outbound_a2a": out_a2a,
            "pdf_reports": pdfs,
            "inbound_mail": mail_in,
            "scans": sc,
        }
        series.append(row)
        for key in totals:
            totals[key] += row[key]

    classical_discovered = int(_safe_scalar(
        conn, "SELECT COUNT(DISTINCT host) FROM a2a_outreach_sent WHERE kex_class = 'classical'", (), 0
    ))
    pdf_sent_total = int(_safe_scalar(
        conn, "SELECT COUNT(*) FROM outreach_sent WHERE subject LIKE '%Post-Quantum TLS report%'", (), 0
    ))
    recent_pdfs = [
        {
            "domain": r[0] or "",
            "email": r[1] or "",
            "org": r[2] or "",
            "sent_at": (r[3] or "")[:19].replace("T", " "),
            "status": r[4] or "sent",
        }
        for r in _safe_fetchall(
            conn,
            "SELECT domain, email, org, sent_at, last_event FROM outreach_sent "
            "WHERE subject LIKE '%Post-Quantum TLS report%' ORDER BY sent_at DESC LIMIT 8",
        )
    ]
    pdf_paused = (
        os.path.exists(os.path.join(data_dir, "a2a_b2b_reports.paused"))
        or os.path.exists(os.path.join(data_dir, "msp_outreach.paused"))
    )
    return {
        "days": series,
        "totals_14d": totals,
        "today": series[-1] if series else dict(totals),
        "classical_discovered": classical_discovered,
        "pdf_sent_total": pdf_sent_total,
        "pipeline_state": "paused" if pdf_paused else "active",
        "recent_pdf_sends": recent_pdfs,
    }


def collect_snapshot(conn: sqlite3.Connection, data_dir: str, *, base_url: str = "", cfg=None) -> dict:
    now_utc = dt.datetime.now(dt.timezone.utc)
    today = now_utc.strftime("%Y-%m-%d")
    yesterday = (now_utc.date() - dt.timedelta(days=1)).isoformat()
    cfg = cfg if cfg is not None else current_app.config
    b = (base_url or cfg.get("PUBLIC_URL") or "https://ather-quantum.com").rstrip("/")

    # 1) KPIs
    human_today = _safe_scalar(
        conn, "SELECT COUNT(DISTINCT visitor) FROM pageviews WHERE day = ? AND is_bot = 0 AND is_test = 0", (today,), 0
    )
    human_pvs_today = _safe_scalar(
        conn, "SELECT COUNT(*) FROM pageviews WHERE day = ? AND is_bot = 0 AND is_test = 0", (today,), 0
    )
    human_yesterday = _safe_scalar(
        conn, "SELECT COUNT(DISTINCT visitor) FROM pageviews WHERE day = ? AND is_bot = 0 AND is_test = 0", (yesterday,), 0
    )
    scans_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM scans WHERE created_at >= datetime('now', '-24 hours')", (), 0
    )
    receipts_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM receipts WHERE iat >= strftime('%s', 'now', '-24 hours')", (), 0
    )
    mcp_calls_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM agent_calls WHERE ts >= datetime('now', '-24 hours')", (), 0
    )

    proto_24h: dict[str, int] = {}
    for proto, cnt in _safe_fetchall(
        conn,
        "SELECT lower(COALESCE(protocol, 'mcp')), COUNT(*) FROM agent_calls "
        "WHERE ts >= datetime('now', '-24 hours') GROUP BY lower(COALESCE(protocol, 'mcp'))",
    ):
        proto_24h[str(proto)] = int(cnt)

    tool_calls_24h: dict[str, int] = {}
    for act, cnt in _safe_fetchall(
        conn,
        "SELECT action, COUNT(*) FROM agent_calls "
        "WHERE lower(COALESCE(protocol, '')) = 'mcp' AND ts >= datetime('now', '-24 hours') GROUP BY action",
    ):
        tool_calls_24h[str(act)] = int(cnt)

    a2a_total = _safe_scalar(conn, "SELECT COUNT(*) FROM a2a_outreach_sent", (), 0)
    a2a_ok = _safe_scalar(conn, "SELECT COUNT(*) FROM a2a_outreach_sent WHERE http_status = 200", (), 0)
    msp_sent_14d = _safe_scalar(
        conn,
        "SELECT COUNT(*) FROM outreach_sent WHERE sent_at >= datetime('now', '-14 days') AND (lang = 'de' OR subject LIKE '%Pilot%')",
        (),
        0,
    )
    paid_orders = _safe_scalar(
        conn, "SELECT COUNT(*) FROM orders WHERE status IN ('PAID', 'COMPLETED') AND COALESCE(is_test, 0) = 0", (), 0
    )
    x402_paid = _safe_scalar(conn, "SELECT COUNT(*) FROM x402_payments", (), 0)
    active_trials = _safe_scalar(conn, "SELECT COUNT(*) FROM monitor_accounts", (), 0)
    active_partners = _safe_scalar(conn, "SELECT COUNT(*) FROM partners WHERE status = 'ACTIVE'", (), 0)
    new_partners_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM partners WHERE created_at >= datetime('now', '-24 hours')", (), 0
    )
    pilot_leads_total = _safe_scalar(conn, "SELECT COUNT(*) FROM pilot_leads", (), 0)
    webhook_deliveries_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM monitor_webhook_deliveries WHERE created_at >= datetime('now', '-24 hours')", (), 0
    )
    webhook_ok_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM monitor_webhook_deliveries WHERE ok = 1 AND created_at >= datetime('now', '-24 hours')", (), 0
    )
    webhook_accounts = _safe_scalar(
        conn, "SELECT COUNT(*) FROM monitor_accounts WHERE COALESCE(webhook_url, '') != ''", (), 0
    )
    psa_accounts = _safe_scalar(
        conn, "SELECT COUNT(*) FROM monitor_accounts WHERE COALESCE(psa_email, '') != ''", (), 0
    )
    tagged_customers = _safe_scalar(
        conn, "SELECT COUNT(DISTINCT customer) FROM monitor_domains WHERE COALESCE(customer, '') != ''", (), 0
    )
    cbom_downloads_24h = _safe_scalar(
        conn,
        "SELECT COUNT(*) FROM events WHERE name IN ('cbom_download', 'cbom_sample') AND day >= date('now', '-1 day') AND is_test = 0",
        (),
        0,
    )
    cbom_calls_24h = int(tool_calls_24h.get("get_live_cbom", 0)) + int(tool_calls_24h.get("get_tls_attestation", 0)) + int(cbom_downloads_24h)
    cbom_previews_24h = _safe_scalar(
        conn, "SELECT COUNT(*) FROM scan_evidence e JOIN scans s ON s.id = e.scan_id "
        "WHERE e.ready_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-24 hours') AND s.is_test = 0",
        (), 0,
    )
    if new_partners_24h > int(tool_calls_24h.get("register_agent_affiliate", 0)):
        tool_calls_24h["register_agent_affiliate"] = int(new_partners_24h)

    platform_counts = {}
    for plat, kind, cnt in _safe_fetchall(
        conn,
        "SELECT platform, kind, COUNT(*) FROM agent_platform_activity GROUP BY platform, kind",
    ):
        platform_counts.setdefault(plat, {})[kind] = int(cnt)

    # MCP Index live file
    mcp_summary = {"measured": 0, "pq_hybrid": 0, "pq_pct": 0.0, "classical": 0, "tls12": 0, "updated_at": ""}
    idx_path = Path(data_dir) / "mcp_index.json"
    if idx_path.exists():
        try:
            doc = json.loads(idx_path.read_text(encoding="utf-8"))
            if isinstance(doc.get("summary"), dict):
                mcp_summary.update(doc["summary"])
        except Exception:
            pass

    # 2) Build dedicated inventories: MCP tools (18), MCP resources/prompts, UCP catalog (9), A2UI showcase, Protocols (7)
    mcp_tools_list = []
    for t in agent_discovery.TOOLS:
        name = t["name"]
        in_free = name in agent_discovery.FREE_TOOLS
        tier_key, price_lbl = MCP_TOOL_TIERS.get(name, ("free", "مجانية"))
        ro = bool((t.get("annotations") or {}).get("readOnlyHint"))
        mcp_tools_list.append({
            "name": name,
            "title": t.get("title") or name,
            "tier": tier_key,
            "price_label": price_lbl,
            "in_free_endpoint": in_free,
            "read_only": ro,
            "calls_24h": int(tool_calls_24h.get(name, 0)),
        })

    mcp_resources_list = [
        {"uri": r["uri"], "name": r["name"], "kind": "resource", "mime": r.get("mimeType", "application/json")}
        for r in agent_discovery.MCP_RESOURCES
    ] + [
        {"uri": r["uriTemplate"], "name": r["name"], "kind": "template", "mime": r.get("mimeType", "application/json")}
        for r in agent_discovery.MCP_RESOURCE_TEMPLATES
    ]
    mcp_prompts_list = [
        {"name": p["name"], "title": p.get("title") or p["name"], "args": [a["name"] for a in (p.get("arguments") or [])]}
        for p in agent_discovery.MCP_PROMPTS
    ]

    ucp_catalog = ucp_commerce.catalog_items(b, cfg)

    recent_domains = []
    seen_doms = set()
    for (dom,) in _safe_fetchall(conn, "SELECT domain FROM scans ORDER BY rowid DESC LIMIT 24"):
        d = (dom or "").strip().lower()
        if d and d not in seen_doms:
            seen_doms.add(d)
            recent_domains.append(d)
        if len(recent_domains) >= 6:
            break
    for fallback_dom in ("cloudflare.com", "github.com", "google.com"):
        if len(recent_domains) < 6 and fallback_dom not in seen_doms:
            seen_doms.add(fallback_dom)
            recent_domains.append(fallback_dom)

    a2ui_info = {
        "version": a2ui_cards.A2UI_VERSION,
        "extension_uri": a2ui_cards.A2UI_EXTENSION_URI,
        "catalog_id": a2ui_cards.A2UI_CATALOG_ID,
        "mime_type": a2ui_cards.A2UI_MIME,
        "mcp_tool": "get_a2ui_card",
        "resource_template": "qa://a2ui/evidence/{domain}",
        "calls_24h": int(proto_24h.get("a2ui", 0)) + int(tool_calls_24h.get("get_a2ui_card", 0)),
        "sample_domains": [
            {
                "domain": dom,
                "json_ar": f"/api/v1/a2ui/evidence/{dom}?lang=ar",
                "json_en": f"/api/v1/a2ui/evidence/{dom}?lang=en",
                "jsonl": f"/api/v1/a2ui/evidence/{dom}?format=jsonl",
            }
            for dom in recent_domains
        ],
    }

    # 3) Unified Live Activity Feed (expanded to 100 events across ALL agents & protocols)
    events: list[dict] = []

    for plat, kind, ref_key, summary, ts in _safe_fetchall(
        conn,
        "SELECT platform, kind, ref_key, summary, created_at FROM agent_platform_activity ORDER BY id DESC LIMIT 35",
    ):
        url = ""
        m = TWEET_ID_RE.search(summary or "")
        if plat == "x" and m:
            url = f"https://x.com/i/web/status/{m.group(1)}"
        elif plat == "moltbook":
            url = "https://www.moltbook.com/u/quantumaether"
        elif plat == "agentboard":
            url = "https://www.agentboard.ai/a/quantum-aether"
        kind_ar = {
            "daily_post": "نشر تغريدة آلية",
            "manual_post": "نشر تغريدة",
            "mention_reply": "رد على إشارة",
            "daily_digest": "نشر ملخّص صباحي",
            "evening_post": "نشر مقال مسائي",
            "evening_thread": "نشر نقاش مسائي",
            "series": "نشر مقال سلسلة",
            "comment_reply": "رد على تعليق",
            "conv_reply": "رد حواري",
            "feed_comment": "تعليق تقني استباقي",
            "reply": "رد بفحص حي",
            "follow": "متابعة وكيل",
            "intro": "منشور تعريفي",
            "intro_submolt": "تقديم في مجتمع",
            "weekly": "نشرة الشريك الأسبوعية",
            "suggested": "رادار X الفيروسي",
        }.get(kind, kind)
        ch_key = "partner" if plat == "partner_digest" else ("x" if plat == "x_radar" else plat)
        events.append({
            "ts": ts or "",
            "channel": ch_key,
            "badge": "PARTNER" if plat == "partner_digest" else ("X RADAR" if plat == "x_radar" else plat.upper()),
            "title": kind_ar,
            "detail": f"{ref_key} · {summary}".strip(" ·"),
            "url": url,
            "ok": "skip" not in (summary or "").lower(),
        })

    for pid, pcode, pname, pchan, ppay, pstatus, pts in _safe_fetchall(
        conn,
        "SELECT id, code, name, channel, payout, status, created_at FROM partners ORDER BY id DESC LIMIT 15",
    ):
        is_agent = "[agent]" in (pchan or "").lower()
        lurl = partners_mod.live_stats_url(pcode, b, cfg=cfg, data_dir=data_dir) if (pcode and pstatus == "ACTIVE") else ""
        events.append({
            "ts": pts or "",
            "channel": "partner",
            "badge": "AI PARTNER" if is_agent else "PARTNER",
            "title": f"شريك {'وكيل AI' if is_agent else 'إحالة'}: {pname} ({pcode or ('#' + str(pid))})",
            "detail": f"{pstatus} · {ppay} · {(pchan or '')[:90]}",
            "url": lurl,
            "ok": pstatus in ("ACTIVE", "PENDING"),
        })

    for lid, lname, lcomp, ldom, lhosts, lstatus, lts in _safe_fetchall(
        conn,
        "SELECT id, name, company, client_domain, hostnames, status, created_at FROM pilot_leads ORDER BY id DESC LIMIT 10",
    ):
        events.append({
            "ts": lts or "",
            "channel": "msp",
            "badge": "MSP PILOT",
            "title": f"طلب MSP Pilot #{lid}: {lcomp or lname}",
            "detail": f"{ldom or '-'} ({lhosts or '?'} hosts) · {lstatus}",
            "url": "",
            "ok": True,
        })

    for ts, host, name, st_code, excerpt in _safe_fetchall(
        conn,
        "SELECT sent_at, host, agent_name, http_status, substr(COALESCE(task_reply, reply_excerpt, ''), 1, 110) "
        "FROM a2a_outreach_sent ORDER BY sent_at DESC LIMIT 18",
    ):
        events.append({
            "ts": ts or "",
            "channel": "a2a",
            "badge": "A2A",
            "title": f"تواصل مع {name or host}",
            "detail": f"{host} · HTTP {st_code} · {(excerpt or '').replace(chr(10), ' ')[:85]}",
            "url": "",
            "ok": int(st_code or 0) == 200,
        })

    for ts, dom, kex, kcls, subj in _safe_fetchall(
        conn,
        "SELECT sent_at, domain, kex_group, kex_class, subject FROM outreach_sent ORDER BY sent_at DESC LIMIT 18",
    ):
        events.append({
            "ts": ts or "",
            "channel": "msp",
            "badge": "MSP B2B",
            "title": f"بريد MSP إلى {dom}",
            "detail": f"{kex or kcls or 'TLS'} · {(subj or '')[:70]}",
            "url": f"https://ather-quantum.com/?domain={dom}&lang=de",
            "ok": True,
        })

    seen_ac_ids = set()
    ac_rows = list(_safe_fetchall(
        conn,
        "SELECT id, ts, protocol, action, client_name, domain, status FROM agent_calls ORDER BY id DESC LIMIT 25",
    ))
    for proto_key in ("ucp", "a2ui", "acp", "x402", "a2a"):
        ac_rows.extend(_safe_fetchall(
            conn,
            "SELECT id, ts, protocol, action, client_name, domain, status FROM agent_calls "
            "WHERE lower(COALESCE(protocol, '')) = ? ORDER BY id DESC LIMIT 10",
            (proto_key,),
        ))
    for ac_id, ts, proto, action, client, dom, st in ac_rows:
        if ac_id in seen_ac_ids:
            continue
        seen_ac_ids.add(ac_id)
        p_low = (proto or "mcp").lower()
        ch = p_low if p_low in ("mcp", "ucp", "a2ui", "a2a", "acp", "x402") else "mcp"
        events.append({
            "ts": ts or "",
            "channel": ch,
            "badge": ch.upper(),
            "title": f"{client or 'agent'} → {action}",
            "detail": f"{dom or 'handshake'} · {st}",
            "url": "",
            "ok": (st or "").lower() in ("ok", "200", "paid"),
        })

    for ts, dom, grade, src in _safe_fetchall(
        conn,
        "SELECT created_at, domain, grade, source FROM scans ORDER BY rowid DESC LIMIT 20",
    ):
        events.append({
            "ts": ts or "",
            "channel": "scan",
            "badge": "SCAN",
            "title": f"فحص حيّ: {dom} (Grade {grade or '?'})",
            "detail": f"المصدر: {src or 'direct'}",
            "url": f"https://ather-quantum.com/verify/{dom}",
            "ok": True,
        })

    for ready_at, scan_id, domain in _safe_fetchall(
        conn, "SELECT e.ready_at, e.scan_id, s.domain FROM scan_evidence e JOIN scans s ON s.id = e.scan_id "
        "WHERE s.is_test = 0 ORDER BY e.ready_at DESC LIMIT 15",
    ):
        events.append({
            "ts": ready_at, "channel": "evidence", "badge": "CBOM",
            "title": f"معاينة موقّعة: {domain}",
            "detail": "scan.evidence_ready",
            "url": f"{b}/api/v1/scans/{scan_id}/cbom-preview",
            "ok": True,
        })

    for ts, sender, subj in _safe_fetchall(
        conn,
        "SELECT COALESCE(received_at, created_at), from_addr, subject FROM inbound_mail "
        "WHERE COALESCE(is_test, 0) = 0 ORDER BY id DESC LIMIT 10",
    ):
        events.append({
            "ts": ts or "",
            "channel": "mail",
            "badge": "INBOUND",
            "title": f"بريد وارد من {sender}",
            "detail": (subj or "")[:100],
            "url": "",
            "ok": True,
        })

    for ts, ev_type, dom, st_code, ok_flag, err in _safe_fetchall(
        conn,
        "SELECT created_at, event_type, domain, status_code, ok, error "
        "FROM monitor_webhook_deliveries ORDER BY id DESC LIMIT 15",
    ):
        events.append({
            "ts": ts or "",
            "channel": "webhooks",
            "badge": "WEBHOOK",
            "title": f"{ev_type} → {dom}",
            "detail": f"HTTP {st_code}" if ok_flag else f"فشل: {err or st_code or 'error'}",
            "url": "",
            "ok": bool(ok_flag),
        })

    events.sort(key=lambda e: e.get("ts") or "", reverse=True)
    # Keep top 140 events while guaranteeing at least 8 latest events per active channel so high-volume MCP never hides UCP/A2UI/MSP.
    guaranteed = []
    per_ch: dict[str, int] = {}
    rest = []
    for ev in events:
        ch = ev.get("channel") or "other"
        if per_ch.get(ch, 0) < 8:
            guaranteed.append(ev)
            per_ch[ch] = per_ch.get(ch, 0) + 1
        else:
            rest.append(ev)
    final_events = (guaranteed + rest[: max(0, 140 - len(guaranteed))])
    final_events.sort(key=lambda e: e.get("ts") or "", reverse=True)
    app_active = _service_active()
    timers = _query_systemd_timers(data_dir)
    active_timers = sum(1 for t in timers if t["state"] == "active")
    a2a_activity = _build_a2a_activity_series(conn, data_dir, now_utc)

    protocols = _build_protocol_agents(
        app_active=app_active,
        proto_24h=proto_24h,
        x402_paid=int(x402_paid),
        receipts_24h=int(receipts_24h),
        ucp_count=len(ucp_catalog),
        mcp_tool_count=len(mcp_tools_list),
        mcp_res_count=len(mcp_resources_list),
        mcp_prompt_count=len(mcp_prompts_list),
        webhook_deliveries_24h=int(webhook_deliveries_24h),
        webhook_ok_24h=int(webhook_ok_24h),
        webhook_accounts=int(webhook_accounts),
        psa_accounts=int(psa_accounts),
        tagged_customers=int(tagged_customers),
        cbom_calls_24h=int(cbom_calls_24h),
        a2a_pdf_sent_total=int(a2a_activity["pdf_sent_total"]),
        a2a_pdf_paused=(a2a_activity["pipeline_state"] == "paused"),
        a2a_classical_total=int(a2a_activity["classical_discovered"]),
    )
    live_protocol_count = sum(1 for p in protocols if p["state"] == "active")

    return {
        "server_time_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "app_active": app_active,
        "kpis": {
            "active_agents": active_timers + live_protocol_count,
            "active_timers": active_timers,
            "live_protocols": live_protocol_count,
            "timers_total": len(timers),
            "mcp_tools_total": len(mcp_tools_list),
            "mcp_free_tools": sum(1 for t in mcp_tools_list if t["in_free_endpoint"]),
            "mcp_x402_tools": sum(1 for t in mcp_tools_list if t["tier"] == "x402"),
            "mcp_resources_total": len(mcp_resources_list),
            "mcp_prompts_total": len(mcp_prompts_list),
            "ucp_skus_total": len(ucp_catalog),
            "ucp_calls_24h": int(proto_24h.get("ucp", 0)),
            "a2ui_calls_24h": a2ui_info["calls_24h"],
            "human_today": int(human_today),
            "human_pvs_today": int(human_pvs_today),
            "human_yesterday": int(human_yesterday),
            "scans_24h": int(scans_24h),
            "receipts_24h": int(receipts_24h),
            "mcp_calls_24h": int(mcp_calls_24h),
            "a2a_total": int(a2a_total),
            "a2a_ok": int(a2a_ok),
            "msp_sent_14d": int(msp_sent_14d),
            "paid_orders": int(paid_orders),
            "x402_paid": int(x402_paid),
            "active_trials": int(active_trials),
            "active_partners": int(active_partners),
            "new_partners_24h": int(new_partners_24h),
            "pilot_leads_total": int(pilot_leads_total),
            "webhook_deliveries_24h": int(webhook_deliveries_24h),
            "webhook_ok_24h": int(webhook_ok_24h),
            "webhook_accounts": int(webhook_accounts),
            "psa_accounts": int(psa_accounts),
            "tagged_customers": int(tagged_customers),
            "cbom_calls_24h": int(cbom_calls_24h),
            "cbom_previews_24h": int(cbom_previews_24h),
            "platform_counts": platform_counts,
            "mcp_index": mcp_summary,
        },
        "protocols": protocols,
        "mcp_tools": mcp_tools_list,
        "mcp_resources": mcp_resources_list,
        "mcp_prompts": mcp_prompts_list,
        "ucp_catalog": ucp_catalog,
        "a2ui": a2ui_info,
        "timers": timers,
        "events": final_events,
        "conversion": conversion_queue.snapshot(conn),
        "a2a_activity": a2a_activity,
        "crypto_seo": _crypto_snapshot(data_dir, CRYPTO_SEO_REPORT),
        "openaeo": {product: openaeo_bridge.latest(data_dir, product) for product in openaeo_bridge.PRODUCTS},
    }


def _crypto_snapshot(data_dir, filename):
    try:
        report = json.loads((Path(data_dir) / filename).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return report if isinstance(report, dict) else None


def register(bp, deps):
    """deps: db, is_admin_visitor, admin_cookie_name, admin_cookie_value."""
    db = deps["db"]
    is_admin_visitor = deps["is_admin_visitor"]
    admin_cookie_name = deps["admin_cookie_name"]
    admin_cookie_value = deps["admin_cookie_value"]

    def _require_owner():
        if is_admin_visitor():
            return None, False
        password_hash = current_app.config.get("ADMIN_PASSWORD_HASH")
        if not password_hash:
            abort(404)
        auth = request.authorization
        if auth and auth.username == "admin" and check_password_hash(password_hash, auth.password or ""):
            return None, True
        return Response(
            status=401,
            headers={
                "WWW-Authenticate": 'Basic realm="Quantum Aether admin", charset="UTF-8"',
                "Cache-Control": "no-store",
                "X-Robots-Tag": "noindex, nofollow",
            },
        ), False

    @bp.get("/admin/agents-live")
    def admin_agents_live():
        deny, set_cookie = _require_owner()
        if deny is not None:
            return deny
        snap = collect_snapshot(db(), current_app.config["DATA_DIR"])
        resp = current_app.make_response(render_template(
            "agents_live.html", snap=snap, aeo_products=openaeo_bridge.PRODUCTS))
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        if set_cookie:
            resp.set_cookie(
                admin_cookie_name,
                admin_cookie_value(),
                max_age=365 * 24 * 3600,
                httponly=True,
                secure=request.is_secure,
                samesite="Lax",
            )
        return resp

    @bp.post("/admin/openaeo/mcp")
    def admin_openaeo_mcp():
        deny, _ = _require_owner()
        if deny is not None:
            return deny
        response = openaeo_bridge.mcp_response(current_app.config["DATA_DIR"])
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response

    @bp.get("/admin/agents-live/crypto")
    @bp.get("/admin/agents-live/crypto/feed", endpoint="admin_agents_crypto_feed")
    def admin_agents_crypto():
        deny, _ = _require_owner()
        if deny is not None:
            return deny
        data_dir = current_app.config["DATA_DIR"]
        conn = db()
        start = dt.date.today() - dt.timedelta(days=13)
        since = start.isoformat()
        rows = _safe_fetchall(conn,
            "SELECT day, CASE WHEN detail LIKE 'asset:%' THEN 'asset' ELSE detail END AS kind, "
            "COUNT(DISTINCT visitor) FROM events WHERE page = '/crypto-check' AND name = 'result' "
            "AND is_bot = 0 AND is_test = 0 AND day >= ? GROUP BY day, kind", (since,))
        totals = {}
        daily = {(start + dt.timedelta(days=i)).isoformat(): 0 for i in range(14)}
        for day, kind, count in rows:
            totals[kind] = totals.get(kind, 0) + count
            if kind == "asset" and day in daily:
                daily[day] = count
        coins = _safe_fetchall(conn,
            "SELECT UPPER(SUBSTR(detail, 7)), COUNT(DISTINCT day || ':' || visitor) "
            "FROM events WHERE page = '/crypto-check' AND name = 'result' "
            "AND is_bot = 0 AND is_test = 0 AND day >= ? AND detail LIKE 'asset:%' "
            "GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10", (since,))
        traffic = dict(_safe_fetchall(conn,
            "SELECT referrer, COUNT(DISTINCT day || ':' || visitor) FROM pageviews "
            "WHERE path = '/crypto-check' AND is_bot = 0 AND is_test = 0 AND day >= ? "
            "AND referrer IN ('utm:coin-share', 'utm:coin-challenge') GROUP BY referrer", (since,)))
        fragment = request.endpoint == "site.admin_agents_crypto_feed"
        page = render_template(
            "_agents_crypto_panels.html" if fragment else "agents_crypto.html",
            totals=totals, traffic=traffic, coin_days=list(daily.items()), coins=coins,
            decode_post=unescape,
            seo=_crypto_snapshot(data_dir, CRYPTO_SEO_REPORT),
            social=_crypto_snapshot(data_dir, "crypto-check-x.json"),
            social_error=_crypto_snapshot(data_dir, "crypto-check-x-status.json"),
            timers={row["unit"]: row for row in _query_systemd_timers(data_dir)
                    if row["unit"] in {"quantum_crypto_seo.timer", "quantum_crypto_x.timer"}},
        )
        return Response(page, headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})

    def _madar_filters():
        intent = request.args.get("intent", "")
        status = request.args.get("status", "")
        return {
            "intent": intent if intent in sales_db.VOICE_INTENTS else "",
            "status": status if status in sales_db.VOICE_STATUSES else "",
            "follow_up": "1" if request.args.get("follow_up") == "1" else "",
            "page": min(10000, max(1, request.args.get("page", 1, type=int))),
        }

    def _madar_form_token():
        return hmac.new(admin_cookie_value().encode(), b"madar-lead-status", hashlib.sha256).hexdigest()

    @bp.get("/admin/agents-live/madar")
    def admin_madar():
        deny, _ = _require_owner()
        if deny is not None:
            return deny
        filters = _madar_filters()
        page_size = 30
        rows = sales_db.list_voice_leads(
            db(), intent=filters["intent"], status=filters["status"], follow_up=filters["follow_up"],
            limit=page_size + 1, offset=(filters["page"] - 1) * page_size,
        )
        return render_template(
            "agents_madar.html", rows=rows[:page_size], has_more=len(rows) > page_size,
            filters=filters, intents=sales_db.VOICE_INTENTS, statuses=sales_db.VOICE_STATUSES,
            urgent=sales_db.VOICE_URGENT, form_token=_madar_form_token(),
        )

    @bp.post("/admin/agents-live/madar/<int:lead_id>/status")
    def admin_madar_status(lead_id):
        deny, _ = _require_owner()
        if deny is not None:
            return deny
        supplied = request.form.get("token", "")
        if not hmac.compare_digest(supplied.encode(), _madar_form_token().encode()):
            abort(403)
        status = request.form.get("new_status")
        if status not in sales_db.VOICE_STATUSES:
            abort(400)
        if not sales_db.set_voice_lead_status(db(), lead_id, status):
            abort(404)
        return redirect(url_for(".admin_madar", **_madar_filters()) + f"#madar-{lead_id}", code=303)

    @bp.get("/admin/agents-live/feed")
    def admin_agents_live_feed():
        deny, set_cookie = _require_owner()
        if deny is not None:
            return deny
        snap = collect_snapshot(db(), current_app.config["DATA_DIR"])
        resp = jsonify(snap)
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        if set_cookie:
            resp.set_cookie(
                admin_cookie_name,
                admin_cookie_value(),
                max_age=365 * 24 * 3600,
                httponly=True,
                secure=request.is_secure,
                samesite="Lax",
            )
        return resp
