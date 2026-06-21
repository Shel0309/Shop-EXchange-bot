"""Пользовательские хендлеры: меню, правила, каталог, обмен."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import Config
from database import Database
from keyboards.user import (
    back_to_menu_kb,
    buy_done_kb,
    categories_kb,
    exchange_back_kb,
    exchange_calc_cancel_kb,
    exchange_calc_result_kb,
    exchange_dirs_kb,
    main_menu_kb,
    product_buy_kb,
    products_kb,
    products_kb,
    reply_main_kb,
    rules_accept_kb,
    profile_kb,
    topup_amount_kb,
    topup_method_kb,
    payment_check_kb,
)
from services.notify import format_user, notify_admins, notify_exchangers
from utils.format import (
    category_caption,
    product_caption,
    ranges_text,
)
from utils.messages import edit_or_send


class UserStates(StatesGroup):
    calc_amount = State()
    topup_custom_amount = State()


router = Router(name="user")


def _greeting(name: str | None) -> str:
    name = name or "друг"
    return (
        f"👋 Привет, <b>{name}</b>!\n\n"
        "Добро пожаловать в наш магазин. Выберите действие в меню ниже."
    )


async def show_main_menu(bot: Bot, message: Message, cfg: Config, db: Database, *, edit: bool, user_name: str | None = None) -> None:
    chat = message.chat
    name = user_name or (chat.first_name if hasattr(chat, "first_name") else None)
    text = _greeting(name)
    kb = main_menu_kb(
        is_admin=cfg.is_admin(chat.id),
        is_exchanger=cfg.is_exchanger(chat.id),
    )
    photo_id = await db.get_setting("banner_main", "") or None
    if edit:
        await edit_or_send(bot, message, text, reply_markup=kb, photo_id=photo_id)
    else:
        if photo_id:
            await bot.send_photo(chat.id, photo=photo_id, caption=text, reply_markup=kb)
        else:
            await bot.send_message(chat.id, text, reply_markup=kb)


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database, cfg: Config, bot: Bot) -> None:
    user = message.from_user
    if not user:
        return
    await db.upsert_user(user.id, user.username, user.full_name)

    if not await db.has_accepted_rules(user.id):
        rules = await db.get_setting("rules_text")
        photo_id = await db.get_setting("banner_rules", "") or None
        if photo_id:
            await message.answer_photo(photo_id, caption=rules, reply_markup=rules_accept_kb())
        else:
            await message.answer(rules, reply_markup=rules_accept_kb())
        return

    # Тихо обновим reply-клавиатуру
    await message.answer("⌨️", reply_markup=reply_main_kb())
    await show_main_menu(bot, message, cfg, db, edit=False, user_name=user.first_name)


# ---------- Reply-клавиатура (быстрые команды) ----------
@router.message(F.text == "🏠 Меню")
async def reply_menu(message: Message, cfg: Config, db: Database, bot: Bot) -> None:
    await show_main_menu(bot, message, cfg, db, edit=False, user_name=message.from_user.first_name if message.from_user else None)


@router.message(F.text == "🛍 Каталог")
async def reply_catalog(message: Message, db: Database) -> None:
    cats = await db.list_categories()
    photo_id = await db.get_setting("banner_catalog", "") or None
    text = "🛍 <b>Каталог</b>\n\nВыберите категорию:" if cats else "🛍 <b>Каталог</b>\n\n<i>Категории пока не добавлены.</i>"
    kb = categories_kb(cats) if cats else back_to_menu_kb()
    if photo_id:
        await message.answer_photo(photo_id, caption=text, reply_markup=kb)
    else:
        await message.answer(text, reply_markup=kb)


@router.message(F.text == "💱 Обмен")
async def reply_exchange(message: Message, db: Database) -> None:
    intro = await db.get_setting("exchange_intro")
    photo_id = await db.get_setting("banner_exchange", "") or None
    if photo_id:
        await message.answer_photo(photo_id, caption=intro, reply_markup=exchange_dirs_kb())
    else:
        await message.answer(intro, reply_markup=exchange_dirs_kb())


@router.message(F.text == "💬 Поддержка")
async def reply_support(message: Message, db: Database, cfg: Config) -> None:
    base = await db.get_setting("support_text")
    contact = (
        f"@{cfg.manager_username}"
        if not cfg.manager_username.isdigit()
        else f"<a href=\"tg://user?id={cfg.manager_username}\">менеджер</a>"
    )
    text = f"{base}\n\n👤 Менеджер: {contact}"
    photo_id = await db.get_setting("banner_support", "") or None
    if photo_id:
        await message.answer_photo(photo_id, caption=text, reply_markup=back_to_menu_kb())
    else:
        await message.answer(text, reply_markup=back_to_menu_kb())


@router.callback_query(F.data == "rules:accept")
async def cb_rules_accept(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message:
        return
    await db.accept_rules(call.from_user.id)
    await call.answer("Правила приняты ✅")
    await show_main_menu(bot, call.message, cfg, db, edit=True, user_name=call.from_user.first_name)


@router.callback_query(F.data == "menu:open")
async def cb_menu_open(call: CallbackQuery, cfg: Config, db: Database, bot: Bot) -> None:
    if not call.message:
        return
    await call.answer()
    user_name = call.from_user.first_name if call.from_user else None
    await show_main_menu(bot, call.message, cfg, db, edit=True, user_name=user_name)


@router.callback_query(F.data == "rules:show")
async def cb_rules_show(call: CallbackQuery, db: Database, bot: Bot) -> None:
    if not call.message:
        return
    await call.answer()
    text = await db.get_setting("rules_text")
    photo_id = await db.get_setting("banner_rules", "") or None
    await edit_or_send(bot, call.message, text, reply_markup=back_to_menu_kb(), photo_id=photo_id)


@router.callback_query(F.data == "support:show")
async def cb_support_show(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.message:
        return
    await call.answer()
    base = await db.get_setting("support_text")
    contact = (
        f"@{cfg.manager_username}"
        if not cfg.manager_username.isdigit()
        else f"<a href=\"tg://user?id={cfg.manager_username}\">менеджер</a>"
    )
    text = f"{base}\n\n👤 Менеджер: {contact}"
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    from utils.links import manager_url

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Написать менеджеру", url=manager_url(cfg.manager_username))],
            [InlineKeyboardButton(text="◀️ В меню", callback_data="menu:open")],
        ]
    )
    photo_id = await db.get_setting("banner_support", "") or None
    await edit_or_send(bot, call.message, text, reply_markup=kb, photo_id=photo_id)


# ---------- catalog ----------
@router.callback_query(F.data == "catalog:open")
async def cb_catalog(call: CallbackQuery, db: Database, bot: Bot) -> None:
    if not call.message:
        return
    await call.answer()
    cats = await db.list_categories()
    photo_id = await db.get_setting("banner_catalog", "") or None
    if not cats:
        await edit_or_send(
            bot,
            call.message,
            "🛍 <b>Каталог</b>\n\n<i>Категории пока не добавлены.</i>",
            reply_markup=back_to_menu_kb(),
            photo_id=photo_id,
        )
        return
    await edit_or_send(
        bot,
        call.message,
        "🛍 <b>Каталог</b>\n\nВыберите категорию:",
        reply_markup=categories_kb(cats),
        photo_id=photo_id,
    )


@router.callback_query(F.data.startswith("cat:open:"))
async def cb_cat_open(call: CallbackQuery, db: Database, bot: Bot) -> None:
    if not call.message or not call.data:
        return
    await call.answer()
    cat_id = int(call.data.split(":")[2])
    cat = await db.get_category(cat_id)
    if not cat:
        await call.answer("Категория не найдена", show_alert=True)
        return
    products = await db.list_products(cat_id)
    text = category_caption(cat)
    if not products:
        text += "\n\n<i>Товаров в этой категории пока нет.</i>"
    await edit_or_send(bot, call.message, text, reply_markup=products_kb(cat_id, products))


@router.callback_query(F.data.startswith("prod:open:"))
async def cb_prod_open(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.message or not call.data:
        return
    await call.answer()
    prod_id = int(call.data.split(":")[2])
    product = await db.get_product(prod_id)
    if not product:
        await call.answer("Товар не найден", show_alert=True)
        return
    text = product_caption(product)
    await edit_or_send(
        bot,
        call.message,
        text,
        reply_markup=product_buy_kb(product.id, product.category_id),
        photo_id=product.photo_id,
    )


import re

def _parse_price(price_str: str | None) -> float | None:
    if not price_str:
        return None
    match = re.search(r'\d+(\.\d+)?', price_str.replace(',', '.'))
    return float(match.group()) if match else None

@router.callback_query(F.data.startswith("prod:buy:"))
async def cb_prod_buy(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data:
        return
    prod_id = int(call.data.split(":")[2])
    product = await db.get_product(prod_id)
    if not product:
        await call.answer("Товар не найден", show_alert=True)
        return
    user = call.from_user
    user_db = await db.get_user(user.id)
    
    price_val = _parse_price(product.price)
    
    # Оплата с баланса
    if price_val is not None and user_db:
        if user_db.balance < price_val:
            await call.answer(f"Недостаточно средств. Ваш баланс: {user_db.balance:g} ₽. Нужно: {price_val:g} ₽.", show_alert=True)
            return
            
        await db.update_balance(user_db.user_id, -price_val)
        await db.add_order(
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
            product_id=product.id,
            product_title=product.title,
            category_id=product.category_id,
        )
        await call.answer("Успешная покупка! ✅", show_alert=False)
        text = (
            f"📩 <b>Покупка успешно оплачена с баланса!</b>\n\n"
            f"🛒 Товар: <b>{product.title}</b>\n"
            f"💰 Списано: {price_val:g} ₽\n"
            f"💳 Текущий баланс: {user_db.balance - price_val:g} ₽\n\n"
            "Напишите менеджеру, чтобы получить товар. Менеджер уже уведомлен об оплаченном заказе."
        )
        await edit_or_send(bot, call.message, text, reply_markup=buy_done_kb(cfg.manager_username, product.category_id))
        
        notice = (
            f"🛒 <b>Новый ОПЛАЧЕННЫЙ заказ (С баланса)</b>\n"
            f"👤 {format_user(user.id, user.username, user.full_name)}\n"
            f"📦 {product.title}\n"
            f"💰 Цена: {price_val:g} ₽"
        )
        await notify_admins(bot, cfg, notice)
        return

    # Обычный флоу (через менеджера)
    await db.add_order(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        product_id=product.id,
        product_title=product.title,
        category_id=product.category_id,
    )
    await call.answer("Заявка отправлена ✅", show_alert=False)
    text = (
        f"📩 <b>Заявка отправлена</b>\n\n"
        f"🛒 Товар: <b>{product.title}</b>\n"
    )
    if product.price:
        text += f"💰 Цена: {product.price}\n"
    text += "\nНапишите менеджеру, чтобы оформить покупку. Менеджер уже получил уведомление."
    await edit_or_send(
        bot, call.message, text, reply_markup=buy_done_kb(cfg.manager_username, product.category_id)
    )

    notice = (
        f"🛒 <b>Новая заявка на покупку</b>\n"
        f"👤 {format_user(user.id, user.username, user.full_name)}\n"
        f"📦 {product.title}"
    )
    if product.price:
        notice += f"\n💰 {product.price}"
    await notify_admins(bot, cfg, notice)


# ---------- exchange ----------
@router.callback_query(F.data == "exchange:open")
async def cb_exchange(call: CallbackQuery, db: Database, bot: Bot) -> None:
    if not call.message:
        return
    await call.answer()
    intro = await db.get_setting("exchange_intro")
    photo_id = await db.get_setting("banner_exchange", "") or None
    await edit_or_send(bot, call.message, intro, reply_markup=exchange_dirs_kb(), photo_id=photo_id)


@router.callback_query(F.data.startswith("exchange:dir:"))
async def cb_exchange_dir(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.message or not call.data:
        return
    await call.answer()
    direction = call.data.split(":")[2]
    ranges = await db.list_ranges(direction)
    text = ranges_text(direction, ranges)
    photo_id = await db.get_setting("banner_exchange", "") or None
    await edit_or_send(bot, call.message, text, reply_markup=exchange_back_kb(cfg.manager_username), photo_id=photo_id)


# ---------- калькулятор обмена ----------
def _parse_amount(value: str) -> float | None:
    value = (value or "").replace(" ", "").replace(",", ".")
    try:
        result = float(value)
    except ValueError:
        return None
    return result if result > 0 else None


@router.callback_query(F.data == "exchange:calc")
async def cb_calc_start(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not call.message:
        return
    await call.answer()
    await state.clear()
    await state.set_state(UserStates.calc_amount)
    text = (
        "🧮 <b>Калькулятор обмена</b>\n\n"
        "Отправьте сумму и направление в одном сообщении, например:\n"
        "<code>1500 USD</code> — обменять 1500 долларов на рубли\n"
        "<code>120000 RUB</code> — обменять 120000 рублей на доллары"
    )
    await edit_or_send(bot, call.message, text, reply_markup=exchange_calc_cancel_kb())


@router.message(UserStates.calc_amount, F.text)
async def msg_calc_input(message: Message, state: FSMContext, db: Database, cfg: Config) -> None:
    raw = (message.text or "").strip().upper().replace("$", "USD").replace("Р", "RUB").replace("₽", "RUB")
    direction: str | None = None
    amount_part = raw
    for needle, dir_code in (("USD", "USD_RUB"), ("RUB", "RUB_USD")):
        if needle in raw:
            direction = dir_code
            amount_part = raw.replace(needle, "").strip()
            break
    amount = _parse_amount(amount_part)
    if direction is None or amount is None:
        await message.answer(
            "⚠️ Не понял. Пример: <code>1500 USD</code> или <code>120000 RUB</code>.",
            reply_markup=exchange_calc_cancel_kb(),
        )
        return

    ranges = await db.list_ranges(direction)
    matched = next((r for r in ranges if r.min_amount <= amount <= r.max_amount), None)
    await state.clear()

    if not matched:
        text = (
            f"😔 Для суммы <b>{amount:g}</b> в направлении "
            f"{'USD → RUB' if direction == 'USD_RUB' else 'RUB → USD'} "
            "курса нет.\n\nДоступные диапазоны:\n\n" + ranges_text(direction, ranges)
        )
        await message.answer(text, reply_markup=exchange_calc_result_kb(cfg.manager_username))
        return

    if direction == "USD_RUB":
        result = amount * matched.rate
        from_label, to_label = "USD", "RUB"
    else:
        result = amount * matched.rate
        from_label, to_label = "RUB", "USD"

    await state.update_data(
        calc_direction=direction,
        calc_amount=amount,
        calc_rate=matched.rate,
        calc_result=result,
        calc_note=matched.note or "",
    )

    text = (
        "🧮 <b>Расчёт</b>\n\n"
        f"Отдаёте: <b>{amount:g} {from_label}</b>\n"
        f"Курс (для диапазона {matched.min_amount:g}–{matched.max_amount:g}): <b>{matched.rate}</b>\n"
        f"Получаете: <b>{result:g} {to_label}</b>"
    )
    if matched.note:
        text += f"\n📝 {matched.note}"
    await message.answer(text, reply_markup=exchange_calc_result_kb(cfg.manager_username))


@router.callback_query(F.data == "exchange:request")
async def cb_calc_request(call: CallbackQuery, db: Database, cfg: Config, bot: Bot, state: FSMContext) -> None:
    if not call.from_user or not call.message:
        return
    data = await state.get_data()
    direction = data.get("calc_direction")
    amount = data.get("calc_amount")
    rate = data.get("calc_rate")
    result = data.get("calc_result")
    if not direction:
        await call.answer("Сначала рассчитайте обмен", show_alert=True)
        return

    user = call.from_user
    await db.add_exchange_request(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        direction=direction,
        amount=amount,
        rate=rate,
        result=result,
        note=data.get("calc_note") or None,
    )
    await call.answer("Заявка отправлена ✅")
    dir_label = "USD → RUB" if direction == "USD_RUB" else "RUB → USD"
    notice = (
        f"💱 <b>Новая заявка на обмен</b>\n"
        f"👤 {format_user(user.id, user.username, user.full_name)}\n"
        f"Направление: {dir_label}\n"
        f"Сумма: <b>{amount:g}</b>, курс <b>{rate}</b>, итог <b>{result:g}</b>"
    )
    await notify_exchangers(bot, cfg, notice)
    await call.message.answer(
        "✅ Обменщик получил уведомление. Можете написать ему напрямую, если хотите ускорить.",
        reply_markup=exchange_calc_result_kb(cfg.manager_username),
    )


# ---------- Profile & Topup ----------
@router.callback_query(F.data == "profile:open")
async def cb_profile(call: CallbackQuery, db: Database, bot: Bot) -> None:
    if not call.message or not call.from_user: return
    await call.answer()
    user_db = await db.get_user(call.from_user.id)
    if not user_db: return
    text = (
        f"👤 <b>Личный кабинет</b>\n\n"
        f"🔑 Ваш ID: <code>{user_db.user_id}</code>\n"
        f"💳 Баланс: <b>{user_db.balance:g} ₽</b>"
    )
    await edit_or_send(bot, call.message, text, reply_markup=profile_kb())


@router.callback_query(F.data == "topup:start")
async def cb_topup_start(call: CallbackQuery, bot: Bot) -> None:
    if not call.message: return
    await call.answer()
    await edit_or_send(bot, call.message, "💳 Выберите сумму пополнения или введите свою:", reply_markup=topup_amount_kb())


@router.callback_query(F.data.startswith("topup:amt:"))
async def cb_topup_amount(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not call.message or not call.data: return
    await call.answer()
    amt_str = call.data.split(":")[-1]
    if amt_str == "custom":
        await state.set_state(UserStates.topup_custom_amount)
        await edit_or_send(bot, call.message, "Введите сумму пополнения (в рублях, только число):", reply_markup=back_to_menu_kb())
        return
    amt = float(amt_str)
    await edit_or_send(bot, call.message, f"💸 Сумма: <b>{amt:g} ₽</b>\n\nВыберите способ оплаты:", reply_markup=topup_method_kb(amt))


@router.message(UserStates.topup_custom_amount, F.text)
async def msg_topup_custom(message: Message, state: FSMContext, bot: Bot) -> None:
    try:
        amt = float(message.text.replace(",", ".").strip())
        if amt < 10:
            raise ValueError
    except Exception:
        await message.answer("⚠️ Неверная сумма. Введите число (минимум 10).")
        return
    await state.clear()
    await message.answer(f"💸 Сумма: <b>{amt:g} ₽</b>\n\nВыберите способ оплаты:", reply_markup=topup_method_kb(amt))


from services.payments import create_cryptobot_invoice, create_yookassa_invoice, check_cryptobot_invoice, check_yookassa_invoice

@router.callback_query(F.data.startswith("topup:method:"))
async def cb_topup_method(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.message or not call.data or not call.from_user: return
    await call.answer()
    parts = call.data.split(":")
    method = parts[2]
    amount = float(parts[3])
    
    bot_info = await bot.get_me()
    desc = f"Пополнение баланса (ID: {call.from_user.id})"
    
    try:
        if method == "cryptobot":
            url, inv_id = await create_cryptobot_invoice(cfg, amount)
        elif method == "yookassa":
            url, inv_id = await create_yookassa_invoice(cfg, amount, desc, bot_info.username)
        else:
            return
        
        db_inv_id = await db.add_invoice(call.from_user.id, amount, method, inv_id)
        
        await edit_or_send(
            bot, call.message, 
            f"🧾 <b>Счет на оплату ({method.capitalize()})</b>\n\n"
            f"Сумма: <b>{amount:g} ₽</b>\n\n"
            "Перейдите по ссылке для оплаты, а затем нажмите «Проверить оплату».",
            reply_markup=payment_check_kb(url, db_inv_id)
        )
    except Exception as e:
        await call.message.answer(f"⚠️ Ошибка создания счета: {e}")


@router.callback_query(F.data.startswith("topup:check:"))
async def cb_topup_check(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.message or not call.data: return
    db_inv_id = int(call.data.split(":")[-1])
    inv = await db.get_invoice(db_inv_id)
    if not inv or inv.status != "pending":
        await call.answer("Счет не найден или уже оплачен.", show_alert=True)
        return
        
    is_paid = False
    if inv.payment_method == "cryptobot":
        is_paid = await check_cryptobot_invoice(cfg, inv.invoice_id)
    elif inv.payment_method == "yookassa":
        is_paid = await check_yookassa_invoice(cfg, inv.invoice_id)
        
    if is_paid:
        await db.update_invoice_status(db_inv_id, "paid")
        await db.update_balance(inv.user_id, inv.amount)
        await call.answer("✅ Оплата успешно получена!", show_alert=True)
        user_db = await db.get_user(inv.user_id)
        if user_db:
            await edit_or_send(
                bot, call.message, 
                f"✅ <b>Баланс пополнен!</b>\n\n"
                f"Сумма: +{inv.amount:g} ₽\n"
                f"Текущий баланс: <b>{user_db.balance:g} ₽</b>",
                reply_markup=profile_kb()
            )
            notice = f"💰 <b>Новое пополнение!</b>\n👤 Пользователь {inv.user_id}\nМетод: {inv.payment_method}\nСумма: +{inv.amount:g} ₽"
            await notify_admins(bot, cfg, notice)
    else:
        await call.answer("🔄 Оплата пока не найдена. Попробуйте чуть позже.", show_alert=True)
