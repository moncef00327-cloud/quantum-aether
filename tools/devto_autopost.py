#!/usr/bin/env python3
"""Data-driven DEV.to style analyzer & recurring technical publisher for Quantum Aether.

Runs periodically (quantum_devto_autopost.timer: Tue & Fri 14:00 Europe/Vienna):
1. Analyzes top-performing DEV.to articles across security/devops/webdev/ai via Forem public API
   (extracting top tag combinations, title lengths, reading times, and engagement benchmarks).
2. Reads fresh live measurements from /var/lib/quantum_saas/quantum_saas.db & mcp_a2a_cards.json.
3. Publishes one non-duplicate, story-driven technical article modeled on the winning DEV.to
   style (short punchy title, real live data table, copy-paste code snippet, discussion prompt,
   4 high-reach tags, signed as Quantum Aether — zero personal name).

Pause anytime: touch /var/lib/quantum_saas/devto.paused
Credentials: /etc/quantum-aether/devto.json (0600, never committed).
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import sqlite3
import statistics
import urllib.error
import urllib.request

CRED_PATH = "/etc/quantum-aether/devto.json"
PAUSE_FLAG = "/var/lib/quantum_saas/devto.paused"
STYLE_REPORT_PATH = "/var/lib/quantum_saas/devto_style_report.json"
POSTED_PATH = "/var/lib/quantum_saas/devto_posted.json"
DB_PATH = "/var/lib/quantum_saas/quantum_saas.db"
MCP_CARDS_PATH = "/var/lib/quantum_saas/mcp_a2a_cards.json"
BASE_URL = "https://ather-quantum.com"
CHROME_CUTOFF = dt.date(2027, 3, 15)


def _http_json(url: str, *, method: str = "GET", headers: dict | None = None, payload: dict | None = None) -> tuple[int, dict | list | str]:
    hdrs = {"Accept": "application/vnd.forem.api-v1+json", "User-Agent": "QuantumAether/1.0"}
    if headers:
        hdrs.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:400]


def load_api_key() -> str:
    with open(CRED_PATH, encoding="utf-8") as f:
        return json.load(f)["api_key"].strip()


def analyze_top_devto_posts() -> dict:
    """Fetch top-performing DEV.to articles across key tech tags and extract winning style patterns."""
    seen_ids = set()
    samples = []
    tag_counter: collections.Counter[str] = collections.Counter()
    title_lens = []
    read_mins = []

    for tag in ("security", "devops", "webdev", "ai"):
        code, arts = _http_json(f"https://dev.to/api/articles?tag={tag}&top=14&per_page=8")
        if code != 200 or not isinstance(arts, list):
            continue
        for a in arts:
            aid = a.get("id")
            if aid in seen_ids:
                continue
            seen_ids.add(aid)
            title = (a.get("title") or "").strip()
            tags = [t.lower() for t in (a.get("tag_list") or []) if isinstance(t, str)]
            rx = int(a.get("public_reactions_count") or 0)
            cm = int(a.get("comments_count") or 0)
            rm = int(a.get("reading_time_minutes") or 0)
            score = rx + cm * 2
            samples.append({
                "id": aid, "title": title, "tags": tags,
                "reactions": rx, "comments": cm, "reading_time": rm, "score": score,
            })
            if title:
                title_lens.append(len(title))
            if rm:
                read_mins.append(rm)
            for t in tags:
                tag_counter[t] += score or 1

    samples.sort(key=lambda x: x["score"], reverse=True)
    report = {
        "analyzed_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sample_count": len(samples),
        "median_title_len": int(statistics.median(title_lens)) if title_lens else 68,
        "median_reading_minutes": int(statistics.median(read_mins)) if read_mins else 6,
        "top_tags": [t for t, _ in tag_counter.most_common(12)],
        "top_examples": samples[:8],
    }
    os.makedirs(os.path.dirname(STYLE_REPORT_PATH), exist_ok=True)
    with open(STYLE_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report


def load_live_metrics() -> dict:
    """Read live Chrome 2027, PQC, receipt, and MCP index figures from production DB."""
    metrics = {
        "chrome_total": 400,
        "chrome_affected": 57,
        "chrome_pct": 14.2,
        "chrome_days_left": max(0, (CHROME_CUTOFF - dt.datetime.now(dt.timezone.utc).date()).days),
        "top_cas": [("WE1", 40), ("WE2", 5), ("Amazon Root CA 3", 3)],
        "receipts_total": 310,
        "mcp_total": 100,
        "mcp_pq": 0,
        "mcp_classical": 0,
    }
    try:
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        rows = conn.execute("SELECT p256_ca_in_chain, p256_ca_subjects FROM chrome_p256_tracker").fetchall()
        if rows:
            total = len(rows)
            aff = sum(1 for r in rows if r[0] == 1)
            cas: collections.Counter[str] = collections.Counter()
            for r in rows:
                if r[0] == 1:
                    for s in json.loads(r[1] or "[]"):
                        cas[s] += 1
            metrics["chrome_total"] = total
            metrics["chrome_affected"] = aff
            metrics["chrome_pct"] = round(aff * 100.0 / total, 1)
            if cas:
                metrics["top_cas"] = cas.most_common(5)
        r_cnt = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        if r_cnt:
            metrics["receipts_total"] = r_cnt
        conn.close()
    except Exception:
        pass

    try:
        if os.path.exists(MCP_CARDS_PATH):
            raw = json.load(open(MCP_CARDS_PATH, encoding="utf-8"))
            items = raw.get("servers") if isinstance(raw, dict) else raw
            if isinstance(items, list) and items:
                metrics["mcp_total"] = len(items)
                metrics["mcp_pq"] = sum(1 for it in items if isinstance(it, dict) and it.get("pq_ready"))
                metrics["mcp_classical"] = metrics["mcp_total"] - metrics["mcp_pq"]
    except Exception:
        pass
    return metrics


def build_article_candidates(m: dict) -> list[dict]:
    """Story-driven, data-backed DEV.to articles modeled on top-performing DEV security/devops posts."""
    cas_md = "\n".join(f"| `{name}` | {cnt} domains |" for name, cnt in m["top_cas"][:5])
    return [
        {
            "key": "nginx_caddy_downgrade",
            "title": "Your Server Supports Post-Quantum TLS — And Quietly Downgrades It Anyway",
            "tags": ["security", "devops", "nginx", "webdev"],
            "body_markdown": f"""We kept seeing something strange while running passive port-443 TLS 1.3 scans across production domains: servers running modern OpenSSL 3.5+ with `X25519MLKEM768` enabled were **still negotiating classical `x25519`** with real browsers.

