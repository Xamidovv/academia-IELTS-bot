# handlers/success_trial.py
import logging
import re
from datetime import datetime, timezone, timedelta
from aiogram import Router, F
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    InputMediaPhoto, InputMediaVideo,
)
from aiogram.fsm.context import FSMContext

import config as cfg
from database.db import (
    get_all_success_stories, add_success_story, delete_success_story,
    get_user, get_user_lang, get_courses_by_category, is_admin,
)
from keyboards.keyboards import (
    success_nav_kb, success_empty_kb, success_add_choice_kb,
    trial_cancel_kb, trial_confirm_kb, trial_levels_kb, admin_main_kb, cancel_kb,
)
from states.states import TrialStates, AdminStates
from utils.i18n import t, LANG_NAMES

router = Router()
log = logging.getLogger(__name__)
TZ = timezone(timedelta(hours=5))


def _parse_caption(text: str) -> dict:
    """
    Caption matnidan AI siz, regex + heuristic bilan maydonlarni ajratadi.
    Qo'llab-quvvatlanadigan formatlar:
      1) #tag: #ism: Ali  #kurs: IELTS  #natija: 7.5  #yil: 2025
      2) Tire: "Ali Valiyev — IELTS Foundation — 7.5 band — 2025"
      3) Erkin matn: "Ali 7.5 ball oldi, IELTS Foundation"
    """
    if not text:
        return {}
    result = {}

    # Tag formatida: "#ism: ..." yoki "ism: ..."
    _tags = {
        "student_name": r"(?:#ism|ism\b|name\b|student)[:\s]+([^\n#|—–-]{3,50})",
        "course_name":  r"(?:#kurs|kurs\b|course\b|daraja)[:\s]+([^\n#|—–-]{2,50})",
        "result":       r"(?:#natija|natija\b|result\b|ball\b|band\b|score\b)[:\s]+([^\n#|—–-]{1,30})",
        "country":      r"(?:#mamlakat|mamlakat\b|country\b|davlat\b)[:\s]+([^\n#|—–-]{2,30})",
        "study_year":   r"(?:#yil|yil\b|year\b)[:\s]+(\d{4})",
    }
    for key, pat in _tags.items():
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            result[key] = m.group(1).strip(" .,;")

    # IELTS ball/band
    if "result" not in result:
        m = re.search(r"IELTS[\s:]+(\d+\.?\d*)\s*(?:ball|band|score)?", text, re.IGNORECASE)
        if m:
            result["result"] = f"IELTS {m.group(1)} band"
        else:
            m = re.search(r"(\d+\.?\d*)\s*(?:ball|band)", text, re.IGNORECASE)
            if m:
                result["result"] = m.group(0).strip()

    # Kurs nomi
    if "course_name" not in result:
        for c in ["IELTS Foundation", "Pre-IELTS", "Upper-Intermediate",
                   "Intermediate", "Pre-Intermediate", "Elementary",
                   "Beginner", "CEFR"]:
            if c.lower() in text.lower():
                result["course_name"] = c
                break

    # Yil
    if "study_year" not in result:
        m = re.search(r"\b(202[0-9]|201[5-9])\b", text)
        if m:
            result["study_year"] = m.group(1)

    # Birinchi qatordagi ism
    if "student_name" not in result:
        lines = [re.sub(r"<[^>]+>|[🎓🏆✅👤📚🌟⭐#@!?]", "", l).strip()
                 for l in text.split("\n") if l.strip()]
        if lines:
            first = re.split(r"[—–-]", lines[0])[0].strip()
            words = first.split()
            if 2 <= len(words) <= 4 and all(len(w) >= 2 for w in words):
                result["student_name"] = first

    # Hikoya
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if len(lines) > 1:
        story = re.sub(r"<[^>]+>", "", " ".join(lines[1:]))[:300].strip()
        if story:
            result["story"] = story

    return result


# ─────────────────────────────────────────────────────
# Karta matni yasash
# ─────────────────────────────────────────────────────

