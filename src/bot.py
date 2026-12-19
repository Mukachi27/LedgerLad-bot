from __future__ import annotations

import csv
import html
import io
import logging
import math
import re
from datetime import date, timedelta
from typing import Any

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    MenuButtonWebApp,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from src.analytics import build_recommendations, compute_dreams_summary, compute_month_analytics
from src.categories import CATEGORY_MAP, EXPENSE_CATEGORIES, INCOME_CATEGORIES, format_amount
from src.config import load_settings
from src.db import (
    add_dream_contribution,
    add_transactions,
    clear_user_data,
    count_transactions,
    create_dream,
    delete_dream,
    delete_transaction,
    ensure_user,
    get_dream,
    get_merchant_rules,
    get_transaction,
    list_transactions,
    save_onboarding_profile,
    seed_demo_data,
    update_transaction,
    upsert_budget_settings,
)
from src.parser_local import parse_text_local

logger = logging.getLogger("traty.bot")
router = Router()

# Reply-keyboard button labels
BTN_OPEN_APP = "📊 Открыть «Траты»"
BTN_DREAM = "🎯 Мечта"
BTN_HISTORY = "📜 История"
BTN_STATS = "📈 Сводка"
BTN_ADVICE = "💡 Советы"
BTN_PROFILE = "⚙️ Анкета и бюджет"
BTN_ADD_HINT = "➕ Записать трату"
BTN_EXPORT = "📥 Экспорт CSV"
BTN_CANCEL = "❌ Отмена"

HISTORY_PAGE_SIZE = 6


class SurveyStates(StatesGroup):
    income = State()
    housing = State()
    credits = State()
    other_fixed = State()


class DreamStates(StatesGroup):
    title = State()
    target = State()
    months = State()
    contribute_amount = State()


def _parse_money(text: str) -> float | None:
    raw = (text or "").strip().lower()
    raw = raw.replace("₽", "").replace("руб.", "").replace("руб", "").replace(" ", "").replace("\u00a0", "").replace(",", ".")
    mult = 1.0
    if raw.endswith(("к", "k")):
        mult = 1000.0
        raw = raw[:-1]
    elif raw.endswith("тыс"):
        mult = 1000.0
        raw = raw[:-3]
    try:
        val = float(raw) * mult
        if not math.isfinite(val) or val < 0:
            return None
        return round(val, 2)
    except ValueError:
        return None


def _parse_deadline_input(text: str) -> str | None:
    raw = (text or "").strip().lower()
    today = date.today()
    # DD.MM.YYYY
    m_ru = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", raw)
    if m_ru:
        try:
            d = date(int(m_ru.group(3)), int(m_ru.group(2)), int(m_ru.group(1)))
            return d.isoformat()
        except ValueError:
            return None
    # YYYY-MM-DD
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        try:
            return date.fromisoformat(raw).isoformat()
        except ValueError:
            return None
    # Integer months (e.g. "6", "12 мес")
    m_num = re.search(r"(\d{1,3})", raw)
    if m_num:
        months = int(m_num.group(1))
        if "год" in raw or "лет" in raw:
            months *= 12
        months = max(1, min(months, 240))
        m_idx = today.month - 1 + months
        y = today.year + m_idx // 12
        mo = m_idx % 12 + 1
        return date(y, mo, 1).isoformat()
    return None


def _reply_keyboard() -> ReplyKeyboardMarkup:
    url = load_settings().mini_app_url
    app_btn = (
        KeyboardButton(text=BTN_OPEN_APP, web_app=WebAppInfo(url=url))
        if url.startswith("https://")
        else KeyboardButton(text=BTN_OPEN_APP)
    )
    return ReplyKeyboardMarkup(
        keyboard=[
            [app_btn, KeyboardButton(text=BTN_DREAM)],
            [KeyboardButton(text=BTN_HISTORY), KeyboardButton(text=BTN_STATS)],
            [KeyboardButton(text=BTN_ADVICE), KeyboardButton(text=BTN_PROFILE)],
            [KeyboardButton(text=BTN_ADD_HINT), KeyboardButton(text=BTN_EXPORT)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def _cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=BTN_CANCEL, callback_data="fsm_cancel")]]
    )


def _mini_app_button(label: str = "Открыть «Траты»") -> InlineKeyboardButton | None:
    url = load_settings().mini_app_url
    if url.startswith("https://"):
        return InlineKeyboardButton(text=f"📊 {label}", web_app=WebAppInfo(url=url))
    return None


