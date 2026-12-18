import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import config
from database.db import init_db, SessionLocal
from database.repository import Repository
from database.seed import seed
from handlers import start as handlers_start, menu as handlers_menu, booking as handlers_booking
from middlewares.logging_middleware import LoggingMiddleware
from services.service import (
    ClientService, TrainerService, SubscriptionService, WorkoutService,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("bot")


async def make_services() -> dict:
    """Создаёт репозиторий и сервисы, возвращает контекст для Dispatcher."""
    session = SessionLocal()
    repo = Repository(session)
    return {
        "repo": repo,
        "session": session,
        "client_service": ClientService(repo),
        "trainer_service": TrainerService(repo),
        "subscription_service": SubscriptionService(repo),
        "workout_service": WorkoutService(repo),
    }


async def main() -> None:
    if not config.BOT_TOKEN:
        logger.error("BOT_TOKEN не задан. Установите переменную окружения BOT_TOKEN.")
        sys.exit(1)

    await init_db()

    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # DI-контекст для обработчиков (data["repo"], data["workout_service"] и т.д.)
    ctx = await make_services()
    dp["repo"] = ctx["repo"]
    dp["workout_service"] = ctx["workout_service"]
    dp["trainer_service"] = ctx["trainer_service"]
    dp["client_service"] = ctx["client_service"]
    dp["subscription_service"] = ctx["subscription_service"]

    dp.update.outer_middleware(LoggingMiddleware())

    dp.include_router(handlers_start.router)
    dp.include_router(handlers_menu.router)
    dp.include_router(handlers_booking.router)

    # Наполняем демонстрационными данными (идемпотентно)
    try:
        await seed(n_clients=20)
    except Exception as e:  # noqa: BLE001
        logger.warning("Пропускаю создание демоданных: %s", e)

    logger.info("Бот запущен, polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await ctx["session"].close()


if __name__ == "__main__":
    asyncio.run(main())