# i18n.py
# نصوص الموقع والتقرير بالعربية والإنجليزية.

TEXTS = {
    "ar": {
        "dir": "rtl",
        "brand": "الأثير الكمومي",
        "nav_scan": "الفحص",
        "nav_research": "الأبحاث",
        "nav_api": "API",
        "nav_guides": "الأدلة",
        "nav_study": "الدراسة",
        "guides_title": "أدلة TLS المقاوم للكم",
        "guides_intro": "خطوات عملية لتفعيل تبادل المفاتيح الهجين X25519MLKEM768 على خادمك، مع طريقة التحقق.",
        "updated_label": "آخر تحديث",
        "scan_cta": "افحص نطاقك مجاناً",
        "study_title": "كم من أكبر 1000 موقع في العالم جاهز لما بعد الكم؟",
        "study_lead": "فحصنا أكبر 1000 نطاق في قائمة Tranco يوم {date}. من {reachable} نطاقاً أجاب على HTTPS، {pq} ({pct}%) تتفق مع المتصفحات على تبادل المفاتيح الهجين X25519MLKEM768.",
        "study_current_title": "ماذا أظهر القياس الأسبوعي الأحدث؟",
        "study_current_compare": "في {week}، رصد المتتبّع الأسبوعي التبادل الهجين لدى {current_pq} من {current_reachable} نطاقاً مستجيباً ({current_pct}%). سجّلت الدراسة الأرشيفية في {old_date} النسبة {old_pct}% من {old_reachable} نطاقاً. الفارق وصفي وليس مقارنة متطابقة: أُجري القياسان في تاريخين مختلفين وعلى مجموعات النطاقات التي استجابت لكل فحص. راجع المتتبّع لمتابعة الاتجاه أسبوعياً.",
        "study_reachable": "نطاقات أجابت",
        "study_pq": "تدعم ما بعد الكم",
        "study_top100": "من أول 100 نطاق",
        "study_grades": "توزيع الدرجات",
        "study_groups": "مجموعة تبادل المفاتيح المتفق عليها",
        "study_certs": "مفاتيح الشهادات",
        "study_notable": "مواقع كبيرة بلا تبادل مفاتيح مقاوم للكم",
        "study_notable_note": "هذه النطاقات تتفق مع المتصفحات على تبادل مفاتيح تقليدي فقط، فحركتها معرّضة لهجوم «احفظ الآن، فُكّ لاحقاً».",
        "study_method_title": "المنهجية",
        "study_method": "لكل نطاق (بلا www) أجرينا اتصالين بالمنفذ 443 من خادم واحد: الأول يعرض X25519MLKEM768 مع X25519 كما يفعل Chrome، والثاني اتصال TLS عادي لقراءة الشهادة. «لم يُجب» تعني أن النطاق ليس له عنوان عام أو لا يقدم HTTPS على اسمه المجرد، وأغلبها نطاقات بنية تحتية وCDN. نتائج نقطة رصد واحدة قد تختلف عن مناطق أخرى.",
        "grade_definitions": [
            ("A", "رُصد تبادل مفاتيح ما بعد الكم", "TLS 1.3، تفاوض X25519MLKEM768 من أول محاولة، ولا توجد مشكلة حرجة."),
            ("B", "آمن اليوم، لكنه معرّض لهجوم احفظ الآن وفك لاحقاً", "اتصال TLS 1.3 بتبادل تقليدي، أو تعذّر تأكيد التبادل الهجين مع بقاء إصدار TLS 1.3."),
            ("C", "يحتاج ترقية: لا يدعم TLS 1.3", "TLS 1.2 دون مشكلة حرجة."),
            ("F", "مشكلة حرجة يجب إصلاحها أولاً", "شهادة غير صالحة، أو RSA أضعف من 2048 بت، أو تبادل RSA ثابت، أو بروتوكول أقدم من TLS 1.2."),
        ],
        "grade_scope": "تقيس الدرجة اتصال HTTPS واحداً على المنفذ 443، وليست ضماناً أمنياً شاملاً. أي مشكلة حرجة تجعل الدرجة F ولو رُصد التبادل الهجين. انتهاء الشهادة خلال أقل من 14 يوماً تحذير لا يغيّر الدرجة. مفاتيح شهادات RSA وECDSA معلومة مستقبلية ولا تخفّضها. خلف CDN، تخص النتيجة خادم الحافة لا الخادم الأصلي.",
        "study_full_table": "كل النتائج",
        "study_download": "تنزيل البيانات (JSON)",
        "rank": "الترتيب",
        "domain_col": "النطاق",
        "grade_col": "الدرجة",
        "group_col": "المجموعة",
        "other_lang": "English",
        "hero_title": "هل موقعك جاهز لعصر الحواسيب الكمومية؟",
        "hero_sub": "فحص حقيقي لاتصال HTTPS: هل يتفق خادمك مع المتصفحات على المفاتيح عبر X25519MLKEM768 "
                    "(المعيار ML-KEM / FIPS 203) الذي تستخدمه Chrome وFirefox اليوم؟ وما حال شهادتك أمام خوارزمية Shor؟",
        "home_meta": "الأثير الكمومي (كوانتوم أثير): فحص مجاني هل يتفق خادمك على X25519MLKEM768؟",
        "domain_label": "اسم النطاق",
        "scan_button": "افحص مجاناً",
        "scanning": "أُرسل الفحص… بانتظار استجابة الخادم",
        "checks_title": "ماذا نفحص",
        "checks": [
            "إصدار TLS وهل يدعم الخادم TLS 1.3",
            "تبادل المفاتيح: هجين مقاوم للكم أم تقليدي معرّض لهجوم «احفظ الآن، فُكّ لاحقاً»",
            "توافق الخادم مع رسائل ClientHello الكبيرة التي ترسلها المتصفحات الحديثة",
            "خوارزمية الشهادة وطول المفتاح وصلاحيتها وتاريخ انتهائها",
        ],
        "how_title": "كيف يعمل الفحص",
        "how_body": "نجري اتصالين عاديين بالمنفذ 443 كما يفعل أي متصفح، ونقرأ ما يختاره الخادم ثم نغلق الاتصال. "
                    "لا نرسل بيانات ولا نجرّب أي ثغرة. نفحص فقط النطاقات العامة على الإنترنت.",
        "pricing_title": "الأسعار",
        "free_title": "الملخص المجاني",
        "free_items": ["الدرجة (A / B / C / F)", "حالة تبادل المفاتيح المقاوم للكم", "إصدار TLS وخوارزمية الشهادة"],
        "paid_title": "التقرير الكامل",
        "paid_items": [
            "كل النتائج مع شرح كل خطر وأولويته",
            "خطوات الإصلاح لـ nginx وApache وCaddy وCloudflare",
            "تفاصيل الشهادة والمصافحة",
            "السياق الزمني: معايير NIST وتقديرات كسر RSA المنشورة",
            "نسخة قابلة للطباعة أو الحفظ PDF",
        ],
        "sample_link": "شاهد نموذج تقرير كامل حقيقي",
        "sample_title": "نموذج تقرير كامل",
        "sample_banner": "هذا مقتطف قياس مرجعي عام لموقع github.com من فحص أُجري في {date}. github.com ليس عميلاً لنا — "
                         "وهذا المقتطف يعرض بنية التقرير والنتائج، بينما يضيف التقرير المدفوع كل التفاصيل وإعدادات الإصلاح الكاملة. النتيجة تتغير إن غيّر الموقع إعداداته.",
        "sample_buy": "افحص موقعك واحصل على تقريرك",
        "limits_title": "ما الذي لا يغطيه الفحص",
        "limits_items": [
            "الدرجة A لا تعني أن موقعك «آمن كمومياً» بالكامل أو خالٍ من الثغرات. الفحص يقيس اتصال TLS العام على المنفذ 443 فقط.",
            "إن كان موقعك خلف CDN أو وكيل (مثل Cloudflare) فنحن نفحص الاتصال بين الزائر والـ CDN، لا الاتصال بين الـ CDN وخادمك الأصلي.",
            "لا نفحص تطبيق الويب نفسه، ولا البريد، ولا VPN، ولا الأنظمة الداخلية، ولا كيفية تخزين بياناتك.",
            "الشهادات الرقمية ما زالت تقليدية (RSA/ECDSA) في كل المواقع حالياً، لأن المتصفحات لا تدعم شهادات ML-DSA بعد. هذا ليس خطأ في إعدادك.",
            "النتيجة صورة لحظة الفحص؛ أي تغيير في الخادم أو الـ CDN قد يغيّرها.",
        ],
        "privacy": "نحفظ اسم النطاق ونتيجة الفحص فقط. لا نحفظ عنوان IP الخاص بك، بل بصمة مشفّرة منه للحد من الاستخدام المفرط.",
        "result_title": "نتيجة الفحص",
        "grade": "الدرجة",
        "scanned_at": "وقت الفحص",
        "summary_title": "الملخص",
        "tls_version": "إصدار TLS",
        "key_exchange": "تبادل المفاتيح",
        "pq_yes": "هجين مقاوم للكم",
        "pq_no": "تقليدي",
        "certificate": "الشهادة",
        "findings_count": "عدد النتائج في التقرير الكامل",
        "buy_title": "التقرير الكامل",
        "buy_sub": "ادفع عبر PayPal أو بالبطاقة. يظهر رابط التقرير فور تأكيد الدفع من خادمنا مع PayPal.",
        "save_link": "احفظ رابط التقرير؛ هو مفتاح الوصول إليه.",
        "payments_off": "الدفع غير متاح حالياً. الملخص المجاني أعلاه كامل وصحيح.",
        "already_paid": "تم شراء تقرير هذا الفحص. استخدم الرابط الذي ظهر بعد الدفع.",
        "pay_error": "تعذّر إتمام الدفع. لم يُخصم أي مبلغ إن لم تصلك رسالة تأكيد من PayPal. حاول مجدداً.",
        "pay_pending": "الدفع قيد المراجعة لدى PayPal. سيعمل رابط التقرير بعد اكتماله.",
        "scan_again": "فحص نطاق آخر",
        "report_title": "تقرير الجاهزية لما بعد الكم",
        "findings_title": "النتائج",
        "findings_calm": "رُصد تبادل مفاتيح ما بعد الكم على هذا الاتصال. التقرير الكامل يذكر {n} ملاحظة، أغلبها عن الشهادة، وهي تقليدية في كل المواقع حالياً.",
        "remediation_title": "خطوات الإصلاح",
        "remediation_intro": "التفعيل يحتاج مكتبة TLS تدعم ML-KEM. أسرع طريق: ترقية OpenSSL إلى 3.5 أو أحدث، "
                             "أو خادم مبني بـ Go 1.24+، أو تفعيل وكيل مثل Cloudflare أمام موقعك.",
        "verify_after": "بعد التعديل أعد الفحص هنا للتأكد من أن الدرجة صارت A.",
        "details_title": "تفاصيل تقنية",
        "context_title": "السياق الزمني",
        "context_items": [
            "اعتمد NIST في أغسطس 2024 المعايير ML-KEM (FIPS 203) وML-DSA (FIPS 204) وSLH-DSA (FIPS 205).",
            "مسودة NIST IR 8547 (2024): إيقاف RSA وECC بمستوى أمان 112 بت بعد 2030 ومنعها بعد 2035.",
            "أحدث تقدير منشور لكسر RSA-2048: أقل من مليون كيوبت فيزيائي مشوّش وأقل من أسبوع (Gidney، 2025). "
            "الحواسيب الكمومية الحالية بعيدة عن ذلك، لكن البيانات المسجلة اليوم قد تبقى حساسة لسنوات.",
            "التشفير المتماثل (AES-128/256 وChaCha20) لا يتأثر عملياً: تسريع Grover لا يشكل تهديداً عملياً حسب NIST.",
        ],
        "dna_title": "الأرشيف الحيوي الرقمي",
        "dna_body": "نسخة JSON من هذا التقرير مرمّزة كسلسلة DNA رقمية (قاعدة واحدة لكل بتّين، بصيغة FASTA) "
                    "ومحمية بـ Reed-Solomon RS(255,223). هي ملف نصي ولم تُصنَّع جزيئياً.",
        "dna_download": "تنزيل سلسلة DNA",
        "print": "طباعة / حفظ PDF",
        "research_title": "الأبحاث: تجارب كمومية حقيقية",
        "research_intro": "دائرة GHZ بثلاثة كيوبتات نُفّذت على معالج IBM Quantum الحقيقي ibm_marrakesh. "
                          "أسماء الكيوبتات (السطح، محطة الترحيل، الباطن) تسمية رمزية من إطار المشروع؛ "
                          "القياسات نفسها تخص شريحة الحوسبة الكمومية وحدها.",
        "population_label": "نسبة الإشغال P(000)+P(111)",
        "population_note": "هذه النسبة حد أعلى لدقة حالة GHZ (fidelity) وليست الدقة نفسها؛ قياس الدقة يحتاج "
                           "قياسات في الأساسين X وY (السكربت ghz_fidelity.py).",
        "fidelity_label": "دقة حالة GHZ (fidelity)",
        "job_label": "معرّف المهمة",
        "backend_label": "المعالج",
        "shots_label": "عدد اللقطات",
        "source_label": "مصدر البيانات",
        "counts_title": "توزيع القياسات",
        "state": "الحالة",
        "count": "العدد",
        "dna_research_title": "أرشفة تقرير البحث في DNA رقمي",
        "dna_research_body": "تقرير البحث مرمّز في سلسلة DNA رقمية مع تصحيح أخطاء Reed-Solomon، "
                             "ويُسترجع حرفاً بحرف بالأمر: python bio_archive_report.py verify",
        "bases": "عدد القواعد",
        "gc": "نسبة GC",
        "homopolymer": "أطول تكرار متتالٍ لقاعدة واحدة",
        "admin_title": "لوحة الإدارة",
        "total_scans": "إجمالي الفحوصات",
        "paid_orders": "الطلبات المدفوعة (مؤكدة من PayPal)",
        "revenue": "الإيرادات المؤكدة",
        "orders_title": "آخر الطلبات",
        "scans_title": "آخر الفحوصات",
        "status": "الحالة",
        "domain": "النطاق",
        "date": "التاريخ",
        "amount": "المبلغ",
        "not_found": "الصفحة غير موجودة.",
        "rate_limited": "تجاوزت عدد الفحوصات المسموح في الساعة. حاول لاحقاً.",
        "busy_global": "الموقع يستقبل فحوصاً كثيرة الآن. حاول مجدداً بعد بضع دقائق، أو افتح نتيجة نطاق فُحص مؤخراً.",
        "server_error": "حدث خطأ غير متوقع.",
        "back_home": "العودة للرئيسية",
        "errors": {
            "invalid_domain": "اسم النطاق غير صالح. أدخل نطاقاً مثل example.com.",
            "private_address": "هذا النطاق يشير إلى عنوان داخلي أو محجوز. نفحص النطاقات العامة فقط.",
            "dns_failure": "تعذّر العثور على هذا النطاق في DNS.",
            "connect_failure": "تعذّر الاتصال بالمنفذ 443 لهذا النطاق.",
            "tls_failure": "الخادم لا يقبل اتصال HTTPS حديثاً (TLS 1.2 أو أحدث).",
            "pq_certificate_unread": "الخادم يستخدم تبادل مفاتيح ما بعد الكم، لكن تعذّرت قراءة شهادته، لذلك لم نعطِ درجة. حاول مجدداً بعد دقائق.",
        },
        "grades": {
            "A": "رُصد تبادل مفاتيح ما بعد الكم",
            "B": "آمن اليوم، لكنه معرّض لهجوم «احفظ الآن، فُكّ لاحقاً»",
            "C": "يحتاج ترقية: لا يدعم TLS 1.3",
            "F": "مشكلة حرجة يجب إصلاحها أولاً",
        },
        "status_names": {"ok": "سليم", "info": "معلومة", "warning": "تحذير", "critical": "حرج"},
    },
    "en": {
        "dir": "ltr",
        "brand": "Quantum Aether",
        "nav_scan": "Scan",
        "nav_research": "Research",
        "nav_api": "API",
        "nav_guides": "Guides",
        "nav_study": "Study",
        "guides_title": "Post-quantum TLS guides",
        "guides_intro": "Practical steps to enable the hybrid X25519MLKEM768 key exchange on your server, and how to verify it.",
        "updated_label": "Updated",
        "scan_cta": "Scan your domain for free",
        "study_title": "How many of the top 1,000 websites are ready for post-quantum TLS?",
        "study_lead": "We scanned the Tranco top 1,000 domains on {date}. Of the {reachable} that answered on HTTPS, {pq} ({pct}%) negotiate the hybrid X25519MLKEM768 key exchange with browsers.",
        "study_current_title": "What does the latest weekly measurement show?",
        "study_current_compare": "In {week}, the weekly tracker observed hybrid key exchange on {current_pq} of {current_reachable} responding domains ({current_pct}%). The archived study recorded {old_pct}% of {old_reachable} domains on {old_date}. This is descriptive context, not a like-for-like comparison: the scans ran on different dates and count the domains that answered each scan. See the tracker for the week-by-week trend.",
        "study_reachable": "domains answered",
        "study_pq": "post-quantum ready",
        "study_top100": "of the top 100",
        "study_grades": "Grade distribution",
        "study_groups": "Negotiated key-exchange group",
        "study_certs": "Certificate keys",
        "study_notable": "Large sites without post-quantum key exchange",
        "study_notable_note": "These domains negotiate classical key exchange only, so their traffic is exposed to harvest-now-decrypt-later.",
        "study_method_title": "Methodology",
        "study_method": "For each bare domain (no www) we made two connections to port 443 from a single server: one offering X25519MLKEM768 plus X25519 as Chrome does, and one ordinary TLS connection to read the certificate. \"Did not answer\" means the name has no public address or serves no HTTPS on the bare domain; most are infrastructure and CDN names. Results are from one vantage point and may differ elsewhere.",
        "grade_definitions": [
            ("A", "Post-quantum key exchange observed", "TLS 1.3, X25519MLKEM768 negotiated on the first attempt, and no critical finding."),
            ("B", "Secure today, exposed to harvest-now-decrypt-later", "TLS 1.3 with classical key exchange, or hybrid exchange could not be confirmed while TLS 1.3 remained negotiated."),
            ("C", "Upgrade needed: no TLS 1.3", "TLS 1.2 with no critical finding."),
            ("F", "Critical issue to fix first", "Invalid certificate, RSA key below 2048 bits, static RSA key exchange, or protocol older than TLS 1.2."),
        ],
        "grade_scope": "The grade measures one HTTPS connection on port 443; it is not a comprehensive security guarantee. Any critical finding makes the grade F, even if hybrid exchange was observed. A certificate expiring in under 14 days triggers a warning without changing the grade. RSA and ECDSA certificate keys are informational and do not lower it. Behind a CDN, the result describes the CDN edge, not the origin.",
        "study_full_table": "All results",
        "study_download": "Download the data (JSON)",
        "rank": "Rank",
        "domain_col": "Domain",
        "grade_col": "Grade",
        "group_col": "Group",
        "other_lang": "العربية",
        "hero_title": "Is your website ready for quantum computers?",
        "hero_sub": "A real HTTPS check: does your server agree keys with browsers using X25519MLKEM768 "
                    "(ML-KEM / FIPS 203), as Chrome and Firefox do today? And how does your certificate fare against Shor's algorithm?",
        "home_meta": "Free post-quantum TLS check: see whether your HTTPS server negotiates X25519MLKEM768 like Chrome and Firefox.",
        "domain_label": "Domain name",
        "scan_button": "Scan for free",
        "scanning": "Scan submitted… waiting for the server response",
        "checks_title": "What we check",
        "checks": [
            "TLS version and TLS 1.3 support",
            "Key exchange: quantum-resistant hybrid, or classical and exposed to harvest-now-decrypt-later",
            "Whether the server copes with the large ClientHello modern browsers send",
            "Certificate algorithm, key size, validity and expiry",
        ],
        "how_title": "How the scan works",
        "how_body": "We make two ordinary connections to port 443, as any browser would, read what the server chooses and close. "
                    "No data is sent and no exploit is attempted. Only public internet domains are scanned.",
        "pricing_title": "Pricing",
        "free_title": "Free summary",
        "free_items": ["Grade (A / B / C / F)", "Quantum-resistant key exchange status", "TLS version and certificate algorithm"],
        "paid_title": "Full report",
        "paid_items": [
            "Every finding, with what it means and its priority",
            "Fix steps for nginx, Apache, Caddy and Cloudflare",
            "Certificate and handshake details",
            "Timeline context: NIST standards and published RSA-breaking estimates",
            "A printable copy you can save as PDF",
        ],
        "sample_link": "See a real full sample report",
        "sample_title": "Sample full report",
        "sample_banner": "This is a public reference excerpt for github.com, from a scan run on {date}. github.com is not a customer of ours — "
                         "this page previews the report layout and findings; a paid report unlocks every finding and full configuration snippets. "
                         "The result changes if the site changes its configuration.",
        "sample_buy": "Scan your site and get your report",
        "limits_title": "What this scan does not cover",
        "limits_items": [
            "Grade A does not mean your site is fully \"quantum-safe\" or free of vulnerabilities. We measure the public TLS connection on port 443 only.",
            "If your site is behind a CDN or proxy (such as Cloudflare), we test the visitor-to-CDN connection, not the CDN-to-origin connection.",
            "We do not test the web application itself, email, VPNs, internal systems or how your data is stored.",
            "Certificates are still classical (RSA/ECDSA) on every site today, because browsers do not accept ML-DSA certificates yet. That is not a mistake in your setup.",
            "The result is a snapshot at scan time; any change to the server or CDN can change it.",
        ],
        "privacy": "We store the domain and the scan result only. Your IP address is not stored, just a salted hash used for rate limiting.",
        "result_title": "Scan result",
        "grade": "Grade",
        "scanned_at": "Scanned at",
        "summary_title": "Summary",
        "tls_version": "TLS version",
        "key_exchange": "Key exchange",
        "pq_yes": "quantum-resistant hybrid",
        "pq_no": "classical",
        "certificate": "Certificate",
        "findings_count": "Findings in the full report",
        "buy_title": "Full report",
        "buy_sub": "Pay with PayPal or a card. The report link appears as soon as our server confirms the payment with PayPal.",
        "save_link": "Keep the report link: it is your key to the report.",
        "payments_off": "Payments are currently unavailable. The free summary above is complete and accurate.",
        "already_paid": "The report for this scan has been purchased. Use the link shown after payment.",
        "pay_error": "The payment could not be completed. Nothing was charged unless PayPal sent you a confirmation. Please try again.",
        "pay_pending": "PayPal is reviewing the payment. The report link will work once it completes.",
        "scan_again": "Scan another domain",
        "report_title": "Post-quantum readiness report",
        "findings_title": "Findings",
        "findings_calm": "Post-quantum key exchange observed on this connection. The full report lists {n} notes, mostly about the certificate, which is still classical on every site today.",
        "remediation_title": "How to fix",
        "remediation_intro": "You need a TLS library with ML-KEM. Quickest routes: upgrade to OpenSSL 3.5 or newer, "
                             "use a server built with Go 1.24+, or put a proxy such as Cloudflare in front of your site.",
        "verify_after": "After changing the configuration, scan again here to confirm the grade is A.",
        "details_title": "Technical details",
        "context_title": "Timeline context",
        "context_items": [
            "In August 2024 NIST published ML-KEM (FIPS 203), ML-DSA (FIPS 204) and SLH-DSA (FIPS 205).",
            "Draft NIST IR 8547 (2024): RSA and ECC at 112-bit security deprecated after 2030 and disallowed after 2035.",
            "Latest published estimate for breaking RSA-2048: under one million noisy physical qubits in under a week (Gidney, 2025). "
            "Today's quantum computers are far from that, but data recorded today may stay sensitive for years.",
            "Symmetric encryption (AES-128/256, ChaCha20) is not practically affected: per NIST, Grover's speed-up is not a practical threat.",
        ],
        "dna_title": "Digital bio-archive",
        "dna_body": "A JSON copy of this report encoded as a digital DNA sequence (2 bits per base, FASTA format) and protected "
                    "with Reed-Solomon RS(255,223). It is a text file; no molecule was synthesized.",
        "dna_download": "Download DNA sequence",
        "print": "Print / save as PDF",
        "research_title": "Research: real quantum experiments",
        "research_intro": "A 3-qubit GHZ circuit executed on IBM Quantum's ibm_marrakesh processor. The qubit names "
                          "(surface, relay station, deep layer) are the project's symbolic framing; the measurements concern the quantum chip only.",
        "population_label": "Population P(000)+P(111)",
        "population_note": "This is an upper bound on the GHZ state fidelity, not the fidelity itself; measuring fidelity needs "
                           "X- and Y-basis measurements (script ghz_fidelity.py).",
        "fidelity_label": "GHZ state fidelity",
        "job_label": "Job ID",
        "backend_label": "Backend",
        "shots_label": "Shots",
        "source_label": "Data source",
        "counts_title": "Measurement counts",
        "state": "State",
        "count": "Count",
        "dna_research_title": "Research report archived as digital DNA",
        "dna_research_body": "The research report is encoded as a digital DNA sequence with Reed-Solomon error correction and "
                             "restores byte for byte with: python bio_archive_report.py verify",
        "bases": "Bases",
        "gc": "GC content",
        "homopolymer": "Longest single-base run",
        "admin_title": "Admin",
        "total_scans": "Total scans",
        "paid_orders": "Paid orders (confirmed with PayPal)",
        "revenue": "Confirmed revenue",
        "orders_title": "Recent orders",
        "scans_title": "Recent scans",
        "status": "Status",
        "domain": "Domain",
        "date": "Date",
        "amount": "Amount",
        "not_found": "Page not found.",
        "rate_limited": "Too many scans this hour. Please try again later.",
        "busy_global": "We are getting a lot of scans right now. Please try again in a few minutes.",
        "server_error": "Something went wrong.",
        "back_home": "Back to home",
        "errors": {
            "invalid_domain": "That is not a valid domain name. Enter something like example.com.",
            "private_address": "That domain points to an internal or reserved address. Only public domains can be scanned.",
            "dns_failure": "That domain could not be found in DNS.",
            "connect_failure": "Could not connect to port 443 on that domain.",
            "tls_failure": "The server does not accept a modern HTTPS connection (TLS 1.2 or newer).",
            "pq_certificate_unread": "The server uses post-quantum key exchange, but we could not read its certificate, so we gave no grade. Please try again in a few minutes.",
        },
        "grades": {
            "A": "Post-quantum key exchange observed",
            "B": "Secure today, exposed to harvest-now-decrypt-later",
            "C": "Needs an upgrade: no TLS 1.3",
            "F": "Critical issue to fix first",
        },
        "status_names": {"ok": "OK", "info": "Info", "warning": "Warning", "critical": "Critical"},
    },
}

