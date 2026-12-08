"""Buyer guide comparing public post-quantum TLS tools by their published scope."""
from flask import render_template, url_for

UPDATED = "2026-12-07"
ENDPOINT = "site.pqc_tools_guide_page"

COPY = {
    "en": {
        "title": "Post-Quantum TLS Tools: Checker, Audit & Monitoring",
        "description": "Compare post-quantum TLS checkers, adoption data, enterprise cryptographic inventories, signed evidence and monitoring by published scope.",
        "kicker": "Independent buyer guide · Reviewed 7 December 2026",
        "h1": "Choose a post-quantum TLS tool for the job",
        "lead": "A quick endpoint check, an organization-wide cryptographic inventory and a recurring regression monitor solve different problems. Compare the published scope before choosing.",
        "note": "This guide summarizes public product pages reviewed on 7 December 2026. “Not stated” means the page reviewed did not describe that capability; it does not prove the product lacks it. Confirm current scope with the provider before purchasing.",
        "cta_checker": "Run a free endpoint check",
        "cta_audit": "Review the organization audit",
        "cta_monitor": "Compare monitoring plans",
        "choose_h": "Start with the outcome you need",
        "steps": [
            ("One public hostname, right now", "Use a live checker. Confirm whether it reports the key-exchange group actually negotiated, rather than only whether a server can accept a PQ group."),
            ("Several hosts or a changing estate", "Choose an audit or monitoring product that discovers or accepts the hosts you need, checks the relevant addresses, and reports changes over time."),
            ("Evidence for a reviewer", "Check whether the output is a dated report, a machine-readable inventory, or a signed artifact that can be independently verified. These are different evidence types."),
            ("Enterprise-wide cryptographic migration", "A public TLS scan is only one input. Inventory keys, libraries, certificates, owners and internal systems with an enterprise discovery platform where required."),
        ],
        "compare_h": "What the published product pages describe",
        "col_provider": "Provider",
        "col_scope": "Published scope",
        "col_fit": "Good fit when",
        "col_caveat": "What to verify",
        "rows": [
            ("Quantum Aether", "Live public HTTPS TLS checks plus an owner-authorized, unauthenticated SSH algorithm-offer check on port 22; organization audit covers discovered certificate-transparency subdomains (up to 200) and all IP addresses found for the primary domain. Monitoring checks daily and discovers responding hosts weekly.", "You need focused external PQ-TLS checks, optional SSH key-exchange observations, change alerts, a dated organization report, signed monitoring/audit evidence, or a paid live CBOM bundle.", "The free TLS scan is an observation of one endpoint and is unsigned. The SSH probe only reads SSH_MSG_KEXINIT; it does not complete negotiation or test login policy, and it is not included in the TLS grade. Signed receipts are provided by the relevant monitoring, audit or paid TLS evidence product. This is not a full internal cryptographic inventory or compliance certification.", "Audit scope and limits · <a href=\"{audit}\">audit</a>; <a href=\"{monitor}\">monitoring</a>; <a href=\"{ssh_checker}\">authorized SSH probe</a>; <a href=\"{verify}\">offline receipt verifier</a>"),
            ("PQC Ready", "A public domain checker with a score out of 100, three suggested actions, an illustrated sample report, and a published scoring grid. Its report documentation lists a CycloneDX 1.6 CBOM; an SSH check is offered separately after the user declares authorization.", "You want a quick, explainable score for one domain and a compact action list.", "The published probe covers the entered domain on port 443; SSH is optional and declared separately. The scoring grid says its score is not a compliance certification. Compare its published single-domain scope with your multi-host, monitoring or offline-evidence needs.", "<a href=\"https://pqcready.eu/en\" rel=\"noopener\">Checker and sample report</a> · <a href=\"https://pqcready.eu/en/diagnosis/scoring-grid\" rel=\"noopener\">published scoring grid</a>"),
            ("CertKit", "Its public checker describes hybrid and pure ML-KEM groups, browser-like negotiation, TLS 1.2 and legacy protocol checks, certificate-chain details and certificate lifecycle management.", "You want a detailed checker connected to certificate discovery, monitoring, renewal and deployment workflows.", "Check which checks, hosts and lifecycle actions are included in the plan you would buy; the free checker page states a 10 checks/hour visitor limit.", "<a href=\"https://www.certkit.io/tools/post-quantum-tls-checker\" rel=\"noopener\">Official checker and scope</a>"),
            ("QCReady", "A focused public-host checker that describes testing whether servers support and negotiate hybrid post-quantum TLS; its page says results take about 25 seconds.", "You want a quick first look at one domain.", "The public homepage reviewed gives less detail about reports, monitoring, enterprise inventory and integrations than the broader platforms; ask the provider if those matter.", "<a href=\"https://qcready.com/\" rel=\"noopener\">Official product page</a>"),
            ("Cloudflare Radar", "Global post-quantum traffic and origin-server adoption charts, browser support information and a manual host test. Its origin-server chart is based on daily scans of origin servers behind Cloudflare.", "You need public adoption context, aggregate trends or a quick manual check.", "The published dataset is specific to Cloudflare traffic and customer origins; it is not a census of every public endpoint or a per-organization inventory.", "<a href=\"https://radar.cloudflare.com/post-quantum\" rel=\"noopener\">Official Radar dashboard</a>"),
            ("DigiCert Quantum Central", "Enterprise cryptographic discovery and inventory, including certificates, protocols, libraries and uploaded software/cryptographic BOMs; policies, remediation workflows, tracking and CBOM export.", "You need enterprise-wide cryptographic posture, governance and remediation workflows across multiple data sources.", "A public TLS endpoint scan does not replace internal discovery. Review supported integrations, asset limits and plan requirements for your environment.", "<a href=\"https://www.digicert.com/quantum-central\" rel=\"noopener\">Official product page</a> · <a href=\"https://docs.digicert.com/zf/quantum-central.html\" rel=\"noopener\">Documentation</a>"),
            ("ImmuniWeb", "A broad SSL/TLS test covering web and email servers, PQC readiness, certificate checks and published PCI DSS, HIPAA and NIST checks; its public page describes a free online tool with PDF reports.", "You want a broad web/email TLS assessment with a downloadable report and security/compliance checks.", "Check report detail, API access, scan limits and the exact criteria behind each compliance-related result. A scanner result is not a compliance certification.", "<a href=\"https://www.immuniweb.com/ssl/about/\" rel=\"noopener\">Official scope and methodology</a>"),
        ],
        "proof_h": "Keep these distinctions clear",
        "proof": [
            ("Post-quantum key exchange is not a post-quantum certificate.", "A TLS connection may negotiate a hybrid key exchange while using a classical RSA or ECDSA certificate. Measure and report them separately."),
            ("Support is not the same as negotiation.", "A server may accept a hybrid group in one handshake but select a classical group when a browser offers several choices. Ask what handshake the tool actually performs."),
            ("A score is not independent proof.", "For a reproducible record, check whether the result includes the observation time, endpoint scope, verifier instructions and signed artifact."),
        ],
        "faq_h": "Frequently asked questions",
        "faq": [
            ("Does TLS 1.3 mean a site uses post-quantum key exchange?", "No. TLS 1.3 can negotiate a classical group. The result should identify the key-exchange group observed in the handshake."),
            ("Does a signed CBOM prove an organization is compliant?", "No. A CBOM describes cryptographic observations and dependencies within its stated scope. Compliance depends on the applicable requirements, coverage and review."),
            ("Can a CDN check prove the origin server is post-quantum?", "Not by itself. Browser-to-edge and edge-to-origin are separate TLS connections. Verify the origin separately or use a product that checks it directly."),
        ],
        "links_h": "Continue with Quantum Aether",
        "links": [("Free post-quantum TLS checker", "{checker}"), ("Authorized SSH post-quantum checker", "{ssh_checker}"), ("Organization-wide audit", "{audit}"), ("Daily monitoring", "{monitor}"), ("Public adoption tracker", "{adoption}"), ("Official-source PQC briefing", "{briefing}"), ("Server compatibility matrix", "{matrix}"), ("Technical implementation guides", "{guides}")],
        "updated": "Product-page review date: 7 December 2026. Provider capabilities and prices can change.",
    },
    "ar": {
        "title": "أدوات TLS ما بعد الكم: الفحص والتدقيق والمراقبة",
        "description": "قارن أدوات فحص TLS ما بعد الكم وبيانات التبني والمخزون التشفيري المؤسسي والإثباتات الموقعة والمراقبة بحسب النطاق المنشور.",
        "kicker": "دليل مستقل للمشتري · مراجعة 7 ديسمبر 2026",
        "h1": "اختر أداة TLS ما بعد الكم بحسب حاجتك",
        "lead": "فحص نقطة اتصال واحدة، وجرد تشفيري لمؤسسة، ومراقبة التراجع المستمرة، مسائل مختلفة. قارن نطاق الخدمة المنشور قبل الاختيار.",
        "note": "يلخص هذا الدليل صفحات المنتجات العامة التي راجعناها في 7 ديسمبر 2026. عبارة «غير مذكور» تعني أن الصفحة التي راجعناها لم تصف الميزة؛ ولا تثبت أن المنتج لا يوفرها. تحقق من النطاق الحالي مع المزود قبل الشراء.",
        "cta_checker": "افحص نقطة اتصال مجاناً",
        "cta_audit": "راجع تدقيق المؤسسة",
        "cta_monitor": "قارن خطط المراقبة",
        "choose_h": "ابدأ بالنتيجة التي تحتاجها",
        "steps": [
            ("اسم مضيف عام واحد الآن", "استخدم فاحصاً مباشراً. تحقق مما إذا كان يذكر مجموعة تبادل المفاتيح التي تفاوض عليها الاتصال فعلاً، لا مجرد قدرة الخادم على قبول مجموعة ما بعد الكم."),
            ("مضيفون متعددون أو بيئة تتغير", "اختر تدقيقاً أو مراقبة تكتشف المضيفين أو تسمح بإضافتهم، وتفحص العناوين المطلوبة، وتعرض التغييرات بمرور الوقت."),
            ("دليل لمراجع أو مدقق", "تحقق هل الناتج تقرير مؤرخ، أم مخزون قابل للقراءة آلياً، أم ملف موقّع يمكن التحقق منه مستقلاً. هذه أنواع مختلفة من الأدلة."),
            ("ترحيل تشفير المؤسسة بالكامل", "فحص TLS العام مدخل واحد فقط. عند الحاجة، اجرد المفاتيح والمكتبات والشهادات والمالكين والأنظمة الداخلية عبر منصة اكتشاف مؤسسية."),
        ],
        "compare_h": "ما توضحه صفحات المنتجات المنشورة",
        "col_provider": "المزود",
        "col_scope": "النطاق المنشور",
        "col_fit": "يناسبك عندما",
        "col_caveat": "ما ينبغي التحقق منه",
        "rows": [
            ("Quantum Aether", "فحص TLS مباشر لمضيف HTTPS عام، إضافة إلى فحص عرض خوارزميات SSH غير المصادق عليه بعد إقرار صلاحية المالك على المنفذ 22؛ ويغطي تدقيق المؤسسة النطاقات الفرعية المكتشفة من سجلات CT حتى 200 وكل عناوين IP للنطاق الأساسي. تفحص المراقبة يومياً وتكتشف المضيفات المستجيبة أسبوعياً.", "تحتاج فحصاً خارجياً مركزاً لـPQ-TLS، أو رصداً اختيارياً لتبادل مفاتيح SSH، أو تنبيهات التغيّر، أو تقريراً مؤرخاً، أو إثباتاً موقّعاً للمراقبة والتدقيق، أو حزمة CBOM مباشرة مدفوعة.", "فحص TLS المجاني رصد لنقطة اتصال واحدة وغير موقّع. يقرأ فاحص SSH رسالة SSH_MSG_KEXINIT فقط؛ لا يكمل التفاوض ولا يفحص سياسة تسجيل الدخول، ولا يدخل في درجة TLS. الإيصالات الموقعة متاحة ضمن منتجات المراقبة أو التدقيق أو الإثبات المدفوعة لـTLS. الخدمة ليست جرداً تشفيرياً داخلياً شاملاً ولا شهادة امتثال.", "نطاق التدقيق وحدوده · <a href=\"{audit}\">التدقيق</a>؛ <a href=\"{monitor}\">المراقبة</a>؛ <a href=\"{ssh_checker}\">فحص SSH المخوّل</a>؛ <a href=\"{verify}\">التحقق دون اتصال من الإيصال</a>"),
            ("PQC Ready", "فاحص نطاق عام يعرض درجة من 100 وثلاث خطوات مقترحة وتقريراً نموذجياً ومصفوفة تقييم منشورة. تذكر وثائق التقرير CBOM بصيغة CycloneDX 1.6؛ ويتاح فحص SSH منفصلاً بعد إقرار المستخدم بأنه مخوّل.", "تريد درجة سريعة قابلة للشرح لنطاق واحد وقائمة إجراءات قصيرة.", "يغطي الفاحص المنشور النطاق المدخل على المنفذ 443؛ وفحص SSH اختياري ومصرح به منفصلاً. تقول مصفوفة الدرجات إن النتيجة ليست شهادة امتثال. قارن نطاق النقطة الواحدة باحتياجك إلى عدة مضيفات أو المراقبة أو الإثبات القابل للتحقق دون اتصال.", "<a href=\"https://pqcready.eu/en\" rel=\"noopener\">الفاحص والتقرير النموذجي</a> · <a href=\"https://pqcready.eu/en/diagnosis/scoring-grid\" rel=\"noopener\">مصفوفة التقييم المنشورة</a>"),
            ("CertKit", "يصف فاحصه العام اختبار مجموعات هجينة وصرفة من ML-KEM، وتفاوضاً شبيهاً بالمتصفح، وTLS 1.2 والبروتوكولات القديمة، وتفاصيل سلسلة الشهادة؛ ويربط ذلك بإدارة دورة حياة الشهادات.", "تريد فاحصاً مفصلاً مرتبطاً باكتشاف الشهادات ومراقبتها وتجديدها ونشرها.", "تحقق من الفحوص والمضيفين وإجراءات دورة الحياة المشمولة في الخطة. تذكر صفحة الفاحص حداً قدره 10 فحوص في الساعة للزائر.", "<a href=\"https://www.certkit.io/tools/post-quantum-tls-checker\" rel=\"noopener\">الفاحص ونطاقه الرسمي</a>"),
            ("QCReady", "فاحص مركز لمضيف عام يصف اختبار دعم الخادم لتبادل المفاتيح الهجين والتفاوض عليه؛ وتذكر الصفحة أن النتيجة تظهر في نحو 25 ثانية.", "تريد نظرة سريعة أولية على نطاق واحد.", "الصفحة الرئيسية العامة التي راجعناها تقدم تفاصيل أقل عن التقارير والمراقبة ومخزون المؤسسة والتكاملات من المنصات الأوسع؛ اسأل المزود إن كانت هذه مهمة لك.", "<a href=\"https://qcready.com/\" rel=\"noopener\">صفحة المنتج الرسمية</a>"),
            ("Cloudflare Radar", "رسوم لتبني التشفير ما بعد الكم وحركة الإنترنت وجاهزية خوادم الأصل، ومعلومات عن المتصفحات وفاحص يدوي للمضيف. يعتمد رسم خوادم الأصل على فحص يومي لخوادم أصل خلف Cloudflare.", "تحتاج سياقاً عاماً للتبني أو اتجاهاً إجمالياً أو فحصاً يدوياً سريعاً.", "مجموعة البيانات المنشورة خاصة بحركة Cloudflare وخوادم عملائه؛ وليست تعداداً لكل نقطة HTTPS عامة أو جرداً لمؤسسة بعينها.", "<a href=\"https://radar.cloudflare.com/post-quantum\" rel=\"noopener\">لوحة Radar الرسمية</a>"),
            ("DigiCert Quantum Central", "اكتشاف ومخزون تشفيري مؤسسي يشمل الشهادات والبروتوكولات والمكتبات وملفات BOM؛ وسياسات وإجراءات معالجة وتتبع وتصدير CBOM.", "تحتاج إدارة وضع تشفيري وحوكمة ومعالجة على مستوى المؤسسة ومن مصادر بيانات متعددة.", "فحص TLS لنقاط الاتصال العامة لا يعوض الاكتشاف الداخلي. تحقق من التكاملات المدعومة وحدود الأصول ومتطلبات الخطة لبيئتك.", "<a href=\"https://www.digicert.com/quantum-central\" rel=\"noopener\">صفحة المنتج الرسمية</a> · <a href=\"https://docs.digicert.com/zf/quantum-central.html\" rel=\"noopener\">الوثائق</a>"),
            ("ImmuniWeb", "فحص SSL/TLS واسع لخوادم الويب والبريد، وجاهزية PQC والشهادات، وفحوص منشورة لـPCI DSS وHIPAA وNIST؛ وتصف الصفحة أداة مجانية مع تقرير PDF.", "تريد تقييماً واسعاً لـTLS للويب والبريد مع تقرير قابل للتنزيل وفحوص أمنية أو تنظيمية.", "تحقق من تفاصيل التقرير والوصول إلى API وحدود الفحص والمعايير الدقيقة لكل نتيجة امتثال. نتيجة الماسح ليست شهادة امتثال.", "<a href=\"https://www.immuniweb.com/ssl/about/\" rel=\"noopener\">النطاق والمنهجية الرسميان</a>"),
        ],
        "proof_h": "حافظ على وضوح هذه الفروق",
        "proof": [
            ("تبادل المفاتيح ما بعد الكم ليس شهادة ما بعد الكم.", "قد يتفاوض اتصال TLS على تبادل هجين بينما يستخدم شهادة RSA أو ECDSA تقليدية. قِس كل طبقة واذكرها منفصلة."),
            ("الدعم لا يعني أن الاتصال تفاوض عليه.", "قد يقبل الخادم مجموعة هجينة في مصافحة معينة ثم يختار مجموعة تقليدية عندما يعرض المتصفح خيارات عدة. اسأل عن المصافحة التي يجريها الفاحص فعلاً."),
            ("الدرجة ليست إثباتاً مستقلاً.", "للسجل القابل لإعادة الفحص، تحقق من وجود وقت الرصد ونطاق المضيف وتعليمات التحقق وملف موقّع."),
        ],
        "faq_h": "أسئلة شائعة",
        "faq": [
            ("هل يعني TLS 1.3 أن الموقع يستخدم تبادل مفاتيح ما بعد الكم؟", "لا. يمكن أن يتفاوض TLS 1.3 على مجموعة تقليدية. ينبغي أن تذكر النتيجة مجموعة تبادل المفاتيح التي رصدتها المصافحة."),
            ("هل يثبت CBOM الموقّع امتثال المؤسسة؟", "لا. يصف CBOM الأصول والاعتماديات التشفيرية المرصودة ضمن نطاق محدد. أما الامتثال فيعتمد على المتطلبات والتغطية والمراجعة."),
            ("هل يثبت فحص CDN أن خادم الأصل مقاوم للكم؟", "ليس وحده. اتصال المتصفح بطرف CDN واتصال CDN بخادم الأصل مصافحتان منفصلتان. تحقق من الأصل بشكل مستقل أو استخدم أداة تفحصه مباشرة."),
        ],
        "links_h": "تابع مع Quantum Aether",
        "links": [("فاحص TLS ما بعد الكم مجاناً", "{checker}"), ("فاحص SSH المخوّل لما بعد الكم", "{ssh_checker}"), ("تدقيق المؤسسة", "{audit}"), ("المراقبة اليومية", "{monitor}"), ("متتبع التبني العام", "{adoption}"), ("موجز PQC بالمصادر الرسمية", "{briefing}"), ("مصفوفة توافق الخوادم", "{matrix}"), ("أدلة التنفيذ التقنية", "{guides}")],
        "updated": "تاريخ مراجعة صفحات المنتجات: 7 ديسمبر 2026. قد تتغير الميزات والأسعار.",
    },
}


