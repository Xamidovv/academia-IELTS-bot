# database/db.py
import secrets
import string
import logging
import aiosqlite
import config as cfg

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# INIT
# ─────────────────────────────────────────────

async def init_db():
    """Barcha jadvallarni yaratadi (idempotent)."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER UNIQUE NOT NULL,
                username      TEXT DEFAULT '',
                first_name    TEXT NOT NULL,
                last_name     TEXT NOT NULL,
                phone         TEXT NOT NULL,
                lang          TEXT DEFAULT 'uz',
                referral_code TEXT UNIQUE,
                referred_by   INTEGER,
                bonus_balance INTEGER DEFAULT 0,
                created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
        # Migration: lang ustuni eski DB da bo'lmasligi mumkin
        try:
            await db.execute("ALTER TABLE users ADD COLUMN lang TEXT DEFAULT 'uz'")
        except Exception:
            pass
        # Migration: AI kunlik limit
        try:
            await db.execute("ALTER TABLE users ADD COLUMN ai_daily_count INTEGER DEFAULT 0")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE users ADD COLUMN ai_last_date TEXT DEFAULT ''")
        except Exception:
            pass
        # Migration: referral bonus kursga yozilgandan keyin berilishi uchun
        try:
            await db.execute("ALTER TABLE users ADD COLUMN referral_pending INTEGER DEFAULT 0")
        except Exception:
            pass
        # Migration: guruhda yagona referral xabari ID si (edit qilish uchun)
        try:
            await db.execute("ALTER TABLE users ADD COLUMN referral_msg_id INTEGER DEFAULT 0")
        except Exception:
            pass
        # Migration: referral confirmed (admin tasdiqlagan yoki yo'q)
        try:
            await db.execute("ALTER TABLE users ADD COLUMN referral_confirmed INTEGER DEFAULT 0")
        except Exception:
            pass

        await db.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category    TEXT NOT NULL,
                name        TEXT NOT NULL,
                description TEXT DEFAULT '',
                price       INTEGER DEFAULT 0,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id   INTEGER NOT NULL,
                day_of_week TEXT NOT NULL,
                start_time  TEXT NOT NULL,
                end_time    TEXT NOT NULL,
                teacher     TEXT DEFAULT '',
                room        TEXT DEFAULT '',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            )""")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                course_id   INTEGER,
                course_name TEXT NOT NULL,
                rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                comment     TEXT DEFAULT '',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, course_name)
            )""")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                course_name TEXT NOT NULL,
                remind_at   TIMESTAMP NOT NULL,
                sent        INTEGER DEFAULT 0,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS referral_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER NOT NULL,
                invited_id  INTEGER NOT NULL,
                bonus       INTEGER NOT NULL,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS success_stories (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                course_name  TEXT NOT NULL,
                result       TEXT NOT NULL,
                country      TEXT DEFAULT '',
                study_year   TEXT DEFAULT '',
                story        TEXT DEFAULT '',
                media_id     TEXT DEFAULT '',
                media_type   TEXT DEFAULT '',
                raw_caption  TEXT DEFAULT '',
                created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS news (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                text       TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id    INTEGER PRIMARY KEY,
                full_name  TEXT DEFAULT '',
                added_by   INTEGER,
                added_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
        # Migration: eski jadvalga yangi ustunlar qo'shish
        for col, default in [
            ("media_id",    "''"),
            ("media_type",  "''"),
            ("country",     "''"),
            ("study_year",  "''"),
            ("story",       "''"),
            ("raw_caption", "''"),
        ]:
            try:
                await db.execute(
                    f"ALTER TABLE success_stories ADD COLUMN {col} TEXT DEFAULT {default}")
            except Exception:
                pass

        await db.commit()
    logger.info("✅ DB tayyor")


# ─────────────────────────────────────────────
# ADMINS (Admin panel orqali qo'shiladigan qo'shimcha adminlar)
# ─────────────────────────────────────────────
# ESLATMA: .env dagi ADMIN_IDS — "super admin"lar. Faqat ular admin
# panelda boshqa adminlarni qo'shishi/o'chirishi mumkin. Shu jadvalga
# qo'shilgan adminlar botning barcha admin funksiyalaridan foydalana
# oladi, lekin o'zlari boshqa admin qo'sha/o'chira olmaydi (xavfsizlik
# uchun — botni "o'g'irlab olish"ning oldini olish).

async def add_admin(user_id: int, full_name: str, added_by: int) -> None:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO admins (user_id, full_name, added_by) VALUES (?,?,?)",
            (user_id, full_name, added_by))
        await db.commit()


async def remove_admin(user_id: int) -> None:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("DELETE FROM admins WHERE user_id=?", (user_id,))
        await db.commit()


async def get_all_admins() -> list:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM admins ORDER BY added_at DESC")
        rows = await cur.fetchall()
        return [dict(r) for r in rows]


async def get_db_admin_ids() -> set:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM admins")
        rows = await cur.fetchall()
        return {r[0] for r in rows}


async def is_admin(user_id: int) -> bool:
    """Foydalanuvchi admin ekanligini tekshiradi — .env (super admin)
    HAM DB orqali qo'shilgan adminlarni hisobga oladi."""
    if user_id in cfg.ADMIN_IDS:
        return True
    return user_id in await get_db_admin_ids()


