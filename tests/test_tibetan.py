"""Tibetan elemental astrology against published tables and worked examples.

Sources: Janson, arXiv 1401.6285 (year table, Losar dates); tactus.dk (1996 boundary, stones);
tibastro.be (comparison example, dates, parkha calculator); Bhutan Traveler blog (mewa pairs).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import pytest

from astro_engine import calculate_full_profile, clock, tibetan_year
from astro_engine.inputs import InputError
from astro_engine.tibetan.calendar import (
    leap_month,
    lunar_day_end,
    month_start,
    true_month_count,
    year_of,
    year_start,
)
from astro_engine.tibetan.chart import animal_relation, element_relation, year_elements
from astro_engine.tibetan.data import ELEMENTS, MEWA_PAIRS
from astro_engine.tibetan.relationships import mewa_pair
from astro_engine.tibetan.timing import parkha_by_age
from tests.janson_tables import LOSAR_FROM_1927, YEAR_CYCLE

FORCE_KEYS = ["life_force", "body", "power", "luck", "soul"]


def run(mode: str, ymd: tuple[int, int, int], **extra: Any) -> dict[str, Any]:
    y, m, d = ymd
    data = {"year": y, "month": m, "day": d, "tz": "Asia/Seoul", "time_known": False, "mode": mode, **extra}
    return calculate_full_profile(data)[mode]


def symbols(result: dict[str, Any]) -> list[str]:
    return [result["forces"][k]["stones"]["symbol"] for k in FORCE_KEYS]


# ── year attributes ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("index", range(60))
@pytest.mark.parametrize("cycle_start", [1924, 1984])
def test_janson_sixty_year_table(index: int, cycle_start: int) -> None:
    power, animal, life, body, fortune, spirit = YEAR_CYCLE[index].split()
    result = tibetan_year(cycle_start + index)
    assert result["name"] == f"{power}-{animal}"
    assert [result["elements"][k].lower() for k in FORCE_KEYS] == [
        life,
        body,
        power.lower(),
        fortune,
        spirit,
    ]
    assert result["gender"] == ("male" if index % 2 == 0 else "female")


@pytest.mark.parametrize(
    ("year", "body", "life", "power"),
    [
        (1942, 4, 1, 7),  # tibastro.be worked example (green 4, white 1, red 7)
        (2027, 9, 6, 3),  # tibastro.be birth mewa page for 2026-12-20
        (2013, 5, 2, 8),
        (1984, 7, 4, 1),
    ],
)
def test_mewas(year: int, body: int, life: int, power: int) -> None:
    mewas = tibetan_year(year)["mewa"]
    assert [mewas[k]["number"] for k in ("body", "life", "power")] == [body, life, power]


def test_mewa_elements_follow_the_colour() -> None:
    by_number = {
        m["number"]: m["element"] for y in range(2000, 2009) for m in [tibetan_year(y)["mewa"]["body"]]
    }
    assert [by_number[n] for n in range(1, 10)] == [
        "Iron", "Water", "Water", "Wood", "Earth", "Iron", "Fire", "Iron", "Fire",
    ]  # fmt: skip


# ── calendar ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("offset", range(120))
def test_losar_dates(offset: int) -> None:
    month, day = map(int, LOSAR_FROM_1927[offset].split("/"))
    assert year_start(1927 + offset, "losar") == date(1927 + offset, month, day)


def test_losar_extremes_of_the_21st_century() -> None:
    # Janson, section 1: 5 February (2019) and 7 March (2095)
    dates = [year_start(y, "losar") for y in range(2001, 2101)]
    assert min((d.month, d.day) for d in dates) == (2, 5)
    assert max((d.month, d.day) for d in dates) == (3, 7) == (dates[94].month, dates[94].day)


def test_leap_months() -> None:
    # Janson, table 7 (Phugpa column)
    expected = {2000: 1, 2002: 10, 2005: 6, 2008: 3, 2010: 11, 2013: 8, 2016: 4, 2019: 1}
    assert {y: m for y in range(2000, 2021) if (m := leap_month(y))} == expected


@pytest.mark.parametrize(
    ("year", "month", "lunar_day", "expected"),
    [
        (2026, 11, 10, date(2026, 12, 19)),  # tibastro.be
        (2026, 11, 11, date(2026, 12, 20)),  # tibastro.be
        (2000, 4, 30, date(2000, 7, 1)),  # tibastro.be
        (2001, 5, 11, date(2001, 7, 1)),  # tibastro.be
        (2009, 11, 16, date(2010, 1, 1)),  # tibastro.be
        (2007, 11, 23, date(2007, 12, 31)),  # Janson, title page
        (2013, 11, 8, date(2014, 1, 8)),  # Janson, title page
    ],
)
def test_published_dates(year: int, month: int, lunar_day: int, expected: date) -> None:
    assert lunar_day_end(true_month_count(year, month), lunar_day) == expected


def test_years_tile_the_calendar() -> None:
    for basis in ("month_11", "losar"):
        for y in range(1900, 2101):
            start = year_start(y, basis)
            assert year_of(start, basis) == y
            assert year_of(start - timedelta(days=1), basis) == y - 1
            assert (year_start(y + 1, basis) - start).days in (354, 355, 383, 384, 385)
            assert year_start(y, "month_11") < year_start(y, "losar")


@pytest.mark.parametrize(
    ("day", "astrological", "losar"),
    [
        ((1996, 12, 10), 1996, 1996),  # tactus.dk: last day of Fire-Mouse
        ((1996, 12, 11), 1997, 1996),  # tactus.dk: first day of Fire-Ox
        ((2026, 12, 8), 2026, 2026),
        ((2026, 12, 9), 2027, 2026),
        ((2026, 2, 17), 2026, 2025),  # Chinese New Year 2026, one day before Losar
        ((2026, 2, 18), 2026, 2026),
        ((2003, 1, 2), 2002, 2002),  # the change of year can fall in January
        ((2003, 1, 3), 2003, 2002),
        ((2010, 12, 5), 2010, 2010),
        ((2010, 12, 6), 2011, 2010),  # leap month 11 opens the year (tibastro.be agrees)
    ],
)
def test_day_before_and_day_of_the_boundary(day: tuple[int, int, int], astrological: int, losar: int) -> None:
    result = run("tibetan", day)
    assert result["birth_year"]["year"] == astrological
    assert result["boundary"]["year_by_basis"] == {"month_11": astrological, "losar": losar}
    assert result["boundary"]["bases_differ"] is (astrological != losar)
    assert result["other_basis"]["differs"] is (astrological != losar)
    if astrological != losar:
        assert result["other_basis"]["result"]["birth_year"]["year"] == losar
    other = run("tibetan", day, tibetan_year_basis="losar")
    assert other["birth_year"]["year"] == losar


def test_boundary_warnings() -> None:
    near = {d: run("tibetan", (2026, 12, d))["boundary"] for d in (5, 6, 8, 9, 11, 12)}
    assert {d: b["near_boundary"] for d, b in near.items()} == {
        5: False, 6: True, 8: True, 9: True, 11: True, 12: False,
    }  # fmt: skip
    assert near[8]["days_from_year_change"]["month_11"] == -1
    assert near[9]["days_from_year_change"]["month_11"] == 0
    assert run("tibetan", (2026, 6, 1))["boundary"]["notes"] == []
    leap = [any("leap month 11" in n for n in run("tibetan", d)["boundary"]["notes"])
            for d in [(2010, 12, 5), (2010, 12, 6), (2011, 1, 4), (2011, 1, 5)]]  # fmt: skip
    assert month_start(2010, 11) == date(2010, 12, 6)
    assert lunar_day_end(true_month_count(2010, 11) - 1, 30) == date(2011, 1, 4)
    assert leap == [False, True, True, False]


def test_tibetan_day_starts_at_five() -> None:
    def year(**extra: Any) -> int:
        return run("tibetan", (1996, 12, 11), **extra)["birth_year"]["year"]

    assert year(hour=4, minute=59, time_known=True) == 1996
    assert year(hour=5, time_known=True) == 1997
    assert year(hour=4, time_known=False) == 1997  # an unknown time is not used


def test_time_zone_is_reported_not_applied() -> None:
    # 20:00 on the eve in New York is already the next morning in Lhasa.
    eve = run("tibetan", (1996, 12, 10), hour=20, time_known=True, tz="America/New_York")
    assert eve["birth_year"]["year"] == 1996
    assert eve["boundary"]["timezone_sensitive"] is True
    seoul = run("tibetan", (1996, 12, 10), hour=20, time_known=True)
    assert seoul["boundary"]["timezone_sensitive"] is False


# ── yearly reading ──────────────────────────────────────────────────────────
def test_stone_table() -> None:
    # tactus.dk and tibastro.be print the same table: rows = me, columns = the other element.
    table = """● ○● ○○ ●● ○○○
               ○○○ ● ○● ○○ ●●
               ●● ○○○ ○ ○● ○○
               ○○ ●● ○○○ ● ○●
               ○● ○○ ●● ○○○ ○"""
    rows = [line.split() for line in table.splitlines()]
    assert [[element_relation(a, b)["stones"]["symbol"] for b in ELEMENTS] for a in ELEMENTS] == rows


def test_tibastro_comparison_example() -> None:
    # tibastro.be "five categories compared": calendar year 2025 shown as astrological 2026 → 2027
    result = run("tibetan_year", (2026, 6, 1), target_year=2027)
    assert result["birth_year"]["name"] == "Fire-Horse"
    assert symbols(result) == ["○●", "○", "●", "●●", "○●"]


def test_born_2025_in_2027() -> None:
    result = run("tibetan_year", (2025, 6, 1), target_year=2027)
    assert result["birth_year"]["name"] == "Wood-Snake"
    assert symbols(result) == ["○●", "●●", "○●", "○○", "○●"]


@pytest.mark.parametrize(
    ("target", "expected"),
    [(2026, ["●", "○○", "●●", "●", "●"]), (2027, ["○●", "○○", "●●", "●●", "○●"])],
)
def test_born_1990(target: int, expected: list[str]) -> None:
    result = run("tibetan_year", (1990, 8, 2), target_year=target)
    assert symbols(result) == expected
    assert result["obstacle_year"]["is_obstacle_year"] is (target == 2026)
    assert "total" not in result


def test_obstacle_years_and_sign_distances() -> None:
    results = {y: run("tibetan_year", (1990, 8, 2), target_year=y) for y in range(1990, 2003)}
    assert [r["animal_relation"]["distance"] for r in results.values()] == [
        0,
        1,
        2,
        3,
        4,
        5,
        6,
        5,
        4,
        3,
        2,
        1,
        0,
    ]
    assert [y for y, r in results.items() if r["obstacle_year"]["is_obstacle_year"]] == [1990, 1996, 2002]
    assert results[1996]["obstacle_year"]["opposite_sign_year"] is True
    marks = [animal_relation("Mouse", a)["stones"]["symbol"]
             for a in ("Mouse", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse")]  # fmt: skip
    assert marks == ["●●", "●", "○●", "●●", "○○○", "○", "●●●"]


def test_parkha_by_age() -> None:
    assert [parkha_by_age(n, "male")["name"] for n in range(1, 10)] == [
        "li", "khon", "dwa", "khen", "kham", "gin", "zin", "zon", "li",
    ]  # fmt: skip
    assert [parkha_by_age(n, "female")["name"] for n in range(1, 10)] == [
        "kham", "khen", "dwa", "khon", "li", "zon", "zin", "gin", "kham",
    ]  # fmt: skip
    age = run("tibetan_year", (1990, 8, 2), target_year=2026, gender="male")["age"]
    assert (age["nominal_age"], age["gender"], age["parkha"]["male"]["name"]) == (37, "male", "kham")


def test_default_target_is_the_current_tibetan_year() -> None:
    # 22:00 UTC on 8 Dec 2026 is 04:04 in Lhasa, still the old Tibetan day; 23:00 UTC is the new one.
    for hour, expected in ((22, 2026), (23, 2027)):
        with clock.frozen(datetime(2026, 12, 8, hour)):
            assert run("tibetan_year", (1990, 8, 2))["target_year"]["year"] == expected
            losar = run("tibetan_year", (1990, 8, 2), tibetan_year_basis="losar")
            assert losar["target_year"]["year"] == 2026


def test_yearly_reading_on_both_bases() -> None:
    result = run("tibetan_year", (1996, 12, 20), target_year=2026)
    other = result["other_basis"]["result"]
    assert (result["birth_year"]["year"], other["birth_year"]["year"]) == (1997, 1996)
    assert (result["age"]["nominal_age"], other["age"]["nominal_age"]) == (30, 31)
    assert symbols(result) != symbols(other)
    first = run("tibetan_year", (1996, 12, 20), target_year=1996, tibetan_year_basis="losar")["other_basis"]
    assert first["result"] is None and "before the birth year" in first["note"]


# ── marriage comparison ─────────────────────────────────────────────────────
BRIDE_1992 = {"year": 1992, "month": 8, "day": 12, "tz": "Asia/Seoul", "gender": "female"}


def test_1990_with_1992() -> None:
    result = run("tibetan_compatibility", (1990, 8, 2), gender="male", partner=dict(BRIDE_1992))
    keys = ["life_force", "luck", "body", "power"]

    def reading(direction: str) -> list[str]:
        return [result["forces"][direction][k]["stones"]["symbol"] for k in keys]

    assert reading("personA_as_groom") == ["○○", "○○", "○○○", "○○○"]
    assert reading("personB_as_groom") == ["●●", "●●", "○●", "○●"]
    assert result["traditional_direction"] == "personA_as_groom"
    assert result["animal_relation"]["distance"] == 2
    assert result["animal_relation"]["stones"]["symbol"] == "○●"
    pair = result["mewa_pair"]
    assert pair["mewas"] == [1, 8]
    assert [r["category"] for r in pair["readings"]] == ["dre-nga"]
    assert pair["source_confidence"].startswith("weak")
    assert not {"total", "score", "verdict"} & set(result)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("male", "female", "personA_as_groom"),
        ("female", "male", "personB_as_groom"),
        ("male", "male", None),
        (None, "female", None),
    ],
)
def test_direction_never_needs_a_gender(a: str | None, b: str, expected: str | None) -> None:
    extra = {"gender": a} if a else {}
    result = run("tibetan_compatibility", (1990, 8, 2), partner=dict(BRIDE_1992, gender=b), **extra)
    assert result["traditional_direction"] == expected
    assert set(result["forces"]) == {"personA_as_groom", "personB_as_groom"}


def test_mewa_pairs_follow_the_trigram_pattern() -> None:
    # Each category is one pattern of changed lines between the two trigrams (Janson table 15, binary);
    # this covers all 36 pairs and is why the source's duplicate 3-4 is read as 3-6.
    binary = {1: 2, 2: 0, 3: 4, 4: 3, 6: 7, 7: 6, 8: 1, 9: 5}
    changed = {7: "nam-men", 1: "sog-tso", 6: "pal-key", 4: "no-pa", 3: "dre-nga", 2: "du-cho", 5: "lu-chey"}
    assert len(MEWA_PAIRS) == 36
    for (a, b), info in MEWA_PAIRS.items():
        if a == b:
            assert info["category"] == ("same" if a <= 4 else "cha-lon")
        else:
            assert info["category"] == changed[binary[a] ^ binary[b]]
    assert "3-4" in mewa_pair(6, 3)["readings"][0]["note"]


def test_mewa_five_lists_every_sourced_replacement() -> None:
    def used(*args: Any) -> list[list[int]]:
        return [r["mewas_used"] for r in mewa_pair(*args)["readings"]]

    assert used(5, 1, "male", None) == [[2, 1]]
    assert used(5, 1, "female", None) == [[7, 1], [8, 1]]
    assert used(1, 5) == [[1, 2], [1, 7], [1, 8]]
    assert mewa_pair(1, 5)["ambiguous"] is True
    assert mewa_pair(1, 9)["ambiguous"] is False


def test_compatibility_on_both_bases() -> None:
    result = run("tibetan_compatibility", (1990, 8, 2), partner={"date": "1996-12-20", "tz": "Asia/Seoul"})
    other = result["other_basis"]["result"]
    assert result["birth_years"]["personB"]["year"] == 1997
    assert other["birth_years"]["personB"]["year"] == 1996
    assert other["animal_relation"]["distance"] == 6


# ── integration and bad input ───────────────────────────────────────────────
def test_natal_system_is_opt_in() -> None:
    data = {"year": 1990, "month": 8, "day": 2, "tz": "Asia/Seoul"}
    assert "tibetan" not in calculate_full_profile(dict(data))["charts"]
    charts = calculate_full_profile(dict(data, systems=["tibetan"]))["charts"]
    assert charts == {"tibetan": run("tibetan", (1990, 8, 2))}


@pytest.mark.parametrize(
    ("mode", "ymd", "extra", "message"),
    [
        ("tibetan_year", (1990, 8, 2), {"target_year": 1989}, "before the Tibetan birth year"),
        ("tibetan_year", (1990, 8, 2), {"target_year": "2026"}, "must be an integer"),
        ("tibetan_year", (1990, 8, 2), {"target_year": True}, "must be an integer"),
        ("tibetan_year", (1990, 8, 2), {"target_year": 9999}, "must not be after"),
        ("tibetan", (1990, 8, 2), {"tibetan_year_basis": "lichun"}, "tibetan_year_basis must be one of"),
        ("tibetan", (1200, 6, 1), {}, "supported from 1448"),
    ],
)
def test_bad_input(mode: str, ymd: tuple[int, int, int], extra: dict[str, Any], message: str) -> None:
    with pytest.raises(InputError, match=message):
        run(mode, ymd, **extra)


def test_missing_partner_and_impossible_date() -> None:
    with pytest.raises(KeyError, match="partner"):
        run("tibetan_compatibility", (1990, 8, 2))
    with pytest.raises(ValueError):
        run("tibetan", (2023, 2, 29))


def test_rest_rejects_bad_input_as_client_error(rest_app: Any) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(rest_app)
    body = {"year": 1990, "month": 8, "day": 2, "tz": "Asia/Seoul"}
    early = client.post("/chart/tibetan-year", json=dict(body, target_year=1980))
    assert early.status_code == 400 and "before the Tibetan birth year" in early.json()["detail"]
    assert client.post("/chart/tibetan", json=dict(body, tibetan_year_basis="lichun")).status_code == 422
    assert client.post("/chart/tibetan-compatibility", json=body).status_code == 400


def test_year_elements_need_no_calendar() -> None:
    assert year_elements(1027)["power"] == "Fire"  # first year of the first rabjung, Fire-Rabbit
