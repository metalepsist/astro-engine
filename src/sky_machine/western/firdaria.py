"""Firdaria: 75 years of life shared out among the planets, in an order set by birth in the day or the night.

Sources and choices are in ``references/western-timing.md``.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from ..angles import atan2d, cosd, sind
from ..ephemeris import body_longitude, is_day_chart, obliquity, sidereal_time
from ..inputs import BirthData, InputError
from .native import NODES, Native, choice, close, margin, natal_place, shifted

FIELDS = ("target_date", "birth_sect", "firdaria_nodes")
YEARS = {
    **{"Sun": 10, "Venus": 8, "Mercury": 13, "Moon": 9, "Saturn": 11, "Jupiter": 12, "Mars": 7},
    **{"North Node": 3, "South Node": 2},
}
#: From the highest sphere down; every sequence runs in this order.
DESCENDING = ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon")
_NODE_RULES = {
    "end": "after the seven planets, by day and by night",
    "after_mars": "after Mars, which in a night birth is at the age of 39",
    "none": "left out, so that the cycle has 70 years",
}
#: The Sun's disc and the refraction of the air: closer to the horizon than this, day and night are arguable.
_TWILIGHT = 1.0


def _from(planet: str) -> list[str]:
    start = DESCENDING.index(planet)
    return [*DESCENDING[start:], *DESCENDING[:start]]


def sequence(sect: str, nodes: str = "end") -> list[str]:
    """The lords in order. The nodes change place only in a night birth, as Mars comes last by day."""
    lords = _from("Sun" if sect == "day" else "Moon")
    if nodes == "none":
        return lords
    at = lords.index("Mars") + 1 if nodes == "after_mars" else 7
    return [*lords[:at], *NODES, *lords[at:]]


def _is_day(native: Native, jd: float) -> bool:
    return is_day_chart(body_longitude("Sun", jd), native.angles(jd)[0])


def _altitude(native: Native) -> float:
    """Height of the Sun's centre above the horizon in degrees, without refraction."""
    assert native.lat is not None and native.lng is not None
    eps, sun = obliquity(native.jd - 2451543.5), body_longitude("Sun", native.jd)
    y = cosd(eps) * sind(sun)
    hour_angle = sidereal_time(native.jd) + native.lng - atan2d(y, cosd(sun))
    z = sind(eps) * sind(sun)
    across = (cosd(sun) ** 2 + y**2) ** 0.5
    height = sind(native.lat) * z + cosd(native.lat) * across * cosd(hour_angle)
    return atan2d(height, max(0.0, 1 - height**2) ** 0.5)


