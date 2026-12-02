#!/usr/bin/env python3
"""Build the German MSP Pilot deliverable (HTML + PDF + signed v1 JWS receipts bundle).

Fulfills the MSP Pilot offer (up to 50 hostnames, German Ampel report with TLS version,
hybrid PQ key exchange, certificate summary, prioritized actions, signed Ed25519 JWS
receipts for NIS2 documentation, and optional partner logo).

Examples:
    python3 tools/build_pilot_report.py --org "Musterkunde GmbH" --hosts-file hosts.txt \\
        --partner-name "Muster IT GmbH" --logo partner.png --out /root/audits/pilot1

    python3 tools/build_pilot_report.py --org "Musterkunde GmbH" --domain musterkunde.at \\
        --max-hosts 50 --out /root/audits/pilot1
"""
import argparse
import base64
import concurrent.futures
import datetime as dt
import hashlib
import html
import inspect
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asn  # noqa: E402
import discovery  # noqa: E402
import guides  # noqa: E402
import qrisk  # noqa: E402
import quantum_vuln_scanner as qs  # noqa: E402
import receipts  # noqa: E402

BASE_URL = "https://ather-quantum.com"
ENV_FILE = "/etc/quantum_saas.env"
ASN_DB = os.environ.get("QS_ASN_DB", "/var/lib/quantum_saas/ip2asn-v4.tsv.gz")
CHROMIUM = os.environ.get("CHROME_BIN", os.path.expanduser("~/.cache/ms-playwright/chromium-1140/chrome-linux/chrome"))
OTS_BIN = os.environ.get("QS_OTS_BIN", "/opt/ots-venv/bin/ots")
TSA_URLS = ("https://freetsa.org/tsr", "https://timestamp.sectigo.com")
DEFAULT_MAX_HOSTS = 50
PILOT_PRICE_EUR = 290
LEGAL_ENTITY_SHORT = "Quantum Aether — ather-quantum.com"
LEGAL_ENTITY_FULL = "Quantum Aether — ather-quantum.com"

HIGH_PRIORITY_TOKENS = (
    "login", "auth", "sso", "id", "account", "api", "online", "banking", "portal",
    "secure", "pay", "vpn", "mobile", "app", "mail", "webmail", "remote", "connect",
    "kunde", "customer", "my", "access", "service", "client", "erp", "crm", "admin",
    "mcp", "a2a", "agent",
)


def load_env(path: str = ENV_FILE) -> None:
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(text or "pilot").lower()).strip("-")
    return s[:48] or "pilot"


def parse_hosts_list(raw_lines: list[str], max_hosts: int = DEFAULT_MAX_HOSTS) -> list[tuple[str, int]]:
    """Parse newline-separated hosts (`host` or `host:port`), deduplicating and capping at `max_hosts`."""
    seen = set()
    targets: list[tuple[str, int]] = []
    for line in raw_lines:
        item = line.split("#", 1)[0].strip()
        if not item:
            continue
        clean_host, clean_port, sub = receipts.parse_host_port_input(item)
        if sub in seen:
            continue
        seen.add(sub)
        targets.append((clean_host, clean_port))
        if len(targets) >= max_hosts:
            break
    return targets


def endpoint_priority(host: str, base_domain: str | None = None) -> str:
    prefix = host
    if base_domain and host.endswith("." + base_domain):
        prefix = host[: -(len(base_domain) + 1)]
    elif base_domain and host == base_domain:
        return "normal"
    labels = prefix.replace("-", ".").split(".")
    hit = any(lbl == tok or (len(tok) >= 4 and tok in lbl) for lbl in labels for tok in HIGH_PRIORITY_TOKENS)
    return "high" if hit else "normal"


def ampel_for_receipt(rcpt: dict) -> tuple[str, str, str]:
    """Map a receipt to the German traffic light: `(code, label, css_class)`. The Ampel is display,
    so the letter grade is recomputed from the signed facts (never read from the receipt)."""
    grade = receipts.display_grade(rcpt or {}, grade_version=receipts.GRADE_RULE_VERSION)
    if grade in ("A+", "A"):
        return ("green", f"KX: Grün ({grade})", "ampel-green")
    if grade in ("B", "C"):
        return ("yellow", f"KX: Gelb ({grade})", "ampel-yellow")
    return ("red", f"KX: Rot ({grade})", "ampel-red")


def auth_badge_for_receipt(rcpt: dict) -> tuple[str, str]:
    """Return `(label, css_class)` making certificate authentication status explicit inside the grade column."""
    audit = (rcpt or {}).get("tls_audit") or {}
    cert = audit.get("cert") or {}
    if not cert:
        return ("Auth: Kein Zertifikat", "auth-fail")
    if not (cert.get("chain_valid") and cert.get("hostname_match")):
        return ("Auth: Fehler", "auth-fail")
    if audit.get("pq_authentication"):
        return ("Auth: PQ", "ampel-green")
    kt = cert.get("key_type") or "Klassisch"
    return (f"Auth: Klassisch ({kt})", "auth-classical")


