# handlers/referral.py
import logging
import aiosqlite
from datetime import datetime, timezone, timedelta
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import config as cfg
from database.db import (
    get_or_create_referral_code, get_referral_stats,
    get_user_by_referral_code, apply_referral, get_user, get_user_lang,
    get_referral_history, reset_bonus_balance,
    set_referral_msg_id, get_referral_msg_id,
)
from keyboards.keyboards import ref_confirm_kb

router = Router()
log = logging.getLogger(__name__)
TZ = timezone(timedelta(hours=5))


# ─────────────────────────────────────────────
# Referral menyu
# ─────────────────────────────────────────────

def _ref_text(lang: str, link: str, stats: dict, history: list) -> str:
    bal = f"{stats['current_balance']:,}".replace(",", " ")
    bon = f"{cfg.REFERRAL_BONUS_AMOUNT:,}"

    hist_lines = ""
    if history:
        rows = []
        for i, h in enumerate(history[:10], 1):
            name = f"{h.get('first_name') or ''} {h.get('last_name') or ''}".strip() or "Noma'lum"
            un   = f" (@{h['username']})" if h.get("username") else ""
            date = (h.get("created_at") or "")[:10]
            rows.append(f"  {i}. {name}{un} — <b>{h['bonus']:,} so'm</b> ({date})")
        hist_lines = "\n" + "\n".join(rows)

    if lang == "ru":
        hist_ru = ""
        if history:
            rows = []
            for i, h in enumerate(history[:10], 1):
                name = f"{h.get('first_name') or ''} {h.get('last_name') or ''}".strip() or "Неизвестно"
                un   = f" (@{h['username']})" if h.get("username") else ""
                date = (h.get("created_at") or "")[:10]
                rows.append(f"  {i}. {name}{un} — <b>{h['bonus']:,} сум</b> ({date})")
            hist_ru = "\n" + "\n".join(rows)
        return (
            f"🎁 <b>Реферальная программа</b>\n\n"
            f"👥 Приглашайте друзей и получайте бонусы!\n\n"
            f"🔗 <b>Ваша личная ссылка:</b>\n<code>{link}</code>\n\n"
            f"📤 Нажмите кнопку ниже, чтобы отправить ссылку другу.\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"📊 Приглашено: <b>{stats['invited_count']} чел.</b>\n"
            f"💰 Всего заработано: <b>{stats['total_earned']:,} сум</b>\n"
            f"💳 Текущий баланс: <b>{bal} сум</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"ℹ️ <b>Как работает:</b>\n"
            f"1️⃣ Поделитесь своей ссылкой с другом\n"
            f"2️⃣ Друг регистрируется по вашей ссылке\n"
            f"3️⃣ Друг отправляет заявку на любой курс\n"
            f"4️⃣ Вам начисляется <b>{bon} сум</b> бонус! 🎉"
            + (f"\n\n👥 <b>Список приглашённых:</b>{hist_ru}" if hist_ru else "")
        )
    elif lang == "en":
        hist_en = ""
        if history:
            rows = []
            for i, h in enumerate(history[:10], 1):
                name = f"{h.get('first_name') or ''} {h.get('last_name') or ''}".strip() or "Unknown"
                un   = f" (@{h['username']})" if h.get("username") else ""
                date = (h.get("created_at") or "")[:10]
                rows.append(f"  {i}. {name}{un} — <b>{h['bonus']:,} UZS</b> ({date})")
            hist_en = "\n" + "\n".join(rows)
        return (
            f"🎁 <b>Referral Program</b>\n\n"
            f"👥 Invite friends and earn bonuses!\n\n"
            f"🔗 <b>Your personal link:</b>\n<code>{link}</code>\n\n"
            f"📤 Press the button below to send your link to a friend.\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"📊 Invited: <b>{stats['invited_count']} people</b>\n"
            f"💰 Total earned: <b>{stats['total_earned']:,} UZS</b>\n"
            f"💳 Current balance: <b>{bal} UZS</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"ℹ️ <b>How it works:</b>\n"
            f"1️⃣ Share your link with a friend\n"
            f"2️⃣ Friend registers via your link\n"
            f"3️⃣ Friend applies for any course\n"
            f"4️⃣ You receive <b>{bon} UZS</b> bonus! 🎉"
            + (f"\n\n👥 <b>Invited list:</b>{hist_en}" if hist_en else "")
        )
    else:
        return (
            f"🎁 <b>Referral Dasturi</b>\n\n"
            f"👥 Do'stlaringizni taklif qiling va bonus oling!\n\n"
            f"🔗 <b>Sizning shaxsiy havolangiz:</b>\n<code>{link}</code>\n\n"
            f"📤 Pastdagi tugmani bosib havolani do'stingizga yuboring.\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"📊 Taklif qilganlar: <b>{stats['invited_count']} kishi</b>\n"
            f"💰 Jami bonus: <b>{stats['total_earned']:,} so'm</b>\n"
            f"💳 Joriy balans: <b>{bal} so'm</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"ℹ️ <b>Qanday ishlaydi:</b>\n"
            f"1️⃣ Havolangizni do'stingizga yuboring\n"
            f"2️⃣ Do'stingiz shu havola orqali ro'yxatdan o'tadi\n"
            f"3️⃣ Do'stingiz ixtiyoriy kursga yozilish so'rovini yuboradi\n"
            f"4️⃣ Sizga <b>{bon} so'm</b> bonus hisoblanadi! 🎉"
            + (f"\n\n👥 <b>Taklif qilganlar ro'yxati:</b>{hist_lines}" if hist_lines else "")
        )


