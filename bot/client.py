"""Telegram client and scheduler initialization."""

from telethon import TelegramClient
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from pytz import timezone

from .config import (
    TELEGRAM_API_ID,
    TELEGRAM_API_HASH,
    TELEGRAM_BOT_TOKEN,
    MYSQL_HOST,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DATABASE,
    TIMEZONE,
)

client = TelegramClient("sessions/bot", TELEGRAM_API_ID, TELEGRAM_API_HASH).start(
    bot_token=TELEGRAM_BOT_TOKEN
)

scheduler = AsyncIOScheduler(
    timezone=timezone(TIMEZONE),
    jobstores={
        "default": SQLAlchemyJobStore(
            url=f"mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DATABASE}"
        )
    },
)
