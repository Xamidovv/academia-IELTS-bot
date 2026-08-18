# keyboards/keyboards.py
# MUHIM: style parametri HECH QAYERDA ishlatilmaydi
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, WebAppInfo,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from utils.i18n import t
import config as cfg


def _ib(text: str, *, cd: str = None, url: str = None,
        wa: str = None) -> InlineKeyboardButton:
    """InlineKeyboardButton yasash — style YO'Q."""
    if url:
        return InlineKeyboardButton(text=text, url=url)
    if wa:
        return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=wa))
    return InlineKeyboardButton(text=text, callback_data=cd)


# ─────────────────────────────────────────────
# Obuna klaviaturasi
# ─────────────────────────────────────────────

def sub_keyboard(channel_id: str, lang: str = "uz") -> InlineKeyboardMarkup:
    cid = str(channel_id).strip()
    if cid.startswith("http"):
        link = cid
    elif cid.startswith("@"):
        link = f"https://t.me/{cid.lstrip('@')}"
    else:
        link = f"https://t.me/{cid}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(t("subscribe_btn", lang), url=link)],
        [_ib(t("check_btn", lang), cd="check_sub")],
    ])


# ─────────────────────────────────────────────
# Telefon tugmasi (ReplyKeyboard)
# ─────────────────────────────────────────────

def phone_keyboard(lang: str = "uz") -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    b.button(text=t("phone_btn", lang), request_contact=True)
    return b.as_markup(resize_keyboard=True, one_time_keyboard=True)


# ─────────────────────────────────────────────
# Bosh menyu — 2+2+2+1+1 = 8 tugma
# ─────────────────────────────────────────────

def main_menu(lang: str = "uz") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(t("btn_courses",  lang), cd="menu_courses"),
         _ib(t("btn_profile",  lang), cd="menu_profile")],
        [_ib(t("btn_referral", lang), cd="menu_referral"),
         _ib(t("btn_info",     lang), cd="menu_info")],
        [_ib(t("btn_success",  lang), cd="menu_success"),
         _ib(t("btn_trial",    lang), cd="menu_trial")],
        [_ib(t("btn_contact",  lang), cd="menu_contact")],
        [_ib("🤖 Academia AI",         cd="ai_chat_start")],
    ])


# ─────────────────────────────────────────────
# Kurslar
# (Markaz faqat Ingliz tili bo'yicha ishlaydi — yo'nalish tanlash
#  bosqichi olib tashlangan, "Kurslar" tugmasi to'g'ridan-to'g'ri
#  subcourses_kb ni ko'rsatadi)
# ─────────────────────────────────────────────


def subcourses_kb(category: str, courses: list[dict],
                  lang: str = "uz") -> InlineKeyboardMarkup:
    from utils.course_data import get_course_label, get_level_emoji
    rows = []
    pair = []
    for c in courses:
        label = get_course_label(category, c["name"], lang)
        emoji = get_level_emoji(c["name"])
        pair.append(_ib(f"{emoji} {label}", cd=f"course:{c['id']}"))
        if len(pair) == 2:
            rows.append(pair); pair = []
    if pair:
        rows.append(pair)
    rows.append([_ib(t("btn_back", lang), cd="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def trial_levels_kb(category: str, courses: list[dict],
                     lang: str = "uz") -> InlineKeyboardMarkup:
    """Sinov darsi uchun daraja tanlash — subcourses_kb bilan bir xil
    ko'rinishda, lekin alohida callback prefiksi bilan (trial_lvl:),
    shunda oddiy kursga yozilish flow bilan chalkashmaydi."""
    from utils.course_data import get_course_label, get_level_emoji
    rows = []
    pair = []
    for c in courses:
        label = get_course_label(category, c["name"], lang)
        emoji = get_level_emoji(c["name"])
        pair.append(_ib(f"{emoji} {label}", cd=f"trial_lvl:{c['name']}"))
        if len(pair) == 2:
            rows.append(pair); pair = []
    if pair:
        rows.append(pair)
    rows.append([_ib(t("btn_back", lang), cd="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def course_detail_kb(category: str, course_name: str,
                     lang: str = "uz") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(t("btn_enroll", lang), cd=f"enroll:{category}:{course_name}")],
        [_ib(t("btn_back", lang),   cd=f"back_sub:{category}")],
    ])


# ─────────────────────────────────────────────
# Info / Contact
# ─────────────────────────────────────────────

def info_kb(lang: str = "uz") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(f"🗺 {cfg.CENTER_NAME}", url=cfg.GOOGLE_MAPS_URL)],
        [_ib(t("btn_back", lang), cd="back_main")],
    ])


