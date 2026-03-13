"""KBP Schedule Bot — entry point."""

import logging

from bot.client import client, scheduler
import bot.handlers  # noqa: F401 — registers all handlers

logging.basicConfig(
    format='%(asctime)s %(levelname)s %(message)s',
    level=logging.INFO,
    datefmt='%Y-%m-%d %H:%M:%S %Z',
)

if __name__ == '__main__':
    scheduler.start()
    client.run_until_disconnected()
