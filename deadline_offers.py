"""Regulatory deadline pages and countdown boxes (2026-12-17).

- /sama-482021280: Arabic-first page on SAMA circular 482021280 (inventory due 31 Dec 2026, enterprise quantum
  risk assessment due 31 Mar 2027) with the weekly tracker's Saudi results and what a public TLS check does and does
  not cover.
- countdown(slug, lang): a box for the NISG 2026 guide and the Gulf banks guide that disappears once the date passed.
No price, no new offer: links go to the existing free check, comparison PDF and the 490 € audit page.
"""
import datetime
from zoneinfo import ZoneInfo

from flask import abort, render_template, url_for

import arab_countries

SAMA_INVENTORY = datetime.date(2026, 12, 31)
SAMA_RISK = datetime.date(2027, 3, 31)
NISG_REGISTRATION = datetime.date(2026, 12, 31)  # recommended target; legal end 1 Jan 2027, at the latest 4 Jan 2027
SAMA_SOURCE = "https://rulebook.sama.gov.sa/en/enhancement-operational-resilience-address-quantum-computing-risks"
UPDATED = "2026-12-17"


def today(tz):
    return datetime.datetime.now(ZoneInfo(tz)).date()


def days_left(target, tz):
    return (target - today(tz)).days


BOXES = {
    "nisg-2026-registrierung": dict(target=NISG_REGISTRATION, tz="Europe/Vienna", copy={
        "de": ("Noch {d} Tage bis zur NISG-Zielmarke 31.12.2026",
               "Nach der Registrierung folgt die Selbstdeklaration der Risikomanagement-Maßnahmen, inklusive "
               "Kryptografie nach Stand der Technik. Den Nachweis für Ihre externen TLS-Endpunkte (Schlüsselaustausch, "
               "TLS-Version, Zertifikate, Post-Quanten-Status) liefern wir als Audit für bis zu 200 Subdomains.",
               "Kostenlos prüfen", "Audit ansehen (490 €)"),
        "en": ("{d} days left to the NISG 2026 target date of 31 Dec 2026",
               "Registration is followed by the self-declaration of risk-management measures, including state-of-the-art "
               "cryptography. We deliver the evidence for your external TLS endpoints (key exchange, TLS version, "
               "certificates, post-quantum status) as an audit of up to 200 subdomains.",
               "Check free", "See the audit (490 €)"),
        "ar": ("متبقٍ {d} يوماً حتى الموعد المستهدف لقانون NISG 2026 (31 ديسمبر 2026)",
               "بعد التسجيل يأتي الإقرار الذاتي بإجراءات إدارة المخاطر، ومنها التشفير وفق أحدث ما هو متاح. نقدّم دليل نقاط "
               "TLS الخارجية لديك (تبادل المفاتيح، نسخة TLS، الشهادات، حالة ما بعد الكم) كتدقيق يشمل حتى 200 نطاق فرعي.",
               "افحص مجاناً", "التدقيق (490 €)"),
    }),
    "gulf-banks-post-quantum-cryptography-requirements": dict(target=SAMA_INVENTORY, tz="Asia/Riyadh", copy={
        "ar": ("متبقٍ {d} يوماً على موعد ساما لحصر أصول التشفير (31 ديسمبر 2026)",
               "نقاط TLS العامة لدى المؤسسة هي أسهل جزء في الحصر وأسرعه. نسلّمك قائمة بها (تبادل المفاتيح، نسخة TLS، "
               "الشهادات، حالة ما بعد الكم) لحتى 200 نطاق فرعي. لا يغطي ذلك الأنظمة الداخلية ولا وحدات HSM.",
               "صفحة تعميم ساما", "التدقيق (490 €)"),
        "en": ("{d} days left to SAMA's cryptographic inventory deadline (31 Dec 2026)",
               "Public TLS endpoints are the quickest part of the inventory. We deliver them as a list (key exchange, TLS "
               "version, certificates, post-quantum status) for up to 200 subdomains. It does not cover internal systems "
               "or HSMs.",
               "SAMA circular page", "See the audit (490 €)"),
    }),
}


def countdown(slug, lang):
    """Box data for a guide, or None (no box for this guide/language, or the date has passed)."""
    box = BOXES.get(slug)
    if not box or lang not in box["copy"]:
        return None
    d = days_left(box["target"], box["tz"])
    if d < 0:
        return None
    title, body, free, audit = box["copy"][lang]
    free_href = (url_for("site.sama_page", lang=lang if lang in ("ar", "en") else "en") if slug.startswith("gulf")
                 else url_for("site.index", lang=lang))
    return {"days": d, "title": title.format(d=d), "body": body, "free_label": free, "free_href": free_href,
            "audit_label": audit, "audit_href": url_for("site.audit_page", lang=lang), "slug": slug}


