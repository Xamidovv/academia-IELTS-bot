# handlers/courses.py
import logging
from datetime import datetime, timezone, timedelta
from aiogram import Router, F
from aiogram.types import (
    CallbackQuery, Message,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from aiogram.fsm.context import FSMContext

import config as cfg
from database.db import get_courses_by_category, get_course_by_id, get_user, get_user_lang
from keyboards.keyboards import subcourses_kb, course_detail_kb, lid_confirm_kb
from states.states import EnrollStates
from utils.i18n import t, LANG_NAMES

router = Router()
log = logging.getLogger(__name__)
TZ = timezone(timedelta(hours=5))


async def _edit_or_send(callback: CallbackQuery, text: str, markup):
    """Mavjud xabarni tahrirlaydi yoki yangi yuboradi."""
    try:
        await callback.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
    except Exception:
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.bot.send_message(
            chat_id=callback.message.chat.id,
            text=text, reply_markup=markup, parse_mode="HTML")


# ─────────────────────────────────────────────
# Kurslar bo'limi
# (Markaz FAQAT Ingliz tili bo'yicha ishlaydi — shuning uchun yo'nalish
#  tanlash bosqichi olib tashlangan, "Kurslar" tugmasi to'g'ridan-to'g'ri
#  Ingliz tili darajalari ro'yxatini ko'rsatadi)
# ─────────────────────────────────────────────

ENGLISH_CATEGORY = "Ingliz tili"


async def _render_english_courses(callback: CallbackQuery, state: FSMContext):
    lang    = await get_user_lang(callback.from_user.id)
    courses = await get_courses_by_category(ENGLISH_CATEGORY)
    from utils.course_data import get_course_order
    courses.sort(key=lambda c: get_course_order(ENGLISH_CATEGORY, c["name"]))
    intro = {
        "uz": ("📘 <b>Ingliz tili darajalari</b>\n\n"
               "Beginner'dan IELTS Foundation'gacha — o'zingizga mos "
               "darajani tanlang, har birining tavsifi va davomiyligi "
               "bilan tanishing:\n\n👇 Kursni tanlang:"),
        "ru": ("📘 <b>Уровни английского языка</b>\n\n"
               "От Beginner до IELTS Foundation — выберите подходящий "
               "уровень и ознакомьтесь с его описанием и "
               "продолжительностью:\n\n👇 Выберите курс:"),
        "en": ("📘 <b>English Language Levels</b>\n\n"
               "From Beginner to IELTS Foundation — choose the level "
               "that fits you and see its description and duration:\n\n"
               "👇 Choose a course:"),
    }
    text   = intro.get(lang, intro["uz"])
    markup = subcourses_kb(ENGLISH_CATEGORY, courses, lang)
    return text, markup


@router.callback_query(F.data == "menu_courses")
async def show_cats(callback: CallbackQuery, state: FSMContext):
    text, markup = await _render_english_courses(callback, state)
    await _edit_or_send(callback, text, markup)
    await callback.answer()


@router.callback_query(F.data.startswith("back_sub:"))
async def back_subcourses(callback: CallbackQuery, state: FSMContext):
    text, markup = await _render_english_courses(callback, state)
    await _edit_or_send(callback, text, markup)
    await callback.answer()


@router.callback_query(F.data.startswith("course:"))
async def show_course(callback: CallbackQuery, state: FSMContext):
    cid    = int(callback.data.split(":")[1])
    course = await get_course_by_id(cid)
    lang   = await get_user_lang(callback.from_user.id)
    if not course:
        not_found = {"uz": "⚠️ Kurs topilmadi.", "ru": "⚠️ Курс не найден.",
                     "en": "⚠️ Course not found."}
        await callback.answer(not_found.get(lang, not_found["uz"]), show_alert=True)
        return
    from utils.course_data import get_category_label, get_course_label, get_level_emoji
    emoji      = get_level_emoji(course["name"])
    cat_label  = get_category_label(course["category"], lang)
    crs_label  = get_course_label(course["category"], course["name"], lang)
    desc       = course["description"] or t("course_no_desc", lang)
    enroll_txt = {"uz": "👇 Kursga yozilish uchun tugmani bosing:",
                  "ru": "👇 Нажмите кнопку для записи на курс:",
                  "en": "👇 Press the button to enroll:"}
    text  = (f"{emoji} <b>{crs_label}</b>\n"
             f"📂 {cat_label}\n\n"
             f"📝 <i>{desc}</i>\n\n"
             f"{enroll_txt.get(lang, enroll_txt['uz'])}")
    markup = course_detail_kb(course['category'], course['name'], lang)
    await _edit_or_send(callback, text, markup)
    await callback.answer()


# ─────────────────────────────────────────────
# Kursga yozilish — maqsad so'rash
# ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("enroll:"))
async def enroll_ask(callback: CallbackQuery, state: FSMContext):
    _, category, course_name = callback.data.split(":", 2)
    user = await get_user(callback.from_user.id)
    if not user:
        need_reg = {"uz": "⚠️ Avval ro'yxatdan o'ting!",
                    "ru": "⚠️ Сначала зарегистрируйтесь!",
                    "en": "⚠️ Please register first!"}
        # Ro'yxatdan o'tmagan — Telegram interfeys tili bo'yicha eng yaqin mos tilni tanlaymiz
        tg_lang = (callback.from_user.language_code or "uz")[:2]
        guess   = tg_lang if tg_lang in need_reg else "uz"
        await callback.answer(need_reg[guess], show_alert=True)
        return
    lang = user.get("lang") or "uz"
    await state.update_data(ec=category, en=course_name)
    await state.set_state(EnrollStates.goal)

    cancel = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t("btn_back", lang),
                             callback_data=f"back_sub:{category}")
    ]])
    from utils.goal_examples import get_goal_example
    example = get_goal_example(category, course_name, lang)
    text = t("enroll_goal_ask", lang, course=course_name, example=example)
    await _edit_or_send(callback, text, cancel)
    await callback.answer()


