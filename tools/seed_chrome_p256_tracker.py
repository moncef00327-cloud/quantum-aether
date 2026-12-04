#!/usr/bin/env python3
"""Live benchmark seeder for /adoption/chrome-2027 (Chrome March 15, 2027 P-256 CA Tracker).

Performs real live port-443 TLS scans via quantum_vuln_scanner.scan_domain across a
curated multi-sector benchmark panel (Global Tech, Cloud/CDN, Security/CAs, Arab Banks,
and DACH/European institutions), plus imports any recent real scans from the scans table.
Preserves quantum:quantum (0640) ownership on the production SQLite database.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import grp
import json
import os
import pwd
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import chrome_p256_tracker
import quantum_vuln_scanner

DEFAULT_DB = "/var/lib/quantum_saas/quantum_saas.db"

BENCHMARK_DOMAINS: list[tuple[str, str]] = [
    # Security & CAs
    ("ather-quantum.com", "security"),
    ("letsencrypt.org", "security"),
    ("digicert.com", "security"),
    ("sectigo.com", "security"),
    ("ssllabs.com", "security"),
    ("censys.com", "security"),
    ("snyk.io", "security"),
    ("crowdstrike.com", "security"),
    ("mozilla.org", "security"),
    ("1password.com", "security"),
    # Cloud, CDN & DevOps
    ("cloudflare.com", "cloud"),
    ("github.com", "cloud"),
    ("gitlab.com", "cloud"),
    ("vercel.com", "cloud"),
    ("netlify.com", "cloud"),
    ("fastly.com", "cloud"),
    ("akamai.com", "cloud"),
    ("hetzner.com", "cloud"),
    ("ovhcloud.com", "cloud"),
    ("docker.com", "cloud"),
    ("npmjs.com", "cloud"),
    ("pypi.org", "cloud"),
    # Global Tech & Web
    ("google.com", "global"),
    ("apple.com", "global"),
    ("microsoft.com", "global"),
    ("amazon.com", "global"),
    ("openai.com", "global"),
    ("anthropic.com", "global"),
    ("stripe.com", "global"),
    ("paypal.com", "global"),
    ("shopify.com", "global"),
    ("wikipedia.org", "global"),
    ("reddit.com", "global"),
    ("linkedin.com", "global"),
    ("zoom.us", "global"),
    ("slack.com", "global"),
    ("notion.so", "global"),
    ("figma.com", "global"),
    # Arab Banks & Finance
    ("alrajhibank.com.sa", "arab_banks"),
    ("alahli.com", "arab_banks"),
    ("qnb.com", "arab_banks"),
    ("emiratesnbd.com", "arab_banks"),
    ("adcb.com", "arab_banks"),
    ("bankfab.com", "arab_banks"),
    ("mashreq.com", "arab_banks"),
    ("nbk.com", "arab_banks"),
    ("cibeg.com", "arab_banks"),
    ("arabbank.com", "arab_banks"),
    # DACH & European
    ("deutsche-bank.de", "dach"),
    ("sparkasse.de", "dach"),
    ("siemens.com", "dach"),
    ("sap.com", "dach"),
    ("bund.de", "dach"),
    ("bsi.bund.de", "dach"),
    ("ionos.de", "dach"),
    ("wko.at", "dach"),
    ("erstegroup.com", "dach"),
    ("swisscom.ch", "dach"),
    ("ubs.com", "dach"),
    ("post.ch", "dach"),
]


def _scan_one(item: tuple[str, str], timeout: float) -> tuple[str, str, dict | None]:
    domain, sector = item
    try:
        res = quantum_vuln_scanner.scan(domain, timeout=timeout)
        return (domain, sector, res)
    except Exception:
        return (domain, sector, None)


def _fix_db_ownership(db_path: str) -> None:
    try:
        uid = pwd.getpwnam("quantum").pw_uid
        gid = grp.getgrnam("quantum").gr_gid
    except KeyError:
        return
    for suffix in ("", "-wal", "-shm"):
        p = db_path + suffix
        if os.path.exists(p):
            try:
                os.chown(p, uid, gid)
                os.chmod(p, 0o640)
            except PermissionError:
                pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--timeout", type=float, default=6.0)
    ap.add_argument("--import-recent-scans", action="store_true", default=True)
    args = ap.parse_args()

    conn = sqlite3.connect(args.db, timeout=30)
    conn.row_factory = sqlite3.Row
    chrome_p256_tracker.ensure_schema(conn)

    # 1. Live benchmark scans in parallel
    ok = 0
    risk = 0
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_scan_one, item, args.timeout) for item in BENCHMARK_DOMAINS]
        for fut in concurrent.futures.as_completed(futs):
            domain, sector, res = fut.result()
            cert = (res or {}).get("certificate") or {}
            p256_val = cert.get("p256_ca_in_chain")
            if res and p256_val is not None:
                with conn:
                    saved = chrome_p256_tracker.record_scan_result(
                        conn, res, sector=sector, source="benchmark"
                    )
                if saved:
                    ok += 1
                    if p256_val:
                        risk += 1
                    status = "RISK" if p256_val else "READY"
                    cas = ",".join(cert.get("p256_ca_subjects") or []) or "-"
                    print(f"  [{status:5}] {domain:24} ({sector:10}) CA={cas} grade={res.get('grade')}")
                    continue
            failed += 1
            print(f"  [SKIP ] {domain:24} ({sector:10})")

    # 2. Import any recent real scans that already evaluated p256_ca_in_chain
    imported = 0
    if args.import_recent_scans:
        rows = conn.execute(
            "SELECT result_json, source FROM scans WHERE is_test = 0 ORDER BY created_at DESC LIMIT 300"
        ).fetchall()
        seen = {d for d, _ in BENCHMARK_DOMAINS}
        with conn:
            for r in rows:
                try:
                    res = json.loads(r["result_json"])
                except Exception:
                    continue
                dom = chrome_p256_tracker.normalize_domain(res.get("domain"))
                if not dom or dom in seen:
                    continue
                if chrome_p256_tracker.record_scan_result(
                    conn, res, source=r["source"] or "community"
                ):
                    seen.add(dom)
                    imported += 1

    stats = chrome_p256_tracker.summary(conn)
    conn.close()
    _fix_db_ownership(args.db)

    print(
        f"\nDONE: benchmark_ok={ok} (at_risk={risk}), skipped={failed}, imported={imported} | "
        f"TOTAL={stats['total']} ready={stats['ready']} ({stats['ready_pct']}%) "
        f"at_risk={stats['at_risk']} ({stats['risk_pct']}%) dual_pq={stats['dual_ready']} ({stats['dual_pct']}%)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
