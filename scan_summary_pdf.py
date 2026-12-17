"""One-page PDF scan report generator via /usr/bin/weasyprint (Steps 1 + 2)."""
import html
import os
import subprocess

WEASYPRINT_BIN = os.environ.get("WEASYPRINT_BIN", "/usr/bin/weasyprint")


_CHAIN_INCOMPLETE = ("unable to get local issuer certificate", "unable to verify the first certificate")
_CHAIN_BROKEN = ("certificate signature failure",)


def chain_issue(result):
    """'incomplete' when the server omits its intermediate certificate (desktop browsers often repair this via AIA or
    preloaded intermediates; apps, API clients and some phones fail), 'broken' when the chain it sends does not verify
    (signature mismatch), else None. Expired or hostname-mismatched certificates are never classed here."""
    cert = (result or {}).get("certificate") or {}
    if cert.get("verified") is not False or cert.get("hostname_match") is False:
        return None
    days_left = cert.get("days_left")
    if isinstance(days_left, (int, float)) and days_left < 0:
        return None
    err = str(cert.get("verify_error") or "").lower()
    if any(x in err for x in _CHAIN_INCOMPLETE):
        return "incomplete"
    if any(x in err for x in _CHAIN_BROKEN):
        return "broken"
    return None


def compute_fault_detail(result, lang="en"):
    """Return a concise, accurate HTTPS/TLS fault description for Grade F or error scans."""
    cert = (result or {}).get("certificate") or {}
    kx = (result or {}).get("key_exchange") or {}
    days_left = cert.get("days_left")
    if isinstance(days_left, (int, float)) and days_left < 0:
        days_ago = int(-days_left)
        if lang == "ar":
            return f"شهادة HTTPS منتهية منذ {days_ago} يوماً"
        if lang == "de":
            return f"HTTPS-Zertifikat seit {days_ago} Tagen abgelaufen"
        return f"expired certificate ({days_ago} days ago)"
    if cert.get("hostname_match") is False:
        if lang == "ar":
            return "عدم تطابق الشهادة مع اسم النطاق (CERT_INVALID)"
        if lang == "de":
            return "Zertifikat stimmt nicht mit der Domain überein (CERT_INVALID)"
        return "certificate / domain mismatch (CERT_INVALID)"
    issue = chain_issue(result)
    if issue == "incomplete":
        return {"ar": "سلسلة الشهادة ناقصة: الخادم لا يرسل الشهادة الوسيطة",
                "de": "unvollständige Zertifikatskette: der Server sendet das Zwischenzertifikat nicht"}.get(
            lang, "incomplete certificate chain: the server does not send its intermediate certificate")
    if issue == "broken":
        return {"ar": "سلسلة الشهادة معطوبة: الشهادة الوسيطة أو الجذر المرسلة لا تطابق (فشل التحقق من التوقيع)",
                "de": "fehlerhafte Zertifikatskette: das gesendete Zwischen- oder Root-Zertifikat passt nicht (Signaturprüfung schlägt fehl)"}.get(
            lang, "broken certificate chain: the intermediate or root certificate the server sends does not match (signature check fails)")
    if cert.get("verified") is False:
        verr = str(cert.get("verify_error") or "").strip()
        suffix = f" ({verr[:60]})" if verr else ""
        if lang == "ar":
            return f"تعذّر التحقق من شهادة HTTPS{suffix}"
        if lang == "de":
            return f"HTTPS-Zertifikatsprüfung fehlgeschlagen{suffix}"
        return f"certificate verification failed{suffix}"
    err = str((result or {}).get("error") or "").strip()
    if err or not (kx.get("group") or kx.get("version")):
        if lang == "ar":
            return "فشل مصافحة TLS على المنفذ 443"
        if lang == "de":
            return "TLS-Handshake auf Port 443 fehlgeschlagen"
        return "failed TLS handshake on port 443"
    if lang == "ar":
        return "خلل فوري في شهادة HTTPS أو التشفير"
    if lang == "de":
        return "akuter HTTPS-Zertifikats- oder TLS-Fehler"
    return "immediate HTTPS certificate or TLS encryption fault"


