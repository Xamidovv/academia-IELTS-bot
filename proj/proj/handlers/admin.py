# handlers/admin.py
import io
import logging
from datetime import datetime, timezone, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

import config as cfg
from database.db import (
    get_all_users, get_all_user_ids, get_all_courses,
    get_course_by_id, add_course, update_course, delete_course,
    is_admin, is_super_admin, add_admin, remove_admin, get_all_admins,
)
from keyboards.keyboards import (
    admin_main_kb, admin_courses_kb,
    admin_confirm_del_kb, admin_users_kb, cancel_kb, _ib,
    admin_list_kb, admin_add_confirm_kb,
)
from states.states import AdminStates
from utils.course_data import CATEGORY_EMOJI

router = Router()
log = logging.getLogger(__name__)

USERS_PER_PAGE = 10
TZ = timezone(timedelta(hours=5))


# ─────────────────────────────────────────────
# /admin — kirish
# ─────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    """Admin panelni ochadi."""
    if not await is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q.")
        return
    await state.clear()
    await message.answer(
        "🎛 <b>Admin Panel</b>\n\nNimani xohlaysiz?",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "adm_back")
async def adm_back(callback: CallbackQuery, state: FSMContext):
    """Admin panelga qaytish."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        "🎛 <b>Admin Panel</b>\n\nNimani xohlaysiz?",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


# ─────────────────────────────────────────────
# Foydalanuvchilar ro'yxati + Excel
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_users")
async def adm_users(callback: CallbackQuery):
    """Foydalanuvchilar ro'yxatini ko'rsatadi."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await _send_users_page(callback, 0)


@router.callback_query(F.data.startswith("adm_upage:"))
async def adm_upage(callback: CallbackQuery):
    """Sahifalash."""
    page = int(callback.data.split(":")[1])
    await _send_users_page(callback, page)


