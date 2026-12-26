"""Korean lunar calendar: table lookup both ways, with no estimate outside the table."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from datetime import date
from typing import Any

from ..inputs import InputError
from .lunar_table import MONTH_LABELS, MONTH_LENGTHS, START, START_YEAR


@dataclass(frozen=True)
class LunarDate:
    """A day of the Korean lunar calendar. A leap month has the number of the month before it."""

    year: int
    month: int
    day: int
    leap: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {"year": self.year, "month": self.month, "day": self.day, "leap_month": self.leap}


@dataclass(frozen=True)
class LunarMonth:
    year: int
    month: int
    leap: bool
    start: date
    length: int


def _build() -> tuple[LunarMonth, ...]:
    months: list[LunarMonth] = []
    year, ordinal = START_YEAR, date.fromisoformat(START).toordinal()
    for label, long_month in zip(MONTH_LABELS, MONTH_LENGTHS, strict=False):
        if label == "a" and months:
            year += 1
        length = 29 + int(long_month)
        number = ord(label.lower()) - ord("a") + 1
        months.append(LunarMonth(year, number, label.isupper(), date.fromordinal(ordinal), length))
        ordinal += length
    return tuple(months)


MONTHS = _build()
_STARTS = [m.start for m in MONTHS]
_BY_NAME = {(m.year, m.month, m.leap): m for m in MONTHS}
FIRST_DAY = MONTHS[0].start
LAST_DAY = date.fromordinal(MONTHS[-1].start.toordinal() + MONTHS[-1].length - 1)


def solar_to_lunar(day: date) -> LunarDate:
    """The Korean lunar date of a Gregorian day (``InputError`` outside the table)."""
    if not FIRST_DAY <= day <= LAST_DAY:
        raise InputError(
            f"{day.isoformat()} is outside the Korean lunar calendar table "
            f"({FIRST_DAY.isoformat()} to {LAST_DAY.isoformat()})"
        )
    m = MONTHS[bisect_right(_STARTS, day) - 1]
    return LunarDate(m.year, m.month, (day - m.start).days + 1, m.leap)


def lunar_to_solar(year: int, month: int, day: int, leap: bool = False) -> date:
    """The Gregorian day of a Korean lunar date (``InputError`` if there is no such date)."""
    name = f"{year}-{month}{' (leap)' if leap else ''}"
    m = _BY_NAME.get((year, month, leap))
    if m is None:
        raise InputError(f"lunar month {name} is not in the Korean lunar calendar table")
    if not 1 <= day <= m.length:
        raise InputError(f"lunar month {name} has {m.length} days")
    return date.fromordinal(m.start.toordinal() + day - 1)
