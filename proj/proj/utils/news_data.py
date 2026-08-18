# utils/news_data.py — Markaz yangiliklari (DB'dan, admin panel orqali boshqariladi)
#
# Yangiliklar endi database/db.py dagi `news` jadvalida saqlanadi.
# Admin "🎛 Admin Panel" -> "📰 Yangilik qo'shish" / "🗑 Yangiliklarni
# o'chirish" tugmalari orqali boshqaradi. Bu yerdagi funksiyalar shu
# ma'lumotlarni:
#   1) "ℹ️ Ma'lumot" tugmasi bosilganda (handlers/start.py) va
#   2) Academia AI konteksti uchun (utils/gemini_ai.py)
# formatlab qaytaradi.

import re

_TITLE = {"uz": "📰 Yangiliklar:", "ru": "📰 Новости:", "en": "📰 News:"}


async def get_news_block(lang: str = "uz") -> str:
    """
    DB'dagi barcha yangiliklardan, tanlangan tilda, Telegram HTML
    formatidagi tayyor blokni qaytaradi. Yangilik bo'lmasa — bo'sh satr.
    """
    from database.db import get_all_news
    items = await get_all_news()
    if not items:
        return ""
    title = _TITLE.get(lang, _TITLE["uz"])
    lines = [title]
    for item in items:
        lines.append(f"📰 {item['text']}")
    return "\n".join(lines)


async def get_news_plaintext_uz() -> str:
    """Academia AI konteksti uchun — oddiy matn (HTML teglarsiz)."""
    from database.db import get_all_news
    items = await get_all_news()
    if not items:
        return ""
    lines = []
    for item in items:
        text = re.sub(r"</?b>", "", item["text"])
        lines.append(f"- {text}")
    return "\n".join(lines)