def _tsa_slug(url: str) -> str:
    """Stable filename token from a TSA URL (`https://timestamp.sectigo.com` → `sectigo`)."""
    host = (urllib.parse.urlparse(url).hostname or "tsa").lower()
    parts = [p for p in host.split(".") if p]
    if len(parts) >= 2:
        return parts[-2]
    return parts[0] if parts else "tsa"


def _extract_tsr_chain(openssl: str, tsr_path: Path, dest: Path, timeout: int) -> Path | None:
    """Best-effort: write certificates embedded in a `-cert` RFC 3161 reply. Never raises."""
    try:
        with tempfile.TemporaryDirectory(prefix="qa-tsa-chain-") as td:
            token = Path(td) / "token.der"
            subprocess.run(
                [openssl, "ts", "-reply", "-in", str(tsr_path), "-token_out", "-out", str(token)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=timeout,
            )
            pem = subprocess.check_output(
                [openssl, "pkcs7", "-inform", "DER", "-in", str(token), "-print_certs"],
                timeout=timeout,
                stderr=subprocess.DEVNULL,
            )
            text = pem.decode("ascii", "replace")
            if "BEGIN CERTIFICATE" not in text:
                return None
            dest.write_text(text, encoding="ascii")
            return dest
    except Exception:
        return None


def _rfc3161_entry(url: str, tsr_dest: Path, txt: str, receipts_name: str, chain_path: Path | None) -> dict:
    ts_m = re.search(r"Time stamp:\s*(.+)", txt)
    tsa_m = re.search(r"TSA:\s*(.+)", txt)
    entry = {
        "status": "granted",
        "tsa_url": url,
        "tsr_file": tsr_dest.name,
        "timestamp": ts_m.group(1).strip() if ts_m else "",
        "tsa_name": (tsa_m.group(1).strip()[:160] if tsa_m else ""),
        "cost": "free public RFC 3161 endpoint; no account or payment used",
        "verify_hint": (
            f"openssl ts -verify -data {receipts_name} -in {tsr_dest.name} "
            f"-CAfile <tsa-root.pem>"
            + (f" -untrusted {chain_path.name}" if chain_path else "")
        ),
    }
    if chain_path is not None:
        entry["chain_file"] = chain_path.name
    return entry


def anchor_receipts_bundle(
    receipts_path: str | Path,
    *,
    enable_rfc3161: bool = True,
    enable_ots: bool = True,
    tsa_urls: tuple[str, ...] = TSA_URLS,
    ots_bin: str = OTS_BIN,
    timeout: int = 12,
) -> dict:
    """Create independent third-party cryptographic witnesses for `<receipts_path>`:

    1. RFC 3161 trusted timestamp tokens from every *free public* TSA that grants
       a reply. The first success is `<receipts_path>.tsr`; further successes use
       `<receipts_path>.<tsa-slug>.tsr` and are listed under `rfc3161_additional`.
    2. OpenTimestamps Bitcoin Merkle anchor (`<receipts_path>.ots`).

    A TSA or OTS failure is recorded as `failed` / `skipped` and never raises,
    so a customer report is still delivered if a timestamp service is down.
    """
    rp = Path(receipts_path)
    raw = rp.read_bytes()
    sha256_hex = hashlib.sha256(raw).hexdigest()
    info: dict = {
        "schema": "quantum-aether-anchors/1.0",
        "artifact": rp.name,
        "sha256": sha256_hex,
        "rfc3161": {"status": "skipped"},
        "rfc3161_additional": [],
        "opentimestamps": {"status": "skipped"},
    }

    openssl = shutil.which("openssl")
    if enable_rfc3161 and openssl:
        with tempfile.TemporaryDirectory(prefix="qa-tsa-") as td:
            tsq = Path(td) / "req.tsq"
            try:
                subprocess.run(
                    [openssl, "ts", "-query", "-data", str(rp), "-sha256", "-cert", "-out", str(tsq)],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=timeout,
                )
                req_bytes = tsq.read_bytes()
                last_err = None
                granted: list[dict] = []
                for url in tsa_urls:
                    tsr_tmp = Path(td) / f"resp-{_tsa_slug(url)}.tsr"
                    try:
                        req = urllib.request.Request(
                            url,
                            data=req_bytes,
                            headers={"Content-Type": "application/timestamp-query", "User-Agent": "QuantumAether/2.0"},
                            method="POST",
                        )
                        with urllib.request.urlopen(req, timeout=timeout) as resp:
                            tsr_bytes = resp.read()
                        tsr_tmp.write_bytes(tsr_bytes)
                        txt = subprocess.check_output(
                            [openssl, "ts", "-reply", "-in", str(tsr_tmp), "-text"],
                            text=True,
                            stderr=subprocess.DEVNULL,
                            timeout=timeout,
                        )
                        if "Status: Granted" not in txt:
                            last_err = f"{url}: TSA status not granted"
                            continue
                        slug = _tsa_slug(url)
                        tsr_dest = Path(str(rp) + ".tsr") if not granted else Path(str(rp) + f".{slug}.tsr")
                        tsr_dest.write_bytes(tsr_bytes)
                        chain_dest = Path(str(rp) + f".{slug}-chain.crt")
                        chain_path = _extract_tsr_chain(openssl, tsr_dest, chain_dest, timeout)
                        granted.append(_rfc3161_entry(url, tsr_dest, txt, rp.name, chain_path))
                    except Exception as exc:
                        last_err = f"{url}: {exc}"[:200]
                if granted:
                    info["rfc3161"] = granted[0]
                    info["rfc3161_additional"] = granted[1:]
                else:
                    info["rfc3161"] = {"status": "failed", "error": last_err or "unavailable"}
            except Exception as exc:
                info["rfc3161"] = {"status": "failed", "error": str(exc)[:160]}
    elif enable_rfc3161 and not openssl:
        info["rfc3161"] = {"status": "failed", "error": "openssl not found"}

    if enable_ots and ots_bin and os.path.exists(ots_bin):
        ots_dest = Path(str(rp) + ".ots")
        if ots_dest.exists():
            ots_dest.unlink()
        try:
            proc = subprocess.run(
                [ots_bin, "stamp", str(rp)],
                capture_output=True,
                text=True,
                timeout=max(timeout, 20),
            )
            if proc.returncode == 0 and ots_dest.exists():
                # A fresh stamp is a calendar commitment, NOT yet in a Bitcoin block: it is
                # "stamped, unconfirmed" until a block mines it (then "Bitcoin-anchored, block N").
                # Naming it as anchored before the block would overclaim.
                info["opentimestamps"] = {
                    "status": "stamped",
                    "confirmed": False,
                    "bitcoin_block": None,
                    "ots_file": ots_dest.name,
                    "ledger": "OpenTimestamps calendar commitment; not yet in a Bitcoin block (run `ots upgrade` once mined)",
                    "verify_hint": f"ots upgrade {ots_dest.name}; then ots verify {ots_dest.name}  (with {rp.name} in the same directory)",
                }
            else:
                err = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()[:160]
                info["opentimestamps"] = {"status": "failed", "error": err}
        except Exception as exc:
            info["opentimestamps"] = {"status": "failed", "error": str(exc)[:160]}

    return info


def action_for_entry(entry: dict) -> str:
    v = entry["receipt"]["policy_verdict"]
    audit = entry["receipt"]["tls_audit"]
    reasons = set(v.get("fail_reasons") or [])
    warnings = set(v.get("warnings") or [])
    net = (entry.get("network") or "").lower()
    if "HANDSHAKE_FAILED" in reasons:
        return "Erreichbarkeit / TLS-Konfiguration prüfen (Handshake fehlgeschlagen)"
    actions = []
    if "CERT_EXPIRED" in reasons:
        actions.append("Abgelaufenes Zertifikat sofort erneuern")
    if "CERT_CHAIN_INVALID" in reasons:
        actions.append("Zertifikatskette / Intermediate-CA korrigieren")
    if "CERT_HOSTNAME_MISMATCH" in reasons:
        actions.append("SAN/Hostname im Zertifikat korrigieren")
    if "TLS_VERSION_BELOW_1_3" in reasons:
        actions.append("TLS 1.3 aktivieren")
    if "NO_HYBRID_PQ_GROUP" in reasons:
        if any(k in net for k in ("cloudflare", "akamai", "fastly")):
            actions.append("Hybrides PQ-TLS (X25519MLKEM768) im CDN/Proxy aktivieren")
        elif "amazon" in net:
            actions.append("AWS ALB / CloudFront TLS-Policy mit ML-KEM aktivieren")
        else:
            actions.append("X25519MLKEM768 aktivieren (OpenSSL 3.5+ / Nginx / Caddy / HAProxy)")
    if "LEGACY_TLS_ENABLED" in warnings:
        actions.append("TLS 1.0 / 1.1 abschalten")
    if "CERT_EXPIRES_SOON" in warnings:
        actions.append("Zertifikat läuft in < 30 Tagen ab — zeitnah erneuern")
    if not actions:
        return "Bereits mit hybridem Post-Quanten-Schlüsselaustausch geschützt (regelmäßig überwachen)"
    return "; ".join(actions)


def guide_link_for_network(network: str | None) -> tuple[str, str]:
    net = (network or "").lower()
    if "amazon" in net:
        slug = "aws-alb-cloudfront-post-quantum-tls"
    elif any(k in net for k in ("cloudflare", "akamai", "fastly")):
        slug = "post-quantum-tls-apache-caddy-haproxy-cloudflare"
    else:
        slug = "enable-x25519mlkem768-nginx"
    g = guides.GUIDES.get(slug) or {}
    title = (g.get("de") or g.get("en") or {}).get("title") or slug
    lang = "de" if "de" in g else "en"
    return f"{BASE_URL}/guides/{slug}?lang={lang}", title


def encode_logo_data_uri(logo_path: str | None) -> str | None:
    if not logo_path:
        return None
    p = Path(logo_path)
    if not p.exists():
        raise FileNotFoundError(f"Logo file not found: {logo_path}")
    mime, _ = mimetypes.guess_type(str(p))
    if not mime or not mime.startswith("image/"):
        raise ValueError(f"Unsupported logo media type for {logo_path}: {mime}")
    raw = p.read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError("Logo file exceeds 2 MB limit")
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def scan_and_sign_targets(
    targets: list[tuple[str, int]],
    *,
    scanner=None,
    asn_lookup=None,
    key_path=None,
    kid: str | None = None,
    data_dir=None,
    issuer: str = BASE_URL,
    vantage: str | None = None,
    base_domain: str | None = None,
    workers: int = 6,
) -> list[dict]:
    """Scan each `(host, port)` target and sign a v1 receipt (pass or fail)."""
    scan_fn = scanner or qs.scan_target
    chosen_vantage = vantage or os.environ.get("QA_VANTAGE", "eu-central")

    def one(target: tuple[str, int]) -> dict:
        host, port = target
        try:
            raw = scan_fn(host, port)
            claims = receipts.build_receipt_claims(raw, vantage=chosen_vantage, issuer=issuer)
            resolved_ip = raw.get("ip")
        except qs.ScanError as exc:
            raw = None
            claims = receipts.build_failed_receipt_claims(host, port, vantage=chosen_vantage, issuer=issuer)
            resolved_ip = None
            error_msg = str(exc)
        else:
            error_msg = None
        signed_claims, token = receipts.sign_receipt(
            claims, key_path=key_path, kid=kid, data_dir=data_dir, issuer=issuer
        )
        _, dual = receipts.format_dual_response(signed_claims, token, issuer=issuer)
        network = None
        if resolved_ip and asn_lookup:
            try:
                network = asn_lookup(resolved_ip)[1]
            except Exception:
                network = None
        return {
            "host": host,
            "port": port,
            "sub": signed_claims["sub"],
            "priority": endpoint_priority(host, base_domain),
            "network": network or "-",
            "error": error_msg,
            "raw_scan": raw,
            **dual,
        }

    if workers <= 1 or len(targets) <= 1:
        return [one(t) for t in targets]
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(targets))) as pool:
        return list(pool.map(one, targets))


