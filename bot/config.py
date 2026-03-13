"""Configuration module — loads settings from .env and JSON files."""

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def _getenv(key: str) -> str:
    value = os.environ.get(key)
    if value is None:
        raise EnvironmentError(f"Environment variable {key} is missing")
    return value


# Telegram credentials
TELEGRAM_API_ID = _getenv("TELEGRAM_API_ID")
TELEGRAM_API_HASH = _getenv("TELEGRAM_API_HASH")
TELEGRAM_BOT_TOKEN = _getenv("TELEGRAM_BOT_TOKEN")

FEEDBACK_CHANNEL_ID = int(_getenv("FEEDBACK_CHANNEL_ID"))

# MySQL credentials
MYSQL_HOST = _getenv("MYSQL_HOST")
MYSQL_USER = _getenv("MYSQL_USER")
MYSQL_PASSWORD = _getenv("MYSQL_PASSWORD")
MYSQL_DATABASE = _getenv("MYSQL_DATABASE")

TIMEZONE = "Europe/Minsk"

# ── Messages ──────────────────────────────────────────────────────────
MESSAGES: dict = {}


def _load_messages() -> None:
    path = BASE_DIR / "messages.json"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for key, value in data.items():
        MESSAGES[key] = "\n".join(value) if isinstance(value, list) else value


# ── Schedule times ────────────────────────────────────────────────────
SCHEDULE: dict = {}


def _load_schedule() -> None:
    path = BASE_DIR / "schedule.json"
    with open(path, "r", encoding="utf-8") as f:
        SCHEDULE.update(json.load(f))


_load_messages()
_load_schedule()
