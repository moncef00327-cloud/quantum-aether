# x402_pay.py — generic x402 v2 "exact" EIP-3009 USDC-on-Base paywall for read-only data resources (2026-11-21).
# Same facilitator and checks as the report endpoint (quantum_saas_app.x402_agent_report), which stays unchanged.
# Every settled transaction is written to x402_payments (primary key = tx hash), so one payment unlocks one response.
import base64
import datetime as dt
import hashlib
import html as html_lib
import json
import logging
import os
import re
import secrets
import sqlite3

import requests
from flask import Response, abort, current_app, g, jsonify, redirect, request
from werkzeug.security import check_password_hash

import conversion_queue
import owner_telegram

log = logging.getLogger(__name__)
funnel_log = logging.getLogger("gunicorn.error")

# Payment network. Production uses Base mainnet; QS_X402_NETWORK=base-sepolia lets a local copy or a staging
# instance take testnet USDC instead (for security testing without real funds). create_app refuses a testnet
# network when the public URL is the production domain.
NETWORKS = {
    # name: (CAIP-2 network, USDC contract, EIP-712 token name)
    "base": ("eip155:8453", "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913", "USD Coin"),
    "base-sepolia": ("eip155:84532", "0x036cbd53842c5426634e7929541ec2318f3dcf7e", "USDC"),
}
MAINNET = "base"
PRODUCTION_HOSTS = ("ather-quantum.com", "www.ather-quantum.com")


def network_settings(name=None):
    """Return (name, CAIP-2 network, USDC asset, EIP-712 token name) for QS_X402_NETWORK (default: Base mainnet)."""
    key = (os.environ.get("QS_X402_NETWORK", "") if name is None else name).strip().lower() or MAINNET
    if key not in NETWORKS:
        raise RuntimeError(f"QS_X402_NETWORK must be one of {sorted(NETWORKS)}, got {key!r}")
    return (key, *NETWORKS[key])


NETWORK_NAME, NETWORK, ASSET, TOKEN_NAME = network_settings()
FACILITATOR = (os.environ.get("QS_X402_FACILITATOR", "") or "https://facilitator.payai.network").rstrip("/")


def assert_safe_for(public_url):
    """Refuse to serve a testnet payment network on the production domain."""
    if NETWORK_NAME == MAINNET:
        return
    host = re.sub(r"^[a-z]+://", "", (public_url or "").strip().lower()).split("/")[0].split(":")[0]
    if host in PRODUCTION_HOSTS:
        raise RuntimeError(f"QS_X402_NETWORK={NETWORK_NAME} is a testnet and must not run on {host}")
ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]{40}")
TX_RE = re.compile(r"0x[0-9a-f]{64}")

SCHEMA = """
CREATE TABLE IF NOT EXISTS x402_payments (
    tx          TEXT PRIMARY KEY,
    resource    TEXT NOT NULL,
    amount_usd  TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS x402_credit_keys (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    key_hash     TEXT NOT NULL UNIQUE,
    prefix       TEXT NOT NULL,
    label        TEXT NOT NULL,
    budget_units INTEGER NOT NULL,
    spent_units  INTEGER NOT NULL DEFAULT 0,
    expires_at   TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    revoked_at   TEXT
);
CREATE TABLE IF NOT EXISTS x402_credit_usage (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    key_id       INTEGER NOT NULL REFERENCES x402_credit_keys(id),
    resource     TEXT NOT NULL,
    target       TEXT NOT NULL DEFAULT '',
    amount_units INTEGER NOT NULL,
    amount_usd   TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS x402_credit_usage_key ON x402_credit_usage(key_id, created_at);
"""


CREDIT_KEY_PREFIX = "qa_cr_"


def init(conn):
    with conn:
        conn.executescript(SCHEMA)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(x402_credit_usage)")}
        if "target" not in cols:
            conn.execute("ALTER TABLE x402_credit_usage ADD COLUMN target TEXT NOT NULL DEFAULT ''")


def _utc_iso(now=None, *, offset_days=0):
    base = now if isinstance(now, dt.datetime) else dt.datetime.now(dt.timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=dt.timezone.utc)
    else:
        base = base.astimezone(dt.timezone.utc)
    if offset_days:
        base = base + dt.timedelta(days=offset_days)
    return base.strftime("%Y-%m-%dT%H:%M:%SZ")


