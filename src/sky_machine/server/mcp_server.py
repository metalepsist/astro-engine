"""MCP (Model Context Protocol) server exposing the engine as tools.

Run ``sky-machine-mcp`` (or ``python -m sky_machine.server.mcp_server``).
Requires the ``mcp`` extra: ``pip install 'sky-machine[mcp]'``.

Environment:
  ASTRO_MCP_TRANSPORT  stdio (default) | sse | http (Streamable HTTP)
  ASTRO_MCP_HOST       bind host for sse/http (default 0.0.0.0)
  ASTRO_MCP_PORT       bind port for sse/http (default $PORT or 8765)

Tool results are JSON text; profiles are stored in ``~/.astro_profiles.json``.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from typing import Any

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # pragma: no cover - depends on the environment
    print(
        "ERROR: the 'mcp' package is required: pip install 'sky-machine[mcp]'",
        file=sys.stderr,
    )
    raise SystemExit(1) from None

from .. import clock
from ..profile import calculate_full_profile
from .common import geocode, load_profiles, read_reference, save_profiles

HOST = os.environ.get("ASTRO_MCP_HOST", "0.0.0.0")
PORT = int(os.environ.get("ASTRO_MCP_PORT") or os.environ.get("PORT") or "8765")

# host/port live in mcp.settings; FastMCP.run() does not accept them.
mcp = FastMCP("Sky Machine", host=HOST, port=PORT)

_REFERENCE_FILES = {
    "western": "western",
    "western-timing": "western-timing",
    "vedic": "vedic",
    "bazi": "bazi",
    "tibetan": "tibetan",
    "ziwei": "ziwei",
    "fengshui": "fengshui",
    "qimen": "qimen",
    "health": "health",
    "synastry": "synastry-and-timing",
    "consultation": "consultation",
}


def _profile_path() -> str:
    return os.path.expanduser("~/.astro_profiles.json")


def _chart(params: dict[str, Any]) -> str:
    """Run the engine; any error becomes ``{"error": ...}`` instead of a tool failure."""
    try:
        return json.dumps(calculate_full_profile(params), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


def _birth(
    year: int, month: int, day: int, hour: int, minute: int, lat: float, lng: float, tz: str, **extra: Any
) -> dict[str, Any]:
    params = {
        "year": year,
        "month": month,
        "day": day,
        "hour": hour,
        "minute": minute,
        "lat": lat,
        "lng": lng,
        "tz": tz,
        "time_known": True,
    }
    params.update(extra)
    return params


def _partner(
    year: int | None,
    month: int | None,
    day: int | None,
    hour: int,
    minute: int,
    lat: float,
    lng: float,
    tz: str,
) -> dict[str, Any]:
    # a missing date is reported by the engine
    return _birth(year, month, day, hour, minute, lat, lng, tz)  # type: ignore[arg-type]


@mcp.tool()
def get_astrology_chart(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    time_known: bool = False,
    systems: list[str] | None = None,
    gender: str | None = None,
    mode: str = "natal",
    transit_date: str | None = None,
    bazi_late_zi: str | None = None,
) -> str:
    """
    Calculate an astrological chart (Western, Vedic, BaZi) based on birth data.
    Add "tibetan" to systems for Tibetan elemental astrology as well, and "ziwei" for
    Zi Wei Dou Shu (needs the birth time and time_known=true).
    bazi_late_zi sets the BaZi day pillar of a birth from 23:00 on: "same_day" (default) or "next_day".
    All inputs feed directly into the deterministic ephemeris engine.
    """
    params: dict[str, Any] = {
        "year": year,
        "month": month,
        "day": day,
        "hour": hour,
        "minute": minute,
        "lat": lat,
        "lng": lng,
        "tz": tz,
        "time_known": time_known,
        "systems": systems if systems is not None else ["western", "vedic", "bazi"],
        "mode": mode,
    }
    if gender:
        params["gender"] = gender
    if transit_date:
        params["transit_date"] = transit_date
    if bazi_late_zi:
        params["bazi_late_zi"] = bazi_late_zi
    return _chart(params)


@mcp.tool()
def get_astrology_reference(system: str) -> str:
    """
    Retrieve authentic interpretation guidelines for a specific astrological system.
    Use this to ground your readings instead of hallucinating meanings.
    Valid systems: 'western', 'western-timing', 'vedic', 'bazi', 'tibetan', 'ziwei', 'fengshui', 'qimen',
    'health', 'synastry', 'consultation'.
    """
    name = _REFERENCE_FILES.get(system.lower())
    if not name:
        return f"Error: Reference for '{system}' not found. Available: {list(_REFERENCE_FILES)}"
    try:
        return read_reference(name)
    except Exception as e:
        return f"Error reading reference: {e}"


@mcp.tool()
def save_profile(
    name: str,
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
) -> str:
    """
    Save a user's birth profile to local memory for future sessions.
    """
    try:
        profiles = load_profiles(_profile_path())
        profiles[name] = {
            "year": year,
            "month": month,
            "day": day,
            "hour": hour,
            "minute": minute,
            "lat": lat,
            "lng": lng,
            "tz": tz,
        }
        save_profiles(_profile_path(), profiles)
        return f"Profile '{name}' saved successfully."
    except Exception as e:
        return f"Error saving profile: {e}"


@mcp.tool()
def get_profile(name: str) -> str:
    """
    Retrieve a saved birth profile.
    """
    try:
        profiles = load_profiles(_profile_path())
        if name in profiles:
            return json.dumps(profiles[name], indent=2)
        return f"Profile '{name}' not found."
    except Exception as e:
        return f"Error loading profile: {e}"


@mcp.tool()
def geocode_city(city_name: str) -> str:
    """
    Retrieve the latitude and longitude for a given city name.
    Use this to look up coordinates if the user only provides a city name.
    """
    try:
        found = geocode(city_name, user_agent="Sky-Machine-MCP", timeout=10)
    except Exception as e:
        return f"Error geocoding city: {e}"
    if found is None:
        return f"Error: City '{city_name}' not found."
    return json.dumps(found, indent=2)


@mcp.tool()
def get_solar_return(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    target_year: int | None = None,
) -> str:
    """
    Calculate a solar return chart — the moment the Sun returns to its natal position.
    Essential for annual birthday forecasts and year-ahead readings.
    """
    params = _birth(
        year,
        month,
        day,
        hour,
        minute,
        lat,
        lng,
        tz,
        systems=["western"],
        mode="solar_return",
    )
    if target_year:
        params["target_year"] = target_year
    return _chart(params)


@mcp.tool()
def get_lunar_return(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    target_year: int | None = None,
    target_month: int | None = None,
) -> str:
    """
    Calculate a lunar return chart — the moment the Moon returns to its natal position.
    Used for monthly forecasts and emotional cycle tracking.
    """
    params = _birth(
        year,
        month,
        day,
        hour,
        minute,
        lat,
        lng,
        tz,
        systems=["western"],
        mode="lunar_return",
    )
    if target_year:
        params["target_year"] = target_year
    if target_month:
        params["target_month"] = target_month
    return _chart(params)


@mcp.tool()
def get_compatibility(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    partner_year: int | None = None,
    partner_month: int | None = None,
    partner_day: int | None = None,
    partner_hour: int = 12,
    partner_minute: int = 0,
    partner_lat: float = 0.0,
    partner_lng: float = 0.0,
    partner_tz: str = "UTC",
) -> str:
    """
    Calculate detailed compatibility scoring (0-100) between two people.
    Returns overall score plus romantic, emotional, intellectual, physical, and spiritual subscores.
    """
    partner = _partner(
        partner_year,
        partner_month,
        partner_day,
        partner_hour,
        partner_minute,
        partner_lat,
        partner_lng,
        partner_tz,
    )
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["western"],
            mode="compatibility",
            partner=partner,
        )
    )


@mcp.tool()
def get_navamsa(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
) -> str:
    """
    Calculate the Vedic Navamsa (D9) divisional chart.
    Reveals soul-level strengths, relationship potential, and vargottama status.
    """
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["vedic"],
            mode="navamsa",
        )
    )


@mcp.tool()
def get_panchang(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
) -> str:
    """
    Calculate complete Vedic Panchang elements: Tithi, Nakshatra, Yoga, and Karana.
    Essential for muhurta (auspicious timing) and daily Vedic guidance.
    """
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["vedic"],
            mode="panchang",
        )
    )


@mcp.tool()
def get_moon_phase(
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
    hour: int = 12,
    minute: int = 0,
    tz: str = "UTC",
) -> str:
    """
    Get the current moon phase (or for a specific date): name, illumination %, age,
    and the next 4 upcoming lunar phase events (new moons, full moons, quarters).
    """
    if year and month and day:
        params = _birth(
            year,
            month,
            day,
            hour,
            minute,
            0,
            0,
            tz,
            systems=["western"],
            mode="moon_phase",
        )
    else:
        now = clock.now()
        params = _birth(
            now.year,
            now.month,
            now.day,
            now.hour,
            now.minute,
            0,
            0,
            "UTC",
            systems=["western"],
            mode="moon_phase",
        )
    return _chart(params)


@mcp.tool()
def get_composite_chart(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    partner_year: int | None = None,
    partner_month: int | None = None,
    partner_day: int | None = None,
    partner_hour: int = 12,
    partner_minute: int = 0,
    partner_lat: float = 0.0,
    partner_lng: float = 0.0,
    partner_tz: str = "UTC",
) -> str:
    """
    Calculate a midpoint composite chart — the relationship as a third entity.
    Each planet is the midpoint of its positions in both charts.
    """
    partner = _partner(
        partner_year,
        partner_month,
        partner_day,
        partner_hour,
        partner_minute,
        partner_lat,
        partner_lng,
        partner_tz,
    )
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["western"],
            mode="composite",
            partner=partner,
        )
    )


@mcp.tool()
def get_progressions(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    target_age: int = 30,
) -> str:
    """
    Calculate secondary progressions (1 day = 1 year of life).
    Reveals evolving identity, emotional needs, and life direction.
    """
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["western"],
            mode="progressions",
            target_age=target_age,
        )
    )


@mcp.tool()
def get_planetary_return(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    planet: str = "Jupiter",
    target_year: int | None = None,
) -> str:
    """
    Calculate a planetary return chart for any planet (Mercury, Venus, Mars, Jupiter, Saturn, etc.).
    The moment the planet returns to its natal position, beginning a new cycle.
    """
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["western"],
            mode="planetary_return",
            planet=planet,
            target_year=target_year or year + 1,
        )
    )


@mcp.tool()
def get_varga(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    varga: str = "D10",
) -> str:
    """
    Calculate a Vedic divisional chart (Varga). D2=Hora (wealth), D3=Drekkana (siblings),
    D7=Saptamsa (children), D9=Navamsa (marriage), D10=Dasamsa (career), D12=Dwadashamsa (parents).
    Supports D2 through D60.
    """
    return _chart(
        _birth(year, month, day, hour, minute, lat, lng, tz, systems=["vedic"], mode="varga", varga=varga)
    )


@mcp.tool()
def get_planetary_hours(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
) -> str:
    """
    Calculate Chaldean planetary hours for a given day and location.
    Each hour is ruled by a planet in sequence — useful for electional timing.
    """
    return _chart(
        _birth(year, month, day, hour, minute, lat, lng, tz, systems=["western"], mode="planetary_hours")
    )


@mcp.tool()
def get_transit_aspects(
    year: int,
    month: int,
    day: int,
    hour: int = 12,
    minute: int = 0,
    lat: float = 0.0,
    lng: float = 0.0,
    tz: str = "UTC",
    transit_date: str | None = None,
) -> str:
    """
    Get detailed transit-to-natal aspects with impact ratings (high/moderate/low).
    Shows which transiting planets are affecting which natal planets and how strongly.
    Defaults to today's transits.
    """
    return _chart(
        _birth(
            year,
            month,
            day,
            hour,
            minute,
            lat,
            lng,
            tz,
            systems=["western"],
            mode="transit_natal_aspects",
            transit_date=transit_date or "",
        )
    )


def _tibetan(
    mode: str,
    year: int,
    month: int,
    day: int,
    hour: int | None,
    minute: int,
    tz: str,
    gender: str | None,
    year_basis: str,
    **extra: Any,
) -> dict[str, Any]:
    params = _person(year, month, day, hour, minute, tz, gender)
    params.update(systems=["tibetan"], mode=mode, tibetan_year_basis=year_basis, **extra)
    return params


def _person(
    year: int, month: int, day: int, hour: int | None, minute: int, tz: str, gender: str | None
) -> dict[str, Any]:
    person = _birth(year, month, day, 12 if hour is None else hour, minute, 0.0, 0.0, tz)
    person["time_known"] = hour is not None
    if gender:
        person["gender"] = gender
    return person


@mcp.tool()
def get_tibetan_chart(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    tz: str = "UTC",
    year_basis: str = "month_11",
) -> str:
    """
    Tibetan elemental astrology ('byung-rtsis) of a birth: astrological year, the elements of the
    five forces (life force, body, power, luck, soul), animal sign, gender and birth mewa.
    The year changes at Tibetan month 11 (year_basis="month_11", default) or at "losar";
    if the two disagree, both results are returned. Leave hour out if the birth time is unknown.
    """
    return _chart(_tibetan("tibetan", year, month, day, hour, minute, tz, None, year_basis))


@mcp.tool()
def get_tibetan_year(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    tz: str = "UTC",
    target_year: int | None = None,
    gender: str | None = None,
    year_basis: str = "month_11",
) -> str:
    """
    Tibetan yearly reading: white/black stones for each of the five forces in target_year
    (default: the current Tibetan year), animal sign relation, obstacle year, parkha by age.
    The forces are read one by one; there is no total score.
    """
    extra = {} if target_year is None else {"target_year": target_year}
    return _chart(_tibetan("tibetan_year", year, month, day, hour, minute, tz, gender, year_basis, **extra))


@mcp.tool()
def get_tibetan_compatibility(
    year: int,
    month: int,
    day: int,
    partner_year: int,
    partner_month: int,
    partner_day: int,
    hour: int | None = None,
    minute: int = 0,
    tz: str = "UTC",
    gender: str | None = None,
    partner_hour: int | None = None,
    partner_minute: int = 0,
    partner_tz: str = "UTC",
    partner_gender: str | None = None,
    year_basis: str = "month_11",
) -> str:
    """
    Tibetan marriage comparison of two births: four forces in both directions, animal sign
    relation and birth mewa pair (weakly sourced, marked as such). No total score or pass mark.
    """
    partner = _person(
        partner_year, partner_month, partner_day, partner_hour, partner_minute, partner_tz, partner_gender
    )
    return _chart(
        _tibetan(
            "tibetan_compatibility",
            year,
            month,
            day,
            hour,
            minute,
            tz,
            gender,
            year_basis,
            partner=partner,
        )
    )


def _ziwei(
    mode: str, person: dict[str, Any], leap_month: str, late_zi: str, geng: str, ren: str, **extra: Any
) -> str:
    rules = {
        "ziwei_leap_month": leap_month,
        "ziwei_late_zi": late_zi,
        "ziwei_geng": geng,
        "ziwei_ren": ren,
    }
    return _chart({**person, "systems": ["ziwei"], "mode": mode, **rules, **extra})


@mcp.tool()
def get_ziwei_chart(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int = 0,
    tz: str = "UTC",
    gender: str | None = None,
    leap_month: str = "split",
    late_zi: str = "next_day",
    geng: str = "yin_tong",
    ren: str = "zuo_fu",
) -> str:
    """
    Zi Wei Dou Shu (Purple Star, jami dusu) birth chart: 12 palaces, life and body palace, bureau,
    14 major and 14 auxiliary stars, the birth year's four transformations and ten-year periods.
    Pass the Gregorian birth date and local clock time; the engine converts to the Korean lunar
    calendar (1939-12-11 to 2050-12-13). The birth hour is required: never fill in noon for an unknown time.
    Gender sets the direction of the ten-year periods; without it both directions are returned.
    Rules on which schools differ: leap_month "split" or "next_month", late_zi "next_day" or "same_day",
    geng "yin_tong" or "tong_yin", ren "zuo_fu" or "tian_fu". Always relay the warnings.
    """
    person = _person(year, month, day, hour, minute, tz, gender)
    return _ziwei("ziwei", person, leap_month, late_zi, geng, ren)


@mcp.tool()
def get_ziwei_year(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int = 0,
    tz: str = "UTC",
    gender: str | None = None,
    target_year: int | None = None,
    leap_month: str = "split",
    late_zi: str = "next_day",
    geng: str = "yin_tong",
    ren: str = "zuo_fu",
) -> str:
    """
    Zi Wei Dou Shu yearly chart (liu nian, 유년) for a lunar year (target_year, default: the current one):
    the palaces counted from the year's branch, the year's four transformations, yearly Lu Cun, Qing Yang
    and Tuo Luo, and the ten-year period it falls in with its own transformations.
    Read the birth chart (get_ziwei_chart) first. The birth hour is required. Gender decides which
    ten-year period applies. The rule arguments are those of get_ziwei_chart.
    """
    person = _person(year, month, day, hour, minute, tz, gender)
    extra = {} if target_year is None else {"target_year": target_year}
    return _ziwei("ziwei_year", person, leap_month, late_zi, geng, ren, **extra)


@mcp.tool()
def get_ziwei_compatibility(
    year: int,
    month: int,
    day: int,
    partner_year: int,
    partner_month: int,
    partner_day: int,
    hour: int | None = None,
    minute: int = 0,
    tz: str = "UTC",
    partner_hour: int | None = None,
    partner_minute: int = 0,
    partner_tz: str = "UTC",
    leap_month: str = "split",
    late_zi: str = "next_day",
    geng: str = "yin_tong",
    ren: str = "zuo_fu",
) -> str:
    """
    Zi Wei Dou Shu comparison of two births: each partner's birth year placed in the other's chart
    (Tai Sui overlay), with support and friction by palace, and star groups side by side. No score.
    Leave an unknown hour out: one known birth time gives one direction, two give both directions
    and the star groups. The rule arguments are those of get_ziwei_chart.
    """
    person = _person(year, month, day, hour, minute, tz, None)
    partner = _person(
        partner_year, partner_month, partner_day, partner_hour, partner_minute, partner_tz, None
    )
    return _ziwei("ziwei_compatibility", person, leap_month, late_zi, geng, ren, partner=partner)


def _native(
    mode: str,
    year: int,
    month: int,
    day: int,
    hour: int | None,
    minute: int,
    lat: float | None,
    lng: float | None,
    tz: str | None,
    **extra: Any,
) -> str:
    """Run a mode that must know what was left out: no default hour, place or time zone."""
    params = {"hour": hour, "lat": lat, "lng": lng, "tz": tz, **extra}
    if hour is not None:
        params["minute"] = minute
    given = {k: v for k, v in params.items() if v is not None}
    return _chart({"mode": mode, "year": year, "month": month, "day": day, **given})


def _facing(facing: str | None, magnetic_declination: float | None) -> dict[str, Any]:
    return {"facing": facing, "magnetic_declination": magnetic_declination}


@mcp.tool()
def get_eight_mansions(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    tz: str = "UTC",
    gender: str | None = None,
    facing: str | None = None,
    magnetic_declination: float | None = None,
) -> str:
    """
    Eight Mansions feng shui (bazhai, 팔택): life trigram (kua number, 본명궁) from the birth date and
    gender, with four lucky and four unlucky directions. Without a gender both results are returned.
    facing adds the house: the direction it faces, as magnetic compass degrees ("172.5") or one of the
    24 mountains ("午"). For a bearing taken from a map, also pass magnetic_declination (east positive).
    """
    person = _person(year, month, day, hour, minute, tz, gender)
    return _chart({**person, "mode": "bazhai", **_facing(facing, magnetic_declination)})


@mcp.tool()
def get_flying_star_chart(
    year: int,
    month: int,
    day: int,
    facing: str,
    magnetic_declination: float | None = None,
    target_year: int | None = None,
    tz: str = "UTC",
) -> str:
    """
    Flying star feng shui chart of a building (xuan kong, 현공비성): period, mountain and facing stars in
    nine palaces, the main patterns and the yearly stars of target_year (default: this year).
    year, month and day are the date the building was completed or moved into, NOT a birth date.
    facing is the direction the building faces, as magnetic compass degrees ("172.5") or one of the 24
    mountains ("午"); ask for it, never guess. For a bearing taken from a map, also pass
    magnetic_declination (east positive). Always relay the warnings.
    """
    house = _person(year, month, day, None, 0, tz, None)
    extra = {} if target_year is None else {"target_year": target_year}
    return _chart({**house, "mode": "flying_stars", **_facing(facing, magnetic_declination), **extra})


@mcp.tool()
def get_purple_white_stars(
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
    hour: int | None = None,
    minute: int = 0,
    tz: str = "UTC",
) -> str:
    """
    Purple-white stars (紫白, 자백) by direction for the year and solar month of a date.
    Without a date, the current moment is used.
    """
    if year is None or month is None or day is None:
        now = clock.now()
        return _chart(
            {
                **_person(now.year, now.month, now.day, now.hour, now.minute, "UTC", None),
                "mode": "purple_white",
            }
        )
    return _chart({**_person(year, month, day, hour, minute, tz, None), "mode": "purple_white"})


@mcp.tool()
def get_qimen_chart(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int = 0,
    tz: str = "UTC",
) -> str:
    """
    Qimen Dunjia (奇門遁甲, 기문둔갑) hour chart for a moment, usually when the question is asked:
    chart number, chief star and gate, and for eight palaces the deity, star, gate, heaven and earth
    stems, voids, horse and classical patterns. Pass the local date and time where the question is
    asked, and its time zone; the time is required. Rules are fixed: rotating plate, 拆補 chart number,
    day change at 23:00. Always relay the warnings.
    """
    return _chart({**_person(year, month, day, hour, minute, tz, None), "mode": "qimen"})


@mcp.tool()
def search_dates(start_date: str, end_date: str, conditions: list[dict[str, Any]]) -> str:
    """
    When do aspects between moving planets become exact, when does a planet enter and leave a sign, and
    when do several such conditions hold at once? No birth data. Dates are YYYY-MM-DD (UTC), 1600 to 2200.
    Each condition is {"planets": ["Uranus", "Pluto"], "aspect": "trine", "orb": 1} (aspect: conjunction,
    sextile, square, trine, quincunx, opposition or an angle 0-180; orb: up to 10 degrees, default 1) or
    {"planet": "Pluto", "sign": "Aquarius"}. A single condition may leave out the sign to list every sign.
    Bodies: Sun, Moon, Mercury to Pluto. Up to 6 conditions; at most 20 years with the Moon, 100 with the
    Sun or Mercury to Mars, 300 otherwise; at most 200 results. Repeated hits by retrograde are included.
    """
    fields = {"start_date": start_date, "end_date": end_date, "conditions": conditions}
    return _chart({"mode": "date_search", **fields})


@mcp.tool()
def get_eclipses(start_date: str | None = None, end_date: str | None = None, kind: str = "all") -> str:
    """
    Solar and lunar eclipses between two dates (YYYY-MM-DD, UTC; default: the coming year): time of greatest
    eclipse, type, position in the zodiac, Saros number, gamma and magnitude. No birth data.
    kind: "all", "solar" or "lunar". Years 1600 to 2200, at most 100 years and 200 results at a time.
    Where an eclipse can be seen is not computed; do not guess it.
    """
    return _chart({"mode": "eclipses", "start_date": start_date, "end_date": end_date, "kind": kind})


@mcp.tool()
def get_retrogrades(
    planet: str | None = None, start_date: str | None = None, end_date: str | None = None
) -> str:
    """
    Retrograde periods of Mercury to Pluto (or of one planet) between two dates (YYYY-MM-DD, UTC; default:
    the coming year): start and end with zodiac positions, and the shadow before and after. No birth data.
    Years 1600 to 2200, at most 200 results.
    """
    return _chart({"mode": "retrogrades", "planet": planet, "start_date": start_date, "end_date": end_date})


@mcp.tool()
def get_profections(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    lat: float | None = None,
    lng: float | None = None,
    tz: str | None = None,
    target_date: str | None = None,
    profection_from: str = "ascendant",
    profection_houses: str = "whole_sign",
) -> str:
    """
    Annual profections: the part of life in the foreground in one year of life (birthday to birthday), the
    planet that is lord of that year, and the twelve months. For "what is this year about?".
    target_date is YYYY-MM-DD (default: today). Needs the birth time and place; leave an unknown hour out, and
    the refusal says why. profection_from: ascendant, sun, moon, fortune or midheaven ("sun" works without a
    birth time). profection_houses: whole_sign or equal. Relay the warnings.
    """
    return _native(
        "profections",
        *(year, month, day, hour, minute, lat, lng, tz),
        target_date=target_date,
        profection_from=profection_from,
        profection_houses=profection_houses,
    )


@mcp.tool()
def get_solar_arc(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    lat: float | None = None,
    lng: float | None = None,
    tz: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    solar_arc_rate: str = "true",
    solar_arc_aspects: str = "hard",
) -> str:
    """
    Solar arc directions: the dates on which points of the birth chart, all moved forward by about 1 degree a
    year, come into exact aspect with the birth chart. For "around when could something big happen?".
    Dates are YYYY-MM-DD (default: three years from today). Works without a birth time, but then without the
    Ascendant, Midheaven and Moon: leave an unknown hour out. solar_arc_rate: true, naibod or degree.
    solar_arc_aspects: hard or major. Present the dates as the middle of a period, never as certain.
    """
    return _native(
        "solar_arc",
        *(year, month, day, hour, minute, lat, lng, tz),
        start_date=start_date,
        end_date=end_date,
        solar_arc_rate=solar_arc_rate,
        solar_arc_aspects=solar_arc_aspects,
    )


@mcp.tool()
def get_firdaria(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    lat: float | None = None,
    lng: float | None = None,
    tz: str | None = None,
    birth_sect: str | None = None,
    target_date: str | None = None,
    firdaria_nodes: str = "end",
) -> str:
    """
    Firdaria: which planet is in charge of the present years of life, since when and until when, with the
    sub-periods. For "what kind of period am I in?". Needs the birth time and place, or only birth_sect
    "day" or "night" if the person knows whether it was light. target_date is YYYY-MM-DD (default: today).
    firdaria_nodes places the lunar nodes in a night birth: end, after_mars or none. Relay the warnings.
    """
    return _native(
        "firdaria",
        *(year, month, day, hour, minute, lat, lng, tz),
        birth_sect=birth_sect,
        target_date=target_date,
        firdaria_nodes=firdaria_nodes,
    )


@mcp.tool()
def get_zodiacal_releasing(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    lat: float | None = None,
    lng: float | None = None,
    tz: str | None = None,
    target_date: str | None = None,
    releasing_from: str = "both",
    releasing_year: str = "360",
    releasing_capricorn: str = "27",
    releasing_loosing: str = "opposite",
    releasing_same_sign: str = "next_sign",
) -> str:
    """
    Zodiacal releasing: chapters of life with dates, from the Lot of Spirit (career) and the Lot of Fortune
    (body and livelihood), with peak periods and turning points. Needs an exact birth time and the place.
    target_date is YYYY-MM-DD (default: today). releasing_from: both, spirit or fortune; releasing_year: 360
    or 365.25 days; releasing_capricorn: 27 or 30 years; releasing_loosing: opposite or none;
    releasing_same_sign: next_sign or keep. A peak is an important and busy time, not a good one. Relay the
    warnings: a few minutes of birth time can change everything.
    """
    return _native(
        "zodiacal_releasing",
        *(year, month, day, hour, minute, lat, lng, tz),
        target_date=target_date,
        releasing_from=releasing_from,
        releasing_year=releasing_year,
        releasing_capricorn=releasing_capricorn,
        releasing_loosing=releasing_loosing,
        releasing_same_sign=releasing_same_sign,
    )


@mcp.tool()
def get_davison_chart(
    year: int,
    month: int,
    day: int,
    partner_year: int,
    partner_month: int,
    partner_day: int,
    hour: int | None = None,
    minute: int = 0,
    lat: float | None = None,
    lng: float | None = None,
    tz: str | None = None,
    partner_hour: int | None = None,
    partner_minute: int = 0,
    partner_lat: float | None = None,
    partner_lng: float | None = None,
    partner_tz: str | None = None,
    davison_method: str = "uncorrected",
    davison_lat: float | None = None,
    davison_lng: float | None = None,
) -> str:
    """
    The Davison chart of a relationship: a real sky at the moment and place halfway between two births.
    Unlike get_composite_chart it can be timed with transits. Leave out unknown times: the planets then come
    as ranges, without houses. davison_method: uncorrected, corrected (Midheaven of the composite), spherical
    (middle of the great circle), or reference_place with davison_lat and davison_lng. Relay the warnings.
    """
    known = {"hour": partner_hour, "lat": partner_lat, "lng": partner_lng, "tz": partner_tz}
    if partner_hour is not None:
        known["minute"] = partner_minute
    return _native(
        "davison",
        *(year, month, day, hour, minute, lat, lng, tz),
        partner={
            **{"year": partner_year, "month": partner_month, "day": partner_day},
            **{k: v for k, v in known.items() if v is not None},
        },
        davison_method=davison_method,
        davison_lat=davison_lat,
        davison_lng=davison_lng,
    )


@mcp.tool()
def get_draconic_chart(
    year: int,
    month: int,
    day: int,
    hour: int | None = None,
    minute: int = 0,
    lat: float | None = None,
    lng: float | None = None,
    tz: str | None = None,
    draconic_node: str = "mean",
) -> str:
    """
    The draconic chart: natal positions counted from the Moon's north node, with their contacts to the birth
    chart. A modern technique with a weak historical basis: say so, and use it only as an addition to the
    birth chart. Leave out an unknown time: the Moon and the angles are then not given as exact.
    draconic_node is mean (default) or true.
    """
    return _native(
        "draconic",
        *(year, month, day, hour, minute, lat, lng, tz),
        draconic_node=draconic_node,
    )


#: Tools that refuse an argument they do not have. FastMCP drops such arguments without a word, and a
#: misspelt date would then give the default period. The other tools keep that behaviour.
_STRICT_TOOLS = (
    "search_dates",
    "get_eclipses",
    "get_retrogrades",
    "get_profections",
    "get_solar_arc",
    "get_firdaria",
    "get_zodiacal_releasing",
    "get_davison_chart",
    "get_draconic_chart",
)


def _refuse_unknown_arguments() -> None:
    for tool in mcp._tool_manager.list_tools():
        if tool.name in _STRICT_TOOLS:
            model = tool.fn_metadata.arg_model
            model.model_config["extra"] = "forbid"
            model.model_rebuild(force=True)


_refuse_unknown_arguments()


def main() -> None:
    """Console entry point: serve over the transport named by ``ASTRO_MCP_TRANSPORT``."""
    transport = os.environ.get("ASTRO_MCP_TRANSPORT", "stdio").lower()
    if transport in ("http", "streamable-http", "streamable_http"):
        transport = "streamable-http"
    if transport not in ("stdio", "sse", "streamable-http"):
        print(
            f"Unknown ASTRO_MCP_TRANSPORT={transport!r}, falling back to stdio",
            file=sys.stderr,
        )
        transport = "stdio"
    # stdout carries the stdio protocol, so logs go to stderr
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    logging.getLogger("astrology-mcp").info(
        "Starting Sky Machine MCP server (transport=%s, host=%s, port=%s)",
        transport,
        HOST,
        PORT,
    )
    mcp.run(transport=transport)  # type: ignore[arg-type]


if __name__ == "__main__":
    main()
