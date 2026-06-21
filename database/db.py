"""Слой работы с SQLite."""
from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Optional

import aiosqlite


@dataclass
class User:
    user_id: int
    username: Optional[str]
    full_name: Optional[str]
    rules_accepted: bool
    balance: float = 0.0


@dataclass
class Invoice:
    id: int
    user_id: int
    amount: float
    payment_method: str
    invoice_id: str
    status: str
    created_at: str


@dataclass
class Category:
    id: int
    title: str
    description: Optional[str]
    position: int


@dataclass
class Product:
    id: int
    category_id: int
    title: str
    description: Optional[str]
    price: Optional[str]
    photo_id: Optional[str]
    position: int


@dataclass
class ExchangeRange:
    id: int
    direction: str  # 'USD_RUB' или 'RUB_USD'
    min_amount: float
    max_amount: float
    rate: float
    note: Optional[str]


@dataclass
class Order:
    id: int
    user_id: int
    username: Optional[str]
    full_name: Optional[str]
    product_id: Optional[int]
    product_title: str
    category_id: Optional[int]
    created_at: str


@dataclass
class ExchangeRequest:
    id: int
    user_id: int
    username: Optional[str]
    full_name: Optional[str]
    direction: str
    amount: Optional[float]
    rate: Optional[float]
    result: Optional[float]
    note: Optional[str]
    created_at: str


SETTINGS_DEFAULTS = {
    "rules_text": (
        "📜 <b>Правила и гарантии</b>\n\n"
        "1. Все сделки проходят через менеджера.\n"
        "2. Возврат и гарантии обсуждаются индивидуально.\n"
        "3. Запрещено использование сервиса для незаконных целей.\n\n"
        "Нажимая «Принять», вы соглашаетесь с правилами."
    ),
    "support_text": (
        "💬 <b>Поддержка</b>\n\n"
        "По всем вопросам пишите менеджеру."
    ),
    "exchange_intro": (
        "💱 <b>Обмен валют</b>\n\n"
        "Выберите направление обмена. Курс зависит от суммы."
    ),
    # Баннеры (photo_id) — пустая строка означает «без баннера»
    "banner_main": "",
    "banner_catalog": "",
    "banner_rules": "",
    "banner_support": "",
    "banner_exchange": "",
}


# Описание баннеров для UI админки: ключ → (название, описание)
BANNERS = {
    "banner_main": ("🏠 Главное меню", "Показывается над приветствием в главном меню."),
    "banner_catalog": ("🛍 Каталог", "Показывается над списком категорий."),
    "banner_rules": ("📜 Правила и гарантии", "Показывается над текстом правил."),
    "banner_support": ("💬 Поддержка", "Показывается над текстом поддержки."),
    "banner_exchange": ("💱 Обмен валют", "Показывается над меню обмена."),
}


