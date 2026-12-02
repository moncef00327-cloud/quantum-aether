# compliance.py
# صفحة /compliance: ورقة مطابقة بمستوى مدقِّق. كل صفوفها ترتكز على إشارة واحدة مقيسة — تشفير النقل
# (TLS) المُتفاوَض عليه على المضيفات التي تُوجّهنا إليها. لذلك نقول "ندعم" التزاماً (نغذّيه بدليل
# واحد موقَّع ومؤرَّخ)، لا "نجيبه". الالتزامات أوسع من النقل؛ عمود الفجوة يقول ذلك صراحةً، وهو ما
# يجعل باقي الصفحة مصدَّقاً: لا ندّعي أكثر مما قِسناه.

UPDATED = "2026-12-02"
PUBLISHED = "2026-12-02"
RETRIEVED = "2026-12-02"  # date the quoted clause text was read from EUR-Lex

# Authoritative sources for the quoted clauses (Official Journal / EUR-Lex ELI). Full legal identifiers
# are the first thing an auditor checks, so they are shown verbatim on the page.
SOURCES = [
    ("Directive (EU) 2022/2555 (NIS2), OJ L 333, 27.12.2022, p. 80",
     "https://eur-lex.europa.eu/eli/dir/2022/2555/oj/eng"),
    ("Regulation (EU) 2022/2554 (DORA), OJ L 333, 27.12.2022, p. 1",
     "https://eur-lex.europa.eu/eli/reg/2022/2554/oj/eng"),
]

# Language-neutral mapping data. `quote` is the operative clause reproduced verbatim as published in the
# English Official Journal text; `answered_by` names the concrete file/signal in this repository. Every
# row rests on the SAME single measured signal — negotiated transport (TLS) cryptography.
MAPPING = [
    {
        "id": "nis2_h",
        "reg": "NIS2",
        "badge": "Directive (EU) 2022/2555 — Art. 21(2)(h)",
        "cite": "Article 21(2)(h)",
        "quote": "policies and procedures regarding the use of cryptography and, where appropriate, encryption",
        "answered_by": [
            "quantum_vuln_scanner.py (negotiated TLS version, cipher suite, key-exchange group, hybrid PQ)",
            "receipts.py — policy qa-pqc-transport/1.0 (/policies/qa-pqc-transport/1.0)",
            "signed Ed25519 receipt + CBOM (CycloneDX 1.6, qrisk.cbom())",
        ],
    },
    {
        "id": "nis2_e",
        "reg": "NIS2",
        "badge": "Directive (EU) 2022/2555 — Art. 21(2)(e)",
        "cite": "Article 21(2)(e)",
        "quote": "security in network and information systems acquisition, development and maintenance, including vulnerability handling and disclosure",
        "answered_by": [
            "quantum_vuln_scanner.py (legacy-TLS / weak-transport findings)",
            "/monitoring (daily re-checks, change alerts)",
        ],
    },
    {
        "id": "nis2_f",
        "reg": "NIS2",
        "badge": "Directive (EU) 2022/2555 — Art. 21(2)(f)",
        "cite": "Article 21(2)(f)",
        "quote": "policies and procedures to assess the effectiveness of cybersecurity risk-management measures",
        "answered_by": [
            "tools/qa_verify.py (independent re-verification + offline chain re-pinning)",
            "/.well-known/jwks.json + durable key archive (retired keys stay verifiable)",
        ],
    },
    {
        "id": "dora_9_2",
        "reg": "DORA",
        "badge": "Regulation (EU) 2022/2554 — Art. 9(2)",
        "cite": "Article 9(2)",
        "quote": "to maintain high standards of availability, authenticity, integrity and confidentiality of data, whether at rest, in use or in transit",
        "answered_by": [
            "quantum_vuln_scanner.py + receipts.py (transport confidentiality/integrity evidence, in transit)",
            "tools/qa_verify.py (chain recomputed, pinned to our own root — not the issuer's assertion)",
        ],
        "scoped": True,
    },
    {
        "id": "dora_9_3",
        "reg": "DORA",
        "badge": "Regulation (EU) 2022/2554 — Art. 9(3)",
        "cite": "Article 9(3)",
        "quote": "ensure the security of the means of transfer of data",
        "answered_by": [
            "signed TLS receipt for the observed endpoint",
            "tools/build_pilot_report.py (German Ampel PDF + RFC 3161 timestamp on the receipt bundle)",
        ],
        "scoped": True,
    },
]

