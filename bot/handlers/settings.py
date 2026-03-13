"""Settings handlers — toggle user preferences."""

from telethon import events

from ..client import client
from ..config import MESSAGES
from ..database import with_user, User, Status
from ..keyboards.menus import settings_menu, setting_toggle, back_to_main
from .common import error_handler


# ── Settings menu ────────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='menu:settings'))
@error_handler
@with_user
async def settings_menu_callback(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    await client.edit_message(
        event.chat_id, event.message_id,
        "⚙️ **Настройки**\nВыберите параметр:",
        parse_mode='md', buttons=settings_menu(),
    )


@client.on(events.NewMessage(pattern=r'^/settings'))
@error_handler
@with_user
async def settings_command(event: events.NewMessage.Event, user: User):
    await client.send_message(event.chat_id,
                              "⚙️ **Настройки**\nВыберите параметр:",
                              parse_mode='md', buttons=settings_menu())


# ── Individual setting views ─────────────────────────────────────────

SETTINGS_MAP = {
    'show_timestamps': {
        'label': MESSAGES['settings']['show_timestamps'],
        'user_only': False,
    },
    'show_extended_info': {
        'label': MESSAGES['settings']['show_extended_info'],
        'user_only': True,
    },
}


@client.on(events.CallbackQuery(pattern=r'^setting:(.*)$'))
@error_handler
@with_user
async def setting_view(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    setting = event.pattern_match.group(1).decode()
    if setting not in SETTINGS_MAP:
        return

    info = SETTINGS_MAP[setting]
    if info['user_only'] and user.status == Status.GROUP:
        await client.edit_message(event.chat_id, event.message_id,
                                  MESSAGES['settings']['user_only'],
                                  parse_mode='md', buttons=back_to_main())
        return

    enabled = getattr(user, setting)
    status = MESSAGES['settings']['enabled'] if enabled else MESSAGES['settings']['disabled']
    text = f"{info['label']}\n{status}"
    await client.edit_message(event.chat_id, event.message_id, text,
                              parse_mode='md', buttons=setting_toggle(setting, enabled))


# ── Toggle setting ───────────────────────────────────────────────────

@client.on(events.CallbackQuery(pattern=r'^toggle:(.*):(.*)$'))
@error_handler
@with_user
async def toggle_setting(event: events.CallbackQuery.Event, user: User):
    await event.answer()
    setting = event.pattern_match.group(1).decode()
    action = event.pattern_match.group(2).decode()

    if setting not in SETTINGS_MAP:
        return

    new_value = action == 'enable'
    setattr(user, setting, new_value)

    info = SETTINGS_MAP[setting]
    status = MESSAGES['settings']['enabled'] if new_value else MESSAGES['settings']['disabled']
    text = f"{info['label']}\n{status}"
    await client.edit_message(event.chat_id, event.message_id, text,
                              parse_mode='md', buttons=setting_toggle(setting, new_value))