class Database:
    def __init__(self, path: str) -> None:
        self.path = path

    async def connect(self) -> None:
        await self._init_schema()

    def _conn(self):
        """Возвращает корутину-CM (await + async with)."""
        return aiosqlite.connect(self.path)

    @asynccontextmanager
    async def _session(self):
        async with self._conn() as conn:
            conn.row_factory = aiosqlite.Row
            await conn.execute("PRAGMA foreign_keys = ON")
            yield conn

    async def _init_schema(self) -> None:
        async with self._session() as conn:
            await conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    rules_accepted INTEGER NOT NULL DEFAULT 0,
                    balance REAL NOT NULL DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    position INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    description TEXT,
                    price TEXT,
                    photo_id TEXT,
                    position INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS exchange_ranges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    direction TEXT NOT NULL CHECK (direction IN ('USD_RUB','RUB_USD')),
                    min_amount REAL NOT NULL,
                    max_amount REAL NOT NULL,
                    rate REAL NOT NULL,
                    note TEXT
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    full_name TEXT,
                    product_id INTEGER,
                    product_title TEXT NOT NULL,
                    category_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS exchange_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    full_name TEXT,
                    direction TEXT NOT NULL,
                    amount REAL,
                    rate REAL,
                    result REAL,
                    note TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS invoices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    payment_method TEXT NOT NULL,
                    invoice_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            for key, value in SETTINGS_DEFAULTS.items():
                await conn.execute(
                    "INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)",
                    (key, value),
                )
            
            try:
                await conn.execute("ALTER TABLE users ADD COLUMN balance REAL NOT NULL DEFAULT 0.0")
            except aiosqlite.OperationalError:
                pass

            await conn.commit()

    # ---------- users ----------
    async def upsert_user(self, user_id: int, username: str | None, full_name: str | None) -> User:
        async with self._session() as conn:
            await conn.execute(
                """
                INSERT INTO users(user_id, username, full_name)
                VALUES(?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    full_name = excluded.full_name
                """,
                (user_id, username, full_name),
            )
            await conn.commit()
            row = await (await conn.execute(
                "SELECT user_id, username, full_name, rules_accepted, balance FROM users WHERE user_id = ?",
                (user_id,),
            )).fetchone()
        return User(
            user_id=row["user_id"],
            username=row["username"],
            full_name=row["full_name"],
            rules_accepted=bool(row["rules_accepted"]),
            balance=float(row["balance"]),
        )

    async def accept_rules(self, user_id: int) -> None:
        async with self._session() as conn:
            await conn.execute(
                "UPDATE users SET rules_accepted = 1 WHERE user_id = ?",
                (user_id,),
            )
            await conn.commit()

    async def has_accepted_rules(self, user_id: int) -> bool:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT rules_accepted FROM users WHERE user_id = ?",
                (user_id,),
            )
            row = await cur.fetchone()
        return bool(row and row["rules_accepted"])

    async def list_all_user_ids(self) -> list[int]:
        async with self._session() as conn:
            cur = await conn.execute("SELECT user_id FROM users ORDER BY user_id")
            rows = await cur.fetchall()
        return [int(r["user_id"]) for r in rows]

    async def count_users(self) -> int:
        async with self._session() as conn:
            cur = await conn.execute("SELECT COUNT(*) AS c FROM users")
            row = await cur.fetchone()
        return int(row["c"]) if row else 0

    async def get_user(self, user_id: int) -> User | None:
        async with self._session() as conn:
            cur = await conn.execute("SELECT user_id, username, full_name, rules_accepted, balance FROM users WHERE user_id = ?", (user_id,))
            row = await cur.fetchone()
        if not row:
            return None
        return User(
            user_id=row["user_id"],
            username=row["username"],
            full_name=row["full_name"],
            rules_accepted=bool(row["rules_accepted"]),
            balance=float(row["balance"]),
        )

    async def update_balance(self, user_id: int, amount: float) -> None:
        async with self._session() as conn:
            await conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
            await conn.commit()

    # ---------- invoices ----------
    async def add_invoice(self, user_id: int, amount: float, payment_method: str, invoice_id: str) -> int:
        async with self._session() as conn:
            cur = await conn.execute(
                "INSERT INTO invoices(user_id, amount, payment_method, invoice_id, status) VALUES(?, ?, ?, ?, 'pending')",
                (user_id, amount, payment_method, invoice_id),
            )
            await conn.commit()
            return cur.lastrowid or 0

    async def get_invoice(self, invoice_db_id: int) -> Invoice | None:
        async with self._session() as conn:
            cur = await conn.execute("SELECT id, user_id, amount, payment_method, invoice_id, status, created_at FROM invoices WHERE id = ?", (invoice_db_id,))
            row = await cur.fetchone()
        return Invoice(**dict(row)) if row else None

    async def update_invoice_status(self, invoice_db_id: int, status: str) -> None:
        async with self._session() as conn:
            await conn.execute("UPDATE invoices SET status = ? WHERE id = ?", (status, invoice_db_id))
            await conn.commit()

    # ---------- settings ----------
    async def get_setting(self, key: str, default: str = "") -> str:
        async with self._session() as conn:
            cur = await conn.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = await cur.fetchone()
        return row["value"] if row else default

    async def set_setting(self, key: str, value: str) -> None:
        async with self._session() as conn:
            await conn.execute(
                """
                INSERT INTO settings(key, value) VALUES(?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
            await conn.commit()

    # ---------- categories ----------
    async def list_categories(self) -> list[Category]:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, title, description, position FROM categories ORDER BY position, id"
            )
            rows = await cur.fetchall()
        return [Category(**dict(r)) for r in rows]

    async def get_category(self, category_id: int) -> Category | None:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, title, description, position FROM categories WHERE id = ?",
                (category_id,),
            )
            row = await cur.fetchone()
        return Category(**dict(row)) if row else None

    async def add_category(self, title: str, description: str | None) -> int:
        async with self._session() as conn:
            cur = await conn.execute(
                "INSERT INTO categories(title, description, position) VALUES(?, ?, COALESCE((SELECT MAX(position) FROM categories), 0) + 1)",
                (title, description),
            )
            await conn.commit()
            return cur.lastrowid or 0

    async def update_category(self, category_id: int, *, title: str | None = None, description: str | None = None) -> None:
        fields, values = [], []
        if title is not None:
            fields.append("title = ?")
            values.append(title)
        if description is not None:
            fields.append("description = ?")
            values.append(description)
        if not fields:
            return
        values.append(category_id)
        async with self._session() as conn:
            await conn.execute(
                f"UPDATE categories SET {', '.join(fields)} WHERE id = ?",
                values,
            )
            await conn.commit()

    async def delete_category(self, category_id: int) -> None:
        async with self._session() as conn:
            await conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
            await conn.commit()

    # ---------- products ----------
    async def list_products(self, category_id: int) -> list[Product]:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, category_id, title, description, price, photo_id, position "
                "FROM products WHERE category_id = ? ORDER BY position, id",
                (category_id,),
            )
            rows = await cur.fetchall()
        return [Product(**dict(r)) for r in rows]

    async def get_product(self, product_id: int) -> Product | None:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, category_id, title, description, price, photo_id, position "
                "FROM products WHERE id = ?",
                (product_id,),
            )
            row = await cur.fetchone()
        return Product(**dict(row)) if row else None

    async def add_product(
        self,
        category_id: int,
        title: str,
        description: str | None,
        price: str | None,
        photo_id: str | None,
    ) -> int:
        async with self._session() as conn:
            cur = await conn.execute(
                """
                INSERT INTO products(category_id, title, description, price, photo_id, position)
                VALUES(?, ?, ?, ?, ?, COALESCE((SELECT MAX(position) FROM products WHERE category_id = ?), 0) + 1)
                """,
                (category_id, title, description, price, photo_id, category_id),
            )
            await conn.commit()
            return cur.lastrowid or 0

    async def update_product(
        self,
        product_id: int,
        *,
        title: str | None = None,
        description: str | None = None,
        price: str | None = None,
        photo_id: str | None = None,
    ) -> None:
        fields, values = [], []
        for name, val in (("title", title), ("description", description), ("price", price), ("photo_id", photo_id)):
            if val is not None:
                fields.append(f"{name} = ?")
                values.append(val)
        if not fields:
            return
        values.append(product_id)
        async with self._session() as conn:
            await conn.execute(
                f"UPDATE products SET {', '.join(fields)} WHERE id = ?",
                values,
            )
            await conn.commit()

    async def delete_product(self, product_id: int) -> None:
        async with self._session() as conn:
            await conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
            await conn.commit()

    # ---------- exchange ----------
    async def list_ranges(self, direction: str | None = None) -> list[ExchangeRange]:
        sql = "SELECT id, direction, min_amount, max_amount, rate, note FROM exchange_ranges"
        params: tuple = ()
        if direction:
            sql += " WHERE direction = ?"
            params = (direction,)
        sql += " ORDER BY direction, min_amount"
        async with self._session() as conn:
            cur = await conn.execute(sql, params)
            rows = await cur.fetchall()
        return [ExchangeRange(**dict(r)) for r in rows]

    async def get_range(self, range_id: int) -> ExchangeRange | None:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, direction, min_amount, max_amount, rate, note FROM exchange_ranges WHERE id = ?",
                (range_id,),
            )
            row = await cur.fetchone()
        return ExchangeRange(**dict(row)) if row else None

    async def add_range(
        self,
        direction: str,
        min_amount: float,
        max_amount: float,
        rate: float,
        note: str | None,
    ) -> int:
        async with self._session() as conn:
            cur = await conn.execute(
                "INSERT INTO exchange_ranges(direction, min_amount, max_amount, rate, note) VALUES(?, ?, ?, ?, ?)",
                (direction, min_amount, max_amount, rate, note),
            )
            await conn.commit()
            return cur.lastrowid or 0

    async def delete_range(self, range_id: int) -> None:
        async with self._session() as conn:
            await conn.execute("DELETE FROM exchange_ranges WHERE id = ?", (range_id,))
            await conn.commit()

    # ---------- сортировка ----------
    async def _swap_position(self, table: str, a_id: int, b_id: int) -> None:
        async with self._session() as conn:
            cur_a = await conn.execute(f"SELECT position FROM {table} WHERE id = ?", (a_id,))
            row_a = await cur_a.fetchone()
            cur_b = await conn.execute(f"SELECT position FROM {table} WHERE id = ?", (b_id,))
            row_b = await cur_b.fetchone()
            if not row_a or not row_b:
                return
            await conn.execute(f"UPDATE {table} SET position = ? WHERE id = ?", (row_b["position"], a_id))
            await conn.execute(f"UPDATE {table} SET position = ? WHERE id = ?", (row_a["position"], b_id))
            await conn.commit()

    async def move_category(self, category_id: int, direction: int) -> None:
        """direction: -1 вверх, +1 вниз."""
        cats = await self.list_categories()
        ids = [c.id for c in cats]
        if category_id not in ids:
            return
        idx = ids.index(category_id)
        new_idx = idx + direction
        if not 0 <= new_idx < len(ids):
            return
        await self._swap_position("categories", category_id, ids[new_idx])

    async def move_product(self, product_id: int, direction: int) -> None:
        product = await self.get_product(product_id)
        if not product:
            return
        products = await self.list_products(product.category_id)
        ids = [p.id for p in products]
        idx = ids.index(product_id)
        new_idx = idx + direction
        if not 0 <= new_idx < len(ids):
            return
        await self._swap_position("products", product_id, ids[new_idx])

    # ---------- заявки ----------
    async def add_order(
        self,
        *,
        user_id: int,
        username: str | None,
        full_name: str | None,
        product_id: int | None,
        product_title: str,
        category_id: int | None,
    ) -> int:
        async with self._session() as conn:
            cur = await conn.execute(
                """
                INSERT INTO orders(user_id, username, full_name, product_id, product_title, category_id)
                VALUES(?, ?, ?, ?, ?, ?)
                """,
                (user_id, username, full_name, product_id, product_title, category_id),
            )
            await conn.commit()
            return cur.lastrowid or 0

    async def list_orders(self, limit: int = 20, offset: int = 0) -> list[Order]:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, user_id, username, full_name, product_id, product_title, category_id, created_at "
                "FROM orders ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
            rows = await cur.fetchall()
        return [Order(**dict(r)) for r in rows]

    async def count_orders(self) -> int:
        async with self._session() as conn:
            cur = await conn.execute("SELECT COUNT(*) AS c FROM orders")
            row = await cur.fetchone()
        return int(row["c"]) if row else 0

    async def add_exchange_request(
        self,
        *,
        user_id: int,
        username: str | None,
        full_name: str | None,
        direction: str,
        amount: float | None,
        rate: float | None,
        result: float | None,
        note: str | None,
    ) -> int:
        async with self._session() as conn:
            cur = await conn.execute(
                """
                INSERT INTO exchange_requests(user_id, username, full_name, direction, amount, rate, result, note)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, username, full_name, direction, amount, rate, result, note),
            )
            await conn.commit()
            return cur.lastrowid or 0

    async def list_exchange_requests(self, limit: int = 20, offset: int = 0) -> list[ExchangeRequest]:
        async with self._session() as conn:
            cur = await conn.execute(
                "SELECT id, user_id, username, full_name, direction, amount, rate, result, note, created_at "
                "FROM exchange_requests ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
            rows = await cur.fetchall()
        return [ExchangeRequest(**dict(r)) for r in rows]

    async def count_exchange_requests(self) -> int:
        async with self._session() as conn:
            cur = await conn.execute("SELECT COUNT(*) AS c FROM exchange_requests")
            row = await cur.fetchone()
        return int(row["c"]) if row else 0
