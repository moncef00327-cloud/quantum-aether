"""Arab country pages: post-quantum TLS readiness of each Arab country's institutions (2026-12-17).

/adoption/countries/<code> ranks countries by their country-code websites in the Tranco top 10,000; Arab countries
have too few such sites there, so those pages do not exist for them. These pages instead use every domain the weekly
tracker measures (bank, government, telecom and company watch lists plus the Tranco sample) that belongs to an Arab
country: by country-code domain, or by the explicit map below for institutions on .com and similar domains.
Read-only over adoption_results; never scans.
"""
from flask import abort, render_template, url_for

import adoption
import search_indexing

# code: (Arabic name, English name)
COUNTRIES = {
    "sa": ("السعودية", "Saudi Arabia"), "ae": ("الإمارات", "United Arab Emirates"), "qa": ("قطر", "Qatar"),
    "kw": ("الكويت", "Kuwait"), "bh": ("البحرين", "Bahrain"), "om": ("عُمان", "Oman"), "eg": ("مصر", "Egypt"),
    "jo": ("الأردن", "Jordan"), "ma": ("المغرب", "Morocco"), "tn": ("تونس", "Tunisia"), "dz": ("الجزائر", "Algeria"),
    "iq": ("العراق", "Iraq"), "ps": ("فلسطين", "Palestine"), "lb": ("لبنان", "Lebanon"), "ly": ("ليبيا", "Libya"),
}
GULF = ("sa", "ae", "qa", "kw", "bh", "om")
MIN_MEASURED = 5  # fewer measured sites than this: no country page (too little to say anything)

# Institutions on generic domains (.com, .ai, …), by headquarters country. Country-code domains need no entry.
OVERRIDES = {
    # Saudi Arabia
    "alahli.com": "sa", "riyadbank.com": "sa", "sab.com": "sa", "sabb.com": "sa", "alinma.com": "sa",
    "bankalbilad.com": "sa", "derayah.com": "sa", "alrajhi-capital.com": "sa", "snbcapital.com": "sa",
    "riyadcapital.com": "sa", "biladcapital.com": "sa", "jadwa.com": "sa", "neom.com": "sa", "redseaglobal.com": "sa",
    "qiddiya.com": "sa", "tahakom.com": "sa", "sabic.com": "sa", "acwapower.com": "sa", "riyadhair.com": "sa",
    "flynas.com": "sa", "flyadeal.com": "sa",
    # United Arab Emirates
    "bankfab.com": "ae", "adcb.com": "ae", "mashreq.com": "ae", "emiratesnbd.com": "ae", "sharjahislamicbank.com": "ae",
    "mubadala.com": "ae", "shuaa.com": "ae", "adgm.com": "ae", "tamm.abudhabi": "ae", "hub71.com": "ae", "g42.ai": "ae",
    "core42.ai": "ae", "space42.ai": "ae", "presight.ai": "ae", "morohub.com": "ae", "eand.com": "ae", "taqa.com": "ae",
    "flydubai.com": "ae", "airarabia.com": "ae", "adportsgroup.com": "ae",
    # Qatar
    "qnb.com": "qa", "masrafalrayan.com": "qa", "dukhanbank.com": "qa",
    # Kuwait
    "nbk.com": "kw", "kfh.com": "kw", "boubyan.com": "kw", "burgan.com": "kw", "cbk.com": "kw", "warbabank.com": "kw",
    "kamcoinvest.com": "kw", "kuwaitairways.com": "kw",
    # Bahrain
    "gib.com": "bh", "bbk.com": "bh", "nbobah.com": "bh", "bisb.com": "bh", "alsalambank.com": "bh",
    "ithmaarbank.com": "bh", "bahrainbourse.com": "bh", "investcorp.com": "bh", "gfh.com": "bh",
    "bapcoenergies.com": "bh", "gulfair.com": "bh",
    # Oman
    "bankmuscat.com": "om", "bankdhofar.com": "om", "soharinternational.com": "om", "oabonline.com": "om", "oq.com": "om",
    "omanair.com": "om",
    # Egypt
    "cibeg.com": "eg", "banquemisr.com": "eg", "qnbalahli.com": "eg", "alexbank.com": "eg", "aaib.com": "eg",
    "hdb-egy.com": "eg", "egbank.com": "eg", "efghermes.com": "eg", "beltoneholding.com": "eg", "cicapital.com": "eg",
    "egyptair.com": "eg",
    # Jordan
    "arabbank.com": "jo", "hbtf.com": "jo", "bankaletihad.com": "jo", "jkb.com": "jo", "rj.com": "jo",
    # Morocco
    "attijariwafabank.com": "ma", "groupebcp.com": "ma", "cfgbank.com": "ma", "casablanca-bourse.com": "ma",
    "royalairmaroc.com": "ma",
    # Tunisia, Algeria, Iraq, Palestine
    "tunisair.com": "tn", "sonatrach.com": "dz", "tbiraq.com": "iq", "bankofpalestine.com": "ps",
}

