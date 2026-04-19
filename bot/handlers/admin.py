                                                                    """Admin handlers — broadcast messaging."""
from telethon import events

from ..client import client
from ..config import MESSAGES
from ..database import with_user, User, Status, get_all_users
from ..keyboards.menus import cancel_button, back_to_main
from .common import error_handler, Action, actions

send_buffer: dict[int, str] = {}


def _admin_only(func):
    from functools import wraps

    @wraps(func)
    async def wrapper(event, user: User, *args, **kwargs):
        if user.status != Status.ADMIN:
            return await client.send_message(event.chat_id, MESSAGES['placeholder'])
        return await func(event, user, *args, **kwargs)
    return wrapper


@client.on(events.NewMessage(pattern=r'^/send'))
@error_handler
@with_user
@_admin_only
async def send_command(event: events.NewMessage.Event, user: User):
    await client.send_message(event.chat_id, MESSAGES['admin']['send']['init'],
                              buttons=cancel_button())
    actions[event.chat_id] = Action.SEND
    raise events.StopPropagation


@client.on(events.CallbackQuery(data='admin:send_confirm'))
@error_handler
async def send_confirm(event: events.CallbackQuery.Event):
    await event.answer()
    if event.chat_id not in send_buffer:
        return
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['admin']['send']['done'])
    message = send_buffer.pop(event.chat_id)
    for user_id in get_all_users():
        try:
            await client.send_message(user_id, message)
        except Exception:
            pass


@client.on(events.CallbackQuery(data='admin:send_cancel'))
@error_handler
async def send_cancel(event: events.CallbackQuery.Event):
    await event.answer()
    send_buffer.pop(event.chat_id, None)
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['cancel'], buttons=back_to_main())


async def handle_admin_text(event: events.NewMessage.Event) -> bool:
    """Process admin broadcast text. Returns True if handled."""
    from .common import actions, Action
    from telethon import Button
    if event.chat_id not in actions or actions[event.chat_id] != Action.SEND:
        return False
    send_buffer[event.chat_id] = event.message.text
    await client.send_message(
        event.chat_id,
        MESSAGES['admin']['send']['sure'],
        buttons=[
            [Button.inline(MESSAGES['admin']['send']['confirm_btn'], data='admin:send_confirm')],
            [Button.inline(MESSAGES['buttons']['cancel'], data='admin:send_cancel')],
        ],
    )
    actions.pop(event.chat_id)
    return True
