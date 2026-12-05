"""Educational crypto quantum-exposure check (private copy, stage 1, 2026-12-05).

Deterministic: reads crypto_check_kb.json, detects address formats with regexes, no network calls.
This is an educational assessment, not a security audit.
"""
import json
import os
import re
from functools import lru_cache

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_PATH = os.path.join(BASE_DIR, "crypto_check_kb.json")
MAX_QUERY = 120

B58 = "[1-9A-HJ-NP-Za-km-z]"
# Order matters: the most specific patterns first.
ADDRESS_FORMATS = [
    ("evm", re.compile(r"^0x[0-9a-fA-F]{40}$")),
    ("btc_p2tr", re.compile(r"^bc1p[02-9ac-hj-np-z]{58}$")),
    ("btc_p2wsh", re.compile(r"^bc1q[02-9ac-hj-np-z]{58}$")),
    ("btc_p2wpkh", re.compile(r"^bc1q[02-9ac-hj-np-z]{38}$")),
    ("btc_p2pkh", re.compile(rf"^1{B58}{{25,33}}$")),
    ("btc_p2sh", re.compile(rf"^3{B58}{{25,33}}$")),
    ("ltc", re.compile(rf"^(ltc1[02-9ac-hj-np-z]{{38,58}}|[LM]{B58}{{26,33}})$")),
    ("doge", re.compile(rf"^D{B58}{{33}}$")),
    ("tron", re.compile(rf"^T{B58}{{33}}$")),
    ("xrp", re.compile(r"^r[1-9A-HJ-NP-Za-km-z]{24,34}$")),
    ("stellar", re.compile(r"^G[A-Z2-7]{55}$")),
    ("algorand", re.compile(r"^[A-Z2-7]{58}$")),
    ("cardano", re.compile(r"^addr1[02-9ac-hj-np-z]{50,110}$")),
    ("polkadot", re.compile(rf"^1{B58}{{46,47}}$")),
    ("solana", re.compile(rf"^{B58}{{32,44}}$")),
]

# Signature scheme(s) an account of that address type actually signs with (overrides the network list).
ADDRESS_SCHEMES = {
    "evm": ["ECDSA secp256k1"], "btc_p2tr": ["Schnorr (BIP-340)"], "btc_p2wsh": ["ECDSA secp256k1"],
    "btc_p2wpkh": ["ECDSA secp256k1"], "btc_p2pkh": ["ECDSA secp256k1"], "btc_p2sh": ["ECDSA secp256k1"],
    "solana": ["EdDSA Ed25519"], "stellar": ["EdDSA Ed25519"], "algorand": ["EdDSA Ed25519"],
}
# EVM addresses are shared by many chains: do not pretend we know which one.
ADDRESS_ASSET_NAME = {"evm": {"en": "EVM address (Ethereum, BNB Chain, Avalanche C…)", "ar": "عنوان EVM (إيثيريوم، BNB، أفالانش C…)", "symbol": "EVM"}}

