"""Read-only crawl of Quantum Aether's editorial sitemap for Crypto Check SEO."""

from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

ORIGIN = "https://ather-quantum.com"
TARGET = "/crypto-check"
USER_AGENT = "QuantumAetherCryptoSEO"
REPORT_NAME = "crypto-check-seo.json"
TERMS = re.compile(r"\b(?:bitcoin|ethereum|crypto(?:currency)?|shor)\b|بيتكوين|إيثيريوم|العملات الرقمية|خوارزمية شور", re.I)


def on_site(url):
    parsed = urlsplit(url)
    return (parsed.scheme, parsed.netloc) == ("https", "ather-quantum.com")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.description = ""
        self.canonical = None
        self.robots = []
        self.main_links = []
        self.main_text = []
        self.in_title = False
        self.in_main = False
        self.ignore = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "main":
            self.in_main = True
        elif tag in ("nav", "aside", "footer", "script", "style", "template"):
            self.ignore += 1
        elif tag == "meta":
            name = (attrs.get("name") or "").lower()
            if name in ("robots", "googlebot"):
                self.robots.append(attrs.get("content") or "")
            elif name == "description":
                self.description = attrs.get("content") or ""
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        elif tag == "a" and self.in_main and not self.ignore and attrs.get("href"):
            self.main_links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "main":
            self.in_main = False
        elif tag in ("nav", "aside", "footer", "script", "style", "template"):
            self.ignore = max(0, self.ignore - 1)

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data.strip())
        if self.in_main and not self.ignore:
            self.main_text.append(data)


def crawl(limit):
    robots = RobotFileParser()

    class SiteRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not on_site(newurl) or not robots.can_fetch(USER_AGENT, newurl):
                raise HTTPError(req.full_url, code, "Redirect outside crawl scope", headers, fp)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = build_opener(SiteRedirect())

    def read(url, *, rules=True):
        if not on_site(url) or rules and not robots.can_fetch(USER_AGENT, url):
            raise ValueError(f"Outside the permitted crawl scope: {url}")
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with opener.open(request, timeout=8) as response:
            data = response.read(2_000_001)
            if len(data) > 2_000_000:
                raise ValueError(f"Response exceeds crawl limit: {url}")
            return response.geturl(), response.headers, data

    _, _, data = read(ORIGIN + "/robots.txt", rules=False)
    robots.parse(data.decode("utf-8").splitlines())
    _, _, data = read(ORIGIN + "/sitemap-pages.xml")
    urls = list(dict.fromkeys(el.text.strip() for el in
                             ElementTree.fromstring(data).findall("./{*}url/{*}loc") if el.text))
    targets = [ORIGIN + TARGET + "?lang=" + lang for lang in ("en", "ar")]
    candidates = []
    for url in urls:
        if not on_site(url) or not robots.can_fetch(USER_AGENT, url):
            continue
        parts = urlsplit(url)
        query = parse_qs(parts.query)
        if parts.path.rstrip("/") == TARGET or parts.fragment or query not in ({}, {"lang": ["en"]}, {"lang": ["ar"]}):
            continue
        candidates.append(url)

    def priority(url):
        path = urlsplit(url).path.lower()
        return (not bool(TERMS.search(path.replace("-", " "))),
                not path.startswith(("/guides", "/adoption", "/research")), len(path), url)

    pages, errors, checks, opportunities = 0, [], [], []
    for url in targets + sorted(candidates, key=priority)[:limit]:
        if pages or errors:
            sleep(max(0.25, robots.crawl_delay(USER_AGENT) or 0))
        try:
            final, headers, body = read(url)
            if headers.get_content_type() != "text/html":
                raise ValueError("Expected HTML")
            page = Page()
            page.feed(body.decode(headers.get_content_charset() or "utf-8", errors="replace"))
        except (URLError, TimeoutError, ValueError) as error:
            errors.append({"url": url, "error": str(error)})
            continue
        pages += 1
        title = " ".join(page.title).strip()
        noindex = bool(re.search(r"\b(?:noindex|none)\b", " ".join(
            page.robots + headers.get_all("X-Robots-Tag", [])).lower()))
        if url in targets:
            checks.append({"url": url, "final_url": final, "title": title,
                           "description": page.description, "canonical": page.canonical,
                           "noindex": noindex, "in_sitemap": url in urls})
            continue
        linked = any(on_site(link) and urlsplit(link).path.rstrip("/") == TARGET
                     for link in (urljoin(final, href) for href in page.main_links))
        matches = sorted({match.lower() for match in TERMS.findall(" ".join([title, *page.main_text]))})
        if matches and not linked and not noindex:
            opportunities.append({"url": final, "title": title, "terms": matches})

    return {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "pages_checked": pages, "eligible_sitemap_pages": len(candidates),
            "target_checks": checks, "errors": errors,
            "opportunities": sorted(opportunities, key=lambda row: (-len(row["terms"]), row["url"]))}