def _build_caption(s: dict, page: int, total: int, lang: str) -> str:
    # MUHIM: "tayyor post" va "yangi yaratish" bir xil ko'rinishda
    # chiqishi uchun ikkalasi ham shu quyidagi bitta shablondan foydalanadi.
    # raw_caption faqat zaxira sifatida DB'da saqlanadi, lekin foydalanuvchiga
    # ko'rsatishda ishlatilmaydi (aks holda ikki xil format chiqar edi).
    name       = s.get("student_name", "")
    course     = s.get("course_name", "")
    result     = s.get("result", "")
    country    = s.get("country", "") or ""
    study_year = s.get("study_year", "") or ""
    story      = s.get("story", "") or ""

    # Faqat favqulodda holat uchun zaxira: agar hech qanday asosiy maydon
    # (ism/kurs/natija) ajratib olinmagan bo'lsa (AI ham, regex ham
    # ishlamagan bo'lsa), bo'sh shablon ko'rsatgandan ko'ra caption'ni
    # bor-yo'g'icha ko'rsatish afzal.
    raw = s.get("raw_caption") or ""
    if raw and not (name or course or result):
        return raw

    if lang == "ru":
        lines = [
            f"🏆 <b>{name}</b>",
            "━━━━━━━━━━━━━━━━━━",
            f"📚 <b>Курс:</b> {course}",
            f"🎯 <b>Результат:</b> {result}",
        ]
        if country:
            lines.append(f"🌍 <b>Страна/город:</b> {country}")
        if study_year:
            lines.append(f"📅 <b>Год учёбы:</b> {study_year}")
        if story:
            lines.append("━━━━━━━━━━━━━━━━━━")
            lines.append(f"💬 <i>{story}</i>")
        lines.append("━━━━━━━━━━━━━━━━━━")
        lines.append(f"<i>#{page+1} из {total} • Academia IELTS 🎓</i>")

    elif lang == "en":
        lines = [
            f"🏆 <b>{name}</b>",
            "━━━━━━━━━━━━━━━━━━",
            f"📚 <b>Course:</b> {course}",
            f"🎯 <b>Achievement:</b> {result}",
        ]
        if country:
            lines.append(f"🌍 <b>Country/City:</b> {country}")
        if study_year:
            lines.append(f"📅 <b>Study year:</b> {study_year}")
        if story:
            lines.append("━━━━━━━━━━━━━━━━━━")
            lines.append(f"💬 <i>{story}</i>")
        lines.append("━━━━━━━━━━━━━━━━━━")
        lines.append(f"<i>#{page+1} of {total} • Academia IELTS 🎓</i>")

    else:  # uz
        lines = [
            f"🏆 <b>{name}</b>",
            "━━━━━━━━━━━━━━━━━━",
            f"📚 <b>Kurs:</b> {course}",
            f"🎯 <b>Natija:</b> {result}",
        ]
        if country:
            lines.append(f"🌍 <b>Davlat/shahar:</b> {country}")
        if study_year:
            lines.append(f"📅 <b>O'qigan yili:</b> {study_year}")
        if story:
            lines.append("━━━━━━━━━━━━━━━━━━")
            lines.append(f"💬 <i>{story}</i>")
        lines.append("━━━━━━━━━━━━━━━━━━")
        lines.append(f"<i>#{page+1} / {total} • Academia IELTS 🎓</i>")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════
# FOYDALANUVCHI — Muvaffaqiyatlar
# ═══════════════════════════════════════════════════════

@router.callback_query(F.data == "menu_success")
async def menu_success(callback: CallbackQuery):
    lang    = await get_user_lang(callback.from_user.id)
    stories = await get_all_success_stories()

    if not stories:
        try:
            await callback.message.edit_text(
                t("success_title", lang) + "\n\n" + t("success_empty", lang),
                reply_markup=success_empty_kb(lang),
                parse_mode="HTML",
            )
        except Exception:
            await callback.message.answer(
                t("success_title", lang) + "\n\n" + t("success_empty", lang),
                reply_markup=success_empty_kb(lang),
                parse_mode="HTML",
            )
        await callback.answer()
        return

    await _show_story(callback, stories, 0, lang, first=True)
    await callback.answer()