def is_super_admin(user_id: int) -> bool:
    """Faqat .env dagi asosiy (super) adminlar — boshqa adminlarni
    qo'shish/o'chirish huquqiga ega bo'lganlar."""
    return user_id in cfg.ADMIN_IDS


# ─────────────────────────────────────────────
# NEWS (Yangiliklar)
# ─────────────────────────────────────────────

# Bot birinchi marta ishga tushganda (jadval bo'sh bo'lsa) qo'shiladigan
# boshlang'ich yangiliklar. Keyinchalik admin panel orqali istalgancha
# yangilik qo'shish/o'chirish mumkin.
_DEFAULT_NEWS = [
    "Denovda birinchi marta IELTS imtihoni <b>Academia IELTS</b> "
    "o'quv markazida bo'lib o'tadi!",
    "<b>«2+6» dasturi</b> ishga tushdi — Yoshlar ittifoqi tomonidan "
    "tashkil etilgan, 14 yoshdan 30 yoshgacha bo'lgan o'quvchilar uchun "
    "davlat tomonidan ajratiladigan stipendiya dasturi.",
]


async def seed_default_news():
    """Jadval bo'sh bo'lsa, boshlang'ich 2 ta yangilikni qo'shadi (bir marta)."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM news")
        (count,) = await cur.fetchone()
        if count > 0:
            return
        for text in _DEFAULT_NEWS:
            await db.execute("INSERT INTO news (text) VALUES (?)", (text,))
        await db.commit()
    logger.info(f"🌱 {len(_DEFAULT_NEWS)} ta boshlang'ich yangilik DB ga qo'shildi")


async def add_news(text: str) -> int:
    """Yangi yangilik qo'shadi, id sini qaytaradi."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute("INSERT INTO news (text) VALUES (?)", (text,))
        await db.commit()
        return cur.lastrowid


async def get_all_news() -> list:
    """Barcha yangiliklarni eng so'nggisidan boshlab qaytaradi."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM news ORDER BY id DESC")
        rows = await cur.fetchall()
        return [dict(r) for r in rows]


async def delete_news(news_id: int):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("DELETE FROM news WHERE id=?", (news_id,))
        await db.commit()


async def delete_all_news():
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("DELETE FROM news")
        await db.commit()


# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# AI KUNLIK LIMIT (har 24 soatda 3 ta so'rov)
# ─────────────────────────────────────────────

AI_DAILY_LIMIT = 3


async def get_ai_usage(user_id: int) -> dict:
    """Foydalanuvchining bugungi AI so'rovlari sonini va limitini qaytaradi."""
    from datetime import date
    today = str(date.today())
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT ai_daily_count, ai_last_date FROM users WHERE user_id=?",
            (user_id,))
        row = await cur.fetchone()
        if not row:
            return {"count": 0, "limit": AI_DAILY_LIMIT, "remaining": AI_DAILY_LIMIT}
        count    = row["ai_daily_count"] or 0
        last_date = row["ai_last_date"] or ""
        # Kun o'zgargan bo'lsa — hisoblagich nolga qaytadi
        if last_date != today:
            count = 0
        remaining = max(0, AI_DAILY_LIMIT - count)
        return {"count": count, "limit": AI_DAILY_LIMIT, "remaining": remaining}


async def increment_ai_usage(user_id: int) -> int:
    """AI so'rov hisoblagichini +1 qiladi. Yangi qoldiq sonini qaytaradi."""
    from datetime import date
    today = str(date.today())
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT ai_daily_count, ai_last_date FROM users WHERE user_id=?",
            (user_id,))
        row = await cur.fetchone()
        if not row:
            return 0
        last_date = row["ai_last_date"] or ""
        count     = row["ai_daily_count"] or 0
        if last_date != today:
            count = 0
        count += 1
        await db.execute(
            "UPDATE users SET ai_daily_count=?, ai_last_date=? WHERE user_id=?",
            (count, today, user_id))
        await db.commit()
        return max(0, AI_DAILY_LIMIT - count)


# ─────────────────────────────────────────────
# SUCCESS STORIES
# ─────────────────────────────────────────────