@router.message(EnrollStates.goal)
async def enroll_goal(message: Message, state: FSMContext):
    goal = (message.text or "").strip()
    user = await get_user(message.from_user.id)
    lang = (user.get("lang") or "uz") if user else "uz"

    if len(goal) < 15:
        await message.answer(t("enroll_goal_short", lang, n=len(goal)), parse_mode="HTML")
        return

    data     = await state.get_data()
    category = data.get("ec", "")
    cname    = data.get("en", "")
    uid      = message.from_user.id

    full = f"{user['first_name']} {user['last_name']}"
    uname = f"@{user['username']}" if user.get("username") else "Yo'q"
    now   = datetime.now(TZ)

    # Referral belgisi
    ref_note = ""
    if user.get("referral_pending"):
        ref_note = "\n🔗 <i>Referral orqali kelgan</i>"

    # Admin guruhiga xabar
    admin_txt = (
        "📩 <b>Yangi lid!</b>\n"
        f"📅 {now.strftime('%d.%m.%Y')}  🕐 {now.strftime('%H:%M')}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>{full}</b>\n"
        f"📱 {user['phone']}\n"
        f"💬 {uname}\n"
        f"🆔 <code>{uid}</code>\n"
        f"🌐 Til: {LANG_NAMES.get(lang, lang)}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📚 Kurs: <b>{cname}</b>\n"
        f"📂 {category}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"🎯 <b>Maqsad:</b> {goal}"
        f"{ref_note}"
    )
    try:
        await message.bot.send_message(
            chat_id=cfg.ADMIN_GROUP_ID,
            text=admin_txt,
            reply_markup=lid_confirm_kb(uid),
            parse_mode="HTML",
            message_thread_id=cfg.TOPIC_COURSE,
        )
        log.info(f"📩 Lid: {full} | {cname} | {goal[:30]}")

        # Referral bonus — kursga yozilish so'rovi admin guruhga borgandan keyin
        if user.get("referral_pending"):
            referrer_id = int(user["referral_pending"])
            from handlers.referral import finalize_referral
            await finalize_referral(uid, referrer_id, message.bot)
            # pending ni tozalaymiz
            async with __import__('aiosqlite').connect(cfg.DB_PATH) as _db:
                await _db.execute(
                    "UPDATE users SET referral_pending=0 WHERE user_id=?", (uid,))
                await _db.commit()

    except Exception as e:
        log.error(f"Admin guruhiga xato (ADMIN_GROUP_ID={cfg.ADMIN_GROUP_ID}): {e}")

    
    await state.clear()

    done_markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_main")
    ]])
    await message.answer(
        t("enroll_done", lang, course=cname, category=category, goal=goal),
        reply_markup=done_markup,
        parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# Admin — lid tasdiqlash / rad
# ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("adm_lid_ok:"))
async def lid_ok(callback: CallbackQuery):
    user = callback.from_user
    who  = f"@{user.username}" if user.username else (
           f"{user.first_name or ''} {user.last_name or ''}".strip() or str(user.id))
    old  = callback.message.text or callback.message.caption or ""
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
        if callback.message.caption is not None:
            await callback.message.edit_caption(new, parse_mode="HTML", reply_markup=None)
        else:
            await callback.message.edit_text(new, parse_mode="HTML", reply_markup=None)
    except Exception:
        pass

    # Foydalanuvchiga xabar
    try:
        db_user = await get_user(uid)
        full = f"{db_user['first_name']} {db_user['last_name']}" if db_user else "Foydalanuvchi"
        lang = await get_user_lang(uid)
        from utils.i18n import t
        msg = t("notify_lid_ok", lang, full=full)
        await callback.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"lid_ok user xabar xato: {e}")

    await callback.answer("✅ Tasdiqlandi!")


@router.callback_query(F.data.startswith("adm_lid_no:"))
async def lid_no(callback: CallbackQuery):
    user = callback.from_user
    who  = f"@{user.username}" if user.username else (
           f"{user.first_name or ''} {user.last_name or ''}".strip() or str(user.id))
    old  = callback.message.text or callback.message.caption or ""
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
        if callback.message.caption is not None:
            await callback.message.edit_caption(new, parse_mode="HTML", reply_markup=None)
        else:
            await callback.message.edit_text(new, parse_mode="HTML", reply_markup=None)
    except Exception:
        pass

    # Foydalanuvchiga xabar
    try:
        db_user = await get_user(uid)
        full = f"{db_user['first_name']} {db_user['last_name']}" if db_user else "Foydalanuvchi"
        lang = await get_user_lang(uid)
        from utils.i18n import t
        msg = t("notify_lid_no", lang, full=full)
        await callback.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"lid_no user xabar xato: {e}")

    await callback.answer("❌ Tasdiqlanmadi!")
