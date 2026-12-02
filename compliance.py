# compliance.py
# صفحة /compliance: ورقة مطابقة بمستوى مدقِّق. لكل التزام: نص المادة التشغيلي حرفياً (كما نُشر)،
# الملف/الإشارة في هذا النظام الذي يجيبه، واعتراف صريح بحدود الدليل (أين هو جزئي).
# لا ندّعي "ندعم NIS2 وDORA". ندّعي شيئاً أضيق وقابلاً للتحقق: نُثبت وضع تشفير النقل، موقَّعاً
# ومؤرَّخاً وقابلاً لإعادة الحساب. الاعتراف بالنقص هو ما يجعل الباقي مصدَّقاً.

UPDATED = "2026-12-02"
PUBLISHED = "2026-12-02"

# Authoritative sources for the quoted clauses (Official Journal / EUR-Lex ELI).
SOURCES = [
    ("NIS2 — Directive (EU) 2022/2555, OJ L 333, 27.12.2022, p. 80",
     "https://eur-lex.europa.eu/eli/dir/2022/2555/oj/eng"),
    ("DORA — Regulation (EU) 2022/2554, OJ L 333, 27.12.2022, p. 1",
     "https://eur-lex.europa.eu/eli/reg/2022/2554/oj/eng"),
]

# Language-neutral mapping data. `quote` is the operative clause reproduced verbatim as published in the
# English Official Journal text; `answered_by` names the concrete file/signal in this repository.
MAPPING = [
    {
        "id": "nis2_h",
        "reg": "NIS2",
        "badge": "EU 2022/2555",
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
        "badge": "EU 2022/2555",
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
        "badge": "EU 2022/2555",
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
        "badge": "EU 2022/2554",
        "cite": "Article 9(2)",
        "quote": "to maintain high standards of availability, authenticity, integrity and confidentiality of data, whether at rest, in use or in transit",
        "answered_by": [
            "quantum_vuln_scanner.py + receipts.py (transport confidentiality/integrity evidence, in transit)",
            "tools/qa_verify.py (chain recomputed, pinned to our own root — not the issuer's assertion)",
        ],
    },
    {
        "id": "dora_9_3",
        "reg": "DORA",
        "badge": "EU 2022/2554",
        "cite": "Article 9(3)",
        "quote": "ensure the security of the means of transfer of data",
        "answered_by": [
            "signed TLS receipt for the observed endpoint",
            "tools/build_pilot_report.py (German Ampel PDF + RFC 3161 timestamp on the receipt bundle)",
        ],
    },
]

T_EN = {
    "title": "Compliance mapping: exactly what we evidence, and where it stops",
    "description": "For each cited obligation: the operative clause verbatim, the file or signal that answers it, and an explicit note of where the evidence is partial.",
    "intro": [
        "This is not a claim that Quantum Aether “makes you NIS2- or DORA-compliant.” No scanner does that; an auditor will not accept it.",
        "What we do is narrower and checkable: we produce signed, timestamped, independently re-verifiable evidence of the state of your transport cryptography (TLS) for the endpoints we scan. Below, every row quotes the operative clause word-for-word, names the file or signal in our system that answers it, and states plainly where the evidence stops. The gaps are the point — they are what makes the rest credible.",
        "These laws do not name post-quantum cryptography. They require security appropriate to the state of the art. The cryptographic inventory an auditor asks for starts with one line we can sign: which of your hosts already negotiate post-quantum key exchange, and which still rely on classical TLS.",
    ],
    "col_obligation": "Obligation (verbatim)",
    "col_answer": "Answered by",
    "col_partial": "Where the evidence is partial",
    "answered_label": "Answered by",
    "partial_label": "Partial",
    "rows": {
        "nis2_h": {
            "how": "We observe and sign the actual negotiated transport cryptography — TLS version, cipher suite, key-exchange group, whether a hybrid post-quantum key exchange was used — and grade it under a published, versioned policy. The result is a cryptographic inventory line you can hand over, not a promise.",
            "partial": "Transport (TLS) only, and only for the public endpoints we scan. We do not observe data-at-rest encryption, key-management procedures, internal or non-TLS protocols, or the organisational “policies and procedures” themselves. We give you the technical evidence that feeds those policies, not the policy document.",
        },
        "nis2_e": {
            "how": "The scan flags weak or legacy transport configurations and records them in the signed receipt; monitoring re-checks daily and alerts on change, so the posture is maintained, not asserted once.",
            "partial": "We cover a narrow class — transport-layer cryptographic weaknesses. This is not a full vulnerability-management programme, an application SBOM, or a disclosure process. It answers one slice of (e), not the whole of it.",
        },
        "nis2_f": {
            "how": "Effectiveness is checkable by a third party, not taken on trust: qa_verify.py rebuilds the certificate chain and re-pins it to its own trusted root, recomputing the verdict instead of echoing ours. Receipts stay verifiable even after a signing key is retired, because retired public keys are archived durably.",
            "partial": "We make the effectiveness of one control — transport cryptography — independently measurable over time. We do not assess the effectiveness of your other risk-management measures.",
        },
        "dora_9_2": {
            "how": "For data in transit over TLS, the receipt is signed evidence of the negotiated confidentiality and integrity for the observed endpoint, with the certificate chain recomputed and pinned to our own trusted root rather than trusted on the issuer’s say-so.",
            "partial": "“In transit” only. We say nothing about data “at rest” or “in use”, nothing about internal transfers, and we observe only the externally reachable TLS endpoint — not every path your data takes.",
        },
        "dora_9_3": {
            "how": "The signed receipt attests the security of the transport channel for the observed endpoint; the pilot report binds a bundle of receipts to an RFC 3161 trusted timestamp, so the evidence has an independent time anchor.",
            "partial": "“Means of transfer” here is the public TLS endpoint we reached. Internal transfers, message-queue or application-layer transport, and non-TLS channels are out of scope.",
        },
    },
    "not_title": "What this sheet is not",
    "not_items": [
        "It is not legal advice, and not a certificate of compliance.",
        "It does not cover governance, incident reporting, business continuity, supply-chain or personnel controls — only the transport-cryptography clauses quoted above.",
        "It evidences the endpoints we scanned, at the time we scanned them. It is a dated line in an inventory, not a standing guarantee.",
    ],
    "scope_note": "Citations are to the operative clause of each article. Verify the full text against the Official Journal links below; the quoted wording is reproduced from the published English text.",
    "sources_title": "Sources (authoritative text)",
    "updated_label": "Last updated",
}

