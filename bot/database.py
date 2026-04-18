"""Database layer — MySQL connection pool, models, and helpers."""

import logging
from contextlib import closing
from enum import Enum
from typing import Optional

import mysql.connector as mysql

from .config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, MESSAGES

logger = logging.getLogger(__name__)

_pool = mysql.pooling.MySQLConnectionPool(
    pool_name="kbp_pool",
    pool_size=8,
    host=MYSQL_HOST,
    user=MYSQL_USER,
    password=MYSQL_PASSWORD,
    database=MYSQL_DATABASE,
)


def get_connection():
    return _pool.get_connection()


# ── Enums ─────────────────────────────────────────────────────────────

class Status(Enum):
    USER = "user"
    GROUP = "group"
    ADMIN = "admin"


class RaspEntityType(Enum):
    GROUP = "group"
    TEACHER = "teacher"
    PLACE = "place"
    SUBJECT = "subject"

    def alias(self) -> str:
        aliases = {
            self.GROUP: MESSAGES["rasp_entity_aliases"]["group"],
            self.TEACHER: MESSAGES["rasp_entity_aliases"]["teacher"],
            self.PLACE: MESSAGES["rasp_entity_aliases"]["place"],
            self.SUBJECT: MESSAGES["rasp_entity_aliases"]["subject"],
        }
        return aliases[self]

    @classmethod
    def by_label(cls, label: str) -> Optional["RaspEntityType"]:
        labels = MESSAGES["rasp_entity_labels"]
        mapping = {
            labels["group"]: cls.GROUP,
            labels["place"]: cls.PLACE,
            labels["subject"]: cls.SUBJECT,
            labels["teacher"]: cls.TEACHER,
        }
        return mapping.get(label)


# ── Data classes ──────────────────────────────────────────────────────

class RaspEntity:
    __slots__ = ("id", "type", "name")

    def __init__(self, id: int, type: RaspEntityType, name: str):
        self.id = id
        self.type = type
        self.name = name

    def __eq__(self, other):
        if not isinstance(other, RaspEntity):
            return NotImplemented
        return self.id == other.id and self.type == other.type and self.name == other.name

    def __hash__(self):
        return hash((self.id, self.type.value, self.name))

    def __repr__(self):
        return f"RaspEntity(id={self.id}, type={self.type.value}, name={self.name!r})"


class Mark:
    __slots__ = ("mark", "name", "month", "day", "title")

    def __init__(self, mark: str = "", name: str = "", month: str = "", day: str = "", title: str = ""):
        self.mark = mark
        self.name = name
        self.month = month
        self.day = day
        self.title = title

    def __hash__(self):
        return hash((self.mark, self.name, self.month, self.day, self.title))

    def __eq__(self, other):
        if not isinstance(other, Mark):
            return NotImplemented
        return (self.mark == other.mark and self.name == other.name
                and self.month == other.month and self.day == other.day
                and self.title == other.title)


class Absence:
    """Single absence record (н-ка)."""
    __slots__ = ("subject", "date", "hours", "note")

    def __init__(self, subject: str = "", date: str = "", hours: int = 1, note: str = ""):
        self.subject = subject
        self.date = date
        self.hours = hours
        self.note = note

    def __eq__(self, other):
        if not isinstance(other, Absence):
            return NotImplemented
        return (self.subject == other.subject and self.date == other.date
                and self.hours == other.hours)

    def __hash__(self):
        return hash((self.subject, self.date, self.hours))

    def __repr__(self):
        return f"Absence({self.subject!r}, {self.date}, {self.hours}h)"


# ── RaspEntity queries ────────────────────────────────────────────────

def get_rasp_entity(
    name: Optional[str] = None,
    id: Optional[int] = None,
    type: Optional[RaspEntityType] = None,
) -> RaspEntity:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        conditions, params = [], {}
        if name is not None:
            conditions.append("name = %(name)s")
            params["name"] = name
        if id is not None:
            conditions.append("entity_id = %(entity_id)s")
            params["entity_id"] = id
        if type is not None:
            conditions.append("type = %(type)s")
            params["type"] = type.value
        if not conditions:
            raise ValueError("No search criteria provided")
        where = " AND ".join(conditions)
        cur.execute(f"SELECT entity_id, type, name FROM rasp_entities WHERE {where}", params)
        row = cur.fetchone()
        if row is None:
            raise NameError("Entity not found")
        return RaspEntity(row[0], RaspEntityType(row[1]), row[2])


