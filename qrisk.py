# qrisk.py — درجة التعرّض الكمّي (0–100) وملف CBOM بصيغة CycloneDX 1.6 من نتيجة فحص TLS واحدة.
# 2026-11-21. الدرجة شفافة: كل نقطة لها بند ظاهر وسبب، والمعادلة منشورة في FORMULA_VERSION.
# تُبنى فقط على ما قاسه الفحص فعلاً (لا تخمين عن البرمجيات أو البيانات). ملاحظة خارجية وليست شهادة امتثال.
# أعلى = تعرّض أكبر. نتيجة «غير محدد» لا تُعطى درجة (None) حتى لا نخترع رقماً.
import datetime as dt
import hashlib
import uuid

import scan_experience
import receipts

FORMULA_VERSION = "qes-1"

# الأوزان (المجموع الأقصى 100). تبادل المفاتيح هو الخطر العملي الوحيد اليوم: «احصد الآن، فكّ لاحقاً».
W_KX_TLS12 = 70          # TLS 1.2: لا يوجد تبادل مفاتيح هجين معياري أصلاً
W_KX_CLASSICAL = 60      # TLS 1.3 بتبادل كلاسيكي (x25519 / secp256r1 ...)
W_ENDPOINTS_MIXED = 30   # بعض عناوين النطاق ما بعد كمّية وبعضها لا (حسب DNS قد يصل الزائر لعنوان كلاسيكي)
W_HOST_EACH = 5          # كل نطاق فرعي شائع (www/api/mail/auth/login) يجيب بتبادل كلاسيكي
W_HOSTS_MAX = 20
W_CERT_CLASSICAL = 10    # توقيع الشهادة كلاسيكي — عام في كل الويب اليوم، لا إجراء مطلوب الآن (لا شهادات PQ في WebPKI)

BANDS = ((0, 15, "low"), (16, 45, "moderate"), (46, 100, "high"))


def _band(score):
    for lo, hi, name in BANDS:
        if lo <= score <= hi:
            return name
    return "high"


def score(result, insights=None):
    """→ {"score": int|None, "band", "items": [{"code","points","params"}], "hosts_checked": bool, "version"}.

    insights = scan_insights.compute() result (optional; the common-hosts check runs asynchronously)."""
    state = scan_experience.status(result)
    out = {"version": FORMULA_VERSION, "hosts_checked": insights is not None, "items": []}
    if state == "undetermined":
        return dict(out, score=None, band="undetermined")
    kx, cert = result.get("key_exchange") or {}, result.get("certificate") or {}
    items = out["items"]
    tls = str(kx.get("version") or cert.get("negotiated_version") or "")
    if state == "observed_classical":
        if tls and "1.3" not in tls:
            items.append({"code": "kx_tls12", "points": W_KX_TLS12, "params": {"version": tls}})
        else:
            items.append({"code": "kx_classical", "points": W_KX_CLASSICAL, "params": {"group": kx.get("group") or "?"}})
    else:
        summary = result.get("endpoint_summary") or {}
        if summary.get("mixed"):
            items.append({"code": "endpoints_mixed", "points": W_ENDPOINTS_MIXED,
                          "params": {"pq": summary.get("pq"), "total": summary.get("total")}})
    if insights is not None:
        classical = list(insights.get("classical") or [])
        if classical:
            items.append({"code": "hosts_classical", "points": min(W_HOSTS_MAX, W_HOST_EACH * len(classical)),
                          "params": {"hosts": classical}})
    sig = str(cert.get("signature_algorithm") or "").lower()
    if not any(p in sig for p in ("ml-dsa", "mldsa", "slh-dsa", "slhdsa", "falcon", "fn-dsa")):
        items.append({"code": "cert_classical", "points": W_CERT_CLASSICAL,
                      "params": {"algorithm": cert.get("signature_algorithm") or "?"}})
    total = min(100, sum(i["points"] for i in items))
    return dict(out, score=total, band=_band(total))