def _key_hash(raw_key):
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _format_usd(micro_units):
    whole, frac = divmod(max(0, int(micro_units)), 1_000_000)
    frac_str = f"{frac:06d}".rstrip("0")
    if len(frac_str) < 2:
        frac_str = frac_str.ljust(2, "0")
    return f"{whole}.{frac_str}"


def issue_credit_key(conn, *, label, budget_usd, days=30, now=None):
    """Create a scoped, spend-capped, expiring credit API key for paid x402 endpoints."""
    init(conn)
    raw_key = CREDIT_KEY_PREFIX + secrets.token_urlsafe(24)
    key_hash = _key_hash(raw_key)
    prefix = raw_key[:14]
    budget_units = int(units(budget_usd))
    created_at = _utc_iso(now)
    expires_at = _utc_iso(now, offset_days=int(days))
    with conn:
        cur = conn.execute(
            "INSERT INTO x402_credit_keys (key_hash, prefix, label, budget_units, spent_units, expires_at, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?, ?)",
            (key_hash, prefix, str(label), budget_units, expires_at, created_at),
        )
        key_id = cur.lastrowid
    return {
        "id": key_id,
        "key": raw_key,
        "prefix": prefix,
        "label": str(label),
        "budget_usd": _format_usd(budget_units),
        "expires_at": expires_at,
        "created_at": created_at,
    }


def revoke_credit_key(conn, identifier, *, now=None):
    init(conn)
    ts = _utc_iso(now)
    with conn:
        if isinstance(identifier, int) or str(identifier).isdigit():
            cur = conn.execute(
                "UPDATE x402_credit_keys SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL",
                (ts, int(identifier)),
            )
        else:
            cur = conn.execute(
                "UPDATE x402_credit_keys SET revoked_at = ? WHERE prefix = ? AND revoked_at IS NULL",
                (ts, str(identifier).strip()),
            )
    return cur.rowcount


