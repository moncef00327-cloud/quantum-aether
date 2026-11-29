# -*- coding: utf-8 -*-
"""Timely briefing: the 29 Nov 2026 RSA-2048 break rumor. Manual HTML, not user input."""

SLUG = "is-rsa-2048-broken"

GUIDES = {
    SLUG: {
        "updated": "2026-11-30",
        "en": {
            "title": "Is RSA-2048 broken? What's confirmed, and what to check this week",
            "description": "The 29 November 2026 rumor that a frontier AI lab cracked RSA-2048 is still unconfirmed. What Aaronson, CIRG, Coinbase and CoinDesk actually said, and a three-point TLS checklist you can run for free.",
            "body": """
<p>Published 30 November 2026. This page will be updated if a paper, a factored 2048-bit key, a lab statement, or a CIRG statement appears.</p>

<p><strong>Short answer:</strong> no. As of 30 November 2026 nobody has published evidence that RSA-2048 has been broken: no paper, no factored 2048-bit key, and no confirmation from a lab, from NIST, Google or IBM, or from the new Cryptography Incident Review Group.</p>

<h2>What was claimed</h2>
<p>On 26 November 2026, <a href="https://x.com/franzbruckhoff/status/2125947141730251005" rel="noopener">Franz Bruckhoff posted</a> that there were rumors a frontier AI lab had cracked 2048-bit RSA. On 28 November he <a href="https://x.com/franzbruckhoff/status/2126472666718613584" rel="noopener">posted again</a>, saying he had just come off a call, that the rumors were still circulating, and listing practical hardening steps. On 29 November Elon Musk replied: <q>I've heard this from a few people</q> (<a href="https://x.com/elonmusk/status/2127095392907248028" rel="noopener">the reply</a>). He named no lab, no source and no evidence.</p>

<h2>What is actually confirmed</h2>
<ul>
<li><a href="https://scottaaronson.blog/?p=10387" rel="noopener">Scott Aaronson wrote on 27 November</a> that he has specific information the labs will soon release a major breakthrough in theoretical cryptanalysis, <strong>which will not lead to imminent danger for any currently deployed cryptosystems</strong>. He also wrote that he has heard rumors of more dangerous breaks, but has no specific, actionable information about them.</li>
<li>MIT cryptographer <a href="https://x.com/Vinod_MIT/status/2127039884200468856" rel="noopener">Vinod Vaikuntanathan</a> wrote that recent speculation about AI labs breaking cryptography is in part &quot;blown up&quot; and in part &quot;flat out wrong.&quot; He called for Plan B and Plan C to be ready before Plan A breaks, not for treating the rumor as a proven break.</li>
<li><a href="https://www.coinbase.com/blog/ai-and-cryptography-what-we-know-and-how-we-protect-client-assets" rel="noopener">Coinbase said on 28 November</a> it does not currently believe there is an AI breakthrough that poses an immediate and practical threat to the cryptography modern systems rely on, and that no one has publicly demonstrated a practical break of any major blockchain signature scheme.</li>
<li>The <a href="https://cirg.org/" rel="noopener">Cryptography Incident Review Group</a> (21 cryptographers, including Dan Boneh, Matthew Green, Yael Tauman Kalai, Chris Peikert and Vinod Vaikuntanathan) says it will advise on how to disclose a break and plan for cryptographic resilience. Its first statement is still unpublished: <a href="https://cirg.org/statements/1/" rel="noopener">&quot;This statement has not been published yet.&quot;</a> The site names no incident, lab, algorithm or broken system.</li>
<li><a href="https://www.coindesk.com/tech/2026/11/29/top-cryptographers-form-review-group-as-rumors-swirl-over-ai-breakthroughs-in-encryption" rel="noopener">CoinDesk reported on 29 November</a> that no one has publicly demonstrated that AI can break widely used RSA encryption.</li>
</ul>

<h2>What to check this week</h2>
<p>The rumor does not change the work that was already worth doing. These three checks are exactly what our free scanner reports from a TLS handshake on port 443:</p>
<ol>
<li><strong>TLS version.</strong> Prefer TLS 1.3. Older handshakes are more likely to fall back on static RSA key transport, which has no forward secrecy.</li>
<li><strong>RSA in the certificate chain.</strong> Many sites still present RSA leaf or intermediate certificates, or chain to an RSA CA, even when the session uses elliptic-curve key exchange. That is worth knowing and planning around; it is not, by itself, proof that RSA-2048 has been broken.</li>
<li><strong>Whether the server offers X25519MLKEM768.</strong> This is the hybrid X25519 + ML-KEM key exchange that current Chrome, Firefox and Edge already speak. If your server offers it, browsers can protect session keys against a future quantum computer, and against a later classical break of today's key exchange, without waiting for a confirmed crisis.</li>
</ol>
<p><a class="button-link" href="/?lang=en">Run the free post-quantum TLS check</a> — no account required.</p>

<h2>Harvest now, decrypt later</h2>
<p>Even while this rumor stays unconfirmed, traffic recorded today can be stored and decrypted later if the key exchange is later broken, by a large quantum computer or by some other advance. That is why key exchange should move to a hybrid post-quantum group first. Certificates can wait until CAs and browsers support post-quantum signatures. The longer explanation is in our guide: <a href="/guides/harvest-now-decrypt-later?lang=en">Harvest now, decrypt later: why key exchange comes first</a>.</p>

<h2>NIS2 and NISG evidence for EU readers</h2>
<p>Neither this rumor nor a free handshake check is legal advice. NIS2 (and, in Austria, NISG) expect a documented cryptography policy that keeps pace with the state of the art. A dated scan that shows TLS version, whether the certificate chain still relies on RSA, and whether X25519MLKEM768 is offered is evidence of a current public-endpoint check, not a complete compliance pack. See <a href="/guides/nis2-dora-post-quantum-cryptography?lang=en">what NIS2 and DORA actually require, and where a post-quantum TLS check fits</a>.</p>
<p>If you need a formal evidence bundle for an audit or a supervisory conversation, the <a href="/audit?lang=en">490&nbsp;€ audit</a> is the paid upgrade from the free check.</p>
""",
        },
        "de": {
            "title": "Ist RSA-2048 gebrochen? Was bestätigt ist – und was Sie diese Woche prüfen sollten",
            "description": "Das Gerücht vom 29. November 2026, ein führendes KI-Labor habe RSA-2048 gebrochen, ist weiterhin unbestätigt. Was Aaronson, CIRG, Coinbase und CoinDesk tatsächlich gesagt haben, und eine dreiteilige TLS-Checkliste, die Sie kostenlos ausführen können.",
            "body": """
<p>Veröffentlicht am 30. November 2026. Diese Seite wird aktualisiert, sobald eine Veröffentlichung, ein faktorisierter 2048-Bit-Schlüssel, eine Laborerklärung oder eine CIRG-Stellungnahme vorliegt.</p>

<p><strong>Kurze Antwort:</strong> Nein. Stand 30. November 2026 hat niemand Belege veröffentlicht, dass RSA-2048 gebrochen wurde: kein Paper, kein faktorisierter 2048-Bit-Schlüssel und keine Bestätigung durch ein Labor, durch NIST, Google oder IBM oder durch die neue Cryptography Incident Review Group.</p>

<h2>Was behauptet wurde</h2>
<p>Am 26. November 2026 <a href="https://x.com/franzbruckhoff/status/2125947141730251005" rel="noopener">schrieb Franz Bruckhoff</a>, es gebe Gerüchte, ein Frontier-KI-Labor habe 2048-Bit-RSA gebrochen. Am 28. November <a href="https://x.com/franzbruckhoff/status/2126472666718613584" rel="noopener">wiederholte er das</a> nach einem Telefonat, mit praktischen Absicherungsschritten. Am 29. November antwortete Elon Musk: <q>I've heard this from a few people</q> (<a href="https://x.com/elonmusk/status/2127095392907248028" rel="noopener">die Antwort</a>). Er nannte weder Labor noch Quelle noch Beleg.</p>

<h2>Was tatsächlich bestätigt ist</h2>
<ul>
<li><a href="https://scottaaronson.blog/?p=10387" rel="noopener">Scott Aaronson schrieb am 27. November</a>, er habe konkrete Informationen, dass die Labore bald einen wichtigen Durchbruch in der theoretischen Kryptanalyse veröffentlichen werden, <strong>der jedoch keine unmittelbare Gefahr für heute eingesetzte Kryptosysteme mit sich bringt</strong>. Gerüchte über gefährlichere Brüche nimmt er ernst, hat dazu aber keine konkreten, belastbaren Informationen.</li>
<li>Der MIT-Kryptograf <a href="https://x.com/Vinod_MIT/status/2127039884200468856" rel="noopener">Vinod Vaikuntanathan</a> schrieb, ein Teil der Spekulation über KI-Labore, die Kryptografie brechen, sei aufgeblasen, ein anderer Teil schlicht falsch. Er fordert, Plan B und Plan C bereitzuhalten, bevor Plan A bricht – nicht, das Gerücht als bewiesenen Bruch zu behandeln.</li>
<li><a href="https://www.coinbase.com/blog/ai-and-cryptography-what-we-know-and-how-we-protect-client-assets" rel="noopener">Coinbase erklärte am 28. November</a>, derzeit nicht zu glauben, dass ein KI-Durchbruch eine unmittelbare und praktische Bedrohung für die Kryptografie heutiger Systeme darstellt, und dass öffentlich noch kein praktischer Bruch eines wichtigen Blockchain-Signaturverfahrens gezeigt wurde.</li>
<li>Die <a href="https://cirg.org/" rel="noopener">Cryptography Incident Review Group</a> (21 Kryptografinnen und Kryptografen, darunter Dan Boneh, Matthew Green, Yael Tauman Kalai, Chris Peikert und Vinod Vaikuntanathan) will zu Veröffentlichung, Kommunikation und Resilienz beraten. Die erste Stellungnahme ist noch nicht erschienen: <a href="https://cirg.org/statements/1/" rel="noopener">&quot;This statement has not been published yet.&quot;</a> Die Website nennt keinen Vorfall, kein Labor, keinen Algorithmus und kein gebrochenes System.</li>
<li><a href="https://www.coindesk.com/tech/2026/11/29/top-cryptographers-form-review-group-as-rumors-swirl-over-ai-breakthroughs-in-encryption" rel="noopener">CoinDesk berichtete am 29. November</a>, niemand habe öffentlich gezeigt, dass KI die weit verbreitete RSA-Verschlüsselung brechen kann.</li>
</ul>

<h2>Was Sie diese Woche prüfen sollten</h2>
<p>Das Gerücht ändert nichts an der Arbeit, die schon vorher sinnvoll war. Diese drei Punkte sind genau das, was unser kostenloser Scanner aus einem TLS-Handshake auf Port 443 berichtet:</p>
<ol>
<li><strong>TLS-Version.</strong> Bevorzugen Sie TLS 1.3. Ältere Handshakes fallen eher auf statischen RSA-Schlüsseltransport ohne Forward Secrecy zurück.</li>
<li><strong>RSA in der Zertifikatskette.</strong> Viele Sites legen weiterhin RSA-Blatt- oder Zwischenzertifikate vor oder Ketten zu einer RSA-CA, auch wenn der Sitzungsschlüssel über elliptische Kurven ausgehandelt wird. Das sollte man wissen und einplanen; es beweist für sich genommen nicht, dass RSA-2048 gebrochen ist.</li>
<li><strong>Ob der Server X25519MLKEM768 anbietet.</strong> Das ist der hybride Schlüsselaustausch X25519 + ML-KEM, den aktuelle Chrome-, Firefox- und Edge-Versionen bereits sprechen. Bietet ihn Ihr Server an, können Browser Sitzungsschlüssel gegen einen künftigen Quantencomputer und gegen einen späteren klassischen Bruch des heutigen Schlüsselaustauschs schützen, ohne auf eine bestätigte Krise zu warten.</li>
</ol>
<p><a class="button-link" href="/?lang=de">Kostenlosen Post-Quanten-TLS-Check starten</a> – kein Konto nötig.</p>

<h2>Harvest now, decrypt later</h2>
<p>Auch solange das Gerücht unbestätigt bleibt, kann heute aufgezeichneter Verkehr später entschlüsselt werden, wenn der Schlüsselaustausch – durch einen großen Quantencomputer oder durch einen anderen Fortschritt – bricht. Deshalb sollte der Schlüsselaustausch zuerst auf eine hybride Post-Quanten-Gruppe umgestellt werden. Zertifikate können warten, bis CAs und Browser post-quantum Signaturen unterstützen. Die längere Erklärung steht im Leitfaden: <a href="/guides/harvest-now-decrypt-later?lang=en">Harvest now, decrypt later: why key exchange comes first</a>.</p>

<h2>NIS2- und NISG-Nachweise für Leser in der EU</h2>
<p>Weder dieses Gerücht noch ein kostenloser Handshake-Check ist eine Rechtsberatung. NIS2 (und in Österreich das NISG) erwarten eine dokumentierte Kryptografie-Politik, die dem Stand der Technik folgt. Ein datierter Scan, der TLS-Version, RSA in der Zertifikatskette und das Angebot von X25519MLKEM768 zeigt, ist der Beleg einer aktuellen Prüfung des öffentlichen Endpunkts, kein vollständiges Compliance-Paket. Siehe <a href="/guides/nis2-dora-post-quantum-cryptography?lang=de">was NIS2 und DORA tatsächlich verlangen, und wo ein Post-Quanten-TLS-Check hineinpasst</a>.</p>
<p>Wenn Sie ein formelles Evidenzpaket für eine Prüfung oder ein Aufsichtsgespräch brauchen, ist das <a href="/audit?lang=de">Audit für 490&nbsp;€</a> die kostenpflichtige Erweiterung des kostenlosen Checks.</p>
""",
        },
        "ar": {
            "title": "هل كُسر RSA-2048؟ ما المؤكد، وما الذي تفحصه هذا الأسبوع",
            "description": "إشاعة 29 نوفمبر 2026 عن كسر مختبر ذكاء اصطناعي لخوارزمية RSA-2048 ما زالت غير مؤكدة. ماذا قال Aaronson وCIRG وCoinbase وCoinDesk فعلاً، وثلاث فحوصات TLS يمكنك تشغيلها مجاناً.",
            "body": """
<p>نُشر في 30 نوفمبر 2026. سنحدّث هذه الصفحة إذا ظهر بحث، أو عوامل لعدد 2048 بت، أو بيان من مختبر، أو بيان من مجموعة CIRG.</p>

<p><strong>الجواب المختصر:</strong> لا. حتى 30 نوفمبر 2026 لم ينشر أحد دليلاً على أن RSA-2048 قد كُسر: لا ورقة بحثية، ولا عوامل لمفتاح 2048 بت، ولا تأكيد من مختبر، ولا من NIST أو Google أو IBM، ولا من مجموعة مراجعة حوادث التشفير الجديدة.</p>

<h2>ماذا قيل</h2>
<p>في 26 نوفمبر 2026 <a href="https://x.com/franzbruckhoff/status/2125947141730251005" rel="noopener">نشر Franz Bruckhoff</a> أن هناك إشاعات عن كسر مختبر ذكاء اصطناعي متقدم لتشفير RSA بطول 2048 بت. في 28 نوفمبر <a href="https://x.com/franzbruckhoff/status/2126472666718613584" rel="noopener">عاد ونشر</a> بعد مكالمة، مع خطوات تحصين عملية. في 29 نوفمبر رد إيلون ماسك: <q>I've heard this from a few people</q> (<a href="https://x.com/elonmusk/status/2127095392907248028" rel="noopener">الرد</a>). لم يذكر مختبراً ولا مصدراً ولا دليلاً.</p>

<h2>ما المؤكد فعلاً</h2>
<ul>
<li><a href="https://scottaaronson.blog/?p=10387" rel="noopener">كتب Scott Aaronson في 27 نوفمبر</a> أن لديه معلومات محددة بأن المختبرات ستنشر قريباً تقدماً كبيراً في التحليل النظري للتشفير، <strong>ولن يشكّل خطراً وشيكاً على أنظمة التشفير المستخدمة اليوم</strong>. وقال إنه سمع إشاعات عن كسور أخطر، لكن ليست لديه معلومات محددة أو قابلة للتنفيذ عنها.</li>
<li>كتب عالم التشفير في MIT <a href="https://x.com/Vinod_MIT/status/2127039884200468856" rel="noopener">Vinod Vaikuntanathan</a> أن بعض التكهنات عن كسر مختبرات الذكاء الاصطناعي للتشفير مبالغ فيها، وبعضها خاطئ تماماً. دعا إلى تجهيز خطة بديلة قبل أن تنكسر الخطة الحالية، لا إلى معاملة الإشاعة ككسر مُثبت.</li>
<li><a href="https://www.coinbase.com/blog/ai-and-cryptography-what-we-know-and-how-we-protect-client-assets" rel="noopener">قالت Coinbase في 28 نوفمبر</a> إنها لا تعتقد حالياً أن هناك اختراقاً بالذكاء الاصطناعي يشكّل تهديداً فورياً وعملياً للتشفير الذي تعتمد عليه الأنظمة الحديثة، وإن أحداً لم يُظهر علناً كسراً عملياً لمخطط توقيع رئيسي في سلاسل الكتل.</li>
<li>تقول <a href="https://cirg.org/" rel="noopener">مجموعة مراجعة حوادث التشفير (CIRG)</a> (21 مختصاً، بينهم Dan Boneh وMatthew Green وYael Tauman Kalai وChris Peikert وVinod Vaikuntanathan) إنها ستنصح بكيفية الإفصاح عن كسر والتخطيط للصمود. بيانها الأول ما زال غير منشور: <a href="https://cirg.org/statements/1/" rel="noopener">&quot;This statement has not been published yet.&quot;</a> والموقع لا يسمّي حادثة ولا مختبراً ولا خوارزمية ولا نظاماً مكسوراً.</li>
<li><a href="https://www.coindesk.com/tech/2026/11/29/top-cryptographers-form-review-group-as-rumors-swirl-over-ai-breakthroughs-in-encryption" rel="noopener">نقلت CoinDesk في 29 نوفمبر</a> أنه لم يُظهر أحد علناً أن الذكاء الاصطناعي قادر على كسر تشفير RSA الواسع الاستخدام.</li>
</ul>

<h2>ما الذي تفحصه هذا الأسبوع</h2>
<p>الإشاعة لا تغيّر العمل الذي كان يستحق الإنجاز أصلاً. هذه الفحوصات الثلاث هي بالضبط ما يقدّمه ماسحنا المجاني من مصافحة TLS على المنفذ 443:</p>
<ol>
<li><strong>إصدار TLS.</strong> فضّل TLS 1.3. المصافحات الأقدم أقرب إلى نقل مفاتيح RSA الثابت، وهذا بلا سرية أمامية.</li>
<li><strong>RSA في سلسلة الشهادات.</strong> كثير من المواقع ما زالت تقدّم شهادات RSA أو تتصل بسلطة شهادات RSA، حتى عندما يعتمد تبادل مفاتيح الجلسة على المنحنيات الإهليلجية. هذا يستحق المعرفة والتخطيط، وهو وحده ليس دليلاً على كسر RSA-2048.</li>
<li><strong>هل يقدّم الخادم X25519MLKEM768؟</strong> هذا هو تبادل المفاتيح الهجين X25519 + ML-KEM الذي تتحدث به إصدارات Chrome وFirefox وEdge الحالية. إذا قدّمه خادمك، يمكن للمتصفحات حماية مفاتيح الجلسة من حاسوب كمي مستقبلي، ومن أي كسر تقليدي لاحق لتبادل المفاتيح الحالي، دون انتظار أزمة مؤكدة.</li>
</ol>
<p><a class="button-link" href="/?lang=ar">شغّل فحص TLS المقاوم للكم مجاناً</a> — بلا حساب.</p>

<h2>التنصت اليوم والفك لاحقاً</h2>
<p>حتى لو بقيت الإشاعة غير مؤكدة، يمكن تخزين حركة المرور المسجَّلة اليوم وفكّها لاحقاً إذا كُسر تبادل المفاتيح، بحاسوب كمي كبير أو بتقدم آخر. لذلك ينبغي نقل تبادل المفاتيح أولاً إلى مجموعة هجينة مقاومة للكم. أما الشهادات فيمكن أن تنتظر حتى تدعمها سلطات الشهادات والمتصفحات. الشرح الأطول في دليلنا: <a href="/guides/harvest-now-decrypt-later?lang=ar">احفظ الآن، فُكّ لاحقاً: لماذا يأتي تبادل المفاتيح أولاً</a>.</p>

<h2>أدلة NIS2 وNISG للقرّاء في الاتحاد الأوروبي</h2>
<p>لا هذه الإشاعة ولا فحص المصافحة المجاني استشارة قانونية. تتوقع NIS2 (وفي النمسا NISG) سياسة تشفير موثّقة تواكب أحدث ما في المجال. فحص مؤرَّخ يبيّن إصدار TLS، وما إذا كانت سلسلة الشهادات ما زالت تعتمد على RSA، وما إذا كان X25519MLKEM768 مُقدَّماً، هو دليل على فحص نقطة نهاية عامة حالية، لا حزمة امتثال كاملة. انظر <a href="/guides/nis2-dora-post-quantum-cryptography?lang=ar">ماذا تطلب NIS2 وDORA فعلاً، وأين يناسب فحص TLS المقاوم للكم</a>.</p>
<p>إذا احتجت حزمة أدلة رسمية لتدقيق أو لمحادثة رقابية، فإن <a href="/audit?lang=ar">تدقيق 490&nbsp;€</a> هو الترقية المدفوعة بعد الفحص المجاني.</p>
""",
        },
    }
}

