"""Построение ссылок для кнопок «Написать менеджеру»."""
from __future__ import annotations


def manager_url(value: str) -> str:
    """Возвращает корректный URL для перехода в чат с менеджером.

    Поддерживает оба варианта:
    - username (например ``shop_manager``) → ``https://t.me/shop_manager``
    - числовой Telegram ID → ``tg://user?id=<id>``
    """
    value = (value or "").strip().lstrip("@")
    if value.isdigit():
        return f"tg://user?id={value}"
    return f"https://t.me/{value}"
