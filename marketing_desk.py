#!/usr/bin/env python3
"""marketing_desk.py — غرفة عمليات التسويق الآلية (5 موظفي تسويق أخلاقيين 24/7).

قراءة فقط من قاعدة البيانات + تحديث تغذية أخبار PQC في DATA_DIR + توليد حزمة تسويق يومية جاهزة للنشر
في /var/lib/quantum_saas/marketing_briefs/YYYY-MM-DD.md وإرسالها للمالك فقط.
يحفظ سجل العناصر المعروضة في marketing_briefs/history.json لمنع تكرار نفس روابط الرادار أو النطاقات
أو المنشورات يوماً بعد يوم. لا يرسل أي بريد لعملاء خارجيين ولا ينشر سباماً على أي منصة خارجية أبداً.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
from pathlib import Path
import sqlite3
import sys

import crawler_log
import generate_pqc_news
from mailer import Mailer, with_team_from

log = logging.getLogger("quantum_saas.marketing_desk")

SITE = "https://ather-quantum.com"

mail_from_with_team_name = with_team_from

HISTORY_TTL_DAYS = 60

PAY_SECTORS = (
    "banks-mena", "banks-dach", "banks-europe", "banks-americas-apac",
    "finance-worldwide", "payments-fintech", "crypto-exchanges",
    "health-insurance-dach", "global-insurance-healthcare",
    "telecom", "enterprise-saas-b2b", "cloud-security", "companies-dach",
)
SECTOR_LABELS = {
    "banks-mena": ("بنوك الشرق الأوسط وشمال إفريقيا", "MENA banks", "MENA-Banken"),
    "banks-dach": ("بنوك ألمانيا والنمسا وسويسرا (DACH)", "DACH banks", "DACH-Banken"),
    "banks-europe": ("البنوك الأوروبية", "European banks", "Europäische Banken"),
    "banks-americas-apac": ("بنوك الأمريكتين وآسيا", "Americas & APAC banks", "Banken Amerika & APAC"),
    "health-insurance-dach": ("التأمين الصحي في DACH", "DACH health insurers", "Krankenkassen DACH"),
    "telecom": ("شركات الاتصالات", "telecom operators", "Telekommunikationsanbieter"),
    "finance-worldwide": ("المؤسسات المالية العالمية", "global financial institutions", "Globale Finanzinstitute"),
    "payments-fintech": ("المدفوعات والتقنية المالية", "payments & fintech", "Zahlungsdienstleister & FinTech"),
    "enterprise-saas-b2b": ("منصات SaaS للشركات", "B2B enterprise SaaS", "B2B-Enterprise-SaaS"),
    "cloud-security": ("مزوّدو السحابة والأمن", "cloud & security providers", "Cloud- & Sicherheitsanbieter"),
    "companies-dach": ("الشركات الكبرى في DACH", "major DACH enterprises", "Großunternehmen DACH"),
    "global-insurance-healthcare": ("التأمين والرعاية الصحية العالمية", "global insurance & healthcare", "Versicherung & Gesundheit"),
    "crypto-exchanges": ("منصات تداول الأصول الرقمية", "crypto exchanges", "Krypto-Börsen"),
}

# Daily rotating featured landing pages/guides so each day's posts link to fresh pages
DAILY_SPOTLIGHTS = (
    ("/tools/post-quantum-tls-checker", "أداة فحص جاهزية TLS لما بعد الكم", "Free Post-Quantum TLS Checker", "Kostenloser Post-Quanten-TLS-Checker"),
    ("/agents#attestation", "شهادة TLS الموقّعة للمدققين (5.00 USDC — PDF + CycloneDX 1.6 CBOM + عيّنة مجانية)", "Auditor-Ready Signed PDF + CycloneDX CBOM Attestation (5.00 USDC + free sample PDF)", "Signierter TLS-Prüfbericht + CycloneDX CBOM für Prüfer (5,00 USDC + Gratis-Muster)"),
    ("/guides/tls-clienthello-middlebox-fragmentation", "دليل تعثّر ClientHello مع الجدران النارية", "ClientHello Fragmentation & Middlebox Guide", "Leitfaden: ClientHello-Fragmentierung & Firewalls"),
    ("/guides/bsi-tr-02102-2-post-quantum-tls", "دليل متطلبات BSI TR-02102-2 وNIS2/DORA", "BSI TR-02102-2 & NIS2/DORA PQC TLS Guide", "BSI TR-02102-2 & NIS2/DORA Praxis-Leitfaden"),
    ("/partners#agent-affiliate", "برنامج الشراكة والعمولة للوكلاء والبشر (30% عمولة متكررة)", "AI Agent & Partner Affiliate Programme (30% recurring commission)", "Partner- & KI-Agenten-Affiliate-Programm (30 % wiederkehrende Provision)"),
    ("/policies/qa-pqc-transport/1.0", "مواصفة الإيصالات الموقّعة Ed25519 (qa-pqc-transport 1.0)", "Signed Ed25519 TLS Receipts (qa-pqc-transport 1.0)", "Signierte Ed25519-TLS-Prüfbelege (v1.0)"),
    ("/partners", "برنامج البايلوت لشركاء ومزوّدي خدمات IT (290 €)", "MSP Partner Pilot (up to 50 hostnames, 290 €)", "IT-Dienstleister-Pilot (bis zu 50 Hostnamen, 290 €)"),
    ("/guides/openssl-3-5-curl-x25519mlkem768", "دليل OpenSSL 3.5 وcurl لتفعيل X25519MLKEM768", "OpenSSL 3.5 & curl X25519MLKEM768 Cookbook", "OpenSSL 3.5 & curl X25519MLKEM768 Anleitung"),
    ("/guides/securing-mcp-a2a-acp-agents-post-quantum-tls", "دليل تأمين وكلاء MCP وA2A بـ PQ-TLS", "Securing MCP, A2A & ACP Agents with PQ-TLS", "MCP-, A2A- & ACP-Agenten mit PQ-TLS absichern"),
)


def conn_ro(db_path: str) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


# ---------------------------------------------------------------- Anti-repetition history store
def _history_path(data_dir: str) -> Path:
    return Path(data_dir) / "marketing_briefs" / "history.json"


def load_history(data_dir: str, today: dt.date) -> dict:
    """Load previously shown URLs/domains and drop entries older than HISTORY_TTL_DAYS (except permanent URL buckets)."""
    empty = {
        "radar_urls": {},
        "news_urls": {},
        "shoutout_domains": {},
        "priority_cf_domains": {},
        "regression_keys": {},
        "x_viral_tweet_ids": {},
    }
    path = _history_path(data_dir)
    if not path.exists():
        return empty
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return empty
    except Exception:
        return empty

    cutoff = (today - dt.timedelta(days=HISTORY_TTL_DAYS)).isoformat()
    out = {}
    for bucket in empty:
        entries = raw.get(bucket)
        if not isinstance(entries, dict):
            out[bucket] = {}
            continue
        if bucket in ("radar_urls", "news_urls", "regression_keys", "x_viral_tweet_ids"):
            # Never re-show an already-briefed radar discussion, news link, X viral tweet, or same-week regression
            out[bucket] = {str(k): str(v) for k, v in entries.items()}
        else:
            out[bucket] = {str(k): str(v) for k, v in entries.items() if str(v) >= cutoff}
    return out


def save_history(data_dir: str, history: dict) -> None:
    path = _history_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(history, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- Employee 1: Intent Radar Reply Drafter
def employee_radar_replies(
    c: sqlite3.Connection,
    limit: int = 4,
    seen_urls: set[str] | None = None,
) -> list[dict]:
    """يقرأ أعلى النقاشات الساخنة الجديدة غير المعروضة سابقاً من radar_seen ويجهّز لكل منها مسودة رد تقني."""
    already = seen_urls or set()
    try:
        rows = c.execute(
            "SELECT url, source, title, topic, intent, stack, score, found_at "
            "FROM radar_seen ORDER BY found_at DESC, score DESC LIMIT ?",
            (max(limit * 10, 50),),
        ).fetchall()
    except sqlite3.Error:
        return []
    drafts = []
    for r in rows:
        url = r["url"]
        if not url or url in already:
            continue
        intent = (r["intent"] or "discussion").lower()
        stack = (r["stack"] or "general").lower()
        topic = (r["topic"] or "").lower()
        title = r["title"] or ""
        t_low = title.lower()
        if stack == "clienthello" or "clienthello" in t_low:
            guide = f"{SITE}/guides/tls-clienthello-middlebox-fragmentation"
            reply = (
                "We have been seeing this across enterprise middleboxes/firewalls whenever clients advertise "
                "X25519MLKEM768 (~1.2 KB ClientHello spanning two TCP segments). "
                "Quick way to verify whether an upstream endpoint actually completes the hybrid PQ handshake "
                f"(or triggers a silent fallback/hang): {SITE}/ (free single-handshake check, no login) — "
                f"and diagnostic notes on middlebox fragmentation: {guide}"
            )
        elif topic == "cbom" or "cbom" in t_low or "cyclonedx" in t_low or "nis2" in t_low or "dora" in t_low:
            reply = (
                "For external TLS cryptographic evidence (CycloneDX 1.6 CBOM + Ed25519 JWS signed receipt + "
                "printable auditor PDF), we built an automated point-in-time attestation bundle that verifies "
                "the live negotiated TLS 1.3 key-exchange group (X25519MLKEM768 vs classical). "
                f"You can inspect a free archived sample PDF (no signup) at {SITE}/api/v1/attestation/sample.pdf "
                f"or check any hostname for free at {SITE}/"
            )
        elif topic == "mcp" or "mcp" in t_low or "a2a" in t_low:
            reply = (
                "If your agents or MCP/A2A tools need live post-quantum TLS checks (X25519MLKEM768) or paid x402 "
                f"Ed25519 receipts + CycloneDX CBOM ($0.10 batch / $0.25 CBOM), we expose a remote MCP server ({SITE}/mcp) and an A2A Agent Card "
                f"({SITE}/.well-known/agent-card.json), plus a guide on securing agent transport: "
                f"{SITE}/guides/securing-mcp-a2a-acp-agents-post-quantum-tls"
            )
        elif intent == "question":
            reply = (
                "If you want to verify whether your public TLS endpoints actually negotiate hybrid "
                "post-quantum key exchange (X25519MLKEM768) vs falling back to classical X25519/P-256, "
                f"you can run a quick one-handshake check here (free, no signup): {SITE}/ — "
                f"and we publish weekly sector benchmarks across 11,000+ domains at {SITE}/adoption"
            )
        else:
            reply = (
                "Great thread. We track live hybrid post-quantum TLS (X25519MLKEM768) adoption weekly across "
                f"11,000+ public domains and banking/telecom/government watchlists ({SITE}/adoption). "
                f"Happy to share any server-specific data or you can test any hostname directly at {SITE}/"
            )
        drafts.append({
            "source": r["source"],
            "score": r["score"],
            "title": title,
            "url": url,
            "intent": intent,
            "reply": reply,
        })
        if len(drafts) >= limit:
            break
    return drafts


# ---------------------------------------------------------------- Employee 2: Data Journalist & Content Studio
def employee_data_journalist(
    c: sqlite3.Connection,
    today: dt.date | None = None,
    shown_regressions: set[str] | None = None,
) -> dict:
    """يحلل أحدث مسح أسبوعي ويدوّر زاوية القصة والقطاع والصفحة المميّزة يومياً لمنع التكرار."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    day_idx = today.toordinal()
    seen_reg = shown_regressions or set()

    weeks = [r[0] for r in c.execute("SELECT DISTINCT week FROM adoption_results ORDER BY week DESC LIMIT 2")]
    if not weeks:
        return {"week": None}
    wk = weeks[0]
    prev_wk = weeks[1] if len(weeks) > 1 else None

    ov = c.execute(
        "SELECT COUNT(*) AS total, SUM(CASE WHEN ok=1 THEN 1 ELSE 0 END) AS ok_n, "
        "SUM(CASE WHEN ok=1 AND pq=1 THEN 1 ELSE 0 END) AS pq_n, "
        "SUM(CASE WHEN ok=1 AND grade IN ('C','F') THEN 1 ELSE 0 END) AS cf_n "
        "FROM adoption_results WHERE week=?",
        (wk,),
    ).fetchone()
    ok_n = ov["ok_n"] or 0
    pq_n = ov["pq_n"] or 0
    pq_pct = round(100.0 * pq_n / ok_n, 1) if ok_n else 0.0

    ph = ",".join("?" for _ in PAY_SECTORS)
    sectors = []
    for r in c.execute(
        f"SELECT sector, COUNT(*) AS total, SUM(CASE WHEN ok=1 THEN 1 ELSE 0 END) AS ok_n, "
        f"SUM(CASE WHEN ok=1 AND pq=1 THEN 1 ELSE 0 END) AS pq_n, "
        f"SUM(CASE WHEN ok=1 AND grade IN ('C','F') THEN 1 ELSE 0 END) AS cf_n "
        f"FROM adoption_results WHERE week=? AND sector IN ({ph}) GROUP BY sector",
        (wk, *PAY_SECTORS),
    ):
        sok = r["ok_n"] or 0
        spq = r["pq_n"] or 0
        if sok < 10:
            continue
        pct = round(100.0 * spq / sok, 1)
        sectors.append({
            "sector": r["sector"], "ok": sok, "pq": spq, "pct": pct,
            "not_pq_pct": round(100.0 - pct, 1), "cf": r["cf_n"] or 0,
        })
    sectors.sort(key=lambda x: (x["pct"], -x["cf"]))

    all_regressions, fresh_regressions, upgrades = [], [], []
    if prev_wk:
        for r in c.execute(
            "SELECT cur.domain, cur.sector, prev.grade AS old_g, cur.grade AS new_g "
            "FROM adoption_results cur JOIN adoption_results prev "
            "ON cur.domain = prev.domain AND prev.week = ? "
            "WHERE cur.week = ? AND cur.ok = 1 AND prev.ok = 1 AND cur.unsure = 0 AND prev.unsure = 0 "
            "AND prev.pq = 1 AND cur.pq = 0 ORDER BY cur.sector IS NULL, cur.domain LIMIT 50",
            (prev_wk, wk),
        ):
            item = dict(r)
            all_regressions.append(item)
            reg_key = f"{wk}:{item['domain']}"
            if reg_key not in seen_reg:
                fresh_regressions.append(item)
        for r in c.execute(
            "SELECT cur.domain, cur.sector, prev.grade AS old_g, cur.grade AS new_g "
            "FROM adoption_results cur JOIN adoption_results prev "
            "ON cur.domain = prev.domain AND prev.week = ? "
            "WHERE cur.week = ? AND cur.ok = 1 AND prev.ok = 1 AND cur.unsure = 0 AND prev.unsure = 0 "
            "AND prev.pq = 0 AND cur.pq = 1 ORDER BY cur.sector IS NULL, cur.domain LIMIT 100",
            (prev_wk, wk),
        ):
            upgrades.append(dict(r))

    # Rotate featured spotlight page & featured sector each day so drafts vary cleanly
    spot_path, spot_ar, spot_en, spot_de = DAILY_SPOTLIGHTS[day_idx % len(DAILY_SPOTLIGHTS)]
    spot_url_ar = f"{SITE}{spot_path}" + ("&lang=ar" if "?" in spot_path else "?lang=ar")
    spot_url_en = f"{SITE}{spot_path}" + ("&lang=en" if "?" in spot_path else "?lang=en")
    spot_url_de = f"{SITE}{spot_path}" + ("&lang=de" if "?" in spot_path else "?lang=de")

    ar_pool = [s for s in sectors if s["sector"] in ("banks-mena", "telecom", "payments-fintech", "finance-worldwide", "crypto-exchanges")] or sectors
    de_pool = [s for s in sectors if s["sector"] in ("health-insurance-dach", "banks-dach", "companies-dach", "banks-europe", "enterprise-saas-b2b")] or sectors
    ar_focus = ar_pool[day_idx % len(ar_pool)] if ar_pool else None
    de_focus = de_pool[day_idx % len(de_pool)] if de_pool else None

    # Rotate 3-sector slice for EN/X posts across available sectors
    if len(sectors) > 3:
        start = (day_idx * 2) % len(sectors)
        en_slice = [sectors[(start + i) % len(sectors)] for i in range(3)]
    else:
        en_slice = sectors[:3]

    ar_post = ""
    if ar_focus:
        ar_label = SECTOR_LABELS.get(ar_focus["sector"], (ar_focus["sector"], ar_focus["sector"], ar_focus["sector"]))[0]
        sector_hub_ar = f"{SITE}/adoption/sector/{ar_focus['sector']}?lang=ar"
        ar_post = (
            f"📊 لقطة قطاعية من مسح {ok_n:,} موقعًا عالميًا ({wk} · {today.isoformat()}):\n"
            f"• في قطاع {ar_label}: {ar_focus['not_pq_pct']}% ما زالت على التشفير التقليدي فقط "
            f"(جاهزية PQ: {ar_focus['pct']}%، ومنها {ar_focus['cf']} مؤسسة بدرجة C أو F).\n"
            f"• المتوسط العالمي لتبني X25519MLKEM768 وصل إلى {pq_pct}%.\n\n"
            f"صفحة القطاع: {sector_hub_ar}\n"
            f"{spot_ar}: {spot_url_ar}\n"
            "#الأمن_السيبراني #التشفير_ما_بعد_الكم #ساما #PQC #TLS"
        )

    en_lines = "\n".join(
        f"- {SECTOR_LABELS.get(s['sector'], (s['sector'], s['sector'], s['sector']))[1]}: "
        f"{s['pct']}% PQ-ready ({s['not_pq_pct']}% classical, {s['cf']} Grade C/F)"
        for s in en_slice
    )
    en_post = (
        f"Post-Quantum TLS sector spotlight ({wk} · {today.isoformat()}, {ok_n:,} public hosts):\n\n"
        f"Global X25519MLKEM768 adoption is {pq_pct}%. Today's sector comparison:\n"
        f"{en_lines}\n\n"
        + (f"Silent regressions tracked this week: {len(all_regressions)} hosts dropped from hybrid PQ back to classical.\n\n" if all_regressions else "")
        + f"{spot_en}: {spot_url_en}\n"
        f"Full weekly tracker: {SITE}/adoption\n"
        "#PostQuantum #TLS #InfoSec #DORA #NIS2 #MLKEM"
    )

    de_post = ""
    if de_focus:
        de_label = SECTOR_LABELS.get(de_focus["sector"], ("", "", de_focus["sector"]))[2]
        sector_hub_de = f"{SITE}/adoption/sector/{de_focus['sector']}?lang=de"
        de_post = (
            f"📊 Post-Quanten-TLS-Update ({wk} · {today.isoformat()}, {ok_n:,} geprüfte Hosts):\n"
            f"• Global nutzen bereits {pq_pct}% X25519MLKEM768.\n"
            f"• Fokus heute — {de_label}: erst {de_focus['pct']}% PQ-fähig "
            f"({de_focus['not_pq_pct']}% noch klassisch, {de_focus['cf']}× Note C/F — relevant für NIS2 & DORA).\n\n"
            f"Branchenübersicht: {sector_hub_de}\n"
            f"{spot_de}: {spot_url_de}\n"
            "#PostQuantum #Cybersicherheit #NIS2 #DORA #TLS"
        )

    x_thread = [
        f"1/ {wk} Post-Quantum TLS spotlight ({today.isoformat()}): {pq_pct}% of {ok_n:,} public hosts negotiate hybrid X25519MLKEM768.",
        "2/ Sector breakdown today:\n" + "\n".join(
            f"• {SECTOR_LABELS.get(s['sector'], (s['sector'], s['sector'], s['sector']))[1]}: {s['pct']}% PQ ({s['cf']} C/F)"
            for s in en_slice
        ),
        f"3/ {spot_en}: {spot_url_en}",
    ]

    return {
        "week": wk, "prev_week": prev_wk, "ok": ok_n, "pq": pq_n, "pq_pct": pq_pct, "cf": ov["cf_n"] or 0,
        "weakest_sectors": sectors[:5], "regressions": fresh_regressions[:10], "all_regressions_count": len(all_regressions),
        "upgrades": upgrades, "spotlight": {"path": spot_path, "en": spot_en, "ar": spot_ar, "de": spot_de},
        "drafts": {"linkedin_ar": ar_post, "linkedin_en": en_post, "linkedin_de": de_post, "x_thread": x_thread},
    }