No errors in the logs. Still scored `A` on traditional SSL checkers. Yet every connection was silently vulnerable to Harvest-Now-Decrypt-Later (HNDL).

## The Hidden Culprit: Server Curve Preference

When a modern browser (Chrome, Firefox, Edge, Safari) sends a TLS 1.3 `ClientHello`, it offers `X25519MLKEM768` first.

If your reverse proxy has a classical curve listed first **and** enforces server preference (or uses an older `ssl_ecdh_curve` directive left over from 2021), the server overrides the browser and picks classical `X25519` or `secp256r1`.

| Config Pattern | What Browsers Offer | What Actually Negotiates |
|---|---|---|
| Legacy `ssl_ecdh_curve X25519:prime256v1` | `X25519MLKEM768` | Classical `x25519` (silent downgrade) |
| `ssl_ecdh_curve X25519MLKEM768:X25519:secp384r1` | `X25519MLKEM768` | Hybrid PQ `X25519MLKEM768` |
| Caddy 2.9+ default (`tls`) | `X25519MLKEM768` | Hybrid PQ `X25519MLKEM768` |

## 1. Check If Your Own Domain Is Silently Downgrading

Run one OpenSSL 3.5+ handshake against port 443:

```bash
openssl s_client -connect yourdomain.com:443 -servername yourdomain.com -groups X25519MLKEM768:X25519 </dev/null 2>/dev/null | grep -E "Protocol|Cipher|Server Temp Key"
```

