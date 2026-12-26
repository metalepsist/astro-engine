"""Western techniques checked by their geometry or against published dates, not against saved output."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

import pytest

from sky_machine import (
    ascendant_mc,
    astrocartography,
    ayanamsha_lahiri,
    black_moon_lilith,
    calculate_full_profile,
    clock,
    detect_aspect_patterns,
    fixed_star_conjunctions,
    gmst_deg,
    horary,
    jd_to_datetime,
    julian_day,
    lunar_return,
    obliquity,
    planetary_hours,
    planetary_return,
    solar_return,
    transits,
    upcoming_moon_phases,
    vedic_chart,
    vertex,
)
from sky_machine.angles import norm180, norm360
from sky_machine.ephemeris import body_longitude, is_day_chart
from sky_machine.planets import TEN_PLANETS
from sky_machine.western.specialty import ra_from_lon

NYC = {"year": 1990, "month": 6, "day": 15, "lat": 40.7128, "lng": -74.006, "tz": "America/New_York"}


def _altitude_and_hour_angle(lon: float, jd: float, lat: float, lng: float) -> tuple[float, float, float]:
    """``(altitude, hour angle, declination)`` of a point of the ecliptic, in degrees."""
    eps = obliquity(jd - 2451543.5)
    dec = math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lon)))
    ha = norm180(gmst_deg(jd) + lng - ra_from_lon(lon, eps))
    phi = math.radians(lat)
    sin_alt = math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(math.radians(ha))
    return math.degrees(math.asin(sin_alt)), ha, math.degrees(dec)


# ── day and night ───────────────────────────────────────────────────────────
@pytest.mark.parametrize(("lat", "lng"), [(40.7, -74.0), (-33.9, 151.2), (0.5, 30.0), (64.1, -21.9)])
def test_day_chart_means_the_sun_is_up(lat: float, lng: float) -> None:
    for i in range(400):
        jd = 2451545.0 + i * 0.93
        sun = body_longitude("Sun", jd)
        altitude = _altitude_and_hour_angle(sun, jd, lat, lng)[0]
        if abs(altitude) > 0.01:
            assert is_day_chart(sun, ascendant_mc(jd, lat, lng)[0]) == (altitude > 0)


@pytest.mark.parametrize(
    ("hour", "sect"), [(1, "night"), (8, "day"), (12, "day"), (19, "day"), (22, "night")]
)
def test_sect_through_the_day(hour: int, sect: str) -> None:
    result = calculate_full_profile({**NYC, "hour": hour, "systems": ["western"]})
    assert result["special_points"]["part_of_fortune"]["sect"] == sect


# ── points ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("lat", [-60.0, -33.9, -5.0, 0.0, 12.0, 40.7, 66.0])
def test_vertex_is_on_the_prime_vertical_in_the_west(lat: float) -> None:
    for i in range(50):
        jd = 2451545.0 + i * 0.37
        lon = vertex(jd, lat, 25.0)["longitude"]
        _, ha, dec = _altitude_and_hour_angle(lon, jd, lat, 25.0)
        # due west or east: the north component of the direction is nil
        phi, d, h = map(math.radians, (lat, dec, ha))
        north = math.sin(d) * math.cos(phi) - math.cos(d) * math.sin(phi) * math.cos(h)
        assert north == pytest.approx(0, abs=1e-4)
        assert ha > -0.01


def test_lilith_follows_the_lunar_apogee() -> None:
    # Meeus, Astronomical Algorithms, example 50.a: apogee on 1988-10-07 at 20:30 TD. The mean apogee
    # stays within some 6° of the Moon at that moment.
    jd = julian_day(datetime(1988, 10, 7, 20, 29))
    assert abs(norm180(black_moon_lilith(jd)["longitude"] - body_longitude("Moon", jd))) < 6
    # one turn takes 8.85 years
    turn = black_moon_lilith(jd + 3231.5)["longitude"] - black_moon_lilith(jd)["longitude"]
    assert norm180(turn) == pytest.approx(0, abs=0.1)


@pytest.mark.parametrize(
    ("star", "lon"), [("Rigel", 76.83), ("Achernar", 345.31), ("Fomalhaut", 333.86), ("Algol", 56.17)]
)
def test_fixed_stars_stand_where_they_are_in_the_sky(star: str, lon: float) -> None:
    def stars_at(place: float, jd: float | None = None) -> set[str]:
        return {hit["star"] for hit in fixed_star_conjunctions({"Sun": place % 360}, 0.1, jd)}

    assert star in stars_at(lon)
    assert star in stars_at(lon - 1.397, 2451545.0 - 36525)  # precession over a century


def test_next_moon_phases() -> None:
    # USNO "Phases of the Moon" 2024 (UT)
    got = upcoming_moon_phases(julian_day(datetime(2024, 1, 1)), 5)
    published = [
        ("Last Quarter", datetime(2024, 1, 4, 3, 30)),
        ("New Moon", datetime(2024, 1, 11, 11, 57)),
        ("First Quarter", datetime(2024, 1, 18, 3, 53)),
        ("Full Moon", datetime(2024, 1, 25, 17, 54)),
        ("Last Quarter", datetime(2024, 2, 2, 23, 18)),
    ]
    assert [g["phase"] for g in got] == [name for name, _ in published]
    for g, (_, at) in zip(got, published, strict=True):
        assert abs(datetime.strptime(g["date_utc"], "%Y-%m-%d %H:%M") - at) < timedelta(minutes=15)


# ── returns ─────────────────────────────────────────────────────────────────
NATAL = julian_day(datetime(1990, 6, 15, 18, 30))


def _when(result: dict[str, Any]) -> datetime:
    return datetime.strptime(result["return_moment_utc"], "%Y-%m-%d %H:%M")


@pytest.mark.parametrize(
    "planet",
    ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]
    + ["North Node", "South Node", "Chiron"],
)  # fmt: skip
def test_planetary_return_is_the_first_one(planet: str) -> None:
    natal = body_longitude(planet, NATAL)
    at = julian_day(_when(planetary_return(NATAL, planet, 2027, 40.7, -74.0)))
    assert body_longitude(planet, at) == pytest.approx(natal, abs=0.02)
    # none before it: the distance never changes sign on a dense grid
    start = julian_day(datetime(2027, 1, 1))
    step = 0.1 if planet == "Moon" else max(0.5, (at - start) / 20000)
    distances = [
        norm180(body_longitude(planet, start + i * step) - natal) for i in range(int((at - start) / step))
    ]
    crossings = [a for a, b in zip(distances, distances[1:], strict=False) if a * b < 0 and abs(a) < 90]
    assert not crossings


def test_saturn_return_date() -> None:
    # 29 years later, not the opposite point of the orbit
    natal = julian_day(datetime(1989, 12, 31))
    assert _when(planetary_return(natal, "Saturn", 2018, 0, 0)).year == 2019


@pytest.mark.parametrize("day", [(1999, 12, 30), (2000, 1, 1), (2000, 1, 3), (2000, 2, 29), (2000, 7, 4)])
def test_solar_return_stays_with_the_birthday(day: tuple[int, int, int]) -> None:
    birth = datetime(*day, 3)
    natal = julian_day(birth)
    for age in range(0, 60):
        result = solar_return(natal, birth.year + age, 37.6, 127.0)
        assert abs(result["julian_day"] - natal - age * 365.2422) < 0.1
        assert result["return_sun_lon"] == pytest.approx(result["natal_sun_lon"], abs=0.001)


def test_solar_return_uses_the_local_year_of_birth() -> None:
    # 1 January in Seoul is still 31 December in UTC
    result = calculate_full_profile(
        {"year": 2000, "month": 1, "day": 1, "hour": 5, "tz": "Asia/Seoul", "mode": "solar_return",
         "target_year": 2026}
    )  # fmt: skip
    assert abs(_when(result["solar_return"]) - datetime(2025, 12, 31, 20)) < timedelta(days=1)


def test_lunar_return_every_month() -> None:
    natal = body_longitude("Moon", NATAL)
    for month in range(1, 13):
        at = _when(lunar_return(NATAL, 2026, month, 0, 0))
        assert (at.year, at.month) == (2026, month)
        assert body_longitude("Moon", julian_day(at)) == pytest.approx(natal, abs=0.02)


def test_first_lunar_return_comes_after_birth() -> None:
    at = _when(lunar_return(NATAL, 1990, 6, 0, 0))
    assert 26.5 < julian_day(at) - NATAL < 28.5


# ── hours, horary, map ──────────────────────────────────────────────────────
def test_planetary_hours_of_a_known_day() -> None:
    # Seoul, Thursday 2024-06-20: sunrise 05:11, sunset 19:56 KST (KASI); Thursday belongs to Jupiter
    noon = julian_day(datetime(2024, 6, 20, 3, 0))
    out = planetary_hours(noon, 37.5665, 126.978)
    assert out["planetary_day"] == "2024-06-20"
    assert out["weekday_ruler"] == out["hours"][0]["ruler"] == "Jupiter"
    assert out["sunrise_approx_utc"] in ("20:10", "20:11", "20:12")
    assert out["sunset_approx_utc"] in ("10:55", "10:56", "10:57")
    assert out["current_hour"] == {"hour": 6, "ruler": "Moon"}


def test_planetary_hours_run_into_the_next_day() -> None:
    # 24 hours on, the sequence arrives at the ruler of the next day
    rulers = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]
    for i in range(7):  # 2024-06-17 was a Monday
        out = planetary_hours(julian_day(datetime(2024, 6, 17 + i, 12)), 51.5, 0.0)
        assert out["weekday_ruler"] == rulers[i]
        assert out["hours"][23]["is_daytime"] is False
    before_dawn = planetary_hours(julian_day(datetime(2024, 6, 17, 2)), 51.5, 0.0)
    assert before_dawn["planetary_day"] == "2024-06-16"
    assert before_dawn["current_hour"]["hour"] > 12


@pytest.mark.parametrize("lng", [-170.0, -74.0, 0.0, 127.0, 175.0])
def test_moment_lies_in_its_current_hour(lng: float) -> None:
    for i in range(60):
        jd = 2460000.5 + i * 0.61
        out = planetary_hours(jd, 35.0, lng)
        n = out["current_hour"]["hour"]
        starts = [julian_day(datetime.strptime(h["start_utc"], "%Y-%m-%d %H:%M")) for h in out["hours"]]
        assert starts[n - 1] <= jd + 0.001
        assert n == 24 or jd <= starts[n] + 0.001


def test_polar_day_is_flagged() -> None:
    assert "warning" in planetary_hours(julian_day(datetime(1990, 6, 21, 10)), 69.65, 18.96)
    assert "warning" not in planetary_hours(julian_day(datetime(1990, 3, 21, 10)), 69.65, 18.96)


def _brute_force_void(jd: float) -> bool:
    sign = int(body_longitude("Moon", jd) // 30)
    angles = (0, 60, 90, 120, 180)
    previous = None
    for i in range(0, 1300):
        at = jd + i * 0.002
        moon = body_longitude("Moon", at)
        if int(moon // 30) != sign:
            return True
        apart = [norm360(moon - body_longitude(p, at)) for p in TEN_PLANETS if p != "Moon"]
        gaps = [norm180(a - s * angle) for a in apart for angle in angles for s in (1, -1)]
        if previous and any(x < 0 <= y and y - x < 1 for x, y in zip(previous, gaps, strict=True)):
            return False
        previous = gaps
    raise AssertionError("the Moon never left its sign")


def test_void_of_course_moon() -> None:
    moments = [datetime(2026, 1, 1) + timedelta(hours=31 * i) for i in range(24)]
    got = [horary(m, 37.5, 127.0)["moon"]["void_of_course"] for m in moments]
    assert got == [_brute_force_void(julian_day(m)) for m in moments]
    assert True in got and False in got


def test_horary_without_a_time_uses_the_present_moment() -> None:
    with clock.frozen(datetime(2026, 6, 7, 3, 30)):
        result = calculate_full_profile({**NYC, "mode": "horary"})
    assert result["horary"]["question_utc"] == "2026-06-07 03:30:00"


def test_horary_reads_utc_offset() -> None:
    data = {**NYC, "mode": "horary", "question_time": "2026-06-07 12:30", "utc_offset": 9}
    del data["tz"]
    assert calculate_full_profile(data)["horary"]["question_utc"] == "2026-06-07 03:30:00"


def test_rising_and_setting_lines() -> None:
    lat = 40.7
    out = astrocartography(NATAL, lat, -74.0)
    for body in ("Sun", "Venus", "Saturn"):
        lon = body_longitude(body, NATAL)
        for band, rising in (("ascendant_band", True), ("descendant_band", False)):
            altitude, ha, _ = _altitude_and_hour_angle(lon, NATAL, lat, out[body][band]["longitude"])
            assert altitude == pytest.approx(0, abs=0.05)
            assert (ha < 0) == rising
    # the midnight sun crosses neither horizon
    assert astrocartography(NATAL, 70.0, 0.0)["Sun"]["ascendant_band"]["longitude"] is None


# ── aspect patterns ─────────────────────────────────────────────────────────
def _found(**places: float) -> set[tuple[str, frozenset[str]]]:
    return {(p["kind"], frozenset(p["planets"])) for p in detect_aspect_patterns(dict(places))}


@pytest.mark.parametrize(
    "order", [("Sun", "Moon", "Pluto"), ("Pluto", "Sun", "Moon"), ("Moon", "Pluto", "Sun")]
)
def test_yod_whichever_planet_is_the_apex(order: tuple[str, str, str]) -> None:
    apex, a, b = order
    patterns = detect_aspect_patterns({apex: 0.0, a: 150.0, b: 210.0})
    assert [(p["kind"], p["apex"]) for p in patterns] == [("YOD", apex)]


def test_grand_cross_needs_two_oppositions() -> None:
    assert ("GRAND_CROSS", frozenset(("Sun", "Moon", "Mars", "Saturn"))) in _found(
        Sun=0, Mars=90, Moon=180, Saturn=270
    )
    # two planets side by side at the apex make two T-squares
    assert {kind for kind, _ in _found(Sun=0, Moon=180, Mars=89, Saturn=92)} == {"T_SQUARE"}


@pytest.mark.parametrize("second", [60.0, 120.0])
def test_mystic_rectangle(second: float) -> None:
    kinds = _found(Sun=0, Mars=second, Moon=180, Venus=second + 180)
    assert ("MYSTIC_RECTANGLE", frozenset(("Sun", "Mars", "Moon", "Venus"))) in kinds


# ── Sade Sati ───────────────────────────────────────────────────────────────
def test_sade_sati_agrees_with_the_vedic_chart() -> None:
    for i in range(40):
        natal, today = 2440000.5 + i * 401.3, datetime(2026, 1, 1) + timedelta(days=97 * i)
        with clock.frozen(today):
            vedic = vedic_chart(natal, 0, 0, jd_to_datetime(natal))
        western = transits(natal, 0, 0, today)["sade_sati"]
        assert western["active"] == vedic["sade_sati"]["active"]
        assert western["moon_sign"] == vedic["janma_rashi"]["sign"]
    assert ayanamsha_lahiri(2451545.0) == pytest.approx(23.85, abs=0.01)
