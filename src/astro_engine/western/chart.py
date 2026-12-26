"""The Western tropical natal chart (whole-sign houses), aspects and house helpers."""

from __future__ import annotations

from typing import Any

from ..angles import norm180, norm360
from ..ephemeris import ascendant_mc, body_longitudes
from ..planets import ALL_BODIES, ASPECT_BODIES, TEN_PLANETS, planet_block
from ..zodiac import SIGNS, sign_of
from .data import ANATOMY, ASPECTS, HOUSE_MEANINGS, SIGN_DATA


def compute_aspects(
    lons: dict[str, float], ayan: float = 0.0, bodies: list[str] | None = None
) -> list[dict[str, Any]]:
    """All major aspects within orb between ``bodies``, tightest first."""
    bodies = bodies or ASPECT_BODIES
    L = {b: norm360(lons[b] - ayan) for b in bodies if b in lons}
    res: list[dict[str, Any]] = []
    keys = list(L)
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            sep = abs(norm180(L[a] - L[b]))
            for asp, (ang, orb, desc) in ASPECTS.items():
                d = abs(sep - ang)
                if d <= orb:
                    res.append(
                        {
                            "a": a,
                            "b": b,
                            "aspect": asp,
                            "orb": round(d, 2),
                            "exact_sep": round(sep, 2),
                            "meaning": desc,
                            "applying": None,
                        }
                    )
    res.sort(key=lambda x: x["orb"])
    return res


def whole_sign_houses(asc_lon: float) -> dict[int, dict[str, str]]:
    """Whole-sign house table: house 1 is the ascendant's sign."""
    asc_idx = int(asc_lon // 30)
    houses = {}
    for hnum in range(1, 13):
        s = SIGNS[(asc_idx + hnum - 1) % 12]
        houses[hnum] = {
            "sign": s,
            "ruler": SIGN_DATA[s]["ruler"],
            "meaning": HOUSE_MEANINGS[hnum],
        }
    return houses


def western_chart(jd: float, lat: float, lng: float, time_known: bool = True) -> dict[str, Any]:
    """Tropical chart: planets, angles, whole-sign houses, aspects, element balance.

    Without a birth time the Sun's position stands in for the ascendant
    (a solar chart) and the MC is placed 270° from it.
    """
    lons, speed, _ = body_longitudes(jd)
    if time_known:
        asc_lon, mc_lon = ascendant_mc(jd, lat, lng)
    else:
        asc_lon, mc_lon = lons["Sun"], norm360(lons["Sun"] + 270)
    planets = planet_block(lons, speed, asc_lon, ALL_BODIES, vedic=False)
    asc_sign, _, asc_deg = sign_of(asc_lon)
    mc_sign, _, mc_deg = sign_of(mc_lon)
    # element / modality balance over the 10 planets + ascendant
    elem = {"Fire": 0, "Earth": 0, "Air": 0, "Water": 0}
    mod = {"Cardinal": 0, "Fixed": 0, "Mutable": 0}
    for sign in [planets[nm]["sign"] for nm in TEN_PLANETS] + [asc_sign]:
        elem[SIGN_DATA[sign]["element"]] += 1
        mod[SIGN_DATA[sign]["modality"]] += 1
    asc_idx = int(asc_lon // 30)
    return {
        "system": "Western Tropical (whole-sign houses)",
        "big_three": {
            "sun": planets["Sun"]["sign"],
            "moon": planets["Moon"]["sign"],
            "rising": asc_sign,
        },
        "ascendant": {
            "sign": asc_sign,
            "deg_in_sign": asc_deg,
            "abs_lon": round(asc_lon, 3),
        },
        "midheaven": {
            "sign": mc_sign,
            "deg_in_sign": mc_deg,
            "abs_lon": round(mc_lon, 3),
        },
        "descendant": {
            "sign": SIGNS[(asc_idx + 6) % 12],
            "deg_in_sign": round(asc_deg, 2),
            "abs_lon": round(norm360(asc_lon + 180), 3),
        },
        "imum_coeli": {
            "sign": SIGNS[(int(mc_lon // 30) + 6) % 12],
            "deg_in_sign": round(mc_deg, 2),
            "abs_lon": round(norm360(mc_lon + 180), 3),
        },
        "chart_ruler": SIGN_DATA[asc_sign]["ruler"],
        "planets": planets,
        "houses": whole_sign_houses(asc_lon),
        "aspects": compute_aspects(lons)[:24],
        "element_balance": elem,
        "modality_balance": mod,
        "dominant_element": max(elem, key=elem.__getitem__),
        "lacking_element": min(elem, key=elem.__getitem__),
    }


def equal_houses(asc_lon: float) -> dict[int, dict[str, Any]]:
    """Equal houses: 30° each, starting from the exact ascendant degree."""
    houses = {}
    for hnum in range(1, 13):
        cusp_lon = norm360(asc_lon + (hnum - 1) * 30)
        sign, _, deg = sign_of(cusp_lon)
        houses[hnum] = {
            "sign": sign,
            "cusp_degree": round(deg, 2),
            "abs_lon": round(cusp_lon, 3),
            "ruler": SIGN_DATA[sign]["ruler"],
            "meaning": HOUSE_MEANINGS[hnum],
        }
    return houses


def anatomy_chart(planets_block: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Body regions emphasised by a Western planet block (medical astrology).

    Saturn or Mars in fall/detriment flags its sign's region as afflicted.
    """
    body_map = {}
    afflicted_regions = []
    for planet, data in planets_block.items():
        sign = data.get("sign")
        info = ANATOMY.get(sign, {}) if sign else {}
        if not info:
            continue
        body_map[planet] = {
            "sign": sign,
            "region": info["region"],
            "system": info["system"],
            "house": data.get("house"),
        }
        if planet in ("Saturn", "Mars") and data.get("dignity") in (
            "fall",
            "detriment",
        ):
            afflicted_regions.append({"planet": planet, "sign": sign, "region": info["region"]})
    return {
        "body_regions": body_map,
        "afflicted_regions": afflicted_regions,
        "surgery_avoidance_note": (
            "Medical astrology rule: avoid elective surgery when the Moon "
            "transits the sign ruling the body part (e.g. don't operate on "
            "the throat when Moon is in Taurus). Also avoid during lunar "
            "eclipses, and prefer Moon in a fixed sign for stable outcomes."
        ),
    }
