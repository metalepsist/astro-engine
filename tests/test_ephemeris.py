"""Positions against JPL Horizons. ``horizons.json`` holds its values; nothing is fetched."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from sky_machine import body_longitudes, calculate_full_profile, julian_day
from sky_machine.angles import norm180
from sky_machine.ephemeris import body_longitude
from sky_machine.zodiac import sign_of

HORIZONS = json.loads((Path(__file__).parent / "horizons.json").read_text())["bodies"]

#: Largest accepted error in degrees. ``precision_note`` in the output quotes these.
LIMITS = {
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


@pytest.mark.parametrize("body", LIMITS)
def test_longitudes_match_horizons(body: str) -> None:
    ref = HORIZONS[body]
    worst = max(
        abs(norm180(body_longitude(body, ref["start_jd"] + i * ref["step_days"]) - lon))
        for i, lon in enumerate(ref["longitudes"])
    )
    assert worst <= LIMITS[body]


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


def test_precision_note_quotes_the_limits() -> None:
    data: dict[str, Any] = {"year": 2000, "month": 1, "day": 1, "mode": "moon_phase"}
    note = calculate_full_profile(data)["_meta"]["precision_note"]
    others = max(v for b, v in LIMITS.items() if b not in ("Moon", "Chiron"))
    assert f"Moon {LIMITS['Moon']:.1f}°" in note
    assert f"Chiron {LIMITS['Chiron']}°" in note
    assert f"other planets {others}°" in note
