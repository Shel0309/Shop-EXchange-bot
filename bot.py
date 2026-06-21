"""Точка входа Telegram-бота."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import load_config
from database import Database
from handlers import admin as admin_handlers
from handlers import exchanger as exchanger_handlers
from handlers import history as history_handlers
from handlers import user as user_handlers
from middlewares import DepsMiddleware, ThrottlingMiddleware
from services.backup import backup_loop


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    cfg = load_config()
    db = Database(cfg.db_path)
    await db.connect()

    bot = Bot(
        token=cfg.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    deps = DepsMiddleware(db, cfg)
    throttle = ThrottlingMiddleware(rate_limit=8, window=3.0)
    # deps кладёт cfg в data, поэтому он должен идти первым; throttle второй
    dp.message.middleware(deps)
    dp.message.middleware(throttle)
    dp.callback_query.middleware(deps)
    dp.callback_query.middleware(throttle)

    dp.include_router(user_handlers.router)
    dp.include_router(admin_handlers.router)
    dp.include_router(exchanger_handlers.router)
    dp.include_router(history_handlers.router)

    logging.info("Бот запущен")
    await bot.delete_webhook(drop_pending_updates=True)

    backup_task = asyncio.create_task(backup_loop(bot, cfg))
    try:
        await dp.start_polling(bot, cfg=cfg, db=db)
    finally:
        backup_task.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")
