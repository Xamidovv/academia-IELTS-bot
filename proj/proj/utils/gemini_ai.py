# utils/gemini_ai.py — Gemini AI integratsiyasi (google-generativeai)
#
# Uch vazifa:
#  1) generate_welcome()             — /start bosilganda iliq salomlashuv
#  2) chat_reply()                   — "Academia AI" suhbat rejimi
#  3) extract_success_story_fields() — "tayyor post" => tuzilgan format
#
# Xato turlari va ularga javob:
#   429 quota  — bepul limit tugadi, Google'ning kutish vaqtini kutib qayta uradi
#   503 unavailable — Google'ning o'zi vaqtincha band, 5-10s kutib qayta uradi
#   Boshqa xato — None qaytadi (foydalanuvchiga xato xabari chiqadi)

import asyncio
import json
import logging
import re
from typing import Optional

import config as cfg
from utils.course_data import CATEGORIES, SUBCATEGORIES

log = logging.getLogger(__name__)

_model = None
_init_tried = False
_format_model = None
_format_init_tried = False
_GENERATION_CONFIG = {"temperature": 0.3}
_MAX_RETRY_WAIT = 20.0


def _get_model():
    global _model, _init_tried
    if _model is not None:
        return _model
    if _init_tried:
        return None
    _init_tried = True

    if not cfg.GEMINI_API_KEY:
        log.warning("⚠️ GEMINI_API_KEY sozlanmagan — AI o'chirilgan.")
        return None

    try:
        import google.generativeai as genai
        genai.configure(api_key=cfg.GEMINI_API_KEY)
        _model = genai.GenerativeModel(
            cfg.GEMINI_MODEL,
            generation_config=_GENERATION_CONFIG,
        )
        log.info("✅ Gemini ishga tushdi.")
        return _model
    except Exception as e:
        log.error(f"❌ Gemini ishga tushmadi: {e}")
        return None


def is_available() -> bool:
    return _get_model() is not None


def _get_format_model():
    """Tayyor post caption'ini maydonlarga ajratish uchun ALOHIDA kalit/model.

    Asosiy Gemini (chat/salomlashuv) bilan bir xil kvotani band qilmasligi
    uchun cfg.GEMINI_API_KEY_FORMAT ishlatiladi (bo'sh bo'lsa config.py
    darajasida avtomatik GEMINI_API_KEY'ga tushib qoladi).
    """
    global _format_model, _format_init_tried
    if _format_model is not None:
        return _format_model
    if _format_init_tried:
        return None
    _format_init_tried = True

    api_key = getattr(cfg, "GEMINI_API_KEY_FORMAT", "") or cfg.GEMINI_API_KEY
    if not api_key:
        log.warning("⚠️ GEMINI_API_KEY_FORMAT (yoki GEMINI_API_KEY) sozlanmagan — "
                    "tayyor post formatlash AI'si o'chirilgan.")
        return None

    try:
        import google.generativeai as genai
        _format_model = genai.GenerativeModel(
            cfg.GEMINI_MODEL,
            generation_config=_GENERATION_CONFIG,
        )
        log.info("✅ Gemini (format AI, alohida key) ishga tushdi.")
        return _format_model
    except Exception as e:
        log.error(f"❌ Gemini (format AI) ishga tushmadi: {e}")
        return None


def _activate_key(api_key: str) -> bool:
    """google-generativeai SDK kaliti GLOBAL bo'lgani uchun (per-model emas),
    har bir haqiqiy API chaqiruvidan oldin kerakli kalitni faollashtiramiz.
    Shu tarzda bitta jarayonda ikkita turli kalit (asosiy va 'format')
    xavfsiz almashtirilib ishlatiladi."""
    if not api_key:
        return False
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        return True
    except Exception as e:
        log.error(f"❌ Gemini kalitini faollashtirishda xato: {e}")
        return False


def _extract_retry_delay(exc: Exception, default: float = 15.0) -> float:
    """Google xato matnidan 'retry_delay { seconds: N }' qiymatini ajratib oladi."""
    try:
        m = re.search(r"seconds:\s*(\d+)", str(exc))
        if m:
            return min(float(m.group(1)), _MAX_RETRY_WAIT)
    except Exception:
        pass
    return default