@router.callback_query(F.data.startswith("succ_page:"))
async def success_page(callback: CallbackQuery):
    lang    = await get_user_lang(callback.from_user.id)
    stories = await get_all_success_stories()
    try:
        page = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        page = 0

    if not stories:
        not_found = {"uz": "Ma'lumot topilmadi", "ru": "Информация не найдена",
                     "en": "No information found"}
        await callback.answer(not_found.get(lang, not_found["uz"]), show_alert=True)
        return

    page = max(0, min(page, len(stories) - 1))
    await _show_story(callback, stories, page, lang, first=False)
    await callback.answer()


@router.callback_query(F.data == "succ_noop")
async def succ_noop(callback: CallbackQuery):
    await callback.answer()


async def _show_story(callback: CallbackQuery, stories: list,
                      page: int, lang: str, first: bool = False):
    s          = stories[page]
    total      = len(stories)
    markup     = success_nav_kb(page, total, lang)
    caption    = _build_caption(s, page, total, lang)
    media_id   = s.get("media_id") or ""
    media_type = s.get("media_type") or ""
    cur_photo  = bool(callback.message.photo)
    cur_video  = bool(callback.message.video)

    try:
        if media_id and media_type == "photo":
            if cur_photo and not first:
                await callback.message.edit_media(
                    media=InputMediaPhoto(media=media_id, caption=caption, parse_mode="HTML"),
                    reply_markup=markup,
                )
            else:
                try:
                    await callback.message.delete()
                except Exception:
                    pass
                await callback.bot.send_photo(
                    chat_id=callback.message.chat.id,
                    photo=media_id, caption=caption,
                    reply_markup=markup, parse_mode="HTML",
                )

        elif media_id and media_type == "video":
            if cur_video and not first:
                await callback.message.edit_media(
                    media=InputMediaVideo(media=media_id, caption=caption, parse_mode="HTML"),
                    reply_markup=markup,
                )
            else:
                try:
                    await callback.message.delete()
                except Exception:
                    pass
                await callback.bot.send_video(
                    chat_id=callback.message.chat.id,
                    video=media_id, caption=caption,
                    reply_markup=markup, parse_mode="HTML",
                )

        else:
            full_text = t("success_title", lang) + "\n\n" + caption
            if cur_photo or cur_video:
                try:
                    await callback.message.delete()
                except Exception:
                    pass
                await callback.bot.send_message(
                    chat_id=callback.message.chat.id,
                    text=full_text, reply_markup=markup, parse_mode="HTML",
                )
            else:
                try:
                    await callback.message.edit_text(
                        full_text, reply_markup=markup, parse_mode="HTML"
                    )
                except Exception:
                    await callback.message.answer(
                        full_text, reply_markup=markup, parse_mode="HTML"
                    )

    except Exception as e:
        log.error(f"_show_story xato page={page}: {e}")
        try:
            await callback.message.answer(
                t("success_title", lang) + "\n\n" + caption,
                reply_markup=markup, parse_mode="HTML",
            )
        except Exception:
            pass


# ═══════════════════════════════════════════════════════
# FOYDALANUVCHI — Sinov darsi
# ═══════════════════════════════════════════════════════

@router.callback_query(F.data == "menu_trial")
@router.callback_query(F.data == "menu_trial")
async def menu_trial(callback: CallbackQuery, state: FSMContext):
    lang    = await get_user_lang(callback.from_user.id)
    courses = await get_courses_by_category("Ingliz tili")
    from utils.course_data import get_course_order
    courses.sort(key=lambda c: get_course_order("Ingliz tili", c["name"]))
    markup = trial_levels_kb("Ingliz tili", courses, lang)
    try:
        await callback.message.edit_text(
            t("trial_intro", lang),
            reply_markup=markup,
            parse_mode="HTML",
        )
    except Exception:
        await callback.message.answer(
            t("trial_intro", lang),
            reply_markup=markup,
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("trial_lvl:"))
async def trial_course(callback: CallbackQuery, state: FSMContext):
    lang   = await get_user_lang(callback.from_user.id)
    course = callback.data.split(":", 1)[1]
    await state.update_data(trial_course=course)
    await state.set_state(TrialStates.goal)
    await callback.message.edit_text(
        t("trial_goal_ask", lang, course=course),
        reply_markup=trial_cancel_kb(lang), parse_mode="HTML",
    )
    await callback.answer()


