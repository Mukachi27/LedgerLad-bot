from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from src.categories import CATEGORY_MAP, EXPENSE_SLUGS, INCOME_SLUGS

# Built-in Russian dictionary (all normalized: lowercase, 'ё' -> 'е')
EXPENSE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "food": (
        "вкусвилл", "пятерочка", "перекресток", "магнит", "лента", "ашан", "метро кэш", "дикси",
        "азбука вкуса", "самокат", "яндекс лавка", "лавка", "сбермаркет", "купер", "глобус",
        "красное белое", "красное и белое", "кб", "продукты", "еда домой", "супермаркет",
        "рынок", "овощи", "фрукты", "мясо", "рыба", "хлеб", "молоко", "сыр", "яйца", "крупа",
        "пекарня", "булочная", "магазин", "вода", "бакалея", "чижик", "светофор", "верныи",
        "верный", "окей", "о'кей", "спар", "spar", "ярмарка", "ферма", "доставка продуктов",
    ),
    "cafe": (
        "кофе", "кофейня", "кафе", "ресторан", "бар", "паб", "обед", "ланч", "бизнес-ланч",
        "ужин", "завтрак", "перекус", "шаурма", "пицца", "суши", "роллы", "бургер", "фастфуд",
        "доставка еды", "яндекс еда", "деливери", "delivery", "surf coffee", "surf", "дринкит",
        "скуратов", "кофемания", "шоколадница", "старбакс", "stars coffee", "теремок",
        "вкусно и точка", "бургер кинг", "ростикс", "kfc", "додо", "dodo", "osteria", "якитория",
        "тануки", "чайхана", "столовая", "кондитерская", "латте", "капучино", "американо",
        "раф", "фильтр", "эспрессо", "матча", "круассан", "пирожное", "торт", "пекарни",
    ),
    "transport": (
        "такси", "яндекс го", "яндекс go", "yandex go", "убер", "uber", "ситимобил", "maxim",
        "метро", "тройка", "подорожник", "автобус", "трамвай", "троллейбус", "электричка",
        "мцд", "мцк", "проезд", "проездной", "билет на поезд", "каршеринг", "делимобиль",
        "ситидрайв", "белка", "belkacar", "бензин", "азс", "газпромнефть", "лукойл", "роснефть",
        "татнефть", "шелл", "заправка", "топливо", "парковка", "мойка", "автомойка", "шиномонтаж",
        "сто", "автосервис", "осаго", "каско", "штраф гибдд", "самокат аренда", "вуш", "whoosh",
        "юрент", "urent", "то", "авто", "машина",
    ),
    "housing": (
        "жкх", "коммуналка", "квартплата", "аренда", "квартира", "съем", "ипотека", "электричество",
        "свет", "газ", "отопление", "управляющая компания", "домофон", "капремонт",
        "интернет", "ростелеком", "дом ру", "дом.ру", "мгтс", "ремонт", "сантехник", "электрик",
        "уборка", "клининг", "леруа", "лемана", "obi", "оби", "петрович", "ikea", "икеа",
        "hoff", "мебель", "бытовая химия", "порошок", "для дома", "стройматериалы",
    ),
    "subscriptions": (
        "подписка", "яндекс плюс", "яндекс+", "telegram premium", "телеграм премиум", "тг премиум",
        "кинопоиск", "иви", "ivi", "okko", "окко", "wink", "амедиатека", "kion", "spotify",
        "спотифай", "apple music", "apple one", "icloud", "google one", "netflix", "нетфликс",
        "youtube premium", "ютуб премиум", "vpn", "впн", "chatgpt", "связь", "мобильная связь",
        "мтс", "билайн", "мегафон", "теле2", "tele2", "t2", "тинькофф мобайл", "т-мобайл",
        "тариф", "абонемент", "фитнес", "спортзал", "тренажерка", "зал", "патреон", "бусти",
        "boosty", "хостинг", "домен", "сервер", "облако",
    ),
    "shopping": (
        "озон", "ozon", "вайлдберриз", "wildberries", "вб", "wb", "яндекс маркет", "маркет",
        "мегамаркет", "авито", "алиэкспресс", "aliexpress", "lamoda", "ламода", "одежда",
        "обувь", "кроссовки", "куртка", "свитер", "джинсы", "футболка", "рубашка", "платье",
        "косметика", "золотое яблоко", "летуаль", "рив гош", "подружка", "парфюм", "духи",
        "техника", "днс", "dns", "мвидео", "м.видео", "ситилинк", "эльдорадо", "подарок",
        "подарки", "цветы", "букет", "маркетплейс", "покупка", "покупки", "шопинг", "канцтовары",
        "аксессуары", "часы", "сумка", "наушники", "телефон", "ноутбук", "зоомагазин", "корм",
    ),
    "health": (
        "аптека", "горздрав", "ригла", "еаптека", "здравсити", "лекарства", "таблетки", "витамины",
        "магний", "омега", "врач", "доктор", "клиника", "поликлиника", "анализы", "инвитро",
        "гемотест", "хеликс", "стоматолог", "зубы", "стоматология", "офтальмолог", "линзы",
        "очки", "массаж", "психолог", "терапевт", "мрт", "узи", "прием врача", "здоровье",
        "медцентр", "страховка", "дмс", "парикмахер", "стрижка", "барбершоп", "салон", "маникюр",
    ),
    "entertainment": (
        "кино", "кинотеатр", "театр", "концерт", "выставка", "музей", "стендап", "фестиваль",
        "книга", "книги", "лабиринт", "литрес", "букмейт", "читай-город", "игры", "steam",
        "стим", "playstation", "ps store", "xbox", "бильярд", "боулинг", "караоке", "клуб",
        "вечеринка", "каток", "аквапарк", "хобби", "билеты", "развлечения", "досуг", "подписка игры",
        "квест", "настолки",
    ),
    "travel": (
        "авиа", "авиабилет", "самолет", "аэрофлот", "победа", "s7", "ржд", "поезд", "сапсан",
        "отель", "гостиница", "хостел", "апартаменты", "суточно", "островок", "путешествие",
        "отпуск", "поездка", "тур", "экскурсия", "виза", "чемодан", "аэропорт", "трансфер",
        "duty free", "дьюти фри", "курорт", "санаторий",
    ),
}

