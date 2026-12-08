"""Immediate diagnostics, 60s negative cache, and Email/DNS security review for unreachable domains."""
import concurrent.futures
import ipaddress
import re
import subprocess
import threading
import time
import urllib.parse

import quantum_vuln_scanner

FAIL_CACHE_TTL = 60.0
FAIL_CACHE_MAX = 256
_LOCK = threading.Lock()
_FAIL_CACHE = {}  # domain -> (expires_monotonic, code, message)

_SPF_ALL_RE = re.compile(r"(?:^|\s)([~\-?+]?all)(?:\s|$)", re.IGNORECASE)
_DMARC_POLICY_RE = re.compile(r"(?:^|;)\s*p\s*=\s*(none|quarantine|reject)\b", re.IGNORECASE)
_CAA_LINE_RE = re.compile(r"^\d+\s+(?:issue|issuewild|iodef)\b", re.IGNORECASE)
_MX_LINE_RE = re.compile(r"^\d+\s+([^\s]+)\s*$")


def _clean_domain(raw_domain: str) -> str:
    return quantum_vuln_scanner.normalize_domain(raw_domain)


def get_cached_failure(domain: str):
    """Return cached (code, message) if domain recently failed with connect/tls error, else None."""
    try:
        host = _clean_domain(domain)
    except quantum_vuln_scanner.ScanError:
        return None
    now = time.monotonic()
    with _LOCK:
        entry = _FAIL_CACHE.get(host)
        if not entry:
            return None
        expires, code, message = entry
        if expires <= now:
            _FAIL_CACHE.pop(host, None)
            return None
        return code, message


def remember_failure(domain: str, code: str, message: str):
    """Store temporary failure for 60s so repeated hits fail instantaneously without tying up workers."""
    try:
        host = _clean_domain(domain)
    except quantum_vuln_scanner.ScanError:
        return
    now = time.monotonic()
    with _LOCK:
        if len(_FAIL_CACHE) >= FAIL_CACHE_MAX and host not in _FAIL_CACHE:
            expired = [k for k, v in _FAIL_CACHE.items() if v[0] <= now]
            for k in expired:
                _FAIL_CACHE.pop(k, None)
            while len(_FAIL_CACHE) >= FAIL_CACHE_MAX:
                oldest = min(_FAIL_CACHE, key=lambda k: _FAIL_CACHE[k][0])
                _FAIL_CACHE.pop(oldest, None)
        _FAIL_CACHE[host] = (now + FAIL_CACHE_TTL, str(code), str(message))


def clear_failure(domain: str):
    """Remove domain from negative failure cache after a successful scan."""
    try:
        host = _clean_domain(domain)
    except quantum_vuln_scanner.ScanError:
        return
    with _LOCK:
        _FAIL_CACHE.pop(host, None)


