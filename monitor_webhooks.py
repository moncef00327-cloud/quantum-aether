"""Standard Webhooks (Ed25519 v2a via existing JWKS) and PSA Email-to-Ticket formatting for monitoring alerts.

Uses the same Ed25519 signing key & public `/.well-known/jwks.json` as `receipts.py`, so MSP partners can
verify webhook authenticity offline without managing shared HMAC secrets.
"""
import base64
import datetime as dt
import hashlib
import ipaddress
import json
import random
import re
import socket
import time
from urllib.parse import urlparse
import uuid

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import requests

import monitor
import qrisk
import receipts

WEBHOOK_TIMEOUT_S = 8
WEBHOOK_MAX_ATTEMPTS = 3
WEBHOOK_FAIL_DISABLE_THRESHOLD = 10
DEFAULT_TOLERANCE_S = 300
MAX_CUSTOMER_LEN = 80
MAX_WEBHOOK_URL_LEN = 500

_EMAIL_RE = re.compile(r"^[^\s@<>(),;:\\\"\[\]]+@[^\s@<>(),;:\\\"\[\]]+\.[^\s@<>(),;:\\\"\[\]]+$")
_FORBIDDEN_HOSTS = {"localhost", "localhost.localdomain"}
_FORBIDDEN_SUFFIXES = (".localhost", ".local", ".internal", ".home.arpa")
_GRADE_RANK = {"A+": 5, "A": 4, "B": 3, "C": 2, "F": 1}


class WebhookVerifyError(ValueError):
    """Raised when a Standard Webhooks v2a Ed25519 signature or timestamp fails verification."""


def normalize_customer(raw: str | None) -> str:
    """Clean an optional customer/tenant tag (empty string allowed)."""
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", str(raw or ""))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:MAX_CUSTOMER_LEN]


def validate_psa_email(raw: str | None) -> tuple[str, str | None]:
    """Return `(cleaned_email, error_code)`. Empty input clears the setting."""
    email = str(raw or "").strip()
    if not email:
        return "", None
    if len(email) > 254 or any(c in email for c in ("\r", "\n")) or not _EMAIL_RE.match(email):
        return "", "invalid_psa_email"
    return email, None


def _is_public_ip(ip_obj) -> bool:
    return bool(
        ip_obj.is_global
        and not ip_obj.is_private
        and not ip_obj.is_loopback
        and not ip_obj.is_link_local
        and not ip_obj.is_multicast
        and not ip_obj.is_reserved
        and not ip_obj.is_unspecified
    )


def validate_webhook_url(raw: str | None, *, resolve_dns: bool = True) -> tuple[str, str | None]:
    """Validate an HTTPS webhook URL and block SSRF targets. Empty input clears the setting."""
    url = str(raw or "").strip()
    if not url:
        return "", None
    if len(url) > MAX_WEBHOOK_URL_LEN or any(c in url for c in ("\r", "\n", " ")):
        return "", "invalid_webhook_url"
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return "", "invalid_webhook_url"
    host = parsed.hostname.lower().rstrip(".")
    if not host or host in _FORBIDDEN_HOSTS or any(host.endswith(s) for s in _FORBIDDEN_SUFFIXES):
        return "", "invalid_webhook_url"
    try:
        ip_lit = ipaddress.ip_address(host)
    except ValueError:
        ip_lit = None
    if ip_lit is not None:
        if not _is_public_ip(ip_lit):
            return "", "invalid_webhook_url"
        return url, None
    if "." not in host:
        return "", "invalid_webhook_url"
    if resolve_dns:
        port = parsed.port or 443
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError:
            return "", "invalid_webhook_url"
        if not infos:
            return "", "invalid_webhook_url"
        for info in infos:
            addr = info[4][0].split("%", 1)[0]
            try:
                if not _is_public_ip(ipaddress.ip_address(addr)):
                    return "", "invalid_webhook_url"
            except ValueError:
                return "", "invalid_webhook_url"
    return url, None


