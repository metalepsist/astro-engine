"""Timing techniques: transits, returns, progressions and age milestones."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..angles import norm180, norm360
from ..clock import age_in_years
from ..ephemeris import (
    ayanamsha_lahiri,
    body_longitude,
    body_longitudes,
    is_precise,
    jd_to_datetime,
    julian_day,
)
from ..inputs import checked_datetime
from ..planets import ASPECT_BODIES
from ..sky.positions import FIRST_YEAR, LAST_YEAR
from ..zodiac import SIGNS, sign_of
from .chart import western_chart
from .data import ASPECTS, NODE_RETURN_AGES, SATURN_RETURN_AGES

#: Saturn's sign relative to the natal Moon sign → Sade Sati phase.
SADE_SATI_PHASES = {11: "rising", 0: "peak", 1: "setting"}

#: Sidereal periods in years.
ORBITAL_PERIODS = {
    "Sun": 1.0,
    "Moon": 0.0748,
    "Mercury": 0.2408,
    "Venus": 0.6152,
    "Mars": 1.881,
    "Jupiter": 11.86,
    "Saturn": 29.46,
    "Uranus": 84.01,
    "Neptune": 164.8,
    "Pluto": 248.0,
    "North Node": 18.61,
    "South Node": 18.61,
    "Chiron": 50.42,
}

#: No body moves faster than this (degrees a day, geocentric).
_MAX_SPEED = {
    "Sun": 1.03,
    "Moon": 15.5,
    "Mercury": 2.3,
    "Venus": 1.3,
    "Mars": 0.85,
    "Jupiter": 0.26,
    "Saturn": 0.15,
    "Uranus": 0.08,
    "Neptune": 0.06,
    "Pluto": 0.06,
    "North Node": 0.054,
    "South Node": 0.054,
    "Chiron": 0.25,
}
#: Years for which the positions of these two can be trusted.
_VALID_YEARS = {"Pluto": (FIRST_YEAR, LAST_YEAR), "Chiron": (1900, 2100)}
_TROPICAL_YEAR = 365.2422


def _next_return(body: str, target: float, start: float, years: float) -> float | None:
    """First JD from ``start`` on at which ``body`` stands at longitude ``target``, within ``years``.

    Each step is too short to jump over the target, so no pass is missed, forward or retrograde.
    """

    def ahead(jd: float) -> float:
        return norm180(body_longitude(body, jd) - target)

    end = start + years * 365.25
    low, before = start, ahead(start)
    while low < end:
        high = low + max(abs(before) / _MAX_SPEED[body], 0.05 if body == "Moon" else 0.5)
        after = ahead(high)
        if before * after <= 0 and abs(before) < 90:
            for _ in range(40):
                mid = (low + high) / 2
                if before * ahead(mid) <= 0:
                    high = mid
                else:
                    low = mid
            return high
        low, before = high, after
    return None


def transits(natal_jd: float, natal_lat: float, natal_lng: float, transit_dt_utc: datetime) -> dict[str, Any]:
    """Slow movers' (and Mars') aspects to the natal chart, plus Sade Sati status.

    Orbs are the full aspect orb for Jupiter/Saturn and at most 4° otherwise. Sade Sati is a Vedic
    technique, so its Moon and Saturn signs are sidereal (Lahiri), as in the Vedic chart.
    """
    natal_lons, _, _ = body_longitudes(natal_jd)
    transit_jd = julian_day(transit_dt_utc)
    t_lons, t_speed, _ = body_longitudes(transit_jd)
    transiting = [
        "Jupiter",
        "Saturn",
        "Uranus",
        "Neptune",
        "Pluto",
        "North Node",
        "Mars",
    ]
    hits: list[dict[str, Any]] = []
    for tp in transiting:
        for npn in ASPECT_BODIES:
            sep = abs(norm180(t_lons[tp] - natal_lons[npn]))
            for asp, (ang, orb, desc) in ASPECTS.items():
                tight = orb if tp in ("Jupiter", "Saturn") else min(orb, 4)
                if abs(sep - ang) <= tight:
                    hits.append(
                        {
                            "transiting": tp,
                            "to_natal": npn,
                            "aspect": asp,
                            "orb": round(abs(sep - ang), 2),
                            "transiting_sign": sign_of(t_lons[tp])[0],
                            "retrograde": t_speed.get(tp, 0) < 0,
                            "meaning": desc,
                        }
                    )
    hits.sort(key=lambda x: x["orb"])

    natal_moon_sign = sign_of(natal_lons["Moon"] - ayanamsha_lahiri(natal_jd))[0]
    sat_sign_idx = sign_of(t_lons["Saturn"] - ayanamsha_lahiri(transit_jd))[1]
    phase = SADE_SATI_PHASES.get((sat_sign_idx - SIGNS.index(natal_moon_sign)) % 12)
    sade_sati: dict[str, Any] = {"active": phase is not None}
    if phase is not None:
        sade_sati["phase"] = phase
    sade_sati.update({"saturn_sign": SIGNS[sat_sign_idx], "moon_sign": natal_moon_sign})

    shown = [
        "Sun",
        "Mercury",
        "Venus",
        "Mars",
        "Jupiter",
        "Saturn",
        "Uranus",
        "Neptune",
        "Pluto",
    ]
    return {
        "transit_date": transit_dt_utc.strftime("%Y-%m-%d"),
        "current_positions": {
            p: {
                "sign": sign_of(t_lons[p])[0],
                "deg": round(t_lons[p] % 30, 2),
                "retrograde": t_speed.get(p, 0) < 0,
            }
            for p in shown
        },
        "aspects_to_natal": hits[:20],
        "sade_sati": sade_sati,
    }


def transit_to_natal_aspects(natal_jd: float, transit_jd: float) -> dict[str, Any]:
    """Every transit-to-natal aspect with impact rating and applying/separating flag."""
    natal_lons, _, _ = body_longitudes(natal_jd)
    trans_lons, trans_speed, _ = body_longitudes(transit_jd)
    results: list[dict[str, Any]] = []
    for t_p in ASPECT_BODIES:
        speed_val = trans_speed.get(t_p, 0)
        for n_p in ASPECT_BODIES:
            sep = abs(norm180(trans_lons[t_p] - natal_lons[n_p]))
            for asp, (ang, orb, desc) in ASPECTS.items():
                d = abs(sep - ang)
                if d > orb:
                    continue
                if speed_val != 0:
                    # applying = the separation shrinks over the next 0.1 day
                    future_sep = abs(norm180(norm360(trans_lons[t_p] + speed_val * 0.1) - natal_lons[n_p]))
                    applying: bool | None = future_sep < sep
                elif asp in ("conjunction", "opposition"):
                    applying = speed_val < 0
                else:
                    applying = None
                if asp in ("conjunction", "opposition", "square") and d < 2:
                    impact = "high"
                elif asp in ("conjunction", "opposition", "square", "trine"):
                    impact = "moderate"
                else:
                    impact = "low"
                results.append(
                    {
                        "transit_planet": t_p,
                        "natal_planet": n_p,
                        "aspect": asp,
                        "orb": round(d, 2),
                        "applying": applying,
                        "impact": impact,
                        "retrograde": speed_val < 0,
                        "meaning": desc,
                    }
                )
    rank = {"high": 0, "moderate": 1, "low": 2}
    results.sort(key=lambda x: (rank[x["impact"]], x["orb"]))
    return {
        "transit_aspects": results[:30],
        "high_impact_count": sum(1 for r in results if r["impact"] == "high"),
        "note": (
            "Transit-to-natal aspects show current planetary weather affecting the natal chart. "
            "High-impact aspects with tight orbs are most significant."
        ),
    }


def solar_return(
    natal_jd: float, target_year: int, lat: float, lng: float, birth_year: int | None = None
) -> dict[str, Any]:
    """Chart for the Sun's return to its natal longitude around the birthday in ``target_year``.

    ``birth_year`` is the local year of birth, which near 1 January can differ from the UTC year
    (the default).
    """
    natal_lons, _, _ = body_longitudes(natal_jd)
    natal_sun_lon = natal_lons["Sun"]
    checked_datetime(target_year, 1, 1, prefix="target_")
    returns = target_year - (jd_to_datetime(natal_jd).year if birth_year is None else birth_year)
    sr_jd = natal_jd + returns * _TROPICAL_YEAR
    for _ in range(8):
        sr_jd += norm180(natal_sun_lon - body_longitude("Sun", sr_jd)) * _TROPICAL_YEAR / 360
    sr_lons, _, _ = body_longitudes(sr_jd)
    return {
        "system": "Solar Return (Western Tropical)",
        "target_year": target_year,
        "return_moment_utc": jd_to_datetime(sr_jd).strftime("%Y-%m-%d %H:%M"),
        "julian_day": round(sr_jd, 5),
        "natal_sun_lon": round(natal_sun_lon, 3),
        "return_sun_lon": round(sr_lons["Sun"], 3),
        "precision": "a few minutes of time" if is_precise(sr_jd) else "a few hours of time",
        "chart": western_chart(sr_jd, lat, lng, True),
        "note": (
            "Solar Return chart: cast for the moment the Sun returns to its exact natal "
            "longitude. Read for annual themes — house placement of the SR Sun shows the "
            "year's focus area."
        ),
    }


def lunar_return(
    natal_jd: float, target_year: int, target_month: int, lat: float, lng: float
) -> dict[str, Any]:
    """Chart for the Moon's first return to its natal longitude in the target month (UTC).

    In the month of birth it is the first return after the birth, which can fall in the next month.
    """
    natal_lons, _, _ = body_longitudes(natal_jd)
    natal_moon_lon = natal_lons["Moon"]
    start = julian_day(checked_datetime(target_year, target_month, 1, prefix="target_"))
    if start <= natal_jd < start + 31:
        start = natal_jd + 1
    lr_jd = _next_return("Moon", natal_moon_lon, start, 1)
    assert lr_jd is not None  # the Moon is back every 27 days
    return {
        "system": "Lunar Return (Western Tropical)",
        "target_year": target_year,
        "target_month": target_month,
        "return_moment_utc": jd_to_datetime(lr_jd).strftime("%Y-%m-%d %H:%M"),
        "natal_moon_lon": round(natal_moon_lon, 3),
        "chart": western_chart(lr_jd, lat, lng, True),
        "note": (
            "Lunar Return chart: cast for the moment the Moon returns to its natal position "
            "(~every 27.3 days). Read for monthly emotional themes and domestic focus."
        ),
    }


def planetary_return(
    natal_jd: float, planet: str, target_year: int, lat: float, lng: float
) -> dict[str, Any]:
    """Chart for when ``planet`` is next back at its natal longitude, from 1 January of ``target_year``.

    A planet that turns retrograde near that point passes it up to three times; this is the first pass
    in the period searched. In the year of birth the search starts after the birth.
    """
    natal_lons, _, _ = body_longitudes(natal_jd)
    if planet not in natal_lons:
        return {"error": f"Planet '{planet}' not available"}
    natal_lon = natal_lons[planet]
    start = julian_day(checked_datetime(target_year, 1, 1, prefix="target_"))
    if start <= natal_jd < start + 366:
        start = natal_jd + 1
    ret_jd = _next_return(planet, natal_lon, start, max(3.0, 1.3 * ORBITAL_PERIODS[planet]))
    if ret_jd is None:
        return {"error": f"no {planet} return found from {target_year} on"}
    first, last = _VALID_YEARS.get(planet, (1, 9999))
    when = jd_to_datetime(ret_jd)
    warning = {}
    if not (first <= when.year <= last and first <= jd_to_datetime(natal_jd).year <= last):
        warning["warning"] = f"{planet} positions are only reliable from {first} to {last}"
    return {
        "system": f"Planetary Return ({planet})",
        "planet": planet,
        "target_year": target_year,
        "return_moment_utc": when.strftime("%Y-%m-%d %H:%M"),
        "natal_longitude": round(natal_lon, 3),
        "orbital_period_years": ORBITAL_PERIODS[planet],
        **warning,
        "chart": western_chart(ret_jd, lat, lng, True),
        "note": (
            f"{planet} return: the moment {planet} returns to its natal position, "
            f"beginning a new {planet} cycle."
        ),
    }


def secondary_progressions(natal_jd: float, target_age: float, lat: float, lng: float) -> dict[str, Any]:
    """Progressed chart for ``target_age`` (one day after birth = one year of life)."""
    prog_chart = western_chart(natal_jd + target_age, lat, lng, True)
    prog_chart["system"] = "Secondary Progressions"
    prog_chart["target_age"] = target_age
    prog_chart["note"] = (
        f"Progressed chart for age {target_age}. Each day after birth equals one year of life. "
        "The progressed Sun, Moon, and Ascendant reveal evolving identity, emotional needs, "
        "and outer persona."
    )
    return prog_chart


def life_phase(birth_dt: datetime) -> dict[str, Any]:
    """Age-based milestones everyone passes (Saturn/Jupiter/nodal returns, Uranus opposition)."""
    age = age_in_years(birth_dt)
    notes = []
    for sr in SATURN_RETURN_AGES:
        if abs(age - sr) <= 2.5:
            notes.append(
                f"Saturn Return (~age {sr}): a structural reckoning — career, commitment, "
                "adulthood; life asks what is built to last."
            )
    for nr in NODE_RETURN_AGES:
        if abs(age - nr) <= 1:
            notes.append(
                f"Nodal Return/Reversal (~age {nr:.0f}): a karmic re-orientation of direction "
                "and relationships."
            )
    if abs(age - 42) <= 2:
        notes.append(
            "Uranus Opposition (~age 40-42): the 'mid-life' awakening — authenticity vs. the life you built."
        )
    if abs(age - 12) <= 1 or abs(age - 24) <= 1 or abs(age - 36) <= 1:
        notes.append("Jupiter Return (~every 12 yrs): a cycle of growth, opportunity and expansion opens.")
    return {"current_age": round(age, 1), "active_milestones": notes}
