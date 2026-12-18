import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

logger = logging.getLogger("bot.middleware")


class LoggingMiddleware(BaseMiddleware):
    """Логирует каждое входящее событие: пользователь, время обработки.

    Собственный middleware, демонстрирует измерение времени обработки
    и журналирование активности пользователей.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = getattr(event, "from_user", None)
        user_id = user.id if user else None
        username = user.username if user and user.username else (user.first_name if user else "")
        start = time.perf_counter()
        try:
            return await handler(event, data)
        finally:
            duration = (time.perf_counter() - start) * 1000
            logger.info(
                "user=%s id=%s event=%s duration=%.1fms",
                username, user_id, type(event).__name__, duration,
            )