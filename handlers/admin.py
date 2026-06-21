"""Хендлеры админ-панели: категории, товары, тексты."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import Config
from database import Database
from database.db import BANNERS
from keyboards.admin import (
    admin_categories_kb,
    admin_category_kb,
    admin_menu_kb,
    admin_product_kb,
    admin_products_kb,
    banner_kb,
    banners_kb,
    broadcast_preview_kb,
    cancel_kb,
    confirm_kb,
    skip_or_cancel_kb,
)
from services.broadcast import send_broadcast
from utils.format import category_caption, product_caption
from utils.messages import edit_or_send

router = Router(name="admin")


class AdminStates(StatesGroup):
    cat_title = State()
    cat_description = State()
    cat_edit_title = State()
    cat_edit_desc = State()

    prod_title = State()
    prod_description = State()
    prod_price = State()
    prod_photo = State()

    prod_edit_title = State()
    prod_edit_desc = State()
    prod_edit_price = State()
    prod_edit_photo = State()

    edit_rules = State()
    edit_support = State()
    upload_banner = State()

    broadcast_input = State()
    broadcast_confirm = State()


def _check_admin(user_id: int, cfg: Config) -> bool:
    return cfg.is_admin(user_id)


async def _send_admin_menu(bot: Bot, message: Message) -> None:
    text = "🛠 <b>Админ-панель</b>\n\nВыберите раздел:"
    await edit_or_send(bot, message, text, reply_markup=admin_menu_kb())


@router.callback_query(F.data == "admin:open")
async def cb_admin_open(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message:
        return
    if not _check_admin(call.from_user.id, cfg):
        await call.answer("Нет доступа", show_alert=True)
        return
    await state.clear()
    await call.answer()
    await _send_admin_menu(bot, call.message)


@router.callback_query(F.data == "admin:cancel")
async def cb_admin_cancel(call: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not call.message:
        return
    await state.clear()
    await call.answer("Отменено")
    await _send_admin_menu(bot, call.message)


# ---------- категории ----------
@router.callback_query(F.data == "admin:cats")
async def cb_admin_cats(call: CallbackQuery, db: Database, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    cats = await db.list_categories()
    text = "📁 <b>Категории</b>\n\n"
    text += "Выберите категорию для редактирования или добавьте новую." if cats else "<i>Категорий пока нет.</i>"
    await edit_or_send(bot, call.message, text, reply_markup=admin_categories_kb(cats))


@router.callback_query(F.data == "admin:cat_add")
async def cb_admin_cat_add(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    await call.answer()
    await state.set_state(AdminStates.cat_title)
    await edit_or_send(
        bot,
        call.message,
        "📁 <b>Новая категория</b>\n\nОтправьте <b>название</b> категории.",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.cat_title, F.text)
async def msg_cat_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if not title:
        await message.answer("Название не может быть пустым. Попробуйте ещё раз.")
        return
    await state.update_data(cat_title=title)
    await state.set_state(AdminStates.cat_description)
    await message.answer(
        "📝 Теперь отправьте <b>описание</b> категории или нажмите «Пропустить».",
        parse_mode="HTML",
        reply_markup=skip_or_cancel_kb("admin:cat_skip_desc"),
    )


@router.message(AdminStates.cat_description, F.text)
async def msg_cat_desc(message: Message, state: FSMContext, db: Database, bot: Bot) -> None:
    data = await state.get_data()
    title = data["cat_title"]
    description = (message.text or "").strip() or None
    await db.add_category(title, description)
    await state.clear()
    await message.answer(f"✅ Категория «{title}» создана.")
    cats = await db.list_categories()
    await message.answer(
        "📁 <b>Категории</b>",
        parse_mode="HTML",
        reply_markup=admin_categories_kb(cats),
    )


@router.callback_query(AdminStates.cat_description, F.data == "admin:cat_skip_desc")
async def cb_cat_skip_desc(call: CallbackQuery, state: FSMContext, db: Database, bot: Bot) -> None:
    if not call.message:
        return
    data = await state.get_data()
    title = data["cat_title"]
    await db.add_category(title, None)
    await state.clear()
    await call.answer("Создано ✅")
    cats = await db.list_categories()
    await edit_or_send(
        bot,
        call.message,
        f"✅ Категория «{title}» создана.\n\n📁 <b>Категории</b>",
        reply_markup=admin_categories_kb(cats),
    )


@router.callback_query(F.data.startswith("admin:cat:"))
async def cb_admin_cat_view(call: CallbackQuery, db: Database, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    cat_id = int(call.data.split(":")[2])
    cat = await db.get_category(cat_id)
    if not cat:
        await call.answer("Категория не найдена", show_alert=True)
        return
    products = await db.list_products(cat_id)
    text = category_caption(cat) + f"\n\n<b>Товаров:</b> {len(products)}"
    await edit_or_send(bot, call.message, text, reply_markup=admin_category_kb(cat_id))
    if products:
        await call.message.answer(
            "📦 Товары в категории:",
            reply_markup=admin_products_kb(cat_id, products),
        )


@router.callback_query(F.data.startswith("admin:cat_edit:"))
async def cb_admin_cat_edit(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    _, _, field, cat_id = call.data.split(":")
    await state.update_data(cat_id=int(cat_id))
    await call.answer()
    if field == "title":
        await state.set_state(AdminStates.cat_edit_title)
        await edit_or_send(bot, call.message, "✏️ Отправьте новое название категории.", reply_markup=cancel_kb())
    else:
        await state.set_state(AdminStates.cat_edit_desc)
        await edit_or_send(
            bot,
            call.message,
            "📝 Отправьте новое описание категории или «Пропустить» (очистит).",
            reply_markup=skip_or_cancel_kb("admin:cat_clear_desc"),
        )


@router.message(AdminStates.cat_edit_title, F.text)
async def msg_cat_edit_title(message: Message, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    cat_id = data["cat_id"]
    title = (message.text or "").strip()
    if not title:
        await message.answer("Название не может быть пустым.")
        return
    await db.update_category(cat_id, title=title)
    await state.clear()
    cat = await db.get_category(cat_id)
    await message.answer(
        f"✅ Сохранено.\n\n{category_caption(cat) if cat else ''}",
        parse_mode="HTML",
        reply_markup=admin_category_kb(cat_id),
    )


@router.message(AdminStates.cat_edit_desc, F.text)
async def msg_cat_edit_desc(message: Message, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    cat_id = data["cat_id"]
    desc = (message.text or "").strip()
    await db.update_category(cat_id, description=desc)
    await state.clear()
    cat = await db.get_category(cat_id)
    await message.answer(
        f"✅ Сохранено.\n\n{category_caption(cat) if cat else ''}",
        parse_mode="HTML",
        reply_markup=admin_category_kb(cat_id),
    )


@router.callback_query(AdminStates.cat_edit_desc, F.data == "admin:cat_clear_desc")
async def cb_cat_clear_desc(call: CallbackQuery, state: FSMContext, db: Database, bot: Bot) -> None:
    if not call.message:
        return
    data = await state.get_data()
    cat_id = data["cat_id"]
    await db.update_category(cat_id, description="")
    await state.clear()
    await call.answer("Очищено ✅")
    cat = await db.get_category(cat_id)
    await edit_or_send(
        bot,
        call.message,
        category_caption(cat) if cat else "",
        reply_markup=admin_category_kb(cat_id),
    )


@router.callback_query(F.data.startswith("admin:cat_del:"))
async def cb_admin_cat_del(call: CallbackQuery, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    cat_id = int(call.data.split(":")[2])
    await call.answer()
    await edit_or_send(
        bot,
        call.message,
        f"⚠️ Удалить категорию #{cat_id} вместе со всеми товарами?",
        reply_markup=confirm_kb(f"admin:cat_del_yes:{cat_id}", f"admin:cat:{cat_id}"),
    )


@router.callback_query(F.data.startswith("admin:cat_del_yes:"))
async def cb_admin_cat_del_yes(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    cat_id = int(call.data.split(":")[2])
    await db.delete_category(cat_id)
    await call.answer("Удалено ✅")
    cats = await db.list_categories()
    await edit_or_send(
        bot,
        call.message,
        "📁 <b>Категории</b>\n\nКатегория удалена.",
        reply_markup=admin_categories_kb(cats),
    )


# ---------- товары: добавление ----------
@router.callback_query(F.data.startswith("admin:prod_add:"))
async def cb_prod_add(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    cat_id = int(call.data.split(":")[2])
    await state.update_data(cat_id=cat_id)
    await state.set_state(AdminStates.prod_title)
    await call.answer()
    await edit_or_send(
        bot,
        call.message,
        "🛒 <b>Новый товар</b>\n\n<b>Шаг 1 из 4</b> · ▰▱▱▱\n\nОтправьте <b>название</b>.",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.prod_title, F.text)
async def msg_prod_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if not title:
        await message.answer("Название не может быть пустым.")
        return
    await state.update_data(prod_title=title)
    await state.set_state(AdminStates.prod_description)
    await message.answer(
        "📝 <b>Шаг 2 из 4</b> · ▰▰▱▱\n\nОтправьте <b>описание</b> товара или «Пропустить».",
        reply_markup=skip_or_cancel_kb("admin:prod_skip_desc"),
    )


async def _prod_ask_price(message: Message, state: FSMContext) -> None:
    await state.set_state(AdminStates.prod_price)
    await message.answer(
        "💰 <b>Шаг 3 из 4</b> · ▰▰▰▱\n\nОтправьте <b>цену</b> (например: <code>1500₽</code>) или «Пропустить».",
        reply_markup=skip_or_cancel_kb("admin:prod_skip_price"),
    )


async def _prod_ask_photo(message: Message, state: FSMContext) -> None:
    await state.set_state(AdminStates.prod_photo)
    await message.answer(
        "🖼 <b>Шаг 4 из 4</b> · ▰▰▰▰\n\nОтправьте <b>фото</b> товара или «Пропустить».",
        reply_markup=skip_or_cancel_kb("admin:prod_skip_photo"),
    )


@router.message(AdminStates.prod_description, F.text)
async def msg_prod_desc(message: Message, state: FSMContext) -> None:
    desc = (message.text or "").strip() or None
    await state.update_data(prod_desc=desc)
    await _prod_ask_price(message, state)


@router.callback_query(AdminStates.prod_description, F.data == "admin:prod_skip_desc")
async def cb_prod_skip_desc(call: CallbackQuery, state: FSMContext) -> None:
    if not call.message:
        return
    await state.update_data(prod_desc=None)
    await call.answer()
    await _prod_ask_price(call.message, state)


@router.message(AdminStates.prod_price, F.text)
async def msg_prod_price(message: Message, state: FSMContext) -> None:
    price = (message.text or "").strip() or None
    await state.update_data(prod_price=price)
    await _prod_ask_photo(message, state)


@router.callback_query(AdminStates.prod_price, F.data == "admin:prod_skip_price")
async def cb_prod_skip_price(call: CallbackQuery, state: FSMContext) -> None:
    if not call.message:
        return
    await state.update_data(prod_price=None)
    await call.answer()
    await _prod_ask_photo(call.message, state)


async def _finalize_prod(message: Message, state: FSMContext, db: Database, photo_id: str | None) -> None:
    data = await state.get_data()
    cat_id = data["cat_id"]
    prod_id = await db.add_product(
        cat_id,
        data["prod_title"],
        data.get("prod_desc"),
        data.get("prod_price"),
        photo_id,
    )
    await state.clear()
    product = await db.get_product(prod_id)
    if product:
        text = "✅ Товар добавлен:\n\n" + product_caption(product)
        if product.photo_id:
            await message.answer_photo(
                product.photo_id, caption=text, parse_mode="HTML",
                reply_markup=admin_product_kb(product),
            )
        else:
            await message.answer(text, parse_mode="HTML", reply_markup=admin_product_kb(product))


@router.message(AdminStates.prod_photo, F.photo)
async def msg_prod_photo(message: Message, state: FSMContext, db: Database) -> None:
    if not message.photo:
        return
    photo_id = message.photo[-1].file_id
    await _finalize_prod(message, state, db, photo_id)


@router.callback_query(AdminStates.prod_photo, F.data == "admin:prod_skip_photo")
async def cb_prod_skip_photo(call: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not call.message:
        return
    await call.answer()
    await _finalize_prod(call.message, state, db, None)


# ---------- товары: просмотр/редактирование ----------
@router.callback_query(F.data.startswith("admin:prod:"))
async def cb_admin_prod(call: CallbackQuery, db: Database, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    prod_id = int(call.data.split(":")[2])
    product = await db.get_product(prod_id)
    if not product:
        await call.answer("Товар не найден", show_alert=True)
        return
    text = product_caption(product)
    await edit_or_send(
        bot, call.message, text, reply_markup=admin_product_kb(product), photo_id=product.photo_id
    )


@router.callback_query(F.data.startswith("admin:prod_edit:"))
async def cb_prod_edit(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    _, _, field, prod_id = call.data.split(":")
    await state.update_data(prod_id=int(prod_id))
    await call.answer()
    prompts = {
        "title": ("✏️ Отправьте новое название товара.", AdminStates.prod_edit_title),
        "desc": ("📝 Отправьте новое описание товара.", AdminStates.prod_edit_desc),
        "price": ("💰 Отправьте новую цену товара.", AdminStates.prod_edit_price),
        "photo": ("🖼 Отправьте новое фото товара.", AdminStates.prod_edit_photo),
    }
    prompt, st = prompts[field]
    await state.set_state(st)
    await edit_or_send(bot, call.message, prompt, reply_markup=cancel_kb())


async def _show_prod_card(message: Message, db: Database, prod_id: int) -> None:
    product = await db.get_product(prod_id)
    if not product:
        return
    text = "✅ Сохранено.\n\n" + product_caption(product)
    if product.photo_id:
        await message.answer_photo(
            product.photo_id, caption=text, parse_mode="HTML",
            reply_markup=admin_product_kb(product),
        )
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=admin_product_kb(product))


@router.message(AdminStates.prod_edit_title, F.text)
async def msg_prod_edit_title(message: Message, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    title = (message.text or "").strip()
    if not title:
        await message.answer("Название не может быть пустым.")
        return
    await db.update_product(data["prod_id"], title=title)
    await state.clear()
    await _show_prod_card(message, db, data["prod_id"])


@router.message(AdminStates.prod_edit_desc, F.text)
async def msg_prod_edit_desc(message: Message, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    await db.update_product(data["prod_id"], description=(message.text or "").strip())
    await state.clear()
    await _show_prod_card(message, db, data["prod_id"])


@router.message(AdminStates.prod_edit_price, F.text)
async def msg_prod_edit_price(message: Message, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    await db.update_product(data["prod_id"], price=(message.text or "").strip())
    await state.clear()
    await _show_prod_card(message, db, data["prod_id"])


@router.message(AdminStates.prod_edit_photo, F.photo)
async def msg_prod_edit_photo(message: Message, state: FSMContext, db: Database) -> None:
    if not message.photo:
        return
    data = await state.get_data()
    await db.update_product(data["prod_id"], photo_id=message.photo[-1].file_id)
    await state.clear()
    await _show_prod_card(message, db, data["prod_id"])


@router.callback_query(F.data.startswith("admin:prod_del:"))
async def cb_prod_del(call: CallbackQuery, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    prod_id = int(call.data.split(":")[2])
    await call.answer()
    await edit_or_send(
        bot,
        call.message,
        f"⚠️ Удалить товар #{prod_id}?",
        reply_markup=confirm_kb(f"admin:prod_del_yes:{prod_id}", f"admin:prod:{prod_id}"),
    )


@router.callback_query(F.data.startswith("admin:prod_del_yes:"))
async def cb_prod_del_yes(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    prod_id = int(call.data.split(":")[2])
    product = await db.get_product(prod_id)
    cat_id = product.category_id if product else None
    await db.delete_product(prod_id)
    await call.answer("Удалено ✅")
    if cat_id is None:
        await _send_admin_menu(bot, call.message)
        return
    cat = await db.get_category(cat_id)
    products = await db.list_products(cat_id)
    text = (category_caption(cat) if cat else "") + f"\n\n<b>Товаров:</b> {len(products)}"
    await edit_or_send(bot, call.message, text, reply_markup=admin_category_kb(cat_id))


@router.callback_query(F.data.startswith("admin:cat_up:") | F.data.startswith("admin:cat_dn:"))
async def cb_cat_move(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    parts = call.data.split(":")
    direction = -1 if parts[1] == "cat_up" else 1
    cat_id = int(parts[2])
    await db.move_category(cat_id, direction)
    await call.answer("Перемещено ✅")
    cats = await db.list_categories()
    text = "📁 <b>Категории</b>"
    await edit_or_send(bot, call.message, text, reply_markup=admin_categories_kb(cats))


@router.callback_query(F.data.startswith("admin:prod_up:") | F.data.startswith("admin:prod_dn:"))
async def cb_prod_move(call: CallbackQuery, db: Database, cfg: Config, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    parts = call.data.split(":")
    direction = -1 if parts[1] == "prod_up" else 1
    prod_id = int(parts[2])
    product = await db.get_product(prod_id)
    if not product:
        return
    await db.move_product(prod_id, direction)
    await call.answer("Перемещено ✅")
    products = await db.list_products(product.category_id)
    await call.message.answer(
        "📦 Товары в категории:",
        reply_markup=admin_products_kb(product.category_id, products),
    )


@router.callback_query(F.data == "admin:nop")
async def cb_admin_nop(call: CallbackQuery) -> None:
    await call.answer()


# ---------- редактирование текстов ----------
async def _read_text_payload(message: Message, bot: Bot) -> str | None:
    """Принимает текст или текстовый файл и возвращает его содержимое."""
    if message.text:
        return message.text
    doc = message.document
    if not doc:
        return None
    name = (doc.file_name or "").lower()
    allowed = (".txt", ".md", ".html", ".htm")
    if not name.endswith(allowed):
        await message.answer(
            f"⚠️ Поддерживаются файлы {', '.join(allowed)}. Получен: {doc.file_name}"
        )
        return None
    if doc.file_size and doc.file_size > 200_000:
        await message.answer("⚠️ Файл слишком большой (>200 КБ).")
        return None
    file = await bot.get_file(doc.file_id)
    if not file.file_path:
        return None
    buffer = await bot.download_file(file.file_path)
    if buffer is None:
        return None
    raw = buffer.read()
    for encoding in ("utf-8", "utf-8-sig", "cp1251"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    await message.answer("⚠️ Не удалось прочитать файл (неизвестная кодировка).")
    return None


@router.callback_query(F.data == "admin:edit_rules")
async def cb_edit_rules(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    await call.answer()
    await state.set_state(AdminStates.edit_rules)
    await edit_or_send(
        bot,
        call.message,
        "📜 <b>Изменение правил</b>\n\n"
        "Отправьте <b>текст</b> новых правил (поддерживается HTML)\n"
        "или прикрепите <b>файл</b> .txt / .md / .html.",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.edit_rules, F.text | F.document)
async def msg_edit_rules(message: Message, state: FSMContext, db: Database, bot: Bot) -> None:
    payload = await _read_text_payload(message, bot)
    if payload is None:
        return
    await db.set_setting("rules_text", payload)
    await state.clear()
    await message.answer("✅ Правила обновлены.", reply_markup=admin_menu_kb())


@router.callback_query(F.data == "admin:edit_support")
async def cb_edit_support(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    await call.answer()
    await state.set_state(AdminStates.edit_support)
    await edit_or_send(
        bot,
        call.message,
        "💬 <b>Изменение текста поддержки</b>\n\n"
        "Отправьте <b>текст</b> или прикрепите <b>файл</b> .txt / .md / .html.",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.edit_support, F.text | F.document)
async def msg_edit_support(message: Message, state: FSMContext, db: Database, bot: Bot) -> None:
    payload = await _read_text_payload(message, bot)
    if payload is None:
        return
    await db.set_setting("support_text", payload)
    await state.clear()
    await message.answer("✅ Текст поддержки обновлён.", reply_markup=admin_menu_kb())


# ---------- баннеры ----------
@router.callback_query(F.data == "admin:banners")
async def cb_banners(call: CallbackQuery, cfg: Config, db: Database, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    values = {key: await db.get_setting(key, "") for key in BANNERS}
    text = (
        "🖼 <b>Баннеры меню</b>\n\n"
        "Каждое меню можно украсить картинкой сверху.\n"
        "🟢 — баннер задан, ⚪️ — пусто.\n\n"
        "Выберите раздел, чтобы загрузить или убрать фото."
    )
    await edit_or_send(bot, call.message, text, reply_markup=banners_kb(BANNERS, values))


@router.callback_query(F.data.startswith("admin:banner:"))
async def cb_banner_view(call: CallbackQuery, cfg: Config, db: Database, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    key = call.data.split(":", 2)[2]
    if key not in BANNERS:
        return
    title, desc = BANNERS[key]
    photo_id = await db.get_setting(key, "")
    text = f"<b>{title}</b>\n\n{desc}\n\nСтатус: " + ("🟢 баннер установлен" if photo_id else "⚪️ баннер не задан")
    await edit_or_send(
        bot, call.message, text, reply_markup=banner_kb(key, bool(photo_id)), photo_id=photo_id or None
    )


@router.callback_query(F.data.startswith("admin:banner_set:"))
async def cb_banner_set(call: CallbackQuery, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    key = call.data.split(":", 2)[2]
    if key not in BANNERS:
        return
    await state.set_state(AdminStates.upload_banner)
    await state.update_data(banner_key=key)
    await call.answer()
    title = BANNERS[key][0]
    await edit_or_send(
        bot,
        call.message,
        f"📤 Отправьте фото для баннера «{title}».\n"
        "Можно прикрепить картинку как обычное фото.",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.upload_banner, F.photo)
async def msg_banner_photo(message: Message, state: FSMContext, db: Database, bot: Bot) -> None:
    if not message.photo:
        return
    data = await state.get_data()
    key = data.get("banner_key")
    if not key:
        await state.clear()
        return
    await db.set_setting(key, message.photo[-1].file_id)
    await state.clear()
    title = BANNERS.get(key, (key, ""))[0]
    await message.answer_photo(
        message.photo[-1].file_id,
        caption=f"✅ Баннер «{title}» обновлён.",
        reply_markup=banner_kb(key, True),
    )


@router.callback_query(F.data.startswith("admin:banner_del:"))
async def cb_banner_del(call: CallbackQuery, cfg: Config, db: Database, bot: Bot) -> None:
    if not call.from_user or not call.message or not call.data or not _check_admin(call.from_user.id, cfg):
        return
    key = call.data.split(":", 2)[2]
    if key not in BANNERS:
        return
    await db.set_setting(key, "")
    await call.answer("Баннер удалён ✅")
    title, desc = BANNERS[key]
    text = f"<b>{title}</b>\n\n{desc}\n\nСтатус: ⚪️ баннер не задан"
    await edit_or_send(bot, call.message, text, reply_markup=banner_kb(key, False))


# ---------- рассылка ----------
@router.callback_query(F.data == "admin:broadcast")
async def cb_broadcast_start(call: CallbackQuery, cfg: Config, db: Database, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    await state.clear()
    await call.answer()
    total = await db.count_users()
    await state.set_state(AdminStates.broadcast_input)
    text = (
        f"📢 <b>Рассылка</b>\n\n"
        f"Получателей: <b>{total}</b>\n\n"
        "Отправьте сообщение, которое нужно разослать. Можно:\n"
        "• обычный текст (HTML поддерживается),\n"
        "• одно фото с подписью.\n\n"
        "После этого вы увидите превью и сможете подтвердить отправку."
    )
    await edit_or_send(bot, call.message, text, reply_markup=cancel_kb())


async def _show_broadcast_preview(message: Message, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    text = data.get("bc_text") or ""
    photo_id = data.get("bc_photo")
    total = await db.count_users()

    await message.answer(
        f"👀 <b>Превью</b>. Получателей: <b>{total}</b>.\n"
        "Если всё ок — нажмите «🚀 Отправить».",
        reply_markup=broadcast_preview_kb(),
    )
    if photo_id:
        await message.answer_photo(photo_id, caption=text or None)
    else:
        await message.answer(text or "<i>(пустое сообщение)</i>")


@router.message(AdminStates.broadcast_input, F.photo)
async def msg_broadcast_photo(message: Message, state: FSMContext, db: Database) -> None:
    if not message.photo:
        return
    caption = message.html_text if message.caption else ""
    await state.update_data(bc_photo=message.photo[-1].file_id, bc_text=caption)
    await state.set_state(AdminStates.broadcast_confirm)
    await _show_broadcast_preview(message, state, db)


@router.message(AdminStates.broadcast_input, F.text)
async def msg_broadcast_text(message: Message, state: FSMContext, db: Database) -> None:
    text = message.html_text or message.text or ""
    if not text.strip():
        await message.answer("Сообщение пустое. Отправьте текст или фото.")
        return
    await state.update_data(bc_photo=None, bc_text=text)
    await state.set_state(AdminStates.broadcast_confirm)
    await _show_broadcast_preview(message, state, db)


@router.callback_query(AdminStates.broadcast_confirm, F.data == "admin:bc_send")
async def cb_broadcast_send(call: CallbackQuery, db: Database, cfg: Config, state: FSMContext, bot: Bot) -> None:
    if not call.from_user or not call.message or not _check_admin(call.from_user.id, cfg):
        return
    data = await state.get_data()
    text = data.get("bc_text") or ""
    photo_id = data.get("bc_photo")
    await state.clear()
    await call.answer("Запускаю рассылку…")

    user_ids = await db.list_all_user_ids()
    progress_msg = await call.message.answer(
        f"🚀 <b>Рассылка запущена</b>\nПолучателей: <b>{len(user_ids)}</b>\nОтправлено: 0"
    )

    async def on_progress(result) -> None:  # noqa: ANN001
        try:
            await progress_msg.edit_text(
                f"🚀 <b>Рассылка идёт</b>\n"
                f"Всего: <b>{result.total}</b>\n"
                f"✅ Отправлено: <b>{result.sent}</b>\n"
                f"🚫 Заблокировали: <b>{result.blocked}</b>\n"
                f"⚠️ Ошибки: <b>{result.failed}</b>"
            )
        except Exception:  # noqa: BLE001
            pass

    result = await send_broadcast(
        bot, user_ids, text=text, photo_id=photo_id, progress=on_progress
    )
    summary = (
        "✅ <b>Рассылка завершена</b>\n\n"
        f"Всего: <b>{result.total}</b>\n"
        f"✅ Отправлено: <b>{result.sent}</b>\n"
        f"🚫 Заблокировали: <b>{result.blocked}</b>\n"
        f"⚠️ Ошибки: <b>{result.failed}</b>"
    )
    try:
        await progress_msg.edit_text(summary)
    except Exception:  # noqa: BLE001
        await call.message.answer(summary, reply_markup=admin_menu_kb())
    else:
        await call.message.answer("Готово.", reply_markup=admin_menu_kb())