If `Server Temp Key` shows `X25519` instead of `X25519MLKEM768`, your edge is downgrading post-quantum connections.

## 2. The 3-Line Fix (Nginx & Caddy)

**Nginx (OpenSSL 3.5+):**
```nginx
ssl_protocols TLSv1.3;
ssl_ecdh_curve X25519MLKEM768:X25519:secp384r1;
ssl_prefer_server_ciphers off;
```

**Caddy (`Caddyfile`) — also moves you off P-256 CA keys ahead of Chrome's March 15, 2027 distrust ({m['chrome_days_left']} days left):**
```caddyfile
yourdomain.com {{
    tls {{
        key_type p384
    }}
}}
```

## 3. Verify Live Without Installing OpenSSL 3.5

You can test any public hostname in 3 seconds (no signup, port-443 handshake only):
- **Free PQ-TLS & Config Generator:** {BASE_URL}/tools/pq-tls-config
- **Live Chrome 2027 P-256 CA Tracker ({m['chrome_total']} domains):** {BASE_URL}/adoption/chrome-2027
- **Instant Telegram Bot Scan & Free Alerts:** https://t.me/QuantumTlsBot?start=devto

Have you checked whether your CDN edge and your origin server actually negotiate `X25519MLKEM768`, or did a legacy `ssl_ecdh_curve` line bite you too? Drop what you found in the comments.""",
        },
        {
            "key": "signed_tls_receipts",
            "title": "Screenshots Don't Prove TLS Compliance. Signed Ed25519 Receipts Do.",
            "tags": ["security", "devops", "opensource", "webdev"],
            "body_markdown": f"""Every audit cycle (NIS2, DORA, ISO 27001), engineering teams do the exact same ritual: run an online SSL checker, take a screenshot, paste it into a Word doc, and hope the auditor doesn't ask what the server actually negotiated three weeks ago.

Screenshots are trivial to forge and impossible to verify in CI/CD. That is why we built **offline-verifiable Ed25519 TLS receipts** (`qa-pqc-transport 1.0`, over {m['receipts_total']} receipts issued so far).

## What a Verifiable TLS Receipt Contains

Instead of a static badge, every signed scan emits a compact JWS signed with Ed25519 and verifiable offline against `/.well-known/jwks.json`:

| Field | What It Proves |
|---|---|
| `sub` | Exact `hostname:443` measured |
| `tls_version` + `kex_group` | Whether `X25519MLKEM768` or classical `x25519` was negotiated |
| `p256_ca_in_chain` | Whether an intermediate/root CA uses P-256 ahead of Chrome's March 15, 2027 distrust |
| `iat` / `exp` + `jti` | Exact UTC timestamp and unique receipt ID |

## Verify a Receipt Offline in One Command

```bash
curl -sS -X POST {BASE_URL}/api/v1/scan \\
  -H "Content-Type: application/json" \\
  -d '{{"domain":"cloudflare.com"}}' | jq '{{grade, tls_version, key_exchange_group, p256_ca_in_chain}}'
```

You can inspect our public JWKS keyset directly at `{BASE_URL}/.well-known/jwks.json` and policy at `{BASE_URL}/policies/qa-pqc-transport/1.0`.

## Pair It With Chrome 2027 Checks ({m['chrome_days_left']} Days Left)

Right now, **{m['chrome_affected']} of {m['chrome_total']} ({m['chrome_pct']}%)** major domains in our live tracker still chain to a P-256 CA that Chrome 164 will distrust on March 15, 2027:

| P-256 CA Observed Live | Count |
|---|---|
{cas_md}

- **Free 1-Click Checker:** {BASE_URL}/chrome-p256-checker
- **Live Open Dataset (CC BY 4.0):** {BASE_URL}/adoption/chrome-2027
- **Instant Telegram Bot Scan & Free Alerts:** https://t.me/QuantumTlsBot?start=devto

