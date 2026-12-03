"""Partial, signed CycloneDX evidence generated from an existing TLS observation."""
import hashlib
import json

import qrisk

EVENT = "scan.evidence_ready"


def encode(document):
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def build(scan_id, result, sign):
    # Reuse the full generator with a deliberately reduced input. No certificate, IP,
    # secondary endpoint, insight, or report fields belong in the public preview.
    kx = result.get("key_exchange") or {}
    tls = kx.get("version") or (result.get("certificate") or {}).get("negotiated_version")
    doc = qrisk.cbom({
        "domain": result["domain"], "port": result.get("port") or 443,
        "scanned_at": result.get("scanned_at"),
        "key_exchange": {"group": kx.get("group"), "version": tls, "pq": kx.get("pq")},
        "certificate": {},
    })
    doc["metadata"]["properties"] = [{"name": "qa:evidence-scope", "value": "public_preview"}]
    digest = hashlib.sha256(encode(doc)).hexdigest()
    proof = sign({
        "kind": "qa-scan-evidence-preview", "scan_id": scan_id, "domain": result["domain"],
        "measured_at": result.get("scanned_at"), "cbom_sha256": digest,
    })
    return doc, digest, proof