GROUPS = {  # tracker sector -> page group
    "banks-mena": "finance", "finance-worldwide": "finance", "payments-fintech": "finance", "crypto-exchanges": "finance",
    "government-gcc": "government", "government-worldwide": "government", "cyber-agencies-worldwide": "government",
    "telecom": "telecom", "": "popular",
}
GROUP_ORDER = ("finance", "government", "telecom", "popular", "other")

COPY = {
    "ar": dict(
        hub_title="جاهزية الدول العربية لتشفير ما بعد الكم",
        hub_h1="جاهزية الدول العربية لتشفير ما بعد الكم",
        hub_lead="نسبة المواقع العامة للبنوك والجهات الحكومية والشركات في كل دولة عربية التي تتفاوض على تبادل المفاتيح الهجين المقاوم للحوسبة الكمومية X25519MLKEM768، من قياسنا الأسبوعي ({day}).",
        title="{name}: جاهزية تشفير ما بعد الكم للبنوك والجهات الحكومية",
        h1="هل مؤسسات {name} جاهزة لتشفير ما بعد الكم؟",
        lead="في قياس {day} تفاوض {pq} من أصل {measured} موقعاً عاماً مقاساً لمؤسسات {name} على تبادل المفاتيح الهجين المقاوم للكم X25519MLKEM768 ({pct}٪).",
        short="الإجابة المختصرة",
        trend="الأسبوع السابق: {pct}٪ ({pq} من {measured}).",
        country="الدولة", sites="مواقع مقاسة", ready="جاهزة", share="النسبة", change="التغيير",
        groups=dict(finance="البنوك والمؤسسات المالية", government="الجهات الحكومية والمؤسسات العامة",
                    telecom="الاتصالات", popular="مواقع شائعة في الدولة", other="مؤسسات أخرى"),
        col_site="الموقع", col_result="النتيجة", col_group="مجموعة المفاتيح",
        res_pq="مقاوم للكم", res_classical="تقليدي", res_unmeasured="لم يُقَس هذا الأسبوع",
        reg_h="ماذا يطلب المنظّم؟",
        reg_sa="أصدر البنك المركزي السعودي (ساما) التعميم 482021280 الذي يطلب حصر أصول التشفير بنهاية 2026 وتقييم المخاطر الكمومية بنهاية مارس 2027.",
        reg_ae="أعلن مصرف الإمارات المركزي ومجلس الأمن السيبراني في 11 ديسمبر 2026 مبادرة للمؤسسات المالية، مرحلتها الأولى حصر أصول التشفير وتقييم المخاطر.",
        reg_gulf_none="لم نجد حتى ديسمبر 2026 متطلباً منشوراً للبنوك بشأن التشفير ما بعد الكمومي من المصرف المركزي.",
        reg_more="التفاصيل والمصادر في دليل متطلبات بنوك الخليج",
        reg_other="المواعيد الدولية للانتقال إلى التشفير ما بعد الكمومي",
        method="المنهجية: مصافحة TLS على المنفذ 443 للموقع الرئيسي لكل مؤسسة، من نقطة قياس واحدة، مرة أسبوعياً. قد تعكس النتيجة إعداد شبكة توزيع المحتوى أمام الموقع. الفحص لا يغطي الأنظمة الداخلية.",
        compare="تقارن عدة جهات؟ افحص كل نطاق من الصفحة الرئيسية، ثم خذ جدول مقارنة PDF واحداً لها كلها بالبريد — مجاناً.",
        all_countries="كل الدول العربية", open_data="البيانات المفتوحة (JSON)",
    ),
    "en": dict(
        hub_title="Post-quantum TLS readiness in Arab countries",
        hub_h1="Post-quantum TLS readiness in Arab countries",
        hub_lead="Share of public websites of banks, government bodies and companies in each Arab country that negotiate the hybrid post-quantum key exchange X25519MLKEM768, from our weekly measurement ({day}).",
        title="{name}: post-quantum TLS readiness of banks and government",
        h1="Are {name}'s institutions ready for post-quantum TLS?",
        lead="In the measurement of {day}, {pq} of {measured} measured public websites of {name}'s institutions negotiated the hybrid post-quantum key exchange X25519MLKEM768 ({pct}%).",
        short="Short answer",
        trend="Previous week: {pct}% ({pq} of {measured}).",
        country="Country", sites="Measured sites", ready="Ready", share="Share", change="Change",
        groups=dict(finance="Banks and financial institutions", government="Government and public bodies",
                    telecom="Telecom", popular="Popular websites in the country", other="Other institutions"),
        col_site="Website", col_result="Result", col_group="Key exchange",
        res_pq="Post-quantum", res_classical="Classical", res_unmeasured="Not measured this week",
        reg_h="What does the regulator ask?",
        reg_sa="The Saudi Central Bank (SAMA) circular 482021280 requires a cryptographic inventory by the end of 2026 and a quantum risk assessment by the end of March 2027.",
        reg_ae="On 11 December 2026 the Central Bank of the UAE and the UAE Cyber Security Council announced an initiative for financial institutions; its first phase is a cryptographic inventory and risk assessment.",
        reg_gulf_none="As of December 2026 we found no published post-quantum requirement for banks from the central bank.",
        reg_more="Details and sources in the Gulf banks requirements guide",
        reg_other="International post-quantum migration deadlines",
        method="Method: a TLS handshake on port 443 to each institution's main website, from one vantage point, once a week. A result may reflect the CDN in front of the site. It does not cover internal systems.",
        compare="Comparing several organisations? Check each domain on the home page, then get one free comparison PDF of all of them by email.",
        all_countries="All Arab countries", open_data="Open data (JSON)",
    ),
}


