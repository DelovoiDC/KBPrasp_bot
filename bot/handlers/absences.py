"""Absences (н-ки) handlers — view, summary, sync from journal."""
import logging
from telethon import events
from ..client import client
from ..config import MESSAGES
from ..database import (
    with_user, User, Status, Absence,
    get_absences, get_absences_summary, get_total_absences,
    sync_absences_from_marks, get_marks,
)
from ..parsers.journal import JournalParser
from ..keyboards.menus import absences_menu, back_to_main, cancel_button
from .common import error_handler, Action, actions
logger = logging.getLogger(__name__)
kbp_ej = JournalParser()


def _users_only(func):
    from functools import wraps
    @wraps(func)
    async def wrapper(event, user: User, *args, **kwargs):
        if user.status == Status.GROUP:
            await client.send_message(event.chat_id, MESSAGES['ej']['personal_only'])
            return
        return await func(event, user, *args, **kwargs)
    return wrapper


@client.on(events.CallbackQuery(pattern=r'^menu:absences$'))
@error_handler
@with_user
@_users_only
async def handle_absences_menu(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    await client.edit_message(event.chat_id, event.message_id, MESSAGES['abs']['menu'], buttons=absences_menu(), parse_mode='md')


@client.on(events.CallbackQuery(pattern=r'^abs:view$'))
@error_handler
@with_user
@_users_only
async def handle_abs_view(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    absences = get_absences(user)
    if not absences:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['abs']['no_data'], buttons=absences_menu(), parse_mode='md')
        return
    msg = MESSAGES['abs']['view_header']
    for a in absences:
        msg += MESSAGES['abs']['view_item'].format(a.date, a.subject, a.hours)
        if a.note:
            msg += MESSAGES['abs']['view_note'].format(a.note)
    total = get_total_absences(user)
    msg += MESSAGES['abs']['view_total'].format(total)
    await client.edit_message(event.chat_id, event.message_id, msg, buttons=back_to_main(), parse_mode='md')


@client.on(events.CallbackQuery(pattern=r'^abs:summary$'))
@error_handler
@with_user
@_users_only
async def handle_abs_summary(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    summary = get_absences_summary(user)
    if not summary:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['abs']['no_data'], buttons=absences_menu(), parse_mode='md')
        return
    msg = MESSAGES['abs']['summary_header']
    for subject, hours in summary.items():
        msg += MESSAGES['abs']['summary_item'].format(subject, hours)
    total = get_total_absences(user)
    msg += MESSAGES['abs']['summary_total'].format(total)
    await client.edit_message(event.chat_id, event.message_id, msg, buttons=back_to_main(), parse_mode='md')


@client.on(events.CallbackQuery(pattern=r'^abs:sync$'))
@error_handler
@with_user
@_users_only
async def handle_abs_sync(event: events.CallbackQuery.Event, user: User):
    if not (user.surname and user.ej_group and user.birth):
        await event.answer()
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['abs']['sync_no_ej'], buttons=absences_menu(), parse_mode='md')
        return
    await event.answer(MESSAGES['abs']['syncing'])
    logger.info(f"Syncing absences for user {user.chat_id} ({user.surname})")
    marks = kbp_ej.get_marks(user.surname, user.ej_group, user.birth)
    if marks is None:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['ej']['invalid'], buttons=absences_menu(), parse_mode='md')
        return
    logger.info(f"Fetched {len(marks)} marks for user {user.chat_id}")
    new_abs = sync_absences_from_marks(user, marks)
    if not new_abs:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['abs']['sync_no_new'], buttons=absences_menu(), parse_mode='md')
    else:
        logger.info(f"Added {len(new_abs)} new absences for user {user.chat_id}")
        msg = MESSAGES['abs']['sync_success'].format(len(new_abs))
        await client.edit_message(event.chat_id, event.message_id, msg, buttons=back_to_main(), parse_mode='md')


async def handle_absence_text(event: events.NewMessage.Event) -> bool:
    """Process text input in absences context."""
    return False
