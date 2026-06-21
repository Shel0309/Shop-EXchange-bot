"""Клавиатуры для пользователя."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from database.db import Category, ExchangeRange, Product
from utils.links import manager_url


def reply_main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🏠 Меню"), KeyboardButton(text="🛍 Каталог")],
            [KeyboardButton(text="💱 Обмен"), KeyboardButton(text="💬 Поддержка")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие...",
    )


def rules_accept_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Принять правила", callback_data="rules:accept", style="success")],
        ]
    )


def main_menu_kb(is_admin: bool = False, is_exchanger: bool = False) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text="👤 Личный кабинет", callback_data="profile:open", style="primary")],
        [InlineKeyboardButton(text="🛍 Каталог", callback_data="catalog:open", style="success")],
        [InlineKeyboardButton(text="💱 Обмен валют", callback_data="exchange:open", style="success")],
        [
            InlineKeyboardButton(text="📜 Правила и гарантии", callback_data="rules:show", style="danger"),
            InlineKeyboardButton(text="💬 Поддержка", callback_data="support:show", style="primary"),
        ],
    ]
    panels: list[InlineKeyboardButton] = []
    if is_admin:
        panels.append(InlineKeyboardButton(text="🛠 Админ-панель", callback_data="admin:open"))
    if is_exchanger:
        panels.append(InlineKeyboardButton(text="📈 Панель обменщика", callback_data="exch_admin:open"))
    if panels:
        rows.append(panels)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_to_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")]]
    )


def profile_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Пополнить баланс", callback_data="topup:start")],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")],
        ]
    )


def topup_amount_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="100 ₽", callback_data="topup:amt:100"),
                InlineKeyboardButton(text="500 ₽", callback_data="topup:amt:500"),
                InlineKeyboardButton(text="1000 ₽", callback_data="topup:amt:1000"),
            ],
            [InlineKeyboardButton(text="Другая сумма", callback_data="topup:amt:custom")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="profile:open")],
        ]
    )


def topup_method_kb(amount: float) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Оплатить CryptoBot", callback_data=f"topup:method:cryptobot:{amount}")],
            [InlineKeyboardButton(text="Оплатить YooKassa", callback_data=f"topup:method:yookassa:{amount}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="topup:start")],
        ]
    )


def payment_check_kb(url: str, invoice_db_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Перейти к оплате", url=url)],
            [InlineKeyboardButton(text="🔄 Проверить оплату", callback_data=f"topup:check:{invoice_db_id}")],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")],
        ]
    )


_ALT = ("primary", "success")


def categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"📁 {c.title}", callback_data=f"cat:open:{c.id}", style=_ALT[i % 2])]
        for i, c in enumerate(categories)
    ]
    rows.append([InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def products_kb(category_id: int, products: list[Product]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"🛒 {p.title}", callback_data=f"prod:open:{p.id}", style=_ALT[i % 2])]
        for i, p in enumerate(products)
    ]
    rows.append([InlineKeyboardButton(text="◀️ К каталогу", callback_data="catalog:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_buy_kb(product_id: int, category_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📩 Купить", callback_data=f"prod:buy:{product_id}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"cat:open:{category_id}")],
        ]
    )


def buy_done_kb(manager_username: str, category_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Написать менеджеру", url=manager_url(manager_username))],
            [InlineKeyboardButton(text="◀️ К категории", callback_data=f"cat:open:{category_id}")],
        ]
    )


def exchange_dirs_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💵 USD → RUB", callback_data="exchange:dir:USD_RUB", style="primary")],
            [InlineKeyboardButton(text="💴 RUB → USD", callback_data="exchange:dir:RUB_USD", style="success")],
            [InlineKeyboardButton(text="🧮 Калькулятор обмена", callback_data="exchange:calc", style="primary")],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")],
        ]
    )


def exchange_calc_result_kb(manager_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📩 Запросить обмен", callback_data="exchange:request")],
            [InlineKeyboardButton(text="✍️ Написать обменщику", url=manager_url(manager_username))],
            [
                InlineKeyboardButton(text="🔁 Ещё раз", callback_data="exchange:calc"),
                InlineKeyboardButton(text="◀️ Назад", callback_data="exchange:open"),
            ],
        ]
    )


def exchange_calc_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="exchange:open")]]
    )


def exchange_back_kb(manager_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Написать обменщику", url=manager_url(manager_username))],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="exchange:open")],
        ]
    )
