from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from keyboards.menu import workouts_kb, main_menu_kb, cancel_kb, menu_kb
from services.service import WorkoutService, ClientService, parse_date_text
from states.booking import BookingStates

router = Router()


def get_repo(data: dict):
    return data["repo"]


@router.message(F.text == "Записаться на тренировку")
async def start_booking(message: Message, state, data: dict):
    repo = get_repo(data)
    client = await ClientService(repo).register(message.from_user.id, message.from_user.first_name or "К")
    if not client:
        await message.answer("Не удалось зарегистрировать пользователя.", reply_markup=main_menu_kb())
        return
    # Проверяем абонемент
    sub = await repo.subscription_for_client(client.id)
    if sub is None or not sub.is_valid:
        await message.answer(
            "Для записи на тренировку нужен активный абонемент. Сначала приобретите абонемент.",
            reply_markup=main_menu_kb(),
        )
        return
    await state.set_state(BookingStates.choosing_trainer)
    text = ("Шаг 1 из 4 — выберите тренера.\n"
            "Выберите тренера или отправьте его номер:")
    await message.answer(text, reply_markup=cancel_kb())
    # Показываем тренеров
    trainers = await data["trainer_service"].list()
    lines = ["Список тренеров:"]
    for t in trainers:
        lines.append(f"{t.id}. {t.name} — {t.specialty}")
    await message.answer("\n".join(lines) if trainers else "Тренеров пока нет.")


@router.message(BookingStates.choosing_trainer)
async def choose_trainer(message: Message, state, data: dict):
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer("Пожалуйста, выберите тренера числом (например, 1).",
                             reply_markup=cancel_kb())
        return
    trainer = await data["trainer_service"].repo.get_trainer(int(raw))
    if trainer is None:
        await message.answer("Тренер с таким номером не найден. Попробуйте ещё раз.",
                             reply_markup=cancel_kb())
        return
    await state.update_data(trainer_id=trainer.id)
    await state.set_state(BookingStates.choosing_workout)
    await message.answer("Шаг 2 из 4 — выберите тренировку:", reply_markup=cancel_kb())
    workouts = await data["workout_service"].available()
    await message.answer("Доступные тренировки:", reply_markup=workouts_kb(workouts))


@router.message(BookingStates.choosing_workout)
async def choose_workout(message: Message, state, data: dict):
    raw = message.text.strip()
    if not raw.isdigit():
        await message.answer("Выберите тренировку числом.")
        return
    workout = await data["workout_service"].get(int(raw))
    if workout is None:
        await message.answer("Тренировка не найдена.")
        return
    await state.update_data(workout_id=workout.id)
    await state.set_state(BookingStates.entering_date)
    await message.answer(
        "Шаг 3 из 4 — введите дату тренировки в формате ДД.ММ.ГГГГ "
        "(например, 25.12.2026):", reply_markup=cancel_kb(),
    )


@router.message(BookingStates.entering_date)
async def enter_date(message: Message, state):
    raw = message.text.strip()
    try:
        d = parse_date_text(raw)
    except ValueError as e:
        await message.answer(str(e), reply_markup=cancel_kb())
        return
    await state.update_data(date=d.strftime("%d.%m.%Y"))
    await state.set_state(BookingStates.confirming)
    data = await state.get_data()
    await message.answer(
        f"Шаг 4 из 4 — подтвердите запись:\n"
        f"Тренер: #{data['trainer_id']}\n"
        f"Тренировка: #{data['workout_id']}\n"
        f"Дата: {data['date']}\n\n"
        f"Отправьте «Да» для подтверждения или «Отмена».",
        reply_markup=cancel_kb(),
    )


