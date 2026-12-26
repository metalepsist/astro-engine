"""Calculated points (lots, Vertex, Lilith), fixed stars and the lunar phase."""

from __future__ import annotations

from typing import Any

from ..angles import atan2d, cosd, norm180, norm360, sind
from ..ephemeris import (
    body_longitude,
    body_longitudes,
    equinox_shift,
    jd_to_datetime,
    obliquity,
    sidereal_time,
)
from ..zodiac import sign_of
from .data import ARABIC_PARTS, FIXED_STARS

SYNODIC_MONTH = 29.53059
_PRECESSION_PER_DAY = 50.29 / 3600 / 365.25  # degrees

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
    ramc = norm360(sidereal_time(jd) + lng)
    # tan λ = -cos RAMC / (cos ε · sin RAMC - sin ε · cot φ), multiplied through by sin φ
    num = -cosd(ramc) * sind(lat)
    den = cosd(eps) * sind(ramc) * sind(lat) - sind(eps) * cosd(lat)
    v_lon = norm360(atan2d(num, den))
    # of the two opposite points, the one west of the meridian
    right_ascension = atan2d(sind(v_lon) * cosd(eps), cosd(v_lon))
    if sind(ramc - right_ascension) < 0:
        v_lon = norm360(v_lon + 180)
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
    # Meeus, Astronomical Algorithms, ch. 50: mean longitude of the lunar perigee, plus 180°
    T = (jd - 2451545.0) / 36525.0
    lilith_lon = norm360(83.3532465 + 4069.0137287 * T - 0.0103200 * T * T + 180 + equinox_shift(jd))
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


def fixed_star_conjunctions(
    lons: dict[str, float], max_orb: float = 2.0, jd: float | None = None
) -> list[dict[str, Any]]:
    """Planets within ``max_orb`` degrees of one of the 23 fixed stars, tightest first.

    ``jd`` moves the stars by precession to the date of the chart; without it they stand at J2000.
    """
    results: list[dict[str, Any]] = []
    moved = 0.0 if jd is None else (jd - 2451545.0) * _PRECESSION_PER_DAY
    for star, data in FIXED_STARS.items():
        for planet, p_lon in lons.items():
            if planet in ("North Node", "South Node", "Chiron"):
                continue
            diff = abs(norm180(data["lon"] + moved - p_lon))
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
    """The next ``count`` new moons, quarters and full moons after ``jd``, in order."""

    def elongation(at: float) -> float:
        return norm360(body_longitude("Moon", at) - body_longitude("Sun", at))

    results: list[dict[str, Any]] = []
    quarter = int(elongation(jd) // 90) + 1
    at = jd
    for step in range(count):
        target = (quarter + step) % 4 * 90.0
        at += norm360(target - elongation(at)) * SYNODIC_MONTH / 360
        for _ in range(20):  # the Moon's speed varies by 15%, so this settles quickly
            error = norm180(target - elongation(at))
            at += error * SYNODIC_MONTH / 360
            if abs(error) < 1e-5:
                break
        results.append(
            {
                "phase": _MAJOR_PHASES[target],
                "date_utc": jd_to_datetime(at).strftime("%Y-%m-%d %H:%M"),
                "julian_day": round(at, 4),
            }
        )
    return results
