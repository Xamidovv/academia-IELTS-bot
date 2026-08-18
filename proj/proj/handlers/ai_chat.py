# handlers/ai_chat.py — "Academia AI" suhbat rejimi
#
# Qoidalar:
#  1) AI FAQAT "🤖 Academia AI" tugmasi bosilganda ishga tushadi.
#     Oddiy xabarlar, komandalar va boshqa holatlarda AI javob bermaydi.
#  2) Har bir foydalanuvchiga KUNIGA 3 ta so'rov — 24 soatda yangilanadi.
#  3) Har javob tagida qolgan limit ko'rsatiladi (masalan: 2/3 qoldi).

import logging

from aiogram import Router, F
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

import utils.gemini_ai as gemini_ai
from database.db import get_user, get_ai_usage, increment_ai_usage
from keyboards.keyboards import ai_chat_kb, main_menu
from states.states import AIChatStates
from utils.i18n import t

router = Router()
log = logging.getLogger(__name__)

# ── Xabarlar ──────────────────────────────────────────────────────────

INTRO_TEXT = {
    "uz": (
        "🤖 <b>Academia AI</b>\n\n"
        "Salom! Men Academia IELTS ning yordamchisiman 😊\n"
        "Markaz, kurslar, jadval va boshqa savollaringizni yozing.\n\n"
        "✍️ Savolingizni yozing."
    ),
    "ru": (
        "🤖 <b>Academia AI</b>\n\n"
        "Привет! Я помощник Academia IELTS 😊\n"
        "Пишите вопросы о центре, курсах и расписании.\n\n"
        "✍️ Напишите ваш вопрос."
    ),
    "en": (
        "🤖 <b>Academia AI</b>\n\n"
        "Hi! I'm the Academia IELTS assistant 😊\n"
        "Ask me about the center, courses, or schedule.\n\n"
        "✍️ Type your question."
    ),
}

UNAVAILABLE_TEXT = {
    "uz": "⚠️ AI hozircha mavjud emas. Iltimos, keyinroq urinib ko'ring.",
    "ru": "⚠️ ИИ временно недоступен. Попробуйте позже.",
    "en": "⚠️ AI is currently unavailable. Please try again later.",
}

THINKING_ERROR = {
    "uz": "😔 Hozir ko'p so'rov bor, biroz kuting va qayta yuboring.",
    "ru": "😔 Сейчас много запросов, подождите немного.",
    "en": "😔 Too many requests, please wait a moment.",
}

LIMIT_TEXT = {
    "uz": (
        "⛔️ Bugungi <b>3 ta AI so'rov limitingiz</b> tugadi.\n\n"
        "Ertaga (24 soatdan keyin) limit yangilanadi va yana 3 ta so'rov "
        "yuborish imkoniyatingiz bo'ladi. 🔄"
    ),
    "ru": (
        "⛔️ Ваш дневной лимит <b>3 запроса к ИИ</b> исчерпан.\n\n"
        "Лимит обновится завтра (через 24 часа). 🔄"
    ),
    "en": (
        "⛔️ Your daily <b>AI limit of 3 requests</b> is used up.\n\n"
        "The limit resets tomorrow (after 24 hours). 🔄"
    ),
}


async def _get_lang(user_id: int) -> str:
    user = await get_user(user_id)
    return (user.get("lang") if user else None) or "uz"


# ── AI chat boshlash ───────────────────────────────────────────────────

