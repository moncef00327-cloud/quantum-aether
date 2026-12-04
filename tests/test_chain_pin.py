"""Item 2: independent, pinned certificate-chain verification in the scanner.

These tests build a private root -> intermediate -> leaf chain in memory so they run
fully offline and never depend on a live certificate that might rotate. They prove that
verify_chain_pin() anchors to OUR trust store (not a root the peer supplies) and records
the root fingerprint the receipt will carry.
"""
import datetime as dt
import ipaddress
import tempfile

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

import quantum_vuln_scanner as qs

HOST = "pin.example.test"
_NOW = dt.datetime.now(dt.timezone.utc)


def _name(cn):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])


def _ca(subject_cn, issuer_cert=None, issuer_key=None):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = _name(subject_cn)
    issuer = subject if issuer_cert is None else issuer_cert.subject
    signer = key if issuer_key is None else issuer_key
    ski = x509.SubjectKeyIdentifier.from_public_key(key.public_key())
    aki_src = key if issuer_key is None else issuer_key
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(_NOW - dt.timedelta(days=1))
        .not_valid_after(_NOW + dt.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=False, content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=True,
                crl_sign=True, encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(ski, critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(aki_src.public_key()),
            critical=False,
        )
    )
    cert = builder.sign(signer, hashes.SHA256())
    return cert, key


def _leaf(host, issuer_cert, issuer_key):
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(_name(host))
        .issuer_name(issuer_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(_NOW - dt.timedelta(days=1))
        .not_valid_after(_NOW + dt.timedelta(days=200))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key()),
            critical=False,
        )
        .sign(issuer_key, hashes.SHA256())
    )
    return cert, key


def _build_chain():
    root, root_key = _ca("Test Pin Root")
    inter, inter_key = _ca("Test Pin Intermediate", issuer_cert=root, issuer_key=root_key)
    leaf, _ = _leaf(HOST, inter, inter_key)
    return root, inter, leaf


def _cafile(*certs):
    f = tempfile.NamedTemporaryFile(suffix=".pem", delete=False)
    for c in certs:
        f.write(c.public_bytes(Encoding.PEM))
    f.flush()
    return f.name


def _reset_cache():
    qs._TRUST_ROOTS_CACHE = None


def test_pins_to_trusted_root_and_records_fingerprint():
    _reset_cache()
    root, inter, leaf = _build_chain()
    peer = [leaf.public_bytes(Encoding.DER), inter.public_bytes(Encoding.DER)]
    res = qs.verify_chain_pin(peer, HOST, cafile=_cafile(root))

    assert res["chain_pinned"] is True
    assert res["root_sha256"] == root.fingerprint(hashes.SHA256()).hex()
    # leaf -> intermediate -> anchoring root
    assert res["chain_sha256"][0] == leaf.fingerprint(hashes.SHA256()).hex()
    assert res["chain_sha256"][-1] == root.fingerprint(hashes.SHA256()).hex()
    assert len(res["chain_sha256"]) == 3
    # chain_der carries leaf + intermediate (NOT the root) for offline re-verification.
    import base64 as _b64
    carried = [x509.load_der_x509_certificate(_b64.b64decode(b)) for b in res["chain_der"]]
    assert [c.fingerprint(hashes.SHA256()).hex() for c in carried] == [
        leaf.fingerprint(hashes.SHA256()).hex(),
        inter.fingerprint(hashes.SHA256()).hex(),
    ]


def test_untrusted_root_is_not_pinned_even_if_peer_sends_it():
    _reset_cache()
    root, inter, leaf = _build_chain()
    other_root, _ = _ca("Some Other Root")
    # Peer sends the full chain INCLUDING its own root; our store trusts a different root.
    peer = [c.public_bytes(Encoding.DER) for c in (leaf, inter, root)]
    res = qs.verify_chain_pin(peer, HOST, cafile=_cafile(other_root))

    assert res["chain_pinned"] is False
    assert res["root_sha256"] is None
    # Fingerprints of what the peer sent are still recorded (evidence), just not pinned.
    assert res["chain_sha256"][0] == leaf.fingerprint(hashes.SHA256()).hex()
    # The self-signed root the peer attached is NEVER carried as evidence (only leaf + inter).
    assert len(res["chain_der"]) == 2
    import base64 as _b64
    carried = {x509.load_der_x509_certificate(_b64.b64decode(b)).fingerprint(hashes.SHA256()).hex()
               for b in res["chain_der"]}
    assert root.fingerprint(hashes.SHA256()).hex() not in carried


def test_missing_intermediate_cannot_pin():
    _reset_cache()
    root, inter, leaf = _build_chain()
    res = qs.verify_chain_pin([leaf.public_bytes(Encoding.DER)], HOST, cafile=_cafile(root))
    assert res["chain_pinned"] is False


def test_ip_host_skips_pinning_but_records_chain():
    _reset_cache()
    root, inter, leaf = _build_chain()
    peer = [leaf.public_bytes(Encoding.DER), inter.public_bytes(Encoding.DER)]
    res = qs.verify_chain_pin(peer, "203.0.113.7", cafile=_cafile(root))
    assert res["chain_pinned"] is False
    assert len(res["chain_sha256"]) == 2


def test_empty_chain_is_safe():
    _reset_cache()
    res = qs.verify_chain_pin([], HOST)
    assert res == {"chain_sha256": [], "root_sha256": None, "root_label": None,
                   "chain_pinned": False, "chain_der": [], "ca_keys": [],
                   "p256_ca_in_chain": None, "p256_ca_subjects": []}


import unittest


class ChainPinTests(unittest.TestCase):
    def test_pins_to_trusted_root_and_records_fingerprint(self):
        test_pins_to_trusted_root_and_records_fingerprint()

    def test_untrusted_root_is_not_pinned_even_if_peer_sends_it(self):
        test_untrusted_root_is_not_pinned_even_if_peer_sends_it()

    def test_missing_intermediate_cannot_pin(self):
        test_missing_intermediate_cannot_pin()

    def test_ip_host_skips_pinning_but_records_chain(self):
        test_ip_host_skips_pinning_but_records_chain()

    def test_empty_chain_is_safe(self):
        test_empty_chain_is_safe()
