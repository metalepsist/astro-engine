"""The modes that need no birth data: date search, eclipses and retrogrades."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import date, timedelta
from functools import cache
from typing import Any

from .. import clock
from ..angles import norm180, norm360
from ..ephemeris import jd_to_datetime, julian_day
from ..inputs import InputError, parse_datetime
from ..western.data import ASPECTS
from ..zodiac import SIGNS
from .eclipses import eclipses
from .positions import BODIES, FIRST_YEAR, LAST_YEAR, longitude, tt_to_ut, ut_to_tt
from .search import SLOW_STEP, STEPS, Period, Track, lowest, overlap

PLANETS = tuple(b for b in BODIES if b not in ("Sun", "Moon"))
#: Longest search in years, by the fastest body in it; keeps the slowest searches near twenty seconds.
MAX_YEARS = {"Moon": 20, "Mercury": 100, "Venus": 100, "Sun": 100, "Mars": 100}
MAX_YEARS_SLOW = 300  # Jupiter to Pluto
MAX_ECLIPSE_YEARS = 100
MAX_RESULTS = 200
MAX_CONDITIONS = 6
MAX_ORB = 10.0
DEFAULT_ORB = 1.0

RELIABLE_YEARS = f"{FIRST_YEAR}-{LAST_YEAR}"
#: Measured, see tests/test_sky.py.
PRECISION_NOTE = (
    "times are UTC. Against JPL Horizons, positions are within 10 arcseconds for the Moon and 6 for the "
    "rest; event times within 2 minutes for the Moon to Mars, 20 for Jupiter and Saturn, and for Uranus, "
    "Neptune and Pluto an hour (2.5 hours before 1700), or longer where a slow planet almost stands still. "
    "Eclipses are within half a minute of NASA's list. The rotation of the Earth cannot be predicted, so "
    "clock times can shift by a minute or two by 2100 and by several minutes by 2200"
)


def _text(name: str, value: Any, allowed: tuple[str, ...] | list[str]) -> str:
    """``value`` in the spelling of ``allowed``, whatever its case."""
    for option in allowed:
        if str(value).strip().lower() == option.lower():
            return option
    raise InputError(f"{name} must be one of {', '.join(allowed)}; got {value!r}")


def _date(data: dict[str, Any], name: str, default: date | None) -> date:
    value = data.get(name)
    if value is None:
        if default is None:
            raise InputError(f"{name} is required, written as YYYY-MM-DD")
        return default
    day = parse_datetime(name, str(value)).date()
    if not FIRST_YEAR <= day.year <= LAST_YEAR:
        raise InputError(f"{name} must be in the years {FIRST_YEAR} to {LAST_YEAR}, got {day}")
    return day


class _Range:
    """The searched days, from the first moment of ``start_date`` to the last of ``end_date`` (UTC)."""

    def __init__(self, data: dict[str, Any], *, defaults: bool) -> None:
        first = _date(data, "start_date", clock.now().date() if defaults else None)
        last = _date(data, "end_date", first + timedelta(days=365) if defaults else None)
        if last < first:
            raise InputError(f"end_date {last} is before start_date {first}")
        self.days = (last - first).days + 1
        self.start, self.end = (
            ut_to_tt(julian_day(parse_datetime("date", d.isoformat())) + extra)
            for d, extra in ((first, 0), (last, 1))
        )
        self.shown = {"start_date": first.isoformat(), "end_date": last.isoformat()}

    def limit_bodies(self, bodies: Iterable[str]) -> None:
        fastest = min(bodies, key=lambda b: MAX_YEARS.get(b, MAX_YEARS_SLOW))
        self.limit(MAX_YEARS.get(fastest, MAX_YEARS_SLOW), fastest)

    def limit(self, years: int, what: str) -> None:
        if self.days > years * 365.25 + 1:
            raise InputError(
                f"the period is {self.days / 365.25:.1f} years long, and the limit for {what} is "
                f"{years} years; shorten it or search in parts"
            )


def _count(rows: int, hint: str) -> None:
    if rows > MAX_RESULTS:
        raise InputError(f"more than {MAX_RESULTS} results ({rows}); {hint}")


def _utc(tt: float) -> str:
    return (jd_to_datetime(tt_to_ut(tt)) + timedelta(seconds=30)).strftime("%Y-%m-%d %H:%M")


def _place(lon: float) -> dict[str, Any]:
    lon = norm360(lon)
    # cut off, not rounded: 29.999° is still in its sign
    return {"sign": SIGNS[int(lon // 30)], "deg": int(lon % 30 * 100) / 100}


class _Condition:
    """One entry of ``conditions``: an aspect of two bodies, or a body in a sign."""

    def __init__(self, spec: Any, where: str, alone: bool) -> None:
        if not isinstance(spec, dict):
            raise InputError(f"{where} must be an object")
        unknown = sorted(set(spec) - {"planets", "planet", "aspect", "orb", "sign"})
        if unknown:
            raise InputError(f"{where} has unknown fields: {', '.join(unknown)}")
        self.is_aspect = spec.get("planets") is not None
        self.sign: str | None = None
        if self.is_aspect:
            pair = spec["planets"]
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise InputError(f"{where}.planets must name two bodies")
            self.bodies = [_text(f"{where}.planets", p, BODIES) for p in pair]
            if self.bodies[0] == self.bodies[1]:
                raise InputError(f"{where}.planets names {self.bodies[0]} twice")
            if spec.get("sign") is not None or spec.get("planet") is not None:
                raise InputError(f"{where} mixes an aspect with a sign; use two conditions")
            self.aspect, self.angle = _aspect(spec.get("aspect"), f"{where}.aspect")
            self.orb = _number(DEFAULT_ORB if spec.get("orb") is None else spec["orb"], f"{where}.orb")
            if not 0 < self.orb <= MAX_ORB:
                raise InputError(
                    f"{where}.orb must be above 0 and at most {MAX_ORB:g} degrees, got {self.orb:g}"
                )
        else:
            if spec.get("planet") is None:
                raise InputError(f"{where} needs planets (two, with an aspect) or planet (one, with a sign)")
            if spec.get("aspect") is not None or spec.get("orb") is not None:
                raise InputError(f"{where}: an aspect needs planets, a list of two")
            self.bodies = [_text(f"{where}.planet", spec["planet"], BODIES)]
            if spec.get("sign") is not None:
                self.sign = _text(f"{where}.sign", spec["sign"], SIGNS)
            elif not alone:
                raise InputError(f"{where}.sign is required when there are several conditions")

    def follow(self, at: Callable[[str, float], float], span: _Range, step: float) -> None:
        """Compute ``periods`` (and for an aspect ``exact``)."""
        self.at = at
        if not self.is_aspect:
            body = self.bodies[0]
            self.track = Track(lambda t: at(body, t), span.start, span.end, step)
            if self.sign:
                low = 30.0 * SIGNS.index(self.sign)
                self.periods = self.track.within([(low, low + 30)])
            else:
                cuts = [span.start, *self.track.crossings(0, 30), span.end]
                self.periods = [(a, b) for a, b in zip(cuts, cuts[1:], strict=False) if b > a]
            return
        one, two = self.bodies
        self.track = Track(lambda t: at(one, t) - at(two, t), span.start, span.end, step)
        sides = {self.angle, norm360(-self.angle)}
        self.exact = sorted(t for side in sides for t in self.track.crossings(side))
        self.periods = self.track.within([(side - self.orb, side + self.orb) for side in sides])

    def off(self, t: float) -> float:
        """Degrees between the present and the exact aspect."""
        return abs(abs(norm180(self.track.at(t))) - self.angle)

    def closest(self, period: Period) -> float:
        a, b = period
        times = [t for t in self.exact if a <= t <= b] or [
            a,
            b,
            *(t for t, _, _ in self.track.turns if a < t < b),
        ]
        return min(times, key=self.off)

    def positions(self, t: float) -> dict[str, Any]:
        return {
            b: {
                **_place(self.at(b, t)),
                "retrograde": norm180(self.at(b, t + 0.05) - self.at(b, t - 0.05)) < 0,
            }
            for b in self.bodies
        }


def _number(value: Any, name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise InputError(f"{name} must be a number, got {value!r}") from None


def _aspect(value: Any, name: str) -> tuple[str, float]:
    if value is None:
        raise InputError(f"{name} is required: {', '.join(ASPECTS)}, or an angle from 0 to 180")
    if isinstance(value, str) and value.strip().lower() in ASPECTS:
        key = value.strip().lower()
        return key, float(ASPECTS[key][0])
    try:
        angle = float(value)
    except (TypeError, ValueError):
        angle = -1.0
    if not 0 <= angle <= 180:
        raise InputError(
            f"{name} must be one of {', '.join(ASPECTS)}, or an angle from 0 to 180; got {value!r}"
        )
    names = [k for k, v in ASPECTS.items() if v[0] == angle]
    return (names[0] if names else f"{angle:g}°"), angle


def _period(period: Period, span: _Range) -> dict[str, Any]:
    a, b = period
    out: dict[str, Any] = {"start_utc": _utc(a), "end_utc": _utc(b), "days": round(b - a, 1)}
    if a <= span.start:
        out["began_earlier"] = True
    if b >= span.end:
        out["continues"] = True
    return out


def _aspect_result(c: _Condition, span: _Range) -> dict[str, Any]:
    periods = []
    for p in c.periods:
        t = c.closest(p)
        periods.append({**_period(p, span), "closest": {"utc": _utc(t), "orb": round(c.off(t), 2)}})
    t = c.closest((span.start, span.end))
    return {
        "planets": c.bodies,
        "aspect": c.aspect,
        "angle": c.angle,
        "orb": c.orb,
        "exact": [{"utc": _utc(t), "positions": c.positions(t)} for t in c.exact],
        "within_orb": periods,
        "closest": {"utc": _utc(t), "orb": round(c.off(t), 2), "positions": c.positions(t)},
    }


def _sign_result(c: _Condition, span: _Range) -> dict[str, Any]:
    stays = []
    for a, b in c.periods:
        stay = {"sign": _place(c.track.at((a + b) / 2))["sign"], **_period((a, b), span)}
        if "began_earlier" not in stay:
            stay["enters"] = "direct" if c.track.speed(a) > 0 else "retrograde"
        if "continues" not in stay:
            stay["leaves"] = "direct" if c.track.speed(b) > 0 else "retrograde"
        stays.append(stay)
    return {
        "planet": c.bodies[0],
        "sign": c.sign,
        "stays": stays,
        "total_days": round(sum(b - a for a, b in c.periods), 1),
    }


def _together(conditions: list[_Condition], span: _Range, step: float) -> list[dict[str, Any]]:
    common = conditions[0].periods
    for c in conditions[1:]:
        common = overlap(common, c.periods)
    aspects = [c for c in conditions if c.is_aspect]
    _count(len(common), "shorten the period or use a smaller orb")
    out = []
    for period in common:
        row = _period(period, span)
        if aspects:
            t = lowest(lambda t: max(c.off(t) for c in aspects), *period, step)
            row["tightest"] = {
                "utc": _utc(t),
                "orbs": [
                    {"planets": c.bodies, "aspect": c.aspect, "orb": round(c.off(t), 2)} for c in aspects
                ],
            }
        out.append(row)
    return out


def date_search(data: dict[str, Any]) -> dict[str, Any]:
    """When the ``conditions`` hold between ``start_date`` and ``end_date``: each alone, and all together.

    A condition is ``{"planets": [a, b], "aspect": name or angle, "orb": degrees}`` or
    ``{"planet": a, "sign": name}``. A single condition may leave the sign out, for every sign in turn.
    """
    specs = data.get("conditions")
    if not isinstance(specs, (list, tuple)) or not specs:
        raise InputError(
            'conditions is required: a list such as [{"planets": ["Uranus", "Pluto"], "aspect": "trine", '
            '"orb": 1}, {"planet": "Pluto", "sign": "Aquarius"}]'
        )
    if len(specs) > MAX_CONDITIONS:
        raise InputError(f"at most {MAX_CONDITIONS} conditions are allowed, got {len(specs)}")
    conditions = [_Condition(s, f"conditions[{i}]", len(specs) == 1) for i, s in enumerate(specs)]
    span = _Range(data, defaults=False)
    bodies = {b for c in conditions for b in c.bodies}
    span.limit_bodies(bodies)
    step = min(STEPS.get(b, SLOW_STEP) for b in bodies)
    at = cache(longitude)
    results = []
    for c in conditions:
        c.follow(at, span, step)
        _count(
            len(c.periods) + (len(c.exact) if c.is_aspect else 0), "shorten the period or use a smaller orb"
        )
        results.append(_aspect_result(c, span) if c.is_aspect else _sign_result(c, span))
    out: dict[str, Any] = {"range": span.shown, "conditions": results}
    if len(conditions) > 1:
        out["all_conditions"] = _together(conditions, span, step)
    return out


_ECLIPSE_NOTE = (
    "For the Earth as a whole: whether an eclipse can be seen from a given place is not computed. "
    "Solar magnitude: share of the Sun's diameter covered where the eclipse is greatest, or, "
    "if the central line crosses the Earth, the Moon's diameter divided by the Sun's. Lunar magnitude: share "
    "of the Moon's diameter in the umbra, below 0 if it stays outside"
)


def eclipse_list(data: dict[str, Any]) -> dict[str, Any]:
    """Solar and lunar eclipses from ``start_date`` (default today) to ``end_date`` (default a year later)."""
    kind = _text("kind", data.get("kind") or "all", ("all", "solar", "lunar"))
    span = _Range(data, defaults=True)
    span.limit(MAX_ECLIPSE_YEARS, "eclipses")
    rows = []
    for e in eclipses(span.start, span.end, ("solar", "lunar") if kind == "all" else (kind,)):
        row = {
            "kind": e.kind,
            "type": e.type,
            "greatest_utc": _utc(e.tt),
            "sun": _place(e.sun),
            "moon": _place(e.moon),
            "saros": e.saros,
            "gamma": round(e.gamma, 3),
            "magnitude": round(e.magnitude, 3),
        }
        if e.penumbral_magnitude is not None:
            row["penumbral_magnitude"] = round(e.penumbral_magnitude, 3)
        rows.append(row)
    _count(len(rows), 'shorten the period or ask for one "kind"')
    return {"range": span.shown, "kind": kind, "count": len(rows), "eclipses": rows, "note": _ECLIPSE_NOTE}


#: Days that a whole cycle, shadows included, can reach beyond the searched period.
_CYCLE_DAYS = 450


def _cycles(planet: str, span: _Range) -> list[dict[str, Any]]:
    track = Track(
        lambda t: longitude(planet, t),
        span.start - _CYCLE_DAYS,
        span.end + _CYCLE_DAYS,
        STEPS.get(planet, SLOW_STEP),
    )
    rows = []
    turns = [(track.start, 0.0, False), *track.turns, (track.end, 0.0, False)]
    for i in range(1, len(turns) - 2):
        t_retro, lon_retro, turns_back = turns[i]
        t_direct, lon_direct, _ = turns[i + 1]
        if not turns_back:
            continue
        before = track.crossings(lon_direct, between=(turns[i - 1][0], t_retro))
        after = track.crossings(lon_retro, between=(t_direct, turns[i + 2][0]))
        if not before or not after or after[0] < span.start or before[-1] > span.end:
            continue
        rows.append(
            {
                "planet": planet,
                "shadow_start": {"utc": _utc(before[-1]), **_place(lon_direct)},
                "retrograde_start": {"utc": _utc(t_retro), **_place(lon_retro)},
                "retrograde_end": {"utc": _utc(t_direct), **_place(lon_direct)},
                "shadow_end": {"utc": _utc(after[0]), **_place(lon_retro)},
                "retrograde_days": round(t_direct - t_retro, 1),
            }
        )
    return rows


def retrograde_table(data: dict[str, Any]) -> dict[str, Any]:
    """Retrogrades whose shadow touches ``start_date`` (default today) to ``end_date`` (default a year later).

    The shadow starts when the planet first passes the degree where it will turn direct, and ends when it
    is back at the degree where it turned retrograde.
    """
    chosen = data.get("planet")
    planets = PLANETS if chosen is None else (_text("planet", chosen, PLANETS),)
    span = _Range(data, defaults=True)
    span.limit_bodies(planets)
    # every planet turns retrograde at least once in 26 months, Mercury three times a year
    per_year = {"Mercury": 3.15, "Venus": 0.63, "Mars": 0.47}
    expected = int(sum(per_year.get(p, 0.96) for p in planets) * span.days / 365.25)
    hint = "shorten the period" if chosen else "shorten the period or ask for one planet"
    _count(expected, hint)
    rows = [row for planet in planets for row in _cycles(planet, span)]
    _count(len(rows), hint)
    rows.sort(key=lambda r: r["retrograde_start"]["utc"])
    return {"range": span.shown, "count": len(rows), "retrogrades": rows}
