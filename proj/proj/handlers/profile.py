# handlers/profile.py
import logging
from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from database.db import (
    get_user, get_user_lang, get_or_create_referral_code,
    get_referral_stats, update_user_name, update_user_phone,
)
from keyboards.keyboards import profile_kb, cancel_kb, phone_keyboard
from states.states import ProfileStates
from utils.i18n import t
import config as cfg

router = Router()
log = logging.getLogger(__name__)


async def _show_profile(uid: int, target, edit: bool = False):
    """Profil xabarini ko'rsatadi."""
    user  = await get_user(uid)
    if not user:
        not_found = {"uz": "⚠️ Profil topilmadi. /start ni bosing.",
                     "ru": "⚠️ Профиль не найден. Нажмите /start.",
                     "en": "⚠️ Profile not found. Press /start."}
        txt = not_found["uz"]  # ro'yxatdan o'tmagan — til preferensiyasi noma'lum
        if edit:
            await target.edit_text(txt)
        else:
            await target.answer(txt)
        return

    lang  = user.get("lang") or "uz"
    code  = await get_or_create_referral_code(uid)
    stats = await get_referral_stats(uid)
    link  = f"https://t.me/{cfg.BOT_USERNAME}?start=ref_{code}"
    bal   = f"{stats['current_balance']:,}".replace(",", " ")

    reg = ""
    if user.get("created_at"):
        try:
            dt  = datetime.strptime(str(user["created_at"])[:10], "%Y-%m-%d")
            reg = dt.strftime("%d.%m.%Y")
        except Exception:
            reg = str(user["created_at"])[:10]

    uname = f"@{user['username']}" if user.get("username") else "—"

    if lang == "ru":
        txt = (f"👤 <b>Мой профиль</b>\n"
               "━━━━━━━━━━━━━━━━━━━━\n"
               f"📋 <b>Имя:</b> {user['first_name']} {user['last_name']}\n"
               f"💬 <b>Telegram:</b> {uname}\n"
               f"📱 <b>Телефон:</b> {user['phone']}\n"
               f"📅 <b>Дата регистрации:</b> {reg}\n"
               "━━━━━━━━━━━━━━━━━━━━\n"
               f"🎁 Приглашено: <b>{stats['invited_count']} чел.</b>\n"
               f"💰 Баланс бонусов: <b>{bal} сум</b>\n\n"
               f"🔗 Ваша ссылка:\n<code>{link}</code>")
    elif lang == "en":
        txt = (f"👤 <b>My Profile</b>\n"
               "━━━━━━━━━━━━━━━━━━━━\n"
               f"📋 <b>Name:</b> {user['first_name']} {user['last_name']}\n"
               f"💬 <b>Telegram:</b> {uname}\n"
               f"📱 <b>Phone:</b> {user['phone']}\n"
               f"📅 <b>Registration date:</b> {reg}\n"
               "━━━━━━━━━━━━━━━━━━━━\n"
               f"🎁 Invited: <b>{stats['invited_count']} people</b>\n"
               f"💰 Bonus balance: <b>{bal} UZS</b>\n\n"
               f"🔗 Your link:\n<code>{link}</code>")
    else:
        txt = (f"👤 <b>Shaxsiy kabinet</b>\n"
               "━━━━━━━━━━━━━━━━━━━━\n"
               f"📋 <b>Ism:</b> {user['first_name']} {user['last_name']}\n"
               f"💬 <b>Telegram:</b> {uname}\n"
               f"📱 <b>Telefon:</b> {user['phone']}\n"
               f"📅 <b>Ro'yxat sanasi:</b> {reg}\n"
               "━━━━━━━━━━━━━━━━━━━━\n"
               f"🎁 Taklif qilganlar: <b>{stats['invited_count']} kishi</b>\n"
               f"💰 Bonus balansi: <b>{bal} so'm</b>\n\n"
               f"🔗 Havolangiz:\n<code>{link}</code>")

    markup = profile_kb(link, lang)
    if edit:
        await target.edit_text(txt, reply_markup=markup, parse_mode="HTML")
    else:
        await target.answer(txt, reply_markup=markup, parse_mode="HTML")


@router.message(Command("profile"))
async def cmd_profil(message: Message, state: FSMContext):
    await state.clear()
    await _show_profile(message.from_user.id, message)


@router.callback_query(F.data == "menu_profile")
async def menu_profile(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await _show_profile(callback.from_user.id, callback.message, edit=True)
    await callback.answer()


# ─────────────────────────────────────────────
# Ism tahrirlash
# ─────────────────────────────────────────────

@router.callback_query(F.data == "edit_name")
async def edit_name_start(callback: CallbackQuery, state: FSMContext):
    lang = await get_user_lang(callback.from_user.id)
    await state.set_state(ProfileStates.edit_first)
    await callback.message.edit_text(
        t("edit_name_ask", lang),
        reply_markup=cancel_kb("cancel_to_profile", lang),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(ProfileStates.edit_first)
async def edit_first(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    txt  = (message.text or "").strip()
    if len(txt) < 2:
        await message.answer(t("name_short", lang), parse_mode="HTML")
        return
    await state.update_data(ef=txt)
    await state.set_state(ProfileStates.edit_last)
    await message.answer(t("edit_last_ask", lang, name=txt),
                         reply_markup=cancel_kb("cancel_to_profile", lang),
                         parse_mode="HTML")


@router.message(ProfileStates.edit_last)
async def edit_last(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    txt  = (message.text or "").strip()
    if len(txt) < 2:
        await message.answer(t("name_short", lang), parse_mode="HTML")
        return
    data = await state.get_data()
    await update_user_name(message.from_user.id, data["ef"], txt)
    await state.clear()
    await message.answer(t("edit_name_done", lang, first=data["ef"], last=txt),
                         parse_mode="HTML")
    await _show_profile(message.from_user.id, message)


# ─────────────────────────────────────────────
# Telefon tahrirlash
# ─────────────────────────────────────────────

@router.callback_query(F.data == "edit_phone")
async def edit_phone_start(callback: CallbackQuery, state: FSMContext):
    lang = await get_user_lang(callback.from_user.id)
    await state.set_state(ProfileStates.edit_phone)
    await callback.message.edit_text(
        t("edit_phone_ask", lang),
        reply_markup=cancel_kb("cancel_to_profile", lang),
        parse_mode="HTML",
    )
    await callback.bot.send_message(
        chat_id=callback.message.chat.id,
        text="👇",
        reply_markup=phone_keyboard(lang),
    )
    await callback.answer()


@router.message(ProfileStates.edit_phone, F.contact)
async def edit_phone_contact(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    if message.contact.user_id != message.from_user.id:
        await message.answer(t("own_contact_only", lang), parse_mode="HTML")
        return
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone
    await update_user_phone(message.from_user.id, phone)
    await state.clear()
    await message.answer(
        t("edit_phone_done", lang, phone=phone),
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML",
    )
    await _show_profile(message.from_user.id, message)


@router.message(ProfileStates.edit_phone)
async def edit_phone_wrong(message: Message):
    lang = await get_user_lang(message.from_user.id)
    await message.answer(t("phone_wrong", lang), parse_mode="HTML",
                         reply_markup=phone_keyboard(lang))


@router.callback_query(F.data == "cancel_to_profile")
async def cancel_to_profile(callback: CallbackQuery, state: FSMContext):
    """Tahrirlashdan bekor qilganda profilga qaytish."""
    await state.clear()
    await _show_profile(callback.from_user.id, callback.message, edit=True)
    await callback.answer()
