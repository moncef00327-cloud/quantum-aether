"""Comparison PDF: one table for several domains (the domains a visitor checked in one session,
or the banks of one country in a bank report). Rendered with /usr/bin/weasyprint like scan_summary_pdf.

Rows are plain dicts: domain, label (optional display name), grade, group, tls, pq (bool), scanned_at, url.
Nothing here scans: callers pass results that already exist.
"""
import html
import os
import subprocess

WEASYPRINT_BIN = os.environ.get("WEASYPRINT_BIN", "/usr/bin/weasyprint")
MAX_ROWS = 40

COPY = {
    "en": {"dir": "ltr", "domain": "Domain", "grade": "Grade", "kx": "Key exchange", "tls": "TLS",
           "pq": "Post-quantum", "yes": "Yes", "no": "No", "checked": "Checked", "summary": "{pq} of {n} use post-quantum key exchange.",
           "legend": "A = hybrid post-quantum key exchange observed. B = modern TLS, classical key exchange (exposed to "
                     "harvest-now-decrypt-later). C = older TLS settings. F = HTTPS fault (certificate or handshake).",
           "method": "Each row is the public HTTPS handshake of the main host, measured from one location (eu-central). "
                     "A CDN in front of the site can change the result. Live, signed proof per domain: the link in each row.",
           "footer": "Quantum Aether · ather-quantum.com · Free comparison report"},
    "de": {"dir": "ltr", "domain": "Domain", "grade": "Note", "kx": "Schlüsselaustausch", "tls": "TLS",
           "pq": "Post-Quanten", "yes": "Ja", "no": "Nein", "checked": "Geprüft", "summary": "{pq} von {n} nutzen einen Post-Quanten-Schlüsselaustausch.",
           "legend": "A = hybrider Post-Quanten-Schlüsselaustausch beobachtet. B = modernes TLS, klassischer Schlüsselaustausch "
                     "(Harvest-Now-Decrypt-Later). C = ältere TLS-Einstellungen. F = HTTPS-Fehler (Zertifikat oder Handshake).",
           "method": "Jede Zeile zeigt den öffentlichen HTTPS-Handshake des Haupthosts, gemessen von einem Standort (eu-central). "
                     "Ein CDN vor der Website kann das Ergebnis verändern. Live-Nachweis je Domain: Link in jeder Zeile.",
           "footer": "Quantum Aether · ather-quantum.com · Kostenloser Vergleichsbericht"},
    "ar": {"dir": "rtl", "domain": "النطاق", "grade": "الدرجة", "kx": "تبادل المفاتيح", "tls": "TLS",
           "pq": "ما بعد الكم", "yes": "نعم", "no": "لا", "checked": "تاريخ الفحص", "summary": "{pq} من {n} تستخدم تبادل مفاتيح مقاوماً للكم.",
           "legend": "A = رُصد تبادل مفاتيح هجين مقاوم للكم. B = TLS حديث بتبادل مفاتيح تقليدي (معرّض لهجمات «اجمع الآن وفك لاحقاً»). "
                     "C = إعدادات TLS أقدم. F = خلل في HTTPS (الشهادة أو المصافحة).",
           "method": "كل سطر هو مصافحة HTTPS العامة للمضيف الرئيسي، مقيسة من موقع واحد (eu-central). قد تغيّر شبكة CDN أمام الموقع النتيجة. "
                     "الإثبات الحي لكل نطاق: الرابط في كل سطر.",
           "footer": "Quantum Aether · ather-quantum.com · تقرير مقارنة مجاني"},
}

GRADE_COLOR = {"A": "#15803d", "B": "#b45309", "C": "#c2410c", "F": "#b91c1c"}


def _e(value):
    return html.escape(str(value if value is not None else ""))


def render_compare_html(rows, *, title, subtitle="", lang="en"):
    c = COPY.get(lang, COPY["en"])
    rows = list(rows)[:MAX_ROWS]
    pq = sum(1 for r in rows if r.get("pq"))
    body = []
    for r in rows:
        grade = str(r.get("grade") or "?")
        name = _e(r.get("label") or "")
        dom = _e(r.get("domain"))
        url = _e(r.get("url") or "")
        cell = f'<a href="{url}">{dom}</a>' if url else dom
        if name:
            cell = f"<b>{name}</b><br><span class=\"d\">{cell}</span>"
        body.append(
            "<tr>"
            f"<td>{cell}</td>"
            f'<td class="g" style="color:{GRADE_COLOR.get(grade, "#334155")}">{_e(grade)}</td>'
            f'<td dir="ltr">{_e(r.get("group") or "—")}</td>'
            f'<td dir="ltr">{_e(r.get("tls") or "—")}</td>'
            f'<td>{c["yes"] if r.get("pq") else c["no"]}</td>'
            f'<td dir="ltr">{_e(str(r.get("scanned_at") or "")[:10])}</td>'
            "</tr>")
    font = "'Noto Naskh Arabic','Noto Sans Arabic','DejaVu Sans',sans-serif" if lang == "ar" else "'DejaVu Sans',Arial,sans-serif"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{c['dir']}"><head><meta charset="utf-8"><title>{_e(title)}</title>
<style>
@page {{ size: A4; margin: 16mm 14mm; @bottom-center {{ content: "{_e(c['footer'])}"; font-size: 8pt; color: #64748b; }} }}
body {{ font-family: {font}; color: #0f172a; font-size: 10pt; }}
h1 {{ font-size: 16pt; margin: 0 0 4px; }}
.sub {{ color: #475569; margin: 0 0 10px; }}
.sum {{ font-weight: bold; margin: 8px 0 10px; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ border-bottom: 1px solid #e2e8f0; padding: 5px 6px; text-align: start; vertical-align: top; }}
th {{ background: #f1f5f9; font-size: 9pt; }}
td.g {{ font-weight: bold; font-size: 12pt; text-align: center; }}
.d {{ color: #475569; font-size: 8.5pt; }}
a {{ color: #0369a1; text-decoration: none; }}
.note {{ color: #475569; font-size: 8.5pt; margin-top: 10px; }}
</style></head><body>
<h1>{_e(title)}</h1>
<p class="sub">{_e(subtitle)}</p>
<p class="sum">{_e(c['summary'].format(pq=pq, n=len(rows)))}</p>
<table><thead><tr><th>{c['domain']}</th><th>{c['grade']}</th><th>{c['kx']}</th><th>{c['tls']}</th><th>{c['pq']}</th><th>{c['checked']}</th></tr></thead>
<tbody>{''.join(body)}</tbody></table>
<div class="note">{''.join(f'<div><bdi>{_e(item.strip().rstrip("."))}</bdi></div>' for item in c['legend'].split(". ") if item.strip())}</div>
<p class="note">{_e(c['method'])}</p>
</body></html>"""


def render_compare_pdf(rows, *, title, subtitle="", lang="en"):
    html_str = render_compare_html(rows, title=title, subtitle=subtitle, lang=lang)
    env = dict(os.environ)
    env.setdefault("HOME", "/tmp")
    env.setdefault("XDG_CACHE_HOME", "/tmp")
    proc = subprocess.run([WEASYPRINT_BIN, "-", "-"], input=html_str.encode("utf-8"), capture_output=True,
                          env=env, timeout=30, check=True)
    return proc.stdout
