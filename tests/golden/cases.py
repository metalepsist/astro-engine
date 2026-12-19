"""Golden-test inputs.

Every case here was run through the engine with the wall clock frozen at
:data:`FROZEN_NOW`; the outputs live in ``fixtures/``. The package must
reproduce them byte for byte.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

#: The engine reads "today" for dasha/luck-pillar "is_current" flags, Sade Sati,
#: Tai Sui, ages and default transit dates. Freezing it makes every output
#: deterministic, so no field has to be stripped before comparison.
FROZEN_NOW = datetime(2026, 11, 25, 9, 30, 0)

ALL_SYSTEMS = ["western", "vedic", "bazi"]

# ── People / moments ────────────────────────────────────────────────────────
PEOPLE: dict[str, dict[str, Any]] = {
    # The owner's example: Seoul, birth time unknown.
    "seoul_2003_unknown": {
        "year": 2003,
        "month": 2,
        "day": 26,
        "lat": 37.5665,
        "lng": 126.978,
        "tz": "Asia/Seoul",
        "time_known": False,
        "systems": ALL_SYSTEMS,
    },
    # Demo chart.
    "nyc_1990_male": {
        "name": "Demo",
        "year": 1990,
        "month": 6,
        "day": 15,
        "hour": 14,
        "minute": 30,
        "lat": 40.7128,
        "lng": -74.0060,
        "tz": "America/New_York",
        "systems": ALL_SYSTEMS,
        "gender": "male",
    },
    # Southern hemisphere, early morning, female.
    "sydney_1985_female": {
        "name": "Sydney",
        "year": 1985,
        "month": 11,
        "day": 3,
        "hour": 6,
        "minute": 45,
        "lat": -33.8688,
        "lng": 151.2093,
        "tz": "Australia/Sydney",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    # Southern hemisphere, western longitude, late Zi hour (23:xx).
    "buenos_aires_1972_late_night": {
        "year": 1972,
        "month": 7,
        "day": 20,
        "hour": 23,
        "minute": 30,
        "lat": -34.6037,
        "lng": -58.3816,
        "tz": "America/Argentina/Buenos_Aires",
        "systems": ALL_SYSTEMS,
        "gender": "m",
    },
    # Leap days.
    "delhi_2000_leap_day": {
        "year": 2000,
        "month": 2,
        "day": 29,
        "hour": 8,
        "minute": 15,
        "lat": 28.6139,
        "lng": 77.2090,
        "tz": "Asia/Kolkata",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    "seoul_2024_leap_day": {
        "year": 2024,
        "month": 2,
        "day": 29,
        "hour": 13,
        "minute": 5,
        "lat": 37.5665,
        "lng": 126.978,
        "tz": "Asia/Seoul",
        "systems": ALL_SYSTEMS,
        "gender": "male",
    },
    # BaZi solar-term boundaries. Li Chun 2024 = 2024-02-04 16:27 (UTC+8).
    "shanghai_2024_before_lichun": {
        "year": 2024,
        "month": 2,
        "day": 4,
        "hour": 15,
        "minute": 0,
        "lat": 31.2304,
        "lng": 121.4737,
        "tz": "Asia/Shanghai",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    "shanghai_2024_after_lichun": {
        "year": 2024,
        "month": 2,
        "day": 4,
        "hour": 18,
        "minute": 0,
        "lat": 31.2304,
        "lng": 121.4737,
        "tz": "Asia/Shanghai",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    # Li Chun 1984 = 1984-02-04 23:19 (UTC+8): crosses midnight too.
    "beijing_1984_before_lichun": {
        "year": 1984,
        "month": 2,
        "day": 4,
        "hour": 22,
        "minute": 30,
        "lat": 39.9042,
        "lng": 116.4074,
        "tz": "Asia/Shanghai",
        "systems": ALL_SYSTEMS,
        "gender": "male",
    },
    "beijing_1984_after_lichun": {
        "year": 1984,
        "month": 2,
        "day": 5,
        "hour": 0,
        "minute": 30,
        "lat": 39.9042,
        "lng": 116.4074,
        "tz": "Asia/Shanghai",
        "systems": ALL_SYSTEMS,
        "gender": "male",
    },
    # Jing Zhe 2021 = 2021-03-05 10:53 (UTC+8): month-pillar boundary.
    "taipei_2021_before_jingzhe": {
        "year": 2021,
        "month": 3,
        "day": 5,
        "hour": 9,
        "minute": 0,
        "lat": 25.0330,
        "lng": 121.5654,
        "tz": "Asia/Taipei",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    "taipei_2021_after_jingzhe": {
        "year": 2021,
        "month": 3,
        "day": 5,
        "hour": 12,
        "minute": 0,
        "lat": 25.0330,
        "lng": 121.5654,
        "tz": "Asia/Taipei",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    # January birth before Li Chun (previous BaZi year), Korean DST era.
    "seoul_1988_summer_dst": {
        "year": 1988,
        "month": 7,
        "day": 10,
        "hour": 10,
        "minute": 20,
        "lat": 37.5665,
        "lng": 126.978,
        "tz": "Asia/Seoul",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    "busan_1995_january": {
        "year": 1995,
        "month": 1,
        "day": 15,
        "hour": 7,
        "minute": 40,
        "lat": 35.1796,
        "lng": 129.0756,
        "tz": "Asia/Seoul",
        "systems": ALL_SYSTEMS,
    },
    # Zi hour around the millennium; numeric utc_offset, no tz name.
    "seoul_1999_zi_hour_offset": {
        "year": 1999,
        "month": 12,
        "day": 31,
        "hour": 23,
        "minute": 45,
        "lat": 37.5665,
        "lng": 126.978,
        "utc_offset": 9,
        "systems": ALL_SYSTEMS,
        "gender": "male",
    },
    # Fractional offset and no tz name.
    "kathmandu_1979_fractional_offset": {
        "year": 1979,
        "month": 4,
        "day": 12,
        "hour": 4,
        "minute": 5,
        "lat": 27.7172,
        "lng": 85.3240,
        "utc_offset": 5.75,
        "systems": ALL_SYSTEMS,
        "gender": "woman",
    },
    # Neither tz nor offset: offset estimated from longitude.
    "cairo_1965_estimated_offset": {
        "year": 1965,
        "month": 9,
        "day": 1,
        "hour": 17,
        "minute": 0,
        "lat": 30.0444,
        "lng": 31.2357,
        "systems": ALL_SYSTEMS,
    },
    # High latitude (polar-ish ascendant, long summer day).
    "tromso_1990_high_lat": {
        "year": 1990,
        "month": 6,
        "day": 21,
        "hour": 12,
        "minute": 0,
        "lat": 69.6492,
        "lng": 18.9553,
        "tz": "Europe/Oslo",
        "systems": ALL_SYSTEMS,
        "gender": "man",
    },
    # Old date at the edge of Pluto's validity, tz-less western longitude.
    "london_1901_old": {
        "year": 1901,
        "month": 1,
        "day": 1,
        "hour": 0,
        "minute": 1,
        "lat": 51.5074,
        "lng": -0.1278,
        "tz": "Europe/London",
        "systems": ALL_SYSTEMS,
    },
    # Future date.
    "auckland_2040_future": {
        "year": 2040,
        "month": 12,
        "day": 31,
        "hour": 21,
        "minute": 59,
        "lat": -36.8485,
        "lng": 174.7633,
        "tz": "Pacific/Auckland",
        "systems": ALL_SYSTEMS,
        "gender": "female",
    },
    # Input aliases accepted by _normalize_birth (lon, latitude, date/time strings).
    "alias_fields_la": {
        "date": "1977-03-21",
        "time": "05:55",
        "latitude": 34.0522,
        "lon": -118.2437,
        "tz": "America/Los_Angeles",
        "systems": ALL_SYSTEMS,
    },
    # Invalid tz name: falls back to longitude estimate.
    "bad_tz_name": {
        "year": 2010,
        "month": 10,
        "day": 10,
        "hour": 10,
        "minute": 10,
        "lat": 52.52,
        "lng": 13.405,
        "tz": "Mars/Olympus_Mons",
        "systems": ALL_SYSTEMS,
    },
}

PARTNERS: dict[str, dict[str, Any]] = {
    "busan_1991": {
        "year": 1991,
        "month": 9,
        "day": 7,
        "hour": 21,
        "minute": 10,
        "lat": 35.1796,
        "lng": 129.0756,
        "tz": "Asia/Seoul",
        "gender": "male",
    },
    "cape_town_1988": {
        "year": 1988,
        "month": 1,
        "day": 30,
        "hour": 3,
        "minute": 0,
        "lat": -33.9249,
        "lng": 18.4241,
        "tz": "Africa/Johannesburg",
        "gender": "female",
    },
    "unknown_time_partner": {
        "year": 2003,
        "month": 2,
        "day": 26,
        "lat": 37.5665,
        "lng": 126.978,
        "tz": "Asia/Seoul",
        "time_known": False,
    },
}


def _with(base: str, **extra: Any) -> dict[str, Any]:
    data = dict(PEOPLE[base])
    data.update(extra)
    return data


def _build_cases() -> dict[str, dict[str, Any]]:
    cases: dict[str, dict[str, Any]] = {}

    # natal for every person
    for pid in PEOPLE:
        cases[f"natal__{pid}"] = _with(pid)
    cases["natal__nyc_system_subset_western"] = _with("nyc_1990_male", systems=["western"])
    cases["natal__nyc_system_subset_vedic_bazi"] = _with("nyc_1990_male", systems=["vedic", "bazi"])
    cases["natal__nyc_with_numerology"] = _with(
        "nyc_1990_male", include_numerology=True, full_name="Jane Q Public"
    )
    cases["natal__seoul_unknown_numerology_no_name"] = _with("seoul_2003_unknown", include_numerology=True)
    cases["natal__default_mode_explicit"] = _with("sydney_1985_female", mode="natal")

    people_for_modes = [
        "seoul_2003_unknown",
        "nyc_1990_male",
        "sydney_1985_female",
        "delhi_2000_leap_day",
        "tromso_1990_high_lat",
    ]

    for pid in people_for_modes:
        cases[f"transit__{pid}"] = _with(pid, mode="transit", transit_date="2026-06-01")
        cases[f"transit_natal_aspects__{pid}"] = _with(
            pid, mode="transit_natal_aspects", transit_date="2025-03-29"
        )
        cases[f"navamsa__{pid}"] = _with(pid, mode="navamsa")
        cases[f"panchang__{pid}"] = _with(pid, mode="panchang")
        cases[f"moon_phase__{pid}"] = _with(pid, mode="moon_phase")
        cases[f"numerology__{pid}"] = _with(pid, mode="numerology")
        cases[f"planetary_hours__{pid}"] = _with(pid, mode="planetary_hours")
        cases[f"astrocartography__{pid}"] = _with(pid, mode="astrocartography")
        cases[f"event__{pid}"] = _with(pid, mode="event")
        cases[f"solar_return__{pid}"] = _with(pid, mode="solar_return", target_year=2026)
        cases[f"lunar_return__{pid}"] = _with(pid, mode="lunar_return", target_year=2026, target_month=12)
        cases[f"progressions__{pid}"] = _with(pid, mode="progressions", target_age=35)
        cases[f"varga_D10__{pid}"] = _with(pid, mode="varga", varga="D10")

    # defaults (target_year / transit_date omitted → derived from birth or frozen today)
    cases["transit__default_date"] = _with("nyc_1990_male", mode="transit")
    cases["transit_natal_aspects__default_date"] = _with("nyc_1990_male", mode="transit_natal_aspects")
    cases["solar_return__default_year"] = _with("sydney_1985_female", mode="solar_return")
    cases["lunar_return__default_month"] = _with("sydney_1985_female", mode="lunar_return")
    cases["progressions__default_age"] = _with("seoul_2003_unknown", mode="progressions")
    cases["planetary_return__default"] = _with("nyc_1990_male", mode="planetary_return")
    cases["varga__default"] = _with("nyc_1990_male", mode="varga")

    # every varga division + an unsupported one
    for v in ["D2", "D3", "D4", "D7", "D12", "D16", "D20", "D24", "D30", "D40", "D45", "D60", "d9", "D11"]:
        cases[f"varga_{v}__sydney"] = _with("sydney_1985_female", mode="varga", varga=v)

    # planetary returns for each body, including the unsupported/edge ones
    for planet in [
        "Sun",
        "Moon",
        "Mercury",
        "Venus",
        "Mars",
        "Jupiter",
        "Saturn",
        "Uranus",
        "Neptune",
        "Pluto",
        "Chiron",
        "North Node",
        "Vulcan",
    ]:
        cases[f"planetary_return_{planet.replace(' ', '_')}__nyc"] = _with(
            "nyc_1990_male", mode="planetary_return", planet=planet, target_year=2027
        )

    # numerology with names (incl. master-number and non-ASCII characters)
    for i, name in enumerate(
        ["Jane Q Public", "Kim Min Ji", "Zoë O'Brien-Smith", "a", "Christopher Alexander Montgomery"]
    ):
        cases[f"numerology_name_{i}__nyc"] = _with("nyc_1990_male", mode="numerology", full_name=name)
    cases["numerology__master_11"] = {"year": 1982, "month": 11, "day": 29, "mode": "numerology"}
    cases["numerology__master_22"] = {"year": 1984, "month": 4, "day": 4, "mode": "numerology"}
    cases["numerology__master_33"] = {"year": 1977, "month": 8, "day": 9, "mode": "numerology"}

    # relationship modes
    pairs = [
        ("nyc_1990_male", "busan_1991"),
        ("sydney_1985_female", "cape_town_1988"),
        ("seoul_2003_unknown", "unknown_time_partner"),
        ("buenos_aires_1972_late_night", "busan_1991"),
    ]
    for a, b in pairs:
        for mode in ["synastry", "compatibility", "composite"]:
            cases[f"{mode}__{a}__{b}"] = _with(a, mode=mode, partner=dict(PARTNERS[b]))
    cases["synastry__western_only"] = _with(
        "nyc_1990_male", mode="synastry", systems=["western"], partner=dict(PARTNERS["busan_1991"])
    )
    cases["synastry__partner_aliases"] = _with(
        "sydney_1985_female",
        mode="synastry",
        partner={
            "date": "1991-09-07",
            "time": "21:10",
            "latitude": 35.18,
            "longitude": 129.08,
            "tz": "Asia/Seoul",
        },
    )

    # horary (always with an explicit question_time — the default is the live clock)
    cases["horary__seoul"] = _with(
        "seoul_2003_unknown", mode="horary", question_time="2026-06-07 12:30", question="Will I get the job?"
    )
    cases["horary__nyc_night"] = _with(
        "nyc_1990_male", mode="horary", question_time="2025-12-31 23:55", question="Should I move?"
    )
    cases["horary__no_tz"] = {
        "year": 2000,
        "month": 1,
        "day": 1,
        "lat": -33.87,
        "lng": 151.21,
        "mode": "horary",
        "question_time": "2024-02-29 03:15",
    }

    # event with subject/kind/place
    cases["event__company_launch"] = {
        "year": 2021,
        "month": 3,
        "day": 5,
        "hour": 9,
        "minute": 0,
        "lat": 37.4,
        "lng": 127.1,
        "tz": "Asia/Seoul",
        "mode": "event",
        "subject": "Acme Inc. incorporation",
        "kind": "corporate",
        "place": "Seongnam",
        "systems": ["western", "bazi"],
    }

    # unknown mode falls through to natal
    cases["unknown_mode_falls_back_to_natal"] = _with("nyc_1990_male", mode="nonsense")
    return cases


CASES: dict[str, dict[str, Any]] = _build_cases()

# Errors are part of the contract too (exception type + message).
ERROR_CASES: dict[str, dict[str, Any]] = {
    "missing_year": {"month": 1, "day": 1},
    "synastry_missing_partner": {"year": 1990, "month": 1, "day": 1, "mode": "synastry"},
    "invalid_date": {"year": 2023, "month": 2, "day": 29},
}

# ── MCP tool calls (tool name, kwargs) ──────────────────────────────────────
_SEOUL = {"year": 2003, "month": 2, "day": 26, "lat": 37.5665, "lng": 126.978, "tz": "Asia/Seoul"}
_NYC = {
    "year": 1990,
    "month": 6,
    "day": 15,
    "hour": 14,
    "minute": 30,
    "lat": 40.7128,
    "lng": -74.006,
    "tz": "America/New_York",
}
_PARTNER = {
    "partner_year": 1991,
    "partner_month": 9,
    "partner_day": 7,
    "partner_hour": 21,
    "partner_minute": 10,
    "partner_lat": 35.1796,
    "partner_lng": 129.0756,
    "partner_tz": "Asia/Seoul",
}

MCP_CASES: dict[str, tuple[str, dict[str, Any]]] = {
    "chart_seoul_default": ("get_astrology_chart", dict(_SEOUL)),
    "chart_nyc_known": ("get_astrology_chart", dict(_NYC, time_known=True, gender="male")),
    "chart_nyc_transit": (
        "get_astrology_chart",
        dict(_NYC, time_known=True, mode="transit", transit_date="2026-06-01"),
    ),
    "chart_nyc_western": ("get_astrology_chart", dict(_NYC, time_known=True, systems=["western"])),
    "chart_error": ("get_astrology_chart", {"year": 2023, "month": 2, "day": 30}),
    "reference_bazi": ("get_astrology_reference", {"system": "bazi"}),
    "reference_synastry": ("get_astrology_reference", {"system": "Synastry"}),
    "reference_unknown": ("get_astrology_reference", {"system": "tarot"}),
    "solar_return": ("get_solar_return", dict(_NYC, target_year=2026)),
    "solar_return_default": ("get_solar_return", dict(_NYC)),
    "lunar_return": ("get_lunar_return", dict(_NYC, target_year=2026, target_month=3)),
    "compatibility": ("get_compatibility", dict(_NYC, **_PARTNER)),
    "navamsa": ("get_navamsa", dict(_SEOUL)),
    "panchang": ("get_panchang", dict(_SEOUL)),
    "moon_phase_dated": ("get_moon_phase", {"year": 2026, "month": 11, "day": 25}),
    "numerology": ("get_numerology", {"year": 2003, "month": 2, "day": 26, "full_name": "Kim Min Ji"}),
    "numerology_no_name": ("get_numerology", {"year": 2003, "month": 2, "day": 26}),
    "composite": ("get_composite_chart", dict(_NYC, **_PARTNER)),
    "progressions": ("get_progressions", dict(_NYC, target_age=40)),
    "planetary_return": ("get_planetary_return", dict(_NYC, planet="Saturn", target_year=2019)),
    "planetary_return_default": ("get_planetary_return", dict(_NYC)),
    "varga": ("get_varga", dict(_SEOUL, varga="D7")),
    "planetary_hours": ("get_planetary_hours", dict(_SEOUL)),
    "transit_aspects": ("get_transit_aspects", dict(_NYC, transit_date="2026-01-01")),
    "transit_aspects_default": ("get_transit_aspects", dict(_NYC)),
}

# ── REST calls (method, path, json body) ────────────────────────────────────
_REST_BODY = dict(_NYC, time_known=True, gender="male")
API_CASES: dict[str, tuple[str, str, dict[str, Any] | None]] = {
    "chart_generic": ("POST", "/chart", dict(_REST_BODY, mode="panchang")),
    "chart_natal": ("POST", "/chart/natal", dict(_REST_BODY)),
    "chart_natal_seoul_defaults": ("POST", "/chart/natal", dict(_SEOUL)),
    "chart_transit": ("POST", "/chart/transit", dict(_REST_BODY, transit_date="2026-06-01")),
    "chart_synastry": (
        "POST",
        "/chart/synastry",
        dict(
            _REST_BODY,
            partner={"year": 1991, "month": 9, "day": 7, "lat": 35.18, "lng": 129.08, "tz": "Asia/Seoul"},
        ),
    ),
    "chart_compatibility": (
        "POST",
        "/chart/compatibility",
        dict(_REST_BODY, partner={"year": 1988, "month": 1, "day": 30}),
    ),
    "chart_composite": (
        "POST",
        "/chart/composite",
        dict(_REST_BODY, partner={"year": 1988, "month": 1, "day": 30}),
    ),
    "chart_solar_return": ("POST", "/chart/solar-return", dict(_REST_BODY, target_year=2026)),
    "chart_lunar_return": ("POST", "/chart/lunar-return", dict(_REST_BODY, target_year=2026, target_month=2)),
    "chart_planetary_return": (
        "POST",
        "/chart/planetary-return",
        dict(_REST_BODY, planet="Mars", target_year=2026),
    ),
    "chart_navamsa": ("POST", "/chart/navamsa", dict(_REST_BODY)),
    "chart_varga": ("POST", "/chart/varga", dict(_REST_BODY, varga="D12")),
    "chart_progressions": ("POST", "/chart/progressions", dict(_REST_BODY, target_age=21)),
    "chart_transit_aspects": ("POST", "/chart/transit-aspects", dict(_REST_BODY, transit_date="2026-02-02")),
    "astrocartography": ("POST", "/astrocartography", dict(_REST_BODY)),
    "panchang": ("POST", "/panchang", dict(_SEOUL)),
    "moon_phase": ("POST", "/moon-phase", dict(_SEOUL)),
    "planetary_hours": ("POST", "/planetary-hours", dict(_SEOUL)),
    "numerology": (
        "POST",
        "/numerology",
        {"year": 1990, "month": 6, "day": 15, "full_name": "Jane Q Public"},
    ),
    "missing_field": ("POST", "/chart/natal", {"month": 1, "day": 1}),
    "reference_bad": ("GET", "/reference/tarot", None),
    "reference_vedic": ("GET", "/reference/vedic", None),
    "pricing": ("GET", "/pricing", None),
    "version": ("GET", "/version", None),
    "interact": (
        "POST",
        "/interact",
        {
            "messages": [{"role": "user", "content": "What does my navamsa say?"}],
            "profile": dict(_REST_BODY),
            "session_id": "golden",
        },
    ),
}
