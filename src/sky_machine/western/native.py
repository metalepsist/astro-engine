"""What the timing techniques need to know about a birth, and how sure the birth time makes it."""

from __future__ import annotations

from calendar import isleap
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import cached_property
from typing import Any, TypeVar
from zoneinfo import ZoneInfo

from .. import clock
from ..angles import norm180, norm360
from ..ephemeris import ascendant_mc, body_longitude, body_longitudes, jd_to_datetime, julian_day
from ..inputs import BirthData, InputError, local_datetime, parse_datetime, to_utc
from ..planets import dignity_western
from ..zodiac import SIGNS
from .data import SIGN_DATA

T = TypeVar("T")

TROPICAL_YEAR = 365.2422
#: Birth times are often rounded or remembered; closer than this many minutes to a change, we warn.
CLOSE_MINUTES = 15
_SEARCHED_MINUTES = 60

NODES = ("North Node", "South Node")
#: Rulers of the signs before the outer planets were found.
RULERS = {sign: str(data["ruler"]).split("/")[0] for sign, data in SIGN_DATA.items()}


def choice(data: BirthData, name: str, allowed: tuple[str, ...]) -> str:
    """The option ``name``, whatever its case; the first of ``allowed`` is the default."""
    value = data.get(name)
    if value is None:
        return allowed[0]
    text = str(value).strip().lower()
    if text not in allowed:
        raise InputError(f"{name} must be one of {', '.join(allowed)}; got {value!r}")
    return text


def place(lon: float) -> dict[str, Any]:
    """Sign and degree, cut off instead of rounded: 29.999° is still in its sign."""
    lon = norm360(lon)
    return {"sign": SIGNS[int(lon // 30) % 12], "deg": int(lon % 30 * 100) / 100}


def sign_index(lon: float) -> int:
    return int(norm360(lon) // 30) % 12


@dataclass(frozen=True)
class Native:
    """One birth. ``jd`` is that of local noon when the time is unknown: use it only through ``span``."""

    jd: float
    local: datetime
    time_known: bool
    lat: float | None
    lng: float | None
    tz: str | None
    offset_hours: float

    @classmethod
    def from_data(cls, data: BirthData) -> Native:
        utc, info = to_utc(data)
        return cls(
            jd=julian_day(utc),
            local=local_datetime(data),
            time_known=bool(info["time_known"]) and data.get("hour") is not None,
            lat=data.get("lat"),
            lng=data.get("lng"),
            tz=info.get("tz_used"),
            offset_hours=float(info["utc_offset_applied"]),
        )

    @property
    def has_place(self) -> bool:
        return self.lat is not None and self.lng is not None

    def need_horizon(self, technique: str, why: str) -> None:
        """Refuse to go on without the ascendant. Noon in its place would give an arbitrary result."""
        if not self.time_known:
            raise InputError(
                f"{technique} cannot be calculated without the birth time: {why}. Pass hour and minute "
                "(and time_known true); noon is not used in its place"
            )
        if not self.has_place:
            raise InputError(
                f"{technique} cannot be calculated without the birthplace: {why}. Pass lat and lng"
            )

    @cached_property
    def span(self) -> tuple[float, float]:
        """First and last moment the birth can have been: the whole local day if the time is unknown."""
        if self.time_known:
            return self.jd, self.jd
        return self.jd - 0.5, self.jd + 0.5

    def angles(self, jd: float) -> tuple[float, float]:
        assert self.lat is not None and self.lng is not None
        return ascendant_mc(jd, self.lat, self.lng)

    def today(self) -> date:
        """The current date where the birth took place."""
        now = clock.now()
        if self.tz:
            return now.replace(tzinfo=ZoneInfo("UTC")).astimezone(ZoneInfo(self.tz)).date()
        return (now + timedelta(hours=self.offset_hours)).date()

    def date_field(self, data: BirthData, name: str, default: date) -> date:
        value = data.get(name)
        day = default if value is None else parse_datetime(name, str(value)).date()
        if day < self.local.date():
            raise InputError(f"{name} {day} is before the birth on {self.local.date()}")
        return day

    # ── birthdays ──
    def sun_return(self, age: int) -> float:
        """JD at which the Sun is back at its natal longitude for the ``age``-th time."""
        natal = body_longitude("Sun", self.jd)
        jd = self.jd + age * TROPICAL_YEAR
        for _ in range(6):
            jd += norm180(natal - body_longitude("Sun", jd)) * TROPICAL_YEAR / 360
        return jd

    @property
    def born_on_leap_day(self) -> bool:
        return (self.local.month, self.local.day) == (2, 29)

    def birthday(self, age: int) -> date:
        """The day on which ``age`` is reached.

        In a year without 29 February it is the day of the Sun's return, 28 February or 1 March.
        """
        year = self.local.year + age
        if year > 9999:
            raise InputError(f"dates after the year 9999 are not supported (age {age})")
        if self.born_on_leap_day and not isleap(year):
            returned = jd_to_datetime(self.sun_return(age)) + timedelta(hours=self.offset_hours)
            return date(year, 2, 28) if returned.date() <= date(year, 2, 28) else date(year, 3, 1)
        return date(year, self.local.month, self.local.day)

    def age_on(self, day: date) -> int:
        age = day.year - self.local.year
        return age if day >= self.birthday(age) else age - 1

    # ── how much the birth time matters ──
    def nearest_change(self, at: Callable[[float], T]) -> list[tuple[int, T]]:
        """How many minutes earlier (negative) and later the birth would have to be for ``at`` to change.

        Looks an hour either way; each entry is ``(minutes, the other result)``.
        """
        here = at(self.jd)
        found = []
        for direction in (-1, 1):
            for minutes in range(1, _SEARCHED_MINUTES + 1):
                other = at(self.jd + direction * minutes / 1440)
                if other != here:
                    found.append((direction * minutes, other))
                    break
        return found


def close(changes: list[tuple[int, T]]) -> list[tuple[int, T]]:
    """Those of ``changes`` that a slightly wrong birth time would bring about."""
    return [c for c in changes if abs(c[0]) <= CLOSE_MINUTES]


def margin(changes: list[tuple[int, Any]]) -> dict[str, Any]:
    """The part of the output that says how far the birth time can be off without changing the result."""
    minutes = {m > 0: abs(m) for m, _ in changes}
    return {
        "minutes_earlier": minutes.get(False),
        "minutes_later": minutes.get(True),
        "note": (
            "the result changes if the birth was this many minutes earlier or later; "
            f"null: no change within {_SEARCHED_MINUTES} minutes"
        ),
    }


def shifted(minutes: int) -> str:
    return f"{abs(minutes)} minute{'s' if abs(minutes) != 1 else ''} {'earlier' if minutes < 0 else 'later'}"


def natal_place(native: Native, planet: str) -> dict[str, Any]:
    """Sign, degree, house and condition of one planet at birth, as far as the birth data allow."""
    lons, speeds, _ = body_longitudes(native.jd)
    out = place(lons[planet])
    if not native.time_known and planet == "Moon":
        return {"unknown": "the Moon's position needs the birth time"}
    if native.time_known and native.has_place:
        out["house"] = (sign_index(lons[planet]) - sign_index(native.angles(native.jd)[0])) % 12 + 1
    if planet not in NODES:
        out["retrograde"] = speeds[planet] < 0
        out["dignity"] = dignity_western(planet, out["sign"])
    return out