CSS = """
@page {
  size: A4;
  margin: 13mm 11mm 15mm 11mm;
  @bottom-left { content: "Quantum Aether — ather-quantum.com · Post-Quanten-TLS-Prüfbericht"; font: 7.3pt -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: #64748b; }
  @bottom-right { content: "Seite " counter(page) " / " counter(pages); font: 7.5pt -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: #64748b; }
}
* { box-sizing: border-box; }
body { font: 9.2pt/1.42 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: #111827; margin: 0; }
.hdr { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #0f766e; padding-bottom: 9pt; margin-bottom: 11pt; }
.hdr h1 { font-size: 17pt; margin: 0 0 3pt; color: #0f172a; }
.hdr .meta { color: #475569; font-size: 8.5pt; margin: 0; }
.logo { max-height: 42pt; max-width: 145pt; object-fit: contain; }
.stats { display: flex; gap: 7pt; margin: 9pt 0 12pt; }
.stat { flex: 1; border: 1px solid #e2e8f0; border-radius: 6pt; padding: 7pt 9pt; background: #f8fafc; }
.stat b { display: block; font-size: 16pt; line-height: 1.1; margin-bottom: 2pt; }
.stat.green b { color: #047857; } .stat.yellow b { color: #b45309; } .stat.red b { color: #b91c1c; }
h2 { font-size: 11.5pt; margin: 14pt 0 6pt; border-bottom: 1px solid #cbd5e1; padding-bottom: 3pt; color: #0f172a; page-break-after: avoid; }
table { width: 100%; table-layout: fixed; border-collapse: collapse; font-size: 7.8pt; line-height: 1.35; }
thead { display: table-header-group; }
th, td { text-align: left; padding: 4pt 3.5pt; border-bottom: 1px solid #e5e7eb; vertical-align: top; overflow-wrap: break-word; word-wrap: break-word; }
th { background: #f1f5f9; font-weight: 600; font-size: 7.6pt; color: #0f172a; }
tr { page-break-inside: avoid; break-inside: avoid; }
.badge { display: inline-block; padding: 1.5pt 4.5pt; border-radius: 4pt; font-weight: 600; font-size: 7.2pt; white-space: nowrap; }
.badge-sub { display: inline-block; margin-top: 2.5pt; padding: 1pt 4pt; border-radius: 3pt; font-weight: 600; font-size: 6.5pt; white-space: normal; line-height: 1.2; }
.ampel-green { background: #dcfce7; color: #166534; }
.ampel-yellow { background: #fef3c7; color: #92400e; }
.ampel-red { background: #fee2e2; color: #991b1b; }
.auth-classical { background: #f1f5f9; color: #475569; border: 0.5pt solid #cbd5e1; }
.auth-fail { background: #fee2e2; color: #991b1b; }
.prio-high { color: #b91c1c; font-weight: 600; white-space: nowrap; }
.prio-normal { color: #475569; white-space: nowrap; }
.box { background: #f8fafc; border-left: 3pt solid #0f766e; padding: 7pt 9pt; margin: 9pt 0; font-size: 8.6pt; }
.small { font-size: 7.3pt; color: #475569; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 7.1pt; background: #f1f5f9; padding: 0.5pt 2pt; border-radius: 2pt; overflow-wrap: anywhere; word-break: break-word; }
.ep-code { font-size: 7.2pt; overflow-wrap: anywhere; word-break: break-all; }
.kx-cell { overflow-wrap: anywhere; word-break: break-word; }
.jti { font-size: 6.5pt; overflow-wrap: anywhere; word-break: break-all; }
.beleg-jti { font-size: 6.2pt; white-space: nowrap; word-break: normal; overflow-wrap: normal; }
.docs-box { page-break-inside: avoid; break-inside: avoid; }
.entity-box { margin-top: 8pt; padding-top: 6pt; border-top: 1px solid #e2e8f0; font-size: 7.2pt; color: #475569; page-break-inside: avoid; break-inside: avoid; }
a { color: #0f766e; text-decoration: none; }
"""