FINDINGS = {
    "ENDPOINTS_MIXED": {
        "ar": ("عناوين الخادم غير متسقة: {pq} من {total} تدعم التبادل المقاوم للكم",
               "للنطاق عدة عناوين IP (غالباً خوادم CDN أو موازن أحمال)، وبعضها لا يتفاوض على التبادل المقاوم للكم: {ips}. "
               "الزائر الذي يصل إلى هذه العناوين يحصل على تبادل تقليدي فقط. وحّد إعداد TLS على كل الخوادم أو حافة CDN."),
        "en": ("Inconsistent servers: {pq} of {total} addresses support post-quantum key exchange",
               "This domain resolves to several IP addresses (often CDN edges or a load balancer), and some do not negotiate post-quantum key exchange: {ips}. "
               "Visitors who reach those addresses get classical key exchange only. Align the TLS configuration across all servers or CDN edges."),
    },
    "KX_RETRY_REQUESTED": {
        "ar": ("طلب الخادم إعادة المصافحة؛ الدعم غير محسوم",
               "طلب HelloRetryRequest المجموعة {group}، لكن المجسّ لم يكمل إعادة المصافحة. هذا لا يثبت تفاوض تبادل مفاتيح مقاوم للكم. أعد الفحص من عميل TLS متوافق."),
        "en": ("Server requested a retry; support is undetermined",
               "HelloRetryRequest requested group {group}, but the probe did not complete the retry. This does not establish negotiated post-quantum key exchange. Verify with a compatible TLS client."),
    },
    "KX_PQ_HYBRID": {
        "ar": ("تبادل مفاتيح هجين مقاوم للكم ({group})",
               "يتفق خادمك مع المتصفحات الحديثة على مفتاح الجلسة عبر ML-KEM (FIPS 203) مدموجاً مع منحنى تقليدي. "
               "حتى لو سُجّلت حركة المرور اليوم، لن يستطيع حاسوب كمّي مستقبلي فك تشفيرها."),
        "en": ("Hybrid post-quantum key exchange ({group})",
               "Your server agrees session keys with modern browsers using ML-KEM (FIPS 203) combined with a classical curve. "
               "Traffic recorded today stays protected against a future quantum computer."),
    },
    "KX_CLASSICAL": {
        "ar": ("تبادل مفاتيح تقليدي فقط ({group})",
               "عرضنا على الخادم X25519MLKEM768 كما يفعل Chrome وFirefox، فاختار {group}. هذا آمن اليوم، لكن من يسجّل "
               "حركة المرور الآن يستطيع فك تشفيرها لاحقاً عندما يتوفر حاسوب كمّي قادر على تشغيل خوارزمية Shor "
               "(هجوم «احفظ الآن، فُكّ لاحقاً»). هذه أهم نقطة يجب إصلاحها للجاهزية الكمومية."),
        "en": ("Classical key exchange only ({group})",
               "We offered X25519MLKEM768, as Chrome and Firefox do, and the server chose {group}. That is secure today, but "
               "traffic recorded now could be decrypted once a quantum computer can run Shor's algorithm "
               "(\"harvest now, decrypt later\"). This is the most important item to fix for quantum readiness."),
    },
    "KX_PQ_SUPPORTED_NOT_PREFERRED": {
        "ar": ("الخادم يدعم {pq_group} لكنه يفضّل {group} التقليدية للمتصفحات",
               "يدعم الخادم المجموعة المقاومة للكم {pq_group} عند طلبها وحدها (لذلك قد تظهر كمدعومة في بعض أدوات الفحص مثل SSL Labs)، "
               "لكن ترتيب التفضيل على الخادم يضع {group} قبلها؛ لذلك تتفاوض متصفحات Chrome وFirefox وSafari فعلياً على {group} التقليدية. "
               "ضع {pq_group} في مقدّمة قائمة المجموعات (Groups) على الخادم أو CDN."),
        "en": ("Server supports {pq_group}, but prefers classical {group} for browsers",
               "The server accepts {pq_group} when offered alone (so group-capability tools like SSL Labs list it as supported), "
               "but its server-side group preference ranks {group} ahead of it. As a result, Chrome, Firefox and Safari actually negotiate "
               "classical {group} in production. Move {pq_group} to the front of your TLS Groups preference list."),
        "de": ("Server unterstützt {pq_group}, bevorzugt aber klassisches {group} für Browser",
               "Der Server akzeptiert {pq_group}, wenn es allein angeboten wird (daher zeigen Tools wie SSL Labs es als unterstützt an), "
               "aber die Server-Präferenz reiht {group} davor ein. Chrome, Firefox und Safari handeln dadurch in der Praxis klassisches {group} aus. "
               "Setzen Sie {pq_group} an den Anfang Ihrer TLS-Gruppenliste."),
    },
    "TLS12_ONLY": {
        "ar": ("الخادم لا يدعم TLS 1.3",
               "تبادل المفاتيح المقاوم للكم متاح فقط في TLS 1.3، لذا يجب تفعيل TLS 1.3 أولاً."),
        "en": ("Server does not support TLS 1.3",
               "Post-quantum key exchange only exists in TLS 1.3, so TLS 1.3 has to be enabled first."),
    },
    "KX_RSA_STATIC": {
        "ar": ("تبادل مفاتيح RSA ثابت (بلا سرية أمامية)",
               "يُشفَّر مفتاح الجلسة بمفتاح الشهادة مباشرة: من يحصل على مفتاح الشهادة الخاص، اليوم أو بحاسوب كمّي غداً، "
               "يفك كل الجلسات المسجلة. فعّل ECDHE وTLS 1.3."),
        "en": ("Static RSA key exchange (no forward secrecy)",
               "Session keys are encrypted directly to the certificate key: whoever obtains that private key, today or with a "
               "future quantum computer, can decrypt every recorded session. Enable ECDHE and TLS 1.3."),
    },
    "TLS_LEGACY": {
        "ar": ("إصدار TLS قديم ({version})",
               "الإصدارات الأقدم من TLS 1.2 فيها ضعف معروف وأوقفت المتصفحات دعمها."),
        "en": ("Legacy TLS version ({version})",
               "Versions older than TLS 1.2 have known weaknesses and browsers no longer support them."),
    },
    "KX_PQ_HELLO_REJECTED": {
        "ar": ("الخادم تعثّر مع ClientHello ما بعد الكمّي",
               "رسالة ClientHello التي تعرض ML-KEM أكبر (نحو 1.5 كيلوبايت). فشل خادمك أو جهاز وسيط أمامه في التعامل "
               "معها ونجح مع الرسالة التقليدية، وهذا قد يقطع الاتصال لمستخدمي المتصفحات الحديثة. التفاصيل: {error}"),
        "en": ("Server failed on a post-quantum ClientHello",
               "A ClientHello offering ML-KEM is larger (about 1.5 KB). Your server or a middlebox in front of it failed on it but "
               "accepted a classical one, which can break connections for users of current browsers. Details: {error}"),
    },
    "KX_PROBE_FAILED": {
        "ar": ("تعذّر تحديد مجموعة تبادل المفاتيح",
               "لم يكتمل مجسّ ClientHello: {error}. التقييم مبني على المصافحة القياسية فقط."),
        "en": ("Could not determine the key-exchange group",
               "The ClientHello probe did not complete: {error}. The grade is based on the standard handshake only."),
    },
    "CERT_INVALID": {
        "ar": ("الشهادة غير صالحة",
               "فشل التحقق من سلسلة الشهادة: {error}. قد يرى الزوار تحذيراً أمنياً، وترفض التطبيقات وعملاء API الاتصال."),
        "en": ("Certificate is not valid",
               "Certificate chain verification failed: {error}. Visitors may see a browser security warning, and apps and API clients refuse the connection."),
    },
    "CERT_EXPIRING": {
        "ar": ("الشهادة تنتهي قريباً", "تبقى {days} يوماً على انتهاء الشهادة. فعّل التجديد التلقائي (ACME)."),
        "en": ("Certificate expires soon", "The certificate expires in {days} days. Enable automatic renewal (ACME)."),
    },
    "CA_P256_CHROME_2027": {
        "ar": ("سلسلة الشهادات تعتمد على مفتاح CA من نوع P-256 (حظر Chrome في 15 مارس 2027)",
               "تم رصد مفتاح سلطة إصدار (CA) من نوع ECDSA P-256 في السلسلة ({ca}). أعلن Google Chrome التوقف عن الوثوق بمفاتيح CA القائمة على P-256 اعتباراً من 15 مارس 2027، ما قد يُظهر تحذيرات أمنية كاملة للزوار. انتقل إلى سلسلة P-384 أو RSA-2048/3072 قبل الموعد."),
        "en": ("Certificate chain uses a P-256 CA key (Chrome distrusts March 15, 2027)",
               "A CA certificate in this chain ({ca}) uses an ECDSA P-256 (secp256r1) key. Google Chrome stops trusting P-256 CA keys on March 15, 2027, causing full-page browser warnings. Migrate to a P-384 or RSA CA chain before the deadline."),
        "de": ("Zertifikatskette nutzt einen P-256-CA-Schlüssel (Chrome-Entzug ab 15. März 2027)",
               "Ein CA-Zertifikat in dieser Kette ({ca}) verwendet ECDSA P-256 (secp256r1). Google Chrome entzieht P-256-CA-Schlüsseln ab dem 15. März 2027 das Vertrauen. Wechseln Sie rechtzeitig auf eine P-384- oder RSA-Zertifikatskette."),
    },
    "CERT_WEAK_RSA": {
        "ar": ("مفتاح RSA ضعيف ({bits} بت)", "مفاتيح RSA الأقل من 2048 بت ضعيفة حتى أمام الحواسيب التقليدية."),
        "en": ("Weak RSA key ({bits} bits)", "RSA keys below 2048 bits are weak even against classical computers."),
    },
    "CERT_SHOR_VULNERABLE": {
        "ar": ("توقيع الشهادة ({algorithm}) تقليدي — مسألة منفصلة لاحقة، ليست مكسورة اليوم",
               "كل خوارزميات الشهادات المستخدمة اليوم (RSA وECDSA وEdDSA) يكسرها حاسوب كمّي كبير بأي طول مفتاح؛ "
               "تكبير المفتاح إلى 4096 بت لا يحمي. الخطر أقل إلحاحاً من تبادل المفاتيح لأن انتحال الهوية يحتاج الحاسوب "
               "الكمّي لحظة الاتصال ولا يُطبَّق بأثر رجعي. الحل المستقبلي شهادات ML-DSA (FIPS 204) عندما تدعمها "
               "جهات الإصدار والمتصفحات؛ حتى ذلك الحين اجعل تجديد الشهادات آلياً لتسهيل الانتقال."),
        "en": ("Certificate signature ({algorithm}) is classical — a separate problem for later, not a break today",
               "Every certificate algorithm in use today (RSA, ECDSA, EdDSA) falls to a large quantum computer at any key size; "
               "moving to RSA-4096 does not help. It is less urgent than key exchange because impersonation needs the quantum "
               "computer at connection time and cannot be done retroactively. The long-term fix is ML-DSA (FIPS 204) "
               "certificates once CAs and browsers support them; until then, automate certificate renewal to ease the switch."),
    },
    "CERT_UNKNOWN_ALGORITHM": {
        "ar": ("خوارزمية مفتاح لا تعرفها أداة الفحص", "قد تكون خوارزمية ما بعد كمّية أو خوارزمية غير شائعة."),
        "en": ("Key algorithm not recognized by the scanner", "It may be a post-quantum or an uncommon algorithm."),
    },
}

REMEDIATION = [
    ("nginx (OpenSSL 3.5+)",
     "# check first: nginx -V 2>&1 | grep -o 'OpenSSL [0-9.]*'   (needs 3.5 or newer)\n"
     "ssl_protocols TLSv1.2 TLSv1.3;\n"
     "ssl_ecdh_curve X25519MLKEM768:X25519:prime256v1;"),
    ("Apache httpd (OpenSSL 3.5+)",
     "SSLProtocol -all +TLSv1.2 +TLSv1.3\n"
     "SSLOpenSSLConfCmd Groups X25519MLKEM768:X25519:prime256v1"),
    ("Caddy / Go 1.24+",
     "# X25519MLKEM768 is enabled by default in Go 1.24+ crypto/tls.\n"
     "# Upgrade Caddy (or your Go server) to a build made with Go 1.24 or newer."),
    ("Cloudflare / CDN",
     "# Cloudflare negotiates X25519MLKEM768 with browsers by default.\n"
     "# Proxy the domain through it (orange cloud) and scan again."),
]


def finding_text(finding, lang):
    entry = FINDINGS[finding["code"]]
    title, detail = entry.get(lang) or entry["en"]
    params = finding.get("params") or {}
    return title.format(**params), detail.format(**params)


TEXTS["ar"].update({
    "crypto_title": "أو ادفع بـ USDT / USDC",
    "crypto_sub": "تحويل مباشر من محفظتك أو من منصة تداول. يتحقق خادمنا من المعاملة على الشبكة نفسها ثم يفتح التقرير.",
    "crypto_network_label": "اختر العملة والشبكة",
    "crypto_create_order": "إنشاء طلب الدفع",
    "crypto_send": "أرسل بالضبط",
    "crypto_on": "على شبكة",
    "crypto_to": "إلى العنوان:",
    "crypto_copy": "نسخ",
    "crypto_warning": "أرسل على هذه الشبكة فقط وبهذا المبلغ بالضبط (الكسر العشري يعرّف دفعتك). "
                      "الإرسال على شبكة أخرى أو بعملة أخرى قد يضيع المبلغ. رسوم الشبكة على المرسل.",
    "crypto_email_label": "بريدك لإرسال إيصال الشراء (اختياري):",
    "crypto_tx_label": "بعد الإرسال، الصق رقم المعاملة (Transaction hash / TxID):",
    "crypto_verify": "تحقق وافتح التقرير",
    "crypto_msgs": {
        "choose_failed": "تعذّر إنشاء طلب الدفع. حاول مجدداً.",
        "invalid_tx_hash": "رقم المعاملة غير صحيح: يبدأ بـ 0x ويليه 64 حرفاً.",
        "pending": "لم تظهر المعاملة على الشبكة بعد. انتظر قليلاً ثم اضغط مجدداً.",
        "confirming": "وصلت الدفعة وتنتظر التأكيدات ({c} من {n}). اضغط مجدداً بعد دقيقة.",
        "no_transfer": "هذه المعاملة لا تحوي تحويل {token} إلى عنواننا على هذه الشبكة.",
        "wrong_amount": "المبلغ المستلم ({received}) أقل من المطلوب ({expected}). راسلنا عبر البريد في صفحة Impressum.",
        "too_old": "هذه المعاملة أقدم من الطلب، فهي ليست دفعته.",
        "failed": "المعاملة فشلت على الشبكة.",
        "tx_already_used": "هذه المعاملة استُخدمت لطلب آخر.",
        "chain_unavailable": "تعذّر الاتصال بالشبكة الآن. حاول بعد دقيقة؛ دفعتك محفوظة على الشبكة.",
        "copied": "تم النسخ",
    },
})
TEXTS["en"].update({
    "crypto_title": "Or pay with USDT / USDC",
    "crypto_sub": "Direct transfer from your wallet or an exchange. Our server checks the transaction on the blockchain itself, then unlocks the report.",
    "crypto_network_label": "Choose currency and network",
    "crypto_create_order": "Create payment request",
    "crypto_send": "Send exactly",
    "crypto_on": "on",
    "crypto_to": "to this address:",
    "crypto_copy": "Copy",
    "crypto_warning": "Use this network only and this exact amount (the decimals identify your payment). "
                      "Sending on another network or another token may lose the funds. Network fees are paid by the sender.",
    "crypto_email_label": "Email for your purchase receipt (optional):",
    "crypto_tx_label": "After sending, paste the transaction hash (TxID):",
    "crypto_verify": "Verify and open the report",
    "crypto_msgs": {
        "choose_failed": "Could not create the payment request. Please try again.",
        "invalid_tx_hash": "That is not a transaction hash: it starts with 0x followed by 64 characters.",
        "pending": "The transaction is not on the blockchain yet. Wait a moment and try again.",
        "confirming": "Payment received, waiting for confirmations ({c} of {n}). Try again in a minute.",
        "no_transfer": "This transaction does not transfer {token} to our address on this network.",
        "wrong_amount": "The amount received ({received}) is less than required ({expected}). Contact us via the email in the Impressum.",
        "too_old": "This transaction is older than the order, so it is not its payment.",
        "failed": "The transaction failed on the blockchain.",
        "tx_already_used": "This transaction was already used for another order.",
        "chain_unavailable": "The blockchain cannot be reached right now. Try again in a minute; your payment is safe on-chain.",
        "copied": "Copied",
    },
})

# ---------------------------------------------------------------- نصوص اشتراك المراقبة الشهري
TEXTS["ar"].update({
    "nav_monitoring": "للشركات",
    "mon_title": "مراقبة يومية لجاهزية نطاقاتك لما بعد الكم",
    "mon_sub": "نفحص كل نطاقاتك يومياً ونراسلك فور أي تراجع: فقدان التبادل المقاوم للكم، أو انخفاض الدرجة، أو شهادة توشك على الانتهاء.",
    "mon_features": [
        "فحص يومي تلقائي لكل النطاقات",
        "تنبيه بالبريد عند تغيّر الدرجة أو فقدان X25519MLKEM768",
        "تنبيه قبل انتهاء الشهادة بـ 14 يوماً ثم 3 أيام",
        "لوحة تحكم بحالة كل النطاقات وسجل التنبيهات، قابلة للطباعة كتقرير",
        "إلغاء في أي وقت من اللوحة",
    ],
    "mon_per_month": "شهرياً",
    "mon_domains": "حتى {n} نطاقاً",
    "mon_email_label": "بريدك (يصل إليه رابط لوحة التحكم والتنبيهات)",
    "mon_choose": "اختر الخطة وادفع عبر PayPal أو البطاقة:",
    "mon_disabled": "الاشتراكات غير مفعّلة بعد. راسلنا إن أردت الاشتراك.",
    "mon_email_first": "اكتب بريداً صحيحاً أولاً.",
    "mon_error": "تعذّر إتمام الاشتراك. لم يُخصم شيء إن لم تكمل الموافقة في PayPal. حاول مجدداً.",
    "mon_login_title": "مشترك بالفعل؟",
    "mon_login_sub": "اكتب بريدك ونرسل لك رابط لوحة التحكم.",
    "mon_login_button": "أرسل الرابط",
    "mon_login_sent": "إن كان لهذا البريد اشتراك فعّال فسيصله الرابط خلال دقائق.",
    "dash_title": "لوحة المراقبة",
    "dash_plan": "الخطة",
    "dash_status": "الحالة",
    "dash_used": "النطاقات المستخدمة",
    "dash_keep_private": "هذا الرابط مفتاح حسابك: احفظه ولا تشاركه.",
    "dash_add_title": "إضافة نطاقات",
    "dash_add_hint": "نطاق في كل سطر، أو افصل بينها بفواصل.",
    "dash_add_button": "أضف",
    "dash_domains_title": "النطاقات",
    "dash_none": "لا توجد نطاقات بعد.",
    "dash_pending": "في انتظار أول فحص",
    "dash_checked": "آخر فحص",
    "dash_days_left": "أيام الشهادة",
    "dash_remove": "حذف",
    "dash_scan_now": "افحص الكل الآن",
    "dash_alerts_title": "سجل التنبيهات",
    "dash_no_alerts": "لا تنبيهات حتى الآن.",
    "dash_print": "اطبع التقرير",
    "dash_cancel": "إلغاء الاشتراك",
    "dash_cancel_confirm": "إلغاء الاشتراك يوقف الدفع الشهري والمراقبة فوراً. متأكد؟",
    "dash_status_names": {"ACTIVE": "فعّال", "CANCELLED": "ملغى", "SUSPENDED": "موقوف", "EXPIRED": "منتهٍ"},
    "dash_notices": {
        "added": "تمت الإضافة. ستظهر النتائج بعد الفحص التالي أو اضغط «افحص الكل الآن».",
        "limit": "وصلت إلى حد خطتك من النطاقات.",
        "invalid": "بعض النطاقات غير صالحة ولم تُضف.",
        "removed": "تم الحذف.",
        "scanned": "تم الفحص.",
        "wait": "يمكن الفحص اليدوي مرة كل ساعة.",
        "inactive": "الاشتراك غير فعّال.",
        "cancelled": "تم إلغاء الاشتراك.",
        "cancel_failed": "تعذّر الإلغاء الآن عبر PayPal. حاول لاحقاً أو ألغه من حسابك في PayPal.",
    },
    "mon_cta_home": "للشركات: مراقبة يومية لعدة نطاقات مع تنبيهات بالبريد، من 29 € شهرياً",
    "badge_title": "اعرض جاهزيتك على موقعك",
    "badge_sub": "انسخ هذا الكود في موقعك لعرض الشارة. تتحدث تلقائياً حسب آخر فحص خلال 30 يوماً.",
    "admin_subs_active": "اشتراكات فعّالة",
    "admin_mrr": "الدخل الشهري المتكرر",
    "admin_churned": "ملغاة أو موقوفة",
    "admin_subs_title": "المشتركون",
    "adm_visitors": "زوار",
    "adm_views": "مشاهدات",
    "adm_scanners": "زوار شاهدوا نتيجة فحص",
    "adm_pricing_views": "زوار صفحة الاشتراك",
    "adm_window": "آخر 14 يوماً، بشر فقط",
    "adm_bots": "زيارات روبوتات مستبعدة",
    "adm_daily": "يومياً",
    "adm_sources": "مصادر الزوار",
    "adm_source": "المصدر",
    "adm_pages": "أكثر الصفحات زيارة",
    "adm_self_excluded": "زياراتك وفحوصاتك أنت (المدير) مستثناة من كل الإحصاءات على هذا المتصفح لمدة سنة منذ آخر دخول للوحة. كل ما سُجل قبل 3 نوفمبر 2026 معلَّم كاختبار.",
    "adm_test": "(اختبار)",
    "adm_incomplete": "طلبات لم تكتمل",
    "adm_order_status": {"COMPLETED": "مدفوع", "CREATED": "بانتظار الدفع", "INCOMPLETE": "لم يكتمل", "PENDING": "قيد المراجعة في PayPal", "FAILED": "فشل التحقق"},
    "legal_imprint": "Impressum",
    "legal_privacy": "الخصوصية (Datenschutz)",
    "legal_terms": "الشروط (AGB)",
    "consent_report": "أطلب صراحةً تسليم التقرير فور الدفع، وأعلم أنني بذلك أفقد حق التراجع عن الشراء.",
    "consent_subscription": "أطلب صراحةً أن تبدأ المراقبة فوراً، وأعلم أنني إن تراجعت خلال 14 يوماً أدفع مقابل الأيام التي قُدمت فيها الخدمة.",
    "consent_missing": "ضع علامة على خانة الموافقة أولاً.",
})

TEXTS["en"].update({
    "nav_monitoring": "For teams",
    "mon_title": "Daily post-quantum readiness monitoring for your domains",
    "mon_sub": "We scan all your domains every day and email you the moment something regresses: post-quantum key exchange lost, grade dropped, or a certificate about to expire.",
    "mon_features": [
        "Automatic daily scan of every domain",
        "Email alert when a grade changes or X25519MLKEM768 disappears",
        "Certificate expiry alerts at 14 days and again at 3 days",
        "Dashboard with every domain's status and alert history, printable as a report",
        "Cancel any time from the dashboard",
    ],
    "mon_per_month": "per month",
    "mon_domains": "up to {n} domains",
    "mon_email_label": "Your email (dashboard link and alerts are sent here)",
    "mon_choose": "Choose a plan and pay with PayPal or card:",
    "mon_disabled": "Subscriptions are not enabled yet. Contact us if you want to subscribe.",
    "mon_email_first": "Enter a valid email first.",
    "mon_error": "The subscription could not be completed. Nothing is charged unless you finish the approval in PayPal. Please try again.",
    "mon_login_title": "Already subscribed?",
    "mon_login_sub": "Enter your email and we'll send you your dashboard link.",
    "mon_login_button": "Send link",
    "mon_login_sent": "If this email has an active subscription, the link will arrive within a few minutes.",
    "dash_title": "Monitoring dashboard",
    "dash_plan": "Plan",
    "dash_status": "Status",
    "dash_used": "Domains used",
    "dash_keep_private": "This link is the key to your account: bookmark it and don't share it.",
    "dash_add_title": "Add domains",
    "dash_add_hint": "One domain per line, or separate them with commas.",
    "dash_add_button": "Add",
    "dash_domains_title": "Domains",
    "dash_none": "No domains yet.",
    "dash_pending": "Waiting for first scan",
    "dash_checked": "Last check",
    "dash_days_left": "Cert days",
    "dash_remove": "Remove",
    "dash_scan_now": "Scan all now",
    "dash_alerts_title": "Alert history",
    "dash_no_alerts": "No alerts yet.",
    "dash_print": "Print report",
    "dash_cancel": "Cancel subscription",
    "dash_cancel_confirm": "Cancelling stops monthly billing and monitoring immediately. Are you sure?",
    "dash_status_names": {"ACTIVE": "Active", "CANCELLED": "Cancelled", "SUSPENDED": "Suspended", "EXPIRED": "Expired"},
    "dash_notices": {
        "added": "Added. Results appear after the next check, or press \"Scan all now\".",
        "limit": "You have reached your plan's domain limit.",
        "invalid": "Some domains were invalid and were not added.",
        "removed": "Removed.",
        "scanned": "Scan complete.",
        "wait": "Manual scans are limited to once per hour.",
        "inactive": "The subscription is not active.",
        "cancelled": "Your subscription has been cancelled.",
        "cancel_failed": "Could not cancel through PayPal right now. Try again later or cancel it in your PayPal account.",
    },
    "mon_cta_home": "For teams: daily monitoring of many domains with email alerts, from €29/month",
    "badge_title": "Show your readiness on your site",
    "badge_sub": "Paste this code into your site to display the badge. It updates from your latest scan within 30 days.",
    "admin_subs_active": "Active subscriptions",
    "admin_mrr": "Monthly recurring revenue",
    "admin_churned": "Cancelled or suspended",
    "admin_subs_title": "Subscribers",
    "adm_visitors": "Visitors",
    "adm_views": "Views",
    "adm_scanners": "Visitors who saw a scan result",
    "adm_pricing_views": "Visitors on the subscription page",
    "adm_window": "Last 14 days, humans only",
    "adm_bots": "bot views excluded",
    "adm_daily": "Daily",
    "adm_sources": "Traffic sources",
    "adm_source": "Source",
    "adm_pages": "Top pages",
    "adm_self_excluded": "Your own visits and scans (admin) are excluded from all statistics in this browser for one year after your last dashboard login. Everything recorded before 3 November 2026 is marked as a test.",
    "adm_test": "(test)",
    "adm_incomplete": "Incomplete orders",
    "adm_order_status": {"COMPLETED": "Paid", "CREATED": "Awaiting payment", "INCOMPLETE": "Incomplete", "PENDING": "Pending at PayPal", "FAILED": "Verification failed"},
    "legal_imprint": "Impressum",
    "legal_privacy": "Privacy (Datenschutz)",
    "legal_terms": "Terms (AGB)",
    "consent_report": "I expressly request that the report is delivered immediately after payment, and I acknowledge that I thereby lose my right of withdrawal.",
    "consent_subscription": "I expressly request that monitoring starts immediately, and I acknowledge that if I withdraw within 14 days I pay for the days already provided.",
    "consent_missing": "Please tick the consent box first.",
})


# ---------------------------------------------------------------- الفحص السريع في نهاية الأدلة والدراسة
TEXTS["ar"]["scanbox_title"] = "افحص موقعك الآن مجاناً"
TEXTS["en"]["scanbox_title"] = "Scan your site now, free"

# ---------------------------------------------------------------- الألمانية (Sie)
# متاحة للصفحة الرئيسية والدراسة وصفحة الشركات فقط؛ أي نص غير مترجم هنا يبقى بالإنجليزية.
DE_ENDPOINTS = {"site.monthly_report", "site.press_page", "site.pq_config", "site.pq_config_server", "site.business_page", "site.pricing_page", "site.index", "site.scan_form", "site.study", "site.monitoring", "site.monitor_login",
                "site.adoption_page", "site.scanning_page", "site.deadlines_page", "site.agency_page", "site.audit_page", "site.audit_request",
                "site.countries_page", "site.country_page", "site.hosting_page"}

TEXTS["ar"].update({
    "copy": "نسخ", "copied": "تم النسخ ✓",
    "nav_compare": "قارن",
    "site_title": "جاهزية TLS لما بعد الكم",
    "home_title": "مرصد جاهزية TLS لما بعد الكم",
    "home_meta": "أداة فحص تشفير ما بعد الكم (Post-Quantum TLS) مجاناً من الأثير الكمومي (كوانتوم أثير): تحقق إن كان موقعك يدعم X25519MLKEM768 وجاهزية سلسلتك لـ Chrome 2027.",
    "research_meta": "تجارب كمومية حقيقية على حواسيب IBM: حالات Bell وGHZ ونتائجها الخام.",
    "sample_meta": "مثال حقيقي للتقرير الكامل لـ github.com: تبادل المفاتيح، الشهادة، النتائج وخطوات الإصلاح بالأوامر.",
    "site_question": "هل يستخدم {domain} تشفير TLS المقاوم للحوسبة الكمومية؟",
    "site_seo_title": "TLS لما بعد الكم: {domain}",
    "site_title_grade": "(الدرجة {grade})",
    "site_meta": "هل يستخدم {domain} تبادل المفاتيح الهجين المقاوم للحوسبة الكمومية؟ النتيجة وطريقة الإصلاح.",
    "site_meta_result": "{domain}: {answer} {tls}، تبادل المفاتيح {group}، الدرجة {grade}.",
    "site_meta_yes": "نعم، يتفق على تبادل مفاتيح مقاوم للحوسبة الكمومية.",
    "site_meta_no": "لا يستخدم تبادل مفاتيح مقاوماً للحوسبة الكمومية بعد.",
    "site_meta_unsure": "النتيجة غير محسومة.",
    "site_meta_unknown_group": "غير معروف",
    "site_source_scan": "من فحص حيّ بتاريخ",
    "site_source_study": "من دراستنا لأكبر 1000 موقع ({date}). افحص الآن لأحدث نتيجة.",
    "site_unknown": "لم نفحص {domain} بعد. افحصه الآن مجاناً.",
    "site_scan_cta": "افحص هذا الموقع الآن مجاناً",
    "site_source_weekly": "من متتبّعنا الأسبوعي لأكبر 10,000 موقع، فحص بتاريخ",
    "site_answer": "الإجابة المختصرة",
    "site_history": "السجل الأسبوعي",
    "site_network": "الشبكة المشغّلة",
    "site_related": "مواقع ذات صلة",
    "site_rank": "ترتيب Tranco",
    "site_fix_title": "كيف تفعّل التبادل المقاوم للكم",
    "site_fix_intro": "أدلة خطوة بخطوة، ابدأ بما يناسب الشبكة التي تشغّل هذا الموقع:",
    "site_learn_title": "تريد النتيجة نفسها لموقعك؟",
    "site_learn_intro": "هذا الموقع يستخدم التبادل الهجين بالفعل. هذه الأدلة تشرح كيف تتحقق وتفعّله عندك:",
    "compare_title": "قارن جاهزية موقعين لـ TLS ما بعد الكم",
    "compare_sub": "افحص موقعين جنباً إلى جنب وشارك النتيجة.",
    "compare_vs": "مقابل",
    "compare_button": "قارن",
})
TEXTS["en"].update({
    "copy": "Copy", "copied": "Copied ✓",
    "nav_compare": "Compare",
    "site_title": "Post-quantum TLS readiness",
    "home_title": "Post-Quantum TLS Observatory & Readiness Platform",
    "home_meta": "Free, no-account check: does your server negotiate X25519MLKEM768 (ML-KEM) with browsers? Grade, findings and fix steps, plus a weekly top-1,000 tracker.",
    "research_meta": "Real quantum experiments on IBM hardware: Bell and GHZ states with raw results.",
    "sample_meta": "A real full report for github.com: key exchange, certificate, findings and copy-paste fix steps.",
    "site_question": "Does {domain} use post-quantum TLS?",
    "site_seo_title": "Post-quantum TLS: {domain}",
    "site_title_grade": "(grade {grade})",
    "site_meta": "Does {domain} use hybrid post-quantum key exchange? Grade and how to fix it.",
    "site_meta_result": "{domain}: {answer} {tls}, key exchange {group}, grade {grade}.",
    "site_meta_yes": "Yes, it negotiates post-quantum key exchange.",
    "site_meta_no": "No post-quantum key exchange yet.",
    "site_meta_unsure": "Result undetermined.",
    "site_meta_unknown_group": "unknown",
    "site_source_scan": "From a live scan on",
    "site_source_study": "From our top-1000 study ({date}). Scan now for the latest result.",
    "site_unknown": "We have not scanned {domain} yet. Scan it now for free.",
    "site_scan_cta": "Scan this site now for free",
    "site_source_weekly": "From our weekly tracker of the top 10,000 sites, scanned on",
    "site_answer": "Short answer",
    "site_history": "Weekly history",
    "site_network": "Hosting network",
    "site_related": "Related sites",
    "site_rank": "Tranco rank",
    "site_fix_title": "How to turn on post-quantum key exchange",
    "site_fix_intro": "Step-by-step guides, starting with the one for this site's hosting network:",
    "site_learn_title": "Want the same result for your site?",
    "site_learn_intro": "This site already uses the hybrid exchange. These guides show how to check and enable it on yours:",
    "compare_title": "Compare the post-quantum TLS of two sites",
    "compare_sub": "Scan two sites side by side and share the result.",
    "compare_vs": "vs",
    "compare_button": "Compare",
})


TEXTS["ar"].update({
    "ladder_title": "الفحص هو الجزء السهل",
    "ladder_sub": "أي أداة مجانية، ونحن منها، تقول لك «نعم أو لا» مرة واحدة. الصعب أن تُصلح الخلل وأن يبقى مُصلحاً مع تغيّر خوادمك وشبكات CDN والمتصفحات.",
    "ladder_step1_h": "افحص — مجاناً",
    "ladder_step1_b": "درجة موقعك في 10 ثوانٍ، نفس الفحص العام الذي تجريه أي أداة.",
    "ladder_step2_h": "أصلِح — تقرير $49",
    "ladder_step2_b": "خطوات إصلاح دقيقة لـ nginx وApache وCaddy وCloudflare، لا مجرد درجة.",
    "ladder_step3_h": "ابقَ آمناً — مراقبة يومية",
    "ladder_step3_b": "نفحص كل نطاقاتك يومياً ونراسلك فور فقدان التبادل المقاوم للكم، أو هبوط الدرجة، أو اقتراب انتهاء شهادة. من 29 € شهرياً — وهذا ما لا تقدّمه أدوات الفحص اللحظي.",
    "ladder_cta": "ابدأ المراقبة اليومية ←",
})
TEXTS["en"].update({
    "ladder_title": "The scan is the easy part",
    "ladder_sub": "Every free checker — ours included — tells you yes or no, once. The hard part is fixing it, and keeping it fixed as your servers, CDNs and browsers change.",
    "ladder_step1_h": "Scan — free",
    "ladder_step1_b": "Grade your TLS in 10 seconds, the same public check any free tool runs.",
    "ladder_step2_h": "Fix — the $49 report",
    "ladder_step2_b": "Exact remediation for nginx, Apache, Caddy and Cloudflare, not just a grade.",
    "ladder_step3_h": "Stay safe — daily monitoring",
    "ladder_step3_b": "We scan all your domains every day and email you the moment post-quantum key exchange drops, a grade falls, or a certificate nears expiry. From €29/month — the thing one-off checkers do not do.",
    "ladder_cta": "Start daily monitoring →",
})


