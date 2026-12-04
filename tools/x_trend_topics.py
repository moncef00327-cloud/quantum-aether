"""Rank relevant X signals and match them to reviewed Quantum Aether posts."""
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

from adoption_pulse import SPAM_PATTERNS

BRIEFS_PATH = Path(__file__).resolve().parents[1] / "data" / "x_editorial_briefs.json"
CHANNELS = {
    "ar": ('("التشفير ما بعد الكم" OR "التشفير المقاوم للكم" OR ("ساما" "التشفير")) lang:ar', (
        "التشفير ما بعد الكم", "التشفير المقاوم للكم", "ساما", "Anthropic", "ML-KEM")),
    "tls": ('("X25519MLKEM768" OR ("ML-KEM" "TLS") OR ("post-quantum" "TLS"))', (
        "X25519MLKEM768", "ML-KEM", "post-quantum TLS", "OpenSSL")),
    "mcp": ('("MCP server" OR "Model Context Protocol") ("TLS" OR "transport security")', (
        "MCP server", "Model Context Protocol", "TLS", "transport security")),
}
SELF_HANDLES = {"aether_quantum", "quantumaether", "quantum_aether", "atherquantum"}


def summarize(channel, document):
    _, terms = CHANNELS[channel]
    users = {u["id"]: u["username"] for u in (document.get("includes") or {}).get("users", [])}
    ranked = []
    for item in document.get("data") or []:
        handle = users.get(item.get("author_id"), "").casefold()
        content = (item.get("text") or "").casefold()
        if not re.fullmatch(r"[a-z0-9_]{1,15}", handle) or handle in SELF_HANDLES:
            continue
        if not re.fullmatch(r"[0-9]+", str(item.get("id", ""))) or any(bad in content for bad in SPAM_PATTERNS):
            continue
        matches = [term for term in terms if term.casefold() in content]
        if not matches:
            continue
        counts = item.get("public_metrics") or {}
        score = sum(int(counts.get(key) or 0) * weight for key, weight in (
            ("like_count", 1), ("retweet_count", 2), ("reply_count", 1), ("quote_count", 2)))
        if score < 2:
            continue
        ranked.append({"url": f"https://x.com/{handle}/status/{item['id']}", "score": score,
                       "keywords": matches, "text": content[:1000]})
    return sorted(ranked, key=lambda row: row["score"], reverse=True)[:5]


def fetch(fetch_x, creds):
    results = {}
    for channel, (query, _) in CHANNELS.items():
        params = urlencode({"query": query + " -is:retweet -is:reply", "max_results": 10,
                            "sort_order": "relevancy", "tweet.fields": "public_metrics,author_id",
                            "expansions": "author_id", "user.fields": "username"})
        status, doc = fetch_x(f"https://api.x.com/2/tweets/search/recent?{params}", creds)
        if status != 200 or not isinstance(doc, dict):
            if status in (401, 402, 403, 429):
                break
            continue
        results[channel] = summarize(channel, doc)
    return results


def public_summary(signal):
    scores = Counter()
    seen = set()
    for rows in signal.values():
        for row in rows:
            for term in row["keywords"]:
                key = (row["url"], term)
                if key not in seen:
                    scores[term] += row["score"]
                    seen.add(key)
    return scores.most_common(8)


def pick(signal, day, used_ids):
    try:
        briefs = json.loads(BRIEFS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    choices = []
    for entry in briefs:
        if entry["id"] in used_ids or entry["expires"] < day:
            continue
        score = max((row["score"] for rows in signal.values() for row in rows
                     if all(any(word.casefold() in row["text"] for word in group)
                            for group in entry["signals"])), default=0)
        if score and 0 < len(entry["post"]) <= 280 and 0 < len(entry["reply"]) <= 280:
            choices.append((score, entry))
    return max(choices, key=lambda choice: choice[0])[1] if choices else None
