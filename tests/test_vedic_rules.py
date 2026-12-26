"""Focused checks of the karana and navamsa rules against independent formulations."""

from __future__ import annotations

from datetime import datetime

import pytest

from sky_machine import (
    ascendant_mc,
    ayanamsha_lahiri,
    julian_day,
    kaalsarpa_dosha,
    navamsa_chart,
    panchang_elements,
    varga_chart,
)
from sky_machine.angles import norm360
from sky_machine.ephemeris import body_longitude
from sky_machine.planets import SEVEN_PLANETS
from sky_machine.vedic.panchang import karana_name
from sky_machine.vedic.vargas import navamsa_lon, navamsa_sign_index, varga_position
from sky_machine.zodiac import SIGNS

MOVABLE = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]


# ── karana ──────────────────────────────────────────────────────────────────
def _expected_karana(k: int) -> str:
    # Wikipedia "Karaṇa (pañcāṅga)": K = 57, 58, 59, 0 → Śakuni, Catuṣpāda, Nāga, Kimstughna;
    # otherwise N = K % 7 with 0..6 → Vṛṣṭi, Bava, Bālava, Kaulava, Taitila, Gara, Vaṇij.
    fixed = {57: "Shakuni", 58: "Chatushpada", 59: "Naga", 0: "Kinstughna"}
    if k in fixed:
        return fixed[k]
    return ["Vishti", "Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija"][k % 7]


@pytest.mark.parametrize("k", range(60))
def test_every_karana_index(k: int) -> None:
    assert karana_name(k) == _expected_karana(k)


def test_karana_cycle_shape() -> None:
    names = [karana_name(k) for k in range(60)]
    assert names[1:57] == MOVABLE * 8
    assert names[0] == "Kinstughna" and names[57:] == ["Shakuni", "Chatushpada", "Naga"]


def test_panchang_near_new_moon_no_longer_fails() -> None:
    # 2024-01-11 ~11:57 UTC was a new moon: just before it is Amavasya (Naga),
    # just after it is Shukla Pratipada's first half (Kimstughna).
    before = panchang_elements(julian_day(datetime(2024, 1, 11, 6, 0)))
    after = panchang_elements(julian_day(datetime(2024, 1, 11, 18, 0)))
    assert before["karana"]["name"] == "Naga"
    assert before["tithi"]["paksha"] == "Krishna"
    assert after["karana"]["name"] == "Kinstughna"