# ---------------------------------------------------------------- Employee 3: Viral Grade-A Badge Shoutouts
def employee_badge_shoutouts(
    c: sqlite3.Connection,
    week: str,
    upgrades: list[dict],
    limit: int = 5,
    shown_domains: set[str] | None = None,
) -> list[dict]:
    """يختار مؤسسات حاصلة على الدرجة A لم تُعرض في الأيام الـ 30 الماضية."""
    already = shown_domains or set()
    chosen = []
    seen = set(already)
    for u in upgrades:
        dom = (u.get("domain") or "").strip().lower()
        if u.get("new_g") == "A" and dom and dom not in seen:
            seen.add(dom)
            chosen.append((u["domain"], u.get("sector") or "newly-upgraded", True))
            if len(chosen) >= limit:
                break
    if len(chosen) < limit and week:
        ph = ",".join("?" for _ in PAY_SECTORS)
        for r in c.execute(
            f"SELECT domain, sector FROM adoption_results "
            f"WHERE week=? AND ok=1 AND pq=1 AND grade='A' AND sector IN ({ph}) "
            f"ORDER BY RANDOM() LIMIT ?",
            (week, *PAY_SECTORS, max((limit - len(chosen)) * 8, 40)),
        ):
            dom = (r["domain"] or "").strip().lower()
            if dom and dom not in seen:
                seen.add(dom)
                chosen.append((r["domain"], r["sector"], False))
                if len(chosen) >= limit:
                    break
    out = []
    for dom, sec, is_new in chosen:
        tag = "upgraded to" if is_new else "verified at"
        out.append({
            "domain": dom,
            "sector": sec,
            "badge_page": f"{SITE}/site/{dom}#badge",
            "shoutout": (
                f"👏 Congrats to {dom} ({sec}) — {tag} Grade A Post-Quantum TLS (X25519MLKEM768)! "
                f"Public verification & embeddable badge: {SITE}/site/{dom}#badge"
            ),
        })
    return out


