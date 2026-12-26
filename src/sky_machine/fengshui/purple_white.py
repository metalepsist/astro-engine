"""Purple-white stars (紫白) of the year and the month."""

from __future__ import annotations

from typing import Any

from .common import Moment, fly, month_of, palace_dict, reduce9, star_dict, term_label
from .data import AROUND, CENTRE, SYSTEM

_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def year_star(year: int) -> int:
    """Star in the centre for a year from Li Chun: 1 in 1864, then one less each year."""
    return reduce9(1 - (year - 1864))


def month_star(year: int, month: int) -> int:
    """Star in the centre for a solar month (0 = Tiger): 8, 5 or 2 at first, then one less each month."""
    return reduce9(8 - 3 * ((year - 4) % 3) - month)


def plate(centre: int) -> list[dict[str, Any]]:
    stars = fly(centre)
    return [{**palace_dict(p), "star": star_dict(stars[p])} for p in (CENTRE, *AROUND)]


def purple_white(moment: Moment) -> dict[str, Any]:
    """The plates of the year and month in force, and the centre star of all twelve months."""
    year = moment.year
    opened = month_of(moment.jd)
    month = opened.index // 2
    closes = month_of(opened.jd + 40)
    warnings = moment.year_warnings()
    for term in (opened, closes):
        if moment.near(term):
            warnings.append(f"next to {term_label(term)}: the month may also be the one on the other side")
    return {
        "system": f"{SYSTEM}: purple-white stars (紫白, 자백)",
        "year_used": year,
        "year_boundary": moment.year_boundary(),
        "year": {"centre": star_dict(year_star(year)), "plate": plate(year_star(year))},
        "month": {
            "branch": _BRANCHES[(month + 2) % 12],
            "begins": {
                "solar_term": opened.names(),
                "local": moment.to_local(opened.jd).strftime("%Y-%m-%d %H:%M"),
            },
            "ends": {
                "solar_term": closes.names(),
                "local": moment.to_local(closes.jd).strftime("%Y-%m-%d %H:%M"),
            },
            "centre": star_dict(month_star(year, month)),
            "plate": plate(month_star(year, month)),
        },
        "months_of_the_year": [
            {"branch": _BRANCHES[(m + 2) % 12], "centre": month_star(year, m)} for m in range(12)
        ],
        "warnings": warnings,
    }