def build_pdf_context(scan, *, receipt_id=None, lang="en"):
    """Build structured fields matching the 1-page report template."""
    r = scan["result"]
    domain = r.get("domain") or "—"
    grade = str(r.get("grade") or "?").upper()
    kx = r.get("key_exchange") or {}
    cert = r.get("certificate") or {}
    scan_date = str(r.get("scanned_at") or "")[:10] or "—"
    tls_ver = kx.get("version") or cert.get("negotiated_version") or "—"
    kex_group = kx.get("group") or "—"
    cert_subj = cert.get("subject") or domain
    not_after = str(cert.get("not_after") or "")[:10] or "—"

    if grade == "F":
        fault = compute_fault_detail(r, lang)
        if lang == "ar":
            failure_summary = f"خلل فوري في اتصال HTTPS: {fault}."
            step_1 = "أصلح الخلل الفوري في شهادة HTTPS أو إعداد المنفذ 443 قبل أي تحديث كمومي"
            step_2 = "بعد عودة الشهادة للعمل، فعّل TLS 1.3 مع X25519MLKEM768 — الأسطر الدقيقة لـ nginx / Caddy / Apache في التقرير الكامل"
        elif lang == "de":
            failure_summary = f"Akuter HTTPS-Verbindungsfehler: {fault}."
            step_1 = "Beheben Sie zuerst den akuten Zertifikats- oder Port-443-Handshake-Fehler"
            step_2 = "Aktivieren Sie danach TLS 1.3 mit X25519MLKEM768 — genaue Konfigzeilen im vollständigen Bericht"
        else:
            failure_summary = f"Immediate HTTPS fault: {fault}."
            step_1 = "Fix the immediate HTTPS certificate or port-443 handshake fault on your server first"
            step_2 = "Once HTTPS is valid, enable TLS 1.3 + X25519MLKEM768 — the exact line for nginx / Caddy / Apache is in the full report"
        if chain_issue(r):
            step_1 = {"ar": "ثبّت سلسلة الشهادة كاملة على الخادم (شهادة الموقع + الشهادة الوسيطة الصحيحة من جهة الإصدار)، مثلاً fullchain.pem في nginx",
                      "de": "Installieren Sie die vollständige Zertifikatskette auf dem Server (Zertifikat + passendes Zwischenzertifikat der CA), z. B. fullchain.pem in nginx"}.get(
                lang, "Serve the full certificate chain on the server (site certificate + the CA's correct intermediate), e.g. fullchain.pem in nginx")
    elif grade == "A":
        p256_warn = bool(cert.get("p256_ca_in_chain"))
        if lang == "ar":
            failure_summary = (
                "تم رصد تبادل مفاتيح هجين مقاوم للكم (X25519MLKEM768)، لكن سلسلة الشهادة تمر عبر P-256 CA سيتوقف Chrome عن الوثوق بها في 15 مارس 2027."
                if p256_warn else
                "تم رصد تبادل مفاتيح هجين مقاوم للكم (X25519MLKEM768) في لقطة الفحص الحالية."
            )
            step_1 = "استبدل سلسلة P-256 CA بسلسلة P-384 / RSA أو حافظ على مراقبة التراجع اليومية" if p256_warn else "حافظ على المراقبة اليومية حتى لا يعود الخادم إلى X25519 التقليدي عند تجديد الشهادة أو تعديل CDN"
            step_2 = "احتفظ بالإيصالات الموقّعة (Ed25519) وإحصاءات النطاقات الفرعية كدليل لملف NIS2/DORA"
        elif lang == "de":
            failure_summary = (
                "Hybrider Post-Quantum-Schlüsseltausch (X25519MLKEM768) aktiv, jedoch nutzt die Kette eine P-256-CA (Chrome-Distrust ab 15.03.2027)."
                if p256_warn else
                "Hybrider Post-Quantum-Schlüsseltausch (X25519MLKEM768) wurde in dieser Messung beobachtet."
            )
            step_1 = "Tägliches Monitoring beibehalten, damit Zertifikatserneuerungen oder CDN-Änderungen PQ-TLS nicht zurücksetzen"
            step_2 = "Signierte Ed25519-Belege und Subdomain-Inventar für NIS2-/DORA-Prüfungen archivieren"
        else:
            failure_summary = (
                "Hybrid X25519MLKEM768 is active, though the certificate chain uses a P-256 CA scheduled for Chrome distrust on March 15, 2027."
                if p256_warn else
                "Hybrid post-quantum key exchange (X25519MLKEM768) was observed on this snapshot."
            )
            step_1 = "Keep daily monitoring active so cert renewals or CDN changes cannot silently revert PQ-TLS"
            step_2 = "Retain signed Ed25519 receipts and verify all subdomains — exact audit checklist is in the full report"
    else:
        # Grades B & C: classical TLS / TLS 1.2 without X25519MLKEM768
        if lang == "ar":
            failure_summary = (
                f"تم التفاوض على بروتوكول تقليدي ({tls_ver} · {kex_group}) بدون مجموعة هجينة مقاومة للكم (مثل X25519MLKEM768)."
            )
            step_1 = "فعّل TLS 1.3 ومجموعة تبادل المفاتيح الهجينة X25519MLKEM768 كأولوية قصوى على خادمك أو CDN"
            step_2 = "أول ما يجب تغييره وما يجب تركه — مع الأسطر الدقيقة لـ nginx / Caddy / Apache — متوفر في التقرير الكامل"
        elif lang == "de":
            failure_summary = (
                f"Es wurde keine hybride Post-Quantum-Gruppe (z. B. X25519MLKEM768) ausgehandelt ({tls_ver} · {kex_group})."
            )
            step_1 = "TLS 1.3 und den hybriden Schlüsseltausch X25519MLKEM768 auf Server oder CDN aktivieren"
            step_2 = "Die genaue Konfigzeile für nginx / Caddy / Apache sowie Prioritäten finden Sie im vollständigen Bericht"
        else:
            failure_summary = (
                f"No hybrid post-quantum group (such as X25519MLKEM768) was negotiated ({tls_ver} · {kex_group})."
            )
            step_1 = "Enable TLS 1.3 and hybrid key exchange (X25519MLKEM768) as the first setting to change on your server"
            step_2 = "The exact line for nginx / Caddy / Apache and full subdomain CBOM are in the full report"

    return {
        "lang": lang if lang in ("ar", "de", "en") else "en",
        "grade": grade,
        "scan_date": scan_date,
        "domain": domain,
        "tls_version": tls_ver,
        "key_exchange_group": kex_group,
        "cert_subject": cert_subj,
        "cert_expiry": not_after,
        "failure_summary": failure_summary,
        "step_1": step_1,
        "step_2": step_2,
        "receipt_id": receipt_id or "—",
        "scan_id": scan["id"],
    }