# ── navamsa ─────────────────────────────────────────────────────────────────
def _bphs_navamsa_sign(sid_lon: float) -> int:
    # BPHS ch. 6: the navamsas of a movable sign start from the sign itself,
    # of a fixed sign from the 9th, of a dual sign from the 5th.
    sign = int(sid_lon // 30)
    offset = {0: 0, 1: 8, 2: 4}[sign % 3]  # movable, fixed, dual
    return (sign + offset + int((sid_lon % 30) // (30 / 9))) % 12


@pytest.mark.parametrize(("sign", "start"), [
    ("Aries", "Aries"), ("Leo", "Aries"), ("Sagittarius", "Aries"),           # fire
    ("Taurus", "Capricorn"), ("Virgo", "Capricorn"), ("Capricorn", "Capricorn"),  # earth
    ("Gemini", "Libra"), ("Libra", "Libra"), ("Aquarius", "Libra"),           # air
    ("Cancer", "Cancer"), ("Scorpio", "Cancer"), ("Pisces", "Cancer"),        # water
])  # fmt: skip
def test_first_navamsa_of_each_sign(sign: str, start: str) -> None:
    assert SIGNS[navamsa_sign_index(SIGNS.index(sign) * 30 + 0.5)] == start


def test_all_108_padas_match_bphs_and_continuous_rule() -> None:
    for pada in range(108):
        lon = pada * (30 / 9) + 1.0  # inside the pada
        assert navamsa_sign_index(lon) == _bphs_navamsa_sign(lon) == pada % 12


def test_navamsa_degree_is_pada_stretched() -> None:
    lon = 47.0  # Taurus 17°: 6th pada (16°40'-20°), 0°20' into it
    assert SIGNS[navamsa_sign_index(lon)] == "Gemini"
    assert navamsa_lon(lon) == pytest.approx(2 * 30 + (17 - 50 / 3) * 9)


def test_d9_lagna_from_sidereal_ascendant() -> None:
    jd = julian_day(datetime(1990, 6, 15, 18, 30))  # 14:30 New York (EDT)
    lat, lng = 40.7128, -74.0060
    asc_sid, _ = ascendant_mc(jd, lat, lng, ayanamsha_lahiri(jd))
    chart = navamsa_chart(jd, lat, lng, time_known=True)
    assert chart["navamsa_lagna"]["sign"] == SIGNS[_bphs_navamsa_sign(asc_sid)]
    # the lagna is not tied to the Sun any more
    other_place = navamsa_chart(jd, -33.87, 151.21, time_known=True)
    assert other_place["planets"] == chart["planets"]
    assert other_place["navamsa_lagna"]["sign"] != chart["navamsa_lagna"]["sign"]


def test_d9_lagna_unavailable_without_birth_time() -> None:
    chart = navamsa_chart(julian_day(datetime(2000, 1, 1, 3, 0)), 37.57, 126.98, time_known=False)
    assert chart["navamsa_lagna"]["sign"] is None
    assert chart["navamsa_lagna"]["available"] is False


# ── other divisional charts ─────────────────────────────────────────────────
# Sign of the first part of Aries, Taurus and Gemini (BPHS ch. 6, verses 5-41, tr. Santhanam). Counting
# runs on from there; the three cover odd and even as well as movable, fixed and dual signs.
FIRST_PART = {
    7: ("Aries", "Scorpio", "Gemini"),
    9: ("Aries", "Capricorn", "Libra"),
    10: ("Aries", "Capricorn", "Gemini"),
    12: ("Aries", "Taurus", "Gemini"),
    16: ("Aries", "Leo", "Sagittarius"),
    20: ("Aries", "Sagittarius", "Leo"),
    24: ("Leo", "Cancer", "Leo"),
    40: ("Aries", "Libra", "Aries"),
    45: ("Aries", "Leo", "Sagittarius"),
    60: ("Aries", "Taurus", "Gemini"),
}


@pytest.mark.parametrize("divisions", FIRST_PART)
def test_varga_first_part_and_count(divisions: int) -> None:
    arc = 30 / divisions
    for sign, first in enumerate(FIRST_PART[divisions]):
        for part in range(divisions):
            index, deg = varga_position(sign * 30 + (part + 0.5) * arc, divisions)
            assert index == (SIGNS.index(first) + part) % 12
            assert deg == pytest.approx(arc / 2)


@pytest.mark.parametrize(
    ("divisions", "lon", "sign"),
    [
        (2, 5, "Leo"), (2, 20, "Cancer"), (2, 35, "Cancer"), (2, 50, "Leo"),
        (3, 5, "Aries"), (3, 15, "Leo"), (3, 25, "Sagittarius"),
        (4, 1, "Aries"), (4, 8, "Cancer"), (4, 16, "Libra"), (4, 23, "Capricorn"),
        # Mars 5, Saturn 5, Jupiter 8, Mercury 7, Venus 5 in an odd sign, reversed in an even one
        (30, 4, "Aries"), (30, 9, "Aquarius"), (30, 17, "Sagittarius"), (30, 24, "Gemini"), (30, 26, "Libra"),
        (30, 34, "Taurus"), (30, 41, "Virgo"), (30, 49, "Pisces"), (30, 54, "Capricorn"), (30, 59, "Scorpio"),
    ],
)  # fmt: skip
def test_varga_special_rules(divisions: int, lon: float, sign: str) -> None:
    assert SIGNS[varga_position(lon, divisions)[0]] == sign


def test_d9_is_a_varga_too() -> None:
    jd = julian_day(datetime(1990, 6, 15, 18, 30))
    d9, navamsa = varga_chart(jd, "D9", 40.7, -74.0), navamsa_chart(jd, 40.7, -74.0)
    assert d9["varga_lagna"] == navamsa["navamsa_lagna"]["sign"]
    assert d9["planets"]["Moon"]["sign"] == navamsa["planets"]["Moon"]["sign"]


# ── Kaalsarpa ───────────────────────────────────────────────────────────────
def test_kaalsarpa_on_either_side_of_the_nodes() -> None:
    directions = set()
    for i in range(4000):
        jd = 2440000.5 + i * 9
        rahu = body_longitude("North Node", jd)
        ahead = {norm360(body_longitude(p, jd) - rahu) < 180 for p in SEVEN_PLANETS}
        result = kaalsarpa_dosha(jd, 0, 0)
        assert result["has_kaalsarpa"] == (len(ahead) == 1)
        if result["has_kaalsarpa"]:
            assert result["direction"].startswith("rightward" if ahead == {True} else "leftward")
            directions.add(result["direction"])
    assert len(directions) == 2