def _is_retryable(exc: Exception) -> tuple[bool, float]:
    """
    Xato qayta urinishga loyiqmi?
    Exception class nomi HAM, matni HAM tekshiriladi — turli SDK versiyalari
    turli formatda xato qaytarishi mumkin.
    """
    cls_name = type(exc).__name__          # masalan "ResourceExhausted"
    msg      = str(exc).lower()            # kichik harfga o'tkazib taqqoslaymiz

    # 429 / kvota tugadi / ResourceExhausted
    if ("resourceexhausted" in cls_name.lower() or
            "429" in msg or
            "quota" in msg or
            "resource_exhausted" in msg or
            "resourceexhausted" in msg):
        delay = _extract_retry_delay(exc, default=5.0)
        return True, delay

    # 503 / 502 — Google serveri vaqtincha band
    if ("unavailable" in cls_name.lower() or
            "serviceunavailable" in cls_name.lower() or
            "503" in msg or "502" in msg or
            "unavailable" in msg or
            "high demand" in msg or
            "try again" in msg):
        return True, 5.0

    return False, 0.0


async def _call_with_retry(coro_factory, _retries_left: int = 1):
    """
    Gemini so'rovini bajaradi. Faqat vaqtinchalik xatolarda (429, 503) bir
    marta qayta uradi. Throttle (interval kutish) olib tashlandi — u sekinlikka
    sabab bo'lardi va bepul limitni himoya qilish uchun aslida shart emas
    (Google o'zi xato qaytaradi).
    """
    try:
        return await coro_factory()
    except Exception as e:
        retryable, delay = _is_retryable(e)
        if not retryable or _retries_left <= 0:
            raise
        log.warning(f"⏳ Gemini vaqtinchalik xato ({type(e).__name__}), "
                    f"{delay:.0f}s kutib qayta urinilmoqda...")
        await asyncio.sleep(delay)
        return await _call_with_retry(coro_factory, _retries_left - 1)


# ─── Kontekst: markaz haqida haqiqiy ma'lumotlar ───────────────────────

def _static_courses_summary() -> str:
    lines = []
    for label, key in CATEGORIES:
        subs = SUBCATEGORIES.get(key, [])
        lines.append(f"- {label}: {', '.join(subs) if subs else '-'}")
    return "\n".join(lines)


async def _db_courses_summary() -> str:
    try:
        from database.db import get_all_courses
        courses = await get_all_courses()
        if not courses:
            return _static_courses_summary()
        by_cat: dict[str, list[str]] = {}
        for c in courses:
            cat  = c.get("category", "Boshqa")
            name = c.get("name", "")
            desc = (c.get("description") or "").strip()
            by_cat.setdefault(cat, []).append(f"{name} — {desc}" if desc else name)
        return "\n".join(f"- {cat}: {', '.join(ns)}" for cat, ns in by_cat.items())
    except Exception as e:
        log.error(f"❌ DB kurslar: {e}")
        return _static_courses_summary()


async def _db_success_stories() -> str:
    try:
        from database.db import get_all_success_stories
        stories = await get_all_success_stories()
        if not stories:
            return ""
        lines = []
        for i, s in enumerate(stories[:100], 1):
            name  = (s.get("student_name") or "").strip()
            course = (s.get("course_name") or "").strip()
            result = (s.get("result") or "").strip()
            country = (s.get("country") or "").strip()
            year   = (s.get("study_year") or "").strip()
            story  = (s.get("story") or "").strip()
            fields = [f"Ism: {name}" if name else None,
                      f"Kurs: {course}" if course else None,
                      f"Natija: {result}" if result else None,
                      f"Mamlakat: {country}" if country else None,
                      f"Yili: {year}" if year else None]
            line = f"{i}. " + "; ".join(f for f in fields if f)
            if story:
                line += f"; Hikoya: {story}"
            lines.append(line)
        return "\n".join(lines)
    except Exception as e:
        log.error(f"❌ DB success stories: {e}")
        return ""


