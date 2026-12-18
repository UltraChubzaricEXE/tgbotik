from datetime import datetime

from sqlalchemy import select, delete, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Client, Trainer, Subscription, Workout


class Repository:
    """Асинхронный доступ к данным через SQLAlchemy.

    Бизнес-логика живёт в service-слое, этот класс отвечает только за хранение.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    # --- Client ---
    async def get_or_create_client(self, telegram_id: int, name: str) -> Client:
        client = await self.get_client_by_telegram(telegram_id)
        if client is None:
            client = Client(telegram_id=telegram_id, name=name)
            self.session.add(client)
            await self.session.commit()
        return client

    async def get_client_by_telegram(self, telegram_id: int) -> Client | None:
        stmt = select(Client).where(Client.telegram_id == telegram_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_client(self, client_id: int) -> Client | None:
        return await self.session.get(Client, client_id)

    async def list_clients(self) -> list[Client]:
        return list((await self.session.execute(select(Client))).scalars())

    # --- Trainer ---
    async def list_trainers(self) -> list[Trainer]:
        stmt = select(Trainer).order_by(Trainer.name)
        return list((await self.session.execute(stmt)).scalars())

    async def get_trainer(self, trainer_id: int) -> Trainer | None:
        return await self.session.get(Trainer, trainer_id)

    # --- Subscription ---
    async def subscription_for_client(self, client_id: int) -> Subscription | None:
        stmt = (
            select(Subscription)
            .where(Subscription.client_id == client_id)
            .order_by(Subscription.id.desc())
        )
        return (await self.session.execute(stmt)).scalars().first()

    async def create_subscription(self, client_id: int, stype: str, price: float) -> Subscription:
        sub = Subscription(client_id=client_id, type=stype, price=price, status="active")
        self.session.add(sub)
        await self.session.commit()
        return sub

    async def get_subscription(self, sub_id: int) -> Subscription | None:
        return await self.session.get(Subscription, sub_id)

    async def set_subscription_status(self, sub_id: int, status: str) -> None:
        await self.session.execute(
            update(Subscription).where(Subscription.id == sub_id).values(status=status)
        )
        await self.session.commit()

    async def delete_subscription(self, sub_id: int) -> None:
        await self.session.execute(delete(Subscription).where(Subscription.id == sub_id))
        await self.session.commit()

    # --- Workout ---
    async def list_workouts(self, status="planned") -> list[Workout]:
        stmt = (
            select(Workout)
            .options(selectinload(Workout.clients), selectinload(Workout.trainer))
            .where(Workout.status == status)
            .order_by(Workout.date_time)
        )
        return list((await self.session.execute(stmt)).scalars())

    async def get_workout(self, workout_id: int) -> Workout | None:
        stmt = (
            select(Workout)
            .options(selectinload(Workout.clients), selectinload(Workout.trainer))
            .where(Workout.id == workout_id)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def create_workout(self, trainer_id: int, title: str, wtype: str,
                             date_time: datetime, max_clients: int) -> Workout:
        w = Workout(trainer_id=trainer_id, title=title, wtype=wtype,
                    date_time=date_time, max_clients=max_clients)
        self.session.add(w)
        await self.session.commit()
        return w

    async def update_workout_status(self, workout_id: int, status: str) -> None:
        await self.session.execute(
            update(Workout).where(Workout.id == workout_id).values(status=status)
        )
        await self.session.commit()

    async def add_client_to_workout(self, workout_id: int, client_id: int) -> bool:
        workout = await self.get_workout(workout_id)
        client = await self.get_client(client_id)
        if workout is None or client is None:
            return False
        if client in workout.clients:
            return False
        if workout.places_left <= 0:
            return False
        workout.clients.append(client)
        await self.session.commit()
        return True

    async def remove_client_from_workout(self, workout_id: int, client_id: int) -> bool:
        workout = await self.get_workout(workout_id)
        if workout is None:
            return False
        client = await self.get_client(client_id)
        if client in workout.clients:
            workout.clients.remove(client)
            await self.session.commit()
            return True
        return False

    # --- Search ---
    async def search_workouts(self, query: str) -> list[Workout]:
        stmt = (
            select(Workout)
            .options(selectinload(Workout.clients), selectinload(Workout.trainer))
            .where(
                Workout.title.contains(query) | Workout.wtype.contains(query) |
                Workout.trainer.has(Trainer.name.contains(query))
            )
            .order_by(Workout.date_time)
        )
        return list((await self.session.execute(stmt)).scalars())

    # --- Stats ---
    async def count_clients(self) -> int:
        return len((await self.session.execute(select(Client.id))).scalars().all())

    async def count_workouts(self) -> int:
        return len((await self.session.execute(select(Workout.id))).scalars().all())

    async def started_trainings_count(self) -> int:
        return len((await self.session.execute(
            select(Workout.clients).select_from(Workout).scalars())).all())