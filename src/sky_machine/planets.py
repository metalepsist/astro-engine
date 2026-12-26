"""Per-planet blocks (sign, house, dignity, nakshatra) shared by the chart builders."""

from __future__ import annotations

from typing import Any

from .angles import norm360
from .vedic.data import (
    DEBIL_SIGN,
    EXALT_SIGN,
    GRAHA_KARAKAS,
    NAK_ARC,
    NAKSHATRAS,
    PADA_ARC,
    RASHI_LORDS,
)
from .western.data import DIGNITY, PLANET_ARCHETYPES
from .zodiac import sign_of, whole_sign_house

NODES = ("North Node", "South Node")
SEVEN_PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
TEN_PLANETS = SEVEN_PLANETS + ["Uranus", "Neptune", "Pluto"]
#: Bodies that take part in aspect lists.
ASPECT_BODIES = TEN_PLANETS + ["North Node"]
#: Everything the ephemeris returns, in its order.
ALL_BODIES = TEN_PLANETS + ["North Node", "South Node", "Chiron"]
#: The nine grahas of Jyotisha (nodes still under their Western names).
GRAHAS = SEVEN_PLANETS + ["North Node", "South Node"]


def vedic_name(name: str) -> str:
    """Map the lunar nodes to their Vedic names (Rahu/Ketu)."""
    return {"North Node": "Rahu", "South Node": "Ketu"}.get(name, name)


def dignity_western(planet: str, sign: str) -> str:
    """Classical essential dignity of ``planet`` in ``sign`` ("" if peregrine)."""
    dg = DIGNITY.get(planet)
    if not dg:
        return ""
    if sign in dg["rule"]:
        return "domicile (rulership)"
    if sign in dg["exalt"]:
        return "exalted"
    if sign in dg["detri"]:
        return "detriment"
    if sign in dg["fall"]:
        return "fall"
    return ""


def planet_block(
    lons: dict[str, float],
    speed: dict[str, float],
    asc_lon: float,
    names: list[str],
    ayan: float = 0.0,
    vedic: bool = False,
) -> dict[str, dict[str, Any]]:
    """Describe each planet in ``names``; sidereal + nakshatra data when ``vedic``."""
    out = {}
    for nm in names:
        lon = norm360(lons[nm] - ayan)
        sign, _, deg = sign_of(lon)
        # the mean nodes always move backwards
        retro = True if nm in NODES else speed.get(nm, 0) < 0
        block: dict[str, Any] = {
            "sign": sign,
            "deg_in_sign": deg,
            "abs_lon": round(lon, 3),
            "house": whole_sign_house(lon, asc_lon),
            "retrograde": retro,
        }
        if vedic:
            nk = NAKSHATRAS[int(lon // NAK_ARC) % 27]
            vn = vedic_name(nm)
            block.update(
                {
                    "rashi_lord": RASHI_LORDS[sign],
                    "nakshatra": nk["name"],
                    "nakshatra_lord": nk["lord"],
                    "pada": int((lon % NAK_ARC) // PADA_ARC) + 1,
                    "karaka": GRAHA_KARAKAS.get(vn, ""),
                }
            )
            if EXALT_SIGN.get(vn) == sign:
                block["dignity"] = "exalted"
            elif DEBIL_SIGN.get(vn) == sign:
                block["dignity"] = "debilitated"
            elif RASHI_LORDS[sign] == vn:
                block["dignity"] = "own sign"
        else:
            block["archetype"] = PLANET_ARCHETYPES.get(nm, "")
            block["dignity"] = dignity_western(nm, sign)
        out[nm] = block
    return out
