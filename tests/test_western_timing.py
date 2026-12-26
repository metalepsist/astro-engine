"""Western timing techniques against published tables and worked examples, and values found independently.

The births are made up. Sources are named at each test.
"""

from __future__ import annotations

import importlib
import json
from datetime import date, datetime, timedelta
from fractions import Fraction
from math import asin, atan2, cos, degrees, radians, sin, sqrt
from typing import Any

import pytest

from sky_machine import calculate_full_profile, clock
from sky_machine.ephemeris import body_longitudes
from sky_machine.inputs import InputError
from sky_machine.planets import TEN_PLANETS
from sky_machine.western.davison import average_place, spherical_place
from sky_machine.western.draconic import true_node
from sky_machine.western.native import RULERS, Native
from sky_machine.western.zodiacal_releasing import YEARS, release
from sky_machine.zodiac import SIGNS

draconic_module = importlib.import_module("sky_machine.western.draconic")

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


# ── Solar arc ───────────────────────────────────────────────────────────────
#: JPL Horizons (DE441), geocentric apparent ecliptic longitude of date (quantity 31), retrieved 2026-12-26,
#: for the made-up birth SYDNEY, 1985-11-02 19:45 UT, and the Sun 0, 20, 40, 60 and 80 days later.
HORIZONS_SUN = (220.3322417, 240.4589923, 260.7382328, 281.1047484, 301.4829732)
HORIZONS = {
    "Sun": 220.3322417,
    "Moon": 95.6557294,
    "Mercury": 242.6518710,
    "Venus": 201.4903931,
    "Mars": 183.8775020,
    "Jupiter": 308.6166990,
    "Saturn": 238.3265464,
    "Uranus": 256.0175331,
    "Neptune": 271.5532229,
    "Pluto": 214.9095882,
}


def _horizons_arc(days: float) -> float:
    """The Sun's motion after ``days``, from a polynomial through the five values."""
    x = [0, 20, 40, 60, 80]
    total = 0.0
    for i, value in enumerate(HORIZONS_SUN):
        term = value
        for j in range(5):
            if j != i:
                term *= (days - x[j]) / (x[i] - x[j])
        total += term
    return total - HORIZONS_SUN[0]


def _expected_dates() -> dict[tuple[str, str, int], datetime]:
    out = {}
    for a, lon_a in HORIZONS.items():
        for b, lon_b in HORIZONS.items():
            for angle in range(0, 360, 45):
                arc = (lon_b + angle - lon_a) % 360
                if a == b or not _horizons_arc(1) < arc < _horizons_arc(79):
                    continue
                low, high = 0.0, 80.0
                while high - low > 1e-6:
                    middle = (low + high) / 2
                    low, high = (middle, high) if _horizons_arc(middle) < arc else (low, middle)
                out[a, b, min(angle, 360 - angle)] = datetime(1985, 11, 2, 19, 45) + timedelta(low * 365.2422)
    return out


def test_solar_arc_dates_from_horizons_positions() -> None:
    angles = {"conjunction": 0, "semisquare": 45, "square": 90, "sesquiquadrate": 135, "opposition": 180}
    rows: list[dict[str, Any]] = []
    for start in range(1986, 2064, 20):
        fields = {"start_date": f"{start}-01-01", "end_date": f"{start + 19}-12-31"}
        rows += _run("solar_arc", SYDNEY, **fields)["exact_in_range"]
    found = {(r["directed"], r["natal"], angles[r["aspect"]]): r for r in rows}
    expected = _expected_dates()
    assert len(expected) > 100
    for key, moment in expected.items():
        assert abs(datetime.fromisoformat(found[key]["exact"]) - moment) <= timedelta(days=3), key


def test_solar_arc_rates() -> None:
    """0°59'08" and 1° a year; the true arc is slowest for births before July, when the Sun is slowest."""
    at_40 = {
        rate: _run("solar_arc", NYC, start_date="2030-06-15", end_date="2030-06-16", solar_arc_rate=rate)[
            "arc_at_start"
        ]
        for rate in ("true", "naibod", "degree")
    }
    assert at_40["naibod"] == pytest.approx(40 * (59 / 60 + 8.33 / 3600), abs=0.02)
    assert at_40["degree"] == pytest.approx(40, abs=0.02)
    assert 38.0 < at_40["true"] < 38.5  # 40 days at 0°57' to 0°57'30"


