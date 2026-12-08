"""Source-linked post-quantum briefing and deployment compatibility matrix."""
from flask import render_template, url_for

UPDATED = "2026-12-07"

BRIEFING = {
    "en": {
        "title": "Post-quantum briefing: verified changes and next steps",
        "description": "A dated briefing on official PQC standards, Chrome CA trust changes, and government transition guidance, with direct links to check and fix TLS.",
        "h1": "Post-quantum briefing",
        "lead": "A concise, source-linked update for engineers and decision-makers. It separates confirmed dates from recommendations and from measurements of your own endpoint.",
        "reviewed": "Sources reviewed 7 December 2026",
        "items": [
            ("Chrome · 15 March 2027 · certificate authority keys", "Google says Chrome intends to stop trusting CA keys using ECDSA P-256 from this date. Check every CA certificate in the served chain. This concerns certificate-chain authentication; it is separate from the TLS key-exchange group and from the public key in a leaf certificate.", "https://blog.google/security/keeping-https-connections-safe-in-chrome/", "Google Chrome Security Blog"),
            ("ANSSI · sensitive systems by end of 2030", "ANSSI’s 4 December 2026 notice says it recommends migrating sensitive systems by the end of 2030 and calls for hybrid cryptography, inventory work and crypto-agility. This is ANSSI guidance, not a universal legal deadline for every organization.", "https://cyber.gouv.fr/actualites/avis-de-lanssi-sur-avancees-permises-par-lia-et-leur-impact-sur-la-cryptographie/", "ANSSI notice · 4 December 2026"),
            ("NIST · final transition guidance", "NIST published IR 8547 final on 27 October 2026. For covered quantum-vulnerable algorithms at 112-bit strength, the report sets deprecation after 2030 and disallowance after 2035; application-specific guidance may set earlier transitions. FIPS 203, 204 and 205 remain the final ML-KEM, ML-DSA and SLH-DSA standards.", "https://csrc.nist.gov/pubs/ir/8547/final", "NIST IR 8547 final"),
            ("BSI · TR-02102-2", "The 2025 edition recommends TLS 1.2 or 1.3, preferring TLS 1.3, and says quantum-safe TLS mechanisms are still being developed and tested for recommendation. Do not read it as a dated mandate to deploy a particular hybrid group.", "https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TG02102/BSI-TR-02102-2.pdf?__blob=publicationFile&v=10", "BSI TR-02102-2 · 2025 edition"),
            ("OpenSSH · released features and development-branch changes", "OpenSSH 10.6 enables the hybrid ssh-mldsa44-ed25519 signature and server-side WarnWeakCrypto logging; the ML-KEM/X25519 hybrid key exchange has been the default since 10.0. Separately, OpenBSD -current has changed ssh-keygen’s default generated key to ECDSA P-384 and prefers the ML-DSA-44/Ed25519 hybrid signature first. Those latter changes are from the development branch, not a released version. SSH key exchange and signatures are separate from TLS; this site’s TLS scan does not measure SSH. Pin key types in automation and verify your SSH client/server compatibility before rollout; existing Ed25519 keys do not need rotation because of the development change.", "https://www.openssh.org/releasenotes.html", '<a href="https://www.openssh.org/releasenotes.html" rel="noopener">OpenSSH release notes</a> · <a href="https://github.com/openssh/openssh-portable/blob/master/ssh-keygen.1" rel="noopener">current ssh-keygen manual</a> · <a href="https://marc.info/?l=openbsd-cvs&m=179629067868097&w=2" rel="noopener">signature preference commit</a>'),
        ],
        "action_h": "Check the layer the update affects",
        "action_intro": "A TLS scan measures negotiated key exchange. The separate Chrome check examines CA keys in the certificate chain. SSH key exchange and login signatures are a different protocol and are not measured by this TLS scan.",
        "cta_scan": "Check post-quantum TLS",
        "cta_chain": "Check the certificate chain",
        "cta_fix": "Open the configuration generator",
        "note": "This briefing summarizes the linked sources; it is not legal advice. Dates and guidance can change. We record the review date so readers can judge freshness.",
    },
    "ar": {
        "title": "موجز ما بعد الكم: تحديثات موثقة وخطوات عملية",
        "description": "موجز مؤرخ بمصادر رسمية لمعايير PQC وتغييرات ثقة Chrome وإرشادات الانتقال، مع روابط لفحص TLS وإصلاحه.",
        "h1": "موجز ما بعد الكم",
        "lead": "تحديث موجز مرتبط بمصادره للمهندسين وصناع القرار. يميّز بين المواعيد المؤكدة والتوصيات وقياس نقطة TLS الخاصة بك.",
        "reviewed": "مراجعة المصادر: 7 ديسمبر 2026",
        "items": [
            ("Chrome · 15 مارس 2027 · مفاتيح جهات إصدار الشهادات", "تقول Google إن Chrome يعتزم التوقف عن الثقة بمفاتيح جهات إصدار الشهادات التي تستخدم ECDSA P-256 اعتباراً من هذا التاريخ. افحص كل شهادة CA في السلسلة المقدمة. هذا يتعلق بمصادقة سلسلة الشهادة، وهو منفصل عن مجموعة تبادل مفاتيح TLS وعن المفتاح العام في شهادة الموقع النهائية.", "https://blog.google/security/keeping-https-connections-safe-in-chrome/", "مدونة أمن Google Chrome"),
            ("ANSSI · الأنظمة الحساسة بنهاية 2030", "توصي مذكرة ANSSI الصادرة في 4 ديسمبر 2026 بترحيل الأنظمة الحساسة بنهاية 2030، وتدعو إلى التشفير الهجين وجرد الاستخدامات والمرونة التشفيرية. هذه توصية ANSSI وليست موعداً قانونياً عاماً لكل مؤسسة.", "https://cyber.gouv.fr/actualites/avis-de-lanssi-sur-avancees-permises-par-lia-et-leur-impact-sur-la-cryptographie/", "مذكرة ANSSI · 4 ديسمبر 2026"),
            ("NIST · إرشادات الانتقال النهائية", "نشرت NIST النسخة النهائية من IR 8547 في 27 أكتوبر 2026. للخوارزميات المعرّضة للحوسبة الكمومية ذات قوة 112 بت المشمولة، يحدد التقرير إيقاف الاستخدام بعد 2030 والمنع بعد 2035؛ وقد تحدد الإرشادات الخاصة بالتطبيقات انتقالاً أبكر. وتظل FIPS 203 و204 و205 معايير ML-KEM وML-DSA وSLH-DSA النهائية.", "https://csrc.nist.gov/pubs/ir/8547/final", "NIST IR 8547 النهائي"),
            ("BSI · TR-02102-2", "توصي نسخة 2025 باستخدام TLS 1.2 أو 1.3 مع تفضيل TLS 1.3، وتقول إن آليات TLS المقاومة للكم ما تزال قيد التطوير والاختبار قبل التوصية بها. لا تعني الوثيقة وجود موعد إلزامي منشور لنشر مجموعة هجينة بعينها.", "https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TG02102/BSI-TR-02102-2.pdf?__blob=publicationFile&v=10", "BSI TR-02102-2 · نسخة 2025"),
            ("OpenSSH · الإصدار المستقر وتغييرات فرع التطوير", "فعّل OpenSSH 10.6 توقيع ssh-mldsa44-ed25519 الهجين، وأضاف إلى الخادم تسجيل تحذيرات WarnWeakCrypto؛ وكان تبادل مفاتيح ML-KEM/X25519 هو الافتراضي منذ 10.0. على نحو منفصل، غيّر فرع OpenBSD -current نوع المفتاح الذي ينشئه ssh-keygen افتراضياً إلى ECDSA P-384، وجعل توقيع ML-DSA-44/Ed25519 الهجين أول تفضيل. هذه التغييرات الأخيرة في فرع التطوير وليست إصداراً مستقراً. تبادل مفاتيح SSH وتوقيعات الدخول منفصلان عن TLS، وفاحص TLS في هذا الموقع لا يقيس SSH. ثبّت نوع المفتاح في الأتمتة واختبر التوافق قبل التعميم؛ ولا يلزم تدوير مفاتيح Ed25519 الحالية بسبب تغيير فرع التطوير.", "https://www.openssh.org/releasenotes.html", '<a href="https://www.openssh.org/releasenotes.html" rel="noopener">ملاحظات إصدارات OpenSSH</a> · <a href="https://github.com/openssh/openssh-portable/blob/master/ssh-keygen.1" rel="noopener">دليل ssh-keygen في الفرع الحالي</a> · <a href="https://marc.info/?l=openbsd-cvs&m=179629067868097&w=2" rel="noopener">تغيير ترتيب تفضيل التوقيع</a>'),
        ],
        "action_h": "افحص الطبقة التي يتناولها التحديث",
        "action_intro": "يقيس فحص TLS تبادل المفاتيح المتفاوض عليه، وتفحص أداة Chrome المنفصلة مفاتيح جهات الإصدار في سلسلة الشهادة. أما تبادل مفاتيح SSH وتوقيعات تسجيل الدخول فبروتوكول آخر لا يقيسه فاحص TLS هذا.",
        "cta_scan": "افحص TLS لما بعد الكم",
        "cta_chain": "افحص سلسلة الشهادة",
        "cta_fix": "افتح مولّد الإعدادات",
        "note": "يلخص هذا الموجز المصادر المرتبطة ولا يشكل استشارة قانونية. قد تتغير المواعيد والإرشادات؛ لذلك نعرض تاريخ مراجعة المصادر.",
    },
    "de": {
        "title": "Post-Quanten-Briefing: bestätigte Änderungen und nächste Schritte",
        "description": "Datiertes Briefing mit offiziellen Quellen zu PQC-Standards, Chrome-CA-Vertrauen und Migrationshinweisen, mit direkten Links zu TLS-Prüfung und Konfiguration.",
        "h1": "Post-Quanten-Briefing",
        "lead": "Ein knappes, quellenbasiertes Update für Technik und Entscheider. Es trennt bestätigte Termine von Empfehlungen und von der Messung Ihres TLS-Endpunkts.",
        "reviewed": "Quellen geprüft am 7. Dezember 2026",
        "items": [
            ("Chrome · 15. März 2027 · CA-Schlüssel", "Google zufolge will Chrome ab diesem Datum CA-Schlüsseln mit ECDSA P-256 nicht mehr vertrauen. Prüfen Sie alle CA-Zertifikate in der ausgelieferten Kette. Das betrifft die Zertifikatsketten-Authentifizierung, getrennt von der TLS-Schlüsselaustauschgruppe und dem öffentlichen Schlüssel des Serverzertifikats.", "https://blog.google/security/keeping-https-connections-safe-in-chrome/", "Google Chrome Security Blog"),
            ("ANSSI · sensible Systeme bis Ende 2030", "Die ANSSI-Mitteilung vom 4. Dezember 2026 empfiehlt die Migration sensibler Systeme bis Ende 2030 und nennt hybride Kryptografie, Bestandsaufnahme und Kryptoagilität. Das ist eine ANSSI-Empfehlung, keine allgemeine gesetzliche Frist für jedes Unternehmen.", "https://cyber.gouv.fr/actualites/avis-de-lanssi-sur-avancees-permises-par-lia-et-leur-impact-sur-la-cryptographie/", "ANSSI-Mitteilung · 4. Dezember 2026"),
            ("NIST · endgültige Übergangsempfehlung", "NIST veröffentlichte IR 8547 final am 27. Oktober 2026. Für erfasste quantenverwundbare Algorithmen mit 112 Bit Sicherheitsstärke sieht der Bericht eine Abkündigung nach 2030 und ein Verbot nach 2035 vor; anwendungsspezifische Vorgaben können früher wechseln. FIPS 203, 204 und 205 bleiben die finalen Standards für ML-KEM, ML-DSA und SLH-DSA.", "https://csrc.nist.gov/pubs/ir/8547/final", "NIST IR 8547 final"),
            ("BSI · TR-02102-2", "Die Ausgabe 2025 empfiehlt TLS 1.2 oder 1.3, bevorzugt TLS 1.3, und hält fest, dass quantensichere TLS-Verfahren noch entwickelt und getestet werden. Daraus folgt kein datierter Auftrag, eine bestimmte hybride Gruppe einzusetzen.", "https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TG02102/BSI-TR-02102-2.pdf?__blob=publicationFile&v=10", "BSI TR-02102-2 · Ausgabe 2025"),
            ("OpenSSH · stabile Funktionen und Änderungen in -current", "OpenSSH 10.6 aktiviert die hybride Signatur ssh-mldsa44-ed25519 und WarnWeakCrypto-Protokollierung auf dem Server; der hybride ML-KEM/X25519-Schlüsselaustausch ist seit Version 10.0 Standard. Unabhängig davon änderte OpenBSD -current den von ssh-keygen ohne Optionen erzeugten Schlüssel auf ECDSA P-384 und bevorzugt die hybride Signatur ML-DSA-44/Ed25519. Diese letzten Änderungen stammen aus dem Entwicklungszweig und sind keine veröffentlichte stabile Version. SSH-Schlüsselaustausch und Anmeldesignaturen sind getrennt von TLS; dieser TLS-Scanner misst SSH nicht. Legen Sie den Schlüsseltyp in Automatisierungen explizit fest und prüfen Sie die Kompatibilität vor dem Rollout. Vorhandene Ed25519-Schlüssel müssen wegen der Entwicklungsänderung nicht rotiert werden.", "https://www.openssh.org/releasenotes.html", '<a href="https://www.openssh.org/releasenotes.html" rel="noopener">OpenSSH-Versionshinweise</a> · <a href="https://github.com/openssh/openssh-portable/blob/master/ssh-keygen.1" rel="noopener">aktuelles ssh-keygen-Handbuch</a> · <a href="https://marc.info/?l=openbsd-cvs&m=179629067868097&w=2" rel="noopener">Änderung der Signaturpräferenz</a>'),
        ],
        "action_h": "Prüfen Sie die betroffene Schicht",
        "action_intro": "Der TLS-Scan misst den ausgehandelten Schlüsselaustausch. Der separate Chrome-Check prüft CA-Schlüssel in der Zertifikatskette. SSH-Schlüsselaustausch und Anmeldesignaturen sind ein anderes Protokoll und werden von diesem TLS-Scan nicht gemessen.",
        "cta_scan": "Post-Quanten-TLS prüfen",
        "cta_chain": "Zertifikatskette prüfen",
        "cta_fix": "Konfigurationsgenerator öffnen",
        "note": "Dieses Briefing fasst die verlinkten Quellen zusammen und ist keine Rechtsberatung. Termine und Hinweise können sich ändern; deshalb ist das Prüfdatum angegeben.",
    },
}