# ---------------------------------------------------------------- CBOM (CycloneDX 1.6 cryptographic assets)

EVIDENCE_NOTE = (
    "Technical TLS transport evidence supporting NIS2 / NISG 2026 Article 21(2)(h) documentation; "
    "not a legal compliance certification."
)

_GROUP_PRIMITIVE = {"x25519mlkem768": ("kem", "X25519MLKEM768", True), "secp256r1mlkem768": ("kem", "SecP256r1MLKEM768", True),
                    "secp384r1mlkem1024": ("kem", "SecP384r1MLKEM1024", True), "x25519kyber768draft00": ("kem", "X25519Kyber768Draft00", True),
                    "x25519": ("key-agree", "X25519", False), "x448": ("key-agree", "X448", False),
                    "secp256r1": ("key-agree", "ECDH-P256", False), "secp384r1": ("key-agree", "ECDH-P384", False),
                    "secp521r1": ("key-agree", "ECDH-P521", False)}

# IANA TLS Supported Groups registry (hex codepoint, decimal ID)
_GROUP_IANA = {
    "x25519mlkem768": ("0x11EC", 4588),
    "secp256r1mlkem768": ("0x11EB", 4587),
    "secp384r1mlkem1024": ("0x11ED", 4589),
    "x25519kyber768draft00": ("0x6399", 25497),
    "x25519": ("0x001D", 29),
    "x448": ("0x001E", 30),
    "secp256r1": ("0x0017", 23),
    "secp384r1": ("0x0018", 24),
    "secp521r1": ("0x0019", 25),
}

# Classical group metadata (OID, curve, classical security bits)
_CLASSICAL_META = {
    "x25519": {"oid": "1.3.101.110", "curve": "curve25519", "classicalSecurityLevel": 128},
    "x448": {"oid": "1.3.101.111", "curve": "curve448", "classicalSecurityLevel": 224},
    "secp256r1": {"oid": "1.2.840.10045.3.1.7", "curve": "secp256r1", "classicalSecurityLevel": 128},
    "secp384r1": {"oid": "1.3.132.0.34", "curve": "secp384r1", "classicalSecurityLevel": 192},
    "secp521r1": {"oid": "1.3.132.0.35", "curve": "secp521r1", "classicalSecurityLevel": 256},
}

# Constituent algorithm components for hybrid post-quantum TLS groups (OWASP CycloneDX CBOM)
_HYBRID_PARTS = {
    "x25519mlkem768": (
        ("alg-mlkem768", "ML-KEM-768", "2.16.840.1.101.3.4.4.2", {
            "primitive": "kem", "parameterSetIdentifier": "768",
            "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"], "nistQuantumSecurityLevel": 3,
        }),
        ("alg-x25519", "X25519", "1.3.101.110", {
            "primitive": "key-agree", "curve": "curve25519",
            "cryptoFunctions": ["keygen", "keyderive"], "classicalSecurityLevel": 128, "nistQuantumSecurityLevel": 0,
        }),
    ),
    "secp256r1mlkem768": (
        ("alg-mlkem768", "ML-KEM-768", "2.16.840.1.101.3.4.4.2", {
            "primitive": "kem", "parameterSetIdentifier": "768",
            "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"], "nistQuantumSecurityLevel": 3,
        }),
        ("alg-secp256r1", "ECDH-P256", "1.2.840.10045.3.1.7", {
            "primitive": "key-agree", "curve": "secp256r1",
            "cryptoFunctions": ["keygen", "keyderive"], "classicalSecurityLevel": 128, "nistQuantumSecurityLevel": 0,
        }),
    ),
    "secp384r1mlkem1024": (
        ("alg-mlkem1024", "ML-KEM-1024", "2.16.840.1.101.3.4.4.3", {
            "primitive": "kem", "parameterSetIdentifier": "1024",
            "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"], "nistQuantumSecurityLevel": 5,
        }),
        ("alg-secp384r1", "ECDH-P384", "1.3.132.0.34", {
            "primitive": "key-agree", "curve": "secp384r1",
            "cryptoFunctions": ["keygen", "keyderive"], "classicalSecurityLevel": 192, "nistQuantumSecurityLevel": 0,
        }),
    ),
}


