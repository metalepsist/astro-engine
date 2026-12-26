"""Eight Mansions (八宅): a person's life trigram and the eight directions, and the house if it is known."""

from __future__ import annotations

from typing import Any

from ..inputs import InputError
from ..ziwei.calendar import solar_to_lunar
from .common import Facing, Moment, palace_dict, palace_of, reduce9
from .data import AROUND, EAST_GROUP, MANSION_STARS, PALACES, SYSTEM


def life_trigram(year: int, gender: str) -> tuple[int, int]:
    """``(number, palace)`` of the life trigram (命卦). 5 has no trigram: men take 坤 (2), women 艮 (8)."""
    number = reduce9(11 - year % 9) if gender == "male" else reduce9(year % 9 + 4)
    if number == 5:
        return number, 2 if gender == "male" else 8
    return number, number


def group_of(palace: int) -> str:
    return "east" if palace in EAST_GROUP else "west"


def directions(palace: int) -> list[dict[str, Any]]:
    """The eight directions clockwise from north, seen from a life or house trigram."""
    own = PALACES[palace][3]
    out = []
    for other in AROUND:
        lines = PALACES[other][3]
        a, b, c = (int(x != y) for x, y in zip(own, lines, strict=True))
        name, han, ko, lucky = MANSION_STARS[(a, b, c)]
        out.append({"direction": PALACES[other][0], "star": name, "han": han, "ko": ko, "lucky": lucky})
    return out


def _person(year: int, gender: str) -> dict[str, Any]:
    number, palace = life_trigram(year, gender)
    return {
        "gender": gender,
        "number": number,
        **palace_dict(palace),
        "group": group_of(palace),
        "directions": directions(palace),
    }


def _lunar_year(moment: Moment) -> int | None:
    try:
        return solar_to_lunar(moment.local.date()).year
    except InputError:
        return None


def bazhai_chart(moment: Moment, gender: str | None, facing: Facing | None = None) -> dict[str, Any]:
    """Life trigram(s) of a birth; with ``facing``, also the house trigram and whether the two agree."""
    people = [_person(moment.year, g) for g in ((gender,) if gender else ("male", "female"))]
    warnings = moment.year_warnings()
    if gender is None:
        warnings.append("gender not given: the trigram depends on it, so both results are listed")
    lunar = _lunar_year(moment)
    other_basis = None
    if lunar is not None and lunar != moment.year:
        other_basis = {
            "rule": "year from the lunar new year",
            "year": lunar,
            "numbers": {p["gender"]: life_trigram(lunar, p["gender"])[0] for p in people},
        }
        warnings.append(
            "born between Li Chun and the lunar new year: schools that count from the lunar new year "
            f"use {lunar} (see other_year_basis)"
        )
    if any(p["number"] == 5 for p in people):
        warnings.append("life number 5 has no trigram: men are read as 坤 (2) and women as 艮 (8)")
    house = None
    if facing is not None:
        palace = palace_of(facing.sitting)
        warnings += facing.warnings()
        house = {
            **facing.as_dict(),
            **palace_dict(palace),
            "group": group_of(palace),
            "matches": {p["gender"]: p["group"] == group_of(palace) for p in people},
            "directions": directions(palace),
        }
    return {
        "system": f"{SYSTEM}: Eight Mansions (八宅, 팔택)",
        "year_used": moment.year,
        "year_boundary": moment.year_boundary(),
        "life": people,
        "other_year_basis": other_basis,
        "house": house,
        "warnings": warnings,
    }
