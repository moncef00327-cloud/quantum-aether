"""Tests for 2026-12-07 protocol upgrades: $0.02 x402 scan, MCP 2026-07-28, A2A 1.0.0, and protocol_watchdog."""
import base64
import json
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import a2a_agent
import quantum_saas_app as app_mod
from tools import protocol_watchdog

PAY_TO = "0x1111111111111111111111111111111111111111"
FAKE_SCAN = {
    "domain": "cloudflare.com",
    "ip": "104.16.132.229",
    "port": 443,
    "scanned_at": "2026-12-07T08:00:00+00:00",
    "scanner_version": "2.0",
    "grade": "A",
    "key_exchange": {"version": "TLSv1.3", "cipher": "TLS_AES_128_GCM_SHA256", "group": "X25519MLKEM768", "pq": True, "hrr": False, "kx": "TLS1.3"},
    "certificate": {"verified": True, "key_algorithm": "ECDSA", "key_bits": 256, "curve": "secp256r1", "signature_algorithm": "ecdsa-with-SHA256", "subject": "cloudflare.com", "issuer": "Google Trust Services", "days_left": 60, "leaf_sha256": "aa" * 32, "spki_sha256": "bb" * 32},
    "findings": [{"code": "KX_PQ_HYBRID", "status": "ok", "params": {"group": "X25519MLKEM768"}}],
    "endpoints": [{"ip": "104.16.132.229", "family": 4, "group": "X25519MLKEM768", "pq": True, "version": "TLSv1.3", "error": None, "undetermined": False}],
}


def _payment_from_challenge(challenge: dict) -> dict:
    return {
        "x402Version": 2,
        "resource": challenge["resource"],
        "accepted": challenge["accepts"][0],
        "payload": {"signature": "0x" + "ab" * 65},
    }


def _sig_header(challenge: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(_payment_from_challenge(challenge)).encode()).decode().rstrip("=")


