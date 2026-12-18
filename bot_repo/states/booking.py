from aiogram.fsm.state import StatesGroup, State


class BookingStates(StatesGroup):
    """Многошаговый сценарий записи на тренировку (минимум 4 состояния)."""

    choosing_trainer = State()   # шаг 1: выбор тренера
    choosing_workout = State()   # шаг 2: выбор тренировки
    entering_date = State()      # шаг 3: ввод даты
    confirming = State()         # шаг 4: подтверждение


class BuySubscriptionStates(StatesGroup):
    choosing_type = State()
    entering_price = State()