def _run_dig(qname: str, rtype: str, timeout: float = 2.5, dns_time: int = 2) -> list:
    try:
        proc = subprocess.run(
            ["/usr/bin/dig", "+short", f"+time={dns_time}", "+tries=1", rtype, qname],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            return []
        return [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        return []


def _unquote_txt(line: str) -> str:
    s = line.strip()
    if '"' in s:
        s = re.sub(r'"\s+"', "", s).strip('"')
    return s.strip()


def _valid_ips(lines: list) -> list:
    out = []
    for line in lines:
        try:
            ipaddress.ip_address(line.strip())
            out.append(line.strip())
        except ValueError:
            continue
    return list(dict.fromkeys(out))


def _parse_mx(lines: list) -> list:
    hosts = []
    for line in lines:
        m = _MX_LINE_RE.match(line)
        if m:
            h = m.group(1).rstrip(".")
            if h:
                hosts.append(h)
    return list(dict.fromkeys(hosts))


def _parse_spf(txt_lines: list) -> str:
    for raw in txt_lines:
        txt = _unquote_txt(raw)
        if txt.lower().startswith("v=spf1"):
            return txt
    return ""


def _parse_dmarc(dmarc_lines: list) -> str:
    for raw in dmarc_lines:
        txt = _unquote_txt(raw)
        if txt.lower().startswith("v=dmarc1"):
            return txt
    return ""


def _parse_caa(caa_lines: list) -> list:
    return [line.strip() for line in caa_lines if _CAA_LINE_RE.match(line.strip())]


_COPY = {
    "ar": {
        "page_title": "تحذير فوري: تعذّر الوصول ومراجعة البريد وDNS",
        "badge_connect": "تحذير حرج · المنفذ 443 لا يستجيب",
        "badge_tls": "تحذير حرج · فشل مصافحة TLS",
        "badge_dns": "تحذير حرج · تعذّر حل DNS",
        "headline_connect": "النطاق لا يستجيب على المنفذ 443 (HTTPS) حالياً",
        "headline_tls": "تعذّرت مصافحة التشفير TLS على المنفذ 443",
        "headline_dns": "تعذّر العثور على النطاق في نظام DNS أو انتهت مهلة الخادم",
        "subtitle": "توقّف الفحص بأمان خلال ثوانٍ دون تعليق الموقع. أجْرَينا مراجعة فورية لسجلات البريد وDNS العامة لرصد المخاطر الحالية وخطوات الإصلاح العاجل.",
        "reassurance": "حماية الأداء مفعّلة: لا يستهلك هذا النطاق موارد الخادم عند تكرار المحاولة.",
        "section_email_title": "المراجعة الفورية لأمان HTTPS والبريد وDNS",
        "section_fix_title": "تحذير فوري وخطة الإصلاح السريع",
        "ip_label": "العنوان المحلول (IP)",
        "ip_none": "لم يُرصد سجل A/AAAA",
        "obs_label": "نتيجة الفحص",
        "obs_connect": "انقطاع أو مهلة اتصال TCP على المنفذ 443",
        "obs_tls": "رفض أو فشل مصافحة TLS على المنفذ 443",
        "obs_dns": "فشل حل اسم النطاق DNS أو انتهت مهلة الخوادم الموثوقة",
        "status_labels": {"critical": "حرج", "warn": "يحتاج تشديد", "ok": "سليم"},
        "titles": {
            "https": "اتصال HTTPS (المنفذ 443)",
            "spf": "توثيق البريد (MX & SPF)",
            "dmarc": "سياسة منع الانتحال (DMARC)",
            "caa": "تقييد إصدار الشهادات (CAA)",
        },
        "verdict_https_connect": "غير متاح خارجياً — قد يكون الخادم متوقفاً أو محجوباً بجدار ناري",
        "verdict_https_tls": "خادم HTTPS يرد لكن مصافحة التشفير TLS تفشل",
        "verdict_https_dns": "لا يمكن الوصول لـ HTTPS قبل إصلاح سجلات DNS أو استجابة خادم الأسماء",
        "verdict_spf_ok": "SPF صارم (-all) مفعّل",
        "verdict_spf_warn_soft": "SPF بصيغة ناعمة (~all / ?all) يسمح بالانتحال المحدود",
        "verdict_spf_missing_mx": "لا يوجد سجل SPF رغم وجود خادم بريد (MX)",
        "verdict_spf_none": "لا يوجد سجل SPF أو MX مُعلَن",
        "verdict_dmarc_ok": "حماية قصوى (p=reject)",
        "verdict_dmarc_warn": "وضع الحجر فقط (p=quarantine) وليس الرفض الكامل",
        "verdict_dmarc_none_policy": "سياسة مراقبة فقط (p=none) — لا تمنع رسائل الانتحال",
        "verdict_dmarc_missing": "سجل DMARC مفقود بالكامل — البريد عرضة للانتحال",
        "verdict_caa_ok": "سجل CAA مفعّل لتقييد الجهات المُصدِرة للشهادات",
        "verdict_caa_missing": "لا يوجد سجل CAA — أي جهة شهادات عامة غير مقيدة بـ DNS",
        "no_record": "غير موجود",
        "cta_urgent": "اطلب إصلاحاً فورياً الآن",
        "cta_audit": "التدقيق الخارجي وخطة الإصلاح (€490)",
        "rescan": "إعادة الفحص الآن",
        "scan_other": "فحص نطاق آخر",
        "act_https": "فحص سبب توقف المنفذ 443 أو ربط النطاق بخدمة CDN مع تفعيل TLS 1.3 + X25519MLKEM768.",
        "act_dns": "التحقق من خوادم الأسماء (DNS / NS) وسجلات A/AAAA عند مسجّل النطاق حتى يعود النطاق والبريد للعمل.",
        "suggestions_title": "نطاقات نشطة مشابهة (يدعم كل الامتدادات .sa / .com.eg / .app / .io / .de / .com) — اضغط للفحص فوراً:",
        "locked_detail": "🔒 تفاصيل السجل التقني متاحة للمشتركين فقط",
        "locked_ip": "محجوب للمشتركين فقط",
        "locked_fix_notice": "تم رصد مشكلة حرجة تحتاج إصلاحاً فورياً مع ملاحظات أمنية إضافية في البريد وDNS. النتائج التفصيلية وخطة الإصلاح محجوبة حمايةً للنطاق ومتاحة حصراً للمشتركين.",
        "cta_subscribe": "اشترك الآن لفتح التفاصيل الكاملة (29 €/شهرياً)",
        "unlocked_badge": "عرض كامل · صلاحية مشترك / مالك",
        "locked_status_label": "محجوب",
        "locked_blur_caption": "🔒 محجوب حمايةً للنطاق — متاح للمالك والمشتركين فقط",
        "locked_verdict_critical": "مشكلة حرجة تحتاج إصلاحاً فورياً — التفاصيل الكاملة للمشتركين فقط.",
        "locked_verdict_warn": "ثغرة إعدادات تحتاج معالجة وتشديداً — التفاصيل للمشتركين فقط.",
        "locked_verdict_ok": "تم الفحص — لا توجد مشكلة حرجة هنا.",
        "act_dmarc": "إضافة أو ترقية سجل _dmarc إلى p=reject فوراً لمنع انتحال اسم النطاق في رسائل التصيّد.",
        "act_spf": "ضبط سجل SPF وتشديده إلى ‎-all بدلاً من ‎~all أو الغياب الكامل.",
        "act_caa": "إضافة سجل CAA في DNS لتحديد الجهة المعتمدة فقط لإصدار شهادات النطاق.",
        "mail_subject": "إصلاح عاجل: تعذّر الوصول HTTPS وملاحظات DNS/البريد لنطاق {domain}",
        "mail_body": "مرحباً فريق Quantum Aether،\n\nفحصنا النطاق {domain} وظهر تحذير فوري ({code}). نرغب في مراجعة عاجلة وخطوات إصلاح لـ HTTPS وإعدادات البريد وDNS.\n",
    },
    "en": {
        "page_title": "Urgent Warning: Unreachable Domain & Instant Email/DNS Review",
        "badge_connect": "CRITICAL ALERT · PORT 443 UNREACHABLE",
        "badge_tls": "CRITICAL ALERT · TLS HANDSHAKE FAILED",
        "badge_dns": "CRITICAL ALERT · DNS RESOLUTION FAILED",
        "headline_connect": "Port 443 (HTTPS) is unreachable on this domain right now",
        "headline_tls": "TLS handshake failed on port 443",
        "headline_dns": "Domain could not be resolved in DNS or nameservers timed out",
        "subtitle": "Our scanner stopped safely within seconds without hanging the site. Below is an instant public DNS and email-authentication security review plus urgent fix steps.",
        "reassurance": "Protected anti-hang mode: repeated checks fail fast without tying up server workers.",
        "section_email_title": "Instant HTTPS, Email & DNS Security Review",
        "section_fix_title": "Urgent Warning & Immediate Fix Checklist",
        "ip_label": "Resolved IP(s)",
        "ip_none": "No public A/AAAA address",
        "obs_label": "Observation",
        "obs_connect": "TCP connection timed out or refused on port 443",
        "obs_tls": "Port 443 accepted TCP but failed the TLS handshake",
        "obs_dns": "DNS lookup returned no address or authoritative nameservers timed out",
        "status_labels": {"critical": "Critical", "warn": "Needs hardening", "ok": "OK"},
        "titles": {
            "https": "HTTPS Reachability (Port 443)",
            "spf": "Email Routing & SPF",
            "dmarc": "Anti-Spoofing Policy (DMARC)",
            "caa": "Certificate Authority Pinning (CAA)",
        },
        "verdict_https_connect": "Unreachable externally — server may be down or blocking port 443",
        "verdict_https_tls": "Server responds on 443, but TLS negotiation fails",
        "verdict_https_dns": "HTTPS cannot connect until DNS nameservers / A records resolve properly",
        "verdict_spf_ok": "Strict SPF (-all) is published",
        "verdict_spf_warn_soft": "Soft or permissive SPF (~all / ?all) does not strictly block spoofing",
        "verdict_spf_missing_mx": "No SPF record published despite active MX mail hosts",
        "verdict_spf_none": "No SPF or MX record published",
        "verdict_dmarc_ok": "Strict enforcement active (p=reject)",
        "verdict_dmarc_warn": "Quarantine mode only (p=quarantine) — not full rejection",
        "verdict_dmarc_none_policy": "Monitor-only DMARC (p=none) — does not block spoofed email",
        "verdict_dmarc_missing": "Missing DMARC record — domain email is exposed to spoofing",
        "verdict_caa_ok": "CAA record restricts certificate issuance",
        "verdict_caa_missing": "No CAA record — any public CA can issue certificates unless restricted",
        "no_record": "Not published",
        "cta_urgent": "Request Urgent Fix Now",
        "cta_audit": "Full-Domain Audit & Fix Pack (€490)",
        "rescan": "Re-scan now",
        "scan_other": "Scan another domain",
        "act_https": "Restore port 443 connectivity or place the domain behind a CDN with TLS 1.3 + X25519MLKEM768.",
        "act_dns": "Verify authoritative NS delegation and A/AAAA records at your DNS registrar so web and email resolve cleanly.",
        "suggestions_title": "Similar live domains found (all TLDs supported: .sa, .com.eg, .app, .io, .de, .com) — click to scan:",
        "locked_detail": "🔒 Technical record details — subscribers only",
        "locked_ip": "Subscribers only",
        "locked_fix_notice": "A critical issue requiring immediate remediation was detected along with additional email & DNS findings. Full results and remediation steps are masked to protect the domain and unlocked for subscribers only.",
        "cta_subscribe": "Subscribe to unlock full details (€29/mo)",
        "unlocked_badge": "Full view · Subscriber / Owner",
        "locked_status_label": "Locked",
        "locked_blur_caption": "🔒 Masked to protect the domain — owner & subscribers only",
        "locked_verdict_critical": "Critical issue requiring immediate remediation — full details for subscribers only.",
        "locked_verdict_warn": "Configuration gap requiring hardening — details for subscribers only.",
        "locked_verdict_ok": "Checked — no critical issue detected.",
        "act_dmarc": "Publish or upgrade _dmarc TXT to p=reject immediately to block domain spoofing.",
        "act_spf": "Publish or tighten your SPF TXT record to end with -all instead of ~all.",
        "act_caa": "Add a DNS CAA record specifying which Certificate Authority may issue certs for your domain.",
        "mail_subject": "Urgent fix request: {domain} ({code})",
        "mail_body": "Hi Quantum Aether Team,\n\nWe scanned {domain} and received an urgent warning ({code}). We'd like immediate assistance reviewing and fixing HTTPS reachability and DNS/email security.\n",
    },
    "de": {
        "page_title": "Sofortwarnung: Domain nicht erreichbar & E-Mail-/DNS-Kurzprüfung",
        "badge_connect": "KRITISCHE WARNUNG · PORT 443 NICHT ERREICHBAR",
        "badge_tls": "KRITISCHE WARNUNG · TLS-HANDSHAKE FEHLGESCHLAGEN",
        "badge_dns": "KRITISCHE WARNUNG · DNS-AUFLÖSUNG FEHLGESCHLAGEN",
        "headline_connect": "Port 443 (HTTPS) ist derzeit nicht erreichbar",
        "headline_tls": "TLS-Handshake auf Port 443 fehlgeschlagen",
        "headline_dns": "Domain konnte nicht per DNS aufgelöst werden oder Nameserver antworten nicht",
        "subtitle": "Unser Scanner wurde innerhalb von Sekunden sicher gestoppt, ohne die Plattform zu blockieren. Unten finden Sie eine sofortige öffentliche E-Mail-/DNS-Prüfung und dringende Maßnahmen.",
        "reassurance": "Schutzmodus aktiv: Wiederholte Aufrufe blockieren keine Server-Ressourcen.",
        "section_email_title": "Sofortprüfung für HTTPS, E-Mail & DNS",
        "section_fix_title": "Sofortwarnung & Empfohlene Maßnahmen",
        "ip_label": "Aufgelöste IP(s)",
        "ip_none": "Keine öffentliche A/AAAA-Adresse",
        "obs_label": "Befund",
        "obs_connect": "TCP-Verbindung auf Port 443 abgewiesen oder Zeitüberschreitung",
        "obs_tls": "Port 443 antwortet per TCP, aber der TLS-Handshake schlägt fehl",
        "obs_dns": "DNS-Abfrage lieferte keine Adresse oder Nameserver-Zeitüberschreitung",
        "status_labels": {"critical": "Kritisch", "warn": "Nachbessern", "ok": "OK"},
        "titles": {
            "https": "HTTPS-Erreichbarkeit (Port 443)",
            "spf": "E-Mail-Routing & SPF",
            "dmarc": "Spoofing-Schutz (DMARC)",
            "caa": "CA-Beschränkung (CAA)",
        },
        "verdict_https_connect": "Extern nicht erreichbar — Server ausgefallen oder durch Firewall blockiert",
        "verdict_https_tls": "Port 443 offen, aber TLS-Verbindung scheitert",
        "verdict_https_dns": "HTTPS erst möglich, wenn DNS-Nameserver und A/AAAA-Einträge wieder auflösen",
        "verdict_spf_ok": "Strenges SPF (-all) gesetzt",
        "verdict_spf_warn_soft": "Weiches SPF (~all / ?all) blockiert Spoofing nicht strikt",
        "verdict_spf_missing_mx": "Kein SPF-Eintrag trotz aktivem Mailserver (MX)",
        "verdict_spf_none": "Kein SPF- oder MX-Eintrag veröffentlicht",
        "verdict_dmarc_ok": "Strikte Durchsetzung aktiv (p=reject)",
        "verdict_dmarc_warn": "Nur Quarantäne (p=quarantine), keine vollständige Ablehnung",
        "verdict_dmarc_none_policy": "Nur Monitoring (p=none) — verhindert gefälschte E-Mails nicht",
        "verdict_dmarc_missing": "Kein DMARC-Eintrag — Domain-Absender sind ungeschützt",
        "verdict_caa_ok": "CAA-Eintrag begrenzt erlaubte Zertifizierungsstellen",
        "verdict_caa_missing": "Kein CAA-Eintrag vorhanden",
        "no_record": "Nicht vorhanden",
        "cta_urgent": "Sofort-Hilfe anfragen",
        "cta_audit": "Externes Audit & Fix-Paket (490 €)",
        "rescan": "Jetzt erneut prüfen",
        "scan_other": "Andere Domain prüfen",
        "act_https": "Port-443-Erreichbarkeit wiederherstellen oder CDN mit TLS 1.3 + X25519MLKEM768 vorschalten.",
        "act_dns": "NS-Delegation und A/AAAA-Einträge beim Registrar prüfen, damit Website und E-Mail erreichbar sind.",
        "suggestions_title": "Ähnliche aktive Domains gefunden (alle Endungen unterstützt) — zum Prüfen klicken:",
        "locked_detail": "🔒 Technische Details nur für Abonnenten",
        "locked_ip": "Nur für Abonnenten",
        "locked_fix_notice": "Ein kritisches Problem mit sofortigem Handlungsbedarf sowie weitere E-Mail-/DNS-Befunde wurden erkannt. Details sind zum Schutz der Domain verborgen und nur für Abonnenten freigeschaltet.",
        "cta_subscribe": "Jetzt abonnieren & Details freischalten (29 €/Monat)",
        "unlocked_badge": "Vollansicht · Abonnent / Admin",
        "locked_status_label": "Gesperrt",
        "locked_blur_caption": "🔒 Zum Schutz der Domain verborgen — nur für Abonnenten",
        "locked_verdict_critical": "Kritisches Problem mit sofortigem Handlungsbedarf — Details nur für Abonnenten.",
        "locked_verdict_warn": "Konfigurationslücke mit Nachbesserungsbedarf — Details nur für Abonnenten.",
        "locked_verdict_ok": "Geprüft — kein kritisches Problem erkannt.",
        "act_dmarc": "_dmarc-TXT auf p=reject setzen, um Domain-Spoofing sofort zu unterbinden.",
        "act_spf": "SPF-Eintrag auf -all verschärfen.",
        "act_caa": "DNS-CAA-Eintrag zur Begrenzung der Zertifikatsausstellung hinzufügen.",
        "mail_subject": "Dringende Hilfe: {domain} ({code})",
        "mail_body": "Hallo Quantum Aether Team,\n\nunser Scan für {domain} ergab eine Sofortwarnung ({code}). Bitte melden Sie sich für eine schnelle Prüfung und Behebung.\n",
    },
}


def suggest_live_variants(host: str, dig_runner=None, skip_network: bool = False) -> list:
    """When a domain fails DNS, probe common live sibling TLDs in parallel and return resolvable public candidates."""
    parts = host.split(".")
    if len(parts) != 2:
        return []
    base, tld = parts[0], parts[1]
    if not (2 <= len(base) <= 30) or base.startswith("www"):
        return []
    raw_candidates = []
    if len(tld) == 2:
        raw_candidates.append(f"{base}.com.{tld}")
    raw_candidates.extend([
        f"{base}.com",
        f"{base}.io",
        f"{base}.app",
        f"the{base}.io",
        f"the{base}.app",
        f"{base}.net",
    ])
    candidates = [c for c in dict.fromkeys(raw_candidates) if c != host][:6]
    if not candidates or (skip_network and dig_runner is None):
        return []

    def probe(cand: str):
        if dig_runner is not None:
            lines = dig_runner(cand, "A")
        else:
            lines = _run_dig(cand, "A", timeout=1.5, dns_time=1)
        for ip in _valid_ips(lines or []):
            try:
                if ipaddress.ip_address(ip).is_global:
                    return cand
            except ValueError:
                continue
        return None

    live = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [(cand, pool.submit(probe, cand)) for cand in candidates]
        for _cand, fut in futs:
            try:
                hit = fut.result(timeout=1.8)
                if hit:
                    live.append(hit)
            except Exception:
                continue
    return live


def inspect_domain(domain: str, error_code: str, error_message: str = "", lang: str = "en",
                   dig_runner=None, skip_network: bool = False) -> dict:
    """Inspect public DNS/email posture for an unreachable/TLS-failing domain and build localized warning data."""
    try:
        host = _clean_domain(domain)
    except quantum_vuln_scanner.ScanError:
        host = re.sub(r"[^a-z0-9.\-]", "", str(domain or "").lower())[:253] or "unknown"

    loc = lang if lang in _COPY else "en"
    copy = _COPY[loc]
    code = error_code if error_code in ("connect_failure", "tls_failure", "dns_failure") else "connect_failure"
    dns_timed_out = code == "dns_failure" and "timed out" in str(error_message or "").lower()

    if (skip_network or dns_timed_out) and dig_runner is None:
        raw_dns = {k: [] for k in ("A", "AAAA", "MX", "TXT", "DMARC", "CAA")}
    else:
        runner = dig_runner or _run_dig
        queries = {
            "A": (host, "A"),
            "AAAA": (host, "AAAA"),
            "MX": (host, "MX"),
            "TXT": (host, "TXT"),
            "DMARC": (f"_dmarc.{host}", "TXT"),
            "CAA": (host, "CAA"),
        }
        raw_dns = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            futs = {key: pool.submit(runner, qname, rtype) for key, (qname, rtype) in queries.items()}
            for key, fut in futs.items():
                try:
                    raw_dns[key] = list(fut.result(timeout=3.0) or [])
                except Exception:
                    raw_dns[key] = []

    ips = _valid_ips(raw_dns["A"] + raw_dns["AAAA"])
    mx_hosts = _parse_mx(raw_dns["MX"])
    spf_record = _parse_spf(raw_dns["TXT"])
    dmarc_record = _parse_dmarc(raw_dns["DMARC"])
    caa_records = _parse_caa(raw_dns["CAA"])

    https_verdict = {
        "tls_failure": copy["verdict_https_tls"],
        "dns_failure": copy["verdict_https_dns"],
    }.get(code, copy["verdict_https_connect"])

    # 1. HTTPS reachability check
    https_check = {
        "id": "https",
        "status": "critical",
        "status_label": copy["status_labels"]["critical"],
        "title": copy["titles"]["https"],
        "verdict": https_verdict,
        "detail": ", ".join(ips) if ips else copy["ip_none"],
        "blurred": False,
        "blur_caption": "",
    }

    # 2. SPF / MX check
    if spf_record:
        m_all = _SPF_ALL_RE.search(spf_record)
        qual = (m_all.group(1).lower() if m_all else "")
        if qual == "-all":
            spf_status, spf_verdict = "ok", copy["verdict_spf_ok"]
        else:
            spf_status, spf_verdict = "warn", copy["verdict_spf_warn_soft"]
        spf_detail = spf_record
    elif mx_hosts:
        spf_status, spf_verdict = "critical", copy["verdict_spf_missing_mx"]
        spf_detail = f"MX: {', '.join(mx_hosts[:3])}"
    else:
        spf_status, spf_verdict = "warn", copy["verdict_spf_none"]
        spf_detail = copy["no_record"]

    spf_check = {
        "id": "spf",
        "status": spf_status,
        "status_label": copy["status_labels"][spf_status],
        "title": copy["titles"]["spf"],
        "verdict": spf_verdict,
        "detail": spf_detail,
        "blurred": False,
        "blur_caption": "",
    }

    # 3. DMARC check
    if dmarc_record:
        pm = _DMARC_POLICY_RE.search(dmarc_record)
        policy = pm.group(1).lower() if pm else "none"
        if policy == "reject":
            dmarc_status, dmarc_verdict = "ok", copy["verdict_dmarc_ok"]
        elif policy == "quarantine":
            dmarc_status, dmarc_verdict = "warn", copy["verdict_dmarc_warn"]
        else:
            dmarc_status, dmarc_verdict = "critical", copy["verdict_dmarc_none_policy"]
        dmarc_detail = dmarc_record
    else:
        dmarc_status, dmarc_verdict = "critical", copy["verdict_dmarc_missing"]
        dmarc_detail = copy["no_record"]

    dmarc_check = {
        "id": "dmarc",
        "status": dmarc_status,
        "status_label": copy["status_labels"][dmarc_status],
        "title": copy["titles"]["dmarc"],
        "verdict": dmarc_verdict,
        "detail": dmarc_detail,
        "blurred": False,
        "blur_caption": "",
    }

    # 4. CAA check
    if caa_records:
        caa_status, caa_verdict = "ok", copy["verdict_caa_ok"]
        caa_detail = " · ".join(caa_records[:3])
    else:
        caa_status, caa_verdict = "warn", copy["verdict_caa_missing"]
        caa_detail = copy["no_record"]

    caa_check = {
        "id": "caa",
        "status": caa_status,
        "status_label": copy["status_labels"][caa_status],
        "title": copy["titles"]["caa"],
        "verdict": caa_verdict,
        "detail": caa_detail,
        "blurred": False,
        "blur_caption": "",
    }

    urgent_actions = [copy["act_dns"] if code == "dns_failure" else copy["act_https"]]
    if dmarc_status != "ok":
        urgent_actions.append(copy["act_dmarc"])
    if spf_status != "ok":
        urgent_actions.append(copy["act_spf"])
    if caa_status != "ok":
        urgent_actions.append(copy["act_caa"])

    subject = urllib.parse.quote(copy["mail_subject"].format(domain=host, code=code))
    body = urllib.parse.quote(copy["mail_body"].format(domain=host, code=code))
    mailto_url = f"mailto:sales@ather-quantum.com?subject={subject}&body={body}"

    suggestions = (
        suggest_live_variants(host, dig_runner=dig_runner, skip_network=skip_network)
        if code == "dns_failure"
        else []
    )

    badge_map = {"tls_failure": copy["badge_tls"], "dns_failure": copy["badge_dns"]}
    headline_map = {"tls_failure": copy["headline_tls"], "dns_failure": copy["headline_dns"]}
    obs_map = {"tls_failure": copy["obs_tls"], "dns_failure": copy["obs_dns"]}

    checks = [https_check, spf_check, dmarc_check, caa_check]
    issue_count = sum(1 for c in checks if c["status"] != "ok")

    return {
        "domain": host,
        "code": code,
        "error_message": str(error_message or ""),
        "ips": ips,
        "mx_hosts": mx_hosts,
        "spf_record": spf_record,
        "dmarc_record": dmarc_record,
        "caa_records": caa_records,
        "page_title": f"{host} — {copy['page_title']}",
        "badge": badge_map.get(code, copy["badge_connect"]),
        "headline": headline_map.get(code, copy["headline_connect"]),
        "subtitle": copy["subtitle"],
        "reassurance": copy["reassurance"],
        "section_email_title": copy["section_email_title"],
        "section_fix_title": copy["section_fix_title"],
        "ip_label": copy["ip_label"],
        "ip_none": copy["ip_none"],
        "obs_label": copy["obs_label"],
        "obs_value": obs_map.get(code, copy["obs_connect"]),
        "cta_urgent": copy["cta_urgent"],
        "cta_audit": copy["cta_audit"],
        "cta_subscribe": copy["cta_subscribe"],
        "rescan_label": copy["rescan"],
        "scan_other_label": copy["scan_other"],
        "checks": checks,
        "issue_count": issue_count,
        "unlocked": True,
        "unlocked_badge": copy["unlocked_badge"],
        "locked_fix_notice": "",
        "urgent_actions": urgent_actions,
        "suggestions": suggestions,
        "suggestions_title": copy["suggestions_title"],
        "mailto_url": mailto_url,
    }


def redact_for_free(diag: dict, lang: str = "en") -> dict:
    """Strip raw IPs, DNS/SPF/DMARC/CAA records, and remediation steps for unauthenticated visitors."""
    loc = lang if lang in _COPY else "en"
    copy = _COPY[loc]
    out = dict(diag)
    redacted_checks = []
    for c in diag.get("checks", []):
        if c.get("id") == "https":
            redacted_checks.append(dict(
                c,
                status="critical",
                status_label=copy["status_labels"]["critical"],
                verdict=copy["locked_verdict_critical"],
                detail=copy["locked_detail"],
                blurred=False,
                blur_caption="",
            ))
        else:
            redacted_checks.append(dict(
                c,
                status="locked",
                status_label=copy["locked_status_label"],
                verdict="████████ ██████ ██████████",
                detail="v=██████ ████████████ ██████",
                blurred=True,
                blur_caption=copy["locked_blur_caption"],
            ))

    out.update({
        "unlocked": False,
        "ips": [],
        "ip_none": copy["locked_ip"],
        "mx_hosts": [],
        "spf_record": "",
        "dmarc_record": "",
        "caa_records": [],
        "checks": redacted_checks,
        "urgent_actions": [],
        "locked_fix_notice": copy["locked_fix_notice"],
        "cta_subscribe": copy["cta_subscribe"],
    })
    return out
