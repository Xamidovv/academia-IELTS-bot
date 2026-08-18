# utils/course_data.py — Kurs kategoriyalari
#
# Markaz FAQAT Ingliz tili yo'nalishi bo'yicha ishlaydi (bitta filial —
# Academia IELTS). Shu sababli faqat "Ingliz tili" mavjud.

CATEGORIES = [
    ("📘 Ingliz tili", "Ingliz tili"),
]

SUBCATEGORIES: dict[str, list[str]] = {
    "Ingliz tili": ["Beginner", "Elementary", "Pre-Intermediate", "Intermediate",
                    "Upper-Intermediate", "CEFR", "Pre-IELTS", "IELTS Foundation"],
}

CATEGORY_EMOJI: dict[str, str] = {
    "Ingliz tili": "📘",
}

# Har bir daraja uchun alohida (bir xil "kitob" belgisi takrorlanmasligi
# uchun) — boshlang'ichdan yuqori darajagacha progressiv ko'rinishda
LEVEL_EMOJI: dict[str, str] = {
    "Beginner":           "🌱",
    "Elementary":         "🌿",
    "Pre-Intermediate":   "📗",
    "Intermediate":       "📘",
    "Upper-Intermediate": "📙",
    "CEFR":               "🎓",
    "Pre-IELTS":          "🎯",
    "IELTS Foundation":   "🏆",
}


def get_level_emoji(course_name: str) -> str:
    """Kurs (daraja) uchun mos emoji qaytaradi; topilmasa umumiy 📖."""
    return LEVEL_EMOJI.get(course_name, "📖")

# ─── Kategoriya nomini tarjima qilish ───
# DB da o'zbekcha saqlanadi, lekin ko'rsatishda tanlangan tilga tarjima qilinadi

CATEGORY_TRANSLATIONS: dict[str, dict[str, str]] = {
    "Ingliz tili": {"uz": "📘 Ingliz tili", "ru": "📘 Английский язык", "en": "📘 English"},
}

# ─── Kurs (daraja) nomlarini tarjima qilish ───
COURSE_TRANSLATIONS: dict[str, dict[str, dict[str, str]]] = {
    "Ingliz tili": {
        "Beginner":           {"uz": "Beginner",           "ru": "Beginner (начальный)",      "en": "Beginner"},
        "Elementary":         {"uz": "Elementary",         "ru": "Elementary (элементарный)", "en": "Elementary"},
        "Pre-Intermediate":   {"uz": "Pre-Intermediate",   "ru": "Pre-Intermediate",          "en": "Pre-Intermediate"},
        "Intermediate":       {"uz": "Intermediate",       "ru": "Intermediate (средний)",     "en": "Intermediate"},
        "Upper-Intermediate": {"uz": "Upper-Intermediate", "ru": "Upper-Intermediate",         "en": "Upper-Intermediate"},
        "CEFR":               {"uz": "CEFR",               "ru": "CEFR",                       "en": "CEFR"},
        "Pre-IELTS":          {"uz": "Pre-IELTS",          "ru": "Pre-IELTS",                  "en": "Pre-IELTS"},
        "IELTS Foundation":   {"uz": "IELTS Foundation",   "ru": "IELTS Foundation",            "en": "IELTS Foundation"},
    },
}


def get_category_label(key: str, lang: str = "uz") -> str:
    """Kategoriya nomini tanlangan tilda qaytaradi."""
    tr = CATEGORY_TRANSLATIONS.get(key, {})
    return tr.get(lang) or tr.get("uz") or key


def get_course_label(category: str, course_name: str, lang: str = "uz") -> str:
    """Kurs (daraja) nomini tanlangan tilda qaytaradi."""
    cat_tr = COURSE_TRANSLATIONS.get(category, {})
    course_tr = cat_tr.get(course_name, {})
    return course_tr.get(lang) or course_tr.get("uz") or course_name


# ─── Kurs tavsiflari (statik seed uchun) ───
# Kurs tugmasi bosilganda foydalanuvchiga shu matn ko'rsatiladi.

