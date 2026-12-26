"""The Vedic (Jyotisha) rashi chart, Vimshottari dasha and classical yogas."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ..angles import norm360
from ..clock import now
from ..ephemeris import ascendant_mc, ayanamsha_lahiri, body_longitudes, julian_day
from ..planets import GRAHAS, planet_block
from ..zodiac import SIGNS, sign_of
from .data import (
    DASHA_SEQ,
    DASHA_TOTAL,
    DASHA_YEARS,
    EXALT_SIGN,
    GRAHA_KARAKAS,
    NAK_ARC,
    NAKSHATRAS,
    PADA_ARC,
    RASHI_LORDS,
    VEDIC_HOUSE,
)

# Jyotisha's traditional graha order (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn).
_KARAKA_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

_SADE_SATI_PHASES = {
    11: "rising (Saturn in the sign before your Moon sign)",
    0: "peak (Saturn transiting your natal Moon sign directly)",
    1: "setting (Saturn in the sign after your Moon sign)",
}


def vedic_chart(
    jd: float, lat: float, lng: float, birth_dt: datetime, time_known: bool = True
) -> dict[str, Any]:
    """Sidereal (Lahiri) chart with lagna, nakshatra, atmakaraka, Sade Sati, dashas, yogas.

    Without a birth time the sidereal Sun stands in for the lagna.
    """
    lons, speed, _ = body_longitudes(jd)
    ayan = ayanamsha_lahiri(jd)
    if time_known:
        asc_lon, _ = ascendant_mc(jd, lat, lng, ayan)
    else:
        asc_lon = norm360(lons["Sun"] - ayan)
    planets = planet_block(lons, speed, asc_lon, GRAHAS, ayan=ayan, vedic=True)
    planets["Rahu"] = planets.pop("North Node")
    planets["Ketu"] = planets.pop("South Node")
    lagna_sign, _, lagna_deg = sign_of(asc_lon)
    moon_lon = norm360(lons["Moon"] - ayan)
    moon_sign = sign_of(moon_lon)[0]
    nk = NAKSHATRAS[int(moon_lon // NAK_ARC) % 27]
    pada = int((moon_lon % NAK_ARC) // PADA_ARC) + 1

    # Atmakaraka: the graha furthest through its sign (Rahu/Ketu excluded)
    atma_candidates = {p: planets[p]["deg_in_sign"] for p in _KARAKA_ORDER}
    atmakaraka = max(atma_candidates, key=atma_candidates.__getitem__)

    # Sade Sati: today's sidereal Saturn within one sign of the natal Moon sign
    today_jd = julian_day(now())
    current_sat_lon = norm360(body_longitudes(today_jd)[0]["Saturn"] - ayanamsha_lahiri(today_jd))
    sade_sati_phase = _SADE_SATI_PHASES.get(
        (SIGNS.index(sign_of(current_sat_lon)[0]) - SIGNS.index(moon_sign)) % 12
    )

    # Tithi (lunar day) from the tropical Sun-Moon elongation
    tithi_index = int(((lons["Moon"] - lons["Sun"]) % 360) / 12) + 1
    paksha = "Shukla" if tithi_index <= 15 else "Krishna"
    tithi_num = tithi_index if tithi_index <= 15 else tithi_index - 15

    return {
        "tithi": f"{paksha} Paksha, Tithi {tithi_num}",
        "system": "Vedic / Jyotisha — Lahiri sidereal, whole-sign (rashi) houses",
        "ayanamsha_deg": round(ayan, 4),
        "lagna": {
            "sign": lagna_sign,
            "deg_in_sign": lagna_deg,
            "lord": RASHI_LORDS[lagna_sign],
        },
        "janma_rashi": {"sign": moon_sign},
        "janma_nakshatra": {
            "name": nk["name"],
            "lord": nk["lord"],
            "deity": nk["deity"],
            "pada": pada,
            "quality": nk["quality"],
        },
        "atmakaraka": {
            "planet": atmakaraka,
            "deg": round(atma_candidates[atmakaraka], 3),
            "note": "Jaimini soul-significator — the planet that has travelled farthest in its sign",
        },
        "sade_sati": {
            "active": sade_sati_phase is not None,
            "phase": sade_sati_phase,
            "note": "Saturn's 7.5-yr transit over natal Moon ±1 sign; challenging but transformative",
        },
        "planets": planets,
        "vimshottari_dasha": vimshottari(moon_lon, birth_dt),
        "yogas": detect_yogas(planets, lagna_sign),
        "house_meanings": VEDIC_HOUSE,
    }


def _is_current(start: datetime, end: datetime) -> bool:
    return start <= now() <= end


def vimshottari(moon_lon: float, birth_dt: datetime) -> dict[str, Any]:
    """Vimshottari maha-dasha timeline (10 periods) and the current antardasha.

    ``moon_lon`` is the sidereal Moon; the first dasha's elapsed share equals
    the Moon's progress through its birth nakshatra.
    """
    lord = NAKSHATRAS[int(moon_lon // NAK_ARC) % 27]["lord"]
    frac_elapsed = (moon_lon % NAK_ARC) / NAK_ARC
    start_idx = DASHA_SEQ.index(lord)
    timeline: list[dict[str, Any]] = []
    cur = birth_dt - timedelta(days=DASHA_YEARS[lord] * frac_elapsed * 365.25)
    for k in range(10):
        L = DASHA_SEQ[(start_idx + k) % 9]
        yrs = DASHA_YEARS[L]
        end = cur + timedelta(days=yrs * 365.25)
        timeline.append(
            {
                "lord": L,
                "start": cur.strftime("%Y-%m-%d"),
                "end": end.strftime("%Y-%m-%d"),
                "years": yrs,
                "is_current": _is_current(cur, end),
            }
        )
        cur = end
    current = next((d for d in timeline if d["is_current"]), None)
    bhukti = antardasha(current["lord"], datetime.strptime(current["start"], "%Y-%m-%d")) if current else []
    return {
        "birth_dasha_lord": lord,
        "current_mahadasha": current,
        "current_antardasha": next((b for b in bhukti if b["is_current"]), None),
        "maha_timeline": timeline,
        "antardasha_in_current_maha": bhukti,
    }


def antardasha(maha_lord: str, maha_start: datetime) -> list[dict[str, Any]]:
    """The nine sub-periods (bhuktis) of a maha-dasha."""
    start_idx = DASHA_SEQ.index(maha_lord)
    maha_years = DASHA_YEARS[maha_lord]
    out: list[dict[str, Any]] = []
    cur = maha_start
    for k in range(9):
        L = DASHA_SEQ[(start_idx + k) % 9]
        end = cur + timedelta(days=maha_years * DASHA_YEARS[L] / DASHA_TOTAL * 365.25)
        out.append(
            {
                "lord": L,
                "start": cur.strftime("%Y-%m-%d"),
                "end": end.strftime("%Y-%m-%d"),
                "is_current": _is_current(cur, end),
            }
        )
        cur = end
    return out


def detect_yogas(planets: dict[str, dict[str, Any]], lagna_sign: str) -> list[dict[str, str]]:
    """A few classical, mechanically checkable yogas (not exhaustive)."""
    yogas = []
    # Gajakesari: Jupiter in a kendra from the Moon (and in a kendra house)
    if "Jupiter" in planets and "Moon" in planets:
        jup, moon = planets["Jupiter"], planets["Moon"]
        from_moon = (SIGNS.index(jup["sign"]) - SIGNS.index(moon["sign"])) % 12
        if jup["house"] in (1, 4, 7, 10) and from_moon in (0, 3, 6, 9):
            yogas.append(
                {
                    "name": "Gajakesari Yoga",
                    "rule": "Jupiter in a kendra (1/4/7/10) from the Moon",
                    "effect": "intelligence, reputation, lasting prosperity, respected influence",
                }
            )
    if planets.get("Sun", {}).get("sign") == planets.get("Mercury", {}).get("sign"):
        yogas.append(
            {
                "name": "Budha-Aditya Yoga",
                "rule": "Sun and Mercury conjoined in the same sign",
                "effect": "sharp intellect, communication skill, administrative talent "
                "(weakened if Mercury combust)",
            }
        )
    if planets.get("Moon", {}).get("sign") == planets.get("Mars", {}).get("sign"):
        yogas.append(
            {
                "name": "Chandra-Mangala Yoga",
                "rule": "Moon and Mars in the same sign",
                "effect": "drive for wealth, emotional intensity, entrepreneurial energy",
            }
        )
    for p in _KARAKA_ORDER:
        if planets.get(p, {}).get("dignity") == "exalted":
            yogas.append(
                {
                    "name": f"{p} exalted",
                    "rule": f"{p} in its sign of exaltation ({EXALT_SIGN[p]})",
                    "effect": f"the significations of {p} ({GRAHA_KARAKAS[p]}) are powerfully expressed",
                }
            )
    return yogas
