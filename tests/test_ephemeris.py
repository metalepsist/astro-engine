"""Positions against JPL Horizons. ``horizons.json`` holds its values; nothing is fetched."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

from sky_machine import body_longitudes, calculate_full_profile, julian_day
from sky_machine.angles import norm180
from sky_machine.ephemeris import _longitude, ayanamsha_lahiri, body_longitude, is_precise
from sky_machine.sky.events import date_search, retrograde_table
from sky_machine.sky.positions import BODIES
from sky_machine.zodiac import sign_of

HORIZONS = json.loads((Path(__file__).parent / "horizons.json").read_text())["bodies"]

#: Largest accepted error in degrees. ``precision_note`` in the output quotes 10" and Chiron's.
LIMITS = dict.fromkeys(BODIES, 10 / 3600) | {"Chiron": 0.8}
#: The same for the simpler formulas, which serve the years outside 1600-2200.
SIMPLE_LIMITS = {
    "Sun": 0.02,
    "Moon": 0.105,
    "Mercury": 0.03,
    "Venus": 0.03,
    "Mars": 0.06,
    "Jupiter": 0.04,
    "Saturn": 0.06,
    "Uranus": 0.04,
    "Neptune": 0.04,
    "Pluto": 0.045,  # from 1700 on, the others from 1900 on
    "Chiron": 0.8,
}


def worst_error(body: str, longitude: Callable[[str, float], float]) -> float:
    ref = HORIZONS[body]
    return max(
        abs(norm180(longitude(body, ref["start_jd"] + i * ref["step_days"]) - lon))
        for i, lon in enumerate(ref["longitudes"])
    )


@pytest.mark.parametrize("body", LIMITS)
def test_longitudes_match_horizons(body: str) -> None:
    assert worst_error(body, body_longitude) <= LIMITS[body]


@pytest.mark.parametrize("body", SIMPLE_LIMITS)
def test_simpler_formulas_match_horizons(body: str) -> None:
    assert worst_error(body, lambda b, jd: _longitude(b, jd, precise=False)) <= SIMPLE_LIMITS[body]


# Pluto crossing 0° Aquarius, interpolated from hourly Horizons positions (UT). It moves about 1' a day
# here, so an error of 1.5' is worth a day.
@pytest.mark.parametrize(
    ("moment", "before", "after"),
    [
        (datetime(2023, 3, 23, 12, 23), "Capricorn", "Aquarius"),
        (datetime(2023, 6, 11, 9, 34), "Aquarius", "Capricorn"),
        (datetime(2024, 1, 21, 0, 57), "Capricorn", "Aquarius"),
        (datetime(2024, 9, 1, 23, 55), "Aquarius", "Capricorn"),
        (datetime(2024, 11, 19, 20, 39), "Capricorn", "Aquarius"),
    ],
)
def test_pluto_ingresses(moment: datetime, before: str, after: str) -> None:
    margin = timedelta(hours=30)
    for at, sign in ((moment - margin, before), (moment + margin, after)):
        assert sign_of(body_longitude("Pluto", julian_day(at)))[0] == sign


def test_pluto_turns_retrograde_every_year() -> None:
    speeds = [body_longitudes(julian_day(datetime(2025, m, 1)))[1]["Pluto"] for m in range(1, 13)]
    assert speeds[6] < 0 < speeds[0]


def test_one_body_equals_the_full_table() -> None:
    jd = 2448058.3
    assert {b: body_longitude(b, jd) for b in body_longitudes(jd)[0]} == body_longitudes(jd)[0]


def _meta(year: int, **more: Any) -> dict[str, Any]:
    data: dict[str, Any] = {"year": year, "month": 1, "day": 1, "mode": "moon_phase", **more}
    meta: dict[str, Any] = calculate_full_profile(data)["_meta"]
    return meta


def test_precision_note_quotes_the_limits() -> None:
    meta = _meta(2000)
    assert meta["position_method"] == "precise"
    assert f"planets {LIMITS['Moon'] * 3600:.0f} arcseconds" in meta["precision_note"]
    assert f"Chiron {LIMITS['Chiron']}°" in meta["precision_note"]


@pytest.mark.parametrize(
    ("year", "method"),
    [(1, "approximate"), (1599, "approximate"), (1600, "precise"), (2200, "precise"), (2201, "approximate")],
)
def test_every_year_has_a_chart_that_names_its_method(year: int, method: str) -> None:
    for mode in ("natal", "moon_phase", "event_chart"):
        assert _meta(year, mode=mode, hour=12, lat=37.5, lng=127.0, tz="UTC")["position_method"] == method


def test_methods_meet_without_a_jump() -> None:
    """A chart on either side of the border differs by no more than the simpler formulas are off."""
    for border in (julian_day(datetime(1600, 1, 1)), julian_day(datetime(2201, 1, 1))):
        assert is_precise(border - 0.01) != is_precise(border + 0.01)
        assert abs(ayanamsha_lahiri(border - 0.01) - ayanamsha_lahiri(border + 0.01)) < 0.07
        for body in ("Sun", "Moon", "Jupiter", "Saturn", "North Node", "Chiron"):
            motion = body_longitude(body, border + 0.01) - body_longitude(body, border - 0.01)
            assert abs(norm180(motion)) < 0.02 * 15 + 0.1


# The value by which the Indian Calendar Reform Committee defined it.
def test_ayanamsha_matches_its_definition() -> None:
    defined = 23 + 15 / 60 + 0.658 / 3600
    assert ayanamsha_lahiri(julian_day(datetime(1956, 3, 21))) == pytest.approx(defined, abs=1 / 3600)


@pytest.mark.parametrize("planet", ["Mercury", "Mars", "Pluto"])
def test_charts_agree_with_the_date_search(planet: str) -> None:
    """Two minutes before and after a sign change or a station, the chart gives what the search says."""
    span = {"start_date": "2023-01-01", "end_date": "2025-12-31"}

    def at(stamp: str, minutes: int) -> float:
        return julian_day(datetime.strptime(stamp, "%Y-%m-%d %H:%M") + timedelta(minutes=minutes))

    stays = date_search({**span, "conditions": [{"planet": planet}]})["conditions"][0]["stays"]
    assert len(stays) > 2
    for old, new in pairwise(stays):
        assert sign_of(body_longitude(planet, at(new["start_utc"], -2)))[0] == old["sign"]
        assert sign_of(body_longitude(planet, at(new["start_utc"], 2)))[0] == new["sign"]
    for turn in retrograde_table({**span, "planet": planet})["retrogrades"]:
        for key, sign in (("retrograde_start", 1), ("retrograde_end", -1)):
            before, after = (body_longitudes(at(turn[key]["utc"], m))[1][planet] for m in (-2, 2))
            assert before * sign > 0 > after * sign
