#!/usr/bin/env python3
"""Reverse X-to-Observatory Pulse worker: fetches high-signal PQC/MCP/NIS2/MENA posts from X,
cross-verifies them against Quantum Aether's live TLS observatory, publishes trilingual
briefs to /adoption/briefs/<slug> + /adoption, and pings IndexNow.

Usage:
  python3 tools/x_adoption_pulse.py [--max-publish 2] [--daily-cap 3] [--dry-run] [--no-live-scan] [--no-indexnow]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import pwd
import sqlite3
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import adoption_pulse as ap  # noqa: E402
import quantum_vuln_scanner as qvs  # noqa: E402
import tools.x_autopost as xap  # noqa: E402

DATA_DIR = os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
DB_PATH = os.path.join(DATA_DIR, "quantum_saas.db")
PAUSE_FILE = os.path.join(DATA_DIR, "x_adoption_pulse.paused")
CREDS_PATH = os.environ.get("QA_X_CREDS_PATH", "/etc/quantum-aether/x_api.json")

SEARCH_QUERIES = [
    ("pqc", '("X25519MLKEM768" OR "ML-KEM" OR ("post-quantum" "TLS") OR ("FIPS 203" "TLS")) lang:en -is:retweet -is:reply'),
    ("mcp", '("MCP server" OR "Model Context Protocol") ("security" OR "TLS" OR "vulnerability" OR "enterprise" OR "A2A") lang:en -is:retweet -is:reply'),
    ("nis2", '("NISG 2026" OR ("NIS2" ("TLS" OR "Kryptografie" OR "Verschlüsselung" OR "Post-Quantum")) OR ("BSI" "Post-Quantum")) -is:retweet -is:reply'),
    ("mena", '(("التشفير" ("الكمي" OR "ما بعد الكم")) OR ("ساما" "الأمن السيبراني") OR ("SAMA" ("post-quantum" OR "PQC" OR "cryptography")) OR ("NCA" "post-quantum")) -is:retweet -is:reply'),
]


def keep_db_owner(db_path: str) -> None:
    try:
        pw = pwd.getpwnam("quantum")
        for suffix in ("", "-wal", "-shm"):
            p = db_path + suffix
            if os.path.exists(p):
                os.chown(p, pw.pw_uid, pw.pw_gid)
    except (KeyError, OSError):
        pass


def fetch_topic_tweets(creds: dict, query: str, max_results: int = 15) -> tuple[list[dict], dict[str, dict]]:
    params = urllib.parse.urlencode({
        "query": query,
        "max_results": max(10, min(max_results, 25)),
        "sort_order": "relevancy",
        "tweet.fields": "created_at,public_metrics,lang,entities,author_id",
        "expansions": "author_id",
        "user.fields": "username,name,verified,public_metrics",
    })
    url = f"https://api.x.com/2/tweets/search/recent?{params}"
    st, doc = xap._oauth_get(url, creds)
    if st != 200 or not isinstance(doc, dict):
        return [], {}
    users = {
        str(u.get("id")): u
        for u in ((doc.get("includes") or {}).get("users") or [])
        if isinstance(u, dict) and u.get("id")
    }
    tweets = [t for t in (doc.get("data") or []) if isinstance(t, dict) and t.get("id")]
    return tweets, users


def run_pulse(
    *,
    db_path: str = DB_PATH,
    data_dir: str = DATA_DIR,
    creds_path: str = CREDS_PATH,
    max_publish: int = 2,
    daily_cap: int = 3,
    dry_run: bool = False,
    live_scan: bool = True,
    ping_indexnow: bool = True,
    fetcher=fetch_topic_tweets,
) -> dict:
    if os.path.exists(PAUSE_FILE) and not dry_run:
        return {"status": "paused", "published": []}

    creds = xap.load_creds(creds_path)
    conn = sqlite3.connect(db_path, timeout=15.0)
    try:
        ap.init(conn)
        already_today = ap.published_today_count(conn)
        remaining = max(0, daily_cap - already_today)
        budget = min(max_publish, remaining)
        if budget <= 0 and not dry_run:
            return {"status": "daily_cap_reached", "already_today": already_today, "published": []}

        seen_ids = ap.existing_tweet_ids(conn)
        metrics = ap.collect_observatory_metrics(conn, data_dir=data_dir)
        scored: list[tuple[float, str, dict, dict]] = []
        rejected: dict[str, int] = {}

        for topic, query in SEARCH_QUERIES:
            tweets, users = fetcher(creds, query)
            for tw in tweets:
                tid = str(tw.get("id") or "")
                if not tid or tid in seen_ids:
                    continue
                author = users.get(str(tw.get("author_id") or ""), {})
                ok, sc, reason = ap.score_candidate_tweet(tw, author, topic)
                if ok:
                    scored.append((sc, topic, tw, author))
                else:
                    rejected[reason] = rejected.get(reason, 0) + 1

        # Deduplicate across queries by tweet_id, sort by highest score, pick at most 1 per topic per run
        best_by_id: dict[str, tuple[float, str, dict, dict]] = {}
        for item in scored:
            tid = str(item[2]["id"])
            if tid not in best_by_id or item[0] > best_by_id[tid][0]:
                best_by_id[tid] = item

        ordered = sorted(best_by_id.values(), key=lambda x: x[0], reverse=True)
        chosen: list[tuple[float, str, dict, dict]] = []
        used_topics: set[str] = set()
        target_n = max_publish if dry_run else budget
        for item in ordered:
            if item[1] in used_topics:
                continue
            chosen.append(item)
            used_topics.add(item[1])
            if len(chosen) >= target_n:
                break
        # If we still have room and a second strong post exists in another/same topic, fill up to target_n
        if len(chosen) < target_n:
            chosen_ids = {str(c[2]["id"]) for c in chosen}
            for item in ordered:
                if str(item[2]["id"]) in chosen_ids:
                    continue
                chosen.append(item)
                chosen_ids.add(str(item[2]["id"]))
                if len(chosen) >= target_n:
                    break

        published_slugs: list[str] = []
        published_rows: list[dict] = []
        scanner_fn = qvs.scan_domain if live_scan else None

        for sc, topic, tw, author in chosen:
            dom = ap.extract_candidate_domain(tw)
            dom_tls = ap.verify_domain_tls(conn, dom, scanner=scanner_fn) if dom else None
            brief = ap.synthesize_brief(
                tweet=tw,
                author=author,
                topic=topic,
                score=sc,
                metrics=metrics,
                domain_tls=dom_tls,
            )
            if not dry_run:
                if ap.save_brief(conn, brief):
                    published_slugs.append(brief["slug"])
            published_rows.append({
                "slug": brief["slug"],
                "topic": topic,
                "score": sc,
                "handle": brief["author_handle"],
                "verified_domain": brief["verified_domain"],
                "title_en": brief["title_en"],
                "title_ar": brief["title_ar"],
            })

        idx_status = "skipped"
        if not dry_run and ping_indexnow and published_slugs:
            ok_idx, msg = ap.ping_indexnow_for_briefs(published_slugs)
            idx_status = f"ok:{msg}" if ok_idx else f"err:{msg}"

        return {
            "status": "dry_run" if dry_run else "ok",
            "candidates_passed": len(best_by_id),
            "rejected_summary": rejected,
            "published_count": len(published_slugs) if not dry_run else len(published_rows),
            "published": published_rows,
            "indexnow": idx_status,
        }
    finally:
        conn.close()
        if not dry_run:
            keep_db_owner(db_path)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--max-publish", type=int, default=2, help="max briefs to publish per run (default 2)")
    p.add_argument("--daily-cap", type=int, default=3, help="max briefs published per UTC day (default 3)")
    p.add_argument("--dry-run", action="store_true", help="evaluate live X posts without writing to DB")
    p.add_argument("--no-live-scan", action="store_true", help="do not perform live TLS scan for mentioned domains")
    p.add_argument("--no-indexnow", action="store_true", help="skip IndexNow ping")
    a = p.parse_args(argv)
    res = run_pulse(
        max_publish=a.max_publish,
        daily_cap=a.daily_cap,
        dry_run=a.dry_run,
        live_scan=not a.no_live_scan,
        ping_indexnow=not a.no_indexnow,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
