"""Vedic divisional charts: Navamsa (D9) and the generic vargas D2-D60."""

from __future__ import annotations

from typing import Any

from ..angles import norm360
from ..ephemeris import ascendant_mc, ayanamsha_lahiri, body_longitudes
from ..planets import GRAHAS, vedic_name
from ..zodiac import SIGNS, sign_of
from .data import ELEMENT_START_SIGN, RASHI_LORDS, VARGAS

_ELEMENT_CYCLE = ["Fire", "Earth", "Air", "Water"]  # element of sign index % 4
_NAVAMSA_ARC = 30.0 / 9.0  # 3°20'


def navamsa_sign_index(sid_lon: float) -> int:
    """D9 sign of a sidereal longitude (Parashari: count padas from the element's start sign).

    Fire signs start from Aries, earth from Capricorn, air from Libra and
    water from Cancer — equivalently the n-th 3°20' pada of the zodiac falls
    in sign ``n % 12``.
    """
    start = ELEMENT_START_SIGN[_ELEMENT_CYCLE[int(sid_lon // 30) % 4]]
    return (start + int((sid_lon % 30) // _NAVAMSA_ARC)) % 12


def navamsa_lon(sid_lon: float) -> float:
    """Longitude in the D9 chart: navamsa sign plus the pada's 3°20' stretched to 30°."""
    return navamsa_sign_index(sid_lon) * 30 + ((sid_lon % 30) % _NAVAMSA_ARC) * 9.0


def navamsa_chart(jd: float, lat: float, lng: float, time_known: bool = True) -> dict[str, Any]:
    """Navamsa (D9) placements of the nine grahas, vargottama flags and the D9 lagna.

    The navamsa lagna comes from the sidereal ascendant, so it needs the birth
    time; without it the lagna is reported as unavailable (``sign: None``).
    """
    lons, _, _ = body_longitudes(jd)
    ayan = ayanamsha_lahiri(jd)
    planets = {}
    for nm in GRAHAS:
        sid_lon = norm360(lons[nm] - ayan)
        n_lon = navamsa_lon(sid_lon)
        n_sign, _, n_deg = sign_of(n_lon)
        vnm = vedic_name(nm)
        is_vargottama = sign_of(sid_lon)[0] == n_sign
        planets[vnm] = {
            "sign": n_sign,
            "deg_in_sign": round(n_deg, 2),
            "abs_lon": round(n_lon, 3),
            "rashi_lord": RASHI_LORDS[n_sign],
            "vargottama": is_vargottama,
            "vargottama_note": (
                f"{vnm} is vargottama (same sign in D1 and D9) — its strength is amplified."
                if is_vargottama
                else ""
            ),
        }
    if time_known:
        asc_sid, _ = ascendant_mc(jd, lat, lng, ayan)
        d9_sign, _, d9_deg = sign_of(navamsa_lon(asc_sid))
        lagna: dict[str, Any] = {
            "sign": d9_sign,
            "deg_in_sign": round(d9_deg, 2),
            "rashi_lord": RASHI_LORDS[d9_sign],
            "note": "Navamsa Ascendant: D9 sign of the sidereal (Lahiri) Ascendant",
        }
    else:
        lagna = {
            "sign": None,
            "available": False,
            "note": (
                "birth time unknown — the navamsa lagna changes every ~13 minutes and cannot be determined"
            ),
        }
    return {
        "system": "Navamsa (D9) — Vedic Divisional Chart",
        "note": (
            "The Navamsa is the 'soul chart' — it reveals the inner strength of each planet and "
            "the dharmic path. Vargottama planets (same sign in D1 and D9) are powerfully "
            "strengthened."
        ),
        "navamsa_lagna": lagna,
        "planets": planets,
        "vargottama_count": sum(1 for p in planets.values() if p["vargottama"]),
    }


def _varga_sign_index(sid_lon: float, part_arc: float) -> int:
    """Divisional sign: count parts from the element's starting sign."""
    start = ELEMENT_START_SIGN[_ELEMENT_CYCLE[int(sid_lon // 30) % 4]]
    return (start + int((sid_lon % 30) / part_arc)) % 12


def varga_chart(
    jd: float, varga: str, lat: float = 0, lng: float = 0, time_known: bool = True
) -> dict[str, Any]:
    """Divisional chart ``varga`` (``"D2"`` … ``"D60"``, case-insensitive).

    Every varga uses the same element-based counting; an unsupported name
    returns ``{"error": ...}``.
    """
    lons, _, backend = body_longitudes(jd)
    ayan = ayanamsha_lahiri(jd)
    if time_known:
        asc_lon, _ = ascendant_mc(jd, lat, lng, ayan)
    else:
        asc_lon = norm360(lons["Sun"] - ayan)
    v = varga.upper()
    if v not in VARGAS:
        return {"error": f"Varga {v} not supported. Available: {list(VARGAS.keys())}"}
    info = VARGAS[v]
    part_arc = 30.0 / info["divisions"]
    varga_lons = {}
    for nm in GRAHAS:
        sid_lon = norm360(lons[nm] - ayan)
        idx = _varga_sign_index(sid_lon, part_arc)
        deg = (sid_lon % 30) % part_arc
        varga_lons[nm] = {
            "longitude": round(idx * 30 + deg, 3),
            "sign": SIGNS[idx],
            "degree_in_sign": round(deg, 2),
        }
    return {
        "system": f"Varga {v} ({info['name']})",
        "note": info["meaning"],
        "varga": v,
        "divisions": info["divisions"],
        "varga_lagna": SIGNS[_varga_sign_index(asc_lon, part_arc)],
        "planets": varga_lons,
        "backend": backend,
    }
