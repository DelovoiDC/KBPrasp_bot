"""Handler for 'Когда Кончится?' and 'Че По Выходным?' features."""
import logging
from datetime import date, datetime, timezone, timedelta
from telethon import events
from ..client import client
from ..config import MESSAGES, SCHEDULE
from ..keyboards.menus import back_to_main
from .common import error_handler

logger = logging.getLogger(__name__)
tz = timezone(timedelta(hours=3))
LESSON_DURATION = timedelta(minutes=45)

# ── Расписание выходных / сокращённых / праздников (из календаря) ────
# Формат: date(год, месяц, день) -> тип
SPECIAL_DAYS: dict[date, str] = {
    # Апрель 2026
    date(2026, 4, 20): 'holiday',
    date(2026, 4, 21): 'holiday',
    date(2026, 4, 26): 'holiday',
    date(2026, 4, 30): 'short',
    # Май 2026
    date(2026, 5, 1): 'holiday',   # День труда
    date(2026, 5, 2): 'holiday',
    date(2026, 5, 3): 'holiday',
    date(2026, 5, 8): 'short',
    date(2026, 5, 9): 'holiday',   # День Победы
    date(2026, 5, 10): 'holiday',
}

HOLIDAY_NAMES: dict[date, str] = {
    date(2026, 4, 20): 'выходной',
    date(2026, 4, 21): 'выходной',
    date(2026, 4, 26): 'выходной',
    date(2026, 4, 30): 'сокращённый день',
    date(2026, 5, 1): '🌷 День труда',
    date(2026, 5, 2): 'выходной',
    date(2026, 5, 3): 'выходной',
    date(2026, 5, 8): 'сокращённый день',
    date(2026, 5, 9): '🎖 День Победы',
    date(2026, 5, 10): 'выходной',
}

SHORT_DAY_NOTE = "\n    └ 1–6 уроки полные, 7–13 сокращены"


def _get_timetable(weekday: int) -> list[tuple[datetime, datetime]]:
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
    today = now.date()
    weekday = now.weekday()

    if weekday == 6:
        return "🏠 Сегодня воскресенье, уроков нет!"

    # Проверяем праздник/выходной
    if today in SPECIAL_DAYS:
        dtype = SPECIAL_DAYS[today]
        name = HOLIDAY_NAMES.get(today, '')
        if dtype == 'holiday':
            return f"🎉 Сегодня **{name}** — уроков нет! Отдыхай!"
        elif dtype == 'short':
            return (
                f"⏰ Сегодня **{name}**{SHORT_DAY_NOTE}\n"
                f"\nВсё равно считаю время до конца урока:"
                + "\n" + _calc_lesson_time(now, weekday)
            )

    return _calc_lesson_time(now, weekday)


def _calc_lesson_time(now: datetime, weekday: int) -> str:
    day_names = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    day = day_names[weekday]
    timetable = _get_timetable(weekday)

    for i, (start, end) in enumerate(timetable):
        if start <= now < end:
            left = end - now
            return (
                f"⏰ **{day}**, {now.strftime('%H:%M')}\n"
                f"\n"
                f"📚 Сейчас идёт **{i+1}-й урок**\n"
                f"⏳ До конца: **{_format_delta(left)}** (до {end.strftime('%H:%M')})\n"
            )

    for i, (start, end) in enumerate(timetable):
        if now < start:
            left = start - now
            return (
                f"⏰ **{day}**, {now.strftime('%H:%M')}\n"
                f"\n"
                f"✅ Сейчас перемена\n"
                f"📚 Следующий: **{i+1}-й урок** через **{_format_delta(left)}** (в {start.strftime('%H:%M')})\n"
            )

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


# ── Че По Выходным? ──────────────────────────────────────────────────

def get_weekends_text() -> str:
    today = datetime.now(tz).date()
    # Ближайшие 14 дней
    lines = []
    month_names = [
        '', 'января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
        'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'
    ]
    day_names_short = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    found = False

    for delta in range(0, 21):
        d = today + timedelta(days=delta)
        weekday = d.weekday()  # 0=пн, 6=вс
        is_weekend_natural = weekday == 6  # только воскресенье — всегда выходной
        # Суббота — рабочая, если не в SPECIAL_DAYS
        in_special = d in SPECIAL_DAYS

        dtype = SPECIAL_DAYS.get(d)
        name = HOLIDAY_NAMES.get(d, '')

        if dtype == 'holiday' or is_weekend_natural:
            emoji = '🔴'
            label = name if name else 'выходной'
            lines.append(f"{emoji} **{d.day} {month_names[d.month]}** ({day_names_short[weekday]}) — {label}")
            found = True
        elif dtype == 'short':
            emoji = '🟡'
            lines.append(f"{emoji} **{d.day} {month_names[d.month]}** ({day_names_short[weekday]}) — {name}{SHORT_DAY_NOTE}")
            found = True

    if not found:
        return "✅ В ближайшие 3 недели особых дней нет — всё рабочее!"

    text = "📆 **Ближайшие выходные и праздники:**\n\n"
    text += "\n".join(lines)
    text += "\n\n🔴 выходной  🟡 сокращённый"
    return text


@client.on(events.CallbackQuery(data='menu:weekends'))
@error_handler
async def weekends_handler(event: events.CallbackQuery.Event):
    await event.answer()
    text = get_weekends_text()
    await client.edit_message(
        event.chat_id,
        event.message_id,
        text,
        parse_mode='md',
        buttons=back_to_main(),
    )
