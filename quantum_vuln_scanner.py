# quantum_vuln_scanner.py
# فحص جاهزية خادم HTTPS لعصر الحوسبة الكمومية (Post-Quantum TLS readiness).
#
# يجري الفحص اتصالين عاديين بالمنفذ 443 كما يفعل أي متصفح:
#   1) ClientHello من TLS 1.3 يعرض تبادل المفاتيح الهجين X25519MLKEM768 (الذي تستخدمه
#      Chrome وFirefox)، ثم يقرأ ServerHello ليعرف المجموعة التي اختارها الخادم ويغلق الاتصال.
#   2) مصافحة TLS كاملة عبر وحدة ssl لقراءة الشهادة والتحقق منها.
# لا تُرسل أي بيانات تطبيق ولا تُجرَّب أي ثغرة.
#
# الاستخدام: python quantum_vuln_scanner.py example.com [--json]
import argparse
import base64
import concurrent.futures
import datetime as dt
import hashlib
import ipaddress
import json
import queue
import re
import secrets
import select
import socket
import ssl
import sys
import threading
import time
from urllib.parse import urlsplit

import certifi
from cryptography import x509
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import dsa, ec, ed448, ed25519, rsa, x25519
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.x509.oid import ExtensionOID, NameOID
from cryptography.x509.verification import DNSName, PolicyBuilder, Store

SCANNER_VERSION = "2.0"
# The grade ruleset this scanner's letter is computed under. Mirror of receipts.GRADE_RULE_VERSION
# (kept as a literal so the scanner stays stdlib-only); a test asserts the two never drift. Stamped
# into every scan result so a stored grade is forever readable under the rule that produced it.
GRADE_RULE_VERSION = "qa-grade-2"
PORT = 443
TIMEOUT = 8.0

X25519MLKEM768 = 0x11EC
X25519 = 0x001D
GROUP_NAMES = {
    0x0017: "secp256r1", 0x0018: "secp384r1", 0x0019: "secp521r1",
    0x001D: "x25519", 0x001E: "x448",
    0x0100: "ffdhe2048", 0x0101: "ffdhe3072", 0x0102: "ffdhe4096",
    0x0200: "MLKEM512", 0x0201: "MLKEM768", 0x0202: "MLKEM1024",
    0x11EB: "SecP256r1MLKEM768", 0x11EC: "X25519MLKEM768", 0x11ED: "SecP384r1MLKEM1024",
    0x6399: "X25519Kyber768Draft00",
}
PQ_GROUPS = {0x0200, 0x0201, 0x0202, 0x11EB, 0x11EC, 0x11ED, 0x6399}
TLS_VERSIONS = {0x0304: "TLSv1.3", 0x0303: "TLSv1.2", 0x0302: "TLSv1.1", 0x0301: "TLSv1.0", 0x0300: "SSLv3"}

CIPHER_NAMES = {
    0x1301: "TLS_AES_128_GCM_SHA256", 0x1302: "TLS_AES_256_GCM_SHA384",
    0x1303: "TLS_CHACHA20_POLY1305_SHA256",
    0xC02B: "ECDHE-ECDSA-AES128-GCM-SHA256", 0xC02F: "ECDHE-RSA-AES128-GCM-SHA256",
    0xC02C: "ECDHE-ECDSA-AES256-GCM-SHA384", 0xC030: "ECDHE-RSA-AES256-GCM-SHA384",
    0xCCA9: "ECDHE-ECDSA-CHACHA20-POLY1305", 0xCCA8: "ECDHE-RSA-CHACHA20-POLY1305",
    0xC013: "ECDHE-RSA-AES128-SHA", 0xC014: "ECDHE-RSA-AES256-SHA",
    0x009C: "AES128-GCM-SHA256", 0x009D: "AES256-GCM-SHA384",
    0x002F: "AES128-SHA", 0x0035: "AES256-SHA",
}
ECDHE_SUITES = {0xC02B, 0xC02F, 0xC02C, 0xC030, 0xCCA9, 0xCCA8, 0xC013, 0xC014}
RSA_KX_SUITES = {0x009C, 0x009D, 0x002F, 0x0035}
CIPHER_SUITES = [0x1301, 0x1302, 0x1303, *sorted(ECDHE_SUITES), *sorted(RSA_KX_SUITES)]
SIGNATURE_ALGORITHMS = [0x0403, 0x0804, 0x0401, 0x0503, 0x0805, 0x0501, 0x0806, 0x0601, 0x0807, 0x0808, 0x0201, 0x0203]

HRR_RANDOM = bytes.fromhex("CF21AD74E59A6111BE1D8C021E65B891C2A211167ABB8C5E079E09E2C8A8339C")
ALERTS = {
    0: "close_notify", 10: "unexpected_message", 20: "bad_record_mac", 40: "handshake_failure",
    42: "bad_certificate", 47: "illegal_parameter", 50: "decode_error", 70: "protocol_version",
    71: "insufficient_security", 80: "internal_error", 86: "inappropriate_fallback",
    109: "missing_extension", 110: "unsupported_extension", 112: "unrecognized_name",
    120: "no_application_protocol",
}
CLASSICAL_KEY_ALGORITHMS = ("RSA", "ECDSA", "Ed25519", "Ed448", "DSA")

_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