T_DE = {
    "title": "Compliance-Zuordnung: was wir genau belegen — und wo es aufhört",
    "description": "Zu jeder zitierten Pflicht: die maßgebliche Klausel im Wortlaut, die Datei oder das Signal, das sie beantwortet, und eine ausdrückliche Angabe, wo der Nachweis nur teilweise reicht.",
    "intro": [
        "Dies ist keine Behauptung, Quantum Aether „mache Sie NIS2- oder DORA-konform“. Kein Scanner leistet das; eine Prüferin akzeptiert das nicht.",
        "Was wir tun, ist enger und überprüfbar: Wir erzeugen signierte, zeitgestempelte und unabhängig nachprüfbare Nachweise über den Zustand Ihrer Transport-Kryptografie (TLS) für die geprüften Endpunkte. Jede Zeile unten zitiert die maßgebliche Klausel wörtlich, nennt die Datei bzw. das Signal in unserem System, das sie beantwortet, und sagt klar, wo der Nachweis endet. Die Lücken sind der Punkt — sie machen den Rest glaubwürdig.",
        "Diese Gesetze nennen Post-Quanten-Kryptografie nicht. Sie verlangen Sicherheit nach dem Stand der Technik. Das Krypto-Inventar, das eine Prüferin verlangt, beginnt mit einer Zeile, die wir signieren können: Welche Ihrer Hosts handeln bereits Post-Quanten-Schlüsselaustausch aus — und welche verlassen sich noch auf klassisches TLS.",
    ],
    "col_obligation": "Pflicht (Wortlaut)",
    "col_answer": "Beantwortet durch",
    "col_partial": "Wo der Nachweis nur teilweise reicht",
    "answered_label": "Beantwortet durch",
    "partial_label": "Teilweise",
    "rows": {
        "nis2_h": {
            "how": "Wir beobachten und signieren die tatsächlich ausgehandelte Transport-Kryptografie — TLS-Version, Cipher Suite, Schlüsselaustauschgruppe, ob ein hybrider Post-Quanten-Schlüsselaustausch genutzt wurde — und bewerten sie nach einer veröffentlichten, versionierten Policy. Das Ergebnis ist eine Inventarzeile zum Vorlegen, kein Versprechen.",
            "partial": "Nur Transport (TLS), und nur für die geprüften öffentlichen Endpunkte. Verschlüsselung ruhender Daten, Schlüsselmanagement-Verfahren, interne oder Nicht-TLS-Protokolle und die organisatorischen „Policies und Verfahren“ selbst beobachten wir nicht. Wir liefern den technischen Nachweis, der in diese Policies einfließt, nicht das Policy-Dokument.",
        },
        "nis2_e": {
            "how": "Der Scan erkennt schwache oder veraltete Transport-Konfigurationen und hält sie im signierten Beleg fest; das Monitoring prüft täglich erneut und meldet Änderungen — die Lage wird aufrechterhalten, nicht einmalig behauptet.",
            "partial": "Wir decken eine enge Klasse ab — Schwächen der Transport-Kryptografie. Das ist kein vollständiges Schwachstellenmanagement, keine Anwendungs-SBOM und kein Offenlegungsprozess. Es beantwortet einen Ausschnitt von (e), nicht das Ganze.",
        },
        "nis2_f": {
            "how": "Die Wirksamkeit ist durch Dritte überprüfbar, nicht Vertrauenssache: qa_verify.py baut die Zertifikatskette neu auf und verankert sie an der eigenen vertrauenswürdigen Wurzel, rechnet das Urteil also neu, statt unseres zu wiederholen. Belege bleiben prüfbar, auch nachdem ein Signaturschlüssel außer Dienst ist, weil ausgemusterte öffentliche Schlüssel dauerhaft archiviert werden.",
            "partial": "Wir machen die Wirksamkeit einer Maßnahme — der Transport-Kryptografie — über die Zeit unabhängig messbar. Die Wirksamkeit Ihrer übrigen Risikomanagement-Maßnahmen bewerten wir nicht.",
        },
        "dora_9_2": {
            "how": "Für Daten in Übertragung über TLS ist der Beleg ein signierter Nachweis der ausgehandelten Vertraulichkeit und Integrität des beobachteten Endpunkts, wobei die Zertifikatskette neu berechnet und an unserer eigenen vertrauenswürdigen Wurzel verankert wird, statt dem Aussteller zu glauben.",
            "partial": "Nur „in Übertragung“. Zu Daten „im Ruhezustand“ oder „in Verwendung“ sagen wir nichts, ebenso wenig zu internen Übertragungen; beobachtet wird nur der extern erreichbare TLS-Endpunkt — nicht jeder Weg Ihrer Daten.",
        },
        "dora_9_3": {
            "how": "Der signierte Beleg attestiert die Sicherheit des Transportkanals des beobachteten Endpunkts; der Pilotbericht bindet ein Bündel von Belegen an einen RFC-3161-Zeitstempel, sodass der Nachweis einen unabhängigen Zeitanker hat.",
            "partial": "„Übertragungsweg“ ist hier der erreichte öffentliche TLS-Endpunkt. Interne Übertragungen, Message-Queue- oder Anwendungsschicht-Transport sowie Nicht-TLS-Kanäle sind nicht erfasst.",
        },
    },
    "not_title": "Was dieses Blatt nicht ist",
    "not_items": [
        "Es ist keine Rechtsberatung und kein Konformitätszertifikat.",
        "Es deckt weder Governance, Meldepflichten, Geschäftskontinuität noch Lieferketten- oder Personalkontrollen ab — nur die oben zitierten Transport-Kryptografie-Klauseln.",
        "Es belegt die geprüften Endpunkte zum Zeitpunkt der Prüfung. Es ist eine datierte Zeile in einem Inventar, keine dauerhafte Garantie.",
    ],
    "scope_note": "Zitiert wird jeweils die maßgebliche Klausel des Artikels. Prüfen Sie den vollständigen Wortlaut über die Amtsblatt-Links unten; die zitierte Formulierung ist dem veröffentlichten englischen Text entnommen.",
    "sources_title": "Quellen (maßgeblicher Text)",
    "updated_label": "Zuletzt aktualisiert",
}

