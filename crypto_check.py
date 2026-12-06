"""Crypto quantum-exposure check: live on-chain verification + curated KB + exchange coin lookup.

Combines:
1. Live on-chain public-key exposure checks (Bitcoin/mempool.space, Litecoin/litecoinspace.org,
   Ethereum/PublicNode JSON-RPC, Solana mainnet RPC) with short timeouts and TTL cache.
2. Curated knowledge base (crypto_check_kb.json) for major coins, tokens, and signature schemes.
3. Live CoinGecko fallback for any exchange-listed coin/token not yet in the local KB.
"""
import concurrent.futures as cf
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_PATH = os.path.join(BASE_DIR, "crypto_check_kb.json")
MAX_QUERY = 120
LIVE_TIMEOUT = 3.5
ADDRESS_CACHE_TTL = 120
COIN_CACHE_TTL = 3600

_CACHE_LOCK = threading.Lock()
_LIVE_CACHE: dict[str, tuple[float, object]] = {}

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

# Map CoinGecko platform IDs -> (schemes, key_model, readiness, platform_label_en, platform_label_ar)
_PLATFORM_CRYPTO = {
    "ethereum": (["ECDSA secp256k1"], "hash_until_spend", "research", "Ethereum (ERC-20)", "إيثيريوم (ERC-20)"),
    "binance-smart-chain": (["ECDSA secp256k1"], "hash_until_spend", "none_known", "BNB Smart Chain (BEP-20)", "سلسلة BNB الذكية (BEP-20)"),
    "polygon-pos": (["ECDSA secp256k1"], "hash_until_spend", "none_known", "Polygon POS", "بوليجون POS"),
    "arbitrum-one": (["ECDSA secp256k1"], "hash_until_spend", "research", "Arbitrum One", "أربيتروم One"),
    "optimistic-ethereum": (["ECDSA secp256k1"], "hash_until_spend", "research", "Optimism", "أوبتميزم"),
    "base": (["ECDSA secp256k1"], "hash_until_spend", "research", "Base", "بيس (Base)"),
    "avalanche": (["ECDSA secp256k1"], "hash_until_spend", "none_known", "Avalanche C-Chain", "أفالانش C-Chain"),
    "solana": (["EdDSA Ed25519"], "address_is_key", "none_known", "Solana (SPL)", "سولانا (SPL)"),
    "the-open-network": (["EdDSA Ed25519"], "hash_until_spend", "none_known", "TON (Jetton)", "تون (TON)"),
    "sui": (["EdDSA Ed25519", "ECDSA secp256k1"], "hash_until_spend", "none_known", "Sui", "سوي (Sui)"),
    "aptos": (["EdDSA Ed25519"], "hash_until_spend", "none_known", "Aptos", "أبتوس (Aptos)"),
    "near-protocol": (["EdDSA Ed25519"], "address_is_key", "none_known", "NEAR Protocol", "نير (NEAR)"),
    "tron": (["ECDSA secp256k1"], "hash_until_spend", "none_known", "TRON (TRC-20)", "ترون (TRC-20)"),
    "bitcoin": (["ECDSA secp256k1", "Schnorr (BIP-340)"], "mixed", "proposal", "Bitcoin (BRC-20 / Ordinals)", "بيتكوين (BRC-20 / Ordinals)"),
    "ordinals": (["ECDSA secp256k1", "Schnorr (BIP-340)"], "mixed", "proposal", "Bitcoin Ordinals (BRC-20)", "بيتكوين Ordinals (BRC-20)"),
    "cosmos": (["ECDSA secp256k1"], "hash_until_spend", "none_known", "Cosmos IBC", "كوزموس IBC"),
    "cardano": (["EdDSA Ed25519"], "hash_until_spend", "research", "Cardano", "كاردانو"),
    "stellar": (["EdDSA Ed25519"], "address_is_key", "none_known", "Stellar", "ستيلار"),
    "algorand": (["EdDSA Ed25519"], "address_is_key", "none_known", "Algorand", "ألغوراند"),
    "xrp": (["ECDSA secp256k1", "EdDSA Ed25519"], "hash_until_spend", "none_known", "XRP Ledger", "XRP ليدجر"),
}