INCOME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "salary": ("зарплата", "зп", "аванс", "премия", "оклад", "бонус", "стипендия", "доход", "выплата"),
    "freelance": ("фриланс", "подработка", "проект", "заказ", "гонорар", "консультация", "услуги", "перевод от", "продажа", "авито продал"),
    "cashback": ("кэшбэк", "кешбэк", "cashback", "возврат", "вернули", "проценты", "вклад", "дивиденды"),
}

RECURRING_HINTS: tuple[str, ...] = (
    "подписка", "яндекс плюс", "яндекс+", "telegram premium", "телеграм премиум", "тг премиум",
    "кинопоиск", "иви", "ivi", "okko", "окко", "wink", "амедиатека", "kion", "spotify",
    "apple music", "apple one", "icloud", "google one", "netflix", "youtube premium",
    "жкх", "коммуналка", "квартплата", "аренда", "ипотека", "интернет", "связь",
    "мобильная связь", "тариф", "абонемент", "фитнес", "зарплата", "зп", "оклад", "vpn", "впн",
)

_NUMBER_RE = re.compile(
    r"(?<!\w)([+\-])?\s*(\d{1,3}(?:[\s\u00a0]\d{3})+|\d+(?:[.,]\d{1,2})?)\s*(к|k|тыс\.?|т\.?р\.?)?\s*(₽|руб\.?|р\.?|\$|usd|€|eur|₸|kzt)?(?!\w)",
    re.IGNORECASE,
)

_CURRENCY_MAP = {
    "₽": "RUB", "руб": "RUB", "руб.": "RUB", "р": "RUB", "р.": "RUB",
    "$": "USD", "usd": "USD",
    "€": "EUR", "eur": "EUR",
    "₸": "KZT", "kzt": "KZT",
}

_DATE_WORDS: list[tuple[re.Pattern[str], int]] = [
    (re.compile(r"(?<!\w)позавчера(?!\w)", re.IGNORECASE), -2),
    (re.compile(r"(?<!\w)вчера(?!\w)", re.IGNORECASE), -1),
    (re.compile(r"(?<!\w)сегодня(?!\w)", re.IGNORECASE), 0),
]


def _norm(s: str) -> str:
    return (s or "").lower().replace("ё", "е")


def _split_entries(text: str) -> list[str]:
    """Split natural Russian text into individual expense/income clauses."""
    raw = text.strip()
    if not raw:
        return []
    # Split on newlines and semicolons first
    chunks: list[str] = []
    for line in re.split(r"[\n\r;]+", raw):
        line = line.strip()
        if not line:
            continue
        # Split on comma ONLY when not between digits (preserves 350,50)
        parts = re.split(r",(?!\d{1,2}(?:\D|$))", line)
        for p in parts:
            p = p.strip()
            if not p:
                continue
            # Split on Russian " и " only if both sides contain a digit
            and_parts = re.split(r"\s+и\s+", p, flags=re.IGNORECASE)
            if len(and_parts) > 1 and all(re.search(r"\d", ap) for ap in and_parts):
                chunks.extend(ap.strip() for ap in and_parts if ap.strip())
            else:
                chunks.append(p)
    return chunks


def _parse_amount_match(match: re.Match[str], default_currency: str) -> tuple[float, str, str]:
    sign = match.group(1) or ""
    num_raw = match.group(2).replace(" ", "").replace("\u00a0", "").replace(",", ".")
    mult_raw = (match.group(3) or "").lower()
    curr_raw = (match.group(4) or "").lower()

    amount = float(num_raw)
    if mult_raw in ("к", "k") or mult_raw.startswith("тыс") or mult_raw.startswith("т."):
        amount *= 1000.0
    amount = round(amount, 2)
    currency = _CURRENCY_MAP.get(curr_raw, default_currency)
    return amount, currency, sign