def classify_alert(alert: dict) -> tuple[str, bool, str, str]:
    """Map an internal monitor alert to `(event_type, opens_ticket, severity, short_title)`."""
    kind = alert.get("kind") or ""
    params = alert.get("params") or {}
    if kind == "PQ_LOST":
        return ("scan.regressed", True, "HIGH", "X25519MLKEM768 lost")
    if kind == "ENDPOINTS_MIXED":
        return ("scan.regressed", True, "HIGH", "Mixed PQ/classical TLS endpoints")
    if kind == "GRADE_CHANGED":
        old, new = str(params.get("old") or "?"), str(params.get("new") or "?")
        dropped = _GRADE_RANK.get(new, 0) < _GRADE_RANK.get(old, 0)
        if dropped:
            return ("scan.regressed", True, "HIGH", f"TLS grade dropped ({old} -> {new})")
        return ("scan.completed", False, "INFO", f"TLS grade improved ({old} -> {new})")
    if kind == "CERT_EXPIRING":
        days = params.get("days", "?")
        return ("cert.expiring", True, "MEDIUM", f"Certificate expires in {days}d")
    if kind == "UNREACHABLE":
        return ("scan.failed", True, "HIGH", "TLS endpoint unreachable")
    if kind == "PQ_GAINED":
        return ("scan.improved", False, "INFO", "Post-quantum TLS enabled")
    if kind == "RECOVERED":
        return ("scan.recovered", False, "INFO", "Endpoint reachable again")
    if kind == "OBSERVATION_UNDETERMINED":
        return ("scan.undetermined", False, "LOW", "Measurement inconclusive")
    return ("monitor.alert", False, "INFO", kind or "Monitoring event")


def psa_ticket_email(account: dict, alert: dict, dashboard_url: str, *, customer: str = "") -> tuple[str, str] | None:
    """Format a deterministic PSA email-to-ticket message for ticket-worthy alerts, or `None`."""
    event_type, opens_ticket, severity, title = classify_alert(alert)
    if not opens_ticket:
        return None
    cust = normalize_customer(customer)
    domain = alert["domain"]
    lang = account.get("lang") or "en"
    summary = monitor.alert_text(alert, lang)
    prefix = f"[QA][{severity}][{cust}]" if cust else f"[QA][{severity}]"
    subject = f"{prefix} {domain}: {title}"
    lines = [
        f"Event: {event_type}",
        f"Severity: {severity}",
        *([f"Customer: {cust}"] if cust else []),
        f"Hostname: {domain}",
        f"Alert kind: {alert['kind']}",
        f"Summary: {summary}",
        f"Detected (UTC): {alert.get('created_at') or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"Dashboard: {dashboard_url}",
        "",
        f"Evidence note: {qrisk.EVIDENCE_NOTE}",
    ]
    return subject, "\n".join(lines)


def build_webhook_payload(
    account: dict,
    alert: dict,
    *,
    customer: str = "",
    base_url: str = "https://ather-quantum.com",
    event_type: str | None = None,
    msg_id: str | None = None,
    now: dt.datetime | None = None,
) -> dict:
    """Build a structured Standard Webhooks event payload."""
    base = base_url.rstrip("/")
    inferred_type, opens_ticket, severity, title = classify_alert(alert)
    ev_type = event_type or inferred_type
    mid = msg_id or f"msg_{uuid.uuid4().hex}"
    ts_iso = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    lang = account.get("lang") or "en"
    summary = (
        monitor.alert_text(alert, lang)
        if alert.get("kind") in monitor.ALERT_TEXT
        else str(alert.get("summary") or title)
    )
    return {
        "id": mid,
        "type": ev_type,
        "timestamp": ts_iso,
        "endpoint_id": account.get("webhook_endpoint_id") or "",
        "issuer": base,
        "jwks_uri": f"{base}/.well-known/jwks.json",
        "data": {
            "account_id": account["id"],
            "customer": normalize_customer(customer) or None,
            "domain": alert.get("domain") or "",
            "kind": alert.get("kind") or ev_type,
            "severity": severity,
            "opens_ticket": opens_ticket,
            "title": title,
            "summary": summary,
            "params": alert.get("params") or {},
            "detected_at": alert.get("created_at") or ts_iso,
            "evidence_note": qrisk.EVIDENCE_NOTE,
        },
    }


def sign_webhook(
    endpoint_id: str,
    payload: dict,
    *,
    private_key=None,
    kid: str | None = None,
    key_path=None,
    data_dir=None,
    msg_id: str | None = None,
    timestamp: int | None = None,
) -> tuple[str, dict[str, str], str]:
    """Sign `payload` per Standard Webhooks asymmetric `v2a` (Ed25519 over SHA-256).

    Returns `(body_json, headers, msg_id)`.
    """
    if private_key is None:
        priv, active_kid, _, _ = receipts.load_signing_bundle(key_path=key_path, kid=kid, data_dir=data_dir)
    else:
        priv = private_key
        active_kid = kid or ""
    mid = msg_id or str(payload.get("id") or f"msg_{uuid.uuid4().hex}")
    ts = str(int(time.time() if timestamp is None else timestamp))
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    signed_content = f"{endpoint_id}.{mid}.{ts}.{body}".encode("utf-8")
    digest = hashlib.sha256(signed_content).digest()
    sig_b64 = base64.b64encode(priv.sign(digest)).decode("ascii")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "QuantumAether-Webhooks/1.0",
        "webhook-id": mid,
        "webhook-timestamp": ts,
        "webhook-signature": f"v2a,{sig_b64}",
        "X-QA-Endpoint-Id": endpoint_id,
    }
    if active_kid:
        headers["X-QA-Kid"] = active_kid
    return body, headers, mid


