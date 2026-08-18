# utils/i18n.py — Barcha UI matnlari (uz / ru / en)

TEXTS: dict[str, dict[str, str]] = {
    # ── Start / Registration ───────────────────────────────
    "subscribe_required": {
        "uz": "⚠️ <b>Botdan foydalanish uchun kanalga obuna bo'ling!</b>\n\n📢 Kanal: {channel}",
        "ru": "⚠️ <b>Для использования бота подпишитесь на канал!</b>\n\n📢 Канал: {channel}",
        "en": "⚠️ <b>Please subscribe to our channel first!</b>\n\n📢 Channel: {channel}",
    },
    "subscribe_btn": {
        "uz": "📢 Kanalga o'tish", "ru": "📢 Перейти в канал", "en": "📢 Go to channel",
    },
    "check_btn": {
        "uz": "✅ Tekshirish", "ru": "✅ Проверить", "en": "✅ Check",
    },
    "subscribe_fail": {
        "uz": "❌ Hali obuna bo'lmagansiz!", "ru": "❌ Вы ещё не подписаны!", "en": "❌ Not subscribed yet!",
    },
    "welcome_back": {
        "uz": ("👋 Xush kelibsiz, <b>{name}</b>!\n\n"
               "🎓 Academia IELTS — ingliz tili va IELTS bo'yicha ishonchli hamrohingiz.\n\n"
               "Quyidagi bo'limlardan birini tanlang:"),
        "ru": ("👋 Добро пожаловать, <b>{name}</b>!\n\n"
               "🎓 Academia IELTS — ваш надёжный помощник в изучении "
               "английского языка и подготовке к IELTS.\n\n"
               "Выберите раздел:"),
        "en": ("👋 Welcome back, <b>{name}</b>!\n\n"
               "🎓 Academia IELTS — your trusted partner for English "
               "and IELTS preparation.\n\n"
               "Choose a section:"),
    },
    "reg_start": {
        "uz": "🎓 <b>Academia IELTS</b> ga xush kelibsiz!\n\n👤 <b>Ismingizni</b> kiriting:",
        "ru": "🎓 Добро пожаловать в <b>Academia IELTS</b>!\n\n👤 Введите ваше <b>имя</b>:",
        "en": "🎓 Welcome to <b>Academia IELTS</b>!\n\n👤 Enter your <b>first name</b>:",
    },
    "reg_ask_last": {
        "uz": "✅ Ism: <b>{name}</b>\n\n👤 <b>Familiyangizni</b> kiriting:",
        "ru": "✅ Имя: <b>{name}</b>\n\n👤 Введите <b>фамилию</b>:",
        "en": "✅ Name: <b>{name}</b>\n\n👤 Enter your <b>last name</b>:",
    },
    "reg_ask_phone": {
        "uz": "✅ Familiya: <b>{name}</b>\n\n📱 Telefon raqamingizni yuboring:",
        "ru": "✅ Фамилия: <b>{name}</b>\n\n📱 Отправьте номер телефона:",
        "en": "✅ Last name: <b>{name}</b>\n\n📱 Send your phone number:",
    },
    "phone_btn": {
        "uz": "📱 Telefon raqamni yuborish",
        "ru": "📱 Отправить номер телефона",
        "en": "📱 Send phone number",
    },
    "phone_wrong": {
        "uz": "⚠️ Iltimos, <b>tugma</b> orqali telefon raqamingizni yuboring.",
        "ru": "⚠️ Пожалуйста, отправьте номер через <b>кнопку</b>.",
        "en": "⚠️ Please send your phone number via the <b>button</b>.",
    },
    "own_contact_only": {
        "uz": "⚠️ Iltimos, o'z raqamingizni yuboring!",
        "ru": "⚠️ Пожалуйста, отправьте свой номер!",
        "en": "⚠️ Please send your own number!",
    },
    "name_short": {
        "uz": "⚠️ Kamida 2 harf kiriting.",
        "ru": "⚠️ Введите минимум 2 буквы.",
        "en": "⚠️ Please enter at least 2 characters.",
    },
    "reg_done": {
        "uz": "🎉 <b>Ro'yxatdan o'tdingiz!</b>\n\n👤 {first} {last}\n📱 {phone}",
        "ru": "🎉 <b>Регистрация завершена!</b>\n\n👤 {first} {last}\n📱 {phone}",
        "en": "🎉 <b>Registration complete!</b>\n\n👤 {first} {last}\n📱 {phone}",
    },
    # ── Main Menu ──────────────────────────────────────────
    "main_menu_title": {
        "uz": "🏠 <b>Bosh menyu</b>\n\nQuyidagi bo'limlardan birini tanlang:",
        "ru": "🏠 <b>Главное меню</b>\n\nВыберите раздел:",
        "en": "🏠 <b>Main Menu</b>\n\nChoose a section:",
    },
    "btn_courses":  {"uz": "📖 Kurslar",       "ru": "📖 Курсы",         "en": "📖 Courses"},
    "btn_profile":  {"uz": "👤 Profilim",       "ru": "👤 Мой профиль",   "en": "👤 My Profile"},
    "btn_referral": {"uz": "🎁 Referral",        "ru": "🎁 Реферал",       "en": "🎁 Referral"},
    "btn_info":     {"uz": "ℹ️ Ma'lumot",        "ru": "ℹ️ О нас",         "en": "ℹ️ About"},
    "btn_contact":  {"uz": "📞 Bog'lanish",      "ru": "📞 Контакты",      "en": "📞 Contact"},
    "btn_back":     {"uz": "🔙 Ortga",           "ru": "🔙 Назад",         "en": "🔙 Back"},
    "btn_website":  {"uz": "🌐 Saytimiz",          "ru": "🌐 Наш сайт",      "en": "🌐 Our website"},
    # ── Info ──────────────────────────────────────────────
    # ── Courses ───────────────────────────────────────────
    "courses_title": {
        "uz": (
            "🏛 <b>Academia IELTS — Bilimlar maskaniga xush kelibsiz!</b>\n\n"
            "📢 Hozirda barcha kurslarimizga qabul ochiq! Biz bilan o'z kelajagingizni "
            "poydevorini bugun quring. Markazimizda professional ustozlar va zamonaviy "
            "metodika asosida darslar olib boriladi.\n\n"
            "✨ <b>Nima uchun aynan Academia IELTS?</b>\n\n"
            "• 🎯 <b>Sifatli ta'lim:</b> Har bir dars amaliyotga yo'naltirilgan.\n"
            "• 🕐 <b>Moslashuvchan grafik:</b> O'zingizga qulay vaqtda bilim oling.\n"
            "• 🏆 <b>Natijadorlik:</b> Kurs yakunida o'z sohangizning yetuk mutaxassisiga aylanasiz.\n\n"
            "👇 <b>Qaysi yo'nalish qiziqtiradi?</b>"
        ),
        "ru": (
            "🏛 <b>Academia IELTS — Добро пожаловать в центр знаний!</b>\n\n"
            "📢 Приём на все наши курсы открыт! Вместе с нами заложите фундамент "
            "своего будущего уже сегодня. В нашем центре занятия проводятся "
            "профессиональными преподавателями по современным методикам.\n\n"
            "✨ <b>Почему именно Academia IELTS?</b>\n\n"
            "• 🎯 <b>Качественное обучение:</b> Каждый урок ориентирован на практику.\n"
            "• 🕐 <b>Гибкий график:</b> Учитесь в удобное для вас время.\n"
            "• 🏆 <b>Результативность:</b> По окончании курса станете специалистом в своей области.\n\n"
            "👇 <b>Какое направление вас интересует?</b>"
        ),
        "en": (
            "🏛 <b>Academia IELTS — Welcome to the Center of Knowledge!</b>\n\n"
            "📢 Enrollment is now open for all our courses! Build the foundation "
            "of your future with us today. Our center offers classes taught by "
            "professional instructors using modern teaching methods.\n\n"
            "✨ <b>Why Academia IELTS?</b>\n\n"
            "• 🎯 <b>Quality Education:</b> Every lesson is practice-oriented.\n"
            "• 🕐 <b>Flexible Schedule:</b> Learn at a time convenient for you.\n"
            "• 🏆 <b>Results-driven:</b> Graduate as a skilled expert in your field.\n\n"
            "👇 <b>Which direction interests you?</b>"
        ),
    },
    "course_no_desc": {
        "uz": "Tavsif qo'shilmagan.", "ru": "Описание не добавлено.", "en": "No description.",
    },
    "btn_enroll": {
        "uz": "📝 Kursga yozilish", "ru": "📝 Записаться", "en": "📝 Enroll",
    },
    "enroll_goal_ask": {
        "uz": ("🎯 <b>{course}</b>\n\nKursga yozilishdan oldin:\n\n"
               "💬 <b>Bu kursni nima maqsadda o'qimoqchisiz?</b>\n\n"
               "<i>Kamida 15 ta belgi. Masalan: «{example}»</i>"),
        "ru": ("🎯 <b>{course}</b>\n\nПеред записью:\n\n"
               "💬 <b>С какой целью хотите пройти этот курс?</b>\n\n"
               "<i>Минимум 15 символов. Например: «{example}»</i>"),
        "en": ("🎯 <b>{course}</b>\n\nBefore enrolling:\n\n"
               "💬 <b>What is your goal for this course?</b>\n\n"
               "<i>At least 15 characters. E.g. «{example}»</i>"),
    },
    "enroll_goal_short": {
        "uz": "⚠️ Kamida <b>15 ta belgi</b> yozing. Hozir: {n} ta.",
        "ru": "⚠️ Напишите минимум <b>15 символов</b>. Сейчас: {n}.",
        "en": "⚠️ At least <b>15 characters</b> required. Now: {n}.",
    },
    "enroll_done": {
        "uz": ("✅ <b>So'rovingiz qabul qilindi!</b>\n\n"
               "📚 Kurs: <b>{course}</b>\n📂 {category}\n🎯 <i>{goal}</i>\n\n"
               "Tez orada administrator siz bilan bog'lanadi. 😊"),
        "ru": ("✅ <b>Ваша заявка принята!</b>\n\n"
               "📚 Курс: <b>{course}</b>\n📂 {category}\n🎯 <i>{goal}</i>\n\n"
               "Администратор свяжется с вами в ближайшее время. 😊"),
        "en": ("✅ <b>Your request has been accepted!</b>\n\n"
               "📚 Course: <b>{course}</b>\n📂 {category}\n🎯 <i>{goal}</i>\n\n"
               "Our administrator will contact you shortly. 😊"),
    },
    # ── Language ──────────────────────────────────────────
    "lang_choose": {
        "uz": "🌐 <b>Tilni tanlang / Выберите язык / Choose language:</b>",
        "ru": "🌐 <b>Tilni tanlang / Выберите язык / Choose language:</b>",
        "en": "🌐 <b>Tilni tanlang / Выберите язык / Choose language:</b>",
    },
    "lang_set": {
        "uz": "✅ Til: 🇺🇿 O'zbek", "ru": "✅ Язык: 🇷🇺 Русский", "en": "✅ Language: 🇬🇧 English",
    },
    # ── Help ──────────────────────────────────────────────
    "help_ask": {
        "uz": ("🆘 <b>Yordam</b>\n\nSavolingizni yozing.\n"
               "<i>Kamida 15 ta belgi. Masalan: «Ingliz tili IELTS kursi qachon boshlanadi?»</i>"),
        "ru": ("🆘 <b>Помощь</b>\n\nНапишите ваш вопрос.\n"
               "<i>Минимум 15 символов. Например: «Когда начинается курс английского IELTS?»</i>"),
        "en": ("🆘 <b>Help</b>\n\nWrite your question.\n"
               "<i>At least 15 characters. E.g. «When does the English IELTS course start?»</i>"),
    },
    "help_short": {
        "uz": "⚠️ Kamida <b>15 ta belgi</b> yozing. Hozir: {n} ta.",
        "ru": "⚠️ Минимум <b>15 символов</b>. Сейчас: {n}.",
        "en": "⚠️ At least <b>15 characters</b>. Now: {n}.",
    },
    "help_sent": {
        "uz": "✅ <b>Savolingiz yuborildi!</b>\n\nTez orada javob beramiz. 😊",
        "ru": "✅ <b>Ваш вопрос отправлен!</b>\n\nОтветим в ближайшее время. 😊",
        "en": "✅ <b>Your question has been sent!</b>\n\nWe'll reply soon. 😊",
    },
    # ── Profile ───────────────────────────────────────────
    "btn_edit_name":  {"uz": "✏️ Ismni o'zgartirish", "ru": "✏️ Изменить имя",   "en": "✏️ Edit name"},
    "btn_edit_phone": {"uz": "📱 Telefon o'zgartirish","ru": "📱 Изменить телефон","en": "📱 Edit phone"},
    "btn_share":      {"uz": "📤 Do'stga ulashish",    "ru": "📤 Поделиться",      "en": "📤 Share"},
    "edit_name_ask": {
        "uz": "✏️ Yangi <b>ismingizni</b> kiriting:",
        "ru": "✏️ Введите новое <b>имя</b>:",
        "en": "✏️ Enter your new <b>first name</b>:",
    },
    "edit_last_ask": {
        "uz": "✅ Ism: <b>{name}</b>\n\nEndi <b>familiyangizni</b> kiriting:",
        "ru": "✅ Имя: <b>{name}</b>\n\nТеперь введите <b>фамилию</b>:",
        "en": "✅ Name: <b>{name}</b>\n\nNow enter your <b>last name</b>:",
    },
    "edit_name_done": {
        "uz": "✅ Ism o'zgartirildi: <b>{first} {last}</b>",
        "ru": "✅ Имя изменено: <b>{first} {last}</b>",
        "en": "✅ Name changed: <b>{first} {last}</b>",
    },
    "edit_phone_ask": {
        "uz": "📱 Yangi raqamingizni yuboring:",
        "ru": "📱 Отправьте новый номер:",
        "en": "📱 Send your new number:",
    },
    "edit_phone_done": {
        "uz": "✅ Telefon o'zgartirildi: <b>{phone}</b>",
        "ru": "✅ Телефон изменён: <b>{phone}</b>",
        "en": "✅ Phone updated: <b>{phone}</b>",
    },
    "btn_cancel": {"uz": "❌ Bekor", "ru": "❌ Отмена", "en": "❌ Cancel"},

    # ── Muvaffaqiyatlar ───────────────────────────────────
    "btn_success": {"uz": "🏆 Muvaffaqiyatlar", "ru": "🏆 Достижения", "en": "🏆 Success Stories"},
    "success_title": {
        "uz": "🏆 <b>Bizning muvaffaqiyatli o'quvchilar</b>\n\nAcademia IELTS da o'qib hayotlarini o'zgartirgan o'quvchilarimiz! 🎓",
        "ru": "🏆 <b>Наши успешные студенты</b>\n\nУченики, которые изменили жизнь учась в Academia IELTS! 🎓",
        "en": "🏆 <b>Our Successful Students</b>\n\nStudents who changed their lives at Academia IELTS! 🎓",
    },
    "success_empty": {
        "uz": "📭 Hozircha muvaffaqiyat qo'shilmagan.\n\nAdmin tomonidan tez orada qo'shiladi! 🙏",
        "ru": "📭 Достижений пока нет.\n\nСкоро администратор добавит! 🙏",
        "en": "📭 No success stories yet.\n\nAdmin will add them soon! 🙏",
    },
    "success_nav_prev": {"uz": "◀️ Oldingi", "ru": "◀️ Назад",    "en": "◀️ Prev"},
    "success_nav_next": {"uz": "Keyingi ▶️", "ru": "Далее ▶️",   "en": "Next ▶️"},
    "success_counter":  {"uz": "{cur}/{total}", "ru": "{cur}/{total}", "en": "{cur}/{total}"},

    # ── Sinov darsi ───────────────────────────────────────
    "btn_trial": {"uz": "🎓 Sinov darsi", "ru": "🎓 Пробный урок", "en": "🎓 Trial Lesson"},
    "trial_intro": {
        "uz": ("🎓 <b>Bepul sinov darsi</b>\n\n"
               "Academia IELTS da <b>bepul sinov darsiga</b> yoziling!\n\n"
               "📚 Qaysi daraja uchun sinov darsi olmoqchisiz? Pastdagi "
               "tugmalardan birini tanlang:"),
        "ru": ("🎓 <b>Бесплатный пробный урок</b>\n\n"
               "Запишитесь на <b>бесплатный пробный урок</b> в Academia IELTS!\n\n"
               "📚 Для какого уровня хотите пробный урок? Выберите кнопку ниже:"),
        "en": ("🎓 <b>Free Trial Lesson</b>\n\n"
               "Sign up for a <b>free trial lesson</b> at Academia IELTS!\n\n"
               "📚 Which level would you like a trial for? Choose a button below:"),
    },
    "trial_goal_ask": {
        "uz": ("✅ Kurs: <b>{course}</b>\n\n"
               "💬 Qisqacha o'zingiz haqingizda va maqsadingizni yozing:\n\n"
               "<i>Kamida 10 ta belgi. Masalan: «17 yoshdaman, IELTS 7.0 olmoqchiman»</i>"),
        "ru": ("✅ Курс: <b>{course}</b>\n\n"
               "💬 Напишите кратко о себе и своей цели:\n\n"
               "<i>Минимум 10 символов. Например: «Мне 17 лет, хочу сдать IELTS на 7.0»</i>"),
        "en": ("✅ Course: <b>{course}</b>\n\n"
               "💬 Briefly describe yourself and your goal:\n\n"
               "<i>At least 10 chars. E.g. «I'm 17, targeting IELTS 7.0»</i>"),
    },
    "trial_short": {
        "uz": "⚠️ Kamida <b>10 ta belgi</b> yozing. Hozir: {n} ta.",
        "ru": "⚠️ Минимум <b>10 символов</b>. Сейчас: {n}.",
        "en": "⚠️ At least <b>10 characters</b>. Now: {n}.",
    },
    "trial_done": {
        "uz": ("✅ <b>Sinov darsiga yozildingiz!</b>\n\n"
               "📚 Kurs: <b>{course}</b>\n\n"
               "Tez orada administrator siz bilan bog'lanadi. 😊\n"
               "📞 {phone}"),
        "ru": ("✅ <b>Вы записались на пробный урок!</b>\n\n"
               "📚 Курс: <b>{course}</b>\n\n"
               "Администратор свяжется с вами в ближайшее время. 😊\n"
               "📞 {phone}"),
        "en": ("✅ <b>You've signed up for a trial lesson!</b>\n\n"
               "📚 Course: <b>{course}</b>\n\n"
               "Our admin will contact you shortly. 😊\n"
               "📞 {phone}"),
    },

    # ── Foydalanuvchiga bildirishnomalar ─────────────────
    # Kurs yozilish — tasdiqlandi
    "notify_lid_ok": {
        "uz": (
            "Salom <b>{full}</b> 👋\n\n"
            "Siz yozilgan kurs so'rovi bo'yicha admin tomonidan tasdiqlandi ✅.\n\n"
            "Tez orada admin siz bilan bog'lanadi! 📲\n\n"
            "Hurmat bilan, Academia IELTS jamoasi 🎓"
        ),
        "ru": (
            "Здравствуйте, <b>{full}</b> 👋\n\n"
            "Ваша заявка на курс подтверждена администратором ✅.\n\n"
            "Администратор свяжется с вами в ближайшее время! 📲\n\n"
            "С уважением, команда Academia IELTS 🎓"
        ),
        "en": (
            "Hello, <b>{full}</b> 👋\n\n"
            "Your course application has been confirmed by the admin ✅.\n\n"
            "Admin will contact you shortly! 📲\n\n"
            "Best regards, Academia IELTS team 🎓"
        ),
    },
    # Kurs yozilish — tasdiqlanmadi
    "notify_lid_no": {
        "uz": (
            "Salom <b>{full}</b> 👋\n\n"
            "Siz yozilgan kurs so'rovi bo'yicha admin tomonidan tasdiqlanmadi ❌.\n\n"
            "Uzur! 😔 Iltimos qaytadan so'rov yuboring yoki admin bilan bog'laning! 📞\n\n"
            "Nima uchun bekor qilingan bo'lishi mumkin? 🤔\n"
            "Maqsad noto'g'ri yozilgan bo'lishi mumkin, yoki Ism Familiya xato kiritilgan! ✍️❌\n\n"
            "Hurmat bilan, Academia IELTS jamoasi 🎓"
        ),
        "ru": (
            "Здравствуйте, <b>{full}</b> 👋\n\n"
            "Ваша заявка на курс не была подтверждена администратором ❌.\n\n"
            "Извините! 😔 Пожалуйста, повторите заявку или свяжитесь с администратором! 📞\n\n"
            "Возможные причины отказа? 🤔\n"
            "Цель указана неверно или имя/фамилия введены с ошибкой! ✍️❌\n\n"
            "С уважением, команда Academia IELTS 🎓"
        ),
        "en": (
            "Hello, <b>{full}</b> 👋\n\n"
            "Your course application was not confirmed by the admin ❌.\n\n"
            "Sorry! 😔 Please submit again or contact the admin! 📞\n\n"
            "Possible reasons? 🤔\n"
            "The goal may be incorrect, or the name entered has errors! ✍️❌\n\n"
            "Best regards, Academia IELTS team 🎓"
        ),
    },
    # Sinov darsi — tasdiqlandi
    "notify_trial_ok": {
        "uz": (
            "🙋‍♂️ Salom! <b>{full}</b>\n\n"
            "Bepul darsga yozilish so'rovingiz admin tomonidan tasdiqlandi ✅\n\n"
            "Tez orada admin siz bilan bog'lanadi 📲\n\n"
            "Hurmat bilan, Academia IELTS jamoasi 🏫🤝"
        ),
        "ru": (
            "🙋‍♂️ Здравствуйте! <b>{full}</b>\n\n"
            "Ваша заявка на бесплатный урок подтверждена администратором ✅\n\n"
            "Администратор свяжется с вами в ближайшее время 📲\n\n"
            "С уважением, команда Academia IELTS 🏫🤝"
        ),
        "en": (
            "🙋‍♂️ Hello! <b>{full}</b>\n\n"
            "Your free trial lesson request has been confirmed by the admin ✅\n\n"
            "Admin will contact you shortly 📲\n\n"
            "Best regards, Academia IELTS team 🏫🤝"
        ),
    },
    # Sinov darsi — tasdiqlanmadi
    "notify_trial_no": {
        "uz": (
            "🙋‍♂️ Salom! <b>{full}</b>\n\n"
            "Bepul darsga yozilish so'rovingiz admin tomonidan tasdiqlanmadi ❌\n\n"
            "Uzur! 🔁 Iltimos, qayta so'rov yuboring yoki admin bilan bog'laning.\n\n"
            "Hurmat bilan, Academia IELTS jamoasi 🏫"
        ),
        "ru": (
            "🙋‍♂️ Здравствуйте! <b>{full}</b>\n\n"
            "Ваша заявка на бесплатный урок не подтверждена администратором ❌\n\n"
            "Извините! 🔁 Пожалуйста, подайте заявку повторно или свяжитесь с администратором.\n\n"
            "С уважением, команда Academia IELTS 🏫"
        ),
        "en": (
            "🙋‍♂️ Hello! <b>{full}</b>\n\n"
            "Your free trial lesson request was not confirmed by the admin ❌\n\n"
            "Sorry! 🔁 Please submit again or contact the admin.\n\n"
            "Best regards, Academia IELTS team 🏫"
        ),
    },
    # Help — tasdiqlandi
    "notify_hlp_ok": {
        "uz": (
            "Salom <b>{full}</b> 👋\n\n"
            "Siz \"/help\" buyrug'i orqali yuborgan savol admin tomonidan tasdiqlandi ✅.\n\n"
            "Tez orada admin siz bilan bog'lanadi! ⏳\n\n"
            "Hurmat bilan, Academia IELTS jamoasi 🎓"
        ),
        "ru": (
            "Здравствуйте, <b>{full}</b> 👋\n\n"
            "Ваш вопрос, отправленный через \"/help\", подтверждён администратором ✅.\n\n"
            "Администратор свяжется с вами в ближайшее время! ⏳\n\n"
            "С уважением, команда Academia IELTS 🎓"
        ),
        "en": (
            "Hello, <b>{full}</b> 👋\n\n"
            "Your question sent via \"/help\" has been confirmed by the admin ✅.\n\n"
            "Admin will contact you shortly! ⏳\n\n"
            "Best regards, Academia IELTS team 🎓"
        ),
    },
    # Help — tasdiqlanmadi
    "notify_hlp_no": {
        "uz": (
            "Salom, <b>{full}</b> 🙏\n\n"
            "Siz \"/help\" buyrug'i orqali yuborilgan savol administratsiya tomonidan tasdiqlanmadi. ❌\n\n"
            "Kechirasiz, iltimos, so'rovni qayta yuboring yoki admin bilan bog'laning. 📩\n\n"
            "Hurmat bilan, Academia IELTS jamoasi. ✨"
        ),
        "ru": (
            "Здравствуйте, <b>{full}</b> 🙏\n\n"
            "Ваш вопрос, отправленный через \"/help\", не был принят администрацией. ❌\n\n"
            "Извините, пожалуйста, отправьте запрос повторно или свяжитесь с администратором. 📩\n\n"
            "С уважением, команда Academia IELTS. ✨"
        ),
        "en": (
            "Hello, <b>{full}</b> 🙏\n\n"
            "Your question sent via \"/help\" was not accepted by the administration. ❌\n\n"
            "Sorry, please submit again or contact the admin. 📩\n\n"
            "Best regards, Academia IELTS team. ✨"
        ),
    },
    # Referral — qabul qilindi
    "notify_ref_ok": {
        "uz": (
            "Salom <b>{full}</b> 👋\n\n"
            "Siz referral orqali do'stlaringizni jalb qilib botga chaqirganingiz uchun rahmat! 🙌✨\n\n"
            "Admin tomonidan qabul qilindi ✅.\n\n"
            "Bu degani \"Academia IELTS\"da o'qisangiz, oylik to'lovingiz uchun amal qiladi degani 💸📚.\n\n"
            "Hurmat bilan, Academia IELTS jamoasi 🤝🏫"
        ),
        "ru": (
            "Здравствуйте, <b>{full}</b> 👋\n\n"
            "Спасибо, что пригласили друзей через реферальную программу! 🙌✨\n\n"
            "Принято администратором ✅.\n\n"
            "Это означает, что при обучении в «Academia IELTS» это зачтётся в счёт ежемесячной оплаты 💸📚.\n\n"
            "С уважением, команда Academia IELTS 🤝🏫"
        ),
        "en": (
            "Hello, <b>{full}</b> 👋\n\n"
            "Thank you for inviting friends through the referral program! 🙌✨\n\n"
            "Accepted by the admin ✅.\n\n"
            "This means it will be applied toward your monthly tuition at \"Academia IELTS\" 💸📚.\n\n"
            "Best regards, Academia IELTS team 🤝🏫"
        ),
    },
}

LANG_NAMES = {"uz": "🇺🇿 O'zbek", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}


def t(key: str, lang: str = "uz", **kwargs) -> str:
    """Tarjimani qaytaradi. Topilmasa — o'zbek tili."""
    lang = lang if lang in ("uz", "ru", "en") else "uz"
    pool = TEXTS.get(key, {})
    text = pool.get(lang) or pool.get("uz") or f"[{key}]"
    try:
        return text.format(**kwargs) if kwargs else text
    except KeyError:
        return text