async def get_all_success_stories() -> list:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM success_stories ORDER BY created_at DESC")
        return [dict(r) for r in await cur.fetchall()]


async def add_success_story(student_name: str, course_name: str,
                             result: str, country: str = "",
                             study_year: str = "", story: str = "",
                             media_id: str = "", media_type: str = "",
                             raw_caption: str = "") -> int:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO success_stories "
            "(student_name,course_name,result,country,study_year,story,media_id,media_type,raw_caption)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (student_name, course_name, result, country, study_year, story,
             media_id, media_type, raw_caption))
        await db.commit()
        return cur.lastrowid


async def delete_success_story(story_id: int):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("DELETE FROM success_stories WHERE id=?", (story_id,))
        await db.commit()


# ─────────────────────────────────────────────
# USERS
# ─────────────────────────────────────────────

async def user_exists(user_id: int) -> bool:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,))
        return await cur.fetchone() is not None


async def add_user(user_id: int, username: str, first_name: str,
                   last_name: str, phone: str, lang: str = "uz"):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id,username,first_name,last_name,phone,lang)"
            " VALUES (?,?,?,?,?,?)",
            (user_id, username, first_name, last_name, phone, lang))
        await db.commit()
    logger.info(f"➕ User: {user_id} {first_name} {last_name}")


