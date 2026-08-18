# utils/goal_examples.py — Har bir kurs uchun moslashtirilgan "maqsad" namunasi
#
# Foydalanuvchi biror kursga yozilmoqchi bo'lganda, "Bu kursni nima
# maqsadda o'qimoqchisiz?" deb so'raladi. Umumiy, har doim bir xil
# namuna ko'rsatish o'rniga, har bir kurs uchun shu kursga mos, real
# hayotiy misol ko'rsatiladi — bu foydalanuvchiga nima yozish kerakligini
# aniqroq tushunishga yordam beradi.

GOAL_EXAMPLES: dict[str, dict[str, dict[str, str]]] = {
    "Ingliz tili": {
        "Beginner": {
            "uz": "Ingliz tilini noldan boshlab, sodda so'zlarni o'rganish",
            "ru": "Начать изучать английский с нуля и выучить простые слова",
            "en": "Start learning English from scratch and learn simple words",
        },
        "Elementary": {
            "uz": "Kundalik hayotda eng ko'p ishlatiladigan so'zlarni bilib olish",
            "ru": "Выучить самые часто используемые слова для повседневной жизни",
            "en": "Learn the most commonly used everyday words",
        },
        "Pre-Intermediate": {
            "uz": "Grammatika bazasini mustahkamlab, erkin suhbatlasha olish",
            "ru": "Укрепить базовую грамматику и свободно общаться",
            "en": "Strengthen grammar basics and hold simple conversations",
        },
        "Intermediate": {
            "uz": "Ingliz tilida ishonchli va erkin muloqot qila olish",
            "ru": "Уверенно и свободно общаться на английском",
            "en": "Communicate confidently and fluently in English",
        },
        "Upper-Intermediate": {
            "uz": "Murakkab mavzularda erkin fikr almashish darajasiga yetish",
            "ru": "Достичь уровня свободного обсуждения сложных тем",
            "en": "Reach a level of discussing complex topics fluently",
        },
        "CEFR": {
            "uz": "CEFR sertifikatiga tayyorgarlik ko'rish",
            "ru": "Подготовиться к получению сертификата CEFR",
            "en": "Prepare for the CEFR certificate",
        },
        "Pre-IELTS": {
            "uz": "IELTS imtihoniga tayyorgarlikdan oldin bazani mustahkamlash",
            "ru": "Укрепить базу перед подготовкой к экзамену IELTS",
            "en": "Strengthen my base before preparing for the IELTS exam",
        },
        "IELTS Foundation": {
            "uz": "IELTS imtihonidan yuqori ball olishga tayyorgarlik ko'rish",
            "ru": "Подготовиться к получению высокого балла на IELTS",
            "en": "Prepare to get a high score on the IELTS exam",
        },
    },
}

_DEFAULT_EXAMPLE = {
    "uz": "IELTS imtihoniga tayyorlanish",
    "ru": "Подготовка к экзамену IELTS",
    "en": "Prepare for the IELTS exam",
}


def get_goal_example(category: str, course_name: str, lang: str = "uz") -> str:
    """
    Berilgan kurs uchun moslashtirilgan maqsad namunasini qaytaradi.
    Agar shu aniq kurs uchun namuna yozilmagan bo'lsa (masalan, admin
    yangi kurs qo'shgan bo'lsa), umumiy standart namuna qaytariladi.
    """
    course_map = GOAL_EXAMPLES.get(category, {})
    lang_map = course_map.get(course_name)
    if lang_map:
        return lang_map.get(lang) or lang_map.get("uz")
    return _DEFAULT_EXAMPLE.get(lang, _DEFAULT_EXAMPLE["uz"])
