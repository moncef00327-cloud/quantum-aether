"""Tests for the German MSP Pilot report builder (Ampel + signed receipts + partner logo)."""
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import quantum_vuln_scanner as qs
import receipts
from tools import build_pilot_report as bpr


def _make_key(path: Path):
    priv = Ed25519PrivateKey.generate()
    path.write_bytes(priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    os.chmod(path, 0o600)


def _fake_scan(host: str, port: int):
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    if host.startswith("broken."):
        raise qs.ScanError("tls_failure", "handshake failed")
    is_pq = host.startswith("pq.")
    return {
        "domain": host,
        "ip": "203.0.113.20",
        "port": port,
        "scanned_at": now.isoformat(),
        "scanner_version": "2.0",
        "legacy_tls_enabled": False,
        "client_offered_groups": ["X25519MLKEM768", "x25519", "secp256r1"],
        "key_exchange": {
            "version": "TLSv1.3",
            "group": "X25519MLKEM768" if is_pq else "x25519",
            "cipher": "TLS_AES_256_GCM_SHA384",
            "pq": is_pq,
            "hrr": False,
            "kx": "TLS1.3",
        },
        "certificate": {
            "verified": True,
            "chain_valid": True,
            "hostname_match": True,
            "key_algorithm": "ECDSA",
            "key_bits": 256,
            "curve": "secp256r1",
            "signature_algorithm": "ecdsa-with-SHA256",
            "not_after": (now + dt.timedelta(days=90)).isoformat(),
            "days_left": 90,
            "leaf_sha256": "1" * 64,
            "spki_sha256": "2" * 64,
            "negotiated_version": "TLSv1.3",
            "negotiated_cipher": "TLS_AES_256_GCM_SHA384",
        },
        "grade": "A" if is_pq else "B",
        "findings": [],
    }


class PilotReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key_path = Path(self.tmp.name) / "qa-ed25519-2026-11.pem"
        _make_key(self.key_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_hosts_list_dedups_and_caps_at_50(self):
        lines = [f"host{i}.example.at" for i in range(60)] + ["HOST0.example.at.", "# comment", ""]
        targets = bpr.parse_hosts_list(lines, max_hosts=50)
        self.assertEqual(len(targets), 50)
        self.assertEqual(targets[0], ("host0.example.at", 443))

    def test_scan_sign_and_render_german_ampel_with_logo(self):
        svg_path = Path(self.tmp.name) / "logo.svg"
        svg_path.write_text("<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'></svg>", encoding="utf-8")
        logo_uri = bpr.encode_logo_data_uri(str(svg_path))
        self.assertTrue(logo_uri.startswith("data:image/svg+xml;base64,"))

        targets = [("pq.kunde.at", 443), ("login.kunde.at", 443), ("broken.kunde.at", 443)]
        entries = bpr.scan_and_sign_targets(
            targets,
            scanner=_fake_scan,
            key_path=self.key_path,
            kid="qa-ed25519-2026-11",
            base_domain="kunde.at",
            workers=1,
        )
        self.assertEqual(len(entries), 3)
        jwks = receipts.jwks_document(key_path=self.key_path, kid="qa-ed25519-2026-11")
        # Verify green receipt passes strict verify_receipt; red/yellow signatures verify with require_pass=False
        # grade is NOT in the signed verdict; it is a display label recomputed from the facts.
        green = receipts.verify_receipt(entries[0]["signed_receipt_jws"], "pq.kunde.at:443", jwks_doc=jwks)
        self.assertNotIn("grade", green["policy_verdict"])
        # The pilot renders under qa-grade-2: A is the ceiling for hybrid KX + valid classical cert.
        self.assertEqual(receipts.display_grade(green, grade_version=receipts.GRADE_RULE_VERSION), "A")
        # Without a version it keeps the legacy letter — old evidence is never silently re-graded.
        self.assertEqual(receipts.display_grade(green), "A+")
        yellow = receipts.verify_receipt(entries[1]["signed_receipt_jws"], "login.kunde.at:443", jwks_doc=jwks, require_pass=False)
        self.assertEqual(receipts.display_grade(yellow), "B")
        self.assertEqual(
            receipts.verify_receipt(entries[2]["signed_receipt_jws"], "broken.kunde.at:443", jwks_doc=jwks, require_pass=False)["policy_verdict"]["fail_reasons"],
            ["HANDSHAKE_FAILED"],
        )

        html_out = bpr.render_pilot_html(
            org="Musterkunde GmbH",
            entries=entries,
            measured_utc="2026-11-24 03:00 UTC",
            partner_name="Alpen IT GmbH",
            logo_data_uri=logo_uri,
        )
        self.assertIn("Post-Quanten-TLS-Prüfbericht", html_out)
        self.assertIn("Alpen IT GmbH", html_out)
        self.assertIn("KX: Grün (A)", html_out)
        self.assertIn("Auth: Klassisch (EC-P256)", html_out)
        self.assertIn("KX: Gelb (B)", html_out)
        self.assertIn("KX: Rot (F)", html_out)
        self.assertIn("keine vollständige", html_out)
        self.assertIn("jwks.json", html_out)
        self.assertIn("CycloneDX 1.6 CBOM", html_out)
        self.assertIn("--mode audit", html_out)
        self.assertIn("Quantum Aether — ather-quantum.com", html_out)
        self.assertNotIn("Omer Alsaloum", html_out)
        self.assertNotIn("Sparkaßen", html_out)
        self.assertNotIn("Braunau", html_out)
        self.assertIn("beleg-jti", html_out)
        self.assertIn(logo_uri, html_out)

        import hashlib
        import qrisk
        cbom_doc = qrisk.pilot_cbom("Musterkunde GmbH", entries, partner_name="Alpen IT GmbH")
        self.assertEqual((cbom_doc["bomFormat"], cbom_doc["specVersion"]), ("CycloneDX", "1.6"))
        refs = {c["bom-ref"] for c in cbom_doc["components"]}
        self.assertTrue({"endpoint-1", "endpoint-2", "endpoint-3", "alg-mlkem768", "alg-x25519"} <= refs)
        ep1 = next(c for c in cbom_doc["components"] if c["bom-ref"] == "endpoint-1")
        ep1_props = {p["name"]: p["value"] for p in ep1["properties"]}
        self.assertNotIn("qa:receipt-jws", ep1_props)
        self.assertEqual(
            ep1_props["qa:receipt-jws-sha256"],
            hashlib.sha256(entries[0]["signed_receipt_jws"].encode("utf-8")).hexdigest(),
        )
        self.assertNotIn("qa:receipt-sha256", ep1_props)
        self.assertNotIn("qa:grade", ep1_props)
        self.assertEqual(ep1_props["qa:grade-key-exchange"], "PQ-Hybrid")
        self.assertEqual(ep1_props["qa:grade-authentication"], "Classical (EC-P256)")
        dep_map = {d["ref"]: d["dependsOn"] for d in cbom_doc["dependencies"]}
        self.assertIn("certificate-1", dep_map)
        self.assertTrue(any(r.startswith("sig-") for r in dep_map["certificate-1"]))
        ep3 = next(c for c in cbom_doc["components"] if c["bom-ref"] == "endpoint-3")
        ep3_props = {p["name"]: p["value"] for p in ep3["properties"]}
        self.assertIn("handshake failed", ep3_props["qa:scan-error"])

        # Verify durable audit mode succeeds 180 days after 24h freshness expiry
        future_ts = int(entries[0]["receipt"]["fresh_until"]) + 180 * 86400
        with self.assertRaises(ValueError):
            receipts.verify_receipt(entries[0]["signed_receipt_jws"], "pq.kunde.at:443", jwks_doc=jwks, now=future_ts)
        audited = receipts.verify_receipt(
            entries[0]["signed_receipt_jws"], "pq.kunde.at:443", jwks_doc=jwks, now=future_ts, mode="audit"
        )
        self.assertTrue(audited["evidence_durable"])
        self.assertEqual(audited["policy_verdict"]["grade_breakdown"]["key_exchange"], "PQ-Hybrid")
        self.assertNotIn("grade", audited["policy_verdict"])


    def test_anchor_bundle_records_every_granted_tsa_and_survives_failures(self):
        receipts_path = Path(self.tmp.name) / "demo-receipts.json"
        receipts_path.write_text('{"ok": true}', encoding="utf-8")

        granted = object()

        class _Resp:
            def __init__(self, body: bytes):
                self._body = body
            def read(self):
                return self._body
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        def fake_urlopen(req, timeout=0):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "freetsa" in url:
                return _Resp(b"FREE-TSR")
            if "sectigo" in url:
                return _Resp(b"SECTIGO-TSR")
            raise RuntimeError(f"unexpected TSA {url}")

        def fake_run(cmd, **kw):
            class P:
                returncode = 0
                stdout = ""
                stderr = ""
            if len(cmd) >= 3 and cmd[1] == "ts" and cmd[2] == "-query":
                Path(cmd[cmd.index("-out") + 1]).write_bytes(b"TSQ")
            return P()

        def fake_check_output(cmd, **kw):
            src = Path(cmd[cmd.index("-in") + 1])
            body = src.read_bytes()
            if body == b"FREE-TSR":
                return "Status: Granted.\nTime stamp: Nov 29 06:00:00 2026 GMT\nTSA: Free TSA\n"
            if body == b"SECTIGO-TSR":
                return "Status: Granted.\nTime stamp: Nov 29 06:00:01 2026 GMT\nTSA: Sectigo\n"
            raise RuntimeError("unknown tsr")

        from unittest import mock
        with mock.patch("tools.build_pilot_report.shutil.which", return_value="openssl"), \
             mock.patch("tools.build_pilot_report.subprocess.run", side_effect=fake_run), \
             mock.patch("tools.build_pilot_report.subprocess.check_output", side_effect=fake_check_output), \
             mock.patch("tools.build_pilot_report.urllib.request.urlopen", side_effect=fake_urlopen), \
             mock.patch("tools.build_pilot_report._extract_tsr_chain", return_value=None), \
             mock.patch("tools.build_pilot_report.os.path.exists", return_value=False):
            info = bpr.anchor_receipts_bundle(receipts_path, enable_ots=False, timeout=2)

        self.assertEqual(info["rfc3161"]["status"], "granted")
        self.assertIn("freetsa.org", info["rfc3161"]["tsa_url"])
        self.assertEqual(info["rfc3161"]["tsr_file"], "demo-receipts.json.tsr")
        self.assertEqual(len(info["rfc3161_additional"]), 1)
        self.assertEqual(info["rfc3161_additional"][0]["status"], "granted")
        self.assertIn("sectigo", info["rfc3161_additional"][0]["tsa_url"])
        self.assertEqual(info["rfc3161_additional"][0]["tsr_file"], "demo-receipts.json.sectigo.tsr")
        self.assertTrue((Path(self.tmp.name) / "demo-receipts.json.tsr").exists())
        self.assertTrue((Path(self.tmp.name) / "demo-receipts.json.sectigo.tsr").exists())

        html_out = bpr.render_pilot_html(
            org="Musterkunde GmbH",
            entries=[],
            measured_utc="2026-11-29 06:00 UTC",
            anchors=info,
        )
        self.assertIn("demo-receipts.json.tsr", html_out)
        self.assertIn("demo-receipts.json.sectigo.tsr", html_out)
        self.assertIn("timestamp.sectigo.com", html_out)

    def test_anchor_bundle_failure_is_recorded_and_does_not_raise(self):
        receipts_path = Path(self.tmp.name) / "demo-receipts.json"
        receipts_path.write_text('{"ok": true}', encoding="utf-8")

        def boom(*a, **k):
            raise RuntimeError("TSA down")

        from unittest import mock
        with mock.patch("tools.build_pilot_report.shutil.which", return_value="openssl"), \
             mock.patch("tools.build_pilot_report.subprocess.run", side_effect=boom), \
             mock.patch("tools.build_pilot_report.os.path.exists", return_value=False):
            info = bpr.anchor_receipts_bundle(receipts_path, enable_ots=False, timeout=2)
        self.assertEqual(info["rfc3161"]["status"], "failed")
        self.assertIn("TSA down", info["rfc3161"].get("error") or "")
        self.assertEqual(info["opentimestamps"]["status"], "skipped")


class PublishedSampleGuardTests(unittest.TestCase):
    """CI guard: the published bmf.gv.at sample must be a REFERENCE report built by the CURRENT
    template under the current grade rule, while the previous qa-grade-1 issuance stays intact
    in the archive (a grade-rule change issues a new receipt+TSA+anchors, never mutating a signed one)."""

    SAMPLE = Path(__file__).resolve().parent.parent / "static/samples/reference-bmf-gv-at-2026-12-02-qa-grade-2/reference-bmf-gv-at-2026-12-02-qa-grade-2-receipts.json"
    ARCHIVED_V1 = Path(__file__).resolve().parent.parent / "static/samples/reference-bmf-gv-at-2026-12-02/reference-bmf-gv-at-2026-12-02-receipts.json"

    def test_published_bmf_sample_is_reference_and_current(self):
        self.assertTrue(self.SAMPLE.exists(), "published bmf.gv.at sample bundle is missing")
        import json
        bundle = json.loads(self.SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(
            bundle.get("report_kind"), "reference",
            "published bmf.gv.at sample must be a reference report (no customer relationship)",
        )
        self.assertFalse(bundle.get("customer_relationship", True),
                         "a public reference sample must not claim a customer relationship")
        self.assertEqual(
            bundle.get("grade_version"), receipts.GRADE_RULE_VERSION,
            "published bmf.gv.at sample must carry the current grade_version",
        )
        self.assertEqual(
            bundle.get("template_version"), bpr.template_version(),
            "published bmf.gv.at sample is stale — rebuild it with the current template:\n"
            "  python3 tools/build_pilot_report.py --kind reference --org bmf.gv.at "
            "--hosts-file <(echo bmf.gv.at) --out static/samples/reference-bmf-gv-at-2026-12-02-qa-grade-2 "
            "--stem reference-bmf-gv-at-2026-12-02-qa-grade-2",
        )
        # Verify archived qa-grade-1 issuance remains intact with a distinct jti.
        self.assertTrue(self.ARCHIVED_V1.exists(), "archived qa-grade-1 bmf.gv.at sample must remain intact")
        v1 = json.loads(self.ARCHIVED_V1.read_text(encoding="utf-8"))
        v1_jti = v1["endpoints"][0]["receipt"]["jti"]
        v2_jti = bundle["endpoints"][0]["receipt"]["jti"]
        self.assertEqual(v1_jti, "qa_rcpt_f6fce51580bdabc41107f52bfda36fb4")
        self.assertNotEqual(v2_jti, v1_jti, "new qa-grade-2 issuance must have a fresh jti")


if __name__ == "__main__":
    unittest.main()
