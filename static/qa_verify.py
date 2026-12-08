#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "cryptography>=41",
#   "certifi",
# ]
# ///
"""Quantum Aether v1 Signed TLS Receipt verifier for CI/CD and agents (Section 8).

Verifies an Ed25519 compact JWS receipt offline against the pinned issuer and JWKS URL,
enforcing every step of Section 8:
  1. Split compact JWS into 3 parts; parse unverified header.
  2. Reject wrong `typ`, unsupported `alg` (accepts EdDSA and Ed25519), or forbidden `jku`/`x5u`/`jwk`.
  3. Fetch JWKS from pinned URL (1h cache; refresh once on unknown `kid`, then reject);
     verify JWK is `kty=OKP` and `crv=Ed25519`.
  4. Verify Ed25519 signature.
  5. Verify `iss`, `fresh_until` (or legacy `exp`), `nbf` (60s leeway), and non-empty `jti`.
  6. Normalize expected target (`host:port`) and verify `sub` matches.
  7. Verify `policy_id` + `policy_version` are accepted and `result == "pass"`.
  8. Optional (`--check-live-spki`): connect live to host:port and compare `spki_sha256`.
  9. Decide strictly from decoded JWS claims, ignoring any accompanying unverified JSON.

Exit code: 0 on PASS, 1 on FAIL.
"""
import argparse
import base64
import hashlib
import ipaddress
import json
from pathlib import Path
import socket
import ssl
import sys
import time
import urllib.request
import warnings

try:
    import certifi
except ImportError:
    certifi = None

try:
    from cryptography import x509
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    from cryptography.x509.oid import NameOID
except ImportError:
    sys.stderr.write(
        "Missing dependency: install with 'pip install cryptography' "
        "(or run directly with 'uv run qa_verify.py').\n"
    )
    sys.exit(2)
# NOTE: cryptography.x509.verification (DNSName/PolicyBuilder/Store) exists only in
# cryptography>=42 and is used solely by the optional --check-live-spki chain rebuild.
# It is imported lazily inside _verify_carried_chain() so that offline receipt
# signature verification (the common path) works on cryptography 41.x too.

try:
    import idna as _idna
except ImportError:
    _idna = None

PINNED_ISSUER = "https://ather-quantum.com"
PINNED_JWKS_URI = f"{PINNED_ISSUER}/.well-known/jwks.json"
RECEIPT_TYP = "qa-tls-receipt+jwt"
ACCEPTED_ALGS = frozenset({"EdDSA", "Ed25519"})
FORBIDDEN_HEADERS = frozenset({"jku", "x5u", "jwk"})
ACCEPTED_POLICIES = frozenset({("qa-pqc-transport", "1.0")})
LEEWAY_S = 60
JWKS_CACHE_TTL_S = 3600


def _b64u_decode(text: str) -> bytes:
    if not isinstance(text, str) or not text:
        raise ValueError("invalid base64url segment")
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


def normalize_target(host: str, port: int = 443) -> str:
    if not isinstance(host, str):
        raise ValueError("invalid target")
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("invalid target")
    h = host.strip().lower().rstrip(".")
    if not h or any(ch in h for ch in "/?#@\\") or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in h):
        raise ValueError("invalid target")
    try:
        ip = ipaddress.ip_address(h.strip("[]"))
    except ValueError:
        if ":" in h:
            raise ValueError("pass the port separately")
        if "[" in h or "]" in h:
            raise ValueError("invalid target")
        if _idna is not None:
            ascii_host = _idna.encode(h, uts46=True).decode("ascii")
        else:
            ascii_host = h.encode("idna").decode("ascii")
        ascii_host = ascii_host.lower().rstrip(".")
        if not ascii_host or len(ascii_host) > 253 or ".." in ascii_host:
            raise ValueError("invalid target")
        return f"{ascii_host}:{port}"
    return f"[{ip.compressed}]:{port}" if ip.version == 6 else f"{ip}:{port}"


