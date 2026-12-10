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
                ("Daily PQ-TLS regression monitoring & cert expiry alerts", "Yes — 29 €/mo (10 hosts) or 99 €/mo (100 hosts), 14-day free trial", "Focused on DNS/asset inventory changes"),
                ("DACH MSP Partner Pilot (German Ampel PDF, up to 50 hosts)", "Yes — 290 € one-time pilot with optional partner logo", "Not offered as localized German NIS2/BSI MSP PDF"),
            ],
            "faq": [
                ("Can Quantum Aether replace SecurityTrails for DNS history?", "No — if you need multi-year historical DNS A/MX/WHOIS archives, keep SecurityTrails. Use Quantum Aether for live post-quantum TLS readiness, daily regression monitoring, signed Ed25519 receipts, and MCP/x402 automation."),
                ("How fast can we test our domains?", "Run a free single-domain check right on this page in seconds (no signup), or start daily monitoring (29 €/month, 14-day free trial, cancel any time)."),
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
                ("Tägliches PQC-Regressions- & Zertifikats-Monitoring", "Ja — 29 €/Monat (10 Hosts) / 99 € (100 Hosts), 14 Tage gratis", "Fokus auf DNS-Änderungen"),
                ("DACH-MSP-Messbericht bis 50 Hosts", "Ja — 290 € einmalig, optional mit Partner-Logo; keine Compliance-Zertifizierung", "Die geprüften öffentlichen Seiten beschreiben vor allem DNS-/WHOIS-Historie; Umfang beim Anbieter erfragen"),
            ],
            "faq": [
                ("Ersetzt Quantum Aether SecurityTrails für historische DNS-Daten?", "Nein — für mehrjährige DNS-/WHOIS-Archive bleibt SecurityTrails ideal. Quantum Aether ergänzt die Live-Messung von Post-Quanten-TLS, signierten Ed25519-Nachweisen und NIS2-Berichten."),
                ("Wie schnell können wir unsere Domains testen?", "Sofort kostenlos oben auf dieser Seite ohne Anmeldung — oder tägliches Monitoring (29 €/Monat, 14 Tage gratis, jederzeit kündbar)."),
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
                ("مراقبة يومية لتراجع التشفير وانتهاء الشهادات", "نعم — 29 €/شهر (10 نطاقات) أو 99 € (100)، تجربة مجانية 14 يوماً", "يركّز على تغيرات سجلات DNS"),
                ("تقرير قياس MSP حتى 50 نطاقاً", "نعم — 290 € لمرة واحدة مع شعار الشريك اختيارياً؛ ليس شهادة امتثال", "الصفحات العامة التي راجعناها تركز على سجل DNS وWHOIS؛ تحقق من نطاق أي خدمة تقارير لدى المزود"),
            ],
            "faq": [
                ("هل يستبدل Quantum Aether أرشيف DNS في SecurityTrails؟", "لا؛ إذا كنت تحتاج أرشيف DNS التاريخي فاحتفظ بـ SecurityTrails، وأضف Quantum Aether للفحص الحي لـ Post-Quantum TLS والمراقبة اليومية وإيصالات Ed25519 وتكامل MCP."),
                ("كم يستغرق اختبار نطاقنا الآن؟", "ثوانٍ معدودة مجاناً من صندوق الفحص في هذه الصفحة بدون تسجيل، أو بدء المراقبة اليومية (29 €/شهر، تجربة مجانية 14 يوماً، إلغاء في أي وقت)."),
            ],
        },
    },
    "cloudflare-radar": {
        "slug": "cloudflare-radar",
        "competitor": "Cloudflare Radar",
        "en": {
            "title": "Quantum Aether vs Cloudflare Radar: Free Post-Quantum TLS Checker",
            "meta": "Cloudflare Radar shows the global post-quantum adoption picture and a quick host check. Quantum Aether adds browser-order X25519MLKEM768 downgrade detection, offline-verifiable Ed25519 receipts, daily monitoring and alerts, and MCP/x402 for agents.",
            "kicker": "Comparison · Free Post-Quantum TLS Checker",
            "h1": "Cloudflare Radar shows the global picture. Quantum Aether verifies and monitors your own domains.",
            "lead": "Cloudflare Radar is excellent for the worldwide post-quantum adoption dashboard and a fast one-off host check. Quantum Aether is the focused layer for your own domains: a free browser-order X25519MLKEM768 check that detects silent server-preference downgrades, offline-verifiable Ed25519 receipts, daily monitoring with email alerts, a Chrome March 2027 P-256 CA check, and remote MCP/x402 for AI agents.",
            "best_for_us": "Teams and MSPs that need to verify and continuously monitor specific domains, keep signed audit-ready evidence, and integrate with AI agents — free scan, 14-day free trial, then 29 €/mo (10 domains) or 99 €/mo (100 domains).",
            "best_for_them": "Anyone wanting the macro view of global post-quantum TLS adoption, or a quick yes/no host check from Cloudflare's network.",
            "rows": [
                ("Free instant per-domain post-quantum TLS check", "Yes — browser-order X25519MLKEM768 handshake, grade, TLS version and certificate details, no sign-up", "Yes — a quick host check plus a global adoption dashboard"),
                ("Detects silent server-preference downgrades", "Yes — tests both browser-order and PQ-only handshakes to catch PQ-supported-but-classical-preferred", "Macro visibility focus; check the provider's current host-check scope"),
                ("Offline-verifiable Ed25519 signed receipts (JWKS)", "Yes — signed receipts with monitoring, audit and paid evidence products (/.well-known/jwks.json); free scan is unsigned", "Not the product's focus; it reports network-wide adoption telemetry"),
                ("Daily monitoring with email alerts on changes", "Yes — daily re-checks of your domains with alerts and CSV history", "Dashboards and traffic analytics rather than per-domain subscription alerts"),
                ("Remote MCP server, A2A card and Base USDC x402 for agents", "Yes — free remote MCP + $0.10 batch-scan / $0.25 live CBOM", "Enterprise APIs and dashboards"),
                ("Transparent SMB and MSP pricing", "Free scan · 14-day free trial · 29 €/mo · 99 €/mo · 290 € MSP Pilot", "Bundled with Cloudflare's platform"),
            ],
            "faq": [
                ("Is Quantum Aether a free post-quantum TLS checker like Cloudflare Radar?", "Yes — the instant per-domain scan and summary are free with no sign-up. Quantum Aether adds browser-order downgrade detection, offline-verifiable Ed25519 receipts, and optional daily monitoring (14-day free trial, then 29 €/month)."),
                ("Why can a domain look post-quantum ready yet still be downgraded in real browsers?", "A TLS 1.3 server can support X25519MLKEM768 but rank classical x25519 first in its preference order, so Chrome, Firefox and Safari negotiate classical silently. Quantum Aether tests both orders and flags the downgrade."),
            ],
        },
        "de": {
            "title": "Quantum Aether vs. Cloudflare Radar: kostenloser Post-Quanten-TLS-Checker",
            "meta": "Cloudflare Radar zeigt das globale Post-Quanten-Bild und eine schnelle Host-Prüfung. Quantum Aether ergänzt Browser-Reihenfolge-Prüfung (X25519MLKEM768), signierte Ed25519-Belege, tägliches Monitoring mit Alerts und MCP/x402.",
            "kicker": "Vergleich · kostenloser Post-Quanten-TLS-Checker",
            "h1": "Cloudflare Radar zeigt das globale Bild. Quantum Aether prüft und überwacht Ihre eigenen Domains.",
            "lead": "Cloudflare Radar ist stark für das weltweite Post-Quanten-Dashboard und eine schnelle einmalige Host-Prüfung. Quantum Aether liefert die gezielte Schicht für Ihre Domains: kostenlose Prüfung in Browser-Reihenfolge (X25519MLKEM768) inklusive Erkennung versteckter Präferenz-Downgrades, offline prüfbare Ed25519-Belege, tägliches Monitoring mit E-Mail-Alerts, Chrome-P-256-CA-Check (März 2027) und Remote-MCP/x402 für KI-Agenten.",
            "best_for_us": "Teams und IT-Dienstleister, die konkrete Domains prüfen und laufend überwachen, prüffähige signierte Belege behalten und KI-Agenten anbinden wollen — Gratis-Check, 14-Tage-Test, dann 29 €/Monat (10 Domains) oder 99 €/Monat (100 Domains).",
            "best_for_them": "Wer die Makro-Sicht auf die globale Post-Quanten-TLS-Verbreitung oder eine schnelle Ja/Nein-Host-Prüfung aus dem Cloudflare-Netz möchte.",
            "rows": [
                ("Kostenlose sofortige Post-Quanten-TLS-Prüfung pro Domain", "Ja — Handshake in Browser-Reihenfolge (X25519MLKEM768), Note, TLS-Version und Zertifikat, ohne Anmeldung", "Ja — schnelle Host-Prüfung plus globales Dashboard"),
                ("Erkennt versteckte Präferenz-Downgrades", "Ja — prüft Browser-Reihenfolge und PQ-only", "Fokus auf Makro-Sicht; aktuellen Prüfumfang beim Anbieter klären"),
                ("Offline prüfbare Ed25519-Belege (JWKS)", "Ja — signierte Belege in Monitoring-, Audit- und kostenpflichtigen Produkten; Gratis-Scan unsigniert", "Nicht der Produktfokus; liefert netzweite Telemetrie"),
                ("Tägliches Monitoring mit E-Mail-Alerts", "Ja — tägliche Re-Checks mit Alerts und CSV-Verlauf", "Dashboards statt Domain-Abo-Alerts"),
                ("Remote-MCP, A2A-Card und Base-USDC x402 für Agenten", "Ja — kostenloser Remote-MCP + $0.10 Batch / $0.25 CBOM", "Enterprise-APIs und Dashboards"),
                ("Transparente KMU- & MSP-Preise", "Gratis · 14-Tage-Test · 29 €/Monat · 99 €/Monat · 290 € Pilot", "Teil der Cloudflare-Plattform"),
            ],
            "faq": [
                ("Ist Quantum Aether ein kostenloser Post-Quanten-TLS-Checker wie Cloudflare Radar?", "Ja — der sofortige Scan pro Domain ist kostenlos und ohne Anmeldung. Zusätzlich gibt es Downgrade-Erkennung, signierte Ed25519-Belege und optionales tägliches Monitoring (14-Tage-Test, dann 29 €/Monat)."),
                ("Warum wirkt eine Domain PQ-bereit, wird aber im Browser klassisch ausgehandelt?", "Priorisiert der Server x25519 vor X25519MLKEM768, handeln Chrome, Firefox und Safari klassisch aus. Quantum Aether prüft beide Reihenfolgen und meldet das Downgrade."),
            ],
        },
        "ar": {
            "title": "Quantum Aether مقابل Cloudflare Radar: فاحص TLS ما بعد الكمّي المجاني",
            "meta": "يعرض Cloudflare Radar الصورة العالمية لتبنّي ما بعد الكم وفحصاً سريعاً للمضيف، بينما يضيف Quantum Aether فحص ترتيب المتصفح (X25519MLKEM768) وإثباتات Ed25519 الموقعة ومراقبة يومية مع تنبيهات وMCP/x402.",
            "kicker": "مقارنة · فاحص TLS ما بعد الكمّي المجاني",
            "h1": "Cloudflare Radar يعرض الصورة العالمية. Quantum Aether يفحص نطاقاتك ويراقبها.",
            "lead": "يبرع Cloudflare Radar في لوحة التبنّي العالمية وفي فحص سريع لمضيف واحد. أما Quantum Aether فهو الطبقة المركّزة لنطاقاتك: فحص مجاني بترتيب المتصفح (X25519MLKEM768) يكشف تراجع تفضيل الخادم الصامت، وإثباتات Ed25519 قابلة للتحقق دون إنترنت، ومراقبة يومية مع تنبيهات بريدية، وفحص شهادات Chrome P-256 (مارس 2027)، وخادم MCP/x402 للوكلاء.",
            "best_for_us": "الشركات ومزوّدو MSP الذين يريدون فحص نطاقات محددة ومراقبتها باستمرار، والاحتفاظ بإثباتات موقعة صالحة للمراجعة، والتكامل مع الوكلاء — فحص مجاني، تجربة 14 يوماً، ثم 29 €/شهر (10 نطاقات) أو 99 €/شهر (100 نطاق).",
            "best_for_them": "من يريد الرؤية الكلية لتبنّي TLS ما بعد الكم عالمياً أو فحصاً سريعاً نعم/لا لمضيف من شبكة Cloudflare.",
            "rows": [
                ("فحص مجاني فوري لـ TLS ما بعد الكم لكل نطاق", "نعم — مصافحة بترتيب المتصفح (X25519MLKEM768) ودرجة وإصدار TLS وتفاصيل الشهادة بلا تسجيل", "نعم — فحص سريع للمضيف ولوحة تبنٍّ عالمية"),
                ("كشف تراجع تفضيل الخادم الصامت", "نعم — يفحص ترتيب المتصفح وPQ فقط معاً", "التركيز على الرؤية الكلية؛ راجع نطاق فحص المزود الحالي"),
                ("إثباتات Ed25519 موقعة قابلة للتحقق دون إنترنت (JWKS)", "نعم — ضمن منتجات المراقبة والتدقيق والأدلة المدفوعة؛ الفحص المجاني غير موقّع", "ليس تركيز المنتج؛ يقدّم قياسات تبنٍّ على مستوى الشبكة"),
                ("مراقبة يومية مع تنبيهات بريدية عند التغيّر", "نعم — إعادة فحص يومية مع تنبيهات وسجل CSV", "لوحات وتحليلات بدل تنبيهات اشتراك لكل نطاق"),
                ("خادم MCP وبطاقة A2A ومدفوعات x402 للوكلاء", "نعم — MCP مجاني + $0.10 فحص جماعي / $0.25 CBOM", "واجهات ولوحات مؤسسية"),
                ("أسعار شفافة للشركات الصغيرة ومزوّدي MSP", "مجاني · تجربة 14 يوماً · 29 €/شهر · 99 €/شهر · 290 € بايلوت", "مضمّن ضمن منصة Cloudflare"),
            ],
            "faq": [
                ("هل Quantum Aether فاحص TLS ما بعد الكم مجاني مثل Cloudflare Radar؟", "نعم — الفحص الفوري لكل نطاق والملخص مجانيان بلا تسجيل. ويضيف كشف التراجع وإثباتات Ed25519 الموقعة ومراقبة يومية اختيارية (تجربة 14 يوماً ثم 29 €/شهر)."),
                ("لماذا يبدو نطاق جاهزاً لما بعد الكم لكنه يتراجع في المتصفحات؟", "قد يدعم خادم TLS 1.3 الخوارزمية لكنه يرتّب x25519 أولاً، فتتفاوض Chrome وFirefox وSafari كلاسيكياً بصمت. نفحص الترتيبين ونُبلّغ عن التراجع."),
            ],
        },
    },
    "digicert": {
        "slug": "digicert",
        "competitor": "DigiCert",
        "en": {
            "title": "Quantum Aether vs DigiCert PQC Checker: Live Post-Quantum TLS & Signed Receipts",
            "meta": "DigiCert's free checker gives a one-off TLS quantum-readiness verdict from a major CA. Quantum Aether adds continuous daily monitoring, offline-verifiable Ed25519 receipts, browser-order downgrade detection and MCP/x402 for agents.",
            "kicker": "Comparison · Free Post-Quantum TLS Checker",
            "h1": "DigiCert gives a one-off readiness verdict. Quantum Aether monitors and proves it over time.",
            "lead": "DigiCert's free PQC checker is a fast, trusted one-off readiness verdict from a major certificate authority. Quantum Aether adds the ongoing layer: a free browser-order X25519MLKEM768 check that detects silent downgrades, offline-verifiable Ed25519 receipts, daily monitoring with alerts, a Chrome 2027 P-256 CA check, and agent-native MCP/x402 — with transparent SMB and MSP pricing.",
            "best_for_us": "Teams and MSPs that want continuous proof and alerts rather than a one-off check, signed audit-ready evidence, and AI-agent integration — free scan, 14-day free trial, then 29 €/mo or 99 €/mo.",
            "best_for_them": "Organisations wanting a quick readiness verdict or broader certificate lifecycle and PKI services from an established CA.",
            "rows": [
                ("Free instant post-quantum TLS check", "Yes — browser-order X25519MLKEM768, grade, TLS version and certificate, no sign-up", "Yes — a free one-off TLS quantum-readiness check"),
                ("Continuous daily monitoring with alerts", "Yes — daily re-checks with email alerts and CSV history", "Primarily an on-demand check; see the provider's monitoring products"),
                ("Offline-verifiable Ed25519 signed receipts (JWKS)", "Yes — with monitoring, audit and paid evidence products (/.well-known/jwks.json)", "Check the provider's current documentation for per-scan signed receipts"),
                ("Detects silent server-preference downgrades", "Yes — tests both browser-order and PQ-only handshakes", "Check the provider's current scan scope"),
                ("Remote MCP server, A2A card and Base USDC x402 for agents", "Yes — free remote MCP + $0.10 batch-scan / $0.25 CBOM", "Enterprise PKI/CA tooling and APIs"),
                ("Transparent SMB and MSP pricing", "Free scan · 14-day free trial · 29 €/mo · 99 €/mo · 290 € MSP Pilot", "Enterprise CA / certificate pricing"),
            ],
            "faq": [
                ("Is Quantum Aether a free alternative to the DigiCert PQC checker?", "The instant per-domain scan is free with no sign-up, like DigiCert's checker. Quantum Aether then adds continuous monitoring, offline-verifiable Ed25519 receipts and browser-order downgrade detection (14-day free trial, then 29 €/month)."),
                ("Do you issue certificates like DigiCert?", "No. Quantum Aether is a measurement and monitoring layer, not a certificate authority. We verify and track how your TLS is actually negotiated and give you signed evidence; keep your CA for issuance."),
            ],
        },
        "de": {
            "title": "Quantum Aether vs. DigiCert PQC-Checker: Live-Post-Quanten-TLS & signierte Belege",
            "meta": "DigiCerts kostenloser Checker liefert ein einmaliges TLS-Quantenbereitschaftsurteil einer großen CA. Quantum Aether ergänzt tägliches Monitoring, offline prüfbare Ed25519-Belege, Downgrade-Erkennung und MCP/x402.",
            "kicker": "Vergleich · kostenloser Post-Quanten-TLS-Checker",
            "h1": "DigiCert liefert ein einmaliges Urteil. Quantum Aether überwacht und belegt es dauerhaft.",
            "lead": "DigiCerts kostenloser PQC-Checker ist ein schnelles, vertrauenswürdiges einmaliges Bereitschaftsurteil einer großen CA. Quantum Aether ergänzt die laufende Schicht: kostenlose Prüfung in Browser-Reihenfolge (X25519MLKEM768) mit Downgrade-Erkennung, offline prüfbare Ed25519-Belege, tägliches Monitoring mit Alerts, Chrome-P-256-CA-Check (2027) und Remote-MCP/x402 — mit transparenten KMU-/MSP-Preisen.",
            "best_for_us": "Teams und IT-Dienstleister, die laufende Belege und Alerts statt einer Einmalprüfung, signierte prüffähige Evidenz und KI-Agenten-Anbindung wollen — Gratis-Check, 14-Tage-Test, dann 29 €/Monat oder 99 €/Monat.",
            "best_for_them": "Organisationen, die ein schnelles Bereitschaftsurteil oder umfassende Zertifikats-/PKI-Dienste einer etablierten CA brauchen.",
            "rows": [
                ("Kostenlose sofortige Post-Quanten-TLS-Prüfung", "Ja — Browser-Reihenfolge (X25519MLKEM768), Note, TLS-Version, Zertifikat, ohne Anmeldung", "Ja — kostenlose einmalige Quantenbereitschaftsprüfung"),
                ("Laufendes tägliches Monitoring mit Alerts", "Ja — tägliche Re-Checks mit E-Mail-Alerts und CSV-Verlauf", "Primär On-Demand-Prüfung; Monitoring-Produkte beim Anbieter prüfen"),
                ("Offline prüfbare Ed25519-Belege (JWKS)", "Ja — in Monitoring-, Audit- und kostenpflichtigen Produkten", "Dokumentation des Anbieters zu signierten Einzelmessungen prüfen"),
                ("Erkennt versteckte Präferenz-Downgrades", "Ja — prüft Browser-Reihenfolge und PQ-only", "Aktuellen Prüfumfang beim Anbieter klären"),
                ("Remote-MCP, A2A-Card und Base-USDC x402 für Agenten", "Ja — kostenloser Remote-MCP + $0.10 Batch / $0.25 CBOM", "Enterprise-PKI/CA-Tools und APIs"),
                ("Transparente KMU- & MSP-Preise", "Gratis · 14-Tage-Test · 29 €/Monat · 99 €/Monat · 290 € Pilot", "Enterprise-CA-/Zertifikatspreise"),
            ],
            "faq": [
                ("Ist Quantum Aether eine kostenlose Alternative zum DigiCert-PQC-Checker?", "Der sofortige Scan pro Domain ist kostenlos und ohne Anmeldung, wie bei DigiCert. Zusätzlich gibt es laufendes Monitoring, signierte Ed25519-Belege und Downgrade-Erkennung (14-Tage-Test, dann 29 €/Monat)."),
                ("Stellt ihr Zertifikate aus wie DigiCert?", "Nein. Quantum Aether ist eine Mess- und Monitoring-Schicht, keine Zertifizierungsstelle. Wir prüfen und verfolgen, wie Ihr TLS tatsächlich ausgehandelt wird, und liefern signierte Belege; die Ausstellung bleibt bei Ihrer CA."),
            ],
        },
        "ar": {
            "title": "Quantum Aether مقابل DigiCert: فحص TLS ما بعد الكم الحي وإثباتات موقعة",
            "meta": "يقدّم فاحص DigiCert المجاني حكماً لمرة واحدة على جاهزية TLS من هيئة شهادات كبرى، بينما يضيف Quantum Aether مراقبة يومية مستمرة وإثباتات Ed25519 قابلة للتحقق دون إنترنت وكشف التراجع وMCP/x402.",
            "kicker": "مقارنة · فاحص TLS ما بعد الكمّي المجاني",
            "h1": "DigiCert يعطي حكماً لمرة واحدة. Quantum Aether يراقب ويثبت عبر الزمن.",
            "lead": "فاحص DigiCert المجاني يقدّم حكماً سريعاً وموثوقاً لمرة واحدة من هيئة شهادات كبرى. ويضيف Quantum Aether الطبقة المستمرة: فحص مجاني بترتيب المتصفح (X25519MLKEM768) يكشف التراجع الصامت، وإثباتات Ed25519 قابلة للتحقق دون إنترنت، ومراقبة يومية مع تنبيهات، وفحص شهادات Chrome P-256 (2027)، وMCP/x402 للوكلاء — بأسعار شفافة للشركات الصغيرة ومزوّدي MSP.",
            "best_for_us": "الشركات ومزوّدو MSP الذين يريدون إثباتات وتنبيهات مستمرة بدل فحص لمرة واحدة، وأدلة موقعة صالحة للمراجعة، وتكامل الوكلاء — فحص مجاني، تجربة 14 يوماً، ثم 29 €/شهر أو 99 €/شهر.",
            "best_for_them": "المؤسسات التي تريد حكماً سريعاً على الجاهزية أو خدمات شهادات/PKI أوسع من هيئة راسخة.",
            "rows": [
                ("فحص مجاني فوري لـ TLS ما بعد الكم", "نعم — ترتيب المتصفح (X25519MLKEM768) ودرجة وإصدار TLS والشهادة بلا تسجيل", "نعم — فحص جاهزية مجاني لمرة واحدة"),
                ("مراقبة يومية مستمرة مع تنبيهات", "نعم — إعادة فحص يومية مع تنبيهات بريدية وسجل CSV", "فحص عند الطلب غالباً؛ راجع منتجات المراقبة لدى المزود"),
                ("إثباتات Ed25519 موقعة قابلة للتحقق دون إنترنت (JWKS)", "نعم — ضمن المراقبة والتدقيق والمنتجات المدفوعة", "راجع وثائق المزود بشأن توقيع كل فحص"),
                ("كشف تراجع تفضيل الخادم الصامت", "نعم — يفحص ترتيب المتصفح وPQ فقط", "راجع نطاق الفحص الحالي لدى المزود"),
                ("خادم MCP وبطاقة A2A ومدفوعات x402 للوكلاء", "نعم — MCP مجاني + $0.10 فحص جماعي / $0.25 CBOM", "أدوات وواجهات PKI/CA مؤسسية"),
                ("أسعار شفافة للشركات الصغيرة ومزوّدي MSP", "مجاني · تجربة 14 يوماً · 29 €/شهر · 99 €/شهر · 290 € بايلوت", "أسعار شهادات/CA مؤسسية"),
            ],
            "faq": [
                ("هل Quantum Aether بديل مجاني لفاحص DigiCert؟", "الفحص الفوري لكل نطاق مجاني بلا تسجيل مثل فاحص DigiCert، ثم يضيف مراقبة مستمرة وإثباتات Ed25519 موقعة وكشف التراجع (تجربة 14 يوماً ثم 29 €/شهر)."),
                ("هل تُصدرون شهادات مثل DigiCert؟", "لا. Quantum Aether طبقة قياس ومراقبة وليست هيئة شهادات. نتحقّق من كيفية تفاوض TLS فعلياً ونعطيك أدلة موقعة؛ وتبقى الإصدار لدى هيئتك."),
            ],
        },
    },
    "immuniweb": {
        "slug": "immuniweb",
        "competitor": "ImmuniWeb",
        "en": {
            "title": "Quantum Aether vs ImmuniWeb: Post-Quantum TLS Checker, Signed Receipts & Monitoring",
            "meta": "ImmuniWeb's free SSL test is a broad one-off configuration and compliance scan with a PDF. Quantum Aether focuses on live post-quantum TLS with offline-verifiable Ed25519 receipts, daily monitoring and browser-order downgrade detection.",
            "kicker": "Comparison · Free Post-Quantum TLS Checker",
            "h1": "ImmuniWeb scans your SSL config once. Quantum Aether verifies and monitors post-quantum TLS.",
            "lead": "ImmuniWeb's free SSL Security Test is a broad one-off configuration and compliance scan that produces a PDF. Quantum Aether is focused on the post-quantum layer: a free browser-order X25519MLKEM768 check that detects silent downgrades, offline-verifiable Ed25519 receipts, daily monitoring with alerts, and agent-native MCP/x402.",
            "best_for_us": "Teams and MSPs that want continuous post-quantum verification with signed, independently verifiable evidence and AI-agent integration — free scan, 14-day free trial, then 29 €/mo or 99 €/mo.",
            "best_for_them": "Organisations wanting a broad one-off SSL/TLS configuration and standards-compliance report with a PDF.",
            "rows": [
                ("Free instant post-quantum TLS check", "Yes — browser-order X25519MLKEM768, grade, TLS version and certificate, no sign-up", "Yes — a free SSL/TLS security test covering configuration and compliance"),
                ("Continuous daily monitoring with alerts", "Yes — daily re-checks with email alerts and CSV history", "Primarily an on-demand test; see the provider's monitoring offerings"),
                ("Offline-verifiable Ed25519 signed receipts (JWKS)", "Yes — with monitoring, audit and paid evidence products (/.well-known/jwks.json)", "Produces a PDF report; check the provider's docs for signed, independently verifiable receipts"),
                ("Detects silent server-preference downgrades", "Yes — tests both browser-order and PQ-only handshakes", "Check the provider's current scan scope"),
                ("Remote MCP server, A2A card and Base USDC x402 for agents", "Yes — free remote MCP + $0.10 batch-scan / $0.25 CBOM", "Web UI and API"),
                ("Transparent SMB and MSP pricing", "Free scan · 14-day free trial · 29 €/mo · 99 €/mo · 290 € MSP Pilot", "Free test plus commercial security testing products"),
            ],
            "faq": [
                ("Is Quantum Aether a free post-quantum TLS checker like ImmuniWeb's SSL test?", "The instant per-domain scan is free with no sign-up. Quantum Aether focuses on the post-quantum key exchange, adds browser-order downgrade detection, offline-verifiable Ed25519 receipts and daily monitoring (14-day free trial, then 29 €/month)."),
                ("What is the difference between a PDF report and a signed receipt?", "A PDF is a human-readable summary. A signed Ed25519 receipt is machine-verifiable offline against public JWKS keys, so a third party can confirm the measurement was not altered — useful for audit evidence."),
            ],
        },
        "de": {
            "title": "Quantum Aether vs. ImmuniWeb: Post-Quanten-TLS-Checker, signierte Belege & Monitoring",
            "meta": "ImmuniWebs kostenloser SSL-Test ist ein breiter einmaliger Konfigurations- und Compliance-Scan mit PDF. Quantum Aether fokussiert Live-Post-Quanten-TLS mit offline prüfbaren Ed25519-Belegen, täglichem Monitoring und Downgrade-Erkennung.",
            "kicker": "Vergleich · kostenloser Post-Quanten-TLS-Checker",
            "h1": "ImmuniWeb prüft Ihre SSL-Konfiguration einmal. Quantum Aether verifiziert und überwacht Post-Quanten-TLS.",
            "lead": "ImmuniWebs kostenloser SSL Security Test ist ein breiter einmaliger Konfigurations- und Compliance-Scan mit PDF. Quantum Aether fokussiert die Post-Quanten-Schicht: kostenlose Prüfung in Browser-Reihenfolge (X25519MLKEM768) mit Downgrade-Erkennung, offline prüfbare Ed25519-Belege, tägliches Monitoring mit Alerts und Remote-MCP/x402.",
            "best_for_us": "Teams und IT-Dienstleister, die laufende Post-Quanten-Prüfung mit signierten, unabhängig prüfbaren Belegen und KI-Agenten-Anbindung wollen — Gratis-Check, 14-Tage-Test, dann 29 €/Monat oder 99 €/Monat.",
            "best_for_them": "Organisationen, die einen breiten einmaligen SSL/TLS-Konfigurations- und Compliance-Bericht mit PDF wünschen.",
            "rows": [
                ("Kostenlose sofortige Post-Quanten-TLS-Prüfung", "Ja — Browser-Reihenfolge (X25519MLKEM768), Note, TLS-Version, Zertifikat, ohne Anmeldung", "Ja — kostenloser SSL/TLS-Sicherheitstest für Konfiguration und Compliance"),
                ("Laufendes tägliches Monitoring mit Alerts", "Ja — tägliche Re-Checks mit E-Mail-Alerts und CSV-Verlauf", "Primär On-Demand-Test; Monitoring-Angebote beim Anbieter prüfen"),
                ("Offline prüfbare Ed25519-Belege (JWKS)", "Ja — in Monitoring-, Audit- und kostenpflichtigen Produkten", "Erzeugt PDF-Bericht; Doku des Anbieters zu signierten Belegen prüfen"),
                ("Erkennt versteckte Präferenz-Downgrades", "Ja — prüft Browser-Reihenfolge und PQ-only", "Aktuellen Prüfumfang beim Anbieter klären"),
                ("Remote-MCP, A2A-Card und Base-USDC x402 für Agenten", "Ja — kostenloser Remote-MCP + $0.10 Batch / $0.25 CBOM", "Web-UI und API"),
                ("Transparente KMU- & MSP-Preise", "Gratis · 14-Tage-Test · 29 €/Monat · 99 €/Monat · 290 € Pilot", "Gratis-Test plus kommerzielle Testprodukte"),
            ],
            "faq": [
                ("Ist Quantum Aether ein kostenloser Post-Quanten-TLS-Checker wie der SSL-Test von ImmuniWeb?", "Der sofortige Scan pro Domain ist kostenlos und ohne Anmeldung. Quantum Aether fokussiert den Post-Quanten-Schlüsselaustausch und ergänzt Downgrade-Erkennung, signierte Ed25519-Belege und tägliches Monitoring (14-Tage-Test, dann 29 €/Monat)."),
                ("Was ist der Unterschied zwischen PDF-Bericht und signiertem Beleg?", "Ein PDF ist eine lesbare Zusammenfassung. Ein signierter Ed25519-Beleg ist offline gegen öffentliche JWKS-Schlüssel prüfbar, sodass Dritte die Unverändertheit der Messung bestätigen können — nützlich als Audit-Nachweis."),
            ],
        },
        "ar": {
            "title": "Quantum Aether مقابل ImmuniWeb: فاحص TLS ما بعد الكم وإثباتات موقعة ومراقبة",
            "meta": "اختبار ImmuniWeb المجاني لـ SSL فحص واسع لمرة واحدة للإعداد والامتثال مع PDF، بينما يركّز Quantum Aether على TLS ما بعد الكم الحي بإثباتات Ed25519 قابلة للتحقق دون إنترنت ومراقبة يومية وكشف التراجع.",
            "kicker": "مقارنة · فاحص TLS ما بعد الكمّي المجاني",
            "h1": "ImmuniWeb يفحص إعداد SSL مرة واحدة. Quantum Aether يتحقّق ويراقب TLS ما بعد الكم.",
            "lead": "اختبار ImmuniWeb المجاني لأمن SSL فحص واسع لمرة واحدة للإعداد والامتثال ينتج تقرير PDF. أما Quantum Aether فيركّز على طبقة ما بعد الكم: فحص مجاني بترتيب المتصفح (X25519MLKEM768) يكشف التراجع الصامت، وإثباتات Ed25519 قابلة للتحقق دون إنترنت، ومراقبة يومية مع تنبيهات، وMCP/x402 للوكلاء.",
            "best_for_us": "الشركات ومزوّدو MSP الذين يريدون تحقّقاً مستمراً لما بعد الكم بأدلة موقعة قابلة للتحقق المستقل وتكامل الوكلاء — فحص مجاني، تجربة 14 يوماً، ثم 29 €/شهر أو 99 €/شهر.",
            "best_for_them": "المؤسسات التي تريد تقرير إعداد وامتثال SSL/TLS واسعاً لمرة واحدة مع PDF.",
            "rows": [
                ("فحص مجاني فوري لـ TLS ما بعد الكم", "نعم — ترتيب المتصفح (X25519MLKEM768) ودرجة وإصدار TLS والشهادة بلا تسجيل", "نعم — اختبار أمن SSL/TLS مجاني للإعداد والامتثال"),
                ("مراقبة يومية مستمرة مع تنبيهات", "نعم — إعادة فحص يومية مع تنبيهات بريدية وسجل CSV", "اختبار عند الطلب غالباً؛ راجع عروض المراقبة لدى المزود"),
                ("إثباتات Ed25519 موقعة قابلة للتحقق دون إنترنت (JWKS)", "نعم — ضمن المراقبة والتدقيق والمنتجات المدفوعة", "ينتج تقرير PDF؛ راجع وثائق المزود بشأن الإثباتات الموقعة"),
                ("كشف تراجع تفضيل الخادم الصامت", "نعم — يفحص ترتيب المتصفح وPQ فقط", "راجع نطاق الفحص الحالي لدى المزود"),
                ("خادم MCP وبطاقة A2A ومدفوعات x402 للوكلاء", "نعم — MCP مجاني + $0.10 فحص جماعي / $0.25 CBOM", "واجهة ويب وAPI"),
                ("أسعار شفافة للشركات الصغيرة ومزوّدي MSP", "مجاني · تجربة 14 يوماً · 29 €/شهر · 99 €/شهر · 290 € بايلوت", "اختبار مجاني مع منتجات اختبار تجارية"),
            ],
            "faq": [
                ("هل Quantum Aether فاحص TLS ما بعد الكم مجاني مثل اختبار SSL من ImmuniWeb؟", "الفحص الفوري لكل نطاق مجاني بلا تسجيل. ويركّز Quantum Aether على تبادل مفاتيح ما بعد الكم ويضيف كشف التراجع وإثباتات Ed25519 موقعة ومراقبة يومية (تجربة 14 يوماً ثم 29 €/شهر)."),
                ("ما الفرق بين تقرير PDF والإيصال الموقّع؟", "الـ PDF ملخص يقرؤه الإنسان، أما إيصال Ed25519 الموقّع فقابل للتحقق دون إنترنت مقابل مفاتيح JWKS العامة، فيؤكّد طرف ثالث أن القياس لم يُعدّل — مفيد كدليل مراجعة."),
            ],
        },
    },
    "socradar": {
        "slug": "socradar",
        "competitor": "SOCRadar",
        "en": {
            "title": "Quantum Aether vs SOCRadar: Post-Quantum TLS Checker with Signed Receipts",
            "meta": "SOCRadar's free checker spans web, mail, VPN and SSH discovery. Quantum Aether focuses on verifiable post-quantum TLS: offline-verifiable Ed25519 receipts, browser-order downgrade detection, daily monitoring and MCP/x402 for agents.",
            "kicker": "Comparison · Free Post-Quantum TLS Checker",
            "h1": "SOCRadar discovers your services. Quantum Aether verifies and proves post-quantum TLS.",
            "lead": "SOCRadar's free post-quantum readiness checker is strong at discovering web, mail, VPN and SSH services across your domain and testing hybrid handshakes. Quantum Aether focuses on verifiable post-quantum TLS for the web layer: a free browser-order X25519MLKEM768 check with silent-downgrade detection, offline-verifiable Ed25519 receipts, daily monitoring with alerts, a 490 € organisation-wide subdomain audit, and agent-native MCP/x402.",
            "best_for_us": "Teams and MSPs that want verifiable, signed post-quantum TLS evidence, continuous monitoring and AI-agent integration — free scan, 14-day free trial, then 29 €/mo or 99 €/mo, plus a 490 € one-time subdomain audit.",
            "best_for_them": "Organisations wanting multi-protocol discovery across web, mail, VPN and SSH in one readiness assessment.",
            "rows": [
                ("Free instant post-quantum TLS check", "Yes — browser-order X25519MLKEM768, grade, TLS version and certificate, no sign-up", "Yes — a free readiness checker across discovered services"),
                ("Offline-verifiable Ed25519 signed receipts (JWKS)", "Yes — with monitoring, audit and paid evidence products (/.well-known/jwks.json)", "Check the provider's docs for signed, independently verifiable per-service receipts"),
                ("Detects silent server-preference downgrades", "Yes — tests both browser-order and PQ-only handshakes", "Sends standard client handshakes; check the current scope"),
                ("Continuous daily monitoring with alerts", "Yes — daily re-checks with email alerts and CSV history", "See the provider's monitoring and threat-intel products"),
                ("Organisation-wide subdomain audit", "Yes — 490 € one-time, discovery plus prioritised remediation PDF with signed receipts", "Multi-protocol service discovery across web, mail, VPN and SSH"),
                ("Remote MCP server, A2A card and Base USDC x402 for agents", "Yes — free remote MCP + $0.10 batch-scan / $0.25 CBOM", "Platform APIs and dashboards"),
            ],
            "faq": [
                ("Is Quantum Aether a free post-quantum TLS checker like SOCRadar's?", "The instant per-domain web scan is free with no sign-up. Quantum Aether adds offline-verifiable Ed25519 receipts, browser-order downgrade detection, daily monitoring and a 490 € organisation-wide subdomain audit (14-day free trial, then 29 €/month)."),
                ("Do you also check mail, VPN and SSH?", "Quantum Aether focuses on public HTTPS/TLS on port 443 for the web layer and your subdomains. For multi-protocol discovery across mail, VPN and SSH, a tool like SOCRadar complements it."),
            ],
        },
        "de": {
            "title": "Quantum Aether vs. SOCRadar: Post-Quanten-TLS-Checker mit signierten Belegen",
            "meta": "SOCRadars kostenloser Checker deckt Web, Mail, VPN und SSH ab. Quantum Aether fokussiert prüfbares Post-Quanten-TLS: offline prüfbare Ed25519-Belege, Downgrade-Erkennung, tägliches Monitoring und MCP/x402.",
            "kicker": "Vergleich · kostenloser Post-Quanten-TLS-Checker",
            "h1": "SOCRadar entdeckt Ihre Dienste. Quantum Aether verifiziert und belegt Post-Quanten-TLS.",
            "lead": "SOCRadars kostenloser Readiness-Checker ist stark darin, Web-, Mail-, VPN- und SSH-Dienste Ihrer Domain zu entdecken und Hybrid-Handshakes zu testen. Quantum Aether fokussiert prüfbares Post-Quanten-TLS für die Web-Schicht: kostenlose Prüfung in Browser-Reihenfolge (X25519MLKEM768) mit Downgrade-Erkennung, offline prüfbare Ed25519-Belege, tägliches Monitoring mit Alerts, ein 490-€-Audit der gesamten Domain und Remote-MCP/x402.",
            "best_for_us": "Teams und IT-Dienstleister, die prüfbare, signierte Post-Quanten-TLS-Belege, laufendes Monitoring und KI-Agenten-Anbindung wollen — Gratis-Check, 14-Tage-Test, dann 29 €/Monat oder 99 €/Monat, plus 490-€-Subdomain-Audit.",
            "best_for_them": "Organisationen, die Multi-Protokoll-Discovery über Web, Mail, VPN und SSH in einer Bewertung wünschen.",
            "rows": [
                ("Kostenlose sofortige Post-Quanten-TLS-Prüfung", "Ja — Browser-Reihenfolge (X25519MLKEM768), Note, TLS-Version, Zertifikat, ohne Anmeldung", "Ja — kostenloser Readiness-Checker über entdeckte Dienste"),
                ("Offline prüfbare Ed25519-Belege (JWKS)", "Ja — in Monitoring-, Audit- und kostenpflichtigen Produkten", "Doku des Anbieters zu signierten Belegen pro Dienst prüfen"),
                ("Erkennt versteckte Präferenz-Downgrades", "Ja — prüft Browser-Reihenfolge und PQ-only", "Sendet Standard-Handshakes; aktuellen Umfang prüfen"),
                ("Laufendes tägliches Monitoring mit Alerts", "Ja — tägliche Re-Checks mit E-Mail-Alerts und CSV-Verlauf", "Monitoring- und Threat-Intel-Produkte des Anbieters prüfen"),
                ("Audit der gesamten Domain", "Ja — 490 € einmalig, Discovery plus priorisiertes Behebungs-PDF mit signierten Belegen", "Multi-Protokoll-Discovery über Web, Mail, VPN und SSH"),
                ("Remote-MCP, A2A-Card und Base-USDC x402 für Agenten", "Ja — kostenloser Remote-MCP + $0.10 Batch / $0.25 CBOM", "Plattform-APIs und Dashboards"),
            ],
            "faq": [
                ("Ist Quantum Aether ein kostenloser Post-Quanten-TLS-Checker wie SOCRadar?", "Der sofortige Web-Scan pro Domain ist kostenlos und ohne Anmeldung. Zusätzlich gibt es offline prüfbare Ed25519-Belege, Downgrade-Erkennung, tägliches Monitoring und ein 490-€-Subdomain-Audit (14-Tage-Test, dann 29 €/Monat)."),
                ("Prüft ihr auch Mail, VPN und SSH?", "Quantum Aether fokussiert öffentliches HTTPS/TLS auf Port 443 für die Web-Schicht und Ihre Subdomains. Für Multi-Protokoll-Discovery über Mail, VPN und SSH ergänzt ein Tool wie SOCRadar."),
            ],
        },
        "ar": {
            "title": "Quantum Aether مقابل SOCRadar: فاحص TLS ما بعد الكم بإثباتات موقعة",
            "meta": "فاحص SOCRadar المجاني يغطي الويب والبريد وVPN وSSH، بينما يركّز Quantum Aether على TLS ما بعد الكم القابل للتحقق: إثباتات Ed25519 دون إنترنت وكشف التراجع ومراقبة يومية وMCP/x402.",
            "kicker": "مقارنة · فاحص TLS ما بعد الكمّي المجاني",
            "h1": "SOCRadar يكتشف خدماتك. Quantum Aether يتحقّق ويثبت TLS ما بعد الكم.",
            "lead": "فاحص SOCRadar المجاني قوي في اكتشاف خدمات الويب والبريد وVPN وSSH عبر نطاقك واختبار المصافحات الهجينة. ويركّز Quantum Aether على TLS ما بعد الكم القابل للتحقق لطبقة الويب: فحص مجاني بترتيب المتصفح (X25519MLKEM768) مع كشف التراجع الصامت، وإثباتات Ed25519 قابلة للتحقق دون إنترنت، ومراقبة يومية مع تنبيهات، وتدقيق نطاق كامل بـ 490 €، وMCP/x402 للوكلاء.",
            "best_for_us": "الشركات ومزوّدو MSP الذين يريدون أدلة TLS ما بعد الكم موقعة وقابلة للتحقق، ومراقبة مستمرة، وتكامل الوكلاء — فحص مجاني، تجربة 14 يوماً، ثم 29 €/شهر أو 99 €/شهر، مع تدقيق نطاقات فرعية بـ 490 € لمرة واحدة.",
            "best_for_them": "المؤسسات التي تريد اكتشافاً متعدد البروتوكولات عبر الويب والبريد وVPN وSSH في تقييم واحد.",
            "rows": [
                ("فحص مجاني فوري لـ TLS ما بعد الكم", "نعم — ترتيب المتصفح (X25519MLKEM768) ودرجة وإصدار TLS والشهادة بلا تسجيل", "نعم — فاحص جاهزية مجاني عبر الخدمات المكتشفة"),
                ("إثباتات Ed25519 موقعة قابلة للتحقق دون إنترنت (JWKS)", "نعم — ضمن المراقبة والتدقيق والمنتجات المدفوعة", "راجع وثائق المزود بشأن إثباتات موقعة لكل خدمة"),
                ("كشف تراجع تفضيل الخادم الصامت", "نعم — يفحص ترتيب المتصفح وPQ فقط", "يرسل مصافحات قياسية؛ راجع النطاق الحالي"),
                ("مراقبة يومية مستمرة مع تنبيهات", "نعم — إعادة فحص يومية مع تنبيهات بريدية وسجل CSV", "راجع منتجات المراقبة والاستخبارات لدى المزود"),
                ("تدقيق النطاق الكامل", "نعم — 490 € لمرة واحدة، اكتشاف مع تقرير إصلاح مُرتَّب وإثباتات موقعة", "اكتشاف متعدد البروتوكولات عبر الويب والبريد وVPN وSSH"),
                ("خادم MCP وبطاقة A2A ومدفوعات x402 للوكلاء", "نعم — MCP مجاني + $0.10 فحص جماعي / $0.25 CBOM", "واجهات ولوحات المنصة"),
            ],
            "faq": [
                ("هل Quantum Aether فاحص TLS ما بعد الكم مجاني مثل SOCRadar؟", "الفحص الفوري للويب لكل نطاق مجاني بلا تسجيل، ويضيف إثباتات Ed25519 قابلة للتحقق دون إنترنت وكشف التراجع ومراقبة يومية وتدقيق نطاقات فرعية بـ 490 € (تجربة 14 يوماً ثم 29 €/شهر)."),
                ("هل تفحصون البريد وVPN وSSH أيضاً؟", "يركّز Quantum Aether على HTTPS/TLS العام على المنفذ 443 لطبقة الويب ونطاقاتك الفرعية. وللاكتشاف متعدد البروتوكولات عبر البريد وVPN وSSH تكمّله أداة مثل SOCRadar."),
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
        "cta_trial": "Start daily monitoring — 14-day free trial, no card",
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
        "cta_trial": "Monitoring starten — 14 Tage gratis, ohne Karte",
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
        "cta_trial": "ابدأ المراقبة اليومية — تجربة مجانية 14 يوماً بلا بطاقة",
        "cta_msp": "برنامج MSP Pilot (50 نطاقاً · 290 €) ↗",
        "cta_mcp": "إعداد خادم MCP وx402 ↗",
        "other_vs": "مقارنة أخرى:",
    },
}


def register(bp, deps):
    """deps: lang, base, de_pages, de_endpoints."""
    keys = list(PAGES.keys())

    def _ep_name(key):
        return "vs_" + key.replace("-", "_") + "_page"

    for key in keys:
        deps["de_pages"].add("site." + _ep_name(key))
        deps["de_endpoints"].add("site." + _ep_name(key))

    def _render(key: str, ep: str):
        lang = deps["lang"]()
        page = PAGES[key]
        d = page.get(lang, page["en"])
        ui = UI.get(lang, UI["en"])
        others = [k for k in keys if k != key]
        other_key = others[keys.index(key) % len(others)] if others else key
        other_ep = "site." + _ep_name(other_key)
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

    def _make(key):
        ep_name = _ep_name(key)

        def view():
            return _render(key, "site." + ep_name)

        view.__name__ = ep_name
        bp.add_url_rule("/vs-" + PAGES[key]["slug"], endpoint=ep_name, view_func=view)

    for key in keys:
        _make(key)
