"""Western timing techniques against published tables and worked examples, and values found independently.

The births are made up. Sources are named at each test.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import pytest

from sky_machine import calculate_full_profile, clock
from sky_machine.inputs import InputError
from sky_machine.western.native import RULERS, Native
from sky_machine.zodiac import SIGNS

NYC = {"year": 1990, "month": 6, "day": 15, "hour": 14, "minute": 30, "lat": 40.7128, "lng": -74.006,
       "tz": "America/New_York"}  # fmt: skip
SYDNEY = {"year": 1985, "month": 11, "day": 3, "hour": 6, "minute": 45, "lat": -33.8688, "lng": 151.2093,
          "tz": "Australia/Sydney"}  # fmt: skip
LEAP = {"year": 2000, "month": 2, "day": 29, "hour": 8, "minute": 15, "lat": 28.6139, "lng": 77.209,
        "tz": "Asia/Kolkata"}  # fmt: skip


def _run(mode: str, birth: dict[str, Any], **fields: Any) -> dict[str, Any]:
    return calculate_full_profile({**birth, "mode": mode, **fields})[mode]  # type: ignore[no-any-return]


def _without_time(birth: dict[str, Any]) -> dict[str, Any]:
    return {**{k: v for k, v in birth.items() if k not in ("hour", "minute")}, "time_known": False}


# ── Shared rules ────────────────────────────────────────────────────────────
def test_traditional_rulers() -> None:
    """Ptolemy, Tetrabiblos I 17."""
    assert [RULERS[s] for s in SIGNS] == [
        *("Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury"),
        *("Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"),
    ]


def test_leap_day_birthdays_follow_the_sun() -> None:
    """The Sun is back after 365.2422 days: 5 h 49 min later each year, one day earlier after a leap year."""
    native = Native.from_data(dict(LEAP))
    for age in range(1, 100):
        day = native.birthday(age)
        if (native.local.year + age) % 4 == 0 and native.local.year + age != 2100:
            assert (day.month, day.day) == (2, 29)
        else:
            assert day in (date(day.year, 2, 28), date(day.year, 3, 1))
            assert abs(
                datetime(day.year, day.month, day.day, 12) - native.local - timedelta(age * 365.2422)
            ) < (timedelta(days=1))
    assert [native.birthday(a).isoformat() for a in (1, 2, 3)] == ["2001-02-28", "2002-02-28", "2003-03-01"]
    assert native.age_on(date(2001, 2, 27)) == 0 and native.age_on(date(2001, 2, 28)) == 1


@pytest.mark.parametrize("birth", [NYC, SYDNEY, LEAP])
def test_unread_fields_are_named(birth: dict[str, Any]) -> None:
    result = calculate_full_profile({**birth, "mode": "profections", "target": "2030-01-01"})
    assert result["ignored_fields"] == ["target"]
    assert "did you mean target_date?" in result["input_warning"]
    assert "ignored_fields" not in calculate_full_profile({**birth, "mode": "profections", "gender": "f"})
    assert "ignored_fields" not in calculate_full_profile({**birth, "mode": "moon_phase", "target": "2030"})


def test_rest_reports_unread_fields_and_uses_no_defaults(rest_app: Any) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(rest_app)
    for path in ("/chart", "/chart/profections"):
        body = {**NYC, "mode": "profections"}
        assert client.post(path, json={**body, "when": 1}).json()["ignored_fields"] == ["when"]
        assert "ignored_fields" not in client.post(path, json=body).json()
        no_place = {k: v for k, v in body.items() if k != "lat"}
        response = client.post(path, json=no_place)
        assert response.status_code == 400 and "birthplace" in response.json()["detail"]
    assert "ignored_fields" not in client.post("/chart", json={**NYC, "mode": "panchang", "when": 1}).json()


# ── Profections ─────────────────────────────────────────────────────────────
#: Dorotheus, Carmen Astrologicum IV 1, table 4.1 of the edition named in western-timing.md: ages in each
#: place. Its misprints (25 for 13+12, 69 for 68, 70 for 69, 72 for 71) are left out.
DOROTHEUS = {
    1: (0, 12, 24, 36, 48, 60, 72, 84, 96),
    2: (1, 37, 49, 61, 73, 85, 97),
    3: (2, 14, 26, 38, 50, 62, 74, 86, 98),
    4: (3, 15, 27, 39, 51, 63, 75, 87, 99),
    7: (6, 18, 30, 42, 54, 66, 78, 90),
    8: (7, 19, 43, 55, 67, 79, 91),
    10: (9, 21, 33, 45, 57, 81, 93),
    12: (11, 23, 35, 47, 59, 83, 95),
}


def test_profection_table_of_dorotheus() -> None:
    rising = SIGNS.index(_run("profections", NYC)["counted_from"]["sign"])
    for house, ages in DOROTHEUS.items():
        for age in ages:
            year = _run("profections", NYC, target_date=f"{1990 + age}-06-15")["year"]
            assert (year["age"], year["house"]) == (age, house)
            assert year["sign"] == SIGNS[(rising + house - 1) % 12]
            assert year["lord_of_the_year"]["planet"] == RULERS[year["sign"]]


def test_profection_counted_as_in_valens() -> None:
    """Valens IV 11: in the 35th year from Virgo, dividing by 12, "11 signs ... to Saturn in Cancer".

    The 35th year is the one after the 34th birthday.
    """
    virgo = next(
        b
        for h in range(24)
        if (b := {**NYC, "hour": h}) and _run("profections", b)["counted_from"]["sign"] == "Virgo"
    )
    assert _run("profections", virgo, target_date="2024-06-15")["year"]["sign"] == "Cancer"


def test_profection_changes_on_the_birthday() -> None:
    before = _run("profections", NYC, target_date="2027-06-14")
    after = _run("profections", NYC, target_date="2027-06-15")
    assert (before["year"]["age"], after["year"]["age"]) == (36, 37)
    assert before["year"]["end"] == after["year"]["start"] == "2027-06-15"
    assert before["month"]["end"] == "2027-06-15" and after["month"]["sign"] == after["year"]["sign"]
    assert len(after["months"]) == 12
    assert all(a["end"] == b["start"] for a, b in zip(after["months"], after["months"][1:], strict=False))
    # the Sun's return is the birthday of the old texts
    returned = datetime.fromisoformat(after["year"]["sun_returns_utc"])
    assert abs(returned - datetime(2027, 6, 15, 12)) < timedelta(days=1.5)


def test_today_is_the_date_at_the_birthplace() -> None:
    with clock.frozen(datetime(2026, 11, 2, 14, 0)):  # already 3 November in Sydney
        assert _run("profections", SYDNEY)["year"]["age"] == 41


def test_profection_at_the_edge_of_a_sign() -> None:
    """The minute at which the ascendant changes sign, found by looking at each minute of the day."""
    signs = [
        _run("profections", {**SYDNEY, "hour": 6, "minute": m})["counted_from"]["sign"] for m in range(60)
    ]
    change = next((m for m in range(1, 60) if signs[m] != signs[m - 1]), None)
    if change is None:
        signs = [
            _run("profections", {**SYDNEY, "hour": 7, "minute": m})["counted_from"]["sign"] for m in range(60)
        ]
        change = next(m for m in range(1, 60) if signs[m] != signs[m - 1])
        birth = {**SYDNEY, "hour": 7}
    else:
        birth = dict(SYDNEY)
    at = {**birth, "minute": change - 1}
    result = _run("profections", at)
    assert result["birth_time_margin"]["minutes_later"] == 1
    other = result["if_birth_time_is_off"][0]
    assert other["birth"] == "1 minute later" and other["counted_from"] == signs[change]
    assert other["sign"] == _run("profections", {**birth, "minute": change})["year"]["sign"]
    assert "close to the edge" in result["warnings"][0]


def test_profection_without_a_birth_time() -> None:
    for birth in (_without_time(NYC), {k: v for k, v in NYC.items() if k != "hour"}):
        with pytest.raises(InputError, match="without the birth time: every year is counted.*noon is not"):
            _run("profections", birth)
    result = calculate_full_profile({**_without_time(NYC), "mode": "profections", "profection_from": "sun"})
    assert result["profections"]["counted_from"]["sign"] == "Gemini"
    assert "differs from the usual one" in result["profections"]["warnings"][0]
    assert "house" not in result["profections"]["year"]["lord_of_the_year"]["natal"]
    assert "noon" not in result["time_info"]["note"]
    with pytest.raises(InputError, match="birthplace"):
        _run("profections", {k: v for k, v in NYC.items() if k != "lat"})
    changing = {"year": 1990, "month": 6, "day": 21, "tz": "UTC", "time_known": False}
    with pytest.raises(InputError, match="went from Gemini into Cancer"):
        _run("profections", changing, profection_from="sun")


def test_profection_houses_differ_only_in_the_planets_switched_on() -> None:
    whole = _run("profections", SYDNEY, target_date="2020-01-01")
    equal = _run("profections", SYDNEY, target_date="2020-01-01", profection_houses="equal")
    assert whole["year"]["sign"] == equal["year"]["sign"] == equal["year"]["from"]["sign"]
    everyone: list[str] = []
    for age in range(12):
        year = _run("profections", SYDNEY, target_date=f"{1986 + age}-01-01", profection_houses="equal")
        everyone += year["year"]["natal_planets_there"]
    assert len(everyone) == len(set(everyone)) == 10


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"target_date": "1980-01-01"}, "before the birth"),
        ({"target_date": "2027"}, "target_date must be written as"),
        ({"profection_from": "venus"}, "profection_from must be one of ascendant, sun"),
        ({"profection_houses": "placidus"}, "must be one of whole_sign, equal"),
    ],
)
def test_profection_errors(fields: dict[str, Any], message: str) -> None:
    with pytest.raises(InputError, match=message):
        _run("profections", NYC, **fields)
