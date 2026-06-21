"""История заказов и обменов."""
from __future__ import annotations

from html import escape

from aiogram import Bot, F, Router
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from config import Config
from database import Database
from database.db import ExchangeRequest, Order
from utils.messages import edit_or_send

router = Router(name="history")

PAGE_SIZE = 10


def _user_link(user_id: int, username: str | None, full_name: str | None) -> str:
    label = full_name or username or str(user_id)
    safe = escape(label)
    return f"<a href='tg://user?id={user_id}'>{safe}</a>"


def _format_order(o: Order) -> str:
    user = _user_link(o.user_id, o.username, o.full_name)
    user_extra = f" @{escape(o.username)}" if o.username else ""
    return (
        f"<b>#{o.id}</b> · <code>{escape(o.created_at)}</code>\n"
        f"👤 {user}{user_extra}\n"
        f"🛒 {escape(o.product_title)}"
    )


def _format_exchange(r: ExchangeRequest) -> str:
    user = _user_link(r.user_id, r.username, r.full_name)
    user_extra = f" @{escape(r.username)}" if r.username else ""
    direction = "USD → RUB" if r.direction == "USD_RUB" else "RUB → USD"
    parts = [
        f"<b>#{r.id}</b> · <code>{escape(r.created_at)}</code>",
        f"👤 {user}{user_extra}",
        f"💱 {direction}",
    ]
    if r.amount is not None and r.rate is not None and r.result is not None:
        parts.append(
            f"   Сумма: <b>{r.amount:g}</b>, курс: <b>{r.rate:g}</b>, итог: <b>{r.result:g}</b>"
        )
    if r.note:
        parts.append(f"   📝 {escape(r.note)}")
    return "\n".join(parts)


def _pagination_kb(prefix: str, page: int, total: int, back_cb: str) -> InlineKeyboardMarkup:
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}:{page-1}"))
    nav.append(InlineKeyboardButton(text=f"{page+1}/{pages}", callback_data="hist:nop"))
    if page + 1 < pages:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"{prefix}:{page+1}"))
    rows = [nav, [InlineKeyboardButton(text="◀️ Назад", callback_data=back_cb)]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _can_view_orders(cfg: Config, user_id: int) -> bool:
    return cfg.is_admin(user_id)


def _can_view_exchanges(cfg: Config, user_id: int) -> bool:
    return cfg.is_admin(user_id) or cfg.is_exchanger(user_id)


@router.callback_query(F.data.startswith("hist:orders:"))
async def cb_history_orders(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data:
        return
    if not _can_view_orders(cfg, call.from_user.id):
        await call.answer("Доступ только для админа", show_alert=True)
        return
    page = max(0, int(call.data.split(":")[2]))
    total = await db.count_orders()
    orders = await db.list_orders(limit=PAGE_SIZE, offset=page * PAGE_SIZE)
    await call.answer()
    if not orders:
        text = "🧾 <b>История заказов</b>\n\n<i>Заявок пока нет.</i>"
    else:
        body = "\n\n".join(_format_order(o) for o in orders)
        text = f"🧾 <b>История заказов</b> · всего: {total}\n\n{body}"
    kb = _pagination_kb("hist:orders", page, total, back_cb="admin:open")
    await edit_or_send(bot, call.message, text, reply_markup=kb)


@router.callback_query(F.data.startswith("hist:exch:"))
async def cb_history_exch(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data:
        return
    if not _can_view_exchanges(cfg, call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return
    page = max(0, int(call.data.split(":")[2]))
    total = await db.count_exchange_requests()
    items = await db.list_exchange_requests(limit=PAGE_SIZE, offset=page * PAGE_SIZE)
    await call.answer()
    if not items:
        text = "💱 <b>История обменов</b>\n\n<i>Заявок пока нет.</i>"
    else:
        body = "\n\n".join(_format_exchange(r) for r in items)
        text = f"💱 <b>История обменов</b> · всего: {total}\n\n{body}"
    back = "admin:open" if cfg.is_admin(call.from_user.id) else "exch_admin:open"
    kb = _pagination_kb("hist:exch", page, total, back_cb=back)
    await edit_or_send(bot, call.message, text, reply_markup=kb)


@router.callback_query(F.data == "hist:nop")
async def cb_nop(call: CallbackQuery) -> None:
    await call.answer()
