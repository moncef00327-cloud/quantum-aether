#!/usr/bin/env python3
"""LinkedIn DACH MSP Radar (Human-in-the-Loop, Compliant, Zero Auto-Posting).

Helps the owner find recent DACH NISG 2026 / NIS2 / IT-Dienstleister LinkedIn
posts, run live Quantum Aether TLS scans on each company's domain, classify the
result into actionable buckets, and generate ready-to-copy German comments or
private DMs (never auto-posts, never logs into or scrapes LinkedIn behind walls).

Priority buckets:
  1. HYBRID_WRONG_ORDER     -> PUBLIC_COMMENT (PQ supported, classical preferred)
  2. CERT_OR_HANDSHAKE_FAIL -> DM_ONLY        (Never embarrass publicly!)
  3. CLASSICAL_TLS12        -> PUBLIC_COMMENT (TLS 1.2 only, no PQ)
  4. CLASSICAL_TLS13        -> PUBLIC_COMMENT (TLS 1.3 classical, no PQ)
  5. PQ_OK                  -> SKIP           (Already negotiates PQ hybrid)

Usage:
  python3 tools/linkedin_radar.py --links
  python3 tools/linkedin_radar.py --discover --limit 10
  python3 tools/linkedin_radar.py --input /root/outreach/linkedin_targets.txt
  python3 tools/linkedin_radar.py --domains acme.at muster-it.de
  python3 tools/linkedin_radar.py --mark-sent acme.at
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import quantum_vuln_scanner as qs  # noqa: E402

DEFAULT_INPUT = "/root/outreach/linkedin_targets.txt"
DEFAULT_OUT_DIR = "/root/outreach"
DEFAULT_STATE = os.path.join(os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas"), "linkedin_radar_state.json")
USER_AGENT = "Mozilla/5.0 (compatible; QuantumAetherLinkedInRadar/1.0; +https://ather-quantum.com/partners)"

# Pre-built 1-click LinkedIn Post Search URLs (Past Month, sorted by latest)
LINKEDIN_POST_SEARCHES: list[tuple[str, str]] = [
    ("AT · NISG 2026 + Wien", '"NISG 2026" Wien'),
    ("AT · NISG 2026 + IT-Dienstleister", '"NISG 2026" "IT-Dienstleister"'),
    ("AT · NIS2 Audit + Wien", '"NIS2 Audit" Wien'),
    ("DE · NIS2 Audit + München", '"NIS2 Audit" München'),
    ("CH · NIS2 Audit + Zürich", '"NIS2 Audit" Zürich'),
    ("AT · IT-Dienstleister + NIS2 + Wien", '"IT-Dienstleister" NIS2 Wien'),
    ("DE · IT-Dienstleister + NIS2 + München", '"IT-Dienstleister" NIS2 München'),
    ("CH · IT-Dienstleister + NIS2 + Zürich", '"IT-Dienstleister" NIS2 Zürich'),
    ("DACH · Systemhaus + NIS2", '"Systemhaus" NIS2'),
]

# Public web-index queries (DuckDuckGo HTML, public indexed snippets only — no LinkedIn login)
PUBLIC_DISCOVERY_QUERIES: list[str] = [
    'site:linkedin.com/posts "NISG 2026" Wien',
    'site:linkedin.com/posts "NIS2" "IT-Dienstleister" Wien',
    'site:linkedin.com/posts "NIS2 Audit" München',
    'site:linkedin.com/posts "NIS2" "IT-Dienstleister" München',
    'site:linkedin.com/posts "NIS2" "IT-Dienstleister" Zürich',
]

EXCLUDED_SNIPPET_HOSTS = frozenset({
    "linkedin.com", "www.linkedin.com", "lnkd.in", "duckduckgo.com", "google.com",
    "youtube.com", "youtu.be", "github.com", "wikipedia.org", "heise.de", "golem.de",
    "bsi.bund.de", "wko.at", "cert.at", "nis.gv.at", "bmf.gv.at", "europa.eu",
    "ather-quantum.com", "x.com", "twitter.com", "facebook.com", "instagram.com",
})

DOMAIN_IN_TEXT_RE = re.compile(r"\b(?:https?://)?(?:www\.)?([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.(?:at|de|ch))\b", re.I)

PRIORITY_ORDER = {
    "HYBRID_WRONG_ORDER": 1,
    "CERT_OR_HANDSHAKE_FAIL": 2,
    "CLASSICAL_TLS12": 3,
    "CLASSICAL_TLS13": 4,
    "PQ_OK": 5,
}

BUCKET_LABELS = {
    "HYBRID_WRONG_ORDER": "P1 · Hybrid unterstützt, aber falsche Präferenz (Öffentlicher Kommentar)",
    "CERT_OR_HANDSHAKE_FAIL": "P2 · Zertifikat/Handshake fehlgeschlagen (NUR Privatnachricht / DM!)",
    "CLASSICAL_TLS12": "P3 · Klassisch TLS 1.2 (Öffentlicher Kommentar)",
    "CLASSICAL_TLS13": "P4 · Klassisch TLS 1.3 (Öffentlicher Kommentar)",
    "PQ_OK": "P5 · Bereits PQ-Hybrid aktiv (Überspringen)",
}

FOLLOW_UP_REPLY_DE = (
    "Gern — hier ist der direkte Messbeleg für Ihren Endpunkt: "
    "https://ather-quantum.com/?domain={domain}&lang=de . "
    "Falls Sie das Thema für Ihre Kunden vor NISG 2026 / NIS2 sauber dokumentieren möchten: "
    "Wir erstellen einmalig einen kostenlosen White-Label-Bericht für genau eine Kundendomain "
    "(Ampel-PDF + Ed25519-signierte Belege). Wenn das Format passt, deckt der Pilot für 290 € "
    "die übrigen 49 Hostnamen — Lieferung binnen 5 Werktagen "
    "(https://ather-quantum.com/partners/msp-offer?lang=de)."
)


def linkedin_post_search_url(query: str) -> str:
    """Build a direct LinkedIn Posts search URL (past month, sorted by date)."""
    params = urllib.parse.urlencode({
        "keywords": query,
        "datePosted": '"past-month"',
        "sortBy": '"date_posted"',
    })
    return f"https://www.linkedin.com/search/results/content/?{params}"


def build_search_links() -> list[dict]:
    return [
        {"label": label, "query": query, "url": linkedin_post_search_url(query)}
        for label, query in LINKEDIN_POST_SEARCHES
    ]


def _extract_domain(raw: str) -> str | None:
    s = (raw or "").strip()
    if not s:
        return None
    if "://" in s:
        host = (urllib.parse.urlsplit(s).hostname or "").strip().lower()
    else:
        host = s.split("/")[0].split(":")[0].strip().lower()
    host = host.removeprefix("www.").rstrip(".")
    if not host or "." not in host:
        return None
    try:
        return qs.normalize_domain(host)
    except Exception:
        return None


def parse_target_lines(lines: list[str]) -> list[dict]:
    """Parse target entries from text lines.

    Supported formats:
      example.at
      https://www.example.at/impressum
      example.at | https://www.linkedin.com/posts/... | Author / City note
    """
    targets: list[dict] = []
    seen: set[str] = set()
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        domain = _extract_domain(parts[0])
        if not domain or domain in seen:
            continue
        seen.add(domain)
        post_url = ""
        note = ""
        for p in parts[1:]:
            if "linkedin.com/" in p.lower() and not post_url:
                post_url = p
            elif p:
                note = f"{note} · {p}" if note else p
        targets.append({
            "domain": domain,
            "post_url": post_url,
            "note": note,
            "source": "manual",
        })
    return targets


def _strip_tags(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw or ""))).strip()


def parse_ddg_linkedin_results(html_body: str) -> list[dict]:
    """Extract public LinkedIn post URLs, snippets, and any mentioned DACH domains from DDG HTML."""
    results: list[dict] = []
    seen_urls: set[str] = set()
    # DuckDuckGo HTML renders each result block with class="result__a" and optional class="result__snippet"
    blocks = re.split(r'<div[^>]+class="[^"]*\bresult\b[^"]*"', html_body or "")
    for blk in blocks[1:]:
        m_link = re.search(r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', blk, re.I | re.S)
        if not m_link:
            continue
        raw_href, raw_title = m_link.group(1), m_link.group(2)
        m_uddg = re.search(r"uddg=(https?%3A%2F%2F[^&]+)", raw_href)
        url = urllib.parse.unquote(m_uddg.group(1)) if m_uddg else html.unescape(raw_href)
        if "linkedin.com/posts/" not in url.lower() and "linkedin.com/pulse/" not in url.lower():
            continue
        clean_url = url.split("?")[0]
        if clean_url in seen_urls:
            continue
        seen_urls.add(clean_url)
        m_snip = re.search(r'class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</(?:a|div|span)>', blk, re.I | re.S)
        title = _strip_tags(raw_title)
        snippet = _strip_tags(m_snip.group(1)) if m_snip else ""
        mentioned: list[str] = []
        for cand in DOMAIN_IN_TEXT_RE.findall(f"{title} {snippet}"):
            dom = _extract_domain(cand)
            if dom and dom not in EXCLUDED_SNIPPET_HOSTS and dom not in mentioned:
                mentioned.append(dom)
        results.append({
            "post_url": clean_url,
            "title": title,
            "snippet": snippet,
            "domains": mentioned,
        })
    return results


def discover_public_linkedin_posts(
    queries: list[str] | None = None,
    timeout: float = 8.0,
    fetcher=None,
) -> dict:
    """Query public DuckDuckGo HTML for indexed LinkedIn posts.

    Strictly respects rate limits / anti-bot responses: stops immediately if
    blocked rather than retrying or attempting to bypass any challenge.
    """
    posts: list[dict] = []
    seen_urls: set[str] = set()
    blocked_reason: str | None = None

    def _default_fetch(url: str) -> tuple[int, str]:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "de-AT,de;q=0.9,en;q=0.8"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(512_000).decode("utf-8", "replace")

    do_fetch = fetcher or _default_fetch
    for q in (queries or PUBLIC_DISCOVERY_QUERIES):
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(q)
        try:
            status, body = do_fetch(url)
        except urllib.error.HTTPError as exc:
            if exc.code in (202, 403, 429):
                blocked_reason = f"Public search engine rate-limited/challenged (HTTP {exc.code}); use the 1-click LinkedIn links below."
                break
            continue
        except Exception as exc:
            blocked_reason = f"Public search fetch unavailable ({exc}); use the 1-click LinkedIn links below."
            break
        lower = body.lower()
        if status in (202, 403, 429) or "anomaly-modal" in lower or "bots use duckduckgo" in lower or "captcha" in lower:
            blocked_reason = f"Public search engine presented a rate-limit/bot challenge (HTTP {status}); stopped cleanly without bypass."
            break
        for item in parse_ddg_linkedin_results(body):
            if item["post_url"] not in seen_urls:
                seen_urls.add(item["post_url"])
                item["query"] = q
                posts.append(item)
    return {"posts": posts, "blocked_reason": blocked_reason}


def _failure_reason_de(scan: dict | None, error: str | None) -> str:
    if error:
        low = error.lower()
        if "timeout" in low or "timed out" in low:
            return "Zeitüberschreitung beim TLS-Handshake"
        if "dns" in low or "resolve" in low or "name" in low:
            return "DNS-/Verbindungsfehler"
        return "TLS-Handshake-Fehler"
    cert = (scan or {}).get("certificate") or {}
    if cert.get("days_left") is not None and cert["days_left"] < 0:
        return "Zertifikat abgelaufen"
    if cert.get("hostname_match") is False:
        return "Hostname-Abweichung im Zertifikat"
    if cert.get("chain_valid") is False or cert.get("verified") is False:
        return "Zertifikatskette unvollständig oder nicht vertrauenswürdig"
    return "TLS- oder Zertifikatsprüfung fehlgeschlagen"


def classify_and_draft(domain: str, scan: dict | None = None, error: str | None = None) -> dict:
    """Classify one scanned domain into Boardy's buckets and draft the exact German outreach text."""
    if error or not scan:
        reason = _failure_reason_de(scan, error)
        dm = (
            f"Kurzer kollegialer Hinweis zu {domain}: Bei unserer öffentlichen TLS-Messung auf Port 443 "
            f"schlug die Prüfung fehl ({reason}). Ich wollte das bewusst nicht öffentlich in den Kommentaren "
            f"schreiben. Wenn hilfreich, schicke ich Ihnen gern das Messprotokoll inkl. signiertem Prüfbeleg — unverbindlich."
        )
        return {
            "domain": domain,
            "bucket": "CERT_OR_HANDSHAKE_FAIL",
            "priority": PRIORITY_ORDER["CERT_OR_HANDSHAKE_FAIL"],
            "channel": "DM_ONLY",
            "grade": "F",
            "tls_version": None,
            "group": None,
            "pq_supported_group": None,
            "summary": reason,
            "draft_de": dm,
            "follow_up_de": FOLLOW_UP_REPLY_DE.format(domain=domain),
        }

    kx = scan.get("key_exchange") or {}
    cert = scan.get("certificate") or {}
    grade = scan.get("grade") or "F"
    tls_ver = kx.get("version") or cert.get("negotiated_version") or "TLS"
    group = kx.get("group") or "klassisch"
    pq_pref_bug = bool(not kx.get("pq") and kx.get("pq_supported_not_preferred"))
    pq_sup_grp = kx.get("pq_supported_group") or "X25519MLKEM768"

    if grade == "F" or not cert.get("verified", True) or kx.get("error"):
        reason = _failure_reason_de(scan, kx.get("error"))
        dm = (
            f"Kurzer kollegialer Hinweis zu {domain}: Bei unserer öffentlichen TLS-Messung auf Port 443 "
            f"schlug die Prüfung fehl ({reason}). Ich wollte das bewusst nicht öffentlich in den Kommentaren "
            f"schreiben. Wenn hilfreich, schicke ich Ihnen gern das Messprotokoll inkl. signiertem Prüfbeleg — unverbindlich."
        )
        return {
            "domain": domain,
            "bucket": "CERT_OR_HANDSHAKE_FAIL",
            "priority": PRIORITY_ORDER["CERT_OR_HANDSHAKE_FAIL"],
            "channel": "DM_ONLY",
            "grade": grade,
            "tls_version": tls_ver,
            "group": group,
            "pq_supported_group": pq_sup_grp if pq_pref_bug else None,
            "summary": reason,
            "draft_de": dm,
            "follow_up_de": FOLLOW_UP_REPLY_DE.format(domain=domain),
        }

    if kx.get("pq") and not kx.get("hrr"):
        return {
            "domain": domain,
            "bucket": "PQ_OK",
            "priority": PRIORITY_ORDER["PQ_OK"],
            "channel": "SKIP",
            "grade": grade,
            "tls_version": tls_ver,
            "group": group,
            "pq_supported_group": group,
            "summary": f"{tls_ver} · {group} aktiv (Grade {grade})",
            "draft_de": (
                f"Stark: Wir haben {domain} gerade geprüft — {tls_ver} verhandelt bereits hybrides {group}. "
                f"Bei vielen DACH-IT-Dienstleistern ist das aktuell noch nicht aktiv."
            ),
            "follow_up_de": FOLLOW_UP_REPLY_DE.format(domain=domain),
        }

    if pq_pref_bug:
        comment = (
            f"Wir haben Ihren Endpunkt gemessen: TLS 1.3, {pq_sup_grp} wird unterstützt, "
            f"aber {group} steht in der Präferenzliste davor. Chrome, Firefox und Safari verhandeln "
            f"damit derzeit wieder klassisch. Heute kein Bruch, aber genau die Lücke, die bei einer NIS2-Prüfung auffällt."
        )
        return {
            "domain": domain,
            "bucket": "HYBRID_WRONG_ORDER",
            "priority": PRIORITY_ORDER["HYBRID_WRONG_ORDER"],
            "channel": "PUBLIC_COMMENT",
            "grade": grade,
            "tls_version": tls_ver,
            "group": group,
            "pq_supported_group": pq_sup_grp,
            "summary": f"{tls_ver} · {pq_sup_grp} unterstützt, aber {group} bevorzugt (Grade {grade})",
            "draft_de": comment,
            "follow_up_de": FOLLOW_UP_REPLY_DE.format(domain=domain),
        }

    if tls_ver == "TLSv1.2":
        comment = (
            f"Wir haben Ihren Endpunkt gemessen: Derzeit wird noch TLS 1.2 mit klassischem Schlüsselaustausch "
            f"({group}) verhandelt (noch kein TLS 1.3 / X25519MLKEM768). Läuft produktiv, ist aber bei einer "
            f"NISG-2026-/NIS2-Prüfung erfahrungsgemäß einer der ersten offenen Punkte in der Transport-Kryptografie."
        )
        return {
            "domain": domain,
            "bucket": "CLASSICAL_TLS12",
            "priority": PRIORITY_ORDER["CLASSICAL_TLS12"],
            "channel": "PUBLIC_COMMENT",
            "grade": grade,
            "tls_version": tls_ver,
            "group": group,
            "pq_supported_group": None,
            "summary": f"TLS 1.2 · {group} (Grade {grade}, Warnung TLS12_ONLY)",
            "draft_de": comment,
            "follow_up_de": FOLLOW_UP_REPLY_DE.format(domain=domain),
        }

    comment = (
        f"Wir haben Ihren Endpunkt gemessen: TLS 1.3 mit klassischem Schlüsselaustausch ({group}), "
        f"noch kein hybrides X25519MLKEM768. Technisch stabil, aber bei der Frage nach dem Stand der Technik "
        f"bzw. dem Krypto-Nachweis für NISG 2026 / NIS2 taucht genau dieser Punkt auf — und ist am "
        f"Proxy/Loadbalancer meist schnell umgestellt."
    )
    return {
        "domain": domain,
        "bucket": "CLASSICAL_TLS13",
        "priority": PRIORITY_ORDER["CLASSICAL_TLS13"],
        "channel": "PUBLIC_COMMENT",
        "grade": grade,
        "tls_version": tls_ver,
        "group": group,
        "pq_supported_group": None,
        "summary": f"{tls_ver} · {group} klassisch (Grade {grade})",
        "draft_de": comment,
        "follow_up_de": FOLLOW_UP_REPLY_DE.format(domain=domain),
    }


