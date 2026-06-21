"""Загрузка конфигурации из .env."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _parse_ids(raw: str | None) -> set[int]:
    if not raw:
        return set()
    ids: set[int] = set()
    for chunk in raw.split(","):
        chunk = chunk.strip()
        if chunk.isdigit():
            ids.add(int(chunk))
    return ids


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: set[int] = field(default_factory=set)
    exchanger_ids: set[int] = field(default_factory=set)
    manager_username: str = "manager"
    db_path: str = "shop.db"

    cryptobot_token: str | None = None
    yookassa_shop_id: str | None = None
    yookassa_secret_key: str | None = None

    def is_admin(self, user_id: int) -> bool:
        return user_id in self.admin_ids

    def is_exchanger(self, user_id: int) -> bool:
        return user_id in self.exchanger_ids


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("BOT_TOKEN не задан в .env")

    return Config(
        bot_token=token,
        admin_ids=_parse_ids(os.getenv("ADMIN_IDS")),
        exchanger_ids=_parse_ids(os.getenv("EXCHANGER_IDS")),
        manager_username=os.getenv("MANAGER_USERNAME", "manager").lstrip("@"),
        db_path=os.getenv("DB_PATH", "shop.db"),
        cryptobot_token=os.getenv("CRYPTOBOT_TOKEN"),
        yookassa_shop_id=os.getenv("YOOKASSA_SHOP_ID"),
        yookassa_secret_key=os.getenv("YOOKASSA_SECRET_KEY"),
    )
