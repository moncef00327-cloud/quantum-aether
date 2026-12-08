# og_image.py
# صور المعاينة (Open Graph، 1200×630) عند مشاركة رابط في لينكدإن وX وSlack وواتساب.
# المنصات لا تقبل SVG، لذلك نرسم PNG بـ Pillow ونحفظه على القرص (المفتاح يتضمن الدرجة والتاريخ،
# فتتغير الصورة تلقائياً حين تتغير النتيجة). النص لاتيني فقط: الخط وحده لا يرسم العربية متصلة.
import hashlib
import os
import threading
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # Pillow غير مثبت: لا صور، والصفحات تعمل كما هي
    Image = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_BOLD = os.path.join(BASE_DIR, "data", "fonts", "DejaVuSans-Bold.ttf")
FONT_REGULAR = os.path.join(BASE_DIR, "data", "fonts", "DejaVuSans.ttf")
W, H = 1200, 630
# Brand palette matches the site's current deep navy & cyan identity.
BG, CARD, GRID_LINE, LINE, TEXT, MUTED, ACCENT = (
    "#091529", "#112240", "#0f203d", "#27406b", "#f8fafc", "#94a3b8", "#67e8f9"
)
GRADE_COLORS = {"A": "#4ade80", "B": "#fbbf24", "C": "#f87171", "F": "#f87171"}
PRODUCT_CARDS = {
    "crypto": ("CRYPTO QUANTUM EXPOSURE", "Coin & Wallet Risk Check", "Signature schemes, public-key exposure & PQ readiness", "#c4b5fd"),
    "tls-checker": ("FREE PORT-443 CHECK", "SSL & Post-Quantum TLS Checker", "Live X25519MLKEM768, TLS 1.3 & certificate chain verification", "#67e8f9"),
    "chrome-checker": ("CHROME ROOT PROGRAM", "Chrome P-256 CA Readiness Check", "Verify your certificate chain ahead of legacy CA distrust deadlines", "#fbbf24"),
    "monitoring": ("DAILY AUTOMATED CHECKS", "Continuous PQ-TLS Monitoring", "Regression alerts, cert expiry tracking & Ed25519 signed receipts", "#4ade80"),
    "audit": ("NIS2 · DORA · €490 ONE-TIME", "Organization & Subdomain Audit", "All public hosts & MX · Auditor PDF · CycloneDX 1.6 CBOM · Ed25519", "#67e8f9"),
    "agency": ("FOR IT TEAMS & AGENCIES", "Client TLS Report Pack", "White-label remediation reports and CBOM bundles for your clients", "#93c5fd"),
    "pricing": ("TRANSPARENT PRICING", "Quantum Aether Plans", "Compare free check, $49 fix report, €490 audit & €29/mo monitoring", "#a5b4fc"),
    "partners": ("FOR MSPs · €290 PILOT", "IT-Dienstleister MSP Partner Pilot", "Up to 50 client hostnames · German Ampel PDF · signed Ed25519 receipts", "#5eead4"),
    "business": ("FOR SECURITY & COMPLIANCE", "TLS Evidence for Business", "Check, monitor & document public HTTPS for NIS2 and DORA audits", "#c4b5fd"),
}


def available():
    return Image is not None and os.path.exists(FONT_BOLD)


def _font(path, size):
    return ImageFont.truetype(path, size)


def _fit(draw, text, path, size, max_width):
    """أكبر حجم خط (حتى size) يجعل النص يتسع لـ max_width (النطاقات الطويلة)."""
    while size > 28:
        font = _font(path, size)
        if draw.textlength(text, font=font) <= max_width:
            return font
        size -= 4
    return _font(path, size)


def _logo(draw, ox, oy, size=78):
    """The Quantum Aether mark from favicon.svg: a shield with an 'A' monogram in deep navy + cyan."""
    s = size / 64.0
    def P(px, py):
        return (ox + px * s, oy + py * s)
    draw.rounded_rectangle([ox, oy, ox + size, oy + size], radius=size * 0.22, fill="#0f223d", outline=LINE, width=2)
    shield = [P(32, 7), P(53, 14.5), P(53, 31), P(43.5, 46), P(32, 56.5), P(20.5, 46), P(11, 31), P(11, 14.5)]
    draw.polygon(shield, fill=CARD)
    draw.line(shield + [shield[0]], fill=ACCENT, width=max(2, round(3.2 * s)), joint="curve")
    aw = max(3, round(5 * s))
    draw.line([P(22, 45), P(32, 18), P(42, 45)], fill=ACCENT, width=aw, joint="curve")
    draw.line([P(25.5, 36), P(38.5, 36)], fill=ACCENT, width=aw)