# ---------------------------------------------------------------- Employee 4: B2B Lead Researcher
def employee_b2b_leads(
    c: sqlite3.Connection,
    week: str,
    day: str,
    limit: int = 8,
    shown_domains: set[str] | None = None,
    today: dt.date | None = None,
) -> dict:
    """يلتقط العملاء الساخنين (زيارة/فحص أمس) + أهداف C/F جديدة غير مراسَلة ولم تُعرض خلال آخر 30 يوماً."""
    skip = set()
    for tbl in ("outreach_sent", "outreach_suppress", "growth_suppress", "adoption_optout", "contacted_orgs"):
        try:
            skip |= {(r[0] or "").strip().lower().removeprefix("www.") for r in c.execute(f"SELECT domain FROM {tbl}") if r[0]}
        except sqlite3.Error:
            pass

    # 1) Inbound interested prospects (visited or scanned yesterday)
    inbound = []
    seen_in = set()
    for prefix in ("/site/", "/exposure/", "/executive-brief/"):
        try:
            for path, n in c.execute(
                "SELECT path, COUNT(*) FROM pageviews WHERE day=? AND is_bot=0 AND is_test=0 AND path LIKE ? GROUP BY path",
                (day, prefix + "%"),
            ):
                dom = path.split(prefix, 1)[1].split("?")[0].strip("/").lower().removeprefix("www.")
                if not dom or dom in skip or dom in seen_in or ".gov" in dom:
                    continue
                row = c.execute(
                    "SELECT grade, sector, grp FROM adoption_results WHERE week=? AND (domain=? OR domain=?) AND ok=1 AND pq=0",
                    (week, dom, "www." + dom),
                ).fetchone()
                if row and row["sector"] in PAY_SECTORS:
                    seen_in.add(dom)
                    inbound.append({"domain": dom, "grade": row["grade"], "sector": row["sector"],
                                    "group": row["grp"], "hits": n, "brief": f"{SITE}/executive-brief/{dom}"})
        except sqlite3.Error:
            pass

    # 2) Fresh priority uncontacted C/F domains (excluding previously shown domains & rotating sector focus)
    already_shown = shown_domains or set()
    priority_skip = skip | already_shown | seen_in
    today = today or dt.datetime.now(dt.timezone.utc).date()
    rotated_sectors = list(PAY_SECTORS)
    shift = today.toordinal() % len(rotated_sectors)
    rotated_sectors = rotated_sectors[shift:] + rotated_sectors[:shift]
    sector_rank = {sec: i for i, sec in enumerate(rotated_sectors)}

    ph = ",".join("?" for _ in PAY_SECTORS)
    candidates = []
    if week:
        for r in c.execute(
            f"SELECT domain, sector, grade, grp, tls FROM adoption_results "
            f"WHERE week=? AND ok=1 AND pq=0 AND unsure=0 AND grade IN ('F','C') AND sector IN ({ph}) "
            f"ORDER BY CASE grade WHEN 'F' THEN 0 ELSE 1 END, domain LIMIT 400",
            (week, *PAY_SECTORS),
        ):
            base = r["domain"].lower().removeprefix("www.")
            if base in priority_skip or ".gov" in base:
                continue
            priority_skip.add(base)
            candidates.append((
                0 if r["grade"] == "F" else 1,
                sector_rank.get(r["sector"], 99),
                base,
                {
                    "domain": base, "grade": r["grade"], "sector": r["sector"],
                    "tls": r["tls"], "group": r["grp"],
                    "site_url": f"{SITE}/site/{base}", "brief_url": f"{SITE}/executive-brief/{base}",
                },
            ))
    candidates.sort(key=lambda x: (x[0], x[1], x[2]))
    priority = [item for _, _, _, item in candidates[:limit]]
    return {"inbound_hot": inbound, "priority_cf": priority}


