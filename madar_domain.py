"""Public historical TLS observations for the Madar voice assistant."""
import re
import unicodedata

import adoption
import bank_report
import discovery
import quantum_vuln_scanner
import search_indexing
import weekly_banks


COPY = {
    "ar": {
        "post_quantum": "رصدنا تبادل مفاتيح مقاومًا للكم على مضيف HTTPS المقاس.",
        "classical": "رصدنا تبادل مفاتيح تقليديًا على مضيف HTTPS المقاس.",
        "undetermined": "تعذّر تحديد نوع تبادل المفاتيح من هذا القياس.",
        "no_response": "لم نحصل على استجابة قابلة للقياس من المضيف في هذه المحاولة.",
        "not_found": "لا توجد نتيجة منشورة مطابقة في بياناتنا.",
        "ambiguous": "يوجد أكثر من نطاق مطابق. اطلب من المتصل تحديد النطاق أو الدولة.",
        "scope": "هذه نتيجة تاريخية لمضيف HTTPS عام واحد، ولا تكفي للحكم على أمان المؤسسة أو امتثالها.",
    },
    "en": {
        "post_quantum": "Post-quantum key exchange was observed on the measured HTTPS host.",
        "classical": "Classical key exchange was observed on the measured HTTPS host.",
        "undetermined": "The measurement could not determine the key exchange.",
        "no_response": "The host did not give a measurable response on this attempt.",
        "not_found": "No matching published result was found in our data.",
        "ambiguous": "Multiple domains match. Ask the caller which domain or country they mean.",
        "scope": "A historical observation of one public HTTPS host cannot establish organization-wide security or compliance.",
    },
    "de": {
        "post_quantum": "Post-Quanten-Schlüsselaustausch wurde auf dem gemessenen HTTPS-Host beobachtet.",
        "classical": "Auf dem gemessenen HTTPS-Host wurde klassischer Schlüsselaustausch beobachtet.",
        "undetermined": "Die Messung konnte den Schlüsselaustausch nicht bestimmen.",
        "no_response": "Der Host lieferte bei diesem Versuch keine messbare Antwort.",
        "not_found": "In unseren veröffentlichten Daten wurde kein passendes Ergebnis gefunden.",
        "ambiguous": "Mehrere Domains passen. Fragen Sie nach der Domain oder dem Land.",
        "scope": "Eine historische Messung eines öffentlichen HTTPS-Hosts erlaubt keine Aussage zur Sicherheit oder Compliance der gesamten Organisation.",
    },
}


def _name_key(value):
    value = unicodedata.normalize("NFKD", value).casefold().replace("ـ", "")
    return "".join(char for char in value if char.isalnum())


def _bank_candidates(query, watchlists):
    key = _name_key(query)
    if not key:
        return set()
    domains = set()
    for domain, (arabic, english, _, _) in bank_report.BANKS.items():
        arabic_short = re.sub(r"^(?:(?:ال)?بنك|مصرف)\s+", "", arabic)
        keys = {_name_key(name) for name in (arabic, arabic_short, english)}
        if key in keys or re.sub(r"^(?:البنك|بنك|مصرف)", "", key) in keys:
            domains.add(domain)
    for region in weekly_banks.REGIONS:
        for host in watchlists.get(region, {}).get("domains", ()):
            domain = discovery.base_domain(host)
            if key == _name_key(domain.split(".")[0]):
                domains.add(domain)
    return domains


def _observation(host, date, status, source, url, *, grade=None, group=None, tls=None):
    return {"host": host, "measured_at": date, "status": status, "source": source, "source_url": url,
            "grade": grade, "key_exchange": group, "tls_version": tls}


def _status(*, ok, unsure, pq):
    if not ok:
        return "no_response"
    if unsure:
        return "undetermined"
    return "post_quantum" if pq else "classical"