@lru_cache(maxsize=1)
def kb():
    with open(KB_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _cache_get(key: str):
    now = time.time()
    with _CACHE_LOCK:
        entry = _LIVE_CACHE.get(key)
        if entry and entry[0] > now:
            return entry[1]
        if entry:
            _LIVE_CACHE.pop(key, None)
    return None


def _cache_set(key: str, val, ttl: int):
    with _CACHE_LOCK:
        if len(_LIVE_CACHE) >= 512:
            oldest = min(_LIVE_CACHE.items(), key=lambda kv: kv[1][0])[0]
            _LIVE_CACHE.pop(oldest, None)
        _LIVE_CACHE[key] = (time.time() + ttl, val)


def _http_json(url: str, payload=None, timeout: float = LIVE_TIMEOUT):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json", "User-Agent": "QuantumAether-CryptoCheck/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _live_utxo_check(api_base: str, source_name: str, unit: str, address: str, is_taproot: bool = False):
    doc = _http_json(f"{api_base}/address/{urllib.parse.quote(address, safe='')}")
    cs = doc.get("chain_stats") or {}
    ms = doc.get("mempool_stats") or {}
    tx_count = int(cs.get("tx_count", 0)) + int(ms.get("tx_count", 0))
    spent_cnt = int(cs.get("spent_txo_count", 0)) + int(ms.get("spent_txo_count", 0))
    funded_sum = int(cs.get("funded_txo_sum", 0)) + int(ms.get("funded_txo_sum", 0))
    spent_sum = int(cs.get("spent_txo_sum", 0)) + int(ms.get("spent_txo_sum", 0))
    bal_sat = max(0, funded_sum - spent_sum)
    bal_coin = round(bal_sat / 1e8, 8)
    exposed = True if is_taproot else (spent_cnt > 0)
    reused = (not is_taproot) and spent_cnt > 0 and bal_sat > 0
    return {
        "source": source_name,
        "network": unit,
        "status": "ok",
        "tx_count": tx_count,
        "spent_txo_count": spent_cnt,
        "balance": bal_coin,
        "balance_unit": unit,
        "has_balance": bal_sat > 0,
        "pubkey_exposed": exposed,
        "address_reused": reused,
        "is_contract": False,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def _live_evm_check(address: str):
    batch = [
        {"jsonrpc": "2.0", "id": 1, "method": "eth_getCode", "params": [address, "latest"]},
        {"jsonrpc": "2.0", "id": 2, "method": "eth_getTransactionCount", "params": [address, "latest"]},
        {"jsonrpc": "2.0", "id": 3, "method": "eth_getBalance", "params": [address, "latest"]},
    ]
    res = _http_json("https://ethereum-rpc.publicnode.com", payload=batch)
    by_id = {item.get("id"): item.get("result") for item in (res if isinstance(res, list) else [])}
    code = by_id.get(1) or "0x"
    nonce_hex = by_id.get(2) or "0x0"
    bal_hex = by_id.get(3) or "0x0"
    is_contract = isinstance(code, str) and len(code) > 2
    nonce = int(nonce_hex, 16)
    bal_eth = round(int(bal_hex, 16) / 1e18, 6)
    return {
        "source": "ethereum-rpc.publicnode.com",
        "network": "Ethereum Mainnet",
        "status": "ok",
        "tx_count": nonce,
        "spent_txo_count": nonce,
        "balance": bal_eth,
        "balance_unit": "ETH",
        "has_balance": bal_eth > 0,
        "pubkey_exposed": (not is_contract) and nonce > 0,
        "address_reused": (not is_contract) and nonce > 0 and bal_eth > 0,
        "is_contract": is_contract,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def _live_solana_check(address: str):
    payload = {"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo", "params": [address, {"encoding": "base64"}]}
    res = _http_json("https://api.mainnet-beta.solana.com", payload=payload)
    val = (res.get("result") or {}).get("value")
    lamports = int((val or {}).get("lamports", 0)) if val else 0
    bal_sol = round(lamports / 1e9, 6)
    executable = bool((val or {}).get("executable", False)) if val else False
    return {
        "source": "api.mainnet-beta.solana.com",
        "network": "Solana Mainnet",
        "status": "ok",
        "tx_count": None,
        "spent_txo_count": None,
        "balance": bal_sol,
        "balance_unit": "SOL",
        "has_balance": lamports > 0,
        "pubkey_exposed": True,
        "address_reused": False,
        "is_contract": executable,
        "account_active": val is not None,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def live_address_check(kind: str, address: str):
    """Run a live on-chain lookup for supported address kinds, returning None on unsupported/offline/errors."""
    if os.environ.get("QA_CRYPTO_OFFLINE") == "1":
        return None
    ck = f"addr:{kind}:{address}"
    cached = _cache_get(ck)
    if cached is not None:
        return cached
    try:
        if kind.startswith("btc_"):
            res = _live_utxo_check("https://mempool.space/api", "mempool.space", "BTC", address, is_taproot=(kind == "btc_p2tr"))
        elif kind == "ltc":
            res = _live_utxo_check("https://litecoinspace.org/api", "litecoinspace.org", "LTC", address, is_taproot=False)
        elif kind == "evm":
            res = _live_evm_check(address)
        elif kind == "solana":
            res = _live_solana_check(address)
        else:
            return None
        _cache_set(ck, res, ADDRESS_CACHE_TTL)
        return res
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, OSError):
        return None


def lookup_live_coin(query: str):
    """Look up any exchange-listed coin/token via CoinGecko public API and map its host chain to PQ exposure."""
    if os.environ.get("QA_CRYPTO_OFFLINE") == "1":
        return None
    qn = _norm(query)
    if not qn or len(qn) < 2 or " " in qn and len(qn) > 32:
        return None
    ck = f"coin:{qn}"
    cached = _cache_get(ck)
    if cached is not None:
        return cached or None
    try:
        sdoc = _http_json(f"https://api.coingecko.com/api/v3/search?query={urllib.parse.quote(qn)}")
        coins = sdoc.get("coins") or []
        exact = [c for c in coins if (c.get("symbol") or "").lower() == qn or (c.get("name") or "").lower() == qn or (c.get("id") or "").lower() == qn]
        pool = exact or coins
        if not pool:
            _cache_set(ck, False, 300)
            return None
        # Only accept strong matches (exact match, or single-token query matching top ranked result)
        if not exact and len(qn) < 3:
            _cache_set(ck, False, 300)
            return None
        pool.sort(key=lambda c: c.get("market_cap_rank") or 999999)
        top = pool[0]
        if not exact and qn not in (top.get("symbol") or "").lower() and qn not in (top.get("name") or "").lower():
            _cache_set(ck, False, 300)
            return None
        coin_id = top["id"]
        detail = _http_json(
            f"https://api.coingecko.com/api/v3/coins/{urllib.parse.quote(coin_id)}"
            "?localization=false&tickers=false&market_data=false&community_data=false&developer_data=false"
        )
        plat_id = detail.get("asset_platform_id") or ""
        platforms = [p for p in (detail.get("platforms") or {}).keys() if p]
        chosen_plat = plat_id if plat_id in _PLATFORM_CRYPTO else next((p for p in platforms if p in _PLATFORM_CRYPTO), plat_id)
        schemes, km, readiness, plat_en, plat_ar = _PLATFORM_CRYPTO.get(
            chosen_plat,
            (["ECDSA secp256k1"], "hash_until_spend", "none_known", chosen_plat or "ECDSA / Elliptic-curve network", chosen_plat or "شبكة منحنى إهليلجي (ECDSA)"),
        )
        sym = (detail.get("symbol") or top.get("symbol") or query).upper()
        name_en = detail.get("name") or top.get("name") or sym
        rank = detail.get("market_cap_rank") or top.get("market_cap_rank")
        asset = {
            "id": f"cg:{coin_id}",
            "symbol": sym,
            "name": {"en": name_en, "ar": name_en},
            "aliases": [sym.lower(), name_en.lower()],
            "schemes": schemes,
            "family": "ec",
            "key_model": km,
            "readiness": readiness,
            "verified": True,
            "notes": [
                {"en": f"Resolved live via CoinGecko ({name_en}, {sym}" + (f", rank #{rank}" if rank else "") + f") on {plat_en}.",
                 "ar": f"تم التعرّف حياً عبر CoinGecko ({name_en}، {sym}" + (f"، الترتيب #{rank}" if rank else "") + f") على شبكة {plat_ar}."}
            ],
            "roadmap": {
                "en": f"Follows the cryptographic signature model of {plat_en}; no native post-quantum user-key migration is live.",
                "ar": f"تتبع نموذج التوقيع التشفيري لشبكة {plat_ar}؛ لا توجد هجرة مفعّلة لما بعد الكم لمفاتيح المستخدمين.",
                "verified": True,
                "refs": [f"https://www.coingecko.com/en/coins/{coin_id}"]
            },
            "live_coin_lookup": {"source": "coingecko", "coin_id": coin_id, "platform": plat_en, "rank": rank},
        }
        _cache_set(ck, asset, COIN_CACHE_TTL)
        return asset
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, OSError):
        return None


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


def _build_remediation(live_check: dict, address_kind: str, L: str) -> dict:
    ar = L == "ar"
    unit = live_check.get("balance_unit", "")
    bal = live_check.get("balance", 0)
    net = live_check.get("network", "")
    if live_check.get("is_contract"):
        return {
            "priority": "medium",
            "headline": ("خطة تدقيق العقد الذكي" if ar else "Smart-contract audit plan"),
            "steps": [
                ("افحص مفاتيح المالك/الإدارة (Owner / Multisig Signers): تأكد أن المفاتيح الموقّعة لم يُعاد استخدامها كحسابات EOA عادية." if ar else
                 "Audit owner/multisig signer keys: ensure signer EOAs are not overloaded with unrelated high-nonce activity."),
                ("تحقّق من قابلية الترقية (Crypto-Agility / ERC-4337) لدعم مخططات توقيع ما بعد الكم عند توفرها." if ar else
                 "Verify upgradeability / ERC-4337 validator modularity so signature verification can migrate to post-quantum schemes later."),
            ],
        }
    if live_check.get("pubkey_exposed") and live_check.get("has_balance"):
        if address_kind.startswith("btc_") or address_kind == "ltc":
            target_fmt = "bc1q… (P2WPKH)" if address_kind.startswith("btc_") else "ltc1q… (P2WPKH)"
            return {
                "priority": "critical",
                "headline": (f"ترحيل فوري مطلوب: {bal} {unit} في عنوان مكشوف المفتاح العام" if ar else
                             f"Immediate sweep recommended: {bal} {unit} sits in an exposed-key address"),
                "steps": [
                    (f"أنشئ عنوان {target_fmt} جديداً تماماً في محفظتك الباردة لم يُستخدم في أي معاملة صادرة من قبل." if ar else
                     f"Generate a brand-new {target_fmt} address in your cold wallet that has never been used in an outgoing spend."),
                    (f"انقل كامل الرصيد ({bal} {unit}) في معاملة واحدة (Sweep) إلى العنوان الجديد وتجنّب إرجاع أي باقٍ (Change) إلى هذا العنوان." if ar else
                     f"Sweep the full {bal} {unit} balance in one transaction to the new address, leaving zero balance on this exposed address."),
                    ("أعد فحص العنوان الجديد هنا للتأكد من أن حالة المفتاح العام أصبحت «غير مكشوف بعد» (0 إنفاق صادر)." if ar else
                     "Re-check the destination address here to confirm its public key status is NOT exposed yet (0 outgoing spends)."),
                ],
            }
        if address_kind == "evm":
            return {
                "priority": "critical",
                "headline": (f"ترحيل موصى به: {bal} {unit} على حساب وقّع {live_check.get('tx_count')} معاملة" if ar else
                             f"Migration recommended: {bal} {unit} in an EOA with {live_check.get('tx_count')} signed tx(s)"),
                "steps": [
                    (f"للتخزين البارد: أنشئ حساب EVM جديداً (Nonce = 0) وانقل {bal} {unit} إليه، ولا توقّع منه أي معاملة صادرة حتى تحتاج للتحويل." if ar else
                     f"For cold storage: create a fresh EVM EOA (nonce = 0), transfer {bal} {unit} to it, and do not sign outgoing transactions from it until spending."),
                    ("للمشاريع والخزائن: انقل الأصول إلى Safe Multisig أو حساب ERC-4337 قابل لترقية التحقق التشفيري." if ar else
                     "For treasuries/teams: migrate custody to a Safe Multisig or ERC-4337 smart account with upgradeable signature validation."),
                    ("أعد فحص العنوان الجديد هنا للتأكد من أن Nonce = 0 والمفتاح العام غير مكشوف." if ar else
                     "Re-check the new address here to verify nonce = 0 and public key unexposed."),
                ],
            }
        return {
            "priority": "critical",
            "headline": (f"رصيد نشط ({bal} {unit}) في عنوان مفتاحه العام ظاهر على {net}" if ar else
                         f"Active balance ({bal} {unit}) in an address-is-key account on {net}"),
            "steps": [
                ("وزّع الأرصدة الكبيرة ولا تحتفظ بكل السيولة في حساب واحد مكشوف التوقيع منذ الإنشاء." if ar else
                 "Split large balances and avoid concentrating long-term treasury funds in a single exposed-key account."),
                ("استخدم توقيعاً متعدداً (Multisig) ومراقبة مستمرة لمقترحات الترقية الكمومية للشبكة." if ar else
                 "Use multisig custody where supported and monitor the network's post-quantum upgrade roadmap."),
            ],
        }
    if live_check.get("pubkey_exposed"):
        return {
            "priority": "medium",
            "headline": ("المفتاح العام مكشوف سابقاً (الرصيد حالياً 0) — لا تعد استخدام العنوان" if ar else
                         "Key previously exposed (balance is 0) — do not reuse this address"),
            "steps": [
                ("أزل هذا العنوان من أي فواتير أو دفعات قادمة؛ استخدم عنواناً جديداً غير مكشوف لكل إيداع جديد." if ar else
                 "Retire this address from future deposits or invoices; generate a fresh unspent address for new funds."),
            ],
        }
    return {
        "priority": "ok",
        "headline": ("وضع الحماية جيد حالياً: المفتاح العام غير مكشوف على السلسلة" if ar else
                     "Good posture today: public key is not exposed on-chain"),
        "steps": [
            ("حافظ على بقاء الإنفاق الصادر = 0 لهذا العنوان؛ عند أول إنفاق مستقبلي انقل كامل الرصيد الباقي لعنوان جديد." if ar else
             "Keep outgoing spends at 0 for this address; whenever you spend from it later, sweep all remaining change to a fresh address."),
        ],
    }


def _append_live_findings(findings: list, live_check: dict, address_kind: str, L: str, score: int) -> int:
    ar = L == "ar"
    if live_check.get("is_contract"):
        findings.insert(0, {
            "sev": "info",
            "title": ("فحص حيّ على الشبكة: عقد ذكي" if ar else "Live on-chain check: Smart contract"),
            "text": (f"العنوان عقد ذكي مفعّل على {live_check['network']} (الرصيد: {live_check['balance']} {live_check['balance_unit']}). العقد لا يملك مفتاحاً خاصاً واحداً، لكن مفاتيح الإدارة والمالكين تبقى غالباً ECDSA." if ar else
                     f"This address is a deployed smart contract on {live_check['network']} (balance: {live_check['balance']} {live_check['balance_unit']}). Contracts do not have a single private key, though owner/admin keys are usually ECDSA.")
        })
        return score

    if live_check.get("pubkey_exposed"):
        if live_check.get("address_reused"):
            score = min(100, max(score, 85))
            findings.insert(0, {
                "sev": "high",
                "title": ("فحص حيّ: المفتاح العام مكشوف مع رصيد نشط!" if ar else "Live check: Public key EXPOSED with active balance!"),
                "text": (f"تم رصد {live_check['spent_txo_count']} معاملة صادرة ورصيد حالي {live_check['balance']} {live_check['balance_unit']} على {live_check['network']}. إعادة استخدام العنوان بعد الإنفاق تكشف المفتاح العام نهائياً على السلسلة." if ar else
                         f"Detected {live_check['spent_txo_count']} outgoing spend(s) and a remaining balance of {live_check['balance']} {live_check['balance_unit']} on {live_check['network']}. Reusing an address after spending leaves its raw public key permanently exposed on-chain.")
            })
        elif address_kind == "evm":
            if live_check.get("has_balance"):
                score = min(100, max(score, 80))
            findings.insert(0, {
                "sev": "high",
                "title": ("فحص حيّ: المفتاح العام مكشوف على الشبكة (Nonce > 0)" if ar else "Live check: Public key EXPOSED on-chain (Nonce > 0)"),
                "text": (f"وقّع هذا الحساب {live_check['tx_count']} معاملة على {live_check['network']} (الرصيد: {live_check['balance']} {live_check['balance_unit']}). يمكن استخراج المفتاح العام secp256k1 مباشرة من توقيع المعاملات." if ar else
                         f"This EOA has signed {live_check['tx_count']} transaction(s) on {live_check['network']} (balance: {live_check['balance']} {live_check['balance_unit']}). Its raw secp256k1 public key is recoverable from on-chain signatures.")
            })
        else:
            findings.insert(0, {
                "sev": "high",
                "title": ("فحص حيّ: المفتاح العام ظاهر على السلسلة" if ar else "Live check: Public key visible on-chain"),
                "text": (f"نوع العنوان يضع المفتاح العام مباشرة على {live_check['network']} (الرصيد: {live_check['balance']} {live_check['balance_unit']})." if ar else
                         f"This address format places the public key directly on {live_check['network']} (balance: {live_check['balance']} {live_check['balance_unit']}).")
            })
    else:
        txc = live_check.get("tx_count") or 0
        if txc > 0:
            score = max(45, score - 10)
            findings.insert(0, {
                "sev": "low",
                "title": ("فحص حيّ: المفتاح العام غير مكشوف بعد (لم يُنفق منه)" if ar else "Live check: Public key NOT exposed yet (never spent)"),
                "text": (f"العنوان يحتوي على {txc} معاملة واردة ورصيد {live_check['balance']} {live_check['balance_unit']} على {live_check['network']} ولم يوقّع أي إنفاق صادر بعد؛ المفتاح العام ما زال مخفياً خلف الهاش." if ar else
                         f"Address has {txc} incoming tx(s) and {live_check['balance']} {live_check['balance_unit']} on {live_check['network']} with 0 outgoing spends; the raw public key remains hidden behind its hash.")
            })
        else:
            findings.insert(0, {
                "sev": "info",
                "title": ("فحص حيّ: عنوان جديد بدون نشاط على السلسلة" if ar else "Live check: Unused address (no on-chain activity)"),
                "text": (f"لم يُسجَّل أي إنفاق أو معاملات لهذا العنوان على {live_check['network']} حتى الآن؛ المفتاح العام غير منشور على السلسلة." if ar else
                         f"No transactions or spends found for this address on {live_check['network']} yet; no public key is published on-chain.")
            })
    return score


def _asset_result(asset, lang, key_model=None, address_kind=None, address=None, live_check=None):
    k = kb()
    L = "ar" if lang == "ar" else "en"
    km = key_model or asset["key_model"]
    family = asset["family"]
    score = _score(family, km, asset["readiness"])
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
    for n in ([] if address_kind == "evm" else asset.get("notes", [])):
        findings.append({"sev": "info", "title": "", "text": n[L]})
    if address_kind:
        if live_check:
            score = _append_live_findings(findings, live_check, address_kind, L, score)
        else:
            findings.append({"sev": "info",
                             "title": "فحص صيغة العنوان (بدون استعلام حي لهذه السلسلة)" if L == "ar" else "Format check (no live lookup for this chain)",
                             "text": ("النطاق الحيّ يدعم حالياً Bitcoin وLitecoin وEthereum وSolana؛ هذه النتيجة مبنية على نوع العنوان وصيغته." if L == "ar" else
                                      "Live on-chain lookup currently supports Bitcoin, Litecoin, Ethereum, and Solana; this readout is based on the address format.")})
        if address_kind == "evm" and not (live_check and live_check.get("status") == "ok"):
            findings.append({"sev": "info",
                             "title": "عقد أم حساب؟" if L == "ar" else "Contract or account?",
                             "text": ("عنوان 0x قد يكون حساباً خارجياً أو عقداً ذكياً على أي سلسلة EVM (إيثيريوم، BNB، أفالانش C…). العقد نفسه بلا مفتاح خاص، لكن مفاتيح المالك أو الإدارة غالباً ECDSA secp256k1." if L == "ar" else
                                      "A 0x address can be an externally owned account or a smart contract on any EVM chain (Ethereum, BNB, Avalanche C…). A contract has no private key, but its owner or admin keys are usually ECDSA secp256k1.")})
    level = _level(score)
    readiness_level = rd["level"]
    out = {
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
    if live_check:
        out["live_check"] = live_check
        out["remediation"] = _build_remediation(live_check, address_kind, L)
    if asset.get("live_coin_lookup"):
        out["live_coin_lookup"] = asset["live_coin_lookup"]
    return out


def audit_portfolio(raw_addresses, lang="ar", live=True, max_items=10):
    """Audit up to 10 public wallet/contract addresses concurrently and summarize exposed vs shielded balances."""
    L = "ar" if lang == "ar" else "en"
    if isinstance(raw_addresses, str):
        tokens = [t.strip() for t in re.split(r"[\s,;]+", raw_addresses) if t.strip()]
    else:
        tokens = [str(t).strip() for t in (raw_addresses or []) if str(t).strip()]
    seen = []
    for t in tokens:
        if t not in seen:
            seen.append(t[:MAX_QUERY])
        if len(seen) >= max_items:
            break

    items = []
    invalid = []
    valid_addrs = []
    for addr in seen:
        if detect_address(addr):
            valid_addrs.append(addr)
        else:
            invalid.append(addr)

    def _scan_one(addr):
        return analyze(addr, L, live=live)

    results = []
    if valid_addrs:
        with cf.ThreadPoolExecutor(max_workers=min(5, len(valid_addrs))) as pool:
            results = list(pool.map(_scan_one, valid_addrs))

    exposed_count = 0
    shielded_count = 0
    contract_count = 0
    totals: dict[str, dict[str, float]] = {}

    for r in results:
        lc = r.get("live_check") or {}
        is_c = bool(lc.get("is_contract"))
        exposed = bool(lc.get("pubkey_exposed")) if lc else (r.get("key_model") == "address_is_key")
        if is_c:
            contract_count += 1
        elif exposed:
            exposed_count += 1
        else:
            shielded_count += 1

        unit = lc.get("balance_unit")
        bal = float(lc.get("balance") or 0.0) if lc else 0.0
        if unit:
            bucket = totals.setdefault(unit, {"exposed": 0.0, "shielded": 0.0, "contract": 0.0})
            if is_c:
                bucket["contract"] = round(bucket["contract"] + bal, 8)
            elif exposed:
                bucket["exposed"] = round(bucket["exposed"] + bal, 8)
            else:
                bucket["shielded"] = round(bucket["shielded"] + bal, 8)

        rem = r.get("remediation") or {}
        items.append({
            "address": r["query_display"],
            "address_label": r.get("address_label"),
            "network": lc.get("network") or (r.get("asset") or {}).get("symbol"),
            "score": r["score"],
            "level": r["level"],
            "pubkey_exposed": exposed,
            "is_contract": is_c,
            "balance": lc.get("balance"),
            "balance_unit": unit,
            "tx_count": lc.get("tx_count"),
            "priority": rem.get("priority") or ("critical" if exposed else "ok"),
            "headline": rem.get("headline") or "",
        })

    return {
        "count": len(items),
        "invalid": invalid,
        "exposed_count": exposed_count,
        "shielded_count": shielded_count,
        "contract_count": contract_count,
        "totals_by_unit": totals,
        "items": items,
    }


def analyze(query, lang="ar", live=True):
    L = "ar" if lang == "ar" else "en"
    q = (query or "").strip()[:MAX_QUERY]
    if not q:
        return None
    kind = detect_address(q)
    if kind:
        asset_id, km, _, _ = ADDRESS_INFO[kind]
        asset = next(a for a in kb()["assets"] if a["id"] == asset_id)
        lc = live_address_check(kind, q) if live else None
        return _asset_result(asset, L, key_model=km, address_kind=kind, address=q, live_check=lc)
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
    if live:
        live_asset = lookup_live_coin(q)
        if live_asset:
            return _asset_result(live_asset, L)
    return {"kind": "unknown", "query_display": q}


def asset_list(lang="ar"):
    L = "ar" if lang == "ar" else "en"
    return [{"symbol": a["symbol"], "name": a["name"][L]} for a in kb()["assets"]]


def api_payload(query, lang="en", live=True):
    """Single source for the JSON served by GET /api/crypto-check, MCP check_crypto_quantum and the A2A crypto-check skill."""
    query = (query or "").strip()[:MAX_QUERY]
    return {"query": query, "kb_version": kb()["version"],
            "disclaimer": "Live on-chain exposure & cryptographic readiness check, not a full smart-contract audit.",
            "result": analyze(query, "ar" if lang == "ar" else "en", live=live)}


def extract_query(text):
    """Pick the part of a free-text sentence that the analyzer recognises (address, coin or algorithm); else the text itself."""
    text = (text or "").strip()
    if not text or analyze(text, "en", live=False)["kind"] != "unknown":
        return text[:MAX_QUERY]
    words = [w.strip(".,;:!?()[]{}\"'\u061f\u060c") for w in text.split()]
    words = [w for w in words if w]
    for size in (3, 2, 1):
        for i in range(len(words) - size + 1):
            cand = " ".join(words[i:i + size])
            for c in (cand, cand[2:] if cand.startswith("\u0627\u0644") else None):  # Arabic definite article
                if c and analyze(c, "en", live=False)["kind"] != "unknown":
                    return c[:MAX_QUERY]
    return text[:MAX_QUERY]