MATRIX = {
    "en": {
        "title": "Post-quantum TLS compatibility matrix",
        "description": "Version-aware compatibility notes for X25519MLKEM768 across OpenSSL, NGINX, Apache, Cloudflare and AWS CloudFront, with official sources.",
        "h1": "Post-quantum TLS compatibility matrix",
        "lead": "A deployment guide, not a promise about your live configuration. Library version, build options, explicit group lists, TLS policy and CDN path all matter.",
        "reviewed": "Official documentation reviewed 7 December 2026",
        "heads": ["Component", "Current published support", "What to verify", "Official source"],
        "rows": [
            ("OpenSSL 3.5+", "Implements the TLS 1.3 hybrid groups, including X25519MLKEM768. Its built-in default list includes the hybrid group.", "Check the OpenSSL version actually linked and running, loaded providers, system crypto policy, and any application-supplied group list.", '<a href="https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/" rel="noopener">OpenSSL 3.5 groups</a>'),
            ("NGINX + OpenSSL 3.5+", "NGINX uses the OpenSSL default list when no explicit ssl_ecdh_curve overrides it; that default starts with X25519MLKEM768.", "An explicit legacy curve list can remove the hybrid. Check nginx -V and included configuration, then verify an external handshake.", '<a href="https://blog.nginx.org/blog/pqc-nginx" rel="noopener">NGINX guidance</a> · <a href="/guides/enable-x25519mlkem768-nginx?lang=en">our NGINX steps</a>'),
            ("Apache httpd + OpenSSL 3.5+", "Can use OpenSSL’s TLS group configuration through mod_ssl; availability depends on the linked OpenSSL and Apache build.", "Review SSLOpenSSLConfCmd / SSL_CONF settings and the effective group list. A package version alone does not establish what is negotiated.", '<a href="https://httpd.apache.org/docs/2.4/mod/mod_ssl.html" rel="noopener">Apache mod_ssl</a> · <a href="https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/" rel="noopener">OpenSSL groups</a>'),
            ("Cloudflare", "The visitor-to-edge and Cloudflare-to-origin connections are separate. Automatic origin key exchange prefers a supported hybrid group when available; Cloudflare also documents ML-DSA options for origin authentication.", "Check the origin leg independently; a PQ visitor connection to Cloudflare does not prove PQ on the origin connection. A strict hybrid requirement can break origins that lack support.", '<a href="https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-to-origin/" rel="noopener">Cloudflare origin PQC</a>'),
            ("AWS CloudFront", "CloudFront documents X25519MLKEM768 and SecP256r1MLKEM768 for viewer connections, only with TLS 1.3.", "This describes viewer-to-edge negotiation. Check the CloudFront-to-origin connection separately and confirm the configured viewer TLS policy.", '<a href="https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/secure-connections-supported-viewer-protocols-ciphers.html" rel="noopener">AWS CloudFront support</a>'),
        ],
        "caveat_h": "How to use this matrix",
        "caveat": "“Supported” describes published software or provider capability, not a live measurement of your deployment. Vendor versions, distributions, cryptographic policies and user configuration may change the result. Run a handshake check after each change.",
        "cta_check": "Measure your public endpoint",
        "cta_fix": "Generate a server configuration",
        "sources": "Every row links to vendor documentation; our implementation guides are operational examples, not vendor guarantees.",
    },
    "ar": {
        "title": "مصفوفة توافق TLS لما بعد الكم",
        "description": "ملاحظات توافق مرتبطة بالإصدارات لـ X25519MLKEM768 في OpenSSL وNGINX وApache وCloudflare وAWS CloudFront، مع مصادر رسمية.",
        "h1": "مصفوفة توافق TLS لما بعد الكم",
        "lead": "دليل نشر، لا ضمان لإعدادك الحي. إصدار المكتبة وخيارات البناء وقوائم المجموعات الصريحة وسياسة TLS ومسار CDN كلها عوامل مؤثرة.",
        "reviewed": "مراجعة الوثائق الرسمية: 7 ديسمبر 2026",
        "heads": ["المكوّن", "الدعم المنشور حالياً", "ما ينبغي التحقق منه", "المصدر الرسمي"],
        "rows": [
            ("OpenSSL 3.5 فأحدث", "ينفذ مجموعات TLS 1.3 الهجينة، ومنها X25519MLKEM768. وتتضمن قائمة المجموعات الافتراضية المجموعة الهجينة.", "تحقق من إصدار OpenSSL المرتبط والمستخدم فعلياً، ومزوّدات التشفير المحمّلة، وسياسة النظام، وأي قائمة مجموعات يفرضها التطبيق.", '<a href="https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/" rel="noopener">مجموعات OpenSSL 3.5</a>'),
            ("NGINX مع OpenSSL 3.5 فأحدث", "يستخدم NGINX قائمة OpenSSL الافتراضية عند عدم وجود إعداد صريح لـ ssl_ecdh_curve؛ وتبدأ القائمة الافتراضية بـ X25519MLKEM768.", "قد تحذف قائمة منحنيات قديمة وصريحة المجموعة الهجينة. افحص nginx -V والملفات المضمّنة ثم تحقق من مصافحة خارجية.", '<a href="https://blog.nginx.org/blog/pqc-nginx" rel="noopener">إرشادات NGINX</a> · <a href="/guides/enable-x25519mlkem768-nginx?lang=ar">خطواتنا لـ NGINX</a>'),
            ("Apache httpd مع OpenSSL 3.5 فأحدث", "يمكن استخدام إعداد مجموعات TLS في OpenSSL عبر mod_ssl؛ ويتوقف التوفر على نسخة OpenSSL المرتبطة وبناء Apache.", "راجع إعدادات SSLOpenSSLConfCmd / SSL_CONF وقائمة المجموعات الفعلية. رقم إصدار الحزمة وحده لا يثبت المجموعة المتفاوض عليها.", '<a href="https://httpd.apache.org/docs/2.4/mod/mod_ssl.html" rel="noopener">Apache mod_ssl</a> · <a href="https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/" rel="noopener">مجموعات OpenSSL</a>'),
            ("Cloudflare", "اتصال الزائر بطرف Cloudflare واتصال Cloudflare بالأصل منفصلان. يفضّل التفاوض التلقائي مع الأصل مجموعة هجينة إذا كان الأصل يدعمها؛ كما توثق Cloudflare خيارات ML-DSA لمصادقة الأصل.", "افحص اتصال الأصل مستقلاً؛ نجاح اتصال PQ بين الزائر وCloudflare لا يثبت استخدامه مع الأصل. وقد يفشل الاتصال إذا فرضت مجموعة هجينة على أصل لا يدعمها.", '<a href="https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-to-origin/" rel="noopener">PQC من Cloudflare إلى الأصل</a>'),
            ("AWS CloudFront", "توثق AWS دعم X25519MLKEM768 وSecP256r1MLKEM768 لاتصال الزائر بطرف CloudFront، مع TLS 1.3 فقط.", "هذا يخص اتصال الزائر بطرف CDN. افحص اتصال CloudFront بالأصل بشكل منفصل وتحقق من سياسة TLS للزوار.", '<a href="https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/secure-connections-supported-viewer-protocols-ciphers.html" rel="noopener">دعم AWS CloudFront</a>'),
        ],
        "caveat_h": "طريقة استخدام المصفوفة",
        "caveat": "تعني «مدعوم» أن القدرة منشورة للبرنامج أو المزوّد، لا أن إعدادك الحالي قد قيس. قد تغيّر النتيجةَ الإصدارات والتوزيعات والسياسات التشفيرية وإعداداتك. أعد الفحص بعد كل تغيير.",
        "cta_check": "قِس نقطة الاتصال العامة",
        "cta_fix": "ولّد إعداد الخادم",
        "sources": "يرتبط كل صف بوثائق المورّد؛ أدلة التنفيذ لدينا أمثلة عملية وليست ضماناً من المورّد.",
    },
    "de": {
        "title": "Kompatibilitätsmatrix für Post-Quanten-TLS",
        "description": "Versionsbezogene Hinweise zu X25519MLKEM768 in OpenSSL, NGINX, Apache, Cloudflare und AWS CloudFront mit offiziellen Quellen.",
        "h1": "Kompatibilitätsmatrix für Post-Quanten-TLS",
        "lead": "Eine Bereitstellungshilfe, keine Aussage über Ihre Live-Konfiguration. Bibliotheksversion, Build-Optionen, Gruppenlisten, TLS-Richtlinie und CDN-Pfad zählen.",
        "reviewed": "Offizielle Dokumentation geprüft am 7. Dezember 2026",
        "heads": ["Komponente", "Veröffentlichte Unterstützung", "Zu prüfen", "Offizielle Quelle"],
        "rows": [
            ("OpenSSL 3.5+", "Implementiert hybride TLS-1.3-Gruppen einschließlich X25519MLKEM768; die eingebaute Standardliste enthält die hybride Gruppe.", "Prüfen Sie die tatsächlich verknüpfte und laufende OpenSSL-Version, Provider, Systemrichtlinien und anwendungsspezifische Gruppenlisten.", '<a href="https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/" rel="noopener">OpenSSL-Gruppen</a>'),
            ("NGINX + OpenSSL 3.5+", "Ohne explizite Überschreibung von ssl_ecdh_curve nutzt NGINX die OpenSSL-Standardliste, die mit X25519MLKEM768 beginnt.", "Eine alte explizite Gruppenliste kann die hybride Gruppe entfernen. Prüfen Sie nginx -V und eingebundene Konfiguration und messen Sie danach den Handshake.", '<a href="https://blog.nginx.org/blog/pqc-nginx" rel="noopener">NGINX-Hinweise</a> · <a href="/guides/enable-x25519mlkem768-nginx?lang=de">Unsere NGINX-Schritte</a>'),
            ("Apache httpd + OpenSSL 3.5+", "Die TLS-Gruppenkonfiguration von OpenSSL lässt sich über mod_ssl verwenden; entscheidend sind die verknüpfte OpenSSL-Version und der Apache-Build.", "Prüfen Sie SSLOpenSSLConfCmd / SSL_CONF und die wirksame Gruppenliste. Eine Paketversion allein belegt keine ausgehandelte Gruppe.", '<a href="https://httpd.apache.org/docs/2.4/mod/mod_ssl.html" rel="noopener">Apache mod_ssl</a> · <a href="https://docs.openssl.org/3.5/man3/SSL_CTX_set1_curves/" rel="noopener">OpenSSL-Gruppen</a>'),
            ("Cloudflare", "Besucher-zu-Edge und Cloudflare-zu-Origin sind getrennte Verbindungen. Automatischer Origin-Key-Exchange bevorzugt eine unterstützte hybride Gruppe; ML-DSA-Optionen für Origin-Authentifizierung sind ebenfalls dokumentiert.", "Prüfen Sie die Origin-Verbindung separat. PQ zwischen Besucher und Cloudflare belegt kein PQ zum Origin. Eine erzwungene Hybrid-Anforderung kann nicht unterstützte Origins brechen.", '<a href="https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-to-origin/" rel="noopener">Cloudflare PQC zum Origin</a>'),
            ("AWS CloudFront", "AWS dokumentiert X25519MLKEM768 und SecP256r1MLKEM768 für Viewer-Verbindungen, ausschließlich mit TLS 1.3.", "Das gilt für Viewer-zu-Edge. Prüfen Sie die getrennte CloudFront-zu-Origin-Verbindung und die Viewer-TLS-Richtlinie.", '<a href="https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/secure-connections-supported-viewer-protocols-ciphers.html" rel="noopener">AWS CloudFront</a>'),
        ],
        "caveat_h": "So verwenden Sie die Matrix",
        "caveat": "„Unterstützt“ beschreibt eine veröffentlichte Produktfähigkeit, keine Live-Messung Ihrer Konfiguration. Version, Distribution, Kryptorichtlinien und Einstellungen können das Ergebnis ändern. Messen Sie nach Änderungen erneut.",
        "cta_check": "Öffentlichen Endpunkt messen",
        "cta_fix": "Serverkonfiguration erzeugen",
        "sources": "Jede Zeile verweist auf Herstellerdokumentation; unsere Anleitungen sind Praxisbeispiele und keine Herstellergarantie.",
    },
}


def page(kind, lang, base):
    lang = lang if lang in ("en", "ar", "de") else "en"
    data = BRIEFING[lang] if kind == "briefing" else MATRIX[lang]
    route = "site.pqc_briefing_page" if kind == "briefing" else "site.pqc_compatibility_page"
    data = dict(data)
    data["url"] = base + url_for(route, lang=lang)
    return data


def register(bp, deps):
    @bp.get("/pqc-briefing")
    def pqc_briefing_page():
        lang = deps["lang"]()
        data = page("briefing", lang, deps["base"]())
        return render_template("pqc_reference.html", page=data, kind="briefing", lang=lang)

    @bp.get("/pqc-compatibility")
    def pqc_compatibility_page():
        lang = deps["lang"]()
        data = page("compatibility", lang, deps["base"]())
        return render_template("pqc_reference.html", page=data, kind="compatibility", lang=lang)