def page(lang: str, base: str) -> dict:
    lang = lang if lang in COPY else "en"
    copy = COPY[lang]
    urls = {
        "checker": url_for("site.pq_tls_checker_page", lang=lang),
        "ssh_checker": url_for("site.ssh_pqc_checker_page", lang=lang),
        "audit": url_for("site.audit_page", lang=lang),
        "monitor": url_for("site.monitoring", lang=lang),
        "adoption": url_for("site.adoption_page", lang=lang),
        "guides": url_for("site.guides_index", lang=lang),
        "briefing": url_for("site.pqc_briefing_page", lang=lang),
        "matrix": url_for("site.pqc_compatibility_page", lang=lang),
        "verify": "https://github.com/moncef00327-cloud/quantum-aether/blob/main/tools/qa_verify.py",
    }
    rows = []
    for name, scope, fit, caveat, source in copy["rows"]:
        rows.append({"name": name, "scope": scope, "fit": fit, "caveat": caveat,
                     "source": source.format(**urls)})
    links = [(label, path.format(**urls)) for label, path in copy["links"]]
    faq = copy["faq"]
    jsonld = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": copy["title"],
         "description": copy["description"], "url": base + url_for(ENDPOINT, lang=lang),
         "inLanguage": lang, "dateModified": UPDATED,
         "about": {"@type": "Thing", "name": "Post-quantum TLS testing and monitoring"}},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": question,
                         "acceptedAnswer": {"@type": "Answer", "text": answer}}
                        for question, answer in faq]},
    ]
    return {**copy, "rows": rows, "links": links, "jsonld": jsonld}


def register(bp, deps):
    @bp.get("/tools/post-quantum-tls-tools")
    def pqc_tools_guide_page():
        lang = deps["lang"]()
        return render_template("pqc_tools_guide.html", page=page(lang, deps["base"]()))