@router.message(TrialStates.goal)
async def trial_goal(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    goal = (message.text or "").strip()
    if len(goal) < 10:
        await message.answer(
            t("trial_short", lang, n=len(goal)),
            reply_markup=trial_cancel_kb(lang), parse_mode="HTML",
        )
        return

    data   = await state.get_data()
    course = data.get("trial_course", "")
    user   = await get_user(message.from_user.id)
    if not user:
        await state.clear()
        return

    full  = f"{user['first_name']} {user['last_name']}"
    uname = f"@{user['username']}" if user.get("username") else "Yo'q"
    uid   = message.from_user.id
    now   = datetime.now(TZ)

    admin_txt = (
        "🎓 <b>Sinov darsi so'rovi!</b>\n"
        f"📅 {now.strftime('%d.%m.%Y')}  🕐 {now.strftime('%H:%M')}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>{full}</b>\n"
        f"📱 {user['phone']}\n"
        f"💬 {uname}\n"
        f"🆔 <code>{uid}</code>\n"
        f"🌐 Til: {LANG_NAMES.get(lang, lang)}\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📚 Kurs: <b>{course}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"💬 <b>Izoh:</b> {goal}"
    )
    try:
        await message.bot.send_message(
            chat_id=cfg.ADMIN_GROUP_ID,
            text=admin_txt,
            reply_markup=trial_confirm_kb(uid),
            parse_mode="HTML",
            message_thread_id=cfg.TOPIC_TRIAL,
        )
        log.info(f"Sinov darsi: {full} | {course}")
    except Exception as e:
        log.error(f"Sinov darsi admin xabari xato (ADMIN_GROUP_ID={cfg.ADMIN_GROUP_ID}): {e}")

    await state.clear()
    done_kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_main")
    ]])
    await message.answer(
        t("trial_done", lang, course=course, phone=user["phone"]),
        reply_markup=done_kb, parse_mode="HTML",
    )


# ═══════════════════════════════════════════════════════
# ADMIN — Muvaffaqiyat qo'shish (7 qadam)
# ═══════════════════════════════════════════════════════

SKIP_KB = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="⏭ O'tkazib yuborish", callback_data="adm_succ_skip_opt")],
    [InlineKeyboardButton(text="❌ Bekor", callback_data="adm_back")],
])