TEXTS["ar"].update({
    "faq_title": "أسئلة شائعة",
    "faq": [
        ["ما هو X25519MLKEM768؟",
         "تبادل مفاتيح هجين لـ TLS 1.3 يجمع X25519 التقليدي مع ML-KEM (المعيار FIPS 203) المقاوم للحواسيب الكمومية. تتفاوض عليه Chrome وFirefox وEdge تلقائياً اليوم. وجوده يحمي مفاتيح الجلسة من هجوم «احفظ الآن، فُكّ لاحقاً»."],
        ["هل موقعي في خطر من الحواسيب الكمومية اليوم؟",
         "لا يوجد حاسوب كمومي قادر على كسر TLS الآن، لكن الحركة المشفّرة التي تُسجَّل اليوم قد تُفكّ بعد سنوات عند توفّره. لذا تبادل المفاتيح المقاوم للكم مهم الآن لأي بيانات تبقى حساسة لسنوات."],
        ["كيف أفعّل TLS المقاوم للكم على خادمي؟",
         "تحتاج مكتبة TLS تدعم ML-KEM: OpenSSL 3.5+ لـ nginx وApache، أو Caddy حديث، أو تفعيل Cloudflare أمام موقعك. لدينا أدلة خطوة بخطوة لكل خادم."],
        ["هل الدرجة A تعني أن موقعي آمن كموميّاً بالكامل؟",
         "لا. نحن نقيس تبادل المفاتيح في اتصال TLS العام فقط. الشهادات ما زالت تقليدية في كل المواقع (المتصفحات لا تقبل شهادات ML-DSA بعد)، ولا نفحص تطبيقك ولا الاتصال بين CDN وخادمك الأصلي."],
        ["كم يكلّف؟",
         "الفحص والملخص مجانيان. التقرير الكامل بخطوات الإصلاح 49 دولارًا أمريكيًا (USD) لمرة واحدة. المراقبة اليومية لكل نطاقاتك من 29 € شهرياً، ويمكنك البدء بتجربة مجانية 14 يوماً — دون بطاقة ائتمان."],
        ["هل توجد تجربة مجانية؟",
         "نعم. للمراقبة تجربة مجانية 14 يوماً دون بطاقة ائتمان: تشمل حتى 10 نطاقات بفحص يومي وتنبيهات بريدية، وتنتهي تلقائياً ما لم تختر خطة مدفوعة. بعد التجربة، الخطط 29 € شهرياً (Starter، 10 نطاقات) أو 99 € شهرياً (Business، 100 نطاق)."],
    ],
})
TEXTS["en"].update({
    "faq_title": "Frequently asked questions",
    "faq": [
        ["What is X25519MLKEM768?",
         "A hybrid TLS 1.3 key exchange combining classical X25519 with post-quantum ML-KEM (FIPS 203). Chrome, Firefox and Edge negotiate it by default today. It protects session keys against \"harvest now, decrypt later\" attacks."],
        ["Is my website at risk from quantum computers today?",
         "No quantum computer can break TLS yet, but traffic recorded today could be decrypted years from now once one exists. Post-quantum key exchange matters now for any data that stays sensitive for years."],
        ["How do I enable post-quantum TLS on my server?",
         "You need a TLS library with ML-KEM: OpenSSL 3.5+ for nginx and Apache, a recent Caddy, or putting Cloudflare in front of your site. We publish step-by-step guides for each."],
        ["Does an A grade mean my site is fully quantum-safe?",
         "No. We measure the key exchange on the public TLS connection only. Certificates are still classical on every site (browsers do not accept ML-DSA certificates yet), and we do not test your application or the CDN-to-origin link."],
        ["How much does it cost?",
         "The scan and summary are free. The full report with fix steps is a one-off USD 49. Daily monitoring of all your domains starts at €29/month, and you can begin with a 14-day free trial — no credit card required."],
        ["Is there a free trial?",
         "Yes. Monitoring has a 14-day free trial with no credit card: it covers up to 10 domains with daily checks and email alerts, and ends automatically unless you choose a paid plan. After the trial, plans are €29/month (Starter, 10 domains) or €99/month (Business, 100 domains)."],
    ],
})


TEXTS["ar"].update({
    "share_title": "شارك نتيجتك",
    "share_text": "درجة {domain} في جاهزية TLS لما بعد الكم: {grade}. افحص موقعك عبر Quantum Aether",
})
TEXTS["en"].update({
    "share_title": "Share your result",
    "share_text": "{domain} scored {grade} on post-quantum TLS readiness. Check your site with Quantum Aether",
})


TEXTS["ar"].update({
    "hero_tagline": "افحص تبادل مفاتيح TLS المرصود في موقعك. ملخص مجاني، دون إنشاء حساب.",
    "try_label": "جرّب:",
    "trust_bar": "نفحص أكبر 10,000 موقع كل أسبوع · بيانات مفتوحة · مجاناً بلا حساب",
})
TEXTS["en"].update({
    "hero_tagline": "Check the TLS key exchange observed on your website. Free summary. No account needed.",
    "try_label": "Try:",
    "trust_bar": "We scan the top 10,000 sites every week · open dataset · free, no account",
})

TEXTS["de"] = dict(TEXTS["en"])
TEXTS["de"].update({
    "dir": "ltr",
    "brand": "Quantum Aether",
    "nav_scan": "Prüfung",
    "nav_monitoring": "Für Unternehmen",
    "nav_guides": "Anleitungen",
    "nav_study": "Studie",
    "nav_research": "Forschung",
    "nav_api": "API",
    "hero_title": "Ist Ihre Website bereit für Quantencomputer?",
    "hero_sub": "Eine echte HTTPS-Prüfung: Vereinbart Ihr Server die Schlüssel mit Browsern über X25519MLKEM768 "
                "(ML-KEM / FIPS 203), wie es Chrome und Firefox heute tun? Und wie steht Ihr Zertifikat gegenüber dem Shor-Algorithmus da?",
    "home_meta": "Kostenloser Post-Quanten-TLS-Check: prüft, ob Ihr Server X25519MLKEM768 aushandelt, wie Chrome und Firefox.",
    "domain_label": "Domainname",
    "scan_button": "Kostenlos prüfen",
    "scanning": "Prüfung gesendet… Warten auf die Serverantwort",
    "checks_title": "Was wir prüfen",
    "checks": [
        "TLS-Version und Unterstützung von TLS 1.3",
        "Schlüsselaustausch: quantenresistent (hybrid) oder klassisch und damit „Harvest now, decrypt later“ ausgesetzt",
        "Ob der Server mit dem großen ClientHello moderner Browser zurechtkommt",
        "Zertifikatsalgorithmus, Schlüssellänge, Gültigkeit und Ablaufdatum",
    ],
    "how_title": "So funktioniert die Prüfung",
    "how_body": "Wir bauen zwei gewöhnliche Verbindungen zu Port 443 auf, wie es jeder Browser tut, lesen die Auswahl des Servers "
                "und schließen die Verbindung. Es werden keine Daten gesendet und keine Schwachstellen ausprobiert. "
                "Geprüft werden nur öffentliche Domains.",
    "pricing_title": "Preise",
    "free_title": "Kostenlose Zusammenfassung",
    "free_items": ["Note (A / B / C / F)", "Status des quantenresistenten Schlüsselaustauschs", "TLS-Version und Zertifikatsalgorithmus"],
    "paid_title": "Vollständiger Bericht",
    "paid_items": [
        "Alle Befunde mit Erklärung und Priorität",
        "Schritte zur Behebung für nginx, Apache, Caddy und Cloudflare",
        "Details zu Zertifikat und Handshake",
        "Zeitlicher Kontext: NIST-Standards und veröffentlichte Schätzungen zum Brechen von RSA",
        "Eine druckbare Fassung, auch als PDF speicherbar",
    ],
    "sample_link": "Echten vollständigen Beispielbericht ansehen",
    "sample_title": "Beispiel: vollständiger Bericht",
    "sample_banner": "Dies ist ein öffentlicher Referenzauszug für github.com aus einer Prüfung vom {date}. github.com ist kein Kunde von uns — "
                     "diese Seite zeigt den Aufbau und erste Befunde; der vollständige kostenpflichtige Bericht enthält alle Befunde und Konfigurationsvorlagen. Ändert die Website ihre Konfiguration, ändert sich auch das Ergebnis.",
    "sample_buy": "Prüfen Sie Ihre Website und erhalten Sie Ihren Bericht",
    "limits_title": "Was die Prüfung nicht abdeckt",
    "limits_items": [
        "Note A bedeutet nicht, dass Ihre Website vollständig „quantensicher“ oder frei von Schwachstellen ist. Wir messen nur die öffentliche TLS-Verbindung auf Port 443.",
        "Liegt Ihre Website hinter einem CDN oder Proxy (z. B. Cloudflare), prüfen wir die Verbindung Besucher–CDN, nicht CDN–Ursprungsserver.",
        "Nicht geprüft werden die Webanwendung selbst, E-Mail, VPNs, interne Systeme oder die Speicherung Ihrer Daten.",
        "Zertifikate sind heute auf allen Websites noch klassisch (RSA/ECDSA), da Browser noch keine ML-DSA-Zertifikate akzeptieren. Das ist kein Fehler Ihrer Konfiguration.",
        "Das Ergebnis ist eine Momentaufnahme; jede Änderung an Server oder CDN kann es verändern.",
    ],
    "privacy": "Wir speichern nur die Domain und das Prüfergebnis. Ihre IP-Adresse wird nicht gespeichert, nur ein verschlüsselter "
               "Hashwert zur Begrenzung von Anfragen.",
    "errors": {
        "invalid_domain": "Das ist kein gültiger Domainname. Geben Sie zum Beispiel example.com ein.",
        "private_address": "Diese Domain zeigt auf eine interne oder reservierte Adresse. Geprüft werden nur öffentliche Domains.",
        "dns_failure": "Diese Domain wurde im DNS nicht gefunden.",
        "connect_failure": "Port 443 dieser Domain ist nicht erreichbar.",
        "tls_failure": "Der Server akzeptiert keine moderne HTTPS-Verbindung (TLS 1.2 oder neuer).",
        "pq_certificate_unread": "Der Server nutzt Post-Quantum-Schlüsselaustausch, aber sein Zertifikat konnte nicht gelesen werden. Deshalb gibt es keine Note. Bitte versuchen Sie es in einigen Minuten erneut.",
    },
    "mon_cta_home": "Für Unternehmen: tägliche Überwachung vieler Domains mit E-Mail-Benachrichtigungen, ab 29 € pro Monat",
    "scanbox_title": "Prüfen Sie Ihre Website jetzt kostenlos",
    "scan_cta": "Prüfen Sie Ihre Domain kostenlos",
    # الدراسة
    "study_title": "Wie viele der 1.000 größten Websites sind bereit für Post-Quanten-TLS?",
    "study_lead": "Wir haben am {date} die 1.000 größten Domains der Tranco-Liste geprüft. Von den {reachable}, die über HTTPS "
                  "antworteten, vereinbaren {pq} ({pct} %) mit Browsern den hybriden Schlüsselaustausch X25519MLKEM768.",
    "study_current_title": "Was zeigt die aktuelle wöchentliche Messung?",
    "study_current_compare": "In {week} beobachtete der wöchentliche Tracker den hybriden Schlüsselaustausch bei {current_pq} von {current_reachable} erreichbaren Domains ({current_pct} %). Die archivierte Studie vom {old_date} ermittelte {old_pct} % bei {old_reachable} Domains. Das ist ein beschreibender Vergleich, kein direkter Vorher-nachher-Vergleich: Die Messungen fanden an unterschiedlichen Tagen statt und zählen jeweils die antwortenden Domains. Den Wochenverlauf finden Sie im Tracker.",
    "study_reachable": "Domains antworteten",
    "study_pq": "Post-Quanten-bereit",
    "study_top100": "der Top 100",
    "study_grades": "Verteilung der Noten",
    "study_groups": "Vereinbarte Schlüsselaustausch-Gruppe",
    "study_certs": "Zertifikatsschlüssel",
    "study_notable": "Große Websites ohne Post-Quanten-Schlüsselaustausch",
    "study_notable_note": "Diese Domains vereinbaren nur klassischen Schlüsselaustausch. Ihr Datenverkehr ist damit "
                          "„Harvest now, decrypt later“ ausgesetzt.",
    "study_method_title": "Methodik",
    "study_method": "Für jede Domain (ohne www) haben wir von einem einzigen Server aus zwei Verbindungen zu Port 443 aufgebaut: "
                    "eine mit X25519MLKEM768 und X25519, wie Chrome sie anbietet, und eine gewöhnliche TLS-Verbindung zum Auslesen "
                    "des Zertifikats. „Nicht geantwortet“ bedeutet, dass der Name keine öffentliche Adresse hat oder auf der "
                    "nackten Domain kein HTTPS anbietet; meist sind das Infrastruktur- und CDN-Namen. Die Ergebnisse stammen von "
                    "einem Messpunkt und können anderswo abweichen.",
    "grade_definitions": [
        ("A", "Post-Quanten-Schlüsselaustausch beobachtet", "TLS 1.3, X25519MLKEM768 beim ersten Versuch ausgehandelt und kein kritischer Befund."),
        ("B", "Heute sicher, aber anfällig für „Harvest now, decrypt later“", "TLS 1.3 mit klassischem Schlüsselaustausch oder hybrider Austausch bei weiterhin ausgehandeltem TLS 1.3 nicht bestätigt."),
        ("C", "Upgrade nötig: kein TLS 1.3", "TLS 1.2 ohne kritischen Befund."),
        ("F", "Kritisches Problem, zuerst beheben", "Ungültiges Zertifikat, RSA-Schlüssel unter 2048 Bit, statischer RSA-Schlüsselaustausch oder Protokoll älter als TLS 1.2."),
    ],
    "grade_scope": "Die Note bewertet eine HTTPS-Verbindung auf Port 443 und ist keine umfassende Sicherheitsgarantie. Jeder kritische Befund führt zu F, auch bei beobachtetem hybriden Austausch. Bei weniger als 14 Tagen Zertifikatslaufzeit erscheint eine Warnung, ohne die Note zu ändern. RSA- und ECDSA-Zertifikatsschlüssel sind informativ und senken die Note nicht. Bei einem CDN gilt das Ergebnis für den CDN-Edge, nicht den Ursprungsserver.",
    "study_full_table": "Alle Ergebnisse",
    "study_download": "Daten herunterladen (JSON)",
    "rank": "Rang",
    "domain_col": "Domain",
    "grade_col": "Note",
    "group_col": "Gruppe",
    # الشركات
    "mon_title": "Tägliche Überwachung der Post-Quanten-Bereitschaft Ihrer Domains",
    "mon_sub": "Wir prüfen alle Ihre Domains täglich und benachrichtigen Sie sofort per E-Mail, wenn sich etwas verschlechtert: "
               "Post-Quanten-Schlüsselaustausch verloren, Note gesunken oder Zertifikat kurz vor dem Ablauf.",
    "mon_features": [
        "Automatische tägliche Prüfung jeder Domain",
        "E-Mail-Benachrichtigung, wenn sich die Note ändert oder X25519MLKEM768 wegfällt",
        "Warnung vor Zertifikatsablauf 14 Tage und erneut 3 Tage vorher",
        "Dashboard mit dem Status aller Domains und dem Verlauf der Benachrichtigungen, als Bericht druckbar",
        "Jederzeit im Dashboard kündbar",
    ],
    "mon_per_month": "pro Monat",
    "mon_domains": "bis zu {n} Domains",
    "mon_email_label": "Ihre E-Mail-Adresse (dorthin senden wir den Dashboard-Link und die Benachrichtigungen)",
    "mon_choose": "Wählen Sie einen Tarif und bezahlen Sie mit PayPal oder Karte:",
    "mon_disabled": "Abonnements sind noch nicht aktiviert. Bitte kontaktieren Sie uns, wenn Sie abonnieren möchten.",
    "mon_email_first": "Bitte geben Sie zuerst eine gültige E-Mail-Adresse ein.",
    "mon_error": "Das Abonnement konnte nicht abgeschlossen werden. Es wird nichts abgebucht, solange Sie die Freigabe bei "
                 "PayPal nicht abschließen. Bitte versuchen Sie es erneut.",
    "mon_login_title": "Bereits Abonnent?",
    "mon_login_sub": "Geben Sie Ihre E-Mail-Adresse ein, und wir senden Ihnen Ihren Dashboard-Link.",
    "mon_login_button": "Link senden",
    "mon_login_sent": "Wenn für diese E-Mail-Adresse ein aktives Abonnement besteht, erhalten Sie den Link in wenigen Minuten.",
    "consent_subscription": "Ich verlange ausdrücklich, dass die Überwachung sofort beginnt, und nehme zur Kenntnis, dass ich bei "
                            "einem Rücktritt innerhalb von 14 Tagen die bereits erbrachten Tage bezahle.",
    "consent_missing": "Bitte setzen Sie zuerst das Häkchen bei der Zustimmung.",
    "legal_imprint": "Impressum",
    "legal_privacy": "Datenschutz",
    "legal_terms": "AGB",
})

TEXTS["de"].update({
    "copy": "Kopieren", "copied": "Kopiert ✓",
    "nav_compare": "Vergleichen",
    "site_fix_title": "So aktivieren Sie den Post-Quanten-Schlüsselaustausch",
    "site_fix_intro": "Schritt-für-Schritt-Anleitungen (auf Englisch), zuerst die für das Hosting-Netz dieser Website:",
    "site_learn_title": "Dasselbe Ergebnis für Ihre Website?",
    "site_learn_intro": "Diese Website nutzt den hybriden Austausch bereits. Diese Anleitungen (auf Englisch) zeigen, wie Sie ihn prüfen und aktivieren:",
    "compare_title": "Post-Quantum-TLS zweier Websites vergleichen",
    "compare_sub": "Zwei Websites nebeneinander prüfen und das Ergebnis teilen.",
    "compare_vs": "gegen",
    "compare_button": "Vergleichen",
})


TEXTS["de"].update({
    "ladder_title": "Das Prüfen ist der einfache Teil",
    "ladder_sub": "Jedes kostenlose Prüftool, auch unseres, sagt einmal Ja oder Nein. Schwierig ist, den Mangel zu beheben und behoben zu halten, während sich Server, CDNs und Browser ändern.",
    "ladder_step1_h": "Prüfen — kostenlos",
    "ladder_step1_b": "Ihre TLS-Note in 10 Sekunden, dieselbe öffentliche Prüfung, die jedes kostenlose Tool macht.",
    "ladder_step2_h": "Beheben — der 49-$-Bericht",
    "ladder_step2_b": "Konkrete Behebung für nginx, Apache, Caddy und Cloudflare, nicht nur eine Note.",
    "ladder_step3_h": "Sicher bleiben — tägliche Überwachung",
    "ladder_step3_b": "Wir prüfen alle Ihre Domains täglich und mailen Ihnen sofort, wenn der quantenresistente Schlüsselaustausch wegfällt, die Note sinkt oder ein Zertifikat abläuft. Ab 29 €/Monat — genau das, was einmalige Prüftools nicht leisten.",
    "ladder_cta": "Tägliche Überwachung starten →",
})


TEXTS["de"].update({
    "faq_title": "Häufige Fragen",
    "faq": [
        ["Was ist X25519MLKEM768?",
         "Ein hybrider TLS-1.3-Schlüsselaustausch, der klassisches X25519 mit dem quantenresistenten ML-KEM (FIPS 203) verbindet. Chrome, Firefox und Edge handeln ihn heute standardmäßig aus. Er schützt Sitzungsschlüssel vor „Harvest now, decrypt later“."],
        ["Ist meine Website heute durch Quantencomputer gefährdet?",
         "Noch kann kein Quantencomputer TLS brechen, aber heute aufgezeichneter Verkehr könnte in einigen Jahren entschlüsselt werden. Quantenresistenter Schlüsselaustausch zählt daher jetzt für Daten, die lange sensibel bleiben."],
        ["Wie aktiviere ich quantenresistentes TLS auf meinem Server?",
         "Sie brauchen eine TLS-Bibliothek mit ML-KEM: OpenSSL 3.5+ für nginx und Apache, ein aktuelles Caddy oder Cloudflare vor Ihrer Website. Wir veröffentlichen Schritt-für-Schritt-Anleitungen."],
        ["Bedeutet Note A, dass meine Website vollständig quantensicher ist?",
         "Nein. Wir messen nur den Schlüsselaustausch der öffentlichen TLS-Verbindung. Zertifikate sind überall noch klassisch, und wir prüfen weder Ihre Anwendung noch die Verbindung CDN–Ursprungsserver."],
        ["Was kostet es?",
         "Prüfung und Zusammenfassung sind kostenlos. Der vollständige Bericht mit Behebungsschritten kostet einmalig 49 USD. Tägliche Überwachung aller Domains ab 29 €/Monat, und Sie können mit einer 14-tägigen kostenlosen Testphase starten — ohne Kreditkarte."],
        ["Gibt es eine kostenlose Testphase?",
         "Ja. Die Überwachung hat eine 14-tägige kostenlose Testphase ohne Kreditkarte: Sie umfasst bis zu 10 Domains mit täglichen Prüfungen und E-Mail-Warnungen und endet automatisch, sofern Sie keinen kostenpflichtigen Plan wählen. Nach der Testphase kosten die Pläne 29 €/Monat (Starter, 10 Domains) oder 99 €/Monat (Business, 100 Domains)."],
    ],
})


TEXTS["de"].update({
    "share_title": "Ergebnis teilen",
    "share_text": "{domain} erreichte Note {grade} bei der quantenresistenten TLS-Prüfung. Prüfen Sie Ihre Website mit Quantum Aether",
})


TEXTS["de"].update({
    "hero_tagline": "Prüfen Sie den beobachteten TLS-Schlüsselaustausch Ihrer Website. Kostenlose Zusammenfassung, ohne Anmeldung.",
    "try_label": "Beispiel:",
    "trust_bar": "Wir prüfen jede Woche die Top-10.000-Websites · offener Datensatz · kostenlos, ohne Konto",
})

LANG_NAMES = {"en": "English", "ar": "العربية", "de": "Deutsch"}


# ---------------------------------------------------------------- متتبّع التبنّي الأسبوعي (/adoption)

TEXTS["en"].update({
    "nav_adoption": "Tracker",
    "nav_analytics": "Intelligence",
    "analytics_title": "PQC & TLS intelligence",
    "analytics_intro": "A source-linked digest of official standards, TLS engineering updates and relevant cryptography research.",
    "analytics_updated": "Feed refreshed",
    "analytics_json_link": "JSON feed",
    "analytics_importance_high": "High relevance",
    "analytics_importance_medium": "Relevant",
    "analytics_takeaway_label": "Editorial takeaway",
    "analytics_source_label": "Original source",
    "analytics_empty": "No matching updates are available yet. The scheduled feed refresh will populate this page when official sources publish relevant items.",
    "analytics_method_title": "Sources and method",
    "analytics_method_body": "The feed checks official IBM Research, Google, Cloudflare and NIST feeds, plus arXiv quant-ph and cs.CR. It keeps titles, dates and links, then applies transparent keyword rules; it does not republish article text or use an LLM.",
    "analytics_note": "Impact notes are editorial prompts, not official advisories or claims that a new quantum break has occurred. Verify important decisions against the linked source and your own inventory.",
    "analytics_source_ok": "available",
    "analytics_source_delayed": "temporarily unavailable; prior items retained",
    "adoption_title": "Post-quantum TLS adoption tracker",
    "adoption_lead": "Every Monday we re-scan the Tranco top 10,000 and watchlists for Germany, Austria and Switzerland; "
                     "once a month the top 100,000. Week {week} (from {date}): {pq} of the {reachable} top-1,000 sites that "
                     "answered ({pct}%) negotiate the hybrid X25519MLKEM768 key exchange.",
    "adoption_meta": "Weekly post-quantum TLS tracker: how many of the Tranco top 10,000 and DACH watchlists negotiate X25519MLKEM768.",
    "adoption_stat_pct": "Top sites with post-quantum key exchange",
    "adoption_stat_delta": "Change vs previous week",
    "adoption_stat_switched": "Switched this week",
    "adoption_stat_lost": "Lost it this week",
    "adoption_pp": "pp",
    "adoption_first_week": "This is the first week on record (the published study). The first week-over-week comparison "
                           "appears after the next Monday scan.",
    "adoption_timeline": "Weekly share of top sites with post-quantum key exchange",
    "adoption_switched_title": "Switched to post-quantum key exchange this week",
    "adoption_switched_none": "No site switched this week.",
    "adoption_lost_title": "Stopped negotiating post-quantum key exchange this week",
    "adoption_lost_none": "No site lost it this week.",
    "adoption_regraded_title": "Other grade changes",
    "adoption_before": "Before",
    "adoption_after": "Now",
    "adoption_sectors_title": "Watchlists: Germany, Austria, Switzerland",
    "adoption_sectors_note": "Hostnames as visitors reach them. Every list is checked each Monday.",
    "adoption_enabled_of": "{pq} of {reachable} enabled",
    "adoption_status_on": "Enabled",
    "adoption_status_since": "since {week}",
    "adoption_status_off": "Not yet enabled",
    "adoption_status_noanswer": "No HTTPS answer",
    "adoption_status_unsure": "Undetermined, will be rescanned",
    "adoption_unsure_count": "{n} undetermined (not counted)",
    "adoption_method_title": "Methodology and limits",
    "adoption_method": "Each hostname gets two connections to port 443 from a single server: one offering X25519MLKEM768 "
                       "plus X25519 as Chrome does, and one ordinary TLS connection to read the certificate. Nothing else is "
                       "sent and nothing is attempted. Results come from one vantage point at scan time; behind a CDN we see "
                       "the visitor-to-CDN connection, not the CDN-to-origin one. \"Not yet enabled\" describes the key "
                       "exchange only; it is not a judgement of a site's overall security.",
    "adoption_correction": "Spotted an error, or want a hostname added or removed? Contact us via the",
    "adoption_download": "Open data (CC BY 4.0):",
    "adoption_link": "Weekly adoption tracker →",
    "adoption_week_col": "Week",
    "adoption_status_col": "Status",
    "host_col": "Hostname",
})

TEXTS["ar"].update({
    "nav_adoption": "المتتبّع",
    "nav_analytics": "التحليلات",
    "analytics_title": "مستجدات ما بعد الكم وTLS",
    "analytics_intro": "موجز موثق بروابط المصادر للمعايير الرسمية وتحديثات هندسة TLS وأبحاث التشفير ذات الصلة.",
    "analytics_updated": "آخر تحديث للموجز",
    "analytics_json_link": "بيانات JSON",
    "analytics_importance_high": "أهمية متابعة عالية",
    "analytics_importance_medium": "جدير بالمتابعة",
    "analytics_takeaway_label": "قراءة تحريرية",
    "analytics_source_label": "المصدر الأصلي",
    "analytics_empty": "لا توجد مستجدات مطابقة حالياً. ستظهر المواد عند نشر المصادر الرسمية تحديثات ذات صلة وتشغيل التحديث المجدول.",
    "analytics_method_title": "المصادر والمنهجية",
    "analytics_method_body": "يفحص الموجز خلاصات IBM Research وGoogle وCloudflare وNIST الرسمية، إضافة إلى arXiv في quant-ph وcs.CR. يحتفظ بالعناوين والتواريخ والروابط ويطبق قواعد كلمات مفتاحية معلنة؛ ولا يعيد نشر نص المقالات أو يستخدم نموذجاً لغوياً.",
    "analytics_note": "ملاحظات الأثر قراءة تحريرية وليست تنبيهات رسمية أو دليلاً على وقوع كسر كمومي جديد. راجع المصدر المرتبط وجردك الداخلي قبل اتخاذ قرار.",
    "analytics_source_ok": "متاح",
    "analytics_source_delayed": "متعذر مؤقتاً؛ احتُفظ بالمواد السابقة",
    "adoption_title": "متتبّع تبنّي TLS المقاوم للكم",
    "adoption_lead": "كل يوم اثنين نعيد فحص أكبر 10,000 نطاق في قائمة Tranco وقوائم مراقبة لألمانيا والنمسا وسويسرا، "
                     "وكل شهر أكبر 100,000. الأسبوع {week} (من {date}): {pq} من أصل {reachable} موقعاً من الأكبر 1000 أجاب "
                     "({pct}%) تتفق على تبادل المفاتيح الهجين X25519MLKEM768.",
    "adoption_meta": "متتبّع أسبوعي لتبنّي TLS المقاوم للكم: كم من أكبر 10,000 نطاق في Tranco وقوائم DACH تتفق على X25519MLKEM768.",
    "adoption_stat_pct": "المواقع الكبرى بتبادل مفاتيح مقاوم للكم",
    "adoption_stat_delta": "التغيّر عن الأسبوع السابق",
    "adoption_stat_switched": "انتقلت هذا الأسبوع",
    "adoption_stat_lost": "فقدته هذا الأسبوع",
    "adoption_pp": "نقطة",
    "adoption_first_week": "هذا أول أسبوع مسجّل (بيانات الدراسة المنشورة). تظهر أول مقارنة أسبوعية بعد فحص يوم الاثنين القادم.",
    "adoption_timeline": "النسبة الأسبوعية للمواقع الكبرى التي تستخدم تبادل مفاتيح مقاوماً للكم",
    "adoption_switched_title": "انتقلت إلى تبادل المفاتيح المقاوم للكم هذا الأسبوع",
    "adoption_switched_none": "لم ينتقل أي موقع هذا الأسبوع.",
    "adoption_lost_title": "توقفت عن تبادل المفاتيح المقاوم للكم هذا الأسبوع",
    "adoption_lost_none": "لم يفقده أي موقع هذا الأسبوع.",
    "adoption_regraded_title": "تغيّرات أخرى في الدرجة",
    "adoption_before": "قبل",
    "adoption_after": "الآن",
    "adoption_sectors_title": "قوائم المراقبة: ألمانيا والنمسا وسويسرا",
    "adoption_sectors_note": "أسماء المواقع كما يصلها الزوار. تُفحص كل قائمة كل يوم اثنين.",
    "adoption_enabled_of": "{pq} من {reachable} مفعّل",
    "adoption_status_on": "مفعّل",
    "adoption_status_since": "منذ {week}",
    "adoption_status_off": "لم يُفعَّل بعد",
    "adoption_status_noanswer": "لا إجابة عبر HTTPS",
    "adoption_status_unsure": "غير محسوم، يُعاد فحصه",
    "adoption_unsure_count": "{n} غير محسوم (لا يُحتسب)",
    "adoption_method_title": "المنهجية والحدود",
    "adoption_method": "لكل اسم موقع نجري اتصالين بالمنفذ 443 من خادم واحد: الأول يعرض X25519MLKEM768 مع X25519 كما يفعل "
                       "Chrome، والثاني اتصال TLS عادي لقراءة الشهادة. لا نرسل شيئاً آخر ولا نحاول أي اختراق. النتائج من "
                       "نقطة رصد واحدة وقت الفحص، وخلف CDN نرى الاتصال بين الزائر والـ CDN لا بين الـ CDN والخادم الأصلي. "
                       "«لم يُفعَّل بعد» يصف تبادل المفاتيح وحده، وليس حكماً على أمان الموقع عموماً.",
    "adoption_correction": "وجدت خطأً أو تريد إضافة موقع أو حذفه؟ تواصل معنا عبر صفحة",
    "adoption_download": "بيانات مفتوحة (CC BY 4.0):",
    "adoption_link": "متتبّع التبنّي الأسبوعي ←",
    "adoption_week_col": "الأسبوع",
    "adoption_status_col": "الحالة",
    "host_col": "اسم الموقع",
})