def _extract_credit_key():
    direct = (request.headers.get("X-API-Key") or "").strip()
    if direct:
        return direct
    auth = (request.headers.get("Authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        if token.startswith(CREDIT_KEY_PREFIX):
            return token
    return ""


def _paywall_via_credit_key(conn, raw_key, price_usd, amount, deliver, deferred_writes):
    init(conn)
    row = conn.execute(
        "SELECT id, prefix, label, budget_units, spent_units, expires_at, revoked_at "
        "FROM x402_credit_keys WHERE key_hash = ?",
        (_key_hash(raw_key),),
    ).fetchone()
    if not row or row["revoked_at"] is not None:
        record_stage("credit_key_rejected")
        resp = jsonify(error="invalid_or_revoked_api_key")
        resp.status_code = 401
        resp.headers["Cache-Control"] = "no-store"
        return resp
    now_iso = _utc_iso()
    if now_iso >= row["expires_at"]:
        record_stage("credit_key_expired")
        resp = jsonify(error="api_key_expired", expires_at=row["expires_at"])
        resp.status_code = 403
        resp.headers["Cache-Control"] = "no-store"
        return resp
    cost = int(amount)
    remaining_before = max(0, int(row["budget_units"]) - int(row["spent_units"]))
    if int(row["spent_units"]) + cost > int(row["budget_units"]):
        record_stage("credit_limit_exceeded")
        resp = jsonify(
            error="credit_limit_exceeded",
            required_usd=str(price_usd),
            remaining_usd=_format_usd(remaining_before),
        )
        resp.status_code = 402
        resp.headers["Cache-Control"] = "no-store"
        return resp

    data = deliver()
    target = _extract_target(data)
    with conn:
        cur = conn.execute(
            "UPDATE x402_credit_keys SET spent_units = spent_units + ? "
            "WHERE id = ? AND revoked_at IS NULL AND expires_at > ? AND spent_units + ? <= budget_units",
            (cost, row["id"], now_iso, cost),
        )
        if cur.rowcount != 1:
            record_stage("credit_limit_exceeded")
            resp = jsonify(error="credit_limit_exceeded", required_usd=str(price_usd))
            resp.status_code = 402
            resp.headers["Cache-Control"] = "no-store"
            return resp
        conn.execute(
            "INSERT INTO x402_credit_usage (key_id, resource, target, amount_units, amount_usd, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (row["id"], request.path, target, cost, str(price_usd), now_iso),
        )
    for persist in deferred_writes:
        persist()
    record_stage("credit_key_delivered")
    remaining_after = max(0, int(row["budget_units"]) - (int(row["spent_units"]) + cost))
    resp = jsonify(data)
    resp.headers["X-QA-Credit-Remaining-USD"] = _format_usd(remaining_after)
    resp.headers["X-QA-Credit-Budget-USD"] = _format_usd(row["budget_units"])
    resp.headers["X-QA-Credit-Expires-At"] = row["expires_at"]
    resp.headers["Cache-Control"] = "no-store"
    return resp


def units(price_usd):
    """'0.50' -> '500000' (USDC has 6 decimals). Exact decimal, no float."""
    whole, _, frac = str(price_usd).partition(".")
    frac = (frac + "000000")[:6]
    return str(int(whole or "0") * 1_000_000 + int(frac))


def receiver():
    addr = str(current_app.config.get("USDC_BASE_ADDR", "")).lower()
    return addr if ADDRESS_RE.fullmatch(addr) else None


def record_stage(stage):
    """Log the Flask route name and a fixed stage without payer or resource details."""
    funnel_log.info("x402_funnel route=%s stage=%s", request.endpoint, stage)


def _post(path, body, timeout):
    hook = current_app.extensions.get("x402_facilitator")  # tests inject a fake
    if hook:
        return hook(path, body)
    r = requests.post(FACILITATOR + path, json=body, timeout=timeout)
    if path == "/verify":
        r.raise_for_status()
    return r.json()


def paywall(conn, price_usd, description, deliver, mime="application/json", discovery=None, resource_extra=None, *, deferred_writes=()):
    """Return a Flask response: 402 challenge, an error, or deliver() once the payment settled.

    discovery: optional x402 v2 "bazaar" extension (specs/extensions/bazaar.md) so facilitators such as PayAI list the
    resource for agents after the first paid call; resource_extra: serviceName / tags / iconUrl for the resource object.
    deliver() -> dict must be read-only. It runs after verification and BEFORE settlement, so a failure while building
    the data never charges the buyer."""
    amount = units(price_usd)
    raw_key = _extract_credit_key()
    # HEAD never pays: it must not run deliver() or settle a payment (finding from the 2026-12-16 Base Sepolia
    # conformance run). An unpaid HEAD still gets the same 402 offer as GET; a HEAD carrying a payment gets the
    # offer plus an error, and nothing is verified, settled or charged.
    is_head = request.method == "HEAD"
    if raw_key and not is_head:
        return _paywall_via_credit_key(conn, raw_key, price_usd, amount, deliver, deferred_writes)
    address = receiver()
    if not address:
        record_stage("unavailable")
        return jsonify(error="x402_unavailable"), 503
    url = current_app.config.get("PUBLIC_URL", "").rstrip("/") + request.path if current_app.config.get("PUBLIC_URL") \
        else request.base_url
    requirements = {"scheme": "exact", "network": NETWORK, "amount": amount, "asset": ASSET, "payTo": address,
                    "maxTimeoutSeconds": 60, "extra": {"assetTransferMethod": "eip3009", "name": TOKEN_NAME, "version": "2"}}
    resource = {"url": url, "description": description, "mimeType": mime, **(resource_extra or {})}

    def payment_required(error=None):
        challenge = {"x402Version": 2, "resource": resource, "accepts": [requirements]}
        if discovery:
            challenge["extensions"] = {"bazaar": discovery}
        if error:
            challenge["error"] = error
        body = {
            **challenge,
            "error": error or "payment_required",
            "currency": "USDC",
            "network": "Base",
            "amount_usd": str(price_usd),
        }
        resp = jsonify(body)
        resp.status_code = 402
        resp.headers["PAYMENT-REQUIRED"] = base64.b64encode(json.dumps(challenge, separators=(",", ":")).encode()).decode()
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Expose-Headers"] = "PAYMENT-REQUIRED, PAYMENT-RESPONSE"
        return resp

    signed = request.headers.get("PAYMENT-SIGNATURE", "")
    if is_head and (signed or raw_key):
        record_stage("head_payment_refused")
        return payment_required("payment_not_accepted_on_head")
    if not signed:
        record_stage("challenge_issued")
        return payment_required()
    record_stage("signature_received")
    try:
        payload = json.loads(base64.urlsafe_b64decode((signed + "=" * (-len(signed) % 4)).encode()).decode())
    except Exception:
        record_stage("signature_malformed")
        return payment_required("Invalid PAYMENT-SIGNATURE")
    accepted = payload.get("accepted") if isinstance(payload, dict) else None
    accepted = accepted if isinstance(accepted, dict) else {}
    signed_resource = payload.get("resource") if isinstance(payload, dict) else None
    signed_resource = signed_resource if isinstance(signed_resource, dict) else {}
    extra = accepted.get("extra") if isinstance(accepted.get("extra"), dict) else {}
    if (not isinstance(payload, dict) or payload.get("x402Version") != 2 or signed_resource.get("url") != url
            or accepted.get("network") != NETWORK or accepted.get("scheme") != "exact"
            or str(accepted.get("asset", "")).lower() != ASSET or str(accepted.get("payTo", "")).lower() != address
            or str(accepted.get("amount")) != amount or extra.get("assetTransferMethod") != "eip3009"):
        record_stage("requirements_mismatch")
        return payment_required("Payment does not match the requested amount, network, token, recipient or resource")
    body = {"x402Version": 2, "paymentPayload": payload, "paymentRequirements": requirements}
    try:
        verification = _post("/verify", body, 20)
    except (requests.RequestException, ValueError) as exc:
        record_stage("verification_unavailable")
        log.warning("x402 verify unavailable: %s", exc)
        return jsonify(error="payment_verifier_unavailable"), 503
    if not verification.get("isValid"):
        record_stage("verification_rejected")
        return payment_required(verification.get("invalidReason", "Payment verification failed"))
    record_stage("verification_passed")
    data = deliver()
    try:
        settlement = _post("/settle", body, 45)
    except (requests.RequestException, ValueError) as exc:
        record_stage("settlement_uncertain")
        log.warning("x402 settlement uncertain: %s", exc)
        return jsonify(error="settlement_status_unknown",
                       message="Check the same signed payment with the facilitator before retrying."), 202
    if not settlement.get("success"):
        if settlement.get("errorReason") == "settlement_pending":
            record_stage("settlement_pending")
            return jsonify(error="settlement_pending", transaction=settlement.get("transaction")), 202
        record_stage("settlement_rejected")
        return payment_required(settlement.get("errorReason", "Settlement failed"))
    tx = str(settlement.get("transaction", "")).lower()
    if settlement.get("network") != NETWORK or not TX_RE.fullmatch(tx):
        record_stage("settlement_reconciliation_required")
        log.error("x402 facilitator returned invalid settlement metadata")
        return jsonify(error="settlement_reconciliation_required"), 202
    try:
        with conn:
            conn.execute("INSERT INTO x402_payments (tx, resource, amount_usd, created_at) VALUES (?, ?, ?, ?)",
                         (tx, request.path, str(price_usd), dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")))
            # This table may be used standalone; full application installs the conversion queue schema.
            is_test_request = current_app.extensions.get("conversion_is_test")
            if is_test_request:
                origin = getattr(g, "conversion_origin", None)
                channel, is_test = origin if origin is not None else ("x402", is_test_request())
                if not is_test:
                    result = data.get("scan", {})
                    scan_id = result.get("scan_id") if isinstance(result, dict) else None
                    conversion_queue.enqueue(conn, "paid", "x402:" + tx, channel, scan_id)
    except sqlite3.IntegrityError:  # this transaction already paid for a response
        record_stage("payment_already_consumed")
        return jsonify(error="payment_already_consumed"), 409
    except sqlite3.Error:
        # Settled on chain but not recorded: still deliver what was paid for, and leave a loud trace to reconcile.
        log.exception("x402 payment %s settled but not recorded", tx)
        record_stage("settled_unrecorded")
    else:
        record_stage("settled")
    for persist in deferred_writes:
        persist()
    if not current_app.config.get("TESTING"):
        _is_test_fn = current_app.extensions.get("conversion_is_test")
        _is_test = bool(_is_test_fn()) if callable(_is_test_fn) else False
        if not _is_test:
            _dom = ""
            if isinstance(data, dict):
                _dom = str(data.get("domain") or (data.get("scan") or {}).get("domain") or "")
            owner_telegram.notify_async(
                f"x402 Payment Settled (Base USDC)\n"
                f"Amount: ${price_usd} USDC\n"
                f"Endpoint: {request.path}\n"
                + (f"Domain: {_dom}\n" if _dom else "")
                + f"Tx: https://basescan.org/tx/{tx}",
                is_test=False,
            )
    resp = jsonify(data)
    resp.headers["PAYMENT-RESPONSE"] = base64.b64encode(json.dumps(settlement, separators=(",", ":")).encode()).decode()
    resp.headers["Cache-Control"] = "no-store"
    return resp


def _extract_target(data):
    """Best-effort short target label (domain or host list) for credit-key audit logging."""
    q_dom = (request.args.get("domain") or request.args.get("host") or "").strip()
    if q_dom:
        return q_dom[:200]
    if isinstance(data, dict):
        dom = data.get("domain") or (data.get("scan") or {}).get("domain")
        if dom:
            return str(dom)[:200]
        results = data.get("results")
        if isinstance(results, list) and results:
            doms = [str(item.get("domain") or item.get("host") or "") for item in results if isinstance(item, dict)]
            doms = [d for d in doms if d]
            if doms:
                shown = ", ".join(doms[:3])
                return (f"{shown} (+{len(doms) - 3})" if len(doms) > 3 else shown)[:200]
    body = request.get_json(silent=True) or {}
    if isinstance(body, dict):
        if body.get("domain") or body.get("host"):
            return str(body.get("domain") or body.get("host"))[:200]
        if isinstance(body.get("domains"), list):
            doms = [str(d) for d in body["domains"] if d]
            if doms:
                shown = ", ".join(doms[:3])
                return (f"{shown} (+{len(doms) - 3})" if len(doms) > 3 else shown)[:200]
    return ""


def _credit_keys_snapshot(conn):
    init(conn)
    now_iso = _utc_iso()
    keys_rows = conn.execute(
        """
        SELECT k.id, k.prefix, k.label, k.budget_units, k.spent_units, k.expires_at, k.created_at, k.revoked_at,
               (SELECT COUNT(*) FROM x402_credit_usage u WHERE u.key_id = k.id) AS calls
        FROM x402_credit_keys k
        ORDER BY k.id DESC
        """
    ).fetchall()
    keys = []
    for r in keys_rows:
        budget = int(r["budget_units"])
        spent = int(r["spent_units"])
        remaining = max(0, budget - spent)
        if r["revoked_at"]:
            status = "REVOKED"
        elif now_iso >= r["expires_at"]:
            status = "EXPIRED"
        else:
            status = "ACTIVE"
        keys.append({
            "id": r["id"],
            "prefix": r["prefix"],
            "label": r["label"],
            "status": status,
            "budget_usd": _format_usd(budget),
            "spent_usd": _format_usd(spent),
            "remaining_usd": _format_usd(remaining),
            "calls": int(r["calls"] or 0),
            "pct_used": round((spent * 100.0 / budget), 1) if budget > 0 else 0.0,
            "created_at": r["created_at"],
            "expires_at": r["expires_at"],
            "revoked_at": r["revoked_at"],
        })
    usage_rows = conn.execute(
        """
        SELECT u.id, u.created_at, k.prefix, k.label, u.resource, u.target, u.amount_usd
        FROM x402_credit_usage u
        JOIN x402_credit_keys k ON k.id = u.key_id
        ORDER BY u.id DESC
        LIMIT 100
        """
    ).fetchall()
    return {"now_utc": now_iso, "keys": keys, "usage": [dict(u) for u in usage_rows]}


def register_admin(bp, deps):
    """Owner-only live credit API key & usage monitor (/admin/credit-keys)."""

    def _guard():
        password_hash = current_app.config.get("ADMIN_PASSWORD_HASH")
        auth = request.authorization
        basic_ok = bool(
            password_hash and auth and auth.username == "admin"
            and check_password_hash(password_hash, auth.password or "")
        )
        if not (deps["is_admin_visitor"]() or basic_ok):
            if not password_hash and not deps["is_admin_visitor"]():
                abort(404)
            return Response(status=401, headers={"WWW-Authenticate": 'Basic realm="Quantum Aether admin", charset="UTF-8"'})
        if request.method == "POST" and request.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            abort(400)
        return None

    @bp.get("/admin/credit-keys.json")
    def admin_credit_keys_json():
        denied = _guard()
        if denied:
            return denied
        snap = _credit_keys_snapshot(deps["db"]())
        resp = jsonify(snap)
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        return resp

    @bp.post("/admin/credit-keys/<prefix>/revoke")
    def admin_credit_key_revoke(prefix):
        denied = _guard()
        if denied:
            return denied
        revoke_credit_key(deps["db"](), prefix)
        return redirect("/admin/credit-keys", code=303)

    @bp.get("/admin/credit-keys")
    def admin_credit_keys_page():
        denied = _guard()
        if denied:
            return denied
        snap = _credit_keys_snapshot(deps["db"]())
        esc = html_lib.escape
        key_rows_html = []
        for k in snap["keys"]:
            badge_bg = {"ACTIVE": "#065f46", "REVOKED": "#7f1d1d", "EXPIRED": "#78350f"}.get(k["status"], "#334155")
            action_html = (
                f'<form method="post" action="/admin/credit-keys/{esc(k["prefix"])}/revoke" style="margin:0">'
                f'<button type="submit" style="background:#b91c1c;color:#fff;border:0;border-radius:8px;'
                f'padding:6px 10px;font-weight:700;cursor:pointer">إلغاء المفتاح</button></form>'
                if k["status"] == "ACTIVE" else f'<span style="color:#94a3b8">{esc(k["revoked_at"] or "—")}</span>'
            )
            key_rows_html.append(
                f'<tr>'
                f'<td><strong>{esc(k["label"])}</strong><br><code dir="ltr">{esc(k["prefix"])}…</code></td>'
                f'<td><span style="display:inline-block;padding:3px 9px;border-radius:999px;background:{badge_bg};'
                f'font-size:12px;font-weight:700">{esc(k["status"])}</span></td>'
                f'<td dir="ltr">${esc(k["spent_usd"])} / ${esc(k["budget_usd"])} ({k["pct_used"]}%)<br>'
                f'<small style="color:#67e8f9">Remaining: ${esc(k["remaining_usd"])}</small></td>'
                f'<td>{k["calls"]}</td>'
                f'<td dir="ltr"><small>{esc(k["expires_at"])}</small></td>'
                f'<td>{action_html}</td>'
                f'</tr>'
            )
        usage_rows_html = [
            f'<tr>'
            f'<td dir="ltr"><small>{esc(u["created_at"])}</small></td>'
            f'<td>{esc(u["label"])} <code dir="ltr">({esc(u["prefix"])}…)</code></td>'
            f'<td dir="ltr"><code>{esc(u["resource"])}</code></td>'
            f'<td dir="ltr">{esc(u["target"] or "—")}</td>'
            f'<td dir="ltr">${esc(u["amount_usd"])}</td>'
            f'</tr>'
            for u in snap["usage"]
        ]
        html = (
            '<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex, nofollow">'
            '<meta http-equiv="refresh" content="30">'
            '<title>مراقبة مفاتيح الكريدت · Quantum Aether</title>'
            '<style>'
            'body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0b1930;color:#e2e8f0;margin:0;padding:18px}'
            '.wrap{max-width:1080px;margin:0 auto}'
            '.card{background:rgba(15,23,42,.82);border:1px solid rgba(148,163,184,.25);border-radius:14px;padding:16px;margin-bottom:16px;overflow-x:auto}'
            'h1,h2{margin:0 0 10px;color:#f8fafc}'
            'table{width:100%;border-collapse:collapse;font-size:14px}'
            'th,td{padding:10px 8px;border-bottom:1px solid rgba(148,163,184,.18);text-align:start;vertical-align:top}'
            'th{color:#93c5fd;font-weight:700}'
            'a{color:#67e8f9}'
            '</style></head><body><div class="wrap">'
            f'<h1>مراقبة مفاتيح الاختبار والكريدت</h1>'
            f'<p style="color:#94a3b8;margin:0 0 14px">تحديث تلقائي كل 30 ثانية · آخر فحص <bdi dir="ltr">{esc(snap["now_utc"])}</bdi> · '
            f'<a href="/admin/credit-keys">تحديث الآن</a> · <a href="/admin/credit-keys.json">JSON</a> · <a href="/admin/agents-live">لوحة الوكلاء</a></p>'
            '<div class="card"><h2>المفاتيح المُصدرة</h2>'
            '<table><thead><tr><th>التسمية / البادئة</th><th>الحالة</th><th>الصرف / السقف</th><th>الاستدعاءات</th><th>الانتهاء</th><th>إجراء</th></tr></thead>'
            f'<tbody>{"".join(key_rows_html) or "<tr><td colspan=6>لا توجد مفاتيح بعد</td></tr>"}</tbody></table></div>'
            '<div class="card"><h2>سجل عمليات المفاتيح (آخر 100 طلب)</h2>'
            '<table><thead><tr><th>الوقت (UTC)</th><th>المفتاح</th><th>المسار</th><th>النطاق المفحوص</th><th>التكلفة</th></tr></thead>'
            f'<tbody>{"".join(usage_rows_html) or "<tr><td colspan=5>لم ينفّذ أي طلب بعد</td></tr>"}</tbody></table></div>'
            '</div></body></html>'
        )
        resp = Response(html, mimetype="text/html")
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        return resp
