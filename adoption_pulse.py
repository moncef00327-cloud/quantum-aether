"""Verified X-to-Observatory Pulse: turns high-signal X trends into trilingual PQC observatory briefs."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import urllib.parse
import urllib.request

SCHEMA = """
CREATE TABLE IF NOT EXISTS adoption_briefs (
    slug             TEXT PRIMARY KEY,
    tweet_id         TEXT NOT NULL UNIQUE,
    topic            TEXT NOT NULL,
    author_handle    TEXT NOT NULL,
    author_name      TEXT NOT NULL DEFAULT '',
    tweet_url        TEXT NOT NULL,
    tweet_text       TEXT NOT NULL,
    tweet_created_at TEXT NOT NULL DEFAULT '',
    likes            INTEGER NOT NULL DEFAULT 0,
    retweets         INTEGER NOT NULL DEFAULT 0,
    replies          INTEGER NOT NULL DEFAULT 0,
    impressions      INTEGER NOT NULL DEFAULT 0,
    score            REAL NOT NULL DEFAULT 0,
    verified_domain  TEXT NOT NULL DEFAULT '',
    domain_tls_json  TEXT NOT NULL DEFAULT '{}',
    metrics_json     TEXT NOT NULL DEFAULT '{}',
    title_en         TEXT NOT NULL,
    title_ar         TEXT NOT NULL,
    title_de         TEXT NOT NULL,
    statement_en     TEXT NOT NULL,
    statement_ar     TEXT NOT NULL,
    statement_de     TEXT NOT NULL,
    observatory_en   TEXT NOT NULL,
    observatory_ar   TEXT NOT NULL,
    observatory_de   TEXT NOT NULL,
    action_en        TEXT NOT NULL,
    action_ar        TEXT NOT NULL,
    action_de        TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'published',
    published_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_adoption_briefs_pub ON adoption_briefs(status, published_at DESC);
"""

SPAM_PATTERNS = (
    "airdrop", "memecoin", "meme coin", "presale", "pre-sale", "100x", "1000x",
    "giveaway", "free mint", "pump.fun", "dexscreener", "shitcoin", "rugpull",
    "whitelist", "shill", "buy now", "dm me", "whatsapp", "telegram signal",
    "crypto gem", "altseason", "altcoin", "solana gem", "doge", "pepe", "shib",
    "casino", "betting", "onlyfans", "nsfw", "porn", "escort",
)

SELF_HANDLES = {"quantumaether", "quantum_aether", "atherquantum"}

SIGNAL_TERMS = {
    "pqc": (
        "ml-kem", "x25519mlkem768", "kyber", "post-quantum", "post quantum", "pqc",
        "fips 203", "fips 204", "ml-dsa", "tls 1.3", "openssl", "nginx", "cloudflare",
        "chrome", "safari", "harvest now", "hndl", "nist", "hybrid tls", "quantum-safe",
        "quantum safe", "pq-tls", "rfc",
    ),
    "mcp": (
        "mcp", "model context protocol", "a2a", "agent-to-agent", "ai agent",
        "agent security", "streamable http", "tool poisoning", "tls", "transport",
        "remote mcp", "mcp server",
    ),
    "nis2": (
        "nis2", "nis-2", "nisg", "nisv", "dora", "bsi", "kryptografie",
        "verschlüsselung", "post-quantum", "post-quanten", "tls", "audit",
        "lieferkette", "österreich", "deutschland", "kritis",
    ),
    "mena": (
        "التشفير", "الكمي", "ما بعد الكم", "كمومي", "الأمن السيبراني", "ساما",
        "البنك المركزي", "الهيئة الوطنية", "sama", "nca", "gcc", "mena",
        "saudi", "uae", "qatar", "arab bank", "post-quantum", "pqc",
    ),
}

SKIP_DOMAINS = {
    "x.com", "twitter.com", "t.co", "pic.twitter.com", "pbs.twimg.com",
    "youtube.com", "youtu.be", "github.com", "gist.github.com", "bit.ly",
    "tinyurl.com", "ow.ly", "buff.ly", "linktr.ee", "linkedin.com", "lnkd.in",
    "medium.com", "substack.com", "reddit.com", "arxiv.org", "wikipedia.org",
    "ather-quantum.com", "mail.ather-quantum.com", "localhost", "example.com",
    "example.org", "example.net", "schema.org", "w3.org", "ietf.org",
}

TOPIC_META = {
    "pqc": {
        "en": "Post-Quantum TLS",
        "ar": "تشفير ما بعد الكم (TLS)",
        "de": "Post-Quanten-TLS",
        "sector": "global-top-1000",
    },
    "mcp": {
        "en": "AI Agents & MCP Security",
        "ar": "أمن خوادم MCP ووكلاء الذكاء الاصطناعي",
        "de": "KI-Agenten & MCP-Sicherheit",
        "sector": "cloud-security",
    },
    "nis2": {
        "en": "Europe NIS2 / NISG 2026 & DORA",
        "ar": "الامتثال الأوروبي NIS2 وNISG 2026",
        "de": "NIS2 / NISG 2026 & DORA",
        "sector": "companies-dach",
    },
    "mena": {
        "en": "Arab & GCC Banks (SAMA / NCA)",
        "ar": "البنوك العربية والخليجية (ساما / NCA)",
        "de": "Arabische & GCC-Banken (SAMA / NCA)",
        "sector": "banks-mena",
    },
}

DOMAIN_RE = re.compile(r"\b(?:https?://)?([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+)\b", re.I)
CASHTAG_RE = re.compile(r"\$[A-Za-z]{2,10}\b")


def init(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_tweet_excerpt(text: str, max_len: int = 240) -> str:
    cleaned = re.sub(r"https?://t\.co/\S+", "", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip(" ,.;:-") + "…"


def slugify(text: str, tweet_id: str) -> str:
    ascii_part = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    words = [w for w in ascii_part.split("-") if w][:6]
    base = "-".join(words) or "pqc-signal"
    suffix = re.sub(r"[^0-9a-z]", "", str(tweet_id or ""))[-6:] or "000000"
    return f"{base[:48].rstrip('-')}-{suffix}"


def score_candidate_tweet(tweet: dict, author: dict | None, topic: str) -> tuple[bool, float, str]:
    """Return (accepted, score, reason). Rejects crypto spam, noise, and low-signal posts."""
    author = author or {}
    handle = str(author.get("username") or "").strip().lower().lstrip("@")
    if handle in SELF_HANDLES:
        return False, 0.0, "self_account"

    text = str(tweet.get("text") or "").strip()
    if len(clean_tweet_excerpt(text, 500)) < 55:
        return False, 0.0, "too_short"

    low = text.lower()
    if "ather-quantum.com" in low:
        return False, 0.0, "self_link"
    for bad in SPAM_PATTERNS:
        if bad in low:
            return False, 0.0, f"spam:{bad}"
    if len(CASHTAG_RE.findall(text)) >= 2:
        return False, 0.0, "cashtag_spam"
    if text.count("#") >= 7:
        return False, 0.0, "hashtag_spam"

    # Topic relevance check
    terms = SIGNAL_TERMS.get(topic, SIGNAL_TERMS["pqc"])
    hits = sum(1 for term in terms if term in low)
    if hits == 0:
        return False, 0.0, "off_topic"
    # Guard against generic crypto/quantum hype without TLS/compliance/MCP substance
    substance = (
        "tls", "ssl", "ml-kem", "mlkem", "kyber", "x25519", "fips", "nist", "openssl",
        "nginx", "cloudflare", "browser", "chrome", "handshake", "certificate", "mcp",
        "agent", "nis2", "nisg", "dora", "bsi", "sama", "nca", "bank", "cbom",
        "تشفير", "كمي", "كمومي", "ساما", "بنك", "سيبراني", "kryptografie", "verschlüsselung",
    )
    if not any(s in low for s in substance):
        return False, 0.0, "no_technical_substance"

    pm = tweet.get("public_metrics") or {}
    likes = int(pm.get("like_count") or 0)
    rts = int(pm.get("retweet_count") or 0)
    replies = int(pm.get("reply_count") or 0)
    quotes = int(pm.get("quote_count") or 0)
    impressions = int(pm.get("impression_count") or 0)
    engagement = likes + (2 * rts) + replies + (2 * quotes)

    author_pm = author.get("public_metrics") or {}
    followers = int(author_pm.get("followers_count") or 0)
    verified = bool(author.get("verified"))

    score = float(engagement) + (hits * 3.0)
    if verified:
        score += 6.0
    if followers >= 10_000:
        score += 8.0
    elif followers >= 2_000:
        score += 4.0
    if impressions >= 5_000:
        score += 5.0

    # Minimum quality gate: real engagement OR reputable account with multiple strong technical terms
    if engagement < 5 and not (followers >= 3_000 and hits >= 2):
        return False, score, "low_engagement"

    return True, round(score, 1), "ok"


def extract_candidate_domain(tweet: dict) -> str:
    """Extract one clean public domain mentioned in tweet URLs or text, skipping social/shortener hosts."""
    candidates: list[str] = []
    entities = tweet.get("entities") or {}
    for u in (entities.get("urls") or []):
        exp = str(u.get("expanded_url") or u.get("unwound_url") or u.get("display_url") or "").strip()
        if exp:
            try:
                host = (urllib.parse.urlsplit(exp if "://" in exp else f"https://{exp}").hostname or "").lower().strip(".")
                if host:
                    candidates.append(host)
            except ValueError:
                pass
    text = str(tweet.get("text") or "")
    for m in DOMAIN_RE.finditer(text):
        candidates.append(m.group(1).lower().strip("."))

    for host in candidates:
        if host.startswith("www."):
            host = host[4:]
        if not host or "." not in host or len(host) > 120:
            continue
        tld = host.rsplit(".", 1)[-1]
        if not tld.isalpha() or len(tld) < 2 or len(tld) > 12:
            continue
        if tld in {"js", "py", "go", "rs", "sh", "md", "json", "csv", "pdf", "png", "jpg", "svg", "txt", "zip", "exe"}:
            continue
        if host in SKIP_DOMAINS or any(host.endswith("." + s) for s in SKIP_DOMAINS):
            continue
        return host
    return ""


def collect_observatory_metrics(conn: sqlite3.Connection, data_dir: str = "/var/lib/quantum_saas") -> dict:
    """Gather current live wire-level counts from SQLite adoption_results + mcp_index.json."""
    metrics: dict = {
        "week": "",
        "reachable": 0,
        "pq": 0,
        "pq_pct": 0.0,
        "classical": 0,
        "sectors": {},
        "mcp_measured": 0,
        "mcp_pq": 0,
        "mcp_pct": 0.0,
        "mcp_classical": 0,
    }
    try:
        row = conn.execute("SELECT MAX(week) FROM adoption_results").fetchone()
        week = row[0] if row and row[0] else ""
        if week:
            metrics["week"] = week
            tot = conn.execute(
                "SELECT COUNT(*), SUM(CASE WHEN pq=1 THEN 1 ELSE 0 END) "
                "FROM adoption_results WHERE week=? AND ok=1 AND COALESCE(unsure,0)=0",
                (week,),
            ).fetchone()
            reachable = int(tot[0] or 0)
            pq = int(tot[1] or 0)
            metrics["reachable"] = reachable
            metrics["pq"] = pq
            metrics["classical"] = max(0, reachable - pq)
            metrics["pq_pct"] = round(100.0 * pq / reachable, 1) if reachable else 0.0
            for sec, r_cnt, p_cnt in conn.execute(
                "SELECT sector, COUNT(*), SUM(CASE WHEN pq=1 THEN 1 ELSE 0 END) "
                "FROM adoption_results WHERE week=? AND ok=1 AND COALESCE(unsure,0)=0 AND sector IS NOT NULL "
                "GROUP BY sector",
                (week,),
            ):
                rc = int(r_cnt or 0)
                pc = int(p_cnt or 0)
                if rc > 0:
                    metrics["sectors"][str(sec)] = {
                        "reachable": rc,
                        "pq": pc,
                        "pct": round(100.0 * pc / rc, 1),
                    }
    except sqlite3.Error:
        pass

    mcp_path = Path(data_dir) / "mcp_index.json"
    if mcp_path.exists():
        try:
            doc = json.loads(mcp_path.read_text(encoding="utf-8"))
            s = doc.get("summary") or {}
            metrics["mcp_measured"] = int(s.get("measured") or 0)
            metrics["mcp_pq"] = int(s.get("pq_hybrid") or 0)
            metrics["mcp_pct"] = float(s.get("pq_pct") or 0.0)
            metrics["mcp_classical"] = int(s.get("classical") or 0) + int(s.get("tls12") or 0)
        except Exception:  # noqa: BLE001
            pass
    return metrics


def verify_domain_tls(conn: sqlite3.Connection, domain: str, scanner=None) -> dict | None:
    """Look up a domain in latest adoption_results, or run one live TLS check if scanner is supplied."""
    dom = (domain or "").strip().lower().removeprefix("www.")
    if not dom:
        return None
    try:
        row = conn.execute(
            "SELECT domain, week, ok, grade, grp, tls, pq FROM adoption_results "
            "WHERE domain IN (?, ?) AND ok=1 ORDER BY week DESC LIMIT 1",
            (dom, f"www.{dom}"),
        ).fetchone()
        if row:
            return {
                "domain": dom,
                "source": f"observatory ({row[1]})",
                "grade": row[3] or "?",
                "group": row[4] or "",
                "tls": row[5] or "",
                "pq": bool(row[6]),
            }
    except sqlite3.Error:
        pass

    if scanner is not None:
        try:
            res = scanner(dom)
            if isinstance(res, dict) and not res.get("error"):
                kx = res.get("key_exchange") or {}
                return {
                    "domain": dom,
                    "source": "live TLS probe",
                    "grade": str(res.get("grade") or "?"),
                    "group": str(kx.get("group") or res.get("group") or ""),
                    "tls": str(kx.get("version") or res.get("tls_version") or ""),
                    "pq": bool(kx.get("pq") or res.get("pq_ready")),
                }
        except Exception:  # noqa: BLE001
            pass
    return None


def _domain_proof_lines(domain_tls: dict | None) -> tuple[str, str, str]:
    if not domain_tls:
        return "", "", ""
    dom = domain_tls["domain"]
    grp = domain_tls.get("group") or "classical"
    tls = domain_tls.get("tls") or "TLS"
    grade = domain_tls.get("grade") or "?"
    if domain_tls.get("pq"):
        en = f" Live wire-level check on {dom}: Grade {grade} with hybrid post-quantum {grp} over {tls}."
        ar = f" وبفحص سلك TLS الحي للنطاق {dom}: سجّل الدرجة {grade} مع تبادل مفاتيح هجين مقاوم للكم ({grp}) عبر {tls}."
        de = f" Live-TLS-Messung für {dom}: Note {grade} mit hybridem Post-Quanten-Schlüsselaustausch ({grp}) über {tls}."
    else:
        en = f" Live wire-level check on {dom}: Grade {grade} ({tls}, {grp}) — still classical-only and exposed to Harvest-Now, Decrypt-Later."
        ar = f" وبفحص سلك TLS الحي للنطاق {dom}: سجّل الدرجة {grade} ({tls}، {grp}) — ما يزال كلاسيكياً وعرضة لهجمات «احصد الآن وفكّ التشفير لاحقاً»."
        de = f" Live-TLS-Messung für {dom}: Note {grade} ({tls}, {grp}) — noch rein klassisch und anfällig für Harvest-Now-Decrypt-Later."
    return en, ar, de


def synthesize_brief(
    *,
    tweet: dict,
    author: dict | None,
    topic: str,
    score: float,
    metrics: dict,
    domain_tls: dict | None = None,
) -> dict:
    """Create a grounded, zero-hallucination trilingual Observatory Brief from a verified X signal."""
    author = author or {}
    tweet_id = str(tweet.get("id") or "")
    handle = str(author.get("username") or "x_user").strip().lstrip("@")
    author_name = str(author.get("name") or handle).strip()[:100]
    raw_text = str(tweet.get("text") or "").strip()
    excerpt = clean_tweet_excerpt(raw_text, 210)
    tweet_url = f"https://x.com/{handle}/status/{tweet_id}" if tweet_id else f"https://x.com/{handle}"

    pm = tweet.get("public_metrics") or {}
    likes = int(pm.get("like_count") or 0)
    rts = int(pm.get("retweet_count") or 0)
    replies = int(pm.get("reply_count") or 0)
    impressions = int(pm.get("impression_count") or 0)

    week = metrics.get("week") or dt.date.today().strftime("%Y-W%V")
    reachable = metrics.get("reachable", 0)
    pq = metrics.get("pq", 0)
    pq_pct = metrics.get("pq_pct", 0.0)
    classical = metrics.get("classical", 0)
    sectors = metrics.get("sectors") or {}
    mcp_m = metrics.get("mcp_measured", 0)
    mcp_pq = metrics.get("mcp_pq", 0)
    mcp_pct = metrics.get("mcp_pct", 0.0)
    mcp_cl = metrics.get("mcp_classical", 0)

    dom = (domain_tls or {}).get("domain", "")
    d_en, d_ar, d_de = _domain_proof_lines(domain_tls)
    today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    if topic == "mcp":
        title_en = f"Observatory Brief: MCP & AI Agent TLS Security Signal ({today_iso})"
        title_ar = f"بيان المرصد: مستجدات أمن خوادم MCP ووكلاء الذكاء الاصطناعي ({today_iso})"
        title_de = f"Observatoriums-Briefing: MCP- & KI-Agenten-TLS-Signal ({today_iso})"
        obs_en = (
            f"Quantum Aether's live Reverse MCP Security Index ({mcp_m} measured public remote MCP endpoints) shows "
            f"{mcp_pq} ({mcp_pct}%) negotiating hybrid X25519MLKEM768 while {mcp_cl} remain classical-only — compared to "
            f"{pq_pct}% ({pq}/{reachable}) across global websites in week {week}.{d_en}"
        )
        obs_ar = (
            f"يُظهر مؤشر Quantum Aether الحي لأمن خوادم MCP ({mcp_m} خادماً عاماً مقاساً) أن {mcp_pq} خادماً ({mcp_pct}%) "
            f"يستخدم التبادل الهجين X25519MLKEM768، بينما لا يزال {mcp_cl} خادماً على التشفير الكلاسيكي — مقارنة بنسبة "
            f"{pq_pct}% ({pq} من {reachable}) عبر مواقع العالم في الأسبوع {week}.{d_ar}"
        )
        obs_de = (
            f"Der Live-MCP-Sicherheitsindex von Quantum Aether ({mcp_m} gemessene öffentliche MCP-Endpunkte) zeigt "
            f"{mcp_pq} ({mcp_pct} %) mit hybridem X25519MLKEM768 und {mcp_cl} rein klassisch — im Vergleich zu "
            f"{pq_pct} % ({pq}/{reachable}) im globalen Web-Tracker ({week}).{d_de}"
        )
        act_en = "Verify every remote MCP and A2A endpoint with a live handshake probe and archive signed Ed25519 receipts before connecting enterprise tools."
        act_ar = "تحقّق من كل نقطة نهاية MCP وA2A عبر فحص مصافحة TLS حي، واحتفظ بإيصال Ed25519 موقّع قبل ربط أدوات المؤسسة."
        act_de = "Prüfen Sie jeden Remote-MCP- und A2A-Endpunkt per Live-Handshake und archivieren Sie signierte Ed25519-Prüfbelege vor dem Produktiveinsatz."
    elif topic == "nis2":
        dach = sectors.get("companies-dach") or {}
        eu_b = sectors.get("banks-europe") or {}
        title_en = f"Observatory Brief: NIS2 / NISG 2026 Cryptography Signal ({today_iso})"
        title_ar = f"بيان المرصد: مستجدات الامتثال الأوروبي NIS2 وNISG 2026 للتشفير ({today_iso})"
        title_de = f"Observatoriums-Briefing: NIS2 / NISG-2026-Kryptografie-Signal ({today_iso})"
        obs_en = (
            f"In week {week}, Quantum Aether measured {pq_pct}% hybrid X25519MLKEM768 adoption globally ({pq}/{reachable}), "
            f"with DACH enterprises at {dach.get('pct', 0)}% ({dach.get('pq', 0)}/{dach.get('reachable', 0)}) and "
            f"European banks at {eu_b.get('pct', 0)}% ({eu_b.get('pq', 0)}/{eu_b.get('reachable', 0)}). "
            f"{classical} tracked domains still negotiate classical-only TLS.{d_en}"
        )
        obs_ar = (
            f"في الأسبوع {week}، سجّل مرصد Quantum Aether نسبة {pq_pct}% عالمياً لتبادل المفاتيح الهجين X25519MLKEM768 ({pq} من {reachable})، "
            f"وبلغت في شركات DACH الأوروبية {dach.get('pct', 0)}% ({dach.get('pq', 0)}/{dach.get('reachable', 0)}) "
            f"وفي البنوك الأوروبية {eu_b.get('pct', 0)}% ({eu_b.get('pq', 0)}/{eu_b.get('reachable', 0)})، بينما بقي {classical} نطاقاً كلاسيكياً.{d_ar}"
        )
        obs_de = (
            f"In Woche {week} misst Quantum Aether global {pq_pct} % hybrides X25519MLKEM768 ({pq}/{reachable}): "
            f"DACH-Unternehmen liegen bei {dach.get('pct', 0)} % ({dach.get('pq', 0)}/{dach.get('reachable', 0)}), "
            f"europäische Banken bei {eu_b.get('pct', 0)} % ({eu_b.get('pq', 0)}/{eu_b.get('reachable', 0)}). "
            f"{classical} gemessene Domains handeln weiterhin rein klassisches TLS aus.{d_de}"
        )
        act_en = "Document Stand der Technik transport encryption across customer domains with offline-verifiable Ed25519 receipts ahead of NISG 2026 / NIS2 audits."
        act_ar = "وثّق تشفير النقل وفق أحدث المعايير عبر نطاقات المؤسسة والعملاء بإيصالات Ed25519 قابلة للتحقق دون اتصال قبل تدقيق NIS2 وNISG 2026."
        act_de = "Dokumentieren Sie Transportverschlüsselung nach Stand der Technik für Kundendomains mit offline prüfbaren Ed25519-Belegen für NIS2-/NISG-2026-Audits."
    elif topic == "mena":
        mena_b = sectors.get("banks-mena") or {}
        gcc_g = sectors.get("government-gcc") or {}
        title_en = f"Observatory Brief: Arab & GCC Post-Quantum Cryptography Signal ({today_iso})"
        title_ar = f"بيان المرصد: مستجدات التشفير ما بعد الكم في المنطقة العربية والخليج ({today_iso})"
        title_de = f"Observatoriums-Briefing: Post-Quanten-Signal aus der arabischen & GCC-Region ({today_iso})"
        obs_en = (
            f"Quantum Aether's week {week} measurements place MENA banks at {mena_b.get('pct', 0)}% "
            f"({mena_b.get('pq', 0)}/{mena_b.get('reachable', 0)}) and GCC government domains at {gcc_g.get('pct', 0)}% "
            f"({gcc_g.get('pq', 0)}/{gcc_g.get('reachable', 0)}) for hybrid X25519MLKEM768, compared with {pq_pct}% globally ({pq}/{reachable}).{d_en}"
        )
        obs_ar = (
            f"تُظهر قياسات مرصد Quantum Aether للأسبوع {week} أن البنوك العربية وMENA وصلت إلى {mena_b.get('pct', 0)}% "
            f"({mena_b.get('pq', 0)} من {mena_b.get('reachable', 0)}) والجهات الحكومية الخليجية إلى {gcc_g.get('pct', 0)}% "
            f"({gcc_g.get('pq', 0)} من {gcc_g.get('reachable', 0)}) في دعم X25519MLKEM768 الهجين، مقابل {pq_pct}% عالمياً ({pq} من {reachable}).{d_ar}"
        )
        obs_de = (
            f"In Woche {week} misst Quantum Aether bei MENA-Banken {mena_b.get('pct', 0)} % "
            f"({mena_b.get('pq', 0)}/{mena_b.get('reachable', 0)}) und bei GCC-Behörden {gcc_g.get('pct', 0)} % "
            f"({gcc_g.get('pq', 0)}/{gcc_g.get('reachable', 0)}) hybrides X25519MLKEM768 — gegenüber {pq_pct} % weltweit ({pq}/{reachable}).{d_de}"
        )
        act_en = "Run a live wire-level check across public banking portals and API subdomains to close SAMA / NCA cryptographic migration gaps."
        act_ar = "نفّذ فحصاً حياً على مستوى سلك TLS لبوابات البنك ونطاقات الـ API الفرعية لإغلاق فجوات التحوّل الكمومي قبل متطلبات ساما (SAMA) والهيئة الوطنية للأمن السيبراني."
        act_de = "Prüfen Sie öffentliche Bankportale und API-Subdomains live auf TLS-Ebene, um SAMA-/NCA-Migrationslücken gezielt zu schließen."
    else:
        cloud = sectors.get("cloud-security") or {}
        title_en = f"Observatory Brief: Post-Quantum TLS Adoption Signal ({dom or today_iso})"
        title_ar = f"بيان المرصد: تحليل حي لترند التشفير ما بعد الكم ({dom or today_iso})"
        title_de = f"Observatoriums-Briefing: Post-Quanten-TLS-Trendanalyse ({dom or today_iso})"
        obs_en = (
            f"Across {reachable} reachable public domains measured in week {week}, Quantum Aether observes {pq} ({pq_pct}%) "
            f"negotiating hybrid X25519MLKEM768 while {classical} remain classical-only (cloud & security leaders at "
            f"{cloud.get('pct', 0)}%, remote MCP servers at {mcp_pct}%).{d_en}"
        )
        obs_ar = (
            f"عبر {reachable} نطاقاً عاماً مقاساً في الأسبوع {week}، يرصد Quantum Aether دعم {pq} نطاقاً ({pq_pct}%) "
            f"لتبادل المفاتيح الهجين X25519MLKEM768 مقابل بقاء {classical} نطاقاً على التشفير الكلاسيكي (قطاع السحابة والأمن عند "
            f"{cloud.get('pct', 0)}%، وخوادم MCP عند {mcp_pct}%).{d_ar}"
        )
        obs_de = (
            f"Unter {reachable} in Woche {week} gemessenen öffentlichen Domains beobachtet Quantum Aether {pq} ({pq_pct} %) "
            f"mit hybridem X25519MLKEM768, während {classical} rein klassisch bleiben (Cloud & Security bei "
            f"{cloud.get('pct', 0)} %, Remote-MCP-Server bei {mcp_pct} %).{d_de}"
        )
        act_en = "Test your primary domain and API endpoints live to verify whether X25519MLKEM768 is actually negotiated — not merely supported behind classical preference."
        act_ar = "افحص نطاقك الرئيسي ونطاقات الـ API الآن للتأكد من تفاوض الخادم فعلياً على X25519MLKEM768، وليس مجرد دعم نظري يتراجع للتشفير الكلاسيكي."
        act_de = "Prüfen Sie Ihre Haupt- und API-Domains live, ob X25519MLKEM768 tatsächlich ausgehandelt wird und nicht durch klassische Server-Präferenz herabgestuft wird."

    stmt_en = (
        f"A trending post by @{handle} on X ({likes} likes, {rts} reposts) brought renewed attention to "
        f"{TOPIC_META.get(topic, TOPIC_META['pqc'])['en']}: \"{excerpt}\""
    )
    stmt_ar = (
        f"أثار منشور متداول للحساب @{handle} على منصة X ({likes} إعجاباً، {rts} إعادة نشر) نقاشاً واسعاً حول "
        f"{TOPIC_META.get(topic, TOPIC_META['pqc'])['ar']}: «{excerpt}»"
    )
    stmt_de = (
        f"Ein viel beachteter Beitrag von @{handle} auf X ({likes} Likes, {rts} Reposts) lenkt den Fokus auf "
        f"{TOPIC_META.get(topic, TOPIC_META['pqc'])['de']}: „{excerpt}“"
    )

    slug = slugify(f"{topic}-{dom or 'x-signal'}", tweet_id)
    return {
        "slug": slug,
        "tweet_id": tweet_id,
        "topic": topic,
        "author_handle": handle,
        "author_name": author_name,
        "tweet_url": tweet_url,
        "tweet_text": clean_tweet_excerpt(raw_text, 480),
        "tweet_created_at": str(tweet.get("created_at") or ""),
        "likes": likes,
        "retweets": rts,
        "replies": replies,
        "impressions": impressions,
        "score": score,
        "verified_domain": dom,
        "domain_tls": domain_tls or {},
        "metrics": metrics,
        "title_en": title_en,
        "title_ar": title_ar,
        "title_de": title_de,
        "statement_en": stmt_en,
        "statement_ar": stmt_ar,
        "statement_de": stmt_de,
        "observatory_en": obs_en,
        "observatory_ar": obs_ar,
        "observatory_de": obs_de,
        "action_en": act_en,
        "action_ar": act_ar,
        "action_de": act_de,
        "status": "published",
        "published_at": _now_iso(),
    }


def save_brief(conn: sqlite3.Connection, brief: dict) -> bool:
    """Insert a brief if tweet_id is not already stored. Returns True when inserted."""
    init(conn)
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO adoption_briefs (
            slug, tweet_id, topic, author_handle, author_name, tweet_url, tweet_text, tweet_created_at,
            likes, retweets, replies, impressions, score, verified_domain, domain_tls_json, metrics_json,
            title_en, title_ar, title_de, statement_en, statement_ar, statement_de,
            observatory_en, observatory_ar, observatory_de, action_en, action_ar, action_de,
            status, published_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            brief["slug"], brief["tweet_id"], brief["topic"], brief["author_handle"], brief.get("author_name", ""),
            brief["tweet_url"], brief["tweet_text"], brief.get("tweet_created_at", ""),
            int(brief.get("likes", 0)), int(brief.get("retweets", 0)), int(brief.get("replies", 0)),
            int(brief.get("impressions", 0)), float(brief.get("score", 0.0)),
            brief.get("verified_domain", ""),
            json.dumps(brief.get("domain_tls") or {}, ensure_ascii=False),
            json.dumps(brief.get("metrics") or {}, ensure_ascii=False),
            brief["title_en"], brief["title_ar"], brief["title_de"],
            brief["statement_en"], brief["statement_ar"], brief["statement_de"],
            brief["observatory_en"], brief["observatory_ar"], brief["observatory_de"],
            brief["action_en"], brief["action_ar"], brief["action_de"],
            brief.get("status", "published"), brief.get("published_at") or _now_iso(),
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def _row_to_brief(row: sqlite3.Row | tuple) -> dict:
    keys = (
        "slug", "tweet_id", "topic", "author_handle", "author_name", "tweet_url", "tweet_text", "tweet_created_at",
        "likes", "retweets", "replies", "impressions", "score", "verified_domain", "domain_tls_json", "metrics_json",
        "title_en", "title_ar", "title_de", "statement_en", "statement_ar", "statement_de",
        "observatory_en", "observatory_ar", "observatory_de", "action_en", "action_ar", "action_de",
        "status", "published_at",
    )
    d = dict(zip(keys, row))
    try:
        d["domain_tls"] = json.loads(d.pop("domain_tls_json") or "{}")
    except ValueError:
        d["domain_tls"] = {}
    try:
        d["metrics"] = json.loads(d.pop("metrics_json") or "{}")
    except ValueError:
        d["metrics"] = {}
    d["day"] = (d.get("published_at") or "")[:10]
    d["topic_label"] = TOPIC_META.get(d["topic"], TOPIC_META["pqc"])
    return d


def list_briefs(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    try:
        init(conn)
        rows = conn.execute(
            """
            SELECT slug, tweet_id, topic, author_handle, author_name, tweet_url, tweet_text, tweet_created_at,
                   likes, retweets, replies, impressions, score, verified_domain, domain_tls_json, metrics_json,
                   title_en, title_ar, title_de, statement_en, statement_ar, statement_de,
                   observatory_en, observatory_ar, observatory_de, action_en, action_ar, action_de,
                   status, published_at
            FROM adoption_briefs
            WHERE status = 'published'
            ORDER BY published_at DESC, score DESC
            LIMIT ?
            """,
            (max(1, min(int(limit), 100)),),
        ).fetchall()
        return [_row_to_brief(r) for r in rows]
    except sqlite3.Error:
        return []


def get_brief(conn: sqlite3.Connection, slug: str) -> dict | None:
    try:
        init(conn)
        row = conn.execute(
            """
            SELECT slug, tweet_id, topic, author_handle, author_name, tweet_url, tweet_text, tweet_created_at,
                   likes, retweets, replies, impressions, score, verified_domain, domain_tls_json, metrics_json,
                   title_en, title_ar, title_de, statement_en, statement_ar, statement_de,
                   observatory_en, observatory_ar, observatory_de, action_en, action_ar, action_de,
                   status, published_at
            FROM adoption_briefs
            WHERE slug = ? AND status = 'published'
            """,
            (slug,),
        ).fetchone()
        return _row_to_brief(row) if row else None
    except sqlite3.Error:
        return None


def existing_tweet_ids(conn: sqlite3.Connection) -> set[str]:
    try:
        init(conn)
        return {str(r[0]) for r in conn.execute("SELECT tweet_id FROM adoption_briefs").fetchall()}
    except sqlite3.Error:
        return set()


def published_today_count(conn: sqlite3.Connection) -> int:
    try:
        init(conn)
        day = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        row = conn.execute("SELECT COUNT(*) FROM adoption_briefs WHERE published_at LIKE ?", (f"{day}%",)).fetchone()
        return int(row[0] or 0)
    except sqlite3.Error:
        return 0


def ping_indexnow_for_briefs(
    slugs: list[str],
    *,
    base_url: str = "https://ather-quantum.com",
    key_path: str = "/var/www/quantum_saas/data/indexnow.key",
) -> tuple[bool, str]:
    if not slugs:
        return True, "no_slugs"
    kp = Path(key_path)
    if not kp.exists():
        return False, "missing_key"
    key = kp.read_text(encoding="utf-8").strip()
    if not key:
        return False, "empty_key"
    base = base_url.rstrip("/")
    host = urllib.parse.urlsplit(base).hostname or "ather-quantum.com"
    urls = [
        f"{base}/adoption",
        f"{base}/adoption?lang=ar",
        f"{base}/adoption?lang=de",
        f"{base}/adoption/briefs",
        f"{base}/adoption/briefs?lang=ar",
        f"{base}/adoption/briefs?lang=de",
    ]
    for slug in slugs:
        urls.extend([
            f"{base}/adoption/briefs/{slug}",
            f"{base}/adoption/briefs/{slug}?lang=ar",
            f"{base}/adoption/briefs/{slug}?lang=de",
        ])
    payload = json.dumps({
        "host": host,
        "key": key,
        "keyLocation": f"{base}/{key}.txt",
        "urlList": urls,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "QuantumAether-IndexNow/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200 <= resp.status < 300, f"HTTP {resp.status} ({len(urls)} URLs)"
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"
