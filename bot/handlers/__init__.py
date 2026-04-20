"""Handler registration — imports all handler modules and sets up the text dispatcher."""

from telethon import events

from ..client import client
from ..config import MESSAGES
from .common import error_handler
from . import general, schedule, journal, absences, subscriptions, settings, admin, relay, when_end


@client.on(events.NewMessage())
@error_handler
async def text_dispatcher(event: events.NewMessage.Event):
    """Route plain text messages to the appropriate multi-step input handler."""
    if event.message.text and event.message.text.startswith('/'):
        return
    if await admin.handle_admin_text(event):
        raise events.StopPropagation
    if await general.handle_feedback_text(event):
        raise events.StopPropagation
    if await journal.handle_ej_text(event):
        raise events.StopPropagation
    if await absences.handle_absence_text(event):
        raise events.StopPropagation
    if await schedule.handle_set_entity(event):
        raise events.StopPropagation
    if await schedule.handle_rasp_search(event):
        raise events.StopPropagation
