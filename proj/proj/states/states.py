# states/states.py
from aiogram.fsm.state import State, StatesGroup


class RegStates(StatesGroup):
    lang       = State()   # til tanlash (ro'yxatdan o'tishning 1-bosqichi)
    first_name = State()
    last_name  = State()
    phone      = State()


class AdminStates(StatesGroup):
    add_name     = State()
    add_desc     = State()
    edit_sel     = State()
    edit_name    = State()
    edit_desc    = State()
    del_sel      = State()
    broadcast    = State()
    # Muvaffaqiyat qo'shish
    succ_name       = State()
    succ_course     = State()
    succ_result     = State()
    succ_country    = State()
    succ_study_year = State()
    succ_story      = State()
    succ_media      = State()
    succ_ready      = State()
    # Yangilik qo'shish
    news_add        = State()
    # Admin qo'shish
    admin_add_name  = State()
    admin_add_id    = State()


class EnrollStates(StatesGroup):
    goal = State()


class ProfileStates(StatesGroup):
    edit_first = State()
    edit_last  = State()
    edit_phone = State()


class HelpStates(StatesGroup):
    question = State()


class TrialStates(StatesGroup):
    goal = State()


class AIChatStates(StatesGroup):
    chatting = State()   # "Academia AI" bilan erkin suhbat rejimi
