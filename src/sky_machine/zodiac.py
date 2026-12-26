"""The twelve signs and whole-sign house arithmetic."""

from __future__ import annotations

from .angles import norm360

SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]


def sign_of(lon: float) -> tuple[str, int, float]:
    """``(sign name, sign index 0-11, degree within sign rounded to 3 dp)``."""
    idx = int(norm360(lon) // 30)
    return SIGNS[idx], idx, round(norm360(lon) % 30, 3)


def whole_sign_house(planet_lon: float, asc_lon: float) -> int:
    """House number 1-12 counting whole signs from the ascendant's sign."""
    asc_sign = int(norm360(asc_lon) // 30)
    p_sign = int(norm360(planet_lon) // 30)
    return ((p_sign - asc_sign) % 12) + 1
