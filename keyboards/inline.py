from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def volunteer_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Відкриті завдання", callback_data="tasks")],
        [InlineKeyboardButton(text="📁 Мої заявки",        callback_data="my_apps")],
        [InlineKeyboardButton(text="👤 Мій профіль",       callback_data="profile")],
    ])


def organizer_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Мої події",         callback_data="my_events")],
        [InlineKeyboardButton(text="📋 Нові заявки",       callback_data="applicants")],
        [InlineKeyboardButton(text="👤 Мій профіль",       callback_data="profile")],
    ])


def admin_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика",        callback_data="stats")],
        [InlineKeyboardButton(text="🚨 Скарги",            callback_data="complaints")],
        [InlineKeyboardButton(text="📋 Відкриті завдання", callback_data="tasks")],
        [InlineKeyboardButton(text="👤 Мій профіль",       callback_data="profile")],
    ])


def back_menu(role: str) -> InlineKeyboardMarkup:
    cb = "menu_volunteer" if role == "volunteer" else ("menu_organizer" if role == "organiser" else "menu_admin")
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩ Назад", callback_data=cb)]
    ])