class ScanError(Exception):
    """خطأ يمنع الفحص: نطاق غير صالح، عنوان داخلي، تعذّر الاتصال..."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class TLSAlert(Exception):
    def __init__(self, description: int):
        super().__init__(f"TLS alert: {ALERTS.get(description, description)}")
        self.description = description


# ---------------------------------------------------------------- الإدخال والشبكة

_INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")


def normalize_domain(raw: str) -> str:
    if not isinstance(raw, str):
        raise ScanError("invalid_domain", "enter a domain name or an HTTP(S) URL")
    # Pasted input often carries invisible marks (RTL/LTR marks from Arabic text, zero-width spaces, BOM),
    # a no-break space, or wrapping quotes/brackets/trailing punctuation. Drop those at the edges only.
    value = _INVISIBLE.sub("", raw).replace("\u00a0", " ").strip().strip("\"'`<>()[]{},;").strip()
    if not value or len(value) > 4096 or "\\" in value or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value):
        raise ScanError("invalid_domain", "invalid domain name")
    try:
        parsed = urlsplit(value if "://" in value else "//" + value)
        if parsed.scheme not in ("", "http", "https") or parsed.username is not None or parsed.password is not None:
            raise ValueError("unsupported scheme or credentials")
        if parsed.port == 0:
            raise ValueError("invalid port")
        # A URL may be pasted, but this service always measures HTTPS on port 443.
        value = (parsed.hostname or "").lower().rstrip(".")
    except ValueError as exc:
        raise ScanError("invalid_domain", "enter a domain name or an HTTP(S) URL without credentials") from exc
    try:
        value = value.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ScanError("invalid_domain", "invalid domain name") from exc
    labels = value.split(".")
    if len(value) > 253 or len(labels) < 2 or not all(_LABEL.match(label) for label in labels):
        raise ScanError("invalid_domain", "invalid domain name")
    if labels[-1].isdigit():
        raise ScanError("invalid_domain", "enter a domain name, not an IP address")
    return value


MAX_ENDPOINTS = 6         # نفحص حتى هذا العدد من عناوين النطاق (IPv4 أولاً، مع عنوان IPv6 واحد على الأقل إن وُجد)
ENDPOINT_TIMEOUT = 5.0    # مهلة كل عنوان إضافي (تُفحص بالتوازي)


DNS_TIMEOUT = 8.0  # getaddrinfo has no timeout of its own; a hung resolver must not hold a web worker


def _getaddrinfo_with_deadline(host: str, timeout: float = DNS_TIMEOUT):
    """getaddrinfo in a daemon thread with a deadline. Returns the address list or raises the lookup error."""
    answer = queue.Queue(maxsize=1)

    def lookup():
        try:
            answer.put((True, socket.getaddrinfo(host, PORT, type=socket.SOCK_STREAM)))
        except Exception as exc:  # handed to the caller
            answer.put((False, exc))

    threading.Thread(target=lookup, name="dns-lookup", daemon=True).start()
    try:
        ok, value = answer.get(timeout=timeout)
    except queue.Empty:
        raise ScanError("dns_failure", f"DNS lookup for {host} timed out after {timeout:g}s") from None
    if not ok:
        raise value
    return value


def resolve_public_ips(host: str) -> list:
    """كل عناوين النطاق العامة بلا تكرار: IPv4 أولاً ثم IPv6، بحد MAX_ENDPOINTS ومع إبقاء عنوان IPv6 واحد."""
    try:
        infos = _getaddrinfo_with_deadline(host)
    except (socket.gaierror, UnicodeError) as exc:
        raise ScanError("dns_failure", f"could not resolve {host}") from exc
    ipv4, ipv6 = [], []
    for family, _, _, _, sockaddr in infos:
        ip = ipaddress.ip_address(sockaddr[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        # نرفض النطاق كله إذا أشار أي سجل إلى عنوان داخلي أو محجوز (حماية من SSRF).
        if not ip.is_global or ip.is_multicast:
            raise ScanError("private_address", f"{host} points to a non-public address")
        (ipv4 if ip.version == 4 else ipv6).append(str(ip))
    if not ipv4 and not ipv6:
        raise ScanError("dns_failure", f"no address for {host}")
    ipv4, ipv6 = list(dict.fromkeys(ipv4)), list(dict.fromkeys(ipv6))
    if ipv4 and ipv6:
        return ipv4[:MAX_ENDPOINTS - 1] + ipv6[:MAX_ENDPOINTS - len(ipv4[:MAX_ENDPOINTS - 1])]
    return (ipv4 or ipv6)[:MAX_ENDPOINTS]


def resolve_public_ip(host: str) -> str:
    return resolve_public_ips(host)[0]


def _connect(ip: str, timeout: float) -> socket.socket:
    try:
        return socket.create_connection((ip, PORT), timeout=timeout)
    except OSError as exc:
        raise ScanError("connect_failure", f"could not connect to port {PORT}: {exc}") from exc


def _connect_port(ip: str, port: int, timeout: float) -> socket.socket:
    if port == PORT:
        return _connect(ip, timeout)
    try:
        return socket.create_connection((ip, port), timeout=timeout)
    except OSError as exc:
        raise ScanError("connect_failure", f"could not connect to port {port}: {exc}") from exc


def _is_public_ip(ip_obj) -> bool:
    if ip_obj.version == 6 and ip_obj.ipv4_mapped:
        ip_obj = ip_obj.ipv4_mapped
    return bool(ip_obj.is_global and not ip_obj.is_multicast)


def resolve_public_target(host: str, port: int = PORT) -> tuple:
    """Resolve a public hostname or public IPv4/IPv6 literal, rejecting any private/reserved/multicast IP."""
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise ScanError("invalid_port", "port must be an integer between 1 and 65535")
    raw = str(host or "").strip().lower().rstrip(".")
    if not raw or any(ch in raw for ch in "/?#@\\") or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in raw):
        raise ScanError("invalid_domain", "invalid target host")
    try:
        ip_obj = ipaddress.ip_address(raw.strip("[]"))
    except ValueError:
        domain = normalize_domain(raw)
        ips = resolve_public_ips(domain)
        return domain, ips
    if not _is_public_ip(ip_obj):
        raise ScanError("private_address", f"{raw} is a non-public address")
    if ip_obj.version == 6 and ip_obj.ipv4_mapped:
        ip_obj = ip_obj.ipv4_mapped
    return str(ip_obj), [str(ip_obj)]


# ---------------------------------------------------------------- بناء ClientHello

def _u16(n: int) -> bytes:
    return n.to_bytes(2, "big")


def _vec8(data: bytes) -> bytes:
    return len(data).to_bytes(1, "big") + data


def _vec16(data: bytes) -> bytes:
    return _u16(len(data)) + data


def _ext(ext_type: int, data: bytes) -> bytes:
    return _u16(ext_type) + _vec16(data)


def mlkem_encapsulation_key(k: int = 3) -> bytes:
    """مفتاح تغليف ML-KEM صالح الصيغة لأي مستوى: k=2 (512) أو 3 (768) أو 4 (1024)."""
    coefficients = [secrets.randbelow(3329) for _ in range(256 * k)]
    packed = bytearray()
    for a, b in zip(coefficients[0::2], coefficients[1::2]):
        packed += bytes((a & 0xFF, (a >> 8) | ((b & 0x0F) << 4), b >> 4))
    return bytes(packed) + secrets.token_bytes(32)


def mlkem768_encapsulation_key() -> bytes:
    """مفتاح تغليف ML-KEM-768 صالح الصيغة (FIPS 203): 3x256 معاملاً < q مرمّزة 12 بت + بذرة 32 بايت.

    يكفي لكي يقبل الخادم ClientHello؛ الفحص يُغلق الاتصال بعد ServerHello ولا يحتاج المفتاح السري.
    """
    coefficients = [secrets.randbelow(3329) for _ in range(768)]
    packed = bytearray()
    for a, b in zip(coefficients[0::2], coefficients[1::2]):
        packed += bytes((a & 0xFF, (a >> 8) | ((b & 0x0F) << 4), b >> 4))
    return bytes(packed) + secrets.token_bytes(32)


def _ec_share(curve) -> bytes:
    return ec.generate_private_key(curve).public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def key_share_for(group: int) -> bytes:
    """حصة مفتاح صالحة الصيغة لمجموعة يطلبها الخادم في HelloRetryRequest (لا نحتاج المفتاح السري:
    الفحص يتوقف عند ServerHello). ترتيب الهجين حسب draft-ietf-tls-ecdhe-mlkem."""
    x25519_raw = lambda: x25519.X25519PrivateKey.generate().public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    factories = {
        X25519: x25519_raw,
        0x0017: lambda: _ec_share(ec.SECP256R1()),
        0x0018: lambda: _ec_share(ec.SECP384R1()),
        0x0019: lambda: _ec_share(ec.SECP521R1()),
        0x0200: lambda: mlkem_encapsulation_key(2),
        0x0201: lambda: mlkem_encapsulation_key(3),
        0x0202: lambda: mlkem_encapsulation_key(4),
        X25519MLKEM768: lambda: mlkem_encapsulation_key(3) + x25519_raw(),
        0x11EB: lambda: _ec_share(ec.SECP256R1()) + mlkem_encapsulation_key(3),
        0x11ED: lambda: _ec_share(ec.SECP384R1()) + mlkem_encapsulation_key(4),
    }
    if group not in factories:
        raise ValueError(f"cannot build a key share for group {group:#06x}")
    return factories[group]()


# طول حصة الخادم في ServerHello لكل مجموعة نعرضها (للتحقق من سلامة الرد)
SERVER_SHARE_LENGTHS = {
    X25519: 32, 0x0017: 65, 0x0018: 97, 0x0019: 133,
    0x0200: 768, 0x0201: 1088, 0x0202: 1568,
    X25519MLKEM768: 1120, 0x11EB: 65 + 1088, 0x11ED: 97 + 1568,
}


def build_client_hello(host: str, groups: list, key_shares: list, client_random: bytes = None,
                       session_id: bytes = None, cookie: bytes = None, record_version: int = 0x0301) -> bytes:
    extensions = b"".join([
        _ext(0x0000, _vec16(b"\x00" + _vec16(host.encode("ascii")))),  # server_name
        _ext(0x000A, _vec16(b"".join(_u16(g) for g in groups))),      # supported_groups
        _ext(0x000B, _vec8(b"\x00")),                                  # ec_point_formats
        _ext(0x000D, _vec16(b"".join(_u16(s) for s in SIGNATURE_ALGORITHMS))),
        _ext(0x0010, _vec16(_vec8(b"http/1.1"))),                      # ALPN
        _ext(0x0017, b""),                                             # extended_master_secret
        _ext(0x002B, _vec8(_u16(0x0304) + _u16(0x0303))),              # supported_versions
        _ext(0x002D, _vec8(b"\x01")),                                  # psk_key_exchange_modes
        _ext(0x002C, cookie) if cookie is not None else b"",          # cookie (echoed from HelloRetryRequest)
        _ext(0x0033, _vec16(b"".join(_u16(g) + _vec16(k) for g, k in key_shares))),
        _ext(0xFF01, b"\x00"),                                         # renegotiation_info
    ])
    body = (
        _u16(0x0303) + (client_random or secrets.token_bytes(32)) + _vec8(session_id or secrets.token_bytes(32))
        + _vec16(b"".join(_u16(c) for c in CIPHER_SUITES)) + _vec8(b"\x00") + _vec16(extensions)
    )
    handshake = b"\x01" + len(body).to_bytes(3, "big") + body
    # RFC 8446 5.1: 0x0301 is allowed on the first ClientHello; a retried one carries 0x0303.
    return b"\x16" + _u16(record_version) + _u16(len(handshake)) + handshake


# ---------------------------------------------------------------- قراءة رد الخادم

class _HandshakeReader:
    def __init__(self, sock, limit: int = 65536, timeout: float = TIMEOUT):
        self.sock = sock
        self.buffer = b""
        self.received = 0
        self.limit = limit
        self.deadline = time.monotonic() + timeout

    def _recv_exact(self, n: int) -> bytes:
        if n < 0 or self.received + n > self.limit:
            raise ValueError("response larger than expected")
        data = b""
        while len(data) < n:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('TLS probe deadline exceeded')
            if hasattr(self.sock, 'settimeout'):
                self.sock.settimeout(remaining)
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError("server closed the connection")
            data += chunk
        self.received += n
        if self.received > self.limit:
            raise ValueError("response larger than expected")
        return data

    def next_message(self):
        while True:
            if len(self.buffer) >= 4:
                length = int.from_bytes(self.buffer[1:4], "big")
                if length + 4 > self.limit:
                    raise ValueError("handshake larger than expected")
                if len(self.buffer) >= 4 + length:
                    msg_type, body = self.buffer[0], self.buffer[4:4 + length]
                    self.buffer = self.buffer[4 + length:]
                    return msg_type, body
            header = self._recv_exact(5)
            content_type, length = header[0], int.from_bytes(header[3:5], "big")
            payload = self._recv_exact(length)
            if content_type == 0x15:
                raise TLSAlert(payload[1] if len(payload) > 1 else 0)
            if content_type == 0x14:  # ChangeCipherSpec للتوافق
                continue
            if content_type != 0x16:
                raise ValueError(f"unexpected record type {content_type}")
            self.buffer += payload


def parse_server_hello(body: bytes) -> dict:
    if len(body) < 38:
        raise ValueError("truncated ServerHello")
    legacy_version = int.from_bytes(body[0:2], "big")
    random = body[2:34]
    if body[34] > 32:
        raise ValueError("invalid ServerHello session ID")
    pos = 35 + body[34]
    if pos + 3 > len(body):
        raise ValueError("truncated ServerHello cipher")
    cipher = int.from_bytes(body[pos:pos + 2], "big")
    if body[pos + 2] != 0:
        raise ValueError("unexpected TLS compression")
    pos += 3
    extensions = {}
    if pos < len(body):
        if pos + 2 > len(body):
            raise ValueError("truncated ServerHello extension length")
        end = pos + 2 + int.from_bytes(body[pos:pos + 2], "big")
        if end != len(body):
            raise ValueError("invalid ServerHello extension boundary")
        pos += 2
        while pos + 4 <= end:
            ext_type = int.from_bytes(body[pos:pos + 2], "big")
            ext_len = int.from_bytes(body[pos + 2:pos + 4], "big")
            if pos + 4 + ext_len > end or ext_type in extensions:
                raise ValueError("invalid or duplicate ServerHello extension")
            extensions[ext_type] = body[pos + 4:pos + 4 + ext_len]
            pos += 4 + ext_len
        if pos != end:
            raise ValueError("truncated ServerHello extension header")
    version = legacy_version
    if 0x002B in extensions:
        if len(extensions[0x002B]) != 2:
            raise ValueError("invalid supported_versions extension")
        version = int.from_bytes(extensions[0x002B][:2], "big")
    group = None
    if 0x0033 in extensions:
        share = extensions[0x0033]
        if random == HRR_RANDOM:
            if len(share) != 2 or version != 0x0304:
                raise ValueError("invalid HelloRetryRequest key share")
        elif len(share) < 5 or int.from_bytes(share[2:4], "big") != len(share) - 4:
            raise ValueError("truncated ServerHello key share")
        group = int.from_bytes(share[:2], "big")
        expected = SERVER_SHARE_LENGTHS.get(group)
        if random != HRR_RANDOM and expected is not None and len(share) - 4 != expected:
            raise ValueError("invalid key share length")
    return {"hrr": random == HRR_RANDOM, "version": version, "cipher": cipher, "group": group,
            "cookie": extensions.get(0x002C)}


def _tls12_named_group(reader: _HandshakeReader):
    for _ in range(8):
        msg_type, body = reader.next_message()
        if msg_type == 12:  # ServerKeyExchange
            if body[:1] == b"\x03":  # named_curve
                return int.from_bytes(body[1:3], "big")
            return None
        if msg_type == 14:  # ServerHelloDone
            return None
    return None


def read_server_response(sock, timeout=TIMEOUT) -> dict:
    reader = _HandshakeReader(sock, timeout=timeout)
    msg_type, body = reader.next_message()
    if msg_type != 2:
        raise ValueError(f"expected ServerHello, got handshake type {msg_type}")
    hello = parse_server_hello(body)
    if hello["version"] >= 0x0304 or hello["hrr"]:
        hello["kx"] = "TLS1.3"
    elif hello["cipher"] in ECDHE_SUITES:
        hello["kx"] = "ECDHE"
        hello["group"] = _tls12_named_group(reader)
    elif hello["cipher"] in RSA_KX_SUITES:
        hello["kx"] = "RSA"
    else:
        hello["kx"] = "unknown"
    return hello


# ---------------------------------------------------------------- المجسّات

PQ_OFFER = [X25519MLKEM768, X25519, 0x0017, 0x0018, 0x11EB, 0x11ED, 0x0201, 0x0202]
CLASSICAL_OFFER = [X25519, 0x0017, 0x0018]


def _hello_attempt(ip: str, host: str, offer_pq: bool, timeout: float, port: int = PORT) -> dict:
    x25519_public = x25519.X25519PrivateKey.generate().public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    if offer_pq:
        groups = PQ_OFFER
        shares = [(X25519MLKEM768, mlkem768_encapsulation_key() + x25519_public), (X25519, x25519_public)]
    else:
        groups = CLASSICAL_OFFER
        shares = [(X25519, x25519_public)]
    client_random, session_id = secrets.token_bytes(32), secrets.token_bytes(32)
    with _connect_port(ip, port, timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(build_client_hello(host, groups, shares, client_random, session_id))
        hello = read_server_response(sock, timeout=timeout)
        _check_offered(hello, groups)
        if not hello["hrr"]:
            return hello
        # HelloRetryRequest: the server named the group it wants. Answer once on the same connection,
        # as browsers do (RFC 8446 4.1.2): same random and session ID, one key share for that group,
        # the server's cookie echoed. If this fails, the result stays "retry requested" (undetermined).
        requested = hello["group"]
        if requested is None or requested in {g for g, _ in shares}:
            return hello
        try:
            retry = build_client_hello(host, groups, [(requested, key_share_for(requested))],
                                       client_random, session_id, hello.get("cookie"), record_version=0x0303)
            sock.sendall(retry)
            second = read_server_response(sock, timeout=timeout)
            _check_offered(second, groups)
            if second["hrr"] or second["group"] != requested or second["cipher"] != hello["cipher"]:
                raise ValueError("server answered the retried ClientHello inconsistently")
        except (TLSAlert, ConnectionError, ValueError, OSError) as exc:
            hello["retry_error"] = str(exc)
            return hello
        second["retried_for"] = requested
        return second


def _check_offered(hello: dict, groups: list) -> None:
    if hello['cipher'] not in CIPHER_SUITES or (hello['group'] is not None and hello['group'] not in groups):
        raise ValueError('server selected an unoffered TLS parameter')
    if hello['version'] not in (0x0303, 0x0304):
        raise ValueError('server selected an unoffered TLS version')


def _probe_pq_only(ip: str, host: str, timeout: float = 4.0, port: int = PORT):
    """Test if a TLS 1.3 server that chose a classical group actually supports PQ when no classical share is sent.

    Returns the negotiated PQ group name if the server accepts a PQ-only offer (meaning the server supports PQ
    but ranks classical groups ahead of it in server preference, causing real browsers to downgrade), else None.
    """
    pq_groups = [g for g in PQ_OFFER if g in PQ_GROUPS]
    x25519_public = x25519.X25519PrivateKey.generate().public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    shares = [(X25519MLKEM768, mlkem768_encapsulation_key() + x25519_public)]
    client_random, session_id = secrets.token_bytes(32), secrets.token_bytes(32)
    try:
        with _connect_port(ip, port, timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(build_client_hello(host, pq_groups, shares, client_random, session_id))
            hello = read_server_response(sock, timeout=timeout)
            _check_offered(hello, pq_groups)
            if hello["hrr"]:
                requested = hello["group"]
                if requested is None or requested not in PQ_GROUPS or requested in {g for g, _ in shares}:
                    return None
                retry = build_client_hello(host, pq_groups, [(requested, key_share_for(requested))],
                                           client_random, session_id, hello.get("cookie"), record_version=0x0303)
                sock.sendall(retry)
                hello = read_server_response(sock, timeout=timeout)
                _check_offered(hello, pq_groups)
            if hello["version"] == 0x0304 and not hello["hrr"] and hello["group"] in PQ_GROUPS:
                return GROUP_NAMES.get(hello["group"], hex(hello["group"]))
    except (TLSAlert, ConnectionError, TimeoutError, ValueError, OSError, ScanError):
        return None
    return None


def probe_key_exchange(ip: str, host: str, timeout: float = TIMEOUT, port: int = PORT) -> dict:
    result = {"pq_hello_ok": None, "pq_hello_error": None, "error": None}
    for offer_pq in (True, False):
        try:
            hello = _hello_attempt(ip, host, offer_pq, timeout, port=port)
        except ScanError as exc:
            if exc.code == "connect_failure":
                raise
            if offer_pq:
                result["pq_hello_ok"] = False
                result["pq_hello_error"] = str(exc)
                continue
            result["error"] = str(exc)
            return result
        except (TLSAlert, ConnectionError, ValueError, OSError) as exc:
            if offer_pq:
                result["pq_hello_ok"] = False
                result["pq_hello_error"] = str(exc)
                continue
            result["error"] = str(exc)
            return result
        if offer_pq:
            result["pq_hello_ok"] = True
        group = hello["group"]
        result.update({
            "version": TLS_VERSIONS.get(hello["version"], hex(hello["version"])),
            "cipher": CIPHER_NAMES.get(hello["cipher"], hex(hello["cipher"])),
            "group": GROUP_NAMES.get(group, hex(group)) if group is not None else None,
            "pq": group in PQ_GROUPS and not hello["hrr"],
            "hrr": hello["hrr"],
            "negotiation_observed": not hello["hrr"] and group is not None,
            "kx": hello["kx"],
        })
        if hello.get("retried_for") is not None:
            result["hello_retry"] = GROUP_NAMES.get(hello["retried_for"], hex(hello["retried_for"]))
        if hello.get("retry_error"):
            result["hello_retry_error"] = hello["retry_error"]
        if (offer_pq and result["version"] == "TLSv1.3" and not result["pq"]
                and not result["hrr"] and hello.get("retried_for") is None):
            pq_alt = _probe_pq_only(ip, host, min(timeout, 4.0), port=port)
            if pq_alt:
                result["pq_supported_not_preferred"] = True
                result["pq_supported_group"] = pq_alt
        return result
    return result


LEGACY_CIPHER_SUITES = [0xC014, 0xC013, 0xC00A, 0xC009, 0x0035, 0x002F, 0x000A]


def build_legacy_client_hello(host: str, version: int = 0x0302) -> bytes:
    """Build a minimal TLS 1.1/1.0 ClientHello (no supported_versions) to test legacy TLS acceptance."""
    sni_ext = b""
    try:
        ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        sni_ext = _ext(0x0000, _vec16(b"\x00" + _vec16(host.encode("ascii"))))
    extensions = b"".join([
        sni_ext,
        _ext(0x000A, _vec16(_u16(0x0017) + _u16(0x0018))),
        _ext(0x000B, _vec8(b"\x00")),
        _ext(0xFF01, b"\x00"),
    ])
    body = (
        _u16(version) + secrets.token_bytes(32) + b"\x00"
        + _vec16(b"".join(_u16(c) for c in LEGACY_CIPHER_SUITES)) + _vec8(b"\x00") + _vec16(extensions)
    )
    handshake = b"\x01" + len(body).to_bytes(3, "big") + body
    return b"\x16" + _u16(0x0301) + _u16(len(handshake)) + handshake


def probe_legacy_tls(ip: str, host: str, timeout: float = 3.0, port: int = PORT) -> bool:
    """Return True if the server accepts TLS 1.1 or TLS 1.0 (or SSLv3), False otherwise."""
    for legacy_ver in (0x0302, 0x0301):
        try:
            with _connect_port(ip, port, timeout) as sock:
                sock.settimeout(timeout)
                sock.sendall(build_legacy_client_hello(host, version=legacy_ver))
                reader = _HandshakeReader(sock, timeout=timeout)
                msg_type, body = reader.next_message()
                if msg_type == 2 and len(body) >= 38:
                    hello = parse_server_hello(body)
                    if hello["version"] in (0x0300, 0x0301, 0x0302):
                        return True
        except (TLSAlert, ConnectionError, TimeoutError, ValueError, OSError, ScanError):
            continue
    return False


def _name_attr(name: x509.Name, oid) -> str:
    values = name.get_attributes_for_oid(oid)
    return str(values[0].value) if values else ""


def _dns_matches(pattern: str, host: str) -> bool:
    p = pattern.strip().lower().rstrip(".")
    h = host.strip().lower().rstrip(".")
    if not p or not h:
        return False
    if p == h:
        return True
    if p.startswith("*.") and p.count("*") == 1:
        suffix = p[2:]
        if "." in suffix and h.endswith("." + suffix):
            left = h[:-(len(suffix) + 1)]
            return bool(left) and "." not in left
    return False


def _cert_matches_host(cert: x509.Certificate, host: str) -> bool:
    h = host.strip().lower().rstrip(".").strip("[]")
    try:
        target_ip = ipaddress.ip_address(h)
    except ValueError:
        target_ip = None
    try:
        sans = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value
        if target_ip is not None:
            return any(ip == target_ip for ip in sans.get_values_for_type(x509.IPAddress))
        dns_names = sans.get_values_for_type(x509.DNSName)
        if dns_names:
            return any(_dns_matches(name, h) for name in dns_names)
    except x509.ExtensionNotFound:
        pass
    if target_ip is not None:
        return False
    cn = _name_attr(cert.subject, NameOID.COMMON_NAME)
    return _dns_matches(cn, h) if cn else False


def describe_certificate(cert: x509.Certificate) -> dict:
    try:
        key = cert.public_key()
    except (UnsupportedAlgorithm, ValueError):
        key = None
    if isinstance(key, rsa.RSAPublicKey):
        algorithm, bits = "RSA", key.key_size
    elif isinstance(key, ec.EllipticCurvePublicKey):
        algorithm, bits = "ECDSA", key.curve.key_size
    elif isinstance(key, ed25519.Ed25519PublicKey):
        algorithm, bits = "Ed25519", 256
    elif isinstance(key, ed448.Ed448PublicKey):
        algorithm, bits = "Ed448", 456
    elif isinstance(key, dsa.DSAPublicKey):
        algorithm, bits = "DSA", key.key_size
    else:
        algorithm, bits = "unknown", None
    signature_oid = cert.signature_algorithm_oid
    not_after = cert.not_valid_after_utc
    try:
        sans = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value
        dns_names = sans.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        dns_names = []
    leaf_sha256 = cert.fingerprint(hashes.SHA256()).hex()
    spki_sha256 = None
    if key is not None:
        try:
            spki_der = key.public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
            spki_sha256 = hashlib.sha256(spki_der).hexdigest()
        except Exception:
            spki_sha256 = None
    return {
        "key_algorithm": algorithm,
        "key_bits": bits,
        "curve": key.curve.name if isinstance(key, ec.EllipticCurvePublicKey) else None,
        "signature_algorithm": getattr(signature_oid, "_name", signature_oid.dotted_string),
        "subject": _name_attr(cert.subject, NameOID.COMMON_NAME),
        "issuer": _name_attr(cert.issuer, NameOID.ORGANIZATION_NAME) or _name_attr(cert.issuer, NameOID.COMMON_NAME),
        "not_after": not_after.isoformat(),
        "days_left": (not_after - dt.datetime.now(dt.timezone.utc)).days,
        "san_count": len(dns_names),
        "sans": dns_names[:10],
        "leaf_sha256": leaf_sha256,
        "spki_sha256": spki_sha256,
    }


_TRUST_ROOTS_CACHE: list | None = None


def _trust_roots(cafile: str) -> list:
    """Parse the pinned trust store (certifi Mozilla roots) once, cached."""
    global _TRUST_ROOTS_CACHE
    if _TRUST_ROOTS_CACHE is not None:
        return _TRUST_ROOTS_CACHE
    roots = []
    try:
        data = open(cafile, "rb").read()
    except OSError:
        _TRUST_ROOTS_CACHE = []
        return _TRUST_ROOTS_CACHE
    for block in data.split(b"-----END CERTIFICATE-----"):
        block = block.strip()
        if b"BEGIN CERTIFICATE" in block:
            try:
                roots.append(x509.load_pem_x509_certificate(block + b"\n-----END CERTIFICATE-----\n"))
            except Exception:
                continue
    _TRUST_ROOTS_CACHE = roots
    return _TRUST_ROOTS_CACHE


def _peer_chain_ders(tls, leaf_der) -> list:
    """Best-effort peer-sent chain (leaf + intermediates) as DER bytes. Never raises.

    Python 3.12 has no public get_verified_chain(); the server-sent chain is read via the
    private _sslobj.get_unverified_chain() (available since 3.10). We pin the root ourselves
    in verify_chain_pin(), so we never rely on a root the peer might supply.
    """
    try:
        sslobj = getattr(tls, "_sslobj", None)
        certs = sslobj.get_unverified_chain() if sslobj is not None else None
        if not certs:
            return [leaf_der] if leaf_der else []
        out = []
        for c in certs:
            b = c.public_bytes()
            if isinstance(b, str):
                b = ssl.PEM_cert_to_DER_cert(b)
            out.append(b)
        return out or ([leaf_der] if leaf_der else [])
    except Exception:
        return [leaf_der] if leaf_der else []


def _inspect_ca_keys(chain_certs: list) -> dict:
    """Inspect CA certificates in chain (intermediates + root) for ECDSA P-256 (secp256r1) keys."""
    ca_keys = []
    p256_subjects = []
    for c in chain_certs[1:]:
        subject = (
            _name_attr(c.subject, NameOID.COMMON_NAME)
            or _name_attr(c.subject, NameOID.ORGANIZATION_NAME)
            or "?"
        )
        role = "root_ca" if c.subject == c.issuer else "intermediate_ca"
        try:
            pk = c.public_key()
        except Exception:
            ca_keys.append({"role": role, "subject": subject, "algorithm": "unknown", "curve": None, "bits": None})
            continue
        if isinstance(pk, ec.EllipticCurvePublicKey):
            curve = pk.curve.name
            ca_keys.append({"role": role, "subject": subject, "algorithm": "ECDSA", "curve": curve, "bits": pk.key_size})
            if curve in ("secp256r1", "prime256v1"):
                p256_subjects.append(subject)
        elif isinstance(pk, rsa.RSAPublicKey):
            ca_keys.append({"role": role, "subject": subject, "algorithm": "RSA", "curve": None, "bits": pk.key_size})
        else:
            ca_keys.append({"role": role, "subject": subject, "algorithm": type(pk).__name__, "curve": None, "bits": getattr(pk, "key_size", None)})
    return {
        "ca_keys": ca_keys,
        "p256_ca_in_chain": bool(p256_subjects),
        "p256_ca_subjects": p256_subjects,
    }


def verify_chain_pin(peer_chain_ders: list, host: str, *, cafile: str | None = None) -> dict:
    """Independently rebuild and verify the peer-sent chain to a PINNED trust root.

    Does not trust any root the peer supplies: the anchor must come from our own trust store.
    Returns chain_sha256 (leaf..anchor when pinned, else what the peer sent), root_sha256,
    root_label, chain_pinned, and chain_der (base64 DER of the peer-sent leaf + intermediates,
    with any self-signed root the peer attached dropped — the receipt carries these so a verifier
    can rebuild and re-pin offline against ITS OWN roots, never a root we shipped).
    Never raises; a verification failure yields chain_pinned False.
    """
    result = {
        "chain_sha256": [], "root_sha256": None, "root_label": None,
        "chain_pinned": False, "chain_der": [],
        "ca_keys": [], "p256_ca_in_chain": None, "p256_ca_subjects": [],
    }
    if not peer_chain_ders:
        return result
    try:
        certs = [x509.load_der_x509_certificate(d) for d in peer_chain_ders]
    except Exception:
        return result
    result["chain_sha256"] = [c.fingerprint(hashes.SHA256()).hex() for c in certs]
    result.update(_inspect_ca_keys(certs))
    # Carry leaf + intermediates for durable offline re-verification; drop any self-signed
    # (root) cert the peer attached so it is never mistaken for trusted evidence.
    result["chain_der"] = [
        base64.b64encode(d).decode("ascii")
        for c, d in zip(certs, peer_chain_ders)
        if c.subject != c.issuer
    ]
    # Root pinning only makes sense for a DNS host (not a bare IP literal).
    try:
        ipaddress.ip_address(host.strip("[]"))
        return result
    except ValueError:
        pass
    try:
        store = Store(_trust_roots(cafile or certifi.where()))
        verifier = PolicyBuilder().store(store).build_server_verifier(DNSName(host))
        built = verifier.verify(certs[0], certs[1:])
        anchor = built[-1]
        result["chain_sha256"] = [c.fingerprint(hashes.SHA256()).hex() for c in built]
        result["root_sha256"] = anchor.fingerprint(hashes.SHA256()).hex()
        result["root_label"] = (
            _name_attr(anchor.subject, NameOID.COMMON_NAME)
            or _name_attr(anchor.subject, NameOID.ORGANIZATION_NAME)
        )
        result["chain_pinned"] = True
        result.update(_inspect_ca_keys(built))
    except Exception:
        pass
    return result


def _ssl_handshake(ip: str, host: str, context: ssl.SSLContext, timeout: float, port: int = PORT):
    with _connect_port(ip, port, timeout) as raw:
        with context.wrap_socket(raw, server_hostname=host) as tls:
            leaf_der = tls.getpeercert(binary_form=True)
            return leaf_der, tls.version(), tls.cipher(), _peer_chain_ders(tls, leaf_der)


def _pq_ssl_handshake(ip: str, host: str, timeout: float, port: int = PORT) -> dict:
    """Certificate handshake for servers that accept only post-quantum key exchange.

    The system OpenSSL behind the ssl module may have no ML-KEM, so such servers refuse it. pyOpenSSL uses the
    OpenSSL bundled with cryptography, which offers X25519MLKEM768. Trust is checked against the same certifi
    roots; the first verification error is reported, never ignored. One deadline covers the whole handshake.
    """
    from OpenSSL import SSL

    errors = []

    def record(_conn, _cert, errnum, _depth, ok):
        if not ok:
            errors.append(errnum)
        return True  # finish the handshake so that the certificate can be described

    context = SSL.Context(SSL.TLS_CLIENT_METHOD)
    context.set_min_proto_version(SSL.TLS1_3_VERSION)
    context.load_verify_locations(certifi.where())
    context.set_verify(SSL.VERIFY_PEER, record)
    deadline = time.monotonic() + timeout
    with _connect_port(ip, port, timeout) as raw:
        raw.setblocking(False)
        conn = SSL.Connection(context, raw)
        try:
            ipaddress.ip_address(host)
        except ValueError:
            conn.set_tlsext_host_name(host.encode("ascii"))
        conn.set_connect_state()
        while True:
            try:
                conn.do_handshake()
                break
            except (SSL.WantReadError, SSL.WantWriteError) as want:
                left = deadline - time.monotonic()
                reading = isinstance(want, SSL.WantReadError)
                ready = left > 0 and select.select([raw] if reading else [], [] if reading else [raw], [], left)
                if not ready or not (ready[0] or ready[1]):
                    raise TimeoutError("post-quantum TLS handshake timed out") from None
            except SSL.Error as exc:
                raise OSError(f"post-quantum TLS handshake failed: {exc}") from exc
        chain = [c.to_cryptography().public_bytes(Encoding.DER) for c in conn.get_peer_cert_chain() or []]
        if not chain:
            raise OSError("the server sent no certificate")
        return {
            "chain": chain,
            "version": conn.get_protocol_version_name(),
            "cipher": (conn.get_cipher_name(),),
            "verify_error": (SSL._ffi.string(SSL._lib.X509_verify_cert_error_string(errors[0])).decode() if errors else None),
        }


def _pq_certificate(ip: str, host: str, timeout: float, port: int = PORT) -> tuple:
    """Same outcome fields as the ssl-module path in probe_certificate, read over a post-quantum handshake."""
    seen = _pq_ssl_handshake(ip, host, timeout, port=port)
    der = seen["chain"][0]
    info = {"verified": True, "verify_error": None, "chain_valid": True, "hostname_match": True}
    if seen["verify_error"]:
        info.update(verified=False, verify_error=seen["verify_error"], chain_valid=False, hostname_match=None)
    elif not _cert_matches_host(x509.load_der_x509_certificate(der), host):
        info.update(verified=False, hostname_match=False,
                    verify_error=f"Hostname mismatch, certificate is not valid for '{host}'.")
    return info, der, seen["version"], seen["cipher"], seen["chain"]


def probe_certificate(ip: str, host: str, timeout: float = TIMEOUT, port: int = PORT) -> dict:
    info = {"verified": True, "verify_error": None, "chain_valid": True, "hostname_match": True}
    cert_obj = None
    peer_chain: list = []
    try:
        try:
            # certifi: نفس جذور Mozilla على Windows وLinux، فلا تختلف النتيجة باختلاف الجهاز.
            verified = ssl.create_default_context(cafile=certifi.where())
            der, version, cipher, peer_chain = _ssl_handshake(ip, host, verified, timeout, port=port)
        except ssl.SSLCertVerificationError as exc:
            msg = exc.verify_message or str(exc)
            info.update(verified=False, verify_error=msg)
            verify_code = getattr(exc, "verify_code", None)
            is_hostname_err = (verify_code == 62) or ("hostname mismatch" in msg.lower()) or ("ip address mismatch" in msg.lower())
            if is_hostname_err:
                try:
                    no_host = ssl.create_default_context(cafile=certifi.where())
                    no_host.check_hostname = False
                    der, version, cipher, peer_chain = _ssl_handshake(ip, host, no_host, timeout, port=port)
                    info.update(chain_valid=True, hostname_match=False)
                except ssl.SSLCertVerificationError:
                    unverified = ssl.create_default_context()
                    unverified.check_hostname = False
                    unverified.verify_mode = ssl.CERT_NONE
                    der, version, cipher, peer_chain = _ssl_handshake(ip, host, unverified, timeout, port=port)
                    info.update(chain_valid=False, hostname_match=False)
            else:
                unverified = ssl.create_default_context()
                unverified.check_hostname = False
                unverified.verify_mode = ssl.CERT_NONE
                der, version, cipher, peer_chain = _ssl_handshake(ip, host, unverified, timeout, port=port)
                info["chain_valid"] = False
                info["hostname_match"] = None
    except (ssl.SSLError, OSError) as exc:
        if isinstance(exc, TimeoutError):
            raise ScanError("tls_failure", f"TLS handshake failed: {exc}") from exc
        # Refused, not slow: the server may accept only post-quantum groups the system OpenSSL cannot offer.
        try:
            info, der, version, cipher, peer_chain = _pq_certificate(ip, host, timeout, port=port)
        except (ImportError, OSError, ValueError, ScanError):
            raise ScanError("tls_failure", f"TLS handshake failed: {exc}") from exc
    try:
        cert_obj = x509.load_der_x509_certificate(der)
        info.update(describe_certificate(cert_obj))
    except (ValueError, UnsupportedAlgorithm) as exc:
        raise ScanError('tls_failure', 'could not parse the server certificate') from exc
    # Independent, pinned chain verification (does not trust the issuer-asserted chain_valid).
    info.update(verify_chain_pin(peer_chain, host))
    if info["hostname_match"] is None and cert_obj is not None:
        info["hostname_match"] = _cert_matches_host(cert_obj, host)
    info["negotiated_version"] = version
    info["negotiated_cipher"] = cipher[0] if cipher else None
    return info


def _certificate_for(kx: dict, ip: str, host: str, timeout: float, port: int) -> dict:
    """probe_certificate, but a server that just answered with post-quantum key exchange is never called outdated."""
    try:
        return probe_certificate(ip, host, timeout) if port == PORT else probe_certificate(ip, host, timeout, port=port)
    except ScanError as exc:
        if exc.code == "tls_failure" and kx.get("pq"):
            raise ScanError("pq_certificate_unread", "the server answered with post-quantum key exchange, "
                            "but its certificate could not be read, so no grade was given") from exc
        raise


# ---------------------------------------------------------------- التقييم

def assess(kx: dict, cert: dict) -> dict:
    findings = []

    def add(code, status, **params):
        findings.append({"code": code, "status": status, "params": params})

    version = kx.get("version") or cert.get("negotiated_version")
    if kx.get("error"):
        add("KX_PROBE_FAILED", "warning", error=kx["error"])
    elif kx.get("hrr"):
        add("KX_RETRY_REQUESTED", "warning", group=kx.get("group") or "?")
    elif kx.get("pq"):
        add("KX_PQ_HYBRID", "ok", group=kx.get("group") or "?")
    elif version == "TLSv1.3":
        add("KX_CLASSICAL", "warning", group=kx.get("group") or "?")
        if kx.get("pq_supported_not_preferred") and kx.get("pq_supported_group"):
            add("KX_PQ_SUPPORTED_NOT_PREFERRED", "warning",
                group=kx.get("group") or "?", pq_group=kx["pq_supported_group"])
    elif version == "TLSv1.2":
        add("TLS12_ONLY", "warning")
        if kx.get("kx") == "RSA":
            add("KX_RSA_STATIC", "critical")
        else:
            add("KX_CLASSICAL", "warning", group=kx.get("group") or "ECDHE")
    else:
        add("TLS_LEGACY", "critical", version=version or "?")
    if kx.get("pq_hello_ok") is False and not kx.get("error"):
        add("KX_PQ_HELLO_REJECTED", "warning", error=kx.get("pq_hello_error") or "")

    if not cert.get("verified"):
        add("CERT_INVALID", "critical", error=cert.get("verify_error") or "")
    elif cert.get("days_left") is not None and cert["days_left"] < 14:
        add("CERT_EXPIRING", "warning", days=cert["days_left"])
    if cert.get("p256_ca_in_chain"):
        cas = ", ".join(cert.get("p256_ca_subjects") or []) or "P-256 CA"
        add("CA_P256_CHROME_2027", "warning", ca=cas)
    algorithm, bits = cert.get("key_algorithm"), cert.get("key_bits")
    if algorithm == "RSA" and bits and bits < 2048:
        add("CERT_WEAK_RSA", "critical", bits=bits)
    if algorithm in CLASSICAL_KEY_ALGORITHMS:
        add("CERT_SHOR_VULNERABLE", "info", algorithm=f"{algorithm}-{bits}" if bits else algorithm)
    elif algorithm == "unknown":
        add("CERT_UNKNOWN_ALGORITHM", "info")

    if any(f["status"] == "critical" for f in findings):
        grade = "F"
    elif kx.get("pq") and not kx.get("hrr") and not kx.get("error") and version == "TLSv1.3":
        # qa-grade-2: A is today's ceiling; A+ requires a post-quantum (ML-DSA) certificate,
        # which public CAs do not issue yet. Letter depends only on key exchange and auth.
        sig = str(cert.get("signature_algorithm") or "").lower()
        pq_cert = any(p in sig for p in ("ml-dsa", "mldsa", "slh-dsa", "slhdsa", "falcon", "fn-dsa"))
        grade = "A+" if pq_cert else "A"
    elif version in ("TLSv1.3", "TLSv1.2"):
        # qa-grade-2: classical key exchange with a valid certificate is one row (B);
        # TLS 1.2 appears as a separate TLS12_ONLY warning finding, not a letter downgrade.
        grade = "B"
    else:
        grade = "F"
    return {"grade": grade, "grade_version": GRADE_RULE_VERSION, "findings": findings}


def _endpoint(ip: str, kx: dict) -> dict:
    return {"ip": ip, "family": ipaddress.ip_address(ip).version, "group": kx.get("group"), "pq": kx.get("pq"),
            "version": kx.get("version"), "error": kx.get("error"),
            "undetermined": bool(kx.get("hrr") or kx.get("error"))}


def endpoint_summary(endpoints: list) -> dict:
    """pq/classical تُحسب للعناوين ذات النتيجة الحاسمة فقط؛ mixed = عناوين تختلف في دعم التبادل المقاوم للكم."""
    decided = [e for e in endpoints if not e["undetermined"]]
    pq = sum(1 for e in decided if e["pq"])
    classical = len(decided) - pq
    return {"total": len(endpoints), "pq": pq, "classical": classical,
            "failed": sum(1 for e in endpoints if e["error"]),
            "undetermined": sum(1 for e in endpoints if e["undetermined"] and not e["error"]),
            "mixed": pq > 0 and classical > 0}


def probe_endpoints(ips: list, host: str, primary_ip: str, primary_kx: dict, timeout: float = ENDPOINT_TIMEOUT) -> list:
    """تبادل المفاتيح على كل عنوان إضافي بالتوازي؛ فشل عنوان لا يُفشل الفحص كله."""
    others = [ip for ip in ips if ip != primary_ip]

    def one(ip):
        try:
            return _endpoint(ip, probe_key_exchange(ip, host, timeout))
        except Exception as exc:  # any failure on an extra address is an observation, not a scan error
            return _endpoint(ip, {"error": str(exc) or type(exc).__name__})

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(others))) as pool:
        extra = list(pool.map(one, others)) if others else []
    return [_endpoint(primary_ip, primary_kx)] + extra


def scan(raw_domain: str, timeout: float = TIMEOUT, all_endpoints: bool = False,
         port: int = PORT, check_legacy: bool = False) -> dict:
    """all_endpoints=False (المتتبّع الأسبوعي): عنوان واحد كما كان. True (الموقع والمراقبة): كل عناوين النطاق."""
    domain = normalize_domain(raw_domain)
    ips = resolve_public_ips(domain)
    ip = ips[0]
    kx = probe_key_exchange(ip, domain, timeout) if port == PORT else probe_key_exchange(ip, domain, timeout, port=port)
    cert = _certificate_for(kx, ip, domain, timeout, port)
    legacy = probe_legacy_tls(ip, domain, timeout=min(timeout, 3.0), port=port) if check_legacy else None
    result = {
        "domain": domain,
        "ip": ip,
        "port": port,
        "scanned_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "scanner_version": SCANNER_VERSION,
        "key_exchange": kx,
        "certificate": cert,
        "legacy_tls_enabled": legacy,
        "client_offered_groups": [GROUP_NAMES.get(g, hex(g)) for g in PQ_OFFER],
        **assess(kx, cert),
    }
    if all_endpoints:
        endpoints = probe_endpoints(ips, domain, ip, kx, min(timeout, ENDPOINT_TIMEOUT))
        summary = endpoint_summary(endpoints)
        result["endpoints"], result["endpoint_summary"] = endpoints, summary
        if summary["mixed"]:
            majority_pq = bool(kx.get("pq"))
            odd = [e["ip"] for e in endpoints if not e["undetermined"] and bool(e["pq"]) != majority_pq]
            result["findings"].append({"code": "ENDPOINTS_MIXED", "status": "warning",
                                       "params": {"pq": summary["pq"], "total": summary["total"], "ips": ", ".join(odd)}})
    return result


def scan_target(host: str, port: int = PORT, timeout: float = TIMEOUT) -> dict:
    """Scan a public host (domain or public IP) on a specified port for v1 signed receipts."""
    target_host, ips = resolve_public_target(host, port)
    ip = ips[0]
    kx = probe_key_exchange(ip, target_host, timeout) if port == PORT else probe_key_exchange(ip, target_host, timeout, port=port)
    cert = _certificate_for(kx, ip, target_host, timeout, port)
    legacy = probe_legacy_tls(ip, target_host, timeout=min(timeout, 3.0), port=port)
    return {
        "domain": target_host,
        "ip": ip,
        "port": port,
        "scanned_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "scanner_version": SCANNER_VERSION,
        "key_exchange": kx,
        "certificate": cert,
        "legacy_tls_enabled": legacy,
        "client_offered_groups": [GROUP_NAMES.get(g, hex(g)) for g in PQ_OFFER],
        **assess(kx, cert),
    }


def scan_full(raw_domain: str, timeout: float = TIMEOUT) -> dict:
    """فحص كل العناوين: للموقع والمراقبة والتقرير المدفوع."""
    return scan(raw_domain, timeout, all_endpoints=True, check_legacy=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Post-quantum TLS readiness scan")
    parser.add_argument("domain")
    parser.add_argument("--json", action="store_true", help="print the full result as JSON")
    args = parser.parse_args(argv)
    try:
        result = scan_full(args.domain)
    except ScanError as exc:
        print(f"[{exc.code}] {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    kx, cert = result["key_exchange"], result["certificate"]
    print(f"Host: {result['domain']} ({result['ip']})")
    print(f"  Grade: {result['grade']}")
    print(f"  TLS: {kx.get('version') or cert.get('negotiated_version')}, key exchange: {kx.get('group')}"
          f"{' (post-quantum hybrid)' if kx.get('pq') else ''}")
    print(f"  Certificate: {cert['key_algorithm']}-{cert['key_bits']}, {cert['signature_algorithm']},"
          f" expires in {cert['days_left']} days, verified={cert['verified']}")
    for e in result.get("endpoints", ()):
        state = "no answer" if e["error"] else ("undetermined" if e["undetermined"] else (e["group"] or "?"))
        print(f"  Address {e['ip']}: {state}{' (post-quantum)' if e['pq'] and not e['undetermined'] else ''}")
    for finding in result["findings"]:
        print(f"  [{finding['status'].upper()}] {finding['code']} {finding['params'] or ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
