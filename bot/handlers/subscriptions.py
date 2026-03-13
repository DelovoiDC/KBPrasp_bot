"""Subscription handlers — subscribe/unsubscribe for schedule and journal, scheduled jobs."""

import logging
from datetime import datetime, timezone, timedelta

from telethon import events

from ..client import client, scheduler
from ..config import MESSAGES
from ..database import (
    with_user, User, get_subs, get_ej_subs, get_absences_summary,
)
from ..parsers.schedule import ScheduleParser
from ..parsers.journal import JournalParser
from ..keyboards.menus import subs_menu, back_to_main
from .common import error_handler
from .schedule import kbp_rasp, normalize_date, get_date_rasp
from .journal import check_ej, format_marks

logger = logging.getLogger(__name__)

tz = timezone(timedelta(hours=3))
kbp_ej = JournalParser()


# ── Subscriptions menu ───────────────────────────────────────────────

@client.on(events.CallbackQuery(data='menu:subs'))
@error_handler
@with_user
async def subs_menu_callback(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    has_rasp = user.sub_entity is not None
    has_ej = user.ej_sub
    await client.edit_message(
        event.chat_id, event.message_id,
        "🔔 **Подписки**\nУправление подписками:",
        parse_mode='md',
        buttons=subs_menu(has_rasp, has_ej),
    )


# ── Schedule subscription ───────────────────────────────────────────

@client.on(events.CallbackQuery(data='subs:sub_rasp'))
@error_handler
@with_user
async def sub_rasp(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    rasp_entity = user.rasp_entity
    if rasp_entity is None:
        await client.send_message(
            event.chat_id,
            MESSAGES['sub']['no_entity'],
            parse_mode='md', buttons=back_to_main(),
        )
        return
    user.sub_entity = rasp_entity
    await client.send_message(
        event.chat_id,
        MESSAGES['sub']['success'].format(rasp_entity.type.alias(), rasp_entity.name),
        parse_mode='md', buttons=back_to_main(),
    )


@client.on(events.CallbackQuery(data='subs:unsub_rasp'))
@error_handler
@with_user
async def unsub_rasp(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    rasp_entity = user.sub_entity
    if rasp_entity is None:
        await client.send_message(event.chat_id, MESSAGES['unsub']['no_group'],
                                  parse_mode='md', buttons=back_to_main())
        return
    user.sub_entity = None
    await client.send_message(
        event.chat_id,
        MESSAGES['unsub']['success'].format(rasp_entity.type.alias(), rasp_entity.name),
        parse_mode='md', buttons=back_to_main(),
    )


# ── Journal subscription ────────────────────────────────────────────

@client.on(events.CallbackQuery(data='subs:sub_ej'))
@error_handler
@with_user
async def sub_ej(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if not user.surname or not user.ej_group or not user.birth:
        await client.send_message(event.chat_id, MESSAGES['sub_ej']['no_data'],
                                  parse_mode='md', buttons=back_to_main())
        return
    if user.ej_sub:
        await client.send_message(event.chat_id, MESSAGES['sub_ej']['already'],
                                  parse_mode='md', buttons=back_to_main())
        return
    user.ej_sub = True
    await client.send_message(event.chat_id, MESSAGES['sub_ej']['success'],
                              parse_mode='md', buttons=back_to_main())


@client.on(events.CallbackQuery(data='subs:unsub_ej'))
@error_handler
@with_user
async def unsub_ej(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if not user.ej_sub:
        await client.send_message(event.chat_id, MESSAGES['unsub_ej']['not_subbed'],
                                  parse_mode='md', buttons=back_to_main())
        return
    user.ej_sub = False
    await client.send_message(event.chat_id, MESSAGES['unsub_ej']['success'],
                              parse_mode='md', buttons=back_to_main())


# ── /sub, /unsub commands (legacy) ──────────────────────────────────

@client.on(events.NewMessage(pattern=r'^/sub'))
@error_handler
@with_user
async def sub_command(event: events.NewMessage.Event, user: User):
    from .schedule import _parse_entity_args, _ensure_rasp_entity
    name = _parse_entity_args(event)
    if name:
        entity = await _ensure_rasp_entity(user, name, 'sub_rasp')
        if entity is None:
            return
        user.sub_entity = entity
        await client.send_message(
            event.chat_id,
            MESSAGES['sub']['success'].format(entity.type.alias(), entity.name),
            parse_mode='md',
        )
    else:
        msg = MESSAGES['sub']['no_entity']
        rasp_entity = user.sub_entity
        if rasp_entity is not None:
            msg = MESSAGES['sub']['current_entity'].format(
                rasp_entity.type.alias(), rasp_entity.name) + '\n' + msg
        await client.send_message(event.chat_id, msg, parse_mode='md')


@client.on(events.NewMessage(pattern=r'^/unsub$'))
@error_handler
@with_user
async def unsub_command(event: events.NewMessage.Event, user: User):
    if user.sub_entity is None:
        await client.send_message(event.chat_id, MESSAGES['unsub']['no_group'], parse_mode='md')
    else:
        rasp_entity = user.sub_entity
        user.sub_entity = None
        await client.send_message(
            event.chat_id,
            MESSAGES['unsub']['success'].format(rasp_entity.type.alias(), rasp_entity.name),
            parse_mode='md',
        )


@client.on(events.NewMessage(pattern=r'^/sub_ej$'))
@error_handler
@with_user
async def sub_ej_command(event: events.NewMessage.Event, user: User):
    if not user.surname or not user.ej_group or not user.birth:
        await client.send_message(event.chat_id, MESSAGES['sub_ej']['no_data'])
        return
    if user.ej_sub:
        await client.send_message(event.chat_id, MESSAGES['sub_ej']['already'])
        return
    user.ej_sub = True
    await client.send_message(event.chat_id, MESSAGES['sub_ej']['success'])


@client.on(events.NewMessage(pattern=r'^/unsub_ej$'))
@error_handler
@with_user
async def unsub_ej_command(event: events.NewMessage.Event, user: User):
    if not user.ej_sub:
        await client.send_message(event.chat_id, MESSAGES['unsub_ej']['not_subbed'])
        return
    user.ej_sub = False
    await client.send_message(event.chat_id, MESSAGES['unsub_ej']['success'])


# ── Scheduled jobs ───────────────────────────────────────────────────

async def send_subs():
    """Send schedule to all subscribers (called at 21:00)."""
    subs = get_subs()
    today = datetime.now(tz)
    tomorrow = normalize_date(today + timedelta(days=1))
    for rasp_entity, users in subs.items():
        rasp_without_ts = get_date_rasp(kbp_rasp.get_rasp(rasp_entity), rasp_entity, tomorrow, False)
        rasp_with_ts = get_date_rasp(kbp_rasp.get_rasp(rasp_entity), rasp_entity, tomorrow, True)
        for user in users:
            try:
                text = rasp_with_ts if user.show_timestamps else rasp_without_ts
                # Append absences summary
                summary = get_absences_summary(user)
                if summary:
                    total = sum(summary.values())
                    text += f"\n❌ **Пропуски:** {total} ч."
                await client.send_message(user.chat_id, text, parse_mode='md')
            except Exception as e:
                logger.error(e, exc_info=True)


@scheduler.scheduled_job('cron', hour=21, minute=0, day_of_week='mon-sat',
                          id='stop_checking_rasp', misfire_grace_time=3600)
async def stop_checking_rasp():
    if scheduler.get_job('check_rasp') is not None:
        scheduler.remove_job('check_rasp')


async def check_rasp():
    today = datetime.now(tz)
    tomorrow = normalize_date(today + timedelta(days=1))
    if kbp_rasp.check_rasp(tomorrow.weekday(), left_week=(today.weekday() != 5)):
        await stop_checking_rasp()
        await send_subs()


@scheduler.scheduled_job('cron', hour=9, minute=0, day_of_week='mon-sat',
                          id='start_checking_rasp', misfire_grace_time=3600)
async def start_checking_rasp():
    scheduler.add_job(check_rasp, 'interval', minutes=1, id='check_rasp')
    await check_rasp()


@scheduler.scheduled_job('cron', hour=13, minute=50,
                          id='send_ej', misfire_grace_time=3600)
async def send_ej():
    """Send new marks to all EJ subscribers."""
    subs = get_ej_subs()
    for sub in subs:
        try:
            msg = await client.send_message(sub.chat_id, MESSAGES['ej']['pending'])
            marks = await check_ej(sub, sub.surname, sub.ej_group, sub.birth)
            if not marks:
                await msg.edit(MESSAGES['ej']['no_marks'])
                continue
            await msg.edit(format_marks(marks))
        except Exception as e:
            logger.error(e, exc_info=True)
