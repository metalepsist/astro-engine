"""BaZi (Four Pillars of Destiny): pillars, Day Master strength, Ten Gods, luck pillars."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from ..clock import age_in_years, now
from ..ephemeris import body_longitudes, julian_day
from .data import (
    BRANCHES,
    CONTROLLED_BY,
    CONTROLS,
    ELEMENT_ADVICE,
    GENERATED_BY,
    GENERATES,
    PINYIN_ELEM,
    SOLAR_TERM_START_LON,
    STEMS,
    ZODIAC_COMPAT,
)

# 五虎遁: stem of the Tiger month, indexed by the year stem.
_TIGER_MONTH_STEM = [2, 4, 6, 8, 0, 2, 4, 6, 8, 0]
# 五鼠遁: stem of the Zi hour, indexed by the day stem.
_ZI_HOUR_STEM = [0, 2, 4, 6, 8, 0, 2, 4, 6, 8]
_KNOWN_GENDERS = ("m", "male", "f", "female", "man", "woman")


def ten_god(dm_elem: str, dm_pol: str, other_elem: str, other_pol: str) -> str:
    """Ten Gods (十神) relation of another stem to the Day Master."""
    same_pol = dm_pol == other_pol
    if other_elem == dm_elem:
        return "Friend (比肩)" if same_pol else "Rob Wealth (劫財)"
    if GENERATED_BY[dm_elem] == other_elem:  # resource: feeds the DM
        return "Direct Resource (正印)" if not same_pol else "Indirect Resource (偏印)"
    if GENERATES[dm_elem] == other_elem:  # output: the DM produces it
        return "Hurting Officer (傷官)" if not same_pol else "Eating God (食神)"
    if CONTROLS[dm_elem] == other_elem:  # wealth: the DM controls it
        return "Direct Wealth (正財)" if not same_pol else "Indirect Wealth (偏財)"
    if CONTROLLED_BY[dm_elem] == other_elem:  # officer: controls the DM
        return "Direct Officer (正官)" if not same_pol else "Seven Killings (七殺)"
    return ""


def tai_sui(natal_animal: str, year_animal: str) -> str:
    """How the year's animal treats the natal year animal (本命年, clash 沖, harm 害)."""
    if natal_animal == year_animal:
        return (
            f"{natal_animal} offends Tai Sui this year (本命年 / Ben Ming Nian) — a year to be "
            "cautious, steady, and avoid major risky changes."
        )
    compat = ZODIAC_COMPAT.get(natal_animal, {})
    if year_animal == compat.get("clash"):
        return (
            f"{natal_animal} clashes (沖) with the {year_animal} year — expect movement, change, "
            "friction; channel it into deliberate transitions."
        )
    if year_animal == compat.get("harm"):
        return (
            f"{natal_animal} is harmed (害) by the {year_animal} year — guard relationships and "
            "health; avoid hidden conflicts."
        )
    return (
        f"No direct Tai Sui conflict between {natal_animal} and the {year_animal} year — a "
        "relatively neutral-to-supportive year."
    )


def _pillar(si: int, bi: int) -> dict[str, Any]:
    s = STEMS[si]
    b = BRANCHES[bi]
    return {
        "stem": {
            "han": s["han"],
            "pinyin": s["pinyin"],
            "element": s["element"],
            "polarity": s["polarity"],
            "nature": s["nature"],
        },
        "branch": {
            "han": b["han"],
            "pinyin": b["pinyin"],
            "animal": b["animal"],
            "element": b["element"],
            "hidden_stems": b["hidden"],
            "hours": b["hours"],
        },
    }


