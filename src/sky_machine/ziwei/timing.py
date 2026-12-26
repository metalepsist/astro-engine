"""Yearly chart (流年): the palaces counted from the year's branch, over the birth chart and the decade."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .. import clock
from ..inputs import InputError
from .calendar import lunar_to_solar, solar_to_lunar
from .chart import (
    Layout,
    ZiweiBirth,
    ZiweiRules,
    decades_of,
    open_questions,
    star_dict,
    transformed_stars,
    year_dict,
    year_stem_stars,
)
from .data import BRANCHES, PALACES, STEMS, ZIWEI_SYSTEM

_KST = timedelta(hours=9)


def current_lunar_year() -> int:
    """The lunar year now, by the date in Korea."""
    return solar_to_lunar((clock.now() + _KST).date()).year


def _new_year(year: int) -> date | None:
    """First day of a lunar year, or None at the ends of the calendar table."""
    try:
        return lunar_to_solar(year, 1, 1)
    except InputError:
        return None


def _marks(layout: Layout, stem: int) -> dict[str, tuple[str, int]]:
    """``{kind: (star, branch)}`` of the four transformations of a stem."""
    return {k: (s, layout.stars[s]) for k, s in transformed_stars(stem, layout.rules).items()}


def _period(layout: Layout, period: dict[str, Any], direction: str) -> dict[str, Any]:
    branch = BRANCHES.index(period["branch"])
    stem = layout.palace_stem(branch)
    return {
        "direction": direction,
        **period,
        "stem_branch": STEMS[stem] + BRANCHES[branch],
        "transformations": {
            kind: {**star_dict(star), **layout.place(where)}
            for kind, (star, where) in _marks(layout, stem).items()
        },
    }


def ziwei_year(
    birth: ZiweiBirth, rules: ZiweiRules | None = None, target_year: int | None = None
) -> dict[str, Any]:
    """Yearly chart for a lunar year (default: the current one).

    Raises ``InputError`` as :func:`ziwei_chart` does, and for a year before birth or outside the table.
    """
    rules = rules or ZiweiRules()
    layout = birth.layout(rules)
    year = current_lunar_year() if target_year is None else target_year
    if year < layout.year:
        raise InputError(f"target_year {year} is before the lunar birth year {layout.year}")
    begins, next_begins = _new_year(year), _new_year(year + 1)
    if begins is None and next_begins is None:
        raise InputError(f"target_year {year} is outside the Korean lunar calendar table")
    stem, life = (year - 4) % 10, (year - 4) % 12
    age = year - layout.year + 1

    decades = [
        _period(layout, p, direction)
        for direction, periods in decades_of(layout, birth.gender)["periods"].items()
        for p in periods
        if p["start_age"] <= age <= p["end_age"]
    ]
    layers = {"birth": layout.transformations, "year": transformed_stars(stem, rules)}
    if birth.gender and decades:
        layers["decade"] = {k: t["name"] for k, t in decades[0]["transformations"].items()}

    def name(branch: int) -> str:
        return PALACES[(life - branch) % 12][0]

    palaces = []
    for i, (palace, han, ko) in enumerate(PALACES):
        branch = (life - i) % 12
        major, borrowed = layout.major_stars(branch)
        palaces.append(
            {
                "palace": palace,
                "han": han,
                "ko": ko,
                "branch": BRANCHES[branch],
                "birth_palace": layout.palace_name(branch),
                "major_stars": [] if borrowed else major,
                "borrowed_stars": major if borrowed else [],
                "minor_stars": [s for s in layout.stars_at(branch) if s not in major],
                "marks": [
                    {"layer": layer, "transformation": kind, "star": star}
                    for layer in ("birth", "decade", "year")
                    for kind, star in layers.get(layer, {}).items()
                    if layout.stars[star] == branch
                ],
            }
        )

    warnings = open_questions(birth, rules)
    warned = {w.get("rule") for w in warnings}
    sources = [("the year", STEMS[stem])]
    sources += [("the ten-year period", d["stem_branch"][0]) for d in decades]
    for source, used in sources:
        for rule, disputed in (("geng", "庚"), ("ren", "壬")):
            if used == disputed and rule not in warned:
                warned.add(rule)
                warnings.append(
                    {
                        "rule": rule,
                        "message": f"the four transformations of {disputed}, the stem of {source}, differ "
                        f"between editions (applied here: {getattr(rules, rule)})",
                    }
                )
    if birth.gender is None:
        warnings.append(
            {
                "topic": "gender",
                "message": "gender not given: the ten-year period is listed in both directions "
                "and its transformations are left out of the palaces",
            }
        )
    if not decades:
        warnings.append(
            {
                "topic": "before_first_period",
                "message": f"nominal age {age} is before the first ten-year period",
            }
        )
    return {
        "system": f"{ZIWEI_SYSTEM}: yearly chart (流年, 유년)",
        "rules": {
            **rules.as_dict(),
            "yearly_life_palace": "the palace on the branch of the year (太歲)",
            "yearly_transformations": "by the stem of the year",
        },
        "year": {
            **year_dict(year),
            "begins": begins and begins.isoformat(),
            "ends": next_begins and (next_begins - timedelta(days=1)).isoformat(),
        },
        "nominal_age": age,
        "yearly_life_palace": layout.place(life),
        "transformations": {
            kind: {**star_dict(star), **layout.place(where), "yearly_palace": name(where)}
            for kind, (star, where) in _marks(layout, stem).items()
        },
        "yearly_stars": [
            {**star_dict(star), **layout.place(where), "yearly_palace": name(where)}
            for star, where in year_stem_stars(stem).items()
        ],
        "decades": decades,
        "palaces": palaces,
        "warnings": warnings,
    }