async def get_user(user_id: int) -> dict | None:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def get_user_lang(user_id: int) -> str:
    """Foydalanuvchi tilini qaytaradi, default: uz."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute("SELECT lang FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        return (row[0] or "uz") if row else "uz"


async def set_user_lang(user_id: int, lang: str):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, user_id))
        await db.commit()


async def update_user_name(user_id: int, first: str, last: str):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET first_name=?,last_name=? WHERE user_id=?",
            (first, last, user_id))
        await db.commit()


async def update_user_phone(user_id: int, phone: str):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("UPDATE users SET phone=? WHERE user_id=?", (phone, user_id))
        await db.commit()


async def get_all_users() -> list[dict]:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users ORDER BY created_at DESC")
        return [dict(r) for r in await cur.fetchall()]


async def get_all_user_ids() -> list[int]:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users")
        return [r[0] for r in await cur.fetchall()]


# ─────────────────────────────────────────────
# COURSES
# ─────────────────────────────────────────────

async def get_courses_by_category(category: str) -> list[dict]:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM courses WHERE category=? ORDER BY name", (category,))
        return [dict(r) for r in await cur.fetchall()]


async def get_course_by_id(course_id: int) -> dict | None:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM courses WHERE id=?", (course_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def get_all_courses() -> list[dict]:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM courses ORDER BY category,name")
        return [dict(r) for r in await cur.fetchall()]


async def add_course(category: str, name: str, description: str = "") -> int:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO courses (category,name,description) VALUES (?,?,?)",
            (category, name, description))
        await db.commit()
        return cur.lastrowid


async def update_course(course_id: int, name: str, description: str):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "UPDATE courses SET name=?,description=? WHERE id=?",
            (name, description, course_id))
        await db.commit()


async def delete_course(course_id: int):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute("DELETE FROM courses WHERE id=?", (course_id,))
        await db.commit()


async def purge_non_english_courses():
    """
    Markaz endi FAQAT Ingliz tili bo'yicha ishlaydi (bitta filial).
    Bazada boshqa yo'nalishlardan (Rus tili, Matematika va h.k.) qolgan
    eski kurslar bo'lsa — ularni butunlay o'chiradi. Idempotent —
    xavfsiz, har safar ishga tushirish mumkin.
    """
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM courses WHERE category != 'Ingliz tili'")
        (count,) = await cur.fetchone()
        if count:
            await db.execute("DELETE FROM courses WHERE category != 'Ingliz tili'")
            await db.commit()
            logger.info(f"🗑 {count} ta boshqa yo'nalishdagi kurs bazadan tozalandi "
                        f"(markaz endi faqat Ingliz tili bo'yicha ishlaydi)")


async def seed_static_courses():
    """Statik kurslarni DB ga ko'chiradi (idempotent). Mavjud bo'lsa, tavsifini yangilaydi."""
    from utils.course_data import SUBCATEGORIES, get_course_description
    added = 0
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        for category, names in SUBCATEGORIES.items():
            for name in names:
                desc = get_course_description(category, name)
                cur = await db.execute(
                    "SELECT id, description FROM courses WHERE category=? AND name=?",
                    (category, name))
                row = await cur.fetchone()
                if row:
                    # Agar tavsif bo'sh bo'lsa va statik tavsif mavjud bo'lsa — to'ldiramiz
                    if desc and not (row[1] or "").strip():
                        await db.execute(
                            "UPDATE courses SET description=? WHERE id=?",
                            (desc, row[0]))
                    continue
                await db.execute(
                    "INSERT INTO courses (category,name,description) VALUES (?,?,?)",
                    (category, name, desc))
                added += 1
        await db.commit()
    if added:
        logger.info(f"🌱 {added} ta statik kurs DB ga qo'shildi")


async def sync_english_courses():
    """
    "Ingliz tili" yo'nalishidagi ESKI kurslarni (yangi ro'yxatda yo'q
    bo'lganlarini) DB'dan o'chiradi va yangi 8 ta darajani (tavsiflari
    bilan) qo'shadi/yangilaydi. Bir marta ishga tushirilsa yetarli —
    lekin idempotent bo'lgani uchun har safar xavfsiz chaqirish mumkin.
    """
    from utils.course_data import SUBCATEGORIES
    category = "Ingliz tili"
    current_names = set(SUBCATEGORIES.get(category, []))

    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT id, name FROM courses WHERE category=?", (category,))
        existing = await cur.fetchall()

        removed = 0
        for row in existing:
            if row["name"] not in current_names:
                await db.execute("DELETE FROM courses WHERE id=?", (row["id"],))
                removed += 1

        await db.commit()

    if removed:
        logger.info(f"🗑 {removed} ta eski 'Ingliz tili' kursi DB'dan o'chirildi")

    # Yangi/yetishmayotgan darajalarni qo'shish va tavsiflarni to'ldirish
    await seed_static_courses()


# ─────────────────────────────────────────────
# REFERRAL
# ─────────────────────────────────────────────

def _gen_code(length: int = 8) -> str:
    chars = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


async def get_or_create_referral_code(user_id: int) -> str:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute(
            "SELECT referral_code FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        if row and row[0]:
            return row[0]
        while True:
            code = _gen_code()
            c2 = await db.execute(
                "SELECT 1 FROM users WHERE referral_code=?", (code,))
            if not await c2.fetchone():
                break
        await db.execute(
            "UPDATE users SET referral_code=? WHERE user_id=?", (code, user_id))
        await db.commit()
        return code


async def get_user_by_referral_code(code: str) -> dict | None:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM users WHERE referral_code=?", (code,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def apply_referral(new_user_id: int, referrer_id: int, bonus: int):
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET referred_by=? WHERE user_id=?",
            (referrer_id, new_user_id))
        await db.execute(
            "UPDATE users SET bonus_balance=bonus_balance+? WHERE user_id=?",
            (bonus, referrer_id))
        await db.execute(
            "INSERT INTO referral_history (referrer_id,invited_id,bonus) VALUES (?,?,?)",
            (referrer_id, new_user_id, bonus))
        await db.commit()


async def get_referral_stats(user_id: int) -> dict:
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*),COALESCE(SUM(bonus),0) FROM referral_history WHERE referrer_id=?",
            (user_id,))
        row = await cur.fetchone()
        count, total = row[0], row[1]
        cur2 = await db.execute(
            "SELECT bonus_balance FROM users WHERE user_id=?", (user_id,))
        bal_row = await cur2.fetchone()
        return {
            "invited_count": count,
            "total_earned": total,
            "current_balance": bal_row[0] if bal_row else 0,
        }


async def reset_bonus_balance(user_id: int):
    """Tasdiqlangandan keyin bonus_balance ni 0 ga tushiradi (invited_count o'zgarmaydi)."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET bonus_balance=0 WHERE user_id=?", (user_id,))
        await db.commit()
    logger.info(f"💳 bonus_balance 0 ga tushirildi: user_id={user_id}")


async def set_referral_msg_id(referrer_id: int, msg_id: int):
    """Guruhda joylangan referral xabarining message_id sini saqlaydi."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET referral_msg_id=? WHERE user_id=?",
            (msg_id, referrer_id))
        await db.commit()


async def get_referral_msg_id(referrer_id: int) -> int:
    """Guruhda joylangan referral xabarining message_id sini qaytaradi (0 = yo'q)."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        cur = await db.execute(
            "SELECT referral_msg_id FROM users WHERE user_id=?", (referrer_id,))
        row = await cur.fetchone()
        return (row[0] or 0) if row else 0


async def get_referral_history(user_id: int) -> list:
    """Taklif qilingan har bir odam va ulardan topilgan bonuslar ro'yxati."""
    async with aiosqlite.connect(cfg.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """SELECT rh.bonus, rh.created_at,
                      u.first_name, u.last_name, u.username
               FROM referral_history rh
               LEFT JOIN users u ON u.user_id = rh.invited_id
               WHERE rh.referrer_id = ?
               ORDER BY rh.created_at DESC""",
            (user_id,))
        rows = await cur.fetchall()
        return [dict(r) for r in rows]
