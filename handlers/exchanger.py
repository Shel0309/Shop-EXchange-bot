"""Хендлеры панели обменщика: настройка курсов по диапазонам сумм."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import Config
from database import Database
from keyboards.exchanger import exch_cancel_kb, exch_direction_kb, exch_menu_kb, exch_range_kb
from utils.format import range_card, ranges_text
from utils.messages import edit_or_send

router = Router(name="exchanger")


class ExchStates(StatesGroup):
    add_min = State()
    add_max = State()
    add_rate = State()
    add_note = State()


def _check(user_id: int, cfg: Config) -> bool:
    return cfg.is_exchanger(user_id) or cfg.is_admin(user_id)


def _parse_number(value: str) -> float | None:
    value = (value or "").replace(" ", "").replace(",", ".")
    try:
        return float(value)
    except ValueError:
        return None


@router.callback_query(F.data == "exch_admin:open")
async def cb_open(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check(call.from_user.id, cfg):
        await call.answer("Нет доступа", show_alert=True)
        return
    await state.clear()
    await call.answer()
    await edit_or_send(
        bot,
        call.message,
        "📈 <b>Панель обменщика</b>\n\nВыберите направление, чтобы настроить курсы.",
        reply_markup=exch_menu_kb(),
    )


@router.callback_query(F.data == "exch_admin:cancel")
async def cb_cancel(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not call.message:
        return
    await state.clear()
    await call.answer("Отменено")
    await edit_or_send(
        bot,
        call.message,
        "📈 <b>Панель обменщика</b>",
        reply_markup=exch_menu_kb(),
    )


@router.callback_query(F.data.startswith("exch_admin:dir:"))
async def cb_direction(call: CallbackQuery, cfg: Config, db: Database, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    direction = call.data.split(":")[2]
    ranges = await db.list_ranges(direction)
    text = ranges_text(direction, ranges)
    await edit_or_send(bot, call.message, text, reply_markup=exch_direction_kb(direction, ranges))


@router.callback_query(F.data.startswith("exch_admin:rng:"))
async def cb_range(call: CallbackQuery, cfg: Config, db: Database, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check(call.from_user.id, cfg):
        return
    await call.answer()
    range_id = int(call.data.split(":")[2])
    r = await db.get_range(range_id)
    if not r:
        await call.answer("Не найдено", show_alert=True)
        return
    await edit_or_send(bot, call.message, range_card(r), reply_markup=exch_range_kb(r.id, r.direction))


@router.callback_query(F.data.startswith("exch_admin:del:"))
async def cb_delete(call: CallbackQuery, cfg: Config, db: Database, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check(call.from_user.id, cfg):
        return
    range_id = int(call.data.split(":")[2])
    r = await db.get_range(range_id)
    direction = r.direction if r else "USD_RUB"
    await db.delete_range(range_id)
    await call.answer("Удалено ✅")
    ranges = await db.list_ranges(direction)
    await edit_or_send(
        bot,
        call.message,
        ranges_text(direction, ranges),
        reply_markup=exch_direction_kb(direction, ranges),
    )


@router.callback_query(F.data.startswith("exch_admin:add:"))
async def cb_add(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check(call.from_user.id, cfg):
        return
    direction = call.data.split(":")[2]
    await state.update_data(direction=direction)
    await state.set_state(ExchStates.add_min)
    await call.answer()
    unit = "USD" if direction == "USD_RUB" else "RUB"
    await edit_or_send(
        bot,
        call.message,
        f"➕ <b>Новый диапазон</b>\n\nОтправьте <b>минимальную сумму</b> в {unit} (например: <code>1000</code>).",
        reply_markup=exch_cancel_kb(),
    )


@router.message(ExchStates.add_min, F.text)
async def msg_min(message: Message, state: FSMContext) -> None:
    value = _parse_number(message.text or "")
    if value is None or value < 0:
        await message.answer("Введите корректное число.")
        return
    await state.update_data(min_amount=value)
    await state.set_state(ExchStates.add_max)
    await message.answer("Отправьте <b>максимальную сумму</b>.", parse_mode="HTML", reply_markup=exch_cancel_kb())


@router.message(ExchStates.add_max, F.text)
async def msg_max(message: Message, state: FSMContext) -> None:
    value = _parse_number(message.text or "")
    data = await state.get_data()
    min_value = data["min_amount"]
    if value is None or value <= min_value:
        await message.answer(f"Сумма должна быть больше {min_value}.")
        return
    await state.update_data(max_amount=value)
    await state.set_state(ExchStates.add_rate)
    await message.answer(
        "Отправьте <b>курс</b> (число, например <code>92.5</code>).",
        parse_mode="HTML",
        reply_markup=exch_cancel_kb(),
    )


@router.message(ExchStates.add_rate, F.text)
async def msg_rate(message: Message, state: FSMContext) -> None:
    value = _parse_number(message.text or "")
    if value is None or value <= 0:
        await message.answer("Введите корректный курс.")
        return
    await state.update_data(rate=value)
    await state.set_state(ExchStates.add_note)
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⏭ Пропустить", callback_data="exch_admin:skip_note"),
                InlineKeyboardButton(text="❌ Отмена", callback_data="exch_admin:cancel"),
            ]
        ]
    )
    await message.answer("Добавьте <b>заметку</b> (или «Пропустить»).", parse_mode="HTML", reply_markup=kb)


async def _save_range(message: Message, state: FSMContext, db: Database, note: str | None) -> None:
    data = await state.get_data()
    direction = data["direction"]
    rid = await db.add_range(
        direction=direction,
        min_amount=data["min_amount"],
        max_amount=data["max_amount"],
        rate=data["rate"],
        note=note,
    )
    await state.clear()
    r = await db.get_range(rid)
    if r:
        await message.answer("✅ Диапазон добавлен.\n\n" + range_card(r), parse_mode="HTML")
    ranges = await db.list_ranges(direction)
    await message.answer(
        ranges_text(direction, ranges),
        parse_mode="HTML",
        reply_markup=exch_direction_kb(direction, ranges),
    )


@router.message(ExchStates.add_note, F.text)
async def msg_note(message: Message, state: FSMContext, db: Database) -> None:
    note = (message.text or "").strip() or None
    await _save_range(message, state, db, note)


@router.callback_query(ExchStates.add_note, F.data == "exch_admin:skip_note")
async def cb_skip_note(call: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not call.message:
        return
    await call.answer()
    await _save_range(call.message, state, db, None)
