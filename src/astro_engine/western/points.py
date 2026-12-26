"""Calculated points (lots, Vertex, Lilith), fixed stars and the lunar phase."""

from __future__ import annotations

from typing import Any

from ..angles import atan2d, cosd, norm180, norm360, sind, tand
from ..ephemeris import (
    best_longitudes,
    body_longitudes,
    gmst_deg,
    jd_to_datetime,
    obliquity,
)
from ..zodiac import sign_of
from .data import ARABIC_PARTS, FIXED_STARS

SYNODIC_MONTH = 29.53059

# (upper elongation bound, phase name), in order
_PHASES = [
    (45, "New Moon"),
    (90, "Waxing Crescent"),
    (135, "First Quarter"),
    (180, "Waxing Gibbous"),
    (225, "Full Moon"),
    (270, "Waning Gibbous"),
    (315, "Last Quarter"),
    (360, "Waning Crescent"),
]
_PHASE_MEANINGS = {
    "New Moon": "initiation, new beginnings, planting seeds",
    "Waxing Crescent": "setting intentions, building momentum, taking first steps",
    "First Quarter": "crisis in action, commitment, overcoming obstacles",
    "Waxing Gibbous": "refinement, adjustment, perfecting the approach",
    "Full Moon": "culmination, revelation, harvest, illumination",
    "Waning Gibbous": "dissemination, sharing wisdom, gratitude",
    "Last Quarter": "release, letting go, restructuring, forgiveness",
    "Waning Crescent": "surrender, rest, reflection, preparation for renewal",
}
_MAJOR_PHASES = {
    0.0: "New Moon",
    90.0: "First Quarter",
    180.0: "Full Moon",
    270.0: "Last Quarter",
}


def part_of_fortune(
    sun_lon: float, moon_lon: float, asc_lon: float, is_day_chart: bool = True
) -> dict[str, Any]:
    """Lot of Fortune: Asc + Moon − Sun by day, Asc + Sun − Moon by night."""
    if is_day_chart:
        pof = asc_lon + moon_lon - sun_lon
    else:
        pof = asc_lon + sun_lon - moon_lon
    pof = norm360(pof)
    sign, _, deg = sign_of(pof)
    return {
        "longitude": round(pof, 3),
        "sign": sign,
        "degree": round(deg, 2),
        "sect": "day" if is_day_chart else "night",
        "meaning": (
            "The Part of Fortune represents the intersection of spirit (Sun), soul (Moon), "
            "and body (Ascendant) — a point of natural prosperity, joy, and physical "
            "well-being in the chart."
        ),
    }


def vertex(jd: float, lat: float, lng: float) -> dict[str, Any]:
    """The Vertex: western intersection of the prime vertical and the ecliptic."""
    eps = obliquity(jd - 2451543.5)
    ramc = norm360(gmst_deg(jd) + lng)
    # arctan(-cos RAMC / (sin ε · tan φ + cos ε · sin RAMC))
    num = -cosd(ramc)
    den = sind(eps) * tand(lat) + cosd(eps) * sind(ramc)
    v_lon = norm360(atan2d(num, den))
    sign, _, deg = sign_of(v_lon)
    return {
        "longitude": round(v_lon, 3),
        "sign": sign,
        "degree": round(deg, 2),
        "meaning": (
            "The Vertex is the 'electric ascendant' — a point of fated encounters, significant "
            "relationships, and destined events, especially in synastry."
        ),
    }


def black_moon_lilith(jd: float) -> dict[str, Any]:
    """Mean Black Moon Lilith (lunar apogee, ~8.85-year cycle)."""
    T = (jd - 2451545.0) / 36525.0
    lilith_lon = norm360(119.0524 + 406.6057 * T + 0.0107 * T * T)
    sign, _, deg = sign_of(lilith_lon)
    return {
        "longitude": round(lilith_lon, 3),
        "sign": sign,
        "degree_in_sign": round(deg, 2),
        "meaning": (
            "Black Moon Lilith represents the shadow self — repressed desires, primal instincts, "
            "and where one rejects conformity. It reveals where raw authenticity meets social "
            "conditioning."
        ),
    }


