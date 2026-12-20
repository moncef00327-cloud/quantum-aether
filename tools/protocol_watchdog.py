#!/usr/bin/env python3
"""Zero-token periodic protocol self-check, friction telemetry, and upstream spec-drift watchdog.

Runs daily via quantum_protocol_watchdog.timer (no AI/LLM tokens spent):
1. Checks live protocol health (/agents, /.well-known/agent-service.json, signed A2A v1.0 card + JWKS offline verify,
   /.well-known/x402, /.well-known/ucp, MCP 2026-07-28 initialize + tools/list, and $0.02 /api/v1/x402/scan 402 challenge).
2. Summarizes 24h agent call volume, 400/402/500 friction, unknown_tool hits, and settled x402 payments from SQLite.
3. Checks GitHub public API for new upstream releases/tags on MCP, A2A, and x402, recording baseline on first run
   and alerting Omar via owner_telegram.send_sync only on live health failures or new upstream releases.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import a2a_agent  # noqa: E402
import owner_telegram  # noqa: E402

DEFAULT_BASE_URL = "https://ather-quantum.com"
DEFAULT_DB_PATH = "/var/lib/quantum_saas/quantum_saas.db"
DEFAULT_STATE_PATH = "/var/lib/quantum_saas/protocol_watchdog_state.json"
DEFAULT_REPORT_PATH = "/var/lib/quantum_saas/protocol_watchdog_latest.json"
UPSTREAM_REPOS = (
    ("mcp", "modelcontextprotocol/modelcontextprotocol"),
    ("a2a", "a2aproject/A2A"),
    ("x402", "coinbase/x402"),
)
USER_AGENT = "QuantumAetherWatchdog/1.0 (+https://ather-quantum.com/.well-known/agent-card.json)"


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write_json(path: str, data: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def _default_http_call(url: str, *, method: str = "GET", json_body: dict | None = None, headers: dict | None = None, timeout: float = 12.0):
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    raw_data = None
    if json_body is not None:
        raw_data = json.dumps(json_body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=raw_data, method=method, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read(1_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        body = exc.read(1_000_000).decode("utf-8", "replace") if exc.fp else ""
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, body


def check_live_protocols(base_url: str, *, http_call=_default_http_call) -> dict:
    b = base_url.rstrip("/")
    checks: dict[str, dict] = {}
    failures: list[str] = []

    def record(name: str, ok: bool, detail: str = "", **extra):
        checks[name] = {"ok": ok, "detail": detail, **extra}
        if not ok:
            failures.append(f"{name}: {detail}")

    # 1) Plain JSON / HTML endpoints
    for name, path in (
        ("agents_page", "/agents"),
        ("agent_service", "/.well-known/agent-service.json"),
        ("x402_discovery", "/.well-known/x402"),
        ("ucp_profile", "/.well-known/ucp"),
    ):
        try:
            st, _, _ = http_call(b + path)
            record(name, st == 200, f"HTTP {st}")
        except Exception as exc:
            record(name, False, f"{type(exc).__name__}: {exc}")

    # 2) Signed A2A v1.0 Agent Card + offline Ed25519 JWKS verification
    try:
        st_card, _, raw_card = http_call(b + "/.well-known/agent-card.json")
        st_jwks, _, raw_jwks = http_call(b + "/.well-known/jwks.json")
        if st_card != 200 or st_jwks != 200:
            record("a2a_signed_card", False, f"card HTTP {st_card}, jwks HTTP {st_jwks}")
        else:
            card = json.loads(raw_card)
            jwks = json.loads(raw_jwks)
            hdr = a2a_agent.verify_agent_card_signature(card, jwks)
            pv = card.get("protocolVersion")
            ok = pv == "1.0.0" and hdr.get("alg") == "EdDSA"
            record("a2a_signed_card", ok, f"protocolVersion={pv}, alg={hdr.get('alg')}")
    except Exception as exc:
        record("a2a_signed_card", False, f"{type(exc).__name__}: {exc}")

    # 3) MCP 2026-07-28 initialize + tools/list + stateless headers
    try:
        st_init, hdr_init, raw_init = http_call(
            b + "/mcp",
            method="POST",
            json_body={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2026-07-28", "capabilities": {}, "clientInfo": {"name": "qa-watchdog", "version": "1.0"}},
            },
        )
        init_doc = json.loads(raw_init) if raw_init else {}
        neg = (init_doc.get("result") or {}).get("protocolVersion")
        hdr_ver = hdr_init.get("mcp-protocol-version")
        hdr_method = hdr_init.get("mcp-method")

        st_list, _, raw_list = http_call(
            b + "/mcp",
            method="POST",
            headers={"MCP-Protocol-Version": "2026-07-28"},
            json_body={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        tools = ((json.loads(raw_list) if raw_list else {}).get("result") or {}).get("tools") or []
        tool_names = {t.get("name") for t in tools if isinstance(t, dict)}
        ok = (
            st_init == 200
            and neg == "2026-07-28"
            and hdr_ver == "2026-07-28"
            and hdr_method == "initialize"
            and st_list == 200
            and "scan_tls_signed" in tool_names
        )
        record("mcp_2026_07_28", ok, f"negotiated={neg}, tools={len(tools)}, has_scan_tls_signed={'scan_tls_signed' in tool_names}")
    except Exception as exc:
        record("mcp_2026_07_28", False, f"{type(exc).__name__}: {exc}")

    # 4) Sub-dollar $0.02 x402 live scan challenge
    try:
        st_scan, hdr_scan, raw_scan = http_call(b + "/api/v1/x402/scan?domain=example.com")
        body_scan = json.loads(raw_scan) if raw_scan else {}
        pr_raw = hdr_scan.get("payment-required") or ""
        if pr_raw:
            ch = json.loads(base64.b64decode(pr_raw).decode("utf-8"))
        else:
            ch = body_scan
        amount = ((ch.get("accepts") or [{}])[0]).get("amount")
        ok = st_scan == 402 and amount == "20000"
        record("x402_micro_scan_002", ok, f"HTTP {st_scan}, amount={amount}")
    except Exception as exc:
        record("x402_micro_scan_002", False, f"{type(exc).__name__}: {exc}")

    return {"ok": not failures, "failures": failures, "checks": checks}


def collect_friction_telemetry(db_path: str) -> dict:
    if not db_path or not os.path.exists(db_path):
        return {"available": False, "total_24h": 0, "by_protocol": {}, "errors_24h": [], "x402_payments_total": 0}
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        by_proto: dict[str, int] = {}
        total_24h = 0
        for proto, cnt in conn.execute(
            "SELECT protocol, COUNT(*) FROM agent_calls WHERE ts >= datetime('now', '-24 hours') GROUP BY protocol"
        ).fetchall():
            by_proto[str(proto)] = int(cnt)
            total_24h += int(cnt)

        errors_24h = [
            {"protocol": r[0], "action": r[1], "status": r[2], "count": int(r[3])}
            for r in conn.execute(
                "SELECT protocol, action, status, COUNT(*) AS n FROM agent_calls "
                "WHERE ts >= datetime('now', '-24 hours') AND (status LIKE 'http_4%' OR status LIKE 'http_5%' OR action LIKE 'unknown_tool%' OR status='error') "
                "GROUP BY protocol, action, status ORDER BY n DESC LIMIT 15"
            ).fetchall()
        ]
        try:
            x402_total = int(conn.execute("SELECT COUNT(*) FROM x402_payments").fetchone()[0])
        except Exception:
            x402_total = 0
        return {
            "available": True,
            "total_24h": total_24h,
            "by_protocol": by_proto,
            "errors_24h": errors_24h,
            "x402_payments_total": x402_total,
        }
    finally:
        conn.close()


def check_upstream_specs(prev_versions: dict[str, str], *, http_call=_default_http_call) -> dict:
    current: dict[str, str] = {}
    new_releases: list[dict] = []
    errors: dict[str, str] = {}

    for key, repo in UPSTREAM_REPOS:
        tag = None
        try:
            st, _, raw = http_call(f"https://api.github.com/repos/{repo}/releases/latest", timeout=10.0)
            if st == 200 and raw:
                doc = json.loads(raw)
                tag = str(doc.get("tag_name") or "").strip() or None
            elif st == 404:
                st_t, _, raw_t = http_call(f"https://api.github.com/repos/{repo}/tags?per_page=1", timeout=10.0)
                if st_t == 200 and raw_t:
                    arr = json.loads(raw_t)
                    if isinstance(arr, list) and arr:
                        tag = str(arr[0].get("name") or "").strip() or None
            else:
                errors[key] = f"HTTP {st}"
        except Exception as exc:
            errors[key] = f"{type(exc).__name__}: {exc}"

        if tag:
            current[key] = tag
            prev = prev_versions.get(key)
            if prev and prev != tag:
                new_releases.append({"spec": key, "repo": repo, "previous": prev, "latest": tag})
        elif key in prev_versions:
            current[key] = prev_versions[key]

    return {"versions": current, "new_releases": new_releases, "errors": errors}


def run_watchdog(
    *,
    base_url: str = DEFAULT_BASE_URL,
    db_path: str = DEFAULT_DB_PATH,
    state_path: str = DEFAULT_STATE_PATH,
    report_path: str = DEFAULT_REPORT_PATH,
    send_telegram: bool = True,
    http_call=_default_http_call,
    telegram_fn=None,
) -> dict:
    prev_state: dict = {}
    if state_path and os.path.exists(state_path):
        try:
            prev_state = json.loads(Path(state_path).read_text(encoding="utf-8"))
        except Exception:
            prev_state = {}

    health = check_live_protocols(base_url, http_call=http_call)
    telemetry = collect_friction_telemetry(db_path)
    upstream = check_upstream_specs(prev_state.get("upstream_versions") or {}, http_call=http_call)

    report = {
        "checked_at": _now_iso(),
        "base_url": base_url,
        "health": health,
        "telemetry": telemetry,
        "upstream": upstream,
        "alert_sent": False,
    }

    if state_path:
        _atomic_write_json(state_path, {
            "updated_at": report["checked_at"],
            "upstream_versions": upstream["versions"],
            "last_health_ok": health["ok"],
        })
    if report_path:
        _atomic_write_json(report_path, report)

    if send_telegram and (not health["ok"] or upstream["new_releases"]):
        lines = ["تقرير مراقب البروتوكولات الدوري (Quantum Aether):"]
        if not health["ok"]:
            lines.append("⚠️ أعطال فحص حي:")
            for f in health["failures"]:
                lines.append(f"- {f}")
        if upstream["new_releases"]:
            lines.append("🆕 تحديثات مواصفات جديدة على GitHub:")
            for rel in upstream["new_releases"]:
                lines.append(f"- {rel['spec']} ({rel['repo']}): {rel['previous']} -> {rel['latest']}")
        sender = telegram_fn or owner_telegram.send_sync
        mids = sender("\n".join(lines))
        report["alert_sent"] = bool(mids)

    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Quantum Aether periodic protocol watchdog (zero AI tokens).")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--db-path", default=DEFAULT_DB_PATH)
    ap.add_argument("--state-path", default=DEFAULT_STATE_PATH)
    ap.add_argument("--report-path", default=DEFAULT_REPORT_PATH)
    ap.add_argument("--no-telegram", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    rep = run_watchdog(
        base_url=args.base_url,
        db_path=args.db_path,
        state_path=args.state_path,
        report_path=args.report_path,
        send_telegram=not args.no_telegram,
    )
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        print(f"health_ok={rep['health']['ok']} total_24h={rep['telemetry']['total_24h']} new_releases={len(rep['upstream']['new_releases'])}")
    return 0 if rep["health"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