def bazi_chart(
    jd: float, birth_dt_local: datetime, gender: str = "unknown", lat: float = 0.0
) -> dict[str, Any]:
    """Four Pillars with solar-term year/month, JDN day pillar and local-clock hour.

    ``jd`` (UT of birth) gives the Sun's longitude for the solar terms;
    ``birth_dt_local`` gives the civil date and hour. ``gender`` only sets the
    luck-pillar direction; ``lat`` is unused.
    """
    sun_lon = body_longitudes(jd)[0]["Sun"]
    y, mo, d, h = (
        birth_dt_local.year,
        birth_dt_local.month,
        birth_dt_local.day,
        birth_dt_local.hour,
    )

    # Year: the BaZi year starts at Li Chun (Sun at 315°), not on 1 January.
    bazi_year = y - 1 if mo in (1, 2) and sun_lon < SOLAR_TERM_START_LON else y
    ys = (bazi_year - 4) % 10
    yb = (bazi_year - 4) % 12
    # Month: each 30° of solar longitude from Li Chun is one branch, starting at Tiger (寅).
    month_order = int(((sun_lon - SOLAR_TERM_START_LON) % 360) // 30)
    mb = (2 + month_order) % 12
    ms = (_TIGER_MONTH_STEM[ys] + month_order) % 10
    # Day: continuous sexagenary cycle, (JDN + 49) % 60, on the LOCAL civil date.
    sexa = (int(math.floor(julian_day(datetime(y, mo, d, 12)) + 0.5)) + 49) % 60
    ds = sexa % 10
    db = sexa % 12
    # Hour: two-hour branches from Zi at 23:00. 23:00-23:59 stays on the same
    # day (a common simplification; some schools move it to the next day).
    hb = ((h + 1) // 2) % 12
    hs = (_ZI_HOUR_STEM[ds] + hb) % 10

    pillars = {
        "year": _pillar(ys, yb),
        "month": _pillar(ms, mb),
        "day": _pillar(ds, db),
        "hour": _pillar(hs, hb),
    }

    # Element tally: stems and main branch elements 1 each, hidden stems 0.5.
    dm = STEMS[ds]
    tally = {e: 0.0 for e in ["Wood", "Fire", "Earth", "Metal", "Water"]}
    for si, bi in [(ys, yb), (ms, mb), (ds, db), (hs, hb)]:
        tally[STEMS[si]["element"]] += 1.0
        tally[BRANCHES[bi]["element"]] += 1.0
        for hidden in BRANCHES[bi]["hidden"]:
            tally[PINYIN_ELEM[hidden]] += 0.5
    tally = {k: round(v, 1) for k, v in tally.items()}

    # Day Master strength: share of the Day Master's element plus its resource.
    dm_e = dm["element"]
    res_e = GENERATED_BY[dm_e]
    total = sum(tally.values())
    ratio = (tally[dm_e] + tally[res_e]) / total if total else 0
    strength = "Strong" if ratio >= 0.5 else ("Balanced" if ratio >= 0.35 else "Weak")
    unfavourable: list[str]
    if strength == "Weak":
        favourable = [res_e, dm_e]
        unfavourable = [CONTROLLED_BY[dm_e], CONTROLS[dm_e]]
        useful_note = "Day Master is weak — it benefits from Resource and Friend elements that support it."
    elif strength == "Strong":
        favourable = [GENERATES[dm_e], CONTROLS[dm_e], CONTROLLED_BY[dm_e]]
        unfavourable = [res_e, dm_e]
        useful_note = (
            "Day Master is strong — it benefits from Output, Wealth and Officer elements "
            "that channel and balance it."
        )
    else:
        favourable = [GENERATES[dm_e], CONTROLS[dm_e]]
        unfavourable = []
        useful_note = "Day Master is balanced — favour elements that keep flow without tipping the balance."

    ten_gods = {
        label: ten_god(dm_e, dm["polarity"], STEMS[si]["element"], STEMS[si]["polarity"])
        for label, si in [("year", ys), ("month", ms), ("hour", hs)]
    }

    # Luck pillars (大運): forward for yang-year males / yin-year females (and unknown gender).
    yang_year = STEMS[ys]["polarity"] == "Yang"
    male = str(gender).lower().startswith("m")
    forward = (yang_year and male) or (not yang_year and not male)
    if str(gender).lower() not in _KNOWN_GENDERS:
        forward = True
    age = age_in_years(birth_dt_local)
    start_age = 8  # approximation; the exact start needs the distance to the next solar term
    luck = []
    for i in range(1, 9):
        step = i if forward else -i
        lsi = (ms + step) % 10
        lbi = (mb + step) % 12
        a0 = start_age + (i - 1) * 10
        luck.append(
            {
                "age": f"{a0}–{a0 + 9}",
                "approx_years": f"{birth_dt_local.year + a0}–{birth_dt_local.year + a0 + 9}",
                "stem": STEMS[lsi]["pinyin"],
                "stem_element": STEMS[lsi]["element"],
                "branch": BRANCHES[lbi]["animal"],
                "branch_element": BRANCHES[lbi]["element"],
                "direction": "forward" if forward else "reverse",
                "is_current": a0 <= age <= a0 + 9,
            }
        )

    this_year = now().year
    year_animal = BRANCHES[yb]["animal"]
    cur_animal = BRANCHES[(this_year - 4) % 12]["animal"]
    return {
        "system": "Chinese BaZi — Four Pillars of Destiny (solar-term corrected)",
        "solar_year_used": bazi_year,
        "four_pillars": pillars,
        "day_master": {
            "han": dm["han"],
            "pinyin": dm["pinyin"],
            "element": dm_e,
            "polarity": dm["polarity"],
            "nature": dm["nature"],
            "strength": strength,
            "strength_ratio": round(ratio, 2),
        },
        "element_balance": tally,
        "dominant_element": max(tally, key=tally.__getitem__),
        "weakest_element": min(tally, key=tally.__getitem__),
        "favourable_elements": favourable,
        "unfavourable_elements": unfavourable,
        "useful_god_note": useful_note,
        "element_advice": {e: ELEMENT_ADVICE[e] for e in favourable},
        "ten_gods": ten_gods,
        "luck_pillars": luck,
        "year_animal": year_animal,
        "zodiac_compatibility": ZODIAC_COMPAT.get(year_animal, {}),
        "current_year": {
            "year": this_year,
            "animal": cur_animal,
            "tai_sui": tai_sui(year_animal, cur_animal),
        },
    }