def _nist_level(pq, group=""):
    if not pq:
        return 0
    return 5 if "1024" in (group or "") else 3  # ML-KEM-768 ≈ category 3; ML-KEM-1024 ≈ category 5


def _iso_rfc3339(value):
    s = str(value or "").strip()
    if not s or "T" not in s:
        return None
    if s.endswith("Z") or "+" in s[10:] or "-" in s[10:]:
        return s
    return s + "Z"


def _protocol_properties(tls, cipher_names, group, display_group):
    proto_props = {
        "type": "tls",
        "version": str(tls).replace("TLSv", ""),
        "cipherSuites": [{"name": c} for c in sorted(cipher_names) if c],
    }
    extra_props = []
    if group:
        extra_props.append({"name": "qa:negotiated-group", "value": display_group or group})
        if group in _GROUP_IANA:
            code_hex, iana_id = _GROUP_IANA[group]
            extra_props.append({"name": "qa:negotiated-group-codepoint", "value": code_hex})
            extra_props.append({"name": "qa:negotiated-group-iana-id", "value": str(iana_id)})
    return {"assetType": "protocol", "protocolProperties": proto_props}, extra_props


def _kx_components(group, raw_group, is_pq):
    """Return `(primary_component, constituent_components)` for the negotiated key exchange group."""
    primitive, name, pq = _GROUP_PRIMITIVE.get(group, ("key-agree", raw_group or group, bool(is_pq)))
    alg_props = {
        "primitive": primitive,
        "executionEnvironment": "unknown",
        "cryptoFunctions": ["keygen", "encapsulate", "decapsulate"] if pq else ["keygen", "keyderive"],
        "nistQuantumSecurityLevel": _nist_level(pq, group),
    }
    if pq and "768" in group:
        alg_props["parameterSetIdentifier"] = "768"
    elif pq and "1024" in group:
        alg_props["parameterSetIdentifier"] = "1024"
    cprops = {"assetType": "algorithm", "algorithmProperties": alg_props}
    cmeta = _CLASSICAL_META.get(group)
    if cmeta:
        alg_props["curve"] = cmeta["curve"]
        alg_props["classicalSecurityLevel"] = cmeta["classicalSecurityLevel"]
        cprops["oid"] = cmeta["oid"]
    primary = {
        "type": "cryptographic-asset",
        "bom-ref": "kx-" + group,
        "name": name,
        "cryptoProperties": cprops,
    }
    parts = []
    for pref, pname, poid, palg in _HYBRID_PARTS.get(group, ()):
        parts.append({
            "type": "cryptographic-asset",
            "bom-ref": pref,
            "name": pname,
            "cryptoProperties": {"assetType": "algorithm", "oid": poid, "algorithmProperties": dict(palg)},
        })
    return primary, parts