@router.callback_query(F.data == "adm_succ_add")
async def adm_succ_add_start(callback: CallbackQuery, state: FSMContext):
    """Tanlash: yangi yaratish yoki tayyor post qo'yish."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        "🏆 <b>Muvaffaqiyat qo'shish</b>\n\n"
        "Qanday qo'shmoqchisiz?",
        reply_markup=success_add_choice_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_succ_new")
async def adm_succ_new(callback: CallbackQuery, state: FSMContext):
    """Yangi yaratish — birma-bir so'rash."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.succ_name)
    await callback.message.edit_text(
        "🏆 <b>Yangi muvaffaqiyat qo'shish</b>\n\n"
        "1️⃣ O'quvchining <b>ism-familiyasini</b> kiriting:\n\n"
        "<i>Masalan: Alijon Karimov</i>",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_succ_ready")
async def adm_succ_ready_start(callback: CallbackQuery, state: FSMContext):
    """Tayyor post qo'yish — rasm+caption birga yuboriladi."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.succ_ready)

    cancel_ready_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Bekor", callback_data="adm_back")],
    ])
    await callback.message.edit_text(
        "📎 <b>Tayyor postni yuboring</b>\n\n"
        "Rasm yoki video bilan birga caption (tavsif) yuboring.\n\n"
        "Caption qanday yozilgan bo'lsa — foydalanuvchilarga aynan shunday ko'rinadi.\n\n"
        "<i>Eslatma: faqat rasm yoki video qabul qilinadi.</i>",
        reply_markup=cancel_ready_kb,
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.succ_ready)
async def adm_succ_ready_receive(message: Message, state: FSMContext):
    """Tayyor post — caption AI orqali (alohida API key bilan) maydonlarga
    ajratiladi, shu tufayli natija "yangi yaratish" oqimidagidek bir xil
    shablonda chiqadi. AI mavjud bo'lmasa yoki xato bersa — regex bilan
    zaxira sifatida ajratiladi."""
    if not await is_admin(message.from_user.id):
        return

    if not message.photo and not message.video:
        cancel_ready_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Bekor", callback_data="adm_back")],
        ])
        await message.answer(
            "⚠️ Faqat <b>rasm yoki video</b> bilan caption yuboring!\n\n"
            "<i>Matn xabar qabul qilinmaydi.</i>",
            reply_markup=cancel_ready_kb,
            parse_mode="HTML",
        )
        return

    if message.photo:
        media_id   = message.photo[-1].file_id
        media_type = "photo"
    else:
        media_id   = message.video.file_id
        media_type = "video"

    raw_caption = (message.caption or "").strip()

    fields = None
    try:
        from utils.gemini_ai import extract_success_story_fields
        fields = await extract_success_story_fields(raw_caption)
    except Exception as e:
        log.error(f"❌ AI orqali caption ajratishda xato: {e}")
        fields = None

    if not fields or not any(fields.values()):
        # AI ishlamadi / kalit yo'q / hech narsa topa olmadi — regex zaxira
        fields = _parse_caption(raw_caption)

    story_id = await add_success_story(
        student_name=fields.get("student_name", ""),
        course_name=fields.get("course_name", ""),
        result=fields.get("result", ""),
        country=fields.get("country", ""),
        study_year=fields.get("study_year", ""),
        story=fields.get("story", ""),
        raw_caption=raw_caption,
        media_id=media_id,
        media_type=media_type,
    )
    await state.clear()

    media_icon = "🖼 Rasm" if media_type == "photo" else "🎬 Video"
    await message.answer(
        f"✅ <b>Muvaffaqiyat qo'shildi!</b>\n\n"
        f"🆔 ID: <code>{story_id}</code>\n"
        f"📎 Media: {media_icon}\n"
        f"👤 Ism: {fields.get('student_name') or '—'}\n"
        f"📚 Kurs: {fields.get('course_name') or '—'}\n"
        f"🎯 Natija: {fields.get('result') or '—'}",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_name)
async def adm_succ_name(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    name = (message.text or "").strip()
    if len(name) < 3:
        await message.answer("⚠️ Kamida 3 ta belgi kiriting.")
        return
    await state.update_data(succ_name=name)
    await state.set_state(AdminStates.succ_course)
    await message.answer(
        f"✅ Ism: <b>{name}</b>\n\n"
        "2️⃣ <b>Kurs nomini</b> kiriting:\n\n"
        "<i>Masalan: Ingliz tili IELTS | Koreys tili | Python</i>",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_course)
async def adm_succ_course(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    course = (message.text or "").strip()
    if len(course) < 2:
        await message.answer("⚠️ Kurs nomini kiriting.")
        return
    await state.update_data(succ_course=course)
    await state.set_state(AdminStates.succ_result)
    await message.answer(
        f"✅ Kurs: <b>{course}</b>\n\n"
        "3️⃣ <b>Natijasini</b> kiriting:\n\n"
        "<i>Masalan: IELTS 7.5 ball oldi | Germaniyaga scholarship yutdi | "
        "Google'da ishlayapti</i>",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_result)
async def adm_succ_result(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    result = (message.text or "").strip()
    if len(result) < 3:
        await message.answer("⚠️ Natijani kiriting.")
        return
    await state.update_data(succ_result=result)
    await state.set_state(AdminStates.succ_country)
    await message.answer(
        f"✅ Natija: <b>{result}</b>\n\n"
        "4️⃣ <b>Davlat yoki shaharni</b> kiriting:\n\n"
        "<i>Masalan: Germaniya 🇩🇪 | Janubiy Koreya 🇰🇷 | Toshkent</i>\n\n"
        "Yo'q bo'lsa — o'tkazib yuboring.",
        reply_markup=SKIP_KB,
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_country)
async def adm_succ_country(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(succ_country=(message.text or "").strip())
    await _ask_study_year(message, state)


@router.callback_query(AdminStates.succ_country, F.data == "adm_succ_skip_opt")
async def adm_skip_country(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.update_data(succ_country="")
    await _ask_study_year(callback.message, state)
    await callback.answer()


async def _ask_study_year(message: Message, state: FSMContext):
    await state.set_state(AdminStates.succ_study_year)
    await message.answer(
        "5️⃣ <b>O'qigan yilini</b> kiriting:\n\n"
        "<i>Masalan: 2024 | 2023-2024</i>\n\n"
        "Yo'q bo'lsa — o'tkazib yuboring.",
        reply_markup=SKIP_KB,
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_study_year)
async def adm_succ_study_year(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(succ_study_year=(message.text or "").strip())
    await _ask_story(message, state)


@router.callback_query(AdminStates.succ_study_year, F.data == "adm_succ_skip_opt")
async def adm_skip_study_year(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.update_data(succ_study_year="")
    await _ask_story(callback.message, state)
    await callback.answer()


async def _ask_story(message: Message, state: FSMContext):
    await state.set_state(AdminStates.succ_story)
    await message.answer(
        "6️⃣ <b>Qisqacha hikoya</b> yozing:\n\n"
        "<i>O'quvchi haqida 1-3 ta gap. Masalan:\n"
        "«Dilnoza 2 yil davomida IELTS ga tayyorlandi va "
        "Germaniya universitetiga qabul qilindi!»</i>\n\n"
        "Yo'q bo'lsa — o'tkazib yuboring.",
        reply_markup=SKIP_KB,
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_story)
async def adm_succ_story(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await state.update_data(succ_story=(message.text or "").strip())
    await _ask_media(message, state)


@router.callback_query(AdminStates.succ_story, F.data == "adm_succ_skip_opt")
async def adm_skip_story(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        return
    await state.update_data(succ_story="")
    await _ask_media(callback.message, state)
    await callback.answer()


async def _ask_media(message: Message, state: FSMContext):
    await state.set_state(AdminStates.succ_media)
    skip_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭ Rasmsiz saqlash", callback_data="adm_succ_skip_media")],
        [InlineKeyboardButton(text="❌ Bekor", callback_data="adm_back")],
    ])
    await message.answer(
        "7️⃣ <b>Rasm yoki video yuboring</b>:\n\n"
        "<i>Sertifikat, diplom, qabul xati yoki o'quvchi rasmi</i>\n\n"
        "Rasmsiz saqlash uchun — tugmani bosing.",
        reply_markup=skip_kb,
        parse_mode="HTML",
    )


@router.message(AdminStates.succ_media)
async def adm_succ_media(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    if message.photo:
        await _save_success(message, state, message.photo[-1].file_id, "photo")
    elif message.video:
        await _save_success(message, state, message.video.file_id, "video")
    else:
        await message.answer(
            "⚠️ Rasm yoki video yuboring, yoki «⏭ Rasmsiz saqlash» tugmasini bosing."
        )


@router.callback_query(AdminStates.succ_media, F.data == "adm_succ_skip_media")
async def adm_succ_skip_media(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await _save_success(callback.message, state, "", "")
    await callback.answer()


async def _save_success(message: Message, state: FSMContext,
                        media_id: str, media_type: str):
    data       = await state.get_data()
    name       = data.get("succ_name", "")
    course     = data.get("succ_course", "")
    result     = data.get("succ_result", "")
    country    = data.get("succ_country", "")
    study_year = data.get("succ_study_year", "")
    story      = data.get("succ_story", "")

    story_id = await add_success_story(
        name, course, result, country, study_year, story, media_id, media_type
    )
    await state.clear()

    media_txt = "🖼 Rasm" if media_type == "photo" else (
                "🎬 Video" if media_type == "video" else "Yo'q")
    preview = (
        f"✅ <b>Muvaffaqiyat qo'shildi!</b>\n\n"
        f"🆔 ID: <code>{story_id}</code>\n"
        f"👤 {name}\n"
        f"📚 {course}\n"
        f"🎯 {result}\n"
    )
    if country:
        preview += f"🌍 {country}\n"
    if study_year:
        preview += f"📅 {study_year}\n"
    if story:
        preview += f"💬 {story[:60]}{'...' if len(story)>60 else ''}\n"
    preview += f"📎 Media: {media_txt}"

    await message.answer(preview, reply_markup=admin_main_kb(), parse_mode="HTML")


# ═══════════════════════════════════════════════════════
# ADMIN — Muvaffaqiyat o'chirish
# ═══════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_succ_list")
async def adm_succ_list(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return

    stories = await get_all_success_stories()
    if not stories:
        await callback.answer("📭 Hozircha muvaffaqiyat yo'q!", show_alert=True)
        return

    rows = []
    for s in stories[:20]:
        icon = "🖼" if s.get("media_type") == "photo" else (
               "🎬" if s.get("media_type") == "video" else "📝")
        raw  = s.get("raw_caption") or ""
        name = s.get("student_name") or ""
        label = (f"{name} — {s.get('course_name','')[:15]}" if name
                 else raw.split("\n")[0][:35] if raw
                 else f"ID: {s['id']}")
        rows.append([InlineKeyboardButton(
            text=f"{icon} {label}",
            callback_data=f"adm_succ_del:{s['id']}",
        )])
    rows.append([InlineKeyboardButton(text="🔙 Ortga", callback_data="adm_back")])

    await callback.message.edit_text(
        "🗑 <b>O'chirish uchun tanlang:</b>\n"
        "<i>Tugmani bosing — o'chiriladi</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_succ_del:"))
async def adm_succ_del(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    try:
        story_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("❌ ID xato!", show_alert=True)
        return

    await delete_success_story(story_id)
    await callback.answer("✅ O'chirildi!", show_alert=True)

    stories = await get_all_success_stories()
    if not stories:
        await callback.message.edit_text(
            "✅ O'chirildi!\n\n📭 Hozircha muvaffaqiyat yo'q.",
            reply_markup=admin_main_kb(), parse_mode="HTML",
        )
        return

    rows = []
    for s in stories[:20]:
        icon = "🖼" if s.get("media_type") == "photo" else (
               "🎬" if s.get("media_type") == "video" else "📝")
        raw  = s.get("raw_caption") or ""
        name = s.get("student_name") or ""
        label = (f"{name} — {s.get('course_name','')[:15]}" if name
                 else raw.split("\n")[0][:35] if raw
                 else f"ID: {s['id']}")
        rows.append([InlineKeyboardButton(
            text=f"{icon} {label}",
            callback_data=f"adm_succ_del:{s['id']}",
        )])
    rows.append([InlineKeyboardButton(text="🔙 Ortga", callback_data="adm_back")])

    await callback.message.edit_text(
        "🗑 <b>O'chirish uchun tanlang:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML",
    )


# ═══════════════════════════════════════════════════════
# ADMIN — Sinov darsi tasdiqlash / rad (foydalanuvchiga xabar)
# ═══════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("adm_trial_ok:"))
async def trial_ok(callback: CallbackQuery):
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

    # Guruh xabarini yangilaymiz
    new_text = old + f"\n\n✅ <b>{who}</b> tasdiqladi"
    try:
        await callback.message.edit_text(new_text, parse_mode="HTML", reply_markup=None)
    except Exception as e:
        log.error(f"trial_ok edit xato: {e}")

    # Foydalanuvchiga xabar
    try:
        db_user = await get_user(uid)
        full = f"{db_user['first_name']} {db_user['last_name']}" if db_user else "Foydalanuvchi"
        ulang = await get_user_lang(uid)
        msg = t("notify_trial_ok", ulang, full=full)
        await callback.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"trial_ok user xabar xato: {e}")

    await callback.answer("✅ Tasdiqlandi!")


@router.callback_query(F.data.startswith("adm_trial_no:"))
async def trial_no(callback: CallbackQuery):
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

    # Guruh xabarini yangilaymiz
    new_text = old + f"\n\n❌ <b>{who}</b> tasdiqlamadi"
    try:
        await callback.message.edit_text(new_text, parse_mode="HTML", reply_markup=None)
    except Exception as e:
        log.error(f"trial_no edit xato: {e}")

    # Foydalanuvchiga xabar
    try:
        db_user = await get_user(uid)
        full = f"{db_user['first_name']} {db_user['last_name']}" if db_user else "Foydalanuvchi"
        ulang = await get_user_lang(uid)
        msg = t("notify_trial_no", ulang, full=full)
        await callback.bot.send_message(chat_id=uid, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"trial_no user xabar xato: {e}")

    await callback.answer("❌ Tasdiqlanmadi!")