def render_summary_html(ctx):
    """Render the clean 1-page A4 HTML report."""
    lang = ctx["lang"]
    rtl = lang == "ar"
    dir_attr = "rtl" if rtl else "ltr"
    grade = ctx["grade"]
    badge_bg = "#15803d" if grade == "A" else ("#dc2626" if grade == "F" else "#d97706")

    if rtl:
        labels = {
            "subtitle": "تقرير فحص تشفير ما بعد الكم (TLS)",
            "domain": "النطاق",
            "tls": "بروتوكول TLS",
            "kex": "مجموعة تبادل المفاتيح",
            "cert": "الشهادة",
            "expires": "ينتهي في",
            "what_failed": "ما الذي فشل",
            "steps": "أول 3 خطوات للإصلاح",
            "step3": "أعد فحص النطاق واحتفظ بهذا التقرير مع التقرير الجديد كإثبات قبل وبعد الإصلاح",
            "receipt_title": "الإيصال الموقّع",
            "receipt_body": (
                f"صدر هذا الفحص مع إيصال موقّع رقمياً (Ed25519). معرّف الإيصال: {ctx['receipt_id']} · "
                f"رقم الفحص: {ctx['scan_id']}. المراقبة اليومية تصدر إيصالاً موقّعاً جديداً لكل فحص."
            ),
            "scope": (
                "نطاق القياس بوضوح: يقيس هذا التقرير تبادل المفاتيح في اتصال TLS العام فقط ومن نقطة قياس واحدة. "
                "لا يختبر التطبيق نفسه ولا الاتصال بين الـ CDN والخادم الأصلي. "
                "الدرجة العالية تعني أن تبادل المفاتيح آمن كمومياً اليوم — بينما تبقى الشهادات تقليدية."
            ),
        }
    elif lang == "de":
        labels = {
            "subtitle": "Post-Quantum-TLS-Prüfbericht",
            "domain": "Domain",
            "tls": "TLS-Protokoll",
            "kex": "Schlüsseltausch-Gruppe",
            "cert": "Zertifikat",
            "expires": "läuft ab",
            "what_failed": "Was fehlgeschlagen ist",
            "steps": "Ihre ersten 3 Fix-Schritte",
            "step3": "Prüfen Sie diese Domain erneut und bewahren Sie diesen und den neuen Bericht als Vorher-/Nachher-Beleg auf",
            "receipt_title": "Signierter Beleg",
            "receipt_body": (
                f"Diese Messung enthält einen kryptografisch signierten Beleg (Ed25519). Beleg-ID: {ctx['receipt_id']} · "
                f"Scan-ID: {ctx['scan_id']}. Tägliches Monitoring erstellt für jeden Scan einen neuen Beleg."
            ),
            "scope": (
                "Prüfumfang klar benannt: Dieser Bericht misst ausschließlich den Schlüsseltausch der öffentlichen TLS-Verbindung "
                "von einem Messpunkt aus. Er prüft weder die Anwendung noch die Verbindung zwischen CDN und Origin-Server. "
                "Eine Bestnote bedeutet quantensicheren Schlüsseltausch — Zertifikate bleiben klassisch."
            ),
        }
    else:
        labels = {
            "subtitle": "Post-quantum TLS scan report",
            "domain": "Domain",
            "tls": "TLS protocol",
            "kex": "Key exchange group",
            "cert": "Certificate",
            "expires": "expires",
            "what_failed": "What failed",
            "steps": "Your first 3 fix steps",
            "step3": "Re-scan this domain and keep this report with the new one as before / after proof",
            "receipt_title": "Receipt",
            "receipt_body": (
                f"This scan is issued with a signed receipt (Ed25519). Receipt ID: {ctx['receipt_id']} · "
                f"Scan ID: {ctx['scan_id']}. Daily monitoring issues a new signed receipt for every scan."
            ),
            "scope": (
                "Scope, stated plainly: this report measures the key exchange of the public TLS connection only, from one "
                "measurement point. It does not test the application itself, or the connection between a CDN and your origin. "
                "A top grade means the key exchange is quantum-safe today — certificates remain classical."
            ),
        }

    e = html.escape
    return f"""<!doctype html>
<html lang="{e(lang)}" dir="{dir_attr}">
<head>
<meta charset="utf-8">
<style>
@page {{ size: A4; margin: 14mm 16mm; }}
* {{ box-sizing: border-box; }}
body {{
  font-family: "DejaVu Sans", "Noto Sans Arabic", Arial, sans-serif;
  color: #16243b;
  margin: 0;
  font-size: 9.8pt;
  line-height: 1.48;
}}
.top {{
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  border-bottom: 2px solid #cbd5e1;
  padding-bottom: 10px;
  margin-bottom: 14px;
}}
.brand {{ font-size: 14.5pt; font-weight: 700; color: #10203a; }}
.sub {{ font-size: 9.5pt; color: #475569; margin-top: 2px; }}
.right-meta {{ text-align: {'left' if rtl else 'right'}; }}
.grade-pill {{
  display: inline-block;
  background: {badge_bg};
  color: #ffffff;
  font-weight: 700;
  font-size: 13pt;
  padding: 5px 18px;
  border-radius: 6px;
}}
.scan-date {{ font-size: 8.6pt; color: #64748b; margin-top: 4px; }}
table.kv {{
  width: 100%;
  border-collapse: collapse;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  margin-bottom: 14px;
}}
table.kv td {{
  padding: 7px 12px;
  border-bottom: 1px solid #cbd5e1;
  vertical-align: top;
}}
table.kv tr:last-child td {{ border-bottom: 0; }}
table.kv td.k {{ width: 34%; font-weight: 700; color: #1e293b; }}
table.kv td.v {{ font-family: "DejaVu Sans Mono", monospace; font-size: 9.1pt; color: #0f172a; }}
h2 {{ font-size: 10.6pt; color: #10203a; margin: 12px 0 5px; }}
p {{ margin: 0 0 8px; }}
ol {{ margin: 0 0 10px; padding-inline-start: 20px; }}
li {{ margin: 4px 0; }}
.receipt-box {{
  border-top: 1px solid #e2e8f0;
  padding-top: 10px;
  margin-top: 12px;
}}
.scope {{
  margin-top: 12px;
  font-size: 8.3pt;
  color: #64748b;
  line-height: 1.42;
}}
</style>
</head>
<body>
  <div class="top">
    <div>
      <div class="brand">Quantum Aether</div>
      <div class="sub">{e(labels['subtitle'])}</div>
    </div>
    <div class="right-meta">
      <div class="grade-pill">{e(grade)}</div>
      <div class="scan-date" dir="ltr">{e(ctx['scan_date'])}</div>
    </div>
  </div>

  <table class="kv">
    <tr><td class="k">{e(labels['domain'])}</td><td class="v" dir="ltr">{e(ctx['domain'])}</td></tr>
    <tr><td class="k">{e(labels['tls'])}</td><td class="v" dir="ltr">{e(ctx['tls_version'])}</td></tr>
    <tr><td class="k">{e(labels['kex'])}</td><td class="v" dir="ltr">{e(ctx['key_exchange_group'])}</td></tr>
    <tr><td class="k">{e(labels['cert'])}</td><td class="v" dir="ltr">{e(ctx['cert_subject'])} — {e(labels['expires'])} {e(ctx['cert_expiry'])}</td></tr>
  </table>

  <h2>{e(labels['what_failed'])}</h2>
  <p>{e(ctx['failure_summary'])}</p>

  <h2>{e(labels['steps'])}</h2>
  <ol>
    <li>{e(ctx['step_1'])}</li>
    <li>{e(ctx['step_2'])}</li>
    <li>{e(labels['step3'])}</li>
  </ol>

  <div class="receipt-box">
    <h2>{e(labels['receipt_title'])}</h2>
    <p style="font-size:9pt;color:#334155">{e(labels['receipt_body'])}</p>
  </div>

  <p class="scope">{e(labels['scope'])}</p>
</body>
</html>"""


def render_summary_pdf(scan, *, receipt_id=None, lang="en"):
    """Render and return a 1-page PDF bytes payload via /usr/bin/weasyprint."""
    ctx = build_pdf_context(scan, receipt_id=receipt_id, lang=lang)
    html_str = render_summary_html(ctx)
    env = dict(os.environ)
    env.setdefault("HOME", "/tmp")
    env.setdefault("XDG_CACHE_HOME", "/tmp")
    proc = subprocess.run(
        [WEASYPRINT_BIN, "-", "-"],
        input=html_str.encode("utf-8"),
        capture_output=True,
        env=env,
        timeout=20,
        check=True,
    )
    return proc.stdout
