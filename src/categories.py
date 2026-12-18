from __future__ import annotations

from typing import Any

EXPENSE_CATEGORIES: list[dict[str, Any]] = [
    {"slug": "food", "name": "Продукты", "icon": "shopping-basket", "color": "#0D7A5F", "type": "expense", "share": 0.24},
    {"slug": "cafe", "name": "Кафе и кофе", "icon": "coffee", "color": "#C97A2B", "type": "expense", "share": 0.10},
    {"slug": "transport", "name": "Транспорт", "icon": "car", "color": "#34699A", "type": "expense", "share": 0.09},
    {"slug": "housing", "name": "Дом и ЖКХ", "icon": "home", "color": "#5B6472", "type": "expense", "share": 0.26},
    {"slug": "subscriptions", "name": "Подписки", "icon": "repeat", "color": "#7B5B8F", "type": "expense", "share": 0.04},
    {"slug": "shopping", "name": "Покупки", "icon": "shopping-bag", "color": "#B84A4A", "type": "expense", "share": 0.11},
    {"slug": "health", "name": "Здоровье", "icon": "heart-pulse", "color": "#2E8B7A", "type": "expense", "share": 0.05},
    {"slug": "entertainment", "name": "Досуг", "icon": "ticket", "color": "#9B6D3B", "type": "expense", "share": 0.05},
    {"slug": "travel", "name": "Поездки", "icon": "plane", "color": "#457B9D", "type": "expense", "share": 0.03},
    {"slug": "other", "name": "Другое", "icon": "tag", "color": "#7C828D", "type": "expense", "share": 0.03},
]

INCOME_CATEGORIES: list[dict[str, Any]] = [
    {"slug": "salary", "name": "Зарплата", "icon": "briefcase", "color": "#0D7A5F", "type": "income", "share": 0.0},
    {"slug": "freelance", "name": "Подработка", "icon": "laptop", "color": "#2E8B7A", "type": "income", "share": 0.0},
    {"slug": "cashback", "name": "Кэшбэк и возврат", "icon": "sparkles", "color": "#34699A", "type": "income", "share": 0.0},
]

ALL_CATEGORIES: list[dict[str, Any]] = EXPENSE_CATEGORIES + INCOME_CATEGORIES
CATEGORY_MAP: dict[str, dict[str, Any]] = {c["slug"]: c for c in ALL_CATEGORIES}
EXPENSE_SLUGS: set[str] = {c["slug"] for c in EXPENSE_CATEGORIES}
INCOME_SLUGS: set[str] = {c["slug"] for c in INCOME_CATEGORIES}

CURRENCY_SYMBOLS: dict[str, str] = {
    "RUB": "₽",
    "USD": "$",
    "EUR": "€",
    "KZT": "₸",
    "USDT": "USDT",
}

SUPPORTED_CURRENCIES: list[str] = ["RUB", "USD", "EUR", "KZT"]


def get_category(slug: str, tx_type: str = "expense") -> dict[str, Any]:
    if slug in CATEGORY_MAP:
        return CATEGORY_MAP[slug]
    return CATEGORY_MAP["salary"] if tx_type == "income" else CATEGORY_MAP["other"]


def currency_symbol(code: str) -> str:
    return CURRENCY_SYMBOLS.get((code or "RUB").upper(), "₽")


def format_amount(amount: float, currency: str = "RUB", show_sign: bool = False) -> str:
    sym = currency_symbol(currency)
    val = float(amount or 0)
    abs_val = abs(val)
    if abs(abs_val - round(abs_val)) < 0.005:
        formatted = f"{int(round(abs_val)):,}".replace(",", "\u00a0")
    else:
        whole, frac = f"{abs_val:,.2f}".split(".")
        formatted = f"{whole.replace(',', '\u00a0')},{frac}"
    sign = ""
    if val < 0:
        sign = "−"
    elif show_sign and val > 0:
        sign = "+"
    if sym in ("$", "€"):
        return f"{sign}{sym}{formatted}"
    return f"{sign}{formatted}\u00a0{sym}"