COURSE_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "Ingliz tili": {
        "Beginner": (
            "Beginner - (boshlang'ich) darajasida til yoki dasturlashni noldan "
            "o'rganishda poydevor qo'yiladi. Asosiy e'tibor eng kerakli so'zlar, "
            "grammatika va amaliy ko'nikmalarni shakllantirishga qaratiladi. "
            "Kurs davomiyligi 2-3 oy."
        ),
        "Elementary": (
            "Elementary - (boshlang'ich) ingliz tili darajasi bo'lib, bunda siz "
            "kundalik hayotda eng ko'p ishlatiladigan so'zlar va sodda grammatik "
            "qoidalarni o'rganasiz. Kurs davomiyligi 2-3 oy."
        ),
        "Pre-Intermediate": (
            "Pre-intermediate (A2) – bu boshlang'ich (Elementary) va o'rta "
            "(Intermediate) darajalar orasidagi ko'prik hisoblanadi. Bu bosqichda "
            "siz grammatik bazani mustahkamlab, kundalik hayotdagi mavzularda "
            "erkin suhbatlashish, matnlarni tushunish va fikringizni aniqroq "
            "ifodalashni o'rganasiz. Kurs davomiyligi 2-3 oy."
        ),
        "Intermediate": (
            "Intermediate B1+ (Pre-Upper-Intermediate) — bu o'rta (B1) va "
            "yuqori (B2) darajalar orasidagi ko'prik bo'lib, tilni shunchaki "
            "tushunishdan uni amaliyotda erkin va ishonchli qo'llashga o'tish "
            "davridir. Bu bosqichda murakkabroq mavzular, nozik grammatik "
            "qoidalar va boy so'z boyligi o'zlashtiriladi. Kurs davomiyligi 2-3 oy."
        ),
        "Upper-Intermediate": (
            "Upper-Intermediate (B2) – bu tilni erkin tushunish va murakkab "
            "mavzularda muloqot qilish bosqichi. Bu darajada asosiy e'tibor "
            "grammatikani yanada chuqurlashtirish, nutqni boyitish (idiomalar "
            "va murakkab so'zlar) hamda tezkor fikrlashni rivojlantirishga "
            "qaratiladi. Kurs davomiyligi 2-3 oy."
        ),
        "CEFR": (
            "CEFR - grammatikani tugatib CEFR imtihoniga tayyorlanmoqchi "
            "bo'lgan talabgorlar uchun. Bu daraja 3 oyda tamomlanadi."
        ),
        "Pre-IELTS": (
            "Pre-IELTS - bu haqiqiy IELTS imtihoniga tayyorgarlik ko'rishdan "
            "oldingi poydevor bosqichidir. Bu kursda umumiy ingliz tili "
            "(General English) bazasi mustahkamlanadi va IELTS formatiga "
            "moslashish uchun darslar olib boriladi. Bu kursda o'qish uchun "
            "albatta B2 daraja talab etiladi! Kurs davomiyligi 2-3 oy."
        ),
        "IELTS Foundation": (
            "IELTS Foundation - IELTS imtihonining barcha 4 ta bo'limi "
            "(Listening, Reading, Writing, Speaking) bo'yicha maqsadli "
            "tayyorgarlik kursi. Imtihon strategiyalari, vaqtni to'g'ri "
            "taqsimlash va band ballini oshirish texnikalari o'rgatiladi. "
            "Kurs davomiyligi 2-3 oy."
        ),
    },
}


def get_course_description(category: str, course_name: str) -> str:
    """Statik kurs tavsifini qaytaradi (bor bo'lsa), aks holda bo'sh satr."""
    return COURSE_DESCRIPTIONS.get(category, {}).get(course_name, "")


def get_course_order(category: str, course_name: str) -> int:
    """
    Kursning SUBCATEGORIES ro'yxatidagi o'rnini (tartib raqamini) qaytaradi.
    Tugmalar shu tartibda ko'rsatilishi uchun ishlatiladi: Beginner → ... →
    IELTS Foundation. Agar kurs statik ro'yxatda bo'lmasa (admin qo'lda
    qo'shgan bo'lsa), oxiriga suriladi.
    """
    names = SUBCATEGORIES.get(category, [])
    try:
        return names.index(course_name)
    except ValueError:
        return len(names) + 1000