ADDRESS_INFO = {
    # kind: (asset id, key model, label en, label ar)
    "evm": ("eth", "hash_until_spend", "EVM account (0x…)", "حساب EVM (0x…)"),
    "btc_p2tr": ("btc", "address_is_key", "Bitcoin Taproot (bc1p…)", "بيتكوين Taproot (bc1p…)"),
    "btc_p2wsh": ("btc", "hash_until_spend", "Bitcoin SegWit script (P2WSH)", "بيتكوين SegWit سكربت (P2WSH)"),
    "btc_p2wpkh": ("btc", "hash_until_spend", "Bitcoin SegWit (bc1q…, P2WPKH)", "بيتكوين SegWit (bc1q…، P2WPKH)"),
    "btc_p2pkh": ("btc", "hash_until_spend", "Bitcoin legacy (1…, P2PKH)", "بيتكوين قديم (1…، P2PKH)"),
    "btc_p2sh": ("btc", "hash_until_spend", "Bitcoin script (3…, P2SH)", "بيتكوين سكربت (3…، P2SH)"),
    "ltc": ("ltc", "hash_until_spend", "Litecoin address", "عنوان لايتكوين"),
    "doge": ("doge", "hash_until_spend", "Dogecoin address (D…)", "عنوان دوجكوين (D…)"),
    "tron": ("trx", "hash_until_spend", "TRON address (T…)", "عنوان ترون (T…)"),
    "xrp": ("xrp", "hash_until_spend", "XRP Ledger address (r…)", "عنوان XRP ليدجر (r…)"),
    "stellar": ("xlm", "address_is_key", "Stellar account (G…)", "حساب ستيلار (G…)"),
    "algorand": ("algo", "address_is_key", "Algorand account", "حساب ألغوراند"),
    "cardano": ("ada", "hash_until_spend", "Cardano Shelley address (addr1…)", "عنوان كاردانو Shelley (addr1…)"),
    "polkadot": ("dot", "address_is_key", "Polkadot SS58 address", "عنوان بولكادوت SS58"),
    "solana": ("sol", "address_is_key", "Solana account (base58)", "حساب سولانا (base58)"),
}

FAMILY_BASE = {"ec": 60, "hash": 10, "pq": 10}