@router.callback_query(F.data == "menu_referral")
async def menu_referral(callback: CallbackQuery):
    uid     = callback.from_user.id
    lang    = await get_user_lang(uid)
    code    = await get_or_create_referral_code(uid)
    stats   = await get_referral_stats(uid)
    history = await get_referral_history(uid)
    link    = f"https://t.me/{cfg.BOT_USERNAME}?start=ref_{code}"

    share_texts = {
        "uz": (
            "🎓 Salom! Seni Academia IELTS o'quv markaziga taklif qilmoqchiman!\n\n"
            "✅ Beginner'dan IELTS Foundation'gacha — barcha darajalar mavjud\n"
            "✅ Malakali o'qituvchilar va zamonaviy metodika\n"
            "✅ Bepul sinov darsiga yozilish imkoniyati\n\n"
            "👇 Botga o'tib, ixtiyoriy kursga yozil:"
        ),
        "ru": (
            "🎓 Привет! Приглашаю тебя в учебный центр Academia IELTS!\n\n"
            "✅ Все уровни от Beginner до IELTS Foundation\n"
            "✅ Квалифицированные преподаватели и современная методика\n"
            "✅ Запись на бесплатный пробный урок\n\n"
            "👇 Перейдите в бота и запишитесь на выбранный курс:"
        ),
        "en": (
            "🎓 Hi! I'm inviting you to Academia IELTS learning center!\n\n"
            "✅ All levels from Beginner to IELTS Foundation\n"
            "✅ Qualified teachers and modern methodology\n"
            "✅ Free trial lesson available\n\n"
            "👇 Go to the bot and sign up for a course of your choice:"
        ),
    }
    share_text = share_texts.get(lang, share_texts["uz"])
    import urllib.parse
    share_url = f"https://t.me/share/url?url={urllib.parse.quote(link)}&text={urllib.parse.quote(share_text)}"

    btn_share = "📤 Do'stga yuborish" if lang == "uz" else ("📤 Поделиться с другом" if lang == "ru" else "📤 Share with friend")
    btn_back  = "🔙 Ortga" if lang == "uz" else ("🔙 Назад" if lang == "ru" else "🔙 Back")

    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=btn_share, url=share_url)],
        [InlineKeyboardButton(text=btn_back, callback_data="back_main")],
    ])
    await callback.message.edit_text(
        _ref_text(lang, link, stats, history),
        reply_markup=markup,
        parse_mode="HTML",
    )
    await callback.answer()


# ─────────────────────────────────────────────
# Referral orqali kelish (/start ref_KOD)
# ─────────────────────────────────────────────

async def process_referral(new_uid: int, code: str) -> int | None:
    """Yangi foydalanuvchi ref_ orqali kelganda referrer_id qaytaradi."""
    referrer = await get_user_by_referral_code(code)
    if not referrer:
        return None
    if referrer["user_id"] == new_uid:
        return None   # O'z havolasi
    existing = await get_user(new_uid)
    if existing:
        return None   # Allaqachon ro'yxatdan o'tgan
    return referrer["user_id"]