def _match_category(
    text_norm: str,
    tx_type: str,
    user_rules: dict[str, str] | None,
) -> tuple[str, str]:
    """Return (category_slug, resolved_tx_type). User rules always take priority."""
    # 1. User-learned personal merchant rules (longest match wins)
    if user_rules:
        best_kw = ""
        best_cat = ""
        for kw, cat in user_rules.items():
            kw_norm = _norm(kw)
            if kw_norm and kw_norm in text_norm and len(kw_norm) > len(best_kw):
                if cat in CATEGORY_MAP:
                    best_kw = kw_norm
                    best_cat = cat
        if best_cat:
            if best_cat in INCOME_SLUGS:
                return best_cat, "income"
            if tx_type == "income":
                return "salary", "income"
            return best_cat, "expense"

    # 2. Check income dictionary if marked as income (or matches strong income keyword)
    if tx_type == "income":
        best_len = 0
        best_cat = "salary"
        for slug, words in INCOME_KEYWORDS.items():
            for w in words:
                wn = _norm(w)
                if wn in text_norm and len(wn) > best_len:
                    best_len = len(wn)
                    best_cat = slug
        return best_cat, "income"

    for slug, words in INCOME_KEYWORDS.items():
        for w in words:
            wn = _norm(w)
            # Match whole word or start to avoid false positives like "зп" inside random words
            if re.search(rf"(?<![a-zа-я]){re.escape(wn)}(?![a-zа-я])", text_norm):
                return slug, "income"

    # 3. Built-in expense keywords (longest match wins)
    best_len = 0
    best_cat = "other"
    for slug, words in EXPENSE_KEYWORDS.items():
        for w in words:
            wn = _norm(w)
            if len(wn) <= 3:
                hit = bool(re.search(rf"(?<![a-zа-я]){re.escape(wn)}(?![a-zа-я])", text_norm))
            else:
                hit = wn in text_norm
            if hit and len(wn) > best_len:
                best_len = len(wn)
                best_cat = slug
    return best_cat, "expense"


def _detect_recurring(text_norm: str, category: str) -> bool:
    if category == "subscriptions":
        return True
    return any(_norm(h) in text_norm for h in RECURRING_HINTS)


def _clean_merchant(clause: str, amount_span: tuple[int, int], date_spans: list[tuple[int, int]], category: str) -> str:
    # Remove matched spans from right to left
    spans = sorted([amount_span] + date_spans, key=lambda x: x[0], reverse=True)
    text = clause
    for start, end in spans:
        text = text[:start] + " " + text[end:]
    text = re.sub(r"^[+\-–—:;.,\s]+|[+\-–—:;.,\s]+$", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    # Remove standalone trailing/leading connector words
    text = re.sub(r"^(на|за|в|во|от|по)\s+", "", text, flags=re.IGNORECASE).strip()
    if not text:
        return CATEGORY_MAP[category]["name"]
    # Keep brand casing if already contains uppercase letters, else capitalize first letter
    if any(ch.isupper() for ch in text):
        return text[:120]
    return (text[0].upper() + text[1:])[:120]


def parse_text_local(
    text: str,
    user_rules: dict[str, str] | None = None,
    default_currency: str = "RUB",
) -> list[dict[str, Any]]:
    """Parse one or more Russian expense/income entries locally without external APIs."""
    clauses = _split_entries(text)
    today = date.today()
    results: list[dict[str, Any]] = []

    for clause in clauses:
        matches = list(_NUMBER_RE.finditer(clause))
        if not matches:
            continue
        # Prefer the match with currency/multiplier or the last meaningful numeric match
        chosen = matches[-1]
        for m in matches:
            if m.group(3) or m.group(4):
                chosen = m
                break
        amount, currency, sign = _parse_amount_match(chosen, default_currency)
        if amount <= 0:
            continue

        # Detect date keyword
        occurred_at = today
        date_spans: list[tuple[int, int]] = []
        for pattern, offset in _DATE_WORDS:
            dm = pattern.search(clause)
            if dm:
                occurred_at = today + timedelta(days=offset)
                date_spans.append(dm.span())
                break

        tx_type = "income" if sign == "+" else "expense"
        # Detect category against cleaned text (without the amount)
        text_wo_amt = _norm(clause[:chosen.start()] + " " + clause[chosen.end():])
        category, resolved_type = _match_category(text_wo_amt, tx_type, user_rules)
        if resolved_type == "expense" and category not in EXPENSE_SLUGS:
            category = "other"
        if resolved_type == "income" and category not in INCOME_SLUGS:
            category = "salary"

        merchant = _clean_merchant(clause, chosen.span(), date_spans, category)
        is_recurring = _detect_recurring(text_wo_amt, category)

        results.append(
            {
                "type": resolved_type,
                "amount": amount,
                "currency": currency,
                "category": category,
                "merchant": merchant,
                "note": "",
                "occurred_at": occurred_at.isoformat(),
                "is_recurring": is_recurring,
                "source": "text",
            }
        )

    return results