def employee_msp_hot_leads(c: sqlite3.Connection, today: dt.date | None = None) -> dict:
    """يرصد حالة دفعات MSP Pilot الألمانية (Wave-3/4/5) والعملاء الساخنين الذين فحصوا أو زاروا /partners."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    since_14d = (today - dt.timedelta(days=14)).isoformat()
    since_7d = (today - dt.timedelta(days=7)).isoformat()
    yesterday = (today - dt.timedelta(days=1)).isoformat()

    sent_rows = []
    try:
        sent_rows = c.execute(
            "SELECT domain, email, sent_at FROM outreach_sent "
            "WHERE sent_at >= ? AND (lang = 'de' OR subject LIKE '%Pilot%') ORDER BY sent_at DESC",
            (since_14d,),
        ).fetchall()
    except sqlite3.Error:
        pass
    msp_domains = {(r["domain"] or "").strip().lower().removeprefix("www."): dict(r) for r in sent_rows if r["domain"]}

    hot_matches = []
    if msp_domains:
        try:
            for r in c.execute(
                "SELECT domain, grade, created_at FROM scans WHERE created_at >= ? ORDER BY created_at DESC LIMIT 200",
                (since_7d,),
            ):
                d = (r["domain"] or "").strip().lower().removeprefix("www.")
                if d in msp_domains:
                    hot_matches.append({"domain": d, "signal": f"فحص حيّ (Grade {r['grade']})", "at": r["created_at"]})
        except sqlite3.Error:
            pass
        try:
            for path, n in c.execute(
                "SELECT path, COUNT(*) FROM pageviews WHERE day >= ? AND is_bot=0 AND is_test=0 AND path LIKE '/site/%' GROUP BY path",
                (since_7d,),
            ):
                d = path.split("/site/", 1)[1].split("?")[0].strip("/").lower().removeprefix("www.")
                if d in msp_domains:
                    hot_matches.append({"domain": d, "signal": f"زيارة /site/{d} ({n}×)", "at": since_7d})
        except sqlite3.Error:
            pass

    partners_pv = 0
    pricing_pv = 0
    try:
        partners_pv = c.execute(
            "SELECT COUNT(DISTINCT visitor) FROM pageviews WHERE day = ? AND is_bot=0 AND is_test=0 AND path = '/partners'",
            (yesterday,),
        ).fetchone()[0] or 0
        pricing_pv = c.execute(
            "SELECT COUNT(DISTINCT visitor) FROM pageviews WHERE day = ? AND is_bot=0 AND is_test=0 AND path = '/pricing'",
            (yesterday,),
        ).fetchone()[0] or 0
    except sqlite3.Error:
        pass

    recent_inbound = []
    try:
        for r in c.execute(
            "SELECT sender, subject, received_at FROM inbound_mail WHERE received_at >= ? ORDER BY received_at DESC LIMIT 5",
            (since_7d,),
        ):
            recent_inbound.append(dict(r))
    except sqlite3.Error:
        pass

    return {
        "msp_sent_14d": len(msp_domains),
        "hot_matches": hot_matches[:10],
        "partners_visitors_yesterday": int(partners_pv),
        "pricing_visitors_yesterday": int(pricing_pv),
        "recent_inbound": recent_inbound,
    }


# ---------------------------------------------------------------- Employee 5: GEO / AI Search Freshness
def employee_geo_freshness(
    data_dir: str,
    refresh_news: bool = True,
    seen_news_urls: set[str] | None = None,
) -> dict:
    """يحدّث تغذية أخبار PQC في DATA_DIR ويعرض الأخبار الجديدة غير المعروضة سابقاً فقط مع ملخص الزواحف."""
    already = seen_news_urls or set()
    news_status = {"updated": False, "items": 0, "fresh_items": [], "error": None}
    out_path = Path(data_dir) / "news_feed.json"
    if refresh_news:
        try:
            prev_out = generate_pqc_news.OUTPUT
            generate_pqc_news.OUTPUT = out_path
            try:
                rc = generate_pqc_news.main()
            finally:
                generate_pqc_news.OUTPUT = prev_out
            if rc == 0 and out_path.exists():
                doc = json.loads(out_path.read_text(encoding="utf-8"))
                items = doc.get("items") or []
                fresh = [it for it in items if it.get("url") and it["url"] not in already]
                news_status = {
                    "updated": True, "items": len(items), "fresh_items": fresh[:5],
                    "updated_at": doc.get("updated_at"), "error": None,
                }
            else:
                news_status["error"] = f"feed_refresh_rc_{rc}"
        except Exception as exc:
            news_status["error"] = f"{type(exc).__name__}: {exc}"[:140]
            log.warning("PQC news refresh failed: %s", news_status["error"])
    elif out_path.exists():
        try:
            doc = json.loads(out_path.read_text(encoding="utf-8"))
            items = doc.get("items") or []
            fresh = [it for it in items if it.get("url") and it["url"] not in already]
            news_status["items"] = len(items)
            news_status["fresh_items"] = fresh[:5]
        except Exception:
            pass
    crawlers = crawler_log.summary(data_dir, days=7)
    return {"news": news_status, "crawlers": crawlers}


# ---------------------------------------------------------------- Employee 6: Product & Partner Promotion Studio
def employee_promo_studio(c: sqlite3.Connection, today: dt.date | None = None) -> dict:
    """يولّد مسودة ترويجية يومية متجددة لخدماتنا الجديدة + مقتطفاً جاهزاً لكل شريك نشط (للمالك فقط، بلا إرسال آلي)."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    angles = (
        {
            "channel": "X / LinkedIn / r/mcp / Show HN (مطوّرو الوكلاء وMCP/A2A)",
            "text": (
                "Your AI agents can now verify post-quantum TLS (X25519MLKEM768) and fetch auditor-ready signed "
                "evidence programmatically via MCP or A2A:\n"
                f"• A2A Agent Card: {SITE}/.well-known/agent-card.json\n"
                f"• Remote MCP Server: {SITE}/mcp (18 tools: free unsigned scans + x402 $0.10 batch-scan & $0.25 live CBOM + Ed25519 receipts)\n"
                f"• Paid Auditor Bundle (5.00 USDC on Base via x402): fresh probe + CycloneDX 1.6 CBOM + printable PDF\n"
                f"• Free archived sample PDF (no signup): {SITE}/api/v1/attestation/sample.pdf\n"
                "• Agents & operators can also self-register for 30% recurring commission via MCP `register_agent_affiliate`.\n"
                "#MCP #A2A #PostQuantum #TLS #CBOM #x402"
            ),
        },
        {
            "channel": "LinkedIn (فرق الامتثال والتدقيق NIS2 / DORA / BSI)",
            "text": (
                "Need verifiable external TLS evidence for NIS2, DORA, or BSI TR-02102-2 reviews without installing agents?\n\n"
                "Quantum Aether produces a point-in-time Auditor-Ready TLS Attestation bundle ($5 USDC via x402 or API): "
                "a fresh port-443 handshake observation, an Ed25519 JWS signed receipt verifiable offline via JWKS, "
                "a CycloneDX 1.6 CBOM, and a printable Auditor PDF.\n\n"
                f"Inspect a free archived sample PDF first (no signup): {SITE}/api/v1/attestation/sample.pdf\n"
                f"Or test any domain for free: {SITE}/\n"
                "#NIS2 #DORA #BSI #CBOM #CycloneDX #PostQuantumTLS"
            ),
        },
        {
            "channel": "LinkedIn (DACH IT-Dienstleister & MSP Pilot — 290 €)",
            "text": (
                "Für IT-Dienstleister & MSPs im DACH-Raum: Prüfen Sie bis zu 50 Kunden-Hostnamen auf "
                "Post-Quanten-TLS-Bereitschaft (X25519MLKEM768 / BSI TR-02102-2) im kompakten Partner-Piloten.\n\n"
                "Enthalten: deutscher Ampel-PDF-Bericht (optional mit Ihrem Logo), signierte Ed25519-Prüfbelege "
                "und klare Empfehlungen pro Hostname — 290 € einmalig (3 Partner-Plätze).\n\n"
                f"Details & unverbindliche Anfrage: {SITE}/partners?lang=de#msp-pilot\n"
                f"Kostenloses Muster-PDF (Einzelhost): {SITE}/api/v1/attestation/sample.pdf\n"
                "#ITDienstleister #MSP #BSI #NIS2 #DORA #PostQuantenTLS"
            ),
        },
    )
    spotlight_post = angles[today.toordinal() % len(angles)]

    partner_snippets = []
    try:
        rows = c.execute(
            "SELECT code, name, lang FROM partners WHERE status='ACTIVE' ORDER BY id LIMIT 10"
        ).fetchall()
    except sqlite3.Error:
        rows = []
    for r in rows:
        code = (r["code"] or "").strip()
        if not code:
            continue
        name = (r["name"] or code).strip()
        lang = (r["lang"] or "en").strip().lower()
        ref_url = f"{SITE}/?ref={code}"
        if lang == "ar":
            snippet = (
                f"هل موقع مؤسستك جاهز للتشفير المقاوم للحوسبة الكمومية (X25519MLKEM768)؟ "
                f"افحص أي نطاق مجاناً خلال ثوانٍ واحصل على تقرير فوري أو عيّنة تقرير تدقيق PDF: {ref_url}"
            )
        else:
            snippet = (
                f"Check whether your public domains negotiate post-quantum TLS (X25519MLKEM768) in seconds — "
                f"free instant scan + daily monitoring (80% off first month: 5.80 €): {ref_url}"
            )
        partner_snippets.append({"code": code, "name": name, "lang": lang, "ref_url": ref_url, "snippet": snippet})

    return {"spotlight_post": spotlight_post, "partner_snippets": partner_snippets}