def _main_keyboard() -> InlineKeyboardMarkup | None:
    btn = _mini_app_button("Открыть Mini App")
    if not btn:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[[btn]])


def _tx_actions_keyboard(tx_id: int) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(text="✏️ Категория", callback_data=f"tx_cat_menu:{tx_id}"),
            InlineKeyboardButton(text="🗑 Отменить", callback_data=f"tx_del:{tx_id}"),
        ]
    ]
    app_btn = _mini_app_button("Дашборд")
    if app_btn:
        rows.append([app_btn])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _cat_picker_keyboard(tx_id: int, tx_type: str) -> InlineKeyboardMarkup:
    cats = INCOME_CATEGORIES if tx_type == "income" else EXPENSE_CATEGORIES
    rows: list[list[InlineKeyboardButton]] = []
    pair: list[InlineKeyboardButton] = []
    for c in cats:
        pair.append(InlineKeyboardButton(text=c["name"], callback_data=f"tx_cat_set:{tx_id}:{c['slug']}"))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([InlineKeyboardButton(text="← Назад", callback_data=f"tx_back:{tx_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _progress_bar(pct: float, width: int = 10) -> str:
    filled = max(0, min(width, round((pct / 100.0) * width)))
    return "▓" * filled + "░" * (width - filled)


def _format_tx_summary(tx: dict[str, Any]) -> str:
    sign = "+" if tx["type"] == "income" else "−"
    amt = format_amount(tx["amount"], tx["currency"])
    rec = " <i>(регулярная)</i>" if tx.get("is_recurring") else ""
    return (
        f"<b>{html.escape(tx['merchant'])}</b>{rec}\n"
        f"{sign}{amt} · {html.escape(tx['category_name'])} · {tx['occurred_at']}"
    )


def _build_history_view(uid: int, page: int = 0) -> tuple[str, InlineKeyboardMarkup]:
    total = count_transactions(uid)
    if total == 0:
        rows = []
        app_btn = _mini_app_button("Открыть Mini App")
        if app_btn:
            rows.append([app_btn])
        return "История пока пуста. Напишите трату в чат — например, <code>кофе 350</code>.", InlineKeyboardMarkup(inline_keyboard=rows)

    max_page = max(0, (total - 1) // HISTORY_PAGE_SIZE)
    page = max(0, min(page, max_page))
    offset = page * HISTORY_PAGE_SIZE
    txs = list_transactions(uid, limit=HISTORY_PAGE_SIZE, offset=offset)

    lines = [f"<b>История трат</b> (стр. {page + 1}/{max_page + 1}, всего {total})", "Нажмите кнопку ниже, чтобы удалить запись:\n"]
    kb_rows: list[list[InlineKeyboardButton]] = []
    for i, t in enumerate(txs, start=1):
        sign = "+" if t["type"] == "income" else "−"
        amt_str = format_amount(t["amount"], t["currency"])
        short_date = f"{t['occurred_at'][8:10]}.{t['occurred_at'][5:7]}"
        lines.append(
            f"{i}. {short_date} · <b>{html.escape(t['merchant'])}</b> — {sign}{amt_str} <i>({html.escape(t['category_name'])})</i>"
        )
        short_name = t["merchant"][:14] + ("…" if len(t["merchant"]) > 14 else "")
        kb_rows.append([
            InlineKeyboardButton(
                text=f"🗑 {i}. {short_name} {sign}{amt_str}",
                callback_data=f"hist_del:{t['id']}:{page}",
            )
        ])

    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="‹ Новее", callback_data=f"hist_page:{page - 1}"))
    if page < max_page:
        nav_row.append(InlineKeyboardButton(text="Старее ›", callback_data=f"hist_page:{page + 1}"))
    if nav_row:
        kb_rows.append(nav_row)

    app_btn = _mini_app_button("Вся история в Mini App")
    if app_btn:
        kb_rows.append([app_btn])

    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=kb_rows)


def _build_dream_view(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    user = ensure_user(uid)
    cur = user["currency"]
    summary = compute_dreams_summary(uid)
    items = summary["items"]
    kb_rows: list[list[InlineKeyboardButton]] = []

    if not items:
        text = (
            "<b>Мечта и копилка</b>\n\n"
            "Пока ни одной цели. Напишите, на что хотите накопить, сколько нужно и к какому сроку — "
            "я посчитаю, сколько откладывать каждый месяц!"
        )
        kb_rows.append([InlineKeyboardButton(text="✨ Создать мечту", callback_data="dream_new")])
        app_btn = _mini_app_button("Открыть в Mini App")
        if app_btn:
            kb_rows.append([app_btn])
        return text, InlineKeyboardMarkup(inline_keyboard=kb_rows)

    lines = ["<b>Ваши мечты</b>"]
    for d in items[:4]:
        bar = _progress_bar(d["progress_pct"])
        if d["status"] == "completed" or d["remaining"] <= 0:
            lines.append(
                f"\n✅ <b>{html.escape(d['title'])}</b> — достигнута!\n"
                f"<code>{bar}</code> {format_amount(d['saved_amount'], cur)} / {format_amount(d['target_amount'], cur)}"
            )
        else:
            lines.append(
                f"\n🎯 <b>{html.escape(d['title'])}</b> (до {d['deadline']}, {d['months_left']} мес.)\n"
                f"<code>{bar}</code> {round(d['progress_pct'])}% · {format_amount(d['saved_amount'], cur)} / {format_amount(d['target_amount'], cur)}\n"
                + (
                    f"План месяца выполнен! (+{format_amount(d['saved_this_month'], cur)})"
                    if d["month_plan_done"]
                    else f"Отложить в этом месяце: <b>{format_amount(d['left_this_month'], cur)}</b> (~{format_amount(d['weekly_needed'], cur)}/нед)"
                )
            )

    primary = summary["primary"]
    if primary:
        if primary["left_this_month"] > 0:
            kb_rows.append([
                InlineKeyboardButton(
                    text=f"💰 Отложить план (+{format_amount(primary['left_this_month'], cur)})",
                    callback_data=f"dream_quick:{primary['id']}:{int(round(primary['left_this_month']))}",
                )
            ])
        kb_rows.append([
            InlineKeyboardButton(text="➕ Своя сумма", callback_data=f"dream_add:{primary['id']}"),
            InlineKeyboardButton(text="🗑 Удалить мечту", callback_data=f"dream_del:{primary['id']}"),
        ])

    kb_rows.append([InlineKeyboardButton(text="✨ Новая мечта", callback_data="dream_new")])
    app_btn = _mini_app_button("Открыть Mini App")
    if app_btn:
        kb_rows.append([app_btn])
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=kb_rows)


def _build_profile_view(uid: int) -> tuple[str, InlineKeyboardMarkup]:
    user = ensure_user(uid)
    cur = user["currency"]
    fixed = user["housing_cost"] + user["credits_cost"] + user["other_fixed_cost"]
    lines = [
        "<b>Анкета и бюджет</b>",
        f"Зарплата / доход: <b>{format_amount(user['monthly_income'], cur)}</b>",
        f"Квартира и ЖКХ: {format_amount(user['housing_cost'], cur)}",
        f"Кредиты и рассрочки: {format_amount(user['credits_cost'], cur)}",
        f"Прочие постоянные: {format_amount(user['other_fixed_cost'], cur)}",
        f"Итого обязательные: <b>{format_amount(fixed, cur)}</b>",
        f"\nМесячный лимит расходов: <b>{format_amount(user['monthly_budget'], cur)}</b>",
        "\nИзменить лимит вручную: <code>/budget 90000</code>",
    ]
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Пройти опрос заново", callback_data="survey_start")],
            [
                InlineKeyboardButton(text="🎯 Мечта", callback_data="dream_open"),
                InlineKeyboardButton(text="🎲 Демо-данные", callback_data="demo_load"),
            ],
        ]
    )
    return "\n".join(lines), kb