def cbom(result, insights=None, now=None, *, receipt_jws=None, receipt_jti=None, evidence_note=None):
    """CycloneDX 1.6 CBOM for the observed public TLS endpoint. Only observed facts; no inferred assets."""
    now = now or dt.datetime.now(dt.timezone.utc)
    kx, cert = result.get("key_exchange") or {}, result.get("certificate") or {}
    domain = result["domain"]
    tls = kx.get("version") or cert.get("negotiated_version")
    comps = []
    proto_deps = []
    hybrid_deps = []

    def add(ref, name, props, extra_props=None):
        item = {"type": "cryptographic-asset", "bom-ref": ref, "name": name, "cryptoProperties": props}
        if extra_props:
            item["properties"] = extra_props
        comps.append(item)

    raw_group = kx.get("group") or ""
    group = raw_group.lower()
    display_group = _GROUP_PRIMITIVE.get(group, (None, raw_group, None))[1] if group else ""

    if tls:
        ciphers = {c for c in (kx.get("cipher"), cert.get("negotiated_cipher")) if c}
        pprops, pextra = _protocol_properties(tls, ciphers, group, display_group)
        add("protocol-tls", str(tls), pprops, extra_props=pextra)
    if group:
        primary, parts = _kx_components(group, raw_group, kx.get("pq"))
        comps.append(primary)
        proto_deps.append(primary["bom-ref"])
        if parts:
            comps.extend(parts)
            hybrid_deps.append({"ref": primary["bom-ref"], "dependsOn": [p["bom-ref"] for p in parts]})
    cipher = kx.get("cipher") or cert.get("negotiated_cipher")
    if cipher:
        cipher_ref = "cipher-" + cipher.lower()
        add(cipher_ref, cipher, {"assetType": "algorithm", "algorithmProperties": {
            "primitive": "ae", "cryptoFunctions": ["encrypt", "decrypt"],
            # AES-128 → ~64-bit vs Grover (NIST still counts AES-128 as category 1); AES-256/ChaCha20 → category 5
            "nistQuantumSecurityLevel": 1 if "128" in cipher else 5}})
        proto_deps.append(cipher_ref)
    if cert.get("key_algorithm"):
        key = f"{cert['key_algorithm']}-{cert.get('key_bits') or '?'}"
        add("cert-key", key, {"assetType": "algorithm", "algorithmProperties": {
            "primitive": "signature", "cryptoFunctions": ["sign", "verify"], "nistQuantumSecurityLevel": 0,
            **({"curve": cert["curve"]} if cert.get("curve") else {})}})
        cert_props = {
            "subjectName": cert.get("subject") or domain, "issuerName": cert.get("issuer") or "",
            "signatureAlgorithmRef": "cert-key", "certificateFormat": "X.509",
        }
        not_after = _iso_rfc3339(cert.get("not_after"))
        if not_after:
            cert_props["notValidAfter"] = not_after
        add("certificate", cert.get("subject") or domain, {"assetType": "certificate", "certificateProperties": cert_props})
        proto_deps.append("certificate")
    # The /100 exposure score is INTERNAL only — it orders the "why" reasons shown on the report. It is
    # deliberately not published in the CBOM or anywhere auditor-visible: the one grade is the letter,
    # a deterministic function of key exchange and authentication (see /grade-definitions).
    props = [{"name": "quantum-aether:grade-rule", "value": receipts.GRADE_RULE_VERSION},
             {"name": "quantum-aether:scanned-at", "value": result.get("scanned_at") or ""},
             {"name": "quantum-aether:observed-address", "value": result.get("ip") or ""},
             {"name": "quantum-aether:limitation", "value": scan_experience.LIMITATION},
             {"name": "qa:evidence-note", "value": evidence_note or EVIDENCE_NOTE}]
    if receipt_jti:
        props.append({"name": "qa:receipt-jti", "value": str(receipt_jti)})
    if receipt_jws:
        # Keep an explicit inlined JWS only when the caller passes one (legacy/test).
        # The SHA-256 is of the JWS compact serialization, not of the receipts bundle.
        props.append({"name": "qa:receipt-jws", "value": receipt_jws})
        props.append({"name": "qa:receipt-jws-sha256", "value": hashlib.sha256(receipt_jws.encode("utf-8")).hexdigest()})
    for h in (insights or {}).get("classical") or []:
        props.append({"name": "quantum-aether:classical-subdomain", "value": h})
    deps = [{"ref": "service", "dependsOn": [c["bom-ref"] for c in comps]}]
    if tls and proto_deps:
        deps.append({"ref": "protocol-tls", "dependsOn": proto_deps})
    if cert.get("key_algorithm"):
        deps.append({"ref": "certificate", "dependsOn": ["cert-key"]})
    deps.extend(hybrid_deps)
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": f"urn:uuid:{uuid.uuid4()}", "version": 1,
        "metadata": {"timestamp": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "tools": {"components": [{"type": "application", "name": "Quantum Aether",
                                               "version": str(result.get("scanner_version") or "")}]},
                     "component": {"type": "application", "bom-ref": "service", "name": domain,
                                   "description": f"Public TLS endpoint {domain}:{result.get('port') or 443}"},
                     "properties": props},
        "components": comps,
        "dependencies": deps,
    }


