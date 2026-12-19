"""Specialty techniques: planetary hours, astrocartography and horary."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from ..angles import norm360
from ..ephemeris import (
    ascendant_mc,
    body_longitudes,
    gmst_deg,
    jd_to_datetime,
    julian_day,
    obliquity,
    tropical_longitudes,
)
from ..planets import SEVEN_PLANETS, TEN_PLANETS
from ..zodiac import SIGNS, sign_of, whole_sign_house
from .data import ASPECTS, SIGN_DATA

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


def planetary_hours(jd: float, lat: float, lng: float) -> dict[str, Any]:
    """Chaldean planetary hours for the UTC day of ``jd`` at latitude ``lat``.

    Day and night are each split into 12 unequal hours from an approximate
    sunrise (Sun's declination + hour angle). ``lng`` is not used.
    """
    dt_utc = jd_to_datetime(jd)
    weekday = dt_utc.weekday()
    obliquity_rad = math.radians(23.4393 - 0.0130 * ((jd - 2451545.0) / 36525.0))
    sun_lon = tropical_longitudes(jd)["Sun"]
    sun_dec = math.asin(math.sin(obliquity_rad) * math.sin(math.radians(sun_lon)))
    cos_ha_rise = max(-1, min(1, -math.tan(math.radians(lat)) * math.tan(sun_dec)))
    ha_rise = math.degrees(math.acos(cos_ha_rise))
    day_length_hours = 2 * ha_rise / 15.0
    night_length_hours = 24.0 - day_length_hours
    sunrise_offset = 12.0 - ha_rise / 15.0
    sunrise_h = int(sunrise_offset)
    sunrise_m = int((sunrise_offset - sunrise_h) * 60)
    hours = []
    for h in range(24):
        is_day = h < 12
        hour_len = (day_length_hours if is_day else night_length_hours) / 12.0
        hours.append(
            {
                "hour": h + 1,
                "ruler": CHALDEAN_ORDER[(weekday + h) % 7],
                "is_daytime": is_day,
                "approx_duration_min": round(hour_len * 60),
            }
        )
    return {
        "date_utc": dt_utc.strftime("%Y-%m-%d"),
        "weekday_ruler": CHALDEAN_ORDER[weekday],
        "sunrise_approx_utc": f"{sunrise_h:02d}:{sunrise_m:02d}",
        "day_length": f"{int(day_length_hours)}h {int((day_length_hours % 1) * 60)}m",
        "night_length": f"{int(night_length_hours)}h {int((night_length_hours % 1) * 60)}m",
        "hours": hours,
        "note": (
            "Planetary hours follow the Chaldean sequence. Day hours run sunrise-to-sunset, "
            "night hours sunset-to-sunrise. The hour ruler colors the energy of actions taken "
            "in that hour."
        ),
    }


def ra_from_lon(lon_deg: float, eps_deg: float) -> float:
    """Right ascension (deg) of an ecliptic longitude at obliquity ``eps_deg``."""
    lam = math.radians(lon_deg)
    eps = math.radians(eps_deg)
    return math.degrees(math.atan2(math.sin(lam) * math.cos(eps), math.cos(lam))) % 360.0


def astrocartography(jd: float, lat: float, lng: float) -> dict[str, Any]:
    """Planet lines for relocation astrology.

    For every body: the geographic longitudes where it was on the MC and IC at
    ``jd``, and its declination as a latitude hint for the (curved) ASC/DSC
    lines. ``lat``/``lng`` (the birthplace) do not affect the result.
    """
    lons, _, backend = body_longitudes(jd)
    eps = obliquity(jd - 2451543.5)
    gmst = gmst_deg(jd)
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
        out[p] = {
            "mc_longitude": round(mc_lng, 2),
            "ic_longitude": round(ic_lng, 2),
            "ascendant_band": {
                "longitude": round(mc_lng, 2),
                "latitude_hint_deg": round(dec_deg, 2),
                "note": "ASC line is a curve; latitude shown is the planet's declination",
            },
            "descendant_band": {
                "longitude": round(ic_lng, 2),
                "latitude_hint_deg": -round(dec_deg, 2),
            },
            "themes": _LINE_THEMES.get(p, ""),
        }
    return out


def _moon_void_of_course(lons: dict[str, float]) -> bool:
    """True if the Moon perfects no major aspect (+6° orb) before leaving its sign."""
    moon_lon = lons["Moon"]
    moon_to_next = (int(moon_lon // 30) + 1) * 30.0 - moon_lon
    for p, plon in lons.items():
        if p == "Moon" or p not in TEN_PLANETS:
            continue
        for exact, _, _ in ASPECTS.values():
            dist = norm360(norm360(plon + exact) - moon_lon)
            if 0 < dist < moon_to_next + 6:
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
    # simplified day/night test: Sun in the half of the zodiac behind the ascendant
    is_day_chart = (lons["Sun"] > asc_lon - 180) and (lons["Sun"] < asc_lon)
    voc = _moon_void_of_course(lons)
    asc_sign = SIGNS[int(asc_lon // 30)]
    weekday = question_utc.weekday()  # 0 = Monday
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
        "day_chart": is_day_chart,
        "weekday_ruler": CHALDEAN_ORDER[(weekday + 5) % 7],
        "planetary_hour_ruler": CHALDEAN_ORDER[(weekday * 12 + question_utc.hour) % 7],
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
