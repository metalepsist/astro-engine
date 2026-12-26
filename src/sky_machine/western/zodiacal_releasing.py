"""Zodiacal releasing: chapters of life counted through the signs from the Lots of Fortune and Spirit.

Sources and choices are in ``references/western-timing.md``.
"""

from __future__ import annotations

from datetime import date, timedelta
from fractions import Fraction
from typing import Any, NamedTuple

from ..angles import norm360
from ..ephemeris import body_longitude, body_longitudes, is_day_chart, jd_to_datetime
from ..inputs import BirthData, InputError
from ..planets import TEN_PLANETS
from ..zodiac import SIGNS
from .native import RULERS, Native, choice, close, margin, natal_place, place, shifted, sign_index

FIELDS = (
    *("target_date", "releasing_from", "releasing_year", "releasing_capricorn", "releasing_loosing"),
    "releasing_same_sign",
)
#: Years of each sign: the minor years of its ruler, with 27 for Capricorn (Valens IV 6).
YEARS = dict(zip(SIGNS, (15, 8, 20, 25, 19, 20, 8, 15, 12, 27, 30, 12), strict=True))
_LIVED = 100
_TOPICS = {
    "fortune": "body, health, livelihood and what happens to the person",
    "spirit": "work, career and what the person sets out to do",
}
_ANGLES = {0: 1, 9: 10, 6: 7, 3: 4}


class Step(NamedTuple):
    """``length`` is in twelfths of the period above it, or in years for the first level."""

    sign: int
    start: Fraction
    length: Fraction
    loosed: bool


def release(first: int, total: Fraction, years: dict[str, int], loosing: bool = True) -> list[Step]:
    """Share ``total`` out among the signs from ``first`` on; the last one gets what is left.

    When all twelve signs have had their turn, the count goes on from the sign opposite the first.
    """
    steps: list[Step] = []
    at = Fraction(0)
    while at < total:
        i = len(steps)
        jumped = loosing and i >= 12
        sign = (first + i + (6 if jumped else 0)) % 12
        length = min(Fraction(years[SIGNS[sign]]), total - at)
        steps.append(Step(sign, at, length, jumped and i == 12))
        at += length
    return steps


def _lots(native: Native, jd: float) -> dict[str, float]:
    asc = native.angles(jd)[0]
    sun, moon = body_longitude("Sun", jd), body_longitude("Moon", jd)
    arc = moon - sun if is_day_chart(sun, asc) else sun - moon
    return {"fortune": norm360(asc + arc), "spirit": norm360(asc - arc)}


class _Releasing:
    """The periods from one lot. Times are JD; the texts count in days, so every level is a number of days."""

    def __init__(self, native: Native, first: int, fortune: int, options: dict[str, Any]) -> None:
        self.native, self.first, self.fortune = native, first, fortune
        self.years: dict[str, int] = options["years"]
        self.loosing: bool = options["loosing"]
        self.year_days: Fraction = options["year_days"]
        self.lons = body_longitudes(native.jd)[0]

    def _row(self, step: Step, start: float, unit: Fraction, level: int) -> dict[str, Any]:
        begin = start + float(step.start * unit)
        end = begin + float(step.length * unit)
        row: dict[str, Any] = {
            "sign": SIGNS[step.sign],
            "lord": RULERS[SIGNS[step.sign]],
            "start": self._day(begin),
            "end": self._day(end),
            "_jd": (begin, end),
            "_step": step,
        }
        angle = _ANGLES.get((step.sign - self.fortune) % 12)
        if angle:
            row["peak"] = f"sign {angle} from Fortune" + (", the strongest" if angle == 10 else "")
        if step.loosed and level > 1:
            row["loosing_of_the_bond"] = True
        return row

    def _day(self, jd: float) -> str:
        moment = jd_to_datetime(jd) + timedelta(hours=self.native.offset_hours)
        return moment.date().isoformat()

    def level1(self, until: float) -> list[dict[str, Any]]:
        years = Fraction(until - self.native.jd) / self.year_days
        rows: list[dict[str, Any]] = []
        at, i = Fraction(0), self.first
        while at <= max(years, Fraction(_LIVED)):
            length = Fraction(self.years[SIGNS[i % 12]])
            rows.append(self._row(Step(i % 12, at, length, False), self.native.jd, self.year_days, 1))
            at, i = at + length, i + 1
        return rows

    def below(self, row: dict[str, Any], level: int) -> list[dict[str, Any]]:
        """The next level down: a twelfth of every length."""
        unit = self.year_days / 12 ** (level - 1)
        steps = release(row["_step"].sign, row["_step"].length * 12, self.years, self.loosing)
        return [self._row(s, row["_jd"][0], unit, level) for s in steps]

    def at(self, jd: float) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
        """For each of three levels, the period that holds ``jd`` and all periods beside it."""
        out = []
        rows = self.level1(jd)
        for level in (2, 3, 4):
            now = next((r for r in rows if r["_jd"][0] <= jd < r["_jd"][1]), rows[-1])
            out.append((now, rows))
            if level < 4:
                rows = self.below(now, level)
        return out

    def detail(self, row: dict[str, Any]) -> dict[str, Any]:
        sign = SIGNS.index(row["sign"])
        return {
            **_public(row),
            "natal_lord": natal_place(self.native, row["lord"]),
            "natal_planets_there": [p for p in TEN_PLANETS if sign_index(self.lons[p]) == sign],
        }


def _public(row: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in row.items() if not k.startswith("_")}


