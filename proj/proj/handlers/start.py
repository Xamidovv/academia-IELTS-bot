# handlers/start.py
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config as cfg
from database.db import user_exists, add_user, get_user, get_user_lang
from keyboards.keyboards import (
    main_menu, phone_keyboard, sub_keyboard, info_kb, contact_kb,
)
from middlewares.subscription import check_sub
from states.states import RegStates
from utils.i18n import t
from utils.news_data import get_news_block

router = Router()
log = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# Yordamchi: ro'yxatdan o'tish uchun til tanlash klaviaturasi
# (reg_lang: prefix — lang: dan farqli, faqat reg jarayonida ishlaydi)
# ─────────────────────────────────────────────

def reg_lang_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="🇺🇿 O'zbek",   callback_data="reg_lang:uz")
    builder.button(text="🇷🇺 Русский",  callback_data="reg_lang:ru")
    builder.button(text="🇬🇧 English",  callback_data="reg_lang:en")
    builder.adjust(3)
    return builder.as_markup()


async def send_main_menu(chat_id: int, bot, lang: str, name: str):
    await bot.send_message(
        chat_id=chat_id,
        text=t("welcome_back", lang, name=name),
        reply_markup=main_menu(lang),
        parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# /start
# ─────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    uid = message.from_user.id

    # Referral
    referrer_id = None
    parts = message.text.split(maxsplit=1)
    if len(parts) > 1 and parts[1].startswith("ref_"):
        code = parts[1][4:]
        from handlers.referral import process_referral
        referrer_id = await process_referral(uid, code)
    if referrer_id:
        await state.update_data(referrer_id=referrer_id)

    # Ro'yxatdan o'tganmi?
    if await user_exists(uid):
        user = await get_user(uid)
        lang = user.get("lang") or "uz"
        name = f"{user['first_name']} {user['last_name']}"
        await message.answer(
            t("welcome_back", lang, name=name),
            reply_markup=main_menu(lang),
            parse_mode="HTML",
        )
        return

    # Obunani tekshirish
    ok = await check_sub(message.bot, uid, cfg.CHANNEL_ID)
    if not ok:
        await message.answer(
            t("subscribe_required", "uz", channel=cfg.CHANNEL_ID),
            reply_markup=sub_keyboard(cfg.CHANNEL_ID, "uz"),
            parse_mode="HTML",
        )
        return

    # Til tanlash — ro'yxatdan o'tishning 1-bosqichi
    await state.set_state(RegStates.lang)
    await message.answer(
        t("lang_choose", "uz"),
        reply_markup=reg_lang_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "check_sub")
async def check_sub_cb(callback: CallbackQuery, state: FSMContext):
    uid  = callback.from_user.id
    lang = await get_user_lang(uid)
    ok   = await check_sub(callback.bot, uid, cfg.CHANNEL_ID)

    if not ok:
        await callback.answer(t("subscribe_fail", lang), show_alert=True)
        return

    await callback.message.delete()

    if await user_exists(uid):
        user = await get_user(uid)
        lang = user.get("lang") or "uz"
        name = f"{user['first_name']} {user['last_name']}"
        await callback.bot.send_message(
            chat_id=uid,
            text=t("welcome_back", lang, name=name),
            reply_markup=main_menu(lang),
            parse_mode="HTML",
        )
    else:
        await state.set_state(RegStates.lang)
        await callback.bot.send_message(
            chat_id=uid,
            text=t("lang_choose", "uz"),
            reply_markup=reg_lang_kb(),
            parse_mode="HTML",
        )
    await callback.answer()


# ─────────────────────────────────────────────
# Ro'yxatdan o'tish — bosqich 1: til tanlash
# "reg_lang:" — faqat shu state da ishlaydi, "lang:" bilan aralashmasin
# ─────────────────────────────────────────────

@router.callback_query(RegStates.lang, F.data.startswith("reg_lang:"))
async def reg_lang_chosen(callback: CallbackQuery, state: FSMContext):
    lang = callback.data.split(":")[1]
    if lang not in ("uz", "ru", "en"):
        await callback.answer("❌ Noto'g'ri til!")
        return

    await state.update_data(chosen_lang=lang)
    await state.set_state(RegStates.first_name)

    try:
        await callback.message.delete()
    except Exception:
        pass

    await callback.bot.send_message(
        chat_id=callback.message.chat.id,
        text=t("reg_start", lang),
        parse_mode="HTML",
        reply_markup=ReplyKeyboardRemove(),
    )
    await callback.answer()


# ─────────────────────────────────────────────
# Ro'yxatdan o'tish FSM
# ─────────────────────────────────────────────

@router.message(RegStates.first_name)
async def reg_first(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("chosen_lang", "uz")
    txt = (message.text or "").strip()
    if len(txt) < 2:
        await message.answer(t("name_short", lang), parse_mode="HTML")
        return
    await state.update_data(first=txt)
    await state.set_state(RegStates.last_name)
    await message.answer(t("reg_ask_last", lang, name=txt), parse_mode="HTML")


@router.message(RegStates.last_name)
async def reg_last(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("chosen_lang", "uz")
    txt = (message.text or "").strip()
    if len(txt) < 2:
        await message.answer(t("name_short", lang), parse_mode="HTML")
        return
    await state.update_data(last=txt)
    await state.set_state(RegStates.phone)
    await message.answer(
        t("reg_ask_phone", lang, name=txt),
        parse_mode="HTML",
        reply_markup=phone_keyboard(lang),
    )


@router.message(RegStates.phone, F.contact)
async def reg_phone(message: Message, state: FSMContext):
    contact = message.contact
    data = await state.get_data()
    lang = data.get("chosen_lang", "uz")

    if contact.user_id != message.from_user.id:
        await message.answer(t("own_contact_only", lang), parse_mode="HTML")
        return

    phone = contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone

    uid = message.from_user.id

    await add_user(
        user_id=uid,
        username=message.from_user.username or "",
        first_name=data["first"],
        last_name=data["last"],
        phone=phone,
        lang=lang,
    )

    # Referral — foydalanuvchi ro'yxatdan o'tdi, lekin bonus HALI berilmaydi.
    # Bonus faqat kursga yozilish so'rovi admin guruhiga borganidan keyin beriladi.
    # referrer_id ni DB ga pending holda saqlaymiz.
    referrer_id = data.get("referrer_id")
    if referrer_id:
        async with __import__('aiosqlite').connect(cfg.DB_PATH) as _db:
            await _db.execute(
                "UPDATE users SET referral_pending=? WHERE user_id=?",
                (referrer_id, uid))
            await _db.commit()

    await state.clear()
    log.info(f"✅ Yangi user: {uid} {data['first']} {data['last']} | til: {lang}")

    # Guruhga yangi foydalanuvchi haqida xabar
    try:
        uname = f"@{message.from_user.username}" if message.from_user.username else "Yo'q"
        ref_note = ""
        referrer_id = data.get("referrer_id")
        if referrer_id:
            ref_user = await get_user(referrer_id)
            if ref_user:
                ref_name = f"{ref_user['first_name']} {ref_user['last_name']}".strip()
                ref_note = f"\n🔗 Referral orqali: <b>{ref_name}</b> (<code>{referrer_id}</code>)"
        new_user_txt = (
            "👤 <b>Yangi foydalanuvchi ro'yxatdan o'tdi!</b>\n"
            f"📅 {__import__('datetime').datetime.now().strftime('%d.%m.%Y  %H:%M')}\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"👤 <b>{data['first']} {data['last']}</b>\n"
            f"📱 {phone}\n"
            f"💬 {uname}\n"
            f"🌐 Til: {lang.upper()}\n"
            f"🆔 <code>{uid}</code>"
            f"{ref_note}"
        )
        await message.bot.send_message(
            chat_id=cfg.ADMIN_GROUP_ID,
            text=new_user_txt,
            parse_mode="HTML",
            message_thread_id=cfg.TOPIC_NEW_USER,
        )
    except Exception as e:
        log.error(f"Guruhga yangi user xabari xato: {e}")

    await message.answer(
        t("reg_done", lang, first=data["first"], last=data["last"], phone=phone),
        parse_mode="HTML",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer(
        t("main_menu_title", lang),
        reply_markup=main_menu(lang),
        parse_mode="HTML",
    )

    # AI tanishtiruv xabari — statik, tez, Gemini chaqirmasdan
    _AI_INTRO = {
        "uz": (
            "🤖 <b>Academia AI</b> — men sizning shaxsiy yordamchingizman!\n\n"
            "Markaz haqida istalgan savolingizni menga bering:\n"
            "📘 Qaysi daraja siz uchun mos?\n"
            "📅 Dars jadvali qanday?\n"
            "🏆 O'quvchilarimiz qanday natijalarga erishgan?\n"
            "📍 Markaz manzili qayerda?\n\n"
            "Shunchaki yozib qo'ying — men javob beraman 😊"
        ),
        "ru": (
            "🤖 <b>Academia AI</b> — я ваш личный помощник!\n\n"
            "Задайте мне любой вопрос о центре:\n"
            "📘 Какой уровень подходит вам?\n"
            "📅 Какое расписание занятий?\n"
            "🏆 Каких результатов достигли наши ученики?\n"
            "📍 Где находится центр?\n\n"
            "Просто напишите — я отвечу 😊"
        ),
        "en": (
            "🤖 <b>Academia AI</b> — I'm your personal assistant!\n\n"
            "Ask me anything about the center:\n"
            "📘 Which level is right for you?\n"
            "📅 What's the class schedule?\n"
            "🏆 What results have our students achieved?\n"
            "📍 Where is the center located?\n\n"
            "Just type your question — I'll answer 😊"
        ),
    }
    await message.answer(
        _AI_INTRO.get(lang, _AI_INTRO["uz"]),
        parse_mode="HTML",
    )


@router.message(RegStates.phone)
async def reg_phone_wrong(message: Message, state: FSMContext):
    data = await state.get_data()
    lang = data.get("chosen_lang", "uz")
    await message.answer(t("phone_wrong", lang), parse_mode="HTML",
                         reply_markup=phone_keyboard(lang))


# ─────────────────────────────────────────────
# Bosh menyuga qaytish
# ─────────────────────────────────────────────

@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()

    for key in ("gif_msg_id", "info_msg_id"):
        mid = data.get(key)
        if mid:
            try:
                await callback.bot.delete_message(callback.message.chat.id, mid)
            except Exception:
                pass
    await state.clear()

    try:
        await callback.message.delete()
    except Exception:
        pass

    user = await get_user(callback.from_user.id)
    lang = user.get("lang") or "uz" if user else "uz"
    name = f"{user['first_name']} {user['last_name']}" if user else "Foydalanuvchi"

    await callback.bot.send_message(
        chat_id=callback.message.chat.id,
        text=t("welcome_back", lang, name=name),
        reply_markup=main_menu(lang),
        parse_mode="HTML",
    )
    await callback.answer()


# ─────────────────────────────────────────────
# Info bo'limi
# ─────────────────────────────────────────────

async def get_info_text(lang: str = "uz") -> str:
    """Markaz haqidagi ma'lumot matnini (yangiliklar bilan birga) tayyorlaydi."""
    news_block = await get_news_block(lang)
    news_part = f"{news_block}\n\n" if news_block else ""

    texts = {
        "uz": (
            "ℹ️ <b>Academia IELTS haqida</b>\n\n"
            "🎓 <b>Academia IELTS</b> — Denaudagi zamonaviy xususiy ingliz tili "
            "va IELTS o'quv markazi.\n\n"
            "📚 <b>Darajalar:</b>\n"
            "• Beginner → Elementary → Pre-Intermediate → Intermediate\n"
            "• Upper-Intermediate → CEFR → Pre-IELTS → IELTS Foundation\n\n"
            "🏆 Yuqori malakali o'qituvchilar\n"
            "📜 Xalqaro IELTS sertifikatiga tayyorgarlik\n"
            "✅ Bepul sinov darsi\n\n"
            f"{news_part}"
            f"📍 <b>Manzil:</b> {cfg.CENTER_ADDRESS}\n"
            f"📞 <b>Telefon:</b> {cfg.CENTER_PHONE}"
        ),
        "ru": (
            "ℹ️ <b>Об Academia IELTS</b>\n\n"
            "🎓 <b>Academia IELTS</b> — современный частный центр английского "
            "языка и подготовки к IELTS в Денау.\n\n"
            "📚 <b>Уровни:</b>\n"
            "• Beginner → Elementary → Pre-Intermediate → Intermediate\n"
            "• Upper-Intermediate → CEFR → Pre-IELTS → IELTS Foundation\n\n"
            "🏆 Высококвалифицированные преподаватели\n"
            "📜 Подготовка к международному сертификату IELTS\n"
            "✅ Бесплатный пробный урок\n\n"
            f"{news_part}"
            f"📍 <b>Адрес:</b> {cfg.CENTER_ADDRESS}\n"
            f"📞 <b>Телефон:</b> {cfg.CENTER_PHONE}"
        ),
        "en": (
            "ℹ️ <b>About Academia IELTS</b>\n\n"
            "🎓 <b>Academia IELTS</b> — modern private English language and "
            "IELTS preparation center in Denau.\n\n"
            "📚 <b>Levels:</b>\n"
            "• Beginner → Elementary → Pre-Intermediate → Intermediate\n"
            "• Upper-Intermediate → CEFR → Pre-IELTS → IELTS Foundation\n\n"
            "🏆 Highly qualified teachers\n"
            "📜 International IELTS certificate preparation\n"
            "✅ Free trial lesson\n\n"
            f"{news_part}"
            f"📍 <b>Address:</b> {cfg.CENTER_ADDRESS}\n"
            f"📞 <b>Phone:</b> {cfg.CENTER_PHONE}"
        ),
    }
    return texts.get(lang, texts["uz"])


@router.callback_query(F.data == "menu_info")
async def menu_info(callback: CallbackQuery, state: FSMContext):
    user = await get_user(callback.from_user.id)
    lang = user.get("lang") or "uz" if user else "uz"
    data = await state.get_data()

    old = data.get("info_msg_id")
    if old:
        try:
            await callback.bot.delete_message(callback.message.chat.id, old)
        except Exception:
            pass

    try:
        await callback.message.delete()
    except Exception:
        pass

    caption = await get_info_text(lang)
    markup  = info_kb(lang)

    sent = await callback.bot.send_message(
        chat_id=callback.message.chat.id,
        text=caption,
        reply_markup=markup,
        parse_mode="HTML",
    )

    if sent:
        await state.update_data(info_msg_id=sent.message_id)
    await callback.answer()


# ─────────────────────────────────────────────
# Bog'lanish bo'limi
# ─────────────────────────────────────────────

CONTACT_TEXT = {
    "uz": (f"📞 <b>Bog'lanish</b>\n\n🏫 <b>{cfg.CENTER_NAME}</b>\n\n"
           f"📱 {cfg.CENTER_PHONE}\n📢 Telegram: @academiaieltsdenau\n"
           f"📸 Instagram: www.instagram.com/academia_ielts/\n👤 Admin: {cfg.CENTER_ADMIN}\n\n"
           "💬 Savol va murojaat uchun biz bilan bog'laning!"),
    "ru": (f"📞 <b>Контакты</b>\n\n🏫 <b>{cfg.CENTER_NAME}</b>\n\n"
           f"📱 {cfg.CENTER_PHONE}\n📢 Telegram: @academiaieltsdenau\n"
           f"📸 Instagram: www.instagram.com/academia_ielts/\n👤 Админ: {cfg.CENTER_ADMIN}\n\n"
           "💬 Свяжитесь с нами по любым вопросам!"),
    "en": (f"📞 <b>Contact Us</b>\n\n🏫 <b>{cfg.CENTER_NAME}</b>\n\n"
           f"📱 {cfg.CENTER_PHONE}\n📢 Telegram: @academiaieltsdenau\n"
           f"📸 Instagram: www.instagram.com/academia_ielts/\n👤 Admin: {cfg.CENTER_ADMIN}\n\n"
           "💬 Feel free to reach out to us!"),
}


@router.callback_query(F.data == "menu_contact")
async def menu_contact(callback: CallbackQuery):
    user = await get_user(callback.from_user.id)
    lang = user.get("lang") or "uz" if user else "uz"
    await callback.message.edit_text(
        CONTACT_TEXT.get(lang, CONTACT_TEXT["uz"]),
        reply_markup=contact_kb(lang),
        parse_mode="HTML",
    )
    await callback.answer()
