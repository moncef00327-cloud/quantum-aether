"""High-intent factual comparison landing pages (/vs-censys and /vs-securitytrails) in en/de/ar.

Positions Quantum Aether honestly as the specialized Post-Quantum TLS (X25519MLKEM768),
Ed25519 signed measurement evidence (JWKS), remote MCP/A2A/x402, and DACH-focused reporting
that complements internet-wide scanners like Censys and SecurityTrails.
"""
from __future__ import annotations

from flask import render_template, url_for

ENDPOINTS = ("site.vs_censys_page", "site.vs_securitytrails_page")

PAGES = {
    "censys": {
        "slug": "censys",
        "competitor": "Censys",
        "en": {
            "title": "Quantum Aether vs Censys: PQC TLS, Ed25519 & MCP",
            "meta": "Censys maps internet-wide attack surfaces. Quantum Aether adds browser-order X25519MLKEM768 downgrade detection, offline-verifiable Ed25519 TLS receipts, remote MCP/x402, and German NIS2/BSI MSP reporting.",
            "kicker": "Comparison · Post-Quantum TLS & Agent Security Layer",
            "h1": "Censys maps the internet. Quantum Aether verifies Post-Quantum TLS & AI-agent trust.",
            "lead": "You do not need to replace Censys to close the post-quantum gap. Censys excels at internet-wide IP/certificate discovery and publishes a daily-updated global PQC TLS adoption dashboard (by country, network, and algorithm); Quantum Aether adds the focused layer for live single-domain browser-order X25519MLKEM768 verification, hidden server-preference downgrade detection, Chrome P-256 CA checks, signed measurement evidence with an explicit vantage and timestamp in the relevant products, remote MCP/x402, and DACH-focused reports that reference NIS2/BSI TR-02102-2 requirements. These reports are not compliance certifications.",
            "best_for_us": "Teams & MSPs needing live single-domain X25519MLKEM768 measurements, signed records with a measurement point and UTC timestamp for audit preparation, remote MCP/x402 integration, and predictable European pricing (29 €/mo Starter, 99 €/mo Business, 290 € MSP Pilot). Measurements and reports do not certify NIS2 or DORA compliance.",
            "best_for_them": "Enterprise SOC teams, researchers, and press needing broad internet-wide IPv4/port discovery, threat hunting, and Censys's daily global PQC TLS adoption observatory across ~134M observed services.",
            "rows": [
                ("Global PQC adoption observatory vs live single-domain measurement", "Live on-demand port-443 measurement for a specific domain/hostname + curated sector watchlists — not an internet-wide IPv4 census. Signed receipts are provided with relevant monitoring, audit and paid evidence products; free scan is unsigned.", "Daily-updated global PQC TLS adoption dashboard by country, network/ASN, and algorithm (Dec 3, 2026 report: ~26.9M of ~134M observed TLS services supported ≥1 PQC algorithm)"),
                ("Live browser-order X25519MLKEM768 handshake check", "Yes — detects silent PQ-supported-but-classical-preferred downgrades", "Internet-wide periodic TLS/PQC survey telemetry; focused on broad macro visibility"),
                ("Offline-verifiable Ed25519 JWS measurement receipts (JWKS)", "Signed receipts are included with monitoring, audit and paid evidence products; the free scan is unsigned (/.well-known/jwks.json)", "Check the provider's current documentation for per-scan signed receipts and independent verification"),
                ("Remote MCP Server, A2A Card & Base USDC x402 API", "Yes — free remote MCP (100/100 mcptry) + $0.10 batch-scan / $0.25 CBOM", "Traditional enterprise API key model"),
                ("German MSP measurement report referencing NIS2 / BSI TR-02102-2", "Yes — 290 € one-time pilot (up to 50 hosts, German Ampel PDF); not a certification", "Compare current scope and pricing with the provider's quote"),
                ("Transparent SMB & MSP pricing", "Free scan · 29 €/mo (10 hosts) · 99 €/mo (100 hosts) · 290 € Pilot", "Enterprise sales / higher tier pricing"),
            ],
            "faq": [
                ("Should we cancel Censys to use Quantum Aether?", "No. Censys can support broad attack-surface discovery, while Quantum Aether provides focused post-quantum TLS measurements, signed evidence in relevant paid products, and AI-agent MCP/x402 workflows. The evidence supports audit preparation; it does not certify regulatory compliance."),
                ("Why can a host look PQ-ready in standard scanners yet fail real browsers?", "Some TLS 1.3 servers support X25519MLKEM768 when offered alone, but enforce a server preference order that ranks classical x25519 first—silently downgrading Chrome, Firefox, and Safari. Quantum Aether explicitly tests both browser-order and PQ-only handshakes."),
            ],
        },
        "de": {
            "title": "Quantum Aether vs. Censys: PQC-TLS & NIS2",
            "meta": "Censys kartiert Angriffsflächen im Internet. Quantum Aether ergänzt Post-Quanten-TLS-Messungen (X25519MLKEM768), signierte Ed25519-Belege in kostenpflichtigen Produkten, Remote-MCP und DACH-Messberichte ab 29 €/Monat.",
            "kicker": "Vergleich · Post-Quanten-TLS & DACH-Compliance",
            "h1": "Censys kartiert das Internet. Quantum Aether misst Post-Quanten-TLS für KI-Agenten.",
            "lead": "Sie müssen Censys nicht ablösen. Censys ist stark bei globaler Asset- und Port-Suche und bietet ein täglich aktualisiertes globales PQC-TLS-Dashboard nach Land, Netzwerk und Algorithmus; Quantum Aether liefert die gezielte Schicht für Live-Einzeldomain-Prüfungen (Browser-Reihenfolge X25519MLKEM768, versteckte Präferenz-Downgrades, Chrome-P-256-CA-Check), offline prüfbare Ed25519-Belege mit Messpunkt und Zeitstempel, Remote-MCP und deutsche IT-Dienstleister-Berichte (BSI TR-02102-2 / NIS2).",
            "best_for_us": "IT-Dienstleister (MSPs) und Sicherheitsteams im DACH-Raum, die prüffähige Live-Einzeldomain-Belege (Ed25519 mit Messpunkt & UTC-Zeitstempel), deutsche Ampel-PDFs (290 € Pilot für 50 Hosts) und tägliches PQC-Monitoring ab 29 €/Monat brauchen.",
            "best_for_them": "Große SOC-Teams, Forschung und Presse mit Fokus auf globale IPv4-/Port-Suche, Threat-Hunting und das täglich aktualisierte globale PQC-TLS-Observatorium über ca. 134 Mio. TLS-Dienste.",
            "rows": [
                ("Globales PQC-Observatorium vs. Live-Nachweis pro Domain", "Live-Port-443-Prüfung auf Abruf für konkrete Domains/Hostnamen (Messpunkt: eu-central, exakter UTC-Zeitstempel, Ed25519-Beleg) + kuratierte Sektor-Watchlists — kein internetweiter IPv4-Zensus", "Täglich aktualisiertes globales PQC-TLS-Dashboard nach Land, Netzwerk/ASN und Algorithmus (Bericht 03.12.2026: ca. 26,9 Mio. von ca. 134 Mio. erfassten TLS-Diensten mit mind. einem PQC-Algorithmus)"),
                ("Live-Prüfung auf X25519MLKEM768 in Browser-Reihenfolge", "Ja — erkennt auch versteckte Präferenz-Downgrades auf x25519", "Periodische internetweite TLS-/PQC-Telemetrie mit Fokus auf Makro-Sicht"),
                ("Offline prüfbare Ed25519-JWS-Messbelege (JWKS)", "Signierte Belege sind in Monitoring-, Audit- und kostenpflichtigen Evidenzprodukten enthalten; der kostenlose Scan ist unsigniert (/.well-known/jwks.json)", "Aktuelle Dokumentation zu signierten Einzelmessungen und unabhängiger Prüfung beim Anbieter klären"),
                ("Remote-MCP-Server, A2A-Card & Base-USDC x402", "Ja — kostenloser Remote-MCP + $0.10 Batch-Scan / $0.25 CBOM", "Klassisches Enterprise-API-Modell"),
                ("Deutscher NIS2- / BSI-TR-02102-2-MSP-Pilotbericht", "Ja — 290 € einmalig (bis 50 Hostnamen, deutsches Ampel-PDF)", "Englischsprachige Enterprise-Verträge"),
                ("Transparente KMU- & MSP-Preise", "Gratis-Check · 29 €/Monat (10 Hosts) · 99 €/Monat (100 Hosts)", "Enterprise-Vertrieb / höhere Einstiegspreise"),
            ],
            "faq": [
                ("Müssen wir Censys kündigen, um Quantum Aether zu nutzen?", "Nein. Quantum Aether ergänzt Ihre vorhandenen Werkzeuge mit fokussierten Post-Quanten-TLS-Messungen und signierten Belegen in den jeweiligen kostenpflichtigen Produkten. Ein Beleg kann die Audit-Vorbereitung unterstützen, bescheinigt aber keine NIS2- oder DORA-Konformität."),
                ("Warum fallen manche Server trotz PQ-Unterstützung auf klassisches TLS zurück?", "Wenn ein TLS-1.3-Server klassisches x25519 in der Server-Reihenfolge vor X25519MLKEM768 priorisiert, handeln Chrome, Firefox und Safari klassisch aus. Quantum Aether prüft beide Modi explizit."),
            ],
        },
        "ar": {
            "title": "Quantum Aether مقابل Censys: PQC TLS وMCP",
            "meta": "يركّز Censys على اكتشاف أصول الإنترنت، بينما يقدم Quantum Aether قياسات X25519MLKEM768 وإثباتات Ed25519 موقعة ضمن المنتجات المدفوعة وخادم MCP وتقارير DACH تبدأ من 29 € شهرياً.",
            "kicker": "مقارنة تقنية · طبقة التشفير المقاوم للكم والوكلاء",
            "h1": "Censys لمسح الإنترنت التقليدي. Quantum Aether لإثبات Post-Quantum TLS وثقة الوكلاء.",
            "lead": "لا تحتاج إلى استبدال Censys؛ يبرع في اكتشاف الأصول على مستوى الإنترنت ويوفّر لوحة تبنٍّ عالمية لـ PQC على TLS، بينما يركز Quantum Aether على قياس TLS مباشر لنطاق محدد وكشف تراجع تفضيل الخادم، مع إثباتات Ed25519 الموقعة ضمن منتجات المراقبة والتدقيق المدفوعة. الفحص المجاني غير موقّع، والتقارير لا تمثل شهادة امتثال.",
            "best_for_us": "شركات الأمن ومزوّدو MSP الباحثون عن قياسات TLS مباشرة وإثباتات موقعة ضمن المنتجات المدفوعة لاستخدامها في التحضير للمراجعات، وتكامل MCP بأسعار واضحة (29 €/شهر Starter · 99 €/شهر Business · 290 € بايلوت MSP). هذه المخرجات لا تثبت امتثال NIS2 أو DORA.",
            "best_for_them": "فرق SOC الكبرى والباحثون والصحافة الذين يحتاجون مسحاً شاملاً للمنافذ على نطاق الإنترنت ولوحة Censys اليومية لتبنّي PQC العالمي عبر نحو 134 مليون خدمة TLS مرصودة.",
            "rows": [
                ("مرصد التبني العالمي مقابل القياس الحي لنطاق محدد", "قياس حي على المنفذ 443 لنطاق محدد مع قوائم قطاعية — وليس مسحاً شاملاً لكامل فضاء IPv4. الإثباتات الموقعة متاحة ضمن منتجات المراقبة والتدقيق المدفوعة؛ الفحص المجاني غير موقّع.", "لوحة تبنٍّ عالمية لـ PQC على TLS تُحدّث يومياً حسب الدولة والشبكة والخوارزمية (تقرير 3 ديسمبر 2026: قرابة 26.9 مليون من نحو 134 مليون خدمة TLS مرصودة تدعم خوارزمية PQC واحدة على الأقل)"),
                ("فحص X25519MLKEM768 بترتيب المتصفح الحقيقي", "نعم — يكشف التراجع الصامت حين يفضّل الخادم x25519 الكلاسيكي", "قياسات مسح دورية واسعة النطاق تركّز على الرؤية الكلية للإنترنت"),
                ("إثباتات قياس Ed25519 JWS قابلة للتحقق دون إنترنت (JWKS)", "الإثباتات الموقعة متاحة ضمن المراقبة والتدقيق ومنتجات الأدلة المدفوعة؛ الفحص المجاني غير موقّع (/.well-known/jwks.json)", "تحقق من وثائق المزود الحالية بشأن توقيع كل قياس والتحقق المستقل منه"),
                ("خادم MCP بعيد وبطاقة A2A ومدفوعات x402", "نعم — خادم MCP مجاني (100/100 على mcptry) + $0.10 فحص جماعي", "نموذج API مؤسسي تقليدي"),
                ("تقرير قياس ألماني لمزودي MSP مع مراجع NIS2 وBSI", "نعم — 290 € لمرة واحدة (حتى 50 نطاقاً)؛ ليس شهادة امتثال", "قارن النطاق والسعر الحاليين عبر عرض المزود"),
                ("أسعار شفافة للشركات الصغيرة والمتوسطة", "فحص مجاني · 29 €/شهر · 99 €/شهر · 290 € بايلوت", "تسعير مؤسسي مرتفع"),
            ],
            "faq": [
                ("هل نحتاج لإلغاء Censys لاستخدام Quantum Aether؟", "لا. استخدم Censys لاكتشاف الأصول على نطاق واسع، وQuantum Aether لقياسات TLS ما بعد الكم وإثباتات موقعة ضمن المنتجات المدفوعة وتكامل MCP. هذه الإثباتات تساعد في التحضير للمراجعة لكنها لا تمنح اعتماد امتثال."),
                ("لماذا تبدو بعض الخوادم جاهزة في ماسحات تقليدية لكنها تفشل مع المتصفحات؟", "لأن بعض خوادم TLS 1.3 تدعم X25519MLKEM768 لكنها ترتّب x25519 الكلاسيكي أولاً، فتسقط متصفحات Chrome وFirefox وSafari تلقائياً إلى التشفير الكلاسيكي. نكشف هذا الخطأ بدقة."),
            ],
        },
    },
    "securitytrails": {
        "slug": "securitytrails",
        "competitor": "SecurityTrails",
        "en": {
            "title": "Quantum Aether vs SecurityTrails: Live PQC TLS & MCP",
            "meta": "Compare Quantum Aether and SecurityTrails: move beyond historical DNS records with live X25519MLKEM768 handshake monitoring, signed Ed25519 receipts, remote MCP, and European NIS2 compliance starting at 29 €/mo.",
            "kicker": "Comparison · Live PQ-TLS Monitoring vs Historical DNS",
            "h1": "SecurityTrails tracks DNS history. Quantum Aether proves live Post-Quantum TLS & agent security.",
            "lead": "SecurityTrails is built for historical DNS and passive domain reconnaissance. Quantum Aether focuses on what compliance auditors and AI agents need next: live TLS 1.3 X25519MLKEM768 verification, continuous regression alerts, offline-verifiable Ed25519 receipts, CycloneDX 1.6 CBOM exports, and native MCP/x402 access.",
            "best_for_us": "DevSecOps teams, AI agent builders, and European MSPs who need live PQ-TLS measurement evidence, regression monitoring from 29 €/mo, and native MCP/x402 integration. The measurements do not certify compliance.",
            "best_for_them": "Investigators and threat-intel analysts researching historical DNS/WHOIS ownership timelines.",
            "rows": [
                ("Live Post-Quantum TLS (X25519MLKEM768) verification", "Yes — live handshake + server-preference downgrade detection", "Primarily passive DNS / WHOIS / domain history"),
                ("Signed Ed25519 JWS measurement receipts + CycloneDX 1.6 CBOM", "Available with the relevant monitoring, audit or paid evidence product; verifiable offline via /.well-known/jwks.json", "Check the provider's current public documentation for signed PQC receipts and verifier support"),
                ("Native Remote MCP Server & Base USDC x402 endpoints", "Yes — zero API key for free MCP + pay-per-call x402", "Conventional REST API key plans"),
                ("Daily PQ-TLS regression monitoring & cert expiry alerts", "Yes — 80% off first month (5.80 €), then 29 €/mo (10 hosts) or 99 €/mo (100 hosts)", "Focused on DNS/asset inventory changes"),
                ("DACH MSP Partner Pilot (German Ampel PDF, up to 50 hosts)", "Yes — 290 € one-time pilot with optional partner logo", "Not offered as localized German NIS2/BSI MSP PDF"),
            ],
            "faq": [
                ("Can Quantum Aether replace SecurityTrails for DNS history?", "No — if you need multi-year historical DNS A/MX/WHOIS archives, keep SecurityTrails. Use Quantum Aether for live post-quantum TLS readiness, daily regression monitoring, signed Ed25519 receipts, and MCP/x402 automation."),
                ("How fast can we test our domains?", "Run a free single-domain check right on this page in seconds (no signup), or start daily monitoring with 80% off your first month (5.80 € instead of 29 €, cancel any time)."),
            ],
        },
        "de": {
            "title": "Quantum Aether vs. SecurityTrails: PQC-TLS & MCP",
            "meta": "Vergleich Quantum Aether vs. SecurityTrails: Live-Messung von X25519MLKEM768, signierte Ed25519-Belege in kostenpflichtigen Produkten, CycloneDX-1.6-CBOM und Remote-MCP ab 29 €/Monat.",
            "kicker": "Vergleich · Live-PQ-TLS-Monitoring vs. DNS-Historie",
            "h1": "SecurityTrails zeigt DNS-Historie. Quantum Aether misst Post-Quanten-TLS und dokumentiert Ergebnisse.",
            "lead": "SecurityTrails ist auf historische DNS- und WHOIS-Daten spezialisiert. Quantum Aether misst öffentliche X25519MLKEM768-Handshakes, überwacht tägliche Änderungen und bietet signierte Ed25519-Belege in den jeweiligen Monitoring-, Audit- und kostenpflichtigen Evidenzprodukten. Ein kostenloser Scan ist unsigniert; ein Bericht ist keine Compliance-Zertifizierung.",
            "best_for_us": "Teams und IT-Dienstleister im DACH-Raum mit Bedarf an täglicher PQC-Überwachung ab 29 €/Monat, signierten Messbelegen und Remote-MCP.",
            "best_for_them": "Analysten für historische DNS- und WHOIS-Recherchen.",
            "rows": [
                ("Live-Post-Quanten-TLS-Prüfung (X25519MLKEM768)", "Ja — inkl. Erkennung von Server-Präferenz-Downgrades", "Fokus auf passive DNS-/WHOIS-Historie"),
                ("Signierte Ed25519-Messbelege & CycloneDX 1.6 CBOM", "In den jeweiligen Monitoring-, Audit- und kostenpflichtigen Evidenzprodukten; kostenloser Scan unsigniert", "Aktuelle Produktdokumentation zu signierten PQC-Messbelegen beim Anbieter prüfen"),
                ("Remote-MCP-Server & Base-USDC x402 API", "Ja — kostenloser Remote-MCP ohne API-Key + x402", "Klassische REST-API-Tarife"),
                ("Tägliches PQC-Regressions- & Zertifikats-Monitoring", "Ja — 80 % Rabatt im 1. Monat (5,80 €), danach 29 €/Monat (10 Hosts) / 99 € (100 Hosts)", "Fokus auf DNS-Änderungen"),
                ("DACH-MSP-Messbericht bis 50 Hosts", "Ja — 290 € einmalig, optional mit Partner-Logo; keine Compliance-Zertifizierung", "Die geprüften öffentlichen Seiten beschreiben vor allem DNS-/WHOIS-Historie; Umfang beim Anbieter erfragen"),
            ],
            "faq": [
                ("Ersetzt Quantum Aether SecurityTrails für historische DNS-Daten?", "Nein — für mehrjährige DNS-/WHOIS-Archive bleibt SecurityTrails ideal. Quantum Aether ergänzt die Live-Messung von Post-Quanten-TLS, signierten Ed25519-Nachweisen und NIS2-Berichten."),
                ("Wie schnell können wir unsere Domains testen?", "Sofort kostenlos oben auf dieser Seite ohne Anmeldung — oder tägliches Monitoring mit 80 % Rabatt im ersten Monat (5,80 € statt 29 €, jederzeit kündbar)."),
            ],
        },
        "ar": {
            "title": "Quantum Aether مقابل SecurityTrails: PQC TLS",
            "meta": "قارن بين Quantum Aether وSecurityTrails: قياس حيّ لـ X25519MLKEM768 وإثباتات Ed25519 موقعة ضمن المنتجات المدفوعة وCBOM وخادم MCP ومراقبة يومية تبدأ من 29 €/شهر.",
            "kicker": "مقارنة تقنية · مراقبة PQ-TLS الحية مقابل سجل DNS التاريخي",
            "h1": "SecurityTrails لسجل DNS التاريخي. Quantum Aether لإثبات Post-Quantum TLS الحي والوكلاء.",
            "lead": "يتميّز SecurityTrails بأرشيف DNS التاريخي وبيانات WHOIS. أما Quantum Aether فيركّز على قياس مصافحة TLS 1.3 لـ X25519MLKEM768، ومراقبة التراجع اليومية، وإثباتات Ed25519 ضمن منتجات المراقبة والتدقيق المدفوعة، وتقارير CycloneDX 1.6 CBOM وتكامل MCP/x402. الفحص المجاني غير موقّع، والتقرير ليس شهادة امتثال.",
            "best_for_us": "فرق الأمن ومطوّرو الوكلاء وشركات MSP الباحثة عن مراقبة PQC يومية بدءاً من 29 €/شهر وإثباتات قياس موقعة ضمن المنتجات المدفوعة. هذه المخرجات لا تمثل شهادة امتثال.",
            "best_for_them": "الباحثون الذين يحتاجون أرشيف سجلات DNS وWHOIS لعدة سنوات.",
            "rows": [
                ("فحص X25519MLKEM768 الحيّ وكشف تراجع التفضيل", "نعم — قياس مصافحة TLS حقيقية بترتيب المتصفح", "يركّز أساساً على أرشيف DNS وWHOIS"),
                ("إثباتات قياس Ed25519 موقّعة + CycloneDX 1.6 CBOM", "متاحة ضمن منتج المراقبة أو التدقيق أو الأدلة المدفوعة؛ يمكن التحقق منها دون إنترنت عبر /.well-known/jwks.json", "تحقق من وثائق المزود العامة الحالية بشأن إثباتات PQC الموقّعة وأداة التحقق"),
                ("خادم MCP بعيد ومدفوعات Base USDC x402", "نعم — خادم MCP مجاني دون مفتاح API + x402", "خطط REST API تقليدية"),
                ("مراقبة يومية لتراجع التشفير وانتهاء الشهادات", "نعم — خصم 80% على أول شهر (5.80 €) ثم 29 €/شهر (10 نطاقات) أو 99 € (100)", "يركّز على تغيرات سجلات DNS"),
                ("تقرير قياس MSP حتى 50 نطاقاً", "نعم — 290 € لمرة واحدة مع شعار الشريك اختيارياً؛ ليس شهادة امتثال", "الصفحات العامة التي راجعناها تركز على سجل DNS وWHOIS؛ تحقق من نطاق أي خدمة تقارير لدى المزود"),
            ],
            "faq": [
                ("هل يستبدل Quantum Aether أرشيف DNS في SecurityTrails؟", "لا؛ إذا كنت تحتاج أرشيف DNS التاريخي فاحتفظ بـ SecurityTrails، وأضف Quantum Aether للفحص الحي لـ Post-Quantum TLS والمراقبة اليومية وإيصالات Ed25519 وتكامل MCP."),
                ("كم يستغرق اختبار نطاقنا الآن؟", "ثوانٍ معدودة مجاناً من صندوق الفحص في هذه الصفحة بدون تسجيل، أو بدء المراقبة اليومية بخصم 80% على أول شهر (5.80 € بدل 29 €، إلغاء في أي وقت)."),
            ],
        },
    },
}

