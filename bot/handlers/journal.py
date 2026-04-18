"""Journal handlers — marks, average, EJ data input, delete."""

import logging
from itertools import zip_longest
from re import fullmatch

from telethon import events

from ..client import client
from ..config import MESSAGES
from ..database import (
    with_user, User, Status, Mark,
    get_ej_group_id, add_marks, get_marks, get_average_data, replace_average_data,
)
from ..parsers.journal import JournalParser
from ..keyboards.menus import ej_menu, ej_privacy_buttons, ej_confirm_delete, back_to_main, cancel_button
from .common import (
    error_handler, common_translit, Action, actions,
    MessagePane, MessagePaneDirection, TextMessageContent,
    MessageContentConstraint, ModifierFlag,
)

logger = logging.getLogger(__name__)

kbp_ej = JournalParser()


def _users_only(func):
    from functools import wraps

    @wraps(func)
    async def wrapper(event, user: User, *args, **kwargs):
        if user.status == Status.GROUP:
            return await client.send_message(event.chat_id, MESSAGES['placeholder'])
        return await func(event, user, *args, **kwargs)
    return wrapper

async def check_ej(user: User, surname: str, group, birth: str) -> list[Mark]:
    marks = kbp_ej.get_marks(surname, group, birth)
    if marks is None:
        raise ValueError('Invalid ej data')
    old_marks = get_marks(user)
    new_marks = list(set(marks).difference(old_marks))
    add_marks(user, new_marks)
    return new_marks


def format_marks(marks: list[Mark]) -> str:
    message = MessagePane(MessagePaneDirection.VERTICAL)
    for mark in marks:
        mark_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=25)
        mark_pane.add(TextMessageContent('{}.{}'.format(mark.day, mark.month)))
        mark_pane.add(TextMessageContent(mark.name, MessageContentConstraint.FILL))
        mark_pane.add(TextMessageContent(mark.mark))
        message.add(mark_pane)
        title_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=25)
        title_pane.add(TextMessageContent(mark.title, MessageContentConstraint.FILL))
        message.add(title_pane)
        message.add(TextMessageContent(''))
    return message.render()


def format_average(marks: list[Mark], extended_info: bool = False,
                   average_data: list[Mark] | None = None) -> str:
    if average_data is None:
        average_data = []
    message = MessagePane(MessagePaneDirection.VERTICAL)
    title_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=23)
    title_pane.add(TextMessageContent(MESSAGES['average']['title'],
                                      MessageContentConstraint.FILL, ModifierFlag.BOLD))
    message.add(title_pane)
    for mark, last_mark in zip_longest(marks, average_data):
        mark_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=25)
        mark_pane.add(TextMessageContent(mark.name))
        mark_pane.add(TextMessageContent('', MessageContentConstraint.FILL))
        mark_text = mark.mark
        mark_val = float(mark.mark.replace('-', '0'))
        if extended_info:
            if mark_val > 7:
                color = '🟢'
            elif mark_val > 5:
                color = '🟡'
            elif mark_val > 3:
                color = '🟠'
            else:
                color = '🔴'
            mark_text += '⠀' + color
            if last_mark is not None:
                last_val = float(last_mark.mark.replace('-', '0'))
                if mark_val < last_val:
                    mark_text += '📉'
                elif mark_val > last_val:
                    mark_text += '📈'
                else:
                    mark_text += '⠀'
        else:
            mark_text += '⠀❗️' if mark_val < 3 else '⠀⠀'
        mark_pane.add(TextMessageContent(mark_text, MessageContentConstraint.FILL))
        message.add(mark_pane)
    text = ''
    for line in message.render().split('\n'):
        text += line.rstrip('⠀') + '\n'
    return text


# ── Menu callback ────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='menu:ej'))
@error_handler
async def ej_menu_callback(event: events.CallbackQuery.Event):
    await event.answer()
    await client.edit_message(event.chat_id, event.message_id,
                              "📖 **Электронный журнал**\nВыберите действие:",
                              parse_mode='md', buttons=ej_menu())


# ── View marks ───────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='ej:marks'))
@error_handler
@with_user
@_users_only
async def ej_marks_callback(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    login = {'surname': user.surname, 'group': user.ej_group, 'birth': user.birth}
    if all(login.values()):
        msg = await client.send_message(event.chat_id, MESSAGES['ej']['pending'])
        marks = await check_ej(user, login['surname'], login['group'], login['birth'])
        if not marks:
            await msg.edit(MESSAGES['ej']['no_marks'])
            return
        await msg.edit(format_marks(marks))
        return
    await client.send_message(event.chat_id, MESSAGES['ej']['privacy'],
                              buttons=ej_privacy_buttons())


@client.on(events.NewMessage(pattern=r'^/ej$'))
@error_handler
@with_user
@_users_only
async def ej_command(event: events.NewMessage.Event, user: User):
    login = {'surname': user.surname, 'group': user.ej_group, 'birth': user.birth}
    if all(login.values()):
        msg = await client.send_message(event.chat_id, MESSAGES['ej']['pending'])
        marks = await check_ej(user, login['surname'], login['group'], login['birth'])
        if not marks:
            await msg.edit(MESSAGES['ej']['no_marks'])
            return
        await msg.edit(format_marks(marks))
        return
    await client.send_message(event.chat_id, MESSAGES['ej']['privacy'],
                              buttons=ej_privacy_buttons())


# ── Privacy consent ──────────────────────────────────────────────────

ej_data_buffer: dict[int, dict[str, str]] = {}


@client.on(events.CallbackQuery(data='ej:privacy_yes'))
@error_handler
async def ej_privacy_yes(event: events.CallbackQuery.Event):
    await event.answer()
    actions[event.chat_id] = Action.EJ_SURNAME
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['ej']['enter_data'], buttons=cancel_button())
    await client.send_message(event.chat_id, MESSAGES['ej']['enter_surname'])
    ej_data_buffer[event.chat_id] = {}