# --- FSM Cancel ---
@router.callback_query(F.data == "fsm_cancel")
async def cb_fsm_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Отменено")
    if callback.message:
        await callback.message.edit_text("Действие отменено.")


# --- Commands ---
@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    u = message.from_user
    user = ensure_user(u.id, first_name=u.first_name or "Пользователь", username=u.username or "")

    url = load_settings().mini_app_url
    if url.startswith("https://"):
        try:
            await bot.set_chat_menu_button(
                chat_id=message.chat.id,
                menu_button=MenuButtonWebApp(text="Траты", web_app=WebAppInfo(url=url)),
            )
        except Exception:
            logger.debug("Could not set menu button")

    text = (
        f"Привет, {html.escape(u.first_name or 'друг')}! Это <b>«Траты»</b> — личный учёт расходов, история и копилка на мечту без платных API.\n\n"
        "Пиши траты прямо в чат:\n"
        "• <code>кофе 350</code>\n"
        "• <code>такси 650, обед 890 и вкусвилл 2450</code>\n"
        "• <code>вчера аптека 1.2к</code>\n"
        "• <code>+50000 аванс</code>\n\n"
        "Внизу закреплены удобные кнопки для быстрого доступа 👇"
    )
    await message.answer(text, reply_markup=_reply_keyboard())

    if not user.get("onboarding_done"):
        await message.answer(
            "Хочешь настроить бюджет за 30 секунд? Расскажи про зарплату, квартиру и кредиты — "
            "или открой Mini App, там опрос вылезет автоматически.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="📝 Пройти короткий опрос", callback_data="survey_start")],
                    *([[_mini_app_button("Открыть Mini App")]] if _mini_app_button("Открыть Mini App") else []),
                ]
            ),
        )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    text = (
        "<b>Как пользоваться ботом</b>\n\n"
        "1. Пиши траты и доходы обычным текстом (можно несколько через запятую или «и»).\n"
        "2. Понимает <code>1.5к</code>, <code>2 450</code>, <code>вчера</code>, <code>подписка ...</code>, <code>+доход</code>.\n"
        "3. Сменишь категорию кнопкой <b>«Категория»</b> — бот запомнит это место навсегда.\n\n"
        "<b>Команды:</b>\n"
        "/history — история трат с удалением\n"
        "/dream — мечта и план накоплений\n"
        "/profile — анкета (зарплата, квартира, кредиты)\n"
        "/today · /stats · /advice · /budget 90000 · /export · /demo"
    )
    await message.answer(text, reply_markup=_reply_keyboard())


