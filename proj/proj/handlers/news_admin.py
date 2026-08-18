# handlers/news_admin.py — Admin panelda "Yangiliklar" boshqaruvi
#
# Bu yerda admin:
#   - Yangi yangilik qo'shishi mumkin (matn yozib yuboradi)
#   - Mavjud yangiliklar ro'yxatini ko'rib, birma-bir o'chirishi mumkin
#   - Yoki barcha yangiliklarni bir zumda tozalashi mumkin
#
# Qo'shilgan/qolgan yangiliklar avtomatik ravishda:
#   - "ℹ️ Ma'lumot" tugmasida (handlers/start.py)
#   - Academia AI javoblarida (utils/gemini_ai.py)
# ko'rinadi — boshqa hech narsani sozlashning hojati yo'q.

import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from database.db import add_news, get_all_news, delete_news, delete_all_news, is_admin
from keyboards.keyboards import (
    admin_main_kb, admin_news_list_kb, admin_news_confirm_clear_kb, cancel_kb,
)
from states.states import AdminStates

router = Router()
log = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# Yangilik qo'shish
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_news_add")
async def adm_news_add_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AdminStates.news_add)
    await callback.message.edit_text(
        "📰 <b>Yangilik qo'shish</b>\n\n"
        "Yangilik matnini yozib yuboring.\n\n"
        "<i>Masalan: «Denovda birinchi marta IELTS imtihoni Academia "
        "IELTS o'quv markazida bo'lib o'tadi!»</i>\n\n"
        "💡 Matnni qalin qilish uchun &lt;b&gt;so'z&lt;/b&gt; formatidan "
        "foydalanishingiz mumkin.",
        reply_markup=cancel_kb("adm_back"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminStates.news_add, F.text)
async def adm_news_add_receive(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    text = (message.text or "").strip()
    if len(text) < 5:
        await message.answer(
            "⚠️ Kamida 5 ta belgi kiriting.",
            reply_markup=cancel_kb("adm_back"),
        )
        return

    news_id = await add_news(text)
    await state.clear()

    await message.answer(
        f"✅ <b>Yangilik qo'shildi!</b>\n\n"
        f"🆔 ID: <code>{news_id}</code>\n"
        f"📰 {text}\n\n"
        f"Endi bu yangilik \"ℹ️ Ma'lumot\" bo'limida va Academia AI "
        f"javoblarida ham ko'rinadi.",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )


# ─────────────────────────────────────────────
# Yangiliklarni o'chirish
# ─────────────────────────────────────────────

@router.callback_query(F.data == "adm_news_list")
async def adm_news_list(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await state.clear()

    news_items = await get_all_news()
    if not news_items:
        await callback.answer("📭 Hozircha yangilik yo'q!", show_alert=True)
        return

    await callback.message.edit_text(
        "🗑 <b>Yangiliklar ro'yxati</b>\n\n"
        "O'chirish uchun kerakli yangilikni bosing, "
        "yoki barchasini birdaniga tozalang:",
        reply_markup=admin_news_list_kb(news_items),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_news_del:"))
async def adm_news_del(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    try:
        news_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("❌ ID xato!", show_alert=True)
        return

    await delete_news(news_id)
    await callback.answer("✅ O'chirildi!", show_alert=True)

    news_items = await get_all_news()
    if not news_items:
        await callback.message.edit_text(
            "✅ O'chirildi!\n\n📭 Hozircha yangilik yo'q.",
            reply_markup=admin_main_kb(), parse_mode="HTML",
        )
        return

    await callback.message.edit_text(
        "🗑 <b>Yangiliklar ro'yxati</b>\n\n"
        "O'chirish uchun kerakli yangilikni bosing, "
        "yoki barchasini birdaniga tozalang:",
        reply_markup=admin_news_list_kb(news_items),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "adm_news_clear")
async def adm_news_clear(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await callback.message.edit_text(
        "⚠️ <b>Diqqat!</b>\n\n"
        "Haqiqatan ham BARCHA yangiliklarni o'chirmoqchimisiz? "
        "Bu amalni ortga qaytarib bo'lmaydi.",
        reply_markup=admin_news_confirm_clear_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_news_clear_confirm")
async def adm_news_clear_confirm(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    await delete_all_news()
    await callback.answer("✅ Barcha yangiliklar o'chirildi!", show_alert=True)
    await callback.message.edit_text(
        "✅ Barcha yangiliklar o'chirildi.\n\n📭 Hozircha yangilik yo'q.",
        reply_markup=admin_main_kb(),
        parse_mode="HTML",
    )
