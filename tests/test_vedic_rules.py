"""Focused checks of the karana and navamsa rules against independent formulations."""

from __future__ import annotations

from datetime import datetime

import pytest

from astro_engine import ascendant_mc, ayanamsha_lahiri, julian_day, navamsa_chart, panchang_elements
from astro_engine.vedic.panchang import karana_name
from astro_engine.vedic.vargas import navamsa_lon, navamsa_sign_index
from astro_engine.zodiac import SIGNS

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
    chart = navamsa_chart(julian_day(datetime(2003, 2, 26, 3, 0)), 37.57, 126.98, time_known=False)
    assert chart["navamsa_lagna"]["sign"] is None
    assert chart["navamsa_lagna"]["available"] is False