TEXTS["de"].update({
    "nav_adoption": "Tracker",
    "nav_analytics": "Lagebild",
    "analytics_title": "PQC- und TLS-Lagebild",
    "analytics_intro": "Quellenverknüpfte Übersicht zu offiziellen Standards, TLS-Änderungen und relevanter Kryptografieforschung.",
    "analytics_updated": "Feed aktualisiert",
    "analytics_json_link": "JSON-Feed",
    "analytics_importance_high": "Hohe Relevanz",
    "analytics_importance_medium": "Relevant",
    "analytics_takeaway_label": "Redaktionelle Einordnung",
    "analytics_source_label": "Originalquelle",
    "analytics_empty": "Derzeit liegen keine passenden Meldungen vor. Der geplante Abruf ergänzt diese Seite, sobald offizielle Quellen relevante Beiträge veröffentlichen.",
    "analytics_method_title": "Quellen und Methode",
    "analytics_method_body": "Der Feed prüft offizielle Feeds von IBM Research, Google, Cloudflare und NIST sowie arXiv quant-ph und cs.CR. Gespeichert werden Titel, Datum und Link; ausgewertet wird mit transparenten Schlüsselwortregeln, ohne Artikeltext oder LLM.",
    "analytics_note": "Einordnungen sind redaktionelle Hinweise, keine offiziellen Warnungen und kein Beleg für einen neuen Quantenbruch. Prüfen Sie wichtige Entscheidungen anhand der Quelle und Ihres eigenen Inventars.",
    "analytics_source_ok": "verfügbar",
    "analytics_source_delayed": "vorübergehend nicht verfügbar; frühere Meldungen bleiben erhalten",
    "adoption_title": "Post-Quanten-TLS: Wochen-Tracker",
    "adoption_lead": "Jeden Montag prüfen wir die 10.000 größten Domains der Tranco-Liste sowie Beobachtungslisten für "
                     "Deutschland, Österreich und die Schweiz erneut, einmal im Monat die 100.000 größten. Woche {week} "
                     "(ab {date}): {pq} der {reachable} erreichbaren Top-1.000-Websites ({pct} %) vereinbaren den hybriden "
                     "Schlüsselaustausch X25519MLKEM768.",
    "adoption_meta": "Wöchentlicher Post-Quanten-TLS-Tracker: Wie viele der Tranco-Top-10.000 und DACH-Listen X25519MLKEM768 aushandeln.",
    "adoption_stat_pct": "Top-Websites mit Post-Quanten-Schlüsselaustausch",
    "adoption_stat_delta": "Veränderung zur Vorwoche",
    "adoption_stat_switched": "Diese Woche umgestellt",
    "adoption_stat_lost": "Diese Woche verloren",
    "adoption_pp": "Pp.",
    "adoption_first_week": "Dies ist die erste erfasste Woche (die veröffentlichte Studie). Der erste Wochenvergleich "
                           "erscheint nach dem nächsten Montagsscan.",
    "adoption_timeline": "Wöchentlicher Anteil der Top-Websites mit Post-Quanten-Schlüsselaustausch",
    "adoption_switched_title": "Diese Woche auf Post-Quanten-Schlüsselaustausch umgestellt",
    "adoption_switched_none": "Diese Woche hat keine Website umgestellt.",
    "adoption_lost_title": "Diese Woche kein Post-Quanten-Schlüsselaustausch mehr",
    "adoption_lost_none": "Diese Woche hat ihn keine Website verloren.",
    "adoption_regraded_title": "Weitere Notenänderungen",
    "adoption_before": "Vorher",
    "adoption_after": "Jetzt",
    "adoption_sectors_title": "Beobachtungslisten: Deutschland, Österreich, Schweiz",
    "adoption_sectors_note": "Hostnamen so, wie Besucher sie aufrufen. Jede Liste wird jeden Montag geprüft.",
    "adoption_enabled_of": "{pq} von {reachable} aktiviert",
    "adoption_status_on": "Aktiviert",
    "adoption_status_since": "seit {week}",
    "adoption_status_off": "Noch nicht aktiviert",
    "adoption_status_noanswer": "Keine HTTPS-Antwort",
    "adoption_status_unsure": "Unklar, wird erneut geprüft",
    "adoption_unsure_count": "{n} unklar (nicht gezählt)",
    "adoption_method_title": "Methodik und Grenzen",
    "adoption_method": "Für jeden Hostnamen bauen wir von einem einzigen Server aus zwei Verbindungen zu Port 443 auf: eine "
                       "mit X25519MLKEM768 und X25519 wie Chrome und eine gewöhnliche TLS-Verbindung zum Lesen des "
                       "Zertifikats. Sonst wird nichts gesendet und nichts versucht. Die Ergebnisse stammen von einem "
                       "Messpunkt zum Zeitpunkt der Prüfung; hinter einem CDN sehen wir die Verbindung Besucher–CDN, nicht "
                       "CDN–Ursprungsserver. „Noch nicht aktiviert“ beschreibt nur den Schlüsselaustausch und ist kein "
                       "Urteil über die Sicherheit der Website insgesamt.",
    "adoption_correction": "Fehler entdeckt, oder soll ein Hostname aufgenommen bzw. entfernt werden? Kontakt über das",
    "adoption_download": "Offene Daten (CC BY 4.0):",
    "adoption_link": "Wöchentlicher Adoptions-Tracker →",
    "adoption_week_col": "Woche",
    "adoption_status_col": "Status",
    "host_col": "Hostname",
})


# ---------------------------------------------------------------- المزوّدون والفحص الواسع وصفحة /scanning

TEXTS["en"].update({
    "adoption_stat_top10k": "Top 10,000 sites with post-quantum key exchange",
    "adoption_providers_title": "Hosting providers and CDNs",
    "adoption_providers_note": "Share of sites that negotiate X25519MLKEM768, by the network that serves them ({sites} answering sites, {period}). "
                               "Behind a CDN this is the CDN's edge. Networks with fewer than 20 sites are not listed.",
    "adoption_provider_col": "Network",
    "adoption_sites_col": "Sites",
    "adoption_enabled_col": "Enabled",
    "adoption_pct_col": "% enabled",
    "scanning_link": "How we scan, and how to opt out →",
    "scanning_title": "About our scans",
    "scanning_lead": "Quantum Aether measures how many public websites already use post-quantum key exchange. If you saw TLS connections "
                     "from our server in your logs, this page explains them.",
    "scanning_what_title": "What the scan does",
    "scanning_what": [
        "Two TLS connections to port 443 per hostname: one offering X25519MLKEM768 with X25519 as Chrome does, one ordinary "
        "connection to read the certificate. Then the connection is closed.",
        "No HTTP request, no paths, no content, no login attempts, no vulnerability tests.",
        "Weekly for the Tranco top 10,000 and a few public watchlists; monthly for the top 100,000; a limited number of parallel "
        "connections.",
        "Results are published per hostname and in aggregate as open data (CC BY 4.0).",
    ],
    "scanning_optout_title": "Opt out",
    "scanning_optout": "To have a hostname (and its subdomains) excluded from future scans and removed from the published tables, "
                       "email us from an address at that domain or describe your relationship to it:",
    "scanning_source": "Scans come from",
})
TEXTS["ar"].update({
    "adoption_stat_top10k": "أكبر 10,000 موقع بتبادل مفاتيح مقاوم للكم",
    "adoption_providers_title": "مزوّدو الاستضافة وشبكات CDN",
    "adoption_providers_note": "نسبة المواقع التي تتفق على X25519MLKEM768 حسب الشبكة التي تخدمها ({sites} موقعاً أجاب، {period}). "
                               "خلف CDN تظهر شبكة الـ CDN. لا نعرض شبكة بأقل من 20 موقعاً.",
    "adoption_provider_col": "الشبكة",
    "adoption_sites_col": "المواقع",
    "adoption_enabled_col": "مفعّل",
    "adoption_pct_col": "% مفعّل",
    "scanning_link": "كيف نفحص، وكيف تطلب الاستبعاد ←",
    "scanning_title": "عن فحوصاتنا",
    "scanning_lead": "يقيس الأثير الكمومي عدد المواقع العامة التي تستخدم تبادل مفاتيح مقاوماً للكم. إن رأيت اتصالات TLS من خادمنا في "
                     "سجلاتك، فهذه الصفحة تشرحها.",
    "scanning_what_title": "ماذا يفعل الفحص",
    "scanning_what": [
        "اتصالا TLS بالمنفذ 443 لكل اسم موقع: الأول يعرض X25519MLKEM768 مع X25519 كما يفعل Chrome، والثاني اتصال عادي لقراءة "
        "الشهادة، ثم يُغلق الاتصال.",
        "لا طلب HTTP، ولا مسارات، ولا محتوى، ولا محاولات دخول، ولا اختبار ثغرات.",
        "أسبوعياً لأكبر 10,000 نطاق في Tranco وقوائم مراقبة عامة، وشهرياً لأكبر 100,000، بعدد اتصالات متوازية محدود.",
        "تُنشر النتائج لكل اسم موقع وإجمالاً كبيانات مفتوحة (CC BY 4.0).",
    ],
    "scanning_optout_title": "طلب الاستبعاد",
    "scanning_optout": "لاستبعاد اسم موقع (ونطاقاته الفرعية) من الفحوص القادمة وحذفه من الجداول المنشورة، راسلنا من عنوان بريد على ذلك "
                       "النطاق، أو اشرح صلتك به:",
    "scanning_source": "تأتي الفحوص من",
})
TEXTS["de"].update({
    "adoption_stat_top10k": "Top-10.000-Websites mit Post-Quanten-Schlüsselaustausch",
    "adoption_providers_title": "Hoster und CDNs",
    "adoption_providers_note": "Anteil der Websites mit X25519MLKEM768 nach dem Netz, das sie ausliefert ({sites} antwortende Websites, "
                               "{period}). Hinter einem CDN ist das die CDN-Kante. Netze mit weniger als 20 Websites werden nicht gezeigt.",
    "adoption_provider_col": "Netz",
    "adoption_sites_col": "Websites",
    "adoption_enabled_col": "Aktiviert",
    "adoption_pct_col": "% aktiviert",
    "scanning_link": "Wie wir prüfen und wie Sie sich ausnehmen lassen →",
    "scanning_title": "Über unsere Prüfungen",
    "scanning_lead": "Quantum Aether misst, wie viele öffentliche Websites bereits Post-Quanten-Schlüsselaustausch nutzen. Wenn Sie "
                     "TLS-Verbindungen von unserem Server in Ihren Logs sehen, erklärt diese Seite sie.",
    "scanning_what_title": "Was die Prüfung tut",
    "scanning_what": [
        "Zwei TLS-Verbindungen zu Port 443 pro Hostname: eine mit X25519MLKEM768 und X25519 wie Chrome, eine gewöhnliche "
        "zum Lesen des Zertifikats. Danach wird die Verbindung geschlossen.",
        "Keine HTTP-Anfrage, keine Pfade, keine Inhalte, keine Anmeldeversuche, keine Schwachstellentests.",
        "Wöchentlich für die Tranco-Top-10.000 und einige öffentliche Beobachtungslisten, monatlich für die Top-100.000, "
        "mit begrenzter Zahl paralleler Verbindungen.",
        "Die Ergebnisse werden pro Hostname und aggregiert als offene Daten (CC BY 4.0) veröffentlicht.",
    ],
    "scanning_optout_title": "Ausnahme beantragen",
    "scanning_optout": "Um einen Hostnamen (samt Subdomains) von künftigen Prüfungen auszunehmen und aus den veröffentlichten Tabellen zu "
                       "entfernen, schreiben Sie uns von einer Adresse dieser Domain oder beschreiben Sie Ihre Verbindung dazu:",
    "scanning_source": "Prüfungen kommen von",
})


# الصفحة الرئيسية: أمثلة بنتائجها + جملة لمن لا يملك موقعاً
TEXTS["ar"].update({
    "example_ready": "جاهز",
    "example_not_ready": "غير جاهز",
    "example_unsure": "غير محسوم",
    "hero_no_site": "لا تملك موقعاً؟ افحص موقع بنكك أو شركتك أو متجرك المفضل.",
})
TEXTS["en"].update({
    "example_ready": "ready",
    "example_not_ready": "not ready",
    "example_unsure": "undetermined",
    "hero_no_site": "No website of your own? Check your bank, your employer or your favourite shop.",
})
TEXTS["de"].update({
    "example_ready": "bereit",
    "example_not_ready": "nicht bereit",
    "example_unsure": "unklar",
    "hero_no_site": "Keine eigene Website? Prüfen Sie Ihre Bank, Ihren Arbeitgeber oder Ihren Lieblingsshop.",
})

TEXTS["ar"]["deadlines_link"] = "متى يجب الانتقال؟ مواعيد NIST وCNSA 2.0 والاتحاد الأوروبي"
TEXTS["en"]["deadlines_link"] = "When do you have to move? NIST, CNSA 2.0, EU and UK deadlines"
TEXTS["de"]["deadlines_link"] = "Bis wann umstellen? Fristen von NIST, CNSA 2.0, EU und Großbritannien"


# صفحة النتيجة: الملاحظات، الإصلاح المجاني، «مرة واحدة»، «نبّهني مجاناً»
TEXTS["en"].update({
    "findings_title": "What we found",
    "free_fix_hint": "You can enable post-quantum key exchange yourself, free, with our step-by-step guides:",
    "findings_paid_note": "The full report explains every finding for your server, with its priority and the exact configuration to fix it.",
    "one_time": "One-time payment. No subscription.",
    "alert_card_title": "Get an email if this changes (free)",
    "alert_card_sub": "We re-check {domain} every week and email you only when its post-quantum status, grade or certificate warning changes. One domain, free, unsubscribe in one click.",
    "alert_email_label": "Your email address",
    "alert_button": "Notify me",
    "alert_consent": "I agree that Quantum Aether may email me about this domain. I can withdraw at any time with the link in every email.",
    "alerts_more": "More than one domain, checked daily? See monitoring",
    "alerts_title": "Free change alert",
    "alerts_confirm_button": "Confirm my alert",
    "alerts_stop_button": "Stop emails and delete my address",
    "alerts_states": {
        "check_inbox": "Almost done: we sent a confirmation link. Your alert for {domain} starts when you click it.",
        "consent_missing": "Please tick the consent box so we may email you.",
        "bad_email": "That email address does not look right. Please go back and check it.",
        "rate_limited": "Too many requests from your connection today. Please try again tomorrow.",
        "already_active": "An alert for {domain} is already active for this address.",
        "unavailable": "Email is temporarily unavailable. Please try again later.",
        "confirm_prompt": "Confirm that you want a weekly-checked change alert for {domain}.",
        "confirmed": "Confirmed. We will email you when the post-quantum status of {domain} changes. (A free alert covers one domain; confirming another domain replaces this one.)",
        "stop_prompt": "Stop the alerts for {domain}? Your email address will be deleted.",
        "stopped": "Done. No more emails, and your address has been deleted.",
    },
})
TEXTS["ar"].update({
    "findings_title": "ما وجدناه",
    "free_fix_hint": "يمكنك تفعيل تبادل المفاتيح ما بعد الكمومي بنفسك مجاناً عبر أدلتنا خطوة بخطوة:",
    "findings_paid_note": "التقرير الكامل يشرح كل ملاحظة لخادمك، مع أولويتها والإعدادات الدقيقة لإصلاحها.",
    "one_time": "دفعة واحدة. بلا اشتراك.",
    "alert_card_title": "تلقَّ رسالة إن تغيّر هذا (مجاناً)",
    "alert_card_sub": "نعيد فحص {domain} كل أسبوع ونراسلك فقط حين يتغيّر وضعه ما بعد الكمومي أو درجته أو تحذير شهادته. نطاق واحد، مجاناً، وإلغاء بنقرة.",
    "alert_email_label": "بريدك الإلكتروني",
    "alert_button": "نبّهني",
    "alert_consent": "أوافق على أن يراسلني الأثير الكمومي بخصوص هذا النطاق، ويمكنني سحب الموافقة في أي وقت عبر الرابط في كل رسالة.",
    "alerts_more": "أكثر من نطاق، بفحص يومي؟ اطّلع على المراقبة",
    "alerts_title": "تنبيه مجاني عند التغيير",
    "alerts_confirm_button": "أكّد التنبيه",
    "alerts_stop_button": "أوقف الرسائل واحذف بريدي",
    "alerts_states": {
        "check_inbox": "خطوة أخيرة: أرسلنا لك رابط تأكيد. يبدأ تنبيهك لـ {domain} حين تضغط عليه.",
        "consent_missing": "ضع علامة على مربع الموافقة من فضلك حتى نستطيع مراسلتك.",
        "bad_email": "يبدو أن عنوان البريد غير صحيح. ارجع وتحقق منه.",
        "rate_limited": "طلبات كثيرة من اتصالك اليوم. حاول غداً.",
        "already_active": "يوجد تنبيه فعّال لـ {domain} على هذا البريد.",
        "unavailable": "البريد غير متاح مؤقتاً. حاول لاحقاً.",
        "confirm_prompt": "أكّد أنك تريد تنبيهاً أسبوعياً عند تغيّر وضع {domain}.",
        "confirmed": "تم التأكيد. سنراسلك حين يتغيّر وضع {domain} ما بعد الكمومي. (التنبيه المجاني لنطاق واحد؛ تأكيد نطاق آخر يحلّ محلّه.)",
        "stop_prompt": "إيقاف التنبيهات لـ {domain}؟ سيُحذف بريدك.",
        "stopped": "تم. لا رسائل بعد الآن، وحُذف بريدك.",
    },
})
TEXTS["de"].update({k: v for k, v in TEXTS["en"].items() if k.startswith(("findings_title", "free_fix", "findings_paid", "one_time", "alert", "alerts"))})


# باقة الوكالات
TEXTS["en"].update({
    "agency_title": "Agency pack",
    "agency_meta": "{credits} full post-quantum TLS reports for {price_dual}, one payment, no expiry. For agencies, MSPs and auditors checking client sites.",
    "agency_lead": "Checking post-quantum readiness for clients? Get {credits} full reports for {price_dual}: one payment, no subscription, no expiry.",
    "agency_items": [
        "{credits} full reports, {each_dual} each instead of {single_dual}",
        "Use them on any domains, whenever you like: enter a domain on your private pack page and its full report opens at once",
        "Every report: all findings with priority, fix steps for nginx, Apache, Caddy and Cloudflare, certificate and handshake details, printable as PDF for your client",
        "All your reports stay listed on your pack page",
    ],
    "agency_buy_title": "{credits} full reports",
    "agency_consent": "I agree that each report is delivered immediately when I use a credit, and I understand that I lose the right of withdrawal for every report already generated; unused reports can be withdrawn from within 14 days.",
    "agency_compare_title": "One report, or ongoing checks?",
    "agency_compare": "Need just one site? A single full report is {single_dual} from any scan result. Need to know the moment something changes? Daily monitoring covers up to 100 domains.",
    "agency_home_link": "MSPs and consultants: {credits} client reports for {price_dual}, one payment",
    "pack_title": "Your agency pack",
    "pack_left": "{left} of {total} reports left.",
    "pack_keep_link": "Keep this page's link private: anyone who has it can use your reports. We also emailed it to you.",
    "pack_redeem_button": "Scan and open the full report (1 credit)",
    "pack_empty": "All reports in this pack have been used.",
    "pack_reports_title": "Your reports",
    "pack_open_report": "Open report",
})
TEXTS["ar"].update({
    "agency_title": "باقة الوكالات",
    "agency_meta": "{credits} تقارير كاملة لجاهزية TLS ما بعد الكم مقابل {price_dual}، دفعة واحدة وبلا انتهاء صلاحية. للوكالات ومزوّدي الخدمات والمدققين الذين يفحصون مواقع عملائهم.",
    "agency_lead": "تفحص جاهزية مواقع عملائك لما بعد الكم؟ احصل على {credits} تقارير كاملة مقابل {price_dual}: دفعة واحدة، بلا اشتراك، بلا انتهاء صلاحية.",
    "agency_items": [
        "{credits} تقارير كاملة، {each_dual} للتقرير بدل {single_dual}",
        "استخدمها لأي نطاقات ومتى شئت: اكتب النطاق في صفحة باقتك الخاصة فيُفتح تقريره الكامل فوراً",
        "كل تقرير: جميع الملاحظات بأولوياتها، وخطوات الإصلاح لـ nginx وApache وCaddy وCloudflare، وتفاصيل الشهادة والمصافحة، وقابل للطباعة PDF لعميلك",
        "كل تقاريرك تبقى مدرجة في صفحة باقتك",
    ],
    "agency_buy_title": "{credits} تقارير كاملة",
    "agency_consent": "أوافق على تسليم كل تقرير فوراً عند استخدام رصيد، وأعلم أنني أفقد حق التراجع عن كل تقرير أُنشئ؛ ويمكن التراجع عن التقارير غير المستخدمة خلال 14 يوماً.",
    "agency_compare_title": "تقرير واحد، أم فحص مستمر؟",
    "agency_compare": "تحتاج موقعاً واحداً فقط؟ التقرير الكامل الواحد بـ {single_dual} من صفحة أي نتيجة فحص. تريد أن تعرف فور تغيّر شيء؟ المراقبة اليومية تغطي حتى 100 نطاق.",
    "agency_home_link": "لمقدمي الخدمات والاستشاريين: {credits} تقارير للعملاء مقابل {price_dual} دفعة واحدة",
    "pack_title": "باقة الوكالة الخاصة بك",
    "pack_left": "بقي {left} من {total} تقارير.",
    "pack_keep_link": "احفظ رابط هذه الصفحة سرّاً: من يملكه يستطيع استخدام تقاريرك. أرسلناه لك بالبريد أيضاً.",
    "pack_redeem_button": "افحص وافتح التقرير الكامل (رصيد واحد)",
    "pack_empty": "استُخدمت كل تقارير هذه الباقة.",
    "pack_reports_title": "تقاريرك",
    "pack_open_report": "افتح التقرير",
})
TEXTS["de"].update({
    "agency_title": "Agenturpaket",
    "agency_meta": "{credits} vollständige Post-Quanten-TLS-Berichte für {price_dual}, einmalige Zahlung, ohne Ablaufdatum. Für Agenturen, IT-Dienstleister und Prüfer, die Kunden-Websites prüfen.",
    "agency_lead": "Sie prüfen die Post-Quanten-Bereitschaft Ihrer Kunden? {credits} vollständige Berichte für {price_dual}: einmalige Zahlung, kein Abonnement, kein Ablaufdatum.",
    "agency_items": [
        "{credits} vollständige Berichte, {each_dual} pro Bericht statt {single_dual}",
        "Für beliebige Domains, wann Sie wollen: Domain auf Ihrer privaten Paketseite eingeben, der vollständige Bericht öffnet sich sofort",
        "Jeder Bericht: alle Befunde mit Priorität, Schritte für nginx, Apache, Caddy und Cloudflare, Zertifikats- und Handshake-Details, als PDF für Ihren Kunden druckbar",
        "Alle Berichte bleiben auf Ihrer Paketseite aufgelistet",
    ],
    "agency_buy_title": "{credits} vollständige Berichte",
    "agency_consent": "Ich stimme zu, dass jeder Bericht bei Nutzung eines Guthabens sofort bereitgestellt wird, und nehme zur Kenntnis, dass ich für jeden bereits erstellten Bericht mein Rücktrittsrecht verliere; vom Kauf nicht genutzter Berichte kann ich binnen 14 Tagen zurücktreten.",
    "agency_compare_title": "Ein Bericht oder laufende Prüfung?",
    "agency_compare": "Nur eine Website? Ein einzelner vollständiger Bericht kostet {single_dual} auf jeder Ergebnisseite. Sie wollen sofort wissen, wenn sich etwas ändert? Die tägliche Überwachung deckt bis zu 100 Domains ab.",
    "agency_home_link": "Für MSPs und Berater: {credits} Kundenberichte für {price_dual}, einmalig",
    "pack_title": "Ihr Agenturpaket",
    "pack_left": "{left} von {total} Berichten übrig.",
    "pack_keep_link": "Halten Sie den Link dieser Seite privat: Wer ihn hat, kann Ihre Berichte nutzen. Wir haben ihn Ihnen auch per E-Mail geschickt.",
    "pack_redeem_button": "Prüfen und vollständigen Bericht öffnen (1 Guthaben)",
    "pack_empty": "Alle Berichte dieses Pakets wurden genutzt.",
    "pack_reports_title": "Ihre Berichte",
    "pack_open_report": "Bericht öffnen",
})


# ترتيب الدول
TEXTS["en"].update({
    "countries_title": "Post-quantum TLS by country",
    "countries_lead": "Which countries' top websites already protect visitors with post-quantum key exchange? {sites} sites with a country domain from the Tranco top 10,000, {countries} countries, week {week}. Updated every Monday.",
    "countries_col_country": "Country", "countries_col_ready": "Ready", "countries_col_sites": "Sites", "countries_col_change": "vs last week (pp)",
    "countries_caveat": "Country = the country-code domain (.de, .fr, ...), not where the server or company is. Domains such as .io, .ai, .tv, .co and .me are excluded because they are sold worldwide. Countries need at least {min} measured sites to be ranked.",
    "country_title": "{name}: post-quantum TLS readiness",
    "country_lead": "{pct}% of {name}'s top websites ({measured} measured) negotiate post-quantum key exchange: rank {rank} of {total} countries in week {week}.",
    "country_share": "{name} ranks #{rank} of {total} countries for post-quantum TLS: {pct}% of its top sites are ready.",
    "country_ready": "Ready (post-quantum key exchange)", "country_not_ready": "Not ready yet (classical key exchange)", "country_unsure": "Undetermined (probe blocked)",
    "countries_link": "Ranking by country",
})
TEXTS["ar"].update({
    "countries_title": "TLS ما بعد الكمومي حسب الدولة",
    "countries_lead": "مواقع أي الدول تحمي زوارها بتبادل مفاتيح ما بعد كمومي؟ {sites} موقعاً بامتداد دولة من أكبر 10,000 في Tranco، {countries} دولة، الأسبوع {week}. يُحدَّث كل اثنين.",
    "countries_col_country": "الدولة", "countries_col_ready": "جاهز", "countries_col_sites": "المواقع", "countries_col_change": "عن الأسبوع الماضي (نقطة)",
    "countries_caveat": "الدولة = امتداد النطاق (.de و.fr...)، لا مكان الخادم أو الشركة. امتدادات مثل .io و.ai و.tv و.co و.me مستبعدة لأنها تُباع عالمياً. تحتاج الدولة {min} موقعاً مُقاساً على الأقل لتدخل الترتيب.",
    "country_title": "{name}: الجاهزية لـ TLS ما بعد الكمومي",
    "country_lead": "{pct}% من أكبر مواقع {name} ({measured} موقعاً مُقاساً) تتفق على تبادل مفاتيح ما بعد كمومي: المرتبة {rank} من {total} دولة في الأسبوع {week}.",
    "country_share": "{name} في المرتبة {rank} من {total} دولة في TLS ما بعد الكمومي: {pct}% من أكبر مواقعها جاهزة.",
    "country_ready": "جاهزة (تبادل مفاتيح ما بعد كمومي)", "country_not_ready": "غير جاهزة بعد (تبادل مفاتيح تقليدي)", "country_unsure": "غير محسومة (الفحص محجوب)",
    "countries_link": "الترتيب حسب الدولة",
})
TEXTS["de"].update({
    "countries_title": "Post-Quanten-TLS nach Ländern",
    "countries_lead": "Die Top-Websites welcher Länder schützen Besucher schon mit Post-Quanten-Schlüsselaustausch? {sites} Websites mit Länderdomain aus den Tranco-Top-10.000, {countries} Länder, Woche {week}. Jeden Montag aktualisiert.",
    "countries_col_country": "Land", "countries_col_ready": "Bereit", "countries_col_sites": "Websites", "countries_col_change": "zur Vorwoche (Pp.)",
    "countries_caveat": "Land = Länderdomain (.de, .fr, ...), nicht der Standort von Server oder Firma. Domains wie .io, .ai, .tv, .co und .me sind ausgenommen, weil sie weltweit verkauft werden. Ein Land braucht mindestens {min} gemessene Websites für die Rangliste.",
    "country_title": "{name}: Bereitschaft für Post-Quanten-TLS",
    "country_lead": "{pct} % der Top-Websites von {name} ({measured} gemessen) handeln Post-Quanten-Schlüsselaustausch aus: Platz {rank} von {total} Ländern in Woche {week}.",
    "country_share": "{name} liegt bei Post-Quanten-TLS auf Platz {rank} von {total} Ländern: {pct} % der Top-Websites sind bereit.",
    "country_ready": "Bereit (Post-Quanten-Schlüsselaustausch)", "country_not_ready": "Noch nicht bereit (klassischer Schlüsselaustausch)", "country_unsure": "Unklar (Prüfung blockiert)",
    "countries_link": "Rangliste nach Ländern",
})

# /adoption/hosting (2026-11-09): readiness by hosting network / CDN
TEXTS["en"].update({
    "hosting_title": "Which hosting providers and CDNs support post-quantum TLS?",
    "hosting_meta": "Share of the top 10,000 websites on each hosting network and CDN that negotiate X25519MLKEM768. Cloudflare, Akamai, AWS, Google, Hetzner, OVH and more, updated weekly.",
    "hosting_lead": "We group {sites} measured websites from the Tranco top 10,000 by the network that answers their HTTPS ({period}), and count how many negotiate the hybrid post-quantum key exchange X25519MLKEM768.",
    "hosting_why_title": "Why the gap is so large",
    "hosting_why": "On CDNs and edge networks (Cloudflare, Akamai, Fastly, Google's front ends) the provider terminates TLS and turned post-quantum key exchange on for everyone. On cloud servers and classic hosting (for example EC2 instances, Hetzner, OVH, DigitalOcean) each customer's own server software decides: Ubuntu 22.04 and 24.04 still ship OpenSSL 3.0, which cannot negotiate ML-KEM. So a low share on a hosting network usually reflects its customers' operating systems, not a choice by the provider.",
    "hosting_fix": "Running your own server? Check it in one click, then follow the guide for nginx or for Apache, Caddy and HAProxy.",
    "hosting_col_net": "Network", "hosting_col_sites": "Ready / sites", "hosting_col_ready": "Post-quantum", "hosting_col_pct": "Share",
    "hosting_caveat": "Network = the autonomous system (AS) that answered the site's IP address; a site behind a CDN counts for the CDN. Only networks with at least {min} measured sites are listed.",
    "hosting_faq_q": "Which hosting providers support post-quantum TLS?",
    "hosting_faq_a": "As of {period}, the networks with the highest share of post-quantum ready sites among the Tranco top 10,000 were {top}. The lowest were {bottom}.",
    "hosting_link": "Readiness by hosting provider",
})
TEXTS["ar"].update({
    "hosting_title": "أي شركات الاستضافة وشبكات CDN تدعم TLS المقاوم للحوسبة الكمومية؟",
    "hosting_meta": "نسبة المواقع ضمن أكبر 10,000 موقع على كل شبكة استضافة وCDN التي تتفق على X25519MLKEM768: Cloudflare وAkamai وAWS وGoogle وHetzner وOVH وغيرها، أسبوعياً.",
    "hosting_lead": "نجمع {sites} موقعاً مقيساً من أكبر 10,000 موقع (Tranco) حسب الشبكة التي تجيب على اتصال HTTPS ({period})، ونحسب كم منها يتفق على تبادل المفاتيح الهجين X25519MLKEM768.",
    "hosting_why_title": "لماذا الفرق كبير إلى هذا الحد",
    "hosting_why": "في شبكات CDN والشبكات الطرفية (Cloudflare وAkamai وFastly وواجهات Google) يُنهي المزوّد اتصال TLS بنفسه وقد فعّل تبادل المفاتيح لما بعد الكم للجميع. أما على الخوادم السحابية والاستضافة التقليدية (مثل خوادم EC2 وHetzner وOVH وDigitalOcean) فبرنامج خادم كل عميل هو الذي يقرر: Ubuntu 22.04 و24.04 ما زالا يأتيان بـ OpenSSL 3.0 الذي لا يدعم ML-KEM. لذلك تعكس النسبة المنخفضة على شبكة استضافة غالباً أنظمة عملائها، لا قراراً من المزوّد.",
    "hosting_fix": "تدير خادمك بنفسك؟ افحصه بنقرة، ثم اتبع دليل nginx أو دليل Apache وCaddy وHAProxy.",
    "hosting_col_net": "الشبكة", "hosting_col_sites": "جاهز / المواقع", "hosting_col_ready": "ما بعد الكم", "hosting_col_pct": "النسبة",
    "hosting_caveat": "الشبكة = النظام المستقل (AS) الذي أجاب على عنوان IP للموقع؛ الموقع خلف CDN يُحسب للـ CDN. نعرض فقط الشبكات التي فيها {min} موقعاً مقيساً على الأقل.",
    "hosting_faq_q": "أي شركات الاستضافة تدعم TLS المقاوم للحوسبة الكمومية؟",
    "hosting_faq_a": "حتى {period}، كانت أعلى الشبكات نسبةً في المواقع الجاهزة ضمن أكبر 10,000 موقع: {top}. وأدناها: {bottom}.",
    "hosting_link": "الجاهزية حسب شركة الاستضافة",
})
TEXTS["de"].update({
    "hosting_title": "Welche Hoster und CDNs unterstützen Post-Quanten-TLS?",
    "hosting_meta": "Anteil der Top-10.000-Websites je Hoster und CDN, die X25519MLKEM768 aushandeln: Cloudflare, Akamai, AWS, Google, Hetzner, OVH und mehr, wöchentlich aktualisiert.",
    "hosting_lead": "Wir gruppieren {sites} gemessene Websites aus den Tranco-Top-10.000 nach dem Netz, das ihr HTTPS beantwortet ({period}), und zählen, wie viele den hybriden Post-Quanten-Schlüsselaustausch X25519MLKEM768 aushandeln.",
    "hosting_why_title": "Warum der Unterschied so groß ist",
    "hosting_why": "Bei CDNs und Edge-Netzen (Cloudflare, Akamai, Fastly, Google-Frontends) terminiert der Anbieter TLS selbst und hat Post-Quanten-Schlüsselaustausch für alle aktiviert. Bei Cloud-Servern und klassischem Hosting (z. B. EC2, Hetzner, OVH, DigitalOcean) entscheidet die Serversoftware jedes Kunden: Ubuntu 22.04 und 24.04 liefern noch OpenSSL 3.0, das kein ML-KEM kann. Ein niedriger Anteil spiegelt daher meist die Betriebssysteme der Kunden wider, nicht eine Entscheidung des Hosters.",
    "hosting_fix": "Eigener Server? Mit einem Klick prüfen, dann der Anleitung für nginx oder für Apache, Caddy und HAProxy folgen.",
    "hosting_col_net": "Netz", "hosting_col_sites": "Bereit / Websites", "hosting_col_ready": "Post-Quanten", "hosting_col_pct": "Anteil",
    "hosting_caveat": "Netz = das autonome System (AS), das auf die IP-Adresse der Website antwortet; eine Website hinter einem CDN zählt für das CDN. Aufgeführt sind nur Netze mit mindestens {min} gemessenen Websites.",
    "hosting_faq_q": "Welche Hoster unterstützen Post-Quanten-TLS?",
    "hosting_faq_a": "Stand {period} hatten unter den Tranco-Top-10.000 diese Netze den höchsten Anteil bereiter Websites: {top}. Den niedrigsten: {bottom}.",
    "hosting_link": "Bereitschaft nach Hoster",
})


