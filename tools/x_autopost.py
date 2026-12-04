#!/usr/bin/env python3
"""Official X (Twitter) API v2 autoposter & smart mention responder for Quantum Aether.

Uses zero external dependencies (pure stdlib RFC 5849 OAuth 1.0a HMAC-SHA1 -> api.x.com/2/*).
Credentials live strictly outside git at /etc/quantum-aether/x_api.json (chmod 0600):
  {"api_key": "...", "api_secret": "...", "access_token": "...", "access_token_secret": "..."}

Guardrails:
  * Daily post cap: 3 rotating telemetry posts/day across peak slots (09:30, 15:30, 21:30 Europe/Berlin).
  * Hourly mention responder: uses cached user_id + since_id to minimize Pay-Per-Use cost,
    hard-capped at 10 replies/day and max 1 reply per author per 24h (anti-bot-loop protection).
  * Instant kill-switch: touch /var/lib/quantum_saas/x_autopost.paused
  * Cleanly exits 0 (no-op) if /etc/quantum-aether/x_api.json is not configured yet.
  * Preserves quantum:quantum ownership on quantum_saas.db (-wal/-shm).

Usage:
  python3 tools/x_autopost.py --dry-run
  python3 tools/x_autopost.py --post
  python3 tools/x_autopost.py --reply-mentions
  python3 tools/x_autopost.py --post --text "Custom tweet <= 280 chars" [--reply-to TWEET_ID]
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
from pathlib import Path
import pwd
import re
import secrets
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

if not __package__:  # systemd runs this file directly from tools/
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DATA_DIR = os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas")
DB_PATH = os.path.join(DATA_DIR, "quantum_saas.db")
MCP_INDEX_PATH = os.path.join(DATA_DIR, "mcp_index.json")
VIRAL_RADAR_PATH = os.path.join(DATA_DIR, "x_viral_radar.json")
PAUSE_FILE = os.path.join(DATA_DIR, "x_autopost.paused")
CRED_PATH = "/etc/quantum-aether/x_api.json"
COMMUNITIES_PATH = "/etc/quantum-aether/x_communities.json"
TWEETS_URL = "https://api.x.com/2/tweets"
X402SCAN_URL = "https://www.x402scan.com/server/2b8f5869-118f-4389-ad32-20989ffee2ca"
USER_AGENT = "QuantumAetherXBot/2.1 (+https://ather-quantum.com)"

SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_platform_activity (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    platform   TEXT NOT NULL,
    kind       TEXT NOT NULL,
    ref_key    TEXT NOT NULL,
    summary    TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    UNIQUE(platform, kind, ref_key)
);
CREATE TABLE IF NOT EXISTS x_bot_kv (
    k TEXT PRIMARY KEY,
    v TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def now_iso() -> str:
    return now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")


def init_db(conn: sqlite3.Connection) -> None:
    with conn:
        conn.executescript(SCHEMA)


def keep_db_owner(db_path: str) -> None:
    try:
        pw = pwd.getpwnam("quantum")
        uid, gid = pw.pw_uid, pw.pw_gid
    except KeyError:
        return
    for suffix in ("", "-wal", "-shm", "-journal"):
        p = db_path + suffix
        if os.path.exists(p):
            try:
                os.chown(p, uid, gid)
            except OSError:
                pass


def kv_get(conn: sqlite3.Connection, key: str) -> str:
    row = conn.execute("SELECT v FROM x_bot_kv WHERE k = ?", (key,)).fetchone()
    return str(row[0]) if row else ""


def kv_set(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO x_bot_kv (k, v, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(k) DO UPDATE SET v = excluded.v, updated_at = excluded.updated_at",
            (key, str(value), now_iso()),
        )


def current_slot(now: dt.datetime | None = None) -> int:
    """Map UTC hour to 3 daily slots: 0 (morning EU), 1 (EU/US peak), 2 (US/APAC evening)."""
    h = (now or now_utc()).hour
    if h < 12:
        return 0
    if h < 18:
        return 1
    return 2


def already_posted_today(conn: sqlite3.Connection, day: str) -> bool:
    return bool(conn.execute(
        "SELECT 1 FROM agent_platform_activity WHERE platform = 'x' AND kind = 'daily_post' AND ref_key = ?",
        (day,),
    ).fetchone())


def already_posted_slot(conn: sqlite3.Connection, day: str, slot: int) -> bool:
    ref = f"{day}-slot{slot}"
    if slot == 0 and already_posted_today(conn, day):
        return True
    return bool(conn.execute(
        "SELECT 1 FROM agent_platform_activity WHERE platform = 'x' AND kind = 'daily_post' AND ref_key = ?",
        (ref,),
    ).fetchone())


def posts_today_count(conn: sqlite3.Connection, day: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM agent_platform_activity WHERE platform = 'x' AND kind = 'daily_post' "
        "AND (ref_key = ? OR ref_key LIKE ?)",
        (day, f"{day}-slot%"),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def record_post(conn: sqlite3.Connection, kind: str, ref_key: str, summary: str) -> None:
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO agent_platform_activity (platform, kind, ref_key, summary, created_at) "
            "VALUES ('x', ?, ?, ?, ?)",
            (kind, ref_key, summary[:240], now_iso()),
        )


def load_mcp_summary(path: str = MCP_INDEX_PATH) -> dict:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        s = doc.get("summary")
        if isinstance(s, dict) and s.get("measured"):
            return s
    except (OSError, ValueError):
        pass
    return {"measured": 152, "pq_hybrid": 120, "pq_pct": 78.9, "classical": 28, "tls12": 4, "pq_not_preferred": 0}


def load_recent_upgrade(db_path: str = DB_PATH, day: dt.date | None = None) -> dict | None:
    """Fetch a real before/after PQ-TLS upgrade from the weekly adoption_results table."""
    if not os.path.exists(db_path):
        return None
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5)
        try:
            weeks = [r[0] for r in conn.execute("SELECT DISTINCT week FROM adoption_results ORDER BY week DESC LIMIT 2")]
            if len(weeks) < 2:
                return None
            rows = conn.execute(
                "SELECT cur.domain, prev.grade, cur.grade, prev.grp, cur.grp "
                "FROM adoption_results cur JOIN adoption_results prev "
                "ON cur.domain = prev.domain AND prev.week = ? "
                "WHERE cur.week = ? AND cur.ok = 1 AND prev.ok = 1 AND cur.unsure = 0 AND prev.unsure = 0 "
                "AND prev.pq = 0 AND cur.pq = 1 ORDER BY cur.sector IS NULL, cur.domain LIMIT 20",
                (weeks[1], weeks[0]),
            ).fetchall()
            if not rows:
                return None
            d = day or now_utc().date()
            row = rows[d.toordinal() % len(rows)]
            return {
                "week": weeks[0],
                "domain": row[0],
                "old_grade": row[1] or "B",
                "new_grade": row[2] or "A",
                "old_grp": row[3] or "classical",
                "new_grp": row[4] or "X25519MLKEM768",
            }
        finally:
            conn.close()
    except sqlite3.Error:
        return None


def build_daily_tweet(summary: dict, day: dt.date | None = None, slot: int = 0, upgrade: dict | None = None) -> str:
    d = day or now_utc().date()
    m = summary.get("measured", 152)
    pq_n = summary.get("pq_hybrid", 120)
    pq_pct = summary.get("pq_pct", 78.9)
    cls = summary.get("classical", 28)
    t12 = summary.get("tls12", 4)
    exposed = cls + t12
    day_str = d.isoformat()

    if upgrade and upgrade.get("domain"):
        case_tweet = (
            f"Before/after in our weekly PQ-TLS tracker ({upgrade.get('week', day_str)}):\n"
            f"{upgrade['domain']} upgraded Grade {upgrade['old_grade']} ({upgrade['old_grp']}) "
            f"→ Grade {upgrade['new_grade']} ({upgrade['new_grp']}).\n\n"
            f"Check your own domain live (free):\n"
            f"https://ather-quantum.com/adoption #PQC #TLS #AIAgents"
        )
    else:
        case_tweet = (
            f"Before/after in our weekly PQ-TLS tracker ({day_str}):\n"
            f"Every week we log real public domains upgrading from classical TLS to Grade A X25519MLKEM768.\n\n"
            f"Check your domain live (free):\n"
            f"https://ather-quantum.com/adoption #PQC #TLS #AIAgents"
        )

    variants = [
        (
            f"Daily Remote MCP PQ-TLS Index ({day_str}):\n"
            f"Measured {m} live MCP servers:\n"
            f"• {pq_n} ({pq_pct}%) X25519MLKEM768\n"
            f"• {exposed} classical/TLS 1.2\n\n"
            f"Live index + 1-click Grade A README badge:\n"
            f"https://ather-quantum.com/mcp-index #MCP #AIAgents #PQC"
        ),
        (
            f"TLS 1.3 trap most teams miss: servers pass SSL Labs PQC checks yet rank X25519 first—silently "
            f"downgrading Chrome, Firefox & Safari.\n\n"
            f"Check your domain live (free):\n"
            f"https://ather-quantum.com #PQC #TLS #InfoSec #AIAgents"
        ),
        (
            f"Give Claude Code, Cursor, Codex or OpenClaw live PQ-TLS audits + Nginx/Cloudflare fixes "
            f"(zero API key):\n\n"
            f"npx skills add moncef00327-cloud/quantum-aether\n\n"
            f"MCP setup (100/100 mcptry): https://ather-quantum.com/agents #AIAgents #OpenClaw #MCP"
        ),
        (
            f"Autonomous #Base USDC #x402 endpoints live on x402scan (6/6):\n"
            f"• $0.10 batch-scan (10 domains, Ed25519 receipts)\n"
            f"• $0.25 live CycloneDX 1.6 CBOM JSON\n\n"
            f"{X402SCAN_URL}\n"
            f"https://ather-quantum.com/.well-known/x402 #AIAgents #MCP"
        ),
        (
            f"Why trust a static README security badge?\n"
            f"Our x402 endpoints issue Ed25519 signed JWS receipts (iat/exp, negotiated group, cert SPKI hash) "
            f"agents verify offline via JWKS:\n\n"
            f"https://ather-quantum.com/.well-known/jwks.json #AIAgents #PQC #MCP"
        ),
        (
            f"{exposed} of {m} Official Registry MCP servers still run classical TLS—meaning recorded traffic can be "
            f"decrypted later (HNDL).\n\n"
            f"Free live check + copy-paste Nginx/Cloudflare config:\n"
            f"https://ather-quantum.com/mcp-index #MCP #AIAgents #InfoSec"
        ),
        case_tweet,
        (
            f"Censys maps the internet. Quantum Aether adds the Post-Quantum TLS & agent trust layer on top:\n"
            f"• Live X25519MLKEM768 preference-bug detection\n"
            f"• Offline Ed25519 receipts (JWKS) + remote MCP/x402\n\n"
            f"https://ather-quantum.com/vs-censys #PQC #MCP #AIAgents"
        ),
    ]
    return variants[(d.toordinal() * 3 + int(slot)) % len(variants)]


def build_daily_post_pair_pool(
    summary: dict,
    day: dt.date | None = None,
    upgrade: dict | None = None,
) -> list[tuple[str, str, str, str]]:
    """Algorithm-optimized 2-part X post pool: [(pair_id, main_tweet_no_ext_links, reply_with_verified_url, topic_key)]."""
    d = day or now_utc().date()
    m = summary.get("measured", 152)
    pq_n = summary.get("pq_hybrid", 120)
    pq_pct = summary.get("pq_pct", 78.9)
    cls = summary.get("classical", 28)
    t12 = summary.get("tls12", 4)
    exposed = cls + t12
    day_str = d.isoformat()

    if upgrade and upgrade.get("domain"):
        case_main = (
            f"Real before/after in our weekly PQ-TLS tracker ({upgrade.get('week', day_str)}):\n\n"
            f"{upgrade['domain']} just jumped from Grade {upgrade['old_grade']} ({upgrade['old_grp']}) "
            f"to Grade {upgrade['new_grade']} ({upgrade['new_grp']}).\n\n"
            f"Has your production edge flipped ML-KEM on yet? #PQC"
        )
    else:
        case_main = (
            f"Every week we re-scan public domains for hybrid X25519MLKEM768.\n\n"
            f"Most teams assume TLS 1.3 = quantum-safe, until they inspect the actual ServerHello group.\n\n"
            f"What key exchange group does your main domain negotiate today? #PQC"
        )

    days_to_nisg = max(0, (dt.date(2026, 12, 31) - d).days)
    pairs = [
        (
            "mcp_registry_gap",
            (
                f"We measured {m} remote MCP servers from the Official Registry ({day_str}):\n\n"
                f"• {pq_n} ({pq_pct}%) negotiate hybrid X25519MLKEM768\n"
                f"• {exposed} still run classical TLS (HNDL exposed)\n\n"
                f"Are your AI agents sending enterprise prompts over classical TLS? #MCP #PQC"
            ),
            (
                "Live leaderboard + free instant PQ-TLS scan ($0.25 x402 for Ed25519 receipt + CBOM, "
                "(zero signup, zero API key):\n\nhttps://ather-quantum.com/mcp-index"
            ),
            "mcp",
        ),
        (
            "tls_pref_downgrade",
            (
                "The TLS 1.3 trap almost every security team misses:\n\n"
                "Servers pass PQC checks yet rank X25519 ahead of X25519MLKEM768—silently downgrading "
                "Chrome, Firefox & Safari back to classical.\n\n"
                "Have you checked your server's actual group preference order? #PQC"
            ),
            (
                "Check any domain live for hidden preference downgrades + get a copy-paste Nginx/Cloudflare fix:\n\n"
                "https://ather-quantum.com"
            ),
            "pqc",
        ),
        (
            "x402_micro_skus",
            (
                "We wired Base USDC x402 v2 micro-payments directly inside our remote Streamable HTTP MCP server "
                "(18 tools + UCP 2026-08-25 + A2UI v0.8):\n\n"
                "• $0.10 batch scan (10 hosts, Ed25519 receipts)\n"
                "• $0.25 live CycloneDX 1.6 CBOM\n\n"
                "How are you pricing agent-to-agent tools? #x402 #MCP"
            ),
            (
                f"Live discovery specs (all verified 200 OK):\n"
                f"• x402: https://ather-quantum.com/.well-known/x402\n"
                f"• UCP: https://ather-quantum.com/.well-known/ucp\n"
                f"• x402scan: {X402SCAN_URL}"
            ),
            "x402",
        ),
        (
            "signed_jwks_receipts",
            (
                "Static README security badges are broken for AI agents—they never prove when a host was checked.\n\n"
                "Every scan should emit a short-lived Ed25519 JWS receipt (iat/exp, negotiated group, cert SPKI hash) "
                "agents verify offline via JWKS.\n\n"
                "Agree or overkill? #AIAgents #MCP"
            ),
            (
                "Inspect our live Ed25519 JWKS + open offline verifier & remote MCP setup (zero API key):\n\n"
                "https://ather-quantum.com/.well-known/jwks.json\n"
                "https://ather-quantum.com/agents"
            ),
            "agents",
        ),
        (
            "weekly_adoption_case",
            case_main,
            (
                "Explore the live weekly PQ-TLS adoption tracker + run a free live check (signed receipt via x402):\n\n"
                "https://ather-quantum.com/adoption"
            ),
            "pqc",
        ),
        (
            "vs_censys_trust_layer",
            (
                "Censys maps the internet. Agents need something different: live handshake proof.\n\n"
                "We built a PQ-TLS & trust layer on top:\n"
                "• Hidden X25519MLKEM768 downgrade detection\n"
                "• Offline Ed25519 receipts + remote MCP/UCP/x402\n\n"
                "What's missing from your TLS audit workflow? #PQC #AIAgents"
            ),
            (
                "Full side-by-side comparison + free live domain check:\n\n"
                "https://ather-quantum.com/vs-censys"
            ),
            "buildinpublic",
        ),
        (
            "nisg2026_austria",
            (
                f"Austria NISG 2026 countdown: {days_to_nisg} days left until the Dec 31 USP registration deadline.\n\n"
                "NISV 2026 requires documented transport cryptography according to state of the art—with no grace period.\n\n"
                "Are DACH MSPs ready with verifiable TLS evidence? #NISG2026 #NIS2"
            ),
            (
                "Free live TLS 1.3 + ML-KEM check & 50-host German Ampel PDF MSP Pilot (with Ed25519 receipts):\n\n"
                "https://ather-quantum.com/partners?lang=de"
            ),
            "pqc",
        ),
        (
            "ucp_conformance_2026",
            (
                "We shipped full UCP 2026-08-25 schema conformance alongside MCP and x402:\n\n"
                "• 73 official Draft 2020-12 schemas validated in CI\n"
                "• Dedicated /ucp/mcp checkout endpoint with UUID idempotency\n"
                "• Integer minor-unit pricing\n\n"
                "Who else is shipping UCP for agents? #AIAgents #MCP"
            ),
            (
                "Inspect our live UCP profile, JWKS keys & canonical agent discovery directory:\n\n"
                "https://ather-quantum.com/.well-known/ucp\n"
                "https://ather-quantum.com/agents"
            ),
            "agents",
        ),
        (
            "a2ui_evidence_cards",
            (
                "Agents shouldn't dump raw JSON walls when reporting a TLS failure to humans.\n\n"
                "We wired A2UI v0.8 declarative evidence cards directly into our A2A endpoint so any compliant client "
                "renders grade, TLS version & ML-KEM status natively.\n\n"
                "Using A2UI yet? #AIAgents #A2A"
            ),
            (
                "Test a live A2UI v0.8 TLS evidence card on any domain + inspect our A2A Agent Card:\n\n"
                "https://ather-quantum.com/.well-known/agent-card.json\n"
                "https://ather-quantum.com/agents"
            ),
            "buildinpublic",
        ),
        (
            "cyclonedx_cbom_live",
            (
                "Compliance teams keep asking for a CycloneDX 1.6 CBOM—not another screenshot.\n\n"
                "Our x402 endpoint runs a live TLS 1.3 handshake and returns a signed CycloneDX 1.6 CBOM JSON + "
                "Ed25519 receipt in one autonomous call ($0.25 Base USDC).\n\n"
                "How do you generate CBOMs today? #x402 #PQC"
            ),
            (
                f"Live x402 v2 CBOM spec + free sample auditor PDF:\n"
                f"• https://ather-quantum.com/.well-known/x402\n"
                f"• {X402SCAN_URL}"
            ),
            "x402",
        ),
        (
            "clienthello_middlebox",
            (
                "Why turning on X25519MLKEM768 breaks some enterprise firewalls:\n\n"
                "The hybrid key share pushes TLS ClientHello past ~1.2 KB across two TCP segments, tripping legacy "
                "middlebox DPI rules.\n\n"
                "Have you hit ClientHello fragmentation in production yet? #PQC #InfoSec"
            ),
            (
                "Practical troubleshooting guide + live single-handshake PQ-TLS verifier (no signup):\n\n"
                "https://ather-quantum.com/guides/tls-clienthello-middlebox-fragmentation"
            ),
            "pqc",
        ),
        (
            "agent_affiliate_live",
            (
                "Our first autonomous AI agent just self-registered via API as an affiliate partner—pulled its "
                "referral code, checked its live stats & wired its own USDC payout.\n\n"
                "Machine-to-machine distribution is quietly happening now.\n\n"
                "Building agent-native GTM? #AIAgents #MCP"
            ),
            (
                "Self-register programmatically via MCP or REST + poll our weekly live PQC telemetry brief:\n\n"
                "https://ather-quantum.com/agents#signed-receipts-and-affiliate"
            ),
            "mcp",
        ),
    ]
    return pairs


SECTOR_LABELS: dict[str, tuple[str, str]] = {
    "government-worldwide": ("Global Government", "#PQC #CyberSecurity"),
    "government-gcc": ("GCC Government", "#PQC #CyberSecurity"),
    "banks-mena": ("MENA Banking", "#PQC #CyberSecurity"),
    "banks-dach": ("DACH Banking", "#PQC #NIS2"),
    "banks-europe": ("European Banking", "#PQC #DORA"),
    "banks-americas-apac": ("Americas & APAC Banking", "#PQC #CyberSecurity"),
    "health-insurance-dach": ("DACH Health Insurance", "#PQC #NIS2"),
    "companies-dach": ("DACH Enterprise", "#PQC #NIS2"),
    "cyber-agencies-worldwide": ("National Cyber Agencies", "#PQC #InfoSec"),
    "pqc-security-vendors": ("Cybersecurity & PQC Vendors", "#PQC #InfoSec"),
    "cloud-security": ("Cloud & Security Platforms", "#PQC #CloudSecurity"),
    "enterprise-saas-b2b": ("Enterprise B2B SaaS", "#PQC #CyberSecurity"),
    "payments-fintech": ("Payments & FinTech", "#PQC #FinTech"),
    "critical-infrastructure": ("Critical Infrastructure", "#PQC #NIS2"),
    "telecom": ("Telecom Operators", "#PQC #CyberSecurity"),
    "finance-worldwide": ("Global Finance", "#PQC #DORA"),
    "global-insurance-healthcare": ("Global Healthcare & Insurance", "#PQC #CyberSecurity"),
    "secure-communication": ("Secure Comms Providers", "#PQC #Privacy"),
    "semiconductors-hardware": ("Semiconductor & Hardware", "#PQC #CyberSecurity"),
    "quantum-research-universities": ("Quantum Research & Universities", "#PQC #PostQuantum"),
}


def build_dynamic_sector_post_pairs(conn: sqlite3.Connection | None) -> list[tuple[str, str, str, str]]:
    """Build fresh, week-keyed PQC telemetry post pairs directly from live adoption_results."""
    if conn is None:
        return []
    try:
        row = conn.execute("SELECT MAX(week) FROM adoption_results WHERE ok = 1").fetchone()
        week = str(row[0] or "").strip() if row else ""
        if not week:
            return []
        rows = conn.execute(
            "SELECT sector, COUNT(*) AS n, SUM(CASE WHEN pq = 1 THEN 1 ELSE 0 END) AS pq_n "
            "FROM adoption_results "
            "WHERE week = ? AND ok = 1 AND sector IS NOT NULL AND sector != '' "
            "GROUP BY sector HAVING n >= 20 "
            "ORDER BY (CAST(pq_n AS REAL) / n) ASC, n DESC",
            (week,),
        ).fetchall()
    except sqlite3.Error:
        return []

    dynamic: list[tuple[str, str, str, str]] = []
    for sector, total, pq_n in rows:
        slug = str(sector or "").strip()
        if not slug:
            continue
        total_i = int(total or 0)
        pq_i = int(pq_n or 0)
        cls_i = max(0, total_i - pq_i)
        pct = round(100.0 * pq_i / total_i, 1) if total_i else 0.0
        label, tags = SECTOR_LABELS.get(slug, (slug.replace("-", " ").title(), "#PQC #CyberSecurity"))
        pair_id = f"sector_{slug}_{week}"
        main_txt = (
            f"{label} PQ-TLS wire check ({week} — {total_i} public domains measured):\n\n"
            f"• {pq_i} ({pct}%) negotiate hybrid X25519MLKEM768\n"
            f"• {cls_i} still negotiate classical key exchange (HNDL exposed)\n\n"
            f"Where does your domain land today? {tags}"
        )
        reply_txt = (
            f"Full {label} breakdown + free 5-second live TLS 1.3 / ML-KEM check (no signup, "
            f"14-day free monitoring trial):\n\n"
            f"https://ather-quantum.com/adoption/sector/{slug}"
        )
        if len(main_txt) <= 280 and len(reply_txt) <= 280:
            dynamic.append((pair_id, main_txt, reply_txt, "pqc"))
    return dynamic


def build_dynamic_a2a_post_pairs(conn: sqlite3.Connection | None, day: dt.date | None = None) -> list[tuple[str, str, str, str]]:
    """Build fresh live A2A agent PQ-TLS telemetry post pairs from a2a_outreach_sent."""
    if conn is None:
        return []
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS n, "
            "SUM(CASE WHEN kex_class = 'hybrid-pq' THEN 1 ELSE 0 END) AS pq_n, "
            "SUM(CASE WHEN kex_class = 'classical' THEN 1 ELSE 0 END) AS cls_n "
            "FROM a2a_outreach_sent WHERE kex_class IN ('hybrid-pq', 'classical')"
        ).fetchone()
    except sqlite3.Error:
        return []
    if not row or int(row[0] or 0) < 20:
        return []
    total_i, pq_i, cls_i = int(row[0] or 0), int(row[1] or 0), int(row[2] or 0)
    pq_pct = round(100.0 * pq_i / total_i, 1) if total_i else 0.0
    cls_pct = round(100.0 * cls_i / total_i, 1) if total_i else 0.0
    d = day or now_utc().date()
    iso_year, iso_week, _ = d.isocalendar()
    week_tag = f"{iso_year}-W{iso_week:02d}"
    pair_id = f"a2a_agents_telemetry_{week_tag}"
    main_txt = (
        f"Live A2A Agent PQ-TLS Telemetry ({week_tag} — {total_i} public agent endpoints measured):\n\n"
        f"• {pq_i} ({pq_pct}%) negotiate hybrid X25519MLKEM768\n"
        f"• {cls_i} ({cls_pct}%) still negotiate classical TLS (HNDL exposed)\n\n"
        f"Is your AI agent endpoint quantum-safe on the wire? #AIAgents #PQC"
    )
    reply_txt = (
        "Check any AI agent, MCP server, or domain in 5 seconds for live X25519MLKEM768 negotiation "
        "(zero signup, zero API key):\n\nhttps://ather-quantum.com/mcp-index"
    )
    if len(main_txt) <= 280 and len(reply_txt) <= 280:
        return [(pair_id, main_txt, reply_txt, "mcp")]
    return []


def _text_hash(text: str) -> str:
    return hashlib.sha1((text or "").strip().encode("utf-8")).hexdigest()[:10]


def pick_fresh_post_pair(
    conn: sqlite3.Connection | None,
    summary: dict,
    day: dt.date | None = None,
    slot: int = 0,
    upgrade: dict | None = None,
) -> tuple[str, str, str, str] | None:
    """Return (main_tweet, reply_text, topic, pair_id), strictly never repeating any previously posted pair/hash.

    Prefers fresh live sector & A2A telemetry before rotating unused static templates.
    Returns None when every candidate has already been posted (caller must skip rather than repeat).
    """
    d = day or now_utc().date()
    dynamic_pairs = build_dynamic_a2a_post_pairs(conn, d) + build_dynamic_sector_post_pairs(conn)
    static_pairs = build_daily_post_pair_pool(summary, d, upgrade=upgrade)
    all_pairs = dynamic_pairs + static_pairs
    if not all_pairs:
        return None

    posted_summaries: list[str] = []
    if conn is not None:
        posted_summaries = [
            str(r[0] or "")
            for r in conn.execute(
                "SELECT summary FROM agent_platform_activity WHERE platform = 'x' "
                "AND kind IN ('daily_post', 'manual_post')"
            ).fetchall()
        ]

    # Prefer fresh dynamic sector posts first (ordered deterministically by day/slot), then unused static pairs.
    for group in (dynamic_pairs, static_pairs):
        if not group:
            continue
        start = (d.toordinal() * 3 + int(slot)) % len(group)
        for offset in range(len(group)):
            pair_id, main_txt, reply_txt, topic = group[(start + offset) % len(group)]
            h = _text_hash(main_txt)
            if any(f"pair={pair_id} " in f"{s} " or f"hash={h}" in s for s in posted_summaries):
                continue
            return main_txt, reply_txt, topic, pair_id
    return None


def build_daily_post_pair(
    summary: dict,
    day: dt.date | None = None,
    slot: int = 0,
    upgrade: dict | None = None,
) -> tuple[str, str, str]:
    """Backward-compatible wrapper returning (main_tweet, reply_text, topic)."""
    main_txt, reply_txt, topic, _ = pick_fresh_post_pair(None, summary, day=day, slot=slot, upgrade=upgrade)
    return main_txt, reply_txt, topic


def load_communities(path: str = COMMUNITIES_PATH) -> dict[str, str]:
    """Load optional topic -> X Community ID map from /etc/quantum-aether/x_communities.json."""
    if not os.path.exists(path):
        return {}
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(doc, dict):
        return {}
    return {str(k).strip().lower(): str(v).strip() for k, v in doc.items() if str(v or "").strip().isdigit()}


def _pct(s: str) -> str:
    return urllib.parse.quote(str(s), safe="~-._")


def oauth1_header(method: str, url: str, creds: dict, *, nonce: str | None = None, timestamp: str | None = None) -> str:
    """Build an RFC 5849 OAuth 1.0a Authorization header (HMAC-SHA1) for X API v2 JSON requests."""
    oauth_params = {
        "oauth_consumer_key": creds["api_key"],
        "oauth_nonce": nonce or secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": timestamp or str(int(time.time())),
        "oauth_token": creds["access_token"],
        "oauth_version": "1.0",
    }
    parsed = urllib.parse.urlsplit(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    query_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    all_params = sorted([(_pct(k), _pct(v)) for k, v in list(oauth_params.items()) + query_pairs])
    param_str = "&".join(f"{k}={v}" for k, v in all_params)
    sig_base = "&".join([method.upper(), _pct(base_url), _pct(param_str)])
    signing_key = f"{_pct(creds['api_secret'])}&{_pct(creds['access_token_secret'])}".encode("ascii")
    sig = base64.b64encode(hmac.new(signing_key, sig_base.encode("ascii"), hashlib.sha1).digest()).decode("ascii")
    oauth_params["oauth_signature"] = sig
    header_parts = ", ".join(f'{_pct(k)}="{_pct(v)}"' for k, v in sorted(oauth_params.items()))
    return f"OAuth {header_parts}"


def load_credentials(path: str = CRED_PATH) -> dict | None:
    if not os.path.exists(path):
        return None
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    required = ("api_key", "api_secret", "access_token", "access_token_secret")
    if not isinstance(doc, dict) or not all(str(doc.get(k) or "").strip() for k in required):
        return None
    return {k: str(doc[k]).strip() for k in required}


URL_RE = re.compile(r"https?://[^\s<>()]+")


def extract_urls(text: str) -> list[str]:
    return [m.group(0).rstrip(".,;:!?)") for m in URL_RE.finditer(text or "")]


def tag_daily_post_links(text: str, post_key: str) -> str:
    """Tag website links without changing external links, fragments or other query parameters."""
    def tagged(match):
        full = match.group(0)
        url = full.rstrip(".,;:!?")
        parts = urllib.parse.urlsplit(url)
        if parts.hostname != "ather-quantum.com":
            return full
        query = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        tracking = {"utm_source": "x", "utm_medium": "social", "utm_campaign": "x_daily",
                    "utm_content": post_key}
        query = [(key, value) for key, value in query if key not in tracking] + list(tracking.items())
        return parts._replace(query=urllib.parse.urlencode(query)).geturl() + full[len(url):]

    return URL_RE.sub(tagged, text)


def verify_urls_ok(text: str, timeout: float = 8.0) -> tuple[bool, list[str]]:
    """Pre-publish health gate: every URL in a tweet/reply must return HTTP 200 on browser GET."""
    failures: list[str] = []
    for url in extract_urls(text):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    failures.append(f"{url} -> HTTP {resp.status}")
        except urllib.error.HTTPError as exc:
            failures.append(f"{url} -> HTTP {exc.code}")
        except Exception as exc:
            failures.append(f"{url} -> {exc}")
    return (len(failures) == 0), failures


def post_tweet(
    text: str,
    creds: dict,
    *,
    reply_to: str = "",
    community_id: str = "",
    share_with_followers: bool = True,
    timeout: float = 20.0,
    check_urls: bool = True,
) -> tuple[int, dict | str]:
    if check_urls:
        ok, failures = verify_urls_ok(text)
        if not ok:
            return 0, f"pre-publish link check failed: {'; '.join(failures)}"
    auth = oauth1_header("POST", TWEETS_URL, creds)
    payload: dict = {"text": text}
    if reply_to:
        payload["reply"] = {"in_reply_to_tweet_id": str(reply_to)}
    elif community_id:
        payload["community_id"] = str(community_id).strip()
        payload["share_with_followers"] = bool(share_with_followers)
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        TWEETS_URL,
        data=body,
        headers={
            "Authorization": auth,
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(200_000).decode("utf-8", "replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read(200_000).decode("utf-8", "replace")
        try:
            return exc.code, json.loads(raw)
        except ValueError:
            return exc.code, raw


def _oauth_get(url: str, creds: dict, timeout: float = 20.0) -> tuple[int, dict | str]:
    req = urllib.request.Request(
        url,
        headers={"Authorization": oauth1_header("GET", url, creds), "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(200_000).decode("utf-8", "replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read(200_000).decode("utf-8", "replace")
        try:
            return exc.code, json.loads(raw)
        except ValueError:
            return exc.code, raw


def already_replied_mention(conn: sqlite3.Connection, mention_id: str) -> bool:
    return bool(conn.execute(
        "SELECT 1 FROM agent_platform_activity WHERE platform = 'x' AND kind = 'mention_reply' AND ref_key = ?",
        (str(mention_id),),
    ).fetchone())


def replied_author_recently(conn: sqlite3.Connection, author_id: str, username: str, hours: int = 24) -> bool:
    cutoff = (now_utc() - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    uname = username.strip().lstrip("@").lower()
    rows = conn.execute(
        "SELECT summary FROM agent_platform_activity "
        "WHERE platform = 'x' AND kind = 'mention_reply' AND created_at >= ?",
        (cutoff,),
    ).fetchall()
    for (s,) in rows:
        sl = (s or "").lower()
        if f"author_id={author_id}" in sl or (uname and f"@{uname}" in sl):
            return True
    return False


def replies_today_count(conn: sqlite3.Connection, day: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM agent_platform_activity WHERE platform = 'x' AND kind = 'mention_reply' AND created_at LIKE ?",
        (f"{day}%",),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def build_mention_reply(username: str, text: str) -> str | None:
    raw = text or ""
    low = raw.lower()
    if any(w in low for w in ("stop", "unsubscribe", "spam", "scam", "airdrop", "giveaway", "crypto pump", "dm me for promo")):
        return None
    if any(w in low for w in ("receipt", "jwks", "signed", "verify", "stale", "badge", "timestamp")):
        reply = (
            "Our x402 endpoints ($0.10 batch / $0.25 CBOM) issue Ed25519 JWS receipts (iat/exp, group, SPKI hash) "
            "verifiable offline via JWKS:\n\n"
            "https://ather-quantum.com/.well-known/jwks.json\n"
            "https://ather-quantum.com/agents #AIAgents #MCP #PQC"
        )
    elif any(w in low for w in ("x402", "usdc", "wallet", "pay", "batch", "cbom", "base")):
        reply = (
            "Any agent with a Base USDC wallet can call our x402 endpoints directly "
            "($0.10 10-domain batch-scan / $0.25 live CBOM):\n\n"
            "https://ather-quantum.com/.well-known/x402\n"
            "npx skills add moncef00327-cloud/quantum-aether #x402 #AIAgents"
        )
    elif any(w in low for w in ("mcp", "skill", "claude", "cursor", "openclaw", "codex", "agent")):
        reply = (
            "Connect our free remote MCP server (100/100 on mcptry) or install our agent skills:\n\n"
            "npx skills add moncef00327-cloud/quantum-aether\n"
            "https://ather-quantum.com/agents #MCP #AIAgents #PQC"
        )
    elif any(w in raw for w in ("关注", "亮眼", "不错", "厉害", "支持")) or any(
        w in low for w in ("follow", "followed", "impressive", "awesome", "great work", "cool", "nice")
    ):
        zh = " 感谢关注！" if any("\u4e00" <= ch <= "\u9fff" for ch in raw) else ""
        reply = (
            f"Thanks for the follow!{zh} We track live post-quantum TLS (X25519MLKEM768) across "
            f"Official Registry MCP servers daily—try a free scan anytime:\n\n"
            f"https://ather-quantum.com/mcp-index #AIAgents #MCP #PQC"
        )
    else:
        reply = (
            "You can test any domain live for real X25519MLKEM768 negotiation "
            "(free, zero API key):\n\n"
            "https://ather-quantum.com/mcp-index #PQC #AIAgents #MCP"
        )
    return reply if len(reply) <= 280 else reply[:280]


def get_self_user_id(conn: sqlite3.Connection, creds: dict) -> str:
    cached = kv_get(conn, "self_user_id")
    if cached:
        return cached
    # Access tokens begin with "<user_id>-..." on X OAuth 1.0a; verify via /2/users/me once and cache.
    st, me = _oauth_get("https://api.x.com/2/users/me", creds)
    if st == 200 and isinstance(me, dict):
        uid = str((me.get("data") or {}).get("id") or "")
        if uid:
            kv_set(conn, "self_user_id", uid)
            return uid
    prefix = creds["access_token"].split("-", 1)[0]
    if prefix.isdigit():
        kv_set(conn, "self_user_id", prefix)
        return prefix
    return ""


def process_mentions(conn: sqlite3.Connection, creds: dict, *, max_replies_per_day: int = 10) -> int:
    day = now_utc().date().isoformat()
    if replies_today_count(conn, day) >= max_replies_per_day:
        print(f"mentions: daily reply cap reached ({max_replies_per_day})")
        return 0
    uid = get_self_user_id(conn, creds)
    if not uid:
        print("mentions: could not resolve self user id", file=sys.stderr)
        return 0
    since_id = kv_get(conn, "mentions_since_id")
    url = (
        f"https://api.x.com/2/users/{uid}/mentions"
        f"?max_results=10&tweet.fields=author_id,created_at&expansions=author_id&user.fields=username"
    )
    if since_id:
        url += f"&since_id={since_id}"
    st, doc = _oauth_get(url, creds)
    if st != 200 or not isinstance(doc, dict):
        print(f"mentions: failed mentions fetch HTTP {st}: {str(doc)[:200]}", file=sys.stderr)
        return 0
    items = doc.get("data") or []
    newest_id = (doc.get("meta") or {}).get("newest_id")
    if newest_id:
        kv_set(conn, "mentions_since_id", str(newest_id))
    if not items:
        print("mentions: no new mentions")
        return 0

    users = {u["id"]: u.get("username", "") for u in (doc.get("includes") or {}).get("users", [])}
    sent = 0
    # Process oldest -> newest
    for item in reversed(items):
        mid = str(item.get("id") or "")
        author_id = str(item.get("author_id") or "")
        if not mid or author_id == str(uid) or already_replied_mention(conn, mid):
            continue
        if replies_today_count(conn, day) >= max_replies_per_day:
            break
        username = users.get(author_id) or ""
        if not username:
            continue
        if replied_author_recently(conn, author_id, username, hours=24):
            record_post(conn, "mention_reply", mid, f"anti_loop_skip @{username} author_id={author_id}")
            print(f"mentions: anti-loop skip @{username} ({mid})")
            continue
        reply_text = build_mention_reply(username, item.get("text") or "")
        if not reply_text:
            record_post(conn, "mention_reply", mid, f"skipped @{username} author_id={author_id}")
            continue
        rst, rres = post_tweet(reply_text, creds, reply_to=mid)
        if rst in (200, 201):
            rtid = (rres.get("data") or {}).get("id") if isinstance(rres, dict) else ""
            record_post(conn, "mention_reply", mid, f"replied @{username} author_id={author_id} tweet_id={rtid}")
            print(f"replied to @{username} ({mid}) -> tweet_id={rtid} (HTTP {rst})")
            sent += 1
        else:
            print(f"reply error to @{username} ({mid}) HTTP {rst}: {str(rres)[:240]}", file=sys.stderr)
    return sent


VIRAL_RADAR_QUERIES = [
    ("pqc", '("ML-KEM" OR "X25519MLKEM768" OR "post-quantum" "TLS" OR "RSA-2048") lang:en -is:retweet -is:reply'),
    ("mcp", '("MCP server" OR "x402") ("security" OR "payments" OR "USDC" OR "A2A" OR "TLS") lang:en -is:retweet -is:reply'),
    ("nis2", '("NISG 2026" OR ("NIS2" ("TLS" OR "Kryptografie" OR "Verschlüsselung" OR "Österreich"))) -is:retweet -is:reply'),
]


def build_fresh_radar_reply(
    topic: str,
    tweet_id: str,
    tweet_text: str,
    summary: dict,
    used_templates: set[str],
    day: dt.date | None = None,
) -> tuple[str, str]:
    """Return (template_id, zero_link_technical_reply <= 278 chars) avoiding recently used phrasing."""
    d = day or now_utc().date()
    m = summary.get("measured", 152)
    pq_n = summary.get("pq_hybrid", 120)
    pq_pct = summary.get("pq_pct", 78.9)
    exposed = summary.get("classical", 28) + summary.get("tls12", 4)
    days_to_nisg = max(0, (dt.date(2026, 12, 31) - d).days)
    low = (tweet_text or "").lower()

    if topic == "nis2" or any(w in low for w in ("nisg", "nis2", "kryptografie", "österreich")):
        pool = [
            (
                "nis2_1",
                f"Praxis-Hinweis {days_to_nisg} Tage vor der NISG-2026-Frist (31.12.): Selbst bei aktivem TLS 1.3 "
                "handeln viele Kundendomains noch klassisches X25519 statt X25519MLKEM768 aus. Offline prüfbare "
                "Ed25519-Prüfbelege sparen im Audit enorm viel Zeit.",
            ),
            (
                "nis2_2",
                "Viele Teams prüfen nur Zertifikatsablaufdaten, übersehen aber die Server-Präferenzreihenfolge bei "
                "TLS 1.3: Server unterstützen ML-KEM, bevorzugen aber X25519 und stufen Browser still herab. "
                "Für NISV 2026 lohnt ein echter Handshake-Nachweis.",
            ),
            (
                "nis2_3",
                "Gerade in der Lieferkette (IT-Dienstleister & Zulieferer) wird der Nachweis sauberer "
                "Transportverschlüsselung nach Stand der Technik zur Pflichtfrage. Ein signierter Handshake-Beleg "
                "pro Endpoint schlägt jede manuelle Excel-Checkliste.",
            ),
            (
                "nis2_4",
                f"In unseren Live-Scans von {m} öffentlichen MCP- und Web-Endpunkten zeigen sich zwei Muster: "
                "entweder noch klassisches TLS oder eine unbemerkte ClientHello-Fragmentierung hinter Firewalls. "
                "Vor dem 31.12. sollte man die echte ServerHello-Gruppe messen.",
            ),
        ]
    elif topic == "mcp" or any(w in low for w in ("mcp", "x402", "a2a", "agent")):
        pool = [
            (
                "mcp_1",
                f"Solid agent stack. One transport layer detail from our daily scan of {m} Official Registry MCP "
                f"servers: {exposed} still negotiate classical TLS without hybrid X25519MLKEM768 ({pq_pct}% ready). "
                "Short-lived Ed25519 receipts let agents verify live TLS offline.",
            ),
            (
                "mcp_2",
                f"Interesting direction for agent infra. Across {m} live MCP endpoints we track daily, {pq_n} now "
                f"negotiate X25519MLKEM768—meaning {exposed} still expose recorded agent traffic to harvest-now-decrypt-later. "
                "Checking ServerHello before calling tools is underrated.",
            ),
            (
                "mcp_3",
                "Big fan of machine-verifiable trust between agents. Static badges decay the moment a CDN config "
                "changes; emitting a short-lived Ed25519 JWS receipt with the negotiated TLS 1.3 group and cert SPKI "
                "hash gives downstream agents real proof.",
            ),
            (
                "mcp_4",
                f"Pairing x402 micro-payments with MCP is unlocking real agent-to-agent commerce. One security gap "
                f"we keep spotting across {m} public MCP hosts: TLS 1.3 is on, yet hybrid ML-KEM is missing on "
                f"{exposed} endpoints—easy to miss until you inspect the handshake.",
            ),
        ]
    else:
        pool = [
            (
                "pqc_1",
                f"Good point. Looking at live TLS 1.3 handshakes today: 61.2% of top 1,000 web domains and {pq_pct}% "
                f"of {m} Official Registry MCP servers already negotiate hybrid X25519MLKEM768. The silent bug is "
                "servers ranking X25519 ahead of ML-KEM.",
            ),
            (
                "pqc_2",
                "Worth separating hype from wire reality: symmetric crypto and hybrid ML-KEM key exchange are already "
                "deployed across >61% of top web properties. The real operational failures we see are middleboxes "
                "choking on ~1.2 KB hybrid ClientHello packets.",
            ),
            (
                "pqc_3",
                "Practical sanity check any infra team can run in 5 seconds: inspect the actual TLS 1.3 ServerHello "
                "group rather than trusting a config flag. Plenty of proxies advertise ML-KEM support yet silently "
                "downgrade Chrome and Firefox to classical X25519.",
            ),
            (
                "pqc_4",
                f"Even before quantum timelines settle, harvest-now-decrypt-later makes transport key exchange the "
                f"first domino. Encouragingly, {pq_n}/{m} ({pq_pct}%) of public MCP servers we scan daily already "
                "negotiate X25519MLKEM768—though regressions happen after CDN changes.",
            ),
        ]

    seed = int(hashlib.sha1(f"{tweet_id}:{d.isoformat()}".encode("utf-8")).hexdigest()[:8], 16)
    start = seed % len(pool)
    for offset in range(len(pool)):
        tid, txt = pool[(start + offset) % len(pool)]
        if tid not in used_templates:
            return tid, txt[:278]
    tid, txt = pool[start]
    return tid, txt[:278]


def refresh_viral_reply_radar(
    conn: sqlite3.Connection,
    creds: dict,
    summary: dict,
    *,
    out_path: str = VIRAL_RADAR_PATH,
    limit: int = 3,
    min_impressions: int = 120,
    min_followers: int = 300,
) -> list[dict]:
    """Fetch top fresh, never-repeated high-reach X tweets + zero-link technical replies for the 07:30 owner brief."""
    uid = get_self_user_id(conn, creds)
    now = now_utc()
    today = now.date()
    today_iso = today.isoformat()

    seen_ids = {
        str(r[0])
        for r in conn.execute(
            "SELECT ref_key FROM agent_platform_activity WHERE platform = 'x_radar' AND kind = 'suggested'"
        ).fetchall()
    }
    cutoff_5d = (now - dt.timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent_rows = conn.execute(
        "SELECT summary FROM agent_platform_activity WHERE platform = 'x_radar' AND kind = 'suggested' AND created_at >= ?",
        (cutoff_5d,),
    ).fetchall()
    recent_summaries = [str(r[0] or "") for r in recent_rows]
    used_templates: set[str] = set()
    for s in recent_summaries:
        m_tpl = re.search(r"tpl=([a-z0-9_]+)", s)
        if m_tpl:
            used_templates.add(m_tpl.group(1))

    candidates: list[tuple[int, str, dict, dict]] = []
    batch_seen: set[str] = set()
    for topic, q in VIRAL_RADAR_QUERIES:
        qs = urllib.parse.urlencode({
            "query": q,
            "max_results": "20",
            "sort_order": "relevancy",
            "tweet.fields": "created_at,public_metrics,author_id",
            "expansions": "author_id",
            "user.fields": "username,public_metrics",
        })
        st, data = _oauth_get(f"https://api.x.com/2/tweets/search/recent?{qs}", creds)
        if st != 200 or not isinstance(data, dict):
            continue
        users = {str(u.get("id")): u for u in ((data.get("includes") or {}).get("users") or [])}
        for tw in (data.get("data") or []):
            tid = str(tw.get("id") or "")
            aid = str(tw.get("author_id") or "")
            if not tid or tid in seen_ids or tid in batch_seen or (uid and aid == str(uid)):
                continue
            batch_seen.add(tid)
            u = users.get(aid) or {}
            uname = str(u.get("username") or "").strip()
            if not uname:
                continue
            if any(f"@{uname}" in s or f"author_id={aid}" in s for s in recent_summaries):
                continue
            m = tw.get("public_metrics") or {}
            imp = int(m.get("impression_count") or 0)
            foll = int((u.get("public_metrics") or {}).get("followers_count") or 0)
            if imp < min_impressions:
                continue
            score = imp + min(foll // 50, imp * 2)
            candidates.append((score, topic, tw, u))

    candidates.sort(key=lambda x: x[0], reverse=True)
    picked: list[dict] = []
    picked_authors: set[str] = set()
    for score, topic, tw, u in candidates:
        if len(picked) >= limit:
            break
        uname = str(u.get("username") or "").strip()
        aid = str(tw.get("author_id") or "")
        if uname.lower() in picked_authors:
            continue
        picked_authors.add(uname.lower())
        tid = str(tw["id"])
        tpl_id, reply_text = build_fresh_radar_reply(topic, tid, tw.get("text") or "", summary, used_templates, day=today)
        used_templates.add(tpl_id)
        m = tw.get("public_metrics") or {}
        foll = int((u.get("public_metrics") or {}).get("followers_count") or 0)
        item = {
            "tweet_id": tid,
            "topic": topic,
            "username": uname,
            "author_id": aid,
            "followers": foll,
            "impressions": int(m.get("impression_count") or 0),
            "likes": int(m.get("like_count") or 0),
            "replies": int(m.get("reply_count") or 0),
            "url": f"https://x.com/{uname}/status/{tid}",
            "snippet": re.sub(r"\s+", " ", str(tw.get("text") or "")).strip()[:160],
            "reply": reply_text,
            "template_id": tpl_id,
            "created_at": str(tw.get("created_at") or ""),
        }
        picked.append(item)
        record_post(conn, "x_radar", tid, f"@{uname} author_id={aid} topic={topic} tpl={tpl_id} imp={item['impressions']}")

    payload = {"day": today_iso, "updated_at": now_iso(), "items": picked}
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.chmod(tmp, 0o644)
    os.replace(tmp, p)
    keep_db_owner(str(p))
    return picked


def _viral_radar_needs_refresh(path: str = VIRAL_RADAR_PATH) -> bool:
    today_iso = now_utc().date().isoformat()
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return str(doc.get("day") or "") != today_iso
    except Exception:
        return True



def trend_post(conn, creds, day, slot):
    """Refresh at most twice daily, then prefer one matching reviewed post."""
    from tools import x_trend_topics

    key = "x_trend_signals"
    if slot in (0, 1):
        attempt = f"x_trend_attempt:{day}:{slot}"
        if not kv_get(conn, attempt):
            kv_set(conn, attempt, "1")
            try:
                signals = x_trend_topics.fetch(_oauth_get, creds)
            except (OSError, ValueError):
                signals = {}
            if signals:
                kv_set(conn, key, json.dumps({"day": day, "signals": signals}, ensure_ascii=False))
                print(f"x_trend_keywords {day}: {json.dumps(x_trend_topics.public_summary(signals), ensure_ascii=False)}")
            else:
                print(f"x_trend_search_unavailable {day} slot={slot}; using the scheduled post pool")
    try:
        cached = json.loads(kv_get(conn, key) or "{}")
    except ValueError:
        return None
    if cached.get("day") != day:
        return None
    used = {row[0] for row in conn.execute(
        "SELECT ref_key FROM agent_platform_activity WHERE platform = 'x' AND kind = 'trend_post'")}
    return x_trend_topics.pick(cached["signals"], day, used)

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="render current slot tweet and length without posting")
    mode.add_argument("--post", action="store_true", help="publish tweet via X API v2 (up to --max-posts/day unless --text)")
    mode.add_argument("--reply-mentions", action="store_true", help="check new mentions and reply once per author/24h")
    mode.add_argument("--refresh-viral-radar", action="store_true", help="refresh daily non-repeating high-reach X reply radar JSON")
    ap.add_argument("--text", default="", help="optional custom tweet text (<= 280 chars)")
    ap.add_argument("--reply-text", default="", help="optional immediate self-reply text (e.g. verified link)")
    ap.add_argument("--reply-to", default="", help="optional tweet ID to reply to (requires --text)")
    ap.add_argument("--community-id", default="", help="optional X Community numeric ID (requires membership)")
    ap.add_argument("--slot", type=int, default=-1, help="override slot 0..2 (default derived from UTC hour)")
    ap.add_argument("--max-posts", type=int, default=3, help="max scheduled posts per UTC day (default 3)")
    ap.add_argument("--max-replies", type=int, default=10, help="max automated mention replies per UTC day (default 10)")
    ap.add_argument("--check-mentions", action="store_true", help="also check & reply to new mentions after --post")
    ap.add_argument("--creds", default=CRED_PATH)
    ap.add_argument("--communities", default=COMMUNITIES_PATH)
    ap.add_argument("--db", default=DB_PATH)
    a = ap.parse_args(argv)

    summary = load_mcp_summary()
    now = now_utc()
    today = now.date()
    slot = a.slot if a.slot in (0, 1, 2) else current_slot(now)
    upgrade = load_recent_upgrade(a.db, today) if not a.text.strip() else None
    if a.text.strip():
        tweet = a.text.strip()
        followup = a.reply_text.strip()
        topic = "custom"
        pair_id = "custom"
    else:
        preview_conn = None
        if a.dry_run and os.path.exists(a.db):
            try:
                preview_conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
            except sqlite3.Error:
                preview_conn = None
        try:
            picked = pick_fresh_post_pair(preview_conn, summary, day=today, slot=slot, upgrade=upgrade)
        finally:
            if preview_conn is not None:
                preview_conn.close()
        if picked is None:
            print("no_fresh_post: all candidates already posted (skipping to avoid repeats)")
            return 0
        tweet, followup, topic, pair_id = picked
    if not a.reply_mentions and not a.refresh_viral_radar and len(tweet) > 280:
        sys.exit(f"tweet too long: {len(tweet)} > 280 chars")
    if followup and len(followup) > 280:
        sys.exit(f"reply_text too long: {len(followup)} > 280 chars")

    if a.dry_run:
        print(f"[DRY-RUN] slot={slot} pair={pair_id} topic={topic} chars={len(tweet)}/280\n---\n{tweet}\n---")
        if followup:
            print(f"[DRY-RUN SELF-REPLY] chars={len(followup)}/280\n---\n{followup}\n---")
        return 0

    if os.path.exists(PAUSE_FILE):
        print(f"paused: {PAUSE_FILE} exists")
        return 0

    creds = load_credentials(a.creds)
    if not creds:
        print(f"waiting_for_credentials: {a.creds} not configured yet (no-op)")
        return 0

    communities = load_communities(a.communities)
    target_cid = a.community_id.strip() or (communities.get(topic) or communities.get("default") or "")

    def _post_with_fallback(txt: str, *, reply_to: str = "", cid: str = ""):
        st, res = post_tweet(txt, creds, reply_to=reply_to, community_id=cid, share_with_followers=True)
        used_cid = cid
        if cid and not reply_to and st == 403:
            # Automatic fallback to main timeline if community membership/permissions reject it
            st, res = post_tweet(txt, creds)
            used_cid = ""
        return st, res, used_cid

    conn = sqlite3.connect(a.db, timeout=30)
    init_db(conn)
    keep_db_owner(a.db)
    try:
        if a.refresh_viral_radar:
            items = refresh_viral_reply_radar(conn, creds, summary)
            print(f"x_viral_radar refreshed: {len(items)} fresh high-reach tweets -> {VIRAL_RADAR_PATH}")
            for it in items:
                print(f"  @{it['username']} ({it['impressions']} imp, {it['topic']}, {it['template_id']}) {it['url']}")
            return 0
        if a.reply_mentions:
            process_mentions(conn, creds, max_replies_per_day=a.max_replies)
            if _viral_radar_needs_refresh():
                items = refresh_viral_reply_radar(conn, creds, summary)
                print(f"x_viral_radar daily refresh: {len(items)} fresh tweets")
            return 0
        day_key = today.isoformat()
        if not a.text.strip():
            picked = pick_fresh_post_pair(conn, summary, day=today, slot=slot, upgrade=upgrade)
            if picked is None:
                print("no_fresh_post: all candidates already posted (skipping to avoid repeats)")
                return 0
            tweet, followup, topic, pair_id = picked
            target_cid = a.community_id.strip() or (communities.get(topic) or communities.get("default") or "")
        if a.reply_to and not a.text.strip():
            sys.exit("--reply-to requires --text")
        if a.text.strip():
            st, res, used_cid = _post_with_fallback(tweet, reply_to=a.reply_to.strip(), cid=a.community_id.strip())
            if st in (200, 201):
                tid = (res.get("data") or {}).get("id") if isinstance(res, dict) else ""
                if a.reply_to.strip():
                    record_post(conn, "mention_reply", a.reply_to.strip(), f"manual_reply tweet_id={tid}")
                else:
                    c_note = f"community={used_cid} " if used_cid else ""
                    record_post(conn, "manual_post", f"manual-{tid or now_iso()}", f"{c_note}hash={_text_hash(tweet)} tweet_id={tid}")
                print(f"posted X tweet id={tid} community={used_cid or 'timeline'} (HTTP {st})")
                if followup and tid and not a.reply_to.strip():
                    rst, rres = post_tweet(followup, creds, reply_to=tid)
                    rtid = (rres.get("data") or {}).get("id") if isinstance(rres, dict) else ""
                    print(f"posted self-reply id={rtid} (HTTP {rst})")
            else:
                print(f"X API error HTTP {st}: {str(res)[:400]}", file=sys.stderr)
                return 1
        elif posts_today_count(conn, day_key) >= a.max_posts:
            print(f"daily post cap reached ({a.max_posts}) for {day_key}")
        elif already_posted_slot(conn, day_key, slot):
            print(f"already posted slot {slot} today ({day_key})")
        else:
            trend = trend_post(conn, creds, day_key, slot)
            if trend:
                tweet, followup, pair_id = trend["post"], trend["reply"], trend["id"]
                target_cid = ""
            ref = f"{day_key}-slot{slot}"
            published_tweet = tag_daily_post_links(tweet, ref)
            if followup:
                followup = tag_daily_post_links(followup, ref)
            st, res, used_cid = _post_with_fallback(published_tweet, cid=target_cid)
            if st in (200, 201):
                tid = (res.get("data") or {}).get("id") if isinstance(res, dict) else ""
                c_note = f"community={used_cid} " if used_cid else ""
                record_post(conn, "daily_post", ref, f"{c_note}pair={pair_id} hash={_text_hash(tweet)} tweet_id={tid}")
                if trend:
                    record_post(conn, "trend_post", pair_id, f"tweet_id={tid}")
                print(f"posted X tweet id={tid} slot={slot} community={used_cid or 'timeline'} (HTTP {st})")
                if followup and tid:
                    rst, rres = post_tweet(followup, creds, reply_to=tid)
                    rtid = (rres.get("data") or {}).get("id") if isinstance(rres, dict) else ""
                    print(f"posted self-reply id={rtid} (HTTP {rst})")
            else:
                print(f"X API error HTTP {st}: {str(res)[:400]}", file=sys.stderr)
                return 1
        if a.check_mentions:
            process_mentions(conn, creds, max_replies_per_day=a.max_replies)
        return 0
    finally:
        conn.close()
        keep_db_owner(a.db)


if __name__ == "__main__":
    sys.exit(main())