# ---------------------------------------------------------------- Render Daily Markdown Brief
def employee_x_viral_replies(
    data_dir: str,
    seen_tweet_ids: set[str] | None = None,
    limit: int = 3,
) -> list[dict]:
    """Read fresh, non-repeating high-reach X tweets cached by x_autopost.py into x_viral_radar.json."""
    already = seen_tweet_ids or set()
    path = Path(data_dir) / "x_viral_radar.json"
    if not path.exists():
        return []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        items = doc.get("items") or []
    except Exception:
        return []
    out: list[dict] = []
    for it in items:
        tid = str(it.get("tweet_id") or "").strip()
        if not tid or tid in already:
            continue
        out.append(it)
        if len(out) >= limit:
            break
    return out


def conversion_lines(conn, base=SITE):
    """Owner-only aggregate, with no customer contact information."""
    import conversion_queue

    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'conversion_delivery'").fetchone():
        return []
    snap = conversion_queue.snapshot(conn)
    lines = ["## مسار التحويل خلال آخر 30 يومًا"]
    try:
        cg_today = conn.execute(
            "SELECT COUNT(*) FROM scans WHERE source='chatgpt' AND substr(created_at,1,10)=strftime('%Y-%m-%d','now')"
        ).fetchone()[0]
        cg_30 = conn.execute(
            "SELECT COUNT(*) FROM scans WHERE source='chatgpt' AND created_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-30 days')"
        ).fetchone()[0]
        lines.append(f"- قمع ChatGPT · فحوصات: اليوم {cg_today} · 30 يومًا {cg_30}")
    except sqlite3.Error:
        pass
    for row in snap["rows"]:
        lines.append(f"- {row['source']} · معاينات: {row['previews']} · تجارب: {row['trials']} · دفعات مؤكدة: {row['payments']}")
    lines.append(f"- أحداث بانتظار المعالجة: {snap['pending']}")
    for row in snap["deliveries"]:
        route = "Webhook" if row["route"] == "webhook" else "متابعة التجربة"
        state = {"pending": "مجدول", "sent": "تم التسليم", "skipped": "مستبعد", "failed": "فشل"}[row["state"]]
        lines.append(f"- {route} · {state}: {row['count']}")
    lines.append(f"- لوحة الوكلاء: {base.rstrip('/')}/admin/agents-live")
    return lines