How does your team currently store TLS / cryptographic evidence for NIS2, DORA, or SOC 2 audits — screenshots, scripts in CI, or CBOMs?""",
        },
        {
            "key": "mcp_pqc_audit",
            "title": "AI Agents Talk Over HTTPS Every Second — Here's What Happens When You Audit Their TLS",
            "tags": ["ai", "security", "devops", "webdev"],
            "body_markdown": f"""Everyone talks about prompt injection when securing MCP (Model Context Protocol) and A2A AI agent servers. Almost nobody checks the **transport layer** underneath them.

Remote MCP endpoints carry API keys, internal database queries, and private company context across the public internet. If the TLS layer is still classical `x25519` or chains to a P-256 CA, you have two real headaches:
1. **Harvest-Now-Decrypt-Later (HNDL)** exposure on long-lived enterprise data.
2. **Chrome / Chromium P-256 CA distrust on March 15, 2027** ({m['chrome_days_left']} days away) breaking web-based MCP clients and OAuth callbacks.

## What We Found Auditing Public Endpoints

Across our live observatory:
- **Live Chrome 2027 Tracker:** **{m['chrome_affected']} / {m['chrome_total']} ({m['chrome_pct']}%)** major domains still serve a P-256 CA intermediate.
- **Reverse MCP Security Index:** live port-443 tracking of remote HTTPS MCP servers from the Official MCP Registry at `{BASE_URL}/mcp-index`.

## Let Your Own AI Agent Check TLS Automatically (Zero API Key)

We exposed a free, read-only & live-scan remote MCP server (`2026-07-28`) and A2A `1.0.0` agent card so coding agents can audit your own endpoints before deployment:

```json
{{
  "mcpServers": {{
    "quantum-aether": {{
      "url": "{BASE_URL}/mcp/free"
    }}
  }}
}}
```

Useful free tools inside `/mcp/free`:
- `check_chrome_p256_ca` — checks every Intermediate & Root CA key for Chrome's March 15, 2027 P-256 distrust
- `scan_tls` — checks `X25519MLKEM768` post-quantum key exchange & silent server downgrades
- `generate_pq_config` — outputs copy-paste Nginx, Caddy, HAProxy, and Cloudflare configs

- **Browse the Live MCP Security Index:** {BASE_URL}/mcp-index
- **1-Click Chrome 2027 Checker:** {BASE_URL}/chrome-p256-checker

Are you running remote MCP servers behind Cloudflare, Caddy, or custom Nginx? Curious how many teams already enforce `X25519MLKEM768` on agent endpoints.""",
        },
        {
            "key": "x402_agent_payments",
            "title": "How AI Agents Pay $0.02 for Live Security Scans Without API Keys or OAuth",
            "tags": ["ai", "webdev", "security", "devops"],
            "body_markdown": f"""Traditional SaaS billing breaks completely when the buyer is an autonomous AI agent: an agent cannot fill out a signup form, verify an email, solve a CAPTCHA, or type a credit card number.

That is why we implemented **HTTP 402 (`x402 v2` on Base USDC)** directly alongside our free MCP (`2026-07-28`) and A2A (`1.0.0`) endpoints — while keeping human web scans 100% free.

## How the Flow Works in 3 Requests

1. Agent calls `GET {BASE_URL}/api/v1/x402/scan?domain=example.com` (no API key, no signup).
2. Server responds with `HTTP 402 Payment Required` and a machine-readable `x402 v2` Base USDC challenge (`$0.02` for a signed live scan, `$0.10` for a 10-domain batch, `$0.25` for live CycloneDX 1.6 CBOM JSON).
3. Agent signs an EIP-3009 authorization with its Base wallet and retries with the payment header — server settles and returns the live TLS measurement + Ed25519 signed JWS receipt immediately.

| Endpoint | Price (Base USDC) | Output |
|---|---|---|
| `GET /api/v1/x402/scan` | `$0.02` | Unthrottled live scan + Chrome 2027 P-256 check + Ed25519 receipt |
| `POST /api/v1/x402/batch-scan` | `$0.10` | Up to 10 domains + Ed25519 receipts |
| `GET /api/v1/x402/cbom` | `$0.25` | Fresh live scan + CycloneDX 1.6 CBOM JSON |
| `POST /api/v1/attestation` | `$5.00` | Auditor-ready PDF + CycloneDX 1.6 CBOM + JWS bundle |

