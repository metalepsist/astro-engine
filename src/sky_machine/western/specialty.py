"""Specialty techniques: planetary hours, astrocartography and horary."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from ..angles import cosd, norm180, norm360, sind
from ..ephemeris import (
    ascendant_mc,
    body_longitude,
    body_longitudes,
    is_day_chart,
    jd_to_datetime,
    julian_day,
    obliquity,
    sidereal_time,
    tropical_longitudes,
)
from ..planets import SEVEN_PLANETS, TEN_PLANETS
from ..zodiac import SIGNS, sign_of, whole_sign_house
from .data import SIGN_DATA

CHALDEAN_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]

_LINE_THEMES = {
    "Sun": "identity, vitality, leadership, visibility, the father",
    "Moon": "emotions, home, mother, the public, nurture, fluctuations",
    "Mercury": "communication, learning, commerce, travel, writing",
    "Venus": "love, art, beauty, money, attraction, partnership",
    "Mars": "drive, conflict, action, athletic, accidents, sex",
    "Jupiter": "expansion, luck, faith, higher learning, travel, opportunity",
    "Saturn": "discipline, restriction, hard work, karma, time, loneliness",
    "Uranus": "sudden change, awakening, freedom, disruption, innovation",
    "Neptune": "dreams, dissolution, spirituality, escapism, confusion",
    "Pluto": "transformation, power, death/rebirth, obsession, shadow",
    "North Node": "destiny, growth edge, the unfamiliar, karmic pull",
    "South Node": "past life, comfort zone, release, innate skill",
    "Chiron": "wound, healing, the wounded-healer vocation, teaching through pain",
}


#: Planet ruling each weekday, Monday first; it also rules the first hour after that day's sunrise.
DAY_RULERS = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]
_SUNRISE_ALTITUDE = -0.833  # refraction and the Sun's radius


def _sun_event(day: int, lng: float, lat: float, side: int) -> tuple[float, bool]:
    """``(JD, happens)`` of sunrise (``side`` -1) or sunset (1) on local day number ``day`` (JDN).

    Without a sunrise or sunset the time is that of the Sun's lowest or highest point, 12 or 0 hours
    from noon.
    """
    jd = day - lng / 360 + side * 0.25
    happens = True
    for _ in range(6):
        eps = obliquity(jd - 2451543.5)
        sun = body_longitude("Sun", jd)
        dec = math.asin(sind(eps) * sind(sun))
        cos_ha = (sind(_SUNRISE_ALTITUDE) - sind(lat) * math.sin(dec)) / max(1e-9, cosd(lat) * math.cos(dec))
        happens = -1 <= cos_ha <= 1
        wanted = side * math.degrees(math.acos(max(-1.0, min(1.0, cos_ha))))
        noon = day - lng / 360
        hour_angle = norm180(sidereal_time(noon) + lng - ra_from_lon(sun, eps))
        jd = noon + (wanted - hour_angle) / 360.98564736629
    return jd, happens


def planetary_hours(jd: float, lat: float, lng: float) -> dict[str, Any]:
    """Chaldean planetary hours of the planetary day (sunrise to sunrise) in which ``jd`` falls.

    Day and night are each split into 12 unequal hours. The weekday is that of the sunrise, by the
    local mean time of ``lng``.
    """
    day = math.floor(jd + lng / 360 + 0.5)  # Julian day number of the local date
    if jd < _sun_event(day, lng, lat, -1)[0]:
        day -= 1
    (sunrise, rises), (sunset, sets) = (_sun_event(day, lng, lat, side) for side in (-1, 1))
    next_sunrise, rises_again = _sun_event(day + 1, lng, lat, -1)
    weekday = day % 7  # JDN 0 was a Monday
    first = CHALDEAN_ORDER.index(DAY_RULERS[weekday])
    hours: list[dict[str, Any]] = []
    current = 24
    for h in range(24):
        is_day = h < 12
        begin, length = (sunrise, sunset - sunrise) if is_day else (sunset, next_sunrise - sunset)
        start = begin + length * (h % 12) / 12
        if start <= jd and length > 0:
            current = h + 1
        hours.append(
            {
                "hour": h + 1,
                "ruler": CHALDEAN_ORDER[(first + h) % 7],
                "is_daytime": is_day,
                "approx_duration_min": round(length * 120),
                "start_utc": jd_to_datetime(start).strftime("%Y-%m-%d %H:%M"),
            }
        )

    def h_m(days: float) -> str:
        minutes = round(days * 1440)
        return f"{minutes // 60}h {minutes % 60}m"

    out = {
        "date_utc": jd_to_datetime(jd).strftime("%Y-%m-%d"),
        "planetary_day": jd_to_datetime(float(day)).strftime("%Y-%m-%d"),
        "weekday_ruler": DAY_RULERS[weekday],
        "sunrise_approx_utc": jd_to_datetime(sunrise).strftime("%H:%M"),
        "sunset_approx_utc": jd_to_datetime(sunset).strftime("%H:%M"),
        "day_length": h_m(sunset - sunrise),
        "night_length": h_m(next_sunrise - sunset),
        "current_hour": {"hour": current, "ruler": hours[current - 1]["ruler"]},
        "hours": hours,
        "note": (
            "Planetary hours follow the Chaldean sequence. Day hours run sunrise-to-sunset, "
            "night hours sunset-to-sunrise. The hour ruler colors the energy of actions taken "
            "in that hour."
        ),
    }
    if not (rises and sets and rises_again):
        out["warning"] = (
            "the Sun does not rise or set here on this date, so planetary hours are not defined; "
            "the times are only nominal"
        )
    return out


def ra_from_lon(lon_deg: float, eps_deg: float) -> float:
    """Right ascension (deg) of an ecliptic longitude at obliquity ``eps_deg``."""
    lam = math.radians(lon_deg)
    eps = math.radians(eps_deg)
    return math.degrees(math.atan2(math.sin(lam) * math.cos(eps), math.cos(lam))) % 360.0


def astrocartography(jd: float, lat: float, lng: float) -> dict[str, Any]:
    """Planet lines for relocation astrology.

    For every body: the geographic longitudes (0-360, counted east) where it was on the MC and IC at
    ``jd``, and where its curved ASC and DSC lines cross latitude ``lat`` (the birthplace), or None if
    it neither rises nor sets that far from the equator. Bodies are taken to lie on the ecliptic, which
    shifts the lines of Pluto and the Moon by some degrees. ``lng`` does not affect the result.
    """
    lons, _, backend = body_longitudes(jd)
    eps = obliquity(jd - 2451543.5)
    gmst = sidereal_time(jd)
    out: dict[str, Any] = {
        "_meta": {
            "backend": backend,
            "interpretation_note": (
                "Planet lines: where a planet is angular (MC=career, IC=home/roots, "
                "ASC=identity, DSC=relationships) at the moment of birth. Living under "
                "a line tends to activate that planet's themes; difficult planets "
                "(Saturn, Pluto, Chiron, South Node) are felt as tests, benefics "
                "(Jupiter, Venus, Sun) as gifts. Latitude matters as well as longitude."
            ),
        }
    }
    for p, lon in lons.items():
        mc_lng = norm360(ra_from_lon(lon, eps) - gmst)
        ic_lng = norm360(mc_lng + 180)
        dec_deg = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lon))))
        cos_ha = -math.tan(math.radians(lat)) * math.tan(math.radians(dec_deg))
        half_arc = math.degrees(math.acos(cos_ha)) if abs(cos_ha) <= 1 else None
        out[p] = {
            "mc_longitude": round(mc_lng, 2),
            "ic_longitude": round(ic_lng, 2),
            "ascendant_band": {
                "longitude": None if half_arc is None else round(norm360(mc_lng - half_arc), 2),
                "at_latitude": lat,
                "latitude_hint_deg": round(dec_deg, 2),
                "note": "the ASC line is a curve; longitude is where it crosses at_latitude, "
                "latitude_hint_deg is the planet's declination",
            },
            "descendant_band": {
                "longitude": None if half_arc is None else round(norm360(mc_lng + half_arc), 2),
                "at_latitude": lat,
                "latitude_hint_deg": round(dec_deg, 2),
            },
            "themes": _LINE_THEMES.get(p, ""),
        }
    return out


def _moon_void_of_course(jd: float, lons: dict[str, float]) -> bool:
    """True if the Moon perfects no major (Ptolemaic) aspect to another planet before leaving its sign."""
    to_go = 30 - lons["Moon"] % 30
    leaves = jd
    for _ in range(8):
        moved = norm180(body_longitude("Moon", leaves) - lons["Moon"])
        leaves += (to_go - moved) / 13.2
    later = tropical_longitudes(leaves)
    for p in TEN_PLANETS:
        if p == "Moon":
            continue
        now = norm360(lons["Moon"] - lons[p])
        gained = norm360(later["Moon"] - later[p] - now)  # the Moon outruns every planet
        if any(0 < angle - now <= gained for angle in (60, 90, 120, 180, 240, 270, 300, 360)):
            return False
    return True


def horary(question_utc: datetime, lat: float, lng: float, question_text: str = "") -> dict[str, Any]:
    """Chart of the moment a question is asked, with a few classical horary signals.

    The question itself is not interpreted; map it to a house and read that
    house's ruler and the Moon's next aspect.
    """
    jd = julian_day(question_utc)
    lons, speed, backend = body_longitudes(jd)
    asc_lon, _ = ascendant_mc(jd, lat, lng)
    voc = _moon_void_of_course(jd, lons)
    hours = planetary_hours(jd, lat, lng)
    asc_sign = SIGNS[int(asc_lon // 30)]
    return {
        "system": "Horary / Prasna (chart of the moment)",
        "question_text": question_text,
        "question_utc": question_utc.strftime("%Y-%m-%d %H:%M:%S"),
        "ascendant": asc_sign,
        "ascendant_ruler": SIGN_DATA[asc_sign]["ruler"],
        "moon": {
            "sign": SIGNS[int(lons["Moon"] // 30)],
            "house_in_horary": whole_sign_house(lons["Moon"], asc_lon),
            "void_of_course": voc,
            "interpretation": (
                "Nothing will come of the matter."
                if voc
                else "Moon is applying to an aspect — the matter proceeds."
            ),
        },
        "day_chart": is_day_chart(lons["Sun"], asc_lon),
        "weekday_ruler": hours["weekday_ruler"],
        "planetary_hour_ruler": hours["current_hour"]["ruler"],
        "big_six": {
            p: {
                "sign": sign_of(lons[p])[0],
                "house": whole_sign_house(lons[p], asc_lon),
                "retrograde": (speed.get(p, 0) < 0),
            }
            for p in SEVEN_PLANETS
        },
        "_meta": {
            "backend": backend,
            "note": (
                "Horary is the most interpretive branch. Use this as "
                "guidance, not a guarantee. The agent should map the "
                "querent's question to a house (1=self, 2=money, "
                "3=communication, 4=home/land, 5=children/creativity, "
                "7=partnership, 8=others' money/death, 9=travel/law, "
                "10=career, 11=gains, 12=hidden/loss) and read the "
                "ruler of that house, plus Moon's applying aspect, for "
                "the answer."
            ),
        },
    }
