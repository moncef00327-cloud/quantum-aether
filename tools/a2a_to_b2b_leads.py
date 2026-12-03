#!/usr/bin/env python3
"""Extract compliant human B2B contact leads from classical-TLS domains discovered via A2A.

Guardrails:
  * Never touches security.txt (Banco de Espana CSIRT rule).
  * Strictly rejects security/abuse/csirt/datenschutz/noreply/HR/personal-free emails.
  * Excludes Grade A / hybrid-PQ domains (only classical TLS / Grade B/C/F).
  * Respects outreach_suppress, a2a_outreach_suppress, adoption_optout, and outreach_sent dedup.
  * Read-only against quantum_saas.db (preserves quantum:quantum ownership); never auto-sends.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import re
import sqlite3
import ssl
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import a2a_outreach  # noqa: E402
from tools import outreach_send  # noqa: E402
import outreach_suppress  # noqa: E402

DATA_DIR = os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
DB_PATH = os.path.join(DATA_DIR, "quantum_saas.db")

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


def _is_valid_b2b_domain(host: str) -> bool:
    h = (host or "").strip().lower().rstrip(".")
    if not h or "." not in h:
        return False
    if any(h.endswith(sfx) for sfx in a2a_outreach.SKIP_HOST_SUFFIXES) or any(h.endswith(sfx) for sfx in EXTRA_SKIP_SUFFIXES):
        return False
    return True


def _pick_best_email(candidates: list[tuple[str, str]], apex: str) -> tuple[str, str] | None:
    """Choose the best compliant B2B email, preferring same-domain business addresses."""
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
        same_apex = (dom == apex or dom.endswith("." + apex))
        if not same_apex:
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

            # Live TLS re-check on host (exclude anything now upgraded to hybrid-pq / Grade A)
            obs = outreach_send.handshake(host, timeout=7.0)
            if not obs or obs.get("error") or obs.get("kex_class") == "hybrid-pq":
                continue

            found = crawl_business_email(apex)
            if not found:
                continue
            email, src_url = found
            if email in already_emailed_addrs or outreach_suppress.is_suppressed(con, email, apex):
                continue

            leads.append({
                "company": r["agent_name"] or apex,
                "domain": host,
                "apex_domain": apex,
                "email": email,
                "email_source": src_url,
                "tls_version": obs.get("tls_version") or r["tls_version"] or "",
                "kex_group": obs.get("group") or r["kex_group"] or "",
                "kex_class": obs.get("kex_class") or "classical",
                "verify_url": f"https://ather-quantum.com/verify/{host}",
                "discovered_via": "a2a_outreach_classical",
            })
            if len(leads) >= limit:
                break
        return leads
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Export compliant B2B human leads from classical-TLS A2A discoveries.")
    ap.add_argument("--db", default=DB_PATH)
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--out", default=f"/root/outreach/a2a-classical-b2b-leads-{dt.date.today().isoformat()}.csv")
    args = ap.parse_args()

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
