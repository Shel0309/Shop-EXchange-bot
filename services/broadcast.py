"""Рассылка сообщений всем пользователям."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

logger = logging.getLogger(__name__)


@dataclass
class BroadcastResult:
    sent: int = 0
    failed: int = 0
    blocked: int = 0
    total: int = 0


async def send_broadcast(
    bot: Bot,
    user_ids: list[int],
    *,
    text: str,
    photo_id: str | None = None,
    rate_per_second: int = 25,
    progress: Callable[[BroadcastResult], Awaitable[None]] | None = None,
) -> BroadcastResult:
    """Шлёт сообщение списку пользователей с rate-limit и обработкой ошибок.

    progress() вызывается каждые ~50 отправок, чтобы можно было показывать апдейт.
    """
    result = BroadcastResult(total=len(user_ids))
    delay = 1.0 / max(1, rate_per_second)
    for idx, user_id in enumerate(user_ids, start=1):
        try:
            if photo_id:
                await bot.send_photo(user_id, photo=photo_id, caption=text)
            else:
                await bot.send_message(user_id, text)
            result.sent += 1
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after + 1)
            try:
                if photo_id:
                    await bot.send_photo(user_id, photo=photo_id, caption=text)
                else:
                    await bot.send_message(user_id, text)
                result.sent += 1
            except Exception as exc2:  # noqa: BLE001
                result.failed += 1
                logger.warning("Broadcast retry failed for %s: %s", user_id, exc2)
        except TelegramForbiddenError:
            # Пользователь заблокировал бота
            result.blocked += 1
        except Exception as exc:  # noqa: BLE001
            result.failed += 1
            logger.warning("Broadcast failed for %s: %s", user_id, exc)

        if progress and idx % 50 == 0:
            try:
                await progress(result)
            except Exception:  # noqa: BLE001
                pass
        await asyncio.sleep(delay)

    if progress:
        try:
            await progress(result)
        except Exception:  # noqa: BLE001
            pass
    return result
