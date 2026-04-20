"""Relay handler — forwards messages from the admin group to the broadcast channel and all users."""
import logging
from telethon import events
from ..client import client
from ..config import MESSAGES, FEEDBACK_CHANNEL_ID
from ..database import get_all_users

logger = logging.getLogger(__name__)

# Admin group chat id
ADMIN_GROUP_ID = -1001615752981
# Broadcast channel id
BROADCAST_CHANNEL_ID = -1002936628547


@client.on(events.NewMessage(chats=ADMIN_GROUP_ID))
async def relay_from_admin_group(event: events.NewMessage.Event):
    """Forward any message written in the admin group to the channel and all bot users."""
    if not event.message.text:
        return

    text = MESSAGES['relay']['header'] + event.message.text

    # Send to broadcast channel
    try:
        await client.send_message(BROADCAST_CHANNEL_ID, text, parse_mode='md')
    except Exception:
        logger.error("Failed to send relay message to channel", exc_info=True)

    # Send to all users
    user_ids = get_all_users()
    for uid in user_ids:
        if uid < 0:
            continue  # skip group chats
        try:
            await client.send_message(uid, text, parse_mode='md')
        except Exception:
            pass
