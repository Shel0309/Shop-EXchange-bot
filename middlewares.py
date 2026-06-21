"""Middleware: проброс зависимостей в хендлеры + анти-флуд."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from config import Config
from database import Database


class DepsMiddleware(BaseMiddleware):
    def __init__(self, db: Database, cfg: Config) -> None:
        self.db = db
        self.cfg = cfg

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["db"] = self.db
        data["cfg"] = self.cfg
        return await handler(event, data)


class ThrottlingMiddleware(BaseMiddleware):
    """Простая защита от флуда: не больше N действий за окно секунд."""

    def __init__(self, rate_limit: int = 8, window: float = 3.0) -> None:
        self.rate_limit = rate_limit
        self.window = window
        self._events: dict[int, deque[float]] = defaultdict(deque)
        self._notified: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user_id: int | None = None
        if isinstance(event, (Message, CallbackQuery)) and event.from_user:
            user_id = event.from_user.id

        if user_id is None:
            return await handler(event, data)

        # Админам и обменщикам флуд не страшен
        cfg: Config | None = data.get("cfg")
        if cfg and (cfg.is_admin(user_id) or cfg.is_exchanger(user_id)):
            return await handler(event, data)

        now = time.monotonic()
        bucket = self._events[user_id]
        while bucket and now - bucket[0] > self.window:
            bucket.popleft()

        if len(bucket) >= self.rate_limit:
            last_warn = self._notified.get(user_id, 0)
            if now - last_warn > 5:
                self._notified[user_id] = now
                if isinstance(event, CallbackQuery):
                    try:
                        await event.answer("⏳ Помедленнее, пожалуйста.", show_alert=False)
                    except Exception:
                        pass
                elif isinstance(event, Message):
                    try:
                        await event.answer("⏳ Слишком много действий. Подожди пару секунд.")
                    except Exception:
                        pass
            return None

        bucket.append(now)
        return await handler(event, data)