T_EN = {
    "title": "Compliance mapping: exactly what we evidence, and where it stops",
    "description": "For each cited obligation: the operative clause verbatim, the single signal we measure that supports it, and an explicit note of where the evidence stops.",
    "intro": [
        "This is not a claim that Quantum Aether “makes you NIS2- or DORA-compliant.” No scanner does that; an auditor will not accept it.",
        "Every row below rests on one measured signal: the transport cryptography (TLS) actually negotiated on the hosts you point us at. That is all we measure. So each row says what that signal supports — a single signed, dated, independently re-verifiable input — never that we answer the obligation. Where the obligation is broader than transport, the gap column says so plainly. The gaps are the point: the sheet claims no more than it measured.",
        "These laws do not name post-quantum cryptography. They require security appropriate to the state of the art. The cryptographic inventory an auditor asks for starts with one line we can sign: which of your hosts already negotiate post-quantum key exchange, and which still rely on classical TLS.",
    ],
    "col_obligation": "Obligation (verbatim)",
    "col_answer": "Supported by (one measured input)",
    "col_partial": "Where the evidence stops (gap)",
    "answered_label": "Supported by",
    "partial_label": "Gap",
    "applies_label": "Applies to you only if",
    "rows": {
        "nis2_h": {
            "how": "We measure and sign one input to this obligation: the transport cryptography actually negotiated — TLS version, cipher suite, key-exchange group, whether a hybrid post-quantum key exchange was used — graded under a published, versioned policy.",
            "partial": "This is an organisation-wide obligation to have cryptography and encryption POLICIES AND PROCEDURES. We do not write, hold, assess, or substitute for that policy. We measure transport only — and only on the public endpoints you point us at. Data at rest, key management, internal and non-TLS protocols, and the policy document itself are entirely outside what we see. We give one signed line of evidence that feeds the policy; we do not satisfy (h).",
        },
        "nis2_e": {
            "how": "The scan flags weak or legacy transport configurations and records them in the signed receipt; monitoring re-checks daily and alerts on change, so the posture is maintained, not asserted once.",
            "partial": "We cover one narrow slice — transport-layer cryptographic weakness. This is not vulnerability management, an application SBOM, or a disclosure process. It is evidence toward (e), not fulfilment of it.",
        },
        "nis2_f": {
            "how": "Effectiveness of this one control is checkable by a third party, not taken on trust: qa_verify.py rebuilds the certificate chain and re-pins it to its own trusted root, recomputing the verdict instead of echoing ours. Receipts stay verifiable even after a signing key is retired, because retired public keys are archived durably.",
            "partial": "We make the effectiveness of a single control — transport cryptography — independently measurable over time. We say nothing about the effectiveness of your other risk-management measures, which is most of what (f) covers.",
        },
        "dora_9_2": {
            "how": "For data in transit over TLS, the receipt is signed evidence of the negotiated confidentiality and integrity for the observed endpoint, with the certificate chain recomputed and pinned to our own trusted root rather than trusted on the issuer’s say-so.",
            "partial": "“In transit” only. Nothing about data “at rest” or “in use”, nothing about internal transfers; we observe only the externally reachable TLS endpoint — not every path your data takes.",
            "applies": "you are a DORA financial entity, or an ICT third-party service provider that such an entity depends on. Most mid-market MSPs are not in DORA scope; if that is you, this row does not apply to you.",
        },
        "dora_9_3": {
            "how": "The signed receipt attests the security of the transport channel for the observed endpoint; the pilot report binds a bundle of receipts to an RFC 3161 trusted timestamp, so the evidence has an independent time anchor.",
            "partial": "“Means of transfer” here is the one public TLS endpoint we reached. Internal transfers, message-queue or application-layer transport, and non-TLS channels are out of scope.",
            "applies": "you are a DORA financial entity, or an ICT third-party service provider that such an entity depends on. Most mid-market MSPs are not in DORA scope; if that is you, this row does not apply to you.",
        },
    },
    "not_title": "What this sheet is not",
    "not_items": [
        "It is not legal advice, and not a certificate of compliance.",
        "It does not cover governance, incident reporting, business continuity, supply-chain or personnel controls — only the transport-cryptography clauses quoted above.",
        "It evidences the endpoints we scanned, at the time we scanned them. It is a dated line in an inventory, not a standing guarantee.",
    ],
    "scope_note": "Citations are to the operative clause of each article. Clause text is reproduced from the English Official Journal publication; verify the full text against the links below.",
    "sources_title": "Sources (authoritative text)",
    "provenance_label": "Clause text read from EUR-Lex on {date}; the original OJ publications below (no later consolidated version applied — check EUR-Lex before relying on it).",
    "updated_label": "Page version",
}