async def finalize_referral(new_uid: int, referrer_id: int, bot):
    """
    Do'st kursga yozilish so'rovini yuborgandan keyin chaqiriladi.
    Guruhda referrer uchun BITTA xabar bo'ladi — yangi do'st kelganda
    o'sha xabar EDIT qilinadi (yangi qo'shiladi). Bonus faqat admin
    'Tasdiqlash' tugmasini bosganda beriladi.
    """
    from database.db import (
        get_referral_history, get_referral_msg_id, set_referral_msg_id,
    )

    new_user  = await get_user(new_uid)
    ref_user  = await get_user(referrer_id)
    ref_stats = await get_referral_stats(referrer_id)
    now       = datetime.now(TZ)

    if not new_user or not ref_user:
        return

    # Bu do'stni "tasdiq kutilmoqda" holda referral_history ga qo'shamiz (bonus=0)
    async with aiosqlite.connect(cfg.DB_PATH) as _db:
        cur = await _db.execute(
            "SELECT id FROM referral_history WHERE referrer_id=? AND invited_id=?",
            (referrer_id, new_uid))
        if not await cur.fetchone():
            await _db.execute(
                "INSERT INTO referral_history (referrer_id, invited_id, bonus) VALUES (?,?,?)",
                (referrer_id, new_uid, 0))
            await _db.commit()

    # Referral tarixini olamiz
    history  = await get_referral_history(referrer_id)
    ref_name = f"{ref_user['first_name']} {ref_user['last_name']}".strip()
    ref_un   = f"@{ref_user['username']}" if ref_user.get("username") else "Yo'q"
    new_name = f"{new_user['first_name']} {new_user['last_name']}".strip()
    bonus    = cfg.REFERRAL_BONUS_AMOUNT

    # Taklif qilinganlar ro'yxati
    invited_lines = ""
    for i, h in enumerate(history[:20], 1):
        h_name = f"{h.get('first_name','') or ''} {h.get('last_name','') or ''}".strip() or "Noma'lum"
        h_un   = f" (@{h['username']})" if h.get("username") else ""
        h_date = (h.get("created_at") or "")[:10]
        invited_lines += f"\n  {i}. {h_name}{h_un} — {h_date}"

    total_bonus = len(history) * bonus
    now = datetime.now(TZ)

    admin_txt = (
        f"🎁 <b>Referral ro'yxati</b>\n"
        f"📅 Oxirgi yangilanish: {now.strftime('%d.%m.%Y  %H:%M')}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>Taklif qiluvchi:</b>\n"
        f"  {ref_name}\n"
        f"  📱 {ref_user['phone']} | {ref_un}\n"
        f"  🆔 <code>{referrer_id}</code>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>Taklif qilinganlar ({len(history)} kishi):</b>"
        f"{invited_lines}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💰 Umumiy to'lanmagan bonus: <b>{total_bonus:,} so'm</b>\n"
        f"⏳ <i>Admin tasdiqlagunga qadar bonus ushlab turiladi.</i>"
    )

    # Guruhda allaqachon bu referrer uchun xabar bormi? — edit qilamiz
    existing_msg_id = await get_referral_msg_id(referrer_id)
    sent_msg_id = 0
    try:
        if existing_msg_id:
            await bot.edit_message_text(
                chat_id=cfg.ADMIN_GROUP_ID,
                message_id=existing_msg_id,
                text=admin_txt,
                reply_markup=ref_confirm_kb(referrer_id, total_bonus),
                parse_mode="HTML",
            )
            sent_msg_id = existing_msg_id
        else:
            sent = await bot.send_message(
                chat_id=cfg.ADMIN_GROUP_ID,
                text=admin_txt,
                reply_markup=ref_confirm_kb(referrer_id, total_bonus),
                parse_mode="HTML",
                message_thread_id=cfg.TOPIC_REFERRAL,
            )
            sent_msg_id = sent.message_id
    except Exception as e:
        log.error(f"Referral guruh xabari xato: {e}")
        try:
            sent = await bot.send_message(
                chat_id=cfg.ADMIN_GROUP_ID,
                text=admin_txt,
                reply_markup=ref_confirm_kb(referrer_id, total_bonus),
                parse_mode="HTML",
                message_thread_id=cfg.TOPIC_REFERRAL,
            )
            sent_msg_id = sent.message_id
        except Exception as e2:
            log.error(f"Referral yangi xabar ham xato: {e2}")

    if sent_msg_id:
        await set_referral_msg_id(referrer_id, sent_msg_id)

    # Taklif qilganga shaxsiy xabar — bu do'st haqida
    try:
        lang = ref_user.get("lang") or "uz"
        if lang == "ru":
            msg = (
                f"🎉 <b>Ваш друг {new_name} записался на курс!</b>\n\n"
                f"⏳ Бонус <b>{bonus:,} сум</b> будет зачислен после "
                f"подтверждения администратором."
            )
        elif lang == "en":
            msg = (
                f"🎉 <b>Your friend {new_name} applied for a course!</b>\n\n"
                f"⏳ Bonus <b>{bonus:,} UZS</b> will be credited after "
                f"admin confirmation."
            )
        else:
            msg = (
                f"🎉 <b>Do'stingiz {new_name} kursga yozilish so'rovini yubordi!</b>\n\n"
                f"⏳ <b>{bonus:,} so'm</b> bonus admin tasdiqlashidan keyin "
                f"balansingizga o'tadi."
            )
        await bot.send_message(chat_id=referrer_id, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"Referral shaxsiy xabar xato: {e}")

    log.info(f"🎁 Referral yangilandi: {referrer_id}→{new_uid} | {bonus:,} so'm (tasdiq kutilmoqda)")

    new_user  = await get_user(new_uid)
    ref_user  = await get_user(referrer_id)

    # Taklif qilganga shaxsiy xabar — do'stining ismi va bonus berildi
    try:
        lang = (ref_user.get("lang") or "uz") if ref_user else "uz"
        new_name = f"{new_user['first_name']} {new_user['last_name']}".strip() if new_user else "Do'stingiz"
        if lang == "ru":
            msg = (
                f"🎉 <b>Поздравляем! Бонус начислен!</b>\n\n"
                f"👤 Ваш друг <b>{new_name}</b> записался на курс!\n\n"
                f"💰 <b>+{bonus:,} сум</b> добавлено на ваш бонусный счёт.\n\n"
                f"Продолжайте приглашать друзей и зарабатывайте больше! 🚀"
            )
        elif lang == "en":
            msg = (
                f"🎉 <b>Congratulations! Bonus credited!</b>\n\n"
                f"👤 Your friend <b>{new_name}</b> applied for a course!\n\n"
                f"💰 <b>+{bonus:,} UZS</b> added to your bonus balance.\n\n"
                f"Keep inviting friends and earn more! 🚀"
            )
        else:
            msg = (
                f"🎉 <b>Tabriklaymiz! Bonus hisoblandi!</b>\n\n"
                f"👤 Do'stingiz <b>{new_name}</b> kursga yozilish so'rovini yubordi!\n\n"
                f"💰 <b>+{bonus:,} so'm</b> bonus balansingizga qo'shildi.\n\n"
                f"Do'stlaringizni taklif qilishda davom eting va ko'proq bonus oling! 🚀"
            )
        await bot.send_message(chat_id=referrer_id, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"Referral shaxsiy xabar xato: {e}")

    log.info(f"🎁 Referral bonus: {referrer_id}→{new_uid} | {bonus:,} so'm")

    log.info(f"🎁 Referral: {referrer_id}→{new_uid} | {bonus} so'm")


