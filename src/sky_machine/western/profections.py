"""Annual profections: one sign for each year of life, and the ruler of that sign as lord of the year.

Sources and choices are in ```references/western-timing.md```.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from ..angles import norm360
from ..ephemeris import body_longitude, body_longitudes, is_day_chart, jd_to_datetime
from ..inputs import BirthData, InputError
from ..planets import TEN_PLANETS, dignity_western
from ..zodiac import SIGNS
from .data import HOUSE_MEANINGS
from .native import RULERS, Native, choice, close, margin, place, shifted, sign_index

FIELDS = ("target_date", "profection_from", "profection_houses")
_STARTS = ("ascendant", "sun", "moon", "fortune", "midheaven")
_BASIS = {
    "whole_sign": "each year has one whole sign, whatever the degree of the starting point",
    "equal": "each year has the 30 degrees that begin at the degree of the starting point",
}


def _start(native: Native, jd: float, start: str) -> float:
    if start in ("sun", "moon"):
        return body_longitude(start.capitalize(), jd)
    asc, mc = native.angles(jd)
    if start == "midheaven":
        return mc
    if start == "ascendant":
        return asc
    sun, moon = body_longitude("Sun", jd), body_longitude("Moon", jd)
    return norm360(asc + moon - sun if is_day_chart(sun, asc) else asc + sun - moon)


def _check_start(native: Native, start: str) -> None:
    if start not in ("sun", "moon"):
        native.need_horizon(
            f"The profection from the {start}",
            "every year is counted from the sign that point is in, and it passes through all twelve signs "
            'in a day. "profection_from": "sun" works without the time, but it is another way of counting',
        )
        return
    first, last = (sign_index(_start(native, jd, start)) for jd in native.span)
    if first != last:
        raise InputError(
            f"The profection from the {start} cannot be calculated without the birth time: the {start} went "
            f"from {SIGNS[first]} into {SIGNS[last]} on that day"
        )


class _Profection:
    def __init__(self, native: Native, start: str, houses: str) -> None:
        self.native, self.houses = native, houses
        self.lon = _start(native, native.jd, start)
        self.lons, self.speeds, _ = body_longitudes(native.jd)
        self.asc_sign = (
            sign_index(native.angles(native.jd)[0]) if native.time_known and native.has_place else None
        )

    def _lord(self, sign: str) -> dict[str, Any]:
        name = RULERS[sign]
        at = place(self.lons[name])
        out: dict[str, Any] = {"planet": name, "natal": at}
        if self.asc_sign is not None:
            out["natal"]["house"] = (sign_index(self.lons[name]) - self.asc_sign) % 12 + 1
        at["retrograde"] = self.speeds[name] < 0
        at["dignity"] = dignity_western(name, at["sign"])
        return out

    def _activated(self, steps: int) -> list[str]:
        low = self.lon if self.houses == "equal" else self.lon // 30 * 30
        # without a birth time the Moon's sign is not certain
        names = TEN_PLANETS if self.native.time_known else [p for p in TEN_PLANETS if p != "Moon"]
        return [p for p in names if norm360(self.lons[p] - low - 30 * steps) < 30]

    def year(self, age: int) -> dict[str, Any]:
        sign = SIGNS[(sign_index(self.lon) + age) % 12]
        out: dict[str, Any] = {
            "age": age,
            "start": self.native.birthday(age).isoformat(),
            "end": self.native.birthday(age + 1).isoformat(),
            "house": age % 12 + 1,
            "sign": sign,
        }
        if self.houses == "equal":
            out["from"] = place(self.lon + 30 * age)
        return {
            **out,
            "topics": HOUSE_MEANINGS[age % 12 + 1],
            "lord_of_the_year": self._lord(sign),
            "natal_planets_there": self._activated(age),
        }

    def months(self, age: int) -> list[dict[str, Any]]:
        first, last = self.native.birthday(age), self.native.birthday(age + 1)
        cuts = [first + timedelta(days=(last - first).days * i // 12) for i in range(13)]
        rows = []
        for i in range(12):
            sign = SIGNS[(sign_index(self.lon) + age + i) % 12]
            rows.append(
                {
                    "start": cuts[i].isoformat(),
                    "end": cuts[i + 1].isoformat(),
                    "house": (age + i) % 12 + 1,
                    "sign": sign,
                    "lord": RULERS[sign],
                }
            )
        return rows


def _brief(year: dict[str, Any]) -> dict[str, Any]:
    return {
        **{k: year[k] for k in ("age", "start", "end", "house", "sign")},
        "lord": year["lord_of_the_year"]["planet"],
    }


def profections(data: BirthData) -> dict[str, Any]:
    """The profection of the year of life in which ``target_date`` (default today) falls."""
    native = Native.from_data(data)
    start = choice(data, "profection_from", _STARTS)
    houses = choice(data, "profection_houses", ("whole_sign", "equal"))
    _check_start(native, start)
    day: date = native.date_field(data, "target_date", native.today())
    age = native.age_on(day)
    p = _Profection(native, start, houses)
    months = p.months(age)
    sun_back = jd_to_datetime(native.sun_return(age))

    out: dict[str, Any] = {
        "rules": {
            "counted_from": start,
            "houses": houses,
            "basis": _BASIS[houses],
            "house_numbers": f"counted from the {start}, which is in house 1 at age 0",
            "year_changes": "on the birthday"
            + (
                "; without a 29 February, on the day the Sun returns (28 February or 1 March)"
                if native.born_on_leap_day
                else ""
            ),
            "months": "the year in 12 equal parts, the first in the sign of the year",
            "rulers": "the seven traditional planets",
        },
        "counted_from": place(p.lon),
        "target_date": day.isoformat(),
        "year": {**p.year(age), "sun_returns_utc": sun_back.strftime("%Y-%m-%d %H:%M")},
        "month": next(m for m in months if m["start"] <= day.isoformat() < m["end"]),
        "months": months,
        "nearby_years": [_brief(p.year(a)) for a in range(max(0, age - 1), age + 4)],
    }
    warnings = []
    if native.time_known:
        changes = native.nearest_change(lambda jd: sign_index(_start(native, jd, start)))
        out["birth_time_margin"] = margin(changes)
        near = close(changes)
        if near:
            out["if_birth_time_is_off"] = [
                {
                    "birth": shifted(minutes),
                    "counted_from": SIGNS[sign],
                    "sign": SIGNS[(sign + age) % 12],
                    "lord": RULERS[SIGNS[(sign + age) % 12]],
                }
                for minutes, sign in near
            ]
            warnings.append(
                f"the {start} is close to the edge of a sign: with the birth {shifted(near[0][0])}, "
                "every year would have another sign and lord. Ask how exact the birth time is, and give both "
                "results"
            )
    else:
        warnings.append(
            f"without a birth time the count starts from the {start}, not from the ascendant as usual: house "
            f"1 is the sign of the {start}, and the result differs from the usual one"
        )
    out["warnings"] = warnings
    out["note"] = (
        "The sign shows which part of life is in the foreground this year, and the condition of its lord in "
        "the birth chart how it goes. Transits to and from the lord matter more in its year. It gives a "
        "theme, not an event."
    )
    return out
