"""Форматирование сообщений."""
from __future__ import annotations

from html import escape

from database.db import Category, ExchangeRange, Product


def fmt_amount(value: float) -> str:
    if value == int(value):
        return f"{int(value):,}".replace(",", " ")
    return f"{value:,.2f}".replace(",", " ")


def category_caption(cat: Category) -> str:
    parts = [f"📁 <b>{escape(cat.title)}</b>"]
    if cat.description:
        parts.append("")
        parts.append(escape(cat.description))
    return "\n".join(parts)


def product_caption(p: Product) -> str:
    parts = [f"🛒 <b>{escape(p.title)}</b>"]
    if p.price:
        parts.append(f"💰 <b>Цена:</b> {escape(p.price)}")
    if p.description:
        parts.append("")
        parts.append(escape(p.description))
    parts.append("")
    parts.append("ℹ️ Чтобы оформить покупку, нажмите «Написать менеджеру».")
    return "\n".join(parts)


def ranges_text(direction: str, ranges: list[ExchangeRange]) -> str:
    title = "💵 USD → RUB" if direction == "USD_RUB" else "💴 RUB → USD"
    lines = [f"<b>{title}</b>", ""]
    if not ranges:
        lines.append("<i>Курсы пока не заданы.</i>")
        return "\n".join(lines)
    for r in ranges:
        lines.append(
            f"• {fmt_amount(r.min_amount)} – {fmt_amount(r.max_amount)}: курс <b>{r.rate}</b>"
            + (f" — {escape(r.note)}" if r.note else "")
        )
    return "\n".join(lines)


def range_card(r: ExchangeRange) -> str:
    title = "💵 USD → RUB" if r.direction == "USD_RUB" else "💴 RUB → USD"
    lines = [
        f"<b>{title}</b>",
        f"Диапазон: <b>{fmt_amount(r.min_amount)} – {fmt_amount(r.max_amount)}</b>",
        f"Курс: <b>{r.rate}</b>",
    ]
    if r.note:
        lines.append(f"Заметка: {escape(r.note)}")
    return "\n".join(lines)
