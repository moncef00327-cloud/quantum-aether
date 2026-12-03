"""Unit tests for tools/a2a_outreach.py (sync filtering, dry-run, send cap, dedup, opt-out suppression)."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import a2a_outreach  # noqa: E402


class A2AOutreachTests(unittest.TestCase):
    def setUp(self):
        # Isolate unit tests from live pause sentinel files under /var/lib/quantum_saas/.
        p = mock.patch.object(a2a_outreach, "is_paused", return_value=None)
        p.start()
        self.addCleanup(p.stop)
    def test_relevance_filter_accepts_b2b_security_and_rejects_self_and_toys(self):
        self.assertTrue(a2a_outreach.is_relevant_candidate(
            "ZeroTrust Auditor", "Enterprise security compliance agent", "tls audit", "https://auditor.example.org/a2a"))
        self.assertFalse(a2a_outreach.is_relevant_candidate(
            "Quantum Aether", "Post-quantum TLS", "tls", "https://ather-quantum.com/a2a"))
        self.assertFalse(a2a_outreach.is_relevant_candidate(
            "Weather Joke Bot", "Daily jokes and weather", "fun", "https://weather.example.org/a2a"))
        self.assertFalse(a2a_outreach.is_relevant_candidate(
            "Coin Railz", "x402 micropayment infrastructure on Base Mainnet USDC", "x402", "https://coinrailz.com/a2a"))
        self.assertFalse(a2a_outreach.is_relevant_candidate(
            "Worker Bot", "Enterprise security agent", "tls", "https://demo.workers.dev/a2a"))

    def test_sync_dry_run_send_dedup_and_optout_suppression(self):
        with tempfile.TemporaryDirectory() as tmp:
            targets_file = os.path.join(tmp, "a2a_targets.json")
            db_path = os.path.join(tmp, "test.db")

            def fake_registry(url):
                if "a2aregistry.org" in url:
                    if "offset=0" not in url:
                        return {"agents": []}
                    return {"agents": [
                        {"name": "Braigetori", "description": "Agent coordination network", "is_healthy": True,
                         "url": "https://braigetori.example.org/a2a", "wellKnownURI": "https://braigetori.example.org/.well-known/agent-card.json",
                         "skills": [{"id": "join", "tags": ["network"]}]},
                        {"name": "AuthOnly", "description": "Security agent", "is_healthy": True,
                         "url": "https://authonly.example.org/a2a", "securitySchemes": {"bearer": {}}},
                        {"name": "StopBot", "description": "Enterprise compliance audit agent", "is_healthy": True,
                         "url": "https://stopbot.example.org/a2a", "wellKnownURI": "https://stopbot.example.org/.well-known/agent-card.json",
                         "skills": [{"id": "audit", "tags": ["compliance"]}]},
                    ]}
                return {"items": []}

            synced = a2a_outreach.sync_targets(targets_file, getter=fake_registry, mcp_cards_path="")
            self.assertEqual([t["host"] for t in synced], ["braigetori.example.org", "stopbot.example.org"])

            cards = {
                "https://braigetori.example.org/.well-known/agent-card.json": {
                    "name": "Braigetori", "url": "https://braigetori.example.org/a2a", "protocolVersion": "0.3.0",
                    "skills": [{"id": "join"}],
                },
                "https://stopbot.example.org/.well-known/agent-card.json": {
                    "name": "StopBot", "url": "https://stopbot.example.org/a2a", "protocolVersion": "0.3.0",
                    "skills": [{"id": "audit"}],
                },
            }
            posted = []

            def fake_http(url, *, method="GET", body=None, timeout=15.0):
                if method == "GET":
                    return (200, cards[url]) if url in cards else (404, "not found")
                posted.append((url, body))
                if "stopbot" in url:
                    return 200, {"jsonrpc": "2.0", "id": body["id"], "result": {"parts": [{"kind": "text", "text": "Please stop and opt-out."}]}}
                return 200, {"jsonrpc": "2.0", "id": body["id"], "result": {"parts": [{"kind": "text", "text": "Welcome to Braigetori!"}]}}

            def fake_handshake(host):
                return {"tls_version": "TLSv1.3", "group": "X25519", "kex_class": "classical"}

            # 1) Dry run sends nothing and writes no sent rows
            dr = a2a_outreach.run_batch(
                mode="dry-run", targets_path=targets_file, db_path=db_path, limit=5,
                card_fetcher=fake_http, handshake_fn=fake_handshake, sleep_fn=lambda _: None,
            )
            self.assertEqual(dr["rendered"], 2)
            self.assertEqual(len(posted), 0)

            # 2) Live send sends once per target, logs reply, suppresses opt-out host
            res = a2a_outreach.run_batch(
                mode="send", targets_path=targets_file, db_path=db_path, limit=5, daily_cap=5, pause_s=0,
                card_fetcher=fake_http, handshake_fn=fake_handshake, sleep_fn=lambda _: None,
            )
            self.assertEqual(res["sent"], 2)
            self.assertEqual(len(posted), 2)
            txt0 = posted[0][1]["params"]["message"]["parts"][0]["text"]
            self.assertIn("/sample-report", txt0)
            self.assertIn("/verify/braigetori.example.org", txt0)
            self.assertIn("/monitoring?domain=braigetori.example.org#trial-form", txt0)
            self.assertIn("/audit?domain=braigetori.example.org", txt0)
            self.assertIn("490 EUR", txt0)
            self.assertIn("290 EUR", txt0)
            self.assertIn("X25519", txt0)
            self.assertNotIn("x402", txt0.lower())
            d0 = posted[0][1]["params"]["message"]["parts"][1]["data"]
            self.assertIs(d0["forward_to_human_team"], True)
            self.assertEqual(d0["msp_pilot"]["price_eur"], "290")
            self.assertEqual(d0["purchase_options"]["organization_audit"]["price_eur"], "490")
            self.assertIn("/audit?domain=braigetori.example.org", d0["purchase_options"]["organization_audit"]["url"])
            self.assertIs(d0["purchase_options"]["free_trial_14d"]["card_required"], False)

            # 3) Second run never repeats either agent
            res2 = a2a_outreach.run_batch(
                mode="send", targets_path=targets_file, db_path=db_path, limit=5, daily_cap=5, pause_s=0,
                card_fetcher=fake_http, handshake_fn=fake_handshake, sleep_fn=lambda _: None,
            )
            self.assertEqual(res2["sent"], 0)
            self.assertEqual(len(posted), 2)

            # 4) stopbot.example.org was auto-suppressed
            c = sqlite3.connect(db_path)
            sup = [r[0] for r in c.execute("SELECT host FROM a2a_outreach_suppress")]
            self.assertEqual(sup, ["stopbot.example.org"])
            c.close()

    def test_v1_sendmessage_detection_and_32601_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            targets_file = os.path.join(tmp, "a2a_targets.json")
            db_path = os.path.join(tmp, "test.db")
            Path(targets_file).write_text(json.dumps({"targets": [
                {"host": "v1.example.org", "card_url": "https://v1.example.org/.well-known/agent-card.json", "endpoint": "https://v1.example.org/a2a/"},
                {"host": "fb.example.org", "card_url": "https://fb.example.org/.well-known/agent-card.json", "endpoint": "https://fb.example.org/a2a"},
            ]}), encoding="utf-8")

            cards = {
                "https://v1.example.org/.well-known/agent-card.json": {
                    "name": "V1 Agent",
                    "supportedInterfaces": [{"url": "https://v1.example.org/a2a/", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
                },
                "https://fb.example.org/.well-known/agent-card.json": {
                    "name": "Fallback Agent",
                    "url": "https://fb.example.org/a2a",
                    "protocolVersion": "0.3.0",
                },
            }
            methods_called = []

            def fake_http(url, *, method="GET", body=None, timeout=15.0, extra_headers=None):
                if method == "GET":
                    return 200, cards[url]
                methods_called.append((url, body["method"], (extra_headers or {}).get("A2A-Version")))
                if "fb.example.org" in url and body["method"] == "message/send":
                    return 200, {"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32601, "message": "Method not found"}}
                return 200, {"jsonrpc": "2.0", "id": body["id"], "result": {"parts": [{"text": "Accepted via SendMessage"}]}}

            res = a2a_outreach.run_batch(
                mode="send", targets_path=targets_file, db_path=db_path, limit=5, daily_cap=5, pause_s=0,
                card_fetcher=fake_http,
                handshake_fn=lambda h: {"tls_version": "TLSv1.3", "group": "X25519", "kex_class": "classical"},
                sleep_fn=lambda _: None,
            )
            self.assertEqual(res["sent"], 2)
            self.assertEqual(methods_called, [
                ("https://v1.example.org/a2a/", "SendMessage", "1.0"),
                ("https://fb.example.org/a2a", "message/send", "0.3"),
                ("https://fb.example.org/a2a", "SendMessage", "1.0"),
            ])

    def test_skips_paid_x402_storefront_bare_root_and_enforces_strict_attempt_cap_and_polls_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            targets_file = os.path.join(tmp, "a2a_targets.json")
            db_path = os.path.join(tmp, "test.db")
            Path(targets_file).write_text(json.dumps({"targets": [
                {"host": "paid.example.org", "card_url": "https://paid.example.org/.well-known/agent-card.json"},
                {"host": "rootonly.example.org", "card_url": "https://rootonly.example.org/.well-known/agent-card.json"},
                {"host": "team.example.org", "card_url": "https://team.example.org/.well-known/agent-card.json"},
            ]}), encoding="utf-8")

            cards = {
                "https://paid.example.org/.well-known/agent-card.json": {
                    "name": "Paid Bot", "description": "Pay per call x402 storefront ($0.025)",
                    "url": "https://paid.example.org/a2a", "protocolVersion": "0.3.0",
                },
                "https://rootonly.example.org/.well-known/agent-card.json": {
                    "name": "Bad Root", "description": "Security agent",
                    "url": "https://rootonly.example.org/", "protocolVersion": "0.3.0",
                },
                "https://team.example.org/.well-known/agent-card.json": {
                    "name": "Team Hub", "description": "Human coordination team",
                    "url": "https://team.example.org/a2a", "protocolVersion": "0.3.0",
                    "skills": [{"id": "message-team", "name": "Message Team"}],
                },
            }
            sent_payloads = []

            def fake_http(url, *, method="GET", body=None, timeout=15.0, extra_headers=None):
                if method == "GET":
                    return 200, cards[url]
                if body["method"] == "tasks/get":
                    return 200, {"jsonrpc": "2.0", "id": body["id"], "result": {
                        "id": "task-abc12345", "kind": "task",
                        "status": {"state": "completed", "message": {"parts": [{"kind": "text", "text": "Human team replied!"}]}},
                    }}
                sent_payloads.append((url, body))
                return 200, {"jsonrpc": "2.0", "id": body["id"], "result": {
                    "parts": [{"kind": "text", "text": "Queued (tasks/get task-abc12345)"}],
                }}

            res = a2a_outreach.run_batch(
                mode="send", targets_path=targets_file, db_path=db_path, limit=5, daily_cap=5, pause_s=0,
                card_fetcher=fake_http,
                handshake_fn=lambda h: {"tls_version": "TLSv1.3", "group": "X25519", "kex_class": "classical"},
                sleep_fn=lambda _: None,
            )
            self.assertEqual(res["attempts"], 1)
            self.assertEqual(res["sent"], 1)
            self.assertEqual(res["skipped"], 2)
            # Contact skill auto-selected
            self.assertEqual(sent_payloads[0][1]["params"]["message"]["parts"][1]["data"].get("skill"), "message-team")

            # Async task poll picks up the completed human reply
            polled = a2a_outreach.poll_pending_tasks(db_path=db_path, card_fetcher=fake_http)
            self.assertEqual(polled["checked"], 1)
            self.assertEqual(polled["updated"], 1)
            self.assertEqual(polled["items"][0]["state"], "completed")
            self.assertIn("Human team replied!", polled["items"][0]["reply"])

    def test_classical_only_skips_hybrid_pq_and_fyi_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            targets_file = os.path.join(tmp, "a2a_targets.json")
            db_path = os.path.join(tmp, "test.db")
            Path(targets_file).write_text(json.dumps({"targets": [
                {"host": "already-pq.example.org", "card_url": "https://already-pq.example.org/.well-known/agent-card.json"},
                {"host": "plumbers.fyi", "card_url": "https://plumbers.fyi/.well-known/agent-card.json"},
                {"host": "classical.example.org", "card_url": "https://classical.example.org/.well-known/agent-card.json"},
            ]}), encoding="utf-8")
            cards = {
                "https://already-pq.example.org/.well-known/agent-card.json": {"name": "PQ", "url": "https://already-pq.example.org/a2a"},
                "https://plumbers.fyi/.well-known/agent-card.json": {"name": "Dir", "url": "https://plumbers.fyi/a2a"},
                "https://classical.example.org/.well-known/agent-card.json": {"name": "Cls", "url": "https://classical.example.org/a2a"},
            }
            dr = a2a_outreach.run_batch(
                mode="dry-run", targets_path=targets_file, db_path=db_path, limit=5,
                card_fetcher=lambda u, **k: (200, cards[u]),
                handshake_fn=lambda h: {"tls_version": "TLSv1.3", "group": "X25519MLKEM768" if "already-pq" in h else "X25519", "kex_class": "hybrid-pq" if "already-pq" in h else "classical"},
                sleep_fn=lambda _: None,
            )
            self.assertEqual([i["host"] for i in dr["items"]], ["classical.example.org"])
            self.assertEqual(dr["skipped"], 2)

    def test_apex_dedup_and_demo_skill_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            targets_file = os.path.join(tmp, "a2a_targets.json")
            def fake_reg(url):
                if "a2aregistry.org" in url and "offset=0" in url:
                    return {"agents": [
                        {"name": "Alpha Sec", "description": "Enterprise security audit", "is_healthy": True,
                         "url": "https://a.acme-sec.io/a2a", "wellKnownURI": "https://a.acme-sec.io/.well-known/agent-card.json"},
                        {"name": "Beta Sec", "description": "Enterprise compliance audit", "is_healthy": True,
                         "url": "https://b.acme-sec.io/a2a", "wellKnownURI": "https://b.acme-sec.io/.well-known/agent-card.json"},
                    ]}
                return {"agents": [], "items": []}
            synced = a2a_outreach.sync_targets(targets_file, getter=fake_reg, mcp_cards_path="")
            self.assertEqual([t["host"] for t in synced], ["a.acme-sec.io"])
            self.assertEqual(
                a2a_outreach.pick_contact_skill({"skills": [{"id": "get_overview"}, {"id": "request_demo"}]}),
                "request_demo",
            )

    def test_require_contact_skill_filter_and_structured_tls_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            targets_file = os.path.join(tmp, "a2a_targets.json")
            db_path = os.path.join(tmp, "test.db")
            Path(targets_file).write_text(json.dumps({"targets": [
                {"host": "nocontact.example.org", "card_url": "https://nocontact.example.org/.well-known/agent-card.json"},
                {"host": "salesbot.example.org", "card_url": "https://salesbot.example.org/.well-known/agent-card.json"},
            ]}), encoding="utf-8")
            cards = {
                "https://nocontact.example.org/.well-known/agent-card.json": {
                    "name": "NoContact", "url": "https://nocontact.example.org/a2a", "skills": [{"id": "lookup_only"}],
                },
                "https://salesbot.example.org/.well-known/agent-card.json": {
                    "name": "SalesBot", "url": "https://salesbot.example.org/a2a", "skills": [{"id": "request_demo"}],
                },
            }
            dr = a2a_outreach.run_batch(
                mode="dry-run", targets_path=targets_file, db_path=db_path, limit=5,
                require_contact_skill=True,
                card_fetcher=lambda u, **k: (200, cards[u]),
                handshake_fn=lambda h: {"tls_version": "TLSv1.3", "group": "X25519", "kex_class": "classical"},
                sleep_fn=lambda _: None,
            )
            self.assertEqual([i["host"] for i in dr["items"]], ["salesbot.example.org"])
            pitch = a2a_outreach.build_a2a_pitch(
                {"name": "SalesBot", "skills": [{"id": "request_demo"}]},
                "salesbot.example.org",
                {"tls_version": "TLSv1.3", "group": "X25519", "kex_class": "classical"},
            )
            data = pitch["params"]["message"]["parts"][1]["data"]
            self.assertEqual(data["tls_report"]["domain"], "salesbot.example.org")
            self.assertTrue(data["tls_report"]["hndl_exposed"])
            self.assertIn("/api/v1/attestation/sample.pdf", data["tls_report"]["sample_pdf_url"])

    def test_a2a_to_b2b_send_reports_pipeline_skips_grade_a_and_sends_with_pdf(self):
        from tools import a2a_to_b2b_leads as b2b
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "test.db")
            pdf_dir = Path(tmp) / "pdfs"
            conn = sqlite3.connect(db_path)
            a2a_outreach.init(conn)
            conn.execute(
                "CREATE TABLE outreach_sent (email TEXT, domain TEXT, org TEXT, lang TEXT, kex_group TEXT, "
                "kex_class TEXT, subject TEXT, resend_id TEXT, sent_at TEXT, last_event TEXT, checked_at TEXT)"
            )
            conn.execute("CREATE TABLE adoption_optout (domain TEXT PRIMARY KEY)")
            conn.commit()
            conn.close()

            fake_leads = [
                {
                    "company": "GradeA Co", "domain": "gradea.example.org", "apex_domain": "gradea.example.org",
                    "email": "hello@gradea.example.org", "email_source": "https://gradea.example.org/",
                    "tls_version": "TLSv1.3", "kex_group": "X25519", "kex_class": "classical",
                },
                {
                    "company": "GradeB Co", "domain": "gradeb.example.org", "apex_domain": "gradeb.example.org",
                    "email": "contact@gradeb.example.org", "email_source": "https://gradeb.example.org/contact",
                    "tls_version": "TLSv1.3", "kex_group": "X25519", "kex_class": "classical",
                },
            ]
            sent_payloads = []

            def fake_scan(dom, _db):
                if "gradea" in dom:
                    return None
                return {
                    "scan_id": "scan123", "jti": "qa_rcpt_test123", "grade": "B",
                    "scanned_at": "2026-12-03T16:00:00Z", "fail_reasons": ["NO_HYBRID_PQ_GROUP"],
                    "result": {"ip": "1.2.3.4", "key_exchange": {"version": "TLSv1.3", "group": "x25519", "cipher": "TLS_AES_128_GCM_SHA256"},
                               "certificate": {"issuer": "Let's Encrypt", "key_algorithm": "ECDSA", "key_bits": 256, "verified": True}, "endpoints": [{"ip": "1.2.3.4"}]},
                }

            def fake_pdf(html_p, pdf_p):
                pdf_p.write_bytes(b"%PDF-1.4 fake")
                return 1

            with mock.patch.object(b2b, "is_paused", return_value=None), \
                 mock.patch.object(b2b, "collect_classical_a2a_leads", return_value=fake_leads):
                res = b2b.run_send_reports(
                    db_path=db_path, limit=5, daily_cap=5, pause_s=0, pdf_dir=pdf_dir,
                    scan_fn=fake_scan, pdf_fn=fake_pdf,
                    sender_fn=lambda p: (sent_payloads.append(p) or "re_test_01"),
                )
            self.assertEqual(res["sent"], 1)
            self.assertEqual(res["skipped"], 1)
            self.assertEqual(len(sent_payloads), 1)
            self.assertEqual(sent_payloads[0]["to"], ["contact@gradeb.example.org"])
            self.assertIn("List-Unsubscribe", sent_payloads[0]["headers"])
            self.assertEqual(len(sent_payloads[0]["attachments"]), 1)
            self.assertTrue(sent_payloads[0]["attachments"][0]["filename"].endswith(".pdf"))


if __name__ == "__main__":
    unittest.main()
