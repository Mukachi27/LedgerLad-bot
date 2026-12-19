from __future__ import annotations

import asyncio
import logging
import uvicorn
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo

from src.bot import build_bot_and_dispatcher
from src.config import load_settings
from src.db import DEMO_USER_ID, init_db, seed_demo_data
from src.web import app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("traty.main")


async def _configure_bot(bot, mini_app_url: str) -> None:
    commands = [
        BotCommand(command="start", description="Запустить бота и открыть «Траты»"),
        BotCommand(command="history", description="История трат с удалением"),
        BotCommand(command="dream", description="Мечта и план накоплений"),
        BotCommand(command="profile", description="Анкета: зарплата, квартира, кредиты"),
        BotCommand(command="today", description="Траты за сегодня и дневной лимит"),
        BotCommand(command="stats", description="Сводка месяца и топ категорий"),
        BotCommand(command="advice", description="Советы по экономии и подписки"),
        BotCommand(command="budget", description="Показать или задать лимит месяца"),
        BotCommand(command="export", description="Выгрузить операции в CSV"),
        BotCommand(command="demo", description="Загрузить пример данных"),
        BotCommand(command="help", description="Как пользоваться ботом"),
    ]
    try:
        me = await bot.get_me()
        logger.info("Telegram bot authorized: @%s (%s)", me.username, me.first_name)
    except Exception as exc:
        logger.error("Failed to fetch bot info: %s", exc)
        return

    try:
        await bot.set_my_commands(commands)
    except Exception as exc:
        logger.warning("Could not set bot commands: %s", exc)

    if mini_app_url.startswith("https://"):
        try:
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text="Траты",
                    web_app=WebAppInfo(url=mini_app_url),
                )
            )
            logger.info("Default Mini App menu button configured: %s", mini_app_url)
        except Exception as exc:
            logger.warning("Could not set default menu button: %s", exc)


async def run() -> None:
    settings = load_settings()
    init_db()
    seed_demo_data(DEMO_USER_ID, reset=False)

    config = uvicorn.Config(
        app=app,
        host="0.0.0.0",
        port=settings.port,
        log_level="info",
        access_log=False,
    )
    server = uvicorn.Server(config)

    tasks: list[asyncio.Task] = [asyncio.create_task(server.serve(), name="web")]
    bot = None
    dp = None

    if settings.bot_configured:
        logger.info("Starting Telegram bot polling + web server on port %s", settings.port)
        bot, dp = build_bot_and_dispatcher(settings.bot_token)
        await _configure_bot(bot, settings.mini_app_url)
        tasks.append(asyncio.create_task(dp.start_polling(bot, handle_signals=False), name="bot"))
    else:
        logger.info("BOT_TOKEN not set — running Mini App web server in demo mode on port %s", settings.port)

    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            if task.exception():
                logger.error("Task %s crashed: %s", task.get_name(), task.exception())
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    finally:
        if bot is not None:
            await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
