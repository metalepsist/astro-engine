"""Attributes of a Tibetan year and of a birth: five forces, animal sign, gender, mewa."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from ..inputs import BirthData, gender_of, local_datetime, to_utc
from .calendar import (
    LHASA_OFFSET,
    YEAR_BASES,
    check_basis,
    leap_month,
    lunar_day_end,
    tibetan_day,
    true_month_count,
    year_of,
    year_start,
)
from .data import (
    ANIMAL_RELATION_SOURCE,
    ANIMAL_RELATIONS,
    ANIMALS,
    BODY_ELEMENT,
    BODY_KEY_ELEMENT,
    ELEMENT_RELATIONS,
    ELEMENTS,
    LIFE_FORCE_ELEMENT,
    LUCK_ELEMENT,
    MEWAS,
    RELATION_STONES,
    SAME_ELEMENT_STONES,
    TIBETAN_SYSTEM,
)

#: Births this close (in days) to a change of year are flagged.
NEAR_BOUNDARY_DAYS = 3


def mewa(number: int) -> dict[str, Any]:
    return {"number": number, **MEWAS[number]}


def year_elements(year: int) -> dict[str, str]:
    """The five force elements of a Tibetan year (Janson, appendix E.1)."""
    animal = (year - 4) % 12
    power = (year - 4) % 10 // 2
    life = LIFE_FORCE_ELEMENT[animal]
    body_steps = (power - ELEMENTS.index(BODY_KEY_ELEMENT[animal % 6])) % 5
    return {
        "life_force": life,
        "body": BODY_ELEMENT[body_steps],
        "power": ELEMENTS[power],
        "luck": LUCK_ELEMENT[animal % 4],
        "soul": ELEMENTS[ELEMENTS.index(life) - 1],  # the mother of the life force
    }


def tibetan_year(year: int) -> dict[str, Any]:
    """Everything fixed by the Tibetan year number alone, plus its dates on both bases."""
    elements = year_elements(year)
    animal = ANIMALS[(year - 4) % 12]
    return {
        "year": year,
        "name": f"{elements['power']}-{animal}",
        "animal": animal,
        "gender": "male" if year % 2 == 0 else "female",
        "polarity": "Yang" if year % 2 == 0 else "Yin",
        "elements": elements,
        "mewa": {
            "body": mewa((1 - year) % 9 + 1),
            "life": mewa((7 - year) % 9 + 1),
            "power": mewa((4 - year) % 9 + 1),
        },
        "periods": {
            basis: {
                "start": year_start(year, basis).isoformat(),
                "end": (year_start(year + 1, basis) - timedelta(days=1)).isoformat(),
            }
            for basis in YEAR_BASES
        },
    }


def stones(white: int, black: int, meaning: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"white": white, "black": black, "symbol": "○" * white + "●" * black}
    if meaning:
        out["meaning"] = meaning
    return out


def element_relation(mine: str, other: str) -> dict[str, Any]:
    """What ``other`` is to ``mine`` (directional) and its white/black stones."""
    relation = ELEMENT_RELATIONS[(ELEMENTS.index(other) - ELEMENTS.index(mine)) % 5]
    marks = SAME_ELEMENT_STONES[mine] if relation == "same" else RELATION_STONES[relation]
    return {"relation": relation, "stones": stones(*marks)}


def animal_relation(a: str, b: str) -> dict[str, Any]:
    """Relation of two animal signs by the shorter way round the circle (symmetric)."""
    steps = (ANIMALS.index(b) - ANIMALS.index(a)) % 12
    distance = min(steps, 12 - steps)
    name, meaning, white, black = ANIMAL_RELATIONS[distance]
    return {
        "animals": [a, b],
        "distance": distance,
        "tibetan": name,
        "meaning": meaning,
        "stones": stones(white, black),
        "source_note": ANIMAL_RELATION_SOURCE,
    }


def other_basis(basis: str) -> str:
    return "losar" if basis == "month_11" else "month_11"


@dataclass
class TibetanBirth:
    """A birth placed in the Tibetan calendar on both year bases."""

    day: date
    lhasa_day: date
    time_known: bool
    years: dict[str, int]
    gender: str | None

    @classmethod
    def from_moment(
        cls, local: datetime, utc: datetime, time_known: bool = True, gender: Any = None
    ) -> TibetanBirth:
        day = tibetan_day(local, time_known)
        return cls(
            day,
            tibetan_day(utc + LHASA_OFFSET),
            time_known,
            {basis: year_of(day, basis) for basis in YEAR_BASES},
            gender_of(gender),
        )

    @classmethod
    def from_data(cls, data: BirthData) -> TibetanBirth:
        utc, info = to_utc(data)
        return cls.from_moment(local_datetime(data), utc, bool(info["time_known"]), data.get("gender"))

    def boundary(self, basis: str) -> dict[str, Any]:
        """How safe the birth year is: both bases, distance to the change of year, warnings."""
        distances = {}
        for b in YEAR_BASES:
            start, following = year_start(self.years[b], b), year_start(self.years[b] + 1, b)
            # 0 = first day of the year; negative = days left until the next year starts
            since, until = (self.day - start).days, (following - self.day).days
            distances[b] = since if since < until else -until
        differ = self.years["month_11"] != self.years["losar"]
        near = {b: -NEAR_BOUNDARY_DAYS <= d < NEAR_BOUNDARY_DAYS for b, d in distances.items()}
        zone = {b: year_of(self.lhasa_day, b) != self.years[b] for b in YEAR_BASES}
        notes = []
        if differ:
            notes.append(
                f"the two year bases disagree: {self.years['month_11']} by month 11, "
                f"{self.years['losar']} by Losar — show both"
            )
        if near[basis]:
            notes.append(
                f"born within {NEAR_BOUNDARY_DAYS} days of a change of year; other calendar versions "
                "can differ by a day"
                + ("" if self.time_known else " and the birth time is unknown")
                + " — check the date"
            )
        if zone[basis]:
            notes.append("the year changes if the birth moment is converted to Lhasa time")
        astro_year = self.years["month_11"]
        if leap_month(astro_year - 1) == 11 and self.day <= lunar_day_end(
            true_month_count(astro_year - 1, 11) - 1, 30
        ):
            notes.append("born in a leap month 11, which is counted with the new astrological year")
        return {
            "tibetan_day": self.day.isoformat(),
            "year_by_basis": dict(self.years),
            "bases_differ": differ,
            "days_from_year_change": distances,
            "near_boundary": near[basis],
            "timezone_sensitive": zone[basis],
            "notes": notes,
        }


def tibetan_chart(birth: TibetanBirth, year_basis: str = "month_11") -> dict[str, Any]:
    """Birth year, five forces, sign, gender and birth mewas, with the other year basis alongside."""
    basis = check_basis(year_basis)
    alternative = other_basis(basis)
    differs = birth.years[basis] != birth.years[alternative]
    return {
        "system": TIBETAN_SYSTEM,
        "year_basis": basis,
        "birth_year": tibetan_year(birth.years[basis]),
        "boundary": birth.boundary(basis),
        "other_basis": {
            "year_basis": alternative,
            "differs": differs,
            "result": {"birth_year": tibetan_year(birth.years[alternative])} if differs else None,
        },
    }