# ─────────────────────────────────────────────
# Admin — referral qabul qilish (guruhdan keladi)
# ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("adm_ref_ok:"))
async def ref_ok(callback: CallbackQuery):
    """Admin 'Tasdiqlash' tugmasini bosdi — bonus hisoblanadi."""
    user = callback.from_user
    who  = f"@{user.username}" if user.username else (
        f"{user.first_name or ''} {user.last_name or ''}".strip() or str(user.id))

    old = callback.message.text or ""
    if "✅ Tasdiqlandi" in old:
        await callback.answer("⚠️ Allaqachon tasdiqlangan!", show_alert=True)
        return

    try:
        referrer_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("❌ Xato: referrer_id topilmadi", show_alert=True)
        return

    # Hali tasdiqlanmagan (referral_history da bonus=0 bo'lgan) yozuvlar sonini olamiz
    history = await get_referral_history(referrer_id)
    bonus   = cfg.REFERRAL_BONUS_AMOUNT

    # Faqat hali 0 so'm bilan yozilgan (tasdiqlanmagan) yozuvlarga bonus qo'shamiz
    pending = [h for h in history if (h.get("bonus") or 0) == 0]
    total   = len(pending) * bonus

    if not pending:
        await callback.answer("⚠️ Tasdiqlanadigan yangi referral yo'q!", show_alert=True)
        return

    # Har bir tasdiqlanmagan do'st uchun bonusni DB ga yozamiz
    # aiosqlite modul
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        for h in pending:
            # referral_history dagi bonus ni yangilaymiz
            await db.execute(
                "UPDATE referral_history SET bonus=? WHERE referrer_id=? AND invited_id=? AND bonus=0",
                (bonus, referrer_id, h.get("invited_id", 0)))
        # referrer ning balansini oshiramiz
        await db.execute(
            "UPDATE users SET bonus_balance=bonus_balance+? WHERE user_id=?",
            (total, referrer_id))
        await db.commit()

    new_text = old + f"\n\n✅ <b>{who}</b> tasdiqladi — {total:,} so'm bonus hisoblandi"
    try:
        await callback.message.edit_text(
            new_text, parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="💳 To'lovga o'tkazish", callback_data=f"adm_ref_use:{referrer_id}"),
            ]])
        )
    except Exception as e:
        log.error(f"ref_ok edit xato: {e}")

    # Foydalanuvchiga shaxsiy xabar
    try:
        ref_user_data = await get_user(referrer_id)
        lang = (ref_user_data.get("lang") or "uz") if ref_user_data else "uz"
        full = f"{ref_user_data['first_name']} {ref_user_data['last_name']}".strip() if ref_user_data else ""
        from utils.i18n import t as _t
        msg = _t("notify_ref_ok", lang, full=full)
        await callback.bot.send_message(chat_id=referrer_id, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"ref_ok user xabari xato: {e}")

    await callback.answer(f"✅ Tasdiqlandi! {total:,} so'm bonus hisoblandi.")