FAQ = {
    SLUG: {
        "en": {
            "short": "<p>No. As of 30 November 2026 the claim that a frontier AI lab cracked RSA-2048 is still an unconfirmed rumor: no paper, no factored 2048-bit key, and no lab or CIRG statement. The useful work this week is to check your public TLS: version, RSA in the certificate chain, and whether the server offers X25519MLKEM768. <a href=\"/?lang=en\">Free check</a>.</p>",
            "faq": [
                ("Did Elon Musk confirm that RSA-2048 was broken?",
                 "<p>No. He replied &quot;I've heard this from a few people&quot; to a post about the rumor. That confirms he had heard the claim, not that a break was demonstrated.</p>"),
                ("What would change this page?",
                 "<p>A factored 2048-bit challenge number or key, a paper with a working method, a lab announcement, or a published CIRG statement. None of those exists as of 30 November 2026. We will update this page if one appears.</p>"),
                ("What can the free scanner show me?",
                 "<p>From a TLS handshake on port 443 it reports the TLS version, whether the certificate chain still relies on RSA, and whether the server offers the hybrid X25519MLKEM768 key exchange. It is not a legal opinion and it does not see internal systems behind a CDN.</p>"),
            ],
        },
        "de": {
            "short": "<p>Nein. Stand 30. November 2026 ist die Behauptung, ein Frontier-KI-Labor habe RSA-2048 gebrochen, ein unbestätigtes Gerücht: kein Paper, kein faktorisierter 2048-Bit-Schlüssel, keine Labor- oder CIRG-Stellungnahme. Sinnvoll ist diese Woche, Ihr öffentliches TLS zu prüfen: Version, RSA in der Zertifikatskette, und ob der Server X25519MLKEM768 anbietet. <a href=\"/?lang=de\">Kostenloser Check</a>.</p>",
            "faq": [
                ("Hat Elon Musk bestätigt, dass RSA-2048 gebrochen wurde?",
                 "<p>Nein. Er antwortete mit &quot;I've heard this from a few people&quot; auf einen Beitrag über das Gerücht. Das bestätigt nur, dass er die Behauptung gehört hat, nicht dass ein Bruch nachgewiesen wurde.</p>"),
                ("Was würde diese Seite ändern?",
                 "<p>Ein faktorisierter 2048-Bit-Schlüssel, ein Paper mit einem funktionierenden Verfahren, eine Labormeldung oder eine veröffentlichte CIRG-Stellungnahme. Nichts davon liegt am 30. November 2026 vor. Wir aktualisieren die Seite, sobald etwas davon erscheint.</p>"),
                ("Was zeigt der kostenlose Scanner?",
                 "<p>Aus einem TLS-Handshake auf Port 443 berichtet er die TLS-Version, ob die Zertifikatskette noch auf RSA beruht, und ob der Server den hybriden Schlüsselaustausch X25519MLKEM768 anbietet. Das ist keine Rechtsauskunft und sieht keine internen Systeme hinter einem CDN.</p>"),
            ],
        },
        "ar": {
            "short": "<p>لا. حتى 30 نوفمبر 2026 تبقى دعوى كسر مختبر ذكاء اصطناعي لـ RSA-2048 إشاعة غير مؤكدة: لا بحث، ولا عوامل لمفتاح 2048 بت، ولا بيان من مختبر أو من CIRG. العمل المفيد هذا الأسبوع هو فحص TLS العام: الإصدار، وRSA في سلسلة الشهادات، وما إذا كان الخادم يقدّم X25519MLKEM768. <a href=\"/?lang=ar\">فحص مجاني</a>.</p>",
            "faq": [
                ("هل أكّد إيلون ماسك أن RSA-2048 قد كُسر؟",
                 "<p>لا. ردّ بـ &quot;I've heard this from a few people&quot; على منشور عن الإشاعة. هذا يؤكد أنه سمع الادعاء، لا أن كسراً قد أُثبت.</p>"),
                ("ما الذي يدفعنا لتحديث هذه الصفحة؟",
                 "<p>عوامل لعدد أو مفتاح 2048 بت، أو ورقة بطريقة تعمل، أو إعلان من مختبر، أو بيان منشور من CIRG. لا شيء من هذا موجود حتى 30 نوفمبر 2026. سنحدّث الصفحة إذا ظهر أحدها.</p>"),
                ("ماذا يُظهر الماسح المجاني؟",
                 "<p>من مصافحة TLS على المنفذ 443 يعرض إصدار TLS، وما إذا كانت سلسلة الشهادات ما زالت تعتمد على RSA، وما إذا كان الخادم يقدّم تبادل المفاتيح الهجين X25519MLKEM768. ليس رأياً قانونياً، ولا يرى الأنظمة الداخلية خلف شبكة توصيل محتوى.</p>"),
            ],
        },
    }
}
