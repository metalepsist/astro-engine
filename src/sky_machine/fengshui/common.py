"""What the feng shui modes share: the date (years from Li Chun), star flight and compass readings."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .. import clock
from ..ephemeris import jd_to_datetime, julian_day
from ..inputs import BirthData, InputError
from ..solar_terms import SOLAR_TERMS, TERM_ERROR_MINUTES, SolarTerm, current_term, next_term, solar_year
from .data import AROUND, CENTRE, MOUNTAINS, PALACES, STARS

#: A handheld compass reading is hardly better than this.
COMPASS_ERROR = 3.0


@dataclass(frozen=True)
class Moment:
    """A local date and time with its Julian day (UT). The feng shui year and months follow the Sun."""

    local: datetime
    jd: float
    time_known: bool = True

    @property
    def year(self) -> int:
        return solar_year(self.jd, self.local)

    def to_local(self, jd: float) -> datetime:
        return jd_to_datetime(jd) + (self.local - jd_to_datetime(self.jd))

    def near(self, term: SolarTerm) -> bool:
        """Whether the moment may lie on the other side of ``term``."""
        if self.time_known:
            return abs(term.jd - self.jd) * 1440 <= TERM_ERROR_MINUTES
        return self.to_local(term.jd).date() == self.local.date()

    def year_boundary(self) -> dict[str, Any]:
        """The Li Chun nearest to the date, and whether it leaves the year open."""
        first = date_of_li_chun(self.local.year)
        return {
            "rule": "the year changes at Li Chun (立春), not on 1 January or at the lunar new year",
            "li_chun": self.to_local(first.jd).strftime("%Y-%m-%d %H:%M"),
            "days_from_li_chun": round(self.jd - first.jd, 2),
            "uncertain": self.near(first),
        }

    def year_warnings(self) -> list[str]:
        if not self.near(date_of_li_chun(self.local.year)):
            return []
        other = self.local.year - 1 if self.year == self.local.year else self.local.year
        reason = f"within {TERM_ERROR_MINUTES} minutes of" if self.time_known else "on the day of"
        return [f"{reason} Li Chun: the year may also be {other}; check an almanac and the exact time"]


def date_of_li_chun(year: int) -> SolarTerm:
    """Li Chun of a Gregorian year (3-5 February)."""
    return next_term(julian_day(datetime(year, 1, 25)), months_only=True)


def current_year() -> int:
    now = clock.now()
    return solar_year(julian_day(now), now)


def month_of(jd: float) -> SolarTerm:
    """The 節 that opened the solar month; ``index // 2`` is the month, 0 = Tiger (寅)."""
    return current_term(jd, months_only=True)


def term_label(term: SolarTerm) -> str:
    name, han, _ = SOLAR_TERMS[term.index]
    return f"{name} ({han})"


# ── stars ────────────────────────────────────────────────────────────────────
def reduce9(n: int) -> int:
    """``n`` brought into 1-9."""
    return (n - 1) % 9 + 1


def fly(centre: int, forward: bool = True) -> dict[int, int]:
    """``{palace: star}`` when ``centre`` enters the middle and the stars follow the Lo Shu path."""
    sign = 1 if forward else -1
    return {palace: reduce9(centre + sign * (palace - CENTRE)) for palace in range(1, 10)}


def star_dict(star: int) -> dict[str, Any]:
    name, han, ko, element = STARS[star]
    return {"number": star, "name": name, "han": han, "ko": ko, "element": element}


def palace_dict(palace: int) -> dict[str, str]:
    if palace == CENTRE:
        return {"direction": "centre", "trigram": "中", "ko": "중궁"}
    direction, trigram, ko, _ = PALACES[palace]
    return {"direction": direction, "trigram": trigram, "ko": ko}


# ── compass ──────────────────────────────────────────────────────────────────
def mountain_dict(index: int) -> dict[str, Any]:
    han, ko, name, _ = MOUNTAINS[index]
    centre = (345 + 15 * index) % 360
    return {
        "name": name,
        "han": han,
        "ko": ko,
        "degrees": [(centre - 7.5) % 360, (centre + 7.5) % 360],
        "direction": PALACES[palace_of(index)][0],
    }


def palace_of(mountain: int) -> int:
    return AROUND[mountain // 3]


@dataclass(frozen=True)
class Facing:
    """The direction a building faces: a mountain, and the compass reading if one was given."""

    mountain: int
    degrees: float | None = None
    declination: float | None = None

    @classmethod
    def from_data(cls, data: BirthData) -> Facing:
        """Read ``facing`` (degrees or the name of a mountain) and ``magnetic_declination``."""
        value = data.get("facing")
        if value is None:
            raise InputError(
                "facing is required: the direction the building faces, in compass degrees (0-360) "
                "or as one of the 24 mountains (for example 午)"
            )
        declination = data.get("magnetic_declination")
        try:
            degrees = float(value)
        except (TypeError, ValueError):
            for i, names in enumerate(MOUNTAINS):
                if str(value).strip().lower() in (names[0], names[2].lower()):
                    return cls(i)
            raise InputError(
                "facing must be degrees (0-360) or one of " + "".join(m[0] for m in MOUNTAINS)
            ) from None
        if not (math.isfinite(degrees) and 0 <= degrees <= 360):
            raise InputError("facing must be between 0 and 360 degrees")
        if declination is not None:
            declination = float(declination)
            if not abs(declination) <= 180:
                raise InputError("magnetic_declination must be between -180 and 180 degrees")
            degrees -= declination
        degrees %= 360
        return cls(int((degrees - 337.5) % 360 // 15), degrees, declination)

    @property
    def sitting(self) -> int:
        return (self.mountain + 12) % 24

    @property
    def off_centre(self) -> float:
        """Degrees from the middle of the mountain, positive clockwise."""
        assert self.degrees is not None
        return (self.degrees - 337.5) % 15 - 7.5

    @property
    def neighbour(self) -> int:
        return (self.mountain + (1 if self.off_centre >= 0 else -1)) % 24

    @property
    def to_edge(self) -> float:
        return 7.5 - abs(self.off_centre)

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "facing": mountain_dict(self.mountain),
            "sitting": mountain_dict(self.sitting),
            "compass_degrees": None if self.degrees is None else round(self.degrees, 2),
        }
        if self.degrees is not None:
            other = mountain_dict(self.neighbour)
            out["degrees_to_next_mountain"] = round(self.to_edge, 2)
            out["next_mountain"] = {k: other[k] for k in ("name", "han", "ko", "direction")}
        return out

    def warnings(self) -> list[str]:
        if self.degrees is None:
            return ["facing was given as a mountain, so closeness to its edges is not checked"]
        out = []
        if self.declination is None:
            out.append(
                "facing is read as a magnetic compass bearing; for a bearing from a map (true north) "
                "pass magnetic_declination (east positive)"
            )
        if self.to_edge <= COMPASS_ERROR:
            edge = (
                "two of the eight directions"
                if palace_of(self.neighbour) != palace_of(self.mountain)
                else "two mountains"
            )
            out.append(
                f"{self.to_edge:.1f}° from the line between {edge}: a compass error of {COMPASS_ERROR:g}° "
                "is common near steel and wiring, so measure again before relying on this"
            )
        return out
