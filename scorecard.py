# scorecard.py
# «الواقع مقابل المحاكاة»: يقارن أرقام كل أسبوع منذ الإطلاق بالسيناريوهات الثلاثة التي حُسبت في 2026-11-04
# (محاكاة مونت كارلو لـ 12 شهراً). يجيب عن سؤال واحد: أي سيناريو نعيشه فعلاً؟
import datetime as dt
import math

import analytics_db

LAUNCH = dt.date(2026, 11, 3)          # أول يوم بزوار حقيقيين
WEEKS_PER_MONTH = 4.345
COST_PER_MONTH = 3.0                    # 2026-11-23: خادم 80.211.34.89 بتجديد شهري 3€ (بعد إيقاف خادم Vultr)
COST_CURRENCY = "EUR"
COST_START = dt.date(2026, 11, 22)      # تاريخ الانتقال للخادم الجديد (قبل ذلك كان Vultr ضمن الرصيد المجاني)
CREDIT_UNTIL = COST_START               # اسم قديم محفوظ للتوافق

# visitors_m1, monthly growth, visitor→scan, scan→report, scan→subscription
# net_12m عُدّل في 2026-11-23 ليعكس تكلفة الخادم الجديدة 3€/شهر (36€/سنة) بدلاً من تقدير Vultr السابق (~1,353$/11 شهراً)
SCENARIOS = {
    "pessimistic": {"label": "Pessimistic", "label_ar": "متشائم", "visitors": 300, "growth": 1.10,
                    "scan": 0.05, "report": 0.002, "sub": 0.001, "net_12m": 10},
    "realistic": {"label": "Realistic", "label_ar": "واقعي", "visitors": 1500, "growth": 1.20,
                  "scan": 0.15, "report": 0.004, "sub": 0.003, "net_12m": 5244},
    "optimistic": {"label": "Optimistic", "label_ar": "متفائل", "visitors": 5000, "growth": 1.25,
                   "scan": 0.20, "report": 0.008, "sub": 0.005, "net_12m": 56206},
}


def expected_week(scenario, week_index):
    """المتوقع لأسبوع (0 = أسبوع الإطلاق) حسب سيناريو."""
    month = week_index / WEEKS_PER_MONTH
    visitors = scenario["visitors"] * scenario["growth"] ** month / WEEKS_PER_MONTH
    scans = visitors * scenario["scan"]
    return {"visitors": visitors, "scans": scans, "reports": scans * scenario["report"], "subs": scans * scenario["sub"]}


def actual_weeks(conn, owner_email="", today=None):
    """أرقام حقيقية لكل أسبوع (7 أيام تبدأ من يوم الإطلاق)، دون الروبوتات وزيارات/طلبات المالك."""
    today = today or dt.date.today()
    weeks = []
    start = LAUNCH
    index = 0
    while start <= today:
        end = start + dt.timedelta(days=7)
        a, b = start.isoformat(), end.isoformat()
        one = lambda sql, *args: conn.execute(sql, args).fetchone()[0] or 0
        weeks.append({
            "index": index, "start": a, "partial_days": min(7, (today - start).days + 1),
            "visitors": one("SELECT COUNT(DISTINCT visitor || day) FROM pageviews WHERE is_bot = 0 AND is_test = 0 "
                            "AND day >= ? AND day < ?", a, b),
            "scans": one("SELECT COUNT(*) FROM scans WHERE is_test = 0 AND created_at >= ? AND created_at < ?", a, b),
            "reports": one("SELECT COUNT(*) FROM orders WHERE is_test = 0 AND status = 'COMPLETED' "
                           "AND created_at >= ? AND created_at < ?", a, b),
            "revenue_by_currency": _revenue_by_currency(conn, a, b),
            "subs": one("SELECT COUNT(*) FROM monitor_accounts WHERE status = 'ACTIVE' AND lower(email) <> lower(?) "
                        "AND created_at >= ? AND created_at < ?", owner_email, a, b),
        })
        weeks[-1]["revenue"] = weeks[-1]["revenue_by_currency"].get(REVENUE_CURRENCY, 0)
        start, index = end, index + 1
    return weeks


REVENUE_CURRENCY = "USD"  # "revenue" (and net) is in USD only; other currencies are listed beside it, never added