def _frame(draw):
    for gx in range(48, W, 48):
        draw.line([(gx, 0), (gx, H)], fill=GRID_LINE, width=1)
    for gy in range(48, H, 48):
        draw.line([(0, gy), (W, gy)], fill=GRID_LINE, width=1)
    draw.rectangle([0, 0, W, 10], fill=ACCENT)
    _logo(draw, 56, 46, 78)
    draw.text((154, 64), "Quantum Aether", font=_font(FONT_BOLD, 38), fill=TEXT)
    tag = "POST-QUANTUM TLS EVIDENCE"
    tag_font = _font(FONT_BOLD, 18)
    tw = draw.textlength(tag, font=tag_font)
    px = W - 56 - tw - 32
    draw.rounded_rectangle([px, 58, W - 56, 102], radius=22, fill=CARD, outline=LINE, width=2)
    draw.text((px + 16, 69), tag, font=tag_font, fill=ACCENT)
    draw.line([(56, H - 86), (W - 56, H - 86)], fill=LINE, width=1)
    draw.text((56, H - 64), "ather-quantum.com", font=_font(FONT_REGULAR, 28), fill=MUTED)


def render_result(domain, grade, pq, unsure=False, day=""):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.text((60, 170), "Post-quantum TLS readiness", font=_font(FONT_REGULAR, 34), fill=MUTED)
    draw.text((60, 222), domain, font=_fit(draw, domain, FONT_BOLD, 76, 800), fill=TEXT)
    if unsure:
        verdict, color = "Undetermined: our probe was blocked", MUTED
    elif pq:
        verdict, color = "Uses post-quantum key exchange", GRADE_COLORS["A"]
    else:
        verdict, color = "No post-quantum key exchange", GRADE_COLORS["C"]
    draw.text((60, 340), verdict, font=_fit(draw, verdict, FONT_BOLD, 44, 800), fill=color)
    if day:
        draw.text((60, 410), f"Checked {day} · X25519MLKEM768 (ML-KEM, FIPS 203)", font=_font(FONT_REGULAR, 28), fill=MUTED)
    # دائرة الدرجة
    g = grade or "?"
    gc = GRADE_COLORS.get(g, MUTED)
    draw.ellipse([900, 170, 1140, 410], fill=CARD, outline=gc, width=12)
    font = _font(FONT_BOLD, 150)
    box = draw.textbbox((0, 0), g, font=font)
    draw.text((1020 - (box[2] - box[0]) / 2 - box[0], 290 - (box[3] - box[1]) / 2 - box[1]), g, font=font, fill=gc)
    draw.text((W - 60 - draw.textlength("Check your site free →", font=_font(FONT_BOLD, 30)), H - 70),
              "Check your site free →", font=_font(FONT_BOLD, 30), fill=ACCENT)
    return image


def render_country(name, pct, rank, total, delta_pp=None, week=""):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.text((60, 170), "Post-quantum TLS: country ranking", font=_font(FONT_REGULAR, 34), fill=MUTED)
    draw.text((60, 222), name, font=_fit(draw, name, FONT_BOLD, 76, 760), fill=TEXT)
    line = f"{pct:g}% of its top sites are post-quantum ready"
    draw.text((60, 340), line, font=_fit(draw, line, FONT_BOLD, 40, 800), fill=GRADE_COLORS["A"] if pct >= 50 else GRADE_COLORS["B"])
    sub = f"Week {week}" + (f" · {'▲' if delta_pp > 0 else '▼' if delta_pp < 0 else '•'} {delta_pp:+g} pp vs last week"
                            if delta_pp is not None else "")
    draw.text((60, 410), sub, font=_font(FONT_REGULAR, 28), fill=MUTED)
    draw.ellipse([900, 170, 1140, 410], fill=CARD, outline=ACCENT, width=12)
    big = f"#{rank}"
    font = _font(FONT_BOLD, 100 if len(big) <= 2 else 76)
    box = draw.textbbox((0, 0), big, font=font)
    draw.text((1020 - (box[2] - box[0]) / 2 - box[0], 275 - (box[3] - box[1]) / 2 - box[1]), big, font=font, fill=TEXT)
    of = f"of {total}"
    f2 = _font(FONT_REGULAR, 30)
    draw.text((1020 - draw.textlength(of, font=f2) / 2, 340), of, font=f2, fill=MUTED)
    draw.text((W - 60 - draw.textlength("Where does your country rank? →", font=_font(FONT_BOLD, 30)), H - 70),
              "Where does your country rank? →", font=_font(FONT_BOLD, 30), fill=ACCENT)
    return image