def test_solar_arc_moves_with_the_birth_time_as_stated() -> None:
    def dates(minute: int) -> dict[tuple[str, ...], str]:
        rows = _run("solar_arc", {**NYC, "minute": minute}, start_date="2010-01-01", end_date="2035-12-31")
        return {(r["directed"], r["aspect"], r["natal"]): r for r in rows["exact_in_range"]}

    now, later = dates(30), dates(34)
    angles = [k for k in now if k in later and {"Ascendant", "Midheaven"} & set(k)]
    assert len(angles) > 20
    for key in angles:
        moved = datetime.fromisoformat(later[key]["exact"]) - datetime.fromisoformat(now[key]["exact"])
        assert abs(moved.days) == pytest.approx(4 * now[key]["days_per_minute_of_birth_time"], abs=12)
    planets = [k for k in now if k in later and not {"Ascendant", "Midheaven", "Moon"} & set(k)]
    assert all(now[k]["days_per_minute_of_birth_time"] <= 0.5 for k in planets)


def test_solar_arc_without_a_birth_time() -> None:
    fields = {"start_date": "2010-01-01", "end_date": "2029-12-31"}
    result = _run("solar_arc", _without_time(NYC), **fields)
    assert [x["point"] for x in result["left_out"]] == ["Ascendant and Midheaven", "Moon"]
    rows = result["exact_in_range"]
    assert not {"Ascendant", "Midheaven", "Moon"} & {r[k] for r in rows for k in ("directed", "natal")}
    for hour in (0, 23):  # the real date lies within the stated uncertainty, whatever the hour
        timed = {
            (r["directed"], r["aspect"], r["natal"]): r["exact"]
            for r in _run("solar_arc", {**NYC, "hour": hour}, **fields)["exact_in_range"]
        }
        for r in rows:
            exact = timed.get((r["directed"], r["aspect"], r["natal"]))
            if exact:
                off = abs((datetime.fromisoformat(exact) - datetime.fromisoformat(r["exact"])).days)
                assert off <= r["uncertain_by_days"] + 3, r


def test_solar_arc_across_0_aries_and_on_a_leap_day() -> None:
    result = _run("solar_arc", LEAP, start_date="2000-02-29", end_date="2030-02-28")
    assert result["arc_at_start"] == 0 and 29 < result["arc_at_end"] < 31
    exact = [r["exact"] for r in result["exact_in_range"]]
    assert exact == sorted(exact)
    # the natal Sun is at 9° Pisces: the directed Sun passes 0° Aries after 20 or 21 years
    later = _run("solar_arc", LEAP, start_date="2022-01-01")
    assert later["directed_positions_at_start"]["Sun"]["sign"] == "Aries"


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"start_date": "2030-01-01", "end_date": "2029-01-01"}, "is before start_date"),
        ({"start_date": "1980-01-01"}, "before the birth"),
        ({"end_date": "2150-01-01"}, "up to the age of 120"),
        ({"start_date": "1990-06-15", "end_date": "2100-01-01"}, "more than 200 dates"),
        ({"solar_arc_rate": "mean"}, "must be one of true, naibod, degree"),
    ],
)
def test_solar_arc_errors(fields: dict[str, Any], message: str) -> None:
    with pytest.raises(InputError, match=message):
        _run("solar_arc", NYC, **fields)


# ── Firdaria ────────────────────────────────────────────────────────────────
#: Al-Biruni, Elements of Astrology § 438-439 (Wright): lord and years by day, by night, and the length of a
#: seventh in years, months, days of 30-day months (hours left out: the table has misprints there).
BIRUNI = [
    ("Sun", 10, "Moon", 9),
    ("Venus", 8, "Saturn", 11),
    ("Mercury", 13, "Jupiter", 12),
    ("Moon", 9, "Mars", 7),
    ("Saturn", 11, "Sun", 10),
    ("Jupiter", 12, "Venus", 8),
    ("Mars", 7, "Mercury", 13),
    ("North Node", 3, "North Node", 3),
    ("South Node", 2, "South Node", 2),
]
BIRUNI_SEVENTHS = {"Sun": (1, 5, 4), "Moon": (1, 3, 12), "Venus": (1, 1, 21), "Saturn": (1, 6, 25),
                   "Mercury": (1, 10, 8), "Jupiter": (1, 8, 17), "Mars": (1, 0, 0)}  # fmt: skip
NIGHT = {**NYC, "hour": 23}