def render_brief(
    day: str,
    radar_drafts: list[dict],
    dj: dict,
    badges: list[dict],
    leads: dict,
    geo: dict,
    promo: dict | None = None,
    msp_hot: dict | None = None,
    x_viral: list[dict] | None = None,
    conversion: list[str] | None = None,
) -> str:
    L = [
        f"# Quantum Aether — حزمة موظفي التسويق اليومية ({day})",
        "",
        "> توليد آلي 100% أخلاقي (بدون إرسال خارجي ولا سبام، ومع منع تكرار الروابط والنطاقات المعروضة سابقاً).",
        "",
        "---",
        "",
    ]
    if conversion:
        L += conversion + ["", "---", ""]
    L += ["## 1️⃣ موظف صائد النقاشات الساخنة (GitHub / HN — نقاشات جديدة فقط)"]
    if radar_drafts:
        for i, d in enumerate(radar_drafts, 1):
            L += [
                f"### {i}. [{d['source']} · {d['score']}/100] {d['title']}",
                f"- الرابط: {d['url']}",
                "- **مسودة الرد المقترح:**",
                f"> {d['reply']}",
                "",
            ]
    else:
        L += ["لا توجد نقاشات جديدة غير معروضة في الرادار اليوم (تم إخفاء الروابط التي أُرسلت في أيام سابقة).", ""]

    L += ["---", "", "## 🔥 رادار X الفيروسي اليوم (أقوى 3 تغريدات جديدة للردّ من هاتفك — بدون روابط وبدون تكرار)"]
    if x_viral:
        for i, xv in enumerate(x_viral, 1):
            L += [
                f"### {i}. `@{xv.get('username', '')}` ({xv.get('impressions', 0):,} مشاهدة · {xv.get('likes', 0)} إعجاب · {xv.get('replies', 0)} رد)",
                f"- الرابط المباشر: {xv.get('url', '')}",
                f"- الملخص: {xv.get('snippet', '')}",
                "- **رد تقني جاهز للنسخ (بدون روابط لرفع الظهور):**",
                "```text",
                xv.get("reply", ""),
                "```",
                "",
            ]
    else:
        L += ["لا توجد تغريدات فيروسية جديدة غير معروضة في رادار X اليوم (تُحدّث تلقائياً قبل 07:30 يومياً بدون تكرار).", ""]

    L += ["---", "", "## 2️⃣ موظف الصحفي البياني (منشورات متجددة يومياً بأرقام الأسبوع)"]
    if dj.get("week"):
        L += [
            f"- **الأسبوع:** `{dj['week']}` | **المفحوص بنجاح:** {dj['ok']:,} | **جاهز للكم (PQ):** {dj['pq']:,} ({dj['pq_pct']}%) | **درجة C/F:** {dj['cf']:,}",
            "",
            "### LinkedIn (عربي — زاوية اليوم)",
            "```text",
            dj["drafts"]["linkedin_ar"],
            "```",
            "",
            "### LinkedIn (English — Today's Sector Spotlight)",
            "```text",
            dj["drafts"]["linkedin_en"],
            "```",
            "",
            "### LinkedIn (Deutsch — Tagesfokus DACH)",
            "```text",
            dj["drafts"]["linkedin_de"],
            "```",
            "",
            "### X / Twitter Thread",
        ]
        for tw in dj["drafts"]["x_thread"]:
            L.append(f"- {tw}")
        L.append("")
        if dj["regressions"]:
            L.append("### ⚠️ تراجعات صامتة جديدة هذا الأسبوع (لم تُعرض سابقاً)")
            for r in dj["regressions"]:
                L.append(f"- `{r['domain']}` ({r['sector'] or 'top'}): هبط من `{r['old_g']}` إلى `{r['new_g']}`")
            L.append("")
    else:
        L += ["لا توجد بيانات أسبوعية بعد.", ""]

    L += ["---", "", "## 3️⃣ موظف الشارات الفيروسية (مؤسسات جديدة بدرجة A لـ Backlinks)"]
    if badges:
        for b in badges:
            L.append(f"- **{b['domain']}** ({b['sector']}): {b['shoutout']}")
    else:
        L.append("لا توجد مؤسسات جديدة غير معروضة اليوم.")
    L.append("")

    L += ["---", "", "## 4️⃣ موظف أبحاث العملاء B2B (أهداف جديدة غير مكررة — بدون إرسال تلقائي)"]
    if msp_hot:
        L.append(
            f"### 🇩🇪 رادار MSP Pilot الساخن (آخر 14 يوماً: **{msp_hot['msp_sent_14d']}** شركة مراسَلة · "
            f"زوار أمس: `/partners`={msp_hot['partners_visitors_yesterday']} · `/pricing`={msp_hot['pricing_visitors_yesterday']}):"
        )
        if msp_hot["hot_matches"]:
            for hm in msp_hot["hot_matches"]:
                L.append(f"- 🔥 **`{hm['domain']}`** — {hm['signal']} (`{hm['at']}`)")
        else:
            L.append("- لم تُسجَّل زيارة أو إعادة فحص مباشرة من شركات MSP المراسَلة خلال آخر 7 أيام بعد.")
        for ib in msp_hot.get("recent_inbound") or []:
            L.append(f"- 📩 رد وارد من `{ib.get('sender', '')}`: {ib.get('subject', '')} (`{ib.get('received_at', '')}`)")
        L.append("")
    if leads["inbound_hot"]:
        L.append("### 🔥 زاروا موقعك أو فحصوا أمس (أولوية قصوى):")
        for h in leads["inbound_hot"]:
            L.append(f"- **[{h['grade']} · {h['sector']}] `{h['domain']}`** ({h['hits']} تفاعل) — {h['brief']}")
    else:
        L.append("- لا زيارات واردة من قطاعات مدفوعة (B/C/F) أمس.")
    L.append("")
    L.append("### 🎯 أهداف C/F جديدة غير مراسَلة ولم تُعرض سابقاً:")
    if leads["priority_cf"]:
        for p in leads["priority_cf"]:
            L.append(f"- **[{p['grade']} · {p['sector']}] `{p['domain']}`** (`{p['tls']}` / `{p['group'] or 'classical'}`) — [صفحة النتيجة]({p['site_url']}) · [الملخص التنفيذي]({p['brief_url']})")
    else:
        L.append("- تم عرض جميع أهداف C/F الحالية خلال آخر 30 يوماً.")
    L.append("")

    L += ["---", "", "## 5️⃣ موظف الظهور في البحث والذكاء الاصطناعي (GEO / الأخبار الجديدة)"]
    news = geo["news"]
    if news["updated"]:
        L.append(f"- ✅ **تغذية أخبار PQC:** حُدّثت بنجاح ({news['items']} خبرًا من NIST/IBM/Google/Cloudflare/arXiv).")
    elif news["error"]:
        L.append(f"- ⚠️ **تغذية أخبار PQC:** تعذّر التحديث ({news['error']}).")
    else:
        L.append("- ℹ️ **تغذية أخبار PQC:** تخطّي التحديث في وضع الاختبار.")
    fresh_news = news.get("fresh_items") or []
    if fresh_news:
        L.append("- **أخبار PQC جديدة لم تُعرض سابقاً:**")
        for it in fresh_news:
            L.append(f"  - [{it.get('source', 'PQC')}] {it.get('title', '')} — {it.get('url', '')}")
    fams = geo["crawlers"].get("families") or []
    if fams:
        summary_str = " · ".join(f"{f['family']}={f['hits']}" for f in fams[:6])
        L.append(f"- **زواحف البحث/AI الموثّقة (آخر 7 أيام):** {summary_str}")
    else:
        L.append("- **زواحف البحث/AI الموثّقة:** لا بيانات مسجّلة بعد.")
    L.append("")
    if promo:
        sp = promo.get("spotlight_post") or {}
        L += ["---", "", "## 6️⃣ موظف ترويج الخدمات والشركاء (مسودات جاهزة للنسخ — بدون إرسال تلقائي)"]
        if sp.get("text"):
            L += [
                f"### 🚀 منشور ترويجي مقترح اليوم — {sp.get('channel', '')}",
                "```text",
                sp["text"],
                "```",
                "",
            ]
        snippets = promo.get("partner_snippets") or []
        if snippets:
            L.append("### 🤝 مقتطفات جاهزة لتمريرها يدوياً لشركائنا النشطين:")
            for ps in snippets:
                L.append(f"- **{ps['name']} (`{ps['code']}`)** — {ps['ref_url']}")
                L.append(f"  > {ps['snippet']}")
            L.append("")
    L += ["—", "Quantum Aether Team", ""]
    return "\n".join(L)