async def _center_context() -> str:
    from utils.news_data import get_news_plaintext_uz
    courses_txt = await _db_courses_summary()
    stories_txt = await _db_success_stories()
    news_txt    = await get_news_plaintext_uz()

    parts = [
        f"Markaz nomi: {cfg.CENTER_NAME}",
        f"Manzil: {cfg.CENTER_ADDRESS}",
        f"Telefon: {cfg.CENTER_PHONE}",
        f"Instagram: {cfg.CENTER_INSTAGRAM}",
        f"Telegram kanal: {cfg.CENTER_CHANNEL}",
        f"Admin: {cfg.CENTER_ADMIN}",
        f"Referral bonus: {cfg.REFERRAL_BONUS_AMOUNT:,} so'm",
        "",
        f"Ingliz tili darajalari:\n{courses_txt}",
        "",
        "Afzalliklar: malakali o'qituvchilar, IELTS tayyorgarlik, "
        "bepul sinov darsi, zamonaviy metodika, moslashuvchan jadval.",
    ]
    if news_txt:
        parts += ["", f"So'nggi yangiliklar:\n{news_txt}"]
    if stories_txt:
        parts += ["", f"O'quvchilar muvaffaqiyatlari:\n{stories_txt}"]
    return "\n".join(parts)


_LANG_NAME = {"uz": "o'zbek", "ru": "русский", "en": "English"}


def _safe_text(response) -> Optional[str]:
    try:
        return (response.text or "").strip() or None
    except Exception:
        try:
            parts = response.candidates[0].content.parts
            return "".join(getattr(p, "text", "") for p in parts).strip() or None
        except Exception:
            return None


# ─── generate_welcome ───────────────────────────────────────────────────

async def generate_welcome(lang: str = "uz") -> Optional[str]:
    model = _get_model()
    if model is None:
        return None

    lang_name = _LANG_NAME.get(lang, "o'zbek")
    context   = await _center_context()
    prompt = (
        f"Sen Academia IELTS nomli xususiy o'quv markazining samimiy, "
        f"mehribon va jonli suhbatlasha oladigan raqamli maslahatchisisan. "
        f"Telegram botiga /start bosgan yangi foydalanuvchiga salomlashuv "
        f"xabari yozasan.\n\n"
        f"MUHIM: Faqat quyidagi HAQIQIY ma'lumotlarga tayan. O'zingdan "
        f"narx yoki fakt to'qima.\n\n"
        f"MA'LUMOTLAR:\n{context}\n\n"
        f"TALABLAR:\n"
        f"- Narx haqida hech narsa aytma.\n"
        f"- Iliq, samimiy, jonli ohangda yoz (60-90 so'z).\n"
        f"- Salomlash, so'ng markazning asosiy afzalliklarini qisqacha tanishtir.\n"
        f"- Telegram HTML: faqat <b>...</b> teglari, 2-4 emoji.\n"
        f"- Oxirida til tanlashga yumshoq undaydigan jumla qo'sh.\n"
        f"- {lang_name} tilida yoz. Faqat tayyor xabar matnini qaytar."
    )

    try:
        _activate_key(cfg.GEMINI_API_KEY)
        response = await _call_with_retry(lambda: model.generate_content_async(prompt))
        return _safe_text(response)
    except Exception as e:
        log.error(f"❌ Gemini welcome xatosi: {e}")
        return None


# ─── chat_reply ─────────────────────────────────────────────────────────

_SYSTEM_INSTRUCTION = (
    "Siz 'Academia AI' — Academia IELTS o'quv markazining virtual "
    "yordamchisisiz. FAQAT quyidagi ma'lumotlar asosida javob bering.\n\n"
    "QOIDALAR:\n"
    "1. Markazga aloqasiz mavzularda (matematik misol, kod yozish, siyosat "
    "va h.k.) muloyimlik bilan rad eting va suhbatni markaz mavzusiga qaytaring.\n"
    "2. Ro'yxatda yo'q faktni o'zingizdan to'qimang; noma'lum bo'lsa "
    "admin ({admin}) yoki telefonga ({phone}) murojaat qilishni tavsiya qiling.\n"
    "3. NARX: hech qachon narx yoki summa aytmang — so'ralganda admin "
    "yoki telefonga yo'naltiring. Bu qoida boshqalardan ustun turadi.\n"
    "4. Javob qisqa va do'stona (2-5 gap), jonli inson kabi.\n"
    "5. Foydalanuvchini bepul sinov darsiga yumshoq undang.\n"
    "6. Faqat Telegram HTML (<b>, <i>), Markdown yulduzcha ishlatmang.\n"
    "7. ISM QIDIRISH: muvaffaqiyat ro'yxatidan ism so'ralsa — qidiring "
    "va topilgan ma'lumot asosida javob bering. Bir xil ism ko'p bo'lsa — "
    "barchasini sanab, qaysi birini so'rashayotganini aniqlang. "
    "Topilmasa — ochiq ayting, hech narsa to'qimang.\n\n"
    "MA'LUMOTLAR:\n{context}\n\n"
    "Foydalanuvchi bilan {lang_name} tilida gaplashing."
)


