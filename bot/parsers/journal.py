"""KBP electronic journal scraper — parses marks and absences from ej.kbp.by."""

import logging
from io import BytesIO

import requests
from lxml import html

from ..database import Mark

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    )
}

MONTH_LABELS = {
    "январь": "01", "февраль": "02", "март": "03",
    "апрель": "04", "май": "05", "июнь": "06",
    "июль": "07", "август": "08", "сентябрь": "09",
    "октябрь": "10", "ноябрь": "11", "декабрь": "12",
}


class JournalParser:
    LOGIN_PAGE = "http://ej.kbp.by/templates/login_parent.php"
    AJAX_PAGE = "http://ej.kbp.by/ajax.php"
    JOURNAL_PAGE = "http://ej.kbp.by/templates/parent_journal.php"
    LOGOUT_PAGE = "http://ej.kbp.by/index.php?logout"

    def _get_group_id(self, root, group_name: str) -> str | None:
        """Resolve group name (e.g. 'Т-491') to numeric ID from the select element."""
        for sel in root.cssselect("select[name='group_id']"):
            for opt in sel.cssselect("option"):
                if opt.text_content().strip().upper() == group_name.strip().upper():
                    return opt.get("value")
        return None

    def _login(self, surname: str, group, birth: str) -> dict[str, str] | None:
        try:
            res = requests.get(self.LOGIN_PAGE, headers=HEADERS, timeout=15)
            cookie = {"Cookie": res.headers["Set-Cookie"].split(";")[0]}
            root = html.parse(BytesIO(res.content), parser=html.HTMLParser(encoding="utf-8")).getroot()
            s_code = root.get_element_by_id("S_Code").value

            # Resolve group name to numeric ID if needed
            group_id = group
            if not str(group).isdigit():
                resolved = self._get_group_id(root, str(group))
                if resolved is None:
                    logger.warning("EJ group not found in list: %r", group)
                    return None
                group_id = resolved
                logger.info("EJ resolved group %r -> id %r", group, group_id)

            data = {
                "action": "login_parent",
                "student_name": surname,
                "group_id": group_id,
                "birth_day": birth,
                "S_Code": s_code,
            }
            res = requests.post(self.AJAX_PAGE, data=data, headers={**HEADERS, **cookie}, timeout=15)
            logger.warning("EJ login response: %r", res.text)
            return cookie if res.text == "good" else None
        except Exception:
            logger.exception("Journal login failed")
            return None

    def _logout(self, cookie: dict) -> None:
        try:
            requests.get(self.LOGOUT_PAGE, headers={**HEADERS, **cookie}, timeout=10)
        except Exception:
            pass

    def get_marks(self, surname: str, group, birth: str) -> list[Mark] | None:
        """Fetch all marks from the journal. Returns None on login failure."""
        cookie = self._login(surname, group, birth)
        if cookie is None:
            return None

        marks = []
        try:
            resp = requests.get(
                self.JOURNAL_PAGE,
                headers={**HEADERS, **cookie, "Referer": self.JOURNAL_PAGE},
                timeout=15,
            )
            page = html.parse(BytesIO(resp.content), parser=html.HTMLParser(encoding="utf-8"))

            names_col = page.getroot().find_class("leftColumn").pop()
            names_rows = names_col.cssselect("tr")[2:-1]
            mark_table = page.getroot().find_class("rightColumn").pop()
            months = mark_table.get_element_by_id("months").cssselect("td")[:-1]
            months_nums = [int(m.get("colspan")) for m in months]
            days = mark_table.get_element_by_id("dateOfMonth").cssselect("div")
            mark_rows = mark_table.cssselect("tr")[2:-1]

            for i in range(len(names_rows)):
                name = names_rows[i].cssselect("div").pop().text_content().strip()
                mark_columns = mark_rows[i].cssselect("td")[:-1]
                for j in range(len(mark_columns)):
                    div = mark_columns[j].cssselect("div").pop()
                    spans = div.cssselect("span")
                    if not spans:
                        continue
                    mark = Mark()
                    mark.title = div.get("title") or ""
                    mark.name = name
                    mark.day = str(days[j].text_content())
                    for k in range(len(months)):
                        if j in range(sum(months_nums[: k + 1])):
                            mark.month = MONTH_LABELS[months[k].cssselect("div").pop().text_content()]
                            break
                    for span in spans:
                        mark.mark += " " + span.text_content()
                    mark.mark = mark.mark.strip()
                    marks.append(mark)
        except Exception:
            logger.exception("Failed to parse journal marks")
        finally:
            self._logout(cookie)

        return marks

    def get_average(self, surname: str, group, birth: str) -> list[Mark] | None:
        """Fetch average marks. Returns None on login failure."""
        cookie = self._login(surname, group, birth)
        if cookie is None:
            return None

        marks = []
        try:
            resp = requests.get(
                self.JOURNAL_PAGE,
                headers={**HEADERS, **cookie, "Referer": self.JOURNAL_PAGE},
                timeout=15,
            )
            page = html.parse(BytesIO(resp.content), parser=html.HTMLParser(encoding="utf-8"))
            names_col = page.getroot().find_class("leftColumn").pop()
            names_rows = names_col.cssselect("tr")[2:-1]
            mark_table = page.getroot().find_class("rightColumn").pop()
            mark_rows = mark_table.cssselect("tr")[2:-1]
            mark_columns = [row.cssselect("td").pop() for row in mark_rows]

            total = 0.0
            count = 0
            for i in range(len(names_rows)):
                mark = Mark()
                mark.name = names_rows[i].cssselect("div").pop().text_content().strip()
                mark.mark = mark_columns[i].cssselect("div").pop().text_content().strip()
                marks.append(mark)
                if mark.mark != "-":
                    total += float(mark.mark)
                    count += 1

            if count > 0:
                general = Mark()
                general.name = "\n**Общий**"
                general.mark = str(round(total / count, 1))
                marks.append(general)
        except Exception:
            logger.exception("Failed to parse journal average")
        finally:
            self._logout(cookie)

        return marks
