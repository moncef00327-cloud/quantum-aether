"""Live Chrome March 15, 2027 P-256 CA Readiness Tracker, Registry & SVG Badge.

Tracks real-time port-443 TLS certificate chains for Google Chrome's March 15, 2027
distrust of ECDSA P-256 (secp256r1) Certificate Authority (CA) keys.
Updated automatically on every live scan and via periodic benchmark refreshes.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
from collections import Counter
from html import escape

UPDATED = "2026-12-04"
PATH = "/adoption/chrome-2027"
DEADLINE = dt.date(2027, 3, 15)

_DOMAIN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")

SECTOR_LABELS = {
    "global": {"en": "Global Tech & Web", "ar": "التقنية والويب العالمي", "de": "Globale Tech & Web"},
    "cloud": {"en": "Cloud, CDN & DevOps", "ar": "السحابة والـ CDN والمطوّرون", "de": "Cloud, CDN & DevOps"},
    "security": {"en": "Security & CAs", "ar": "الأمن السيبراني وسلطات الإصدار", "de": "Sicherheit & CAs"},
    "arab_banks": {"en": "Arab Banks & Finance", "ar": "البنوك العربية والمالية", "de": "Arabische Banken & Finanzen"},
    "dach": {"en": "DACH & European", "ar": "أوروبا وقطاع DACH", "de": "DACH & Europa"},
    "community": {"en": "Community Verified", "ar": "نطاقات المجتمع المفحوصة", "de": "Community-geprüft"},
}


def days_until_deadline(today: dt.date | None = None) -> int:
    ref = today or dt.datetime.now(dt.timezone.utc).date()
    return max(0, (DEADLINE - ref).days)


def normalize_domain(raw: str | None) -> str:
    d = (raw or "").strip().lower().rstrip(".")
    if d.startswith("https://"):
        d = d[8:]
    elif d.startswith("http://"):
        d = d[7:]
    d = d.split("/", 1)[0].split(":", 1)[0].strip()
    if not d or len(d) > 253 or not _DOMAIN_RE.match(d):
        return ""
    return d


def ensure_schema(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chrome_p256_tracker (
            domain TEXT PRIMARY KEY,
            sector TEXT NOT NULL DEFAULT 'community',
            p256_ca_in_chain INTEGER NOT NULL,
            p256_ca_subjects TEXT NOT NULL DEFAULT '[]',
            leaf_key_type TEXT,
            issuer TEXT,
            pq_ready INTEGER NOT NULL DEFAULT 0,
            grade TEXT,
            tls_version TEXT,
            kex_group TEXT,
            source TEXT NOT NULL DEFAULT 'scan',
            first_seen_at TEXT NOT NULL,
            checked_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chrome_p256_checked ON chrome_p256_tracker(checked_at DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chrome_p256_status ON chrome_p256_tracker(p256_ca_in_chain, sector)"
    )


def _is_opted_out(conn, domain: str) -> bool:
    try:
        row = conn.execute(
            "SELECT 1 FROM adoption_optout WHERE domain = ? LIMIT 1", (domain,)
        ).fetchone()
        return row is not None
    except Exception:
        return False


def record_scan_result(
    conn,
    result: dict,
    *,
    sector: str | None = None,
    source: str = "community",
) -> bool:
    """Upsert a live scan result into chrome_p256_tracker.

    Only records reachable HTTPS scans that explicitly evaluated p256_ca_in_chain.
    Preserves an existing curated benchmark sector unless explicitly overridden.
    """
    if not isinstance(result, dict):
        return False
    domain = normalize_domain(result.get("domain") or result.get("host"))
    if not domain:
        return False
    cert = result.get("certificate") or {}
    if not isinstance(cert, dict):
        cert = {}
    p256_flag = cert.get("p256_ca_in_chain")
    if p256_flag is None:
        p256_flag = result.get("p256_ca_in_chain")
    if p256_flag is None:
        return False
    # Ignore unreachable scans where no certificate was observed
    if result.get("error") and not cert:
        return False
    if _is_opted_out(conn, domain):
        return False

    ensure_schema(conn)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    subjects = cert.get("p256_ca_subjects")
    if subjects is None:
        subjects = result.get("p256_ca_subjects") or []
    if not isinstance(subjects, list):
        subjects = [str(subjects)]
    subjects_clean = [str(s).strip() for s in subjects if str(s).strip()][:12]

    leaf_key = ""
    kt = cert.get("key_algorithm") or cert.get("key_type") or cert.get("public_key_type") or ""
    ks = cert.get("key_bits") or cert.get("key_size") or cert.get("public_key_bits") or ""
    if kt and ks:
        leaf_key = f"{kt}-{ks}"
    elif kt:
        leaf_key = str(kt)

    issuer = ""
    iss = cert.get("issuer")
    if isinstance(iss, dict):
        issuer = str(iss.get("CN") or iss.get("commonName") or iss.get("O") or "").strip()
    elif isinstance(iss, str):
        issuer = iss.strip()
    if not issuer and cert.get("issuer_cn"):
        issuer = str(cert.get("issuer_cn")).strip()
    ca_keys = cert.get("ca_keys") or []
    if isinstance(ca_keys, list) and ca_keys and isinstance(ca_keys[0], dict):
        first_ca = str(ca_keys[0].get("subject") or "").strip()
        if first_ca and (not issuer or first_ca.lower() not in issuer.lower()):
            issuer = f"{issuer} ({first_ca})" if issuer else first_ca
    if not issuer and subjects_clean:
        issuer = subjects_clean[0]

    kx = result.get("key_exchange") or {}
    if not isinstance(kx, dict):
        kx = {}
    kex = str(kx.get("group") or result.get("key_exchange_group") or result.get("negotiated_group") or "").strip()
    tls_ver = str(kx.get("version") or cert.get("negotiated_version") or result.get("tls_version") or "").strip()
    grade = str(result.get("grade") or "").strip().upper()[:4]
    pq_ready = 1 if (kx.get("pq") or result.get("pq_ready") or result.get("pqc_supported") or "MLKEM" in kex.upper() or "KYBER" in kex.upper()) else 0

    existing = conn.execute(
        "SELECT sector, first_seen_at FROM chrome_p256_tracker WHERE domain = ?", (domain,)
    ).fetchone()
    if existing:
        chosen_sector = sector if sector else existing["sector"]
        first_seen = existing["first_seen_at"]
    else:
        chosen_sector = sector or "community"
        first_seen = now

    conn.execute(
        """
        INSERT INTO chrome_p256_tracker (
            domain, sector, p256_ca_in_chain, p256_ca_subjects, leaf_key_type,
            issuer, pq_ready, grade, tls_version, kex_group, source, first_seen_at, checked_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(domain) DO UPDATE SET
            sector = excluded.sector,
            p256_ca_in_chain = excluded.p256_ca_in_chain,
            p256_ca_subjects = excluded.p256_ca_subjects,
            leaf_key_type = excluded.leaf_key_type,
            issuer = excluded.issuer,
            pq_ready = excluded.pq_ready,
            grade = excluded.grade,
            tls_version = excluded.tls_version,
            kex_group = excluded.kex_group,
            source = excluded.source,
            checked_at = excluded.checked_at
        """,
        (
            domain,
            chosen_sector,
            1 if p256_flag else 0,
            json.dumps(subjects_clean, ensure_ascii=False),
            leaf_key[:40],
            issuer[:120],
            pq_ready,
            grade,
            tls_ver[:24],
            kex[:48],
            (source or "community")[:32],
            first_seen,
            now,
        ),
    )
    return True


def _decode_row(row) -> dict:
    try:
        subjects = json.loads(row["p256_ca_subjects"] or "[]")
        if not isinstance(subjects, list):
            subjects = []
    except Exception:
        subjects = []
    return {
        "domain": row["domain"],
        "sector": row["sector"] or "community",
        "p256_ca_in_chain": bool(row["p256_ca_in_chain"]),
        "chrome_2027_ready": not bool(row["p256_ca_in_chain"]),
        "p256_ca_subjects": subjects,
        "leaf_key_type": row["leaf_key_type"] or "",
        "issuer": row["issuer"] or "",
        "pq_ready": bool(row["pq_ready"]),
        "grade": row["grade"] or "",
        "tls_version": row["tls_version"] or "",
        "kex_group": row["kex_group"] or "",
        "source": row["source"] or "community",
        "first_seen_at": row["first_seen_at"],
        "checked_at": row["checked_at"],
    }


def get_domain_status(conn, domain: str) -> dict | None:
    clean = normalize_domain(domain)
    if not clean:
        return None
    ensure_schema(conn)
    row = conn.execute(
        "SELECT * FROM chrome_p256_tracker WHERE domain = ?", (clean,)
    ).fetchone()
    if row:
        return _decode_row(row)
    # Fallback: inspect latest scan in scans table if present
    scan_row = conn.execute(
        "SELECT result_json, created_at FROM scans WHERE domain = ? AND is_test = 0 ORDER BY created_at DESC LIMIT 1",
        (clean,),
    ).fetchone()
    if not scan_row:
        return None
    try:
        res = json.loads(scan_row["result_json"])
    except Exception:
        return None
    cert = res.get("certificate") or {}
    if not isinstance(cert, dict):
        cert = {}
    p256_flag = cert.get("p256_ca_in_chain")
    if p256_flag is None:
        p256_flag = res.get("p256_ca_in_chain")
    if p256_flag is None:
        return None
    kx = res.get("key_exchange") or {}
    if not isinstance(kx, dict):
        kx = {}
    return {
        "domain": clean,
        "sector": "community",
        "p256_ca_in_chain": bool(p256_flag),
        "chrome_2027_ready": not bool(p256_flag),
        "p256_ca_subjects": cert.get("p256_ca_subjects") or res.get("p256_ca_subjects") or [],
        "leaf_key_type": "",
        "issuer": str(cert.get("issuer") or ""),
        "pq_ready": bool(kx.get("pq") or res.get("pq_ready") or res.get("pqc_supported")),
        "grade": str(res.get("grade") or ""),
        "tls_version": str(kx.get("version") or cert.get("negotiated_version") or res.get("tls_version") or ""),
        "kex_group": str(kx.get("group") or res.get("key_exchange_group") or ""),
        "source": "scan",
        "first_seen_at": scan_row["created_at"],
        "checked_at": scan_row["created_at"],
    }


def summary(conn, lang: str = "en", sector_filter: str | None = None) -> dict:
    ensure_schema(conn)
    optouts: set[str] = set()
    try:
        optouts = {r[0] for r in conn.execute("SELECT domain FROM adoption_optout").fetchall()}
    except Exception:
        pass

    rows = [
        _decode_row(r)
        for r in conn.execute(
            "SELECT * FROM chrome_p256_tracker ORDER BY checked_at DESC, domain ASC"
        ).fetchall()
        if r["domain"] not in optouts
    ]

    total = len(rows)
    at_risk = sum(1 for r in rows if r["p256_ca_in_chain"])
    ready = total - at_risk
    dual_ready = sum(1 for r in rows if (not r["p256_ca_in_chain"]) and r["pq_ready"])
    ready_pct = round((ready / total) * 100.0, 1) if total else 0.0
    risk_pct = round((at_risk / total) * 100.0, 1) if total else 0.0
    dual_pct = round((dual_ready / total) * 100.0, 1) if total else 0.0

    ca_counts = Counter()
    for r in rows:
        if r["p256_ca_in_chain"]:
            seen = set()
            for subj in r["p256_ca_subjects"] or ["Unknown P-256 CA"]:
                name = str(subj).strip() or "Unknown P-256 CA"
                if name not in seen:
                    ca_counts[name] += 1
                    seen.add(name)
    affected_cas = [
        {
            "ca": name,
            "count": cnt,
            "pct_of_risk": round((cnt / at_risk) * 100.0, 1) if at_risk else 0.0,
        }
        for name, cnt in ca_counts.most_common(12)
    ]

    sector_buckets: dict[str, dict] = {}
    for r in rows:
        sec = r["sector"] if r["sector"] in SECTOR_LABELS else "community"
        b = sector_buckets.setdefault(sec, {"key": sec, "total": 0, "ready": 0, "at_risk": 0, "dual": 0})
        b["total"] += 1
        if r["p256_ca_in_chain"]:
            b["at_risk"] += 1
        else:
            b["ready"] += 1
            if r["pq_ready"]:
                b["dual"] += 1
    sectors = []
    for key in ("global", "cloud", "security", "arab_banks", "dach", "community"):
        if key in sector_buckets:
            b = sector_buckets[key]
            b["label"] = SECTOR_LABELS[key].get(lang) or SECTOR_LABELS[key]["en"]
            b["ready_pct"] = round((b["ready"] / b["total"]) * 100.0, 1) if b["total"] else 0.0
            b["risk_pct"] = round((b["at_risk"] / b["total"]) * 100.0, 1) if b["total"] else 0.0
            sectors.append(b)

    filtered = [r for r in rows if not sector_filter or r["sector"] == sector_filter]
    ready_domains = sorted(
        [r for r in filtered if not r["p256_ca_in_chain"]],
        key=lambda x: (0 if x["domain"] == "ather-quantum.com" else 1, 0 if x["pq_ready"] else 1, x["domain"]),
    )
    risk_domains = sorted(
        [r for r in filtered if r["p256_ca_in_chain"]],
        key=lambda x: (x["sector"], x["domain"]),
    )
    last_checked = rows[0]["checked_at"] if rows else f"{UPDATED}T00:00:00Z"

    return {
        "deadline": DEADLINE.isoformat(),
        "days_left": days_until_deadline(),
        "total": total,
        "ready": ready,
        "at_risk": at_risk,
        "dual_ready": dual_ready,
        "ready_pct": ready_pct,
        "risk_pct": risk_pct,
        "dual_pct": dual_pct,
        "affected_cas": affected_cas,
        "sectors": sectors,
        "ready_domains": ready_domains,
        "risk_domains": risk_domains,
        "all_domains": rows,
        "last_checked": last_checked,
        "sector_filter": sector_filter or "",
    }


def to_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "domain",
            "sector",
            "chrome_2027_ready",
            "p256_ca_in_chain",
            "p256_ca_subjects",
            "issuer",
            "leaf_key_type",
            "pq_ready",
            "grade",
            "tls_version",
            "kex_group",
            "checked_at",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["domain"],
                r["sector"],
                "true" if r["chrome_2027_ready"] else "false",
                "true" if r["p256_ca_in_chain"] else "false",
                "; ".join(r.get("p256_ca_subjects") or []),
                r.get("issuer") or "",
                r.get("leaf_key_type") or "",
                "true" if r["pq_ready"] else "false",
                r.get("grade") or "",
                r.get("tls_version") or "",
                r.get("kex_group") or "",
                r.get("checked_at") or "",
            ]
        )
    return buf.getvalue()


def badge_svg(status: dict | None) -> str:
    """Render a crisp shields-style live SVG badge for Chrome 2027 CA readiness."""
    label = "Chrome 2027 CA"
    if status is None:
        value = "CHECK NOW"
        color = "#64748b"
    elif status["p256_ca_in_chain"]:
        value = "P-256 CA RISK"
        color = "#dc2626"
    elif status["pq_ready"]:
        value = "READY · PQ ✓"
        color = "#059669"
    else:
        value = "READY ✓"
        color = "#16a34a"

    lw = 104
    rw = max(86, len(value) * 7 + 18)
    tw = lw + rw
    lx = lw / 2
    rx = lw + rw / 2
    lbl_esc = escape(label)
    val_esc = escape(value)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="22" role="img" '
        f'aria-label="{lbl_esc}: {val_esc}">'
        f'<title>{lbl_esc}: {val_esc}</title>'
        f'<linearGradient id="g" x2="0" y2="100%">'
        f'<stop offset="0" stop-color="#fff" stop-opacity=".14"/>'
        f'<stop offset="1" stop-opacity=".14"/>'
        f'</linearGradient>'
        f'<clipPath id="r"><rect width="{tw}" height="22" rx="4" fill="#fff"/></clipPath>'
        f'<g clip-path="url(#r)">'
        f'<rect width="{lw}" height="22" fill="#0f172a"/>'
        f'<rect x="{lw}" width="{rw}" height="22" fill="{color}"/>'
        f'<rect width="{tw}" height="22" fill="url(#g)"/>'
        f'</g>'
        f'<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        f'text-rendering="geometricPrecision" font-size="11" font-weight="700">'
        f'<text x="{lx:.1f}" y="15" fill="#e2e8f0" font-weight="600">{lbl_esc}</text>'
        f'<text x="{rx:.1f}" y="15">{val_esc}</text>'
        f'</g></svg>'
    )


COPY = {
    "en": {
        "eyebrow": "LIVE CHROME MARCH 15, 2027 READINESS COMMUNITY",
        "title": "Chrome 2027 P-256 CA Readiness Tracker & Live Registry",
        "description": "Live adoption tracker monitoring websites, banks, and cloud providers ahead of Google Chrome's March 15, 2027 distrust of P-256 CA keys. Scan your domain to join the public registry and get an embeddable Chrome 2027 Ready SVG badge.",
        "h1": "Chrome 2027 P-256 CA Readiness Tracker",
        "lead": "Live port-443 certificate-chain index tracking readiness for Google Chrome's March 15, 2027 distrust of ECDSA P-256 (secp256r1) Certificate Authority keys. Every scan updates this live community registry automatically.",
        "days_label": "Days until Chrome 164 cutoff",
        "measured_label": "Domains measured live",
        "ready_label": "Chrome 2027 Ready",
        "risk_label": "At Risk (P-256 CA)",
        "dual_label": "Chrome 2027 + PQ Ready",
        "scan_h": "Verify your domain & join the live registry",
        "scan_sub": "Scanning any public domain checks its full Intermediate + Root CA chain right now and automatically updates its live status below.",
        "cas_h": "Top P-256 Certificate Authorities triggering Chrome 2027 warnings",
        "sectors_h": "Readiness by sector",
        "all_sectors": "All sectors",
        "ready_h": "Verified Chrome 2027 Ready domains",
        "risk_h": "Domains currently serving a P-256 CA in chain",
        "badge_h": "Embed your live Chrome 2027 Ready badge",
        "badge_sub": "Show customers, auditors, and GitHub visitors that your TLS chain is verified clear of P-256 CA keys. The badge refreshes automatically from live scans.",
        "open_data_h": "Open dataset for journalists, researchers & AI agents (CC BY 4.0)",
        "cta_h": "Affected by a P-256 CA? Prevent a March 15, 2027 outage",
        "cta_mon": "<strong>Daily Monitoring (from 29 €/month):</strong> tracks up to 10–100 domains daily and alerts you if an ACME renewal or CDN shift reverts your chain to a P-256 CA.",
        "cta_mon_btn": "Start daily monitoring →",
        "cta_audit": "<strong>Full Organization Audit (490 €) / 50-Host MSP Pilot (290 €):</strong> subdomain sweep, signed Ed25519 receipts, CycloneDX 1.6 CBOM, and auditor-ready PDF.",
        "cta_audit_btn": "Order full audit →",
        "col_domain": "Domain",
        "col_sector": "Sector",
        "col_issuer": "Issuer / Affected CA",
        "col_kex": "PQ TLS",
        "col_grade": "Grade",
        "col_action": "Verify",
    },
    "ar": {
        "eyebrow": "مجتمع ومتتبّع جاهزية CHROME — 15 مارس 2027",
        "title": "متتبّع ومجتمع جاهزية Chrome 2027 لحظر شهادات P-256 CA",
        "description": "مؤشر حيّ يتابع جاهزية المواقع العالمية والبنوك العربية وشركات السحابة قبل حظر Google Chrome لمفاتيح P-256 CA في 15 مارس 2027. افحص نطاقك للانضمام للسجل العام واحصل على شارة SVG حية.",
        "h1": "متتبّع ومجتمع جاهزية Chrome 2027 (P-256 CA)",
        "lead": "مؤشر حيّ يفحص سلاسل الشهادات على المنفذ 443 لقياس جاهزية المواقع والبنوك والشركات قبل إيقاف Google Chrome الوثوق بمفاتيح سلطات الإصدار ECDSA P-256 في 15 مارس 2027. كل فحص جديد يحدّث هذا السجل العام تلقائياً.",
        "days_label": "يوماً متبقياً حتى حظر Chrome 164",
        "measured_label": "نطاقاً مفحوصاً حيّاً",
        "ready_label": "جاهز لـ Chrome 2027",
        "risk_label": "معرّض للحظر (P-256 CA)",
        "dual_label": "جاهز لـ Chrome 2027 + كمّي",
        "scan_h": "افحص نطاقك وانضم إلى سجل الجاهزية الحيّ",
        "scan_sub": "فحص أي نطاق عام يتحقق فوراً من كل شهادة وسيطة وجذر في السلسلة ويحدّث حالته تلقائياً في القائمة أدناه.",
        "cas_h": "أكثر سلطات الإصدار (P-256 CA) تسبباً في تحذيرات Chrome 2027",
        "sectors_h": "نسبة الجاهزية حسب القطاع",
        "all_sectors": "كل القطاعات",
        "ready_h": "سجل النطاقات الجاهزة والموثّقة لـ Chrome 2027",
        "risk_h": "نطاقات ما زالت تعتمد سلطة إصدار P-256 في سلسلتها",
        "badge_h": "ضمّن شارة «جاهز لـ Chrome 2027» الحية في موقعك أو GitHub",
        "badge_sub": "أثبت لعملائك والمدققين أن سلسلة شهاداتك خالية تماماً من مفاتيح P-256 CA. الشارة تتحدث تلقائياً من الفحوصات الحية وترتبط بصفحة التحقق الخاصة بنطاقك.",
        "open_data_h": "بيانات مفتوحة للصحفيين والباحثين ووكلاء الذكاء الاصطناعي (CC BY 4.0)",
        "cta_h": "هل ظهر نطاقك ضمن المعرّضين لحظر P-256؟ امنع التوقف قبل 15 مارس 2027",
        "cta_mon": "<strong>المراقبة اليومية (من 29 €/شهراً):</strong> تفحص من 10 إلى 100 نطاق يومياً وتنبهك فوراً إذا أعاد تجديد ACME أو تغيير CDN موقعك إلى سلسلة P-256 CA.",
        "cta_mon_btn": "ابدأ المراقبة اليومية ←",
        "cta_audit": "<strong>تدقيق المؤسسة الكامل (490 €) أو باقة الشركاء MSP لـ 50 نطاقاً (290 €):</strong> جرد جميع النطاقات الفرعية مع إيصالات Ed25519 موقّعة وملف CBOM وتقرير PDF.",
        "cta_audit_btn": "اطلب التدقيق الكامل ←",
        "col_domain": "النطاق",
        "col_sector": "القطاع",
        "col_issuer": "جهة الإصدار / CA المتأثر",
        "col_kex": "TLS كمّي",
        "col_grade": "الدرجة",
        "col_action": "التحقق",
    },
    "de": {
        "eyebrow": "LIVE CHROME 15. MÄRZ 2027 READINESS-COMMUNITY",
        "title": "Chrome 2027 P-256 CA Readiness-Tracker & Live-Register",
        "description": "Live-Tracker für Websites, Banken und Cloud-Anbieter vor Googles Chrome-Vertrauensentzug für P-256-CA-Schlüssel am 15. März 2027. Domain prüfen, ins Live-Register eintragen & Chrome-2027-Badge einbetten.",
        "h1": "Chrome 2027 P-256 CA Readiness-Tracker",
        "lead": "Live-Index auf Port 443 für die Vorbereitung auf Googles Chrome-Vertrauensentzug für ECDSA-P-256-CA-Schlüssel am 15. März 2027. Jeder Live-Scan aktualisiert dieses öffentliche Register automatisch.",
        "days_label": "Tage bis Chrome-164-Stichtag",
        "measured_label": "Live geprüfte Domains",
        "ready_label": "Chrome 2027 Bereit",
        "risk_label": "Gefährdet (P-256 CA)",
        "dual_label": "Chrome 2027 + PQ Bereit",
        "scan_h": "Domain prüfen & ins Live-Register eintragen",
        "scan_sub": "Jeder Live-Scan prüft sofort Intermediate- und Root-CA-Schlüssel und aktualisiert den Status im Register.",
        "cas_h": "Häufigste P-256-Zertifizierungsstellen mit Chrome-2027-Warnung",
        "sectors_h": "Bereitschaft nach Sektor",
        "all_sectors": "Alle Sektoren",
        "ready_h": "Verifizierte Chrome-2027-bereite Domains",
        "risk_h": "Domains mit aktiver P-256-CA in der Zertifikatskette",
        "badge_h": "Live-Badge „Chrome 2027 Ready“ einbetten",
        "badge_sub": "Zeigen Sie Kunden, Prüfern und GitHub-Besuchern, dass Ihre TLS-Kette frei von P-256-CA-Schlüsseln ist.",
        "open_data_h": "Offener Datensatz für Presse, Forschung & KI-Agenten (CC BY 4.0)",
        "cta_h": "Von einer P-256-CA betroffen? Ausfall vor dem 15. März 2027 verhindern",
        "cta_mon": "<strong>Tägliches Monitoring (ab 29 €/Monat):</strong> prüft 10–100 Domains täglich und warnt bei Rückfällen nach ACME-Verlängerungen.",
        "cta_mon_btn": "Tägliches Monitoring starten →",
        "cta_audit": "<strong>Organisations-Audit (490 €) / 50-Host MSP-Pilot (290 €):</strong> Subdomain-Sweep, signierte Ed25519-Quittungen, CycloneDX 1.6 CBOM & Ampel-PDF.",
        "cta_audit_btn": "Audit anfordern →",
        "col_domain": "Domain",
        "col_sector": "Sektor",
        "col_issuer": "Aussteller / Betroffene CA",
        "col_kex": "PQ-TLS",
        "col_grade": "Note",
        "col_action": "Prüfen",
    },
}


def copy_for(lang: str) -> dict:
    return COPY.get(lang) or COPY["en"]


def jsonld(lang: str, base: str, stats: dict, org: dict) -> list[dict]:
    c = copy_for(lang)
    url = f"{base}{PATH}" + ("" if lang == "en" else f"?lang={lang}")
    return [
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": c["title"],
            "description": c["description"],
            "url": url,
            "dateModified": stats["last_checked"],
            "license": "https://creativecommons.org/licenses/by/4.0/",
            "isAccessibleForFree": True,
            "keywords": [
                "Chrome March 15 2027",
                "P-256 CA distrust",
                "secp256r1",
                "ECDSA P-384",
                "TLS certificate chain tracker",
                "X25519MLKEM768",
                "Post-Quantum TLS",
            ],
            "variableMeasured": [
                "ECDSA P-256 CA presence in TLS chain",
                "Affected Intermediate and Root CA subjects",
                "X25519MLKEM768 hybrid PQ key exchange",
            ],
            "creator": org,
            "distribution": [
                {
                    "@type": "DataDownload",
                    "encodingFormat": "application/json",
                    "contentUrl": f"{base}/adoption/chrome-2027.json",
                },
                {
                    "@type": "DataDownload",
                    "encodingFormat": "text/csv",
                    "contentUrl": f"{base}/adoption/chrome-2027.csv",
                },
            ],
        }
    ]