# كشف النطاقات الفرعية (صفحة النتيجة): أعداد علناً، والقائمة بعد تأكيد بريد على النطاق نفسه
TEXTS["en"].update({
    "disc_title": "Your other subdomains",
    "disc_sub": "{base} is rarely the only host. Public certificate logs list its subdomains; we check each one that responds for post-quantum key exchange. Only the numbers appear here; the names are never shown publicly.",
    "disc_sub_grade_a": "{base} is protected on this hostname (often via a CDN), but direct subdomains such as api, mail, auth or vpn frequently bypass the CDN and remain classical. We check every responding subdomain in public certificate logs. Only the numbers appear here; the names are never shown publicly.",
    "disc_button": "Check all subdomains",
    "disc_running": "Checking subdomains from public certificate logs. This usually takes 10–40 seconds…",
    "disc_result": "We found {responding} subdomains of {base} that respond on port 443: {not_pq} without post-quantum key exchange, {pq} with it, {unknown} undetermined.",
    "disc_none": "Public certificate logs list no other responding subdomains of {base}.",
    "disc_failed": "The certificate logs could not be reached just now. Please try again in a few minutes.",
    "disc_limited": "Too many subdomain checks from your connection today. Please try again tomorrow.",
    "disc_busy": "Several subdomain checks are running right now. Please try again in a minute.",
    "disc_list_title": "Get the full list",
    "disc_list_sub": "Enter an email address at {base}. We send the list only to an address at the domain itself, so that only the organisation can see its subdomain names.",
    "disc_email_label": "Work email at {base}",
    "disc_list_button": "Email me the list",
    "disc_consent": "I agree that Quantum Aether may email me this list and one follow-up about monitoring. My address is deleted after 7 days if I do not confirm.",
    "disc_states": {
        "check_inbox": "Check your inbox: we sent a link to the full list for {base}.",
        "consent_missing": "Please tick the consent box so we may email you.",
        "bad_email": "That email address does not look right. Please go back and check it.",
        "wrong_domain": "The list is only sent to an address at {base} (for example you@{base}).",
        "rate_limited": "Too many requests from your connection today. Please try again tomorrow.",
        "unavailable": "Email is temporarily unavailable. Please try again later.",
        "not_ready": "The subdomain check for {base} is not finished or has expired. Please run it again from the result page.",
        "confirm_prompt": "Open the full subdomain list for {base}?",
    },
    "disc_open_button": "Show the list",
    "disc_page_title": "Subdomains of {base}",
    "disc_page_note": "Checked {when} from one public vantage point, port 443, first IPv4 address. Names come from public certificate-transparency logs; hosts that did not resolve or respond are not listed. A point-in-time observation, not a security guarantee.",
    "disc_col_host": "Host", "disc_col_status": "Post-quantum key exchange", "disc_col_group": "Group",
    "disc_status": {"pq": "Yes", "not_pq": "No", "unknown": "Undetermined"},
    "disc_cta": "Want these checked every day, with an email when one changes? Monitoring covers up to 100 domains.",
})
TEXTS["ar"].update({
    "disc_title": "نطاقاتك الفرعية الأخرى",
    "disc_sub": "نادراً ما يكون {base} الخادم الوحيد. سجلات الشهادات العامة تذكر نطاقاته الفرعية، ونفحص كل نطاق منها يرد على الاتصال لنعرف هل يدعم تبادل المفاتيح ما بعد الكمومي. تظهر هنا الأعداد فقط، ولا تُعرض الأسماء علناً أبداً.",
    "disc_sub_grade_a": "{base} محمي على هذا الاسم (غالباً عبر CDN)، لكن النطاقات الفرعية المباشرة مثل api وmail وauth وvpn كثيراً ما تتجاوز الـ CDN وتبقى بتبادل مفاتيح تقليدي. نفحص كل نطاق فرعي يرد في سجلات الشهادات العامة. تظهر هنا الأعداد فقط، ولا تُعرض الأسماء علناً أبداً.",
    "disc_button": "افحص كل النطاقات الفرعية",
    "disc_running": "نفحص النطاقات الفرعية من سجلات الشهادات العامة. يستغرق ذلك عادةً من 10 إلى 40 ثانية…",
    "disc_result": "وجدنا {responding} نطاقاً فرعياً لـ {base} يرد على المنفذ 443: {not_pq} بلا تبادل مفاتيح ما بعد كمومي، و{pq} يدعمه، و{unknown} غير محدد.",
    "disc_none": "لا تذكر سجلات الشهادات العامة نطاقات فرعية أخرى لـ {base} ترد على الاتصال.",
    "disc_failed": "تعذّر الوصول إلى سجلات الشهادات الآن. حاول بعد دقائق.",
    "disc_limited": "فحوصات كثيرة للنطاقات الفرعية من اتصالك اليوم. حاول غداً.",
    "disc_busy": "تجري عدة فحوصات الآن. حاول بعد دقيقة.",
    "disc_list_title": "احصل على القائمة الكاملة",
    "disc_list_sub": "أدخل بريداً على {base}. نرسل القائمة فقط إلى عنوان على النطاق نفسه، حتى لا يرى أسماء النطاقات الفرعية إلا أصحابها.",
    "disc_email_label": "بريد العمل على {base}",
    "disc_list_button": "أرسل لي القائمة",
    "disc_consent": "أوافق على أن يرسل لي الأثير الكمومي هذه القائمة ورسالة متابعة واحدة عن المراقبة. يُحذف بريدي بعد 7 أيام إن لم أؤكد.",
    "disc_states": {
        "check_inbox": "افحص بريدك: أرسلنا رابط القائمة الكاملة لـ {base}.",
        "consent_missing": "ضع علامة على مربع الموافقة من فضلك حتى نستطيع مراسلتك.",
        "bad_email": "يبدو أن عنوان البريد غير صحيح. ارجع وتحقق منه.",
        "wrong_domain": "نرسل القائمة فقط إلى عنوان على {base} (مثل you@{base}).",
        "rate_limited": "طلبات كثيرة من اتصالك اليوم. حاول غداً.",
        "unavailable": "البريد غير متاح مؤقتاً. حاول لاحقاً.",
        "not_ready": "فحص النطاقات الفرعية لـ {base} لم يكتمل أو انتهت صلاحيته. أعد تشغيله من صفحة النتيجة.",
        "confirm_prompt": "هل تريد فتح القائمة الكاملة للنطاقات الفرعية لـ {base}؟",
    },
    "disc_open_button": "اعرض القائمة",
    "disc_page_title": "النطاقات الفرعية لـ {base}",
    "disc_page_note": "فُحصت في {when} من نقطة قياس عامة واحدة، المنفذ 443، أول عنوان IPv4. الأسماء من سجلات شفافية الشهادات العامة، ولا نذكر ما لم يُحل اسمه أو لم يرد. ملاحظة في وقت محدد، لا ضمان أمني.",
    "disc_col_host": "النطاق", "disc_col_status": "تبادل مفاتيح ما بعد كمومي", "disc_col_group": "المجموعة",
    "disc_status": {"pq": "نعم", "not_pq": "لا", "unknown": "غير محدد"},
    "disc_cta": "تريد فحصها يومياً مع رسالة عند أي تغيير؟ المراقبة تغطي حتى 100 نطاق.",
})
TEXTS["de"].update({
    "disc_title": "Ihre weiteren Subdomains",
    "disc_sub": "{base} ist selten der einzige Host. Öffentliche Zertifikatslogs nennen seine Subdomains; wir prüfen jede erreichbare auf Post-Quanten-Schlüsselaustausch. Hier erscheinen nur die Zahlen; die Namen werden nie öffentlich gezeigt.",
    "disc_sub_grade_a": "{base} ist unter diesem Hostnamen geschützt (oft über ein CDN), aber direkte Subdomains wie api, mail, auth oder vpn umgehen das CDN häufig und bleiben klassisch. Wir prüfen jede erreichbare Subdomain aus öffentlichen Zertifikatslogs. Hier erscheinen nur die Zahlen; die Namen werden nie öffentlich gezeigt.",
    "disc_button": "Alle Subdomains prüfen",
    "disc_running": "Wir prüfen Subdomains aus öffentlichen Zertifikatslogs. Das dauert meist 10–40 Sekunden…",
    "disc_result": "Wir haben {responding} Subdomains von {base} gefunden, die auf Port 443 antworten: {not_pq} ohne Post-Quanten-Schlüsselaustausch, {pq} mit, {unknown} unbestimmt.",
    "disc_none": "Öffentliche Zertifikatslogs nennen keine weiteren erreichbaren Subdomains von {base}.",
    "disc_failed": "Die Zertifikatslogs sind gerade nicht erreichbar. Bitte in einigen Minuten erneut versuchen.",
    "disc_limited": "Heute zu viele Subdomain-Prüfungen von Ihrer Verbindung. Bitte morgen erneut versuchen.",
    "disc_busy": "Gerade laufen mehrere Prüfungen. Bitte in einer Minute erneut versuchen.",
    "disc_list_title": "Vollständige Liste erhalten",
    "disc_list_sub": "Geben Sie eine E-Mail-Adresse unter {base} an. Wir senden die Liste nur an eine Adresse der Domain selbst, damit nur die Organisation ihre Subdomain-Namen sieht.",
    "disc_email_label": "Geschäftliche E-Mail unter {base}",
    "disc_list_button": "Liste per E-Mail senden",
    "disc_consent": "Ich bin einverstanden, dass Quantum Aether mir diese Liste und eine Folge-E-Mail zur Überwachung sendet. Ohne Bestätigung wird meine Adresse nach 7 Tagen gelöscht.",
    "disc_states": {
        "check_inbox": "Bitte Posteingang prüfen: Wir haben einen Link zur vollständigen Liste für {base} gesendet.",
        "consent_missing": "Bitte setzen Sie das Häkchen bei der Einwilligung.",
        "bad_email": "Diese E-Mail-Adresse scheint nicht zu stimmen. Bitte prüfen.",
        "wrong_domain": "Die Liste wird nur an eine Adresse unter {base} gesendet (z. B. sie@{base}).",
        "rate_limited": "Heute zu viele Anfragen von Ihrer Verbindung. Bitte morgen erneut versuchen.",
        "unavailable": "E-Mail ist vorübergehend nicht verfügbar. Bitte später erneut versuchen.",
        "not_ready": "Die Subdomain-Prüfung für {base} ist nicht fertig oder abgelaufen. Bitte auf der Ergebnisseite erneut starten.",
        "confirm_prompt": "Vollständige Subdomain-Liste für {base} öffnen?",
    },
    "disc_open_button": "Liste anzeigen",
    "disc_page_title": "Subdomains von {base}",
    "disc_page_note": "Geprüft am {when} von einem öffentlichen Messpunkt, Port 443, erste IPv4-Adresse. Namen aus öffentlichen Certificate-Transparency-Logs; nicht auflösbare oder nicht antwortende Hosts sind nicht aufgeführt. Momentaufnahme, keine Sicherheitsgarantie.",
    "disc_col_host": "Host", "disc_col_status": "Post-Quanten-Schlüsselaustausch", "disc_col_group": "Gruppe",
    "disc_status": {"pq": "Ja", "not_pq": "Nein", "unknown": "Unbestimmt"},
    "disc_cta": "Täglich prüfen lassen, mit E-Mail bei Änderungen? Die Überwachung umfasst bis zu 100 Domains.",
})


# مولّد إعدادات TLS ما بعد الكمومي (/tools/pq-tls-config)
TEXTS["en"].update({
    "cfg_title": "Post-quantum TLS configuration generator",
    "cfg_meta": "Copy-ready settings to enable the hybrid X25519MLKEM768 key exchange on nginx, Apache, HAProxy, Caddy, Go, Node.js, Java, Python, AWS load balancers, CloudFront and Cloudflare, with the version each one needs.",
    "cfg_server_title": "Enable post-quantum TLS on {name} (X25519MLKEM768)",
    "cfg_server_meta": "Copy-ready {name} settings for the hybrid X25519MLKEM768 key exchange, the version it needs, and how to verify it.",
    "cfg_intro": "Choose your server or platform. You get the version check, the configuration, and how to verify that browsers now negotiate X25519MLKEM768.",
    "cfg_pick": "Servers and platforms",
    "cfg_which": "Which version do you run?",
    "cfg_show": "Show settings",
    "cfg_not_possible": "This version cannot negotiate post-quantum key exchange. A configuration change alone will not help; see the options below.",
    "cfg_full_guide": "Full guide with background and pitfalls",
    "cfg_after_title": "After the change",
    "cfg_after": "Run a free check of your domain below. Grade A means TLS 1.3 with hybrid post-quantum key exchange. The result page can also check every subdomain listed in public certificate logs, so you can see which hosts still need the same change.",
})
TEXTS["ar"].update({
    "cfg_title": "مولّد إعدادات TLS لما بعد الكم",
    "cfg_meta": "إعدادات جاهزة للنسخ لتفعيل تبادل المفاتيح الهجين X25519MLKEM768 على nginx وApache وHAProxy وCaddy وGo وNode.js وJava وPython وموازنات حمل AWS وCloudFront وCloudflare، مع الإصدار الذي يحتاجه كل منها.",
    "cfg_server_title": "فعّل TLS ما بعد الكمومي على {name}: X25519MLKEM768",
    "cfg_server_meta": "إعدادات {name} جاهزة للنسخ لتبادل المفاتيح الهجين X25519MLKEM768، والإصدار المطلوب، وطريقة التحقق.",
    "cfg_intro": "اختر خادمك أو منصتك. تحصل على طريقة فحص الإصدار، والإعدادات، وكيف تتأكد أن المتصفحات صارت تتفاوض على X25519MLKEM768.",
    "cfg_pick": "الخوادم والمنصات",
    "cfg_which": "أي إصدار تستخدم؟",
    "cfg_show": "اعرض الإعدادات",
    "cfg_not_possible": "هذا الإصدار لا يستطيع التفاوض على تبادل مفاتيح ما بعد كمومي. تغيير الإعدادات وحده لن يفيد؛ راجع الخيارات أدناه.",
    "cfg_full_guide": "الدليل الكامل مع الخلفية والأخطاء الشائعة",
    "cfg_after_title": "بعد التغيير",
    "cfg_after": "افحص نطاقك مجاناً أدناه. الدرجة A تعني TLS 1.3 مع تبادل مفاتيح هجين ما بعد كمومي. ويمكنك من صفحة النتيجة فحص كل النطاقات الفرعية المذكورة في سجلات الشهادات العامة، لتعرف أي خوادم ما زالت تحتاج التغيير نفسه.",
})
TEXTS["de"].update({
    "cfg_title": "Post-Quanten-TLS-Konfigurationsgenerator",
    "cfg_meta": "Kopierfertige Einstellungen für den hybriden Schlüsselaustausch X25519MLKEM768 auf nginx, Apache, HAProxy, Caddy, Go, Node.js, Java, Python, AWS Load Balancern, CloudFront und Cloudflare, mit der jeweils nötigen Version.",
    "cfg_server_title": "Post-Quanten-TLS auf {name} aktivieren (X25519MLKEM768)",
    "cfg_server_meta": "Kopierfertige {name}-Einstellungen für den hybriden Schlüsselaustausch X25519MLKEM768, die nötige Version und die Prüfung.",
    "cfg_intro": "Wählen Sie Ihren Server oder Ihre Plattform. Sie erhalten die Versionsprüfung, die Konfiguration und die Kontrolle, ob Browser jetzt X25519MLKEM768 aushandeln.",
    "cfg_pick": "Server und Plattformen",
    "cfg_which": "Welche Version nutzen Sie?",
    "cfg_show": "Einstellungen anzeigen",
    "cfg_not_possible": "Diese Version kann keinen Post-Quanten-Schlüsselaustausch aushandeln. Eine Konfigurationsänderung allein hilft nicht; siehe die Optionen unten.",
    "cfg_full_guide": "Vollständige Anleitung mit Hintergrund und Fallstricken (Englisch)",
    "cfg_after_title": "Nach der Änderung",
    "cfg_after": "Prüfen Sie Ihre Domain unten kostenlos. Note A bedeutet TLS 1.3 mit hybridem Post-Quanten-Schlüsselaustausch. Auf der Ergebnisseite können Sie zudem alle Subdomains aus öffentlichen Zertifikatslogs prüfen und sehen, welche Hosts dieselbe Änderung noch brauchen.",
})


# التقرير الشهري وصفحة الصحافة
TEXTS["en"].update({
    "rep_title": "State of post-quantum TLS: {month}",
    "rep_meta": "Monthly report on post-quantum TLS adoption across the most visited websites, banks and hosting networks.",
    "rep_kicker": "Monthly report",
    "rep_breakdown": "Why {counted} of 1,000: {excluded} excluded (pornographic and gambling sites), {no_answer} serve no website on port 443 (mostly infrastructure domains such as akamai.net, akadns.net, gtld-servers.net, cloudfront.net), {unsure} undetermined (a firewall hid the key exchange).",
    "rep_frozen": "Figures frozen as published on {date}. The live tracker (/adoption) can differ slightly because late rescans arrive after publication.",
    "rep_link": "Monthly report: State of post-quantum TLS",
    "rep_findings": "Key findings",
    "rep_charts": "Charts",
    "rep_chart_alt": {"sectors": "Post-quantum key exchange by group", "providers": "Post-quantum key exchange by hosting network",
                      "countries": "Post-quantum key exchange by country-code domain"},
    "rep_download": "Download",
    "rep_sectors": "By group",
    "rep_group": "Group", "rep_measured": "Measured", "rep_share": "Post-quantum",
    "rep_top1000": "Top 1,000 websites (Tranco)", "rep_top10k": "Top 10,000 websites (Tranco)",
    "rep_classical": "{group}: {n} classical-only hosts",
    "rep_providers": "By hosting network (at least 100 sites)",
    "rep_network": "Network", "rep_sites": "Sites",
    "rep_movers": "This week's movers",
    "rep_adopted": "{n} sites switched to post-quantum key exchange; the ten largest among the top 10,000:",
    "rep_method": "Methodology",
    "rep_method_body": "Every week we connect to port 443 of each site in the Tranco top 10,000 and of each watch-list host (banks, central banks, government sites, large companies), on its first public IPv4 address from a single server. We offer the hybrid group X25519MLKEM768 next to classical groups, as current browsers do, and record which group the server chooses. A site counts as post-quantum when it negotiates X25519MLKEM768. Sites that did not answer, or where a firewall prevented us from seeing the choice, are excluded from the percentages. Pornographic and gambling sites are excluded and not scanned, so \"top 1,000\" and \"top 10,000\" mean the sites in those Tranco ranks without them. In their place we track the same number of the highest-ranked banks, financial services and government websites beyond the top 10,000, reported as separate groups. This measures key exchange on one public connection only: not certificates, internal links or the origin behind a CDN.",
    "rep_cite": "How to cite",
    "rep_copy": "Copy citation", "rep_copied": "Copied",
    "rep_share_title": "Share this report",
    "rep_share_linkedin": "Share on LinkedIn", "rep_share_x": "Share on X",
    "rep_share_whatsapp": "Share on WhatsApp", "rep_share_native": "More sharing options",
    "rep_copy_link": "Copy report link", "rep_link_copied": "Link copied",
    "rep_data": "Report data",
    "rep_full_data": "Full weekly dataset",
    "press_title": "Press and data",
    "press_meta": "Figures, charts and data on post-quantum TLS adoption for journalists and researchers. Free to use with attribution (CC BY 4.0).",
    "press_intro": "Quantum Aether measures every week how many websites, banks and public bodies already protect their HTTPS connections with post-quantum key exchange. Figures, charts and data on this page are free to use with attribution.",
    "press_latest": "Latest figures ({month})",
    "press_read": "Read the full report",
    "press_assets": "Charts and data",
    "press_about_title": "Why it matters",
    "press_about": "Encrypted traffic recorded today can be decrypted once large quantum computers exist (\"harvest now, decrypt later\"). The hybrid key exchange X25519MLKEM768 combines a classical algorithm with ML-KEM, standardised by NIST in FIPS 203 in 2024, and closes that gap for new connections. Chrome and Firefox already offer it; whether a connection is protected depends on the website's server.",
    "press_terms_title": "Terms of use",
    "press_terms": "All figures, charts and data are published under CC BY 4.0. Please cite \"Quantum Aether\" and link to the report. Figures in a published monthly report do not change afterwards; live figures are on the adoption tracker.",
    "press_contact_title": "Contact",
    "press_contact": "Questions about the data or method: see the contact details in the",
})
TEXTS["ar"].update({
    "rep_title": "حالة TLS ما بعد الكمومي: {month}",
    "rep_meta": "تقرير شهري عن تبنّي TLS ما بعد الكمومي في أكثر المواقع زيارة والبنوك وشبكات الاستضافة.",
    "rep_kicker": "تقرير شهري",
    "rep_breakdown": "لماذا {counted} من 1000؟ {excluded} مستبعدة (مواقع إباحية وقمار)، و{no_answer} لا تقدّم موقعاً على المنفذ 443 (أغلبها نطاقات بنية تحتية مثل akamai.net وakadns.net وgtld-servers.net وcloudfront.net)، و{unsure} غير محسومة (جدار حماية أخفى تبادل المفاتيح).",
    "rep_frozen": "الأرقام مجمّدة كما نُشرت في {date}. قد يختلف المتتبع الحي (/adoption) قليلاً بسبب إعادة فحوص وصلت بعد النشر.",
    "rep_link": "التقرير الشهري: حالة TLS ما بعد الكمومي",
    "rep_findings": "أهم النتائج",
    "rep_charts": "الرسوم البيانية",
    "rep_chart_alt": {"sectors": "تبادل المفاتيح ما بعد الكمومي حسب الفئة", "providers": "تبادل المفاتيح ما بعد الكمومي حسب شبكة الاستضافة",
                      "countries": "تبادل المفاتيح ما بعد الكمومي حسب نطاق الدولة"},
    "rep_download": "تحميل",
    "rep_sectors": "حسب الفئة",
    "rep_group": "الفئة", "rep_measured": "مقيس", "rep_share": "ما بعد الكم",
    "rep_top1000": "أكبر 1000 موقع (Tranco)", "rep_top10k": "أكبر 10,000 موقع (Tranco)",
    "rep_classical": "{group}: {n} خادماً تقليدياً فقط",
    "rep_providers": "حسب شبكة الاستضافة (100 موقع على الأقل)",
    "rep_network": "الشبكة", "rep_sites": "المواقع",
    "rep_movers": "تغيّرات هذا الأسبوع",
    "rep_adopted": "{n} موقعاً انتقل إلى تبادل المفاتيح ما بعد الكمومي؛ أكبر عشرة منها ضمن أكبر 10,000:",
    "rep_method": "المنهجية",
    "rep_method_body": "كل أسبوع نتصل بالمنفذ 443 لكل موقع في أكبر 10,000 موقع حسب Tranco ولكل نطاق في قوائم المراقبة (بنوك، بنوك مركزية، جهات حكومية، شركات كبرى)، على أول عنوان IPv4 عام له من خادم واحد. نعرض المجموعة الهجينة X25519MLKEM768 إلى جانب المجموعات التقليدية كما تفعل المتصفحات الحالية، ونسجّل ما يختاره الخادم. يُحسب الموقع «ما بعد كمومي» إذا تفاوض على X25519MLKEM768. المواقع التي لم ترد، أو التي منعنا جدار حماية من رؤية اختيارها، مستبعدة من النسب. المواقع الإباحية ومواقع القمار مستبعدة ولا تُفحص، فـ«أكبر 1000» و«أكبر 10,000» تعني مواقع هذه المراتب في Tranco من دونها. وبدلاً منها نتابع العدد نفسه من أعلى البنوك والخدمات المالية والمواقع الحكومية ترتيباً بعد أكبر 10,000، ونعرضها كفئات مستقلة. هذا يقيس تبادل المفاتيح في اتصال عام واحد فقط: لا الشهادات ولا الاتصالات الداخلية ولا الخادم الأصلي خلف CDN.",
    "rep_cite": "طريقة الاقتباس",
    "rep_copy": "انسخ الاقتباس", "rep_copied": "تم النسخ",
    "rep_share_title": "شارك هذا التقرير",
    "rep_share_linkedin": "شارك عبر LinkedIn", "rep_share_x": "شارك عبر X",
    "rep_share_whatsapp": "شارك عبر WhatsApp", "rep_share_native": "خيارات مشاركة إضافية",
    "rep_copy_link": "انسخ رابط التقرير", "rep_link_copied": "تم النسخ",
    "rep_data": "بيانات التقرير",
    "rep_full_data": "البيانات الأسبوعية كاملة",
    "press_title": "للصحافة والبيانات",
    "press_meta": "أرقام ورسوم وبيانات عن تبنّي TLS ما بعد الكمومي للصحفيين والباحثين. مجانية الاستخدام مع ذكر المصدر (CC BY 4.0).",
    "press_intro": "يقيس الأثير الكمومي كل أسبوع كم موقعاً وبنكاً وجهة عامة تحمي اتصالات HTTPS بتبادل مفاتيح ما بعد كمومي. الأرقام والرسوم والبيانات هنا مجانية الاستخدام مع ذكر المصدر.",
    "press_latest": "أحدث الأرقام ({month})",
    "press_read": "اقرأ التقرير كاملاً",
    "press_assets": "الرسوم والبيانات",
    "press_about_title": "لماذا يهم ذلك",
    "press_about": "الاتصالات المشفرة المسجّلة اليوم يمكن فكّها حين توجد حواسيب كمومية كبيرة («احصد الآن وفكّ لاحقاً»). تبادل المفاتيح الهجين X25519MLKEM768 يجمع خوارزمية تقليدية مع ML-KEM الذي اعتمده NIST في FIPS 203 عام 2024، ويسد هذه الثغرة في الاتصالات الجديدة. Chrome وFirefox يعرضانه بالفعل؛ وحماية الاتصال تعتمد على خادم الموقع.",
    "press_terms_title": "شروط الاستخدام",
    "press_terms": "كل الأرقام والرسوم والبيانات منشورة بترخيص CC BY 4.0. اذكر «Quantum Aether» وضع رابط التقرير. أرقام التقرير الشهري لا تتغير بعد نشره؛ الأرقام الحية في متتبّع التبنّي.",
    "press_contact_title": "التواصل",
    "press_contact": "للأسئلة عن البيانات أو المنهجية: بيانات التواصل في",
})
TEXTS["de"].update({
    "rep_title": "Stand von Post-Quanten-TLS: {month}",
    "rep_meta": "Monatsbericht zur Verbreitung von Post-Quanten-TLS bei den meistbesuchten Websites, Banken und Hosting-Netzen.",
    "rep_kicker": "Monatsbericht",
    "rep_breakdown": "Warum {counted} von 1.000: {excluded} ausgeschlossen (Pornografie und Glücksspiel), {no_answer} ohne Website auf Port 443 (meist Infrastruktur-Domains wie akamai.net, akadns.net, gtld-servers.net, cloudfront.net), {unsure} unbestimmt (eine Firewall verbarg den Schlüsselaustausch).",
    "rep_frozen": "Zahlen eingefroren wie am {date} veröffentlicht. Der Live-Tracker (/adoption) kann leicht abweichen, weil spätere Nachmessungen eingehen.",
    "rep_link": "Monatsbericht: Stand von Post-Quanten-TLS",
    "rep_findings": "Wichtigste Ergebnisse",
    "rep_charts": "Grafiken",
    "rep_chart_alt": {"sectors": "Post-Quanten-Schlüsselaustausch nach Gruppe", "providers": "Post-Quanten-Schlüsselaustausch nach Hosting-Netz",
                      "countries": "Post-Quanten-Schlüsselaustausch nach Länderdomain"},
    "rep_download": "Herunterladen",
    "rep_sectors": "Nach Gruppe",
    "rep_group": "Gruppe", "rep_measured": "Gemessen", "rep_share": "Post-Quanten",
    "rep_top1000": "Top 1.000 Websites (Tranco)", "rep_top10k": "Top 10.000 Websites (Tranco)",
    "rep_classical": "{group}: {n} rein klassische Hosts",
    "rep_providers": "Nach Hosting-Netz (mindestens 100 Websites)",
    "rep_network": "Netz", "rep_sites": "Websites",
    "rep_movers": "Veränderungen dieser Woche",
    "rep_adopted": "{n} Websites sind auf Post-Quanten-Schlüsselaustausch umgestiegen; die zehn größten unter den Top 10.000:",
    "rep_method": "Methodik",
    "rep_method_body": "Jede Woche verbinden wir uns mit Port 443 jeder Website der Tranco-Top-10.000 und jedes Hosts der Beobachtungslisten (Banken, Zentralbanken, Behörden, Großunternehmen), über die erste öffentliche IPv4-Adresse von einem einzigen Server aus. Wir bieten wie aktuelle Browser die hybride Gruppe X25519MLKEM768 neben klassischen Gruppen an und erfassen, welche der Server wählt. Eine Website gilt als Post-Quanten-fähig, wenn sie X25519MLKEM768 aushandelt. Nicht antwortende Websites und solche, bei denen eine Firewall die Auswahl verdeckte, sind aus den Anteilen ausgeschlossen. Pornografische und Glücksspiel-Websites sind ausgeschlossen und werden nicht gescannt; „Top 1.000“ und „Top 10.000“ meinen also die Websites dieser Tranco-Ränge ohne sie. An ihrer Stelle verfolgen wir ebenso viele der bestplatzierten Banken, Finanzdienstleister und Behördenwebsites jenseits der Top 10.000 als eigene Gruppen. Gemessen wird nur der Schlüsselaustausch einer öffentlichen Verbindung: keine Zertifikate, internen Verbindungen oder der Origin hinter einem CDN.",
    "rep_cite": "Zitierweise",
    "rep_copy": "Zitat kopieren", "rep_copied": "Kopiert",
    "rep_share_title": "Diesen Bericht teilen",
    "rep_share_linkedin": "Auf LinkedIn teilen", "rep_share_x": "Auf X teilen",
    "rep_share_whatsapp": "Auf WhatsApp teilen", "rep_share_native": "Weitere Teilen-Optionen",
    "rep_copy_link": "Berichtslink kopieren", "rep_link_copied": "Link kopiert",
    "rep_data": "Berichtsdaten",
    "rep_full_data": "Vollständiger Wochendatensatz",
    "press_title": "Presse und Daten",
    "press_meta": "Zahlen, Grafiken und Daten zur Verbreitung von Post-Quanten-TLS für Journalisten und Forschende. Frei nutzbar mit Quellenangabe (CC BY 4.0).",
    "press_intro": "Quantum Aether misst jede Woche, wie viele Websites, Banken und Behörden ihre HTTPS-Verbindungen bereits mit Post-Quanten-Schlüsselaustausch schützen. Zahlen, Grafiken und Daten auf dieser Seite sind mit Quellenangabe frei nutzbar.",
    "press_latest": "Aktuelle Zahlen ({month})",
    "press_read": "Vollständigen Bericht lesen",
    "press_assets": "Grafiken und Daten",
    "press_about_title": "Warum das wichtig ist",
    "press_about": "Heute aufgezeichneter verschlüsselter Verkehr kann entschlüsselt werden, sobald große Quantencomputer existieren („harvest now, decrypt later“). Der hybride Schlüsselaustausch X25519MLKEM768 kombiniert ein klassisches Verfahren mit ML-KEM, 2024 von NIST in FIPS 203 standardisiert, und schließt diese Lücke für neue Verbindungen. Chrome und Firefox bieten ihn bereits an; ob eine Verbindung geschützt ist, entscheidet der Server der Website.",
    "press_terms_title": "Nutzungsbedingungen",
    "press_terms": "Alle Zahlen, Grafiken und Daten stehen unter CC BY 4.0. Bitte „Quantum Aether“ nennen und auf den Bericht verlinken. Zahlen eines veröffentlichten Monatsberichts ändern sich danach nicht; Live-Zahlen stehen im Adoption-Tracker.",
    "press_contact_title": "Kontakt",
    "press_contact": "Fragen zu Daten oder Methodik: Kontaktdaten im",
})


