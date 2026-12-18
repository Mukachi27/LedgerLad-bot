from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from src.categories import CATEGORY_MAP, EXPENSE_CATEGORIES, format_amount


def _fmt_round(amount: float, currency: str) -> str:
    return format_amount(round(float(amount or 0)), currency)
from src.db import ensure_user, get_category_budgets, list_transactions, normalize_merchant_keyword


MONTH_NAMES_RU = {
    1: "Январь", 2: "Февраль", 3: "Март", 4: "Апрель", 5: "Май", 6: "Июнь",
    7: "Июль", 8: "Август", 9: "Сентябрь", 10: "Октябрь", 11: "Ноябрь", 12: "Декабрь",
}


def prev_month_key(month_key: str) -> str:
    year, month = map(int, month_key.split("-"))
    first = date(year, month, 1)
    prev = first - timedelta(days=1)
    return prev.strftime("%Y-%m")


def month_label_ru(month_key: str) -> str:
    try:
        year, month = map(int, month_key.split("-"))
        return f"{MONTH_NAMES_RU.get(month, month_key)} {year}"
    except Exception:
        return month_key


def _plural_ru(n: int, form1: str, form2: str, form5: str) -> str:
    n_abs = abs(int(n)) % 100
    n1 = n_abs % 10
    if 11 <= n_abs <= 19:
        return form5
    if n1 == 1:
        return form1
    if 2 <= n1 <= 4:
        return form2
    return form5


