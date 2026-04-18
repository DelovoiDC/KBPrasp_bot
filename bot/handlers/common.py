"""Shared handler utilities — error handling, action states, translit."""

import logging
from enum import Enum
from functools import wraps

from ..client import client
from ..config import MESSAGES
from telethon import events


logger = logging.getLogger(__name__)


def common_translit(text: str) -> str:
    return text.replace('t', 'т').replace('T', 'Т').replace('k', 'к').replace('K', 'К')


def error_handler(func):
    @wraps(func)
    async def wrapper(event, *args, **kwargs):
        try:
            return await func(event, *args, **kwargs)
        except events.StopPropagation:
            raise
        except Exception:
            logger.exception("Handler error in %s", func.__name__)
            try:
                await client.send_message(event.chat_id, MESSAGES['error'], parse_mode='md')
            except Exception:
                pass
    return wrapper


# ── Action state machine (multi-step input flows) ────────────────────

class Action(Enum):
    FEEDBACK = 'feedback'
    SEND = 'send'
    EJ_SURNAME = 'ej_surname'
    EJ_GROUP = 'ej_group'
    EJ_BIRTHDAY = 'ej_birthday'
    ABS_SUBJECT = 'abs_subject'
    ABS_DATE = 'abs_date'
    ABS_HOURS = 'abs_hours'
    RASP_SEARCH = 'rasp_search'
        SET_ENTITY = 'set_entity'


actions: dict[int, Action] = {}


async def cancel(chat_id: int):
    if chat_id in actions:
        await client.send_message(chat_id, MESSAGES['cancel'], parse_mode='md')
        actions.pop(chat_id)


# ── MessagePane formatting (kept from original utils.py) ─────────────

class MessagePaneDirection(Enum):
    VERTICAL = 'vertical'
    HORIZONTAL = 'horizontal'


class MessageContentConstraint(Enum):
    PLAIN = 'plain'
    FILL = 'fill'


class MessageModifierFlag:
    NONE = 0
    BOLD = 1
    ITALIC = 2
    STRIKETHROUGH = 4

    def __init__(self, value=0):
        self.value = value

    def __or__(self, other):
        if isinstance(other, int):
            return self.value | other
        return self.value | other.value

    def __ror__(self, other):
        return self.__or__(other)

    def __contains__(self, item):
        if isinstance(item, int):
            return bool(self.value & item)
        return bool(self.value & item.value)


from enum import Flag as _Flag


class ModifierFlag(_Flag):
    NONE = 0
    BOLD = 1
    ITALIC = 2
    STRIKETHROUGH = 4


class MessageContent:
    def content_length(self) -> int:
        return 0

    def render(self) -> str:
        return ''


class TextMessageContent(MessageContent):
    def __init__(self, text: str, constraint=MessageContentConstraint.PLAIN, modifiers=ModifierFlag.NONE):
        self.text = text
        self.constraint = constraint
        self.modifiers = modifiers

    def content_length(self) -> int:
        return len(self.text)

    def render(self) -> str:
        text = self.text
        if ModifierFlag.BOLD in self.modifiers:
            text = '**' + text + '**'
        if ModifierFlag.ITALIC in self.modifiers:
            text = '__' + text + '__'
        if ModifierFlag.STRIKETHROUGH in self.modifiers:
            text = '~~' + text + '~~'
        return text


class MessagePane(MessageContent):
    def __init__(self, direction: MessagePaneDirection, size: int = 0,
                 constraint=MessageContentConstraint.PLAIN):
        self.direction = direction
        self._content = []
        self.size = size
        self.constraint = constraint
        self.modifiers = ModifierFlag.NONE

    def add(self, content):
        self._content.append(content)

    def prepend(self, content):
        self._content.insert(0, content)

    def content_length(self) -> int:
        if self.direction == MessagePaneDirection.VERTICAL:
            return len(self._content)
        return sum(c.content_length() for c in self._content)

    def render(self) -> str:
        from itertools import zip_longest

        fill_count = sum(1 for c in self._content if c.constraint == MessageContentConstraint.FILL)
        spacings = []
        if fill_count:
            space, mod = divmod(self.size - self.content_length(), fill_count)
            spacings = [s + r for s, r in zip_longest(
                [space] * fill_count, [1] * mod, fillvalue=0
            )]

        message = ''
        for content in self._content:
            spacer = '\n' if self.direction == MessagePaneDirection.VERTICAL else '⠀'
            if content.constraint == MessageContentConstraint.PLAIN:
                message += content.render()
            elif content.constraint == MessageContentConstraint.FILL:
                spacing = spacings.pop(0)
                message += spacer * (spacing // 2 + spacing % 2)
                message += content.render()
                message += spacer * (spacing // 2)

            if self.direction == MessagePaneDirection.VERTICAL:
                message += '\n'

        if self.direction == MessagePaneDirection.VERTICAL and message.endswith('\n'):
            message = message[:-1]
        return message
