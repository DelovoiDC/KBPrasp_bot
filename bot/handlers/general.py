"""General handlers — /start, main menu, /help, cancel, feedback."""
import logging
from telethon import events
from ..client import client
from ..config import MESSAGES, FEEDBACK_CHANNEL_ID
from ..database import with_user, User, Status
from ..keyboards.menus import (
    main_menu, back_to_main, cancel_button, feedback_confirm,
)
from .common import error_handler, Action, actions, cancel

logger = logging.getLogger(__name__)
feedback_buffer = {}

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
    await client.send_message(
        event.chat_id,
        MESSAGES['help'],
        parse_mode='md',
        buttons=back_to_main()
    )

# ── Main menu callback ───────────────────────────────────────────────
@client.on(events.CallbackQuery(pattern=r'^menu:main$'))
@error_handler
async def handle_main_menu(event: events.CallbackQuery.Event):
    await event.answer()
    await client.edit_message(
        event.chat_id,
        event.message_id,
        MESSAGES['start'],
        parse_mode='md',
        buttons=main_menu()
    )

# ── Cancel action:cancel ─────────────────────────────────────────────
@client.on(events.CallbackQuery(data='action:cancel'))
@error_handler
async def handle_cancel(event: events.CallbackQuery.Event):
    await event.answer()
    actions.pop(event.chat_id, None)
    await client.edit_message(
        event.chat_id,
        event.message_id,
        MESSAGES['cancel'],
        parse_mode='md',
        buttons=back_to_main()
    )

# ── Feedback ─────────────────────────────────────────────────────────
@client.on(events.CallbackQuery(data='menu:feedback'))
@error_handler
@with_user
async def feedback_init(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    if user.status == Status.GROUP:
        await client.edit_message(event.chat_id, event.message_id, MESSAGES['placeholder'], buttons=back_to_main())
        return

    await client.edit_message(
        event.chat_id,
        event.message_id,
        MESSAGES['feedback']['init'],
        parse_mode='md',
        buttons=cancel_button()
    )
    actions[event.chat_id] = Action.FEEDBACK

@client.on(events.NewMessage(pattern=r'^/feedback'))
@error_handler
@with_user
async def feedback_command(event: events.NewMessage.Event, user: User):
    if user.status == Status.GROUP:
        await client.send_message(event.chat_id, MESSAGES['placeholder'])
        return

    await client.send_message(
        event.chat_id,
        MESSAGES['feedback']['init'],
        parse_mode='md',
        buttons=cancel_button()
    )
    actions[event.chat_id] = Action.FEEDBACK
    raise events.StopPropagation

@client.on(events.CallbackQuery(data='feedback:send'))
@error_handler
async def feedback_send(event: events.CallbackQuery.Event):
    await event.answer()
    if event.chat_id not in feedback_buffer:
        return

    await client.edit_message(
        event.chat_id,
        event.message_id,
        MESSAGES['feedback']['thanks'],
        parse_mode='md',
        buttons=back_to_main()
    )

    text = feedback_buffer.pop(event.chat_id)
    sender = await event.get_sender()
    user_link = f'@{sender.username}' if sender.username else f'[{sender.first_name}](tg://user?id={sender.id})'
    full_name = ' '.join(filter(None, [sender.first_name, getattr(sender, 'last_name', None)]))

    feedback_msg = (
        f"📝 **Сообщение от учащегося**\n"
        f"👤 {user_link} ({full_name})\n"
        f"🔑 ID: `{event.chat_id}`\n\n"
        f"{text}"
    )

    try:
        await client.send_message(FEEDBACK_CHANNEL_ID, feedback_msg, parse_mode='md')
    except Exception:
        logger.error("Failed to send feedback to channel", exc_info=True)

@client.on(events.CallbackQuery(data='feedback:cancel'))
@error_handler
async def feedback_cancel(event: events.CallbackQuery.Event):
    await event.answer()
    feedback_buffer.pop(event.chat_id, None)
    actions.pop(event.chat_id, None)
    await client.edit_message(
        event.chat_id,
        event.message_id,
        MESSAGES['cancel'],
        parse_mode='md',
        buttons=back_to_main()
    )

# ── Feedback text collector ──────────────────────────────────────────
async def handle_feedback_text(event: events.NewMessage.Event) -> bool:
    """Process feedback text input. Returns True if handled."""
    if event.chat_id not in actions or actions[event.chat_id] != Action.FEEDBACK:
        return False

    feedback_buffer[event.chat_id] = event.message.text
    await client.send_message(
        event.chat_id,
        MESSAGES['feedback']['sure'],
        buttons=feedback_confirm(),
        parse_mode='md'
    )
    actions.pop(event.chat_id)
    return True
