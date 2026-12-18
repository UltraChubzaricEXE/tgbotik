from datetime import datetime, timedelta

from .db import SessionLocal
from .repository import Repository
from .models import Client, Trainer, Subscription, Workout, Base
from sqlalchemy import select

TRAINERS = [
    ("Олег Смирнов", "Силовые тренировки"),
    ("Марина Ковалёва", "Пилатес и растяжка"),
    ("Денис Волков", "Кроссфит"),
    ("Анна Морозова", "Йога"),
    ("Виктор Лебедев", "Кардио"),
]


async def seed(n_clients: int = 20):
    """Заполняет базу тестовыми данными (клиенты, тренеры, абонементы, тренировки)."""
    async with SessionLocal() as session:
        repo = Repository(session)
        await session.execute(select(Client.id).limit(1))

        trainer_rows = [Trainer(name=n, specialty=s) for n, s in TRAINERS]
        existing = (await session.execute(select(Trainer))).scalars().all()
        if not existing:
            session.add_all(trainer_rows)
            await session.commit()

        trainers = list((await session.execute(select(Trainer))).scalars())
        if not trainers:
            return

        base = datetime.utcnow() + timedelta(hours=2)
        for i in range(n_clients):
            c = await repo.get_or_create_client(1000000 + i, f"Клиент {i + 1}")
            await repo.create_subscription(c.id, "Годовой" if i % 2 == 0 else "Месячный",
                                           float(30000 if i % 2 == 0 else 3500))

        for i in range(12):
            t = trainers[i % len(trainers)]
            w = Workout(
                trainer=t,
                title=f"Тренировка {i + 1}",
                wtype="individual" if i % 3 == 0 else "group",
                date_time=base + timedelta(days=i, hours=(i % 8)),
                max_clients=1 if i % 3 == 0 else 6,
                status="planned",
            )
            session.add(w)
        await session.commit()