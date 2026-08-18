# handlers/lang_help.py
import logging
from datetime import datetime, timezone, timedelta
from aiogram import Router, F
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

import config as cfg
from database.db import get_user, get_user_lang, set_user_lang
from keyboards.keyboards import main_menu, lang_kb, cancel_kb
from states.states import HelpStates
from utils.i18n import t, LANG_NAMES

router = Router()
log = logging.getLogger(__name__)
TZ = timezone(timedelta(hours=5))


# ─────────────────────────────────────────────
# /til — Til tanlash
# ─────────────────────────────────────────────

@router.message(Command("til"))
@router.message(Command("lang"))
async def cmd_til(message: Message):
    """Til tanlash menyusini ko'rsatadi. /til yoki /lang bilan chaqiriladi."""
    lang = await get_user_lang(message.from_user.id)
    await message.answer(t("lang_choose", lang), reply_markup=lang_kb(), parse_mode="HTML")


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(callback: CallbackQuery):
    lang = callback.data.split(":")[1]
    if lang not in ("uz", "ru", "en"):
        await callback.answer("❌ Noto'g'ri til!")
        return
    await set_user_lang(callback.from_user.id, lang)

    user = await get_user(callback.from_user.id)
    name = f"{user['first_name']} {user['last_name']}" if user else "Foydalanuvchi"

    try:
        await callback.message.delete()
    except Exception:
        pass

    await callback.bot.send_message(
        chat_id=callback.message.chat.id,
        text=t("lang_set", lang) + "\n\n" + t("welcome_back", lang, name=name),
        reply_markup=main_menu(lang),
        parse_mode="HTML",
    )
    await callback.answer(t("lang_set", lang))


# ─────────────────────────────────────────────
# /help — Savol yuborish
# ─────────────────────────────────────────────

@router.message(Command("help"))
async def cmd_help(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    await state.set_state(HelpStates.question)
    await message.answer(
        t("help_ask", lang),
        reply_markup=cancel_kb("back_main", lang),
        parse_mode="HTML",
    )


@router.message(HelpStates.question)
async def help_question(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    q    = (message.text or "").strip()

    if len(q) < 15:
        await message.answer(t("help_short", lang, n=len(q)), parse_mode="HTML")
        return

    user  = await get_user(message.from_user.id)
    if not user:
        await state.clear()
        return

    full  = f"{user['first_name']} {user['last_name']}"
    uname = f"@{user['username']}" if user.get("username") else "Yo'q"
    uid   = message.from_user.id
    now   = datetime.now(TZ)

    admin_txt = (
        "🆘 <b>Yangi savol!</b>\n"
        f"📅 {now.strftime('%d.%m.%Y')}  🕐 {now.strftime('%H:%M')}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>{full}</b>\n"
        f"📱 {user['phone']}\n"
        f"💬 {uname}\n"
        f"🆔 <code>{uid}</code>\n"
        f"🌐 Til: {LANG_NAMES.get(lang, lang)}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>Savol:</b>\n{q}"
    )

    confirm_kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlandi",   callback_data=f"hlp_ok:{uid}"),
        InlineKeyboardButton(text="❌ Tasdiqlanmadi", callback_data=f"hlp_no:{uid}"),
    ]])

    try:
        await message.bot.send_message(
            chat_id=cfg.ADMIN_GROUP_ID,
            text=admin_txt,
            reply_markup=confirm_kb,
            parse_mode="HTML",
            message_thread_id=cfg.TOPIC_HELP,
        )
        log.info(f"🆘 Savol: {full} | {q[:40]}")
    except Exception as e:
        log.error(f"Help admin xabari xato (ADMIN_GROUP_ID={cfg.ADMIN_GROUP_ID}): {e}")

    await state.clear()
    await message.answer(t("help_sent", lang), parse_mode="HTML")


# ─────────────────────────────────────────────
# Admin — help tasdiqlash / rad
# ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("hlp_ok:"))
async def hlp_ok(callback: CallbackQuery):
    user = callback.from_user
    who  = f"@{user.username}" if user.username else (
           f"{user.first_name or ''} {user.last_name or ''}".strip() or str(user.id))
    old  = callback.message.text or ""
    if "tasdiqladi" in old or "tasdiqlamadi" in old:
        await callback.answer("⚠️ Allaqachon ko'rib chiqilgan!", show_alert=True)
        return

    try:
        uid = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("❌ ID xato!", show_alert=True)
        return

    new = old + f"\n\n✅ <b>{who}</b> tasdiqladi"
    try:
        await callback.message.edit_text(new, parse_mode="HTML", reply_markup=None)
    except Exception:
        pass

    # Foydalanuvchiga xabar
    try:
        from database.db import get_user
        db_user = await get_user(uid)
        full = f"{db_user['first_name']} {db_user['last_name']}" if db_user else "Foydalanuvchi"
        ulang = await get_user_lang(uid)
        msg = t("notify_hlp_ok", ulang, full=full)
        await callback.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"hlp_ok user xabar xato: {e}")

    await callback.answer("✅ Tasdiqlandi!")


@router.callback_query(F.data.startswith("hlp_no:"))
async def hlp_no(callback: CallbackQuery):
    user = callback.from_user
    who  = f"@{user.username}" if user.username else (
           f"{user.first_name or ''} {user.last_name or ''}".strip() or str(user.id))
    old  = callback.message.text or ""
    if "tasdiqladi" in old or "tasdiqlanmadi" in old:
        await callback.answer("⚠️ Allaqachon ko'rib chiqilgan!", show_alert=True)
        return

    try:
        uid = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("❌ ID xato!", show_alert=True)
        return

    new = old + f"\n\n❌ <b>{who}</b> tasdiqlamadi"
    try:
        await callback.message.edit_text(new, parse_mode="HTML", reply_markup=None)
    except Exception:
        pass

    # Foydalanuvchiga xabar
    try:
        from database.db import get_user
        db_user = await get_user(uid)
        full = f"{db_user['first_name']} {db_user['last_name']}" if db_user else "Foydalanuvchi"
        ulang = await get_user_lang(uid)
        msg = t("notify_hlp_no", ulang, full=full)
        await callback.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"hlp_no user xabar xato: {e}")

    await callback.answer("❌ Tasdiqlanmadi!")