class _Table:
    """The periods of one cycle for one birth."""

    def __init__(self, native: Native, lords: list[str], day: date) -> None:
        total = sum(YEARS[p] for p in lords)
        age = native.age_on(day)
        self.cycle = age // total
        self.day = day
        self.rows: list[dict[str, Any]] = []
        at = self.cycle * total
        for lord in lords:
            until = at + YEARS[lord]
            self.rows.append(
                {
                    "lord": lord,
                    "years": YEARS[lord],
                    "from_age": at,
                    "to_age": until,
                    "start": native.birthday(at),
                    "end": native.birthday(until),
                }
            )
            at = until
        self.now = next(i for i, r in enumerate(self.rows) if r["start"] <= day < r["end"])

    def sub_periods(self, row: dict[str, Any]) -> list[dict[str, Any]]:
        if row["lord"] in NODES:
            return []
        days = (row["end"] - row["start"]).days
        cuts = [row["start"] + timedelta(days=days * i // 7) for i in range(8)]
        return [
            {"lord": lord, "start": cuts[i], "end": cuts[i + 1]} for i, lord in enumerate(_from(row["lord"]))
        ]

    def current_sub(self) -> dict[str, Any] | None:
        subs = self.sub_periods(self.rows[self.now])
        return next((s for s in subs if s["start"] <= self.day < s["end"]), None)

    def lords_now(self) -> str:
        sub = self.current_sub()
        lord = self.rows[self.now]["lord"]
        return f"{lord} / {sub['lord']}" if sub else str(lord)


def _dated(row: dict[str, Any]) -> dict[str, Any]:
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in row.items()}


def _sect(native: Native, data: BirthData) -> tuple[str, str]:
    given = data.get("birth_sect")
    if given is not None:
        return choice(data, "birth_sect", ("day", "night")), "given in birth_sect"
    if native.time_known and native.has_place:
        return "day" if _is_day(native, native.jd) else "night", "the Sun above or below the horizon at birth"
    missing = "birth time" if not native.time_known else "birthplace"
    raise InputError(
        f"Firdaria cannot be calculated without the {missing}: the order of the periods depends on whether "
        'the Sun was above the horizon. If the person knows that, pass "birth_sect": "day" (between sunrise '
        'and sunset) or "night"; the exact time is not needed. Noon is not used in its place'
    )


def firdaria(data: BirthData) -> dict[str, Any]:
    """The periods of the cycle in which ``target_date`` (default today) falls, and the sevenths."""
    native = Native.from_data(data)
    nodes = choice(data, "firdaria_nodes", ("end", "after_mars", "none"))
    sect, basis = _sect(native, data)
    day = native.date_field(data, "target_date", native.today())
    table = _Table(native, sequence(sect, nodes), day)
    row = table.rows[table.now]
    sub = table.current_sub()
    current: dict[str, Any] = {**_dated(row), "natal_lord": natal_place(native, row["lord"])}
    if sub:
        current["sub_period"] = {**_dated(sub), "natal_lord": natal_place(native, sub["lord"])}
        current["sub_periods"] = [_dated(s) for s in table.sub_periods(row)]
    else:
        current["sub_period"] = None
    following = table.rows[table.now + 1] if table.now + 1 < len(table.rows) else None

    out: dict[str, Any] = {
        "rules": {
            "sect": sect,
            "sect_from": basis,
            "nodes": nodes,
            "nodes_are": _NODE_RULES[nodes],
            "sub_periods": "seven equal parts, the first of the lord itself, then in descending order of "
            "the spheres; the nodes have none",
            "years": "counted from birthday to birthday",
        },
        "target_date": day.isoformat(),
        "current": current,
        "next": _dated(following) if following else "the cycle starts again from its first lord",
        "periods": [_dated(r) for r in table.rows],
    }
    if table.cycle:
        out["cycle"] = table.cycle + 1
    warnings = []
    if sect == "night" and nodes != "none":
        other = "after_mars" if nodes == "end" else "end"
        there = _Table(native, sequence(sect, other), day)
        out["other_node_rule"] = {"firdaria_nodes": other, "current_lords": there.lords_now()}
        if there.lords_now() != table.lords_now():
            warnings.append(
                "schools differ on the place of the nodes in a night birth, and here it matters: with "
                f'"firdaria_nodes": "{other}" the present lords are {there.lords_now()}'
            )
    if native.time_known and native.has_place:
        real = "day" if _is_day(native, native.jd) else "night"
        changes = native.nearest_change(lambda jd: _is_day(native, jd))
        out["birth_time_margin"] = margin(changes)
        near = close(changes)
        if near or abs(_altitude(native)) < _TWILIGHT:
            opposite = "night" if sect == "day" else "day"
            out["if_birth_time_is_off"] = {
                "birth_sect": opposite,
                "current_lords": _Table(native, sequence(opposite, nodes), day).lords_now(),
            }
            other_real = "night" if real == "day" else "day"
            when = f": with the birth {shifted(near[0][0])}, it was {other_real}" if near else ""
            warnings.append(
                f"the birth was close to sunrise or sunset{when}. All periods depend on this. Ask whether it "
                'was before or after, and pass "birth_sect" to settle it'
            )
        if sect != real:
            warnings.append(f"birth_sect says {sect}, but by the time and place given it was {real}")
    if not native.time_known:
        warnings.append("without a birth time, houses are not given; the dates themselves do not need it")
    out["warnings"] = warnings
    out["note"] = (
        "The lord of the period is the background of these years: read its place in the birth chart. "
        "Everyone born by day has the same table, and everyone born by night the other: the chart is what is "
        "personal."
    )
    return out
