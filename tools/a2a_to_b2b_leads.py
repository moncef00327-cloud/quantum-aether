#!/usr/bin/env python3
"""Extract compliant human B2B leads from classical-TLS A2A discoveries, generate 1-page PDFs, and send via Resend.

Modes:
  python3 tools/a2a_to_b2b_leads.py --limit 30                         # export CSV only (read-only)
  python3 tools/a2a_to_b2b_leads.py --send-reports --limit 5 --daily-cap 5 --pause 30

Guardrails:
  * Never touches security.txt (Banco de Espana CSIRT rule).
  * Strictly rejects security/abuse/csirt/datenschutz/noreply/HR/personal-free emails.
  * Excludes Grade A / hybrid-PQ domains (live scan verification before every PDF/send).
  * Respects outreach_suppress, a2a_outreach_suppress, adoption_optout, and outreach_sent dedup.
  * Instant kill-switch: touch /var/lib/quantum_saas/a2a_b2b_reports.paused (or msp_outreach.paused).
  * Preserves quantum:quantum ownership on quantum_saas.db (-wal/-shm).
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import html
import json
import os
from pathlib import Path
import pwd
import re
import sqlite3
import ssl
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import a2a_outreach  # noqa: E402
from tools import outreach_send  # noqa: E402
import outreach_suppress as osup  # noqa: E402

ENV_FILE = "/etc/quantum_saas.env"
DATA_DIR = os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
DB_PATH = os.path.join(DATA_DIR, "quantum_saas.db")
PAUSE_FILES = [
    os.path.join(DATA_DIR, "a2a_b2b_reports.paused"),
    os.path.join(DATA_DIR, "msp_outreach.paused"),
]
SITE = "https://ather-quantum.com"
FROM = "Quantum Aether Team <sales@ather-quantum.com>"
REPLY_TO = "reply@mail.ather-quantum.com"
PDF_DIR = Path("/root/audits/a2a-leads-auto")
WEASY_PYTHON = "/usr/bin/python3"

EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]{2,64}@[A-Za-z0-9.-]{2,120}\.[A-Za-z]{2,16})\b")
BAD_LOCAL_RE = re.compile(
    r"^(security|infosec|secops|csirt|cert|psirt|vuln\w*|abuse|dmca|legal|gdpr|dpo|datenschutz|privacy|"
    r"noreply|no[-_.]?reply|donotreply|mailer[-_]?daemon|postmaster|hostmaster|webmaster|root|admin|"
    r"jobs|careers|hr|recruiting|press|media|unsubscribe|bounce|billing|invoices|example|test|user|name)$",
    re.I,
)
BAD_EMAIL_DOMAINS = frozenset({
    "example.com", "example.org", "example.net", "sentry.io", "wixpress.com", "schema.org",
    "w3.org", "googleapis.com", "cloudflare.com", "github.com", "gravatar.com",
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "protonmail.com", "icloud.com",
})
EXTRA_SKIP_SUFFIXES = (
    ".amazonaws.com", ".cloudfront.net", ".azurewebsites.net", ".appspot.com",
    ".firebaseapp.com", ".web.app", ".github.io", ".gitlab.io", ".blogspot.com",
    ".wordpress.com", ".wixsite.com", ".squarespace.com", ".myshopify.com",
)
CONTACT_PATHS = ("/", "/contact", "/contact-us", "/about", "/about-us", "/impressum", "/imprint", "/company")
PREFERRED_LOCALS = ("sales", "hello", "contact", "info", "hi", "team", "partners", "enterprise", "business", "support", "office", "kontakt")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_paused() -> str | None:
    for p in PAUSE_FILES:
        if os.path.exists(p):
            return p
    return None


def keep_db_owner(db_path: str) -> None:
    try:
        pw = pwd.getpwnam("quantum")
    except KeyError:
        return
    for sfx in ("", "-wal", "-shm"):
        p = db_path + sfx
        if os.path.exists(p):
            try:
                os.chown(p, pw.pw_uid, pw.pw_gid)
            except OSError:
                pass


def _is_valid_b2b_domain(host: str) -> bool:
    h = (host or "").strip().lower().rstrip(".")
    if not h or "." not in h:
        return False
    if any(h.endswith(sfx) for sfx in a2a_outreach.SKIP_HOST_SUFFIXES) or any(h.endswith(sfx) for sfx in EXTRA_SKIP_SUFFIXES):
        return False
    return True


def _pick_best_email(candidates: list[tuple[str, str]], apex: str) -> tuple[str, str] | None:
    scored = []
    seen = set()
    for email, src_url in candidates:
        em = email.strip().lower().rstrip(".,;:")
        if em in seen or "@" not in em:
            continue
        seen.add(em)
        local, dom = em.split("@", 1)
        if BAD_LOCAL_RE.match(local) or dom in BAD_EMAIL_DOMAINS:
            continue
        if any(ext in em for ext in (".png", ".jpg", ".jpeg", ".svg", ".webp", ".css", ".js")):
            continue
        if not (dom == apex or dom.endswith("." + apex)):
            continue
        pref_rank = PREFERRED_LOCALS.index(local) if local in PREFERRED_LOCALS else 50
        scored.append((pref_rank, len(local), em, src_url))
    if not scored:
        return None
    scored.sort()
    return scored[0][2], scored[0][3]


def crawl_business_email(apex: str, timeout: int = 7) -> tuple[str, str] | None:
    """Fetch public business/contact pages (never security.txt) and extract an official B2B email."""
    ctx = ssl.create_default_context()
    found: list[tuple[str, str]] = []
    for path in CONTACT_PATHS:
        url = f"https://{apex}{path}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "QuantumAetherB2BResearch/1.0 (+https://ather-quantum.com)"})
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                ct = (resp.headers.get("Content-Type") or "").lower()
                if "html" not in ct and "text" not in ct:
                    continue
                body = resp.read(250_000).decode("utf-8", "replace")
                for m in EMAIL_RE.findall(body):
                    found.append((m, url))
                best = _pick_best_email(found, apex)
                if best and path in ("/", "/contact", "/impressum", "/imprint"):
                    return best
        except Exception:
            continue
    return _pick_best_email(found, apex)


def collect_classical_a2a_leads(db_path: str = DB_PATH, *, limit: int = 30) -> list[dict]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute("""
            SELECT host, agent_name, tls_version, kex_group, kex_class, sent_at
            FROM a2a_outreach_sent
            WHERE kex_class = 'classical'
            ORDER BY sent_at DESC
        """).fetchall()
        suppressed_hosts = {r[0].lower() for r in con.execute("SELECT host FROM a2a_outreach_suppress").fetchall()}
        optout_hosts = {r[0].lower() for r in con.execute("SELECT domain FROM adoption_optout").fetchall()}
        already_emailed_hosts = {r[0].lower() for r in con.execute("SELECT domain FROM outreach_sent WHERE domain IS NOT NULL").fetchall()}
        already_emailed_addrs = {r[0].lower() for r in con.execute("SELECT email FROM outreach_sent WHERE email IS NOT NULL").fetchall()}

        seen_apex: set[str] = set()
        leads: list[dict] = []
        for r in rows:
            host = (r["host"] or "").strip().lower()
            if not _is_valid_b2b_domain(host):
                continue
            apex = a2a_outreach._apex_domain(host)
            if not _is_valid_b2b_domain(apex) or apex in seen_apex:
                continue
            seen_apex.add(apex)
            if host in suppressed_hosts or apex in suppressed_hosts or host in optout_hosts or apex in optout_hosts:
                continue
            if host in already_emailed_hosts or apex in already_emailed_hosts:
                continue

            obs = outreach_send.handshake(host, timeout=7.0)
            if not obs or obs.get("error") or obs.get("kex_class") == "hybrid-pq":
                continue

            found = crawl_business_email(apex)
            if not found:
                continue
            email, src_url = found
            if email in already_emailed_addrs or osup.is_suppressed(con, email, apex) or osup.is_suppressed(con, email, host):
                continue

            leads.append({
                "company": (r["agent_name"] or apex).strip(),
                "domain": host,
                "apex_domain": apex,
                "email": email,
                "email_source": src_url,
                "tls_version": obs.get("tls_version") or r["tls_version"] or "TLSv1.3",
                "kex_group": obs.get("group") or r["kex_group"] or "X25519",
                "kex_class": obs.get("kex_class") or "classical",
                "verify_url": f"{SITE}/verify/{host}",
                "discovered_via": "a2a_outreach_classical",
            })
            if len(leads) >= limit:
                break
        return leads
    finally:
        con.close()


def trigger_live_scan(host: str, db_path: str = DB_PATH) -> dict | None:
    """Run live POST /api/v1/scan and read back exact scan fields from SQLite (skips Grade A)."""
    req = urllib.request.Request(
        f"{SITE}/api/v1/scan",
        data=json.dumps({"host": host, "port": 443}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "QuantumAetherA2AB2B/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        api_doc = json.loads(r.read().decode("utf-8"))
    rcpt = api_doc.get("receipt") or {}
    pv = rcpt.get("policy_verdict") or {}
    scan_id = (rcpt.get("scan") or {}).get("scan_id") or ""
    jti = rcpt.get("jti") or ""
    if not scan_id or pv.get("result") == "pass":
        return None

    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        row = con.execute("SELECT grade, result_json, created_at FROM scans WHERE id = ?", (scan_id,)).fetchone()
    finally:
        con.close()
    if not row:
        return None
    grade = (row[0] or "").strip().upper()
    if grade == "A":
        return None
    result = json.loads(row[1])
    return {
        "scan_id": scan_id,
        "jti": jti,
        "grade": grade or "B",
        "scanned_at": row[2],
        "fail_reasons": pv.get("fail_reasons") or ["NO_HYBRID_PQ_GROUP"],
        "result": result,
    }


def render_report_html(lead: dict, scan_info: dict, date_str: str) -> str:
    dom = lead["domain"]
    org = lead["company"]
    r = scan_info["result"]
    grade = scan_info["grade"]
    sid = scan_info["scan_id"]
    jti = scan_info["jti"]
    scanned_at = scan_info["scanned_at"]
    kx = r.get("key_exchange") or {}
    cert = r.get("certificate") or {}
    eps = r.get("endpoints") or []
    ep_ips = ", ".join(str(e.get("ip")) for e in eps if e.get("ip")) or str(r.get("ip") or "")
    ep_cnt = len(eps) or 1
    tls_v = kx.get("version") or cert.get("negotiated_version") or lead["tls_version"]
    cipher = kx.get("cipher") or "TLS_AES_128_GCM_SHA256"
    grp = kx.get("group") or lead["kex_group"]
    issuer = cert.get("issuer") or "Public CA"
    key_alg = f"{cert.get('key_algorithm') or 'ECDSA'}-{cert.get('key_bits') or 256}"
    not_after = str(cert.get("not_after") or "")[:10]
    days_left = cert.get("days_left")
    valid_str = f"valid until {not_after} ({days_left} days left)" if not_after and days_left is not None else (f"valid until {not_after}" if not_after else "verified valid chain")
    sans = ", ".join((cert.get("sans") or [dom])[:4])
    legacy = r.get("legacy") or {}
    legacy_str = "disabled" if not (legacy.get("tls10") or legacy.get("tls11")) else "enabled"
    reasons_str = ", ".join(scan_info["fail_reasons"])
    is_f = (grade == "F")
    accent_bg = "#fef2f2" if is_f else "#fffbeb"
    accent_bd = "#ef4444" if is_f else "#f59e0b"
    accent_bar = "#dc2626" if is_f else "#d97706"
    accent_fg = "#991b1b" if is_f else "#b45309"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(dom)} — Post-Quantum TLS Transport Assessment</title>
<style>
@page {{
  size: A4;
  margin: 9.5mm 12mm 11mm 12mm;
  @bottom-left {{ content: "Quantum Aether — ather-quantum.com · Independently verifiable signed receipt"; font-family: "Noto Sans", sans-serif; font-size: 7pt; color: #64748b; }}
  @bottom-right {{ content: "Page " counter(page) " / " counter(pages); font-family: "Noto Sans", sans-serif; font-size: 7pt; color: #64748b; }}
}}
* {{ box-sizing: border-box; }}
body {{ font-family: "Noto Sans", sans-serif; font-size: 8.2pt; line-height: 1.42; color: #0f172a; margin: 0; }}
.top {{ display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1.5px solid #0f172a; padding-bottom: 6px; margin-bottom: 10px; }}
.brand {{ font-weight: 800; font-size: 11pt; letter-spacing: .04em; color: #0f172a; }}
.brand-sub {{ font-size: 7.4pt; color: #475569; margin-top: 1px; }}
.meta-r {{ text-align: right; font-size: 7.4pt; color: #475569; line-height: 1.35; }}
.meta-r b {{ color: #0f172a; }}
h1 {{ font-size: 14.5pt; margin: 0 0 2px; color: #0f172a; letter-spacing: -.01em; }}
.subline {{ font-size: 8pt; color: #475569; margin: 0 0 9px; }}
.verdict {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; background: {accent_bg}; border: 1.2px solid {accent_bd}; border-left: 5px solid {accent_bar}; border-radius: 6px; padding: 9px 12px; margin-bottom: 10px; }}
.verdict > div:first-child {{ flex: 1; min-width: 0; }}
.v-tag {{ display: inline-block; background: {accent_fg}; color: #fff; font-weight: 700; font-size: 6.8pt; letter-spacing: .05em; padding: 2px 6px; border-radius: 3px; margin-bottom: 4px; }}
.v-text {{ font-size: 8pt; color: #0f172a; margin: 0; }}
.grade-box {{ min-width: 54px; text-align: center; background: #ffffff; border: 1.5px solid {accent_bd}; border-radius: 6px; padding: 5px 8px; }}
.grade-letter {{ font-size: 20pt; font-weight: 800; color: {accent_fg}; line-height: 1; }}
.grade-lbl {{ font-size: 6.4pt; font-weight: 700; color: {accent_fg}; letter-spacing: .06em; margin-top: 2px; }}
h2 {{ font-size: 9.6pt; margin: 9px 0 5px; color: #0f172a; border-bottom: 1px solid #e2e8f0; padding-bottom: 3px; }}
table.kv {{ width: 100%; border-collapse: collapse; margin-bottom: 8px; }}
table.kv th {{ width: 22%; text-align: left; vertical-align: top; padding: 4.5px 6px 4.5px 0; font-weight: 700; color: #334155; border-bottom: 1px solid #f1f5f9; }}
table.kv td {{ padding: 4.5px 0; vertical-align: top; border-bottom: 1px solid #f1f5f9; color: #0f172a; }}
.pill {{ display: inline-block; font-size: 6.9pt; font-weight: 700; padding: 1px 6px; border-radius: 99px; margin-left: 4px; }}
.ok {{ background: #dcfce7; color: #166534; }}
.warn {{ background: #fef3c7; color: #92400e; }}
.bad {{ background: #fee2e2; color: #991b1b; }}
code {{ font-family: "Noto Mono", monospace; font-size: 7.4pt; background: #f1f5f9; padding: 0.5px 4px; border-radius: 3px; }}
.callout {{ background: #f8fafc; border: 1px solid #cbd5e1; border-left: 4px solid #0284c7; border-radius: 5px; padding: 7px 10px; margin: 7px 0 9px; font-size: 8pt; }}
ol.rem {{ margin: 4px 0 9px; padding-left: 16px; }}
ol.rem li {{ margin-bottom: 4.5px; }}
.evidence {{ background: #0f172a; color: #e2e8f0; border-radius: 6px; padding: 9px 11px; margin: 8px 0 9px; }}
.ev-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }}
.ev-title {{ font-weight: 700; font-size: 8.6pt; color: #ffffff; }}
.ev-badge {{ font-family: "Noto Mono", monospace; font-size: 6.8pt; color: #38bdf8; letter-spacing: .04em; }}
.ev-sub {{ font-size: 7.2pt; color: #94a3b8; margin: 0 0 6px; }}
table.ev {{ width: 100%; border-collapse: collapse; font-size: 7.4pt; }}
table.ev th {{ width: 22%; text-align: left; color: #94a3b8; padding: 2px 6px 2px 0; font-weight: 600; }}
table.ev td {{ color: #f8fafc; font-family: "Noto Mono", monospace; padding: 2px 0; word-break: break-all; }}
.next-grid {{ display: flex; gap: 10px; margin-top: 5px; }}
.next-card {{ flex: 1; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 9px; background: #ffffff; }}
.next-card h3 {{ font-size: 8.3pt; margin: 0 0 3px; color: #0f172a; }}
.next-card p {{ margin: 0 0 4px; font-size: 7.5pt; color: #334155; }}
.next-url {{ font-family: "Noto Mono", monospace; font-size: 7pt; color: #0369a1; word-break: break-all; }}
.foot {{ margin-top: 8px; font-size: 6.9pt; color: #64748b; line-height: 1.35; }}
</style>
</head>
<body>
<div class="top">
  <div>
    <div class="brand">QUANTUM AETHER</div>
    <div class="brand-sub">Post-Quantum TLS assurance · ather-quantum.com</div>
  </div>
  <div class="meta-r">
    Assessment date: <b>{html.escape(date_str)}</b><br>
    Report type: Single-domain transport assessment<br>
    Vantage point: <b>eu-central</b> · Rule: <b>qa-grade-2</b>
  </div>
</div>

<h1>Post-Quantum TLS Transport Assessment</h1>
<p class="subline">Measured subject: <b>{html.escape(dom)}</b> ({html.escape(org)}) · Primary IP {html.escape(str(r.get('ip') or ''))}:443 ({ep_cnt} endpoint{'s' if ep_cnt > 1 else ''} probed) · {html.escape(tls_v)}</p>

<div class="verdict">
  <div>
    <div class="v-tag">POLICY VERDICT: FAIL · CLASSICAL KEY EXCHANGE ONLY</div>
    <p class="v-text"><b>{html.escape(dom)}</b> negotiates {html.escape(tls_v)} with classical <code>{html.escape(grp)}</code> key exchange only — receiving <b>Grade {html.escape(grade)}</b> under <code>qa-grade-2</code>. Policy <code>qa-pqc-transport/1.0</code> failed with reason <code>{html.escape(reasons_str)}</code>, leaving recorded traffic exposed to harvest-now, decrypt-later (HNDL).</p>
  </div>
  <div class="grade-box">
    <div class="grade-letter">{html.escape(grade)}</div>
    <div class="grade-lbl">GRADE</div>
  </div>
</div>

<h2>What we measured</h2>
<table class="kv">
  <tr><th>TLS version</th><td><b>{html.escape(tls_v)}</b> <span class="pill ok">current</span> · Legacy TLS 1.0/1.1: <span class="pill ok">{legacy_str}</span></td></tr>
  <tr><th>Key exchange</th><td><code>{html.escape(grp)}</code> <span class="pill bad">classical only</span> · Cipher: <code>{html.escape(cipher)}</code><br>Did not negotiate hybrid post-quantum <code>X25519MLKEM768</code> (NIST FIPS 203 ML-KEM-768) when offered by the client.</td></tr>
  <tr><th>Certificate chain</th><td><b>{'Verified valid' if cert.get('verified', True) else 'Verification issue'}</b> · Issuer: {html.escape(issuer)} · {html.escape(valid_str)}<br>Key: <code>{html.escape(key_alg)}</code> <span class="pill warn">classical WebPKI sig</span> · SANs: <code>{html.escape(sans)}</code></td></tr>
  <tr><th>Endpoints probed</th><td>{ep_cnt} reachable ({ep_cnt} classical, 0 hybrid PQ): <code>{html.escape(ep_ips)}</code></td></tr>
  <tr><th>Observed at</th><td><code>{html.escape(scanned_at)}</code> · scanner <code>qa-scanner/2.0.0</code> · scan <code>{html.escape(sid)}</code></td></tr>
</table>

<div class="callout">
  <b>Why this is a fast Grade {html.escape(grade)} → Grade A win.</b> Enabling hybrid <code>X25519MLKEM768</code> on your edge/TLS termination (OpenSSL 3.5+ / Nginx <code>ssl_ecdh_curve X25519MLKEM768:X25519</code>, Caddy, HAProxy, or Cloudflare PQ) activates quantum-safe key exchange for Chrome, Firefox, Edge, and Safari — moving <b>{html.escape(dom)}</b> straight to <b>Grade A</b>.
</div>

<h2>Recommended remediation</h2>
<ol class="rem">
  <li><b>Enable hybrid <code>X25519MLKEM768</code> first in TLS 1.3 group preference</b> so browsers and AI agent clients negotiate post-quantum key exchange automatically without downgrading to classical <code>X25519</code>.</li>
  <li><b>Audit sibling subdomains and agent APIs</b> — public hostnames such as <code>api.</code>, <code>mail.</code>, <code>auth.</code>, and AI/MCP/A2A endpoints often terminate on separate proxies and stay classical.</li>
  <li><b>Monitor continuously for regressions</b> — routine TLS/CDN upgrades or certificate renewals can silently revert group order back to classical <code>X25519</code>.</li>
</ol>

<div class="evidence">
  <div class="ev-head">
    <span class="ev-title">Independently verifiable evidence</span>
    <span class="ev-badge">Ed25519 · JWS RECEIPT</span>
  </div>
  <p class="ev-sub">This assessment is backed by an Ed25519-signed receipt. Anyone can verify it offline without trusting us against our published JWKS key set.</p>
  <table class="ev">
    <tr><th>Receipt ID (jti)</th><td>{html.escape(jti)}</td></tr>
    <tr><th>Signature</th><td>EdDSA (Ed25519), kid qa-ed25519-2026-11, typ qa-tls-receipt+jwt</td></tr>
    <tr><th>Policy verdict</th><td>qa-pqc-transport/1.0 → result: fail ({html.escape(reasons_str)}) · warnings: CLASSICAL_CERT_SIGNATURE</td></tr>
    <tr><th>Public key set</th><td>https://ather-quantum.com/.well-known/jwks.json</td></tr>
    <tr><th>Live scan card</th><td>https://ather-quantum.com/scan/{html.escape(sid)}</td></tr>
  </table>
</div>

<h2>How to move forward</h2>
<div class="next-grid">
  <div class="next-card">
    <h3>01 Continuous PQ-TLS monitoring</h3>
    <p>Daily multi-IP &amp; cert-chain checks with signed Ed25519 evidence &amp; regression alerts: <b>29 €/mo</b> (Starter, 10 domains) or <b>99 €/mo</b> (Business, 100 domains).</p>
    <div class="next-url">https://ather-quantum.com/monitoring?domain={html.escape(dom)}</div>
  </div>
  <div class="next-card">
    <h3>02 Single-client organization audit — 490 €</h3>
    <p>Every public subdomain &amp; API endpoint scanned, prioritized remediation, CycloneDX 1.6 CBOM &amp; signed receipts (PayPal · SEPA · EPS · Card · Invoice).</p>
    <div class="next-url">https://ather-quantum.com/audit?domain={html.escape(dom)}#buy-audit</div>
  </div>
</div>

<p class="foot">Quantum Aether — ather-quantum.com. Measurements are of publicly reachable TLS endpoints only; no intrusive testing was performed. Grade and verdict are derived deterministically from the signed receipt above and may change as the endpoint’s configuration changes.</p>
</body>
</html>"""


