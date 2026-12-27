"""Servers that accept ONLY post-quantum key exchange must be scanned, not called "not modern HTTPS".

The system OpenSSL (3.0) has no ML-KEM, so the certificate handshake has to fall back to a
PQ-capable client. These tests run it against a real local TLS 1.3 server limited to X25519MLKEM768.
"""
import datetime as dt
import os
import socket
import tempfile
import threading
import time
import unittest
from unittest import mock

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from OpenSSL import SSL, crypto

import i18n
import quantum_vuln_scanner as qs

HOST = "pq-only.example"


def make_cert(cn, issuer=None, issuer_key=None, ca=False, days=90):
    key = ec.generate_private_key(ec.SECP384R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = dt.datetime.now(dt.timezone.utc)
    signer = issuer_key or key
    builder = (
        x509.CertificateBuilder().subject_name(name).issuer_name(issuer.subject if issuer else name)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=100)).not_valid_after(now + dt.timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(signer.public_key()), critical=False)
    )
    if ca:
        builder = builder.add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
    else:
        builder = (builder.add_extension(x509.SubjectAlternativeName([x509.DNSName(cn)]), critical=False)
                   .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False))
    return builder.sign(signer, hashes.SHA384()), key


class PQOnlyServer:
    """Real TLS 1.3 server on 127.0.0.1 that refuses every classical group."""

    def __init__(self, cert, key):
        ctx = SSL.Context(SSL.TLS_SERVER_METHOD)
        ctx.set_min_proto_version(SSL.TLS1_3_VERSION)
        ctx.use_certificate(crypto.X509.from_cryptography(cert))
        ctx.use_privatekey(crypto.PKey.from_cryptography_key(key))
        assert SSL._lib.SSL_CTX_set1_curves_list(ctx._context, b"X25519MLKEM768") == 1
        self.ctx, self.listener = ctx, socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                raw, _ = self.listener.accept()
            except OSError:
                return
            raw.settimeout(None)
            conn = SSL.Connection(self.ctx, raw)
            conn.set_accept_state()
            try:
                conn.do_handshake()
                conn.shutdown()
            except SSL.Error:
                pass
            finally:
                raw.close()

    def close(self):
        self.listener.close()


class PQOnlyServerTest(unittest.TestCase):
    def setUp(self):
        self.ca, self.ca_key = make_cert("QA Test Root", ca=True)
        fd, self.cafile = tempfile.mkstemp(suffix=".pem")
        with os.fdopen(fd, "wb") as fh:
            fh.write(self.ca.public_bytes(serialization.Encoding.PEM))
        self.addCleanup(os.unlink, self.cafile)
        for patcher in (mock.patch.object(qs.certifi, "where", return_value=self.cafile),
                        mock.patch.object(qs, "_TRUST_ROOTS_CACHE", None)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def serve(self, cn=HOST, signed=True, days=90):
        cert, key = make_cert(cn, self.ca if signed else None, self.ca_key if signed else None, days=days)
        server = PQOnlyServer(cert, key)
        self.addCleanup(server.close)
        return server, cert

    def test_trusted_certificate_is_read_and_graded_a(self):
        server, cert = self.serve()
        info = qs.probe_certificate("127.0.0.1", HOST, 5, port=server.port)
        self.assertTrue(info["verified"], info["verify_error"])
        self.assertTrue(info["chain_valid"])
        self.assertTrue(info["hostname_match"])
        self.assertTrue(info["chain_pinned"])
        self.assertEqual(info["negotiated_version"], "TLSv1.3")
        self.assertTrue(info["negotiated_cipher"].startswith("TLS_"))
        self.assertEqual(info["key_algorithm"], qs.describe_certificate(cert)["key_algorithm"])
        kx = qs.probe_key_exchange("127.0.0.1", HOST, 5, port=server.port)
        self.assertEqual(kx["group"], "X25519MLKEM768")
        self.assertEqual(qs.assess(kx, info)["grade"], "A")

    def test_untrusted_certificate_still_fails(self):
        server, _ = self.serve(signed=False)
        info = qs.probe_certificate("127.0.0.1", HOST, 5, port=server.port)
        self.assertFalse(info["verified"])
        self.assertFalse(info["chain_valid"])
        self.assertTrue(info["hostname_match"])
        self.assertIn("self-signed", info["verify_error"])

    def test_expired_certificate_still_fails(self):
        server, _ = self.serve(days=-1)
        info = qs.probe_certificate("127.0.0.1", HOST, 5, port=server.port)
        self.assertFalse(info["verified"])
        self.assertIn("expired", info["verify_error"])

    def test_wrong_hostname_still_fails(self):
        server, _ = self.serve(cn="other.example")
        info = qs.probe_certificate("127.0.0.1", HOST, 5, port=server.port)
        self.assertFalse(info["verified"])
        self.assertTrue(info["chain_valid"])
        self.assertFalse(info["hostname_match"])
        self.assertIn("ostname mismatch", info["verify_error"])

    def test_silent_server_respects_the_deadline(self):
        listener = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(listener.close)
        started = time.monotonic()
        with self.assertRaises(OSError):
            qs._pq_ssl_handshake("127.0.0.1", HOST, 0.5, port=listener.getsockname()[1])
        self.assertLess(time.monotonic() - started, 3)

    def test_non_tls_server_is_still_a_tls_failure(self):
        listener = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(listener.close)

        def serve():
            while True:
                try:
                    raw, _ = listener.accept()
                except OSError:
                    return
                raw.recv(4096)
                raw.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n")
                raw.close()

        threading.Thread(target=serve, daemon=True).start()
        with self.assertRaises(qs.ScanError) as caught:
            qs.probe_certificate("127.0.0.1", HOST, 3, port=listener.getsockname()[1])
        self.assertEqual(caught.exception.code, "tls_failure")


class HonestMessageTest(unittest.TestCase):
    """If the certificate really cannot be read, never claim the server lacks modern HTTPS."""

    def fail_with(self, kx):
        error = qs.ScanError("tls_failure", "TLS handshake failed")
        with mock.patch.object(qs, "resolve_public_ips", return_value=["93.184.216.34"]), \
                mock.patch.object(qs, "probe_key_exchange", return_value=kx), \
                mock.patch.object(qs, "probe_certificate", side_effect=error):
            for call in (qs.scan, qs.scan_target):
                with self.assertRaises(qs.ScanError) as caught:
                    call("example.com")
                yield caught.exception.code

    def test_post_quantum_server_gets_its_own_code(self):
        self.assertEqual(list(self.fail_with({"pq": True, "version": "TLSv1.3"})), ["pq_certificate_unread"] * 2)

    def test_other_servers_keep_tls_failure(self):
        self.assertEqual(list(self.fail_with({"pq": False, "error": "closed"})), ["tls_failure"] * 2)

    def test_message_exists_in_every_language(self):
        source = open(i18n.__file__, encoding="utf-8").read()
        self.assertEqual(source.count('"pq_certificate_unread":'), source.count('"tls_failure":'))


if __name__ == "__main__":
    unittest.main()