T_DE = {
    "title": "Compliance-Zuordnung: was wir genau belegen — und wo es aufhört",
    "description": "Zu jeder zitierten Pflicht: die maßgebliche Klausel im Wortlaut, das eine Signal, das wir messen und das sie unterstützt, und eine ausdrückliche Angabe, wo der Nachweis endet.",
    "intro": [
        "Dies ist keine Behauptung, Quantum Aether „mache Sie NIS2- oder DORA-konform“. Kein Scanner leistet das; eine Prüferin akzeptiert das nicht.",
        "Jede Zeile unten beruht auf einem gemessenen Signal: der tatsächlich ausgehandelten Transport-Kryptografie (TLS) auf den Hosts, die Sie uns nennen. Mehr messen wir nicht. Deshalb sagt jede Zeile, was dieses Signal unterstützt — einen einzigen signierten, datierten, unabhängig nachprüfbaren Beitrag — nie, dass wir die Pflicht erfüllen. Wo die Pflicht über den Transport hinausgeht, sagt es die Lücken-Spalte deutlich. Die Lücken sind der Punkt: das Blatt behauptet nicht mehr, als es gemessen hat.",
        "Diese Gesetze nennen Post-Quanten-Kryptografie nicht. Sie verlangen Sicherheit nach dem Stand der Technik. Das Krypto-Inventar, das eine Prüferin verlangt, beginnt mit einer Zeile, die wir signieren können: Welche Ihrer Hosts handeln bereits Post-Quanten-Schlüsselaustausch aus — und welche verlassen sich noch auf klassisches TLS.",
    ],
    "col_obligation": "Pflicht (Wortlaut)",
    "col_answer": "Unterstützt durch (ein gemessener Beitrag)",
    "col_partial": "Wo der Nachweis endet (Lücke)",
    "answered_label": "Unterstützt durch",
    "partial_label": "Lücke",
    "applies_label": "Gilt für Sie nur, wenn",
    "rows": {
        "nis2_h": {
            "how": "Wir messen und signieren einen Beitrag zu dieser Pflicht: die tatsächlich ausgehandelte Transport-Kryptografie — TLS-Version, Cipher Suite, Schlüsselaustauschgruppe, ob ein hybrider Post-Quanten-Schlüsselaustausch genutzt wurde — bewertet nach einer veröffentlichten, versionierten Policy.",
            "partial": "Dies ist eine unternehmensweite Pflicht, RICHTLINIEN UND VERFAHREN für Kryptografie und Verschlüsselung zu haben. Wir schreiben, halten, bewerten oder ersetzen diese Policy nicht. Wir messen nur den Transport — und nur auf den öffentlichen Endpunkten, die Sie uns nennen. Ruhende Daten, Schlüsselmanagement, interne und Nicht-TLS-Protokolle und das Policy-Dokument selbst liegen ganz außerhalb dessen, was wir sehen. Wir liefern eine signierte Nachweiszeile, die in die Policy einfließt; (h) erfüllen wir nicht.",
        },
        "nis2_e": {
            "how": "Der Scan erkennt schwache oder veraltete Transport-Konfigurationen und hält sie im signierten Beleg fest; das Monitoring prüft täglich erneut und meldet Änderungen — die Lage wird aufrechterhalten, nicht einmalig behauptet.",
            "partial": "Wir decken eine enge Scheibe ab — Schwächen der Transport-Kryptografie. Das ist kein Schwachstellenmanagement, keine Anwendungs-SBOM und kein Offenlegungsprozess. Es ist ein Nachweis zu (e), nicht dessen Erfüllung.",
        },
        "nis2_f": {
            "how": "Die Wirksamkeit dieser einen Maßnahme ist durch Dritte überprüfbar, nicht Vertrauenssache: qa_verify.py baut die Zertifikatskette neu auf und verankert sie an der eigenen vertrauenswürdigen Wurzel, rechnet das Urteil also neu. Belege bleiben prüfbar, auch nachdem ein Signaturschlüssel außer Dienst ist, weil ausgemusterte öffentliche Schlüssel dauerhaft archiviert werden.",
            "partial": "Wir machen die Wirksamkeit einer einzigen Maßnahme — der Transport-Kryptografie — über die Zeit unabhängig messbar. Zur Wirksamkeit Ihrer übrigen Maßnahmen sagen wir nichts, und das ist der Großteil von (f).",
        },
        "dora_9_2": {
            "how": "Für Daten in Übertragung über TLS ist der Beleg ein signierter Nachweis der ausgehandelten Vertraulichkeit und Integrität des beobachteten Endpunkts, wobei die Zertifikatskette neu berechnet und an unserer eigenen vertrauenswürdigen Wurzel verankert wird.",
            "partial": "Nur „in Übertragung“. Nichts zu Daten „im Ruhezustand“ oder „in Verwendung“, nichts zu internen Übertragungen; beobachtet wird nur der extern erreichbare TLS-Endpunkt — nicht jeder Weg Ihrer Daten.",
            "applies": "Sie ein DORA-Finanzunternehmen sind oder ein IKT-Drittdienstleister, von dem ein solches Unternehmen abhängt. Die meisten mittelständischen MSP fallen nicht unter DORA; trifft das auf Sie zu, gilt diese Zeile für Sie nicht.",
        },
        "dora_9_3": {
            "how": "Der signierte Beleg attestiert die Sicherheit des Transportkanals des beobachteten Endpunkts; der Pilotbericht bindet ein Bündel von Belegen an einen RFC-3161-Zeitstempel, sodass der Nachweis einen unabhängigen Zeitanker hat.",
            "partial": "„Übertragungsweg“ ist hier der eine erreichte öffentliche TLS-Endpunkt. Interne Übertragungen, Message-Queue- oder Anwendungsschicht-Transport sowie Nicht-TLS-Kanäle sind nicht erfasst.",
            "applies": "Sie ein DORA-Finanzunternehmen sind oder ein IKT-Drittdienstleister, von dem ein solches Unternehmen abhängt. Die meisten mittelständischen MSP fallen nicht unter DORA; trifft das auf Sie zu, gilt diese Zeile für Sie nicht.",
        },
    },
    "not_title": "Was dieses Blatt nicht ist",
    "not_items": [
        "Es ist keine Rechtsberatung und kein Konformitätszertifikat.",
        "Es deckt weder Governance, Meldepflichten, Geschäftskontinuität noch Lieferketten- oder Personalkontrollen ab — nur die oben zitierten Transport-Kryptografie-Klauseln.",
        "Es belegt die geprüften Endpunkte zum Zeitpunkt der Prüfung. Es ist eine datierte Zeile in einem Inventar, keine dauerhafte Garantie.",
    ],
    "scope_note": "Zitiert wird jeweils die maßgebliche Klausel des Artikels. Der Klauseltext ist dem veröffentlichten englischen Amtsblatt-Text entnommen; prüfen Sie den vollständigen Wortlaut über die Links unten.",
    "sources_title": "Quellen (maßgeblicher Text)",
    "provenance_label": "Klauseltext am {date} aus EUR-Lex gelesen; die ursprünglichen Amtsblatt-Veröffentlichungen unten (keine spätere konsolidierte Fassung angewandt — vor einer Verwendung in EUR-Lex prüfen).",
    "updated_label": "Seitenstand",
}

