"""Handler for 'Когда Кончится?' — shows time left until end of current/next lesson."""
import logging
from datetime import datetime, timezone, timedelta
from telethon import events
from ..client import client
from ..config import MESSAGES, SCHEDULE
from ..keyboards.menus import back_to_main
from .common import error_handler

logger = logging.getLogger(__name__)
tz = timezone(timedelta(hours=3))

# schedule.json structure:
# {
#   "regular": ["8:00", ...],   — Mon, Tue, Wed, Fri  (weekday 0,1,2,4)
#   "thursday": [...],          — Thu (weekday 3)
#   "saturday": [...]           — Sat (weekday 5)
# }
# Each start time, lesson duration = 45 min
LESSON_DURATION = timedelta(minutes=45)


def _get_timetable(weekday: int) -> list[tuple[datetime, datetime]]:
    """Return list of (start, end) datetimes for today based on weekday."""
    if weekday == 3:
        starts_str = SCHEDULE['thursday']
    elif weekday == 5:
        starts_str = SCHEDULE['saturday']
    else:
        starts_str = SCHEDULE['regular']

    now = datetime.now(tz)
    result = []
    for t in starts_str:
        h, m = map(int, t.split(':'))
        start = now.replace(hour=h, minute=m, second=0, microsecond=0)
        end = start + LESSON_DURATION
        result.append((start, end))
    return result


def _format_delta(delta: timedelta) -> str:
    total = int(delta.total_seconds())
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h} ч {m} мин"
    if m:
        return f"{m} мин {s} сек" if s else f"{m} мин"
    return f"{s} сек"


def get_when_end_text() -> str:
    now = datetime.now(tz)
    weekday = now.weekday()

    # Sunday — no lessons
    if weekday == 6:
        return "🏠 Сегодня воскресенье, уроков нет!"

    timetable = _get_timetable(weekday)
    day_names = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
    day = day_names[weekday].capitalize()

    # Check if we're currently in a lesson
    for i, (start, end) in enumerate(timetable):
        if start <= now < end:
            left = end - now
            return (
                f"⏰ **{day}**, {now.strftime('%H:%M')}\n"
                f"\n"
                f"📚 Сейчас идёт **{i+1}-й урок**\n"
                f"⏳ До конца: **{_format_delta(left)}** (до {end.strftime('%H:%M')})\n"
            )

    # Between lessons — find next
    for i, (start, end) in enumerate(timetable):
        if now < start:
            left = start - now
            return (
                f"⏰ **{day}**, {now.strftime('%H:%M')}\n"
                f"\n"
                f"✅ Сейчас перемена\n"
                f"📚 Следующий: **{i+1}-й урок** начнётся через **{_format_delta(left)}** (в {start.strftime('%H:%M')})\n"
            )

    # All lessons done for today
    return f"✅ **{day}**: все уроки закончились. Отдыхай!"


@client.on(events.CallbackQuery(data='menu:when_end'))
@error_handler
async def when_end_handler(event: events.CallbackQuery.Event):
    await event.answer()
    text = get_when_end_text()
    await client.edit_message(
        event.chat_id,
        event.message_id,
        text,
        parse_mode='md',
        buttons=back_to_main(),
    )