SAMA = {
    "ar": dict(
        title="تعميم ساما 482021280: حصر أصول التشفير قبل 31 ديسمبر 2026",
        description="ما يطلبه البنك المركزي السعودي من المؤسسات المالية بشأن مخاطر الحوسبة الكمومية، والمواعيد (31 ديسمبر 2026 و31 مارس 2027)، ونتائج فحص المواقع المالية السعودية هذا الأسبوع.",
        h1="تعميم ساما 482021280: ماذا يجب أن تنجزه المؤسسات المالية قبل 31 ديسمبر 2026؟",
        days="متبقٍ {d} يوماً على موعد حصر أصول التشفير",
        days_risk="و{d} يوماً على موعد تقييم المخاطر الكمومية (31 مارس 2027)",
        req_h="ما يطلبه التعميم",
        req=[("بنهاية 2026 (31 ديسمبر)", "تحديد جميع أصول التشفير وتصنيفها، وتصنيف البيانات والأنظمة والخدمات المرتبطة بها حسب الحساسية وأولوية الانتقال، وتقييم المرونة التشفيرية للأصول ذات الأولوية، بما فيها الاعتماد على أطراف خارجية."),
             ("بنهاية الربع الأول 2027 (31 مارس)", "تقييم لمخاطر الحوسبة الكمومية على مستوى المؤسسة ضمن إدارة المخاطر، مع خطط عمل لمعالجتها."),
             ("دون موعد", "خطط لبلوغ المرونة التشفيرية المطلوبة للأصول ذات الأولوية، وإدراج المخاطر الكمومية بنداً دائماً لدى لجنتي أمن المعلومات والمخاطر ورفعها إلى مجلس الإدارة.")],
        req_note="أصدر البنك المركزي السعودي التعميم في 27 أغسطس 2026 بعنوان «تعزيز المرونة التشغيلية لمواجهة مخاطر الحوسبة الكمومية»، وهو مدرج في دليل الأنظمة على أنه ساري المفعول. لا يسمّي التعميم خوارزميات، والنص المُلزِم هو النص العربي الموقّع.",
        data_h="المواقع المالية السعودية هذا الأسبوع",
        data="في قياسنا بتاريخ {day} تفاوض {pq} من أصل {measured} موقعاً مالياً سعودياً مقاساً على تبادل المفاتيح الهجين المقاوم للكم X25519MLKEM768. على مستوى كل المؤسسات السعودية المقاسة: {all_pq} من {all_measured} ({all_pct}٪).",
        data_link="كل المواقع السعودية مع نتائجها",
        col_site="الموقع", col_result="النتيجة", res_pq="مقاوم للكم", res_classical="تقليدي",
        scope_h="ما الذي يغطيه الفحص العام وما الذي لا يغطيه",
        scope_yes="يغطي: نقاط TLS المنشورة على الإنترنت، أي الموقع الرئيسي والنطاقات الفرعية العامة: نسخة TLS، ومجموعة تبادل المفاتيح المتفاوض عليها، والشهادة وسلسلتها، ومن يُنهي TLS (الخادم أو شبكة توزيع المحتوى).",
        scope_no="لا يغطي: الأنظمة الداخلية، ووحدات HSM، وبروتوكولات الدفع، والتطبيقات، والاتصالات بين الخوادم. هذه يجب أن يشملها الحصر من داخل المؤسسة.",
        offer_h="كيف نساعد قبل 31 ديسمبر",
        offer=[("فحص مجاني فوري", "لأي نطاق، مع النتيجة وإيصال موقّع."),
               ("جدول مقارنة PDF مجاني", "افحص عدة نطاقات من المتصفح نفسه ثم اطلب جدولاً واحداً لها كلها بالبريد."),
               ("تدقيق كامل للنطاق (490 €)", "حتى 200 نطاق فرعي عام في تقرير PDF واحد، جاهز ليُرفق بسجل حصر أصول التشفير.")],
        free_btn="افحص نطاقك الآن", audit_btn="تفاصيل التدقيق",
        disclaimer="هذه الصفحة ليست استشارة قانونية، وQuantum Aether غير مرتبطة بالبنك المركزي السعودي. ارجع إلى النص الرسمي للتعميم.",
        sources_h="المصادر", source_label="دليل أنظمة البنك المركزي السعودي: تعزيز المرونة التشغيلية لمواجهة مخاطر الحوسبة الكمومية",
        guide_label="دليل متطلبات بنوك الخليج (السعودية والإمارات وغيرها)",
    ),
    "en": dict(
        title="SAMA circular 482021280: cryptographic inventory before 31 December 2026",
        description="What the Saudi Central Bank requires from financial institutions on quantum computing risk, the deadlines (31 Dec 2026 and 31 Mar 2027), and this week's results for Saudi financial websites.",
        h1="SAMA circular 482021280: what must financial institutions finish before 31 December 2026?",
        days="{d} days left to the cryptographic inventory deadline",
        days_risk="and {d} days to the quantum risk assessment deadline (31 March 2027)",
        req_h="What the circular requires",
        req=[("By the end of 2026 (31 December)", "Identify and classify all cryptographic assets, classify the related data, systems and services by sensitivity and migration priority, and assess the crypto-resilience of priority assets, including third-party dependencies."),
             ("By the end of Q1 2027 (31 March)", "An enterprise-level quantum computing risk assessment within risk management, with action plans."),
             ("No date", "Plans to reach the required crypto-resilience for priority assets; quantum risk as a standing item for the information-security and risk committees, reported to the board.")],
        req_note="The Saudi Central Bank issued the circular on 27 August 2026 under the title \"Enhancement of Operational Resilience to Address Quantum Computing Risks\"; the Rulebook lists it as in force. It names no algorithm; the binding text is the signed Arabic circular.",
        data_h="Saudi financial websites this week",
        data="In our measurement of {day}, {pq} of {measured} measured Saudi financial websites negotiated the hybrid post-quantum key exchange X25519MLKEM768. Across all measured Saudi institutions: {all_pq} of {all_measured} ({all_pct}%).",
        data_link="All Saudi websites with results",
        col_site="Website", col_result="Result", res_pq="Post-quantum", res_classical="Classical",
        scope_h="What a public check covers, and what it does not",
        scope_yes="Covers: TLS endpoints published on the internet (main site and public subdomains): TLS version, negotiated key-exchange group, certificate and chain, and who terminates TLS (server or CDN).",
        scope_no="Does not cover: internal systems, HSMs, payment protocols, apps and server-to-server links. The inventory must cover these from inside the institution.",
        offer_h="How we help before 31 December",
        offer=[("Free instant check", "For any domain, with the result and a signed receipt."),
               ("Free comparison PDF", "Check several domains in the same browser, then get one table of all of them by email."),
               ("Full-domain audit (490 €)", "Up to 200 public subdomains in one PDF report, ready to attach to the cryptographic inventory record.")],
        free_btn="Check your domain now", audit_btn="Audit details",
        disclaimer="This page is not legal advice, and Quantum Aether is not affiliated with the Saudi Central Bank. Refer to the official text of the circular.",
        sources_h="Sources", source_label="SAMA Rulebook: Enhancement of Operational Resilience to Address Quantum Computing Risks",
        guide_label="Gulf banks requirements guide (Saudi Arabia, UAE and others)",
    ),
}