class ProtocolUpgrades202612Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.scanner = mock.Mock(return_value=dict(FAKE_SCAN))
        self.app = app_mod.create_app({
            "TESTING": True,
            "DATA_DIR": self.tmp.name,
            "DB_PATH": os.path.join(self.tmp.name, "test.db"),
            "USDC_BASE_ADDR": PAY_TO,
            "PUBLIC_URL": "https://ather-quantum.com",
        }, scanner=self.scanner)
        self.tx_counter = 0

        def fake_facilitator(path, body):
            if path == "/verify":
                return {"isValid": True}
            self.tx_counter += 1
            return {"success": True, "network": "eip155:8453", "transaction": "0x" + f"{self.tx_counter:064x}"}

        self.app.extensions["x402_facilitator"] = fake_facilitator
        self.client = self.app.test_client()

    def rpc(self, method, params=None, path="/mcp", headers=None):
        body = {"jsonrpc": "2.0", "id": 1, "method": method}
        if params is not None:
            body["params"] = params
        return self.client.post(path, json=body, headers=headers or {})

    def test_x402_scan_002_validation_402_and_settlement(self):
        # 1) Invalid domain -> 400
        self.assertEqual(self.client.get("/api/v1/x402/scan?domain=127.0.0.1").status_code, 400)
        self.assertEqual(self.client.post("/api/v1/x402/scan", json={"domain": "localhost"}).status_code, 400)

        # 2) Unpaid -> 402 with $0.02 (20000 units)
        r402 = self.client.get("/api/v1/x402/scan?domain=cloudflare.com")
        self.assertEqual(r402.status_code, 402)
        ch = json.loads(base64.b64decode(r402.headers["PAYMENT-REQUIRED"]).decode())
        self.assertEqual(ch["accepts"][0]["amount"], "20000")
        self.assertEqual(ch["accepts"][0]["network"], "eip155:8453")
        self.scanner.assert_not_called()

        # 3) Paid POST & GET -> 200 with x402_scan_v1 + signed_receipt
        r200 = self.client.post(
            "/api/v1/x402/scan",
            json={"domain": "cloudflare.com"},
            headers={"PAYMENT-SIGNATURE": _sig_header(ch)},
        )
        self.assertEqual(r200.status_code, 200)
        data = r200.get_json()
        self.assertEqual(data["sku"], "x402_scan_v1")
        self.assertEqual(data["domain"], "cloudflare.com")
        self.assertEqual(data["scan"]["grade"], "A")
        self.assertIn("signed_receipt", data)
        self.scanner.assert_called_once_with("cloudflare.com")

    def test_mcp_2026_07_28_headers_scan_tls_signed_and_host_alias(self):
        init = self.rpc(
            "initialize",
            {"protocolVersion": "2026-07-28", "capabilities": {}, "clientInfo": {"name": "mcp2-client", "version": "1.0"}},
        )
        self.assertEqual(init.status_code, 200)
        self.assertEqual(init.json["result"]["protocolVersion"], "2026-07-28")
        self.assertEqual(init.headers.get("MCP-Protocol-Version"), "2026-07-28")
        self.assertEqual(init.headers.get("Mcp-Method"), "initialize")

        # scan_tls_signed unpaid -> 402 challenge ($0.02 = 20000 units), accepting host alias
        r_unpaid = self.rpc(
            "tools/call",
            {"name": "scan_tls_signed", "arguments": {"host": "cloudflare.com"}},
            headers={"MCP-Protocol-Version": "2026-07-28"},
        )
        self.assertEqual(r_unpaid.headers.get("Mcp-Method"), "tools/call")
        self.assertEqual(r_unpaid.headers.get("Mcp-Name"), "scan_tls_signed")
        ch = r_unpaid.json["result"]["structuredContent"]
        self.assertTrue(r_unpaid.json["result"]["isError"])
        self.assertEqual(ch["accepts"][0]["amount"], "20000")

        # Paid via _meta.x402/payment
        r_paid = self.rpc(
            "tools/call",
            {"name": "scan_tls_signed", "arguments": {"host": "cloudflare.com"}, "_meta": {"x402/payment": _payment_from_challenge(ch)}},
        )
        self.assertFalse(r_paid.json["result"]["isError"])
        self.assertEqual(r_paid.json["result"]["structuredContent"]["sku"], "x402_scan_v1")
        self.assertIn("signed_receipt", r_paid.json["result"]["structuredContent"])

        # /mcp/free blocks paid scan_tls_signed
        blocked = self.rpc("tools/call", {"name": "scan_tls_signed", "arguments": {"domain": "cloudflare.com"}}, path="/mcp/free")
        self.assertEqual(blocked.json["error"]["code"], -32602)

        # host alias works on get_live_cbom too (returns 402 instead of 400 invalid args)
        cbom_402 = self.rpc("tools/call", {"name": "get_live_cbom", "arguments": {"host": "cloudflare.com"}})
        self.assertEqual(cbom_402.json["result"]["structuredContent"]["accepts"][0]["amount"], "250000")

    def test_a2a_v1_card_and_pascal_case_methods(self):
        card = self.client.get("/.well-known/agent-card.json").json
        jwks = self.client.get("/.well-known/jwks.json").json
        self.assertEqual(card["protocolVersion"], "1.0.0")
        self.assertEqual([i["protocolVersion"] for i in card["supportedInterfaces"]], ["1.0.0", "0.3.0"])
        hdr = a2a_agent.verify_agent_card_signature(card, jwks)
        self.assertEqual(hdr["alg"], "EdDSA")

        r_send = self.client.post("/a2a", json={
            "jsonrpc": "2.0", "id": 1, "method": "SendMessage",
            "params": {"message": {"role": "user", "messageId": "m1", "parts": [{"kind": "text", "text": "Is cloudflare.com post-quantum ready?"}]}},
        })
        self.assertEqual(r_send.status_code, 200)
        tid = r_send.json["result"]["messageId"]

        r_get = self.client.post("/a2a", json={"jsonrpc": "2.0", "id": 2, "method": "GetTask", "params": {"id": tid}})
        self.assertEqual(r_get.json["result"]["id"], tid)
        self.assertEqual(r_get.json["result"]["status"]["state"], "completed")

        r_cancel = self.client.post("/a2a", json={"jsonrpc": "2.0", "id": 3, "method": "CancelTask", "params": {"id": tid}})
        self.assertEqual(r_cancel.json["error"]["code"], -32002)

    def test_protocol_watchdog_checks_health_telemetry_and_upstream_drift(self):
        state_path = os.path.join(self.tmp.name, "wd_state.json")
        report_path = os.path.join(self.tmp.name, "wd_report.json")
        db_path = os.path.join(self.tmp.name, "wd.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE agent_calls (id INTEGER PRIMARY KEY, ts TEXT, protocol TEXT, action TEXT, client_name TEXT, domain TEXT, status TEXT)")
        conn.execute("CREATE TABLE x402_payments (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO agent_calls VALUES (1, datetime('now'), 'mcp', 'unknown_tool', 'bot', '', 'http_400')")
        conn.commit()
        conn.close()

        with open(state_path, "w", encoding="utf-8") as f:
            json.dump({"upstream_versions": {"mcp": "v1.0.0", "a2a": "v1.0.0", "x402": "v2.0.0"}}, f)

        def fake_http(url, *, method="GET", json_body=None, headers=None, timeout=12.0):
            if "api.github.com/repos/modelcontextprotocol/modelcontextprotocol" in url:
                return 200, {}, json.dumps({"tag_name": "v2.0.0"})
            if "api.github.com/repos/a2aproject/A2A" in url:
                return 200, {}, json.dumps({"tag_name": "v1.0.0"})
            if "api.github.com/repos/coinbase/x402" in url:
                return 200, {}, json.dumps({"tag_name": "v2.0.0"})
            path = url.split("https://ather-quantum.com", 1)[-1]
            if method == "POST":
                resp = self.client.post(path, json=json_body, headers=headers or {})
            else:
                resp = self.client.get(path, headers=headers or {})
            return resp.status_code, {k.lower(): v for k, v in resp.headers.items()}, resp.get_data(as_text=True)

        sent_msgs = []
        rep = protocol_watchdog.run_watchdog(
            base_url="https://ather-quantum.com",
            db_path=db_path,
            state_path=state_path,
            report_path=report_path,
            send_telegram=True,
            http_call=fake_http,
            telegram_fn=lambda txt: sent_msgs.append(txt) or [101],
        )
        self.assertTrue(rep["health"]["ok"], rep["health"])
        self.assertEqual(rep["telemetry"]["total_24h"], 1)
        self.assertEqual(len(rep["upstream"]["new_releases"]), 1)
        self.assertEqual(rep["upstream"]["new_releases"][0]["latest"], "v2.0.0")
        self.assertTrue(rep["alert_sent"])
        self.assertEqual(len(sent_msgs), 1)
        self.assertIn("v2.0.0", sent_msgs[0])

    def test_mcp_directory_probe_defaults_and_a2a_chrome_2027_skill(self):
        # Empty-arg probe calls to generate_pq_config and get_a2ui_card should return 200 with clean defaults
        r1 = self.rpc("tools/call", {"name": "generate_pq_config", "arguments": {}})
        self.assertEqual(r1.status_code, 200)
        self.assertFalse(r1.get_json()["result"]["isError"])
        r2 = self.rpc("tools/call", {"name": "get_a2ui_card", "arguments": {}})
        self.assertEqual(r2.status_code, 200)
        self.assertFalse(r2.get_json()["result"]["isError"])
        # Invalid server still rejected cleanly
        r_bad = self.rpc("tools/call", {"name": "generate_pq_config", "arguments": {"server": "invalid-srv"}})
        self.assertEqual(r_bad.get_json()["error"]["code"], -32602)

        # A2A 1.0.0 card advertises chrome-2027-p256 and handles it
        card = self.client.get("/.well-known/agent-card.json").get_json()
        skill_ids = [s["id"] for s in card["skills"]]
        self.assertIn("chrome-2027-p256", skill_ids)
        resp = self.client.post("/a2a", json={
            "jsonrpc": "2.0", "id": 7, "method": "SendMessage",
            "params": {"message": {"role": "user", "parts": [{"kind": "data", "data": {"skill": "chrome-2027-p256"}}]}},
        })
        self.assertEqual(resp.status_code, 200)
        parts = resp.get_json()["result"]["parts"]
        data_part = next(p["data"] for p in parts if p.get("kind") == "data")
        self.assertEqual(data_part["skill"], "chrome-2027-p256")
        self.assertEqual(data_part["chrome_cutoff_date"], "2027-03-15")


if __name__ == "__main__":
    unittest.main()