@router.message(Command("history"))
@router.message(F.text == BTN_HISTORY)
async def cmd_history(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    ensure_user(message.from_user.id, first_name=message.from_user.first_name or "Пользователь")
    text, kb = _build_history_view(message.from_user.id, page=0)
    await message.answer(text, reply_markup=kb)


@router.message(Command("dream"))
@router.message(F.text == BTN_DREAM)
async def cmd_dream(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    ensure_user(message.from_user.id, first_name=message.from_user.first_name or "Пользователь")
    text, kb = _build_dream_view(message.from_user.id)
    await message.answer(text, reply_markup=kb)


@router.message(Command("profile"))
@router.message(F.text == BTN_PROFILE)
async def cmd_profile(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    ensure_user(message.from_user.id, first_name=message.from_user.first_name or "Пользователь")
    text, kb = _build_profile_view(message.from_user.id)
    await message.answer(text, reply_markup=kb)


@router.message(F.text == BTN_ADD_HINT)
async def btn_add_hint(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Просто напиши в чат, что потратил или получил. Примеры:\n"
        "• <code>кофе 350</code>\n"
        "• <code>такси 680, продукты 2400</code>\n"
        "• <code>вчера аптека 1.2к</code>\n"
        "• <code>+50000 аванс</code>",
        reply_markup=_reply_keyboard(),
    )


@router.message(Command("today"))
async def cmd_today(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    uid = message.from_user.id
    ensure_user(uid, first_name=message.from_user.first_name or "Пользователь")
    a = compute_month_analytics(uid)
    cur = a["currency"]
    today_iso = date.today().isoformat()
    txs = [t for t in list_transactions(uid, month_key=a["month"], limit=100) if t["occurred_at"] == today_iso]
    if not txs:
        lines = ["Сегодня записей пока нет."]
    else:
        lines = [f"<b>Сегодня ({today_iso})</b>"]
        for t in txs[:12]:
            sign = "+" if t["type"] == "income" else "−"
            lines.append(f"• {html.escape(t['merchant'])} — {sign}{format_amount(t['amount'], cur)} ({html.escape(t['category_name'])})")
        lines.append(f"\nИтого расходов: <b>{format_amount(a['today_spent'], cur)}</b>")
    if a["monthly_budget"] > 0 and a["days_left"] > 0:
        lines.append(f"Можно тратить в день: <b>{format_amount(a['safe_to_spend_daily'], cur)}</b>")
    await message.answer("\n".join(lines), reply_markup=_main_keyboard())


@router.message(Command("stats"))
@router.message(F.text == BTN_STATS)
async def cmd_stats(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    uid = message.from_user.id
    ensure_user(uid, first_name=message.from_user.first_name or "Пользователь")
    a = compute_month_analytics(uid)
    cur = a["currency"]
    lines = [
        f"<b>{html.escape(a['month_label'])}</b>",
        f"Потрачено: <b>{format_amount(a['spent'], cur)}</b>",
        f"Доход: {format_amount(a['income'], cur)} · Баланс: {format_amount(a['net'], cur, show_sign=True)}",
    ]
    if a["monthly_budget"] > 0:
        lines.append(
            f"Бюджет: <code>{_progress_bar(a['budget_pct'])}</code> {round(a['budget_pct'])}% "
            f"из {format_amount(a['monthly_budget'], cur)}"
        )
        lines.append(f"Прогноз месяца: {format_amount(round(a['projected_month_spend']), cur)}")
    primary = a["dreams"].get("primary")
    if primary:
        lines.append(
            f"🎯 Мечта «{html.escape(primary['title'])}»: "
            + ("план месяца выполнен" if primary["month_plan_done"] else f"отложить ещё {format_amount(primary['left_this_month'], cur)}")
        )
    top = [c for c in a["categories"] if c["spent"] > 0][:5]
    if top:
        lines.append("\n<b>Топ категорий:</b>")
        for c in top:
            lines.append(f"• {html.escape(c['name'])}: {format_amount(c['spent'], cur)} ({round(c['share_pct'])}%)")
    await message.answer("\n".join(lines), reply_markup=_main_keyboard())


@router.message(Command("advice"))
@router.message(F.text == BTN_ADVICE)
async def cmd_advice(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    uid = message.from_user.id
    ensure_user(uid, first_name=message.from_user.first_name or "Пользователь")
    a = compute_month_analytics(uid)
    adv = build_recommendations(a)
    cur = a["currency"]
    lines = [
        f"<b>Финансовый разбор · {html.escape(a['month_label'])}</b>",
        html.escape(adv["summary"]),
    ]
    if adv["potential_monthly_savings"] > 0:
        lines.append(f"Потенциал экономии: <b>{format_amount(adv['potential_monthly_savings'], cur)}/мес</b>")
    lines.append("")
    for r in adv["recommendations"][:4]:
        marker = "🔴" if r["severity"] == "high" else ("🟡" if r["severity"] == "medium" else "🟢")
        lines.append(f"{marker} <b>{html.escape(r['title'])}</b>\n{html.escape(r['body'])}")
        lines.append("")
    await message.answer("\n".join(lines).strip(), reply_markup=_main_keyboard())


@router.message(Command("budget"))
async def cmd_budget(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    uid = message.from_user.id
    ensure_user(uid, first_name=message.from_user.first_name or "Пользователь")
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        a = compute_month_analytics(uid)
        await message.answer(
            f"Текущий бюджет месяца: <b>{format_amount(a['monthly_budget'], a['currency'])}</b>\n"
            "Чтобы изменить, напиши: <code>/budget 90000</code>",
            reply_markup=_main_keyboard(),
        )
        return
    val = _parse_money(parts[1])
    if val is None:
        await message.answer("Не понял сумму. Пример: <code>/budget 90000</code>")
        return
    res = upsert_budget_settings(uid, monthly_budget=val)
    cur = res["user"]["currency"]
    await message.answer(
        f"Готово! Месячный бюджет: <b>{format_amount(val, cur)}</b>",
        reply_markup=_main_keyboard(),
    )


@router.message(Command("export"))
@router.message(F.text == BTN_EXPORT)
async def cmd_export(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    uid = message.from_user.id
    ensure_user(uid, first_name=message.from_user.first_name or "Пользователь")
    month_key = date.today().strftime("%Y-%m")
    txs = list_transactions(uid, month_key=month_key, limit=1000)
    if not txs:
        await message.answer("За этот месяц операций пока нет.")
        return
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["Дата", "Тип", "Категория", "Место", "Сумма", "Валюта", "Комментарий", "Регулярная"])
    for t in txs:
        writer.writerow([
            t["occurred_at"],
            "Доход" if t["type"] == "income" else "Расход",
            CATEGORY_MAP.get(t["category"], {}).get("name", t["category"]),
            t["merchant"],
            f"{t['amount']:.2f}".replace(".", ","),
            t["currency"],
            t.get("note", ""),
            "Да" if t["is_recurring"] else "Нет",
        ])
    data = ("\ufeff" + buf.getvalue()).encode("utf-8")
    file_obj = BufferedInputFile(data, filename=f"traty-{month_key}.csv")
    await message.answer_document(file_obj, caption=f"Выгрузка за {month_key} ({len(txs)} операций)")


@router.message(Command("demo"))
async def cmd_demo(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.clear()
    uid = message.from_user.id
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1 and parts[1].strip().lower() == "clear":
        clear_user_data(uid, clear_rules=True)
        await message.answer("Личные данные очищены. Можете начинать заново.", reply_markup=_reply_keyboard())
        return
    seed_demo_data(uid, reset=True)
    await message.answer(
        "Загрузил пример операций и мечту «Поездка в Японию». Попробуй кнопки внизу: «Сводка», «История», «Мечта».\n"
        "Очистить потом: <code>/demo clear</code>",
        reply_markup=_reply_keyboard(),
    )


# --- History Callbacks ---
@router.callback_query(F.data.startswith("hist_page:"))
async def cb_hist_page(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    page = int(callback.data.split(":")[1])
    text, kb = _build_history_view(callback.from_user.id, page=page)
    await callback.answer()
    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)


@router.callback_query(F.data.startswith("hist_del:"))
async def cb_hist_del(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    _, tx_id_raw, page_raw = callback.data.split(":", 2)
    tx_id = int(tx_id_raw)
    page = int(page_raw)
    ok = delete_transaction(callback.from_user.id, tx_id)
    await callback.answer("Трата удалена" if ok else "Уже удалена")
    text, kb = _build_history_view(callback.from_user.id, page=page)
    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)


# --- Survey FSM ---
@router.callback_query(F.data == "survey_start")
async def cb_survey_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SurveyStates.income)
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            "<b>Опрос 1/4:</b> Какая у вас зарплата / доход в месяц? (пример: <code>100000</code>)",
            reply_markup=_cancel_kb(),
        )


@router.message(SurveyStates.income, F.text)
async def fsm_survey_income(message: Message, state: FSMContext) -> None:
    val = _parse_money(message.text or "")
    if val is None:
        await message.answer("Введите число, например: <code>100000</code>", reply_markup=_cancel_kb())
        return
    await state.update_data(monthly_income=val)
    await state.set_state(SurveyStates.housing)
    await message.answer(
        "<b>Опрос 2/4:</b> Сколько уходит на квартиру в месяц (аренда / ипотека / ЖКХ)? Если 0 — напиши <code>0</code>.",
        reply_markup=_cancel_kb(),
    )


@router.message(SurveyStates.housing, F.text)
async def fsm_survey_housing(message: Message, state: FSMContext) -> None:
    val = _parse_money(message.text or "")
    if val is None:
        await message.answer("Введите число (или <code>0</code>).", reply_markup=_cancel_kb())
        return
    await state.update_data(housing_cost=val)
    await state.set_state(SurveyStates.credits)
    await message.answer(
        "<b>Опрос 3/4:</b> Сколько тратите на кредиты и рассрочки в месяц? Если нет — напиши <code>0</code>.",
        reply_markup=_cancel_kb(),
    )


@router.message(SurveyStates.credits, F.text)
async def fsm_survey_credits(message: Message, state: FSMContext) -> None:
    val = _parse_money(message.text or "")
    if val is None:
        await message.answer("Введите число (или <code>0</code>).", reply_markup=_cancel_kb())
        return
    await state.update_data(credits_cost=val)
    await state.set_state(SurveyStates.other_fixed)
    await message.answer(
        "<b>Опрос 4/4:</b> Прочие постоянные платежи (связь, подписки, сад и т.п.)? Если 0 — напиши <code>0</code>.",
        reply_markup=_cancel_kb(),
    )


@router.message(SurveyStates.other_fixed, F.text)
async def fsm_survey_other(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    val = _parse_money(message.text or "")
    if val is None:
        await message.answer("Введите число (или <code>0</code>).", reply_markup=_cancel_kb())
        return
    data = await state.get_data()
    uid = message.from_user.id
    inc = float(data.get("monthly_income", 0))
    hou = float(data.get("housing_cost", 0))
    crd = float(data.get("credits_cost", 0))
    fixed = hou + crd + val

    dreams_sum = compute_dreams_summary(uid)
    dream_monthly = float(dreams_sum["total_monthly_needed"])
    free_budget = max(0.0, round(inc - fixed - dream_monthly)) if inc > 0 else ensure_user(uid)["monthly_budget"]

    user = save_onboarding_profile(
        uid,
        monthly_income=inc,
        housing_cost=hou,
        credits_cost=crd,
        other_fixed_cost=val,
        monthly_budget=free_budget,
        onboarding_done=True,
    )
    await state.clear()
    cur = user["currency"]
    lines = [
        "<b>Анкета сохранена!</b>",
        f"Доход: {format_amount(inc, cur)}",
        f"Обязательные: −{format_amount(fixed, cur)}",
    ]
    if dream_monthly > 0:
        lines.append(f"На мечту: −{format_amount(dream_monthly, cur)}")
    lines.append(f"Свободный лимит на месяц: <b>{format_amount(free_budget, cur)}</b>")
    await message.answer("\n".join(lines), reply_markup=_reply_keyboard())
    await message.answer(
        "Хочешь задать мечту, чтобы я помогал откладывать каждый месяц?",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🎯 Задать мечту", callback_data="dream_new")]]
        ),
    )


# --- Dream Callbacks & FSM ---
@router.callback_query(F.data == "dream_open")
async def cb_dream_open(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    text, kb = _build_dream_view(callback.from_user.id)
    await callback.answer()
    if callback.message:
        await callback.message.answer(text, reply_markup=kb)


@router.callback_query(F.data == "demo_load")
async def cb_demo_load(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    seed_demo_data(callback.from_user.id, reset=True)
    await callback.answer("Демо загружено")
    if callback.message:
        await callback.message.answer(
            "Загрузил пример операций и мечту! Попробуй кнопки «Сводка», «История», «Мечта».",
            reply_markup=_reply_keyboard(),
        )


@router.callback_query(F.data == "dream_new")
async def cb_dream_new(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(DreamStates.title)
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            "<b>Новая мечта (1/3):</b> На что хочешь накопить? (пример: <code>Отпуск на море</code>)",
            reply_markup=_cancel_kb(),
        )


@router.message(DreamStates.title, F.text)
async def fsm_dream_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()[:100]
    if not title:
        await message.answer("Напиши название мечты.", reply_markup=_cancel_kb())
        return
    await state.update_data(dream_title=title)
    await state.set_state(DreamStates.target)
    await message.answer(
        f"<b>Мечта «{html.escape(title)}» (2/3):</b> Сколько денег нужно? (пример: <code>150000</code> или <code>150к</code>)",
        reply_markup=_cancel_kb(),
    )


@router.message(DreamStates.target, F.text)
async def fsm_dream_target(message: Message, state: FSMContext) -> None:
    val = _parse_money(message.text or "")
    if val is None or val <= 0:
        await message.answer("Введите сумму больше нуля (пример: <code>150000</code>).", reply_markup=_cancel_kb())
        return
    await state.update_data(dream_target=val)
    await state.set_state(DreamStates.months)
    await message.answer(
        "<b>Срок (3/3):</b> Через сколько месяцев хочешь накопить? (например: <code>6</code>, <code>1 год</code> или дата <code>01.08.2027</code>)",
        reply_markup=_cancel_kb(),
    )


@router.message(DreamStates.months, F.text)
async def fsm_dream_months(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    deadline = _parse_deadline_input(message.text or "")
    if not deadline:
        await message.answer("Укажи число месяцев (<code>6</code>) или дату (<code>01.08.2027</code>).", reply_markup=_cancel_kb())
        return
    data = await state.get_data()
    uid = message.from_user.id
    create_dream(uid, data["dream_title"], float(data["dream_target"]), deadline)
    await state.clear()
    text, kb = _build_dream_view(uid)
    await message.answer(f"Мечта добавлена! 🎉\n\n{text}", reply_markup=kb)


@router.callback_query(F.data.startswith("dream_quick:"))
async def cb_dream_quick_contrib(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    _, did_raw, amt_raw = callback.data.split(":", 2)
    dream = add_dream_contribution(callback.from_user.id, int(did_raw), float(amt_raw), note="Через бот")
    if not dream:
        await callback.answer("Мечта не найдена", show_alert=True)
        return
    await callback.answer("Отложено! 🎯")
    text, kb = _build_dream_view(callback.from_user.id)
    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)


@router.callback_query(F.data.startswith("dream_add:"))
async def cb_dream_add_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.from_user:
        return
    dream_id = int(callback.data.split(":")[1])
    dream = get_dream(callback.from_user.id, dream_id)
    if not dream:
        await callback.answer("Мечта не найдена", show_alert=True)
        return
    await state.set_state(DreamStates.contribute_amount)
    await state.update_data(contribute_dream_id=dream_id)
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            f"Сколько отложить на <b>«{html.escape(dream['title'])}»</b>? (пример: <code>5000</code>)",
            reply_markup=_cancel_kb(),
        )


@router.message(DreamStates.contribute_amount, F.text)
async def fsm_dream_contrib(message: Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    amt = _parse_money(message.text or "")
    if amt is None or amt <= 0:
        await message.answer("Введите сумму больше нуля (пример: <code>5000</code>).", reply_markup=_cancel_kb())
        return
    data = await state.get_data()
    dream_id = int(data.get("contribute_dream_id", 0))
    uid = message.from_user.id
    add_dream_contribution(uid, dream_id, amt, note="Через бот")
    await state.clear()
    text, kb = _build_dream_view(uid)
    await message.answer(f"Отлично, добавил в копилку!\n\n{text}", reply_markup=kb)


@router.callback_query(F.data.startswith("dream_del:"))
async def cb_dream_del(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    dream_id = int(callback.data.split(":")[1])
    ok = delete_dream(callback.from_user.id, dream_id)
    await callback.answer("Мечта удалена" if ok else "Не найдена")
    text, kb = _build_dream_view(callback.from_user.id)
    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)


# --- Free-text Expense / Income Handler (MUST stay after button & FSM handlers) ---
@router.message(StateFilter(None), F.text & ~F.text.startswith("/"))
async def handle_free_text(message: Message) -> None:
    if not message.from_user or not message.text:
        return
    if message.text == BTN_OPEN_APP:
        await message.answer("Нажмите кнопку меню слева от поля ввода или обновите /start.", reply_markup=_main_keyboard())
        return
    uid = message.from_user.id
    user = ensure_user(uid, first_name=message.from_user.first_name or "Пользователь", username=message.from_user.username or "")
    rules = get_merchant_rules(uid)
    parsed = parse_text_local(message.text, user_rules=rules, default_currency=user["currency"])
    if not parsed:
        await message.answer(
            "Не нашёл сумму в сообщении. Примеры:\n"
            "<code>кофе 350</code>\n<code>такси 650, продукты 2400</code>\n<code>+50000 аванс</code>",
            reply_markup=_reply_keyboard(),
        )
        return
    added = add_transactions(uid, parsed, source="bot_text")
    analytics = compute_month_analytics(uid, added[0]["occurred_at"][:7])
    cur = analytics["currency"]

    if len(added) == 1:
        tx = added[0]
        lines = ["Записал:", _format_tx_summary(tx)]
        if analytics["monthly_budget"] > 0 and analytics["days_left"] > 0:
            lines.append(f"\nОстаток дневного лимита: <b>{format_amount(analytics['safe_to_spend_daily'], cur)}/день</b>")
        await message.answer("\n".join(lines), reply_markup=_tx_actions_keyboard(tx["id"]))
    else:
        lines = [f"Записал операций: <b>{len(added)}</b>"]
        for tx in added:
            sign = "+" if tx["type"] == "income" else "−"
            lines.append(f"• {html.escape(tx['merchant'])} — {sign}{format_amount(tx['amount'], tx['currency'])} ({html.escape(tx['category_name'])})")
        if analytics["monthly_budget"] > 0 and analytics["days_left"] > 0:
            lines.append(f"\nМожно в день: <b>{format_amount(analytics['safe_to_spend_daily'], cur)}</b>")
        await message.answer("\n".join(lines), reply_markup=_main_keyboard())


@router.callback_query(F.data.startswith("tx_del:"))
async def cb_delete_tx(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    tx_id = int(callback.data.split(":")[1])
    ok = delete_transaction(callback.from_user.id, tx_id)
    if ok:
        await callback.answer("Операция удалена")
        if callback.message:
            await callback.message.edit_text("🗑 Операция отменена и удалена.")
    else:
        await callback.answer("Уже удалена", show_alert=False)


@router.callback_query(F.data.startswith("tx_cat_menu:"))
async def cb_cat_menu(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    tx_id = int(callback.data.split(":")[1])
    tx = get_transaction(callback.from_user.id, tx_id)
    if not tx:
        await callback.answer("Операция не найдена", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=_cat_picker_keyboard(tx_id, tx["type"]))


@router.callback_query(F.data.startswith("tx_back:"))
async def cb_cat_back(callback: CallbackQuery) -> None:
    tx_id = int(callback.data.split(":")[1])
    await callback.answer()
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=_tx_actions_keyboard(tx_id))


@router.callback_query(F.data.startswith("tx_cat_set:"))
async def cb_cat_set(callback: CallbackQuery) -> None:
    if not callback.from_user:
        return
    _, tx_id_raw, slug = callback.data.split(":", 2)
    tx_id = int(tx_id_raw)
    updated = update_transaction(callback.from_user.id, tx_id, {"category": slug}, learn_rule=True)
    if not updated:
        await callback.answer("Операция не найдена", show_alert=True)
        return
    await callback.answer(f"Категория: {updated['category_name']} (запомнил)")
    if callback.message:
        await callback.message.edit_text(
            f"Обновил (запомнил для будущих записей):\n{_format_tx_summary(updated)}",
            reply_markup=_tx_actions_keyboard(tx_id),
        )


def build_bot_and_dispatcher(token: str) -> tuple[Bot, Dispatcher]:
    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    return bot, dp