TEXTS["en"]["adoption_show_all"] = "Show all {n} hosts"
TEXTS["ar"]["adoption_show_all"] = "اعرض كل المواقع ({n})"
TEXTS["de"]["adoption_show_all"] = "Alle {n} Hosts anzeigen"

# ---------------------------------------------------------------- تحسين قمع الاشتراكات ومعاينة اللوحة والترقية
TEXTS["en"].update({
    "badge_sub": "Paste this code into your README or website footer. The badge turns grey (expired) after 30 days unless the domain is linked to a free weekly alert or daily monitoring account below.",
    "alert_card_title": "Guard against silent TLS downgrades & keep your badge green (free)",
    "alert_card_sub": "A routine OpenSSL, Nginx or CDN update can silently drop post-quantum encryption on {domain} without warning, and unlinked badges expire after 30 days. Enter your email to link {domain} for free weekly checks and instant downgrade alerts.",
    "alert_button": "Activate free shield",
    "mon_shield_cta": "Monitor {domain} and its subdomains daily to prevent silent downgrades and keep your badge green →",
    "mon_domain_banner": "Start by monitoring {domain} daily (plus your subdomains and other hosts):",
    "mon_preview_title": "What your monitoring dashboard looks like",
    "mon_preview_sub": "Silent regressions happen when an OS update, container rebuild or CDN change drops X25519MLKEM768, or when a direct subdomain (api, mail, auth) bypasses the CDN. Every domain is checked daily, with instant email alerts and a printable log for NIS2 / DORA compliance.",
    "mon_one_time_alt": "Prefer a one-time payment without a monthly subscription? See the current Agency Pack price →",
    "disc_monitor_cta": "Monitor {base} and its subdomains daily to prevent silent downgrades and keep your badge green →",
    "alerts_upsell_title": "Need daily protection across all your subdomains?",
    "alerts_upsell_body": "The free alert checks {domain} once a week. Daily monitoring checks up to 10 or 100 domains every day, catches silent TLS downgrades within 24 hours, warns 14 and 3 days before certificate expiry, and keeps your public badge green automatically.",
    "alerts_upsell_cta": "Monitor {domain} and its subdomains daily →",
    "site_compare_cta": "Compare {domain} side-by-side with another domain or competitor →",
    "site_legal_note": "Point-in-time public TLS handshake observation on port 443 (not a security audit or vulnerability test).",
    "scanning_dns_title": "Instant automated opt-out via DNS TXT (ownership verification)",
    "scanning_dns_body": "To exclude your domain (and all its subdomains) immediately without waiting for email processing, add a DNS TXT record on _ather-optout.<domain> with the value verify-optout (or _qa-optout.<domain> with qa-optout=1), then verify below:",
    "scanning_dns_btn": "Verify DNS TXT & Opt Out Immediately",
    "scanning_dns_ok": "Verified! {domain} and its subdomains have been excluded from future scans and removed from public tables.",
    "scanning_dns_fail": "No valid opt-out TXT record found on _ather-optout.{domain} or _qa-optout.{domain}. Add TXT \"verify-optout\" and try again.",
    "hndl_timeline_title": "Quantum Exposure Window (Mosca's Theorem & NIST 2030 Deadline)",
    "hndl_timeline_body": "{domain} currently negotiates classical key exchange ({group}) without post-quantum ML-KEM. Under NIST IR 8547 and CNSA 2.0 (2030 deprecation target), any encrypted session traffic recorded today whose confidentiality must last 4+ years is already inside the Harvest-Now-Decrypt-Later (HNDL) exposure window.",
    "qa_footprint_link": "Download qa_report.json (AI Agent Footprint & SHA-256 Attestation) →",
    "badge_upgrade_hint": "Your badge currently shows Grade {grade} (classical). Apply the fix steps and link your domain below so this badge automatically turns green (Grade A · ML-KEM) as soon as post-quantum key exchange is enabled.",
    "exec_brief_cta": "Generate Executive Risk Report for CISO / Board (Printable PDF) →",
    "exec_brief_title": "Executive Post-Quantum Risk Brief: {domain}",
})
TEXTS["ar"].update({
    "badge_sub": "انسخ هذا الكود في ملف README على GitHub أو ترويسة موقعك. تتحول الشارة إلى رمادية (منتهية الصلاحية) بعد 30 يوماً ما لم يتم ربط النطاق بتنبيه مجاني أو حساب مراقبة يومية أدناه.",
    "alert_card_title": "احمِ نطاقك من «التراجع الصامت» وأبقِ شارتك خضراء (مجاناً)",
    "alert_card_sub": "تحديث تلقائي لـ OpenSSL أو Nginx أو إعدادات الـ CDN قد يعيد تشفير {domain} إلى الوضع الأقل أماناً دون علمك، كما تنتهي صلاحية الشارة بعد 30 يوماً. أدخل بريدك بضغطة واحدة لربط {domain} بفحص أسبوعي مجاني وتنبيه فوري عند أي تراجع.",
    "alert_button": "فعّل التنبيه المجاني",
    "mon_shield_cta": "راقب {domain} ونطاقاته الفرعية يومياً لمنع التراجع الصامت وضمان بقاء شارتك خضراء ←",
    "mon_domain_banner": "ابدأ بمراقبة {domain} يومياً (مع نطاقاتك الفرعية وخوادمك الأخرى):",
    "mon_preview_title": "كيف تبدو لوحة المراقبة والتنبيهات",
    "mon_preview_sub": "يحدث التراجع الصامت حين يُسقط تحديث للنظام أو الخادم أو إعدادات CDN تبادل X25519MLKEM768، أو حين تتجاوز النطاقات الفرعية (مثل api وmail وauth) شبكة الـ CDN. نفحص كل نطاق يومياً مع تنبيه فوري بالبريد وسجل جاهز للطباعة لأغراض الامتثال (NIS2 / DORA).",
    "mon_one_time_alt": "تفضّل دفعة واحدة بلا اشتراك شهري؟ اطّلع على باقة الوكالات وأسعارها الحالية ←",
    "disc_monitor_cta": "راقب {base} ونطاقاته الفرعية يومياً لمنع التراجع الصامت وضمان بقاء شارتك خضراء ←",
    "alerts_upsell_title": "تحتاج حماية يومية لكل نطاقاتك ونطاقاتك الفرعية؟",
    "alerts_upsell_body": "التنبيه المجاني يفحص {domain} مرة كل أسبوع. أما المراقبة اليومية فتفحص حتى 10 أو 100 نطاق كل يوم، وترصد أي تراجع صامت في التشفير خلال 24 ساعة، وتنبّه قبل انتهاء الشهادة بـ 14 و3 أيام وعند توقف الخادم، وتُبقي شارتك الخضراء نشطة دائماً.",
    "alerts_upsell_cta": "راقب {domain} ونطاقاته الفرعية يومياً ←",
    "site_compare_cta": "قارن {domain} جنباً إلى جنب مع نطاق آخر أو منافس ←",
    "site_legal_note": "رصد تقني سطحي لمصافحة TLS العامة على المنفذ 443 في وقت محدد (وليس فحص اختراق أو تقييماً أمنياً شاملاً).",
    "scanning_dns_title": "الاستبعاد الفوري المؤتمت عبر سجل DNS TXT (إثبات ملكية النطاق)",
    "scanning_dns_body": "لاستبعاد نطاقك (وجميع نطاقاته الفرعية) فوراً وآلياً دون انتظار المراسلة اليدوية، أضف سجل DNS TXT على الاسم _ather-optout.<domain> بالقيمة verify-optout (أو _qa-optout.<domain> بالقيمة qa-optout=1)، ثم تحقق أدناه:",
    "scanning_dns_btn": "تحقق من DNS TXT واستبعد النطاق فوراً",
    "scanning_dns_ok": "تم التحقق من الملكية! استُبعد النطاق {domain} ونطاقاته الفرعية من الفحوص القادمة وحُذفت نتائجه من الجداول العامة فوراً.",
    "scanning_dns_fail": "لم يُعثر على سجل TXT صالح على _ather-optout.{domain} أو _qa-optout.{domain}. أضف القيمة \"verify-optout\" ثم أعد المحاولة.",
    "hndl_timeline_title": "نافذة الانكشاف الكمي (مبرهنة موسكا وموعد NIST 2030)",
    "hndl_timeline_body": "يتفاوض {domain} حالياً عبر تبادل مفاتيح تقليدي ({group}) دون خوارزمية ML-KEM المقاومة للكم. وفقاً لمعيار NIST IR 8547 وCNSA 2.0 (موعد الإيقاف التدريجي 2030)، فإن أي حركة مشفرة تُلتقط اليوم وتحتاج للبقاء سرية لأكثر من 4 سنوات تقع فعلياً داخل دائرة خطر «احصد الآن، فُكّ لاحقاً» (HNDL).",
    "qa_footprint_link": "تنزيل ملف qa_report.json (بصمة وكلاء الذكاء الاصطناعي وإثبات SHA-256) ←",
    "badge_upgrade_hint": "تظهر شارتك حالياً بالدرجة {grade} (تشفير تقليدي). طبّق خطوات الترقية واربط نطاقك أدناه لتتحول الشارة تلقائياً إلى اللون الأخضر (Grade A · ML-KEM) فور تفعيل تبادل المفاتيح الهجين.",
    "exec_brief_cta": "توليد تقرير مخاطر للإدارة التنفيذية ومجلس الإدارة (PDF قابل للطباعة) ←",
    "exec_brief_title": "تقرير المخاطر التنفيذي لما بعد الكم: {domain}",
})
TEXTS["de"].update({
    "badge_sub": "Fügen Sie diesen Code in Ihre README oder Website ein. Das Badge wird nach 30 Tagen grau (abgelaufen), sofern die Domain unten nicht mit einer kostenlosen Benachrichtigung oder täglichen Überwachung verknüpft ist.",
    "alert_card_title": "Schutz vor stillen TLS-Rückschritten & Badge grün halten (kostenlos)",
    "alert_card_sub": "Ein Update von OpenSSL, Nginx oder CDN kann die Post-Quanten-Verschlüsselung auf {domain} unbemerkt deaktivieren, und unverknüpfte Badges laufen nach 30 Tagen ab. E-Mail eingeben, um {domain} kostenlos wöchentlich zu prüfen.",
    "alert_button": "Kostenlosen Schutz aktivieren",
    "mon_shield_cta": "Überwachen Sie {domain} und seine Subdomains täglich, um stille Rückschritte zu verhindern und Ihr Badge grün zu halten →",
    "mon_domain_banner": "Starten Sie mit der täglichen Überwachung von {domain} (plus Ihrer weiteren Subdomains und Hosts):",
    "mon_preview_title": "So sieht Ihr Überwachungs-Dashboard aus",
    "mon_preview_sub": "Stille Rückschritte passieren, wenn ein Server-Update oder eine CDN-Änderung X25519MLKEM768 deaktiviert oder direkte Subdomains (api, mail, auth) das CDN umgehen. Jede Domain wird täglich geprüft – mit Sofortwarnung per E-Mail und druckbarem Protokoll für NIS2 / DORA.",
    "mon_one_time_alt": "Lieber eine Einmalzahlung ohne Monatsabo? Aktuellen Preis des Agenturpakets ansehen →",
    "disc_monitor_cta": "Überwachen Sie {base} und seine Subdomains täglich, um stille Rückschritte zu verhindern und Ihr Badge grün zu halten →",
    "alerts_upsell_title": "Tägliche Prüfung für alle Ihre Domains und Subdomains?",
    "alerts_upsell_body": "Die kostenlose Benachrichtigung prüft {domain} einmal pro Woche. Die tägliche Überwachung prüft bis zu 10 oder 100 Domains jeden Tag, warnt 14 und 3 Tage vor Zertifikatsablauf sowie bei Ausfällen und hält Ihr Badge automatisch aktuell.",
    "alerts_upsell_cta": "Tägliche Überwachung für {domain} starten →",
    "site_compare_cta": "Vergleichen Sie {domain} direkt mit einer anderen Domain →",
    "site_legal_note": "Zeitpunktbezogene Beobachtung des öffentlichen TLS-Handshakes auf Port 443 (kein Sicherheitsaudit).",
    "scanning_dns_title": "Sofortige automatische Ausnahme per DNS-TXT (Eigentumsnachweis)",
    "scanning_dns_body": "Um Ihre Domain (samt Subdomains) sofort automatisch auszuschließen, setzen Sie einen DNS-TXT-Eintrag unter _ather-optout.<domain> mit dem Wert verify-optout (oder _qa-optout.<domain> mit qa-optout=1) und prüfen Sie ihn hier:",
    "scanning_dns_btn": "DNS-TXT prüfen & Domain sofort ausnehmen",
    "scanning_dns_ok": "Bestätigt! {domain} und seine Subdomains wurden von künftigen Prüfungen ausgenommen und aus den Tabellen entfernt.",
    "scanning_dns_fail": "Kein gültiger TXT-Eintrag unter _ather-optout.{domain} oder _qa-optout.{domain} gefunden. Bitte TXT \"verify-optout\" setzen.",
    "hndl_timeline_title": "Quanten-Risikofenster (Mosca-Theorem & NIST-Frist 2030)",
    "hndl_timeline_body": "{domain} nutzt derzeit einen rein klassischen Schlüsselaustausch ({group}) ohne ML-KEM. Nach NIST IR 8547 und CNSA 2.0 (Abkündigung 2030) fällt heute aufgezeichneter Datenverkehr mit einer Geheimhaltungsdauer von über 4 Jahren bereits in das Harvest-Now-Decrypt-Later-Risikofenster.",
    "qa_footprint_link": "qa_report.json herunterladen (KI-Agenten-Footprint & SHA-256-Nachweis) →",
    "badge_upgrade_hint": "Ihr Badge zeigt derzeit Note {grade} (klassisch). Nach der Umstellung und Verknüpfung Ihrer Domain wird das Badge automatisch grün (Note A · ML-KEM).",
    "exec_brief_cta": "Management-Risikobericht für CISO / Vorstand erstellen (PDF druckbar) →",
    "exec_brief_title": "Management-Risikobericht Post-Quanten-TLS: {domain}",
})

# ---------------------------------------------------------------- تجربة المراقبة المجانية للشركات (14 يوماً)
DE_ENDPOINTS.add("site.monitor_trial")
TEXTS["en"].update({
    "mon_shield_cta": "Monitor {domain} and its subdomains daily — 80% off first month →",
    "disc_monitor_cta": "Monitor {base} and its subdomains daily — 80% off first month →",
    "trial_card_title": "Daily monitoring: 80% off your first month",
    "trial_card_sub": "5.80 € instead of 29 € for the first month (Starter, up to 10 domains), then 29 €/month; cancel any time. Daily checks across all your domains and instant alerts when anything regresses.",
    "trial_domain_label": "Company domain",
    "trial_email_label": "Work email (the dashboard link is sent here)",
    "trial_button": "Start monitoring — 80% off first month",
    "trial_consent": "I agree to the Terms and the Privacy Policy",
    "trial_or_subscribe": "Or subscribe right away",
    "trial_title": "Free monitoring trial",
    "trial_states": {
        "sent": "Check your inbox: we sent the dashboard link for {domain} to {email}. Monitoring starts with the next daily scan, or press \"Scan all now\" in the dashboard.",
        "consent_missing": "Please tick the box to accept the Terms and the Privacy Policy.",
        "bad_email": "Please enter a valid email address.",
        "bad_domain": "\"{domain}\" is not a valid domain. Enter something like company.com.",
        "unavailable": "We can't send email right now, so the trial can't start. Please try again later or reply to any of our emails.",
        "rate_limited": "Too many trial requests from this connection today. Please try again tomorrow.",
        "domain_already_trialed": "A trial or monitoring account already exists for {domain}. Only one free trial is allowed per domain.",
        "trial_closed": "The free trial is not available right now. You can start monitoring directly with 80% off your first month: 5.80 € instead of 29 €, then 29 €/month, cancel any time.",
    },
    "trial_back": "← Back",
    "trial_spam_hint": "Nothing after a few minutes? Check the spam folder. The link is the key to the account, so we never show it in the browser.",
    "dash_trial_plan": "Free trial (up to 10 domains)",
    "dash_trial_left": "Free trial: {n} days left. Subscribe below to keep monitoring without a gap; your domains and alerts stay.",
    "dash_trial_ended": "Your free trial has ended and daily scanning is paused. Your domains are saved: subscribe below to resume.",
    "dash_upgrade_title": "Keep monitoring",
})
TEXTS["en"]["dash_status_names"] = dict(TEXTS["en"]["dash_status_names"], TRIAL="Free trial", TRIAL_ENDED="Trial ended")

TEXTS["ar"].update({
    "mon_shield_cta": "راقب {domain} ونطاقاته الفرعية يومياً — خصم 80% على أول شهر ←",
    "disc_monitor_cta": "راقب {base} ونطاقاته الفرعية يومياً — خصم 80% على أول شهر ←",
    "trial_card_title": "المراقبة اليومية لشركتك: خصم 80% على أول شهر",
    "trial_card_sub": "5.80 € بدل 29 € لأول شهر (Starter، حتى 10 نطاقات)، بعدها 29 €/شهر؛ إلغاء في أي وقت. نفحص نطاقاتك يومياً وننبّهك فور أي تراجع.",
    "trial_domain_label": "نطاق الشركة",
    "trial_email_label": "بريد العمل (يصل إليه رابط لوحة التحكم)",
    "trial_button": "ابدأ المراقبة — خصم 80% على أول شهر",
    "trial_consent": "أوافق على الشروط وسياسة الخصوصية",
    "trial_or_subscribe": "أو اشترك مباشرة",
    "trial_title": "تجربة المراقبة المجانية",
    "trial_states": {
        "sent": "افحص بريدك: أرسلنا رابط لوحة التحكم لـ {domain} إلى {email}. تبدأ المراقبة مع الفحص اليومي التالي، أو اضغط «افحص الكل الآن» في اللوحة.",
        "consent_missing": "ضع علامة الموافقة على الشروط وسياسة الخصوصية.",
        "bad_email": "اكتب بريداً صحيحاً.",
        "bad_domain": "«{domain}» ليس نطاقاً صالحاً. اكتب شيئاً مثل company.com.",
        "unavailable": "لا نستطيع إرسال البريد الآن، فلا يمكن بدء التجربة. حاول لاحقاً.",
        "rate_limited": "طلبات تجربة كثيرة من هذا الاتصال اليوم. حاول غداً.",
        "domain_already_trialed": "توجد تجربة أو حساب مراقبة مسجّل بالفعل للنطاق {domain}. يُسمح بتجربة مجانية واحدة فقط لكل نطاق.",
        "trial_closed": "التجربة المجانية غير متاحة حالياً. تقدر تبدأ المراقبة مباشرة بخصم 80% على أول شهر: 5.80 € بدل 29 €، بعدها 29 €/شهر، إلغاء في أي وقت.",
    },
    "trial_back": "رجوع →",
    "trial_spam_hint": "لم يصل شيء بعد دقائق؟ افحص مجلد الرسائل غير المرغوبة. الرابط هو مفتاح الحساب، لذلك لا نعرضه في المتصفح.",
    "dash_trial_plan": "تجربة مجانية (حتى 10 نطاقات)",
    "dash_trial_left": "التجربة المجانية: بقي {n} يوماً. اشترك أدناه لتستمر المراقبة بلا انقطاع؛ نطاقاتك وتنبيهاتك تبقى.",
    "dash_trial_ended": "انتهت تجربتك المجانية وتوقف الفحص اليومي. نطاقاتك محفوظة: اشترك أدناه لاستئناف المراقبة.",
    "dash_upgrade_title": "استمر في المراقبة",
})
TEXTS["ar"]["dash_status_names"] = dict(TEXTS["ar"]["dash_status_names"], TRIAL="تجربة مجانية", TRIAL_ENDED="انتهت التجربة")

TEXTS["de"].update({
    "mon_shield_cta": "Überwachen Sie {domain} und seine Subdomains täglich — 80 % Rabatt im 1. Monat →",
    "disc_monitor_cta": "Überwachen Sie {base} und seine Subdomains täglich — 80 % Rabatt im 1. Monat →",
    "trial_card_title": "Tägliches Monitoring: 80 % Rabatt im ersten Monat",
    "trial_card_sub": "5,80 € statt 29 € im ersten Monat (Starter, bis zu 10 Domains), danach 29 €/Monat; jederzeit kündbar. Tägliche Prüfung aller Domains und sofortige Warnung bei Rückschritten.",
    "trial_domain_label": "Unternehmensdomain",
    "trial_email_label": "Geschäftliche E-Mail (dorthin senden wir den Dashboard-Link)",
    "trial_button": "Monitoring starten — 80 % Rabatt",
    "trial_consent": "Ich stimme den AGB und der Datenschutzerklärung zu",
    "trial_or_subscribe": "Oder direkt abonnieren",
    "trial_title": "Kostenloser Überwachungstest",
    "trial_states": {
        "sent": "Bitte prüfen Sie Ihr Postfach: Wir haben den Dashboard-Link für {domain} an {email} gesendet. Die Überwachung beginnt mit der nächsten täglichen Prüfung, oder klicken Sie im Dashboard auf „Alle jetzt prüfen“.",
        "consent_missing": "Bitte bestätigen Sie die AGB und die Datenschutzerklärung.",
        "bad_email": "Bitte geben Sie eine gültige E-Mail-Adresse ein.",
        "bad_domain": "„{domain}“ ist keine gültige Domain. Geben Sie z. B. company.com ein.",
        "unavailable": "Wir können gerade keine E-Mails senden, daher kann der Test nicht starten. Bitte versuchen Sie es später erneut.",
        "rate_limited": "Zu viele Testanfragen von dieser Verbindung heute. Bitte versuchen Sie es morgen erneut.",
        "domain_already_trialed": "Für {domain} existiert bereits ein Test- oder Monitoring-Konto. Pro Domain ist nur ein kostenloser Test möglich.",
        "trial_closed": "Die kostenlose Testphase ist derzeit nicht verfügbar. Starten Sie das Monitoring direkt mit 80 % Rabatt im ersten Monat: 5,80 € statt 29 €, danach 29 €/Monat, jederzeit kündbar.",
    },
    "trial_back": "← Zurück",
    "trial_spam_hint": "Nach einigen Minuten nichts erhalten? Bitte prüfen Sie den Spam-Ordner. Der Link ist der Schlüssel zum Konto, daher zeigen wir ihn nie im Browser.",
    "dash_trial_plan": "Kostenloser Test (bis zu 10 Domains)",
    "dash_trial_left": "Kostenloser Test: noch {n} Tage. Abonnieren Sie unten, damit die Überwachung lückenlos weiterläuft; Domains und Warnungen bleiben erhalten.",
    "dash_trial_ended": "Ihr kostenloser Test ist beendet und die tägliche Prüfung pausiert. Ihre Domains sind gespeichert: Abonnieren Sie unten, um fortzufahren.",
    "dash_upgrade_title": "Überwachung fortsetzen",
})
TEXTS["de"]["dash_status_names"] = dict(TEXTS["de"].get("dash_status_names", TEXTS["en"]["dash_status_names"]), TRIAL="Kostenloser Test", TRIAL_ENDED="Test beendet")
TEXTS["en"].update({"admin_trials": "Free trials (running)", "admin_trials_ended": "ended without subscribing"})
TEXTS["ar"].update({"admin_trials": "تجارب مجانية جارية", "admin_trials_ended": "انتهت بلا اشتراك"})
TEXTS["de"].update({"admin_trials": "Kostenlose Tests (laufend)", "admin_trials_ended": "ohne Abo beendet"})

# ---------------------------------------------------------------- كل عناوين النطاق (IPv4/IPv6) في صفحة النتيجة
TEXTS["en"].update({"ep_title": "All server addresses", "ep_summary": "{pq} of {total} addresses negotiate post-quantum key exchange",
                    "ep_note": "Each public IP address of the domain is tested separately: CDN edges and load-balanced servers can differ.",
                    "ep_ip": "Address", "ep_failed": "no answer", "ep_mixed": "Servers disagree"})
TEXTS["ar"].update({"ep_title": "كل عناوين الخادم", "ep_summary": "{pq} من {total} عناوين تتفاوض على التبادل المقاوم للكم",
                    "ep_note": "نفحص كل عنوان IP عام للنطاق على حدة: خوادم CDN والخوادم خلف موازن الأحمال قد تختلف.",
                    "ep_ip": "العنوان", "ep_failed": "لا رد", "ep_mixed": "الخوادم غير متسقة"})
TEXTS["de"].update({"ep_title": "Alle Serveradressen", "ep_summary": "{pq} von {total} Adressen handeln quantenresistenten Schlüsselaustausch aus",
                    "ep_note": "Jede öffentliche IP-Adresse der Domain wird einzeln geprüft: CDN-Knoten und Server hinter Load-Balancern können abweichen.",
                    "ep_ip": "Adresse", "ep_failed": "keine Antwort", "ep_mixed": "Server uneinheitlich"})

# ---------------------------------------------------------------- سجل الفحوص في لوحة المراقبة
TEXTS["en"].update({"hist_title": "Check history", "hist_sub": "Every daily and manual check, newest first (kept 400 days). The CSV is dated evidence for your security team or auditor.",
                    "hist_when": "Checked (UTC)", "hist_addresses": "Addresses PQ", "hist_csv": "Download full history (CSV)", "hist_none": "No checks yet. The first one runs with the next daily scan, or press \"Scan all now\"."})
TEXTS["ar"].update({"hist_title": "سجل الفحوص", "hist_sub": "كل فحص يومي أو يدوي، الأحدث أولاً (يُحفظ 400 يوم). ملف CSV دليل مؤرَّخ لفريق الأمن أو المدقق.",
                    "hist_when": "وقت الفحص (UTC)", "hist_addresses": "عناوين مقاومة للكم", "hist_csv": "تنزيل السجل الكامل (CSV)", "hist_none": "لا فحوص بعد. أول فحص مع الفحص اليومي التالي، أو اضغط «افحص الكل الآن»."})
TEXTS["de"].update({"hist_title": "Prüfverlauf", "hist_sub": "Jede tägliche und manuelle Prüfung, neueste zuerst (400 Tage aufbewahrt). Die CSV ist ein datierter Nachweis für Ihr Sicherheitsteam oder Ihre Prüfer.",
                    "hist_when": "Geprüft (UTC)", "hist_addresses": "Adressen PQ", "hist_csv": "Gesamten Verlauf herunterladen (CSV)", "hist_none": "Noch keine Prüfungen. Die erste läuft mit der nächsten täglichen Prüfung, oder klicken Sie auf „Alle jetzt prüfen“."})

# ---------------------------------------------------------------- عنوان ووصف /monitoring في نتائج البحث
TEXTS["en"].update({"mon_seo_title": "Post-quantum TLS monitoring: 80% off first month",
                    "mon_seo_desc": "Daily post-quantum TLS checks of every server of your domains, alerts on changes, audit-ready CSV history. First month 5.80 € (80% off), then 29 €/month."})
TEXTS["ar"].update({"mon_seo_title": "مراقبة TLS لما بعد الكم: خصم 80% على أول شهر",
                    "mon_seo_desc": "راقب نطاقاتك يومياً لاكتشاف تراجع X25519MLKEM768 واختلاف الخوادم وانتهاء الشهادات. تنبيهات وسجل CSV؛ 5.80 € للشهر الأول ثم 29 €/شهر.",})
TEXTS["de"].update({"mon_seo_title": "Post-Quanten-TLS-Monitoring: 80 % Rabatt im 1. Monat", "site_seo_title": "Post-Quanten-TLS: {domain}",
                    "mon_seo_desc": "Tägliche Post-Quanten-TLS-Prüfung jedes Servers Ihrer Domains, Warnung bei Änderungen, prüfbarer CSV-Verlauf. Erster Monat 5,80 € (80 % Rabatt), danach 29 €/Monat."})

# ---------------------------------------------------------------- جرد الأصول في لوحة المراقبة
_AS = {
    "en": {"as_title": "Asset discovery", "as_sub": "Add your company's base domain. We look up every hostname issued a certificate under it (certificate transparency logs) once a week, add the live ones to monitoring, alert you about new assets, and remove auto-added hosts that stay unreachable and disappear, with the reason in your alerts.",
           "as_base": "Base domain", "as_owner": "Ownership", "as_last": "Last discovery (UTC)", "as_found": "Found",
           "as_verified_by": {"email": "your email domain", "dns": "DNS record"}, "as_unverified": "not verified",
           "as_running": "running…", "as_live": "live", "as_auto": "auto", "as_auto_title": "Added by asset discovery",
           "as_discover": "Discover now", "as_verify": "Check DNS record", "as_add": "Add base domain",
           "as_add_label": "Base domain (you can add {n} more on this plan)",
           "as_txt_help": "Your email is not on this domain, so prove ownership with this DNS TXT record, then press \"Check DNS record\":"},
    "ar": {"as_title": "اكتشاف الأصول", "as_sub": "أضف النطاق الأساسي لشركتك. نبحث أسبوعياً عن كل اسم صدرت له شهادة تحته (سجلات شفافية الشهادات)، ونضيف الأسماء الحية للمراقبة، وننبهك بالأصول الجديدة، ونسحب ما أضفناه تلقائياً إن توقف واختفى، مع ذكر السبب في التنبيهات.",
           "as_base": "النطاق الأساسي", "as_owner": "الملكية", "as_last": "آخر كشف (UTC)", "as_found": "النتيجة",
           "as_verified_by": {"email": "نطاق بريدك", "dns": "سجل DNS"}, "as_unverified": "غير موثّقة",
           "as_running": "جارٍ…", "as_live": "حي", "as_auto": "تلقائي", "as_auto_title": "أضافه اكتشاف الأصول",
           "as_discover": "اكشف الآن", "as_verify": "تحقق من سجل DNS", "as_add": "أضف نطاقاً أساسياً",
           "as_add_label": "النطاق الأساسي (يمكنك إضافة {n} في هذه الخطة)",
           "as_txt_help": "بريدك ليس على هذا النطاق، فأثبت الملكية بسجل DNS TXT التالي ثم اضغط «تحقق من سجل DNS»:"},
}
_AS["de"] = dict(_AS["en"], as_title="Asset-Erkennung", as_discover="Jetzt erkennen", as_add="Basisdomain hinzufügen")
_AS_NOTICES = {
    "en": {"seed_added": "Base domain added.", "seed_limit": "Your plan's base-domain limit is reached.", "seed_verified": "Ownership confirmed.",
           "seed_dns_missing": "The TXT record was not found yet. DNS changes can take a few minutes; try again.",
           "seed_unverified": "Confirm ownership first.", "seed_wait": "Discovery for this domain ran recently; you can run it again after 6 hours.",
           "seed_started": "Discovery started. New hosts appear here within a few minutes.", "seed_removed": "Base domain removed (its monitored hosts stay)."},
    "ar": {"seed_added": "أُضيف النطاق الأساسي.", "seed_limit": "اكتمل حد النطاقات الأساسية في خطتك.", "seed_verified": "تأكدت الملكية.",
           "seed_dns_missing": "لم يُعثر على سجل TXT بعد. قد يستغرق تحديث DNS دقائق؛ حاول مجدداً.",
           "seed_unverified": "أكّد الملكية أولاً.", "seed_wait": "جرى كشف هذا النطاق مؤخراً؛ يمكنك تكراره بعد 6 ساعات.",
           "seed_started": "بدأ الكشف. تظهر الأسماء الجديدة هنا خلال دقائق.", "seed_removed": "حُذف النطاق الأساسي (تبقى أسماؤه المراقبة)."},
}
for _l in ("en", "ar", "de"):
    TEXTS[_l].update(_AS[_l])
    if "dash_notices" in TEXTS[_l]:
        TEXTS[_l]["dash_notices"] = dict(TEXTS[_l]["dash_notices"], **_AS_NOTICES.get(_l, _AS_NOTICES["en"]))

