import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Токен бота берётся из переменной окружения (НИКОГДА не публиковать в Git)
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{BASE_DIR / 'bot.db'}")

# Telegram ID администратора (для роли администратора), берётся из окружения
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]

PAGE_SIZE = 5