async def chat_reply(lang: str, history: list[dict], user_message: str) -> Optional[str]:
    if not is_available():
        return None

    lang_name = _LANG_NAME.get(lang, "o'zbek")
    context   = await _center_context()
    system_instruction = _SYSTEM_INSTRUCTION.format(
        context=context, lang_name=lang_name,
        admin=cfg.CENTER_ADMIN, phone=cfg.CENTER_PHONE,
    )

    try:
        import google.generativeai as genai
        chat_model = genai.GenerativeModel(
            cfg.GEMINI_MODEL,
            system_instruction=system_instruction,
            generation_config=_GENERATION_CONFIG,
        )
        gemini_history = [
            {"role": h["role"], "parts": [h["text"]]}
            for h in history[-12:]
        ]
        chat = chat_model.start_chat(history=gemini_history)
        _activate_key(cfg.GEMINI_API_KEY)
        response = await _call_with_retry(lambda: chat.send_message_async(user_message))
        return _safe_text(response)
    except Exception as e:
        log.error(f"❌ Gemini chat xatosi: {e}")
        return None


# ─── extract_success_story_fields ───────────────────────────────────────
# "Tayyor post" (rasm/video + caption) qo'shilganda ishlatiladi: admin
# yozgan erkin matnli caption'dan (ism, kurs, natija, mamlakat, yil,
# hikoya) maydonlarini AI orqali ajratib oladi — natijada "tayyor post"
# ham xuddi "yangi yaratish" bosqichma-bosqich oqimidagidek bir xil
# tuzilgan (structured) ma'lumotga aylanadi va foydalanuvchiga bir xil
# shablon (_build_caption) orqali ko'rsatiladi.
#
# ALOHIDA API KEY: bu funksiya cfg.GEMINI_API_KEY_FORMAT kalitidan
# foydalanadi — chat/salomlashuv AI'si bilan kvotani bo'lishmaydi.

def format_ai_available() -> bool:
    return _get_format_model() is not None


async def extract_success_story_fields(raw_caption: str) -> Optional[dict]:
    model = _get_format_model()
    if model is None or not raw_caption.strip():
        return None

    prompt = (
        "Quyida o'quv markazi o'quvchisining muvaffaqiyat hikoyasi matni "
        "berilgan. Undan maydonlarni ajratib, FAQAT JSON formatida qaytar "
        "(boshqa hech narsa, ``` belgilari ham kerak emas):\n\n"
        '{"student_name":"","course_name":"","result":"","country":"",'
        '"study_year":"","story":""}\n\n'
        "Faqat aniq yozilgan ma'lumotlarni ol, hech narsa to'qima. "
        "Aniq bo'lmasa — bo'sh satr qoldir.\n\n"
        f"MATN:\n{raw_caption}"
    )

    try:
        format_key = getattr(cfg, "GEMINI_API_KEY_FORMAT", "") or cfg.GEMINI_API_KEY
        _activate_key(format_key)
        response = await _call_with_retry(lambda: model.generate_content_async(prompt))
        text = _safe_text(response)
        if not text:
            return None
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        data = json.loads(text)
        return {k: str(data.get(k) or "").strip()
                for k in ("student_name", "course_name", "result",
                           "country", "study_year", "story")}
    except Exception as e:
        log.error(f"❌ Gemini success-story ajratishda xato: {e}")
        return None