def register(bp, deps):
    """deps: db, lang, base."""

    @bp.get("/sama-482021280")
    def sama_page():
        lang = "ar" if deps["lang"]() == "ar" else "en"
        c = SAMA[lang]
        snap = arab_countries.snapshot(deps["db"]())
        sa = next((e for e in (snap or {}).get("entries", []) if e["code"] == "sa"), None)
        finance = next((g for g in (sa or {}).get("groups", []) if g["key"] == "finance"), None)
        base = deps["base"]()
        url = base + url_for(".sama_page", lang=lang)
        jsonld = [{"@context": "https://schema.org", "@type": "Article", "headline": c["title"], "description": c["description"],
                   "inLanguage": lang, "dateModified": UPDATED, "url": url, "citation": [SAMA_SOURCE],
                   "author": {"@type": "Organization", "name": "Quantum Aether"},
                   "publisher": {"@type": "Organization", "name": "Quantum Aether", "url": base}},
                  {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang, "mainEntity": [
                      {"@type": "Question", "name": c["h1"],
                       "acceptedAnswer": {"@type": "Answer", "text": " ".join(f"{a}: {b}" for a, b in c["req"][:2])}}]}]
        return render_template("sama.html", c=c, sa=sa, finance=finance, snap=snap, jsonld=jsonld,
                               d_inv=days_left(SAMA_INVENTORY, "Asia/Riyadh"), d_risk=days_left(SAMA_RISK, "Asia/Riyadh"),
                               source=SAMA_SOURCE, updated=UPDATED)