def run(
    data_dir: str | None = None,
    refresh_news: bool = True,
    send_email: bool = True,
    today: dt.date | None = None,
    record_history: bool = True,
) -> dict:
    data_dir = data_dir or os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
    today = today or dt.datetime.now(dt.timezone.utc).date()
    today_iso = today.isoformat()
    yesterday = (today - dt.timedelta(days=1)).isoformat()
    db_path = os.path.join(data_dir, "quantum_saas.db")

    history = load_history(data_dir, today)

    c = conn_ro(db_path)
    try:
        radar_drafts = employee_radar_replies(c, seen_urls=set(history["radar_urls"]))
        dj = employee_data_journalist(c, today=today, shown_regressions=set(history["regression_keys"]))
        badges = employee_badge_shoutouts(
            c, dj.get("week") or "", dj.get("upgrades") or [],
            shown_domains=set(history["shoutout_domains"]),
        )
        leads = employee_b2b_leads(
            c, dj.get("week") or "", yesterday,
            shown_domains=set(history["priority_cf_domains"]),
            today=today,
        )
        msp_hot = employee_msp_hot_leads(c, today=today)
        promo = employee_promo_studio(c, today=today)
        conversion = conversion_lines(c, os.environ.get("QS_PUBLIC_URL") or SITE)
    finally:
        c.close()

    geo = employee_geo_freshness(
        data_dir, refresh_news=refresh_news, seen_news_urls=set(history["news_urls"])
    )
    x_viral = employee_x_viral_replies(data_dir, seen_tweet_ids=set(history["x_viral_tweet_ids"]))
    brief = render_brief(
        today_iso, radar_drafts, dj, badges, leads, geo,
        promo=promo, msp_hot=msp_hot, x_viral=x_viral, conversion=conversion,
    )

    out_dir = Path(data_dir) / "marketing_briefs"
    out_dir.mkdir(parents=True, exist_ok=True)
    dated_path = out_dir / f"{today_iso}.md"
    latest_path = out_dir / "latest.md"
    dated_path.write_text(brief, encoding="utf-8")
    latest_path.write_text(brief, encoding="utf-8")

    if record_history:
        for d in radar_drafts:
            history["radar_urls"][d["url"]] = today_iso
        for it in geo["news"].get("fresh_items") or []:
            if it.get("url"):
                history["news_urls"][it["url"]] = today_iso
        wk = dj.get("week") or ""
        for r in dj.get("regressions") or []:
            history["regression_keys"][f"{wk}:{r['domain']}"] = today_iso
        for b in badges:
            history["shoutout_domains"][b["domain"].lower()] = today_iso
        for p in leads.get("priority_cf") or []:
            history["priority_cf_domains"][p["domain"].lower()] = today_iso
        for xv in x_viral:
            if xv.get("tweet_id"):
                history["x_viral_tweet_ids"][str(xv["tweet_id"])] = today_iso
        save_history(data_dir, history)

    emailed = False
    if send_email:
        owner = os.environ.get("QS_OWNER_EMAIL", "")
        mailer = Mailer(
            os.environ.get("RESEND_API_KEY", ""),
            mail_from_with_team_name(os.environ.get("QS_MAIL_FROM", "")),
            fallback_sender=mail_from_with_team_name(os.environ.get("QS_MAIL_FROM_FALLBACK", "")),
            site_url=os.environ.get("QS_PUBLIC_URL", SITE),
        )
        if owner and mailer.enabled:
            emailed = bool(mailer.send(owner, f"[Quantum Aether] حزمة التسويق اليومية {today_iso}", brief))

    return {
        "day": today_iso,
        "path": str(dated_path),
        "latest": str(latest_path),
        "emailed": emailed,
        "news_items": geo["news"].get("items", 0),
        "radar_count": len(radar_drafts),
        "priority_leads": len(leads["priority_cf"]),
        "brief": brief,
    }


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    no_email = "--no-email" in argv or "--dry-run" in argv
    no_news = "--no-news" in argv
    dry_run = "--dry-run" in argv
    res = run(refresh_news=not no_news, send_email=not no_email, record_history=not dry_run)
    log.info("marketing_desk done: path=%s emailed=%s news=%d radar=%d leads=%d",
             res["path"], res["emailed"], res["news_items"], res["radar_count"], res["priority_leads"])
    if "--print" in argv:
        print(res["brief"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
