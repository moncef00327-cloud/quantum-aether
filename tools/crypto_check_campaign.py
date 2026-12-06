"""Prepare launch posts and review recent X nominations and promotion opportunities.

Run with python -m tools.crypto_check_campaign. Use --launch for launch drafts
without contacting X. The default command uses the existing X credentials.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode

import crypto_check
from tools import crypto_check_seo
from tools import x_autopost


HASHTAG = "#QACoinCheck"
BASE = "https://ather-quantum.com/crypto-check"
X_REPORT_NAME = "crypto-check-x.json"
X_STATUS_NAME = "crypto-check-x-status.json"
SELF_HANDLES = {"aether_quantum", "quantumaether", "quantum_aether", "atherquantum"}
DISCOVERY = (
    '("quantum computing" OR "post-quantum" OR "Shor" OR "الحوسبة الكمومية") '
    '(bitcoin OR ethereum OR crypto OR بيتكوين OR إيثيريوم) -is:retweet -#QACoinCheck'
)


def result_url(symbol, lang):
    return f"{BASE}?{urlencode({'lang': lang, 'q': symbol, 'utm_source': 'coin-challenge'})}#cc-result"


def launch_posts(symbol):
    ar = crypto_check.analyze(symbol, "ar")
    en = crypto_check.analyze(symbol, "en")
    if en["kind"] != "asset":
        raise ValueError("Choose a supported coin ticker.")
    symbol = en["asset"]["symbol"]
    levels = {"high": ("مرتفع", "high"), "medium": ("متوسط", "medium"), "low": ("منخفض", "low")}
    ar_level, en_level = levels[en["level"]]
    return {
        "ar": f"{symbol} يستخدم {ar['family_label']}. التعرّض الكمومي المقدّر: {ar_level}. "
              f"أي عملة نفحص بعدها؟ اكتب رمزها مسبوقًا بـ $ مع {HASHTAG}. {result_url(symbol, 'ar')}",
        "en": f"{symbol} uses {en['family_label']}. Estimated quantum exposure: {en_level}. "
              f"Which coin should we check next? Post its $ticker with {HASHTAG}. {result_url(symbol, 'en')}",
    }


class XSearchError(RuntimeError):
    def __init__(self, status, payload):
        self.status = status
        self.reason = None
        if status == 402 and isinstance(payload, dict):
            problem = " ".join(str(payload.get(field, "")) for field in ("type", "title", "detail")).lower()
            if "creditsdepleted" in problem or "credits depleted" in problem:
                self.reason = "credits_depleted"
        super().__init__(f"X recent search failed (HTTP {status}).")


def search(query, creds):
    params = urlencode({
        "query": query,
        "max_results": 25,
        "tweet.fields": "lang,public_metrics,author_id",
        "expansions": "author_id",
        "user.fields": "username",
    })
    status, payload = x_autopost._oauth_get(f"https://api.x.com/2/tweets/search/recent?{params}", creds)
    if status != 200 or not isinstance(payload, dict):
        raise XSearchError(status, payload)
    users = {u["id"]: u["username"] for u in payload.get("includes", {}).get("users", [])}
    for post in payload.get("data") or []:
        handle = users.get(post.get("author_id"), "")
        post_id = post.get("id", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{1,15}", handle) or handle.lower() in SELF_HANDLES:
            continue
        if re.fullmatch(r"[0-9]+", post_id):
            yield {**post, "url": f"https://x.com/{handle}/status/{post_id}"}


def campaign_report(nominations, discussions):
    votes = Counter()
    voters = set()
    for post in sorted(nominations, key=lambda row: int(row["id"]), reverse=True):
        author = post["author_id"]
        tickers = set(re.findall(r"(?<!\w)\$([A-Za-z][A-Za-z0-9]{0,11})\b", post["text"].upper()))
        if len(tickers) == 1 and author not in voters:
            votes.update(tickers)
            voters.add(author)

    opportunities = []
    for post in discussions:
        lang = "ar" if post.get("lang") == "ar" else "en"
        text = post["text"]
        if not re.search(r"[?؟]|\b(how|what about|can quantum)\b|هل|كيف", text, re.IGNORECASE):
            continue
        for coin in crypto_check.asset_list("en"):
            pattern = rf"(?<!\w){re.escape(coin['name'])}(?!\w)|\${re.escape(coin['symbol'])}\b"
            arabic_coin = {"BTC": "بيتكوين", "ETH": "إيثيريوم"}.get(coin["symbol"])
            if re.search(pattern, text, re.IGNORECASE) or arabic_coin and arabic_coin in text:
                symbol = coin["symbol"]
                break
        else:
            continue
        draft = launch_posts(symbol)[lang].split(" " + ("أي عملة" if lang == "ar" else "Which coin"), 1)[0]
        opportunities.append({"url": post["url"], "question": text,
                              "reply_draft": f"{draft} {result_url(symbol, lang)}"})
    return {"recent_nominations": dict(votes.most_common()), "opportunities": opportunities}


def save_report(data_dir, filename, report):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=data_dir, delete=False) as output:
        temporary = Path(output.name)
        try:
            json.dump(report, output, ensure_ascii=False)
            output.flush()
            temporary.chmod(0o644)
            temporary.replace(data_dir / filename)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--launch", metavar="TICKER", help="Print bilingual launch drafts for this coin.")
    modes.add_argument("--seo", action="store_true", help="Crawl the site's editorial sitemap.")
    parser.add_argument("--limit", type=int, default=24, help="Max editorial pages for --seo (1–100).")
    parser.add_argument("--data-dir", type=Path, help="Save the SEO or X snapshot to the dashboard data directory.")
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error("--limit must be between 1 and 100.")
    if args.data_dir and args.launch:
        parser.error("--data-dir saves crawl results, not launch drafts.")
    try:
        if args.seo:
            report = crypto_check_seo.crawl(args.limit)
        elif args.launch:
            report = launch_posts(args.launch)
        else:
            path = os.environ.get("QA_X_CREDS_PATH", x_autopost.CRED_PATH)
            creds = x_autopost.load_credentials(path)
            if not creds:
                parser.error("Valid X credentials are required for recent search.")
            report = campaign_report(search(f"{HASHTAG} -is:retweet", creds), search(DISCOVERY, creds))
            report["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if args.data_dir:
            filename = crypto_check_seo.REPORT_NAME if args.seo else X_REPORT_NAME
            save_report(args.data_dir, filename, report)
            if not args.seo:
                (args.data_dir / X_STATUS_NAME).unlink(missing_ok=True)
    except XSearchError as error:
        if args.data_dir:
            save_report(args.data_dir, X_STATUS_NAME, {
                "attempted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "http_status": error.status,
                "reason": error.reason,
            })
        parser.exit(1, f"{error}\n")
    except (ValueError, RuntimeError, OSError, crypto_check_seo.ElementTree.ParseError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
