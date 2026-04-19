\"\"\"Journal handlers — marks, average, EJ data input.\"\"\"
import logging
from re import fullmatch
from telethon import events

from ..client import client
from ..config import MESSAGES
from ..database import (
    with_user, User, Status, Mark,
    add_marks, get_marks, get_average_data, replace_average_data,
)
from ..parsers.journal import JournalParser
from ..keyboards.menus import ej_menu, back_to_main, cancel_button
from .common import (
    error_handler, common_translit, Action, actions,
)

logger = logging.getLogger(__name__)
kbp_ej = JournalParser()
ej_data_buffer = {}


def _users_only(func):
    from functools import wraps
    @wraps(func)
    async def wrapper(event, user: User, *args, **kwargs):
        if user.status == Status.GROUP:
            await client.send_message(event.chat_id, MESSAGES['ej']['personal_only'])
            return
        return await func(event, user, *args, **kwargs)
    return wrapper


async def check_ej(user: User, surname: str, group, birth: str) -> list[Mark]:
    marks = kbp_ej.get_marks(surname, group, birth)
    if marks is None:
        raise ValueError('Invalid ej data')
    return marks


def format_marks(marks: list[Mark]) -> str:
    \"\"\"Format marks for display.\"\"\"
    if not marks:
        return MESSAGES['ej']['no_marks']

    subjects = {}
    for m in marks:
        if m.name not in subjects:
            subjects[m.name] = []
        subjects[m.name].append(m)

    msg = MESSAGES['ej']['marks_header']
    for subject, s_marks in subjects.items():
        msg += MESSAGES['ej']['marks_subject'].format(subject)
        marks_str = MESSAGES['ej']['marks_separator'].join([
            MESSAGES['ej']['mark_format'].format(m.mark, m.day, m.month)
            for m in s_marks
        ])
        msg += MESSAGES['ej']['marks_item'].format(marks_str)
    return msg


@client.on(events.CallbackQuery(pattern=r'^menu:ej$'))
@error_handler
@with_user
@_users_only
async def handle_ej_menu(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if not (user.surname and user.ej_group and user.birth):
        await client.send_message(event.chat_id, MESSAGES['ej']['no_data'], buttons=cancel_button())
        await client.send_message(event.chat_id, MESSAGES['ej']['enter_surname'], buttons=cancel_button())
        actions[event.chat_id] = Action.EJ_SURNAME
        return
    await client.edit_message(event.chat_id, event.message_id, MESSAGES['ej']['menu'], buttons=ej_menu())


@client.on(events.CallbackQuery(pattern=r'^ej:marks$'))
@error_handler
@with_user
@_users_only
async def handle_ej_marks(event: events.CallbackQuery.Event, user: User):
    await event.answer(MESSAGES['ej']['fetching'])
    marks = kbp_ej.get_marks(user.surname, user.ej_group, user.birth)
    if not marks:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['ej']['no_marks'], buttons=back_to_main())
        return
        
    msg = format_marks(marks)
    if len(msg) > 4000:
        parts = [msg[i:i+4000] for i in range(0, len(msg), 4000)]
        for part in parts[:-1]:
            await client.send_message(event.chat_id, part)
        await client.edit_message(event.chat_id, event.message_id, parts[-1], buttons=back_to_main())
    else:
        await client.edit_message(event.chat_id, event.message_id, msg, buttons=back_to_main())


@client.on(events.CallbackQuery(pattern=r'^ej:average$'))
@error_handler
@with_user
@_users_only
async def handle_ej_average(event: events.CallbackQuery.Event, user: User):
    await event.answer(MESSAGES['ej']['fetching'])
    marks = kbp_ej.get_average(user.surname, user.ej_group, user.birth)
    if not marks:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['ej']['no_marks'], buttons=back_to_main())
        return
        
    msg = MESSAGES['ej']['average_header']
    for m in marks:
        if MESSAGES['ej']['total_average_keyword'] in m.name:
            name_clean = m.name.strip().replace(\"**\", \"\")
            msg += MESSAGES['ej']['average_total'].format(name_clean, m.mark)
        else:
            msg += MESSAGES['ej']['average_item'].format(m.name, m.mark)
    await client.edit_message(event.chat_id, event.message_id, msg, buttons=back_to_main())


async def handle_ej_text(event: events.NewMessage.Event) -> bool:
    if event.chat_id not in actions:
        return False
        
    action = actions[event.chat_id]
    
    if action == Action.EJ_SURNAME:
        ej_data_buffer[event.chat_id] = ej_data_buffer.get(event.chat_id, {})
        ej_data_buffer[event.chat_id]['surname'] = event.message.text.strip()
        await client.send_message(event.chat_id, MESSAGES['ej']['enter_group'], buttons=cancel_button())
        actions[event.chat_id] = Action.EJ_GROUP
        return True
        
    elif action == Action.EJ_GROUP:
        group = common_translit(event.message.text).upper().strip()
        ej_data_buffer[event.chat_id]['group'] = group
        await client.send_message(event.chat_id, MESSAGES['ej']['enter_birth'], buttons=cancel_button())
        actions[event.chat_id] = Action.EJ_BIRTHDAY
        return True
        
    elif action == Action.EJ_BIRTHDAY:
        birth = event.message.text.strip().replace('-', '.').replace('/', '.')
        if not fullmatch(r'[0-3][0-9]\.[0-1][0-9]\.[1-2][09][06-9][0-9]', birth):
            await client.send_message(event.chat_id, MESSAGES['ej']['birth_invalid'], buttons=cancel_button())
            return True
            
        ej_data_buffer[event.chat_id]['birth'] = birth
        msg = await client.send_message(event.chat_id, MESSAGES['ej']['checking'])
        
        try:
            actions.pop(event.chat_id)
            data = ej_data_buffer.pop(event.chat_id)
            user = User(event.chat_id)
            await check_ej(user, data['surname'], data['group'], data['birth'])
            user.surname = data['surname']
            user.ej_group = data['group']
            user.birth = data['birth']
            await msg.edit(MESSAGES['ej']['data_saved'], buttons=back_to_main())
        except ValueError:
            await msg.edit(MESSAGES['ej']['invalid'], buttons=cancel_button())
            actions[event.chat_id] = Action.EJ_SURNAME
            await client.send_message(event.chat_id, MESSAGES['ej']['enter_surname'], buttons=cancel_button())
        return True
        
    return False