def find_rasp_entity(name: str) -> list[RaspEntity]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        search_string = name.replace("*", "").replace(" ", "*") + "*"
        cur.execute(
            "SELECT entity_id, type, name, "
            "MATCH (name) AGAINST (%(q)s IN BOOLEAN MODE) AS prob "
            "FROM rasp_entities "
            "WHERE MATCH (name) AGAINST (%(q)s IN BOOLEAN MODE) > 0 "
            "ORDER BY prob DESC LIMIT 6",
            {"q": search_string},
        )
        return [RaspEntity(r[0], RaspEntityType(r[1]), r[2]) for r in cur.fetchall()]


def update_rasp_entities(entities: list[RaspEntity]) -> None:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        for entity in entities:
            cur.execute(
                "SELECT entity_id, type, name FROM rasp_entities WHERE name = %s AND type = %s",
                (entity.name, entity.type.value),
            )
            res = cur.fetchone()
            if res is not None:
                if res[0] == entity.id:
                    continue
                cur.execute(
                    "SELECT id FROM rasp_entities WHERE entity_id = %s AND type = %s",
                    (entity.id, entity.type.value),
                )
                row = cur.fetchone()
                if row is not None:
                    cur.execute("DELETE FROM rasp_entities WHERE id = %s", (row[0],))
                cur.execute(
                    "UPDATE rasp_entities SET entity_id = %s WHERE type = %s AND name = %s",
                    (entity.id, entity.type.value, entity.name),
                )
            else:
                cur.execute(
                    "SELECT id FROM rasp_entities WHERE entity_id = %s AND type = %s",
                    (entity.id, entity.type.value),
                )
                row = cur.fetchone()
                if row is not None:
                    cur.execute("DELETE FROM rasp_entities WHERE id = %s", (row[0],))
                cur.execute(
                    "INSERT INTO rasp_entities (entity_id, type, name) VALUES (%s, %s, %s)",
                    (entity.id, entity.type.value, entity.name),
                )
            con.commit()


# ── EJ groups ─────────────────────────────────────────────────────────

def get_ej_group_id(group_name: str) -> int:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("SELECT id FROM ej_groups WHERE name = %s", (group_name.upper(),))
        result = cur.fetchone()
        if result is None:
            raise NameError(f"Group {group_name} not found")
        return result[0]


def get_ej_group_name(group_id: int) -> str:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("SELECT name FROM ej_groups WHERE id = %s", (group_id,))
        result = cur.fetchone()
        if result is None:
            raise NameError(f"Group id={group_id} not found")
        return result[0]


# ── User model ────────────────────────────────────────────────────────