UI = {
    "en": {
        "col_cap": "Capability",
        "col_us": "Quantum Aether",
        "best_us": "Best fit for Quantum Aether",
        "best_them": "Best fit for",
        "faq_title": "Frequently asked questions",
        "cta_trial": "Start daily monitoring — 80% off first month (5.80 €)",
        "cta_msp": "MSP Partner Pilot (50 hosts · 290 €) ↗",
        "cta_mcp": "Remote MCP & x402 setup ↗",
        "other_vs": "Also compare:",
    },
    "de": {
        "col_cap": "Funktion",
        "col_us": "Quantum Aether",
        "best_us": "Ideal für Quantum Aether",
        "best_them": "Ideal für",
        "faq_title": "Häufige Fragen",
        "cta_trial": "Monitoring starten — 80 % Rabatt im 1. Monat (5,80 €)",
        "cta_msp": "MSP-Partner-Pilot (50 Hosts · 290 €) ↗",
        "cta_mcp": "Remote-MCP & x402 einrichten ↗",
        "other_vs": "Weiterer Vergleich:",
    },
    "ar": {
        "col_cap": "الميزة",
        "col_us": "Quantum Aether",
        "best_us": "الأنسب مع Quantum Aether",
        "best_them": "الأنسب مع",
        "faq_title": "أسئلة شائعة",
        "cta_trial": "ابدأ المراقبة اليومية — خصم 80% على أول شهر (5.80 €)",
        "cta_msp": "برنامج MSP Pilot (50 نطاقاً · 290 €) ↗",
        "cta_mcp": "إعداد خادم MCP وx402 ↗",
        "other_vs": "مقارنة أخرى:",
    },
}


def register(bp, deps):
    """deps: lang, base, de_pages, de_endpoints."""
    for ep in ENDPOINTS:
        deps["de_pages"].add(ep)
        deps["de_endpoints"].add(ep)

    def _render(key: str, ep: str):
        lang = deps["lang"]()
        page = PAGES[key]
        d = page.get(lang, page["en"])
        ui = UI.get(lang, UI["en"])
        other_key = "securitytrails" if key == "censys" else "censys"
        other_ep = "site.vs_securitytrails_page" if key == "censys" else "site.vs_censys_page"
        return render_template(
            "vs_competitor.html",
            slug=page["slug"],
            competitor=page["competitor"],
            other_competitor=PAGES[other_key]["competitor"],
            other_url=url_for(other_ep, lang=lang),
            d=d,
            ui=ui,
            lang_code=lang,
            page_url=deps["base"]() + url_for(ep),
        )

    @bp.get("/vs-censys")
    def vs_censys_page():
        return _render("censys", "site.vs_censys_page")

    @bp.get("/vs-securitytrails")
    def vs_securitytrails_page():
        return _render("securitytrails", "site.vs_securitytrails_page")