async def _send_users_page(callback: CallbackQuery, page: int):
    users = await get_all_users()
    total = len(users)
    pages = max(1, (total + USERS_PER_PAGE - 1) // USERS_PER_PAGE)
    s = page * USERS_PER_PAGE
    chunk = users[s: s + USERS_PER_PAGE]

    lines = [f"📊 <b>Foydalanuvchilar</b> ({total} ta) — {page+1}/{pages}\n"]
    for i, u in enumerate(chunk, s + 1):
        un = f"@{u['username']}" if u.get("username") else "—"
        lines.append(
            f"{i}. <b>{u['first_name']} {u['last_name']}</b>\n"
            f"   📱 {u['phone']} | {un}\n"
            f"   🆔 <code>{u['user_id']}</code>"
        )
    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=admin_users_kb(page, pages),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_excel")
async def adm_excel(callback: CallbackQuery):
    """Excel faylini yuboradi."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await callback.answer("⏳ Excel tayyorlanmoqda...")

    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        await callback.message.answer(
            "❌ openpyxl o'rnatilmagan!\n<code>pip install openpyxl</code>",
            parse_mode="HTML",
        )
        return

    users = await get_all_users()
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Foydalanuvchilar"

    hfont = Font(bold=True, color="FFFFFF", size=11)
    hfill = PatternFill("solid", fgColor="2E86AB")
    ca    = Alignment(horizontal="center", vertical="center", wrap_text=True)
    bside = Side(style="thin", color="CCCCCC")
    tb    = Border(left=bside, right=bside, top=bside, bottom=bside)
    altfill = PatternFill("solid", fgColor="F0F7FF")

    headers = ["#", "Ism", "Familiya", "Username", "Telegram ID", "Telefon", "Til", "Sana"]
    widths  = [5, 16, 16, 18, 14, 18, 6, 20]
    for ci, (h, w) in enumerate(zip(headers, widths), 1):
        cell = ws.cell(row=1, column=ci, value=h)
        cell.font = hfont; cell.fill = hfill; cell.alignment = ca; cell.border = tb
        ws.column_dimensions[cell.column_letter].width = w
    ws.row_dimensions[1].height = 26

    for ri, u in enumerate(users, 2):
        cr = u.get("created_at", "")
        try:
            dt = datetime.strptime(str(cr)[:19], "%Y-%m-%d %H:%M:%S")
            cr = dt.strftime("%d.%m.%Y  %H:%M")
        except Exception:
            pass
        row = [ri-1, u.get("first_name",""), u.get("last_name",""),
               f"@{u['username']}" if u.get("username") else "—",
               u.get("user_id",""), u.get("phone",""),
               u.get("lang","uz"), cr]
        fill = altfill if ri % 2 == 0 else None
        for ci, val in enumerate(row, 1):
            cell = ws.cell(row=ri, column=ci, value=val)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = tb
            if fill:
                cell.fill = fill
        ws.row_dimensions[ri].height = 18

    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf); buf.seek(0)

    now = datetime.now(TZ)
    fname = f"academia_{now.strftime('%d-%m-%Y_%H-%M')}.xlsx"
    await callback.message.answer_document(
        document=BufferedInputFile(buf.read(), filename=fname),
        caption=(f"📊 <b>Foydalanuvchilar</b>\n"
                 f"👥 Jami: <b>{len(users)} ta</b>\n"
                 f"📅 {now.strftime('%d.%m.%Y  %H:%M')}"),
        parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# Broadcast
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_bc")
async def adm_bc_start(callback: CallbackQuery, state: FSMContext):
    """Broadcast boshlash."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.broadcast)
    await callback.message.edit_text(
        "📢 <b>Barcha foydalanuvchilarga xabar yuborish</b>\n\n"
        "Quyidagilardan birini yuboring:\n\n"
        "✏️ <b>Matn</b> — oddiy xabar yozing\n"
        "🖼 <b>Rasm</b> — rasm yuboring (caption bilan yoki bo'lmasdan)\n"
        "🎬 <b>Video</b> — video yuboring\n"
        "📁 <b>Fayl</b> — istalgan fayl yuboring\n"
        "🎤 <b>Ovozli xabar</b> — voice message yuboring\n"
        "⭕ <b>Video xabar</b> — doiraviy video (video note) yuboring",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.broadcast)
async def adm_bc_send(message: Message, state: FSMContext):
    """Barcha foydalanuvchilarga xabar yuboradi."""
    if not await is_admin(message.from_user.id):
        return
    await state.clear()
    uids   = await get_all_user_ids()
    header = "📢 <b>Academia IELTS dan xabar:</b>\n\n"
    sent = failed = 0

    for uid in uids:
        try:
            if message.photo:
                await message.bot.send_photo(
                    uid, message.photo[-1].file_id,
                    caption=header + (message.caption or ""),
                    parse_mode="HTML")
            elif message.video:
                await message.bot.send_video(
                    uid, message.video.file_id,
                    caption=header + (message.caption or ""),
                    parse_mode="HTML")
            elif message.video_note:
                # Doiraviy video (video note) — caption bo'lmaydi
                await message.bot.send_video_note(
                    uid, message.video_note.file_id)
            elif message.voice:
                # Ovozli xabar — caption bo'lmaydi
                await message.bot.send_voice(
                    uid, message.voice.file_id)
            elif message.document:
                await message.bot.send_document(
                    uid, message.document.file_id,
                    caption=header + (message.caption or ""),
                    parse_mode="HTML")
            elif message.animation:
                await message.bot.send_animation(
                    uid, message.animation.file_id,
                    caption=header + (message.caption or ""),
                    parse_mode="HTML")
            elif message.audio:
                await message.bot.send_audio(
                    uid, message.audio.file_id,
                    caption=header + (message.caption or ""),
                    parse_mode="HTML")
            elif message.sticker:
                await message.bot.send_sticker(uid, message.sticker.file_id)
            elif message.text:
                await message.bot.send_message(
                    uid, header + message.text, parse_mode="HTML")
            else:
                await message.forward(uid)
            sent += 1
        except Exception:
            failed += 1

    log.info(f"📢 Broadcast: {sent} yuborildi, {failed} xato")
    await message.answer(
        f"✅ <b>Broadcast tugadi!</b>\n\n"
        f"✔️ Yuborildi: <b>{sent}</b>\n"
        f"❌ Xato: <b>{failed}</b>",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# Kurs qo'shish
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_add")
async def adm_add_start(callback: CallbackQuery, state: FSMContext):
    """Kurs (daraja) qo'shish — markaz faqat Ingliz tili bo'yicha ishlagani
    uchun kategoriya avtomatik tanlanadi, to'g'ridan-to'g'ri nom so'raladi."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.update_data(cat="Ingliz tili")
    await state.set_state(AdminStates.add_name)
    await callback.message.edit_text(
        "➕ <b>Yangi daraja qo'shish</b>\n\n"
        "📘 Kategoriya: <b>Ingliz tili</b>\n\n"
        "Yangi daraja/kurs <b>nomini</b> kiriting:\n"
        "<i>Masalan: Advanced, Business English va h.k.</i>",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.add_name)
async def adm_add_name(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    name = (message.text or "").strip()
    if not name:
        await message.answer("⚠️ Nom bo'sh bo'lmasin.")
        return
    await state.update_data(name=name)
    await state.set_state(AdminStates.add_desc)
    from aiogram.types import InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [_ib("⏭ O'tkazib yuborish", cd="adm_skip_desc")],
        [_ib("❌ Bekor", cd="adm_back")],
    ])
    await message.answer(
        f"✅ Nom: <b>{name}</b>\n\nKurs <b>tavsifini</b> kiriting:",
        reply_markup=kb, parse_mode="HTML",
    )


@router.message(AdminStates.add_desc)
async def adm_add_desc(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await _save_course(message, state, (message.text or "").strip())


@router.callback_query(AdminStates.add_desc, F.data == "adm_skip_desc")
async def adm_skip_desc(callback: CallbackQuery, state: FSMContext):
    await _save_course(callback.message, state, "")
    await callback.answer()


async def _save_course(message, state: FSMContext, desc: str):
    data = await state.get_data()
    cid  = await add_course(data["cat"], data["name"], desc)
    await state.clear()
    emoji = CATEGORY_EMOJI.get(data["cat"], "📚")
    await message.answer(
        f"✅ <b>Kurs qo'shildi!</b>\n{emoji} {data['name']}\n📂 {data['cat']}\n🆔 {cid}",
        reply_markup=admin_main_kb(), parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# Kurs tahrirlash
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_edit")
async def adm_edit_start(callback: CallbackQuery, state: FSMContext):
    """Tahrirlash uchun kurslarni ro'yxatini ko'rsatadi."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    courses = await get_all_courses()
    if not courses:
        await callback.answer("⚠️ Hozircha kurs yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.edit_sel)
    await callback.message.edit_text(
        "✏️ <b>Kurs tahrirlash</b>\n\nQaysi kursni tahrirlaysiz?",
        reply_markup=admin_courses_kb(courses, "edit_sel"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(AdminStates.edit_sel, F.data.startswith("adm_edit_sel:"))
async def adm_edit_sel(callback: CallbackQuery, state: FSMContext):
    cid    = int(callback.data.split(":")[1])
    course = await get_course_by_id(cid)
    if not course:
        await callback.answer("⚠️ Topilmadi!", show_alert=True)
        return
    await state.update_data(edit_id=cid)
    await state.set_state(AdminStates.edit_name)
    await callback.message.edit_text(
        f"✏️ <b>{course['name']}</b>\nJoriy tavsif: {course['description'] or '—'}\n\nYangi <b>nomni</b> kiriting:",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.edit_name)
async def adm_edit_name(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    name = (message.text or "").strip()
    if not name:
        await message.answer("⚠️ Nom bo'sh bo'lmasin.")
        return
    await state.update_data(new_name=name)
    await state.set_state(AdminStates.edit_desc)
    from aiogram.types import InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [_ib("⏭ O'tkazib yuborish", cd="adm_skip_edit_desc")],
        [_ib("❌ Bekor", cd="adm_back")],
    ])
    await message.answer(
        f"✅ Yangi nom: <b>{name}</b>\n\nYangi <b>tavsifni</b> kiriting:",
        reply_markup=kb, parse_mode="HTML",
    )


@router.message(AdminStates.edit_desc)
async def adm_edit_desc(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await _do_edit(message, state, (message.text or "").strip())


@router.callback_query(AdminStates.edit_desc, F.data == "adm_skip_edit_desc")
async def adm_skip_edit_desc(callback: CallbackQuery, state: FSMContext):
    data   = await state.get_data()
    course = await get_course_by_id(data["edit_id"])
    await _do_edit(callback.message, state, course.get("description","") if course else "")
    await callback.answer()


async def _do_edit(message, state: FSMContext, desc: str):
    data = await state.get_data()
    await update_course(data["edit_id"], data["new_name"], desc)
    await state.clear()
    await message.answer(
        f"✅ <b>Kurs yangilandi!</b>\n📚 {data['new_name']}",
        reply_markup=admin_main_kb(), parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# Kurs o'chirish
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_del")
async def adm_del_start(callback: CallbackQuery, state: FSMContext):
    """O'chirish uchun kurs tanlash."""
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    courses = await get_all_courses()
    if not courses:
        await callback.answer("⚠️ Hozircha kurs yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.del_sel)
    await callback.message.edit_text(
        "❌ <b>Kurs o'chirish</b>\n\nQaysi kursni o'chirasiz?",
        reply_markup=admin_courses_kb(courses, "del_sel"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(AdminStates.del_sel, F.data.startswith("adm_del_sel:"))
async def adm_del_sel(callback: CallbackQuery, state: FSMContext):
    cid    = int(callback.data.split(":")[1])
    course = await get_course_by_id(cid)
    if not course:
        await callback.answer("⚠️ Topilmadi!", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        f"⚠️ <b>Rostdan ham o'chirasizmi?</b>\n\n📚 {course['name']}\n📂 {course['category']}",
        reply_markup=admin_confirm_del_kb(cid),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_confirm_del:"))
async def adm_confirm_del(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    cid = int(callback.data.split(":")[1])
    await delete_course(cid)
    await callback.message.edit_text(
        "✅ <b>Kurs o'chirildi!</b>",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer("✅ O'chirildi!")


# ─────────────────────────────────────────────
# Adminlarni boshqarish (faqat SUPER adminlar — .env dagi ADMIN_IDS)
# ─────────────────────────────────────────────
# Xavfsizlik: DB orqali qo'shilgan adminlar botning barcha funksiyalaridan
# foydalana oladi, lekin ular BOSHQA admin qo'sha/o'chira olmaydi — shu
# bilan botni "o'g'irlab olish" xavfi oldini olinadi.

@router.callback_query(F.data == "adm_admins_list")
async def adm_admins_list(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback.from_user.id):
        await callback.answer(
            "❌ Adminlarni boshqarish faqat asosiy adminlarga ruxsat etilgan!",
            show_alert=True)
        return
    await state.clear()
    admins = await get_all_admins()
    text = (
        "👥 <b>Adminlar</b>\n\n"
        + (f"Hozircha {len(admins)} ta qo'shimcha admin bor.\n\n"
           if admins else
           "Hozircha qo'shimcha admin yo'q — faqat asosiy (.env) adminlar bor.\n\n")
        + "➕ Yangi admin qo'shish yoki mavjudini o'chirish uchun "
          "pastdagi tugmalardan foydalaning:"
    )
    await callback.message.edit_text(
        text, reply_markup=admin_list_kb(admins), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "adm_admin_add")
async def adm_admin_add_start(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.admin_add_name)
    await callback.message.edit_text(
        "➕ <b>Yangi admin qo'shish</b>\n\n"
        "1️⃣ Avval yangi adminning <b>ism va familiyasini</b> kiriting:",
        reply_markup=cancel_kb("adm_admins_list"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.admin_add_name, F.text)
async def adm_admin_add_name(message: Message, state: FSMContext):
    if not is_super_admin(message.from_user.id):
        return
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer(
            "⚠️ Ism va familiyani to'liq kiriting.",
            reply_markup=cancel_kb("adm_admins_list"))
        return
    await state.update_data(new_admin_name=name)
    await state.set_state(AdminStates.admin_add_id)
    await message.answer(
        f"👤 Ism: <b>{name}</b>\n\n"
        f"2️⃣ Endi shu odamning <b>Telegram ID</b> raqamini kiriting.\n\n"
        f"<i>Telegram ID ni bilmasangiz, o'sha odam @userinfobot ga "
        f"/start yozib, o'z ID sini bilib olishi mumkin.</i>",
        reply_markup=cancel_kb("adm_admins_list"),
        parse_mode="HTML",
    )


@router.message(AdminStates.admin_add_id, F.text)
async def adm_admin_add_id(message: Message, state: FSMContext):
    if not is_super_admin(message.from_user.id):
        return
    raw = (message.text or "").strip()
    if not raw.lstrip("-").isdigit():
        await message.answer(
            "⚠️ Telegram ID faqat raqamlardan iborat bo'lishi kerak. "
            "Qaytadan kiriting:",
            reply_markup=cancel_kb("adm_admins_list"))
        return

    new_id = int(raw)
    data = await state.get_data()
    name = data.get("new_admin_name", "")
    await state.update_data(new_admin_id=new_id)

    if new_id in cfg.ADMIN_IDS:
        await message.answer(
            "ℹ️ Bu foydalanuvchi allaqachon asosiy (super) admin.",
            reply_markup=admin_main_kb())
        await state.clear()
        return

    await message.answer(
        f"📋 <b>Tekshiring:</b>\n\n"
        f"👤 Ism: <b>{name}</b>\n"
        f"🆔 Telegram ID: <code>{new_id}</code>\n\n"
        f"Shu ma'lumotlar bilan admin qo'shilsinmi?",
        reply_markup=admin_add_confirm_kb(new_id),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("adm_admin_confirm:"))
async def adm_admin_confirm(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    new_id = int(callback.data.split(":")[1])
    data = await state.get_data()
    name = data.get("new_admin_name", "")
    await add_admin(new_id, name, callback.from_user.id)
    await state.clear()

    await callback.message.edit_text(
        f"✅ <b>Yangi admin qo'shildi!</b>\n\n"
        f"👤 {name}\n🆔 <code>{new_id}</code>\n\n"
        f"Endi bu foydalanuvchi botning admin panelidan to'liq "
        f"foydalana oladi.",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
    await callback.answer("✅ Qo'shildi!")


@router.callback_query(F.data.startswith("adm_admin_del:"))
async def adm_admin_del(callback: CallbackQuery):
    if not is_super_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    del_id = int(callback.data.split(":")[1])
    await remove_admin(del_id)
    await callback.answer("✅ Admin o'chirildi!", show_alert=True)

    admins = await get_all_admins()
    text = (
        "👥 <b>Adminlar</b>\n\n"
        + (f"Hozircha {len(admins)} ta qo'shimcha admin bor.\n\n"
           if admins else
           "Hozircha qo'shimcha admin yo'q — faqat asosiy (.env) adminlar bor.\n\n")
        + "➕ Yangi admin qo'shish yoki mavjudini o'chirish uchun "
          "pastdagi tugmalardan foydalaning:"
    )
    await callback.message.edit_text(
        text, reply_markup=admin_list_kb(admins), parse_mode="HTML")
