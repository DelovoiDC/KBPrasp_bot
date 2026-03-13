"""General handlers — /start, main menu, /help, cancel, feedback."""

from telethon import events

from ..client import client
from ..config import MESSAGES, FEEDBACK_CHANNEL_ID
from ..database import with_user, User, Status
from ..keyboards.menus import (
    main_menu, back_to_main, cancel_button, feedback_confirm,
)
from .common import error_handler, Action, actions, cancel


# ── /start — show main menu ──────────────────────────────────────────

@client.on(events.NewMessage(pattern=r'^/start'))
@error_handler
async def start_handler(event: events.NewMessage.Event):
    await client.send_message(
        event.chat_id,
        MESSAGES['start'],
        parse_mode='md',
        buttons=main_menu(),
    )


# ── /help ─────────────────────────────────────────────────────────────

@client.on(events.NewMessage(pattern=r'^/help'))
@error_handler
async def help_handler(event: events.NewMessage.Event):
    await client.send_message(event.chat_id, MESSAGES['help'], parse_mode='md',
                              buttons=back_to_main())


# ── Main menu callback ───────────────────────────────────────────────

@client.on(events.CallbackQuery(data='menu:main'))
@error_handler
async def main_menu_callback(event: events.CallbackQuery.Event):
    await event.answer()
    # Clear any pending action
    actions.pop(event.chat_id, None)
    await client.edit_message(
        event.chat_id, event.message_id,
        MESSAGES['start'],
        parse_mode='md',
        buttons=main_menu(),
    )


# ── Cancel ───────────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='action:cancel'))
@error_handler
async def cancel_callback(event: events.CallbackQuery.Event):
    await event.answer()
    await cancel(event.chat_id)


@client.on(events.NewMessage(pattern=r'^/cancel'))
@error_handler
async def cancel_command(event: events.NewMessage.Event):
    await cancel(event.chat_id)


# ── Noop (for "..." buttons) ─────────────────────────────────────────

@client.on(events.CallbackQuery(data='noop'))
async def noop_callback(event: events.CallbackQuery.Event):
    await event.answer()


# ── Feedback ─────────────────────────────────────────────────────────

feedback_buffer: dict[int, str] = {}


@client.on(events.CallbackQuery(data='menu:feedback'))
@error_handler
@with_user
async def feedback_menu(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if user.status == Status.GROUP:
        await client.edit_message(event.chat_id, event.message_id,
                                  MESSAGES['placeholder'], buttons=back_to_main())
        return
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['feedback']['init'],
                              parse_mode='md', buttons=cancel_button())
    actions[event.chat_id] = Action.FEEDBACK


@client.on(events.NewMessage(pattern=r'^/feedback'))
@error_handler
@with_user
async def feedback_command(event: events.NewMessage.Event, user: User):
    if user.status == Status.GROUP:
        await client.send_message(event.chat_id, MESSAGES['placeholder'])
        return
    await client.send_message(event.chat_id, MESSAGES['feedback']['init'],
                              parse_mode='md', buttons=cancel_button())
    actions[event.chat_id] = Action.FEEDBACK
    raise events.StopPropagation


@client.on(events.CallbackQuery(data='feedback:send'))
@error_handler
async def feedback_send(event: events.CallbackQuery.Event):
    await event.answer()
    if event.chat_id not in feedback_buffer:
        return
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['feedback']['thanks'], parse_mode='md')
    text = feedback_buffer.pop(event.chat_id)
    sender = event.sender
    user_link = f'@{sender.username}' if sender.username else f'[{sender.first_name}](tg://user?id={sender.id})'
    await client.send_message(FEEDBACK_CHANNEL_ID, f'{text}\n\n{user_link}')


@client.on(events.CallbackQuery(data='feedback:cancel'))
@error_handler
async def feedback_cancel(event: events.CallbackQuery.Event):
    await event.answer()
    feedback_buffer.pop(event.chat_id, None)
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['cancel'], parse_mode='md',
                              buttons=back_to_main())


# ── Feedback text collector (registered in __init__) ─────────────────

async def handle_feedback_text(event: events.NewMessage.Event) -> bool:
    """Process feedback text input. Returns True if handled."""
    if event.chat_id not in actions or actions[event.chat_id] != Action.FEEDBACK:
        return False
    feedback_buffer[event.chat_id] = event.message.text
    await client.send_message(event.chat_id, MESSAGES['feedback']['sure'],
                              buttons=feedback_confirm(), parse_mode='md')
    actions.pop(event.chat_id)
    return True