def scan_targets(
    targets: list[dict],
    *,
    scanner=None,
    timeout: float = 8.0,
    workers: int = 5,
) -> list[dict]:
    do_scan = scanner or (lambda d: qs.scan(d, timeout=timeout, all_endpoints=False, check_legacy=False))

    def _one(t: dict) -> dict:
        dom = t["domain"]
        try:
            res = do_scan(dom)
            item = classify_and_draft(dom, scan=res)
        except Exception as exc:
            item = classify_and_draft(dom, scan=None, error=str(exc))
        item["post_url"] = t.get("post_url", "")
        item["note"] = t.get("note", "")
        item["source"] = t.get("source", "manual")
        item["scanned_at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return item

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(workers, len(targets) or 1))) as pool:
        results = list(pool.map(_one, targets))
    results.sort(key=lambda r: (r["priority"], r["domain"]))
    return results


def load_state(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        return {"seen": {}, "sent": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("seen", {})
            data.setdefault("sent", {})
            return data
    except Exception:
        pass
    return {"seen": {}, "sent": {}}


def save_state(path: str, state: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def render_markdown_brief(
    results: list[dict],
    *,
    discovered_posts: list[dict] | None = None,
    blocked_reason: str | None = None,
    sent_domains: set[str] | None = None,
    generated_utc: str | None = None,
) -> str:
    now_str = generated_utc or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sent_set = sent_domains or set()
    lines = [
        f"# LinkedIn DACH MSP Radar — {now_str}",
        "",
        "> **Human-in-the-loop only:** Keine automatischen Kommentare oder Nachrichten. "
        "Bei **P2 (F / Zertifikat/Handshake)** **NIEMALS** öffentlich kommentieren — nur als höfliche Privatnachricht (DM) senden.",
        "",
        "## 1) 1-Klick LinkedIn-Beitragssuche (letzter Monat, nach Datum)",
        "",
    ]
    for item in build_search_links():
        lines.append(f"- **{item['label']}** — [{item['query']}]({item['url']})")
    lines.append("")

    if blocked_reason:
        lines.extend([
            "## 2) Öffentliche Web-Index-Suche",
            "",
            f"- Hinweis: {blocked_reason}",
            "",
        ])
    elif discovered_posts:
        lines.extend([
            f"## 2) Gefundene öffentliche LinkedIn-Beiträge ({len(discovered_posts)})",
            "",
        ])
        for p in discovered_posts[:20]:
            doms = ", ".join(p.get("domains") or []) or "Domain manuell aus Profil/Impressum prüfen"
            lines.append(f"- [{p['title'] or p['post_url']}]({p['post_url']}) — `{doms}`")
            if p.get("snippet"):
                lines.append(f"  > {p['snippet'][:220]}")
        lines.append("")

    lines.extend([
        f"## 3) Gescannte Ziele & fertige deutsche Entwürfe ({len(results)})",
        "",
    ])
    if not results:
        lines.append("_Noch keine Domains gescannt. Tragen Sie bis zu 10 Domains in `/root/outreach/linkedin_targets.txt` ein und starten Sie das Skript erneut._")
        lines.append("")
        return "\n".join(lines)

    for idx, r in enumerate(results, 1):
        already = " ✅ _(bereits kontaktiert)_" if r["domain"] in sent_set else ""
        ch_badge = "🔒 **NUR DM (nicht öffentlich!)**" if r["channel"] == "DM_ONLY" else (
            "💬 **Öffentlicher Kommentar**" if r["channel"] == "PUBLIC_COMMENT" else "⏭️ **Überspringen (bereits PQ)**"
        )
        lines.extend([
            f"### {idx}. `{r['domain']}` — {BUCKET_LABELS[r['bucket']]}{already}",
            f"- **Kanal:** {ch_badge}",
            f"- **Messung:** {r['summary']} · [Live-Check](https://ather-quantum.com/?domain={r['domain']}&lang=de)",
        ])
        if r.get("post_url"):
            lines.append(f"- **LinkedIn-Beitrag:** {r['post_url']}")
        if r.get("note"):
            lines.append(f"- **Notiz:** {r['note']}")
        lines.extend([
            "",
            "**Text zum Kopieren (ohne Link im Erstkommentar):**",
            "```text",
            r["draft_de"],
            "```",
            "",
            "**Antwort bei Rückfrage (1 kostenloser Kundenbericht einmalig + 290 € für übrige 49 Hostnamen, 5 Werktage):**",
            "```text",
            r["follow_up_de"],
            "```",
            "",
        ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LinkedIn DACH MSP Radar (compliant human-in-the-loop TLS proof + draft comments)")
    parser.add_argument("--links", action="store_true", help="Print 1-click LinkedIn Post Search URLs and exit")
    parser.add_argument("--discover", action="store_true", help="Optionally query public web index (DuckDuckGo HTML) for indexed LinkedIn posts")
    parser.add_argument("--input", default=DEFAULT_INPUT, help=f"Path to manual targets file (default: {DEFAULT_INPUT})")
    parser.add_argument("--domains", nargs="*", default=[], help="Additional domains to scan directly on the CLI")
    parser.add_argument("--limit", type=int, default=15, help="Max targets to scan in one run (default: 15)")
    parser.add_argument("--rescan", action="store_true", help="Include domains already marked as sent")
    parser.add_argument("--mark-sent", nargs="*", default=[], help="Mark domain(s) as already commented/DMed and exit")
    parser.add_argument("--state", default=DEFAULT_STATE, help=f"State JSON path (default: {DEFAULT_STATE})")
    parser.add_argument("--out", default="", help="Output Markdown brief path (default: /root/outreach/linkedin-radar-YYYY-MM-DD.md)")
    parser.add_argument("--timeout", type=float, default=8.0, help="TLS scan timeout in seconds")
    args = parser.parse_args(argv)

    if args.links:
        for item in build_search_links():
            print(f"{item['label']}\n  {item['url']}\n")
        return 0

    state = load_state(args.state)
    if args.mark_sent:
        now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for raw in args.mark_sent:
            dom = _extract_domain(raw)
            if dom:
                state["sent"][dom] = now_iso
                print(f"marked sent: {dom} ({now_iso})")
        save_state(args.state, state)
        return 0

    targets: list[dict] = []
    seen_doms: set[str] = set()

    if args.input and Path(args.input).is_file():
        for t in parse_target_lines(Path(args.input).read_text(encoding="utf-8").splitlines()):
            if t["domain"] not in seen_doms:
                seen_doms.add(t["domain"])
                targets.append(t)

    for raw in args.domains:
        dom = _extract_domain(raw)
        if dom and dom not in seen_doms:
            seen_doms.add(dom)
            targets.append({"domain": dom, "post_url": "", "note": "", "source": "cli"})

    discovered_posts: list[dict] = []
    blocked_reason: str | None = None
    if args.discover:
        disc = discover_public_linkedin_posts(timeout=args.timeout)
        discovered_posts = disc["posts"]
        blocked_reason = disc["blocked_reason"]
        for p in discovered_posts:
            for dom in p.get("domains") or []:
                if dom not in seen_doms:
                    seen_doms.add(dom)
                    targets.append({
                        "domain": dom,
                        "post_url": p["post_url"],
                        "note": p.get("title", "")[:120],
                        "source": "public_index",
                    })

    sent_set = set(state.get("sent", {}).keys())
    if not args.rescan:
        targets = [t for t in targets if t["domain"] not in sent_set]
    targets = targets[: max(0, args.limit)]

    results = scan_targets(targets, timeout=args.timeout) if targets else []
    for r in results:
        state["seen"][r["domain"]] = {
            "bucket": r["bucket"],
            "grade": r["grade"],
            "scanned_at": r["scanned_at"],
            "post_url": r.get("post_url", ""),
        }
    save_state(args.state, state)

    out_path = args.out or os.path.join(DEFAULT_OUT_DIR, f"linkedin-radar-{dt.date.today().isoformat()}.md")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    md = render_markdown_brief(
        results,
        discovered_posts=discovered_posts,
        blocked_reason=blocked_reason,
        sent_domains=sent_set,
    )
    Path(out_path).write_text(md, encoding="utf-8")

    counts: dict[str, int] = {}
    for r in results:
        counts[r["bucket"]] = counts.get(r["bucket"], 0) + 1
    summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "none"
    print(f"brief={out_path} scanned={len(results)} discovered_posts={len(discovered_posts)} buckets=({summary})")
    if blocked_reason:
        print(f"notice: {blocked_reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
