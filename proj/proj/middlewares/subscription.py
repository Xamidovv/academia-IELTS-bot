# middlewares/subscription.py
import logging
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
import config as cfg
from utils.i18n import t

logger = logging.getLogger(__name__)

SKIP_CBS = {"check_sub"}   # bu callback lar tekshirilmaydi


def _parse_channel(channel_id) -> str:
    cid = str(channel_id).strip()
    if "t.me/" in cid:
        return "@" + cid.split("t.me/")[-1].rstrip("/")
    if not cid.startswith("@") and not cid.lstrip("-").isdigit():
        return "@" + cid
    return cid


async def check_sub(bot, user_id: int, channel_id: str) -> bool:
    try:
        m = await bot.get_chat_member(chat_id=_parse_channel(channel_id), user_id=user_id)
        return m.status in ("member", "administrator", "creator")
    except TelegramForbiddenError:
        logger.error(f"Bot '{channel_id}' kanalga kirish huquqiga ega emas!")
        return True
    except TelegramBadRequest:
        return True
    except Exception as e:
        logger.error(f"check_sub xato: {e}")
        return True


class SubscriptionMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
                       event: TelegramObject, data: Dict[str, Any]) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        # Admin larni o'tkazib yuborish (int va str ham ishlaydi)
        admin_ids = [int(a) for a in cfg.ADMIN_IDS if str(a).lstrip("-").isdigit()]
        if user.id in admin_ids:
            return await handler(event, data)

        # Guruh/kanal ichidan kelgan callback larni o'tkazib yuborish
        if isinstance(event, CallbackQuery):
            chat = event.message.chat if event.message else None
            if chat and chat.type in ("group", "supergroup", "channel"):
                return await handler(event, data)

        # Obuna tekshirish callback larini o'tkazib yuborish
        if isinstance(event, CallbackQuery) and event.data in SKIP_CBS:
            return await handler(event, data)

        # Obunani tekshirish
        subscribed = await check_sub(data["bot"], user.id, cfg.CHANNEL_ID)
        if subscribed:
            return await handler(event, data)

        # Obuna qilmagan — xabar ko'rsat
        from keyboards.keyboards import sub_keyboard
        lang = "uz"
        try:
            from database.db import get_user_lang
            lang = await get_user_lang(user.id)
        except Exception:
            pass

        text   = t("subscribe_required", lang, channel=cfg.CHANNEL_ID)
        markup = sub_keyboard(cfg.CHANNEL_ID, lang)

        if isinstance(event, Message):
            await event.answer(text, reply_markup=markup, parse_mode="HTML")
        elif isinstance(event, CallbackQuery):
            await event.message.answer(text, reply_markup=markup, parse_mode="HTML")
            await event.answer()