def flag(code):
    """Country flag emoji from ISO 3166-1 alpha-2 code."""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code.upper())


def _bare(domain):
    d = (domain or "").lower().strip(".")
    return d[4:] if d.startswith("www.") else d


# Global services that only borrow a country-code ending (domain hacks such as .ly link shorteners).
NOT_NATIONAL = {"bit.ly", "cutt.ly", "rebrand.ly", "t.ly", "ow.ly", "musical.ly", "buff.ly", "tiny.ly", "goo.ly",
                "ad.ly", "bitly.ly", "vid.ly", "fb.ly", "tr.im", "pse.is"}


def country_of(domain):
    """Arab country code for a tracked domain, or None."""
    host = _bare(domain)
    if host in NOT_NATIONAL:
        return None
    if host in OVERRIDES:
        return OVERRIDES[host]
    tld = host.rsplit(".", 1)[-1]
    return tld if tld in COUNTRIES else None


def _week_rows(conn, week):
    return conn.execute("SELECT domain, sector, ok, unsure, pq, grp FROM adoption_results WHERE week = ?", (week,)).fetchall()


def _collect(conn, week, optout):
    """{code: {domain: row}} for one week; one row per domain (first measured sector wins)."""
    out = {}
    for r in _week_rows(conn, week):
        code = country_of(r["domain"])
        if not code or search_indexing.is_sensitive(r["domain"]) or adoption.opted_out(r["domain"], optout):
            continue
        per = out.setdefault(code, {})
        key = _bare(r["domain"])  # www.x and x are one institution
        row = {"domain": r["domain"], "group": GROUPS.get(r["sector"] or "", "other"),
               "measured": bool(r["ok"]) and not r["unsure"], "pq": bool(r["pq"]), "grp": r["grp"]}
        prev = per.get(key)
        # keep a measured row over an unmeasured one, and a watch-list row over the Tranco sample
        if prev is None or (row["measured"], row["group"] != "popular") > (prev["measured"], prev["group"] != "popular"):
            per[key] = row
    return out


def _summary(rows):
    measured = [r for r in rows if r["measured"]]
    pq = sum(1 for r in measured if r["pq"])
    return {"measured": len(measured), "pq": pq, "pct": round(100 * pq / len(measured)) if measured else 0}


