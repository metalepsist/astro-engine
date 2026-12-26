"""sky_machine — deterministic Western, Vedic, BaZi, Tibetan, Zi Wei, feng shui and Qimen calculations.

Pure standard library (Python 3.10+); no third-party ephemeris is used.

    >>> from sky_machine import calculate_full_profile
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
from .fengshui.bazhai import bazhai_chart
from .fengshui.common import Facing, Moment
from .fengshui.flying_stars import flying_star_chart
from .fengshui.purple_white import purple_white
from .inputs import normalize_birth, to_utc
from .planets import dignity_western
from .profile import MODES, calculate_full_profile, event_chart
from .qimen.chart import qimen_chart
from .sky.events import date_search, eclipse_list, retrograde_table
from .tibetan.chart import TibetanBirth, tibetan_chart, tibetan_year
from .tibetan.relationships import tibetan_compatibility
from .tibetan.timing import tibetan_year_reading
from .vedic.chart import vedic_chart, vimshottari
from .vedic.panchang import panchang_elements
from .vedic.specialty import kaalsarpa_dosha, mangal_dosha, namakaran
from .vedic.vargas import navamsa_chart, varga_chart
from .western.chart import anatomy_chart, compute_aspects, equal_houses, western_chart
from .western.davison import davison
from .western.draconic import draconic
from .western.firdaria import firdaria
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
from .western.profections import profections
from .western.relationships import compatibility_score, composite_chart, synastry
from .western.solar_arc import solar_arc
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
from .western.zodiacal_releasing import zodiacal_releasing
from .ziwei.calendar import lunar_to_solar, solar_to_lunar
from .ziwei.chart import ZiweiBirth, ZiweiRules, ziwei_chart
from .ziwei.relationships import ziwei_compatibility
from .ziwei.timing import ziwei_year
from .zodiac import SIGNS, sign_of, whole_sign_house

__version__ = "4.3.0"

__all__ = [
    "Facing",
    "MODES",
    "Moment",
    "SIGNS",
    "TibetanBirth",
    "ZiweiBirth",
    "ZiweiRules",
    "__version__",
    "anatomy_chart",
    "ascendant_mc",
    "astrocartography",
    "ayanamsha_lahiri",
    "bazhai_chart",
    "bazi_chart",
    "black_moon_lilith",
    "body_longitudes",
    "calculate_full_profile",
    "clock",
    "compatibility_score",
    "composite_chart",
    "compute_arabic_parts",
    "compute_aspects",
    "date_search",
    "detect_aspect_patterns",
    "dignity_western",
    "eclipse_list",
    "equal_houses",
    "event_chart",
    "davison",
    "draconic",
    "firdaria",
    "fixed_star_conjunctions",
    "flying_star_chart",
    "gmst_deg",
    "horary",
    "jd_to_datetime",
    "julian_day",
    "kaalsarpa_dosha",
    "life_phase",
    "lunar_return",
    "lunar_to_solar",
    "mangal_dosha",
    "midpoint_lon",
    "moon_phase",
    "namakaran",
    "navamsa_chart",
    "norm180",
    "norm360",
    "normalize_birth",
    "obliquity",
    "panchang_elements",
    "part_of_fortune",
    "planetary_hours",
    "planetary_return",
    "profections",
    "purple_white",
    "qimen_chart",
    "retrograde_table",
    "secondary_progressions",
    "sign_of",
    "solar_arc",
    "solar_return",
    "solar_to_lunar",
    "synastry",
    "tai_sui",
    "ten_god",
    "tibetan_chart",
    "tibetan_compatibility",
    "tibetan_year",
    "tibetan_year_reading",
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
    "ziwei_chart",
    "ziwei_compatibility",
    "ziwei_year",
    "zodiacal_releasing",
]
