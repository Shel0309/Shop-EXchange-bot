"""Уведомления админам/обменщикам."""
from __future__ import annotations

import logging

from aiogram import Bot

from config import Config

logger = logging.getLogger(__name__)


async def notify_admins(bot: Bot, cfg: Config, text: str) -> None:
    for admin_id in cfg.admin_ids:
        try:
            await bot.send_message(admin_id, text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("notify_admins: cannot send to %s: %s", admin_id, exc)


async def notify_exchangers(bot: Bot, cfg: Config, text: str) -> None:
    sent: set[int] = set()
    for user_id in cfg.exchanger_ids:
        try:
            await bot.send_message(user_id, text)
            sent.add(user_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning("notify_exchangers: cannot send to %s: %s", user_id, exc)
    # Дубль админам, если они не входят в список обменщиков
    for admin_id in cfg.admin_ids:
        if admin_id in sent:
            continue
        try:
            await bot.send_message(admin_id, text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("notify_exchangers->admin: cannot send to %s: %s", admin_id, exc)


def format_user(user_id: int, username: str | None, full_name: str | None) -> str:
    parts = []
    if full_name:
        parts.append(full_name)
    if username:
        parts.append(f"@{username}")
    parts.append(f"<a href='tg://user?id={user_id}'>id:{user_id}</a>")
    return " | ".join(parts)