def render_bank(name, domain, share, pq, responding, rank, total, winner=False):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.text((60, 170), "Arab banks: post-quantum TLS ranking", font=_font(FONT_REGULAR, 34), fill=MUTED)
    draw.text((60, 222), name, font=_fit(draw, name, FONT_BOLD, 72, 800), fill=TEXT)
    line = f"{pq} of {responding} subdomains post-quantum protected"
    color = GRADE_COLORS["A"] if share >= 80 else GRADE_COLORS["B"] if share >= 30 else GRADE_COLORS["C"]
    draw.text((60, 330), line, font=_fit(draw, line, FONT_BOLD, 40, 800), fill=color)
    sub = "Winner: Quantum-safe bank 2026" if winner else domain
    draw.text((60, 400), sub, font=_font(FONT_BOLD if winner else FONT_REGULAR, 30), fill=GRADE_COLORS["A"] if winner else MUTED)
    draw.ellipse([900, 170, 1140, 410], fill=CARD, outline=color, width=12)
    big = f"{share}%"
    font = _font(FONT_BOLD, 84 if len(big) <= 3 else 66)
    box = draw.textbbox((0, 0), big, font=font)
    draw.text((1020 - (box[2] - box[0]) / 2 - box[0], 268 - (box[3] - box[1]) / 2 - box[1]), big, font=font, fill=TEXT)
    if rank:
        of = f"#{rank} of {total}"
        f2 = _font(FONT_REGULAR, 30)
        draw.text((1020 - draw.textlength(of, font=f2) / 2, 330), of, font=f2, fill=MUTED)
    cta = "Where does your bank rank? →"
    draw.text((W - 60 - draw.textlength(cta, font=_font(FONT_BOLD, 30)), H - 70), cta, font=_font(FONT_BOLD, 30), fill=ACCENT)
    return image


def render_bank_ranking(banks, pct, responding, leader, leader_share, zero_count):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.text((60, 170), "Post-quantum TLS ranking 2026", font=_font(FONT_REGULAR, 34), fill=MUTED)
    draw.text((60, 222), f"{banks} Arab banks measured", font=_fit(draw, f"{banks} Arab banks measured", FONT_BOLD, 64, 800), fill=TEXT)
    line = f"Only {pct}% of {responding} subdomains protected"
    draw.text((60, 320), line, font=_fit(draw, line, FONT_BOLD, 40, 800), fill=GRADE_COLORS["C"])
    draw.text((60, 390), f"Leader: {leader} {leader_share}%", font=_font(FONT_BOLD, 32), fill=GRADE_COLORS["A"])
    if zero_count:
        draw.text((60, 440), f"{zero_count} banks at 0%", font=_font(FONT_REGULAR, 30), fill=MUTED)
    draw.ellipse([900, 170, 1140, 410], fill=CARD, outline=GRADE_COLORS["C"], width=12)
    big = f"{pct}%"
    font = _font(FONT_BOLD, 84)
    box = draw.textbbox((0, 0), big, font=font)
    draw.text((1020 - (box[2] - box[0]) / 2 - box[0], 290 - (box[3] - box[1]) / 2 - box[1]), big, font=font, fill=TEXT)
    cta = "Where does your bank rank? →"
    draw.text((W - 60 - draw.textlength(cta, font=_font(FONT_BOLD, 30)), H - 70), cta, font=_font(FONT_BOLD, 30), fill=ACCENT)
    return image


def render_default():
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.text((56, 164), "POST-QUANTUM TLS & AUDIT CHECKER", font=_font(FONT_BOLD, 21), fill=ACCENT)
    draw.text((56, 206), "Is your site ready", font=_fit(draw, "Is your site ready", FONT_BOLD, 54, 610), fill=TEXT)
    draw.text((56, 272), "for quantum & audits?", font=_fit(draw, "for quantum & audits?", FONT_BOLD, 54, 610), fill=ACCENT)
    draw.text((56, 366), "Free check · TLS 1.3 · X25519MLKEM768", font=_fit(draw, "Free check · TLS 1.3 · X25519MLKEM768", FONT_REGULAR, 26, 610), fill=TEXT)
    draw.text((56, 408), "CycloneDX 1.6 CBOM · Ed25519 signed receipts", font=_fit(draw, "CycloneDX 1.6 CBOM · Ed25519 signed receipts", FONT_REGULAR, 24, 610), fill=MUTED)

    # Right summary panel illustrating A / B / F grading
    px1, py1, px2, py2 = 696, 158, W - 56, 504
    draw.rounded_rectangle([px1, py1, px2, py2], radius=22, fill=CARD, outline=LINE, width=2)
    draw.text((px1 + 22, py1 + 20), "LIVE HANDSHAKE CHECKS", font=_font(FONT_BOLD, 19), fill=MUTED)
    rows = [
        ("Grade A", "TLS 1.3 · X25519MLKEM768", GRADE_COLORS["A"], "#0f3329"),
        ("Grade B", "Classical KX · No ML-KEM", GRADE_COLORS["B"], "#332611"),
        ("Grade F", "Cert fault · Broken chain", GRADE_COLORS["F"], "#3b1720"),
    ]
    ry = py1 + 64
    for badge, desc, col, fill_bg in rows:
        draw.rounded_rectangle([px1 + 20, ry, px2 - 20, ry + 78], radius=14, fill="#0c1a33", outline=LINE, width=1)
        draw.rounded_rectangle([px1 + 32, ry + 18, px1 + 138, ry + 60], radius=10, fill=fill_bg, outline=col, width=2)
        bfont = _font(FONT_BOLD, 20)
        bbox = draw.textbbox((0, 0), badge, font=bfont)
        draw.text((px1 + 85 - (bbox[2] - bbox[0]) / 2 - bbox[0], ry + 39 - (bbox[3] - bbox[1]) / 2 - bbox[1]), badge, font=bfont, fill=col)
        draw.text((px1 + 152, ry + 28), desc, font=_fit(draw, desc, FONT_REGULAR, 18, (px2 - 34) - (px1 + 152)), fill=TEXT)
        ry += 92

    cta = "Scan free →"
    draw.text((W - 56 - draw.textlength(cta, font=_font(FONT_BOLD, 28)), H - 64),
              cta, font=_font(FONT_BOLD, 28), fill=ACCENT)
    return image


