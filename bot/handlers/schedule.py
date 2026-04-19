\"\"\"Schedule handlers — view, search, set entity, navigation.\"\"\"
import logging
from datetime import datetime, timezone, timedelta
from functools import wraps
from itertools import zip_longest

from telethon import events
from telethon.errors import MessageNotModifiedError

from ..client import client
from ..config import MESSAGES
from ..database import (
    with_user, User, get_rasp_entity, find_rasp_entity,
    RaspEntity, RaspEntityType, update_rasp_entities,
)
from ..parsers.schedule import ScheduleParser, Weekday, PairType
from ..keyboards.menus import (
    rasp_menu, rasp_nav_buttons, rasp_entity_buttons, back_to_main, cancel_button,
)
from .common import (
    error_handler, common_translit, Action, actions,
    MessagePane, MessagePaneDirection, TextMessageContent,
    MessageContentConstraint, ModifierFlag,
)

logger = logging.getLogger(__name__)
tz = timezone(timedelta(hours=3))
kbp_rasp = ScheduleParser()
update_rasp_entities(kbp_rasp.get_rasp_list())


# ── Formatting ───────────────────────────────────────────────────────

def format_rasp(weekday: Weekday, entity: RaspEntity, width: int, show_timestamps: bool = False) -> MessagePane:
    pane = MessagePane(MessagePaneDirection.VERTICAL)
    weekday_name = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
    weekday_name.add(TextMessageContent(weekday.name, MessageContentConstraint.FILL, ModifierFlag.BOLD))
    pane.add(weekday_name)
    pane.add(TextMessageContent(''))

    if weekday.zamena != '':
        weekday_zamena = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
        weekday_zamena.add(TextMessageContent(weekday.zamena, MessageContentConstraint.FILL, ModifierFlag.BOLD))
        pane.add(weekday_zamena)
    else:
        pane.add(TextMessageContent(''))

    for pair in weekday.pairs:
        pair_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
        if show_timestamps:
            pair_pane.add(TextMessageContent('[{}]⠀{}|⠀'.format(pair.time, '⠀' * (5 - len(pair.time)))))
        pair_pane.add(TextMessageContent('{}⠀'.format(pair.number) + ('⠀' if len(str(pair.number)) == 1 else '')))

        name = pair.names.pop() if len(pair.names) > 0 else ''
        modifiers = ModifierFlag.NONE
        match pair.type:
            case PairType.ADDED:
                modifiers = ModifierFlag.BOLD
            case PairType.CHANGED:
                modifiers = ModifierFlag.BOLD | ModifierFlag.ITALIC
            case PairType.REMOVED:
                modifiers = ModifierFlag.STRIKETHROUGH
        pair_pane.add(TextMessageContent(name, MessageContentConstraint.FILL, modifiers))

        if len(pair.places) > 0:
            pair_pane.add(TextMessageContent('⠀[{}]'.format(pair.places.pop())))
        else:
            pair_pane.add(TextMessageContent('⠀' * 7))

        pane.add(pair_pane)

        match entity.type:
            case RaspEntityType.TEACHER:
                if len(pair.groups) > 0:
                    p = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
                    if not show_timestamps:
                        p.add(TextMessageContent('⠀' * 7))
                    p.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p.add(TextMessageContent(pair.groups.pop(), MessageContentConstraint.FILL))
                    pane.add(p)
                if len(pair.teachers) > 0:
                    pair.teachers.pop()

            case RaspEntityType.SUBJECT | RaspEntityType.PLACE:
                if len(pair.teachers) > 0 and len(pair.groups) > 0:
                    p = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
                    if show_timestamps:
                        p.add(TextMessageContent('⠀' * 5))
                    p.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p.add(TextMessageContent(pair.teachers.pop(), MessageContentConstraint.FILL))
                    p.add(TextMessageContent('⠀', MessageContentConstraint.FILL))
                    p.add(TextMessageContent(pair.groups.pop(), MessageContentConstraint.FILL))
                    pane.add(p)

            case RaspEntityType.GROUP:
                if len(pair.teachers) > 0:
                    pair.teachers.pop()
                if len(pair.groups) > 0:
                    pair.groups.pop()

        for xname, place, teacher, group in zip_longest(
            pair.names, pair.places, pair.teachers, pair.groups, fillvalue=''
        ):
            p = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
            if show_timestamps:
                p.add(TextMessageContent('⠀' * 4))
            p.add(TextMessageContent('', MessageContentConstraint.FILL))
            p.add(TextMessageContent('', MessageContentConstraint.FILL))
            p.add(TextMessageContent('', MessageContentConstraint.FILL))
            p.add(TextMessageContent(xname, MessageContentConstraint.FILL))
            p.add(TextMessageContent('⠀[{}]'.format(place), MessageContentConstraint.FILL))
            p.add(TextMessageContent('', MessageContentConstraint.FILL))
            pane.add(p)

            match entity.type:
                case RaspEntityType.TEACHER:
                    p2 = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
                    if not show_timestamps:
                        p2.add(TextMessageContent('⠀' * 7))
                    p2.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent(group, MessageContentConstraint.FILL))
                    pane.add(p2)

                case RaspEntityType.SUBJECT | RaspEntityType.PLACE:
                    p2 = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
                    if show_timestamps:
                        p2.add(TextMessageContent('⠀' * 5))
                    p2.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent('', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent(teacher, MessageContentConstraint.FILL))
                    p2.add(TextMessageContent('⠀', MessageContentConstraint.FILL))
                    p2.add(TextMessageContent(group, MessageContentConstraint.FILL))
                    pane.add(p2)

    pane.add(TextMessageContent(''))
    entity_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
    entity_pane.add(TextMessageContent(entity.name, MessageContentConstraint.FILL, ModifierFlag.BOLD))
    pane.add(entity_pane)

    return pane


