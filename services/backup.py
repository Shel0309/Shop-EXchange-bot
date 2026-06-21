"""Периодические бэкапы базы: бот шлёт shop.db всем админам."""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone

from aiogram import Bot
from aiogram.types import FSInputFile

from config import Config

logger = logging.getLogger(__name__)


async def backup_loop(bot: Bot, cfg: Config, interval_hours: float = 12.0) -> None:
    """Раз в interval_hours шлёт всем админам файл базы."""
    if not cfg.admin_ids:
        logger.info("Backup loop: нет админов, бэкапы отключены")
        return
    interval = max(1.0, interval_hours) * 3600
    # Первый бэкап через 5 минут после старта
    await asyncio.sleep(300)
    while True:
        try:
            await _send_backup(bot, cfg)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Backup failed: %s", exc)
        await asyncio.sleep(interval)


async def _send_backup(bot: Bot, cfg: Config) -> None:
    if not os.path.exists(cfg.db_path):
        return
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    file_name = f"shop_backup_{timestamp}.db"
    document = FSInputFile(cfg.db_path, filename=file_name)
    caption = f"💾 Резервная копия базы\n🕐 {timestamp} UTC"
    for admin_id in cfg.admin_ids:
        try:
            await bot.send_document(admin_id, document, caption=caption)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Cannot send backup to %s: %s", admin_id, exc)