@pytest.mark.parametrize(("birth", "column"), [(NYC, 0), (NIGHT, 2)])
def test_firdaria_table_of_al_biruni(birth: dict[str, Any], column: int) -> None:
    result = _run("firdaria", birth, target_date="2000-01-01")
    assert result["rules"]["sect"] == ("day", "night")[column // 2]
    periods = result["periods"]
    assert [(p["lord"], p["years"]) for p in periods] == [row[column : column + 2] for row in BIRUNI]
    age = 0
    for p in periods:
        assert p["from_age"] == age and p["start"] == f"{1990 + age}-06-15"
        age = p["to_age"]
        current = _run("firdaria", birth, target_date=p["start"])["current"]
        assert current["lord"] == p["lord"]
        if "Node" in p["lord"]:
            assert current["sub_period"] is None and "sub_periods" not in current
            continue
        subs = current["sub_periods"]
        years, months, days = BIRUNI_SEVENTHS[p["lord"]]
        for s in subs:
            length = (date.fromisoformat(s["end"]) - date.fromisoformat(s["start"])).days
            assert length == pytest.approx((years + months / 12 + days / 360) * 365.25, abs=2)
        assert subs[0]["lord"] == p["lord"] and len({s["lord"] for s in subs}) == 7
        assert subs[0]["start"] == p["start"] and subs[-1]["end"] == p["end"]
    assert age == 75


def test_firdaria_sub_periods_descend() -> None:
    """Al-Biruni § 395: "the second to it in partnership with the planet next below it and so on"."""
    subs = _run("firdaria", NYC, target_date="1995-01-01")["current"]["sub_periods"]
    assert [s["lord"] for s in subs] == ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
    subs = _run("firdaria", NYC, target_date="2035-01-01")["current"]["sub_periods"]
    assert [s["lord"] for s in subs][:3] == ["Saturn", "Jupiter", "Mars"]


def test_firdaria_nodes_after_mars() -> None:
    """In this reading the nodes have the ages 39-44. By day nothing changes."""
    periods = _run("firdaria", NIGHT, firdaria_nodes="after_mars")["periods"]
    assert [(p["lord"], p["to_age"]) for p in periods][3:] == [
        ("Mars", 39), ("North Node", 42), ("South Node", 44), ("Sun", 54), ("Venus", 62), ("Mercury", 75)
    ]  # fmt: skip
    assert _run("firdaria", NYC, firdaria_nodes="after_mars")["periods"] == _run("firdaria", NYC)["periods"]
    without = _run("firdaria", NIGHT, firdaria_nodes="none", target_date="2060-06-15")
    assert without["cycle"] == 2 and without["current"]["lord"] == "Moon"


def test_firdaria_warns_when_the_node_rule_matters() -> None:
    result = _run("firdaria", NIGHT, target_date="2030-01-01")
    assert result["current"]["lord"] == "Sun"
    assert result["other_node_rule"] == {"firdaria_nodes": "after_mars", "current_lords": "North Node"}
    assert "schools differ" in result["warnings"][0]
    assert not _run("firdaria", NIGHT, target_date="2020-01-01")["warnings"]


def test_firdaria_starts_again_after_75_years() -> None:
    result = _run("firdaria", NYC, target_date="2066-01-01")
    assert result["cycle"] == 2 and result["current"]["lord"] == "Sun"
    assert result["current"]["start"] == "2065-06-15"


@pytest.mark.parametrize(
    ("birth", "sunrise", "sunset"),
    [
        # US Naval Observatory, aa.usno.navy.mil/api/rstt/oneday: upper limb, with refraction
        ({**NYC, "month": 6, "day": 15}, (5, 24), (20, 29)),
        ({**SYDNEY, "year": 1990}, (5, 54), (19, 24)),
    ],
)
def test_firdaria_at_sunrise_and_sunset(
    birth: dict[str, Any], sunrise: tuple[int, int], sunset: tuple[int, int]
) -> None:
    for (hour, minute), before, after in ((sunrise, "night", "day"), (sunset, "day", "night")):
        moment = datetime(2000, 1, 1, hour, minute)
        for shift, expected in ((-20, before), (20, after)):
            at = moment + timedelta(minutes=shift)
            result = _run("firdaria", {**birth, "hour": at.hour, "minute": at.minute})
            assert result["rules"]["sect"] == expected
        result = _run("firdaria", {**birth, "hour": hour, "minute": minute})
        assert "close to sunrise or sunset" in result["warnings"][-1]
        assert result["if_birth_time_is_off"]["birth_sect"] != result["rules"]["sect"]


def test_firdaria_needs_only_day_or_night() -> None:
    birth = _without_time(NYC)
    with pytest.raises(InputError, match='birth time: the order.*"birth_sect": "day"'):
        _run("firdaria", birth)
    result = _run("firdaria", birth, birth_sect="day", target_date="2027-01-01")
    timed = _run("firdaria", NYC, target_date="2027-01-01")
    assert result["periods"] == timed["periods"]
    assert "unknown" in result["current"]["natal_lord"] and "house" in timed["current"]["natal_lord"]
    against = _run("firdaria", NYC, birth_sect="night")
    assert against["rules"]["sect"] == "night" and "it was day" in against["warnings"][-1]


def test_firdaria_on_a_leap_day() -> None:
    periods = _run("firdaria", LEAP)["periods"]
    assert [p["start"] for p in periods[:3]] == ["2000-02-29", "2010-02-28", "2018-02-28"]
    assert periods[4]["start"] == "2040-02-29" and periods[-1]["end"] == "2075-02-28"


# ── Zodiacal releasing: the worked examples of Valens, Anthologies IV (Riley) ──
def _released(first: str, years: float, **kwargs: Any) -> list[tuple[str, float]]:
    steps = release(SIGNS.index(first), Fraction(years) * 12, YEARS, **kwargs)
    return [(SIGNS[s.sign], float(s.length)) for s in steps]


def test_releasing_valens_iv_4_aries() -> None:
    """ "Mars allots 15 years ... Next it assigns to Aquarius the remaining 11 months to fill out the 15"."""
    months = [15, 8, 20, 25, 19, 20, 8, 15, 12, 27, 11]
    assert _released("Aries", 15) == list(zip(SIGNS, months, strict=False))


def test_releasing_valens_iv_4_gemini_goes_on_from_the_opposite_sign() -> None:
    """ "the remaining 2 years 5 months are allotted beginning with Sagittarius"."""
    steps = _released("Gemini", 20)
    assert sum(m for _, m in steps[:12]) == 17 * 12 + 7
    assert steps[12:] == [("Sagittarius", 12), ("Capricorn", 17)]
    assert _released("Gemini", 20, loosing=False)[12:] == [("Gemini", 20), ("Cancer", 9)]
    longer = {s for s in SIGNS if len(_released(s, YEARS[s])) > 12}
    assert longer == {"Gemini", "Cancer", "Leo", "Virgo", "Capricorn", "Aquarius"}


def test_releasing_valens_iv_8() -> None:
    """The man who died in his 70th year: Fortune in Leo, Spirit in Scorpio."""
    assert [YEARS[s] for s in ("Leo", "Virgo", "Libra", "Scorpio")] == [19, 20, 8, 15]
    assert _released("Sagittarius", 7) == [
        ("Sagittarius", 12), ("Capricorn", 27), ("Aquarius", 30), ("Pisces", 12), ("Aries", 3)
    ]  # fmt: skip
    assert YEARS["Scorpio"] + YEARS["Sagittarius"] == 27
    assert YEARS["Scorpio"] + YEARS["Sagittarius"] + YEARS["Capricorn"] == 54
    steps = _released("Aquarius", 30)[:11]
    assert [m for _, m in steps] == [30, 12, 15, 8, 20, 25, 19, 20, 8, 15, 12]
    assert 54 + sum(m for _, m in steps) / 12 == pytest.approx(69 + 4 / 12)


def test_releasing_valens_iv_10_four_levels() -> None:
    """Fortune in Pisces, 3 years 7 months 15 days: Jupiter (Pisces), Mercury (Gemini), Mars (Scorpio).

    On the fourth level he stops at Taurus with 1 day 21 hours left. Its share is 1 day 16 hours by his own
    table, so by the rule the last 5 hours belong to Gemini.
    """
    at, sign, length, unit = Fraction(3 * 360 + 7 * 30 + 15), "Pisces", Fraction(12), Fraction(360)
    signs = []
    for _ in range(3):
        unit /= 12
        steps = release(SIGNS.index(sign), length * 12, YEARS)
        step = next(s for s in steps if s.start * unit <= at < (s.start + s.length) * unit)
        at -= step.start * unit
        sign, length = SIGNS[step.sign], step.length
        signs.append((sign, float(at)))
    assert signs[:2] == [("Gemini", 255), ("Scorpio", 25)]
    taurus = next(s for s in steps if s.sign == 1)
    assert float(25 - taurus.start * unit) == 1 + 21 / 24
    assert float(taurus.length * unit) == pytest.approx(1 + 16 / 24)


def test_releasing_year_of_valens_iv_9() -> None:
    """ "33rd year ... in its 33rd full year with respect to the distribution, plus 23 days"."""
    days = 32 * 365.25 + 215
    assert divmod(days, 360) == (33, 23)
    result = _run("zodiacal_releasing", NYC, releasing_from="spirit")["from_spirit"]
    assert result["counted_from"] == "Capricorn"
    born = date(1990, 6, 15)
    ends = [row["end"] for row in result["level_1"][:3]]
    assert ends == [(born + timedelta(days=360 * y)).isoformat() for y in (27, 57, 69)]
    result = _run("zodiacal_releasing", NYC, releasing_year=365.25, releasing_capricorn=30)["from_spirit"]
    assert result["level_1"][0]["end"] == "2020-06-15"


@pytest.mark.parametrize("birth", [NYC, SYDNEY, LEAP, {**NYC, "hour": 23}, {**SYDNEY, "hour": 1}])
def test_releasing_levels_fit_together(birth: dict[str, Any]) -> None:
    result = _run("zodiacal_releasing", birth, target_date="2040-03-01")
    fortune = result["lots"]["fortune"]
    lots = {k: SIGNS.index(v["sign"]) * 30 + v["deg"] for k, v in result["lots"].items()}
    asc = Native.from_data(dict(birth)).angles(Native.from_data(dict(birth)).jd)[0]
    # the ascendant is halfway between the two lots
    assert (lots["fortune"] + lots["spirit"] - 2 * asc + 180) % 360 - 180 == pytest.approx(0, abs=0.03)
    for name in ("fortune", "spirit"):
        r = result[f"from_{name}"]
        assert r["level_1"][0]["sign"] == r["counted_from"]
        one, two, three = (r["current"][f"level_{i}"] for i in (1, 2, 3))
        assert one["start"] <= two["start"] <= three["start"] <= "2040-03-01"
        assert "2040-03-01" <= three["end"] <= two["end"] <= one["end"]
        for rows, whole in ((r["level_2"], one), (r["level_1"], None)):
            assert all(a["end"] == b["start"] for a, b in zip(rows, rows[1:], strict=False))
            if whole:
                assert (rows[0]["start"], rows[-1]["end"]) == (whole["start"], whole["end"])
        for row in r["level_1"] + r["level_2"]:
            angle = (SIGNS.index(row["sign"]) - SIGNS.index(fortune["sign"])) % 12
            assert ("peak" in row) == (angle in (0, 3, 6, 9))
            assert ("strongest" in row.get("peak", "")) == (angle == 9)


def test_releasing_both_lots_in_one_sign() -> None:
    """Valens IV 4: "the forecasts of activity from the sign immediately following". Born near a new Moon."""
    birth = {**NYC, "year": 1990, "month": 6, "day": 22, "hour": 14}
    result = _run("zodiacal_releasing", birth)
    assert result["lots"]["fortune"]["sign"] == result["lots"]["spirit"]["sign"]
    first = SIGNS.index(result["from_fortune"]["counted_from"])
    assert result["from_spirit"]["counted_from"] == SIGNS[(first + 1) % 12]
    assert "both lots are in" in result["warnings"][0]
    kept = _run("zodiacal_releasing", birth, releasing_same_sign="keep")
    assert kept["from_spirit"]["level_1"] == kept["from_fortune"]["level_1"]


def test_releasing_warns_near_the_edge_of_a_sign() -> None:
    """Moving the birth by the minutes given must bring the other periods, and one minute less must not."""
    seen = 0
    for minute in range(0, 180, 10):
        birth = {**NYC, "hour": 13 + minute // 60, "minute": minute % 60}
        result = _run("zodiacal_releasing", birth, target_date="2030-01-01")
        minutes = result["birth_time_margin"]["minutes_later"]
        warned = "if_birth_time_is_off" in result
        nearest = min(v for v in list(result["birth_time_margin"].values())[:2] + [99] if v is not None)
        assert warned == (nearest <= 15)
        if minutes is None or minutes > 15:
            continue
        seen += 1
        other = result["if_birth_time_is_off"][-1]
        for shift, same in ((minutes, True), (minutes - 1, False)):
            at = datetime(1990, 6, 15, birth["hour"], birth["minute"]) + timedelta(minutes=shift)
            moved = _run(
                "zodiacal_releasing", {**NYC, "hour": at.hour, "minute": at.minute}, target_date="2030-01-01"
            )
            found = [moved[f"from_{n}"]["counted_from"] for n in ("fortune", "spirit")]
            assert (found == [other[f"from_{n}"]["counted_from"] for n in ("fortune", "spirit")]) is same
    assert seen >= 2


def test_releasing_needs_time_and_place() -> None:
    with pytest.raises(InputError, match="without the birth time: all periods are counted from the Lots"):
        _run("zodiacal_releasing", _without_time(NYC))
    with pytest.raises(InputError, match="without the birthplace"):
        _run("zodiacal_releasing", {k: v for k, v in NYC.items() if k not in ("lat", "lng")})


def test_releasing_does_not_call_a_peak_good() -> None:
    assert "not a good time" in _run("zodiacal_releasing", NYC)["note"]


# ── Davison chart ───────────────────────────────────────────────────────────
#: Apparent geocentric longitudes from JPL Horizons (quantity 31) for JD 2447215.296875 UT, which is
#: 1988-02-23 19:07:30, halfway between NYC (1990-06-15 18:30 UT) and SYDNEY (1985-11-02 19:45 UT).
DAVISON_HORIZONS = {
    **{"Sun": 334.3900, "Moon": 55.9072, "Mercury": 312.6808, "Venus": 16.7258, "Mars": 270.9228},
    **{"Jupiter": 27.2422, "Saturn": 270.7692, "Uranus": 270.3282, "Neptune": 279.5776, "Pluto": 222.5592},
}
#: Greenwich mean sidereal time then: US Naval Observatory, aa.usno.navy.mil/api/siderealtime.
DAVISON_GMST = (5 + 19 / 60 + 6.0372 / 3600) * 15
AUCKLAND = {"year": 1992, "month": 1, "day": 10, "hour": 9, "minute": 0, "lat": -36.85, "lng": 174.76,
            "tz": "Pacific/Auckland"}  # fmt: skip
LOS_ANGELES = {"year": 1994, "month": 7, "day": 20, "hour": 21, "minute": 0, "lat": 34.05, "lng": -118.24,
               "tz": "America/Los_Angeles"}  # fmt: skip


def _apart(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def _lon(at: dict[str, Any]) -> float:
    return SIGNS.index(at["sign"]) * 30 + float(at["deg"])


def _altitude_and_side(lon: float, lat: float, ramc: float) -> tuple[float, float]:
    """Height above the horizon, and hour angle, of a point on the ecliptic."""
    eps, lam, phi = radians(23.441), radians(lon), radians(lat)
    ra, dec = atan2(sin(lam) * cos(eps), cos(lam)), asin(sin(lam) * sin(eps))
    hour_angle = (degrees(radians(ramc) - ra) + 180) % 360 - 180
    height = asin(sin(phi) * sin(dec) + cos(phi) * cos(dec) * cos(radians(hour_angle)))
    return degrees(height), hour_angle


def test_davison_against_horizons_and_sidereal_time() -> None:
    result = _run("davison", NYC, partner=SYDNEY)
    assert result["moment_utc"] == "1988-02-23 19:07"
    # latitudes average to 3.422; the shorter way from -74.006 to 151.2093 goes west over the Pacific
    assert result["place"] == {"lat": 3.422, "lng": -141.3983}
    planets = result["chart"]["planets"]
    for planet, lon in DAVISON_HORIZONS.items():
        assert _apart(planets[planet]["abs_lon"], lon) < 0.1, planet
    ramc = DAVISON_GMST - 141.3983
    height, _ = _altitude_and_side(result["chart"]["midheaven"]["abs_lon"], 3.422, ramc)
    assert _altitude_and_side(result["chart"]["midheaven"]["abs_lon"], 3.422, ramc)[1] == pytest.approx(
        0, abs=0.05
    )
    assert height > 0
    height, side = _altitude_and_side(result["chart"]["ascendant"]["abs_lon"], 3.422, ramc)
    assert height == pytest.approx(0, abs=0.05) and side < 0  # on the horizon, in the east


@pytest.mark.parametrize("method", ["uncorrected", "corrected", "spherical"])
@pytest.mark.parametrize(("a", "b"), [(NYC, SYDNEY), (LEAP, AUCKLAND), (AUCKLAND, LOS_ANGELES)])
def test_davison_is_the_same_from_both_sides(a: dict[str, Any], b: dict[str, Any], method: str) -> None:
    one = _run("davison", a, partner=b, davison_method=method)
    two = _run("davison", b, partner=a, davison_method=method)
    assert one["place"] == pytest.approx(two["place"], abs=1e-3)
    for angle in ("ascendant", "midheaven"):
        assert _apart(one["chart"][angle]["abs_lon"], two["chart"][angle]["abs_lon"]) < 0.02
    for planet in one["chart"]["planets"]:
        lons = [r["chart"]["planets"][planet]["abs_lon"] for r in (one, two)]
        assert _apart(*lons) < 0.01


def test_davison_place_over_the_date_line() -> None:
    result = _run("davison", AUCKLAND, partner=LOS_ANGELES)
    assert result["place"] == pytest.approx({"lat": -1.4, "lng": -151.74})


@pytest.mark.parametrize(("a", "b"), [(NYC, SYDNEY), (LEAP, AUCKLAND), (AUCKLAND, LOS_ANGELES)])
def test_davison_corrected_has_the_midheaven_of_the_composite(a: dict[str, Any], b: dict[str, Any]) -> None:
    result = _run("davison", a, partner=b, davison_method="corrected")
    composite = _run("composite", a, partner=b)["midheaven"]
    lon = SIGNS.index(composite["sign"]) * 30 + composite["degree"]
    assert _apart(result["chart"]["midheaven"]["abs_lon"], lon) < 0.02
    plain = _run("davison", a, partner=b)
    moments = [datetime.fromisoformat(r["moment_utc"]) for r in (result, plain)]
    assert abs(moments[0] - moments[1]) <= timedelta(hours=12)
    shown = plain["other_methods"]["corrected"]
    assert shown["moment_utc"] == result["moment_utc"]
    assert _apart(_lon(shown["midheaven"]), lon) < 0.03


def test_davison_spherical_place() -> None:
    """The middle is as far from one place as from the other, and half as far as they are from each other."""

    def distance(p: tuple[float, float], q: tuple[float, float]) -> float:
        (a, b), (c, d) = (tuple(map(radians, x)) for x in (p, q))
        return degrees(2 * asin(sqrt(sin((c - a) / 2) ** 2 + cos(a) * cos(c) * sin((d - b) / 2) ** 2)))

    for one, two in (((40.7, -74.0), (-33.9, 151.2)), ((28.6, 77.2), (-36.85, 174.76)), ((10, 0), (20, 0))):
        middle = spherical_place(one, two)
        assert distance(one, middle) == pytest.approx(distance(one, two) / 2)
        assert distance(two, middle) == pytest.approx(distance(one, two) / 2)
    # Astrodienst: for Hawaii and Switzerland the middle is close to the North Pole
    assert spherical_place((21.3, -157.9), (47.4, 8.5))[0] > 70
    assert average_place((21.3, -157.9), (47.4, 8.5))[0] == pytest.approx(34.35)


def test_davison_warns_when_the_middle_is_arbitrary() -> None:
    far = {**NYC, "lng": 100.0, "tz": "Asia/Bangkok"}
    assert "175° of longitude apart" in _run("davison", NYC, partner={**far, "lng": 100.994})["warnings"][-1]
    polar = _run("davison", {**NYC, "lat": 70.0}, partner={**NYC, "lat": 69.0})
    assert "polar region" in polar["warnings"][-1]


@pytest.mark.parametrize("unknown", ["first", "partner", "both"])
def test_davison_without_a_birth_time(unknown: str) -> None:
    """No angles, no houses, and ranges that hold every chart the day allows."""
    a = NYC if unknown == "partner" else _without_time(NYC)
    b = SYDNEY if unknown == "first" else _without_time(SYDNEY)
    result = _run("davison", a, partner=b)
    assert "chart" not in result and "other_methods" not in result
    assert "ascendant" in result["not_calculated"]["what"]
    for name, who in (("the first person", a), ("the partner", b)):
        assert (f"birth time of {name}" in result["not_calculated"]["why"]) == ("hour" not in who)
    for hour in (0, 7, 23):
        timed = _run("davison", {**NYC, **a, "hour": a.get("hour", hour), "time_known": True},
                     partner={**SYDNEY, **b, "hour": b.get("hour", hour), "time_known": True})  # fmt: skip
        for planet, at in result["planets"].items():
            lon, low, high = timed["chart"]["planets"][planet]["abs_lon"], _lon(at["from"]), _lon(at["to"])
            assert _apart(lon, low) + _apart(lon, high) <= _apart(low, high) + 0.05, planet
            if at["sign"]:
                assert timed["chart"]["planets"][planet]["sign"] == at["sign"]
    width = _apart(_lon(result["planets"]["Moon"]["from"]), _lon(result["planets"]["Moon"]["to"]))
    assert width > (11 if unknown == "both" else 5.5)


def test_davison_input_errors() -> None:
    with pytest.raises(InputError, match="needs the other person's birth data"):
        _run("davison", NYC)
    with pytest.raises(InputError, match="Missing: the birth time of the partner"):
        _run("davison", NYC, partner=_without_time(SYDNEY), davison_method="corrected")
    with pytest.raises(InputError, match="needs davison_lat and davison_lng"):
        _run("davison", NYC, partner=SYDNEY, davison_method="reference_place")
    with pytest.raises(InputError, match="reference_place"):
        _run("davison", NYC, partner=SYDNEY, davison_lat=1, davison_lng=1)
    no_place = {k: v for k, v in SYDNEY.items() if k not in ("lat", "lng")}
    result = _run("davison", NYC, partner=no_place)
    assert result["place"] is None and "birthplace of the partner" in result["not_calculated"]["why"]
    chosen = _run(
        "davison", NYC, partner=no_place, davison_method="reference_place", davison_lat=52, davison_lng=13
    )
    assert chosen["place"] == {"lat": 52.0, "lng": 13.0} and "chart" in chosen


# ── Draconic chart ──────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("lon", "node", "sign", "deg"),
    [
        # published arithmetic: node 22° Virgo and Sun 10° Scorpio give 18° Taurus
        (220.0, 172.0, "Taurus", 18.0),
        # node 15° Gemini: everything moves by 75°, so the node itself is 0° Aries
        (75.0, 75.0, "Aries", 0.0),
        (74.999, 75.0, "Pisces", 29.99),
        (10.0, 350.0, "Aries", 20.0),
    ],
)
def test_draconic_arithmetic(
    monkeypatch: pytest.MonkeyPatch, lon: float, node: float, sign: str, deg: float
) -> None:
    lons = {**dict.fromkeys(TEN_PLANETS, 100.0), "Sun": lon, "North Node": node}
    monkeypatch.setattr(draconic_module, "tropical_longitudes", lambda jd: lons)
    monkeypatch.setattr(draconic_module, "body_longitude", lambda body, jd: lons[body])
    result = draconic_module.draconic(dict(NYC))
    assert (result["planets"]["Sun"]["sign"], result["planets"]["Sun"]["deg"]) == (sign, deg)


#: Node of the Moon's osculating orbit in JPL Horizons: JD, longitude on the ecliptic of J2000.
OSCULATING_NODE = [
    *((2447893.5, 317.02803), (2448804.8, 270.81125), (2449716.1, 223.55856), (2450627.4, 173.11846)),
    *((2451538.7, 123.97410), (2452450.0, 77.84354), (2453361.3, 30.43543), (2454272.6, 339.60263)),
    *((2455183.9, 290.96569), (2456095.2, 244.87240), (2457006.5, 196.60676), (2457917.8, 145.83876)),
]


def test_true_node_against_horizons() -> None:
    differences = []
    for jd, on_j2000 in OSCULATING_NODE:
        t = (jd - 2451545) / 36525
        of_date = on_j2000 + (5029.0966 * t + 1.11113 * t * t) / 3600  # precession in longitude
        assert _apart(true_node(jd), of_date) < 0.3
        differences.append(_apart(true_node(jd), body_longitudes(jd)[0]["North Node"]))
    assert max(differences) < 1.8 and max(differences) > 1.4


@pytest.mark.parametrize("birth", [NYC, SYDNEY, LEAP])
@pytest.mark.parametrize("node", ["mean", "true"])
def test_draconic_positions_and_contacts(birth: dict[str, Any], node: str) -> None:
    result = _run("draconic", birth, draconic_node=node)
    points = {**result["planets"], "Ascendant": result["ascendant"], "Midheaven": result["midheaven"]}
    shift = _lon(result["north_node"])
    for at in points.values():
        assert _apart(_lon(at["tropical"]) - _lon(at), shift) < 0.03
    listed = {(c["draconic"], c["natal"], c["aspect"]): c["orb"] for c in result["contacts"]}
    for a, x in points.items():
        for b, y in points.items():
            apart = _apart(_lon(x), _lon(y["tropical"]))
            for aspect, orb in (("conjunction", apart), ("opposition", 180 - apart)):
                if orb < 1.97:
                    assert listed.pop((a, b, aspect)) == pytest.approx(orb, abs=0.03)
    assert all(orb > 1.96 for orb in listed.values())


def test_draconic_names_signs_that_depend_on_the_node() -> None:
    seen = 0
    for day in range(1, 29):
        birth = {**NYC, "day": day}
        mean, true = (_run("draconic", birth, draconic_node=n) for n in ("mean", "true"))
        changed = mean["other_node"]["signs_that_change"]
        seen += len(changed)
        for name in mean["planets"]:
            other = true["planets"][name]["sign"]
            assert (mean["planets"][name]["sign"] != other) == (name in changed)
            assert changed.get(name, other) == other
        assert bool(changed) == any("mean or the true node" in w for w in mean["warnings"])
    assert seen


def test_draconic_without_a_birth_time() -> None:
    result = _run("draconic", _without_time(NYC))
    assert result["ascendant"] is None and result["midheaven"] is None
    assert "birth time" in result["not_calculated"]["why"]
    assert not any("Moon" in (c["draconic"], c["natal"]) for c in result["contacts"])
    for hour in (0, 12, 23):
        timed = _run("draconic", {**NYC, "hour": hour})
        contacts = {(c["draconic"], c["natal"], c["aspect"]) for c in timed["contacts"]}
        assert {(c["draconic"], c["natal"], c["aspect"]) for c in result["contacts"]} <= contacts
        for name, at in result["planets"].items():
            lon = _lon(timed["planets"][name])
            assert _apart(lon, _lon(at["from"])) + _apart(lon, _lon(at["to"])) == pytest.approx(
                _apart(_lon(at["from"]), _lon(at["to"])), abs=0.1
            )
            assert at["sign"] in (None, timed["planets"][name]["sign"])


def test_draconic_says_that_it_is_modern() -> None:
    standing = _run("draconic", NYC)["standing"]
    assert "modern technique" in standing and "weak historical basis" in standing


# ── No technique claims to be reliable ──────────────────────────────────────
@pytest.mark.parametrize(
    "mode", ["profections", "solar_arc", "firdaria", "zodiacal_releasing", "davison", "draconic"]
)
def test_no_percentages(mode: str) -> None:
    result = _run(mode, NYC, **({"partner": SYDNEY} if mode == "davison" else {}))
    assert "%" not in json.dumps(result) and "accura" not in json.dumps(result)