def contact_kb(lang: str = "uz") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib("📢 Telegram", url=cfg.CENTER_CHANNEL),
         _ib("📸 Instagram", url=cfg.CENTER_INSTAGRAM)],
        [_ib(t("btn_website", lang), wa=cfg.WEB_APP_URL_CONTACT)],
        [_ib(t("btn_back", lang), cd="back_main")],
    ])


# ─────────────────────────────────────────────
# Academia AI — suhbat rejimi
# ─────────────────────────────────────────────

def ai_chat_kb(lang: str = "uz") -> InlineKeyboardMarkup:
    _labels = {
        "uz": "🔚 Suhbatni tugatish",
        "ru": "🔚 Завершить чат",
        "en": "🔚 End chat",
    }
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(_labels.get(lang, _labels["uz"]), cd="ai_chat_exit")],
    ])


# ─────────────────────────────────────────────
# Profil
# ─────────────────────────────────────────────

def profile_kb(invite_link: str, lang: str = "uz") -> InlineKeyboardMarkup:
    share_url = f"https://t.me/share/url?url={invite_link}&text=Academia+LC!"
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(t("btn_edit_name", lang),  cd="edit_name"),
         _ib(t("btn_edit_phone", lang), cd="edit_phone")],
        [_ib(t("btn_share", lang), url=share_url)],
        [_ib(t("btn_back", lang), cd="back_main")],
    ])


def cancel_kb(back_cd: str, lang: str = "uz") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(t("btn_cancel", lang), cd=back_cd)]
    ])


# ─────────────────────────────────────────────
# Til tanlash
# ─────────────────────────────────────────────

def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        _ib("🇺🇿 O'zbek", cd="lang:uz"),
        _ib("🇷🇺 Русский", cd="lang:ru"),
        _ib("🇬🇧 English", cd="lang:en"),
    ]])


# ─────────────────────────────────────────────
# Admin
# ─────────────────────────────────────────────

def admin_main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib("➕ Kurs qo'shish",            cd="adm_add")],
        [_ib("✏️ Kurslarni tahrirlash",     cd="adm_edit")],
        [_ib("❌ Kursni o'chirish",          cd="adm_del")],
        [_ib("📊 Foydalanuvchilar",          cd="adm_users")],
        [_ib("📢 Xabar yuborish",            cd="adm_bc")],
        [_ib("🏆 Muvaffaqiyat qo'shish",    cd="adm_succ_add"),
         _ib("🗑 O'chirish",                cd="adm_succ_list")],
        [_ib("📰 Yangilik qo'shish",        cd="adm_news_add"),
         _ib("🗑 Yangiliklarni o'chirish",  cd="adm_news_list")],
        [_ib("👥 Adminlar",                 cd="adm_admins_list")],
        [_ib("🔙 Bosh menu",               cd="back_main")],
    ])


# ─────────────────────────────────────────────
# Admin — Adminlarni boshqarish (faqat super adminlar uchun)
# ─────────────────────────────────────────────

def admin_list_kb(admins: list[dict]) -> InlineKeyboardMarkup:
    rows = [[_ib("➕ Admin qo'shish", cd="adm_admin_add")]]
    for a in admins:
        label = a.get("full_name") or str(a["user_id"])
        rows.append([_ib(f"🗑 {label} ({a['user_id']})", cd=f"adm_admin_del:{a['user_id']}")])
    rows.append([_ib("🔙 Ortga", cd="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_add_confirm_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib("✅ Tasdiqlash", cd=f"adm_admin_confirm:{user_id}"),
         _ib("❌ Bekor qilish", cd="adm_admins_list")],
    ])


# ─────────────────────────────────────────────
# Admin — Yangiliklar
# ─────────────────────────────────────────────

def admin_news_list_kb(news_items: list[dict]) -> InlineKeyboardMarkup:
    """Yangiliklar ro'yxati — har biri o'chirish tugmasi bilan, + hammasini o'chirish."""
    rows = []
    for n in news_items[:30]:
        preview = n["text"]
        # Oddiy ko'rinish uchun HTML teglarini olib tashlaymiz
        for tag in ("<b>", "</b>", "<i>", "</i>"):
            preview = preview.replace(tag, "")
        preview = preview[:40] + ("…" if len(preview) > 40 else "")
        rows.append([_ib(f"🗑 {preview}", cd=f"adm_news_del:{n['id']}")])
    if news_items:
        rows.append([_ib("🧹 Hammasini o'chirish", cd="adm_news_clear")])
    rows.append([_ib("🔙 Ortga", cd="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_news_confirm_clear_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib("✅ Ha, barchasini o'chirish", cd="adm_news_clear_confirm"),
         _ib("❌ Bekor", cd="adm_news_list")],
    ])