@router.callback_query(F.data == "ai_chat_start")
async def ai_chat_start(callback: CallbackQuery, state: FSMContext):
    lang = await _get_lang(callback.from_user.id)

    if not gemini_ai.is_available():
        await callback.answer()
        await callback.message.answer(
            UNAVAILABLE_TEXT.get(lang, UNAVAILABLE_TEXT["uz"]),
            parse_mode="HTML",
        )
        return

    # Limit tekshiruvi
    usage = await get_ai_usage(callback.from_user.id)
    if usage["remaining"] <= 0:
        await callback.answer()
        await callback.message.answer(
            LIMIT_TEXT.get(lang, LIMIT_TEXT["uz"]),
            parse_mode="HTML",
        )
        return

    await state.set_state(AIChatStates.chatting)
    await state.update_data(ai_history=[], ai_lang=lang)

    remaining = usage["remaining"]
    limit_note = {
        "uz": f"\n\n<i>💬 Bugun {remaining}/{usage['limit']} ta so'rov qoldi.</i>",
        "ru": f"\n\n<i>💬 Сегодня осталось {remaining}/{usage['limit']} запросов.</i>",
        "en": f"\n\n<i>💬 {remaining}/{usage['limit']} requests left today.</i>",
    }

    await callback.message.answer(
        INTRO_TEXT.get(lang, INTRO_TEXT["uz"]) + limit_note.get(lang, ""),
        reply_markup=ai_chat_kb(lang),
        parse_mode="HTML",
    )
    await callback.answer()


# ── Suhbatni tugatish ─────────────────────────────────────────────────

@router.callback_query(AIChatStates.chatting, F.data == "ai_chat_exit")
async def ai_chat_exit(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    lang = data.get("ai_lang", "uz")
    await state.clear()

    try:
        await callback.message.delete()
    except Exception:
        pass

    await callback.bot.send_message(
        chat_id=callback.message.chat.id,
        text=t("main_menu_title", lang),
        reply_markup=main_menu(lang),
        parse_mode="HTML",
    )
    await callback.answer()


# ── Suhbat — xabar qabul qilish ──────────────────────────────────────

@router.message(AIChatStates.chatting, F.text)
async def ai_chat_message(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("ai_lang", "uz")
    history = data.get("ai_history", [])

    # Limit tekshiruvi
    usage = await get_ai_usage(message.from_user.id)
    if usage["remaining"] <= 0:
        await state.clear()
        await message.answer(
            LIMIT_TEXT.get(lang, LIMIT_TEXT["uz"]),
            reply_markup=main_menu(lang),
            parse_mode="HTML",
        )
        return

    await message.bot.send_chat_action(message.chat.id, "typing")
    reply = await gemini_ai.chat_reply(lang, history, message.text)

    if not reply:
        await message.answer(
            THINKING_ERROR.get(lang, THINKING_ERROR["uz"]),
            reply_markup=ai_chat_kb(lang),
            parse_mode="HTML",
        )
        return

    # Limitni yangilash
    remaining = await increment_ai_usage(message.from_user.id)
    limit_total = usage["limit"]

    history.append({"role": "user", "text": message.text})
    history.append({"role": "model", "text": reply})
    await state.update_data(ai_history=history[-16:])

    # Limit ko'rsatkichi javob tagida
    limit_footer = {
        "uz": f"\n\n<i>💬 {remaining}/{limit_total} so'rov qoldi.</i>",
        "ru": f"\n\n<i>💬 Осталось {remaining}/{limit_total} запросов.</i>",
        "en": f"\n\n<i>💬 {remaining}/{limit_total} requests left.</i>",
    }

    # Limit tugasa — AI tugmasini olib tashlaymiz, bosh menyuga qaytaramiz
    if remaining <= 0:
        exhausted = {
            "uz": "\n\n⛔️ <i>Bugungi limitingiz tugadi. Ertaga yana so'rashingiz mumkin!</i>",
            "ru": "\n\n⛔️ <i>Дневной лимит исчерпан. Завтра снова доступно!</i>",
            "en": "\n\n⛔️ <i>Daily limit reached. Come back tomorrow!</i>",
        }
        await state.clear()
        await message.answer(
            reply + exhausted.get(lang, ""),
            reply_markup=main_menu(lang),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            reply + limit_footer.get(lang, ""),
            reply_markup=ai_chat_kb(lang),
            parse_mode="HTML",
        )