@router.callback_query(F.data.startswith("adm_ref_use:"))
async def ref_use(callback: CallbackQuery):
    """Admin 'Mukofotni to'lovga o'tkazish' tugmasini bosdi — balans 0 ga tushadi."""
    user = callback.from_user
    who  = f"@{user.username}" if user.username else (
        f"{user.first_name or ''} {user.last_name or ''}".strip() or str(user.id))

    old = callback.message.text or ""
    if "💳 To'lovga o'tkazildi" in old:
        await callback.answer("⚠️ Allaqachon to'lovga o'tkazilgan!", show_alert=True)
        return

    try:
        referrer_id = int(callback.data.split(":")[1])
    except (IndexError, ValueError):
        await callback.answer("❌ Xato: referrer_id topilmadi", show_alert=True)
        return

    ref_user_data = await get_user(referrer_id)
    balance = (ref_user_data.get("bonus_balance") or 0) if ref_user_data else 0

    await reset_bonus_balance(referrer_id)

    new_text = old + f"\n\n💳 <b>{who}</b> mukofotni oylik to'lovga o'tkazdi — {balance:,} so'm"
    try:
        await callback.message.edit_text(new_text, parse_mode="HTML", reply_markup=None)
    except Exception as e:
        log.error(f"ref_use edit xato: {e}")

    # Foydalanuvchiga xabar
    try:
        lang = (ref_user_data.get("lang") or "uz") if ref_user_data else "uz"
        full = f"{ref_user_data['first_name']} {ref_user_data['last_name']}".strip() if ref_user_data else ""
        if lang == "ru":
            msg = f"💳 <b>Ваш бонус {balance:,} сум переведён в счёт оплаты!</b>\n\n{full}, спасибо за активность! 🙏"
        elif lang == "en":
            msg = f"💳 <b>Your bonus {balance:,} UZS has been applied to your payment!</b>\n\nThank you, {full}! 🙏"
        else:
            msg = f"💳 <b>{full}, mukofotingiz {balance:,} so'm oylik to'lovga o'tkazildi!</b>\n\nFaolligingiz uchun rahmat! 🙏"
        await callback.bot.send_message(chat_id=referrer_id, text=msg, parse_mode="HTML")
    except Exception as e:
        log.error(f"ref_use user xabari xato: {e}")

    await callback.answer(f"💳 {balance:,} so'm to'lovga o'tkazildi!")
