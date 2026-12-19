"""MCP (Model Context Protocol) server exposing the engine as tools.

Run ``astro-engine-mcp`` (or ``python -m astro_engine.server.mcp_server``).
Requires the ``mcp`` extra: ``pip install 'astro-engine[mcp]'``.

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
        "ERROR: the 'mcp' package is required: pip install 'astro-engine[mcp]'",
        file=sys.stderr,
    )
    raise SystemExit(1) from None

from .. import clock
from ..profile import calculate_full_profile
from .common import geocode, load_profiles, read_reference, save_profiles

HOST = os.environ.get("ASTRO_MCP_HOST", "0.0.0.0")
PORT = int(os.environ.get("ASTRO_MCP_PORT") or os.environ.get("PORT") or "8765")

# host/port live in mcp.settings; FastMCP.run() does not accept them.
mcp = FastMCP("Astrology Engine", host=HOST, port=PORT)

_REFERENCE_FILES = {
    "western": "western",
    "vedic": "vedic",
    "bazi": "bazi",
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
    return {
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
) -> str:
    """
    Calculate an astrological chart (Western, Vedic, BaZi) based on birth data.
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
    return _chart(params)


@mcp.tool()
def get_astrology_reference(system: str) -> str:
    """
    Retrieve authentic interpretation guidelines for a specific astrological system.
    Use this to ground your readings instead of hallucinating meanings.
    Valid systems: 'western', 'vedic', 'bazi', 'health', 'synastry', 'consultation'.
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
        found = geocode(city_name, user_agent="Astro-MCP", timeout=10)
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
def get_numerology(year: int, month: int, day: int, full_name: str = "") -> str:
    """
    Calculate core numerology: Life Path number, Personal Year, and
    (if name provided) Expression and Soul Urge numbers.
    Master numbers 11/22/33 are preserved (not reduced).
    """
    params = _birth(
        year, month, day, 12, 0, 0, 0, "UTC", time_known=False, systems=["western"], mode="numerology"
    )
    if full_name:
        params["full_name"] = full_name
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
        "Starting Astrology MCP server (transport=%s, host=%s, port=%s)",
        transport,
        HOST,
        PORT,
    )
    mcp.run(transport=transport)  # type: ignore[arg-type]


if __name__ == "__main__":
    main()
