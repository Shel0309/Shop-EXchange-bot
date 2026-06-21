"""Утилиты для отправки/редактирования сообщений с медиа."""
from __future__ import annotations

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)


async def edit_or_send(
    bot: Bot,
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    photo_id: str | None = None,
) -> None:
    """Универсальное обновление сообщения с возможным наличием фото."""
    chat_id = message.chat.id
    msg_id = message.message_id
    has_photo = bool(message.photo)

    try:
        if photo_id and has_photo:
            await bot.edit_message_media(
                chat_id=chat_id,
                message_id=msg_id,
                media=InputMediaPhoto(media=photo_id, caption=text, parse_mode="HTML"),
                reply_markup=reply_markup,
            )
            return
        if photo_id and not has_photo:
            await bot.delete_message(chat_id, msg_id)
            await bot.send_photo(
                chat_id, photo=photo_id, caption=text, parse_mode="HTML", reply_markup=reply_markup
            )
            return
        if not photo_id and has_photo:
            await bot.delete_message(chat_id, msg_id)
            await bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=reply_markup)
            return
        await bot.edit_message_text(
            text,
            chat_id=chat_id,
            message_id=msg_id,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except TelegramBadRequest:
        # Фоллбек: просто отправляем новое сообщение
        if photo_id:
            await bot.send_photo(
                chat_id, photo=photo_id, caption=text, parse_mode="HTML", reply_markup=reply_markup
            )
        else:
            await bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=reply_markup)