# ---------------------------------------------------------------- مزايا المراقبة: الإضافات الجديدة في قائمة /monitoring
TEXTS["en"]["mon_features"] = list(TEXTS["en"]["mon_features"]) + [
    "Asset discovery: add your base domain and we find and monitor its live hostnames weekly, with new-asset alerts",
    "Every server address (IPv4/IPv6) checked, with an alert when servers disagree",
    "Dated history of every check, exportable as CSV for audits"]
TEXTS["ar"]["mon_features"] = list(TEXTS["ar"]["mon_features"]) + [
    "اكتشاف الأصول: أضف نطاقك الأساسي فنكتشف أسماءه الحية أسبوعياً ونراقبها، مع تنبيه عند ظهور أصل جديد",
    "فحص كل عناوين الخادم (IPv4/IPv6) وتنبيه عند اختلافها",
    "سجل مؤرَّخ لكل فحص، قابل للتصدير CSV للتدقيق"]
if "mon_features" in TEXTS["de"]:
    TEXTS["de"]["mon_features"] = list(TEXTS["de"]["mon_features"]) + [
        "Asset-Erkennung: Basisdomain hinzufügen, wir finden und überwachen ihre aktiven Hostnamen wöchentlich, mit Warnung bei neuen Assets",
        "Jede Serveradresse (IPv4/IPv6) geprüft, mit Warnung bei uneinheitlichen Servern",
        "Datierter Verlauf jeder Prüfung, als CSV für Audits exportierbar"]

# ---------------------------------------------------------------- بطاقة المراقبة المجانية أعلى نتيجة غير محمية
TEXTS["en"].update({"scan_trial_title": "Monitor {domain} daily — 80% off first month",
                    "scan_trial_sub": "Get a daily TLS re-check, an email when its status changes, and confirmation after a fix. Monitor up to 10 domains from 5.80 € for the first month (80% off), then 29 €/month; cancel any time."})
TEXTS["ar"].update({"scan_trial_title": "راقب {domain} يومياً — خصم 80% على أول شهر",
                    "scan_trial_sub": "إعادة فحص TLS يومياً، وتنبيه بالبريد عند تغيّر الحالة، وتأكيد بعد الإصلاح. راقب حتى 10 نطاقات بدءاً من 5.80 € لأول شهر (خصم 80%)، ثم 29 €/شهر؛ إلغاء في أي وقت."})
TEXTS["de"].update({"scan_trial_title": "{domain} täglich überwachen — 80 % Rabatt im 1. Monat",
                    "scan_trial_sub": "Tägliche TLS-Prüfung, eine E-Mail bei Statusänderungen und eine Bestätigung nach der Korrektur. Bis zu 10 Domains ab 5,80 € im ersten Monat (80 % Rabatt), danach 29 €/Monat; jederzeit kündbar."})

# ---------------------------------------------------------------- 2026-11-14 / 2026-12-05: monitoring conversion copy
TEXTS["en"].update({
    "trial_cta_title": "Monitor your company's domains — 14-day free trial, no card",
    "trial_cta_sub": "We re-check your domain and its subdomains every day and email you the moment post-quantum key exchange drops or a certificate nears expiry. First month 5.80 € instead of 29 €, then from {price}/month; cancel any time.",
    "trial_cta_domain": "Company domain (optional with a work email)",
    "trial_cta_fine": "Cancel any time from your dashboard or PayPal.",
    "trial_after": "Plans from",
    "trial_states_need_domain": "We could not take a company domain from \"{email}\". Please enter your company domain (for example company.com).",
    "scan_trial_title_a": "Keep {domain} at grade A — 80% off first month",
    "scan_trial_sub_a": "An A today can silently drop tomorrow: a CDN setting, an OpenSSL or load-balancer update can switch key exchange back to classical without anyone noticing. Subdomains such as api., mail. or auth. often bypass the CDN and were not part of this check. Daily monitoring re-checks them all and emails you on any regression.",
    "home_h1": "Scan your company's domain",
    "home_hndl": "Attackers can record encrypted traffic today and decrypt it once quantum computers arrive (harvest now, decrypt later). Check whether your domain already uses quantum-safe key exchange.",
    "home_target": "Built for mid-size companies and agencies in the EU, DACH and the Arab world that need daily NIS2/DORA evidence.",
    "sample_excerpt_title": "This is an excerpt",
    "sample_excerpt_body": "The full report adds every finding with its explanation, the exact configuration for nginx, Apache, Caddy, HAProxy and Cloudflare, and the complete certificate and connection details.",
})
TEXTS["ar"].update({
    "trial_cta_title": "راقب نطاقات شركتك — تجربة مجانية 14 يوماً بلا بطاقة",
    "trial_cta_sub": "نعيد فحص نطاقك ونطاقاته الفرعية كل يوم، ونراسلك فور سقوط تبادل المفاتيح المقاوم للكم أو اقتراب انتهاء شهادة. أول شهر بـ 5.80 € بدل 29 €، بعدها من {price} شهريًا؛ إلغاء في أي وقت.",
    "trial_cta_domain": "نطاق الشركة (اختياري مع بريد العمل)",
    "trial_cta_fine": "إلغاء في أي وقت من لوحتك أو عبر PayPal.",
    "trial_after": "الخطط ابتداءً من",
    "trial_states_need_domain": "لم نستطع معرفة نطاق الشركة من «{email}». اكتب نطاق شركتك (مثل company.com).",
    "scan_trial_title_a": "حافظ على درجة A لـ {domain} — خصم 80% على أول شهر",
    "scan_trial_sub_a": "درجة A اليوم قد تسقط غدًا دون أن يلاحظ أحد: إعداد في CDN أو تحديث لـ OpenSSL أو لموزّع الأحمال قد يعيد تبادل المفاتيح إلى التقليدي. والنطاقات الفرعية مثل api. وmail. وauth. كثيرًا ما تتجاوز الـ CDN ولم يشملها هذا الفحص. المراقبة اليومية تعيد فحصها كلها وتراسلك عند أي تراجع.",
    "home_h1": "افحص نطاق شركتك",
    "home_hndl": "يستطيع المهاجمون تسجيل الاتصالات المشفّرة اليوم وفكّها حين تتوفر الحواسيب الكمومية («اجمع الآن، فكّ لاحقًا»). تحقّق هل يستخدم نطاقك تبادل مفاتيح مقاومًا للكم.",
    "home_target": "مصمَّم للشركات والوكالات المتوسطة في الاتحاد الأوروبي ومنطقة DACH والعالم العربي التي تحتاج دليلًا يوميًا لمتطلبات NIS2 وDORA.",
    "sample_excerpt_title": "هذا مقتطف",
    "sample_excerpt_body": "التقرير الكامل يضيف كل نتيجة مع شرحها، والإعداد الدقيق لـ nginx وApache وCaddy وHAProxy وCloudflare، وكل تفاصيل الشهادة والاتصال.",
})
TEXTS["de"].update({
    "trial_cta_title": "Domains Ihres Unternehmens überwachen — 14 Tage gratis, ohne Karte",
    "trial_cta_sub": "Wir prüfen Ihre Domain und ihre Subdomains täglich und mailen Ihnen sofort, wenn der Post-Quanten-Schlüsselaustausch wegfällt oder ein Zertifikat bald abläuft. Erster Monat 5,80 € statt 29 €, danach ab {price}/Monat; jederzeit kündbar.",
    "trial_cta_domain": "Unternehmensdomain (optional bei geschäftlicher E-Mail)",
    "trial_cta_fine": "Jederzeit im Dashboard oder in PayPal kündbar.",
    "trial_after": "Pläne ab",
    "trial_states_need_domain": "Aus „{email}“ konnten wir keine Unternehmensdomain ableiten. Bitte geben Sie Ihre Unternehmensdomain ein (z. B. firma.at).",
    "scan_trial_title_a": "{domain} auf Note A halten — 80 % Rabatt im 1. Monat",
    "scan_trial_sub_a": "Ein A heute kann morgen unbemerkt verschwinden: eine CDN-Einstellung, ein OpenSSL- oder Load-Balancer-Update schaltet den Schlüsselaustausch zurück auf klassisch. Subdomains wie api., mail. oder auth. umgehen oft das CDN und waren nicht Teil dieser Prüfung. Die tägliche Überwachung prüft alle und meldet jeden Rückschritt.",
    "home_h1": "Prüfen Sie die Domain Ihres Unternehmens",
    "home_hndl": "Angreifer können verschlüsselten Verkehr heute aufzeichnen und entschlüsseln, sobald Quantencomputer verfügbar sind (Harvest now, decrypt later). Prüfen Sie, ob Ihre Domain bereits quantensicheren Schlüsselaustausch nutzt.",
    "home_target": "Für mittelständische Unternehmen und Agenturen in der EU, im DACH-Raum und in der arabischen Welt, die täglich Nachweise für NIS2 und DORA brauchen.",
    "sample_excerpt_title": "Dies ist ein Auszug",
    "sample_excerpt_body": "Der vollständige Bericht enthält jeden Befund mit Erklärung, die genaue Konfiguration für nginx, Apache, Caddy, HAProxy und Cloudflare sowie alle Zertifikats- und Verbindungsdetails.",
})
# 2026-11-14 trial funnel: personal addresses are welcome (the company domain is then asked for), clearer labels.
TEXTS["en"].update({
    "trial_email_label": "Email, work or personal (the dashboard link is sent here)",
    "trial_cta_domain": "Domain to monitor (optional with a work email, needed with a personal one)",
    "trial_states_need_domain": "\"{email}\" is a personal mailbox, which is fine. Please also enter the domain to monitor (for example company.com).",
})
TEXTS["ar"].update({
    "trial_email_label": "بريدك، للعمل أو الشخصي (يصل إليه رابط لوحة التحكم)",
    "trial_cta_domain": "النطاق المراد مراقبته (اختياري مع بريد العمل، ومطلوب مع البريد الشخصي)",
    "trial_states_need_domain": "«{email}» بريد شخصي ولا مشكلة في ذلك. اكتب أيضاً النطاق المراد مراقبته (مثل company.com).",
})
TEXTS["de"].update({
    "trial_email_label": "E-Mail, geschäftlich oder privat (dorthin senden wir den Dashboard-Link)",
    "trial_cta_domain": "Zu überwachende Domain (optional bei geschäftlicher E-Mail, nötig bei privater)",
    "trial_states_need_domain": "„{email}“ ist eine private Adresse, das ist in Ordnung. Bitte geben Sie zusätzlich die zu überwachende Domain ein (z. B. firma.at).",
})
for _lang in ("en", "ar", "de"):
    TEXTS[_lang]["trial_states"] = dict(TEXTS[_lang]["trial_states"], need_domain=TEXTS[_lang]["trial_states_need_domain"])

# Free result extras (2026-11-14): why PQ failed + stack fix line, common subdomains.
TEXTS["en"].update({
    "ins_why_title": "Why this connection is not post-quantum",
    "ins_why_free": "This connection does not negotiate post-quantum key exchange. The exact cause and the step-by-step fix for your server are in monitoring and the full report.",
    "ins_hosts_sub_free": "Method: DNS first, then one TLS handshake on port 443 only for names that exist.",
    "ins_reasons": {
        "tls12": "The server negotiated TLS 1.2. Hybrid post-quantum key exchange (X25519MLKEM768) exists only in TLS 1.3, so TLS 1.3 has to be enabled first.",
        "pq_hello_rejected": "The server speaks TLS 1.3 but rejected or dropped our ClientHello that offered X25519MLKEM768 (the larger hello). A firewall, load balancer or old TLS library in front of it usually causes this.",
        "hrr_classical": "We offered X25519MLKEM768 and the server answered with a HelloRetryRequest for a classical group, so it does not have the hybrid group enabled.",
        "classical_group": "The server speaks TLS 1.3 but chose the classical group {group} although we offered X25519MLKEM768. Typical causes: the TLS library is older than OpenSSL 3.5, or an explicit curve/group list in the config leaves the hybrid group out.",
        "undetermined": "We could not observe the key exchange, so we cannot name the cause. Retry the scan or check the server with the command below.",
    },
    "ins_fix_title": "The line that fixes it",
    "ins_detected": "Detected from the outside: {name} (Server header «{server}»).",
    "ins_pick": "Pick the software that terminates TLS for this domain:",
    "ins_no_line": "No configuration line needed:",
    "ins_requires": "Requires",
    "ins_guide": "Full step-by-step guide",
    "ins_all": "All servers and versions: config generator",
    "ins_hosts_title": "Your other public hostnames",
    "ins_hosts_sub": "We also checked {names} under {base}: DNS first, then one TLS handshake on port 443 only for names that exist.",
    "ins_running": "Checking www, api, mail, auth and login…",
    "ins_st": {"pq": "post-quantum", "not_pq": "classical only", "unknown": "no TLS answer on 443", "none": "no DNS record"},
    "ins_alert_a": "{domain} has grade A, but {hosts} still negotiate classical key exchange only.",
    "ins_alert": "{hosts} also negotiate classical key exchange only.",
    "ins_all_ok": "Every checked hostname that exists negotiates post-quantum key exchange.",
    "ins_nothing": "None of these names exist in DNS.",
    "ins_failed": "The check failed. Reload the page to retry.",
    "ins_teaser": "{not_pq} of {total} common hosts have no post-quantum key exchange ({responding} responded).",
    "ins_teaser_clean": "We checked {total} common hostnames on your domain; {responding} are reachable — monitoring tracks all of them.",
    "ins_teaser_clean_one": "We checked {total} common hostnames on your domain; {responding} is reachable — monitoring tracks all of them.",
    "ins_teaser_none": "We checked {total} common hostnames on your domain; none is reachable — monitoring tracks all of them.",
    "ins_teaser_more": "See them with monitoring →",
})
TEXTS["ar"].update({
    "ins_why_title": "لماذا لم يكن هذا الاتصال مقاوماً للحوسبة الكمومية",
    "ins_why_free": "هذا الاتصال لا يستخدم تبادل مفاتيح مقاوماً للكم. السبب الدقيق وخطوات الإصلاح لخادمك خطوةً بخطوة موجودة في المراقبة والتقرير الكامل.",
    "ins_hosts_sub_free": "الطريقة: DNS أولاً، ثم مصافحة TLS واحدة على المنفذ 443 للأسماء الموجودة فقط.",
    "ins_reasons": {
        "tls12": "تفاوض الخادم على TLS 1.2. تبادل المفاتيح الهجين (X25519MLKEM768) موجود في TLS 1.3 فقط، لذا يجب تفعيل TLS 1.3 أولاً.",
        "pq_hello_rejected": "الخادم يدعم TLS 1.3 لكنه رفض أو أسقط رسالة ClientHello التي عرضت X25519MLKEM768 (الرسالة الأكبر حجماً). السبب عادةً جدار حماية أو موازن حمل أو مكتبة TLS قديمة أمامه.",
        "hrr_classical": "عرضنا X25519MLKEM768 فطلب الخادم إعادة المحاولة (HelloRetryRequest) بمجموعة كلاسيكية، أي أن المجموعة الهجينة غير مفعّلة عنده.",
        "classical_group": "الخادم يدعم TLS 1.3 لكنه اختار المجموعة الكلاسيكية {group} رغم أننا عرضنا X25519MLKEM768. الأسباب المعتادة: مكتبة TLS أقدم من OpenSSL 3.5، أو قائمة منحنيات/مجموعات صريحة في الإعدادات لا تتضمن المجموعة الهجينة.",
        "undetermined": "لم نستطع رصد تبادل المفاتيح، لذا لا نستطيع تحديد السبب. أعد الفحص أو تحقق من الخادم بالأمر أدناه.",
    },
    "ins_fix_title": "السطر الذي يصلح المشكلة",
    "ins_detected": "اكتشفنا من الخارج: {name} (ترويسة Server «{server}»).",
    "ins_pick": "اختر البرنامج الذي ينهي اتصال TLS لهذا النطاق:",
    "ins_no_line": "لا حاجة لسطر إعدادات:",
    "ins_requires": "يتطلب",
    "ins_guide": "الدليل الكامل خطوة بخطوة",
    "ins_all": "كل الخوادم والإصدارات: مولّد الإعدادات",
    "ins_hosts_title": "أسماء نطاقك العامة الأخرى",
    "ins_hosts_sub": "فحصنا أيضاً {names} تحت {base}: DNS أولاً، ثم مصافحة TLS واحدة على المنفذ 443 للأسماء الموجودة فقط.",
    "ins_running": "نفحص www وapi وmail وauth وlogin…",
    "ins_st": {"pq": "مقاوم للكم", "not_pq": "كلاسيكي فقط", "unknown": "لا رد TLS على 443", "none": "لا سجل DNS"},
    "ins_alert_a": "{domain} حصل على الدرجة A، لكن {hosts} ما زال يتفاوض على تبادل مفاتيح كلاسيكي فقط.",
    "ins_alert": "{hosts} يتفاوض أيضاً على تبادل مفاتيح كلاسيكي فقط.",
    "ins_all_ok": "كل الأسماء الموجودة التي فحصناها تتفاوض على تبادل مفاتيح مقاوم للكم.",
    "ins_nothing": "لا يوجد أي من هذه الأسماء في DNS.",
    "ins_failed": "تعذّر الفحص. أعد تحميل الصفحة للمحاولة مجدداً.",
    "ins_teaser": "{not_pq} من أصل {total} مضيفاً شائعاً بلا تبادل مفاتيح ما بعد كمومي ({responding} يرد على الاتصال).",
    "ins_teaser_clean": "فحصنا {total} من أسماء المضيفين الشائعة على نطاقك، ويستجيب منها {responding} — والمراقبة تتابعها كلها.",
    "ins_teaser_clean_one": "فحصنا {total} من أسماء المضيفين الشائعة على نطاقك، ويستجيب منها اسم واحد فقط — والمراقبة تتابعها كلها.",
    "ins_teaser_none": "فحصنا {total} من أسماء المضيفين الشائعة على نطاقك ولا يستجيب أي منها — والمراقبة تتابعها كلها.",
    "ins_teaser_more": "اعرضها مع المراقبة ←",
})
TEXTS["de"].update({
    "ins_why_title": "Warum diese Verbindung nicht Post-Quantum ist",
    "ins_why_free": "Diese Verbindung handelt keinen Post-Quanten-Schlüsselaustausch aus. Die genaue Ursache und die Schritt-für-Schritt-Anleitung für Ihren Server stehen im Monitoring und im vollständigen Bericht.",
    "ins_hosts_sub_free": "Methode: zuerst DNS, dann ein TLS-Handshake auf Port 443 nur für existierende Namen.",
    "ins_reasons": {
        "tls12": "Der Server hat TLS 1.2 ausgehandelt. Hybrider Post-Quanten-Schlüsselaustausch (X25519MLKEM768) gibt es nur in TLS 1.3, daher muss zuerst TLS 1.3 aktiviert werden.",
        "pq_hello_rejected": "Der Server spricht TLS 1.3, hat aber unser ClientHello mit X25519MLKEM768 (das größere Hello) abgelehnt oder verworfen. Meist liegt das an einer Firewall, einem Load Balancer oder einer alten TLS-Bibliothek davor.",
        "hrr_classical": "Wir haben X25519MLKEM768 angeboten, der Server antwortete mit einem HelloRetryRequest für eine klassische Gruppe: Die hybride Gruppe ist nicht aktiviert.",
        "classical_group": "Der Server spricht TLS 1.3, wählte aber die klassische Gruppe {group}, obwohl wir X25519MLKEM768 angeboten haben. Typische Ursachen: TLS-Bibliothek älter als OpenSSL 3.5 oder eine explizite Kurven-/Gruppenliste ohne die hybride Gruppe.",
        "undetermined": "Wir konnten den Schlüsselaustausch nicht beobachten und daher keine Ursache nennen. Wiederholen Sie den Scan oder prüfen Sie den Server mit dem Befehl unten.",
    },
    "ins_fix_title": "Die Zeile, die es behebt",
    "ins_detected": "Von außen erkannt: {name} (Server-Header „{server}“).",
    "ins_pick": "Wählen Sie die Software, die TLS für diese Domain terminiert:",
    "ins_no_line": "Keine Konfigurationszeile nötig:",
    "ins_requires": "Voraussetzung",
    "ins_guide": "Vollständige Schritt-für-Schritt-Anleitung",
    "ins_all": "Alle Server und Versionen: Konfigurationsgenerator",
    "ins_hosts_title": "Ihre weiteren öffentlichen Hostnamen",
    "ins_hosts_sub": "Wir haben auch {names} unter {base} geprüft: zuerst DNS, dann ein TLS-Handshake auf Port 443 nur für existierende Namen.",
    "ins_running": "Prüfe www, api, mail, auth und login…",
    "ins_st": {"pq": "Post-Quantum", "not_pq": "nur klassisch", "unknown": "keine TLS-Antwort auf 443", "none": "kein DNS-Eintrag"},
    "ins_alert_a": "{domain} hat Note A, aber {hosts} handeln weiterhin nur klassischen Schlüsselaustausch aus.",
    "ins_alert": "{hosts} handeln ebenfalls nur klassischen Schlüsselaustausch aus.",
    "ins_all_ok": "Alle geprüften existierenden Hostnamen handeln Post-Quanten-Schlüsselaustausch aus.",
    "ins_nothing": "Keiner dieser Namen existiert im DNS.",
    "ins_failed": "Die Prüfung ist fehlgeschlagen. Laden Sie die Seite neu.",
    "ins_teaser": "{not_pq} von {total} üblichen Hosts haben keinen Post-Quanten-Schlüsselaustausch ({responding} erreichbar).",
    "ins_teaser_clean": "Wir haben {total} übliche Hostnamen Ihrer Domain geprüft; {responding} sind erreichbar — das Monitoring verfolgt alle.",
    "ins_teaser_clean_one": "Wir haben {total} übliche Hostnamen Ihrer Domain geprüft; {responding} ist erreichbar — das Monitoring verfolgt alle.",
    "ins_teaser_none": "Wir haben {total} übliche Hostnamen Ihrer Domain geprüft; keiner ist erreichbar — das Monitoring verfolgt alle.",
    "ins_teaser_more": "Mit Monitoring ansehen →",
})

# Evidence PDF in the monitoring dashboard (2026-11-14)
TEXTS["en"].update({
    "evid_title": "NIS2 / DORA evidence (PDF)",
    "evid_sub": "One document for your auditor: monitored domains, the dated check history, regressions and alerts, and certificate expiry dates.",
    "evid_button": "Download evidence PDF",
    "evid_disclaimer": "Technical measurements only, not legal advice.",
})
TEXTS["ar"].update({
    "evid_title": "ملف أدلة NIS2 / DORA (PDF)",
    "evid_sub": "مستند واحد لمدققك: النطاقات المراقَبة، سجل الفحوص المؤرَّخ، التراجعات والتنبيهات، وتواريخ انتهاء الشهادات.",
    "evid_button": "تنزيل ملف الأدلة PDF",
    "evid_disclaimer": "قياسات تقنية فقط، وليست استشارة قانونية.",
})
TEXTS["de"].update({
    "evid_title": "NIS2-/DORA-Nachweis (PDF)",
    "evid_sub": "Ein Dokument für Ihre Prüfer: überwachte Domains, datierte Prüfhistorie, Verschlechterungen und Warnungen sowie Ablaufdaten der Zertifikate.",
    "evid_button": "Nachweis-PDF herunterladen",
    "evid_disclaimer": "Nur technische Messungen, keine Rechtsberatung.",
})

# ---------------------------------------------------------------- access recovery (2026-11-14)
TEXTS["ar"].update({
    "access_title": "تأكيد استرجاع الوصول",
    "access_text": "اضغط الزر لفتح لوحتك برابط جديد. بعد التأكيد يتوقف الرابط القديم عن العمل.",
    "access_button": "افتح لوحتي",
    "pack_recover_title": "فقدت رابط الباقة؟",
    "pack_recover_sub": "اكتب البريد الذي استُعمل في الدفع ونرسل لك رابط استرجاع صالحاً 15 دقيقة. رابطك الحالي يبقى صالحاً حتى تؤكد.",
    "pack_recover_button": "أرسل رابط الاسترجاع",
    "pack_recover_sent": "إن كانت لهذا البريد باقة مدفوعة فسيصله رابط الاسترجاع خلال دقائق.",
})
TEXTS["en"].update({
    "access_title": "Confirm access recovery",
    "access_text": "Press the button to open your dashboard with a new link. After you confirm, the old link stops working.",
    "access_button": "Open my dashboard",
    "pack_recover_title": "Lost your pack link?",
    "pack_recover_sub": "Enter the email used for payment and we'll send a recovery link valid for 15 minutes. Your current link keeps working until you confirm.",
    "pack_recover_button": "Send recovery link",
    "pack_recover_sent": "If this email has a paid pack, the recovery link will arrive within a few minutes.",
})
TEXTS["de"].update({
    "access_title": "Wiederherstellung bestätigen",
    "access_text": "Klicken Sie auf die Schaltfläche, um Ihr Dashboard mit einem neuen Link zu öffnen. Nach der Bestätigung funktioniert der alte Link nicht mehr.",
    "access_button": "Mein Dashboard öffnen",
    "pack_recover_title": "Paket-Link verloren?",
    "pack_recover_sub": "Geben Sie die bei der Zahlung verwendete E-Mail-Adresse ein. Wir senden Ihnen einen Wiederherstellungslink, der 15 Minuten gültig ist. Ihr bisheriger Link bleibt bis zur Bestätigung gültig.",
    "pack_recover_button": "Wiederherstellungslink senden",
    "pack_recover_sent": "Wenn für diese E-Mail-Adresse ein bezahltes Paket besteht, erhalten Sie den Link in wenigen Minuten.",
})
DE_ENDPOINTS |= {"site.recover_access", "site.pack_recovery"}

# Funnel round 4 (2026-11-14): shorter monitoring line, one-click button wording, German on result pages
TEXTS["en"].update({
    "trial_button_nocard": "Start monitoring — 80% off first month",
    "trial_fold_line": "80% off your first month (5.80 € instead of 29 €), cancel any time.",
})
TEXTS["de"].update({
    "trial_button_nocard": "Monitoring starten — 80 % Rabatt im 1. Monat",
    "trial_fold_line": "80 % Rabatt im ersten Monat (5,80 € statt 29 €), jederzeit kündbar.",
})
TEXTS["ar"].update({
    "trial_button_nocard": "ابدأ المراقبة — خصم 80% على أول شهر",
    "trial_fold_line": "خصم 80% على أول شهر (5.80 € بدل 29 €)، إلغاء في أي وقت.",
})
DE_ENDPOINTS |= {"site.scan_page", "site.scan_summary_email"}
# /site/ is only partially translated (nav/labels; titles and tables often stay English).
# Do not advertise ?lang=de there; untranslated German URLs 301 to English.

# Nginx guide next-step CTA (2026-11-14)
TEXTS["en"].update({
    "guide_nginx_next_title": "After you confirm the fix",
    "guide_nginx_next_sub": "Re-scan the domain with the box above. When it negotiates X25519MLKEM768, keep it that way: fail CI if it drops, and monitor it daily (80% off your first month).",
    "guide_nginx_action": "Add the Post-Quantum TLS Check GitHub Action to your CI",
    "guide_nginx_trial_title": "Watch this domain daily — 80% off first month",
    "guide_nginx_trial_sub": "Daily re-checks and an email if post-quantum key exchange drops. 5.80 € for the first month, then 29 €/month; cancel any time.",
})
TEXTS["de"].update({
    "guide_nginx_next_title": "Wenn die Prüfung erfolgreich ist",
    "guide_nginx_next_sub": "Prüfen Sie die Domain oben erneut. Wenn sie X25519MLKEM768 aushandelt, behalten Sie das bei: lassen Sie die CI fehlschlagen, sobald es wegfällt, und überwachen Sie sie täglich (80 % Rabatt im ersten Monat).",
    "guide_nginx_action": "Die GitHub Action „Post-Quantum TLS Check“ in Ihre CI einbinden",
    "guide_nginx_trial_title": "Diese Domain täglich überwachen — 80 % Rabatt im 1. Monat",
    "guide_nginx_trial_sub": "Tägliche Prüfung und eine E-Mail, wenn der Post-Quanten-Schlüsselaustausch wegfällt. 5,80 € im ersten Monat, danach 29 €/Monat; jederzeit kündbar.",
})
TEXTS["ar"].update({
    "guide_nginx_next_title": "بعد أن تتأكد أن الإصلاح نجح",
    "guide_nginx_next_sub": "أعد فحص النطاق من المربع أعلاه. إذا فاوض على X25519MLKEM768، حافظ عليه: اجعل التكامل المستمر يفشل إن سقط، وراقبه يومياً (خصم 80% على أول شهر).",
    "guide_nginx_action": "أضف إجراء GitHub لفحص TLS المقاوم للكم إلى التكامل المستمر",
    "guide_nginx_trial_title": "راقب هذا النطاق يومياً — خصم 80% على أول شهر",
    "guide_nginx_trial_sub": "إعادة فحص يومية، ورسالة إن سقط تبادل المفاتيح المقاوم للكم. 5.80 € لأول شهر، ثم 29 €/شهر؛ إلغاء في أي وقت.",
})