def _revenue_by_currency(conn, a, b):
    """Paid reports and packs per currency (USD, EUR, USDT, USDC...). Amounts in different currencies are not summed."""
    totals = {}
    for sql in ("SELECT currency, SUM(CAST(amount AS REAL)) FROM orders WHERE is_test = 0 AND status = 'COMPLETED' "
                "AND created_at >= ? AND created_at < ? GROUP BY currency",
                "SELECT currency, SUM(CAST(amount AS REAL)) FROM packs WHERE is_test = 0 AND status = 'COMPLETED' "
                "AND paid_at >= ? AND paid_at < ? GROUP BY currency"):
        for currency, amount in conn.execute(sql, (a, b)).fetchall():
            key = (currency or "?").upper()
            totals[key] = round(totals.get(key, 0) + (amount or 0), 2)
    return totals


def closest_scenario(actual_visitors, week_index, fraction=1.0):
    """السيناريو الأقرب لعدد الزوار (مسافة لوغاريتمية: 300 مقابل 1500 فرق نسبي لا مطلق)."""
    best, best_dist = None, None
    for key, sc in SCENARIOS.items():
        exp = expected_week(sc, week_index)["visitors"] * fraction
        dist = abs(math.log((actual_visitors + 1) / (exp + 1)))
        if best_dist is None or dist < best_dist:
            best, best_dist = key, dist
    return best


SCENARIO_ORDER = ("pessimistic", "realistic", "optimistic")
OUTCOME_MIN_P = 0.05  # a scenario is rejected when the observed paid count is this unlikely under it


def _poisson_cdf(k, lam):
    """P(X <= k) for X ~ Poisson(lam)."""
    term = total = math.exp(-lam)
    for i in range(1, int(k) + 1):
        term *= lam / i
        total += term
    return min(1.0, total)


def outcome_check(rows, actual_paid):
    """Expected paid events (reports + new subs) since launch per scenario, and whether the real count fits it.

    The traffic verdict alone is misleading: one viral day can make the visitor curve look Optimistic while
    nothing sells. A scenario stays plausible only if P(paid <= actual) >= OUTCOME_MIN_P under that scenario."""
    out = {}
    for key in SCENARIO_ORDER:
        lam = sum(r["expected"][key]["reports"] + r["expected"][key]["subs"] for r in rows)
        p = _poisson_cdf(actual_paid, lam)
        out[key] = {"expected_paid": round(lam, 1), "p": round(p, 3), "plausible": p >= OUTCOME_MIN_P}
    return out


def outcome_verdict(traffic_verdict, check):
    """Traffic verdict, capped at the highest scenario the real sales still support (never above traffic)."""
    if not traffic_verdict:
        return None
    for key in reversed(SCENARIO_ORDER[:SCENARIO_ORDER.index(traffic_verdict) + 1]):
        if check[key]["plausible"]:
            return key
    return "pessimistic"


def build(conn, owner_email="", plans=None, today=None):
    weeks = actual_weeks(conn, owner_email, today)
    for w in weeks:  # أحداث داخل الصفحة (بدأت 2026-11-04): أين يتوقف الزائر؟
        end = (dt.date.fromisoformat(w["start"]) + dt.timedelta(days=7)).isoformat()
        w["events"] = analytics_db.event_funnel(conn, w["start"], end)
    rows = []
    for w in weeks:
        frac = w["partial_days"] / 7
        exp = {k: {m: round(v * frac, 2) for m, v in expected_week(sc, w["index"]).items()} for k, sc in SCENARIOS.items()}
        rows.append(dict(w, expected=exp, closest=closest_scenario(w["visitors"], w["index"], frac)))
    prices = {k: float(p["price"]) for k, p in (plans or {}).items()}
    active = conn.execute("SELECT plan, COUNT(*) FROM monitor_accounts WHERE status = 'ACTIVE' AND lower(email) <> lower(?) "
                          "GROUP BY plan", (owner_email,)).fetchall()
    mrr = sum(prices.get(plan, 0) * n for plan, n in active)
    totals = {m: sum(w[m] for w in weeks) for m in ("visitors", "scans", "reports", "revenue", "subs")}
    by_currency = {}
    for w in weeks:
        for currency, amount in w["revenue_by_currency"].items():
            by_currency[currency] = round(by_currency.get(currency, 0) + amount, 2)
    totals["revenue_by_currency"] = by_currency
    day = min(today or dt.date.today(), dt.date.today())
    paid_days = max(0, (day - COST_START).days + 1)     # الأيام على الخادم الجديد (3€/شهر) فقط تكلّف نقداً
    cost_so_far = COST_PER_MONTH * paid_days / 30.4
    eur_revenue = by_currency.get(COST_CURRENCY, 0)
    full = [r for r in rows if r["partial_days"] == 7]
    latest = (full or rows)[-1] if rows else None
    traffic_verdict = latest["closest"] if latest else None
    actual_paid = totals["reports"] + totals["subs"]
    check = outcome_check(rows, actual_paid)
    verdict = outcome_verdict(traffic_verdict, check)
    return {"weeks": rows, "totals": totals, "mrr": mrr, "cost_so_far": round(cost_so_far, 2),
            "net_so_far": round(eur_revenue - cost_so_far, 2), "breakeven_subs": math.ceil(COST_PER_MONTH / 27.06),
            "credit_until": CREDIT_UNTIL.isoformat(), "cost_start": COST_START.isoformat(),
            "cost_per_month": COST_PER_MONTH, "cost_currency": COST_CURRENCY,
            "verdict": verdict, "traffic_verdict": traffic_verdict, "outcome_check": check,
            "actual_paid": actual_paid, "scenarios": SCENARIOS,
            "conversion": {"scan": round(totals["scans"] / totals["visitors"], 4) if totals["visitors"] else None},
            "conversion_warning": conversion_warning(totals, traffic_verdict)}


