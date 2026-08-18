# config.py — Bot sozlamalari (.env fayldan o'qiladi)
import os
from dotenv import load_dotenv

# .env faylni yuklash
load_dotenv()

def _req(key: str) -> str:
    """Majburiy o'zgaruvchi — yo'q bo'lsa xato chiqaradi."""
    val = os.getenv(key, "").strip()
    if not val:
        raise RuntimeError(f"❌ .env faylda '{key}' topilmadi! Iltimos to'ldiring.")
    return val

def _opt(key: str, default: str = "") -> str:
    """Ixtiyoriy o'zgaruvchi."""
    return os.getenv(key, default).strip()

def _int(key: str, default: int = 0) -> int:
    try:
        return int(os.getenv(key, str(default)).strip())
    except ValueError:
        return default

def _int_list(key: str) -> list[int]:
    """Vergul bilan ajratilgan int ro'yxat. Masalan: 123456789,987654321"""
    raw = os.getenv(key, "").strip()
    result = []
    for part in raw.split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            result.append(int(part))
    return result

# ─────────────────────────────────────────────
# Asosiy sozlamalar
# ─────────────────────────────────────────────
BOT_TOKEN             = _req("BOT_TOKEN")

# ─── Web server (Render / Railway uchun) ───────────────────────────────
# Render/Railway muhitida WEBHOOK_URL avtomatik o'rnatiladi.
# Masalan: https://your-app.onrender.com
# Bo'sh bo'lsa — polling rejimi ishlatiladi (lokal ishlab chiqish uchun).
WEBHOOK_URL  = _opt("WEBHOOK_URL", "")
SERVER_PORT  = int(os.getenv("PORT", "8000"))          # Render PORT o'zgaruvchisini ishlatadi
WEBHOOK_PATH = _opt("WEBHOOK_PATH", "/webhook/bot")
ADMIN_IDS             = _int_list("ADMIN_IDS")
CHANNEL_ID            = _req("CHANNEL_ID")
ADMIN_GROUP_ID        = _int("ADMIN_GROUP_ID", -123456789)

# ─── Forum guruh Topic (mavzu) ID lari ─────────────────────────────────
def _opt_int(key: str):
    """Ixtiyoriy int — .env da bo'sh yoki yo'q bo'lsa None qaytaradi
    (shunda xabar guruhning asosiy/General bo'limiga tushadi)."""
    raw = os.getenv(key, "").strip()
    return int(raw) if raw.lstrip("-").isdigit() else None

TOPIC_NEW_USER = _opt_int("TOPIC_NEW_USER")   # Yangi foydalanuvchi
TOPIC_REFERRAL = _opt_int("TOPIC_REFERRAL")   # Referral (do'st taklif)
TOPIC_COURSE   = _opt_int("TOPIC_COURSE")     # Kursga yozilish
TOPIC_TRIAL    = _opt_int("TOPIC_TRIAL")      # Sinov darsi
TOPIC_HELP     = _opt_int("TOPIC_HELP")       # Yordam / savol
BOT_USERNAME          = _opt("BOT_USERNAME", "academiasupportbot")
REFERRAL_BONUS_AMOUNT = _int("REFERRAL_BONUS_AMOUNT", 10_000)

# ─────────────────────────────────────────────
# Fayl yo'llari
# ─────────────────────────────────────────────
DB_PATH       = _opt("DB_PATH",    "academia.db")
LOG_FILE      = _opt("LOG_FILE",   "academia_bot.log")

# ─────────────────────────────────────────────
# Markaz ma'lumotlari
# ─────────────────────────────────────────────
CENTER_NAME      = _opt("CENTER_NAME",      "Academia IELTS")
CENTER_PHONE     = _opt("CENTER_PHONE",     "+998 99 123 09 90")
CENTER_ADDRESS   = _opt("CENTER_ADDRESS",   "Sh.Rashidov ko'chasi, 273A, Denau")
CENTER_INSTAGRAM = _opt("CENTER_INSTAGRAM", "https://www.instagram.com/academia_denau/")
CENTER_CHANNEL   = _opt("CENTER_CHANNEL",   "https://t.me/academiaLC")
CENTER_ADMIN     = _opt("CENTER_ADMIN",     "@academia0990")
GOOGLE_MAPS_URL  = _opt("GOOGLE_MAPS_URL",  "https://maps.app.goo.gl/rjKTmyo6c5ZWJjyx8")
YANDEX_MAPS_URL  = _opt("YANDEX_MAPS_URL",  "https://goo.gl/maps/GVkNLK6F9G1VW5wz6")

# ─────────────────────────────────────────────
# Web App URL lari
# ─────────────────────────────────────────────
WEB_APP_URL_CONTACT = _opt("WEB_APP_URL_CONTACT", "https://mylink.asia/academia")

# ─────────────────────────────────────────────
# Gemini AI (Academia AI suhbat va /start salomlashuvi uchun)
# ─────────────────────────────────────────────
GEMINI_API_KEY = _opt("GEMINI_API_KEY", "")
# "gemini-flash-latest" — Google'ning avtomatik yangilanadigan псевдонимi.
# gemini-2.0-flash kabi qattiq yozilgan model nomlari vaqti-vaqti bilan
# butunlay o'chirib tashlanadi (masalan, gemini-2.0-flash 2026-06-01 da
# to'xtatildi), shuning uchun "latest" alias ishlatish tavsiya etiladi —
# u har doim joriy, ishlaydigan modelga ko'rsatadi.
GEMINI_MODEL   = _opt("GEMINI_MODEL",   "gemini-2.5-flash-lite")

# Tayyor post caption'ini "yangi yaratish" bilan bir xil formatga
# keltirish (maydonlarga ajratish) uchun alohida AI kaliti — asosiy
# GEMINI_API_KEY (chat/salomlashuv) bilan kvotani baham ko'rmasligi uchun.
# Bo'sh qoldirilsa, GEMINI_API_KEY ishlatiladi.
GEMINI_API_KEY_FORMAT = _opt("GEMINI_API_KEY_FORMAT", "") or GEMINI_API_KEY