@lru_cache(maxsize=1)
def kb():
    with open(KB_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def find_asset(query):
    q = _norm(query)
    for a in kb()["assets"]:
        if q == a["id"] or q == a["symbol"].lower() or q in a["aliases"] or q == a["name"]["en"].lower():
            return a
    return None


def find_schemes(query):
    q = _norm(query)
    out = []
    for s in kb()["schemes"]:
        if any(m in q for m in s["match"]):
            out.append(s)
    return out


def detect_address(query):
    q = (query or "").strip()
    for kind, rx in ADDRESS_FORMATS:
        if rx.match(q):
            return kind
    return None


def _level(score):
    return "high" if score >= 70 else ("medium" if score >= 40 else "low")


def _scheme_family(label):
    for s in kb()["schemes"]:
        if s["label"] == label:
            return s["family"]
    return "ec"


def _schemes_view(labels, lang):
    fam = kb()["families"]
    return [{"label": l, "family": _scheme_family(l), "family_label": fam[_scheme_family(l)][lang if lang == "ar" else "en"]}
            for l in labels]


def _score(family, key_model, readiness):
    k = kb()
    s = FAMILY_BASE[family] + k["key_models"][key_model]["score"] + (k["readiness"][readiness]["score"] if family == "ec" else 0)
    return max(0, min(100, s))


def _playbook(family, key_model, lang):
    ar = lang == "ar"
    steps = []
    if family == "ec":
        steps.append(("لا تُعِد استخدام العناوين: استلم كل دفعة على عنوان جديد." if ar else
                      "Do not reuse addresses: receive every payment on a fresh address.", "now"))
        if key_model in ("address_is_key", "mixed"):
            steps.append(("للتخزين البارد الطويل، فضّل أنواع العناوين التي تخفي المفتاح العام خلف هاش حين تدعمها الشبكة." if ar else
                          "For long-term cold storage, prefer address types that hide the public key behind a hash where the network supports them.", "now"))
        steps.append(("بعد أي إنفاق من عنوان، انقل الرصيد المتبقي إلى عنوان جديد لم يُكشف مفتاحه." if ar else
                      "After spending from an address, move the remaining balance to a fresh address whose key has never been revealed.", "now"))
        steps.append(("للمشاريع: جرد كل المفاتيح والتوقيعات (المحافظ، المدقّقون، الجسور، مفاتيح الإدارة) وصمّم العقود لتقبل تبديل مخطط التوقيع." if ar else
                      "For projects: inventory every key and signature (wallets, validators, bridges, admin keys) and design contracts for crypto-agility.", "plan"))
        steps.append(("تابع مقترحات الهجرة الرسمية للشبكة وخطط انتقالاً إلى ML-DSA أو SLH-DSA أو Falcon عند تفعيلها." if ar else
                      "Track the network's official migration proposals and plan a move to ML-DSA, SLH-DSA or Falcon once activated.", "plan"))
    elif family == "hash":
        steps.append(("احرص على أن تتتبّع المحفظة حالة التوقيع ولا تعيد استخدام أي مفتاح لمرة واحدة." if ar else
                      "Make sure the wallet tracks signature state and never reuses a one-time key.", "now"))
        steps.append(("احتفظ بنسخ احتياطية تحفظ الحالة؛ استرجاع نسخة قديمة قد يسبّب إعادة استخدام مفتاح." if ar else
                      "Keep state-aware backups; restoring an old backup can cause one-time key reuse.", "now"))
        steps.append(("راجع تدقيقات التنفيذ المستقلة للمكتبات المستخدمة." if ar else
                      "Review independent audits of the signing libraries in use.", "plan"))
    else:
        steps.append(("تحقّق من وجود تدقيق مستقل لتنفيذ التوقيعات ما بعد الكم، لا ادعاءات تسويقية فقط." if ar else
                      "Check for an independent audit of the post-quantum signature implementation, not only marketing claims.", "now"))
        steps.append(("تأكد على أي سلسلة تحتفظ بالرمز: نسخ الرمز على سلاسل EVM تبقى بمفاتيح منحنى إهليلجي." if ar else
                      "Check which chain holds your tokens: wrapped or ERC-20 copies on EVM chains still use elliptic-curve keys.", "now"))
        steps.append(("قيّم أثر حجم التوقيعات الأكبر على الرسوم والأداء." if ar else
                      "Assess the impact of larger signatures on fees and throughput.", "plan"))
    return [{"text": t, "when": w} for t, w in steps]


def _asset_result(asset, lang, key_model=None, address_kind=None, address=None):
    k = kb()
    L = "ar" if lang == "ar" else "en"
    km = key_model or asset["key_model"]
    family = asset["family"]
    score = _score(family, km, asset["readiness"])
    level = _level(score)
    rd = k["readiness"][asset["readiness"]]
    findings = []
    fam = k["families"][family]
    findings.append({"sev": "high" if fam["shor"] else "low",
                     "title": (("خوارزمية التوقيع: " if L == "ar" else "Signature algorithm: ") + fam[L]),
                     "text": fam["desc_" + L]})
    if km != "na":
        kmi = k["key_models"][km]
        findings.append({"sev": "high" if km == "address_is_key" else "medium",
                         "title": (("نموذج المفتاح: " if L == "ar" else "Key model: ") + kmi[L]),
                         "text": kmi["desc_" + L]})
    for n in ([] if address_kind == "evm" else asset["notes"]):
        findings.append({"sev": "info", "title": "", "text": n[L]})
    if address_kind:
        findings.append({"sev": "info",
                         "title": "لم يُجرَ أي استعلام حيّ على السلسلة" if L == "ar" else "No live chain lookup performed",
                         "text": ("لا نعرف إن كان هذا العنوان قد أرسل معاملة أو أُعيد استخدامه، ولا رصيده. النتيجة مبنية على نوع العنوان فقط." if L == "ar" else
                                  "We cannot see whether this address has sent a transaction, been reused, or what it holds. The result is based on the address format only.")})
        if address_kind == "evm":
            findings.append({"sev": "info",
                             "title": "عقد أم حساب؟" if L == "ar" else "Contract or account?",
                             "text": ("عنوان 0x قد يكون حساباً خارجياً أو عقداً ذكياً على أي سلسلة EVM (إيثيريوم، BNB، أفالانش C…). العقد نفسه بلا مفتاح خاص، لكن مفاتيح المالك أو الإدارة غالباً ECDSA secp256k1." if L == "ar" else
                                      "A 0x address can be an externally owned account or a smart contract on any EVM chain (Ethereum, BNB, Avalanche C…). A contract has no private key, but its owner or admin keys are usually ECDSA secp256k1.")})
    readiness_level = rd["level"]
    return {
        "kind": "address" if address_kind else "asset",
        "query_display": address or asset["symbol"],
        "asset": ({"id": asset["id"], "symbol": ADDRESS_ASSET_NAME[address_kind]["symbol"], "name": ADDRESS_ASSET_NAME[address_kind][L]}
                  if address_kind in ADDRESS_ASSET_NAME else {"id": asset["id"], "symbol": asset["symbol"], "name": asset["name"][L]}),
        "address_label": ADDRESS_INFO[address_kind][2 if L == "en" else 3] if address_kind else None,
        "family": family, "family_label": fam[L], "shor": fam["shor"],
        "schemes": _schemes_view(ADDRESS_SCHEMES.get(address_kind) or asset["schemes"], L),
        "key_model": km, "key_model_label": k["key_models"][km][L],
        "score": score, "level": level,
        "readiness": asset["readiness"], "readiness_label": rd[L], "readiness_level": readiness_level,
        "roadmap": {"text": asset["roadmap"][L], "verified": asset["roadmap"]["verified"], "refs": asset["roadmap"]["refs"]},
        "verified": asset["verified"],
        "findings": findings,
        "playbook": _playbook(family, km, L),
    }


def analyze(query, lang="ar"):
    L = "ar" if lang == "ar" else "en"
    q = (query or "").strip()[:MAX_QUERY]
    if not q:
        return None
    kind = detect_address(q)
    if kind:
        asset_id, km, _, _ = ADDRESS_INFO[kind]
        asset = next(a for a in kb()["assets"] if a["id"] == asset_id)
        return _asset_result(asset, L, key_model=km, address_kind=kind, address=q)
    asset = find_asset(q)
    if asset:
        return _asset_result(asset, L)
    schemes = find_schemes(q)
    if schemes:
        fam_id = schemes[0]["family"]
        fam = kb()["families"][fam_id]
        score = FAMILY_BASE[fam_id]
        return {"kind": "scheme", "query_display": q, "asset": None, "family": fam_id, "family_label": fam[L],
                "shor": fam["shor"], "schemes": _schemes_view([s["label"] for s in schemes], L),
                "key_model": "na", "key_model_label": kb()["key_models"]["na"][L], "score": score, "level": _level(score),
                "readiness": None, "readiness_label": "غير معروف" if L == "ar" else "Unknown", "readiness_level": "unknown",
                "roadmap": None, "verified": True,
                "findings": [{"sev": "high" if fam["shor"] else "low", "title": fam[L], "text": fam["desc_" + L]}],
                "playbook": _playbook(fam_id, "na", L)}
    return {"kind": "unknown", "query_display": q}


def asset_list(lang="ar"):
    L = "ar" if lang == "ar" else "en"
    return [{"symbol": a["symbol"], "name": a["name"][L]} for a in kb()["assets"]]


def api_payload(query, lang="en"):
    """Single source for the JSON served by GET /api/crypto-check, MCP check_crypto_quantum and the A2A crypto-check skill."""
    query = (query or "").strip()[:MAX_QUERY]
    return {"query": query, "kb_version": kb()["version"],
            "disclaimer": "Educational assessment, not a security audit.",
            "result": analyze(query, "ar" if lang == "ar" else "en")}


def extract_query(text):
    """Pick the part of a free-text sentence that the analyzer recognises (address, coin or algorithm); else the text itself."""
    text = (text or "").strip()
    if not text or analyze(text, "en")["kind"] != "unknown":
        return text[:MAX_QUERY]
    words = [w.strip(".,;:!?()[]{}\"'\u061f\u060c") for w in text.split()]
    words = [w for w in words if w]
    for size in (3, 2, 1):
        for i in range(len(words) - size + 1):
            cand = " ".join(words[i:i + size])
            for c in (cand, cand[2:] if cand.startswith("\u0627\u0644") else None):  # Arabic definite article
                if c and analyze(c, "en")["kind"] != "unknown":
                    return c[:MAX_QUERY]
    return text[:MAX_QUERY]
