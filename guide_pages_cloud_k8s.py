"""Two guides added 2026-12-12: Traefik / Kubernetes ingress / Envoy, and Google Cloud + Azure load balancers.

Facts come only from vendor documentation checked on 2026-12-12 (named at the end of each guide).
Where a vendor publishes nothing (community ingress-nginx image, Azure Application Gateway), the guide says so
and points to a live check instead of guessing.
"""

GUIDES = {
    "traefik-kubernetes-ingress-post-quantum-tls": {
        "updated": "2026-12-12",
        "en": {
            "title": "Post-quantum TLS on Kubernetes: Traefik, NGINX Ingress and Envoy",
            "description": "Which Kubernetes ingress controllers negotiate X25519MLKEM768 out of the box, the one setting that silently turns it off, and how to check your cluster from outside.",
            "body": """
<p>On Kubernetes, TLS usually ends at the ingress controller, not at your application. Whether visitors get a post-quantum key exchange therefore depends on the controller, the TLS library inside its image, and one setting: an explicit curve list.</p>

<h2>Traefik: on by default</h2>
<p>Traefik's documentation states that without any TLS option it negotiates a hybrid post-quantum key exchange with every TLS 1.3 client that offers one, and falls back to a classical key exchange for the rest. Nothing to do, unless someone set <code>curvePreferences</code>.</p>
<p><strong>The trap:</strong> an explicit <code>curvePreferences</code> list replaces the default. If it has no post-quantum group, Traefik stays classical (it logs a warning). Keep a hybrid group first and a classical fallback after it:</p>
<pre dir="ltr">apiVersion: traefik.io/v1alpha1
kind: TLSOption
metadata:
  name: default
spec:
  minVersion: VersionTLS12
  curvePreferences:
    - X25519MLKEM768
    - X25519
    - CurveP256</pre>
<p>Use the exact names. A shortened or misspelled name makes Traefik reject the option with an <code>invalid CurveID</code> error. Traefik's own example sets <code>minVersion: VersionTLS13</code> with only the three hybrid groups; that refuses TLS 1.2 clients, so apply it only to routers where you want that.</p>

<h2>NGINX-based ingress: it is the image's OpenSSL</h2>
<p>nginx negotiates <code>X25519MLKEM768</code> only when it is linked against OpenSSL 3.5 or newer. With OpenSSL 3.5 and no <code>ssl_ecdh_curve</code> line, the default group list already starts with the hybrid group. An explicit <code>ssl_ecdh_curve</code> list replaces that default, exactly like Traefik's <code>curvePreferences</code> (details in the <a href="/guides/enable-x25519mlkem768-nginx?lang=en">nginx guide</a>).</p>
<ul>
<li><strong>F5 NGINX Ingress Controller:</strong> F5 notes that older releases (for example 5.2.1) ship a Debian 12 based default image without post-quantum support, while the Alpine image has it. Check which image tag your Helm values pull.</li>
<li><strong>Community ingress-nginx (kubernetes/ingress-nginx):</strong> its documentation does not state which OpenSSL its images link. Do not assume; measure the live endpoint (below).</li>
</ul>

<h2>Envoy, Istio gateways and service meshes</h2>
<p>Envoy builds on BoringSSL. HashiCorp's Consul documentation lists Envoy 1.37.6, 1.38.4 and 1.39.1 as builds that negotiate <code>X25519MLKEM768</code>, and configures it with an explicit curve list plus TLS 1.3:</p>
<pre dir="ltr">common_tls_context:
  tls_params:
    tls_minimum_protocol_version: TLSv1_3
    tls_maximum_protocol_version: TLSv1_3
    ecdh_curves: ["X25519MLKEM768", "X25519"]</pre>
<p>The same documentation warns that Envoy's upstream maximum can default to TLS 1.2 unless you set it, and a hybrid group needs TLS 1.3. A compatible-looking version number alone is not proof; check the handshake.</p>

<h2>Check from outside the cluster</h2>
<pre dir="ltr">openssl s_client -connect app.example.com:443 -groups X25519MLKEM768 &lt;/dev/null 2&gt;/dev/null | grep -i group</pre>
<p>This needs an OpenSSL 3.5 client. Or run the <a href="/?lang=en">free scan</a> on the public hostname: grade A means TLS 1.3 with a hybrid post-quantum key exchange, and the report flags servers that support the hybrid group but do not prefer it.</p>
<p class="muted small">Sources: Traefik documentation "TLS algorithms"; F5 NGINX blog "Post-Quantum Cryptography (PQC) support in NGINX"; HashiCorp Consul documentation "Configure post-quantum TLS"; checked 2026-12-12.</p>
""",
        },
        "ar": {
            "title": "TLS المقاوم للكم على Kubernetes: ‏Traefik وNGINX Ingress وEnvoy",
            "description": "أي متحكمات Ingress في Kubernetes تتفق على X25519MLKEM768 دون إعداد، والإعداد الوحيد الذي يعطّله بصمت، وكيف تفحص عنقودك من الخارج.",
            "body": """
<p>في Kubernetes ينتهي اتصال TLS عادةً عند متحكم الـ Ingress لا عند تطبيقك. لذلك يتوقف حصول الزوار على تبادل مفاتيح مقاوم للكم على المتحكم، ومكتبة TLS داخل صورته، وإعداد واحد: قائمة المنحنيات الصريحة.</p>

<h2>Traefik: مفعّل افتراضياً</h2>
<p>تذكر وثائق Traefik أنه دون أي خيار TLS يتفق على تبادل مفاتيح هجين مقاوم للكم مع كل عميل TLS 1.3 يعرضه، ويعود إلى التبادل الكلاسيكي مع البقية. لا شيء تفعله، إلا إذا ضبط أحدهم <code>curvePreferences</code>.</p>
<p><strong>الفخ:</strong> قائمة <code>curvePreferences</code> الصريحة تحل محل الافتراضي. إن خلت من مجموعة مقاومة للكم بقي Traefik كلاسيكياً (ويكتب تحذيراً في السجل). ضع المجموعة الهجينة أولاً وبعدها بديلاً كلاسيكياً:</p>
<pre dir="ltr">apiVersion: traefik.io/v1alpha1
kind: TLSOption
metadata:
  name: default
spec:
  minVersion: VersionTLS12
  curvePreferences:
    - X25519MLKEM768
    - X25519
    - CurveP256</pre>
<p>استخدم الأسماء الدقيقة. الاسم المختصر أو الخاطئ يجعل Traefik يرفض الخيار بخطأ <code>invalid CurveID</code>. مثال Traefik نفسه يضع <code>minVersion: VersionTLS13</code> مع المجموعات الهجينة الثلاث فقط، وهذا يرفض عملاء TLS 1.2، فطبّقه فقط على الموجّهات التي تريد فيها ذلك.</p>

<h2>Ingress المبني على NGINX: القرار لـ OpenSSL في الصورة</h2>
<p>لا يتفق nginx على <code>X25519MLKEM768</code> إلا إذا رُبط بـ OpenSSL 3.5 أو أحدث. مع OpenSSL 3.5 ودون سطر <code>ssl_ecdh_curve</code> تبدأ القائمة الافتراضية بالمجموعة الهجينة. أما قائمة <code>ssl_ecdh_curve</code> الصريحة فتحل محل الافتراضي، تماماً مثل <code>curvePreferences</code> في Traefik (التفاصيل في <a href="/guides/enable-x25519mlkem768-nginx?lang=ar">دليل nginx</a>).</p>
<ul>
<li><strong>F5 NGINX Ingress Controller:</strong> تذكر F5 أن الإصدارات الأقدم (مثل 5.2.1) تأتي بصورة افتراضية مبنية على Debian 12 دون دعم ما بعد الكم، بينما صورة Alpine تدعمه. راجع أي وسم صورة تسحبه إعدادات Helm عندك.</li>
<li><strong>ingress-nginx المجتمعي (kubernetes/ingress-nginx):</strong> وثائقه لا تذكر نسخة OpenSSL في صوره. لا تفترض؛ افحص النقطة الحية (أدناه).</li>
</ul>

<h2>Envoy وبوابات Istio وشبكات الخدمات</h2>
<p>يعتمد Envoy على BoringSSL. تذكر وثائق HashiCorp Consul أن إصدارات Envoy ‏1.37.6 و1.38.4 و1.39.1 تتفق على <code>X25519MLKEM768</code>، وتضبطه بقائمة منحنيات صريحة مع TLS 1.3:</p>
<pre dir="ltr">common_tls_context:
  tls_params:
    tls_minimum_protocol_version: TLSv1_3
    tls_maximum_protocol_version: TLSv1_3
    ecdh_curves: ["X25519MLKEM768", "X25519"]</pre>
<p>وتحذّر الوثائق نفسها من أن الحد الأعلى لاتصالات Envoy الصادرة قد يبقى TLS 1.2 ما لم تضبطه، والمجموعة الهجينة تحتاج TLS 1.3. رقم الإصدار وحده ليس دليلاً؛ افحص المصافحة.</p>

<h2>الفحص من خارج العنقود</h2>
<pre dir="ltr">openssl s_client -connect app.example.com:443 -groups X25519MLKEM768 &lt;/dev/null 2&gt;/dev/null | grep -i group</pre>
<p>يحتاج عميل OpenSSL 3.5. أو استخدم <a href="/?lang=ar">الفحص المجاني</a> على اسم المضيف العام: الدرجة A تعني TLS 1.3 مع تبادل مفاتيح هجين، والتقرير يكشف الخوادم التي تدعم المجموعة الهجينة لكنها لا تفضّلها.</p>
<p class="muted small">المصادر: وثائق Traefik «TLS algorithms»، ومدونة F5 NGINX «Post-Quantum Cryptography (PQC) support in NGINX»، ووثائق HashiCorp Consul «Configure post-quantum TLS»؛ راجعناها في 2026-12-12.</p>
""",
        },
        "de": {
            "title": "Post-Quanten-TLS auf Kubernetes: Traefik, NGINX Ingress und Envoy",
            "description": "Welche Kubernetes-Ingress-Controller X25519MLKEM768 ab Werk aushandeln, welche eine Einstellung es still abschaltet und wie Sie Ihren Cluster von außen prüfen.",
            "body": """
<p>Auf Kubernetes endet TLS meist am Ingress-Controller, nicht in Ihrer Anwendung. Ob Besucher einen Post-Quanten-Schlüsselaustausch bekommen, hängt deshalb vom Controller ab, von der TLS-Bibliothek in seinem Image und von einer Einstellung: einer expliziten Kurvenliste.</p>

<h2>Traefik: standardmäßig aktiv</h2>
<p>Laut Traefik-Dokumentation handelt Traefik ohne TLS-Option mit jedem TLS-1.3-Client, der es anbietet, einen hybriden Post-Quanten-Schlüsselaustausch aus; alle anderen bekommen einen klassischen. Es ist nichts zu tun, solange niemand <code>curvePreferences</code> gesetzt hat.</p>
<p><strong>Die Falle:</strong> Eine explizite <code>curvePreferences</code>-Liste ersetzt den Standard. Fehlt darin eine Post-Quanten-Gruppe, bleibt Traefik klassisch (und schreibt eine Warnung ins Log). Hybride Gruppe zuerst, klassischer Fallback danach:</p>
<pre dir="ltr">apiVersion: traefik.io/v1alpha1
kind: TLSOption
metadata:
  name: default
spec:
  minVersion: VersionTLS12
  curvePreferences:
    - X25519MLKEM768
    - X25519
    - CurveP256</pre>
<p>Verwenden Sie die exakten Namen. Ein gekürzter oder falsch geschriebener Name führt zum Fehler <code>invalid CurveID</code>. Das Beispiel in der Traefik-Dokumentation setzt <code>minVersion: VersionTLS13</code> mit nur den drei hybriden Gruppen; das sperrt TLS-1.2-Clients aus, also nur für Router verwenden, bei denen Sie das wollen.</p>

<h2>NGINX-basierter Ingress: entscheidend ist OpenSSL im Image</h2>
<p>nginx handelt <code>X25519MLKEM768</code> nur aus, wenn es gegen OpenSSL 3.5 oder neuer gelinkt ist. Mit OpenSSL 3.5 und ohne <code>ssl_ecdh_curve</code>-Zeile beginnt die Standardliste bereits mit der hybriden Gruppe. Eine explizite <code>ssl_ecdh_curve</code>-Liste ersetzt den Standard, genau wie <code>curvePreferences</code> bei Traefik (Details im <a href="/guides/enable-x25519mlkem768-nginx?lang=de">nginx-Leitfaden</a>).</p>
<ul>
<li><strong>F5 NGINX Ingress Controller:</strong> Laut F5 nutzen ältere Releases (zum Beispiel 5.2.1) ein Debian-12-Standardimage ohne Post-Quanten-Unterstützung; das Alpine-Image hat sie. Prüfen Sie, welchen Image-Tag Ihre Helm-Werte ziehen.</li>
<li><strong>Community ingress-nginx (kubernetes/ingress-nginx):</strong> Die Dokumentation nennt nicht, gegen welches OpenSSL die Images gelinkt sind. Nicht annehmen, sondern den Live-Endpunkt messen (siehe unten).</li>
</ul>

<h2>Envoy, Istio-Gateways und Service Meshes</h2>
<p>Envoy basiert auf BoringSSL. Die HashiCorp-Consul-Dokumentation nennt Envoy 1.37.6, 1.38.4 und 1.39.1 als Builds, die <code>X25519MLKEM768</code> aushandeln, und konfiguriert es mit expliziter Kurvenliste und TLS 1.3:</p>
<pre dir="ltr">common_tls_context:
  tls_params:
    tls_minimum_protocol_version: TLSv1_3
    tls_maximum_protocol_version: TLSv1_3
    ecdh_curves: ["X25519MLKEM768", "X25519"]</pre>
<p>Dieselbe Dokumentation warnt, dass Envoys Upstream-Maximum ohne explizite Einstellung bei TLS 1.2 bleiben kann; eine hybride Gruppe braucht TLS 1.3. Eine passende Versionsnummer allein ist kein Beweis; prüfen Sie den Handshake.</p>

<h2>Von außerhalb des Clusters prüfen</h2>
<pre dir="ltr">openssl s_client -connect app.example.com:443 -groups X25519MLKEM768 &lt;/dev/null 2&gt;/dev/null | grep -i group</pre>
<p>Dafür braucht es einen OpenSSL-3.5-Client. Oder nutzen Sie den <a href="/?lang=de">kostenlosen Check</a> für den öffentlichen Hostnamen: Note A bedeutet TLS 1.3 mit hybridem Post-Quanten-Schlüsselaustausch, und der Bericht markiert Server, die die hybride Gruppe unterstützen, aber nicht bevorzugen.</p>
<p class="muted small">Quellen: Traefik-Dokumentation „TLS algorithms“; F5-NGINX-Blog „Post-Quantum Cryptography (PQC) support in NGINX“; HashiCorp-Consul-Dokumentation „Configure post-quantum TLS“; geprüft am 2026-12-12.</p>
""",
        },
    },
    "google-cloud-azure-post-quantum-tls": {
        "updated": "2026-12-12",
        "en": {
            "title": "Post-quantum TLS on Google Cloud and Azure: Load Balancing, Front Door, App Service",
            "description": "Which Google Cloud and Azure endpoints negotiate X25519MLKEM768 by default, how to opt out or customise it, and where you still have to act yourself.",
            "body": """
<p>Both clouds now offer the hybrid <code>X25519MLKEM768</code> key exchange on their managed front ends. As on <a href="/guides/aws-alb-cloudfront-post-quantum-tls?lang=en">AWS</a>, what visitors get depends on which endpoint terminates TLS, and the hybrid key exchange always covers only the client-facing connection, never the hop to your origin.</p>

<h2>Google Cloud Load Balancing</h2>
<p>Google documents post-quantum key exchange for global external, classic, regional external and internal, and cross-region internal Application Load Balancers, plus global external and classic proxy Network Load Balancers. The load balancer uses it only with clients that advertise TLS 1.3 and <code>X25519MLKEM768</code>; other clients are unaffected.</p>
<p>Google's published rollout: on by default for load balancers from October 2026, with an option on the SSL policy to defer it (<code>DEFERRED</code>) until October 2027, after which it is permanently on. If a scan of your load balancer still shows a classical group, check whether an attached SSL policy defers it.</p>

<h2>Azure Front Door</h2>
<p>Azure Front Door (Standard and Premium) has a TLS key exchange policy. Its <strong>Standard</strong> policy, the default for new and existing profiles, includes <code>X25519MLKEM768</code> and <code>SecP256r1MLKEM768</code>. Custom policies let you choose groups; <code>SecP384r1MLKEM1024</code> is TLS 1.3 only, and a custom policy that still allows TLS 1.2 must keep at least one classical group. Hybrid groups require TLS 1.3 and protect client-to-edge connections only.</p>

<h2>Azure App Service and Azure Functions</h2>
<p>Microsoft announced in December 2026 that compatible TLS 1.3 clients automatically negotiate <code>X25519MLKEM768</code> with App Service and Functions; others fall back to classical key exchange. Availability varies by region and front end during the rollout, and Functions hosted on Azure Container Apps are not included.</p>

<h2>Where you still act yourself</h2>
<ul>
<li><strong>Azure Application Gateway:</strong> we found no Microsoft documentation of post-quantum key exchange as of 2026-12-12. Put Front Door in front, or terminate TLS on a stack with OpenSSL 3.5 behind it.</li>
<li><strong>VMs and containers that terminate TLS themselves</strong> (Compute Engine, AKS, Azure VMs): the cloud has no say; your server and its TLS library decide. See the <a href="/guides/enable-x25519mlkem768-nginx?lang=en">nginx guide</a> and the <a href="/guides/traefik-kubernetes-ingress-post-quantum-tls?lang=en">Kubernetes ingress guide</a>.</li>
</ul>

<h2>Verify</h2>
<pre dir="ltr">openssl s_client -connect www.example.com:443 -groups X25519MLKEM768 &lt;/dev/null 2&gt;/dev/null | grep -i group</pre>
<p>This needs an OpenSSL 3.5 client. Or run the <a href="/?lang=en">free scan</a>: grade A means TLS 1.3 with a hybrid post-quantum key exchange.</p>
<p class="muted small">Sources: Google Cloud documentation "Post-quantum TLS" and "SSL policies overview"; Microsoft Learn "Azure Front Door TLS key exchange policy"; Azure App Service team blog (2026-11-09) and Azure update AZ582748 (2026-12-07); checked 2026-12-12.</p>
""",
        },
        "ar": {
            "title": "TLS المقاوم للكم على Google Cloud وAzure: موازنات التحميل وFront Door وApp Service",
            "description": "أي نقاط Google Cloud وAzure تتفق على X25519MLKEM768 افتراضياً، وكيف تؤجله أو تخصّصه، وأين ما زال عليك التصرف بنفسك.",
            "body": """
<p>السحابتان تعرضان الآن تبادل المفاتيح الهجين <code>X25519MLKEM768</code> على واجهاتهما المُدارة. وكما في <a href="/guides/aws-alb-cloudfront-post-quantum-tls?lang=ar">AWS</a>، يتوقف ما يحصل عليه الزائر على النقطة التي تُنهي TLS، والتبادل الهجين يغطي دائماً اتصال الزائر فقط، لا الاتصال إلى خادمك الأصلي.</p>

<h2>موازنات التحميل في Google Cloud</h2>
<p>توثّق Google تبادل المفاتيح المقاوم للكم لموازنات Application Load Balancer الخارجية العالمية والكلاسيكية والإقليمية الخارجية والداخلية والداخلية عبر المناطق، ولموازنات proxy Network Load Balancer الخارجية العالمية والكلاسيكية. يستخدمه الموازن فقط مع العملاء الذين يعلنون TLS 1.3 و<code>X25519MLKEM768</code>؛ ولا يتأثر غيرهم.</p>
<p>جدول Google المنشور: مفعّل افتراضياً على الموازنات منذ أكتوبر 2026، مع خيار في سياسة SSL لتأجيله (<code>DEFERRED</code>) حتى أكتوبر 2027، ثم يصبح مفعّلاً دائماً. إن أظهر فحص موازنك مجموعة كلاسيكية فراجع إن كانت سياسة SSL المرتبطة تؤجله.</p>

<h2>Azure Front Door</h2>
<p>في Azure Front Door (Standard وPremium) سياسة لتبادل مفاتيح TLS. سياستها <strong>Standard</strong>، وهي الافتراضية للملفات الجديدة والقائمة، تتضمن <code>X25519MLKEM768</code> و<code>SecP256r1MLKEM768</code>. السياسات المخصصة تسمح باختيار المجموعات؛ <code>SecP384r1MLKEM1024</code> لـ TLS 1.3 فقط، والسياسة المخصصة التي تسمح بـ TLS 1.2 يجب أن تبقي مجموعة كلاسيكية واحدة على الأقل. المجموعات الهجينة تحتاج TLS 1.3 وتحمي الاتصال بين العميل والحافة فقط.</p>

<h2>Azure App Service وAzure Functions</h2>
<p>أعلنت Microsoft في ديسمبر 2026 أن عملاء TLS 1.3 المتوافقين يتفقون تلقائياً على <code>X25519MLKEM768</code> مع App Service وFunctions، ويعود غيرهم إلى التبادل الكلاسيكي. يختلف التوفر حسب المنطقة والواجهة أثناء النشر، ولا يشمل Functions المستضافة على Azure Container Apps.</p>

<h2>أين ما زال عليك التصرف</h2>
<ul>
<li><strong>Azure Application Gateway:</strong> لم نجد وثائق من Microsoft عن تبادل مفاتيح مقاوم للكم حتى 2026-12-12. ضع Front Door أمامه، أو أنهِ TLS خلفه على بيئة فيها OpenSSL 3.5.</li>
<li><strong>الأجهزة الافتراضية والحاويات التي تُنهي TLS بنفسها</strong> (Compute Engine وAKS وAzure VMs): لا دور للسحابة؛ خادمك ومكتبة TLS فيه هما من يقرر. انظر <a href="/guides/enable-x25519mlkem768-nginx?lang=ar">دليل nginx</a> و<a href="/guides/traefik-kubernetes-ingress-post-quantum-tls?lang=ar">دليل Ingress في Kubernetes</a>.</li>
</ul>

<h2>التحقق</h2>
<pre dir="ltr">openssl s_client -connect www.example.com:443 -groups X25519MLKEM768 &lt;/dev/null 2&gt;/dev/null | grep -i group</pre>
<p>يحتاج عميل OpenSSL 3.5. أو استخدم <a href="/?lang=ar">الفحص المجاني</a>: الدرجة A تعني TLS 1.3 مع تبادل مفاتيح هجين.</p>
<p class="muted small">المصادر: وثائق Google Cloud «Post-quantum TLS» و«SSL policies overview»؛ وMicrosoft Learn «Azure Front Door TLS key exchange policy»؛ ومدونة فريق Azure App Service (2026-11-09) وتحديث Azure ‏AZ582748 (2026-12-07)؛ راجعناها في 2026-12-12.</p>
""",
        },
        "de": {
            "title": "Post-Quanten-TLS auf Google Cloud und Azure: Load Balancing, Front Door, App Service",
            "description": "Welche Google-Cloud- und Azure-Endpunkte X25519MLKEM768 standardmäßig aushandeln, wie Sie es aufschieben oder anpassen und wo Sie selbst handeln müssen.",
            "body": """
<p>Beide Clouds bieten den hybriden Schlüsselaustausch <code>X25519MLKEM768</code> inzwischen auf ihren verwalteten Frontends an. Wie bei <a href="/guides/aws-alb-cloudfront-post-quantum-tls?lang=en">AWS</a> hängt das Ergebnis davon ab, welcher Endpunkt TLS terminiert, und der hybride Austausch schützt immer nur die Verbindung zum Client, nie die Strecke zu Ihrem Origin.</p>

<h2>Google Cloud Load Balancing</h2>
<p>Google dokumentiert den Post-Quanten-Schlüsselaustausch für globale externe, klassische, regionale externe und interne sowie regionsübergreifende interne Application Load Balancer, außerdem für globale externe und klassische Proxy Network Load Balancer. Der Load Balancer nutzt ihn nur mit Clients, die TLS 1.3 und <code>X25519MLKEM768</code> anbieten; andere Clients sind nicht betroffen.</p>
<p>Googles veröffentlichter Zeitplan: ab Oktober 2026 standardmäßig aktiv, mit einer Option in der SSL-Richtlinie, es bis Oktober 2027 aufzuschieben (<code>DEFERRED</code>); danach dauerhaft aktiv. Zeigt ein Scan Ihres Load Balancers noch eine klassische Gruppe, prüfen Sie, ob eine zugeordnete SSL-Richtlinie es aufschiebt.</p>

<h2>Azure Front Door</h2>
<p>Azure Front Door (Standard und Premium) hat eine TLS-Schlüsselaustausch-Richtlinie. Die Richtlinie <strong>Standard</strong>, Vorgabe für neue und bestehende Profile, enthält <code>X25519MLKEM768</code> und <code>SecP256r1MLKEM768</code>. Benutzerdefinierte Richtlinien erlauben die Auswahl der Gruppen; <code>SecP384r1MLKEM1024</code> gilt nur für TLS 1.3, und eine Richtlinie, die TLS 1.2 erlaubt, muss mindestens eine klassische Gruppe behalten. Hybride Gruppen brauchen TLS 1.3 und schützen nur die Verbindung zwischen Client und Edge.</p>

<h2>Azure App Service und Azure Functions</h2>
<p>Microsoft hat im Dezember 2026 angekündigt, dass kompatible TLS-1.3-Clients mit App Service und Functions automatisch <code>X25519MLKEM768</code> aushandeln; andere fallen auf klassischen Austausch zurück. Die Verfügbarkeit variiert während des Rollouts nach Region und Frontend, und Functions auf Azure Container Apps sind nicht enthalten.</p>

<h2>Wo Sie selbst handeln müssen</h2>
<ul>
<li><strong>Azure Application Gateway:</strong> Bis 2026-12-12 haben wir keine Microsoft-Dokumentation zu Post-Quanten-Schlüsselaustausch gefunden. Front Door vorschalten oder TLS dahinter auf einem Stack mit OpenSSL 3.5 terminieren.</li>
<li><strong>VMs und Container, die TLS selbst terminieren</strong> (Compute Engine, AKS, Azure VMs): Die Cloud entscheidet nicht; Ihr Server und seine TLS-Bibliothek entscheiden. Siehe <a href="/guides/enable-x25519mlkem768-nginx?lang=de">nginx-Leitfaden</a> und <a href="/guides/traefik-kubernetes-ingress-post-quantum-tls?lang=de">Kubernetes-Ingress-Leitfaden</a>.</li>
</ul>

<h2>Prüfen</h2>
<pre dir="ltr">openssl s_client -connect www.example.com:443 -groups X25519MLKEM768 &lt;/dev/null 2&gt;/dev/null | grep -i group</pre>
<p>Dafür braucht es einen OpenSSL-3.5-Client. Oder nutzen Sie den <a href="/?lang=de">kostenlosen Check</a>: Note A bedeutet TLS 1.3 mit hybridem Post-Quanten-Schlüsselaustausch.</p>
<p class="muted small">Quellen: Google-Cloud-Dokumentation „Post-quantum TLS“ und „SSL policies overview“; Microsoft Learn „Azure Front Door TLS key exchange policy“; Blog des Azure-App-Service-Teams (2026-11-09) und Azure-Update AZ582748 (2026-12-07); geprüft am 2026-12-12.</p>
""",
        },
    },
}