def pilot_cbom(org, entries, *, partner_name=None, now=None, evidence_note=None):
    """Multi-endpoint CycloneDX 1.6 CBOM for an MSP Pilot report (up to 50 hostnames).

    Each entry comes from `tools/build_pilot_report.scan_and_sign_targets` and carries
    `sub`, `host`, `port`, `receipt`, `signed_receipt_jws`, and optionally `raw_scan`.
    """
    now = now or dt.datetime.now(dt.timezone.utc)
    components = []
    shared_by_ref = {}
    deps = []
    host_refs = []

    def add_shared(comp):
        ref = comp["bom-ref"]
        if ref not in shared_by_ref:
            shared_by_ref[ref] = comp
        return ref

    for idx, item in enumerate(entries, start=1):
        sub = item.get("sub") or f"{item.get('host', 'unknown')}:{item.get('port', 443)}"
        host_ref = f"endpoint-{idx}"
        host_refs.append(host_ref)
        rcpt = item.get("receipt") or {}
        audit = rcpt.get("tls_audit") or {}
        verdict = rcpt.get("policy_verdict") or {}
        raw = item.get("raw_scan") or {}
        kx = raw.get("key_exchange") or {}
        cert = raw.get("certificate") or {}

        # No flat qa:grade: a combined A+ next to the split KX/Auth properties is misleading.
        ep_props = [
            {"name": "qa:policy-result", "value": str(verdict.get("result") or "")},
            {"name": "qa:receipt-jti", "value": str(rcpt.get("jti") or "")},
        ]
        gb = verdict.get("grade_breakdown") or {}
        if gb.get("key_exchange"):
            ep_props.append({"name": "qa:grade-key-exchange", "value": str(gb["key_exchange"])})
        if gb.get("authentication"):
            ep_props.append({"name": "qa:grade-authentication", "value": str(gb["authentication"])})
        if item.get("signed_receipt_jws"):
            # Reference the receipt by JTI + JWS SHA-256 rather than inlining the full JWS.
            # The hash is of the compact JWS, not of the receipts-bundle file.
            jws_sha = hashlib.sha256(str(item["signed_receipt_jws"]).encode("utf-8")).hexdigest()
            ep_props.append({"name": "qa:receipt-jws-sha256", "value": jws_sha})
        if item.get("network") and item["network"] != "-":
            ep_props.append({"name": "qa:network", "value": str(item["network"])})
        if item.get("error"):
            ep_props.append({"name": "qa:scan-error", "value": str(item["error"])})

        components.append({
            "type": "application",
            "bom-ref": host_ref,
            "name": sub,
            "description": f"Public TLS endpoint {sub}",
            "properties": ep_props,
        })

        tls = kx.get("version") or cert.get("negotiated_version") or audit.get("tls_version")
        raw_group = kx.get("group") or audit.get("negotiated_group") or ""
        group = raw_group.lower()
        display_group = _GROUP_PRIMITIVE.get(group, (None, raw_group, None))[1] if group else ""
        cipher = kx.get("cipher") or cert.get("negotiated_cipher") or audit.get("cipher_suite")

        ep_deps = []
        if tls:
            proto_ref = f"protocol-tls-{idx}"
            pprops, pextra = _protocol_properties(tls, {c for c in (cipher,) if c}, group, display_group)
            proto_comp = {
                "type": "cryptographic-asset",
                "bom-ref": proto_ref,
                "name": str(tls),
                "cryptoProperties": pprops,
            }
            if pextra:
                proto_comp["properties"] = pextra
            components.append(proto_comp)
            ep_deps.append(proto_ref)

            proto_deps = []
            if group:
                primary, parts = _kx_components(group, raw_group, kx.get("pq") or audit.get("hybrid_pq_key_exchange"))
                kx_ref = add_shared(primary)
                proto_deps.append(kx_ref)
                if parts:
                    part_refs = [add_shared(p) for p in parts]
                    if not any(d["ref"] == kx_ref for d in deps):
                        deps.append({"ref": kx_ref, "dependsOn": part_refs})
            if cipher:
                c_ref = add_shared({
                    "type": "cryptographic-asset",
                    "bom-ref": "cipher-" + cipher.lower(),
                    "name": cipher,
                    "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {
                        "primitive": "ae", "cryptoFunctions": ["encrypt", "decrypt"],
                        "nistQuantumSecurityLevel": 1 if "128" in cipher else 5,
                    }},
                })
                proto_deps.append(c_ref)
            audit_cert = audit.get("cert") or {}
            key_alg = cert.get("key_algorithm") or audit_cert.get("key_type")
            if key_alg:
                key_bits = cert.get("key_bits") or audit_cert.get("key_bits")
                key_name = f"{key_alg}-{key_bits}" if key_bits else str(key_alg)
                key_ref = add_shared({
                    "type": "cryptographic-asset",
                    "bom-ref": "sig-" + key_name.lower().replace(" ", "-"),
                    "name": key_name,
                    "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {
                        "primitive": "signature", "cryptoFunctions": ["sign", "verify"], "nistQuantumSecurityLevel": 0,
                        **({"curve": cert["curve"]} if cert.get("curve") else {}),
                    }},
                })
                cert_ref = f"certificate-{idx}"
                cert_props = {
                    "subjectName": cert.get("subject") or item.get("host") or sub,
                    "issuerName": cert.get("issuer") or audit_cert.get("issuer") or "",
                    "signatureAlgorithmRef": key_ref,
                    "certificateFormat": "X.509",
                }
                not_after = _iso_rfc3339(cert.get("not_after") or audit_cert.get("not_after"))
                if not_after:
                    cert_props["notValidAfter"] = not_after
                components.append({
                    "type": "cryptographic-asset",
                    "bom-ref": cert_ref,
                    "name": cert_props["subjectName"],
                    "cryptoProperties": {"assetType": "certificate", "certificateProperties": cert_props},
                })
                deps.append({"ref": cert_ref, "dependsOn": [key_ref]})
                proto_deps.append(cert_ref)
            if proto_deps:
                deps.append({"ref": proto_ref, "dependsOn": proto_deps})
        if ep_deps:
            deps.append({"ref": host_ref, "dependsOn": ep_deps})

    components.extend(shared_by_ref.values())
    meta_props = [
        {"name": "qa:evidence-note", "value": evidence_note or EVIDENCE_NOTE},
        {"name": "quantum-aether:limitation", "value": scan_experience.LIMITATION},
        {"name": "qa:endpoint-count", "value": str(len(entries))},
    ]
    if partner_name:
        meta_props.append({"name": "qa:partner", "value": partner_name})
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tools": {"components": [{"type": "application", "name": "Quantum Aether", "version": "2.0"}]},
            "component": {
                "type": "application",
                "bom-ref": "pilot-bundle",
                "name": str(org),
                "description": f"Post-quantum TLS inventory for {org} ({len(entries)} public endpoints)",
            },
            "properties": meta_props,
        },
        "components": components,
        "dependencies": [{"ref": "pilot-bundle", "dependsOn": host_refs}, *deps],
    }