def conversion_warning(totals, verdict):
    """الحكم بالزوار وحدهم مضلل: 70 زائراً بلا أي فحص ليس «واقعياً». ننبّه إن كان الفحص أقل من نصف المتوقع."""
    if not verdict or totals["visitors"] < 30:
        return None
    expected_rate = SCENARIOS[verdict]["scan"]
    actual_rate = totals["scans"] / totals["visitors"]
    if actual_rate < expected_rate / 2:
        return (f"Traffic matches {SCENARIOS[verdict]['label']}, but visitor→scan is {actual_rate:.1%} vs {expected_rate:.0%} "
                f"assumed: the homepage is not converting; revenue will track Pessimistic until this is fixed.")
    return None


def as_text(card):
    """نص البريد الأسبوعي (إنجليزي/عربي مختصر)."""
    lines = ["Quantum Aether — reality vs simulation", ""]
    lines.append("week start  | visitors (pess/real/opt expected) | scans | reports | new subs | closest")
    for w in card["weeks"]:
        e = w["expected"]
        tag = "" if w["partial_days"] == 7 else f" (partial {w['partial_days']}d)"
        lines.append(f"{w['start']}{tag} | {w['visitors']} ({e['pessimistic']['visitors']:.0f}/{e['realistic']['visitors']:.0f}/"
                     f"{e['optimistic']['visitors']:.0f}) | {w['scans']} (real. {e['realistic']['scans']:.0f}) | "
                     f"{w['reports']} | {w['subs']} | {SCENARIOS[w['closest']]['label']}")
    t = card["totals"]
    others = ", ".join(f"{amount:.2f} {cur}" for cur, amount in sorted(t.get("revenue_by_currency", {}).items())
                       if cur != REVENUE_CURRENCY)
    lines += ["", f"Since launch: {t['visitors']} visitors, {t['scans']} scans, {t['reports']} reports (${t['revenue']:.2f}"
                  f"{' + ' + others if others else ''}), "
                  f"{t['subs']} subscriptions. MRR €{card['mrr']:.2f}.",
              f"Cash cost so far €{card['cost_so_far']:.2f} (€{card['cost_per_month']:.0f}/month server since {card['cost_start']}); "
              f"EUR net €{card['net_so_far']:.2f}. "
              f"Break-even: {card['breakeven_subs']} Starter subscription{'s' if card['breakeven_subs'] != 1 else ''}.",
              f"Verdict: tracking the {SCENARIOS[card['verdict']]['label'].upper()} scenario "
              f"(الأقرب: {SCENARIOS[card['verdict']]['label_ar']})." if card["verdict"] else "No data yet."]
    if card["weeks"]:
        e = card["weeks"][-1]["events"]
        lines.append(f"On-page (latest week): focused box {e['focus']}, typed {e['type']}, example {e['example']}, "
                     f"submitted {e['submit']}, saw result {e['result']}, errors {e['error']}, monitoring CTA {e['monitoring_cta']}, "
                     f"buy clicks {e['buy_click']}.")
    if card.get("conversion_warning"):
        lines.append("WARNING: " + card["conversion_warning"])
    return "\n".join(lines)
