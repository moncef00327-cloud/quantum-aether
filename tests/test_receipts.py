"""Comprehensive tests for Quantum Aether v1 Signed TLS Receipts (Section 11 checklist)."""
import base64
import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import adoption
import quantum_saas_app
import quantum_vuln_scanner
import receipts
from tools import qa_verify


def _make_pem_key(path: Path) -> Ed25519PrivateKey:
    priv = Ed25519PrivateKey.generate()
    pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    path.write_bytes(pem)
    os.chmod(path, 0o600)
    return priv


def _pq_scan_result(host="mcp.example.com", port=443, *, legacy_tls=False, days_left=90,
                    group="X25519MLKEM768", tls_version="TLSv1.3", pq=True,
                    chain_valid=True, hostname_match=True):
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    not_after = now + dt.timedelta(days=days_left)
    return {
        "domain": host,
        "ip": "203.0.113.10",
        "port": port,
        "scanned_at": now.isoformat(),
        "scanner_version": "2.0",
        "legacy_tls_enabled": legacy_tls,
        "client_offered_groups": ["X25519MLKEM768", "x25519", "secp256r1"],
        "key_exchange": {
            "version": tls_version,
            "group": group,
            "cipher": "TLS_AES_256_GCM_SHA384",
            "pq": pq,
            "pq_hello_ok": True,
            "hrr": False,
            "kx": "TLS1.3" if tls_version == "TLSv1.3" else "ECDHE",
        },
        "certificate": {
            "verified": chain_valid and hostname_match and days_left > 0,
            "chain_valid": chain_valid,
            "hostname_match": hostname_match,
            "verify_error": None,
            "key_algorithm": "ECDSA",
            "key_bits": 256,
            "curve": "secp256r1",
            "signature_algorithm": "ecdsa-with-SHA256",
            "subject": host,
            "issuer": "Test CA",
            "not_after": not_after.isoformat(),
            "days_left": days_left,
            "san_count": 1,
            "sans": [host],
            "leaf_sha256": "a" * 64,
            "spki_sha256": "b" * 64,
            "negotiated_version": tls_version,
            "negotiated_cipher": "TLS_AES_256_GCM_SHA384",
        },
        "grade": "A" if pq else "B",
        "findings": [],
    }


def _reencode_custom_jws(priv: Ed25519PrivateKey, header: dict, payload: dict) -> str:
    h_b64 = receipts._b64u_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = receipts._b64u_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = priv.sign(f"{h_b64}.{p_b64}".encode("ascii"))
    return f"{h_b64}.{p_b64}.{receipts._b64u_encode(sig)}"


class ReceiptCoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key_path = Path(self.tmp.name) / "qa-ed25519-2026-11.pem"
        self.priv = _make_pem_key(self.key_path)
        self.kid = "qa-ed25519-2026-11"
        self.jwks = receipts.jwks_document(key_path=self.key_path, kid=self.kid)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sign_and_verify_payload_exact_match(self):
        claims = receipts.build_receipt_claims(
            _pq_scan_result(),
            scan_id="scn_7d4e8a903f9c2e7a",
            endpoint_type="mcp_remote",
            discovered_manifest="/.well-known/agent-card.json",
            vantage="eu-central",
        )
        signed_claims, token = receipts.sign_receipt(claims, key_path=self.key_path, kid=self.kid)
        # Signature must be 64 bytes -> 86 base64url chars
        self.assertEqual(len(token.split(".")[2]), 86)
        verified = receipts.verify_receipt(token, "mcp.example.com:443", jwks_doc=self.jwks)
        self.assertEqual(verified, signed_claims)
        self.assertEqual(verified["rcpt_ver"], "1.0")
        self.assertNotIn("grade", verified["policy_verdict"])
        self.assertEqual(receipts.display_grade(verified), "A+")
        self.assertEqual(verified["policy_verdict"]["result"], "pass")
        self.assertEqual(verified["policy_verdict"]["fail_reasons"], [])
        self.assertIn("CLASSICAL_CERT_SIGNATURE", verified["policy_verdict"]["warnings"])
        self.assertFalse(verified["tls_audit"]["pq_authentication"])
        self.assertTrue(verified["tls_audit"]["hybrid_pq_key_exchange"])
        self.assertEqual(verified["tls_audit"]["cert"]["leaf_sha256"], "a" * 64)
        self.assertEqual(verified["tls_audit"]["cert"]["spki_sha256"], "b" * 64)
        self.assertNotIn("exp", verified)
        self.assertEqual(verified["fresh_until"] - verified["iat"], 86400)
        self.assertTrue(verified["evidence_durable"])
        self.assertEqual(verified["nbf"], verified["iat"])
        self.assertTrue(verified["jti"].startswith("qa_rcpt_"))
        self.assertEqual(len(verified["jti"]), len("qa_rcpt_") + 32)

    def test_tampering_any_payload_field_fails_verification(self):
        claims = receipts.build_receipt_claims(_pq_scan_result())
        signed, token = receipts.sign_receipt(claims, key_path=self.key_path, kid=self.kid)
        h_b64, _, s_b64 = token.split(".")
        tampered_claims = copy.deepcopy(signed)
        tampered_claims["policy_verdict"]["result"] = "fail"
        bad_p = receipts._b64u_encode(json.dumps(tampered_claims, separators=(",", ":")).encode("utf-8"))
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            receipts.verify_receipt(f"{h_b64}.{bad_p}.{s_b64}", "mcp.example.com:443", jwks_doc=self.jwks)

    def test_wrong_typ_forbidden_headers_and_alg_rejected(self):
        claims = receipts.build_receipt_claims(_pq_scan_result())
        signed, _ = receipts.sign_receipt(claims, key_path=self.key_path, kid=self.kid)

        # Wrong typ
        tok = _reencode_custom_jws(self.priv, {"alg": "EdDSA", "kid": self.kid, "typ": "JWT"}, signed)
        with self.assertRaisesRegex(ValueError, "wrong typ"):
            receipts.verify_receipt(tok, "mcp.example.com:443", jwks_doc=self.jwks)

        # Forbidden jku / x5u / jwk
        for bad_hdr in ("jku", "x5u", "jwk"):
            hdr = {"alg": "EdDSA", "kid": self.kid, "typ": receipts.RECEIPT_TYP, bad_hdr: "https://evil.test/jwks.json"}
            tok = _reencode_custom_jws(self.priv, hdr, signed)
            with self.subTest(bad_hdr=bad_hdr), self.assertRaisesRegex(ValueError, "forbidden header"):
                receipts.verify_receipt(tok, "mcp.example.com:443", jwks_doc=self.jwks)

        # Unsupported alg
        tok = _reencode_custom_jws(self.priv, {"alg": "HS256", "kid": self.kid, "typ": receipts.RECEIPT_TYP}, signed)
        with self.assertRaisesRegex(ValueError, "unsupported alg"):
            receipts.verify_receipt(tok, "mcp.example.com:443", jwks_doc=self.jwks)

        # RFC 9864 explicit Ed25519 alg is accepted by verifier
        tok_ed = _reencode_custom_jws(self.priv, {"alg": "Ed25519", "kid": self.kid, "typ": receipts.RECEIPT_TYP}, signed)
        self.assertEqual(receipts.verify_receipt(tok_ed, "mcp.example.com:443", jwks_doc=self.jwks)["sub"], "mcp.example.com:443")

    def test_expired_and_future_nbf_rejected(self):
        now = 1800000000
        claims = receipts.build_receipt_claims(_pq_scan_result())
        _, token = receipts.sign_receipt(claims, key_path=self.key_path, kid=self.kid, now=now)

        # Past fresh_until beyond 60s leeway (live/CI gate)
        with self.assertRaisesRegex(ValueError, "not fresh"):
            receipts.verify_receipt(token, "mcp.example.com:443", jwks_doc=self.jwks, now=now + 86400 + 61)
        self.assertNotIn("exp", receipts.verify_receipt(token, "mcp.example.com:443", jwks_doc=self.jwks, now=now) )

        # Within leeway still accepted
        self.assertEqual(
            receipts.verify_receipt(token, "mcp.example.com:443", jwks_doc=self.jwks, now=now + 86400 + 30)["sub"],
            "mcp.example.com:443",
        )

        # nbf in future beyond 60s leeway
        with self.assertRaisesRegex(ValueError, "not yet valid"):
            receipts.verify_receipt(token, "mcp.example.com:443", jwks_doc=self.jwks, now=now - 61)

    def test_wrong_sub_rejected(self):
        claims = receipts.build_receipt_claims(_pq_scan_result(host="mcp.example.com", port=443))
        _, token = receipts.sign_receipt(claims, key_path=self.key_path, kid=self.kid)
        with self.assertRaisesRegex(ValueError, "another host"):
            receipts.verify_receipt(token, "other.example.com:443", jwks_doc=self.jwks)
        with self.assertRaisesRegex(ValueError, "another host"):
            receipts.verify_receipt(token, "mcp.example.com:8443", jwks_doc=self.jwks)

    def test_unaccepted_policy_or_fail_result_rejected(self):
        # Policy fail (classical TLS 1.3 -> grade B, result=fail)
        claims_b = receipts.build_receipt_claims(_pq_scan_result(group="x25519", pq=False))
        self.assertEqual(receipts.display_grade(claims_b), "B")
        self.assertEqual(claims_b["policy_verdict"]["result"], "fail")
        self.assertIn("NO_HYBRID_PQ_GROUP", claims_b["policy_verdict"]["fail_reasons"])
        _, tok_b = receipts.sign_receipt(claims_b, key_path=self.key_path, kid=self.kid)
        with self.assertRaisesRegex(ValueError, "policy failed"):
            receipts.verify_receipt(tok_b, "mcp.example.com:443", jwks_doc=self.jwks)

        # Unaccepted policy version
        claims_pass = receipts.build_receipt_claims(_pq_scan_result())
        _, tok_pass = receipts.sign_receipt(claims_pass, key_path=self.key_path, kid=self.kid)
        with self.assertRaisesRegex(ValueError, "policy not accepted"):
            receipts.verify_receipt(
                tok_pass, "mcp.example.com:443", jwks_doc=self.jwks,
                accepted_policies={("qa-pqc-transport", "2.0")},
            )

    def test_policy_grading_matrix(self):
        # grade is a display label (display_grade), NOT a signed field in policy_verdict.
        # A+ : all 5 + no legacy TLS + >= 30 days
        c_aplus = receipts.build_receipt_claims(_pq_scan_result(legacy_tls=False, days_left=45))
        self.assertNotIn("grade", c_aplus["policy_verdict"])
        self.assertEqual((receipts.display_grade(c_aplus), c_aplus["policy_verdict"]["result"]), ("A+", "pass"))

        # A : legacy TLS enabled
        c_a_leg = receipts.build_receipt_claims(_pq_scan_result(legacy_tls=True, days_left=45))
        self.assertEqual((receipts.display_grade(c_a_leg), c_a_leg["policy_verdict"]["result"]), ("A", "pass"))
        self.assertIn("LEGACY_TLS_ENABLED", c_a_leg["policy_verdict"]["warnings"])

        # A : cert expires < 30 days
        c_a_soon = receipts.build_receipt_claims(_pq_scan_result(legacy_tls=False, days_left=15))
        self.assertEqual((receipts.display_grade(c_a_soon), c_a_soon["policy_verdict"]["result"]), ("A", "pass"))
        self.assertIn("CERT_EXPIRES_SOON", c_a_soon["policy_verdict"]["warnings"])

        # C : TLS 1.2 + valid cert
        c_c = receipts.build_receipt_claims(_pq_scan_result(tls_version="TLSv1.2", group="x25519", pq=False))
        self.assertEqual((receipts.display_grade(c_c), c_c["policy_verdict"]["result"]), ("C", "fail"))
        self.assertIn("TLS_VERSION_BELOW_1_3", c_c["policy_verdict"]["fail_reasons"])

        # F : expired / mismatch / invalid chain / handshake failed
        c_exp = receipts.build_receipt_claims(_pq_scan_result(days_left=-2))
        self.assertEqual(receipts.display_grade(c_exp), "F")
        self.assertIn("CERT_EXPIRED", c_exp["policy_verdict"]["fail_reasons"])

        c_mis = receipts.build_receipt_claims(_pq_scan_result(hostname_match=False))
        self.assertEqual(receipts.display_grade(c_mis), "F")
        self.assertIn("CERT_HOSTNAME_MISMATCH", c_mis["policy_verdict"]["fail_reasons"])

        c_chain = receipts.build_receipt_claims(_pq_scan_result(chain_valid=False))
        self.assertEqual(receipts.display_grade(c_chain), "F")
        self.assertIn("CERT_CHAIN_INVALID", c_chain["policy_verdict"]["fail_reasons"])

        c_fail = receipts.build_failed_receipt_claims("mcp.example.com", 443)
        self.assertEqual(receipts.display_grade(c_fail), "F")
        self.assertEqual(c_fail["policy_verdict"]["fail_reasons"], ["HANDSHAKE_FAILED"])
        self.assertIsNone(c_fail["tls_audit"]["tls_version"])
        self.assertIsNone(c_fail["tls_audit"]["cert"])

    def test_qa_grade_2_is_deterministic_function_of_kx_and_auth(self):
        # Under qa-grade-2 the letter is a pure function of key exchange and authentication only.
        v = receipts.GRADE_RULE_VERSION
        # A is the ceiling for a hybrid KX with a valid classical cert (was A+ under qa-grade-1).
        c_a = receipts.build_receipt_claims(_pq_scan_result(legacy_tls=False, days_left=45))
        self.assertEqual(receipts.display_grade(c_a, grade_version=v), "A")
        # Same KX + Auth, but legacy TLS on and cert expiring soon: the letter must NOT move.
        c_noise = receipts.build_receipt_claims(_pq_scan_result(legacy_tls=True, days_left=5))
        self.assertEqual(receipts.display_grade(c_noise, grade_version=v), "A")
        self.assertEqual(
            receipts.display_grade(c_a, grade_version=v),
            receipts.display_grade(c_noise, grade_version=v),
            "legacy TLS / cert expiry must not change the letter under qa-grade-2",
        )
        # Classical KX with valid cert -> B regardless of protocol version (TLS 1.3 vs TLS 1.2);
        # protocol version appears as a separate warning, never moving the letter.
        c_b = receipts.build_receipt_claims(_pq_scan_result(group="x25519", pq=False))
        self.assertEqual(receipts.display_grade(c_b, grade_version=v), "B")
        c_tls12 = receipts.build_receipt_claims(_pq_scan_result(tls_version="TLSv1.2", group="x25519", pq=False))
        self.assertEqual(receipts.display_grade(c_tls12, grade_version=v), "B")
        # Invalid / expired / mismatched / failed cert -> F regardless of KX.
        for bad in (dict(days_left=-2), dict(hostname_match=False), dict(chain_valid=False)):
            self.assertEqual(
                receipts.display_grade(receipts.build_receipt_claims(_pq_scan_result(**bad)), grade_version=v), "F")
        self.assertEqual(
            receipts.display_grade(receipts.build_failed_receipt_claims("mcp.example.com", 443), grade_version=v), "F")

    def test_grade_rule_version_stamp_keeps_old_receipts_on_their_letter(self):
        v = receipts.GRADE_RULE_VERSION
        self.assertEqual(v, "qa-grade-2")
        c = receipts.build_receipt_claims(_pq_scan_result(legacy_tls=False, days_left=45))
        # No version resolved -> legacy letter preserved: an old receipt is never silently re-graded.
        self.assertEqual(receipts.display_grade(c), "A+")
        # A receipt carrying the new stamp is graded under it; an explicit argument wins too.
        self.assertEqual(receipts.display_grade(dict(c, grade_version=v)), "A")
        self.assertEqual(receipts.display_grade(c, grade_version=v), "A")

    def test_scanner_grade_rule_version_never_drifts_from_receipts(self):
        import quantum_vuln_scanner
        self.assertEqual(quantum_vuln_scanner.GRADE_RULE_VERSION, receipts.GRADE_RULE_VERSION)

    def test_pure_letter_helper_consults_only_kx_and_auth(self):
        f = receipts._display_letter
        self.assertEqual(f("qa-grade-2", "PQ-Hybrid", "PQ (ML-DSA-65)", "TLSv1.3"), "A+")
        self.assertEqual(f("qa-grade-2", "PQ-Hybrid", "Classical (RSA-2048)", "TLSv1.3"), "A")
        self.assertEqual(f("qa-grade-2", "Classical", "Classical (RSA-2048)", "TLSv1.3"), "B")
        self.assertEqual(f("qa-grade-2", "Classical", "Classical (RSA-2048)", "TLSv1.2"), "B")
        self.assertEqual(f("qa-grade-2", "PQ-Hybrid", "Invalid (RSA-2048)", "TLSv1.3"), "F")
        self.assertEqual(f("qa-grade-2", "Failed", "Classical (RSA-2048)", None), "F")

    def test_normalization_cases(self):
        self.assertEqual(receipts.normalize_target("MCP.Example.COM.", 443), "mcp.example.com:443")
        self.assertEqual(receipts.normalize_target("  Example.DE. ", 8443), "example.de:8443")
        self.assertEqual(receipts.normalize_target("bücher.de", 443), "xn--bcher-kva.de:443")
        self.assertEqual(receipts.normalize_target("2001:0db8::1", 443), "[2001:db8::1]:443")
        self.assertEqual(receipts.normalize_target("[2001:db8::1]", 8443), "[2001:db8::1]:8443")
        self.assertEqual(receipts.normalize_target("203.0.113.10", 443), "203.0.113.10:443")
        for bad_host, bad_port in [
            ("example.com:443", 443),
            ("example.com/path", 443),
            ("user@example.com", 443),
            ("example.com?x=1", 443),
            ("example.com#frag", 443),
            ("example.com", 0),
            ("example.com", 70000),
            ("", 443),
        ]:
            with self.subTest(bad_host=bad_host, bad_port=bad_port), self.assertRaises(ValueError):
                receipts.normalize_target(bad_host, bad_port)

    def test_jwks_has_current_kid_never_private_d_and_supports_rotation(self):
        self.assertEqual(len(self.jwks["keys"]), 1)
        jwk = self.jwks["keys"][0]
        self.assertEqual(jwk["kid"], self.kid)
        self.assertEqual(jwk["kty"], "OKP")
        self.assertEqual(jwk["crv"], "Ed25519")
        self.assertEqual(jwk["use"], "sig")
        self.assertEqual(jwk["alg"], "EdDSA")
        self.assertEqual(len(jwk["x"]), 43)
        self.assertNotIn("d", jwk)
        self.assertEqual(jwk["qa_status"], "active")
        expected_nb = dt.datetime.fromtimestamp(
            self.key_path.stat().st_mtime, tz=dt.timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertEqual(jwk["not_before"], expected_nb)
        self.assertNotIn("not_after", jwk)

        # Rotation: publish both new and old keys simultaneously
        new_key_path = Path(self.tmp.name) / "qa-ed25519-2027-02.pem"
        _make_pem_key(new_key_path)
        rotated_jwks = receipts.jwks_document(
            key_path=new_key_path,
            kid="qa-ed25519-2027-02",
            extra_keys=[(self.kid, self.key_path)],
        )
        self.assertEqual({k["kid"] for k in rotated_jwks["keys"]}, {"qa-ed25519-2027-02", self.kid})
        for k in rotated_jwks["keys"]:
            self.assertNotIn("d", k)
            self.assertIn("not_before", k)
            self.assertNotIn("not_after", k)
            if k["kid"] == "qa-ed25519-2027-02":
                self.assertEqual(k["qa_status"], "active")
            else:
                self.assertEqual(k["qa_status"], "retired")

        # Receipts from both old and new key verify under rotated JWKS
        _, old_tok = receipts.sign_receipt(receipts.build_receipt_claims(_pq_scan_result()), key_path=self.key_path, kid=self.kid)
        _, new_tok = receipts.sign_receipt(receipts.build_receipt_claims(_pq_scan_result()), key_path=new_key_path, kid="qa-ed25519-2027-02")
        self.assertEqual(receipts.verify_receipt(old_tok, "mcp.example.com:443", jwks_doc=rotated_jwks)["sub"], "mcp.example.com:443")
        self.assertEqual(receipts.verify_receipt(new_tok, "mcp.example.com:443", jwks_doc=rotated_jwks)["sub"], "mcp.example.com:443")

    def test_retired_key_stays_verifiable_via_durable_public_jwk_archive(self):
        """Item 3: once a key has signed, its PUBLIC JWK persists in a durable archive, so a receipt
        it signed still verifies after the .pem is gone and the kid has left QA_SIGNING_EXTRA_KEYS —
        and the archive never stores the private component `d`."""
        receipts._KEY_CACHE.clear()
        dd = Path(self.tmp.name) / "data"
        dd.mkdir()
        archive = dd / receipts.RETIRED_JWKS_FILENAME

        # Old key A signs a receipt while it is the active key (this is when A gets archived).
        old_claims, old_tok = receipts.sign_receipt(
            receipts.build_receipt_claims(_pq_scan_result()), key_path=self.key_path, kid=self.kid, data_dir=dd)
        self.assertTrue(archive.exists(), "signing should durably archive the public key")

        # Rotate to a brand-new active key B; A is no longer active and NOT provided as an extra,
        # and its .pem is deleted — the only trace of A is the durable public-JWK archive.
        new_key_path = Path(self.tmp.name) / "qa-ed25519-2027-05.pem"
        _make_pem_key(new_key_path)
        self.key_path.unlink()
        receipts._KEY_CACHE.clear()
        jwks = receipts.jwks_document(key_path=new_key_path, kid="qa-ed25519-2027-05", data_dir=dd)

        by_kid = {k["kid"]: k for k in jwks["keys"]}
        self.assertIn(self.kid, by_kid, "retired key must survive in the published JWKS")
        self.assertEqual(by_kid["qa-ed25519-2027-05"]["qa_status"], "active")
        self.assertEqual(by_kid[self.kid]["qa_status"], "retired")
        for k in jwks["keys"]:
            self.assertNotIn("d", k)

        # The receipt A signed still verifies against the JWKS that no longer has A's private key.
        self.assertEqual(
            receipts.verify_receipt(old_tok, "mcp.example.com:443", jwks_doc=jwks)["sub"],
            "mcp.example.com:443",
        )

        # The on-disk archive is public-only: never a private `d`, for any key.
        on_disk = json.loads(archive.read_text(encoding="utf-8"))
        for k in on_disk["keys"]:
            self.assertNotIn("d", k)
            self.assertEqual(k["kty"], "OKP")
            self.assertTrue(k["x"])
        receipts._KEY_CACHE.clear()

    def test_scanner_rejects_private_ips_after_dns_and_literals(self):
        for bad_ip in ("127.0.0.1", "10.0.0.1", "192.168.1.5", "::1", "169.254.169.254"):
            with self.subTest(bad_ip=bad_ip):
                with self.assertRaises(quantum_vuln_scanner.ScanError) as ctx:
                    quantum_vuln_scanner.resolve_public_target(bad_ip, 443)
                self.assertEqual(ctx.exception.code, "private_address")
                addrinfo = [(socket.AF_INET6 if ":" in bad_ip else socket.AF_INET, socket.SOCK_STREAM, 6, "", (bad_ip, 443))]
                with mock.patch("socket.getaddrinfo", return_value=addrinfo):
                    with self.assertRaises(quantum_vuln_scanner.ScanError) as ctx2:
                        quantum_vuln_scanner.resolve_public_target("internal.example.com", 443)
                    self.assertEqual(ctx2.exception.code, "private_address")


class ReceiptHttpMcpAndCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key_path = Path(self.tmp.name) / "qa-ed25519-2026-11.pem"
        _make_pem_key(self.key_path)
        self.scanner = mock.Mock(side_effect=lambda host: _pq_scan_result(host=host))
        self.app = quantum_saas_app.create_app({
            "TESTING": True,
            "DATA_DIR": self.tmp.name,
            "PUBLIC_URL": "https://ather-quantum.com",
            "QA_SIGNING_KEY_PATH": str(self.key_path),
            "QA_SIGNING_KID": "qa-ed25519-2026-11",
            "QA_VANTAGE": "eu-central",
            "SCANS_PER_HOUR": 10,
            "GLOBAL_SCANS_PER_HOUR": 20,
        }, scanner=self.scanner)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _stored_receipt(self, host, scan_id=None, **options):
        with self.app.test_request_context():
            services = {"base": quantum_saas_app.public_base, "db": quantum_saas_app.db}
            _, _, _, dual = receipts.issue_and_store_receipt(
                services, _pq_scan_result(host=host, **options), scan_id=scan_id
            )
            return dual

    def test_cbom_publishes_only_after_settlement_and_audits_each_call(self):
        self.app.config["USDC_BASE_ADDR"] = "0x" + "44" * 20

        def call(payment=None):
            params = {"name": "get_live_cbom", "arguments": {"domain": "mcp.example.com"}}
            if payment is not None:
                params["_meta"] = {"x402/payment": payment}
            return self.client.post("/mcp", json={
                "jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params,
            }).get_json()["result"]

        challenge = call()
        self.assertTrue(challenge["isError"])
        self.scanner.assert_not_called()
        value = challenge["structuredContent"]
        self.assertEqual(value["accepts"][0]["amount"], "250000")
        payment = {"x402Version": 2, "resource": value["resource"], "accepted": value["accepts"][0]}
        with mock.patch("x402_pay._post", side_effect=[{"isValid": True}, {"success": False}]):
            self.assertTrue(call(payment)["isError"])
        with self.app.app_context():
            self.assertIsNone(receipts.get_latest_receipt_for_sub(quantum_saas_app.db(), "mcp.example.com:443"))

        settled = {"success": True, "transaction": "0x" + "aa" * 32, "network": "eip155:8453"}
        with mock.patch("x402_pay._post", side_effect=[{"isValid": True}, settled]):
            paid = call(payment)
        self.assertFalse(paid["isError"])
        self.assertEqual(paid["structuredContent"]["cbom"]["bomFormat"], "CycloneDX")
        signed = paid["structuredContent"]["signed_receipt"]
        jti = signed["receipt"]["jti"]
        fetched = self.client.get(f"/api/v1/receipts/{jti}").get_json()
        self.assertEqual(fetched["signed_receipt_jws"], signed["signed_receipt_jws"])
        with self.app.app_context():
            statuses = quantum_saas_app.db().execute(
                "SELECT status FROM agent_calls WHERE protocol='mcp' AND action='get_live_cbom' ORDER BY id"
            ).fetchall()
        self.assertEqual([row["status"] for row in statuses], ["http_402", "http_402", "http_200_settled"])

    def test_jwks_discovery_and_policy_routes(self):
        r_jwks = self.client.get("/.well-known/jwks.json")
        self.assertEqual(r_jwks.status_code, 200)
        self.assertEqual(r_jwks.mimetype, "application/jwk-set+json")
        self.assertEqual(r_jwks.headers.get("Cache-Control"), "public, max-age=3600")
        self.assertEqual(r_jwks.headers.get("Access-Control-Allow-Origin"), "*")
        jwks_doc = r_jwks.get_json()
        self.assertEqual(jwks_doc["keys"][0]["kid"], "qa-ed25519-2026-11")
        self.assertNotIn("d", jwks_doc["keys"][0])
        self.assertEqual(jwks_doc["keys"][0]["qa_status"], "active")
        self.assertIn("not_before", jwks_doc["keys"][0])
        self.assertNotIn("not_after", jwks_doc["keys"][0])

        r_cfg = self.client.get("/.well-known/qa-receipt-configuration")
        self.assertEqual(r_cfg.status_code, 200)
        cfg = r_cfg.get_json()
        self.assertEqual(cfg["issuer"], "https://ather-quantum.com")
        self.assertEqual(cfg["jwks_uri"], "https://ather-quantum.com/.well-known/jwks.json")
        self.assertEqual(cfg["receipt_typ"], "qa-tls-receipt+jwt")
        self.assertEqual(cfg["max_receipt_lifetime_s"], 86400)
        self.assertTrue(cfg["key_history_published"])
        self.assertTrue(cfg["durable_audit_verification"])
        self.assertEqual(cfg["policies"][0]["uri"], "https://ather-quantum.com/policies/qa-pqc-transport/1.0")

        r_pol_html = self.client.get("/policies/qa-pqc-transport/1.0")
        self.assertEqual(r_pol_html.status_code, 200)
        self.assertIn("qa-pqc-transport", r_pol_html.text)
        self.assertIn("X25519MLKEM768", r_pol_html.text)

        r_pol_json = self.client.get("/policies/qa-pqc-transport/1.0?format=json")
        self.assertEqual(r_pol_json.status_code, 200)
        self.assertEqual(r_pol_json.get_json()["policy_id"], "qa-pqc-transport")

    def test_http_ci_scan_get_receipt_expired_and_blocked(self):
        r = self.client.post("/api/v1/scan", json={"host": "MCP.Example.com.", "port": 443, "endpoint_type": "mcp_remote"})
        self.assertEqual(r.status_code, 200)
        free = r.get_json()
        self.assertEqual(free["grade"], "A")
        self.assertEqual(free["key_exchange_group"], "X25519MLKEM768")
        self.assertNotIn("signed_receipt_jws", free)
        self.assertEqual(self.client.get(f'/api/v1/scans/{free["scan_id"]}/cbom-preview').status_code, 404)
        body = self._stored_receipt("mcp.example.com", scan_id=free["scan_id"])
        self.assertEqual(body["receipt"]["sub"], "mcp.example.com:443")
        self.assertEqual(body["verify"]["authoritative"], "signed_receipt_jws")
        jwks_doc = self.client.get("/.well-known/jwks.json").get_json()
        verified = receipts.verify_receipt(body["signed_receipt_jws"], "mcp.example.com:443", jwks_doc=jwks_doc)
        self.assertEqual(verified, body["receipt"])

        # GET /api/v1/receipts/<jti>
        jti = body["receipt"]["jti"]
        r_get = self.client.get(f"/api/v1/receipts/{jti}")
        self.assertEqual(r_get.status_code, 200)
        self.assertEqual(r_get.get_json()["signed_receipt_jws"], body["signed_receipt_jws"])

        # Unknown jti -> 404
        self.assertEqual(self.client.get("/api/v1/receipts/qa_rcpt_missing").status_code, 404)

        # Expire receipt in DB -> 410 RECEIPT_EXPIRED
        with self.app.app_context():
            conn = quantum_saas_app.db()
            with conn:
                conn.execute("UPDATE receipts SET exp = ? WHERE jti = ?", (int(time.time()) - 10, jti))
        r_exp = self.client.get(f"/api/v1/receipts/{jti}")
        self.assertEqual(r_exp.status_code, 410)
        self.assertEqual(r_exp.get_json()["error"], "RECEIPT_EXPIRED")

        # Opted-out domain -> 403, no receipt issued
        with self.app.app_context():
            adoption.record_optout(quantum_saas_app.db(), "optedout.example.com", method="test")
        r_blk = self.client.post("/api/v1/scan", json={"host": "optedout.example.com", "port": 443})
        self.assertEqual(r_blk.status_code, 403)
        self.assertEqual(r_blk.get_json()["error"], "domain_blocked")

        self.scanner.side_effect = quantum_vuln_scanner.ScanError("tls_failure", "handshake failed")
        failed = self.client.post("/api/v1/scan", json={"host": "broken.example.com", "port": 443})
        self.assertEqual(failed.status_code, 200)
        self.assertEqual(failed.json["observation_status"], "undetermined")
        self.assertNotIn("signed_receipt_jws", failed.json)

    def test_receipt_cbom_is_public_linked_and_deterministic(self):
        free = self.client.post("/api/v1/scan", json={"host": "mcp.example.com", "port": 443}).get_json()
        body = self._stored_receipt("mcp.example.com", scan_id=free["scan_id"])
        jti = body["receipt"]["jti"]
        url = f"https://ather-quantum.com/api/v1/receipts/{jti}/cbom"

        # Linked from the receipt API, the issuer configuration and the policy page.
        self.assertEqual(self.client.get(f"/api/v1/receipts/{jti}").get_json()["links"]["cbom"], url)
        cfg = self.client.get("/.well-known/qa-receipt-configuration").get_json()
        self.assertEqual(cfg["cbom_uri_template"], "https://ather-quantum.com/api/v1/receipts/{jti}/cbom")
        self.assertIn("/api/v1/receipts/&lt;jti&gt;/cbom", self.client.get("/policies/qa-pqc-transport/1.0").text)

        r1 = self.client.get(f"/api/v1/receipts/{jti}/cbom")
        r2 = self.client.get(f"/api/v1/receipts/{jti}/cbom")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.mimetype, "application/vnd.cyclonedx+json")
        self.assertEqual(r1.data, r2.data)  # same receipt -> same bytes
        self.assertEqual(r1.headers["X-QA-CBOM-SHA256"], hashlib.sha256(r1.data).hexdigest())
        self.assertEqual(r1.headers["Access-Control-Allow-Origin"], "*")
        doc = json.loads(r1.data)
        self.assertEqual(doc["specVersion"], "1.6")
        props = {p["name"]: p["value"] for p in doc["metadata"]["properties"]}
        self.assertEqual(props["qa:receipt-jti"], jti)
        self.assertEqual(props["qa:receipt-jws-sha256"], hashlib.sha256(body["signed_receipt_jws"].encode()).hexdigest())

        self.assertEqual(self.client.get("/api/v1/receipts/qa_rcpt_missing/cbom").status_code, 404)
        unbound = self._stored_receipt("other.example.com")
        self.assertEqual(self.client.get(f'/api/v1/receipts/{unbound["receipt"]["jti"]}/cbom').status_code, 404)
        self.assertNotIn("links", self.client.get(f'/api/v1/receipts/{unbound["receipt"]["jti"]}').get_json())
        with self.app.app_context():
            conn = quantum_saas_app.db()
            with conn:
                conn.execute("UPDATE receipts SET exp = ? WHERE jti = ?", (int(time.time()) - 10, jti))
        self.assertEqual(self.client.get(f"/api/v1/receipts/{jti}/cbom").status_code, 410)

    def test_mcp_dual_format_output_schema_and_expired_evidence(self):
        tools = self.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).get_json()["result"]["tools"]
        by_name = {t["name"]: t for t in tools}
        self.assertNotIn("outputSchema", by_name["scan_tls"])
        self.assertIn("outputSchema", by_name["get_tls_evidence"])

        res = self.client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "scan_tls", "arguments": {"host": "mcp.example.com", "port": 443, "endpoint_type": "mcp_remote"}},
        }).get_json()["result"]
        self.assertFalse(res["isError"])
        free = res["structuredContent"]
        self.assertEqual(free["grade"], "A")
        self.assertTrue(free["post_quantum_key_exchange"])
        self.assertNotIn("signed_receipt_jws", free)
        sc = self._stored_receipt("mcp.example.com", scan_id=free["scan_id"])
        jti = sc["receipt"]["jti"]

        # Retrieve via get_tls_evidence by jti and by host:port
        ev_jti = self.client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "get_tls_evidence", "arguments": {"jti": jti}},
        }).get_json()["result"]
        self.assertFalse(ev_jti["isError"])
        self.assertEqual(ev_jti["structuredContent"]["signed_receipt_jws"], sc["signed_receipt_jws"])

        ev_host = self.client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "get_tls_evidence", "arguments": {"host": "mcp.example.com:443"}},
        }).get_json()["result"]
        self.assertFalse(ev_host["isError"])
        self.assertEqual(ev_host["structuredContent"]["receipt"]["jti"], jti)

        # Expire in DB -> get_tls_evidence returns RECEIPT_EXPIRED
        with self.app.app_context():
            conn = quantum_saas_app.db()
            with conn:
                conn.execute("UPDATE receipts SET exp = ? WHERE jti = ?", (int(time.time()) - 5, jti))
        ev_exp = self.client.post("/mcp", json={
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": "get_tls_evidence", "arguments": {"jti": jti}},
        }).get_json()["result"]
        self.assertTrue(ev_exp["isError"])
        self.assertEqual(ev_exp["structuredContent"]["error"], "RECEIPT_EXPIRED")

    def test_qa_verify_cli_exit_codes_and_ignores_fake_receipt_json(self):
        body = self._stored_receipt("mcp.example.com")
        jwks_file = Path(self.tmp.name) / "jwks.json"
        jwks_file.write_text(json.dumps(self.client.get("/.well-known/jwks.json").get_json()), encoding="utf-8")

        # Tamper accompanying readable `receipt` while keeping valid JWS -> verifier uses JWS only (Step 9)
        api_file = Path(self.tmp.name) / "api_resp.json"
        fake_body = copy.deepcopy(body)
        fake_body["receipt"]["policy_verdict"]["result"] = "fail"
        api_file.write_text(json.dumps(fake_body), encoding="utf-8")

        rc_ok = qa_verify.main(["--host", "MCP.Example.COM.", "--port", "443", "--file", str(api_file), "--jwks-file", str(jwks_file)])
        self.assertEqual(rc_ok, 0)

        # Wrong host -> exit 1
        rc_wrong_host = qa_verify.main(["--host", "other.example.com", "--port", "443", "--file", str(api_file), "--jwks-file", str(jwks_file)])
        self.assertEqual(rc_wrong_host, 1)

        # Failed policy receipt -> exit 1 and prints fail_reasons
        classical = self._stored_receipt("classical.example.com", group="x25519", pq=False)
        fail_file = Path(self.tmp.name) / "fail_resp.json"
        fail_file.write_text(json.dumps(classical), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "tools" / "qa_verify.py"),
             "--host", "classical.example.com", "--file", str(fail_file), "--jwks-file", str(jwks_file)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("NO_HYBRID_PQ_GROUP", proc.stderr)

    def test_scan_page_shows_signed_receipt_and_partners_shows_msp_pilot(self):
        scan_id = self.client.post("/api/scan", json={"domain": "mcp.example.com"}).get_json()["scan_id"]
        self.assertNotIn("signed-receipt-jws", self.client.get(f"/scan/{scan_id}").text)
        self._stored_receipt("mcp.example.com", scan_id=scan_id)
        for lang, marker, differentiator in (
            ("de", "Signierter Prüfbeleg", "ohne uns zu vertrauen"),
            ("en", "Signed TLS Receipt", "without trusting us"),
            ("ar", "إيصال فحص موقّع", "دون أن يثق بنا"),
        ):
            r_scan = self.client.get(f"/scan/{scan_id}?lang={lang}")
            self.assertEqual(r_scan.status_code, 200, lang)
            self.assertIn(marker, r_scan.text, lang)
            self.assertIn(differentiator, r_scan.text, lang)
            self.assertIn("signed-receipt-jws", r_scan.text, lang)
            self.assertIn("/.well-known/jwks.json", r_scan.text, lang)
        r_pt_legacy = self.client.get("/partners?lang=de")
        self.assertEqual(r_pt_legacy.status_code, 301)
        r_pt_en = self.client.get("/partners?lang=en")
        self.assertEqual(r_pt_en.status_code, 200)
        self.assertIn("MSP Pilot", r_pt_en.text)
        self.assertIn("290 €", r_pt_en.text)
        r_msp_de = self.client.get("/partners/msp-offer?lang=de")
        self.assertEqual(r_msp_de.status_code, 200)
        self.assertIn("290 €", r_msp_de.text)
        self.assertIn("50 Hostnamen", r_msp_de.text)

    def test_grade_definitions_shows_both_v2_and_archived_v1_proof(self):
        for lang in ("en", "de", "ar"):
            r = self.client.get(f"/grade-definitions?lang={lang}")
            self.assertEqual(r.status_code, 200, lang)
            self.assertIn("qa-grade-2", r.text, lang)
            self.assertIn("qa-grade-1", r.text, lang)
            self.assertIn("qa_rcpt_1b9e2861cb09c3aaedb0abad7b837777", r.text, lang)
            self.assertIn("qa_rcpt_f6fce51580bdabc41107f52bfda36fb4", r.text, lang)
            self.assertIn("reference-bmf-gv-at-2026-12-02-qa-grade-2.pdf", r.text, lang)
            self.assertIn("reference-bmf-gv-at-2026-12-02.pdf", r.text, lang)
            # Single Classical -> B row (no TLS 1.2 -> C row contradicting "not protocol version").
            self.assertNotIn("Classical, TLS 1.2", r.text, lang)

    def test_sample_report_promotes_chain_pinning_pairs_bmf_and_drops_complete_contradiction(self):
        r = self.client.get("/sample-report?lang=en")
        self.assertEqual(r.status_code, 200)
        body = r.text
        self.assertNotIn("real, complete report", body)
        self.assertIn("Example with findings", body)
        self.assertIn("Full evidence", body)
        self.assertIn("reference-bmf-gv-at-2026-12-02-qa-grade-2.pdf", body)
        self.assertIn('id="chain-verification"', body)
        self.assertIn("Grade rules v2", body.split('class="grade-text"')[1][:200])
        # Chain-pinning proof appears ABOVE the compact trial form (never buried underneath it).
        self.assertLess(body.index('id="chain-verification"'), body.index('id="trial"'))
        # Sample PDF links omit target="_blank" so iOS in-app WebViews (LinkedInApp, etc.) open them reliably.
        self.assertNotIn('reference-bmf-gv-at-2026-12-02-qa-grade-2.pdf" target="_blank"', body)
        pdf_resp = self.client.get(
            "/static/samples/reference-bmf-gv-at-2026-12-02-qa-grade-2/reference-bmf-gv-at-2026-12-02-qa-grade-2.pdf"
        )
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp.mimetype, "application/pdf")
        self.assertEqual(pdf_resp.headers.get("X-Frame-Options"), "SAMEORIGIN")
        pdf_resp.close()


if __name__ == "__main__":
    unittest.main()