def template_version() -> str:
    """A fingerprint of the report template. It changes whenever `render_pilot_html` changes, so a
    published sample built by older code is detectable: the sample records the version it was built
    with, and a CI test fails when that stamp no longer matches the current template."""
    try:
        src = inspect.getsource(render_pilot_html)
    except OSError:
        src = ""
    return hashlib.sha256(src.encode("utf-8")).hexdigest()[:12]


def render_pilot_html(
    *,
    org: str,
    entries: list[dict],
    measured_utc: str,
    partner_name: str | None = None,
    logo_data_uri: str | None = None,
    issuer: str = BASE_URL,
    anchors: dict | None = None,
    legal_entity: str = LEGAL_ENTITY_FULL,
    kind: str = "customer",
) -> str:
    e = html.escape
    counts = {"green": 0, "yellow": 0, "red": 0}
    enriched = []
    for item in entries:
        color, label, css_cls = ampel_for_receipt(item["receipt"])
        counts[color] += 1
        enriched.append((color, label, css_cls, item))

    order_map = {"red": 0, "yellow": 1, "green": 2}
    enriched.sort(key=lambda x: (order_map[x[0]], x[3]["priority"] != "high", x[3]["sub"]))

    byline = f"{e(partner_name)} · technischer Aussteller: {e(LEGAL_ENTITY_SHORT)}" if partner_name else e(LEGAL_ENTITY_SHORT)
    # A reference report measures a public domain and must disclose that it is NOT a customer: the
    # confusion (a government domain in a "Kunde" field) becomes an explicit disclosure the auditor reads.
    if kind == "reference":
        subject_line = f"Öffentliche Referenzmessung: <b>{e(org)}</b> — keine Kundenbeziehung · Gemessen am: {e(measured_utc)} · {byline}"
    else:
        subject_line = f"Kunde: <b>{e(org)}</b> · Gemessen am: {e(measured_utc)} · {byline}"
    logo_html = f"<img class='logo' src='{logo_data_uri}' alt='{e(partner_name or 'Partner Logo')}'>" if logo_data_uri else ""

    rows = []
    for color, label, css_cls, item in enriched:
        rcpt = item["receipt"]
        audit = rcpt["tls_audit"]
        cert = audit.get("cert") or {}
        tls_ver = audit.get("tls_version") or "–"
        grp = audit.get("negotiated_group") or "–"
        pq_txt = "Ja" if audit.get("hybrid_pq_key_exchange") else "Nein"
        auth_lbl, auth_cls = auth_badge_for_receipt(rcpt)
        if cert:
            cert_status = "OK" if (cert.get("chain_valid") and cert.get("hostname_match")) else "Fehler"
            not_after = (cert.get("not_after") or "")[:10]
            cert_cell = f"{cert_status} · {e(cert.get('key_type') or '?')} · bis {e(not_after or '?')}"
        else:
            cert_cell = "Kein Zertifikat"
        prio_label = "Hoch" if item["priority"] == "high" else "Normal"
        prio_cls = "prio-high" if item["priority"] == "high" else "prio-normal"
        action = action_for_entry(item)
        guide_url, _ = guide_link_for_network(item.get("network"))
        jti = rcpt["jti"]
        rows.append(
            "<tr>"
            f"<td><span class='badge {css_cls}'>{e(label)}</span><br>"
            f"<span class='badge-sub {auth_cls}'>{e(auth_lbl)}</span></td>"
            f"<td class='{prio_cls}'>{prio_label}</td>"
            f"<td><code class='ep-code'>{e(rcpt['sub'])}</code><br><span class='small'>{e(item.get('network') or '-')}</span></td>"
            f"<td>{e(tls_ver)}</td>"
            f"<td class='kx-cell'>{e(grp)} ({pq_txt})</td>"
            f"<td>{cert_cell}</td>"
            f"<td>{e(action)}"
            + (f" · <a href='{e(guide_url)}'>Anleitung</a>" if color != "green" else "")
            + f"<br><span class='small'>Beleg: <code class='beleg-jti'>{e(jti)}</code></span></td>"
            "</tr>"
        )

    total = len(entries)
    base = issuer.rstrip("/")
    anchor_lines = []
    if anchors:
        if anchors.get("sha256"):
            anchor_lines.append(f"SHA-256 (<code>{e(anchors.get('artifact') or '*-receipts.json')}</code>): <code class='jti'>{e(anchors['sha256'])}</code>")
        tsa = anchors.get("rfc3161") or {}
        if tsa.get("status") == "granted":
            anchor_lines.append(
                f"RFC-3161-Zeitstempel (unabhängige TSA): <code>{e(tsa.get('tsr_file') or '')}</code> "
                f"({e(tsa.get('timestamp') or '')} · {e(tsa.get('tsa_url') or '')})"
            )
        for extra in anchors.get("rfc3161_additional") or []:
            if extra.get("status") == "granted":
                anchor_lines.append(
                    f"RFC-3161-Zeitstempel (weitere freie TSA): <code>{e(extra.get('tsr_file') or '')}</code> "
                    f"({e(extra.get('timestamp') or '')} · {e(extra.get('tsa_url') or '')})"
                )
        ots = anchors.get("opentimestamps") or {}
        if ots.get("status") == "stamped":
            if ots.get("confirmed") and ots.get("bitcoin_block"):
                ots_state = f"Bitcoin-verankert, Block {e(str(ots.get('bitcoin_block')))}"
            else:
                ots_state = "OpenTimestamps-Kalender gestempelt, noch nicht in einem Bitcoin-Block bestätigt"
            anchor_lines.append(f"OpenTimestamps: {ots_state} — <code>{e(ots.get('ots_file') or '')}</code>")
    anchor_html = (
        "<p class='small'><b>Unabhängige Drittanbieter-Verankerung:</b><br>" + "<br>".join(anchor_lines) + "</p>"
        if anchor_lines
        else ""
    )
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>Post-Quanten-TLS-Bericht · {e(org)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="hdr">
  <div>
    <h1>Post-Quanten-TLS-Prüfbericht</h1>
    <p class="meta">{subject_line}</p>
  </div>
  {logo_html}
</div>

<div class="stats">
  <div class="stat"><b>{total}</b>Geprüfte Endpunkte</div>
  <div class="stat green"><b>{counts['green']}</b>KX: Hybrides PQ-TLS (A+/A)<br><span class="small">Auth: klassisch WebPKI</span></div>
  <div class="stat yellow"><b>{counts['yellow']}</b>KX: Klassisches TLS (B/C)</div>
  <div class="stat red"><b>{counts['red']}</b>Kritisch / Fehler (F)</div>
</div>

<div class="box">
  <b>Einordnung (getrennte Bewertung):</b> Dieser Bericht trennt explizit zwischen <b>Schlüsselaustausch (KX)</b>
  (hybrider Post-Quanten-Schlüsselaustausch wie <code>X25519MLKEM768</code>) und <b>Zertifikats-Authentifizierung (Auth)</b>
  (aktuell klassisch RSA/ECDSA im öffentlichen WebPKI) nach Richtlinie
  <a href="{e(base)}/policies/qa-pqc-transport/1.0"><code>qa-pqc-transport 1.0</code></a>.
  <b>Abgrenzung:</b> Der Bericht deckt ausschließlich die öffentliche Transportverschlüsselung ab, keine vollständige
  Krypto-Inventur, keine internen Netze und keinen Penetrationstest.
</div>

<h2>Ergebnisse je Endpunkt (Ampel getrennt nach KX / Auth &amp; Maßnahmen)</h2>
<table>
  <colgroup>
    <col style="width:14%">
    <col style="width:7%">
    <col style="width:18%">
    <col style="width:8%">
    <col style="width:15%">
    <col style="width:14%">
    <col style="width:24%">
  </colgroup>
  <thead>
    <tr>
      <th>Ampel (KX / Auth)</th>
      <th>Prio</th>
      <th>Endpunkt</th>
      <th>TLS</th>
      <th>Verfahren (PQ)</th>
      <th>Zertifikat</th>
      <th>Maßnahme &amp; Prüfbeleg</th>
    </tr>
  </thead>
  <tbody>
    {"".join(rows)}
  </tbody>
</table>

<div class="docs-box">
<h2>Signierte Prüfbelege, CycloneDX-CBOM &amp; Drittanbieter-Zeitstempel</h2>
<p class="small">
  Für jeden Endpunkt liegt im Paket (<code>*-receipts.json</code>) ein mit Ed25519 signierter Prüfbeleg
  (Compact JWS, <code>typ: qa-tls-receipt+jwt</code>) sowie ein kompaktes <b>CycloneDX 1.6 CBOM</b>
  (<code>*-cbom.json</code>, inkl. ML-KEM-768 / X25519 OIDs, IANA <code>0x11EC</code> und Verknüpfung per
  <code>qa:receipt-jti</code> / <code>qa:receipt-jws-sha256</code>) vor.
  <b>Dauerhafte Audit-Prüfbarkeit vs. 24h-Aktualität:</b> Das Feld <code>fresh_until</code> (24h)
  gilt ausschließlich für Live-CI-Gates; die signierte Beobachtung bleibt für Quartals- und Jahresprüfungen dauerhaft
  offline prüfbar gegen die veröffentlichte Schlüsselhistorie unter
  <a href="{e(base)}/.well-known/jwks.json"><code>{e(base)}/.well-known/jwks.json</code></a>
  (<code>qa_verify.py --mode audit --host &lt;host&gt; --file receipts.json --jwks-file jwks.json</code>).
  Dieser Bericht ist ein technischer Nachweis (gemessen: Key Exchange und Authentication) und keine rechtliche
  Compliance-Zertifizierung. Welche regulatorische Pflicht welches Signal stützt — und wo der Nachweis endet —
  steht unter <a href="{e(base)}/compliance?lang=de"><code>{e(base)}/compliance</code></a>.
</p>
{anchor_html}
<div class="entity-box">
  <b>Aussteller / Diensteanbieter:</b> {e(legal_entity)} ·
  Impressum: <a href="{e(base)}/impressum?lang=de"><code>{e(base)}/impressum</code></a>
  {f" · <b>Partner:</b> {e(partner_name)}" if partner_name else ""}
</div>
</div>
</body>
</html>
"""


def to_pdf(html_path: str, pdf_path: str) -> bool:
    import shutil
    wp = shutil.which("weasyprint")
    if wp:
        subprocess.run([wp, os.path.abspath(html_path), os.path.abspath(pdf_path)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        return True
    if os.path.exists(CHROMIUM):
        subprocess.run(
            [CHROMIUM, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={pdf_path}", "file://" + os.path.abspath(html_path)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120,
        )
        return True
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build German MSP Pilot report (HTML + PDF + signed v1 receipts)")
    ap.add_argument("--org", default=None, help="Customer organization name (required for --kind customer)")
    ap.add_argument("--kind", choices=("customer", "reference"), default="customer",
                    help="customer: a real customer report (labelled 'Kunde'). reference: a public reference "
                         "measurement of a domain (labelled as such, with no customer relationship) — use this for "
                         "public samples such as bmf.gv.at so a government domain is never dressed up as a customer.")
    ap.add_argument("--hosts-file", help="Path to text file with up to 50 hostnames (one per line)")
    ap.add_argument("--domain", help="Base domain to discover subdomains automatically if --hosts-file is omitted")
    ap.add_argument("--max-hosts", type=int, default=DEFAULT_MAX_HOSTS, help=f"Max hostnames (default: {DEFAULT_MAX_HOSTS})")
    ap.add_argument("--partner-name", default=None, help="Optional IT-Dienstleister partner name")
    ap.add_argument("--logo", default=None, help="Optional partner logo path (PNG/JPG/SVG)")
    ap.add_argument("--out", default=".", help="Output directory")
    ap.add_argument("--stem", default=None, help="Output filename stem (default: pilot-<org>-<date>-de)")
    ap.add_argument("--no-pdf", action="store_true", help="Skip PDF generation")
    ap.add_argument("--no-anchor", action="store_true", help="Skip RFC 3161 TSA and OpenTimestamps anchoring")
    args = ap.parse_args(argv)

    if not args.hosts_file and not args.domain:
        ap.error("Provide --hosts-file or --domain")

    # Report subject. The bug was a path, not a word: the bmf.gv.at report was built on the customer path,
    # so a government domain landed in the "Kunde" field. A reference report has its own subject and
    # disclosure, and the demo placeholder is never mixed onto a real domain.
    if args.kind == "customer":
        if not args.org:
            ap.error("--org is required for --kind customer")
        subject = args.org
    else:  # reference
        subject = args.org or (qs.normalize_domain(args.domain) if args.domain else None)
        if not subject:
            ap.error("--kind reference needs --org or --domain to name the measured subject")
        if "musterkunde" in subject.lower():
            ap.error("Do not put the demo placeholder 'Musterkunde' on a reference report of a real domain")

    load_env()
    base_domain = None
    if args.hosts_file:
        lines = Path(args.hosts_file).read_text(encoding="utf-8").splitlines()
        targets = parse_hosts_list(lines, max_hosts=args.max_hosts)
        if args.domain:
            base_domain = discovery.base_domain(qs.normalize_domain(args.domain))
    else:
        import requests
        base_domain = discovery.base_domain(qs.normalize_domain(args.domain))
        names, _ = discovery.discover_names(base_domain, requests.Session())
        targets = parse_hosts_list(names, max_hosts=args.max_hosts)

    if not targets:
        print("No valid targets to scan.", file=sys.stderr)
        return 1

    try:
        asn_lookup = asn.AsnLookup(ASN_DB).lookup
    except OSError:
        asn_lookup = None

    logo_uri = encode_logo_data_uri(args.logo) if args.logo else None
    measured = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    entries = scan_and_sign_targets(
        targets,
        asn_lookup=asn_lookup,
        data_dir=os.environ.get("QS_DATA_DIR", "/var/lib/quantum_saas"),
        base_domain=base_domain,
    )

    os.makedirs(args.out, exist_ok=True)
    prefix = "reference" if args.kind == "reference" else "pilot"
    stem_name = args.stem or f"{prefix}-{slugify(subject)}-{dt.date.today().isoformat()}-de"
    stem = os.path.join(args.out, stem_name)

    bundle = {
        "schema": "quantum-aether-pilot-receipts/1.0",
        "report_kind": args.kind,
        "grade_version": receipts.GRADE_RULE_VERSION,
        "template_version": template_version(),
        "organization": subject,
        "customer_relationship": args.kind == "customer",
        "partner": args.partner_name,
        "issuer_entity": LEGAL_ENTITY_FULL,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "jwks_uri": f"{BASE_URL}/.well-known/jwks.json",
        "policy_uri": f"{BASE_URL}{receipts.POLICY_PATH}",
        "count": len(entries),
        "endpoints": [
            {
                "sub": item["sub"],
                "priority": item["priority"],
                "network": item["network"],
                "receipt": item["receipt"],
                "signed_receipt_jws": item["signed_receipt_jws"],
                "verify": item["verify"],
            }
            for item in entries
        ],
    }
    receipts_file = stem + "-receipts.json"
    Path(receipts_file).write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")

    anchors = None
    if not args.no_anchor:
        anchors = anchor_receipts_bundle(receipts_file)
        Path(stem + "-anchors.json").write_text(json.dumps(anchors, indent=2, ensure_ascii=False), encoding="utf-8")

    cbom_doc = qrisk.pilot_cbom(subject, entries, partner_name=args.partner_name)
    Path(stem + "-cbom.json").write_text(json.dumps(cbom_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    html_doc = render_pilot_html(
        org=subject,
        entries=entries,
        measured_utc=measured,
        partner_name=args.partner_name,
        logo_data_uri=logo_uri,
        anchors=anchors,
        kind=args.kind,
    )
    Path(stem + ".html").write_text(html_doc, encoding="utf-8")

    pdf_ok = False if args.no_pdf else to_pdf(stem + ".html", stem + ".pdf")
    tsa_st = (anchors or {}).get("rfc3161", {}).get("status", "skipped")
    ots_st = (anchors or {}).get("opentimestamps", {}).get("status", "skipped")
    print(
        f"html={stem}.html pdf={'ok:' + stem + '.pdf' if pdf_ok else 'skipped'} "
        f"receipts={receipts_file} cbom={stem}-cbom.json rfc3161={tsa_st} ots={ots_st} count={len(entries)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
