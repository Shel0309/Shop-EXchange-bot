"""Клавиатуры панели обменщика."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.db import ExchangeRange


def exch_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💵 USD → RUB", callback_data="exch_admin:dir:USD_RUB")],
            [InlineKeyboardButton(text="💴 RUB → USD", callback_data="exch_admin:dir:RUB_USD")],
            [InlineKeyboardButton(text="📜 История обменов", callback_data="hist:exch:0")],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")],
        ]
    )


def exch_direction_kb(direction: str, ranges: list[ExchangeRange]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for r in ranges:
        label = f"{_fmt(r.min_amount)}–{_fmt(r.max_amount)} • курс {r.rate}"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"exch_admin:rng:{r.id}")])
    rows.append([InlineKeyboardButton(text="➕ Добавить диапазон", callback_data=f"exch_admin:add:{direction}")])
    rows.append([InlineKeyboardButton(text="◀️ Назад", callback_data="exch_admin:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def exch_range_kb(range_id: int, direction: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"exch_admin:del:{range_id}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"exch_admin:dir:{direction}")],
        ]
    )


def exch_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="exch_admin:cancel")]]
    )


def _fmt(value: float) -> str:
    if value == int(value):
        return f"{int(value):,}".replace(",", " ")
    return f"{value:,.2f}".replace(",", " ")
