"""KBP schedule scraper — parses timetable from kbp.by."""

import logging
from copy import deepcopy
from enum import Enum
from functools import lru_cache, wraps
from io import BytesIO
from itertools import chain
from time import time

import requests
from lxml import html

from ..config import SCHEDULE
from ..database import RaspEntity, RaspEntityType

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    )
}


# ── TTL cache decorator ──────────────────────────────────────────────

def cache(maxsize: int = 128, ttl: int = 60, copy: bool = False):
    def decorator(func):
        @lru_cache(maxsize=maxsize)
        def cached_func(*args, ttl_hash, **kwargs):
            del ttl_hash
            return func(*args, **kwargs)

        @wraps(func)
        def wrapper(*args, **kwargs):
            result = cached_func(*args, ttl_hash=round(time() / ttl), **kwargs)
            return deepcopy(result) if copy else result

        return wrapper
    return decorator


# ── Data classes ──────────────────────────────────────────────────────

class PairType(Enum):
    DEFAULT = "default"
    REMOVED = "removed"
    EMPTY = "empty"
    ADDED = "added"
    CHANGED = "changed"


class Pair:
    __slots__ = ("time", "number", "type", "names", "places", "teachers", "groups")

    def __init__(self):
        self.time: str = ""
        self.number: int = 0
        self.type: PairType = PairType.EMPTY
        self.names: list[str] = []
        self.places: list[str] = []
        self.teachers: list[str] = []
        self.groups: list[str] = []


WEEKDAY_NAMES = ["ПОНЕДЕЛЬНИК", "ВТОРНИК", "СРЕДА", "ЧЕТВЕРГ", "ПЯТНИЦА", "СУББОТА"]


class Weekday:
    __slots__ = ("number", "zamena", "pairs")

    def __init__(self, number: int, zamena: str):
        self.number = number
        self.zamena = zamena
        self.pairs: list[Pair] = []

    @property
    def name(self) -> str:
        return WEEKDAY_NAMES[self.number]


# ── Schedule parser ───────────────────────────────────────────────────

class ScheduleParser:
    BASE_URL = "https://kbp.by/rasp/timetable/view_beta_kbp/"
    ENTITY_URL = BASE_URL + "?cat={}&id={}"
    LIST_URL = BASE_URL + "?q="

    def check_rasp(self, weekday: int, left_week: bool = True) -> bool:
        try:
            resp = requests.get(self.ENTITY_URL.format("group", "10"), headers=HEADERS, timeout=15)
            page = html.parse(BytesIO(resp.content))
            week_id = "left_week" if left_week else "right_week"
            zamena = (
                page.getroot()
                .get_element_by_id(week_id)
                .cssselect("tr")[1]
                .cssselect("th")[weekday + 1]
                .text_content()
            )
            return "Замен нет" in zamena or "Показать замены" in zamena
        except Exception:
            logger.exception("Failed to check schedule update")
            return False

    def get_rasp_list(self) -> list[RaspEntity]:
        resp = requests.get(self.LIST_URL, headers=HEADERS, timeout=15)
        page = html.parse(BytesIO(resp.content))
        entities = []
        container = page.getroot().find_class("block_back")[0]
        for entry in container.cssselect("div")[2:]:
            etype = RaspEntityType.by_label(entry.find_class("type_find")[0].text_content())
            a = entry.cssselect("a")[0]
            name = str(a.text_content())
            eid = int(a.get("href").split("=")[-1])
            entities.append(RaspEntity(eid, etype, name))
        return entities

    @cache(copy=True, ttl=60)
    def get_rasp(self, entity: RaspEntity) -> dict[str, list[Weekday]]:
        resp = requests.get(
            self.ENTITY_URL.format(entity.type.value, entity.id),
            headers=HEADERS,
            timeout=15,
        )
        page = html.parse(BytesIO(resp.content))
        return {
            "left": self._parse_week(page.getroot().get_element_by_id("left_week")),
            "right": self._parse_week(page.getroot().get_element_by_id("right_week")),
        }

    def _parse_week(self, weekdiv) -> list[Weekday]:
        rows = weekdiv.cssselect("tr")[1:-2]
        zamena_row = rows.pop(0)
        zamena_cells = zamena_row.cssselect("th")[1:-1]

        week: list[Weekday] = []
        for i, cell in enumerate(zamena_cells):
            label = cell.text_content().strip()
            if label == "Показать замены":
                label = "Замены:"
            week.append(Weekday(i, label))

        for row in rows:
            if len(row.find_class("pair")) == 0:
                continue
            cells = row.cssselect("td")[:-1]
            number_cell = cells.pop(0)
            pair_number = int(number_cell.text_content())
            for i, cell in enumerate(cells):
                pair = self._extract_pair(cell)
                pair.number = pair_number
                if i == 3:
                    pair.time = SCHEDULE["thursday"][pair_number - 1]
                elif i == 5:
                    pair.time = SCHEDULE["saturday"][pair_number - 1]
                else:
                    pair.time = SCHEDULE["regular"][pair_number - 1]
                week[i].pairs.append(pair)

        return week

    def _extract_pair(self, cell) -> Pair:
        pair_divs = cell.find_class("pair")
        if len(pair_divs) == 0:
            return Pair()

        if len(pair_divs) == 1:
            div = pair_divs[0]
            pair = Pair()
            if "removed" in div.classes:
                pair.type = PairType.REMOVED
                pair.names.append("Урок снят")
            elif "added" in div.classes:
                pair = self._extract_pair_data(div)
                pair.type = PairType.ADDED
            else:
                pair = self._extract_pair_data(div)
                pair.type = PairType.DEFAULT
            return pair

        # Multiple pair divs
        classes = set(chain.from_iterable(d.classes for d in pair_divs))
        if "removed" in classes:
            for div in pair_divs:
                if "added" in div.classes:
                    pair = self._extract_pair_data(div)
                    if pair.names[0] == "Урок снят":
                        pair.type = PairType.REMOVED
                        pair.places.pop()
                    else:
                        pair.type = PairType.CHANGED
                    return pair
            pair = Pair()
            pair.type = PairType.REMOVED
            pair.names.append("Урок снят")
            return pair

        pair = Pair()
        pair.type = PairType.DEFAULT
        for div in pair_divs:
            data = self._extract_pair_data(div)
            pair.names.extend(data.names)
            pair.places.extend(data.places)
            pair.groups.extend(data.groups)
            pair.teachers.extend(data.teachers)
        return pair

    def _extract_pair_data(self, div) -> Pair:
        pair = Pair()
        pair.names.append(div.find_class("subject")[0].text_content())
        pair.places.append(div.find_class("place")[0].text_content())
        pair.groups.append(div.find_class("group")[0].text_content())
        teachers = div.find_class("teacher")
        pair.teachers.append(teachers[0].text_content())
        second = teachers[1].text_content()
        if second:
            pair.teachers.append(second)
        return pair