def render_product(product, coin=None):
    eyebrow, headline, description, accent = PRODUCT_CARDS[product]
    if coin:
        asset = coin["asset"]
        headline = f"{asset['name']} ({asset['symbol']})"
        description = f"{coin['family_label']} · {coin['level'].capitalize()} exposure"
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.rectangle((0, 0, W, 10), fill=accent)
    draw.rounded_rectangle((56, 154, W - 56, 514), radius=26, fill=CARD, outline=accent, width=2)
    draw.text((92, 192), eyebrow, font=_font(FONT_BOLD, 26), fill=accent)
    draw.text((92, 246), headline, font=_fit(draw, headline, FONT_BOLD, 60, 1016), fill=TEXT)
    draw.text((92, 344), description, font=_fit(draw, description, FONT_REGULAR, 32, 1016), fill=MUTED)
    draw.line([(92, 434), (W - 92, 434)], fill=LINE, width=1)
    draw.text((92, 456), "Passive Port-443 measurement · Offline-verifiable evidence", font=_font(FONT_REGULAR, 23), fill=TEXT)
    cta = "Open on ather-quantum.com →"
    draw.text((W - 56 - draw.textlength(cta, font=_font(FONT_BOLD, 26)), H - 64),
              cta, font=_font(FONT_BOLD, 26), fill=accent)
    return image


def render_report(pct, measured, week):
    """Branded, report-specific preview for sharing monthly research."""
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    _frame(draw)
    draw.text((60, 170), "Post-quantum TLS adoption", font=_font(FONT_REGULAR, 36), fill=MUTED)
    headline = f"{pct}% of responding top-1,000 sites are ready"
    draw.text((60, 235), headline, font=_fit(draw, headline, FONT_BOLD, 52, 790), fill=TEXT)
    draw.text((60, 315), f"Sites responding on HTTPS: {measured:,}", font=_font(FONT_REGULAR, 30), fill=MUTED)
    draw.text((60, 365), f"Weekly research · {week}", font=_font(FONT_REGULAR, 30), fill=MUTED)
    draw.ellipse([900, 170, 1140, 410], fill=CARD, outline=ACCENT, width=12)
    big = f"{pct}%"
    font = _fit(draw, big, FONT_BOLD, 78, 196)  # keep the value inside the circle (e.g. "61.2%")
    box = draw.textbbox((0, 0), big, font=font)
    draw.text((1020 - (box[2] - box[0]) / 2 - box[0], 290 - (box[3] - box[1]) / 2 - box[1]),
              big, font=font, fill=ACCENT)
    cta = "Read the open report →"
    draw.text((W - 60 - draw.textlength(cta, font=_font(FONT_BOLD, 30)), H - 70),
              cta, font=_font(FONT_BOLD, 30), fill=ACCENT)
    return image


def cached_png(cache_dir, key, build):
    """يعيد مسار PNG مخزّناً (يبنيه مرة واحدة). key يجب أن يتغير حين يتغير المحتوى."""
    os.makedirs(cache_dir, exist_ok=True)
    name = hashlib.sha256(key.encode()).hexdigest()[:32] + ".png"
    path = os.path.join(cache_dir, name)
    if not os.path.exists(path):
        tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:8]}.tmp"
        try:
            build().save(tmp, "PNG", optimize=True)
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
    return path
