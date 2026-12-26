"""Out-of-range dates get the engine's own message, the same on every Python version."""

from __future__ import annotations

from typing import Any

import pytest

from sky_machine import calculate_full_profile
from sky_machine.inputs import InputError

BIRTH = {"year": 1990, "month": 6, "day": 15, "hour": 14, "minute": 30, "lat": 40.7, "lng": -74.0}


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"year": 0}, "year must be between 1 and 9999, got 0"),
        ({"month": 13}, "month must be between 1 and 12, got 13"),
        ({"month": 2, "day": 29}, "day must be between 1 and 28 for 1990-02, got 29"),
        ({"year": 2024, "month": 2, "day": 30}, "day must be between 1 and 29 for 2024-02, got 30"),
        ({"day": 0}, "day must be between 1 and 30 for 1990-06, got 0"),
        ({"hour": 24}, "hour must be between 0 and 23, got 24"),
        ({"minute": 60}, "minute must be between 0 and 59, got 60"),
        (
            {"mode": "synastry", "partner": {**BIRTH, "day": 31}},
            "day must be between 1 and 30 for 1990-06, got 31",
        ),
        (
            {"mode": "transit", "transit_date": "2023-02-30"},
            "transit_date day must be between 1 and 28 for 2023-02, got 30",
        ),
        (
            {"mode": "transit", "transit_date": "tomorrow"},
            "transit_date must be written as YYYY-MM-DD, got 'tomorrow'",
        ),
        (
            {"mode": "horary", "question_time": "2023-02-01 24:00"},
            "question_time hour must be between 0 and 23, got 24",
        ),
        (
            {"mode": "horary", "question_time": "2023-02-01"},
            "question_time must be written as YYYY-MM-DD HH:MM, got '2023-02-01'",
        ),
        ({"mode": "solar_return", "target_year": 0}, "target_year must be between 1 and 9999, got 0"),
        (
            {"mode": "lunar_return", "target_year": 2026, "target_month": 13},
            "target_month must be between 1 and 12, got 13",
        ),
    ],
)
def test_message(fields: dict[str, Any], message: str) -> None:
    with pytest.raises(InputError) as error:
        calculate_full_profile({**BIRTH, **fields})
    assert str(error.value) == message


def test_rest_answers_400(rest_app: Any) -> None:
    from fastapi.testclient import TestClient

    response = TestClient(rest_app).post("/chart/natal", json={**BIRTH, "month": 2, "day": 30})
    assert response.status_code == 400
    assert "day must be between 1 and 28 for 1990-02, got 30" in response.text
