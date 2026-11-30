"""Точка входа: Telegram-бот LAUKEW | Digital Studio."""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from config import load_config
from database import close_db, init_db
from handlers import admin, order, user


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = load_config()

    if not config.bot_token:
        sys.exit("BOT_TOKEN не задан. Скопируйте .env.example в .env и заполните его.")
    if not config.admin_ids:
        logging.warning("ADMIN_IDS не задан: админ-панель и уведомления о заявках недоступны.")

    await init_db(config.database_url)

    bot = Bot(token=config.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp["config"] = config

    # Порядок важен: сначала /start и /cancel, затем админка, затем форма заказа.
    dp.include_router(user.router)
    dp.include_router(admin.router)
    dp.include_router(order.router)

    await bot.set_my_commands([
        BotCommand(command="start", description="Главное меню"),
        BotCommand(command="order", description="Заказать проект"),
        BotCommand(command="cancel", description="Отменить действие"),
    ])

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await close_db()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
