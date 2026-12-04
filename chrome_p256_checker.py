"""Dedicated landing page for /chrome-p256-checker (EN / AR / DE).

Targets live checks for Google Chrome's March 15, 2027 distrust of P-256 (secp256r1)
Certificate Authority (CA) keys, paired with post-quantum TLS (X25519MLKEM768) inspection.
"""
from __future__ import annotations

UPDATED = "2026-12-04"
PATH = "/chrome-p256-checker"

PAGES = {
    "en": {
        "eyebrow": "CHROME MARCH 15, 2027 CA DISTRUST CHECKER",
        "title": "Chrome P-256 CA Distrust Checker (March 15, 2027) — Test Your Certificate Chain",
        "description": "Free live checker for Google Chrome's March 15, 2027 distrust of P-256 (secp256r1) CA keys. Inspect every intermediate and root CA in your TLS chain plus X25519MLKEM768 in 3 seconds.",
        "h1": "Will Google Chrome block your site on March 15, 2027?",
        "lead": "Google Chrome will stop trusting Certificate Authority (CA) keys based on ECDSA P-256 (secp256r1) starting March 15, 2027 — affecting over 173 million TLS certificates. Enter any domain to inspect every intermediate and root CA key in your live certificate chain (plus post-quantum X25519MLKEM768).",
        "what_h": "What this checker inspects in one live port-443 handshake",
        "what_items": [
            "Every Intermediate CA and pinned Root CA in your certificate chain — flagging any CA key using ECDSA P-256 (secp256r1 / prime256v1).",
            "Distinguishes CA keys (targeted by Chrome's March 15, 2027 distrust) from leaf certificate keys, so you get accurate engineering signal with zero false alarms.",
            "Also verifies TLS 1.3 hybrid post-quantum key exchange (X25519MLKEM768), hidden server-preference downgrades, and certificate chain validity.",
        ],
        "fix_h": "How to move your certificate chain off P-256 CA keys (P-384 / RSA)",
        "fix_intro": "For Let's Encrypt (ACME), requesting an ECDSA P-384 key routes issuance onto Let's Encrypt's pure P-384 chain (e.g. YE2 -> Root YE -> ISRG Root X2) with zero P-256 CA keys:",
        "cta_h": "Check all subdomains & prevent silent regressions on renewal",
        "cta_mon": "<strong>Daily PQ-TLS &amp; P-256 CA Monitoring (from 29 €/month):</strong> automatically monitors up to 10–100 domains every day and alerts you if an ACME renewal or CDN change drops you back onto a P-256 CA chain or classical TLS.",
        "cta_mon_btn": "Start daily monitoring →",
        "cta_audit": "<strong>Full Organization Audit (490 €) / 50-Host MSP Pilot (290 €):</strong> full subdomain sweep, signed Ed25519 receipts, CycloneDX 1.6 CBOM, and auditor-ready PDF report.",
        "cta_audit_btn": "Order full audit →",
        "faq_h": "Frequently asked questions",
        "faq": [
            (
                "Why is Google Chrome distrusting P-256 CA keys on March 15, 2027?",
                "<p>Following heightened concerns over AI-assisted cryptographic advances against NIST P-256 (secp256r1), Google Chrome announced it will stop trusting Certificate Authority keys based on P-256 starting March 15, 2027. Sites whose chain relies on an affected intermediate or root CA will show full-page browser security warnings.</p>",
            ),
            (
                "What is the difference between a P-256 leaf certificate and a P-256 CA key?",
                "<p>Chrome's March 15, 2027 policy specifically targets <strong>CA keys</strong> (Intermediate CA and Root CA certificates signing your chain, such as Google Trust Services WE1). Rotating to a P-384 ACME key (or an RSA/P-384 intermediate chain) eliminates P-256 across the entire chain.</p>",
            ),
            (
                "How can AI agents or CI/CD pipelines check P-256 CA status automatically?",
                "<p>Call <code>POST https://ather-quantum.com/api/v1/scan</code> with <code>{\"host\":\"example.com\"}</code> or connect our zero-API-key remote MCP server at <code>https://ather-quantum.com/mcp</code> (tool <code>scan_tls</code>). The JSON response includes <code>p256_ca_in_chain</code> and <code>p256_ca_subjects</code>.</p>",
            ),
        ],
    },
    "ar": {
        "eyebrow": "فاحص حظر CHROME لشهادات P-256 CA (15 مارس 2027)",
        "title": "فحص حظر Chrome لشهادات P-256 CA (15 مارس 2027) — اختبر نطاقك مجاناً",
        "description": "أداة فحص حية ومجانية لاكتشاف ما إذا كانت سلسلة شهادات موقعك تحتوي على مفتاح سلطة إصدار (CA) من نوع P-256 سيحظره Google Chrome في 15 مارس 2027، مع فحص X25519MLKEM768.",
        "h1": "هل سيعرض Google Chrome تحذيراً أمنياً لموقعك في 15 مارس 2027؟",
        "lead": "أعلن Google Chrome التوقف عن الوثوق بمفاتيح سلطات إصدار الشهادات (CA) القائمة على منحنى ECDSA P-256 (secp256r1) اعتباراً من 15 مارس 2027 — ما يؤثر على أكثر من 173 مليون شهادة TLS. أدخل أي نطاق الآن لفحص كل شهادة وسيطة وجذر في سلسلتك خلال 3 ثوانٍ (مع فحص التشفير المقاوم للكم X25519MLKEM768).",
        "what_h": "ماذا يفحص هذا الاختبار الحي على المنفذ 443؟",
        "what_items": [
            "يفحص كل شهادة وسيطة (Intermediate CA) وجذر مثبّت (Root CA) في السلسلة ويكشف فوراً أي مفتاح CA يستخدم ECDSA P-256 (secp256r1).",
            "يميّز بدقة بين مفتاح شهادة الموقع (Leaf) ومفتاح سلطة الإصدار (CA) المستهدف في سياسة Chrome 15 مارس 2027 دون إنذارات كاذبة.",
            "يفحص في نفس الوقت جاهزية التشفير المقاوم للكم (X25519MLKEM768) وأخطاء تفضيل الخادم وصلاحية سلسلة الشهادات.",
        ],
        "fix_h": "كيف تنتقل بسلسلة شهاداتك بعيداً عن P-256 إلى P-384؟",
        "fix_intro": "مع Let's Encrypt (ACME)، طلب مفتاح ECDSA P-384 ينقل موقعك تلقائياً إلى سلسلة P-384 النقية (مثل YE2 → Root YE → ISRG Root X2) الخالية تماماً من P-256:",
        "cta_h": "افحص كل النطاقات الفرعية وامنع التراجع الصامت عند التجديد",
        "cta_mon": "<strong>المراقبة اليومية (من 29 €/شهراً):</strong> تفحص من 10 إلى 100 نطاق يومياً وتنبهك فوراً بالبريد إذا أعاد تجديد ACME أو تغيير CDN موقعك إلى سلسلة P-256 CA أو TLS تقليدي.",
        "cta_mon_btn": "ابدأ المراقبة اليومية ←",
        "cta_audit": "<strong>تدقيق المؤسسة الكامل (490 €) أو باقة MSP لـ 50 نطاقاً (290 €):</strong> جرد جميع النطاقات الفرعية مع إيصالات Ed25519 موقّعة وملف CycloneDX 1.6 CBOM وتقرير PDF جاهز للمدقّق.",
        "cta_audit_btn": "اطلب التدقيق الكامل ←",
        "faq_h": "أسئلة شائعة",
        "faq": [
            (
                "لماذا سيوقف Google Chrome الوثوق بمفاتيح P-256 CA في 15 مارس 2027؟",
                "<p>وسط مخاوف أمنية حول الاكتشافات التشفيرية المدعومة بالذكاء الاصطناعي المتعلقة بمنحنى NIST P-256، سيتوقف Chrome عن الوثوق بمفاتيح سلطات الإصدار (CA) القائمة على P-256 في 15 مارس 2027، مما يعرض تحذيراً أمنياً يغطي الشاشة بالكامل للمواقع التي تعتمد سلاسلها على هذه المفاتيح.</p>",
            ),
            (
                "ما الفرق بين شهادة الموقع (Leaf) ومفتاح سلطة الإصدار (CA)؟",
                "<p>الحظر يستهدف <strong>مفاتيح سلطات الإصدار (Intermediate / Root CA)</strong> مثل بعض الشهادات الوسيطة (مثل WE1). الانتقال إلى مفتاح P-384 مع Let's Encrypt أو سلسلة RSA/P-384 يحمي كامل السلسلة قبل الموعد.</p>",
            ),
            (
                "كيف تفحص وكلاء الذكاء الاصطناعي أو خطوط CI/CD حالة P-256 CA تلقائياً؟",
                "<p>عبر <code>POST https://ather-quantum.com/api/v1/scan</code> أو ربط خادم MCP البعيد مجاناً على <code>https://ather-quantum.com/mcp</code> (أداة <code>scan_tls</code>) — يعيد الرد حقلي <code>p256_ca_in_chain</code> و<code>p256_ca_subjects</code> مباشرة.</p>",
            ),
        ],
    },
    "de": {
        "eyebrow": "CHROME P-256 CA-VERTRAUENSENTZUG (15. MÄRZ 2027)",
        "title": "Chrome P-256 CA-Checker (15. März 2027) — Zertifikatskette live prüfen",
        "description": "Kostenloser Live-Check für Googles Chrome-Vertrauensentzug für P-256-CA-Schlüssel ab dem 15. März 2027. Prüft alle Intermediate- und Root-CAs sowie X25519MLKEM768 in 3 Sekunden.",
        "h1": "Blockiert Google Chrome Ihre Website ab dem 15. März 2027?",
        "lead": "Ab dem 15. März 2027 entzieht Google Chrome Zertifizierungsstellen-Schlüsseln (CA) auf Basis von ECDSA P-256 (secp256r1) das Vertrauen — betroffen sind über 173 Millionen TLS-Zertifikate. Prüfen Sie Ihre Zertifikatskette (Intermediate & Root CA) sowie Post-Quanten-TLS (X25519MLKEM768) in einem Live-Check.",
        "what_h": "Was dieser Live-Check auf Port 443 prüft",
        "what_items": [
            "Jedes Intermediate-CA- und gepinnte Root-CA-Zertifikat Ihrer Kette — markiert sofort jeden CA-Schlüssel mit ECDSA P-256 (secp256r1).",
            "Unterscheidet präzise zwischen CA-Schlüsseln (Ziel der Chrome-Richtlinie) und End-Entity-Zertifikaten.",
            "Prüft gleichzeitig hybriden Post-Quanten-Schlüsselaustausch (X25519MLKEM768), Präferenz-Downgrades und Kettenvalidität.",
        ],
        "fix_h": "So stellen Sie Ihre Zertifikatskette auf P-384 / RSA um",
        "fix_intro": "Bei Let's Encrypt (ACME) wechselt ein P-384-Schlüssel automatisch auf die reine P-384-Kette (z. B. YE2 → Root YE → ISRG Root X2) ohne P-256-CA-Schlüssel:",
        "cta_h": "Alle Subdomains prüfen & Rückfälle bei Verlängerungen verhindern",
        "cta_mon": "<strong>Tägliches Monitoring (ab 29 €/Monat):</strong> prüft 10–100 Domains täglich und warnt sofort, falls eine ACME-Verlängerung oder ein CDN-Wechsel zurück auf eine P-256-CA-Kette fällt.",
        "cta_mon_btn": "Tägliches Monitoring starten →",
        "cta_audit": "<strong>Organisations-Audit (490 €) / 50-Host MSP-Pilot (290 €):</strong> vollständige Subdomain-Prüfung, signierte Ed25519-Quittungen, CycloneDX 1.6 CBOM und druckfertiges Ampel-PDF.",
        "cta_audit_btn": "Audit anfordern →",
        "faq_h": "Häufige Fragen",
        "faq": [
            (
                "Warum entzieht Google Chrome P-256-CA-Schlüsseln am 15. März 2027 das Vertrauen?",
                "<p>Aufgrund neuer kryptografischer Bedenken rund um NIST P-256 (secp256r1) beendet Chrome ab dem 15. März 2027 das Vertrauen in P-256-CA-Schlüssel. Betroffene Websites zeigen Besuchern eine Vollbild-Sicherheitswarnung.</p>",
            ),
            (
                "Wie prüfe ich mehrere Domains oder Subdomains automatisiert?",
                "<p>Über <code>POST https://ather-quantum.com/api/v1/scan</code>, unseren Remote-MCP-Server <code>https://ather-quantum.com/mcp</code> oder unser tägliches Monitoring (ab 29 €/Monat) — die JSON-Antwort liefert <code>p256_ca_in_chain</code> und <code>p256_ca_subjects</code>.</p>",
            ),
        ],
    },
}


def page(lang: str) -> dict:
    return PAGES.get(lang) or PAGES["en"]


def jsonld(lang: str, base: str, org: dict) -> list[dict]:
    p = page(lang)
    url = f"{base}{PATH}?lang={lang}"
    web_app = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": p["title"],
        "description": p["description"],
        "url": url,
        "applicationCategory": "SecurityApplication",
        "operatingSystem": "Any",
        "inLanguage": lang,
        "dateModified": UPDATED,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "publisher": org,
    }
    faq_page = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a.replace("<p>", "").replace("</p>", "")},
            }
            for q, a in p["faq"]
        ],
    }
    return [web_app, faq_page]
