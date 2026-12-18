from datetime import datetime, date

from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, ForeignKey, Table, Boolean,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

workout_clients = Table(
    "workout_clients",
    Base.metadata,
    Column("workout_id", Integer, ForeignKey("workouts.id"), primary_key=True),
    Column("client_id", Integer, ForeignKey("clients.id"), primary_key=True),
)


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, index=True)
    name = Column(String(120))
    email = Column(String(120), default="")
    registered_at = Column(DateTime, default=datetime.utcnow)

    subscriptions = relationship("Subscription", back_populates="client",
                                 cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Client {self.id} {self.name}>"


class Trainer(Base):
    __tablename__ = "trainers"

    id = Column(Integer, primary_key=True)
    name = Column(String(120))
    specialty = Column(String(120), default="")

    workouts = relationship("Workout", back_populates="trainer")


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    type = Column(String(60))
    price = Column(Float, default=0)
    status = Column(String(20), default="active")  # active / frozen / expired
    end_date = Column(Date, default=date.today)

    client = relationship("Client", back_populates="subscriptions")

    @property
    def is_valid(self):
        return self.status == "active" and self.end_date >= date.today()


class Workout(Base):
    __tablename__ = "workouts"

    id = Column(Integer, primary_key=True)
    trainer_id = Column(Integer, ForeignKey("trainers.id"))
    title = Column(String(120))
    wtype = Column(String(20), default="group")  # individual / group
    date_time = Column(DateTime)
    max_clients = Column(Integer, default=6)
    status = Column(String(20), default="planned")  # planned / cancelled / done

    trainer = relationship("Trainer", back_populates="workouts")
    clients = relationship("Client", secondary=workout_clients)

    @property
    def places_left(self):
        return self.max_clients - len(self.clients)

    def __repr__(self):
        return f"<Workout {self.id} {self.title}>"