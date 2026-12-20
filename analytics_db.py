# analytics_db.py
# إحصاءات زيارات بسيطة تحترم الخصوصية: لا عناوين IP ولا ملفات تعريف (كوكيز).
# الزائر الفريد يُحسب ببصمة يومية (IP + المتصفح + ملح + التاريخ) لا يمكن ربطها بين الأيام.
import bisect
import gzip
import ipaddress
import os
import re
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS pageviews (
    day       TEXT NOT NULL,
    path      TEXT NOT NULL,
    referrer  TEXT NOT NULL,
    visitor   TEXT NOT NULL,
    is_bot    INTEGER NOT NULL,
    is_test   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS pageviews_day ON pageviews (day);
"""

BOT_RE = re.compile(
    r"bot|crawl|spider|slurp|curl|wget|python|httpclient|go-http|java/|headless|scan|censys|"
    r"preview|monitor|verification|facebookexternalhit|embedly|whatsapp|telegram|"
    r"playwright|puppeteer|selenium|phantomjs|lighthouse|pagespeed|gtmetrix|pingdom|uptimerobot|"
    r"ahrefs|semrush|mj12|dotbot|bytespider|petalbot|claudebot|gptbot|chatgpt-user|oai-searchbot|"
    r"perplexitybot|applebot|bingpreview|reflectionbot|meta-externalagent|amazonbot|anthropic-ai|"
    r"ccbot|diffbot|scrapy|httpx|aiohttp",
    re.I,
)
# Known stealth headless-browser crawler CIDRs (Meta/AS32934 crawlers that execute JS
# and post /api/pv with plain desktop Chrome User-Agents and no bot marker).
STEALTH_BOT_NETS = (
    ipaddress.ip_network("57.141.0.0/16"),
    ipaddress.ip_network("69.63.176.0/20"),
    ipaddress.ip_network("69.171.224.0/19"),
    ipaddress.ip_network("173.252.64.0/18"),
)


def is_bot_ip(ip):
    """True when the client IP falls inside a known stealth headless crawler CIDR."""
    raw = (ip or "").strip()
    if not raw:
        return False
    try:
        addr = ipaddress.ip_address(raw)
        if getattr(addr, "ipv4_mapped", None) is not None:
            addr = addr.ipv4_mapped
    except ValueError:
        return False
    return any(addr in net for net in STEALTH_BOT_NETS)


# 2026-12-20: headless crawlers on cloud servers fake phone/desktop browsers (e.g. ~27 "visitors"/day on /adoption
# from AWS us-west-2 with iPhone/Galaxy UAs and no referrer). People do not browse from these server networks, so a
# page view from them counts as a bot. Analytics only: nothing is blocked. Microsoft 8075 and Google 15169 are left out
# on purpose (company egress and browser proxies carry real people).
CLOUD_ASNS = frozenset({
    16509, 14618,   # Amazon AWS
    396982,         # Google Cloud
    14061,          # DigitalOcean
    24940,          # Hetzner
    16276,          # OVH
    20473,          # Vultr / Choopa
    63949,          # Akamai Connected Cloud (Linode)
    31898,          # Oracle Cloud
    45102,          # Alibaba Cloud
    132203,         # Tencent Cloud
})
ASN_DB_PATH = os.environ.get("QS_ASN_DB", "/var/lib/quantum_saas/ip2asn-v4.tsv.gz")
_cloud = {"starts": None, "ends": None, "loading": False}
_cloud_lock = threading.Lock()


def _load_cloud_ranges(path):
    """Only the cloud ASNs' IPv4 ranges (a few thousand), not the whole 540k-row table: small in every worker."""
    rows = []
    try:
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.split("\t", 3)
                if len(parts) < 3 or not parts[2].isdigit() or int(parts[2]) not in CLOUD_ASNS:
                    continue
                try:
                    rows.append((int(ipaddress.IPv4Address(parts[0])), int(ipaddress.IPv4Address(parts[1]))))
                except ValueError:
                    continue
    except OSError:
        rows = []
    rows.sort()
    return [r[0] for r in rows], [r[1] for r in rows]


def _ensure_cloud_ranges():
    with _cloud_lock:
        if _cloud["starts"] is not None or _cloud["loading"]:
            return
        _cloud["loading"] = True

    def load():
        starts, ends = _load_cloud_ranges(ASN_DB_PATH)
        _cloud["ends"] = ends
        _cloud["starts"] = starts

    threading.Thread(target=load, daemon=True).start()


def is_cloud_ip(ip):
    """True when the IPv4 address belongs to a cloud/server network (CLOUD_ASNS). False while the table loads."""
    if _cloud["starts"] is None:
        _ensure_cloud_ranges()
        return False
    try:
        addr = ipaddress.ip_address((ip or "").strip())
        if getattr(addr, "ipv4_mapped", None) is not None:
            addr = addr.ipv4_mapped
        if addr.version != 4:
            return False
        value = int(addr)
    except ValueError:
        return False
    i = bisect.bisect_right(_cloud["starts"], value) - 1
    return i >= 0 and value <= _cloud["ends"][i]


def is_bot_request(ua, ip="", wd=False, is_prefetch=False):
    return ((not ua) or bool(BOT_RE.search(ua)) or bool(wd) or bool(is_prefetch) or is_bot_ip(ip)
            or is_cloud_ip(ip))
TRACKED_PREFIXES = ("/", "/monitoring", "/guides", "/study", "/research", "/scan/", "/deadlines", "/site/", "/adoption", "/compare",
                    "/pricing", "/business", "/agency", "/sample-report", "/audit", "/banks", "/reports", "/analytics",
                    "/exposure", "/gravity", "/tools", "/agents", "/press", "/transparency", "/scanning", "/data-license",
                    "/executive-brief/", "/verify/", "/partners")
# Exact pages that cannot be prefixes: "/index" would also match /index.csv, /index.json and /index/panel.csv
# (downloads, not pages). The PQ-TLS Index /index (en/ar/de via ?lang=) was not counted before 2026-11-21.
TRACKED_EXACT = frozenset({"/index", "/crypto-check"})


def init(conn):
    conn.executescript(SCHEMA)


def normalize_path(path):
    """يجمع صفحات النتائج في مسار واحد ولا يتتبع الصفحات الخاصة."""
    if path.startswith(("/report/", "/monitor/", "/admin", "/api/", "/static/", "/badge/", "/exposure/claim/")):
        return None
    if path.startswith("/scan/"):
        return "/scan/*"
    if path == "/scan":  # the result of a failed scan form (POST /scan) is rendered here
        return "/scan"
    if path == "/" or path in TRACKED_EXACT or path.startswith(TRACKED_PREFIXES[1:]):
        return path
    return None


def referrer_host(referrer, own_host):
    if not referrer:
        return "(direct)"
    m = re.match(r"^https?://([^/:?#]+)", referrer)
    if not m:
        return "(other)"
    host = m.group(1).lower().removeprefix("www.")
    if host == own_host.removeprefix("www."):
        return "(internal)"
    # تجميع روابط الشبكات الاجتماعية المختصرة
    return {"t.co": "x.com", "old.reddit.com": "reddit.com", "out.reddit.com": "reddit.com",
            "lnkd.in": "linkedin.com", "l.facebook.com": "facebook.com", "m.facebook.com": "facebook.com"}.get(host, host)


def utm_source(value):
    """قيمة utm_source منظَّفة (حروف وأرقام و . _ - فقط، 40 حرفاً)، تُسجَّل كمصدر «utm:القيمة»."""
    if not value:
        return None
    clean = re.sub(r"[^a-z0-9._-]", "", value.strip().lower())[:40]
    return f"utm:{clean}" if clean else None


# مصادر تُعرض كسطر واحد في لوحة الإدارة (بيانات الجدول الخام لا تتغير).
# الزائر نفسه لا يُحسب مرتين لو جاء من أكثر من صيغة للمصدر نفسه في اليوم نفسه.
SOURCE_GROUPS = (
    ("LinkedIn", re.compile(r"^(utm:(linked|lnkd|li$)|linkedin\.com$|lnkd\.in$)")),
    ("Facebook", re.compile(r"^(utm:(facebook|fb$|meta$)|facebook\.com$|fb\.com$)")),
    ("X", re.compile(r"^(utm:(twitter|x$)|x\.com$|twitter\.com$)")),
    ("Reddit", re.compile(r"^(utm:reddit|reddit\.com$)")),
)


def source_group(source):
    for name, rx in SOURCE_GROUPS:
        if rx.match(source):
            return name
    return source


def grouped_referrers(conn, where, args, limit=15):
    seen = {}
    for src, key in conn.execute(f"SELECT referrer, visitor || day FROM pageviews WHERE {where} AND referrer != '(internal)'", args):
        seen.setdefault(source_group(src), set()).add(key)
    rows = sorted(({"referrer": k, "visitors": len(v)} for k, v in seen.items()), key=lambda r: (-r["visitors"], r["referrer"]))
    return rows[:limit]


def record(conn, day, path, referrer, visitor, is_bot, is_test=False):
    with conn:
        conn.execute("INSERT INTO pageviews (day, path, referrer, visitor, is_bot, is_test) VALUES (?, ?, ?, ?, ?, ?)",
                     (day, path, referrer, visitor, int(is_bot), int(is_test)))


def summary(conn, since_day):
    q = lambda sql, *a: [dict(r) for r in conn.execute(sql, (since_day, *a)).fetchall()]
    humans = "is_bot = 0 AND is_test = 0 AND day >= ?"
    return {
        "daily": q(f"SELECT day, COUNT(*) AS views, COUNT(DISTINCT visitor) AS visitors FROM pageviews"
                   f" WHERE {humans} GROUP BY day ORDER BY day DESC"),
        "referrers": grouped_referrers(conn, humans, (since_day,)),
        "pages": q(f"SELECT path, COUNT(*) AS views FROM pageviews WHERE {humans} GROUP BY path ORDER BY views DESC LIMIT 15"),
        "bots": conn.execute("SELECT COUNT(*) FROM pageviews WHERE is_bot = 1 AND is_test = 0 AND day >= ?", (since_day,)).fetchone()[0],
        "funnel": {
            "visitors": conn.execute(f"SELECT COUNT(DISTINCT visitor || day) FROM pageviews WHERE {humans}", (since_day,)).fetchone()[0],
            "scan_pages": conn.execute(f"SELECT COUNT(DISTINCT visitor || day) FROM pageviews WHERE {humans} AND path = '/scan/*'", (since_day,)).fetchone()[0],
            "monitoring_page": conn.execute(f"SELECT COUNT(DISTINCT visitor || day) FROM pageviews WHERE {humans} AND path = '/monitoring'", (since_day,)).fetchone()[0],
        },
    }


def prune(conn, before_day):
    with conn:
        conn.execute("DELETE FROM pageviews WHERE day < ?", (before_day,))
        conn.execute("DELETE FROM events WHERE day < ?", (before_day,))


# ---------------------------------------------------------------- أحداث داخل الصفحة (بلا كوكيز)
# نعرف بها هل يحاول الزائر الفحص أصلاً: لمس الخانة، الكتابة، مثال، إرسال، ظهور النتيجة...
EVENT_NAMES = ("focus", "type", "example", "submit", "result", "lang", "monitoring_cta", "buy_click",
               "share", "badge_copy", "sample_report", "error", "scan_cta", "alert_signup", "agency_cta",
               # command UI (2026-11-09): tab switches and outbound links
               "tab_scanner", "tab_tracker", "tab_monitor", "tab_guides", "tab_business", "tab_llm",
               "business_cta", "agents_cta", "explore",
               "disc_start", "disc_email", "cfg_copy",
               "trial_start", "page_view", "scan_started", "scan_completed", "offer_impression",
               "trial_cta_clicked", "signup_completed", "monitoring_activated", "checkout_started",
               "subscription_completed", "monitor_plans_click", "monitor_billing_ready",  # مسار التحويل وقياس تجربة العرض
               "trial_created", "subscription_start", "subscription_active",
               "checkout_start", "purchase_complete",  # أحداث الخادم بعد إنشاء الطلب أو تأكيد الدفع
               "qes_buy", "buy_cta_top", "cbom_download", "cbom_sample",  # درجة التعرّض وعرض التقرير (2026-11-21)
               "agency_start", "agency_paid",  # تحويلات باقة تقارير العملاء لمقدمي الخدمات
               "history_csv", "evidence_pdf", "fix_copy",  # تنزيل سجل الفحوص من لوحة المراقبة
               "seed_add",  # إضافة نطاق أساسي لجرد الأصول
               # 2026-11-14: names already sent by pages/server but dropped until now, and the trial-first CTA
               "trial_cta", "audit_cta", "scan_summary_sent", "exec_brief", "audit_checkout_start",
               "audit_sample_open", "audit_payment_complete",
               # 2026-11-14: trial funnel detail: passed browser checks / blocked in the browser / rejected by the server
               "trial_submit", "trial_invalid", "trial_failed",
               # 2026-12-05: paid-subscription funnel (CTA click -> billing form -> PayPal button render/click/approve/error)
               "sub_cta_click", "billing_form_start", "paypal_render", "paypal_click", "paypal_approve",
               "paypal_cancel", "paypal_error", "fix_unlock_buy", "more_options_open", "urgent_f_call_click",
               # 2026-12-08: free 1-page-PDF capture funnel (block seen -> CTA click -> submit); the success
               # event scan_summary_sent already existed, but these earlier stages were never measured.
               "summary_impression", "summary_cta", "summary_submit",
               # 2026-12-17: free comparison PDF (several domains / one country's banks): seen -> submit -> sent
               "compare_impression", "compare_submit", "compare_summary_sent")
EVENTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    day      TEXT NOT NULL,
    name     TEXT NOT NULL,
    page     TEXT NOT NULL,
    lang     TEXT NOT NULL,
    visitor  TEXT NOT NULL,
    is_bot   INTEGER NOT NULL,
    is_test  INTEGER NOT NULL DEFAULT 0,
    detail   TEXT NOT NULL DEFAULT '',
    variant  TEXT
);
CREATE INDEX IF NOT EXISTS events_day ON events (day, name);
"""


def init_events(conn):
    conn.executescript(EVENTS_SCHEMA)
    # 2026-11-14: "detail" carries a machine code (e.g. "dns_failure:example.com" for a scan error), never PII.
    if "detail" not in {row[1] for row in conn.execute("PRAGMA table_info(events)")}:
        with conn:
            conn.execute("ALTER TABLE events ADD COLUMN detail TEXT NOT NULL DEFAULT ''")
    if "variant" not in {row[1] for row in conn.execute("PRAGMA table_info(events)")}:
        with conn:
            conn.execute("ALTER TABLE events ADD COLUMN variant TEXT")
    normalize_trial_details(conn)


# 2026-11-21: trial_invalid / trial_failed detail is "source|reason" (reason may carry ":kind", e.g. bad_email:domain_only).
# Browser reasons (static/trial-form.js) and server states (monitor_trial) share one vocabulary.
TRIAL_REASONS = ("empty_email", "bad_email", "email_typo", "need_domain", "consent_missing", "bad_domain",
                 "rate_limited", "unavailable", "unknown")
_REASON_RE = "|".join(sorted(TRIAL_REASONS, key=len, reverse=True))
_GLUED_RE = re.compile(r"^([a-z0-9_.\-]*?)[:]?(" + _REASON_RE + r")((?::[a-z0-9_.\-]+)?)$")


def trial_detail(source, reason):
    """The detail value for a trial_invalid/trial_failed event."""
    return clean_detail(f"{clean_detail(source).replace('|', '') or 'none'}|{reason or 'unknown'}")


def _source_from_page(page):
    slug = (page or "").strip("/").split("/")[0]
    return {"scan": "scan_result", "site": "site_result"}.get(slug, slug) or "none"


def normalize_trial_details(conn):
    """Rewrite older trial_invalid/trial_failed rows into "source|reason" (idempotent, keeps every row):
    "scan_resultbad_email" -> "scan_result|bad_email" (the pipe used to be stripped), "empty_email" on /pricing ->
    "pricing|empty_email", a bare source "monitoring" -> "monitoring|unknown"."""
    rows = conn.execute("SELECT rowid, page, detail FROM events WHERE name IN ('trial_invalid', 'trial_failed') "
                        "AND detail NOT LIKE '%|%'").fetchall()
    if not rows:
        return 0
    with conn:
        for rowid, page, detail in rows:
            m = _GLUED_RE.match(detail or "")
            if m:
                source, reason = (m.group(1) or _source_from_page(page)), m.group(2) + m.group(3)
            else:
                source, reason = (detail or _source_from_page(page)), "unknown"
            conn.execute("UPDATE events SET detail = ? WHERE rowid = ?", (trial_detail(source, reason), rowid))
    return len(rows)


def trial_reasons(conn, since_day, limit=40):
    """Why trial forms did not go through (humans only): (event, source, reason, visitor-days, last day)."""
    rows = conn.execute("SELECT name, detail, COUNT(DISTINCT visitor || day) AS n, MAX(day) AS last_day FROM events "
                        "WHERE name IN ('trial_invalid', 'trial_failed') AND is_bot = 0 AND is_test = 0 AND day >= ? "
                        "GROUP BY name, detail ORDER BY n DESC, last_day DESC LIMIT ?", (since_day, limit)).fetchall()
    out = []
    for name, detail, n, last_day in rows:
        source, _, reason = (detail or "").partition("|")
        out.append({"event": name, "source": source or "none", "reason": reason or "unknown", "n": n, "last": last_day})
    return out


DETAIL_RE = re.compile(r"[^a-z0-9_.:|\-]")  # "|" separates source|reason in trial events (2026-11-21)


def clean_detail(value):
    """Lower-case code/domain text only (letters, digits, _ . : | -), at most 120 characters."""
    return DETAIL_RE.sub("", str(value or "").lower())[:120]


def record_event(conn, day, name, page, lang, visitor, is_bot, is_test=False, detail="", variant=None):
    """حدث واحد لكل (زائر، يوم، اسم، صفحة، تفصيل): التكرار لا يضخّم الأرقام."""
    if name not in EVENT_NAMES:
        return False
    detail = clean_detail(detail)
    if variant not in ("control", "treatment"):
        variant = None
    with conn:
        exists = conn.execute("SELECT 1 FROM events WHERE day = ? AND name = ? AND page = ? AND visitor = ? "
                              "AND (detail = ? OR ? = '') LIMIT 1", (day, name, page, visitor, detail, detail)).fetchone()
        if not exists:
            conn.execute("INSERT INTO events (day, name, page, lang, visitor, is_bot, is_test, detail, variant) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (day, name, page, lang, visitor, int(is_bot), int(is_test), detail, variant))
    return True


def error_details(conn, since_day, limit=50):
    """Most frequent scan error codes and domains (humans only), for the admin page."""
    return conn.execute("SELECT detail, COUNT(*) AS n, MAX(day) AS last_day FROM events WHERE name = 'error' AND detail != '' "
                        "AND is_bot = 0 AND is_test = 0 AND day >= ? GROUP BY detail ORDER BY n DESC, last_day DESC LIMIT ?",
                        (since_day, limit)).fetchall()


def event_funnel(conn, since_day, until_day="9999-12-31"):
    """عدد الزوار (زائر-يوم) الفريدين لكل حدث، بلا روبوتات ولا اختبارات."""
    rows = conn.execute("SELECT name, COUNT(DISTINCT visitor || day) FROM events WHERE is_bot = 0 AND is_test = 0 "
                        "AND day >= ? AND day < ? GROUP BY name", (since_day, until_day)).fetchall()
    counts = {name: 0 for name in EVENT_NAMES}
    counts.update({name: n for name, n in rows})
    return counts


def conversion_funnel_by_variant(conn, since_day, until_day="9999-12-31"):
    names = ("page_view", "offer_impression", "trial_cta_clicked", "signup_completed",
             "monitoring_activated", "checkout_started", "subscription_completed", "scan_started", "scan_completed")
    out = {arm: {name: 0 for name in names} for arm in ("control", "treatment")}
    rows = conn.execute("SELECT variant, name, COUNT(DISTINCT visitor || day) FROM events "
                        "WHERE is_bot = 0 AND is_test = 0 AND variant IN ('control','treatment') "
                        "AND day >= ? AND day < ? GROUP BY variant, name", (since_day, until_day)).fetchall()
    for arm, name, count in rows:
        if arm in out and name in out[arm]:
            out[arm][name] = count
    return out


_X_POST_KEY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-slot[0-2]")


def x_post_detail(query):
    if (query.get("utm_source") or [""])[0] != "x" or (query.get("utm_campaign") or [""])[0] != "x_daily":
        return ""
    post = (query.get("utm_content") or [""])[0]
    return "xpost:" + post if _X_POST_KEY.fullmatch(post) else ""


def monitoring_funnel(conn, since_day):
    rows = conn.execute(
        "SELECT name, COUNT(DISTINCT visitor || day) FROM events "
        "WHERE is_bot = 0 AND is_test = 0 AND day >= ? AND page = '/monitoring' GROUP BY name",
        (since_day,),
    )
    return dict(rows)


def x_post_funnel(conn, since_day, limit=30):
    """Count tagged landings and later actions from the same anonymous visitor-day."""
    rows = conn.execute("""
        WITH events_in_window AS (
            SELECT rowid AS seq, day, visitor, name, page, detail
            FROM events
            WHERE day >= ? AND is_bot = 0 AND is_test = 0
        ), touches AS (
            SELECT seq, day, visitor, detail AS post
            FROM events_in_window
            WHERE name = 'page_view' AND detail LIKE 'xpost:%'
        ), actions AS (
            SELECT e.day, e.visitor, e.name, e.page,
                   (SELECT t.post FROM touches t WHERE t.day = e.day AND t.visitor = e.visitor
                     AND t.seq <= e.seq ORDER BY t.seq DESC LIMIT 1) AS post
            FROM events_in_window e
            WHERE (e.name = 'page_view' AND e.page = '/monitoring')
               OR (e.name = 'scan_completed' AND e.page = '/scan/*')
               OR (e.name IN ('subscription_start', 'subscription_active') AND e.page = '/monitoring')
        ), attributed AS (
            SELECT day, visitor, post, 'landing' AS stage FROM touches
            UNION ALL
            SELECT day, visitor, post, name AS stage FROM actions WHERE post IS NOT NULL
        )
        SELECT substr(post, 7) AS post,
               COUNT(DISTINCT CASE WHEN stage = 'landing' THEN visitor || day END) AS landings,
               COUNT(DISTINCT CASE WHEN stage = 'scan_completed' THEN visitor || day END) AS scans,
               COUNT(DISTINCT CASE WHEN stage = 'page_view' THEN visitor || day END) AS monitoring,
               COUNT(DISTINCT CASE WHEN stage = 'subscription_start' THEN visitor || day END) AS started,
               COUNT(DISTINCT CASE WHEN stage = 'subscription_active' THEN visitor || day END) AS activated
        FROM attributed GROUP BY post ORDER BY post DESC LIMIT ?
    """, (since_day, limit))
    return [dict(zip(("post", "landings", "scans", "monitoring", "started", "activated"), row))
            for row in rows]
