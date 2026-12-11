# legal.py
# الصفحات القانونية للنمسا (Impressum، Datenschutz، AGB) بالألمانية والإنجليزية.
# كل بيان شخصي أو تجاري غير معروف بعد مكتوب كخانة [بين قوسين] ليملأها صاحب الموقع.
# المحتوى HTML مكتوب هنا يدوياً، لا يأتي من المستخدم.

P = '<mark class="placeholder">[{}]</mark>'
OWNER = "Omer Alsaloum"
ADDRESS = "Sparkaßen 11/12, 5280 Braunau am Inn, Österreich"
ADDRESS_EN = "Sparkaßen 11/12, 5280 Braunau am Inn, Austria"
EMAIL = '<a href="mailto:omer.alsaloum@icloud.com">omer.alsaloum@icloud.com</a>'

PAGES = {
    "impressum": {
        "de": {
            "title": "Impressum",
            "body": f"""
<p>Angaben gemäß § 5 E-Commerce-Gesetz (ECG) und Offenlegung gemäß § 25 Mediengesetz (MedienG).</p>
<h2>Medieninhaber und Diensteanbieter</h2>
<p>{OWNER}<br>{ADDRESS}</p>
<p>E-Mail: {EMAIL}</p>
<h2>Unternehmensangaben</h2>
<ul>
<li>Unternehmensgegenstand: IT-Dienstleistungen; Betrieb eines Online-Dienstes zur Prüfung der Post-Quanten-Bereitschaft von TLS-Verbindungen</li>
<li>Umsatzsteuer: Kleinunternehmer gemäß § 6 Abs. 1 Z 27 UStG; keine UID-Nummer</li>
<li>Nicht im Firmenbuch eingetragen</li>
</ul>
<h2>Blattlinie (§ 25 Abs. 4 MedienG)</h2>
<p>Information über Post-Quanten-Kryptographie und TLS-Sicherheit sowie Angebot eines Prüf- und Überwachungsdienstes.</p>
""",
        },
        "en": {
            "title": "Imprint (Impressum)",
            "body": f"""
<p>Information pursuant to § 5 Austrian E-Commerce Act (ECG) and disclosure pursuant to § 25 Media Act (MedienG).</p>
<h2>Media owner and service provider</h2>
<p>{OWNER}<br>{ADDRESS_EN}</p>
<p>Email: {EMAIL}</p>
<h2>Business details</h2>
<ul>
<li>Business purpose: IT services; operation of an online service that checks the post-quantum readiness of TLS connections</li>
<li>VAT: small business under § 6(1)(27) UStG; no VAT ID</li>
<li>Not registered in the company register (Firmenbuch)</li>
</ul>
<h2>Editorial policy (§ 25(4) MedienG)</h2>
<p>Information about post-quantum cryptography and TLS security, and a scanning and monitoring service.</p>
<p class="muted small">In case of doubt the German version applies.</p>
""",
        },
    },
    "datenschutz": {
        "de": {
            "title": "Datenschutzerklärung",
            "body": f"""
<h2>1. Verantwortlicher</h2>
<p>{OWNER}, {ADDRESS}, E-Mail: {EMAIL}</p>

<h2>2. Hosting</h2>
<p>Die Website läuft auf einem Server der The Constant Company, LLC („Vultr“, USA) im Rechenzentrum London, Vereinigtes Königreich. Für das Vereinigte Königreich besteht ein Angemessenheitsbeschluss der EU-Kommission. Auftragsverarbeitungsvertrag nach Art. 28 DSGVO: abgeschlossen (Data Processing Agreement von Vultr).</p>

<h2>3. Server-Protokolle</h2>
<p>Bei jedem Aufruf speichert der Server IP-Adresse, Datum und Uhrzeit, aufgerufene Adresse, Referrer und Browserkennung. Zweck: Betrieb und Sicherheit der Website. Rechtsgrundlage: Art. 6 Abs. 1 lit. f DSGVO. Löschung spätestens nach 14 Tagen.</p>

<h2>4. TLS-Prüfung</h2>
<p>Wenn Sie eine Domain prüfen, speichern wir den Domainnamen und das Prüfergebnis. Ihre IP-Adresse speichern wir nicht im Klartext, sondern nur als verschlüsselten Hashwert (HMAC), um Missbrauch durch zu viele Anfragen zu begrenzen. Die Zählung der Anfragen wird nach 24 Stunden gelöscht. Rechtsgrundlage: Art. 6 Abs. 1 lit. b und f DSGVO.</p>
<p>Prüfergebnisse sind öffentlich: Jedes Ergebnis ist über seinen Link abrufbar, und das jeweils neueste Ergebnis einer Domain erscheint auf den öffentlichen Seiten /scan/&lt;Domain&gt;, /verify/&lt;Domain&gt; und im Prüf-Badge. Ergebnisse unserer wöchentlichen Messung bekannter Websites werden auf /site/&lt;Domain&gt; veröffentlicht. Ein Ergebnis enthält nur technische Angaben zur geprüften Domain (z. B. TLS-Version, Schlüsselaustausch, Zertifikat), keine Angaben zu Ihrer Person.</p>
<p>KI-Assistenten und Agenten (MCP unter /mcp und /mcp/free, A2A unter /a2a, API unter /api/v1) erhalten dieselben Daten. Dabei erhalten wir nur den Werkzeugaufruf mit seinen Parametern (z. B. den Domainnamen), nicht den Inhalt Ihrer Unterhaltung mit dem Assistenten. Für Aufrufe gelten die Regeln dieses Abschnitts und der Server-Protokolle.</p>

<h2>5. Reichweitenmessung ohne Cookies</h2>
<p>Für Besucherstatistiken speichern wir pro Seitenaufruf Datum, aufgerufene Seite und die Domain der verweisenden Website. Ausgewählte Interaktionen (z. B. Scan gestartet, Ergebnis angezeigt oder Tarif-CTA geklickt) speichern wir als Ereignisnamen, Sprache und zufällig zugewiesene Angebotsvariante; eingegebene Formularwerte erfassen wir in diesen Ereignissen nicht. Seitenaufrufe und Ereignisse verwenden einen täglich wechselnden Hashwert aus IP-Adresse und Browserkennung. Daraus lässt sich weder Ihre IP-Adresse ableiten noch ein Besuch über mehrere Tage verknüpfen. Es werden keine Cookies gesetzt. Speicherdauer: 180 Tage. Rechtsgrundlage: Art. 6 Abs. 1 lit. f DSGVO.</p>

<h2>6. Cookies</h2>
<p>Unsere Website setzt für Besucher grundsätzlich keine Cookies. Nur der Betreiber erhält nach Anmeldung im Verwaltungsbereich ein technisch notwendiges Cookie. Der PayPal-Bezahlknopf (siehe Punkt 7) kann eigene Cookies setzen.</p>
<p>Ausnahme Partnerprogramm: Kommen Sie über den Link eines Partners (…?ref=CODE), wird beim Aufruf des Links ein First-Party-Cookie „qa_ref“ mit dem Partnercode für 60 Tage gespeichert. Es dient ausschließlich dazu, dem Partner eine Provision zuzuordnen, falls Sie Kunde werden; wir erfassen dann bei Bestellung, Audit oder Abo den Partnercode. Sie können das Cookie jederzeit in Ihrem Browser löschen. Außerdem zählen wir anonym, wie oft ein Partnerlink pro Tag aufgerufen wurde.</p>
<p>Bewerbungen für das Partnerprogramm (Name, E-Mail, Beschreibung, Website, Auszahlungsweg) speichern wir zur Durchführung der Partnerschaft und zur Abrechnung der Provisionen (Art. 6 Abs. 1 lit. b DSGVO), abgelehnte Bewerbungen höchstens 12 Monate, Abrechnungsdaten gemäß den steuerlichen Aufbewahrungsfristen.</p>

<h2>7. Zahlungen über PayPal</h2>
<p>Zahlungen wickelt PayPal (Europe) S.à r.l. et Cie, S.C.A., 22-24 Boulevard Royal, L-2449 Luxemburg, ab. Auf der Ergebnis- und der Abo-Seite wird der PayPal-Bezahlknopf von Servern von PayPal geladen; dabei wird Ihre IP-Adresse an PayPal übertragen. Bei einer Zahlung übermitteln wir Betrag und Bestellreferenz. Rechtsgrundlage: Art. 6 Abs. 1 lit. b DSGVO. Datenschutzhinweise von PayPal: <a href="https://www.paypal.com/at/legalhub/privacy-full" rel="nofollow">paypal.com/at/legalhub/privacy-full</a>.</p>

<p>Bei einem Subdomain-Audit verarbeiten wir Firmenname, Name und geschäftliche E-Mail der Kontaktperson, vollständige Rechnungsanschrift, Hauptdomain, die Zeitpunkte der Bestätigung als Unternehmen, der AGB-Zustimmung und der Kontaktzustimmung, PayPal-Bestell- und Zahlungsreferenz, Rechnungsnummer, Rechnung, den Prüfbericht sowie die Ergebnisse der öffentlichen TLS-Prüfung (gefundene Subdomains mit TLS-Version und Schlüsselaustausch). Zweck sind Vertragserfüllung, Rechnungslegung und die Zustellung des Berichts (Art. 6 Abs. 1 lit. b und c DSGVO). Rechnung und Buchhaltungsdaten bewahren wir sieben Jahre auf (§ 132 BAO). Die Kontaktzustimmung betrifft nur E-Mails zur Durchführung und Zustellung des beauftragten Audits, keine Werbung.</p>

<h2>7a. Zahlungen mit USDT/USDC</h2>
<p>Wenn Sie den Bericht mit einer Kryptowährung (USDT auf Polygon oder USDC auf Arbitrum) bezahlen, speichern wir die Transaktionskennung (Transaction-Hash) und den Betrag zu Ihrer Bestellung. Zur Prüfung der Zahlung fragt unser Server öffentliche Blockchain-Knoten (u. a. Allnodes/PublicNode, dRPC, Offchain Labs) nach dieser Transaktion ab; dabei wird nur die Transaktionskennung übermittelt. Rechtsgrundlage: Art. 6 Abs. 1 lit. b DSGVO. Bitte beachten Sie: Transaktionen auf einer Blockchain, einschließlich Ihrer Absenderadresse, sind öffentlich und dauerhaft einsehbar und können von uns nicht gelöscht werden. Die Zahlung geht an ein Einzahlungskonto bei einer Kryptobörse (Binance bzw. OKX).</p>

<h2>8. Überwachungs-Abonnement</h2>
<p>Für ein Abonnement speichern wir Ihre E-Mail-Adresse, den Tarif, die PayPal-Abonnement-ID, die von Ihnen eingetragenen Domains, deren Prüfergebnisse, ein datiertes Protokoll jeder Prüfung (bis zu 400 Tage), Benachrichtigungen und die Angebotsvariante, über die die Anmeldung erfolgte, zur aggregierten Produktmessung. Rechtsgrundlage: Art. 6 Abs. 1 lit. b DSGVO für den Dienst und Art. 6 Abs. 1 lit. f DSGVO für die aggregierte Produktmessung. Die Daten werden nach Vertragsende gelöscht, soweit keine gesetzlichen Aufbewahrungspflichten bestehen (Buchhaltungsunterlagen: 7 Jahre gemäß § 132 BAO).</p>
<p>Kostenloser Überwachungstest: Wir speichern Ihre E-Mail-Adresse, die eingetragenen Domains, deren Prüfergebnisse und Benachrichtigungen, einen gesalzenen Hash Ihrer Verbindung zur Missbrauchsbegrenzung sowie die Angebotsvariante zur aggregierten Produktmessung. Rechtsgrundlage: Art. 6 Abs. 1 lit. b DSGVO für den angeforderten Test und Art. 6 Abs. 1 lit. f DSGVO für die aggregierte Produktmessung. Folgt kein Abonnement, werden diese Daten 90 Tage nach Testende gelöscht.</p>
<p>Kostenlose Änderungsbenachrichtigung: Wenn Sie auf einer Ergebnisseite „Benachrichtigen“ wählen, speichern wir Ihre E-Mail-Adresse und die Domain, um diese wöchentlich zu prüfen und Sie bei Änderungen zu informieren. Rechtsgrundlage: Ihre Einwilligung (Art. 6 Abs. 1 lit. a DSGVO), bestätigt per Link (Double-Opt-in). Unbestätigte Anfragen löschen wir nach 7 Tagen. Sie können die Einwilligung jederzeit über den Link in jeder E-Mail widerrufen; Ihre Adresse wird dann sofort gelöscht.</p>

<h2>8a. Sprachassistent (Anruf per Telefon oder Website)</h2>
<p>Wenn Sie unseren Sprachassistenten nutzen (Schaltfläche „Hilfe anrufen“ auf der Anrufseite oder telefonisch), zeichnen wir das Audio nicht auf. Wir speichern eine schriftliche Zusammenfassung des Anrufs (Name, Firma, E-Mail oder Telefonnummer, Ihr Anliegen) sowie den Zeitpunkt, um Ihre Anfrage zu bearbeiten und Sie zu kontaktieren. Rechtsgrundlage: Art. 6 Abs. 1 lit. b und f DSGVO. Die Sprachverbindung erfolgt über LiveKit, Inc. (USA); Grundlage der Übermittlung sind die Standardvertragsklauseln der EU-Kommission.</p>

<h2>9. E-Mail-Versand</h2>
<p>E-Mails (Zugangslink, Benachrichtigungen) versenden wir über Resend, Inc., USA. Dabei werden E-Mail-Adresse und Nachrichteninhalt übermittelt. Grundlage der Übermittlung in die USA: Standardvertragsklauseln der EU-Kommission (Durchführungsbeschluss (EU) 2021/914, Modul 2) im Auftragsverarbeitungsvertrag von Resend.</p>

<h2>10. Ihre Rechte</h2>
<p>Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch. Schreiben Sie dazu an {EMAIL}. Sie können sich außerdem bei der Österreichischen Datenschutzbehörde beschweren: Barichgasse 40-42, 1030 Wien, <a href="https://www.dsb.gv.at" rel="nofollow">www.dsb.gv.at</a>.</p>

<p class="muted small">Stand: November 2026</p>
""",
        },
        "en": {
            "title": "Privacy policy",
            "body": f"""
<h2>1. Controller</h2>
<p>{OWNER}, {ADDRESS_EN}, email: {EMAIL}</p>

<h2>2. Hosting</h2>
<p>The website runs on a server of The Constant Company, LLC ("Vultr", USA) in a London data centre, United Kingdom. The United Kingdom is covered by an EU Commission adequacy decision. Data processing agreement under Art. 28 GDPR: in place (Vultr Data Processing Agreement).</p>

<h2>3. Server logs</h2>
<p>For every request the server stores the IP address, date and time, requested address, referrer and browser identifier. Purpose: operating and securing the website. Legal basis: Art. 6(1)(f) GDPR. Deleted after at most 14 days.</p>

<h2>4. TLS scan</h2>
<p>When you scan a domain we store the domain name and the result. We do not store your IP address in clear text, only a keyed hash (HMAC) used to limit abuse through excessive requests. The request count is deleted after 24 hours. Legal basis: Art. 6(1)(b) and (f) GDPR.</p>
<p>Scan results are public: every result can be opened via its link, and the latest result for a domain appears on the public pages /scan/&lt;domain&gt;, /verify/&lt;domain&gt; and in the badge. Results of our weekly measurement of well-known websites are published on /site/&lt;domain&gt;. A result contains only technical data about the scanned domain (e.g. TLS version, key exchange, certificate), no data about you.</p>
<p>AI assistants and agents (MCP at /mcp and /mcp/free, A2A at /a2a, API at /api/v1) receive the same data. We receive only the tool call and its parameters (e.g. the domain name), not the content of your conversation with the assistant. Calls are handled under the rules of this section and of the server logs section.</p>

<h2>5. Cookie-free visitor statistics</h2>
<p>For visitor statistics we store the date, page and referring-site domain for each page view. Selected interactions (such as scan started, result viewed or plan CTA clicked) are stored as event names, language and a randomly assigned offer variant; entered form values are not included in these events. Page views and events use a daily changing hash of IP address and browser identifier. It cannot be used to recover your IP address or link visits across days. No cookies are set. Retention: 180 days. Legal basis: Art. 6(1)(f) GDPR.</p>

<h2>6. Cookies</h2>
<p>As a rule our website sets no cookies for visitors. Only the operator receives a technically necessary cookie after logging in to the admin area. The PayPal button (see section 7) may set its own cookies.</p>
<p>Exception, partner programme: if you arrive via a partner's link (…?ref=CODE), opening the link sets a first-party cookie "qa_ref" containing the partner code for 60 days. Its only purpose is to credit the partner with a commission if you become a customer; we then record the partner code with your order, audit or subscription. You can delete this cookie in your browser at any time. We also count anonymously how often a partner link was opened per day.</p>
<p>Partner programme applications (name, e-mail, description, website, payout method) are stored to run the partnership and settle commissions (Art. 6(1)(b) GDPR); rejected applications for at most 12 months, accounting data for the statutory tax retention periods.</p>

<h2>7. Payments via PayPal</h2>
<p>Payments are processed by PayPal (Europe) S.à r.l. et Cie, S.C.A., 22-24 Boulevard Royal, L-2449 Luxembourg. On the result and subscription pages the PayPal button is loaded from PayPal's servers, which transmits your IP address to PayPal. For a payment we transmit the amount and order reference. Legal basis: Art. 6(1)(b) GDPR. PayPal's privacy notice: <a href="https://www.paypal.com/at/legalhub/privacy-full" rel="nofollow">paypal.com/at/legalhub/privacy-full</a>.</p>

<p>For a subdomain audit we process the company name, contact name and business email, full billing address, primary domain, the timestamps of the business-buyer confirmation, the AGB acceptance and the service-contact consent, PayPal order and payment references, invoice number, invoice, the audit report and the public TLS results (discovered subdomains with TLS version and key exchange). We use them to perform the contract, issue the invoice and deliver the report (Art. 6(1)(b) and (c) GDPR). Invoices and accounting records are kept for seven years (§ 132 BAO). The contact consent covers only emails needed to perform and deliver the ordered audit, not advertising.</p>

<h2>7a. Payments with USDT/USDC</h2>
<p>If you pay for the report with a cryptocurrency (USDT on Polygon or USDC on Arbitrum), we store the transaction hash and amount with your order. To check the payment our server queries public blockchain nodes (including Allnodes/PublicNode, dRPC and Offchain Labs) for this transaction; only the transaction hash is transmitted. Legal basis: Art. 6(1)(b) GDPR. Please note: blockchain transactions, including your sending address, are public and permanent and cannot be deleted by us. The payment goes to a deposit account at a crypto exchange (Binance or OKX).</p>

<h2>8. Monitoring subscription</h2>
<p>For a subscription we store your email address, plan, PayPal subscription ID, the domains you add, their scan results, a dated log of every check (kept for up to 400 days), alerts and the offer variant that led to signup for aggregate product measurement. Legal basis: Art. 6(1)(b) GDPR for the service and Art. 6(1)(f) GDPR for aggregate product measurement. The data are deleted after the contract ends unless statutory retention applies (accounting records: 7 years under § 132 BAO).</p>
<p>Free monitoring trial: we store your email address, the domains you add, their scan results and alerts, a salted hash of your connection to limit abuse, and the offer variant that led to signup for aggregate product measurement. Legal basis: Art. 6(1)(b) GDPR (providing the trial you requested) and Art. 6(1)(f) GDPR for aggregate product measurement. If no subscription follows, these data are deleted 90 days after the trial ends.</p>
<p>Free change alert: if you choose "Notify me" on a result page, we store your email address and the domain to check it weekly and tell you about changes. Legal basis: your consent (Art. 6(1)(a) GDPR), confirmed by a link (double opt-in). Unconfirmed requests are deleted after 7 days. You can withdraw consent at any time with the link in every email; your address is then deleted immediately.</p>

<h2>8a. Voice assistant (phone or website call)</h2>
<p>When you use our voice assistant (the "Call for help" button on the call page, or by phone), we do not record the audio. We keep a written summary of the call (name, company, email or phone number, your request) and the time, in order to follow up on your request and contact you. Legal basis: Art. 6(1)(b) and (f) GDPR. The voice connection is provided via LiveKit, Inc. (USA); the transfer is based on the EU Commission's standard contractual clauses.</p>

<h2>9. Email delivery</h2>
<p>Emails (access link, alerts) are sent through Resend, Inc., USA, which receives the email address and message content. Basis for the transfer to the USA: the EU Commission's standard contractual clauses (Implementing Decision (EU) 2021/914, Module 2) in Resend's data processing addendum.</p>

<h2>10. Your rights</h2>
<p>You have the right of access, rectification, erasure, restriction of processing, data portability and objection. Write to {EMAIL}. You may also lodge a complaint with the Austrian Data Protection Authority: Barichgasse 40-42, 1030 Vienna, <a href="https://www.dsb.gv.at" rel="nofollow">www.dsb.gv.at</a>.</p>

<p class="muted small">Last updated: November 2026. In case of doubt the German version applies.</p>
""",
        },
    },
    "agb": {
        "de": {
            "title": "Allgemeine Geschäftsbedingungen (AGB)",
            "body": f"""
<h2>1. Geltungsbereich</h2>
<p>Diese AGB gelten für alle Leistungen von {OWNER} (im Folgenden „Anbieter“) über die Website ather-quantum.com.</p>

<h2>2. Leistungen</h2>
<ul>
<li><strong>Kostenlose Prüfung:</strong> Zusammenfassung der TLS-Konfiguration einer öffentlichen Domain (Note, TLS-Version, Schlüsselaustausch, Zertifikat).</li>
<li><strong>Vollständiger Bericht:</strong> einmalig 49 USD je geprüfter Domain.</li>
<li><strong>Agenturpaket:</strong> einmalig 199 EUR für 10 vollständige Berichte zu frei wählbaren Domains, ohne Ablaufdatum. Jeder Bericht wird bei Nutzung eines Guthabens auf der privaten Paketseite sofort erstellt.</li>
<li><strong>Überwachung Starter:</strong> 29 EUR pro Monat, bis zu 10 Domains, tägliche Prüfung und E-Mail-Benachrichtigungen.</li>
<li><strong>Überwachung Business:</strong> 99 EUR pro Monat, bis zu 100 Domains, tägliche Prüfung und E-Mail-Benachrichtigungen.</li>
<li><strong>Subdomain-Audit für kleine Unternehmen:</strong> einmalig 490 EUR je Unternehmen und Hauptdomain, nur für Unternehmer. Enthalten sind die Ermittlung öffentlicher Subdomains aus Certificate-Transparency-Logs (bis zu 200 Namen), die einmalige Prüfung jedes Hosts auf Port 443 (TLS-Version, Schlüsselaustausch, Post-Quanten-Unterstützung), eine vollständige Prüfung der Hauptdomain und ein datierter PDF-Bericht mit allen gefundenen Subdomains und ihren Ergebnissen. Die Prüfung startet automatisch nach bestätigter Zahlung; der Bericht wird automatisch an die angegebene E-Mail-Adresse gesendet, sobald die Prüfung abgeschlossen ist, in der Regel innerhalb einer Stunde. Scheitert der automatische Versand, liefern wir den Bericht innerhalb von drei Werktagen.</li>
<li><strong>Enterprise-Audit:</strong> ab 1.500 EUR nach individuellem Angebot; kein Sofortkauf.</li>
</ul>
<p>Die Prüfung ist eine technische Momentaufnahme von einem Messpunkt aus. Sie ersetzt kein vollständiges Sicherheitsaudit.</p>
<p>Das online zahlbare Audit richtet sich ausschließlich an Unternehmer; der Käufer bestätigt dies bei der Bestellung. Antwortet nach der Zahlung weder die Hauptdomain noch eine ihrer gefundenen Subdomains auf Port 443, wird kein Bericht erstellt und der Anbieter erstattet den vollen Betrag über PayPal.</p>

<h2>3. Preise und Zahlung</h2>
<p>Überwachungs-Abonnements, Agenturpaket und Subdomain-Audit sind in Euro angegeben und werden in Euro abgerechnet; der vollständige Einzelbericht ist in US-Dollar angegeben und wird in US-Dollar abgerechnet. Bestehende Abonnements, die in US-Dollar abgeschlossen wurden, laufen zum vereinbarten Preis in US-Dollar weiter. Gemäß § 6 Abs. 1 Z 27 UStG (Kleinunternehmerregelung) wird keine Umsatzsteuer berechnet. Die Zahlung erfolgt über PayPal (auch mit Kredit- oder Debitkarte). Den Bericht können Sie alternativ mit USDT (Netzwerk Polygon) oder USDC (Netzwerk Arbitrum One) bezahlen: Zu zahlen ist genau der angezeigte Betrag auf dem angezeigten Netzwerk; Netzwerkgebühren trägt der Absender. Für Beträge, die auf einem anderen Netzwerk, in einer anderen Währung oder an eine andere Adresse gesendet werden, können wir keine Haftung übernehmen. Eine Rückerstattung erfolgt in derselben Währung an eine vom Kunden genannte Adresse. Das Subdomain-Audit für kleine Unternehmen (490 EUR) wird ausschließlich über PayPal bezahlt (Kredit- oder Debitkarte, soweit PayPal sie anbietet).</p>

<h2>4. Vertragsschluss</h2>
<p>Der Vertrag über den Bericht kommt mit der von PayPal bestätigten Zahlung bzw. mit der von unserem Server auf der Blockchain bestätigten Zahlung zustande. Der Abonnementvertrag kommt mit der Aktivierung des Abonnements bei PayPal zustande. Der Vertrag über das Subdomain-Audit kommt mit der von unserem Server bestätigten PayPal-Zahlung zustande; die Rechnung wird sofort erstellt und per E-Mail zugesandt, und die vereinbarte Prüfung beginnt unmittelbar.</p>

<h2>5. Laufzeit und Kündigung des Abonnements</h2>
<p>Das Abonnement läuft auf unbestimmte Zeit und wird monatlich im Voraus abgerechnet. Es kann jederzeit im Kunden-Dashboard oder im PayPal-Konto gekündigt werden; die Überwachung endet mit der Kündigung, weitere Abbuchungen erfolgen nicht.</p>
<p>Kostenloser Test: Die Überwachung kann 14 Tage kostenlos für bis zu 10 Domains getestet werden, einmal pro E-Mail-Adresse. Der Test ist unentgeltlich, erfordert keine Zahlungsdaten und endet automatisch; er geht nicht in ein kostenpflichtiges Abonnement über. Ein Abonnement entsteht nur, wenn Sie es ausdrücklich im Dashboard abschließen.</p>

<h2>6. Rücktrittsrecht für Verbraucher</h2>
<p>Verbraucher im Sinne des KSchG können von einem im Fernabsatz geschlossenen Vertrag binnen 14 Tagen ab Vertragsschluss ohne Angabe von Gründen zurücktreten (§ 11 FAGG). Die Erklärung ist an {EMAIL} zu richten. Beim <strong>vollständigen Bericht</strong> (digitaler Inhalt) erlischt das Rücktrittsrecht, wenn der Verbraucher vor der Zahlung ausdrücklich zugestimmt hat, dass der Bericht sofort bereitgestellt wird, und zur Kenntnis genommen hat, dass er dadurch sein Rücktrittsrecht verliert (§ 18 Abs. 1 Z 11 FAGG); diese Zustimmung wird beim Kauf durch ein Ankreuzfeld eingeholt und gespeichert. Beim <strong>Agenturpaket</strong> gilt dies für jeden bereits erstellten Bericht; vom Kauf noch nicht genutzter Berichte kann der Verbraucher binnen 14 Tagen zurücktreten und erhält den anteiligen Preis (19,90 EUR je nicht genutztem Bericht) zurück. Beim <strong>Abonnement</strong> beginnt die Überwachung auf ausdrücklichen Wunsch des Verbrauchers sofort; bei einem Rücktritt innerhalb der Frist ist für die bis dahin erbrachten Leistungen ein anteiliges Entgelt zu zahlen (§ 16 FAGG).</p>

<h2>7. Gewährleistung und Haftung</h2>
<p>Gegenüber Verbrauchern gilt die gesetzliche Gewährleistung. Der Anbieter haftet nur für Vorsatz und grobe Fahrlässigkeit; dies gilt nicht für Personenschäden. Die Prüfergebnisse dienen der Information; für Entscheidungen auf ihrer Grundlage und für Folgeschäden wird gegenüber Unternehmern keine Haftung übernommen.</p>

<h2>8. Pflichten des Kunden</h2>
<p>Der Kunde trägt nur Domains zur Überwachung ein, an deren Prüfung er ein berechtigtes Interesse hat. Die Prüfung beschränkt sich auf gewöhnliche TLS-Verbindungsaufbauten, wie sie jeder Browser durchführt.</p>

<h2>9. Datenschutz</h2>
<p>Siehe <a href="/datenschutz?lang=de">Datenschutzerklärung</a>.</p>

<h2>10. Anwendbares Recht und Gerichtsstand</h2>
<p>Es gilt österreichisches Recht unter Ausschluss des UN-Kaufrechts und der Verweisungsnormen. Gegenüber Verbrauchern bleiben zwingende Schutzbestimmungen ihres Wohnsitzstaates unberührt. Gerichtsstand für Unternehmer ist Braunau am Inn.</p>

<p class="muted small">Stand: November 2026</p>
""",
        },
        "en": {
            "title": "Terms and conditions",
            "body": f"""
<h2>1. Scope</h2>
<p>These terms apply to all services provided by {OWNER} ("provider") through the website ather-quantum.com.</p>

<h2>2. Services</h2>
<ul>
<li><strong>Free scan:</strong> summary of the TLS configuration of a public domain (grade, TLS version, key exchange, certificate).</li>
<li><strong>Full report:</strong> one-off USD 49 per scanned domain.</li>
<li><strong>Agency pack:</strong> one-off EUR 199 for 10 full reports on domains of your choice, no expiry. Each report is generated immediately when a credit is used on the private pack page.</li>
<li><strong>Monitoring Starter:</strong> EUR 29 per month, up to 10 domains, daily scans and email alerts.</li>
<li><strong>Monitoring Business:</strong> EUR 99 per month, up to 100 domains, daily scans and email alerts.</li>
<li><strong>Small-company subdomain audit:</strong> one-off EUR 490 per company and primary domain, for business customers only. Includes discovery of public subdomains from Certificate Transparency logs (up to 200 names), a single check of each host on port 443 (TLS version, key exchange, post-quantum support), a full check of the primary domain and a dated PDF report listing every discovered subdomain and its result. The checks start automatically after confirmed payment; the report is emailed automatically to the address given as soon as the checks finish, usually within an hour. If automatic delivery fails, we deliver the report within three business days.</li>
<li><strong>Enterprise audit:</strong> from EUR 1,500 by individual quote; no instant purchase.</li>
</ul>
<p>A scan is a technical snapshot from a single vantage point. It does not replace a full security audit.</p>
<p>The online audit is sold to business customers only; the buyer confirms this when ordering. If after payment neither the primary domain nor any discovered subdomain answers on port 443, no report is produced and the provider refunds the full amount via PayPal.</p>

<h2>3. Prices and payment</h2>
<p>Monitoring subscriptions, the agency pack and the subdomain audit are priced and charged in euros; the single full report is priced and charged in US dollars. Existing subscriptions concluded in US dollars continue at the agreed US-dollar price. No VAT is charged under the Austrian small-business exemption (§ 6(1)(27) UStG). Payment is made through PayPal (including credit or debit card). The report can alternatively be paid with USDT (Polygon network) or USDC (Arbitrum One network): the exact amount shown must be sent on the network shown; network fees are borne by the sender. We cannot accept liability for funds sent on another network, in another token or to another address. Refunds are made in the same token to an address named by the customer. The small-company subdomain audit (EUR 490) is paid only through PayPal (credit or debit card where PayPal offers it).</p>

<h2>4. Conclusion of contract</h2>
<p>The contract for a report is concluded when PayPal confirms the payment, or when our server confirms the payment on the blockchain. The subscription contract is concluded when the subscription is activated at PayPal. The contract for the subdomain audit is concluded when our server verifies the PayPal payment; the invoice is issued and emailed immediately and the agreed checks start at once.</p>

<h2>5. Term and cancellation of the subscription</h2>
<p>The subscription runs for an indefinite period and is billed monthly in advance. It can be cancelled at any time in the customer dashboard or in the PayPal account; monitoring ends with the cancellation and no further charges are made.</p>
<p>Free trial: monitoring can be tried free of charge for 14 days for up to 10 domains, once per email address. The trial is free, needs no payment details and ends automatically; it does not turn into a paid subscription. A subscription only starts if you expressly take one out in the dashboard.</p>

<h2>6. Right of withdrawal for consumers</h2>
<p>Consumers within the meaning of the Austrian Consumer Protection Act may withdraw from a distance contract within 14 days of its conclusion without giving reasons (§ 11 FAGG). The withdrawal must be sent to {EMAIL}. For the <strong>full report</strong> (digital content), the right of withdrawal expires if, before paying, the consumer expressly agreed that the report is delivered immediately and acknowledged losing the right of withdrawal (§ 18(1)(11) FAGG); this consent is collected with a checkbox at purchase and stored. For the <strong>agency pack</strong> this applies to every report already generated; the consumer may withdraw from unused reports within 14 days and receives the proportionate price back (EUR 19.90 per unused report). For the <strong>subscription</strong>, monitoring starts immediately at the consumer's express request; on withdrawal within the period a proportionate amount is payable for the services provided until then (§ 16 FAGG).</p>

<h2>7. Warranty and liability</h2>
<p>Statutory warranty applies to consumers. The provider is liable only for intent and gross negligence; this does not apply to personal injury. Scan results are for information; towards businesses no liability is accepted for decisions based on them or for consequential damages.</p>

<h2>8. Customer obligations</h2>
<p>Customers add only domains they have a legitimate interest in checking. A scan consists only of ordinary TLS handshakes, as performed by any web browser.</p>

<h2>9. Data protection</h2>
<p>See the <a href="/datenschutz?lang=en">privacy policy</a>.</p>

<h2>10. Governing law and jurisdiction</h2>
<p>Austrian law applies, excluding the UN Convention on Contracts for the International Sale of Goods and conflict-of-law rules. Mandatory consumer protection rules of the consumer's country of residence remain unaffected. Place of jurisdiction for businesses: Braunau am Inn.</p>

<p class="muted small">Last updated: November 2026. In case of doubt the German version applies.</p>
""",
        },
    },
}

LANGS = ("de", "en")