RELATED = {
    "traefik-kubernetes-ingress-post-quantum-tls": [
        ("tool", "/tools/post-quantum-tls-checker",
         {"en": "Post-quantum TLS checker", "ar": "فاحص TLS المقاوم للكم", "de": "Post-Quanten-TLS-Checker"}),
        ("guide", "enable-x25519mlkem768-nginx",
         {"en": "Enable X25519MLKEM768 on nginx", "ar": "تفعيل X25519MLKEM768 على nginx", "de": "X25519MLKEM768 in nginx aktivieren"}),
        ("guide", "google-cloud-azure-post-quantum-tls",
         {"en": "Post-quantum TLS on Google Cloud and Azure", "ar": "TLS المقاوم للكم على Google Cloud وAzure", "de": "Post-Quanten-TLS auf Google Cloud und Azure"}),
    ],
    "google-cloud-azure-post-quantum-tls": [
        ("tool", "/tools/post-quantum-tls-checker",
         {"en": "Post-quantum TLS checker", "ar": "فاحص TLS المقاوم للكم", "de": "Post-Quanten-TLS-Checker"}),
        ("guide", "aws-alb-cloudfront-post-quantum-tls",
         {"en": "Post-quantum TLS on AWS", "ar": "TLS المقاوم للكم على AWS"}),
        ("guide", "traefik-kubernetes-ingress-post-quantum-tls",
         {"en": "Post-quantum TLS on Kubernetes ingress", "ar": "TLS المقاوم للكم على Ingress في Kubernetes", "de": "Post-Quanten-TLS auf Kubernetes-Ingress"}),
    ],
    "aws-alb-cloudfront-post-quantum-tls": [
        ("tool", "/tools/post-quantum-tls-checker",
         {"en": "Post-quantum TLS checker", "ar": "فاحص TLS المقاوم للكم"}),
        ("guide", "google-cloud-azure-post-quantum-tls",
         {"en": "Post-quantum TLS on Google Cloud and Azure", "ar": "TLS المقاوم للكم على Google Cloud وAzure"}),
        ("guide", "traefik-kubernetes-ingress-post-quantum-tls",
         {"en": "Post-quantum TLS on Kubernetes ingress", "ar": "TLS المقاوم للكم على Ingress في Kubernetes"}),
    ],
}
