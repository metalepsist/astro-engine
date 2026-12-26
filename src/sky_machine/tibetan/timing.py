"""Yearly reading: the forces of a target year compared with those of the birth year."""

from __future__ import annotations

from typing import Any

from ..clock import now
from ..inputs import InputError
from .calendar import LHASA_OFFSET, MAX_YEAR, check_basis, tibetan_day, year_of
from .chart import (
    TibetanBirth,
    animal_relation,
    element_relation,
    other_basis,
    tibetan_year,
    year_elements,
)
from .data import FORCES, PARKHAS, TIBETAN_SYSTEM


def current_tibetan_year(year_basis: str = "month_11") -> int:
    """The Tibetan year running now in Lhasa."""
    return year_of(tibetan_day(now() + LHASA_OFFSET), check_basis(year_basis))


def parkha_by_age(nominal_age: int, gender: str) -> dict[str, Any]:
    """Progressed trigram: males count clockwise from li, females anticlockwise from kham."""
    steps = nominal_age - 1
    return dict(PARKHAS[steps % 8 if gender == "male" else (4 - steps) % 8])


def _compare(birth_year: int, target_year: int, gender: str | None) -> dict[str, Any]:
    mine, theirs = year_elements(birth_year), year_elements(target_year)
    birth_attrs, target_attrs = tibetan_year(birth_year), tibetan_year(target_year)
    signs = animal_relation(birth_attrs["animal"], target_attrs["animal"])
    age = target_year - birth_year + 1
    return {
        "birth_year": birth_attrs,
        "target_year": target_attrs,
        "forces": {
            key: {
                **info,
                "birth_element": mine[key],
                "year_element": theirs[key],
                **element_relation(mine[key], theirs[key]),
            }
            for key, info in FORCES.items()
        },
        "animal_relation": signs,
        "obstacle_year": {
            "is_obstacle_year": signs["distance"] in (0, 6),
            "own_sign_year": signs["distance"] == 0,
            "opposite_sign_year": signs["distance"] == 6,
        },
        "age": {
            "nominal_age": age,
            "gender": gender,
            "parkha": {g: parkha_by_age(age, g) for g in ("male", "female")},
        },
    }


def tibetan_year_reading(
    birth: TibetanBirth, target_year: int | None = None, year_basis: str = "month_11"
) -> dict[str, Any]:
    """Compare ``target_year`` (default: the current Tibetan year) with the birth year.

    Stones answer "what is the year's element to my birth element". The five
    results are kept apart: the sources give no rule for adding them up.
    """
    basis = check_basis(year_basis)
    if target_year is None:
        target_year = current_tibetan_year(basis)
    if isinstance(target_year, bool) or not isinstance(target_year, int):
        raise InputError(f"target_year must be an integer, got {target_year!r}")
    birth_year = birth.years[basis]
    if target_year < birth_year:
        raise InputError(f"target_year {target_year} is before the Tibetan birth year {birth_year}")
    if target_year > MAX_YEAR:
        raise InputError(f"target_year must not be after {MAX_YEAR}, got {target_year}")
    alternative = other_basis(basis)
    other_year = birth.years[alternative]
    other: dict[str, Any] = {
        "year_basis": alternative,
        "differs": other_year != birth_year,
        "result": None,
    }
    if other["differs"]:
        if other_year <= target_year:
            other["result"] = _compare(other_year, target_year, birth.gender)
        else:
            other["note"] = "on this basis the target year is before the birth year"
    return {
        "system": TIBETAN_SYSTEM,
        "year_basis": basis,
        **_compare(birth_year, target_year, birth.gender),
        "boundary": birth.boundary(basis),
        "other_basis": other,
    }
