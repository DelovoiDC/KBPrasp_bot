"""Absences (н-ки) handlers — view, summary, add, sync from journal, clear."""

import logging
from datetime import datetime

from telethon import events

from ..client import client
from ..config import MESSAGES
from ..database import (
    with_user, User, Status, Absence,
    get_absences, get_absences_summary, get_total_absences,
    add_absence, clear_absences, sync_absences_from_marks, get_marks,
)
from ..parsers.journal import JournalParser
from ..keyboards.menus import absences_menu, absences_confirm_clear, back_to_main, cancel_button
from .common import error_handler, Action, actions

logger = logging.getLogger(__name__)

kbp_ej = JournalParser()

# Buffers for multi-step absence input
abs_buffer: dict[int, dict] = {}


def _users_only(func):
    from functools import wraps

    @wraps(func)
    async def wrapper(event, user: User, *args, **kwargs):
        if user.status == Status.GROUP:
            return await client.send_message(event.chat_id, MESSAGES['placeholder'])
        return await func(event, user, *args, **kwargs)
    return wrapper

# ── Menu ─────────────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='menu:absences'))
@error_handler
async def absences_menu_callback(event: events.CallbackQuery.Event):
    await event.answer()
    await client.edit_message(
        event.chat_id, event.message_id,
        "❌ **Пропуски (н-ки)**\nВыберите действие:",
        parse_mode='md', buttons=absences_menu(),
    )


# ── View absences ────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='abs:view'))
@error_handler
@with_user
@_users_only
async def abs_view(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    absences = get_absences(user)
    if not absences:
        await client.send_message(event.chat_id,
                                  "📋 У вас нет записанных пропусков.",
                                  buttons=back_to_main())
        return
    total = get_total_absences(user)
    lines = [f"📋 **Ваши пропуски** (всего {total} ч.)\n"]
    for a in absences[:20]:
        note = f" — {a.note}" if a.note else ""
        lines.append(f"• {a.date} | {a.subject} | {a.hours} ч.{note}")
    if len(absences) > 20:
        lines.append(f"\n... и ещё {len(absences) - 20}")
    await client.send_message(event.chat_id, '\n'.join(lines),
                              parse_mode='md', buttons=back_to_main())


# ── Summary by subject ───────────────────────────────────────────────

@client.on(events.CallbackQuery(data='abs:summary'))
@error_handler
@with_user
@_users_only
async def abs_summary(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    summary = get_absences_summary(user)
    if not summary:
        await client.send_message(event.chat_id,
                                  "📊 Нет данных о пропусках.",
                                  buttons=back_to_main())
        return
    total = sum(summary.values())
    lines = [f"📊 **Сводка пропусков** (всего {total} ч.)\n"]
    for subject, hours in sorted(summary.items(), key=lambda x: -x[1]):
        lines.append(f"• {subject}: {hours} ч.")
    await client.send_message(event.chat_id, '\n'.join(lines),
                              parse_mode='md', buttons=back_to_main())


# ── Add absence manually ─────────────────────────────────────────────

@client.on(events.CallbackQuery(data='abs:add'))
@error_handler
@with_user
@_users_only
async def abs_add_start(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    await client.send_message(event.chat_id,
                              "➕ Введите название предмета:",
                              buttons=cancel_button())
    actions[event.chat_id] = Action.ABS_SUBJECT
    abs_buffer[event.chat_id] = {}


# ── Sync absences from journal ───────────────────────────────────────

@client.on(events.CallbackQuery(data='abs:sync'))
@error_handler
@with_user
@_users_only
async def abs_sync(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if not user.surname or not user.ej_group or not user.birth:
        await client.send_message(
            event.chat_id,
            "⚠️ Нет данных для входа в электронный журнал.\n"
            "Сначала используйте раздел «Электронный журнал» для ввода данных.",
            buttons=back_to_main(),
        )
        return
    msg = await client.send_message(event.chat_id, "🔄 Синхронизация с журналом...")
    all_marks = kbp_ej.get_marks(user.surname, user.ej_group, user.birth)
    if all_marks is None:
        await msg.edit("❌ Не удалось получить данные из журнала.", buttons=back_to_main())
        return
    new_absences = sync_absences_from_marks(user, all_marks)
    if new_absences:
        await msg.edit(
            f"✅ Синхронизация завершена.\nНовых пропусков: {len(new_absences)}",
            buttons=back_to_main(),
        )
    else:
        await msg.edit("✅ Синхронизация завершена. Новых пропусков не найдено.",
                       buttons=back_to_main())


# ── Clear all absences ───────────────────────────────────────────────

@client.on(events.CallbackQuery(data='abs:clear'))
@error_handler
@with_user
@_users_only
async def abs_clear_prompt(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    total = get_total_absences(user)
    if total == 0:
        await client.send_message(event.chat_id,
                                  "🗑 Нет пропусков для очистки.",
                                  buttons=back_to_main())
        return
    await client.edit_message(
        event.chat_id, event.message_id,
        f"🗑 Вы уверены, что хотите очистить все пропуски ({total} ч.)?",
        buttons=absences_confirm_clear(),
    )


@client.on(events.CallbackQuery(data='abs:clear_confirm'))
@error_handler
@with_user
async def abs_clear_confirm(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    clear_absences(user)
    await client.edit_message(event.chat_id, event.message_id,
                              "✅ Все пропуски очищены.",
                              buttons=back_to_main())


@client.on(events.CallbackQuery(data='abs:clear_cancel'))
@error_handler
async def abs_clear_cancel(event: events.CallbackQuery.Event):
    await event.answer()
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['cancel'], buttons=back_to_main())


# ── Absence text input handler ───────────────────────────────────────

async def handle_absence_text(event: events.NewMessage.Event) -> bool:
    """Process multi-step absence input. Returns True if handled."""
    if event.chat_id not in actions:
        return False

    action = actions[event.chat_id]

    if action == Action.ABS_SUBJECT:
        abs_buffer[event.chat_id] = abs_buffer.get(event.chat_id, {})
        abs_buffer[event.chat_id]['subject'] = event.message.text.strip()
        actions[event.chat_id] = Action.ABS_DATE
        await client.send_message(event.chat_id,
                                  "📅 Введите дату пропуска (ДД.ММ):",
                                  buttons=cancel_button())
        return True

    elif action == Action.ABS_DATE:
        date_text = event.message.text.strip().replace('-', '.').replace('/', '.')
        # Basic validation
        parts = date_text.split('.')
        if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
            await client.send_message(event.chat_id,
                                      "❌ Некорректный формат. Введите дату в формате ДД.ММ:")
            return True
        abs_buffer[event.chat_id]['date'] = date_text
        actions[event.chat_id] = Action.ABS_HOURS
        await client.send_message(event.chat_id,
                                  "⏱ Введите количество часов (1-8):",
                                  buttons=cancel_button())
        return True

    elif action == Action.ABS_HOURS:
        text = event.message.text.strip()
        if not text.isdigit() or int(text) < 1 or int(text) > 8:
            await client.send_message(event.chat_id,
                                      "❌ Введите число от 1 до 8:")
            return True
        hours = int(text)
        data = abs_buffer.pop(event.chat_id, {})
        actions.pop(event.chat_id, None)
        user = User(event.chat_id)
        absence = Absence(
            subject=data.get('subject', ''),
            date=data.get('date', ''),
            hours=hours,
            note='Добавлено вручную',
        )
        add_absence(user, absence)
        await client.send_message(
            event.chat_id,
            f"✅ Пропуск добавлен: {absence.subject}, {absence.date}, {absence.hours} ч.",
            buttons=back_to_main(),
        )
        return True

    return False