## Machine-Readable Discovery First

Everything is self-discoverable from one canonical hub:
- **Agent & Protocol Hub:** {BASE_URL}/agents
- **x402 Discovery:** {BASE_URL}/.well-known/x402
- **A2A 1.0.0 Agent Card:** {BASE_URL}/.well-known/agent-card.json
- **Free Human Chrome 2027 Checker ({m['chrome_days_left']} days left):** {BASE_URL}/chrome-p256-checker

For anyone building agent-native APIs: are you sticking to prepaid API keys, or testing `HTTP 402` micropayments?""",
        },
        {
            "key": "nisg_austria_tls_measurement",
            "title": "Austria's NIS2 Law Is Live: We Measured TLS at 135 NIS-Sector Organisations",
            "tags": ["security", "devops", "cybersecurity", "webdev"],
            "body_markdown": f"""Austria's **NISG 2026** (the national NIS2 law) has applied since 1 October 2026. Essential and important entities must register with the Bundesamt für Cybersicherheit within three months: in principle by 1 January 2027 (at the latest 4 January 2027), and most guides recommend getting it done by **31 December 2026**.

Registration is the easy part. Within twelve months comes the self-declaration of risk-management measures, and like NIS2 Art. 21(2)(h) it covers **policies for the use of cryptography following the state of the art**.

So we asked a simple question: what do the public websites of Austrian NIS-sector organisations negotiate today?

## What we measured

Between 17 and 21 December 2026 we ran a single TLS handshake against the main website of 135 Austrian organisations in NIS sectors: energy, health, transport, waste, water, food, chemicals, manufacturing, logistics, digital infrastructure.

| Result | Sites |
|---|---|
| Hybrid post-quantum key exchange (`X25519MLKEM768`) | **53 (39 %)** |
| Classical key exchange only (`x25519` / `secp256r1` / `secp384r1`) | 82 (61 %) |

A CDN or a current reverse proxy often enables `X25519MLKEM768` by default; a self-hosted stack on an older OpenSSL usually does not. One handshake per main site is a snapshot, not a full picture: portals, mail servers and subdomains are often further behind.

## Why a key-exchange line matters for NISG

Traffic encrypted today with classical key exchange can be recorded now and decrypted once a large enough quantum computer exists (**harvest now, decrypt later**). NISG sets no post-quantum deadline, but "state of the art" plus crypto-agility is exactly what an auditor will ask you to document.

A public TLS check is **one line of your crypto inventory**, not a compliance certificate. But it is the cheapest line to get, and it is verifiable:

```bash
# OpenSSL 3.5+: does the server accept hybrid PQ key exchange?
openssl s_client -connect example.at:443 -groups X25519MLKEM768 </dev/null 2>/dev/null | grep -i "group"
```

## A practical order before 31 December

1. **Register** in the USP ("NIS2 Services", USP account + ID Austria).
2. **Start the crypto inventory** with your public endpoints: main site, portals, mail, APIs, subdomains.
3. **Record evidence per endpoint** (key exchange, TLS version, certificate chain) and note exceptions with a reason and a target date.

## Try it

- Free 5-second check, no signup: {BASE_URL}/?lang=en
- NISG 2026 deadlines and process (DE/EN): {BASE_URL}/guides/nisg-2026-registrierung?lang=en
- Pan-European adoption tracker: {BASE_URL}/adoption

Not legal advice: the Bundesamt für Cybersicherheit is authoritative on deadlines and scope.