def lookup(conn, query, lang, base_url, study_record, public_scan):
    copy = COPY[lang]
    optout = adoption.load_optout(conn=conn)
    watchlists = adoption.load_watchlists()

    def visible(host):
        return not (search_indexing.is_sensitive(host) or adoption.opted_out(host, optout))

    try:
        domain = quantum_vuln_scanner.normalize_domain(query)
    except quantum_vuln_scanner.ScanError:
        candidates = sorted(host for host in _bank_candidates(query, watchlists) if visible(host))
        if len(candidates) > 1:
            return {"status": "ambiguous", "explanation": copy["ambiguous"], "candidates": candidates[:6]}
        domain = candidates[0] if candidates else None
    if not domain or not visible(domain):
        return {"status": "not_found", "explanation": copy["not_found"]}

    base = discovery.base_domain(domain)
    hosts = [host for host in dict.fromkeys((domain, ("www." + base) if domain == base else base))
             if visible(host)]
    suffix = f"?lang={lang}"
    observations = []
    previous_week = {}
    region_key = next((key for key in weekly_banks.REGIONS
                       if any(host in watchlists.get(key, {}).get("domains", ()) for host in hosts)), None)
    region = watchlists[region_key].get("labels", {}).get(lang) if region_key else None
    bank_name = None
    country = None
    bank_report_url = None
    subdomains = None
    for host in hosts:
        weekly_history = adoption.domain_history(conn, host, limit=2)
        if weekly_history:
            week = weekly_history[-1]
            if len(weekly_history) == 2:
                older = weekly_history[0]
                previous_week[host] = {
                    "week": older["week"], "measured_at": older["scanned_at"],
                    "status": _status(ok=older["ok"], unsure=older["unsure"], pq=older["pq"]),
                }
            url = f"{base_url}/banks/weekly/{week['week']}{suffix}" if region_key else f"{base_url}/adoption{suffix}"
            observations.append(_observation(
                host, week["scanned_at"] or adoption.week_monday(week["week"]).isoformat(),
                _status(ok=week["ok"], unsure=week["unsure"], pq=week["pq"]),
                "weekly_bank_tracker" if region_key else "weekly_adoption_tracker", url,
                grade=week["grade"], group=week["grp"], tls=week["tls"],
            ))
        scan = public_scan(host)
        if scan:
            observations.append(_observation(
                host, scan["scanned_at"], _status(ok=True, unsure=scan["unsure"], pq=scan["pq"]),
                "published_domain_result", f"{base_url}/site/{host}{suffix}",
                grade=scan["grade"], group=scan["group"], tls=scan["tls"],
            ))
        study = study_record(host)
        if study:
            observations.append(_observation(
                host, study["scanned_at"], _status(ok=True, unsure=study["unsure"], pq=study["pq"]),
                "published_study", f"{base_url}/site/{host}{suffix}",
                grade=study["grade"], group=study.get("group"), tls=study.get("tls"),
            ))

    if base in bank_report.BANKS and visible(base):
        arabic, english, country, _ = bank_report.BANKS[base]
        bank_name = arabic if lang == "ar" else english
        for report_id in bank_report.ids():
            report = bank_report.load(report_id)
            row = next((row for row in (report or {}).get("rows", ()) if row["domain"] == base), None)
            if row is None:
                continue
            bank_report_url = f"{base_url}/banks/{report_id}/{base}{suffix}"
            public_aggregate = row.get("subs")
            if public_aggregate:
                subdomains = {
                    **{key: public_aggregate.get(key) for key in ("names", "responding", "pq", "not_pq", "unknown")},
                    "measured_at": report["measured_on"], "source_url": bank_report_url,
                }
                responding = public_aggregate.get("responding")
                pq = public_aggregate.get("pq")
                if isinstance(responding, int) and isinstance(pq, int) and responding:
                    subdomains["post_quantum_percent_of_responding"] = round(100 * pq / responding, 1)
            main = row.get("www")
            if main and visible("www." + base):
                status = _status(ok=main.get("ok"), unsure=main.get("unsure"), pq=main.get("pq"))
                observations.append(_observation(
                    base, report["measured_on"], status, "arab_banks_snapshot", bank_report_url,
                    grade=main.get("grade"), group=main.get("group"), tls=main.get("tls"),
                ))
            break

    if not observations and not subdomains:
        return {"status": "not_found", "domain": domain, "explanation": copy["not_found"]}
    latest = max(observations, key=lambda row: row["measured_at"] or "", default=None)
    result = {"status": "found", "domain": domain, "measurement": latest, "scope_limit": copy["scope"]}
    if latest:
        result["explanation"] = copy[latest["status"]]
        if latest["source"].startswith("weekly_") and latest["host"] in previous_week:
            result["previous_week"] = previous_week[latest["host"]]
    if bank_name or region or bank_report_url:
        result["bank"] = {key: value for key, value in (
            ("name", bank_name), ("country_code", country), ("region", region), ("report_url", bank_report_url)
        ) if value}
    if subdomains:
        result["subdomains"] = subdomains
    return result
