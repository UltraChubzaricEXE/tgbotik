from datetime import datetime, date, timedelta

from database.repository import Repository


class ClientService:
    def __init__(self, repo: Repository):
        self.repo = repo

    async def register(self, telegram_id: int, name: str):
        client = await self.repo.get_or_create_client(telegram_id, name)
        sub = await self.repo.subscription_for_client(client.id)
        return client, sub is not None


class TrainerService:
    def __init__(self, repo: Repository):
        self.repo = repo

    async def list(self):
        return await self.repo.list_trainers()


class SubscriptionService:
    def __init__(self, repo: Repository):
        self.repo = repo

    async def get_valid(self, client_id: int):
        sub = await self.repo.subscription_for_client(client_id)
        if sub is None:
            return None, "У вас пока нет абонемента"
        if not sub.is_valid:
            return sub, "Абонемент недействителен (истёк или заморожен)"
        return sub, None

    async def buy(self, client_id: int, stype: str, price: float):
        if price <= 0:
            raise ValueError("Цена должна быть положительной")
        if stype not in ("Месячный", "Годовой"):
            raise ValueError("Неизвестный тип абонемента")
        return await self.repo.create_subscription(client_id, stype, price)

    async def cancel(self, sub_id: int, client_id: int):
        sub = await self.repo.get_subscription(sub_id)
        if sub is None:
            raise ValueError("Абонемент не найден")
        if sub.client_id != client_id:
            raise ValueError("Это не ваш абонемент")
        await self.repo.delete_subscription(sub_id)


class WorkoutService:
    def __init__(self, repo: Repository):
        self.repo = repo

    async def available(self):
        return await self.repo.list_workouts(status="planned")

    async def get(self, workout_id: int):
        return await self.repo.get_workout(workout_id)

    async def search(self, query: str):
        return await self.repo.search_workouts(query)

    async def enroll(self, workout_id: int, client_id: int):
        workout = await self.repo.get_workout(workout_id)
        if workout is None:
            raise ValueError("Тренировка не найдена")
        if workout.status != "planned":
            raise ValueError("Тренировка недоступна для записи")
        if workout.places_left <= 0:
            raise ValueError("Нет свободных мест")
        if any(c.id == client_id for c in workout.clients):
            raise ValueError("Вы уже записаны на эту тренировку")
        ok = await self.repo.add_client_to_workout(workout_id, client_id)
        if not ok:
            raise ValueError("Не удалось записаться")
        return workout

    async def cancel_enroll(self, workout_id: int, client_id: int):
        workout = await self.repo.get_workout(workout_id)
        if workout is None:
            raise ValueError("Тренировка не найдена")
        if not any(c.id == client_id for c in workout.clients):
            raise ValueError("Вы не записаны на эту тренировку")
        await self.repo.remove_client_from_workout(workout_id, client_id)
        return workout


def parse_date_text(text: str) -> date:
    """Строго разбирает дату 'дд.мм.гггг'. Бросает ValueError для валидации."""
    try:
        d = datetime.strptime(text.strip(), "%d.%m.%Y").date()
    except ValueError:
        raise ValueError("Дата должна быть в формате ДД.ММ.ГГГГ (например, 25.12.2026)")
    if d < date.today():
        raise ValueError("Дата не может быть в прошлом")
    return d


def parse_qty_text(text: str, max_qty: int) -> int:
    """Разбирает целое число мест/значение с проверкой диапазона."""
    try:
        qty = int(text.strip())
    except ValueError:
        raise ValueError("Введите целое число")
    if qty <= 0 or qty > max_qty:
        raise ValueError(f"Число должно быть от 1 до {max_qty}")
    return qty