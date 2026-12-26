"""Marriage comparison (bag-rtsis): four forces both ways, animal signs, birth mewas."""

from __future__ import annotations

from typing import Any

from .calendar import check_basis
from .chart import (
    TibetanBirth,
    animal_relation,
    element_relation,
    other_basis,
    tibetan_year,
    year_elements,
)
from .data import (
    FORCES,
    MEWA_3_6_NOTE,
    MEWA_5_SUBSTITUTES,
    MEWA_PAIR_SOURCE,
    MEWA_PAIRS,
    TIBETAN_SYSTEM,
)

# Whose element is "mine": the groom's for life force and luck, the bride's for body and power.
_FORCE_SEEN_FROM = {"life_force": "groom", "luck": "groom", "body": "bride", "power": "bride"}


def _force_reading(groom: str, years: dict[str, int]) -> dict[str, Any]:
    bride = "personB" if groom == "personA" else "personA"
    roles = {"groom": groom, "bride": bride}
    elements = {person: year_elements(year) for person, year in years.items()}
    out = {}
    for key, role in _FORCE_SEEN_FROM.items():
        me = roles[role]
        other = bride if me == groom else groom
        mine, theirs = elements[me][key], elements[other][key]
        out[key] = {
            "tibetan": FORCES[key]["tibetan"],
            "seen_from": me,
            "own_element": mine,
            "other_element": theirs,
            **element_relation(mine, theirs),
        }
    return out


def _mewa_choices(number: int, gender: str | None) -> list[tuple[int, str | None]]:
    if number != 5:
        return [(number, None)]
    genders = [gender] if gender else ["male", "female"]
    return [(sub, f"{g}: {source}") for g in genders for sub, source in MEWA_5_SUBSTITUTES[g]]


def mewa_pair(a: int, b: int, gender_a: str | None = None, gender_b: str | None = None) -> dict[str, Any]:
    """Category of two birth mewas. A mewa 5 is replaced, and every sourced replacement is listed."""
    readings = []
    for used_a, why_a in _mewa_choices(a, gender_a):
        for used_b, why_b in _mewa_choices(b, gender_b):
            pair = (min(used_a, used_b), max(used_a, used_b))
            reading: dict[str, Any] = {"mewas_used": [used_a, used_b], **MEWA_PAIRS[pair]}
            if why_a or why_b:
                reading["mewa_5_replaced_by"] = {"personA": why_a, "personB": why_b}
            if pair == (3, 6):
                reading["note"] = MEWA_3_6_NOTE
            readings.append(reading)
    return {
        "mewas": [a, b],
        "readings": readings,
        "ambiguous": len({r["verdict"] for r in readings}) > 1,
        "source_confidence": MEWA_PAIR_SOURCE,
    }


def _compare(year_a: int, year_b: int, gender_a: str | None, gender_b: str | None) -> dict[str, Any]:
    attrs_a, attrs_b = tibetan_year(year_a), tibetan_year(year_b)
    years = {"personA": year_a, "personB": year_b}
    return {
        "birth_years": {"personA": attrs_a, "personB": attrs_b},
        "forces": {
            "personA_as_groom": _force_reading("personA", years),
            "personB_as_groom": _force_reading("personB", years),
        },
        "animal_relation": animal_relation(attrs_a["animal"], attrs_b["animal"]),
        "mewa_pair": mewa_pair(
            attrs_a["mewa"]["body"]["number"], attrs_b["mewa"]["body"]["number"], gender_a, gender_b
        ),
    }


def tibetan_compatibility(a: TibetanBirth, b: TibetanBirth, year_basis: str = "month_11") -> dict[str, Any]:
    """Compare two births layer by layer, without a total: the sources give no weights or pass mark.

    Tradition reads life force and luck from the groom, body and power from the
    bride. Both assignments are returned; ``traditional_direction`` names the
    traditional one when one person is male and the other female, else None.
    """
    basis = check_basis(year_basis)
    alternative = other_basis(basis)
    direction = {("male", "female"): "personA_as_groom", ("female", "male"): "personB_as_groom"}.get(
        (a.gender or "", b.gender or "")
    )
    differs = a.years[basis] != a.years[alternative] or b.years[basis] != b.years[alternative]
    return {
        "system": TIBETAN_SYSTEM,
        "year_basis": basis,
        **_compare(a.years[basis], b.years[basis], a.gender, b.gender),
        "traditional_direction": direction,
        "boundary": {"personA": a.boundary(basis), "personB": b.boundary(basis)},
        "other_basis": {
            "year_basis": alternative,
            "differs": differs,
            "result": _compare(a.years[alternative], b.years[alternative], a.gender, b.gender)
            if differs
            else None,
        },
    }