# Conversion offer experiment: factual, grade-aware copy; no urgency or security guarantees.
TEXTS["en"].update({
    "conversion_offer_title_a": "Prove it to your auditor: a dated NIS2/DORA evidence report from your monitoring, whenever you need it.",
    "conversion_offer_title_b": "Track your TLS transition over time.",
    "conversion_offer_title_c": "Follow these findings as you improve TLS.",
    "conversion_offer_title_f": "Review the reported TLS findings.",
    "conversion_offer_title_unknown": "This handshake was inconclusive.",
    "conversion_offer_body_a": "This scan observed post-quantum key exchange today. Server and CDN changes can affect later handshakes; daily checks can alert you when the measured result changes.",
    "conversion_offer_body_b": "This scan observed a B grade. Review the listed findings and use daily checks to track changes across server updates.",
    "conversion_offer_body_c": "This scan observed a C grade. Use the findings and setup guides to plan improvements, then track later handshakes over time.",
    "conversion_offer_body_f": "This scan returned an F grade. Review the listed observations and measurement limits, then use setup guides and later checks to evaluate changes.",
    "conversion_offer_body_unknown": "The probe could not determine the negotiated key exchange. A new measurement may clarify it; monitoring records future observable changes.",
    "conversion_offer_trial": "Daily TLS checks · email change alerts · up to 10 domains · 80% off first month (5.80 € instead of 29 €), cancel any time",
    "conversion_offer_cta": "Start daily monitoring — 80% off first month",
    "conversion_offer_scan": "Scan your own domain",
    "conversion_offer_manage_domain": "Enter a domain you manage; this public result is not proof of ownership. You can replace it below.",
    "site_offer_title": "Are you responsible for {domain}?",
    "site_offer_body": "This public result does not establish who owns or operates the domain. If you manage it, you can monitor its public TLS handshakes daily and receive change alerts.",
    "site_offer_cta": "Monitor a domain you manage",
})
TEXTS["ar"].update({
    "conversion_offer_title_a": "أثبت ذلك لمدقّقك: تقرير أدلة NIS2/DORA مؤرَّخ من المراقبة، جاهز وقت ما تحتاجه.",
    "conversion_offer_title_b": "تابع انتقال TLS مع الوقت.",
    "conversion_offer_title_c": "تابع هذه الملاحظات أثناء تحسين TLS.",
    "conversion_offer_title_f": "راجع ملاحظات TLS المرصودة.",
    "conversion_offer_title_unknown": "لم تحسم المصافحة نتيجة تبادل المفاتيح.",
    "conversion_offer_body_a": "رصد هذا الفحص تبادل مفاتيح مقاومًا للكم اليوم. قد تؤثر تحديثات الخادم أو CDN في المصافحات اللاحقة؛ ويمكن للفحص اليومي تنبيهك عند تغيّر النتيجة المرصودة.",
    "conversion_offer_body_b": "رصد هذا الفحص الدرجة B. راجع الملاحظات واستخدم الفحوص اليومية لمتابعة التغيّر بعد تحديثات الخادم.",
    "conversion_offer_body_c": "رصد هذا الفحص الدرجة C. استخدم الملاحظات وأدلة الإعداد لتخطيط التحسين، ثم تابع المصافحات اللاحقة مع الوقت.",
    "conversion_offer_body_f": "أعطى هذا الفحص الدرجة F. راجع الملاحظات المرصودة وحدود القياس، ثم استخدم أدلة الإعداد والفحوص اللاحقة لتقييم التغييرات.",
    "conversion_offer_body_unknown": "لم يتمكن الفحص من تحديد تبادل المفاتيح المتفاوض عليه. قد يوضحه قياس جديد؛ وتسجّل المراقبة التغيّرات المستقبلية المرصودة.",
    "conversion_offer_trial": "فحص TLS يومي · تنبيهات تغيّر بالبريد · حتى 10 نطاقات · خصم 80% على أول شهر (5.80 € بدل 29 €)، إلغاء في أي وقت",
    "conversion_offer_cta": "ابدأ المراقبة اليومية — خصم 80% على أول شهر",
    "conversion_offer_scan": "افحص نطاقك أنت",
    "conversion_offer_manage_domain": "أدخل نطاقاً تديره؛ فالنتيجة العامة لا تثبت الملكية. يمكنك استبداله أدناه.",
    "site_offer_title": "هل أنت مسؤول عن {domain}؟",
    "site_offer_body": "هذه النتيجة العامة لا تثبت من يملك النطاق أو يديره. إن كنت تديره، يمكنك متابعة مصافحات TLS العامة يومياً وتلقي تنبيهات عند تغيّرها.",
    "site_offer_cta": "راقب نطاقاً تديره",
})
TEXTS["de"].update({
    "conversion_offer_title_a": "Belegen Sie es Ihrem Prüfer: ein datierter NIS2/DORA-Nachweisbericht aus Ihrem Monitoring – jederzeit abrufbar.",
    "conversion_offer_title_b": "Verfolgen Sie Ihre TLS-Umstellung im Zeitverlauf.",
    "conversion_offer_title_c": "Nutzen Sie diese Befunde für TLS-Verbesserungen.",
    "conversion_offer_title_f": "Prüfen Sie die gemeldeten TLS-Befunde.",
    "conversion_offer_title_unknown": "Dieser Handshake war nicht eindeutig.",
    "conversion_offer_body_a": "Der Scan hat heute quantenresistenten Schlüsselaustausch beobachtet. Server- und CDN-Änderungen können spätere Handshakes beeinflussen; tägliche Prüfungen melden Änderungen am Messwert.",
    "conversion_offer_body_b": "Dieser Scan hat Note B ergeben. Prüfen Sie die Befunde und verfolgen Sie Änderungen nach Server-Updates mit täglichen Prüfungen.",
    "conversion_offer_body_c": "Dieser Scan hat Note C ergeben. Nutzen Sie Befunde und Anleitungen für Verbesserungen und verfolgen Sie spätere Handshakes.",
    "conversion_offer_body_f": "Dieser Scan hat Note F ergeben. Prüfen Sie die Befunde und Messgrenzen und bewerten Sie Änderungen mit Anleitungen und späteren Prüfungen.",
    "conversion_offer_body_unknown": "Der Probe konnte den ausgehandelten Schlüsselaustausch nicht bestimmen. Eine neue Messung kann Klarheit schaffen; die Überwachung hält spätere beobachtbare Änderungen fest.",
    "conversion_offer_trial": "Tägliche TLS-Prüfungen · E-Mail bei Änderungen · bis zu 10 Domains · 80 % Rabatt im 1. Monat (5,80 € statt 29 €), jederzeit kündbar",
    "conversion_offer_cta": "Monitoring starten — 80 % Rabatt",
    "conversion_offer_scan": "Eigene Domain prüfen",
    "conversion_offer_manage_domain": "Geben Sie eine von Ihnen verwaltete Domain ein; dieses öffentliche Ergebnis ist kein Eigentumsnachweis. Sie können die Domain unten ändern.",
    "site_offer_title": "Sind Sie für {domain} verantwortlich?",
    "site_offer_body": "Dieses öffentliche Ergebnis belegt nicht, wem die Domain gehört oder wer sie betreibt. Wenn Sie sie verwalten, können Sie öffentliche TLS-Handshakes täglich prüfen und Änderungen melden lassen.",
    "site_offer_cta": "Eine von Ihnen verwaltete Domain überwachen",
})

TEXTS["en"].update({
    "migration_title": "TLS remediation priorities",
    "migration_scope": "Based on the latest external TLS checks for your monitored domains.",
    "migration_clear": "The latest checks found no actions in this list.",
    "migration_empty": "Add a domain to see its remediation priorities after the first check.",
    "migration_actions": {
        "renew": "Check certificate renewal now. Days remaining at last check: {days}.",
        "align": "Review TLS settings across endpoints and verify consistent post-quantum key exchange.",
        "verify": "Obtain a conclusive TLS measurement before choosing a migration action.",
        "migrate": "Check whether the TLS terminator supports hybrid post-quantum key exchange and test it before rollout.",
    },
})
TEXTS["ar"].update({
    "migration_title": "أولويات معالجة TLS",
    "migration_scope": "تستند إلى أحدث قياسات TLS الخارجية لنطاقاتك المراقَبة.",
    "migration_clear": "لم ترصد أحدث القياسات أي حالة تستدعي إجراءً ضمن هذه القائمة.",
    "migration_empty": "أضف نطاقًا لتظهر أولويات معالجته بعد الفحص الأول.",
    "migration_actions": {
        "renew": "راجع تجديد الشهادة الآن. الأيام المتبقية وقت آخر فحص: {days}.",
        "align": "راجع إعدادات TLS عبر نقاط الاتصال وتحقّق من اتساق تبادل المفاتيح ما بعد الكم.",
        "verify": "احصل على قياس TLS حاسم قبل اختيار إجراء للهجرة.",
        "migrate": "تحقّق من دعم نقطة إنهاء TLS لتبادل المفاتيح الهجين ما بعد الكم واختبره قبل التعميم.",
    },
})
TEXTS["de"].update({
    "migration_title": "Prioritäten für TLS-Maßnahmen",
    "migration_scope": "Grundlage sind die jüngsten externen TLS-Messungen Ihrer überwachten Domains.",
    "migration_clear": "Die jüngsten Messungen ergaben keine Maßnahmen in dieser Liste.",
    "migration_empty": "Fügen Sie eine Domain hinzu, um nach der ersten Prüfung Maßnahmen zu sehen.",
    "migration_actions": {
        "renew": "Prüfen Sie jetzt die Zertifikatserneuerung. Verbleibende Tage bei der letzten Prüfung: {days}.",
        "align": "Prüfen Sie die TLS-Einstellungen aller Endpunkte auf einheitlichen Post-Quanten-Schlüsselaustausch.",
        "verify": "Ermitteln Sie vor der Wahl einer Migrationsmaßnahme ein eindeutiges TLS-Messergebnis.",
        "migrate": "Prüfen Sie, ob der TLS-Endpunkt hybriden Post-Quanten-Schlüsselaustausch unterstützt, und testen Sie ihn vor der Einführung.",
    },
})

TEXTS["en"].update({
    "migration_verified": "Improvements verified on the latest recheck",
    "migration_before": "Previous check",
    "migration_after": "Latest check",
    "migration_outcomes": {
        "renew": "Measured certificate validity is now above the renewal warning threshold.",
        "align": "All measured endpoints now negotiate post-quantum key exchange.",
        "migrate": "Post-quantum key exchange was observed across the measured endpoints.",
    },
})
TEXTS["ar"].update({
    "migration_verified": "تحسّن مؤكّد في أحدث إعادة فحص",
    "migration_before": "الفحص السابق",
    "migration_after": "أحدث فحص",
    "migration_outcomes": {
        "renew": "أصبحت مدة صلاحية الشهادة المقاسة تتجاوز حد تنبيه التجديد.",
        "align": "تفاوضت جميع نقاط الاتصال المقاسة على تبادل مفاتيح ما بعد الكم.",
        "migrate": "رُصد تبادل مفاتيح ما بعد الكم عبر نقاط الاتصال المقاسة.",
    },
})
TEXTS["de"].update({
    "migration_verified": "Bei der letzten Nachprüfung bestätigte Verbesserungen",
    "migration_before": "Vorherige Prüfung",
    "migration_after": "Letzte Prüfung",
    "migration_outcomes": {
        "renew": "Die gemessene Zertifikatsgültigkeit liegt nun über der Warnschwelle.",
        "align": "Alle gemessenen Endpunkte handeln nun Post-Quanten-Schlüsselaustausch aus.",
        "migrate": "Post-Quanten-Schlüsselaustausch wurde an allen gemessenen Endpunkten beobachtet.",
    },
})

# ---------------------------------------------------------------- رأي مستخدم التجربة (لوحة المراقبة)
_FB = {
    "en": {"fb_title": "How is the trial going?",
           "fb_sub": "Two quick answers help us a lot. They go straight to the team, so this works even if our emails don't reach you.",
           "fb_liked_q": "Is the monitoring useful to you?", "fb_liked": {"yes": "Yes", "partly": "Partly", "no": "No"},
           "fb_subscribe_q": "Would you like to subscribe after the trial?",
           "fb_subscribe": {"yes": "Yes", "maybe": "Maybe", "no": "No"},
           "fb_note": "What is missing or should change? (optional; add a contact if you want a reply)",
           "fb_send": "Send feedback", "fb_received": "Thanks, we received your feedback. You can send more anytime."},
    "ar": {"fb_title": "كيف تجدون التجربة؟",
           "fb_sub": "إجابتان سريعتان تفيداننا كثيراً، وتصلان مباشرة إلى الفريق حتى لو لم تصلكم رسائلنا بالبريد.",
           "fb_liked_q": "هل أفادتكم المراقبة؟", "fb_liked": {"yes": "نعم", "partly": "إلى حد ما", "no": "لا"},
           "fb_subscribe_q": "هل ترغبون بالاشتراك بعد التجربة؟",
           "fb_subscribe": {"yes": "نعم", "maybe": "ربما", "no": "لا"},
           "fb_note": "ما الذي ينقص أو يحتاج تغييراً؟ (اختياري؛ اكتبوا وسيلة تواصل إن أردتم رداً)",
           "fb_send": "أرسل الرأي", "fb_received": "شكراً، وصلنا رأيكم. يمكنكم الإرسال مجدداً في أي وقت."},
    "de": {"fb_title": "Wie läuft der Test?",
           "fb_sub": "Zwei kurze Antworten helfen uns sehr. Sie gehen direkt an das Team, auch wenn unsere E-Mails Sie nicht erreichen.",
           "fb_liked_q": "Ist die Überwachung für Sie nützlich?", "fb_liked": {"yes": "Ja", "partly": "Teilweise", "no": "Nein"},
           "fb_subscribe_q": "Möchten Sie nach dem Test abonnieren?",
           "fb_subscribe": {"yes": "Ja", "maybe": "Vielleicht", "no": "Nein"},
           "fb_note": "Was fehlt oder sollte sich ändern? (optional; Kontakt angeben, wenn Sie eine Antwort möchten)",
           "fb_send": "Feedback senden", "fb_received": "Danke, Ihr Feedback ist angekommen. Sie können jederzeit mehr senden."},
}
_FB_NOTICES = {
    "en": {"feedback_thanks": "Thank you! Your feedback reached the team.", "feedback_invalid": "Please answer both questions.",
           "feedback_limit": "Thanks, we already have your feedback for today."},
    "ar": {"feedback_thanks": "شكراً لكم! وصل رأيكم إلى الفريق.", "feedback_invalid": "يرجى الإجابة عن السؤالين.",
           "feedback_limit": "شكراً، وصلنا رأيكم لهذا اليوم."},
    "de": {"feedback_thanks": "Danke! Ihr Feedback ist beim Team angekommen.", "feedback_invalid": "Bitte beantworten Sie beide Fragen.",
           "feedback_limit": "Danke, Ihr Feedback für heute liegt uns bereits vor."},
}
for _l in ("en", "ar", "de"):
    TEXTS[_l].update(_FB[_l])
    if "dash_notices" in TEXTS[_l]:
        TEXTS[_l]["dash_notices"] = dict(TEXTS[_l]["dash_notices"], **_FB_NOTICES[_l])

# Quantum exposure score + CBOM (qrisk.py, 2026-11-21). Factual: an external observation, not a compliance rating.
_QES = {
    "en": {
        "qes_title": "What raises your quantum exposure",
        "qes_scale": "0 = nothing exposed in what we observed, 100 = fully exposed. Higher is worse. Each point is listed below.",
        "qes_bands": {"low": "Low exposure", "moderate": "Moderate exposure", "high": "High exposure"},
        "qes_items": {
            "kx_tls12": "TLS {version} only: no post-quantum key exchange is possible, so recorded traffic can be decrypted later (harvest now, decrypt later).",
            "kx_classical": "Key exchange {group} is classical: traffic recorded today could be decrypted by a future quantum computer (harvest now, decrypt later).",
            "endpoints_mixed": "Only {pq} of {total} addresses negotiated post-quantum key exchange; visitors routed to the others are exposed.",
            "hosts_classical": "Common subdomains still classical: {hosts}.",
            "cert_classical": "Certificate signature {algorithm} is classical. This is true for the whole web today (no post-quantum certificates in public PKI yet); no action needed now.",
        },
        "qes_none": "Nothing exposed in what we observed.",
        "qes_hosts_pending": "Checking www/api/mail/auth/login … any that is classical is added to the list below.",
        "qes_undetermined": "Undetermined: the server's answer did not let us determine the key exchange, so we list nothing rather than guess.",
        "qes_cta": "Full report: step-by-step fix plan + machine-readable CBOM (CycloneDX 1.6)",
        "qes_disclaimer": "Observed only from this scan (one location, port 443). An external observation, not a compliance certificate or a complete security assessment.",
        "qes_cbom_download": "Download CBOM (CycloneDX 1.6 JSON)",
        "qes_cbom_sub": "Cryptographic bill of materials for the observed public TLS endpoint: protocol, key exchange, cipher, certificate key and signature, with NIST quantum security levels. Import it into Dependency-Track or any CycloneDX tool.",
    },
    "ar": {
        "qes_title": "ما يرفع تعرّضك الكمّي",
        "qes_scale": "0 = لا تعرّض فيما رصدناه، 100 = تعرّض كامل. الأعلى أسوأ. كل نقطة مذكورة أدناه.",
        "qes_bands": {"low": "تعرّض منخفض", "moderate": "تعرّض متوسط", "high": "تعرّض مرتفع"},
        "qes_items": {
            "kx_tls12": "يعمل الخادم بـ TLS {version} فقط: لا يمكن تبادل مفاتيح ما بعد كمّي، فالحركة المسجَّلة اليوم قابلة لفكّ تشفيرها لاحقاً (احصد الآن، فكّ لاحقاً).",
            "kx_classical": "تبادل المفاتيح {group} كلاسيكي: الحركة المسجَّلة اليوم قد يفكّها حاسوب كمّي مستقبلاً (احصد الآن، فكّ لاحقاً).",
            "endpoints_mixed": "فقط {pq} من {total} عناوين تفاوضت على تبادل مفاتيح ما بعد كمّي؛ الزوار الذين يصلون للبقية مكشوفون.",
            "hosts_classical": "نطاقات فرعية شائعة ما زالت كلاسيكية: {hosts}.",
            "cert_classical": "توقيع الشهادة {algorithm} كلاسيكي. هذا حال الويب كله اليوم (لا توجد شهادات ما بعد كمّية في البنية العامة بعد)؛ لا إجراء مطلوب الآن.",
        },
        "qes_none": "لا تعرّض فيما رصدناه.",
        "qes_hosts_pending": "جارٍ فحص www/api/mail/auth/login … أي واحد كلاسيكي يُضاف إلى القائمة أدناه.",
        "qes_undetermined": "غير محدَّد: ردّ الخادم لم يسمح بتحديد تبادل المفاتيح، فلا نُدرج شيئاً بدل التخمين.",
        "qes_cta": "التقرير الكامل: خطة إصلاح خطوة بخطوة + ملف CBOM قابل للقراءة آلياً (CycloneDX 1.6)",
        "qes_disclaimer": "مرصودة من هذا الفحص فقط (موقع واحد، المنفذ 443). ملاحظة خارجية، وليست شهادة امتثال ولا تقييماً أمنياً شاملاً.",
        "qes_cbom_download": "تنزيل CBOM (CycloneDX 1.6 JSON)",
        "qes_cbom_sub": "جرد المواد التشفيرية لنقطة TLS العامة المرصودة: البروتوكول، تبادل المفاتيح، التشفير، مفتاح الشهادة وتوقيعها، مع مستويات الأمان الكمّي حسب NIST. يمكن استيراده في Dependency-Track أو أي أداة CycloneDX.",
    },
    "de": {
        "qes_title": "Was Ihre Quanten-Exposition erhöht",
        "qes_scale": "0 = in unserer Beobachtung nichts exponiert, 100 = vollständig exponiert. Höher ist schlechter. Jeder Punkt ist unten aufgeführt.",
        "qes_bands": {"low": "Geringe Exposition", "moderate": "Mittlere Exposition", "high": "Hohe Exposition"},
        "qes_items": {
            "kx_tls12": "Nur TLS {version}: kein Post-Quanten-Schlüsselaustausch möglich, aufgezeichneter Verkehr kann später entschlüsselt werden (Harvest now, decrypt later).",
            "kx_classical": "Schlüsselaustausch {group} ist klassisch: heute aufgezeichneter Verkehr könnte ein künftiger Quantencomputer entschlüsseln (Harvest now, decrypt later).",
            "endpoints_mixed": "Nur {pq} von {total} Adressen handelten Post-Quanten-Schlüsselaustausch aus; Besucher der übrigen sind exponiert.",
            "hosts_classical": "Übliche Subdomains noch klassisch: {hosts}.",
            "cert_classical": "Zertifikatssignatur {algorithm} ist klassisch. Das gilt heute für das gesamte Web (noch keine Post-Quanten-Zertifikate in der öffentlichen PKI); derzeit kein Handlungsbedarf.",
        },
        "qes_none": "In unserer Beobachtung nichts exponiert.",
        "qes_hosts_pending": "Prüfe www/api/mail/auth/login … jede klassische wird der Liste unten hinzugefügt.",
        "qes_undetermined": "Unbestimmt: Die Antwort des Servers ließ keine Bestimmung des Schlüsselaustauschs zu; wir listen nichts, statt zu raten.",
        "qes_cta": "Vollständiger Bericht: Schritt-für-Schritt-Plan + maschinenlesbare CBOM (CycloneDX 1.6)",
        "qes_disclaimer": "Nur aus diesem Scan beobachtet (ein Standort, Port 443). Eine externe Beobachtung, kein Compliance-Zertifikat und keine vollständige Sicherheitsbewertung.",
        "qes_cbom_download": "CBOM herunterladen (CycloneDX 1.6 JSON)",
        "qes_cbom_sub": "Cryptographic Bill of Materials des beobachteten öffentlichen TLS-Endpunkts: Protokoll, Schlüsselaustausch, Cipher, Zertifikatsschlüssel und -signatur, mit NIST-Quantensicherheitsstufen. Importierbar in Dependency-Track oder jedes CycloneDX-Tool.",
    },
}
for _l in ("en", "ar", "de"):
    TEXTS[_l].update(_QES[_l])

# Report offer right under the exposure score (2026-11-21): the buy box was the last, collapsed card on the result
# page; in 18 days 61 visitors saw a result and 1 clicked buy. Same facts as the buy card, placed where people look.
_QES_OFFER = {
    "en": {"qes_offer_title": "Fix plan for {domain}", "qes_offer_button": "Get the full report", "qes_offer_sample": "See a real sample report",
           "paid_cbom_item": "Machine-readable CBOM (CycloneDX 1.6 JSON) for your security inventory"},
    "ar": {"qes_offer_title": "خطة الإصلاح لـ {domain}", "qes_offer_button": "احصل على التقرير الكامل", "qes_offer_sample": "شاهد نموذج تقرير حقيقي",
           "paid_cbom_item": "ملف CBOM قابل للقراءة آلياً (CycloneDX 1.6 JSON) لجرد الأمن لديك"},
    "de": {"qes_offer_title": "Maßnahmenplan für {domain}", "qes_offer_button": "Vollständigen Bericht holen", "qes_offer_sample": "Echten Beispielbericht ansehen",
           "paid_cbom_item": "Maschinenlesbare CBOM (CycloneDX 1.6 JSON) für Ihr Sicherheitsinventar"},
}
for _l in ("en", "ar", "de"):
    TEXTS[_l].update({k: v for k, v in _QES_OFFER[_l].items() if k != "paid_cbom_item"})
    if "paid_items" in TEXTS[_l] and _QES_OFFER[_l]["paid_cbom_item"] not in TEXTS[_l]["paid_items"]:
        TEXTS[_l]["paid_items"] = list(TEXTS[_l]["paid_items"]) + [_QES_OFFER[_l]["paid_cbom_item"]]

# Trial form sent with an empty email (2026-11-21): name the missing field instead of "does not look right".
_TRIAL_EMAIL_REQUIRED = {
    "en": "Email required: enter your email (work or personal), the activation link is sent there.",
    "ar": "البريد مطلوب: أدخل بريدك الإلكتروني (عمل أو شخصي)، يصل إليه رابط التفعيل.",
    "de": "E-Mail-Adresse fehlt: Geben Sie Ihre E-Mail-Adresse (geschäftlich oder privat) ein, dorthin senden wir den Aktivierungslink.",
}
for _l in ("en", "ar", "de"):
    TEXTS[_l]["trial_email_required"] = _TRIAL_EMAIL_REQUIRED[_l]
    TEXTS[_l]["trial_states"] = dict(TEXTS[_l]["trial_states"], empty_email=_TRIAL_EMAIL_REQUIRED[_l])

# MSP / Ops integrations: optional customer tag, PSA email-to-ticket, Standard Webhooks Ed25519 (2026-11-29).
_MSP_OPS = {
    "en": {
        "dash_customer_col": "Customer",
        "dash_customer_label": "Customer / Tenant tag (optional)",
        "dash_customer_placeholder": "e.g. Acme GmbH",
        "dash_customer_save": "Save",
        "int_title": "PSA Ticketing & Signed Webhooks (MSP / Ops)",
        "int_sub": "Route regressions directly into your PSA ticketing system or automation pipeline. Webhooks follow Standard Webhooks (Ed25519 v2a), verifiable offline via our JWKS without shared secrets.",
        "int_psa_label": "PSA ticket inbox email (optional)",
        "int_psa_hint": "Ticket-worthy alerts (PQ lost, grade drop, cert expiring, unreachable) are emailed individually with deterministic subjects: [QA][HIGH][Customer] host: X25519MLKEM768 lost",
        "int_webhook_label": "Webhook URL (optional, HTTPS only)",
        "int_webhook_hint": "Signed with Ed25519 (webhook-signature: v2a,...) over SHA-256(endpoint_id.webhook-id.webhook-timestamp.body).",
        "int_endpoint_id": "Endpoint ID",
        "int_jwks": "Public JWKS",
        "int_save": "Save integrations",
        "int_test": "Send test webhook",
        "int_paused": "Webhook paused automatically after repeated delivery failures. Fix the endpoint and click Save to re-enable.",
        "int_recent": "Recent webhook deliveries",
    },
    "de": {
        "dash_customer_col": "Kunde",
        "dash_customer_label": "Kunde / Mandant (optional)",
        "dash_customer_placeholder": "z. B. Musterkunde GmbH",
        "dash_customer_save": "Speichern",
        "int_title": "PSA-Tickets & signierte Webhooks (MSP / Ops)",
        "int_sub": "Leiten Sie Rückschritte direkt in Ihr PSA-Ticketsystem oder Ihre Automatisierung weiter. Webhooks folgen Standard Webhooks (Ed25519 v2a) und sind offline über unser JWKS ohne geteilte Geheimnisse prüfbar.",
        "int_psa_label": "PSA-Ticket-E-Mail-Adresse (optional)",
        "int_psa_hint": "Ticket-relevante Warnungen (PQ verloren, Notenabfall, Zertifikat läuft ab, nicht erreichbar) werden einzeln mit festem Betreff gesendet: [QA][HIGH][Kunde] host: X25519MLKEM768 lost",
        "int_webhook_label": "Webhook-URL (optional, nur HTTPS)",
        "int_webhook_hint": "Signiert mit Ed25519 (webhook-signature: v2a,...) über SHA-256(endpoint_id.webhook-id.webhook-timestamp.body).",
        "int_endpoint_id": "Endpoint-ID",
        "int_jwks": "Öffentliches JWKS",
        "int_save": "Integrationen speichern",
        "int_test": "Test-Webhook senden",
        "int_paused": "Webhook nach wiederholten Zustellfehlern automatisch pausiert. Endpunkt prüfen und erneut speichern zum Reaktivieren.",
        "int_recent": "Letzte Webhook-Zustellungen",
    },
    "ar": {
        "dash_customer_col": "العميل",
        "dash_customer_label": "اسم العميل / المستأجر (اختياري)",
        "dash_customer_placeholder": "مثال: Acme GmbH",
        "dash_customer_save": "حفظ",
        "int_title": "تذاكر PSA وWebhooks موقّعة (MSP / Ops)",
        "int_sub": "وجّه تنبيهات التراجع مباشرة إلى نظام التذاكر (PSA) أو منصات الأتمتة. تتبع الإشعارات معيار Standard Webhooks بتوقيع Ed25519 (v2a) القابل للتحقق دون إنترنت عبر JWKS بلا أسرار مشتركة.",
        "int_psa_label": "بريد استقبال تذاكر PSA (اختياري)",
        "int_psa_hint": "التنبيهات التي تفتح تذكرة (فقدان PQ، هبوط الدرجة، انتهاء شهادة، تعذّر الوصول) تُرسل منفردة بعنوان ثابت: [QA][HIGH][Customer] host: X25519MLKEM768 lost",
        "int_webhook_label": "رابط Webhook (اختياري، HTTPS فقط)",
        "int_webhook_hint": "موقّع بـ Ed25519 (webhook-signature: v2a,...) على SHA-256(endpoint_id.webhook-id.webhook-timestamp.body).",
        "int_endpoint_id": "معرّف النقطة (Endpoint ID)",
        "int_jwks": "مفتاح JWKS العام",
        "int_save": "حفظ التكاملات",
        "int_test": "إرسال Webhook تجريبي",
        "int_paused": "تم إيقاف الـ Webhook تلقائياً بعد فشل متكرر في التوصيل. أصلح النقطة واضغط حفظ لإعادة التفعيل.",
        "int_recent": "آخر إرسالات Webhook",
    },
}
_MSP_OPS_NOTICES = {
    "en": {
        "customer_saved": "Customer tag updated.",
        "integrations_saved": "PSA & webhook settings saved.",
        "invalid_psa_email": "Please enter a valid PSA ticket email address.",
        "invalid_webhook_url": "Webhook URL must be a public HTTPS address (private/local networks are blocked).",
        "webhook_test_ok": "Signed test webhook delivered successfully.",
        "webhook_test_failed": "Test webhook delivery failed — check the delivery log below.",
        "webhook_missing": "Save a valid HTTPS webhook URL first.",
    },
    "de": {
        "customer_saved": "Kunden-Zuordnung gespeichert.",
        "integrations_saved": "PSA- und Webhook-Einstellungen gespeichert.",
        "invalid_psa_email": "Bitte geben Sie eine gültige PSA-E-Mail-Adresse ein.",
        "invalid_webhook_url": "Die Webhook-URL muss eine öffentliche HTTPS-Adresse sein (lokale/private Netze sind gesperrt).",
        "webhook_test_ok": "Signierter Test-Webhook erfolgreich zugestellt.",
        "webhook_test_failed": "Zustellung des Test-Webhooks fehlgeschlagen — siehe Protokoll unten.",
        "webhook_missing": "Bitte zuerst eine gültige HTTPS-Webhook-URL speichern.",
    },
    "ar": {
        "customer_saved": "تم تحديث وسم العميل.",
        "integrations_saved": "تم حفظ إعدادات PSA وWebhook.",
        "invalid_psa_email": "يرجى إدخال عنوان بريد إلكتروني صالح لتذاكر PSA.",
        "invalid_webhook_url": "يجب أن يكون رابط Webhook بعنوان HTTPS عام (الشبكات المحلية والخاصة محجوبة).",
        "webhook_test_ok": "تم توصيل Webhook التجريبي الموقّع بنجاح.",
        "webhook_test_failed": "فشل توصيل Webhook التجريبي — راجع سجل الإرسالات أدناه.",
        "webhook_missing": "احفظ رابط Webhook بصيغة HTTPS أولاً.",
    },
}
for _l in ("en", "ar", "de"):
    TEXTS[_l].update(_MSP_OPS[_l])
    if "dash_notices" in TEXTS[_l]:
        TEXTS[_l]["dash_notices"] = dict(TEXTS[_l]["dash_notices"], **_MSP_OPS_NOTICES[_l])


# Paid monitoring entry points use the subscription currency.
for _lang, _title, _desc, _cta, _subscribe in (
    ("ar", "مراقبة TLS لما بعد الكم", "مراقبة يومية لنطاقاتك تكشف تراجع X25519MLKEM768 واختلاف الخوادم وانتهاء الشهادات. تنبيهات بريدية وسجل CSV.",
     "اشترك في المراقبة من {price} شهريًا", "اختر باقة المراقبة"),
    ("en", "Post-quantum TLS monitoring", "Daily TLS checks, email alerts on changes, and audit-ready CSV history.",
     "Subscribe to monitoring from {price}/month", "Choose a monitoring plan"),
    ("de", "Post-Quanten-TLS-Monitoring", "Tägliche TLS-Prüfungen, E-Mail-Warnungen bei Änderungen und prüfbarer CSV-Verlauf.",
     "Monitoring ab {price} pro Monat abonnieren", "Monitoring-Tarif auswählen"),
):
    TEXTS[_lang].update(mon_seo_title=_title, mon_seo_desc=_desc, monitor_paid_cta=_cta,
                        trial_or_subscribe=_subscribe)
