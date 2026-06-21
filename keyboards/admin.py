"""Клавиатуры для админ-панели."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.db import Category, Product


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📁 Категории и товары", callback_data="admin:cats")],
            [InlineKeyboardButton(text="🖼 Баннеры меню", callback_data="admin:banners")],
            [
                InlineKeyboardButton(text="📜 Правила", callback_data="admin:edit_rules"),
                InlineKeyboardButton(text="💬 Поддержка", callback_data="admin:edit_support"),
            ],
            [
                InlineKeyboardButton(text="🧾 История заказов", callback_data="hist:orders:0"),
                InlineKeyboardButton(text="💱 История обменов", callback_data="hist:exch:0"),
            ],
            [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin:broadcast")],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")],
        ]
    )


def banners_kb(banners: dict[str, tuple[str, str]], values: dict[str, str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for key, (title, _desc) in banners.items():
        marker = "🟢" if values.get(key) else "⚪️"
        rows.append([InlineKeyboardButton(text=f"{marker} {title}", callback_data=f"admin:banner:{key}")])
    rows.append([InlineKeyboardButton(text="◀️ Назад", callback_data="admin:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def banner_kb(key: str, has_value: bool) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text="📤 Загрузить новое фото", callback_data=f"admin:banner_set:{key}")],
    ]
    if has_value:
        rows.append([InlineKeyboardButton(text="🗑 Удалить баннер", callback_data=f"admin:banner_del:{key}")])
    rows.append([InlineKeyboardButton(text="◀️ К баннерам", callback_data="admin:banners")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    last = len(categories) - 1
    for i, c in enumerate(categories):
        rows.append([
            InlineKeyboardButton(text=f"📁 {c.title}", callback_data=f"admin:cat:{c.id}"),
            InlineKeyboardButton(text="⬆️", callback_data=f"admin:cat_up:{c.id}") if i > 0 else InlineKeyboardButton(text=" ", callback_data="admin:nop"),
            InlineKeyboardButton(text="⬇️", callback_data=f"admin:cat_dn:{c.id}") if i < last else InlineKeyboardButton(text=" ", callback_data="admin:nop"),
        ])
    rows.append([InlineKeyboardButton(text="➕ Добавить категорию", callback_data="admin:cat_add")])
    rows.append([InlineKeyboardButton(text="◀️ Назад", callback_data="admin:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_category_kb(category_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить товар", callback_data=f"admin:prod_add:{category_id}")],
            [
                InlineKeyboardButton(text="✏️ Название", callback_data=f"admin:cat_edit:title:{category_id}"),
                InlineKeyboardButton(text="📝 Описание", callback_data=f"admin:cat_edit:desc:{category_id}"),
            ],
            [InlineKeyboardButton(text="🗑 Удалить категорию", callback_data=f"admin:cat_del:{category_id}")],
            [InlineKeyboardButton(text="◀️ К категориям", callback_data="admin:cats")],
        ]
    )


def admin_products_kb(category_id: int, products: list[Product]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    last = len(products) - 1
    for i, p in enumerate(products):
        rows.append([
            InlineKeyboardButton(text=f"🛒 {p.title}", callback_data=f"admin:prod:{p.id}"),
            InlineKeyboardButton(text="⬆️", callback_data=f"admin:prod_up:{p.id}") if i > 0 else InlineKeyboardButton(text=" ", callback_data="admin:nop"),
            InlineKeyboardButton(text="⬇️", callback_data=f"admin:prod_dn:{p.id}") if i < last else InlineKeyboardButton(text=" ", callback_data="admin:nop"),
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_product_kb(product: Product) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✏️ Название", callback_data=f"admin:prod_edit:title:{product.id}"),
                InlineKeyboardButton(text="📝 Описание", callback_data=f"admin:prod_edit:desc:{product.id}"),
            ],
            [
                InlineKeyboardButton(text="💰 Цена", callback_data=f"admin:prod_edit:price:{product.id}"),
                InlineKeyboardButton(text="🖼 Фото", callback_data=f"admin:prod_edit:photo:{product.id}"),
            ],
            [InlineKeyboardButton(text="🗑 Удалить товар", callback_data=f"admin:prod_del:{product.id}")],
            [InlineKeyboardButton(text="◀️ К категории", callback_data=f"admin:cat:{product.category_id}")],
        ]
    )


def confirm_kb(yes_cb: str, no_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data=yes_cb),
                InlineKeyboardButton(text="❌ Нет", callback_data=no_cb),
            ]
        ]
    )


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="admin:cancel")]]
    )


def skip_or_cancel_kb(skip_cb: str = "admin:skip") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⏭ Пропустить", callback_data=skip_cb),
                InlineKeyboardButton(text="❌ Отмена", callback_data="admin:cancel"),
            ]
        ]
    )


def broadcast_preview_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🚀 Отправить", callback_data="admin:bc_send"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="admin:cancel"),
            ]
        ]
    )
