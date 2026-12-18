from aiogram.types import (
    KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import PAGE_SIZE


# --- Reply-клавиатура главного меню ---
def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🏋️ Расписание"),
             KeyboardButton(text="📋 Мои тренировки")],
            [KeyboardButton(text="Записаться на тренировку")],
            [KeyboardButton(text="💳 Мой абонемент"),
             KeyboardButton(text="🔍 Поиск")],
            [KeyboardButton(text="❓ Помощь")],
        ],
        resize_keyboard=True,
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🚫 Отмена")]],
        resize_keyboard=True,
    )


# --- Inline-клавиатуры ---
def trainers_kb(trainers, page: int = 0) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    start = page * PAGE_SIZE
    for t in trainers[start:start + PAGE_SIZE]:
        builder.button(text=t.name, callback_data=f"trainer:{t.id}")
    if len(trainers) > PAGE_SIZE:
        rows = (len(trainers) + PAGE_SIZE - 1) // PAGE_SIZE
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"tpage:{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{rows}", callback_data="noop"))
        if page < rows - 1:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"tpage:{page + 1}"))
        builder.row(*nav)
    return builder.as_markup()


def workouts_kb(workouts, page: int = 0, prefix="workout") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    start = page * PAGE_SIZE
    for w in workouts[start:start + PAGE_SIZE]:
        label = f"{w.title}" + (f" — {w.trainer.name}" if w.trainer else "")
        builder.button(text=label, callback_data=f"{prefix}:{w.id}")
    if len(workouts) > PAGE_SIZE:
        rows = (len(workouts) + PAGE_SIZE - 1) // PAGE_SIZE
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"wpage:{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{rows}", callback_data="noop"))
        if page < rows - 1:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"wpage:{page + 1}"))
        builder.row(*nav)
    return builder.as_markup()


def workout_actions_kb(workout_id: int, enrolled: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if not enrolled:
        builder.button(text="✅ Записаться", callback_data=f"enroll:{workout_id}")
    else:
        builder.button(text="❌ Отменить запись", callback_data=f"unenroll:{workout_id}")
    builder.button(text="🔙 Назад", callback_data="menu")
    return builder.as_markup()


def menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🏋️ Расписание", callback_data="menu")
    builder.button(text="📋 Мои тренировки", callback_data="myworkouts")
    builder.button(text="💳 Мой абонемент", callback_data="mysubscription")
    builder.button(text="🔍 Найти", callback_data="search")
    builder.button(text="❓ Помощь", callback_data="help")
    builder.adjust(1)
    return builder.as_markup()