def compute_month_analytics(
    user_tg_id: int,
    month_key: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    today = date.today()
    cur_month_key = today.strftime("%Y-%m")
    mk = month_key or cur_month_key
    try:
        year, month = map(int, mk.split("-"))
        days_in_month = calendar.monthrange(year, month)[1]
    except Exception:
        mk = cur_month_key
        year, month = today.year, today.month
        days_in_month = calendar.monthrange(year, month)[1]

    user = ensure_user(user_tg_id, db_path=db_path)
    currency = user["currency"]
    monthly_budget = float(user["monthly_budget"] or 0)
    category_limits = get_category_budgets(user_tg_id, db_path=db_path)

    txs = list_transactions(user_tg_id, month_key=mk, limit=1000, db_path=db_path)
    pmk = prev_month_key(mk)
    prev_txs = list_transactions(user_tg_id, month_key=pmk, limit=1000, db_path=db_path)

    spent = round(sum(t["amount"] for t in txs if t["type"] == "expense"), 2)
    income = round(sum(t["amount"] for t in txs if t["type"] == "income"), 2)
    net = round(income - spent, 2)
    prev_spent = round(sum(t["amount"] for t in prev_txs if t["type"] == "expense"), 2)
    savings_rate_pct = round(((income - spent) / income) * 100, 1) if income > 0 else None

    if mk == cur_month_key:
        days_elapsed = max(1, today.day)
        days_left = max(0, days_in_month - today.day)
    elif mk < cur_month_key:
        days_elapsed = days_in_month
        days_left = 0
    else:
        days_elapsed = 0
        days_left = days_in_month

    remaining_budget = round(monthly_budget - spent, 2) if monthly_budget > 0 else 0.0
    budget_pct = round((spent / monthly_budget) * 100, 1) if monthly_budget > 0 else 0.0
    planned_daily = round(monthly_budget / days_in_month, 2) if monthly_budget > 0 else 0.0
    daily_avg = round(spent / days_elapsed, 2) if days_elapsed > 0 else 0.0
    safe_to_spend_daily = (
        round(max(0.0, remaining_budget) / max(1, days_left), 2)
        if monthly_budget > 0 and days_left > 0
        else 0.0
    )

    if mk == cur_month_key:
        projected_month_spend = round(daily_avg * days_in_month, 2)
    else:
        projected_month_spend = spent
    projected_delta = round(projected_month_spend - monthly_budget, 2) if monthly_budget > 0 else 0.0

    # Pace status
    pace_ratio = (projected_month_spend / monthly_budget) if monthly_budget > 0 else 0.0
    if monthly_budget <= 0:
        pace_status = "ok"
    elif spent > monthly_budget or pace_ratio > 1.08:
        pace_status = "over"
    elif pace_ratio > 0.96:
        pace_status = "warn"
    else:
        pace_status = "ok"

    mom_delta_pct: float | None = None
    if prev_spent > 0:
        mom_delta_pct = round(((spent - prev_spent) / prev_spent) * 100, 1)

    # Fair same-period comparison for current month
    prev_same_period_spent = 0.0
    for t in prev_txs:
        if t["type"] == "expense":
            try:
                day_num = int(t["occurred_at"][8:10])
                if day_num <= days_elapsed:
                    prev_same_period_spent += t["amount"]
            except Exception:
                pass
    prev_same_period_spent = round(prev_same_period_spent, 2)

    # Daily spending series
    daily_totals: dict[int, float] = defaultdict(float)
    for t in txs:
        if t["type"] == "expense":
            try:
                d_num = int(t["occurred_at"][8:10])
                daily_totals[d_num] += t["amount"]
            except Exception:
                pass

    spike_threshold = max(daily_avg * 1.9, planned_daily * 1.8, 1200.0)
    daily_series: list[dict[str, Any]] = []
    for d in range(1, days_in_month + 1):
        amt = round(daily_totals.get(d, 0.0), 2)
        d_str = f"{year:04d}-{month:02d}-{d:02d}"
        is_future = mk == cur_month_key and d > today.day
        daily_series.append(
            {
                "day": d,
                "date": d_str,
                "amount": amt,
                "is_spike": bool(amt > spike_threshold and amt > 0),
                "is_future": is_future,
                "is_today": d_str == today.isoformat(),
            }
        )

    # Category breakdown
    cur_cat_spent: dict[str, float] = defaultdict(float)
    cur_cat_count: dict[str, int] = defaultdict(int)
    prev_cat_spent: dict[str, float] = defaultdict(float)
    for t in txs:
        if t["type"] == "expense":
            cur_cat_spent[t["category"]] += t["amount"]
            cur_cat_count[t["category"]] += 1
    for t in prev_txs:
        if t["type"] == "expense":
            prev_cat_spent[t["category"]] += t["amount"]

    categories_breakdown: list[dict[str, Any]] = []
    for cat in EXPENSE_CATEGORIES:
        slug = cat["slug"]
        val = round(cur_cat_spent.get(slug, 0.0), 2)
        p_val = round(prev_cat_spent.get(slug, 0.0), 2)
        lim = round(float(category_limits.get(slug, 0.0)), 2)
        share_pct = round((val / spent) * 100, 1) if spent > 0 else 0.0
        lim_pct = round((val / lim) * 100, 1) if lim > 0 else 0.0
        if lim <= 0:
            status = "none"
        elif val > lim:
            status = "over"
        elif lim_pct >= 80:
            status = "warn"
        else:
            status = "ok"
        delta_pct = round(((val - p_val) / p_val) * 100, 1) if p_val > 0 else None
        categories_breakdown.append(
            {
                "slug": slug,
                "name": cat["name"],
                "icon": cat["icon"],
                "color": cat["color"],
                "spent": val,
                "share_pct": share_pct,
                "limit": lim,
                "limit_pct": lim_pct,
                "status": status,
                "prev_spent": p_val,
                "delta_pct": delta_pct,
                "tx_count": cur_cat_count.get(slug, 0),
            }
        )
    categories_breakdown.sort(key=lambda c: (-c["spent"], -c["limit"], c["name"]))

    # Recurring payments & subscriptions detection
    prev_merchants = {
        normalize_merchant_keyword(t["merchant"])
        for t in prev_txs
        if t["type"] == "expense"
    }
    recurring_map: dict[str, dict[str, Any]] = {}
    for t in txs:
        if t["type"] != "expense":
            continue
        kw = normalize_merchant_keyword(t["merchant"])
        if t["is_recurring"] or (kw and kw in prev_merchants and t["category"] in ("subscriptions", "housing")):
            key = kw or t["merchant"].lower()
            if key not in recurring_map:
                recurring_map[key] = {
                    "merchant": t["merchant"],
                    "category": t["category"],
                    "category_name": CATEGORY_MAP[t["category"]]["name"],
                    "category_color": CATEGORY_MAP[t["category"]]["color"],
                    "category_icon": CATEGORY_MAP[t["category"]]["icon"],
                    "amount": t["amount"],
                    "occurred_at": t["occurred_at"],
                }
    recurring_items = sorted(recurring_map.values(), key=lambda x: -x["amount"])
    recurring_total = round(sum(r["amount"] for r in recurring_items), 2)
    # Separate pure subscriptions (excluding housing/rent/utilities)
    subs_items = [r for r in recurring_items if r["category"] == "subscriptions"]
    subs_total = round(sum(r["amount"] for r in subs_items), 2)

    # Small impulse purchases (< 600 in cafe, shopping, entertainment, other)
    impulse_cats = {"cafe", "shopping", "entertainment", "other"}
    small_txs = [
        t for t in txs
        if t["type"] == "expense" and t["category"] in impulse_cats and t["amount"] <= 600
    ]
    small_total = round(sum(t["amount"] for t in small_txs), 2)

    # Weekday vs Weekend average spend
    weekday_sum = 0.0
    weekend_sum = 0.0
    weekday_days = 0
    weekend_days = 0
    limit_day = days_elapsed if days_elapsed > 0 else 0
    for d in range(1, limit_day + 1):
        wd = date(year, month, d).weekday()
        amt = daily_totals.get(d, 0.0)
        if wd >= 5:
            weekend_sum += amt
            weekend_days += 1
        else:
            weekday_sum += amt
            weekday_days += 1
    weekday_avg = round(weekday_sum / weekday_days, 2) if weekday_days > 0 else 0.0
    weekend_avg = round(weekend_sum / weekend_days, 2) if weekend_days > 0 else 0.0
    weekend_ratio = round(weekend_avg / weekday_avg, 2) if weekday_avg > 0 else 0.0

    # Today's spend
    today_iso = today.isoformat()
    today_spent = round(sum(t["amount"] for t in txs if t["type"] == "expense" and t["occurred_at"] == today_iso), 2)
    today_count = sum(1 for t in txs if t["occurred_at"] == today_iso)

    return {
        "month": mk,
        "month_label": month_label_ru(mk),
        "currency": currency,
        "is_current_month": mk == cur_month_key,
        "spent": spent,
        "income": income,
        "net": net,
        "savings_rate_pct": savings_rate_pct,
        "monthly_budget": monthly_budget,
        "budget_pct": budget_pct,
        "remaining_budget": remaining_budget,
        "days_elapsed": days_elapsed,
        "days_in_month": days_in_month,
        "days_left": days_left,
        "daily_avg": daily_avg,
        "planned_daily": planned_daily,
        "safe_to_spend_daily": safe_to_spend_daily,
        "projected_month_spend": projected_month_spend,
        "projected_delta": projected_delta,
        "pace_status": pace_status,
        "prev_spent": prev_spent,
        "prev_same_period_spent": prev_same_period_spent,
        "mom_delta_pct": mom_delta_pct,
        "tx_count": len(txs),
        "expense_count": sum(1 for t in txs if t["type"] == "expense"),
        "today_spent": today_spent,
        "today_count": today_count,
        "daily_series": daily_series,
        "categories": categories_breakdown,
        "category_limits": category_limits,
        "recurring": {
            "items": recurring_items,
            "monthly_total": recurring_total,
            "yearly_total": round(recurring_total * 12, 2),
            "subs_count": len(subs_items),
            "subs_monthly_total": subs_total,
            "subs_yearly_total": round(subs_total * 12, 2),
        },
        "small_expenses": {
            "count": len(small_txs),
            "total": small_total,
        },
        "weekday_vs_weekend": {
            "weekday_avg": weekday_avg,
            "weekend_avg": weekend_avg,
            "ratio": weekend_ratio,
        },
    }


def build_recommendations(analytics: dict[str, Any], currency: str | None = None) -> dict[str, Any]:
    """Generate crisp, quantified, rule-based Russian financial recommendations."""
    cur = currency or analytics.get("currency", "RUB")
    recs: list[dict[str, Any]] = []
    spent = float(analytics["spent"])
    budget = float(analytics["monthly_budget"])
    projected = float(analytics["projected_month_spend"])
    days_left = int(analytics["days_left"])
    safe_daily = float(analytics["safe_to_spend_daily"])
    cats = analytics["categories"]
    recurring = analytics["recurring"]
    small = analytics["small_expenses"]
    wvw = analytics["weekday_vs_weekend"]

    if spent == 0:
        return {
            "summary": "Добавьте первые траты за месяц — расчёт сразу покажет темп бюджета, перерасход по категориям и где можно сэкономить.",
            "potential_monthly_savings": 0.0,
            "score": 100,
            "recommendations": [
                {
                    "id": "empty_start",
                    "title": "Начните с одной фразы",
                    "body": "Напишите в бот или форму быстрого ввода «кофе 350, такси 650» — операции разложатся по категориям автоматически.",
                    "impact_amount": 0.0,
                    "severity": "good",
                    "category": None,
                    "action_label": "Добавить трату",
                    "action_type": "open_add",
                }
            ],
            "recurring": recurring,
        }

    # 1. Pace & forecast vs monthly budget
    if budget > 0:
        overage = round(projected - budget, 0)
        if analytics["is_current_month"] and overage > 500:
            trim_day = round(analytics["daily_avg"] - safe_daily, 0) if days_left > 0 else 0
            recs.append(
                {
                    "id": "pace_over",
                    "title": "Риск выйти за бюджет месяца",
                    "body": (
                        f"При текущем темпе ({_fmt_round(analytics['daily_avg'], cur)}/день) "
                        f"к концу месяца выйдет около {_fmt_round(projected, cur)} — на {_fmt_round(overage, cur)} выше лимита. "
                        + (
                            f"Чтобы уложиться в план, держите расходы до {_fmt_round(safe_daily, cur)}/день "
                            f"(минус {_fmt_round(trim_day, cur)} в день)."
                            if days_left > 0
                            else "Пересмотрите лимит или крупные покупки на следующий месяц."
                        )
                    ),
                    "impact_amount": overage,
                    "severity": "high",
                    "category": None,
                    "action_label": "Проверить бюджет",
                    "action_type": "open_budget",
                }
            )
        elif analytics["is_current_month"] and overage <= -1500:
            recs.append(
                {
                    "id": "pace_good",
                    "title": "Хороший запас по бюджету",
                    "body": (
                        f"Вы идёте ниже плана: прогноз месяца — {_fmt_round(projected, cur)}, "
                        f"это оставит около {_fmt_round(abs(overage), cur)} свободного запаса. "
                        f"До конца месяца комфортно тратить до {_fmt_round(safe_daily, cur)} в день."
                    ),
                    "impact_amount": 0.0,
                    "severity": "good",
                    "category": None,
                    "action_label": None,
                    "action_type": None,
                }
            )

    # 2. Over-budget / near-limit categories
    over_cats = [c for c in cats if c["limit"] > 0 and c["status"] == "over"]
    warn_cats = [c for c in cats if c["limit"] > 0 and c["status"] == "warn"]

    for c in over_cats[:2]:
        overshoot = round(c["spent"] - c["limit"], 0)
        recs.append(
            {
                "id": f"cat_over_{c['slug']}",
                "title": f"Превышен лимит: {c['name']}",
                "body": (
                    f"Потрачено {format_amount(c['spent'], cur)} при лимите {format_amount(c['limit'], cur)} "
                    f"({int(round(c['limit_pct']))}%). Вы уже вышли за план на {format_amount(overshoot, cur)} — "
                    f"поставьте паузу в этой категории или скорректируйте лимит."
                ),
                "impact_amount": overshoot,
                "severity": "high",
                "category": c["slug"],
                "action_label": "Изменить лимит",
                "action_type": "edit_limit",
            }
        )

    for c in warn_cats[:2]:
        left = round(c["limit"] - c["spent"], 0)
        recs.append(
            {
                "id": f"cat_warn_{c['slug']}",
                "title": f"Почти у лимита: {c['name']}",
                "body": (
                    f"Уже израсходовано {int(round(c['limit_pct']))}% лимита ({format_amount(c['spent'], cur)} "
                    f"из {format_amount(c['limit'], cur)}). Осталось {format_amount(left, cur)}"
                    + (f" на {days_left} {_plural_ru(days_left, 'день', 'дня', 'дней')}." if days_left > 0 else ".")
                ),
                "impact_amount": round(c["spent"] * 0.15, 0),
                "severity": "medium",
                "category": c["slug"],
                "action_label": "Посмотреть траты",
                "action_type": "open_category",
            }
        )

    # 3. Biggest MoM jump
    jump_candidates = [
        c for c in cats
        if c["delta_pct"] is not None
        and c["delta_pct"] >= 25
        and c["spent"] >= 2000
        and c["status"] != "over"
        and c["slug"] not in ("housing", "subscriptions")
    ]
    jump_candidates.sort(key=lambda c: -(c["spent"] - c["prev_spent"]))
    if jump_candidates:
        c = jump_candidates[0]
        diff = round(c["spent"] - c["prev_spent"], 0)
        save_est = round(diff * 0.5, 0)
        recs.append(
            {
                "id": f"mom_jump_{c['slug']}",
                "title": f"Рост трат на «{c['name']}»: +{int(round(c['delta_pct']))}%",
                "body": (
                    f"За этот месяц ушло {format_amount(c['spent'], cur)} против {format_amount(c['prev_spent'], cur)} "
                    f"в прошлом (+{format_amount(diff, cur)}). Если вернуть категорию хотя бы на полпути к прошлому уровню, "
                    f"останется примерно {format_amount(save_est, cur)}."
                ),
                "impact_amount": save_est,
                "severity": "medium",
                "category": c["slug"],
                "action_label": "Посмотреть траты",
                "action_type": "open_category",
            }
        )

    # 4. Small impulse spending (< 600)
    if small["count"] >= 4 and small["total"] >= 1500:
        save_third = round(small["total"] * 0.33, -1)
        recs.append(
            {
                "id": "small_expenses",
                "title": f"Незаметные траты до 600 ₽: {small['count']} {_plural_ru(small['count'], 'покупка', 'покупки', 'покупок')}",
                "body": (
                    f"Кофе, перекусы и мелкие заказы сложились в {format_amount(small['total'], cur)}. "
                    f"Если убрать треть таких спонтанных покупок, это освободит около {format_amount(save_third, cur)} в месяц "
                    f"({format_amount(save_third * 12, cur)} в год)."
                ),
                "impact_amount": save_third,
                "severity": "medium",
                "category": "cafe",
                "action_label": "Открыть операции",
                "action_type": "open_category",
            }
        )

    # 5. Subscriptions audit
    if recurring["subs_count"] >= 3 and recurring["subs_monthly_total"] >= 1200:
        # Suggest reviewing 25% or least-used subscription
        save_subs = round(recurring["subs_monthly_total"] * 0.3, -1)
        recs.append(
            {
                "id": "subs_audit",
                "title": f"Аудит подписок: {format_amount(recurring['subs_yearly_total'], cur)} в год",
                "body": (
                    f"У вас {recurring['subs_count']} {_plural_ru(recurring['subs_count'], 'регулярный сервис', 'регулярных сервиса', 'регулярных сервисов')} "
                    f"на {format_amount(recurring['subs_monthly_total'], cur)}/мес. Отключите хотя бы 1–2 редко используемых — "
                    f"экономия около {format_amount(save_subs, cur)} каждый месяц."
                ),
                "impact_amount": save_subs,
                "severity": "medium",
                "category": "subscriptions",
                "action_label": "Задать лимит",
                "action_type": "edit_limit",
            }
        )

    # 6. Weekend skew
    if wvw["ratio"] >= 1.45 and wvw["weekend_avg"] >= 1500:
        recs.append(
            {
                "id": "weekend_skew",
                "title": f"В выходные тратите в {wvw['ratio']:.1f}× больше".replace(".", ","),
                "body": (
                    f"Средний расход в будни — {format_amount(wvw['weekday_avg'], cur)}/день, "
                    f"а в выходные — {format_amount(wvw['weekend_avg'], cur)}/день. "
                    f"Запланируйте лимит на субботу и воскресенье заранее, чтобы не ломать бюджет недели."
                ),
                "impact_amount": round((wvw["weekend_avg"] - wvw["weekday_avg"]) * 4 * 0.4, -1),
                "severity": "medium",
                "category": None,
                "action_label": None,
                "action_type": None,
            }
        )

    # Ensure there is always at least one card
    if not recs:
        recs.append(
            {
                "id": "all_good",
                "title": "Ровный темп расходов",
                "body": "Критичных перекосов и превышений не найдено. Продолжайте фиксировать траты — пересчёт обновится мгновенно.",
                "impact_amount": 0.0,
                "severity": "good",
                "category": None,
                "action_label": None,
                "action_type": None,
            }
        )

    # Sort: high first, then medium, then good
    sev_order = {"high": 0, "medium": 1, "good": 2}
    recs.sort(key=lambda r: (sev_order.get(r["severity"], 3), -r["impact_amount"]))

    # Estimate non-overlapping monthly saving potential (avoid double-counting pace_over + categories)
    cat_impact = sum(r["impact_amount"] for r in recs if r["id"] != "pace_over" and r["severity"] != "good")
    pace_impact = next((r["impact_amount"] for r in recs if r["id"] == "pace_over"), 0.0)
    potential = round(min(spent * 0.35, max(pace_impact, cat_impact)), -1) if max(pace_impact, cat_impact) > 0 else 0.0

    # Simple 0..100 health score
    score = 92
    if analytics["pace_status"] == "over":
        score -= 22
    elif analytics["pace_status"] == "warn":
        score -= 10
    score -= min(24, len(over_cats) * 12)
    score -= min(12, len(warn_cats) * 4)
    score = max(25, min(100, score))

    # Crisp executive summary
    if analytics["pace_status"] == "over":
        summary = (
            f"Темп расходов выше плана: прогноз месяца — {_fmt_round(projected, cur)}. "
            f"Есть понятный резерв сэкономить около {_fmt_round(potential, cur)}."
        )
    elif analytics["pace_status"] == "warn":
        summary = (
            f"Расходы идут вплотную к бюджету ({int(round(analytics['budget_pct']))}%). "
            f"Пара точечных правок даст запас примерно {format_amount(potential, cur)}/мес."
        )
    else:
        if potential > 0:
            summary = (
                f"Общий бюджет под контролем, но в отдельных категориях есть резерв экономии "
                f"около {format_amount(potential, cur)} в месяц."
            )
        else:
            summary = "Бюджет в здоровом темпе — значимых перерасходов не обнаружено."

    return {
        "summary": summary,
        "potential_monthly_savings": float(max(0.0, potential)),
        "score": score,
        "recommendations": recs[:6],
        "recurring": recurring,
    }