@client.on(events.CallbackQuery(data='ej:privacy_no'))
@error_handler
async def ej_privacy_no(event: events.CallbackQuery.Event):
    await event.answer()
    actions.pop(event.chat_id, None)
    await client.edit_message(event.chat_id, event.message_id, MESSAGES['cancel'])


# ── Average marks ────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='ej:average'))
@error_handler
@with_user
@_users_only
async def ej_average_callback(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    login = {'surname': user.surname, 'group': user.ej_group, 'birth': user.birth}
    if not all(login.values()):
        await client.send_message(event.chat_id, MESSAGES['average']['no_data'],
                                  buttons=back_to_main())
        return
    msg = await client.send_message(event.chat_id, MESSAGES['average']['pending'])
    average = kbp_ej.get_average(login['surname'], login['group'], login['birth'])
    text = format_average(average, user.show_extended_info, get_average_data(user))
    await msg.edit(text)
    replace_average_data(user, average)


@client.on(events.NewMessage(pattern=r'^/average$'))
@error_handler
@with_user
@_users_only
async def average_command(event: events.NewMessage.Event, user: User):
    login = {'surname': user.surname, 'group': user.ej_group, 'birth': user.birth}
    if not all(login.values()):
        await client.send_message(event.chat_id, MESSAGES['average']['no_data'])
        return
    msg = await client.send_message(event.chat_id, MESSAGES['average']['pending'])
    average = kbp_ej.get_average(login['surname'], login['group'], login['birth'])
    text = format_average(average, user.show_extended_info, get_average_data(user))
    await msg.edit(text)
    replace_average_data(user, average)


# ── Delete EJ data ──────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='ej:delete'))
@error_handler
@with_user
@_users_only
async def ej_delete_prompt(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if user.surname and user.ej_group and user.birth:
        await client.edit_message(event.chat_id, event.message_id,
                                  MESSAGES['del_ej']['sure'],
                                  buttons=ej_confirm_delete())
    else:
        await client.edit_message(event.chat_id, event.message_id,
                                  MESSAGES['del_ej']['no_data'],
                                  buttons=back_to_main())


@client.on(events.CallbackQuery(data='ej:del_confirm'))
@error_handler
@with_user
async def ej_del_confirm(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    user.surname = None
    user.ej_group = None
    user.birth = None
    user.ej_sub = False
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['del_ej']['success'], buttons=back_to_main())


@client.on(events.CallbackQuery(data='ej:del_cancel'))
@error_handler
async def ej_del_cancel(event: events.CallbackQuery.Event):
    await event.answer()
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['cancel'], buttons=back_to_main())


@client.on(events.NewMessage(pattern=r'^/del_ej$'))
@error_handler
@with_user
@_users_only
async def del_ej_command(event: events.NewMessage.Event, user: User):
    if user.surname and user.ej_group and user.birth:
        await client.send_message(event.chat_id, MESSAGES['del_ej']['sure'],
                                  buttons=ej_confirm_delete())
    else:
        await client.send_message(event.chat_id, MESSAGES['del_ej']['no_data'])


# ── EJ data input text handler ──────────────────────────────────────

async def handle_ej_text(event: events.NewMessage.Event) -> bool:
    """Process EJ data input (surname, group, birthday). Returns True if handled."""
    if event.chat_id not in actions:
        return False

    action = actions[event.chat_id]

    if action == Action.EJ_SURNAME:
        ej_data_buffer[event.chat_id] = ej_data_buffer.get(event.chat_id, {})
        ej_data_buffer[event.chat_id]['surname'] = event.message.text
        await client.send_message(event.chat_id, MESSAGES['ej']['enter_group'])
        actions[event.chat_id] = Action.EJ_GROUP
        return True

    elif action == Action.EJ_GROUP:
        try:
            group = common_translit(event.message.text)
            group = get_ej_group_id(group)
            ej_data_buffer[event.chat_id]['group'] = group
            await client.send_message(event.chat_id, MESSAGES['ej']['enter_birth'])
            actions[event.chat_id] = Action.EJ_BIRTHDAY
        except NameError:
            await client.send_message(event.chat_id, MESSAGES['ej']['group_invalid'])
        return True

    elif action == Action.EJ_BIRTHDAY:
        birth = event.message.text.replace('-', '.').replace('/', '.')
        if not fullmatch(r'[0-3][0-9]\.[0-1][0-9]\.[1-2][09][06-9][0-9]', birth):
            await client.send_message(event.chat_id, MESSAGES['ej']['birth_invalid'])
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
            await msg.edit(MESSAGES['ej']['data_saved'])
        except ValueError:
            await msg.edit(MESSAGES['ej']['invalid'])
        return True

    return False
