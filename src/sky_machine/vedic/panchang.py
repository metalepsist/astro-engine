"""The five limbs of the Vedic almanac: tithi, nakshatra, yoga and karana (vara omitted)."""

from __future__ import annotations

from typing import Any

from ..angles import norm360
from ..ephemeris import ayanamsha_lahiri, body_longitudes
from .data import (
    KARANA_NATURE,
    KARANAS,
    NAK_ARC,
    NAKSHATRAS,
    SOLAR_YOGAS,
    TITHI_NAMES,
    YOGA_NATURE,
)


def karana_name(karana_index: int) -> str:
    """Name of half-tithi ``karana_index`` (0-59, i.e. Sun-Moon elongation // 6°).

    0 is Kimstughna (first half of Shukla Pratipada); 1-56 cycle through the
    seven movable karanas (Bava … Vishti) eight times; 57-59 are the fixed
    Shakuni, Chatushpada and Naga (second half of Krishna Chaturdashi and the
    two halves of Amavasya).
    """
    if karana_index == 0:
        return KARANAS[10]  # Kimstughna
    if karana_index <= 56:
        return KARANAS[(karana_index - 1) % 7]  # movable karanas
    return KARANAS[7 + (karana_index - 57)]  # Shakuni, Chatushpada, Naga


def panchang_elements(jd: float) -> dict[str, Any]:
    """Tithi, nakshatra, yoga and karana at ``jd``."""
    lons, _, _ = body_longitudes(jd)
    ayan = ayanamsha_lahiri(jd)
    sun_lon = lons["Sun"]
    moon_lon = lons["Moon"]

    tithi_val = norm360(moon_lon - sun_lon)
    tithi_index = int(tithi_val / 12)  # 0-29
    paksha = "Shukla" if tithi_index < 15 else "Krishna"
    tithi_num = tithi_index + 1 if tithi_index < 15 else tithi_index - 14
    tithi_name = TITHI_NAMES[min(tithi_num - 1, 14)]

    karana = karana_name(int(tithi_val / 6))

    moon_lon_sid = norm360(moon_lon - ayan)
    yoga_lon = norm360(moon_lon_sid + norm360(sun_lon - ayan))
    yoga_name = SOLAR_YOGAS[int(yoga_lon / (360.0 / 27)) % 27]

    nk = NAKSHATRAS[int(moon_lon_sid // NAK_ARC) % 27]
    return {
        "tithi": {
            "num": tithi_num,
            "name": tithi_name,
            "paksha": paksha,
            "note": f"{paksha} Paksha, Tithi {tithi_num} ({tithi_name})",
        },
        "nakshatra": {
            "name": nk["name"],
            "lord": nk["lord"],
            "pada": int((moon_lon_sid % NAK_ARC) // (NAK_ARC / 4)) + 1,
        },
        "yoga": {
            "name": yoga_name,
            "nature": YOGA_NATURE.get(yoga_name, ""),
            "note": "Sun-Moon combined longitude determines the Yoga",
        },
        "karana": {
            "name": karana,
            "nature": KARANA_NATURE.get(karana, ""),
            "note": f"Half-tithi Karana: {karana}",
        },
    }
