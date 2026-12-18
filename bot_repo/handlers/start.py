from aiogram import Router, F, Bot
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery

from keyboards.menu import main_menu_kb, cancel_kb, menu_kb
from services.service import ClientService
from database.repository import Repository

router = Router()


def get_repo(data: dict) -> Repository:
    return data["repo"]


@router.message(CommandStart())
async def cmd_start(message: Message, data: dict):
    repo = get_repo(data)
    await ClientService(repo).register(message.from_user.id, message.from_user.first_name or "Клиент")
    await message.answer(
        "🏋️ Добро пожаловать в бот фитнес-клуба!\n\n"
        "Я помогу вам: записаться на тренировку, посмотреть расписание, "
        "узнать статус абонемента и найти подходящее занятие.\n\n"
        "Вот главное меню:",
        reply_markup=main_menu_kb(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "Доступные команды:\n"
        "/start — начало работы\n"
        "/menu — главное меню\n"
        "/help — помощь\n"
        "/cancel — отменить текущее действие\n\n"
        "Также вы можете пользоваться кнопками меню.",
        reply_markup=main_menu_kb(),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state):
    """Отменяет текущее FSM-состояние."""
    current = await state.get_state()
    if current is None:
        await message.answer("Сейчас нет активного действия.", reply_markup=main_menu_kb())
        return
    await state.clear()
    await message.answer("Действие отменено. Возвращаемся в меню:", reply_markup=main_menu_kb())


@router.message(Command("menu"))
@router.message(F.text == "🏋️ Расписание")
async def cmd_menu(message: Message, data: dict):
    await message.answer("Главное меню:", reply_markup=main_menu_kb())
    await message.answer(
        "Выберите раздел:",
        reply_markup=menu_kb(),
    )


@router.callback_query(F.data == "menu")
async def cb_menu(callback: CallbackQuery):
    await callback.message.edit_text(
        "Главное меню. Выберите раздел:", reply_markup=menu_kb()
    )
    await callback.answer()


@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery):
    await callback.message.edit_text(
        "Помощь:\n"
        "• Расписание — ближайшие тренировки\n"
        "• Мои тренировки — на что вы записаны\n"
        "• Мой абонемент — статус абонемента\n"
        "• Поиск — найти тренировку по названию/тренеру\n"
        "• Запись на тренировку — пошаговый сценарий",
        reply_markup=menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery):
    await callback.answer(text="Используйте стрелки навигации", show_alert=False)