def render_pdf_one_page(html_path: Path, pdf_path: Path) -> int:
    """Render HTML to PDF using system WeasyPrint and return page count."""
    code = (
        "import sys, weasyprint; "
        "doc = weasyprint.HTML(filename=sys.argv[1]).render(); "
        "doc.write_pdf(sys.argv[2]); "
        "print(len(doc.pages))"
    )
    out = subprocess.check_output([WEASY_PYTHON, "-c", code, str(html_path), str(pdf_path)], text=True, timeout=45).strip()
    return int(out.splitlines()[-1])


def sent_a2a_b2b_today(conn: sqlite3.Connection) -> int:
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    row = conn.execute(
        "SELECT COUNT(*) FROM outreach_sent WHERE substr(sent_at, 1, 10) = ? AND subject LIKE '%Post-Quantum TLS report%'",
        (today,),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def run_send_reports(
    *,
    db_path: str = DB_PATH,
    limit: int = 5,
    daily_cap: int = 5,
    pause_s: float = 30.0,
    pdf_dir: Path = PDF_DIR,
    sender_fn=None,
    scan_fn=None,
    pdf_fn=None,
) -> dict:
    paused = is_paused()
    if paused:
        return {"paused": paused, "extracted": 0, "sent": 0, "skipped": 0, "errors": 0, "items": []}

    outreach_send.load_env(ENV_FILE)
    resend_key = os.environ.get("RESEND_API_KEY", "")
    secret = os.environ.get("QS_HASH_SALT") or os.environ.get("HASH_SALT") or ""
    if sender_fn is None and (not resend_key or not secret):
        raise RuntimeError("RESEND_API_KEY or HASH_SALT missing")

    leads = collect_classical_a2a_leads(db_path, limit=max(limit * 3, 15))
    pdf_dir.mkdir(parents=True, exist_ok=True)
    today_str = dt.date.today().isoformat()

    conn = sqlite3.connect(db_path)
    osup.init(conn)
    out = {"extracted": len(leads), "sent": 0, "skipped": 0, "errors": 0, "items": []}
    try:
        already = sent_a2a_b2b_today(conn)
        budget = max(0, min(limit, daily_cap - already))
        for lead in leads:
            if out["sent"] >= budget:
                break
            if is_paused():
                break
            email = lead["email"].strip().lower()
            dom = lead["domain"].strip().lower()
            apex = lead["apex_domain"].strip().lower()
            if osup.is_suppressed(conn, email, dom) or osup.is_suppressed(conn, email, apex):
                out["skipped"] += 1
                continue
            if conn.execute(
                "SELECT 1 FROM outreach_sent WHERE lower(email)=? OR lower(domain) IN (?, ?)",
                (email, dom, apex),
            ).fetchone():
                out["skipped"] += 1
                continue
            try:
                scan_info = (scan_fn or trigger_live_scan)(dom, db_path)
                if not scan_info or scan_info.get("grade") == "A":
                    out["skipped"] += 1
                    continue
                html_path = pdf_dir / f"{dom}-post-quantum-tls-report-{today_str}.html"
                pdf_path = pdf_dir / f"{dom}-post-quantum-tls-report-{today_str}.pdf"
                html_path.write_text(render_report_html(lead, scan_info, today_str), encoding="utf-8")
                pages = (pdf_fn or render_pdf_one_page)(html_path, pdf_path)
                if pages != 1:
                    out["skipped"] += 1
                    continue

                unsub_url = osup.unsubscribe_url(SITE, email, secret or "test-secret")
                headers = osup.list_unsubscribe_headers(SITE, email, secret or "test-secret", mailto=REPLY_TO)
                grade = scan_info["grade"]
                scan_url = f"{SITE}/scan/{scan_info['scan_id']}"
                audit_url = f"{SITE}/audit?domain={dom}#buy-audit"
                mon_url = f"{SITE}/monitoring?domain={dom}"
                subject = f"{dom}: Post-Quantum TLS report (Grade {grade}, classical {lead['kex_group']}) — quick {grade} -> A fix"
                body = (
                    f"Hi {lead['company']} team,\n\n"
                    f"While auditing public AI/A2A agent endpoints today ({today_str}), we ran a passive external Post-Quantum TLS check on {dom}:443 "
                    f"and attached a 1-page technical summary PDF backed by an offline-verifiable Ed25519 signed receipt.\n\n"
                    f"Summary of findings:\n"
                    f"- Grade: {grade} (policy qa-pqc-transport/1.0: FAIL — {', '.join(scan_info['fail_reasons'])})\n"
                    f"- Observed handshake: {lead['tls_version']} with classical {lead['kex_group']} key exchange only (no hybrid X25519MLKEM768)\n\n"
                    f"Enabling hybrid X25519MLKEM768 on your edge/proxy moves {dom} straight from Grade {grade} to Grade A.\n\n"
                    f"Live scan card & Ed25519 receipt ({scan_info['jti']}):\n{scan_url}\n"
                    f"Public verification keys (JWKS): {SITE}/.well-known/jwks.json\n\n"
                    f"Reply once updated and we'll re-verify at no charge. For full subdomain coverage + CycloneDX 1.6 CBOM "
                    f"(490 EUR, PayPal / SEPA / Card / Invoice): {audit_url} — or daily monitoring (from 29 EUR/mo): {mon_url}\n\n"
                    f"Why this email: this business contact address is published on {lead['email_source']}. This is a one-time message from Quantum Aether; we will not write again.\n"
                    f"Unsubscribe in one click: {unsub_url} (or reply \"stop\").\n\n"
                    f"Quantum Aether Team\n"
                    f"Quantum Aether, Sparkaßen 11/12, 5280 Braunau am Inn, Austria · https://ather-quantum.com/impressum"
                )
                pdf_bytes = pdf_path.read_bytes()
                payload = {
                    "from": FROM,
                    "to": [email],
                    "reply_to": REPLY_TO,
                    "subject": subject,
                    "text": body,
                    "headers": headers,
                    "attachments": [{"filename": pdf_path.name, "content": base64.b64encode(pdf_bytes).decode("ascii")}],
                }
                if sender_fn is not None:
                    resend_id = sender_fn(payload)
                else:
                    req = urllib.request.Request(
                        "https://api.resend.com/emails",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={
                            "Authorization": f"Bearer {resend_key}",
                            "Content-Type": "application/json",
                            "User-Agent": "Mozilla/5.0 (compatible; QuantumAetherBot/1.0; +https://ather-quantum.com/bot)",
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=25) as r:
                        resend_id = json.loads(r.read().decode("utf-8")).get("id") or ""
                with conn:
                    conn.execute(
                        "INSERT INTO outreach_sent (email, domain, org, lang, kex_group, kex_class, subject, resend_id, sent_at, last_event, checked_at) "
                        "VALUES (?, ?, ?, 'en', ?, 'classical', ?, ?, ?, 'sent', ?)",
                        (email, dom, lead["company"], lead["kex_group"], subject, resend_id, now_iso(), now_iso()),
                    )
                out["sent"] += 1
                out["items"].append({"domain": dom, "email": email, "grade": grade, "resend_id": resend_id, "pdf": str(pdf_path)})
                if out["sent"] < budget and pause_s > 0:
                    time.sleep(pause_s)
            except Exception as exc:
                out["errors"] += 1
                out["items"].append({"domain": dom, "email": email, "error": f"{type(exc).__name__}: {exc}"[:160]})
    finally:
        conn.close()
        keep_db_owner(db_path)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Extract B2B leads from classical-TLS A2A discoveries, generate 1-page PDFs, and optionally send.")
    ap.add_argument("--db", default=DB_PATH)
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--daily-cap", type=int, default=5)
    ap.add_argument("--pause", type=float, default=30.0)
    ap.add_argument("--send-reports", action="store_true", help="Automatically scan, render 1-page PDFs, and send via Resend")
    ap.add_argument("--out", default=f"/root/outreach/a2a-classical-b2b-leads-{dt.date.today().isoformat()}.csv")
    args = ap.parse_args(argv)

    if args.send_reports:
        res = run_send_reports(db_path=args.db, limit=args.limit, daily_cap=args.daily_cap, pause_s=args.pause)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    leads = collect_classical_a2a_leads(args.db, limit=args.limit)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    fields = ["company", "domain", "apex_domain", "email", "email_source", "tls_version", "kex_group", "kex_class", "verify_url", "discovered_via"]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(leads)
    print(f"Exported {len(leads)} compliant B2B classical-TLS leads -> {args.out}")
    for row in leads:
        print(f"  {row['domain']:30s} | {row['email']:32s} | {row['tls_version']} {row['kex_group']} | {row['email_source']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
