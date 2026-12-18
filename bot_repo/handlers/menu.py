from datetime import datetime

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from keyboards.menu import (
    menu_kb, workouts_kb, workout_actions_kb,
    main_menu_kb, cancel_kb,
)
from services.service import SubscriptionService, WorkoutService, ClientService
from states.booking import BookingStates

router = Router()


def fmt_workout(w) -> str:
    date_str = w.date_time.strftime("%d.%m.%Y %H:%M") if w.date_time else "—"
    trainer = w.trainer.name if w.trainer else "—"
    kind = "Индивидуальная" if w.wtype == "individual" else "Групповая"
    return (f"🎽 {w.title}\n"
            f"👤 Тренер: {trainer}\n"
            f"📅 {date_str}\n"
            f"Тип: {kind}\n"
            f"Мест: {max(w.places_left, 0)}/{w.max_clients}")


@router.message(F.text == "❓ Помощь")
async def msg_help(message: Message):
    await message.answer(
        "Это бот фитнес-клуба. Доступные действия:\n"
        "• Записаться на тренировку\n"
        "• Просмотреть расписание\n"
        "• Узнать статус абонемента\n"
        "• Найти тренировку\n\n"
        "Чтобы записаться, нажмите «🏋️ Расписание» и выберите занятие.", reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "schedule")
async def cb_schedule(callback: CallbackQuery, data: dict):
    workouts = await WorkoutService(data["repo"]).available()
    if not workouts:
        await callback.message.edit_text("Сейчас нет доступных тренировок.", reply_markup=menu_kb())
        await callback.answer()
        return
    await callback.message.edit_text(
        "🏋️ Расписание тренировок:", reply_markup=workouts_kb(workouts)
    )
    await callback.answer()


@router.callback_query(F.data == "myworkouts")
async def cb_myworkouts(callback: CallbackQuery, data: dict):
    repo = data["repo"]
    client = await ClientService(repo).register(callback.from_user.id, "Клиент")
    recs = [
        w for w in await WorkoutService(repo).available()
        if any(c.id == client.id for c in w.clients)
    ]
    if not recs:
        await callback.message.edit_text(
            "Вы пока не записаны на тренировки.", reply_markup=menu_kb()
        )
        await callback.answer()
        return
    text = "📋 Ваши тренировки:\n\n" + "\n\n".join(fmt_workout(w) for w in recs)
    await callback.message.edit_text(text, reply_markup=menu_kb())
    await callback.answer()


@router.callback_query(F.data == "mysubscription")
async def cb_subscription(callback: CallbackQuery, data: dict):
    repo = data["repo"]
    client = await ClientService(repo).register(callback.from_user.id, "Клиент")
    sub, issue = await SubscriptionService(repo).get_valid(client.id)
    if sub is None:
        await callback.message.edit_text(
            f"💳 Мой абонемент:\n\n{issue}.", reply_markup=menu_kb()
        )
        await callback.answer()
        return
    end = sub.end_date.strftime("%d.%m.%Y") if sub.end_date else "—"
    await callback.message.edit_text(
        f"💳 Мой абонемент:\nТип: {sub.type}\nЦена: {sub.price:.0f} ₽\n"
        f"Статус: {sub.status}\nДействует до: {end}\n\nСтатус: активен ✅",
        reply_markup=menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "search")
async def cb_search(callback: CallbackQuery, state):
    await state.set_state("search_wait")
    await callback.message.edit_text(
        "🔍 Введите текст для поиска (название тренировки, тип или имя тренера):"
    )
    await callback.answer()


@router.message(F.text)
async def do_search(message: Message, state, data: dict):
    if await state.get_state() != "search_wait":
        return
    results = await WorkoutService(data["repo"]).search(message.text.strip())
    await state.clear()
    if not results:
        await message.answer("По запросу ничего не найдено.", reply_markup=main_menu_kb())
        return
    await message.answer(
        f"Результаты поиска ({len(results)}):",
        reply_markup=workouts_kb(results),
    )


@router.message(F.text == "📋 Мои тренировки")
async def msg_myworkouts(message: Message, data: dict):
    repo = data["repo"]
    client = await ClientService(repo).register(message.from_user.id, message.from_user.first_name or "К")
    recs = [
        w for w in await WorkoutService(repo).available()
        if any(c.id == client.id for c in w.clients)
    ]
    if not recs:
        await message.answer("Вы пока не записаны на тренировки.", reply_markup=main_menu_kb())
        return
    await message.answer("📋 Ваши тренировки:\n\n" + "\n\n".join(fmt_workout(w) for w in recs),
                         reply_markup=main_menu_kb())


@router.message(F.text == "💳 Мой абонемент")
async def msg_subscription(message: Message, data: dict):
    repo = data["repo"]
    client = await ClientService(repo).register(message.from_user.id, message.from_user.first_name or "К")
    sub, issue = await SubscriptionService(repo).get_valid(client.id)
    if sub is None:
        await message.answer(f"💳 Мой абонемент:\n\n{issue}.", reply_markup=main_menu_kb())
        return
    end = sub.end_date.strftime("%d.%m.%Y") if sub.end_date else "—"
    await message.answer(
        f"💳 Мой абонемент:\nТип: {sub.type}\nЦена: {sub.price:.0f} ₽\n"
        f"Статус: {sub.status}\nДействует до: {end}\n\nСтатус: активен ✅",
        reply_markup=main_menu_kb(),
    )


@router.message(F.text == "🔍 Поиск")
async def msg_search(message: Message, state):
    await state.set_state("search_wait")
    await message.answer("🔍 Введите текст для поиска:", reply_markup=cancel_kb())