class JWKSCache:
    def __init__(self, jwks_uri: str = PINNED_JWKS_URI, ttl: int = JWKS_CACHE_TTL_S,
                 fetcher=None, jwks_file: str | None = None):
        self.jwks_uri = jwks_uri
        self.ttl = ttl
        self.fetcher = fetcher
        self.jwks_file = jwks_file
        self._doc = None
        self._fetched_at = 0.0

    def _fetch(self) -> dict:
        if self.jwks_file:
            return json.loads(Path(self.jwks_file).read_text(encoding="utf-8"))
        if self.fetcher is not None:
            return self.fetcher(self.jwks_uri)
        req = urllib.request.Request(self.jwks_uri, headers={"Accept": "application/jwk-set+json, application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def get_key(self, kid: str) -> Ed25519PublicKey:
        now = time.monotonic()
        refreshed = False
        if self._doc is None or (now - self._fetched_at) >= self.ttl:
            self._doc = self._fetch()
            self._fetched_at = now
            refreshed = True

        jwk = self._find(kid)
        if jwk is None and not refreshed:
            # Step 3: unknown kid -> refresh once, then reject
            self._doc = self._fetch()
            self._fetched_at = time.monotonic()
            jwk = self._find(kid)
        if jwk is None:
            raise ValueError(f"unknown kid: {kid}")
        if jwk.get("kty") != "OKP" or jwk.get("crv") != "Ed25519":
            raise ValueError("JWK is not OKP Ed25519")
        raw = _b64u_decode(jwk.get("x", ""))
        if len(raw) != 32:
            raise ValueError("invalid Ed25519 public key")
        return Ed25519PublicKey.from_public_bytes(raw)

    def _find(self, kid: str):
        for k in (self._doc or {}).get("keys") or []:
            if isinstance(k, dict) and k.get("kid") == kid:
                return k
        return None


def fetch_live_spki_sha256(host: str, port: int = 443, timeout: float = 8.0) -> str:
    """Connect over TLS to host:port and compute the live leaf certificate SPKI SHA-256 hex digest."""
    ctx = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            der = tls.getpeercert(binary_form=True)
    cert = x509.load_der_x509_certificate(der)
    spki_der = cert.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(spki_der).hexdigest()


_VERIFIER_ROOTS = None
_VERIFIER_ROOT_WARNINGS = []


def _root_label(cert) -> str:
    for oid in (NameOID.COMMON_NAME, NameOID.ORGANIZATIONAL_UNIT_NAME, NameOID.ORGANIZATION_NAME):
        attrs = cert.subject.get_attributes_for_oid(oid)
        if attrs and attrs[0].value:
            return str(attrs[0].value)
    return cert.subject.rfc4514_string()


def _emit_bundle_root_notes(verified_root_sha256: str = None) -> None:
    for label, fp_hex in _VERIFIER_ROOT_WARNINGS:
        where = (
            "this root IS in the chain we verified"
            if verified_root_sha256 and fp_hex == verified_root_sha256
            else "it is in the bundle but not in the chain we verified"
        )
        print(
            f"NOTE: trust-bundle root '{label}' (sha256:{fp_hex[:16]}…) uses a legacy RFC 5280 serial/signature; {where}",
            file=sys.stderr,
        )


def _load_verifier_roots():
    """Parse THIS verifier's own trusted root store (certifi Mozilla roots, or system CA bundle), once."""
    global _VERIFIER_ROOTS
    if _VERIFIER_ROOTS is not None:
        return _VERIFIER_ROOTS
    roots = []
    _VERIFIER_ROOT_WARNINGS.clear()
    ca_candidates = []
    if certifi is not None:
        ca_candidates.append(certifi.where())
    default_ca = ssl.get_default_verify_paths().cafile
    if default_ca:
        ca_candidates.append(default_ca)
    ca_candidates.extend(("/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/cert.pem"))
    data = None
    for candidate in ca_candidates:
        try:
            p = Path(candidate)
            if p.is_file():
                data = p.read_bytes()
                break
        except OSError:
            continue
    if data is None:
        _VERIFIER_ROOTS = []
        return _VERIFIER_ROOTS
    for block in data.split(b"-----END CERTIFICATE-----"):
        block = block.strip()
        if b"BEGIN CERTIFICATE" in block:
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    cert = x509.load_pem_x509_certificate(block + b"\n-----END CERTIFICATE-----\n")
                roots.append(cert)
                if caught:
                    _VERIFIER_ROOT_WARNINGS.append(
                        (_root_label(cert), cert.fingerprint(hashes.SHA256()).hex())
                    )
            except Exception:
                continue
    _VERIFIER_ROOTS = roots
    return _VERIFIER_ROOTS


def recompute_chain(chain_proof: dict, host: str) -> dict:
    """Independently rebuild the receipt's leaf+intermediate chain and pin it to a root in
    THIS verifier's own trust store (never a root the receipt supplies), then confirm that
    pinned root's SHA-256 matches the fingerprint the receipt recorded.

    This is the point of Item 2: the receipt asserts `cert.chain_valid`, but a third party must
    be able to recompute that verdict from the shipped certificates against its own roots. The
    returned dict is what the report prints instead of echoing the issuer's `chain_valid: true`.
    """
    out = {
        "attempted": False,
        "chain_sound": False,
        "root_matches_receipt": False,
        "recomputed_root_sha256": None,
        "recomputed_root_label": None,
        "receipt_root_sha256": (chain_proof or {}).get("root_sha256"),
        "note": None,
    }
    der_b64 = (chain_proof or {}).get("chain_der") or []
    if not der_b64:
        out["note"] = "receipt carries no chain certificates"
        return out
    out["attempted"] = True
    try:
        certs = [x509.load_der_x509_certificate(base64.b64decode(b)) for b in der_b64]
    except Exception as exc:
        out["note"] = f"could not parse carried chain: {exc}"
        return out
    try:
        try:
            from cryptography.x509.verification import DNSName, PolicyBuilder, Store
        except ImportError as exc:
            # Dependency absent (cryptography<42): this is NOT a chain failure. Mark the
            # optional re-pinning as unavailable so the caller does not treat it as a
            # failed chain; the authoritative Ed25519 signature and policy are still verified.
            out["attempted"] = False
            out["unavailable"] = True
            out["note"] = (
                "independent chain re-pinning skipped: needs cryptography>=42 "
                f"(this environment lacks x509.verification): {exc}. "
                "Ed25519 signature and policy are still fully verified."
            )
            return out
        store = Store(_load_verifier_roots())
        verifier = PolicyBuilder().store(store).build_server_verifier(DNSName(host))
        built = verifier.verify(certs[0], certs[1:])
        anchor = built[-1]
        out["chain_sound"] = True
        out["recomputed_root_sha256"] = anchor.fingerprint(hashes.SHA256()).hex()
        try:
            out["recomputed_root_label"] = (
                anchor.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value
                or anchor.subject.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)[0].value
            )
        except Exception:
            out["recomputed_root_label"] = None
        recorded = str(out["receipt_root_sha256"] or "").lower()
        out["root_matches_receipt"] = bool(recorded) and recorded == out["recomputed_root_sha256"]
        if not out["root_matches_receipt"]:
            out["note"] = "chain rebuilt, but the pinned root does not match the fingerprint in the receipt"
    except Exception as exc:
        out["note"] = f"chain did not build to a trusted root in this verifier's store: {exc}"
    return out


def verify_receipt(
    token: str,
    expected_sub: str,
    *,
    jwks_cache: JWKSCache | None = None,
    issuer: str = PINNED_ISSUER,
    accepted_policies=ACCEPTED_POLICIES,
    leeway: int = LEEWAY_S,
    now: int | None = None,
    check_live_spki: bool = False,
    mode: str = "live",
    require_pass: bool = True,
    verify_chain: bool = True,
) -> dict:
    # Step 1: split JWS and parse unverified header
    if not isinstance(token, str) or token.count(".") != 2:
        raise ValueError("malformed JWS")
    h_b64, p_b64, s_b64 = token.split(".")
    try:
        header = json.loads(_b64u_decode(h_b64).decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"invalid JWS header: {exc}") from exc
    if not isinstance(header, dict):
        raise ValueError("header must be a JSON object")

    # Step 2: validate typ, alg, forbidden headers, kid
    if header.get("typ") != RECEIPT_TYP:
        raise ValueError(f"wrong typ: {header.get('typ')!r}")
    if header.get("alg") not in ACCEPTED_ALGS:
        raise ValueError(f"unsupported alg: {header.get('alg')!r}")
    if FORBIDDEN_HEADERS & header.keys():
        raise ValueError("forbidden header parameter present")
    kid = header.get("kid")
    if not isinstance(kid, str) or not kid:
        raise ValueError("missing kid")

    # Step 3: get pinned OKP Ed25519 key by kid
    cache = jwks_cache or JWKSCache()
    pub_key = cache.get_key(kid)

    # Step 4: verify Ed25519 signature
    try:
        sig = _b64u_decode(s_b64)
        if len(sig) != 64:
            raise ValueError("invalid signature length")
        pub_key.verify(sig, f"{h_b64}.{p_b64}".encode("ascii"))
    except InvalidSignature as exc:
        raise ValueError("invalid JWS signature") from exc

    # Step 9: decode payload strictly from JWS
    try:
        claims = json.loads(_b64u_decode(p_b64).decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"invalid JWS payload: {exc}") from exc
    if not isinstance(claims, dict):
        raise ValueError("payload must be a JSON object")

    # Step 5: iss, fresh_until (legacy exp fallback), nbf (with 60s leeway), jti
    for req in ("iss", "sub", "iat", "nbf", "jti"):
        if req not in claims or claims[req] is None:
            raise ValueError(f"missing required claim: {req}")
    if claims["iss"] != issuer.rstrip("/"):
        raise ValueError(f"wrong issuer: {claims['iss']!r}")
    if not isinstance(claims["jti"], str) or not claims["jti"].strip():
        raise ValueError("empty jti")
    ts = int(time.time()) if now is None else int(now)
    if ts + leeway < int(claims["nbf"]):
        raise ValueError("receipt not yet valid (nbf)")
    fresh_raw = claims.get("fresh_until", claims.get("exp"))
    if fresh_raw is None:
        raise ValueError("missing required claim: fresh_until")
    if mode != "audit" and ts - leeway >= int(fresh_raw):
        raise ValueError("receipt not fresh (fresh_until)")

    # Step 6: match sub
    if claims["sub"] != expected_sub:
        raise ValueError(f"receipt is for another host: got {claims['sub']!r}, expected {expected_sub!r}")

    # Step 7: policy & verdict
    v = claims.get("policy_verdict")
    if not isinstance(v, dict):
        raise ValueError("missing policy_verdict")
    if (v.get("policy_id"), v.get("policy_version")) not in set(accepted_policies):
        raise ValueError(f"policy not accepted: {v.get('policy_id')} {v.get('policy_version')}")
    if require_pass and v.get("result") != "pass":
        raise ValueError(f"policy failed: {v.get('fail_reasons') or []}")

    # Step 7b: independent chain recomputation. Do NOT trust the receipt's own `chain_valid`;
    # rebuild the shipped leaf+intermediate certs and pin to a root in OUR store, then confirm
    # the pinned root matches the fingerprint the receipt recorded. In live mode a contradiction
    # is fatal; in audit mode it is reported (an archived root may have left the trust store).
    chain_proof = ((claims.get("tls_audit") or {}).get("cert") or {}).get("chain_proof")
    if verify_chain and isinstance(chain_proof, dict):
        target = claims.get("target") or {}
        rc = recompute_chain(chain_proof, str(target.get("host") or ""))
        claims["_recomputed_chain"] = rc
        if mode != "audit" and rc.get("attempted") and not (
            rc.get("chain_sound") and rc.get("root_matches_receipt")
        ):
            raise ValueError(
                "independent chain verification failed: "
                + (rc.get("note") or "chain could not be re-pinned to the recorded root")
            )
    elif verify_chain:
        # The receipt carries no chain_proof: it was issued before independent certificate-chain
        # pinning (Item 2) existed. The Ed25519 signature is still fully verified above, so this is
        # SOUND evidence — it simply cannot be re-pinned independently. Record that explicitly so the
        # report says "verified, chain not independently pinned" and never silently or as "invalid".
        claims["_recomputed_chain"] = {
            "attempted": False,
            "chain_absent": True,
            "note": "receipt carries no chain_proof (issued before independent chain pinning); "
                    "signature verified, certificate chain not independently pinned",
        }

    # Step 8 (optional): live SPKI comparison
    if check_live_spki:
        expected_spki = ((claims.get("tls_audit") or {}).get("cert") or {}).get("spki_sha256")
        if not expected_spki:
            raise ValueError("receipt does not contain spki_sha256")
        target = claims.get("target") or {}
        live_spki = fetch_live_spki_sha256(target["host"], int(target.get("port", 443)))
        if live_spki.lower() != str(expected_spki).lower():
            raise ValueError(f"live SPKI mismatch: receipt={expected_spki}, live={live_spki}")

    return claims


def _extract_token(raw_text: str, expected_sub: str | None = None) -> str:
    text = raw_text.strip()
    if text.startswith("{"):
        doc = json.loads(text)
        # Step 9: extract ONLY signed_receipt_jws, never trust accompanying `receipt`
        token = doc.get("signed_receipt_jws") or (doc.get("structuredContent") or {}).get("signed_receipt_jws")
        if not token and isinstance(doc.get("endpoints"), list):
            eps = [e for e in doc["endpoints"] if isinstance(e, dict) and e.get("signed_receipt_jws")]
            if expected_sub:
                for e in eps:
                    if str(e.get("sub") or "").lower() == expected_sub.lower():
                        token = e["signed_receipt_jws"]
                        break
            if not token and len(eps) == 1:
                token = eps[0]["signed_receipt_jws"]
        if not token:
            raise ValueError("JSON input does not contain signed_receipt_jws")
        return str(token).strip()
    return text


def verify_webhook(
    endpoint_id: str,
    headers: dict[str, str],
    raw_body: str | bytes,
    *,
    jwks_cache: JWKSCache,
    now: float | None = None,
    tolerance_s: int = 300,
) -> bool:
    """Verify a Standard Webhooks `v2a` Ed25519 signature against the pinned JWKS."""
    hdrs = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    msg_id = hdrs.get("webhook-id", "").strip()
    ts_raw = hdrs.get("webhook-timestamp", "").strip()
    sig_hdr = hdrs.get("webhook-signature", "").strip()
    if not msg_id or not ts_raw or not sig_hdr:
        raise VerifyError("missing required Standard Webhooks headers (webhook-id, webhook-timestamp, webhook-signature)")
    try:
        ts_val = int(ts_raw)
    except ValueError as exc:
        raise VerifyError("invalid webhook-timestamp") from exc
    cur = time.time() if now is None else float(now)
    if abs(cur - ts_val) > tolerance_s:
        raise VerifyError("webhook-timestamp outside tolerance window")

    body_str = raw_body.decode("utf-8") if isinstance(raw_body, bytes) else str(raw_body)
    digest = hashlib.sha256(f"{endpoint_id}.{msg_id}.{ts_raw}.{body_str}".encode("utf-8")).digest()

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
        raise VerifyError("no v2a signature found in webhook-signature header")

    kid = hdrs.get("x-qa-kid", "").strip()
    keys_to_try = []
    if kid:
        try:
            keys_to_try.append(jwks_cache.get_key(kid))
        except VerifyError:
            pass
    if not keys_to_try:
        doc = jwks_cache._load(force_refresh=False)
        for jwk in doc.get("keys") or []:
            if isinstance(jwk, dict) and jwk.get("kty") == "OKP" and jwk.get("crv") == "Ed25519" and jwk.get("x"):
                try:
                    keys_to_try.append(Ed25519PublicKey.from_public_bytes(_b64u_decode(jwk["x"])))
                except Exception:
                    continue
    if not keys_to_try:
        raise VerifyError("no Ed25519 public keys available in JWKS")

    for sig in v2a_sigs:
        for pub in keys_to_try:
            try:
                pub.verify(sig, digest)
                return True
            except InvalidSignature:
                continue
    raise VerifyError("invalid Ed25519 webhook signature")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Verify a Quantum Aether v1 signed TLS receipt or Standard Webhook")
    parser.add_argument("--host", help="Expected target hostname or IP (required for receipt verification)")
    parser.add_argument("--port", type=int, default=443, help="Expected target port (default: 443)")
    parser.add_argument("--token", help="Compact JWS string (otherwise reads --file or stdin)")
    parser.add_argument("--file", help="File containing compact JWS, API JSON response, or raw webhook body")
    parser.add_argument("--issuer", default=PINNED_ISSUER, help=f"Pinned issuer (default: {PINNED_ISSUER})")
    parser.add_argument("--jwks-uri", default=None, help="Pinned JWKS URI (default: <issuer>/.well-known/jwks.json)")
    parser.add_argument("--jwks-file", default=None, help="Local JWKS JSON file for offline verification")
    parser.add_argument("--check-live-spki", action="store_true", help="Compare spki_sha256 with live TLS handshake")
    parser.add_argument("--mode", choices=("live", "audit"), default="live",
                        help="'live' enforces 24h freshness (CI gating); 'audit' verifies historical evidence indefinitely")
    parser.add_argument("--allow-fail", action="store_true",
                        help="Verify signature authenticity even when policy_verdict.result is 'fail' (e.g. classical TLS archive)")
    parser.add_argument("--no-verify-chain", action="store_true",
                        help="Skip independent re-pinning of the shipped certificate chain (not recommended)")
    parser.add_argument("--json", action="store_true", help="Print verified claims JSON on success")
    parser.add_argument("--verify-webhook", action="store_true", help="Verify a Standard Webhooks v2a Ed25519 webhook")
    parser.add_argument("--endpoint-id", help="Webhook endpoint_id (X-QA-Endpoint-Id)")
    parser.add_argument("--webhook-id", help="webhook-id header value")
    parser.add_argument("--webhook-timestamp", help="webhook-timestamp header value")
    parser.add_argument("--webhook-signature", help="webhook-signature header value (v2a,<base64>)")
    parser.add_argument("--kid", default="", help="Optional X-QA-Kid header value")
    parser.add_argument("--tolerance", type=int, default=300, help="Timestamp tolerance in seconds (default: 300)")
    args = parser.parse_args(argv)

    jwks_uri = args.jwks_uri or f"{args.issuer.rstrip('/')}/.well-known/jwks.json"
    cache = JWKSCache(jwks_uri=jwks_uri, jwks_file=args.jwks_file)

    if args.verify_webhook:
        try:
            if not (args.endpoint_id and args.webhook_id and args.webhook_timestamp and args.webhook_signature):
                raise VerifyError(
                    "--verify-webhook requires --endpoint-id, --webhook-id, --webhook-timestamp, and --webhook-signature"
                )
            raw_body = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
            hdrs = {
                "webhook-id": args.webhook_id,
                "webhook-timestamp": args.webhook_timestamp,
                "webhook-signature": args.webhook_signature,
            }
            if args.kid:
                hdrs["x-qa-kid"] = args.kid
            verify_webhook(args.endpoint_id, hdrs, raw_body, jwks_cache=cache, tolerance_s=args.tolerance)
        except Exception as exc:
            print(f"VERIFY FAILED: {exc}", file=sys.stderr)
            return 1
        print(f"OK: webhook {args.webhook_id} Ed25519 v2a signature verified for {args.endpoint_id}")
        return 0

    if not args.host:
        parser.error("--host is required unless --verify-webhook is set")

    try:
        expected_sub = normalize_target(args.host, args.port)
        if args.token:
            token = args.token.strip()
        elif args.file:
            token = _extract_token(Path(args.file).read_text(encoding="utf-8"), expected_sub=expected_sub)
        else:
            token = _extract_token(sys.stdin.read(), expected_sub=expected_sub)
        claims = verify_receipt(
            token,
            expected_sub,
            jwks_cache=cache,
            issuer=args.issuer,
            check_live_spki=args.check_live_spki,
            mode=args.mode,
            require_pass=not args.allow_fail,
            verify_chain=not args.no_verify_chain,
        )
    except Exception as exc:
        print(f"VERIFY FAILED: {exc}", file=sys.stderr)
        return 1

    rc = claims.get("_recomputed_chain")
    if isinstance(rc, dict) and rc.get("attempted"):
        _emit_bundle_root_notes(rc.get("recomputed_root_sha256"))
    if args.json:
        print(json.dumps(claims, indent=2, ensure_ascii=False))
    else:
        v = claims["policy_verdict"]
        t = claims["tls_audit"]
        gb = v.get("grade_breakdown") or {}
        verdict_lbl = "PASS" if v.get("result") == "pass" else "FAIL"
        obs = (claims.get("scan") or {}).get("observed_at") or ""
        fresh_until = int(claims.get("fresh_until") or claims.get("exp") or 0)
        freshness = "fresh" if int(time.time()) < fresh_until else "historical"
        split = (
            f" KX={gb['key_exchange']} Auth={gb['authentication']}"
            if gb.get("key_exchange") and gb.get("authentication")
            else ""
        )
        mode_note = f" mode={args.mode}({freshness}) observed={obs}" if args.mode == "audit" else ""
        print(
            f"OK: {claims['sub']} {verdict_lbl} under {v['policy_id']} {v['policy_version']} "
            f"[{t['tls_version']}, {t['negotiated_group']}]{split}{mode_note} jti={claims['jti']}"
        )
        if isinstance(rc, dict) and rc.get("attempted"):
            if rc.get("chain_sound") and rc.get("root_matches_receipt"):
                print(
                    f"    recomputed: chain sound, receipt valid "
                    f"(re-pinned independently to {rc.get('recomputed_root_label') or rc.get('recomputed_root_sha256')})"
                )
            else:
                print(f"    recomputed: {rc.get('note') or 'chain could not be independently re-pinned'}")
        elif isinstance(rc, dict) and rc.get("chain_absent"):
            issued = time.strftime("%Y-%m-%d", time.gmtime(int(claims["iat"])))
            print(
                f"    verified; certificate chain NOT independently pinned "
                f"(receipt carries no chain_proof — issued {issued}, before independent chain pinning)"
            )
        elif isinstance(rc, dict) and rc.get("unavailable"):
            print(f"    verified; {rc.get('note')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