def admin_courses_kb(courses: list[dict], action: str) -> InlineKeyboardMarkup:
    from utils.course_data import get_level_emoji
    rows = []
    for c in courses:
        emoji = get_level_emoji(c['name'])
        rows.append([_ib(f"{emoji} {c['name']} [{c['category']}]",
                         cd=f"adm_{action}:{c['id']}")])
    rows.append([_ib("🔙 Ortga", cd="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_confirm_del_kb(cid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib("✅ Ha, o'chirish", cd=f"adm_confirm_del:{cid}"),
         _ib("❌ Bekor",         cd="adm_back")],
    ])


def admin_users_kb(page: int, total_pages: int) -> InlineKeyboardMarkup:
    nav = []
    if page > 0:
        nav.append(_ib("◀️", cd=f"adm_upage:{page-1}"))
    if page < total_pages - 1:
        nav.append(_ib("▶️", cd=f"adm_upage:{page+1}"))
    rows = []
    if nav:
        rows.append(nav)
    rows.append([_ib("📥 Excel yuklash", cd="adm_excel")])
    rows.append([_ib("🔙 Ortga", cd="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─────────────────────────────────────────────
# Admin guruh — lid / referral tasdiqlash
# ─────────────────────────────────────────────

def lid_confirm_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        _ib("✅ Tasdiqlandi",    cd=f"adm_lid_ok:{user_id}"),
        _ib("❌ Tasdiqlanmadi",  cd=f"adm_lid_no:{user_id}"),
    ]])


def trial_confirm_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        _ib("✅ Tasdiqlandi",    cd=f"adm_trial_ok:{user_id}"),
        _ib("❌ Tasdiqlanmadi",  cd=f"adm_trial_no:{user_id}"),
    ]])


def ref_confirm_kb(referrer_id: int, total_bonus: int = 0) -> InlineKeyboardMarkup:
    """
    Admin guruhida referral xabari tagidagi tugmalar:
    - Tasdiqlash (bonus berish) — faqat tasdiq uchun
    - Mukofotni oylik to'lovga o'tkazish — balansni oylik to'lovga hisoblaymiz
    """
    bonus_label = f"✅ Tasdiqlash ({total_bonus:,} so'm)" if total_bonus else "✅ Tasdiqlash"
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib(bonus_label,                    cd=f"adm_ref_ok:{referrer_id}")],
        [_ib("💳 Mukofotni to'lovga o'tkazish", cd=f"adm_ref_use:{referrer_id}")],
    ])


# ─────────────────────────────────────────────
# Muvaffaqiyatlar sahifasi
# ─────────────────────────────────────────────

def success_add_choice_kb() -> InlineKeyboardMarkup:
    """Muvaffaqiyat qo'shishda usul tanlash: yangi yaratish yoki tayyor post."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [_ib("✏️ Yangi yaratish",    cd="adm_succ_new")],
        [_ib("📎 Tayyorini qo'yish", cd="adm_succ_ready")],
        [_ib("🔙 Ortga",             cd="adm_back")],
    ])


def success_nav_kb(cur: int, total: int, lang: str = "uz") -> InlineKeyboardMarkup:
    """Muvaffaqiyatlar sahifasi — oldingi/keyingi + orqaga."""
    from utils.i18n import t
    nav = []
    if cur > 0:
        nav.append(_ib(t("success_nav_prev", lang), cd=f"succ_page:{cur-1}"))
    nav.append(_ib(t("success_counter", lang, cur=cur+1, total=total), cd="succ_noop"))
    if cur < total - 1:
        nav.append(_ib(t("success_nav_next", lang), cd=f"succ_page:{cur+1}"))
    rows = []
    if total > 1:
        rows.append(nav)
    rows.append([_ib(t("btn_back", lang), cd="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def success_empty_kb(lang: str = "uz") -> InlineKeyboardMarkup:
    from utils.i18n import t
    return InlineKeyboardMarkup(inline_keyboard=[[
        _ib(t("btn_back", lang), cd="back_main")
    ]])


# ─────────────────────────────────────────────
# Sinov darsi
# ─────────────────────────────────────────────

def trial_cancel_kb(lang: str = "uz") -> InlineKeyboardMarkup:
    from utils.i18n import t
    return InlineKeyboardMarkup(inline_keyboard=[[
        _ib(t("btn_cancel", lang), cd="back_main")
    ]])
