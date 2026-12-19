"""astro_engine — deterministic Western, Vedic and BaZi chart calculations.

Pure standard library (Python 3.10+); no third-party ephemeris is used.

    >>> from astro_engine import calculate_full_profile
    >>> chart = calculate_full_profile({"year": 1990, "month": 6, "day": 15,
    ...     "hour": 14, "minute": 30, "lat": 40.71, "lng": -74.0, "tz": "America/New_York"})

Every mode goes through :func:`calculate_full_profile`; the building blocks
below are exported for direct use.
"""

from __future__ import annotations

from . import clock
from .angles import midpoint_lon, norm180, norm360
from .bazi.chart import bazi_chart, tai_sui, ten_god
from .ephemeris import (
    ascendant_mc,
    ayanamsha_lahiri,
    body_longitudes,
    gmst_deg,
    jd_to_datetime,
    julian_day,
    obliquity,
    tropical_longitudes,
)
from .inputs import normalize_birth, to_utc
from .numerology import numerology
from .planets import dignity_western
from .profile import MODES, calculate_full_profile, event_chart
from .vedic.chart import vedic_chart, vimshottari
from .vedic.panchang import panchang_elements
from .vedic.specialty import kaalsarpa_dosha, mangal_dosha, namakaran
from .vedic.vargas import navamsa_chart, varga_chart
from .western.chart import anatomy_chart, compute_aspects, equal_houses, western_chart
from .western.patterns import detect_aspect_patterns
from .western.points import (
    black_moon_lilith,
    compute_arabic_parts,
    fixed_star_conjunctions,
    moon_phase,
    part_of_fortune,
    upcoming_moon_phases,
    vertex,
)
from .western.relationships import compatibility_score, composite_chart, synastry
from .western.specialty import astrocartography, horary, planetary_hours
from .western.timing import (
    life_phase,
    lunar_return,
    planetary_return,
    secondary_progressions,
    solar_return,
    transit_to_natal_aspects,
    transits,
)
from .zodiac import SIGNS, sign_of, whole_sign_house

__version__ = "2.5.0"

__all__ = [
    "MODES",
    "SIGNS",
    "__version__",
    "anatomy_chart",
    "ascendant_mc",
    "astrocartography",
    "ayanamsha_lahiri",
    "bazi_chart",
    "black_moon_lilith",
    "body_longitudes",
    "calculate_full_profile",
    "clock",
    "compatibility_score",
    "composite_chart",
    "compute_arabic_parts",
    "compute_aspects",
    "detect_aspect_patterns",
    "dignity_western",
    "equal_houses",
    "event_chart",
    "fixed_star_conjunctions",
    "gmst_deg",
    "horary",
    "jd_to_datetime",
    "julian_day",
    "kaalsarpa_dosha",
    "life_phase",
    "lunar_return",
    "mangal_dosha",
    "midpoint_lon",
    "moon_phase",
    "namakaran",
    "navamsa_chart",
    "norm180",
    "norm360",
    "normalize_birth",
    "numerology",
    "obliquity",
    "panchang_elements",
    "part_of_fortune",
    "planetary_hours",
    "planetary_return",
    "secondary_progressions",
    "sign_of",
    "solar_return",
    "synastry",
    "tai_sui",
    "ten_god",
    "to_utc",
    "transit_to_natal_aspects",
    "transits",
    "tropical_longitudes",
    "upcoming_moon_phases",
    "varga_chart",
    "vedic_chart",
    "vertex",
    "vimshottari",
    "western_chart",
    "whole_sign_house",
]
