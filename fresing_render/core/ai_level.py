"""What AI may see of a project (task 0781, owner's pick 2 of 21 Dec 2026) – the rules, without Blender.

Three choices are stored with the project: its **level** (No AI · Text only · Text and pictures), whether it is a
**customer's model**, and the **date of the customer's written answer**. ``effective`` is the one place that says what
holds: a customer's model without a date of an answer is at No AI, whatever else stands in the file, and a value nobody
knows is No AI too. ``strictest``: a project with more than one scene is as closed as its most closed one.
"""

from __future__ import annotations

import datetime
import re

from .helper_tools import AI_LEVELS, NO_AI, PICTURES, TEXT

START = TEXT                       # a project that is not a customer's: words and numbers, no picture, until he says so
SHORT = {NO_AI: "AI: none", TEXT: "AI: text", PICTURES: "AI: text + pictures"}
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
SEVERAL, PART = "several", "not all"      # in place of the date, when models of two customers came together: each has given
MARKS = (SEVERAL, PART)                   # an answer, of different days / not each of them has answered yet
FIRST_YEAR = 2020                  # an answer about AI from before is a typing mistake

DATE_MISSING = ("Type the date of the customer's written answer (for example 30-12-2026): without it a customer's model "
                "stays at No AI")


def mark(date) -> str:
    """What stands where the date of the answer stands: a stored date, one of the two ``MARKS``, or "" (no answer)."""
    return date if date in MARKS else iso(date)


ALL_OF_THEM = ("Models of more than one customer are in this project: type the date from which all of them allow this in "
               "writing (for example 30-12-2026)")


def iso(text: str) -> str:
    """``text`` when it is a stored date (2026-12-30), else "" – strict: what is stored is never guessed at."""
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return ""
    try:
        day = datetime.date.fromisoformat(text)
        return text if FIRST_YEAR <= day.year < 2100 else ""
    except ValueError:
        return ""


def effective(level: str, customer: bool, date: str) -> str:
    """The level that holds for one scene's stored choices."""
    if level not in AI_LEVELS or (customer and mark(date) in ("", PART)):
        return NO_AI
    return level


def strictest(levels) -> str:
    """The level of a project from its scenes' levels (none of them says anything: ``START``)."""
    levels = list(levels)
    if not levels:
        return START
    return min((lv if lv in AI_LEVELS else NO_AI for lv in levels), key=AI_LEVELS.index)


def read_date(text: str, today: datetime.date | None = None) -> str:
    """A date as a person types it (30-12-2026, 30.12.2026, 30/12/2026, 30 Dec 2026, 2026-12-30: the day first) as it is
    stored. ``ValueError`` in words when it is none, or one that cannot be right."""
    today = today or datetime.date.today()
    t = " ".join(str(text or "").split())
    if not t:
        raise ValueError(DATE_MISSING)
    wrong = ValueError(f"'{t[:40]}' is no date: type it as day-month-year, for example 30-12-2026")
    m = re.fullmatch(r"([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})", t)
    if m:
        y, mo, d = (int(x) for x in m.groups())
    else:
        m = re.fullmatch(r"([0-9]{1,2})[-./ ]([0-9]{1,2}|[A-Za-z]{3,9})\.?[-./ ]([0-9]{4})", t)
        if not m:
            raise wrong
        d, y = int(m[1]), int(m[3])
        if m[2].isdigit():
            mo = int(m[2])
        elif m[2][:3].lower() in MONTHS:
            mo = MONTHS.index(m[2][:3].lower()) + 1
        else:
            raise wrong
    try:
        day = datetime.date(y, mo, d)
    except ValueError:
        raise wrong from None
    if day > today:
        raise ValueError(f"{in_words(day.isoformat())} is still to come: type the day the customer answered")
    if day.year < FIRST_YEAR:
        raise ValueError(f"{in_words(day.isoformat())} is too long ago for an answer about AI: look at the year")
    return day.isoformat()


def in_words(date: str) -> str:
    """"30 Dec 2026" of a stored date, "" of none."""
    if not iso(date):
        return ""
    y, m, d = date.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1].capitalize()} {y}"


def choose(level: str, customer: bool, date_text: str, today: datetime.date | None = None,
           was: tuple = (START, False, "")) -> tuple:
    """(level, customer, date) to store for what the user picked. ``ValueError`` in words when a customer's model would
    be raised without the date of the answer. ``was``: what holds now – with models of more than one customer a level can
    stay or go down without a date; to raise it takes the day from which all of them allow it. A project that is not a customer's keeps no date."""
    if level not in AI_LEVELS:
        raise ValueError("Pick what AI may see of this project")
    if not customer:
        return level, False, ""
    if was[1] and was[2] in MARKS and not str(date_text or "").strip():
        if AI_LEVELS.index(level) <= AI_LEVELS.index(effective(*was)):
            return level, True, was[2]                      # as it is, or less
        raise ValueError(ALL_OF_THEM)
    if level == NO_AI:                                      # the answer may have been no: its date is kept when typed
        return level, True, read_date(date_text, today) if str(date_text or "").strip() else ""
    return level, True, read_date(date_text, today)


def line(level: str, customer: bool, date: str) -> str:
    """What holds, in one sentence, for the tooltip and the Settings row."""
    what = {NO_AI: "AI apps get nothing of this project",
            TEXT: "AI apps get words and numbers of this project (part names, sizes, settings), no picture",
            PICTURES: "AI apps get words, numbers and small pictures of this project"}[level]
    if not customer:
        return what
    said = {SEVERAL: "of more than one customer, who answered on different days: the lowest level of them holds",
            PART: "of more than one customer, and not all have answered yet"}.get(
        date, f"the customer answered on {in_words(date)}" if iso(date) else "no answer of the customer yet")
    return f"{what}. A customer's model: {said}"


def together(mine: tuple, theirs: tuple) -> tuple:
    """(level, customer, date) of a project into which a model of another project came: as closed as the more closed of
    the two, and a customer's model when one of them is. Each side is such a triple; which one comes first makes no
    difference. One customer's date never stands for the other's answer: see ``MARKS``."""
    level = strictest((effective(*mine), effective(*theirs)))
    dates = {mark(t[2]) for t in (mine, theirs) if t[1]}
    if len(dates) < 2:                                      # one customer, or both the same (also: no answer of either)
        return level, bool(mine[1] or theirs[1]), next(iter(dates), "")
    return level, True, PART if dates & {"", PART} else SEVERAL