def get_date_rasp(rasp: dict, entity: RaspEntity, date: datetime,
                  show_timestamps: bool = False) -> str:
    width = 32 if show_timestamps else 24
    today = datetime.now(tz)

    week = 'left'
    delta = (today - date).days
    if delta < today.weekday() - 5:
        week = 'right'

    datestr = '{:02d}.{:02d}'.format(date.day, date.month)
    message = format_rasp(rasp[week][date.weekday()], entity, width, show_timestamps)

    date_pane = MessagePane(MessagePaneDirection.HORIZONTAL, size=width)
    date_pane.add(TextMessageContent(datestr, MessageContentConstraint.FILL, ModifierFlag.BOLD))
    message.prepend(date_pane)

    text = ''
    for line in message.render().split('
'):
        text += line.rstrip('⠀') + '
'

    return text


# ── Navigation state ─────────────────────────────────────────────────

class _RaspMessage:
    __slots__ = ('chat_id', 'message_id')

    def __init__(self, chat_id: int, message_id: int):
        self.chat_id = chat_id
        self.message_id = message_id

    def __eq__(self, other):
        if not isinstance(other, _RaspMessage):
            return NotImplemented
        return self.chat_id == other.chat_id and self.message_id == other.message_id

    def __hash__(self):
        return hash((self.chat_id, self.message_id))


class _RaspMessageData:
    __slots__ = ('rasp_entity', 'date')

    def __init__(self, rasp_entity: RaspEntity, date: datetime):
        self.rasp_entity = rasp_entity
        self.date = date


_rasp_messages: dict[_RaspMessage, _RaspMessageData] = {}


def normalize_date(date: datetime, forward: bool = True) -> datetime:
    today = datetime.now(tz)
    if date.weekday() == 6:
        date = date + timedelta(days=1) if forward else date - timedelta(days=1)

    delta = (today - date).days
    if delta >= 0:
        if delta > today.weekday():
            date = today - timedelta(days=today.weekday())
    elif delta < today.weekday() - 13:
        date = today + timedelta(days=12 - today.weekday())

    return date


# ── Helpers ──────────────────────────────────────────────────────────

async def _ensure_rasp_entity(user: User, name: str, action: str):
    try:
        return get_rasp_entity(name=name)
    except NameError:
        entities = find_rasp_entity(name)
        if not entities:
            await client.send_message(user.chat_id,
                                      MESSAGES['rasp_entity_dialog']['entity_not_found'],
                                      parse_mode='md')
            return None

        await client.send_message(
            user.chat_id,
            MESSAGES['rasp_entity_dialog']['entity_list'],
            parse_mode='md',
            buttons=rasp_entity_buttons(entities, action),
        )
        return None


async def _show_rasp(user: User, rasp_entity: RaspEntity):
    msg = await client.send_message(user.chat_id, MESSAGES['rasp']['pending'], parse_mode='md')

    today = normalize_date(datetime.now(tz))
    text = get_date_rasp(kbp_rasp.get_rasp(rasp_entity), rasp_entity, today, user.show_timestamps)

    await client.edit_message(user.chat_id, msg, text, parse_mode='md',
                              buttons=[rasp_nav_buttons()])

    _rasp_messages[_RaspMessage(user.chat_id, msg.id)] = _RaspMessageData(rasp_entity, today)


# ── Menu callbacks ───────────────────────────────────────────────────

@client.on(events.CallbackQuery(data='menu:rasp'))
@error_handler
async def rasp_menu_callback(event: events.CallbackQuery.Event):
    await event.answer()
    await client.edit_message(event.chat_id, event.message_id,
                              MESSAGES['rasp']['menu'],
                              parse_mode='md', buttons=rasp_menu())


@client.on(events.CallbackQuery(data='rasp:my'))
@error_handler
@with_user
async def rasp_my(event: events.CallbackQuery.Event, user: User):
    await event.answer()

    rasp_entity = user.rasp_entity
    if rasp_entity is None:
        await client.send_message(event.chat_id, MESSAGES['rasp']['no_entity'], parse_mode='md',
                                  buttons=back_to_main())
        return

    await _show_rasp(user, rasp_entity)


@client.on(events.CallbackQuery(data='rasp:search'))
@error_handler
async def rasp_search_prompt(event: events.CallbackQuery.Event):
    await event.answer()
    await client.send_message(event.chat_id,
                              MESSAGES['rasp']['search_prompt'],
                              buttons=cancel_button())
    actions[event.chat_id] = Action.RASP_SEARCH


@client.on(events.CallbackQuery(data='rasp:set_entity'))
@error_handler
@with_user
async def rasp_set_entity_prompt(event: events.CallbackQuery.Event, user: User):
    await event.answer()

    msg = MESSAGES['set_entity']['no_entity']
    rasp_entity = user.rasp_entity
    if rasp_entity is not None:
        msg = MESSAGES['set_entity']['current_entity'].format(
            rasp_entity.type.alias(), rasp_entity.name) + '
' + msg

    await client.send_message(event.chat_id, msg,
                              parse_mode='md', buttons=cancel_button())
    actions[event.chat_id] = Action.SET_ENTITY


# ── Entity selection callbacks ───────────────────────────────────────

@client.on(events.CallbackQuery(pattern=r'^rasp_data:(.*):(.*)$'))
@error_handler
@with_user
async def rasp_entity_select(event: events.CallbackQuery.Event, user: User):
    await event.answer()

    etype = event.pattern_match.group(1).decode()
    eid = int(event.pattern_match.group(2).decode())

    rasp_entity = get_rasp_entity(type=RaspEntityType(etype), id=eid)
    await _show_rasp(user, rasp_entity)


@client.on(events.CallbackQuery(pattern=r'^set_entity:(.*):(.*)$'))
@error_handler
@with_user
async def set_entity_select(event: events.CallbackQuery.Event, user: User):
    await event.answer()

    etype = event.pattern_match.group(1).decode()
    eid = int(event.pattern_match.group(2).decode())

    rasp_entity = get_rasp_entity(type=RaspEntityType(etype), id=eid)
    user.rasp_entity = rasp_entity

    await client.send_message(
        event.chat_id,
        MESSAGES['set_entity']['success'].format(rasp_entity.type.alias(), rasp_entity.name),
        parse_mode='md', buttons=back_to_main(),
    )


@client.on(events.CallbackQuery(pattern=r'^sub_rasp:(.*):(.*)$'))
@error_handler
@with_user
async def sub_entity_select(event: events.CallbackQuery.Event, user: User):
    await event.answer()

    etype = event.pattern_match.group(1).decode()
    eid = int(event.pattern_match.group(2).decode())

    rasp_entity = get_rasp_entity(type=RaspEntityType(etype), id=eid)
    user.sub_entity = rasp_entity

    await client.send_message(
        event.chat_id,
        MESSAGES['sub']['success'].format(rasp_entity.type.alias(), rasp_entity.name),
        parse_mode='md', buttons=back_to_main(),
    )


# ── Nav buttons ──────────────────────────────────────────────────────

@client.on(events.CallbackQuery(pattern=r'^rasp_nav:(.*)$'))
@error_handler
@with_user
async def rasp_nav_callback(event: events.CallbackQuery.Event, user: User):
    key = _RaspMessage(event.chat_id, event.message_id)
    if key not in _rasp_messages:
        await event.answer(MESSAGES['rasp']['data_not_found'], alert=True)
        return

    await event.answer()

    query = event.pattern_match.group(1).decode()
    data = _rasp_messages[key]

    if query == 'prev':
        data.date = normalize_date(data.date - timedelta(days=1), forward=False)
    elif query == 'next':
        data.date = normalize_date(data.date + timedelta(days=1), forward=True)

    text = get_date_rasp(kbp_rasp.get_rasp(data.rasp_entity), data.rasp_entity,
                         data.date, user.show_timestamps)

    try:
        await client.edit_message(event.chat_id, event.message_id, text,
                                  buttons=[rasp_nav_buttons()], parse_mode='md')
    except MessageNotModifiedError:
        pass


# ── /rasp, /set_entity, /sub, /unsub commands ───────────────────────

def _parse_entity_args(event) -> str | None:
    parts = event.message.text.split(maxsplit=1)
    if len(parts) < 2:
        return None
    return common_translit(parts[1].strip())


@client.on(events.NewMessage(pattern=r'^/rasp'))
@error_handler
@with_user
async def rasp_command(event: events.NewMessage.Event, user: User):
    name = _parse_entity_args(event)
    if name:
        entity = await _ensure_rasp_entity(user, name, 'rasp_data')
        if entity is None:
            return
        await _show_rasp(user, entity)
    else:
        rasp_entity = user.rasp_entity
        if rasp_entity is None:
            await client.send_message(event.chat_id, MESSAGES['rasp']['no_entity'],
                                      parse_mode='md')
            return

        await _show_rasp(user, rasp_entity)


@client.on(events.NewMessage(pattern=r'^/set_entity'))
@error_handler
@with_user
async def set_entity_command(event: events.NewMessage.Event, user: User):
    name = _parse_entity_args(event)
    if name:
        entity = await _ensure_rasp_entity(user, name, 'set_entity')
        if entity is None:
            return
        user.rasp_entity = entity
        await client.send_message(
            event.chat_id,
            MESSAGES['set_entity']['success'].format(entity.type.alias(), entity.name),
            parse_mode='md',
        )
    else:
        msg = MESSAGES['set_entity']['no_entity']
        rasp_entity = user.rasp_entity
        if rasp_entity is not None:
            msg = MESSAGES['set_entity']['current_entity'].format(
                rasp_entity.type.alias(), rasp_entity.name) + '
' + msg

        await client.send_message(event.chat_id, msg, parse_mode='md')


# ── Search text handler ──────────────────────────────────────────────

async def handle_rasp_search(event: events.NewMessage.Event) -> bool:
    \"\"\"Process schedule search text. Returns True if handled.\"\"\"
    if event.chat_id not in actions or actions[event.chat_id] != Action.RASP_SEARCH:
        return False

    actions.pop(event.chat_id)
    name = common_translit(event.message.text.strip())
    user = User(event.chat_id)

    entity = await _ensure_rasp_entity(user, name, 'rasp_data')
    if entity is not None:
        await _show_rasp(user, entity)

    return True


async def handle_set_entity(event: events.NewMessage.Event) -> bool:
    \"\"\"Process set_entity text input. Returns True if handled.\"\"\"
    if event.chat_id not in actions or actions[event.chat_id] != Action.SET_ENTITY:
        return False

    actions.pop(event.chat_id)
    name = common_translit(event.message.text.strip())
    user = User(event.chat_id)

    entity = await _ensure_rasp_entity(user, name, 'set_entity')
    if entity is not None:
        user.rasp_entity = entity
        await client.send_message(
            event.chat_id,
            MESSAGES['set_entity']['success'].format(entity.type.alias(), entity.name),
            parse_mode='md', buttons=back_to_main(),
        )

    return True