T_AR = {
    "title": "ورقة المطابقة: ما الذي نُثبته بالضبط، وأين يتوقف",
    "description": "لكل التزام مُستشهَد به: نص المادة التشغيلي حرفياً، والإشارة الوحيدة التي نقيسها وتدعمه، وبيان صريح لأين يتوقف الدليل.",
    "intro": [
        "هذا ليس ادعاءً بأن Quantum Aether «يجعلك ممتثلاً لـNIS2 أو DORA». لا أداة فحص تفعل ذلك، والمدقِّق لن يقبله.",
        "كل صف بالأسفل يرتكز على إشارة واحدة مقيسة: تشفير النقل (TLS) المُتفاوَض عليه فعلاً على المضيفات التي تُوجّهنا إليها. هذا كل ما نقيسه. لذلك يقول كل صف ما الذي تدعمه هذه الإشارة — مُدخلاً واحداً موقَّعاً ومؤرَّخاً وقابلاً لإعادة التحقق بشكل مستقل — لا أننا نجيب الالتزام. وحيث يكون الالتزام أوسع من النقل، يقول عمود الفجوة ذلك صراحةً. النواقص هي المقصد: الورقة لا تدّعي أكثر مما قاسته.",
        "هذه القوانين لا تذكر التشفير ما بعد الكمومي. تشترط أماناً مواكباً لأحدث التقنيات. حصر التشفير الذي يطلبه المدقِّق يبدأ بسطر نستطيع توقيعه: أيٌّ من خوادمك يتفق فعلاً على تبادل مفاتيح ما بعد كمومي، وأيّها لا يزال يعتمد على TLS الكلاسيكي.",
    ],
    "col_obligation": "الالتزام (حرفياً)",
    "col_answer": "تدعمه (مُدخل واحد مقيس)",
    "col_partial": "أين يتوقف الدليل (الفجوة)",
    "answered_label": "تدعمه",
    "partial_label": "الفجوة",
    "applies_label": "ينطبق عليك فقط إذا",
    "rows": {
        "nis2_h": {
            "how": "نقيس ونوقّع مُدخلاً واحداً لهذا الالتزام: تشفير النقل المُتفاوَض عليه فعلاً — إصدار TLS، ومجموعة التشفير، ومجموعة تبادل المفاتيح، وهل استُخدم تبادل هجين ما بعد كمومي — مُقيَّماً وفق سياسة منشورة ومُرقَّمة.",
            "partial": "هذا التزام على مستوى المؤسسة بامتلاك «سياسات وإجراءات» للتشفير والتعمية. نحن لا نكتب هذه السياسة ولا نحوزها ولا نُقيّمها ولا نحلّ محلّها. نقيس النقل فقط — وعلى النقاط العامة التي تُوجّهنا إليها فقط. البيانات الساكنة، وإدارة المفاتيح، والبروتوكولات الداخلية وغير TLS، ووثيقة السياسة نفسها، كلها خارج ما نراه تماماً. نعطي سطر دليل موقَّعاً واحداً يغذّي السياسة؛ لا نُحقّق (h).",
        },
        "nis2_e": {
            "how": "الفحص يرصد إعدادات النقل الضعيفة أو القديمة ويسجّلها في الإيصال الموقَّع؛ والمراقبة تعيد الفحص يومياً وتنبّه عند التغيّر، فالوضع يُصان لا يُدَّعى مرة واحدة.",
            "partial": "نغطّي شريحة ضيّقة واحدة — ضعف تشفير النقل. هذا ليس إدارة ثغرات، ولا SBOM للتطبيق، ولا عملية إفصاح. هو دليل نحو (e)، لا تحقيقٌ لها.",
        },
        "nis2_f": {
            "how": "فعالية هذا الضابط الواحد قابلة للتحقق من طرف ثالث لا تؤخذ ثقةً: qa_verify.py يعيد بناء سلسلة الشهادة ويثبّتها على جذره الموثوق الخاص، فيعيد حساب الحكم بدل تكراره. والإيصالات تبقى قابلة للتحقق حتى بعد تقاعد مفتاح التوقيع، لأن المفاتيح العامة المتقاعدة تُؤرشَف بشكل دائم.",
            "partial": "نجعل فعالية ضابط واحد — تشفير النقل — قابلة للقياس المستقل عبر الزمن. لا نقول شيئاً عن فعالية بقية تدابيرك، وهي مُعظم (f).",
        },
        "dora_9_2": {
            "how": "للبيانات أثناء النقل عبر TLS، الإيصال دليل موقَّع على السرية والسلامة المُتفاوَض عليهما للنقطة المرصودة، مع إعادة حساب سلسلة الشهادة وتثبيتها على جذرنا الموثوق.",
            "partial": "«أثناء النقل» فقط. لا شيء عن البيانات «الساكنة» أو «قيد الاستخدام»، ولا عن النقل الداخلي، ونرصد فقط نقطة TLS المتاحة خارجياً — لا كل مسار تسلكه بياناتك.",
            "applies": "كنت كياناً مالياً خاضعاً لـDORA، أو مزوّد خدمات ICT من طرف ثالث يعتمد عليه كيانٌ كهذا. أغلب مزوّدي MSP بوسط السوق ليسوا في نطاق DORA؛ إن كان هذا حالك فهذا الصف لا ينطبق عليك.",
        },
        "dora_9_3": {
            "how": "الإيصال الموقَّع يشهد بأمان قناة النقل للنقطة المرصودة؛ وتقرير البايلوت يربط حزمة إيصالات بطابع زمني RFC 3161، فيصير للدليل مرتكَز زمني مستقل.",
            "partial": "«وسيلة النقل» هنا هي نقطة TLS العامة الوحيدة التي وصلنا إليها. النقل الداخلي، ونقل طبقة التطبيق أو طوابير الرسائل، والقنوات غير TLS، خارج النطاق.",
            "applies": "كنت كياناً مالياً خاضعاً لـDORA، أو مزوّد خدمات ICT من طرف ثالث يعتمد عليه كيانٌ كهذا. أغلب مزوّدي MSP بوسط السوق ليسوا في نطاق DORA؛ إن كان هذا حالك فهذا الصف لا ينطبق عليك.",
        },
    },
    "not_title": "ما ليست هذه الورقة",
    "not_items": [
        "ليست استشارة قانونية، ولا شهادة امتثال.",
        "لا تغطّي الحوكمة ولا الإبلاغ عن الحوادث ولا استمرارية الأعمال ولا ضوابط سلسلة التوريد أو الأفراد — فقط بنود تشفير النقل المُقتبسة أعلاه.",
        "تُثبت النقاط التي فحصناها، في وقت فحصها. هي سطر مؤرَّخ في حصر، لا ضمان دائم.",
    ],
    "scope_note": "الاستشهادات إلى المادة التشغيلية في كل مادة. النص منقول من النص الإنجليزي المنشور في الجريدة الرسمية؛ تحقّق من النص الكامل عبر الروابط أدناه.",
    "sources_title": "المصادر (النص المعتمد)",
    "provenance_label": "نصّ المواد قُرئ من EUR-Lex بتاريخ {date}؛ المنشورات الأصلية في الجريدة الرسمية أدناه (لم تُطبَّق أي نسخة موحّدة لاحقة — تحقّق في EUR-Lex قبل الاعتماد).",
    "updated_label": "إصدار الصفحة",
}

TEXT = {"en": T_EN, "de": T_DE, "ar": T_AR}