@router.message(BookingStates.confirming)
async def confirm(message: Message, state, data: dict):
    text = message.text.strip().lower()
    if text in ("да", "yes", "подтвердить", "👍"):
        d = await state.get_data()
        client = await ClientService(get_repo(data)).register(
            message.from_user.id, message.from_user.first_name or "К")
        try:
            workout = await WorkoutService(get_repo(data)).enroll(
                int(d["workout_id"]), client.id)
        except ValueError as e:
            await message.answer(f"Не удалось записаться: {e}", reply_markup=main_menu_kb())
            await state.clear()
            return
        await state.clear()
        await message.answer(
            f"✅ Вы записаны на тренировку «{workout.title}»!\n"
            f"Дата: {workout.date_time.strftime('%d.%m.%Y %H:%M')}",
            reply_markup=main_menu_kb(),
        )
    else:
        await state.clear()
        await message.answer("Запись отменена.", reply_markup=main_menu_kb())


# --- Callback-запись с Inline-кнопки ---
@router.callback_query(F.data.startswith("workout:"))
async def cb_workout(callback: CallbackQuery, data: dict):
    workout_id = int(callback.data.split(":")[1])
    workout = await WorkoutService(get_repo(data)).get(workout_id)
    if workout is None:
        await callback.answer("Тренировка не найдена", show_alert=True)
        return
    client = await ClientService(get_repo(data)).register(
        callback.from_user.id, callback.from_user.first_name or "К")
    enrolled = any(c.id == client.id for c in workout.clients)
    text = (
        f"🎽 {workout.title}\n"
        f"👤 Тренер: {workout.trainer.name if workout.trainer else '—'}\n"
        f"📅 {workout.date_time.strftime('%d.%m.%Y %H:%M')}\n"
        f"Мест: {max(workout.places_left, 0)}/{workout.max_clients}"
    )
    await callback.message.edit_text(text, reply_markup=workout_actions_kb(workout.id, enrolled))
    await callback.answer()


@router.callback_query(F.data.startswith("enroll:"))
async def cb_enroll(callback: CallbackQuery, data: dict):
    workout_id = int(callback.data.split(":")[1])
    repo = get_repo(data)
    client = await ClientService(repo).register(callback.from_user.id, callback.from_user.first_name or "К")
    sub = await repo.subscription_for_client(client.id)
    if sub is None or not sub.is_valid:
        await callback.message.edit_text(
            "Нет активного абонемента. Запись невозможна.", reply_markup=main_menu_kb())
        await callback.answer()
        return
    try:
        workout = await WorkoutService(repo).enroll(workout_id, client.id)
    except ValueError as e:
        await callback.message.edit_text(str(e), reply_markup=menu_kb())
        await callback.answer()
        return
    await callback.message.edit_text(
        f"✅ Вы записаны на «{workout.title}»!",
        reply_markup=menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("unenroll:"))
async def cb_unenroll(callback: CallbackQuery, data: dict):
    workout_id = int(callback.data.split(":")[1])
    repo = get_repo(data)
    client = await ClientService(repo).register(callback.from_user.id, callback.from_user.first_name or "К")
    try:
        workout = await WorkoutService(repo).cancel_enroll(workout_id, client.id)
    except ValueError as e:
        await callback.message.edit_text(str(e), reply_markup=menu_kb())
        await callback.answer()
        return
    await callback.message.edit_text(f"Запись отменена: «{workout.title}»", reply_markup=menu_kb())
    await callback.answer()


# --- Пагинация тренировок/тренеров ---
@router.callback_query(F.data.startswith("wpage:"))
async def cb_wpage(callback: CallbackQuery, data: dict):
    page = int(callback.data.split(":")[1])
    workouts = await WorkoutService(get_repo(data)).available()
    await callback.message.edit_text("Расписание:", reply_markup=workouts_kb(workouts, page))
    await callback.answer()


@router.callback_query(F.data.startswith("tpage:"))
async def cb_tpage(callback: CallbackQuery, data: dict):
    page = int(callback.data.split(":")[1])
    trainers = await data["trainer_service"].list()
    # переиспользуем список тренеров
    await callback.message.edit_text(
        "Тренеры:", reply_markup=__import__("keyboards.menu", fromlist=["trainers_kb"]).trainers_kb(trainers, page))
    await callback.answer()