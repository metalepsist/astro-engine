"""Solar arc directions: every point of the chart moved forward by the arc of the progressed Sun.

Sources and choices are in ``references/western-timing.md``. Positions of the Sun, Moon and planets are those
of the sky event modes, not of the charts: 0.1° in a chart is five weeks here.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta
from functools import cache, partial
from typing import Any

from ..angles import norm180, norm360
from ..ephemeris import body_longitude, jd_to_datetime, julian_day
from ..inputs import BirthData, InputError
from ..sky.positions import BODIES, FIRST_YEAR, LAST_YEAR, longitude, ut_to_tt
from .native import TROPICAL_YEAR, Native, choice, place

FIELDS = ("start_date", "end_date", "solar_arc_rate", "solar_arc_aspects")
_ASPECTS = {
    "hard": {0: "conjunction", 45: "semisquare", 90: "square", 135: "sesquiquadrate", 180: "opposition"},
    "major": {0: "conjunction", 60: "sextile", 90: "square", 120: "trine", 180: "opposition"},
}
ORB = 1.0
#: The Sun's mean motion in a day, 59'08.33".
NAIBOD = 0.98564736
_RATES = {
    "true": "the distance the Sun moved in as many days after birth as years have passed",
    "naibod": "the Sun's mean motion, 0°59'08\" for each year of life",
    "degree": "exactly 1° for each year of life",
}
MAX_AGE = 120
MAX_ROWS = 200
_DEFAULT_DAYS = 3 * 365


class _Arc:
    """The arc after a number of years, and the years needed for an arc."""

    def __init__(self, birth: float, rate: str) -> None:
        sun = cache(partial(longitude, "Sun"))
        born = ut_to_tt(birth)
        self.after: Callable[[float], float]
        if rate == "true":
            self.after = lambda years: norm180(sun(born + years) - sun(born)) % 360
        else:
            self.after = lambda years: years * (NAIBOD if rate == "naibod" else 1.0)

    def years(self, arc: float) -> float:
        years = arc / NAIBOD
        for _ in range(8):
            years = max(0.0, years + norm180(arc - self.after(years)) / NAIBOD)
        return years


def _points(native: Native, jd: float) -> dict[str, float]:
    tt = ut_to_tt(jd)
    out = {body: longitude(body, tt) for body in BODIES}
    out["North Node"] = body_longitude("North Node", jd)
    if native.time_known and native.has_place:
        out["Ascendant"], out["Midheaven"] = native.angles(jd)
    if not native.time_known:
        del out["Moon"]
    return out


def _left_out(native: Native) -> list[dict[str, str]]:
    if native.time_known and native.has_place:
        return []
    out = [
        {
            "point": "Ascendant and Midheaven",
            "why": "they move 1° in about 4 minutes, a year here, so they need the birth time and place",
        }
    ]
    if not native.time_known:
        out.append({"point": "Moon", "why": "it moves about 13° in a day, so its dates could be 6 years off"})
    return out


class _Contacts:
    def __init__(self, native: Native, arc: _Arc, aspects: dict[int, str]) -> None:
        self.native, self.arc = native, arc
        self.birth = jd_to_datetime(native.jd)
        self.now = _points(native, native.jd)
        # what the unknown part of the birth time does to the distance between two points
        step = 1 / 1440 if native.time_known else 0.5
        self.moved = {p: norm180(lon - self.now[p]) for p, lon in _points(native, native.jd + step).items()}
        self.targets = sorted(
            (norm360(self.now[natal] + side - self.now[directed]), directed, natal, angle)
            for directed in self.now
            for natal in self.now
            if directed != natal
            for angle in aspects
            for side in sorted({angle, -angle % 360})
        )
        self.names = aspects

    def moment(self, arc: float) -> datetime:
        return self.birth + timedelta(days=self.arc.years(arc) * TROPICAL_YEAR)

    def between(self, low: float, high: float) -> list[dict[str, Any]]:
        rows = []
        for arc, directed, natal, angle in self.targets:
            if not low <= arc <= high:
                continue
            row: dict[str, Any] = {
                "directed": directed,
                "aspect": self.names[angle],
                "natal": natal,
                "exact": self.moment(arc).date().isoformat(),
                "arc": round(arc, 2),
                "within_1_degree": {
                    "from": self.moment(max(0.0, arc - ORB)).date().isoformat(),
                    "to": self.moment(arc + ORB).date().isoformat(),
                },
            }
            days_per_degree = (self.moment(arc + ORB) - self.moment(arc)) / timedelta(days=ORB)
            days = abs(self.moved[natal] - self.moved[directed]) * days_per_degree
            if self.native.time_known:
                row["days_per_minute_of_birth_time"] = round(days, 1)
            else:
                row["uncertain_by_days"] = round(days)
            rows.append(row)
        return rows


def _range(native: Native, data: BirthData) -> tuple[date, date]:
    first = native.date_field(data, "start_date", native.today())
    last = native.date_field(data, "end_date", first + timedelta(days=_DEFAULT_DAYS))
    if last < first:
        raise InputError(f"end_date {last} is before start_date {first}")
    if last > native.birthday(MAX_AGE):
        raise InputError(f"solar arcs are calculated up to the age of {MAX_AGE}; end_date {last} is later")
    return first, last


def solar_arc(data: BirthData) -> dict[str, Any]:
    """Dates on which directed points are in exact aspect to natal ones, ``start_date`` to ``end_date``."""
    native = Native.from_data(data)
    if not FIRST_YEAR <= native.local.year <= LAST_YEAR - 1:
        raise InputError(f"solar arcs are calculated for births from {FIRST_YEAR} to {LAST_YEAR - 1}")
    rate = choice(data, "solar_arc_rate", ("true", "naibod", "degree"))
    aspects = choice(data, "solar_arc_aspects", ("hard", "major"))
    first, last = _range(native, data)
    arc = _Arc(native.jd, rate)
    contacts = _Contacts(native, arc, _ASPECTS[aspects])

    def arc_on(day: date) -> float:
        moment = julian_day(datetime(day.year, day.month, day.day)) - native.offset_hours / 24
        return arc.after(max(0.0, (moment - native.jd) / TROPICAL_YEAR))

    low, high = arc_on(first), arc_on(last + timedelta(days=1))
    found = contacts.between(low - 0.01, high + 0.01)
    rows = [r for r in found if first.isoformat() <= r["exact"] <= last.isoformat()]
    if len(rows) > MAX_ROWS:
        raise InputError(f"more than {MAX_ROWS} dates ({len(rows)}); shorten the period")
    around = [
        r
        for r in contacts.between(low - ORB, high + ORB)
        if r not in rows
        and r["within_1_degree"]["to"] >= first.isoformat()
        and r["within_1_degree"]["from"] <= last.isoformat()
    ]
    out: dict[str, Any] = {
        "rules": {
            "arc": rate,
            "arc_is": _RATES[rate],
            "aspects": list(_ASPECTS[aspects].values()),
            "orb": f"{ORB:g}° before and after, about a year each way",
            "direction": "forward only",
        },
        "range": {"start_date": first.isoformat(), "end_date": last.isoformat()},
        "arc_at_start": round(low, 2),
        "arc_at_end": round(arc_on(last), 2),
        "exact_in_range": rows,
        "within_1_degree_but_exact_outside_range": around,
        "directed_positions_at_start": {p: place(lon + low) for p, lon in contacts.now.items()},
    }
    if left_out := _left_out(native):
        out["left_out"] = left_out
    out["precision_note"] = (
        "dates are UTC. With an exact birth time they are good to a few days. The birth time matters more: "
        + (
            "days_per_minute_of_birth_time says how far a date moves for each minute the birth time is off"
            if native.time_known
            else "uncertain_by_days is how far a date can be off either way, as the birth time is unknown"
        )
        + ". Read a date as the middle of a period of months, not as a day on which something happens"
    )
    out["note"] = (
        "Any year has some contacts, so a contact by itself says little. Give weight to those with the "
        "Ascendant, the Midheaven, the Sun and the Moon, and to several in the same months."
    )
    return out
