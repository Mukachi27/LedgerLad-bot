from __future__ import annotations

import csv
import html
import io
import logging
from datetime import date
from typing import Any

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)

from src.analytics import build_recommendations, compute_month_analytics
from src.categories import CATEGORY_MAP, EXPENSE_CATEGORIES, INCOME_CATEGORIES, format_amount
from src.config import load_settings
from src.db import (
    clear_user_data,
    delete_transaction,
    ensure_user,
    get_merchant_rules,
    get_transaction,
    list_transactions,
    seed_demo_data,
    update_transaction,
    upsert_budget_settings,
    add_transactions,
)
from src.parser_local import parse_text_local

logger = logging.getLogger("traty.bot")
router = Router()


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
    row = [
        InlineKeyboardButton(text="✏️ Категория", callback_data=f"tx_cat_menu:{tx_id}"),
        InlineKeyboardButton(text="🗑 Отменить", callback_data=f"tx_del:{tx_id}"),
    ]
    rows = [row]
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


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot) -> None:
    if not message.from_user:
        return
    u = message.from_user
    ensure_user(u.id, first_name=u.first_name or "Пользователь", username=u.username or "")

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
        f"Привет, {html.escape(u.first_name or 'друг')}! Это <b>«Траты»</b> — личный учёт расходов без лишней рутины и платных API.\n\n"
        "Просто напиши в чат, как удобно:\n"
        "• <code>кофе 350</code>\n"
        "• <code>такси 650, обед 890 и вкусвилл 2450</code>\n"
        "• <code>вчера аптека 1.2к</code>\n"
        "• <code>+50000 аванс</code>\n\n"
        "Команды: /today · /stats · /advice · /budget · /export · /demo"
    )
    await message.answer(text, reply_markup=_main_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    text = (
        "<b>Как пользоваться ботом</b>\n\n"
        "1. Пиши траты и доходы обычным текстом (можно несколько через запятую или «и»).\n"
        "2. Понимает <code>1.5к</code>, <code>2 450</code>, <code>вчера</code>, <code>позавчера</code>, <code>подписка ...</code>, <code>+доход</code>.\n"
        "3. Если сменить категорию кнопкой <b>«Категория»</b>, бот запомнит это место навсегда.\n\n"
        "<b>Команды:</b>\n"
        "/today — траты за сегодня и остаток дневного лимита\n"
        "/stats — сводка месяца и топ категорий\n"
        "/advice — рекомендации по экономии и аудит подписок\n"
        "/budget 90000 — задать общий лимит на месяц\n"
        "/export — выгрузить операции в CSV для Excel\n"
        "/demo — загрузить пример данных (<code>/demo clear</code> — очистить)"
    )
    await message.answer(text, reply_markup=_main_keyboard())


@router.message(Command("today"))
async def cmd_today(message: Message) -> None:
    if not message.from_user:
        return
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
async def cmd_stats(message: Message) -> None:
    if not message.from_user:
        return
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
        lines.append(f"Прогноз месяца: {format_amount(a['projected_month_spend'], cur)}")
    top = [c for c in a["categories"] if c["spent"] > 0][:5]
    if top:
        lines.append("\n<b>Топ категорий:</b>")
        for c in top:
            lines.append(f"• {html.escape(c['name'])}: {format_amount(c['spent'], cur)} ({round(c['share_pct'])}%)")
    await message.answer("\n".join(lines), reply_markup=_main_keyboard())


@router.message(Command("advice"))
async def cmd_advice(message: Message) -> None:
    if not message.from_user:
        return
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
async def cmd_budget(message: Message) -> None:
    if not message.from_user:
        return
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
    raw = parts[1].replace(" ", "").replace("\u00a0", "").replace(",", ".")
    if raw.lower().endswith(("к", "k")):
        raw = str(float(raw[:-1]) * 1000)
    try:
        val = float(raw)
        if val < 0:
            raise ValueError
    except ValueError:
        await message.answer("Не понял сумму. Пример: <code>/budget 90000</code>")
        return
    res = upsert_budget_settings(uid, monthly_budget=val)
    cur = res["user"]["currency"]
    await message.answer(
        f"Готово! Месячный бюджет: <b>{format_amount(val, cur)}</b>",
        reply_markup=_main_keyboard(),
    )


@router.message(Command("export"))
async def cmd_export(message: Message) -> None:
    if not message.from_user:
        return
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
async def cmd_demo(message: Message) -> None:
    if not message.from_user:
        return
    uid = message.from_user.id
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1 and parts[1].strip().lower() == "clear":
        clear_user_data(uid, clear_rules=True)
        await message.answer("Личные данные очищены. Можете начинать заново.", reply_markup=_main_keyboard())
        return
    seed_demo_data(uid, reset=True)
    await message.answer(
        "Загрузил пример операций за текущий и прошлый месяц. Попробуй /stats, /advice или открой Mini App.\n"
        "Очистить потом: <code>/demo clear</code>",
        reply_markup=_main_keyboard(),
    )


@router.message(F.text & ~F.text.startswith("/"))
async def handle_free_text(message: Message) -> None:
    if not message.from_user or not message.text:
        return
    uid = message.from_user.id
    user = ensure_user(uid, first_name=message.from_user.first_name or "Пользователь", username=message.from_user.username or "")
    rules = get_merchant_rules(uid)
    parsed = parse_text_local(message.text, user_rules=rules, default_currency=user["currency"])
    if not parsed:
        await message.answer(
            "Не нашёл сумму в сообщении. Примеры:\n"
            "<code>кофе 350</code>\n<code>такси 650, продукты 2400</code>\n<code>+50000 аванс</code>"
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
    dp = Dispatcher()
    dp.include_router(router)
    return bot, dp
