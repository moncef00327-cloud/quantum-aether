"""Unauthenticated, port-22 SSH capability probe for explicitly authorized hosts."""

import os
import socket
import struct
from datetime import datetime, timezone

import quantum_vuln_scanner

SSH_PORT = 22
CONNECT_TIMEOUT = 3.5
MAX_ENDPOINTS = 3
MAX_PACKET = 65536

PQ_KEX = frozenset({
    "mlkem768x25519-sha256",
    "sntrup761x25519-sha512",
    "sntrup761x25519-sha512@openssh.com",
})
PQ_HOST_KEYS = frozenset({
    "ssh-mldsa44-ed25519",
    "ssh-mldsa44-ed25519@openssh.com",
    "ssh-mldsa87-p384",
    "ssh-mldsa87-p384@openssh.com",
})


class ProbeError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _read_exact(sock, size):
    chunks = bytearray()
    while len(chunks) < size:
        data = sock.recv(size - len(chunks))
        if not data:
            raise ProbeError("incomplete_response")
        chunks.extend(data)
    return bytes(chunks)


def _ssh_string(value):
    return struct.pack(">I", len(value)) + value


def _name_list(names):
    return _ssh_string(",".join(names).encode("ascii"))


def _client_kexinit():
    kex = ["mlkem768x25519-sha256", "sntrup761x25519-sha512",
           "sntrup761x25519-sha512@openssh.com", "curve25519-sha256",
           "ecdh-sha2-nistp256", "diffie-hellman-group14-sha256"]
    host_keys = ["ssh-ed25519", "ecdsa-sha2-nistp256", "rsa-sha2-512", "rsa-sha2-256"]
    ciphers = ["chacha20-poly1305@openssh.com", "aes256-ctr", "aes128-ctr"]
    macs = ["hmac-sha2-256-etm@openssh.com", "hmac-sha2-256"]
    payload = (b"\x14" + os.urandom(16) + _name_list(kex) + _name_list(host_keys)
               + _name_list(ciphers) + _name_list(ciphers) + _name_list(macs) + _name_list(macs)
               + _name_list(["none"]) + _name_list(["none"]) + _name_list([]) + _name_list([])
               + b"\x00" + b"\x00\x00\x00\x00")
    padding_len = 8 - ((4 + 1 + len(payload)) % 8)
    if padding_len < 4:
        padding_len += 8
    body = bytes([padding_len]) + payload + os.urandom(padding_len)
    return struct.pack(">I", len(body)) + body


def _read_name_list(payload, offset):
    if offset + 4 > len(payload):
        raise ProbeError("invalid_kexinit")
    size = struct.unpack(">I", payload[offset:offset + 4])[0]
    offset += 4
    if size > 16384 or offset + size > len(payload):
        raise ProbeError("invalid_kexinit")
    raw = payload[offset:offset + size]
    try:
        names = [name for name in raw.decode("ascii").split(",") if name]
    except UnicodeDecodeError as exc:
        raise ProbeError("invalid_kexinit") from exc
    return names, offset + size


def _server_kexinit(payload):
    if not payload or payload[0] != 20 or len(payload) < 17:
        raise ProbeError("unexpected_response")
    offset = 17  # message number + 16-byte cookie
    fields = []
    for _ in range(10):
        names, offset = _read_name_list(payload, offset)
        fields.append(names)
    if offset + 5 > len(payload):
        raise ProbeError("invalid_kexinit")
    return fields[0], fields[1]


def _one_endpoint(host, ip):
    try:
        with socket.create_connection((ip, SSH_PORT), timeout=CONNECT_TIMEOUT) as sock:
            sock.settimeout(CONNECT_TIMEOUT)
            sock.sendall(b"SSH-2.0-QuantumAetherPQCProbe_1.0\r\n")
            banner = bytearray()
            first_line = None
            for _ in range(20):
                while b"\n" not in banner:
                    line = sock.recv(256)
                    if not line:
                        raise ProbeError("no_ssh_banner")
                    banner.extend(line)
                    if len(banner) > 8192:
                        raise ProbeError("invalid_banner")
                line, _, remaining = banner.partition(b"\n")
                first_line = bytes(line).rstrip(b"\r")
                banner = bytearray(remaining)
                if first_line.startswith(b"SSH-"):
                    break
            else:
                raise ProbeError("no_ssh_banner")
            try:
                server_banner = "".join(
                    char for char in first_line.decode("ascii", errors="replace") if char.isprintable()
                )[:200]
            except UnboundLocalError:
                raise ProbeError("no_ssh_banner") from None
            if not server_banner.startswith("SSH-2.0-"):
                raise ProbeError("unsupported_ssh_version")

            sock.sendall(_client_kexinit())
            packet_len = struct.unpack(">I", _read_exact(sock, 4))[0]
            if packet_len < 6 or packet_len > MAX_PACKET:
                raise ProbeError("invalid_kexinit")
            packet = _read_exact(sock, packet_len)
            padding_len = packet[0]
            if padding_len < 4 or padding_len + 1 >= len(packet):
                raise ProbeError("invalid_kexinit")
            payload = packet[1:len(packet) - padding_len]
            kex, host_keys = _server_kexinit(payload)
            return {
                "ip": ip,
                "banner": server_banner,
                "kex_algorithms": kex,
                "pq_kex_algorithms": [name for name in kex if name in PQ_KEX],
                "host_key_algorithms": host_keys,
                "pq_host_key_algorithms": [name for name in host_keys if name in PQ_HOST_KEYS],
            }
    except ProbeError:
        raise
    except (OSError, socket.timeout) as exc:
        raise ProbeError("connection_failed") from exc


def probe(raw_host):
    """Read SSH identification and KEXINIT only; never authenticates or completes a key exchange."""
    try:
        host = quantum_vuln_scanner.normalize_domain(raw_host)
        ips = quantum_vuln_scanner.resolve_public_ips(host)
    except quantum_vuln_scanner.ScanError as exc:
        raise ProbeError(exc.code) from exc

    observations = []
    failures = []
    for ip in ips[:MAX_ENDPOINTS]:
        try:
            observations.append(_one_endpoint(host, ip))
        except ProbeError as exc:
            failures.append(exc.code)
    if not observations:
        if failures and all(code == "connection_failed" for code in failures):
            raise ProbeError("connection_failed")
        raise ProbeError(failures[0] if failures else "connection_failed")
    return {
        "host": host,
        "port": SSH_PORT,
        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "observations": observations,
        "addresses_checked": len(observations) + len(failures),
        "addresses_failed": len(failures),
    }