T_AR = {
    "title": "ورقة المطابقة: ما الذي نُثبته بالضبط، وأين يتوقف",
    "description": "لكل التزام مُستشهَد به: نص المادة التشغيلي حرفياً، والملف أو الإشارة التي تجيبه، وبيان صريح لأين يكون الدليل جزئياً.",
    "intro": [
        "هذا ليس ادعاءً بأن Quantum Aether «يجعلك ممتثلاً لـNIS2 أو DORA». لا أداة فحص تفعل ذلك، والمدقِّق لن يقبله.",
        "ما نفعله أضيق وقابل للتحقق: نُنتج أدلّة موقَّعة ومؤرَّخة وقابلة لإعادة التحقق بشكل مستقل عن حالة تشفير النقل (TLS) للنقاط التي نفحصها. كل سطر بالأسفل ينقل المادة التشغيلية حرفياً، ويسمّي الملف أو الإشارة في نظامنا التي تجيبها، ويقول صراحةً أين يتوقف الدليل. النواقص هي المقصد — هي ما يجعل الباقي مصدَّقاً.",
        "هذه القوانين لا تذكر التشفير ما بعد الكمومي. تشترط أماناً مواكباً لأحدث التقنيات. حصر التشفير الذي يطلبه المدقِّق يبدأ بسطر نستطيع توقيعه: أيٌّ من خوادمك يتفق فعلاً على تبادل مفاتيح ما بعد كمومي، وأيّها لا يزال يعتمد على TLS الكلاسيكي.",
    ],
    "col_obligation": "الالتزام (حرفياً)",
    "col_answer": "يجيبه",
    "col_partial": "أين يكون الدليل جزئياً",
    "answered_label": "يجيبه",
    "partial_label": "جزئي",
    "rows": {
        "nis2_h": {
            "how": "نرصد ونوقّع تشفير النقل المُتفاوَض فعلاً — إصدار TLS، ومجموعة التشفير، ومجموعة تبادل المفاتيح، وهل استُخدم تبادل مفاتيح هجين ما بعد كمومي — ونُقيّمه وفق سياسة منشورة ومُرقَّمة. النتيجة سطرٌ في حصر التشفير يُسلَّم، لا وعد.",
            "partial": "النقل (TLS) فقط، وللنقاط العامة التي نفحصها فقط. لا نرصد تشفير البيانات الساكنة، ولا إجراءات إدارة المفاتيح، ولا البروتوكولات الداخلية أو غير TLS، ولا «السياسات والإجراءات» التنظيمية نفسها. نعطيك الدليل التقني الذي يغذّي تلك السياسات، لا وثيقة السياسة.",
        },
        "nis2_e": {
            "how": "الفحص يرصد إعدادات النقل الضعيفة أو القديمة ويسجّلها في الإيصال الموقَّع؛ والمراقبة تعيد الفحص يومياً وتنبّه عند التغيّر، فالوضع يُصان لا يُدَّعى مرة واحدة.",
            "partial": "نغطّي فئة ضيّقة — ضعف تشفير النقل. هذا ليس برنامج إدارة ثغرات كاملاً، ولا SBOM للتطبيق، ولا عملية إفصاح. يجيب شريحة من (e)، لا كلها.",
        },
        "nis2_f": {
            "how": "الفعالية قابلة للتحقق من طرف ثالث، لا تؤخذ ثقةً: qa_verify.py يعيد بناء سلسلة الشهادة ويثبّتها على جذره الموثوق الخاص، فيعيد حساب الحكم بدل تكرار حكمنا. والإيصالات تبقى قابلة للتحقق حتى بعد تقاعد مفتاح التوقيع، لأن المفاتيح العامة المتقاعدة تُؤرشَف بشكل دائم.",
            "partial": "نجعل فعالية ضابط واحد — تشفير النقل — قابلة للقياس المستقل عبر الزمن. لا نُقيّم فعالية بقية تدابير إدارة المخاطر لديك.",
        },
        "dora_9_2": {
            "how": "للبيانات أثناء النقل عبر TLS، الإيصال دليل موقَّع على السرية والسلامة المُتفاوَض عليهما للنقطة المرصودة، مع إعادة حساب سلسلة الشهادة وتثبيتها على جذرنا الموثوق بدل تصديق قول المُصدِر.",
            "partial": "«أثناء النقل» فقط. لا نقول شيئاً عن البيانات «الساكنة» أو «قيد الاستخدام»، ولا عن النقل الداخلي، ونرصد فقط نقطة TLS المتاحة خارجياً — لا كل مسار تسلكه بياناتك.",
        },
        "dora_9_3": {
            "how": "الإيصال الموقَّع يشهد بأمان قناة النقل للنقطة المرصودة؛ وتقرير البايلوت يربط حزمة إيصالات بطابع زمني RFC 3161، فيصير للدليل مرتكَز زمني مستقل.",
            "partial": "«وسيلة النقل» هنا هي نقطة TLS العامة التي وصلنا إليها. النقل الداخلي، ونقل طبقة التطبيق أو طوابير الرسائل، والقنوات غير TLS، خارج النطاق.",
        },
    },
    "not_title": "ما ليست هذه الورقة",
    "not_items": [
        "ليست استشارة قانونية، ولا شهادة امتثال.",
        "لا تغطّي الحوكمة ولا الإبلاغ عن الحوادث ولا استمرارية الأعمال ولا ضوابط سلسلة التوريد أو الأفراد — فقط بنود تشفير النقل المُقتبسة أعلاه.",
        "تُثبت النقاط التي فحصناها، في وقت فحصها. هي سطر مؤرَّخ في حصر، لا ضمان دائم.",
    ],
    "scope_note": "الاستشهادات إلى المادة التشغيلية في كل مادة. تحقّق من النص الكامل عبر روابط الجريدة الرسمية أدناه؛ الصياغة المقتبسة منقولة من النص الإنجليزي المنشور.",
    "sources_title": "المصادر (النص المعتمد)",
    "updated_label": "آخر تحديث",
}

TEXT = {"en": T_EN, "de": T_DE, "ar": T_AR}