class User:
    def __init__(self, chat_id: int):
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            cur.execute("SELECT EXISTS(SELECT 1 FROM users WHERE chat_id = %s)", (chat_id,))
            exists = cur.fetchone()[0]
            if not exists:
                status = "user" if chat_id > 0 else "group"
                cur.execute(
                    "INSERT INTO users (chat_id, status) VALUES (%s, %s)",
                    (chat_id, status),
                )
                con.commit()
        self.chat_id = chat_id

    # ── Properties (lazy-loaded from DB, auto-saved) ──

    def _get_field(self, field: str):
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            cur.execute(f"SELECT `{field}` FROM users WHERE chat_id = %s", (self.chat_id,))
            return cur.fetchone()[0]

    def _set_field(self, field: str, value):
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            cur.execute(f"UPDATE users SET `{field}` = %s WHERE chat_id = %s", (value, self.chat_id))
            con.commit()

    @property
    def show_timestamps(self) -> bool:
        return bool(self._get_field("show_timestamps"))

    @show_timestamps.setter
    def show_timestamps(self, value: bool):
        self._set_field("show_timestamps", value)

    @property
    def show_extended_info(self) -> bool:
        return bool(self._get_field("show_extended_info"))

    @show_extended_info.setter
    def show_extended_info(self, value: bool):
        self._set_field("show_extended_info", value)

    @property
    def rasp_entity(self) -> Optional[RaspEntity]:
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            cur.execute(
                "SELECT e.entity_id, e.type, e.name FROM users "
                "JOIN rasp_entities AS e ON rasp_entity = e.id "
                "WHERE chat_id = %s",
                (self.chat_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            return RaspEntity(row[0], RaspEntityType(row[1]), row[2])

    @rasp_entity.setter
    def rasp_entity(self, value: Optional[RaspEntity]):
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            entity_id = None
            if value is not None:
                cur.execute(
                    "SELECT id FROM rasp_entities WHERE entity_id = %s AND type = %s AND name = %s",
                    (value.id, value.type.value, value.name),
                )
                entity_id = cur.fetchone()[0]
            cur.execute("UPDATE users SET rasp_entity = %s WHERE chat_id = %s", (entity_id, self.chat_id))
            con.commit()

    @property
    def sub_entity(self) -> Optional[RaspEntity]:
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            cur.execute(
                "SELECT e.entity_id, e.type, e.name FROM users "
                "JOIN rasp_entities AS e ON sub_entity = e.id "
                "WHERE chat_id = %s",
                (self.chat_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            return RaspEntity(row[0], RaspEntityType(row[1]), row[2])

    @sub_entity.setter
    def sub_entity(self, value: Optional[RaspEntity]):
        with closing(get_connection()) as con, closing(con.cursor()) as cur:
            entity_id = None
            if value is not None:
                cur.execute(
                    "SELECT id FROM rasp_entities WHERE entity_id = %s AND type = %s AND name = %s",
                    (value.id, value.type.value, value.name),
                )
                entity_id = cur.fetchone()[0]
            cur.execute("UPDATE users SET sub_entity = %s WHERE chat_id = %s", (entity_id, self.chat_id))
            con.commit()

    @property
    def surname(self) -> Optional[str]:
        return self._get_field("surname")

    @surname.setter
    def surname(self, value: Optional[str]):
        self._set_field("surname", value)

    @property
    def ej_group(self) -> Optional[int]:
        return self._get_field("ej_group")

    @ej_group.setter
    def ej_group(self, value: Optional[int]):
        self._set_field("ej_group", value)

    @property
    def ej_sub(self) -> bool:
        return bool(self._get_field("ej_sub"))

    @ej_sub.setter
    def ej_sub(self, value: bool):
        self._set_field("ej_sub", value)

    @property
    def birth(self) -> Optional[str]:
        return self._get_field("birth")

    @birth.setter
    def birth(self, value: Optional[str]):
        self._set_field("birth", value)

    @property
    def status(self) -> Status:
        return Status(self._get_field("status"))

    @status.setter
    def status(self, value: Status):
        self._set_field("status", value.value)


# ── Subscription queries ──────────────────────────────────────────────

def get_subs() -> dict[RaspEntity, list[User]]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("SELECT DISTINCT(sub_entity) FROM users WHERE sub_entity IS NOT NULL")
        entity_ids = [r[0] for r in cur.fetchall()]
        subs: dict[RaspEntity, list[User]] = {}
        for eid in entity_ids:
            cur.execute("SELECT entity_id, type, name FROM rasp_entities WHERE id = %s", (eid,))
            row = cur.fetchone()
            entity = RaspEntity(row[0], RaspEntityType(row[1]), row[2])
            cur.execute("SELECT chat_id FROM users WHERE sub_entity = %s", (eid,))
            subs[entity] = [User(int(r[0])) for r in cur.fetchall()]
        return subs


def get_ej_subs() -> list[User]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("SELECT chat_id FROM users WHERE ej_sub = 1")
        return [User(int(r[0])) for r in cur.fetchall()]


def get_all_users() -> list[int]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("SELECT chat_id FROM users")
        return [int(r[0]) for r in cur.fetchall()]


# ── Marks queries ─────────────────────────────────────────────────────

def get_marks(user: User) -> list[Mark]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute(
            "SELECT mark, name, month, day, title FROM ej_marks WHERE chat_id = %s",
            (user.chat_id,),
        )
        return [Mark(*r) for r in cur.fetchall()]


def add_marks(user: User, marks: list[Mark]) -> None:
    if not marks:
        return
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.executemany(
            "INSERT INTO ej_marks (chat_id, mark, name, month, day, title) VALUES (%s, %s, %s, %s, %s, %s)",
            [(user.chat_id, m.mark, m.name, m.month, m.day, m.title) for m in marks],
        )
        con.commit()


def get_average_data(user: User) -> list[Mark]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("SELECT mark, name FROM ej_average_data WHERE chat_id = %s", (user.chat_id,))
        return [Mark(*r) for r in cur.fetchall()]


def replace_average_data(user: User, marks: list[Mark]) -> None:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("DELETE FROM ej_average_data WHERE chat_id = %s", (user.chat_id,))
        if marks:
            cur.executemany(
                "INSERT INTO ej_average_data (chat_id, mark, name) VALUES (%s, %s, %s)",
                [(user.chat_id, m.mark, m.name) for m in marks],
            )
        con.commit()


# ── Absences (н-ки) queries ──────────────────────────────────────────

def get_absences(user: User) -> list[Absence]:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute(
            "SELECT subject, absence_date, hours, note "
            "FROM user_absences WHERE chat_id = %s "
            "ORDER BY absence_date DESC",
            (user.chat_id,),
        )
        return [Absence(subject=r[0], date=r[1], hours=r[2], note=r[3] or "") for r in cur.fetchall()]


def get_absences_summary(user: User) -> dict[str, int]:
    """Returns {subject: total_hours} for the user."""
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute(
            "SELECT subject, SUM(hours) FROM user_absences "
            "WHERE chat_id = %s GROUP BY subject ORDER BY subject",
            (user.chat_id,),
        )
        return {r[0]: int(r[1]) for r in cur.fetchall()}


def get_total_absences(user: User) -> int:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute(
            "SELECT COALESCE(SUM(hours), 0) FROM user_absences WHERE chat_id = %s",
            (user.chat_id,),
        )
        return int(cur.fetchone()[0])


def add_absence(user: User, absence: Absence) -> None:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute(
            "INSERT INTO user_absences (chat_id, subject, absence_date, hours, note) "
            "VALUES (%s, %s, %s, %s, %s)",
            (user.chat_id, absence.subject, absence.date, absence.hours, absence.note),
        )
        con.commit()


def add_absences_bulk(user: User, absences: list[Absence]) -> None:
    if not absences:
        return
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.executemany(
            "INSERT INTO user_absences (chat_id, subject, absence_date, hours, note) "
            "VALUES (%s, %s, %s, %s, %s)",
            [(user.chat_id, a.subject, a.date, a.hours, a.note) for a in absences],
        )
        con.commit()


def clear_absences(user: User) -> None:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("DELETE FROM user_absences WHERE chat_id = %s", (user.chat_id,))
        con.commit()


def delete_absence(absence_id: int) -> None:
    with closing(get_connection()) as con, closing(con.cursor()) as cur:
        cur.execute("DELETE FROM user_absences WHERE id = %s", (absence_id,))
        con.commit()


def sync_absences_from_marks(user: User, marks: list[Mark]) -> list[Absence]:
    """Extract absences from journal marks (marks containing 'н')
    and add only new ones. Returns newly added absences."""
    existing = set(get_absences(user))
    new_absences = []
    for m in marks:
        if "н" not in m.mark.lower():
            continue
        n_count = m.mark.lower().count("н")
        absence = Absence(
            subject=m.name,
            date=f"{m.day}.{m.month}",
            hours=n_count,
            note="Из электронного журнала",
        )
        if absence not in existing:
            new_absences.append(absence)
    if new_absences:
        add_absences_bulk(user, new_absences)
    return new_absences


# ── with_user decorator ──────────────────────────────────────────────

def with_user(f):
    from functools import wraps
    from telethon import events

    @wraps(f)
    async def wrapper(event: events.NewMessage.Event | events.CallbackQuery.Event, *args, **kwargs):
        return await f(event, User(event.chat_id), *args, **kwargs)

    return wrapper