def snapshot(conn, optout=None):
    """Latest week per Arab country: summary, previous-week summary and grouped rows. None without tracker data."""
    weeks = adoption.weeks(conn)
    if not weeks:
        return None
    optout = adoption.load_optout(conn=conn) if optout is None else optout
    cur = _collect(conn, weeks[-1], optout)
    prev = _collect(conn, weeks[-2], optout) if len(weeks) > 1 else {}
    day = conn.execute("SELECT MAX(substr(scanned_at, 1, 10)) FROM adoption_results WHERE week = ?",
                       (weeks[-1],)).fetchone()[0]
    entries = []
    for code, per in cur.items():
        rows = sorted(per.values(), key=lambda r: (GROUP_ORDER.index(r["group"]), not r["pq"], not r["measured"], _bare(r["domain"])))
        s = _summary(rows)
        if s["measured"] < MIN_MEASURED:
            continue
        p = _summary(list(prev.get(code, {}).values())) if code in prev else None
        prev_entry = p if p and p["measured"] else None
        delta_pp = (s["pct"] - prev_entry["pct"]) if prev_entry else None
        groups = []
        for g in GROUP_ORDER:
            g_rows = [r for r in rows if r["group"] == g]
            if g_rows:
                groups.append({"key": g, "rows": g_rows, **_summary(g_rows)})
        entries.append({"code": code, "flag": flag(code), **s, "previous": prev_entry, "delta_pp": delta_pp, "groups": groups})
    entries.sort(key=lambda e: (-(e["pq"] / e["measured"]) if e["measured"] else 0, -e["measured"], e["code"]))
    for rank, e in enumerate(entries, 1):
        e["rank"] = rank
    return {"week": weeks[-1], "day": day, "entries": entries}


def name(code, lang):
    ar, en = COUNTRIES[code]
    return ar if lang == "ar" else en


def register(bp, deps):
    """deps: db, lang, base."""

    def _copy():
        return COPY["ar" if deps["lang"]() == "ar" else "en"]

    @bp.get("/adoption/arab-countries")
    def arab_countries_page():
        snap = snapshot(deps["db"]()) or abort(404)
        lang = deps["lang"]()
        c = _copy()
        for e in snap["entries"]:
            e["name"] = name(e["code"], lang)
        base = deps["base"]()
        jsonld = {"@context": "https://schema.org", "@type": "Dataset", "name": COPY["en"]["hub_title"],
                  "description": COPY["en"]["hub_lead"].format(day=snap["day"]), "inLanguage": lang,
                  "url": base + url_for(".arab_countries_page", lang=lang), "isAccessibleForFree": True,
                  "license": "https://creativecommons.org/licenses/by/4.0/", "temporalCoverage": snap["week"],
                  "spatialCoverage": [{"@type": "Country", "name": COUNTRIES[e["code"]][1]} for e in snap["entries"]],
                  "creator": {"@type": "Organization", "name": "Quantum Aether", "url": base}}
        return render_template("arab_countries.html", c=c, snap=snap, jsonld=jsonld)

    @bp.get("/adoption/arab-countries/<code>")
    def arab_country_page(code):
        code = code.lower()
        if code not in COUNTRIES:
            abort(404)
        snap = snapshot(deps["db"]()) or abort(404)
        entry = next((e for e in snap["entries"] if e["code"] == code), None) or abort(404)
        lang = deps["lang"]()
        c = _copy()
        nm = name(code, lang)
        base = deps["base"]()
        lead = c["lead"].format(day=snap["day"], pq=entry["pq"], measured=entry["measured"], name=nm, pct=entry["pct"])
        jsonld = [
            {"@context": "https://schema.org", "@type": "Dataset", "name": COPY["en"]["title"].format(name=COUNTRIES[code][1]),
             "description": COPY["en"]["lead"].format(day=snap["day"], pq=entry["pq"], measured=entry["measured"],
                                                      name=COUNTRIES[code][1], pct=entry["pct"]),
             "inLanguage": lang, "url": base + url_for(".arab_country_page", code=code, lang=lang),
             "isAccessibleForFree": True, "license": "https://creativecommons.org/licenses/by/4.0/",
             "temporalCoverage": snap["week"], "spatialCoverage": {"@type": "Country", "name": COUNTRIES[code][1]},
             "creator": {"@type": "Organization", "name": "Quantum Aether", "url": base}},
            {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": c["h1"].format(name=nm),
                 "acceptedAnswer": {"@type": "Answer", "text": lead}}]},
        ]
        return render_template("arab_country.html", c=c, snap=snap, e=entry, code=code, country_name=nm, lead=lead,
                               gulf=code in GULF, jsonld=jsonld)