def _b64u_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def _ed25519_keys_from_jwks(jwks_doc: dict, preferred_kid: str = "") -> list[Ed25519PublicKey]:
    keys = jwks_doc.get("keys") if isinstance(jwks_doc, dict) else None
    if not isinstance(keys, list):
        return []
    preferred, others = [], []
    for k in keys:
        if not isinstance(k, dict) or k.get("kty") != "OKP" or k.get("crv") != "Ed25519" or not k.get("x"):
            continue
        try:
            pub = Ed25519PublicKey.from_public_bytes(_b64u_decode(k["x"]))
        except Exception:
            continue
        if preferred_kid and k.get("kid") == preferred_kid:
            preferred.append(pub)
        else:
            others.append(pub)
    return preferred + others


def verify_webhook(
    endpoint_id: str,
    headers: dict[str, str],
    raw_body: str | bytes,
    *,
    jwks_doc: dict | None = None,
    public_key: Ed25519PublicKey | None = None,
    now: int | float | None = None,
    tolerance_s: int = DEFAULT_TOLERANCE_S,
) -> bool:
    """Verify a Standard Webhooks `v2a` Ed25519 signature and timestamp window.

    Returns `True` on success; raises `WebhookVerifyError` on failure.
    """
    hdrs = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    msg_id = hdrs.get("webhook-id", "").strip()
    ts_raw = hdrs.get("webhook-timestamp", "").strip()
    sig_hdr = hdrs.get("webhook-signature", "").strip()
    if not msg_id or not ts_raw or not sig_hdr:
        raise WebhookVerifyError("missing required Standard Webhooks headers")
    try:
        ts_val = int(ts_raw)
    except ValueError as exc:
        raise WebhookVerifyError("invalid webhook-timestamp") from exc
    cur = time.time() if now is None else float(now)
    if abs(cur - ts_val) > tolerance_s:
        raise WebhookVerifyError("webhook-timestamp outside tolerance window")

    body_str = raw_body.decode("utf-8") if isinstance(raw_body, bytes) else str(raw_body)
    digest = hashlib.sha256(f"{endpoint_id}.{msg_id}.{ts_raw}.{body_str}".encode("utf-8")).digest()

    if public_key is not None:
        pub_keys = [public_key]
    elif jwks_doc is not None:
        pub_keys = _ed25519_keys_from_jwks(jwks_doc, preferred_kid=hdrs.get("x-qa-kid", "").strip())
    else:
        raise WebhookVerifyError("public_key or jwks_doc is required")
    if not pub_keys:
        raise WebhookVerifyError("no Ed25519 verification keys available")

    v2a_sigs = []
    for token in sig_hdr.split():
        if "," not in token:
            continue
        ver, b64_sig = token.split(",", 1)
        if ver == "v2a" and b64_sig:
            try:
                v2a_sigs.append(base64.b64decode(b64_sig, validate=True))
            except Exception:
                continue
    if not v2a_sigs:
        raise WebhookVerifyError("no v2a signature found in webhook-signature header")

    for sig in v2a_sigs:
        for pub in pub_keys:
            try:
                pub.verify(sig, digest)
                return True
            except InvalidSignature:
                continue
    raise WebhookVerifyError("invalid Ed25519 webhook signature")


def deliver_webhook(
    url: str,
    body: str,
    headers: dict[str, str],
    *,
    sender=None,
    sleep=time.sleep,
    max_attempts: int = WEBHOOK_MAX_ATTEMPTS,
) -> tuple[bool, int | None, str | None]:
    """POST a signed webhook with SSRF checks and short exponential retries."""
    if sender is None:
        clean_url, err = validate_webhook_url(url, resolve_dns=True)
        if err or not clean_url:
            return False, None, "blocked_or_invalid_webhook_url"

    last_status = None
    last_error = None
    for attempt in range(max(1, max_attempts)):
        try:
            if sender is not None:
                status_code = sender(url, body, headers)
            else:
                resp = requests.post(
                    url,
                    data=body.encode("utf-8"),
                    headers=headers,
                    timeout=WEBHOOK_TIMEOUT_S,
                    allow_redirects=False,
                )
                status_code = resp.status_code
            last_status = int(status_code)
            if 200 <= last_status < 300:
                return True, last_status, None
            last_error = f"HTTP {last_status}"
            if 400 <= last_status < 500 and last_status != 429:
                return False, last_status, last_error
        except Exception as exc:
            last_error = (str(exc) or type(exc).__name__)[:200]
        if attempt + 1 < max_attempts:
            delay = (0.5 * (3 ** attempt)) + random.uniform(0.0, 0.25)
            sleep(delay)
    return False, last_status, last_error
