"""Flying star house charts (玄空飛星, 下卦): period, mountain and facing stars with the main patterns."""

from __future__ import annotations

from typing import Any

from .common import (
    COMPASS_ERROR,
    Facing,
    Moment,
    current_year,
    fly,
    mountain_dict,
    palace_dict,
    palace_of,
    reduce9,
)
from .data import AROUND, CENTRE, MOUNTAINS, SYSTEM
from .purple_white import year_star

#: Beyond this many degrees from the middle of a mountain, many schools use the replacement chart (替卦).
REPLACEMENT_FROM = 4.5

PATTERNS: dict[str, tuple[str, str, str]] = {
    "prosperous": (
        "旺山旺向",
        "왕산왕향",
        "current mountain star at the sitting side, current facing star at the facing side",
    ),
    "reversed": (
        "上山下水",
        "상산하수",
        "current mountain star at the facing side, current facing star at the sitting side",
    ),
    "double_facing": ("雙星到向", "쌍성도향", "both current stars at the facing side"),
    "double_sitting": ("雙星到坐", "쌍성도좌", "both current stars at the sitting side"),
    "sum_ten_mountain": ("合十", "합십", "period and mountain star add up to 10 in all nine palaces"),
    "sum_ten_facing": ("合十", "합십", "period and facing star add up to 10 in all nine palaces"),
    "parent_string": ("父母三般卦", "부모삼반괘", "every palace holds 1-4-7, 2-5-8 or 3-6-9"),
    "pearl_string": ("連珠三般卦", "연주삼반괘", "every palace holds three consecutive stars"),
    "same_as_home_mountain": ("伏吟", "복음", "every mountain star stands in its home palace"),
    "same_as_home_facing": ("伏吟", "복음", "every facing star stands in its home palace"),
    "opposite_home_mountain": ("反吟", "반음", "every mountain star stands opposite its home palace"),
    "opposite_home_facing": ("反吟", "반음", "every facing star stands opposite its home palace"),
}


def period_of(year: int) -> int:
    """Period (運) of 20 years; period 1 began at Li Chun 1864."""
    return (year - 1864) // 20 % 9 + 1


def period_years(year: int) -> tuple[int, int]:
    first = year - (year - 1864) % 20
    return first, first + 19


def _plate(period: dict[int, int], mountain: int) -> dict[int, int]:
    """Mountain or facing plate: the period star of that side enters the centre.

    It flies forward if the mountain it stands for is yang, backward if yin. That is the mountain in the
    same position (first, middle, last) of the star's home palace; 5 has no home and keeps the side's own.
    """
    star = period[palace_of(mountain)]
    if star == CENTRE:
        like = mountain
    else:
        like = AROUND.index(star) * 3 + mountain % 3
    return fly(star, forward=MOUNTAINS[like][3] == 1)


def house_stars(period: int, facing: int) -> dict[int, tuple[int, int, int]]:
    """``{palace: (mountain star, period star, facing star)}`` for a period and a facing mountain."""
    base = fly(period)
    mountain, front = _plate(base, (facing + 12) % 24), _plate(base, facing)
    return {p: (mountain[p], base[p], front[p]) for p in base}


def patterns(period: int, facing: int) -> list[str]:
    stars = house_stars(period, facing)
    front, back = palace_of(facing), palace_of((facing + 12) % 24)
    at_front = (stars[front][0] == period, stars[front][2] == period)
    out = [
        {
            (False, True): "prosperous",
            (True, False): "reversed",
            (True, True): "double_facing",
            (False, False): "double_sitting",
        }[at_front]
    ]
    assert (stars[back][0] == period, stars[back][2] == period) == tuple(not x for x in at_front)
    plates = list(stars.values())
    for i, side in ((0, "mountain"), (2, "facing")):
        if all(s[i] + s[1] == 10 for s in plates):
            out.append(f"sum_ten_{side}")
    if all(len({n % 3 for n in s}) == 1 and len(set(s)) == 3 for s in plates):
        out.append("parent_string")
    if all(any({n, reduce9(n + 1), reduce9(n + 2)} == set(s) for n in s) for s in plates):
        out.append("pearl_string")
    for i, side in ((0, "mountain"), (2, "facing")):
        if all(s[i] == p for p, s in stars.items()):
            out.append(f"same_as_home_{side}")
        if all(s[i] + p == 10 for p, s in stars.items()):
            out.append(f"opposite_home_{side}")
    return out


def _pattern_dicts(names: list[str]) -> list[dict[str, str]]:
    return [
        {"pattern": n, "han": PATTERNS[n][0], "ko": PATTERNS[n][1], "meaning": PATTERNS[n][2]} for n in names
    ]


def flying_star_chart(moment: Moment, facing: Facing, target_year: int | None = None) -> dict[str, Any]:
    """House chart for the period of ``moment``, with the yearly stars of ``target_year`` on top."""
    year = moment.year
    period = period_of(year)
    first, last = period_years(year)
    shown = current_year() if target_year is None else target_year
    yearly = fly(year_star(shown))
    stars = house_stars(period, facing.mountain)
    roles = {palace_of(facing.mountain): "facing", palace_of(facing.sitting): "sitting"}
    warnings = [
        "the period follows from the date given; schools differ on whether that is completion, "
        "moving in or a major renovation"
    ]
    if moment.local.year in (first, last + 1):  # Li Chun of this year changes the period
        warnings += moment.year_warnings()
    warnings += facing.warnings()
    neighbour = None
    if facing.degrees is not None:
        if abs(facing.off_centre) > REPLACEMENT_FROM:
            warnings.append(
                f"{abs(facing.off_centre):.1f}° from the middle of the mountain: beyond {REPLACEMENT_FROM}° "
                "many schools use a replacement chart (替卦, 兼向), which is not calculated here"
            )
        if facing.to_edge <= COMPASS_ERROR:
            other = house_stars(period, facing.neighbour)
            neighbour = {
                "facing": mountain_dict(facing.neighbour),
                "patterns": _pattern_dicts(patterns(period, facing.neighbour)),
                "same_stars": other == stars,
            }
    return {
        "system": f"{SYSTEM}: flying stars (玄空飛星, 현공비성), 下卦 chart",
        "date_used": moment.local.strftime("%Y-%m-%d"),
        "period": {"number": period, "years": [first, last]},
        "year_boundary": moment.year_boundary(),
        **facing.as_dict(),
        "palaces": [
            {
                **palace_dict(p),
                "role": roles.get(p),
                "mountain_star": stars[p][0],
                "period_star": stars[p][1],
                "facing_star": stars[p][2],
                "year_star": yearly[p],
            }
            for p in (CENTRE, *AROUND)
        ],
        "patterns": _pattern_dicts(patterns(period, facing.mountain)),
        "year_shown": shown,
        "if_compass_is_off": neighbour,
        "warnings": warnings,
    }