def _options(data: BirthData) -> dict[str, Any]:
    year = choice(data, "releasing_year", ("360", "365.25"))
    capricorn = choice(data, "releasing_capricorn", ("27", "30"))
    return {
        "year": year,
        "year_days": Fraction(year),
        "years": {**YEARS, "Capricorn": int(capricorn)},
        "loosing": choice(data, "releasing_loosing", ("opposite", "none")) == "opposite",
        "same_sign": choice(data, "releasing_same_sign", ("next_sign", "keep")),
    }


def _firsts(signs: tuple[int, int], options: dict[str, Any]) -> dict[str, int]:
    fortune, spirit = signs
    moved = fortune == spirit and options["same_sign"] == "next_sign"
    return {"fortune": fortune, "spirit": (spirit + 1) % 12 if moved else spirit}


def _one(r: _Releasing, jd: float) -> dict[str, Any]:
    (one, ones), (two, twos), (three, _) = r.at(jd)
    after = [t for t in twos if t["_jd"][0] > jd]
    following = ones[ones.index(one) + 1] if ones.index(one) + 1 < len(ones) else None
    out: dict[str, Any] = {
        "counted_from": SIGNS[r.first],
        "current": {"level_1": r.detail(one), "level_2": r.detail(two), "level_3": _public(three)},
        "next_level_1": _public(following) if following else None,
        "next_peak_level_2": next((_public(t) for t in after if "peak" in t), None),
        "next_loosing_of_the_bond": next((_public(t) for t in after if "loosing_of_the_bond" in t), None),
        "level_1": [_public(o) for o in ones],
        "level_2": [_public(t) for t in twos],
    }
    return out


def zodiacal_releasing(data: BirthData) -> dict[str, Any]:
    """The periods from both lots, with those in which ``target_date`` (default today) falls."""
    native = Native.from_data(data)
    native.need_horizon(
        "Zodiacal releasing",
        "all periods are counted from the Lots of Fortune and Spirit, which pass through all signs in a day",
    )
    wanted = choice(data, "releasing_from", ("both", "spirit", "fortune"))
    options = _options(data)
    day: date = native.date_field(data, "target_date", native.today())
    if native.age_on(day) > 150:
        raise InputError("target_date must be within 150 years of the birth")
    # the middle of the day where the person was born, but never before the birth itself
    noon = native.jd + (day - native.local.date()).days
    noon += (12 - native.local.hour - native.local.minute / 60) / 24
    jd = max(noon, native.jd)

    def signs(at: float) -> tuple[int, int]:
        lots = _lots(native, at)
        return sign_index(lots["fortune"]), sign_index(lots["spirit"])

    lots, here = _lots(native, native.jd), signs(native.jd)
    firsts = _firsts(here, options)
    names = ("fortune", "spirit") if wanted == "both" else (wanted,)
    is_day = is_day_chart(body_longitude("Sun", native.jd), native.angles(native.jd)[0])
    out: dict[str, Any] = {
        "rules": {
            "lots": "day birth: Fortune = Ascendant + Moon - Sun, Spirit = Ascendant + Sun - Moon"
            if is_day
            else "night birth: Fortune = Ascendant + Sun - Moon, Spirit = Ascendant + Moon - Sun",
            "years_of_the_signs": options["years"],
            "days_in_a_year": float(options["year_days"]),
            "loosing_of_the_bond": "after twelve signs the sub-periods go on from the sign opposite the first"
            if options["loosing"]
            else "not used: after twelve signs the sub-periods start again from the first",
            "both_lots_in_one_sign": "Spirit is counted from the next sign"
            if options["same_sign"] == "next_sign"
            else "both are counted from that sign",
            "peaks": "signs 1, 4, 7 and 10 from the Lot of Fortune, for both lots",
        },
        "target_date": day.isoformat(),
        "lots": {name: place(lots[name]) for name in ("fortune", "spirit")},
    }
    for name in names:
        r = _Releasing(native, firsts[name], here[0], options)
        out[f"from_{name}"] = {"about": _TOPICS[name], **_one(r, jd)}

    warnings = []
    if here[0] == here[1]:
        warnings.append(
            f"both lots are in {SIGNS[here[0]]}"
            + (
                f", so Spirit is counted from the next sign, {SIGNS[firsts['spirit']]}, as Valens does; "
                '"releasing_same_sign": "keep" counts it from the same sign'
                if options["same_sign"] == "next_sign"
                else ", and with releasing_same_sign keep both give the same periods"
            )
        )
    changes = native.nearest_change(signs)
    out["birth_time_margin"] = margin(changes)
    near = close(changes)
    if near:
        out["if_birth_time_is_off"] = []
        for minutes, other in near:
            first = _firsts(other, options)
            row: dict[str, Any] = {"birth": shifted(minutes)}
            for name in names:
                periods = _Releasing(native, first[name], other[0], options).at(jd)
                row[f"from_{name}"] = {
                    "counted_from": SIGNS[first[name]],
                    "current_signs": [now["sign"] for now, _ in periods[:2]],
                }
            out["if_birth_time_is_off"].append(row)
        warnings.append(
            f"a lot is close to the edge of a sign: with the birth {shifted(near[0][0])}, the periods would "
            "be counted from another sign and all dates would change. Ask how exact the birth time is, and "
            "do not build on these periods if it is rounded"
        )
    out["warnings"] = warnings
    out["note"] = (
        "Level 1 is a chapter of years, level 2 a stretch of months, level 3 of weeks. A peak is a time "
        "that is busier and matters more, not a good time: whether it is pleasant depends on the planets in "
        "and around the sign. A loosing of the bond is a change of direction."
    )
    return out