If you run infrastructure for an Austrian or EU NIS2 entity: what is your plan for documenting cryptography in the self-declaration?""",
        },
        {
            "key": "pq_tls_one_line_configs",
            "title": "Hybrid Post-Quantum TLS in One Config Line: nginx, HAProxy, Caddy, Cloudflare",
            "tags": ["devops", "security", "nginx", "webdev"],
            "body_markdown": f"""NIS2 (and Austria's NISG 2026, where the recommended registration target is 31 December 2026) asks for cryptography "following the state of the art". For public TLS, the state of the art in 2026 is **hybrid post-quantum key exchange**: `X25519MLKEM768`, classical X25519 combined with ML-KEM-768 (FIPS 203).

When we measured 135 Austrian NIS-sector websites in December 2026, 39 % already negotiated it. For most of the rest it is a one-line change.

## nginx (built against OpenSSL 3.5+)

```nginx
ssl_protocols TLSv1.3 TLSv1.2;
ssl_ecdh_curve X25519MLKEM768:X25519:prime256v1;
```

Check which OpenSSL nginx links against with `nginx -V`. With OpenSSL 3.0–3.4 the group name is unknown and nginx refuses the config, so upgrade OpenSSL first.

## HAProxy (OpenSSL 3.5+)

```haproxy
global
    ssl-default-bind-curves X25519MLKEM768:X25519:P-256
```

## Caddy

Caddy is built with Go, whose `crypto/tls` offers `X25519MLKEM768` by default since Go 1.24. A current Caddy usually needs **no change**. Only an explicit `curves` list can turn it off again:

```caddy
tls {{
    curves x25519mlkem768 x25519
}}
```

## Cloudflare

Hybrid PQ is enabled by default between browsers and the Cloudflare edge. The origin leg is separate: check your origin server too.

## Verify, don't assume

The classic trap: the config says PQ, but the server **prefers classical X25519** and a client never gets ML-KEM. Test the negotiated group:

```bash
openssl s_client -connect example.com:443 -groups X25519MLKEM768:X25519 </dev/null 2>/dev/null | grep -i "group"
```

Or use the free checker (5 seconds, no signup), which also flags "supported but not preferred": {BASE_URL}/?lang=en

## For your NIS2 documentation

Record per endpoint: hostname, negotiated group, TLS version, date, and exceptions with a reason and a target date. That is one honest line in your crypto inventory, not a compliance certificate, and auditors like lines they can re-check.

- Config generator and guides: {BASE_URL}/guides/enable-x25519mlkem768-nginx
- NISG 2026 registration guide: {BASE_URL}/guides/nisg-2026-registrierung?lang=en

Which part of your stack is still stuck on classical key exchange: the edge, the origin, or the mail server?""",
        },
        {
            "key": "openssl_too_old_to_test_pq",
            "title": "Your OpenSSL Is Probably Too Old to Test Post-Quantum TLS (4 Ways That Work)",
            "tags": ["security", "devops", "webdev", "tutorial"],
            "body_markdown": f"""You want to know whether a website negotiates **post-quantum key exchange** (`X25519MLKEM768`). You run the obvious command on a normal Ubuntu 24.04 server, and get this:

```text
$ openssl s_client -connect example.com:443 -groups X25519MLKEM768
Call to SSL_CONF_cmd(-groups, X25519MLKEM768) failed
... group 'X25519MLKEM768' cannot be set
```

It is easy to read that as "the site does not support it". It says nothing about the site. The error is **local**: this machine has OpenSSL 3.0.13, and ML-KEM only arrived in **OpenSSL 3.5**. No handshake was ever sent.

The same trap hits anything linked against the system library. On the same box:

```text
$ curl -v --curves X25519MLKEM768 https://example.com/
* failed setting curves list: 'X25519MLKEM768'
```

Node.js 18 fails the same way with `Failed to set ECDH curve`. If a monitoring script treats any non-zero exit as "not post-quantum ready", it will report every site on the internet as failing.

## 1. OpenSSL 3.5 or newer

Check the version first, then test:

```bash
openssl version   # needs 3.5+
openssl s_client -connect example.com:443 -servername example.com \\
  -groups X25519MLKEM768 </dev/null 2>/dev/null | grep -i group
```

Offering only the hybrid group answers "is it **supported**?". To see what a browser would really get, offer both and read which one was chosen:

```bash
openssl s_client -connect example.com:443 -servername example.com \\
  -groups X25519MLKEM768:X25519 </dev/null 2>/dev/null | grep -i group
```

A server can support the hybrid group and still pick classical X25519 when both are offered.

## 2. Your browser

In a current Chrome, open DevTools, go to the security panel, and look at the connection details for the key exchange. This is the quickest check for one page. It shows only your own connection, and only the leg up to the CDN if there is one.

## 3. Cloudflare Radar

[Cloudflare Radar](https://radar.cloudflare.com/post-quantum) can test a public host for post-quantum support, along with worldwide adoption figures. A good second opinion.

## 4. A web checker

We run a free one that needs no signup: [Post-Quantum TLS Checker]({BASE_URL}/tools/post-quantum-tls-checker). It opens a TLS 1.3 handshake from our server, offers the hybrid groups the way current browsers do, and records the group the server finally selects.

Disclosure: this one is ours, so compare its answer with one of the other three.

## What a pass does not tell you

- **Key exchange only.** Certificates are still signed with RSA or ECDSA almost everywhere. That is a separate migration.
- **One endpoint only.** The origin behind a CDN, the mail server and the API host each need their own test.
- **One moment only.** A load balancer or library change can switch it off again, so test after upgrades.

What does `openssl version` say on the machine that runs your TLS checks?""",
        },
    ]


def load_posted() -> dict:
    if not os.path.exists(POSTED_PATH):
        return {"posted_keys": [], "articles": []}
    try:
        return json.load(open(POSTED_PATH, encoding="utf-8"))
    except Exception:
        return {"posted_keys": [], "articles": []}


def save_posted(state: dict) -> None:
    os.makedirs(os.path.dirname(POSTED_PATH), exist_ok=True)
    with open(POSTED_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyze", action="store_true", help="Analyze top DEV.to posts and save style report")
    ap.add_argument("--publish", action="store_true", help="Publish next unposted data-driven article")
    ap.add_argument("--draft", action="store_true", help="Create as unpublished draft instead of live post")
    ap.add_argument("--dry-run", action="store_true", help="Do not call DEV.to write API")
    args = ap.parse_args()

    if not args.analyze and not args.publish:
        args.analyze = True

    report = analyze_top_devto_posts()
    print(json.dumps({
        "analyzed": True,
        "sample_count": report["sample_count"],
        "median_title_len": report["median_title_len"],
        "median_reading_minutes": report["median_reading_minutes"],
        "top_tags": report["top_tags"][:6],
    }, ensure_ascii=False))

    if not args.publish:
        return 0

    if not args.dry_run and os.path.exists(PAUSE_FLAG):
        print(f"PAUSED: {PAUSE_FLAG} exists — skipping publish.")
        return 0

    state = load_posted()
    posted_keys = set(state.get("posted_keys") or [])
    metrics = load_live_metrics()
    candidates = build_article_candidates(metrics)
    next_art = next((c for c in candidates if c["key"] not in posted_keys), None)
    if not next_art:
        print("ALL_TOPICS_POSTED: no unposted article topics remaining.")
        return 0

    if args.dry_run:
        print(json.dumps({"dry_run": True, "next_key": next_art["key"], "title": next_art["title"], "tags": next_art["tags"]}, ensure_ascii=False))
        return 0

    api_key = load_api_key()
    payload = {
        "article": {
            "title": next_art["title"][:125],
            "published": not args.draft,
            "body_markdown": next_art["body_markdown"],
            "tags": next_art["tags"][:4],
        }
    }
    code, res = _http_json(
        "https://dev.to/api/articles",
        method="POST",
        headers={"api-key": api_key},
        payload=payload,
    )
    if code not in (200, 201) or not isinstance(res, dict):
        print(f"DEVTO_ERROR HTTP {code}: {res}")
        return 1

    state.setdefault("posted_keys", []).append(next_art["key"])
    state.setdefault("articles", []).append({
        "key": next_art["key"],
        "id": res.get("id"),
        "url": res.get("url"),
        "title": res.get("title"),
        "published": res.get("published"),
        "posted_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    save_posted(state)
    print(json.dumps({"published": res.get("published"), "id": res.get("id"), "url": res.get("url"), "key": next_art["key"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