def compute_arabic_parts(
    lons: dict[str, float], asc_lon: float, is_day_chart: bool = True
) -> dict[str, dict[str, Any]]:
    """The ten Arabic Parts / Hermetic Lots (A + B − C, reversed by night).

    A part is skipped when one of its bodies is missing from ``lons``.
    """
    sect = "day" if is_day_chart else "night"
    results = {}
    for name, cfg in ARABIC_PARTS.items():
        vals = []
        for key in cfg[sect]:
            if key == "Asc":
                vals.append(asc_lon)
            elif key in lons:
                vals.append(lons[key])
            else:
                break
        if len(vals) == 3:
            part_lon = norm360(vals[0] + vals[1] - vals[2])
            sign, _, deg = sign_of(part_lon)
            results[name] = {
                "longitude": round(part_lon, 3),
                "sign": sign,
                "degree_in_sign": round(deg, 2),
                "sect_used": sect,
                "meaning": cfg["meaning"],
            }
    return results


def fixed_star_conjunctions(lons: dict[str, float], max_orb: float = 2.0) -> list[dict[str, Any]]:
    """Planets within ``max_orb`` degrees of one of the 23 fixed stars, tightest first."""
    results: list[dict[str, Any]] = []
    for star, data in FIXED_STARS.items():
        for planet, p_lon in lons.items():
            if planet in ("North Node", "South Node", "Chiron"):
                continue
            diff = abs(norm180(data["lon"] - p_lon))
            if diff <= max_orb:
                results.append(
                    {
                        "star": star,
                        "planet": planet,
                        "orb": round(diff, 2),
                        "magnitude": data["mag"],
                        "nature": data["nature"],
                        "meaning": data["meaning"],
                    }
                )
    results.sort(key=lambda x: x["orb"])
    return results


def moon_phase(jd: float) -> dict[str, Any]:
    """Phase name (8-fold), illumination %, age in days and Moon sign at ``jd``."""
    lons, _, _ = body_longitudes(jd)
    moon_lon = lons["Moon"]
    elongation = norm360(moon_lon - lons["Sun"])
    age = (elongation / 360.0) * SYNODIC_MONTH
    illumination = (1 - cosd(elongation)) / 2.0
    phase_name = next(name for bound, name in _PHASES if elongation < bound)
    meaning = _PHASE_MEANINGS[phase_name]
    moon_sign, _, moon_deg = sign_of(moon_lon)
    return {
        "phase": phase_name,
        "illumination": round(illumination * 100, 1),
        "age_days": round(age, 2),
        "elongation_deg": round(elongation, 2),
        "moon_sign": moon_sign,
        "moon_degree": moon_deg,
        "cycle_meaning": meaning,
        "note": (
            f"The Moon is in {phase_name} phase at {round(illumination * 100, 1)}% "
            f"illumination in {moon_sign}. {meaning}."
        ),
    }


def upcoming_moon_phases(jd: float, count: int = 4) -> list[dict[str, Any]]:
    """Coarse scan (7-day steps) for the next ``count`` quarter phases after ``jd``.

    A phase is reported when a sample lands within 0.5° of it, so some cycles
    are skipped; each phase name appears at most once.
    """
    results: list[dict[str, Any]] = []
    current_jd = jd
    for _ in range(count * 3):
        if len(results) >= count:
            break
        lons = best_longitudes(current_jd)
        elong = norm360(lons["Moon"] - lons["Sun"])
        for target, name in _MAJOR_PHASES.items():
            diff = norm360(target - elong)
            if diff < 0.5 or diff > 359.5:
                if not any(r["phase"] == name for r in results):
                    results.append(
                        {
                            "phase": name,
                            "date_utc": jd_to_datetime(current_jd).strftime("%Y-%m-%d %H:%M"),
                            "julian_day": round(current_jd, 4),
                        }
                    )
                    break
        current_jd += 7.0
    results.sort(key=lambda x: x["julian_day"])
    return results[:count]
