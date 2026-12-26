"""BaZi pillars near midnight, luck pillar starts and solar terms, against cases worked outside the engine.

Solar term times are those published by the Hong Kong Observatory (UTC+8): all 24 terms of 2015
(https://www.hko.gov.hk/en/gts/astron2015/Solar_Term_2015.htm) and the 中氣 of 2024 and 2026
(24 Solar Terms leaflets of the almanac). Pillars and luck starts were worked by hand from the rules in
``references/bazi.md``; the two births of 1945 and 1950 are examples from a Korean wiki article.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import pytest

from astro_engine import calculate_full_profile, clock
from astro_engine.bazi.chart import bazi_chart, luck_start
from astro_engine.ephemeris import jd_to_datetime, julian_day
from astro_engine.inputs import InputError
from astro_engine.solar_terms import SOLAR_TERMS, TERM_ERROR_MINUTES, current_term, next_term

HKT = timedelta(hours=8)
#: (longitude 285° first) month/day hour:minute of the 24 terms of 2015.
TERMS_2015 = (
    "01-06 00:21,01-20 17:43,02-04 11:58,02-19 07:50,03-06 05:56,03-21 06:45,04-05 10:39,04-20 17:42,"
    "05-06 03:53,05-21 16:45,06-06 07:58,06-22 00:38,07-07 18:12,07-23 11:30,08-08 04:01,08-23 18:37,"
    "09-08 07:00,09-23 16:21,10-08 22:43,10-24 01:47,11-08 01:59,11-22 23:25,12-07 18:53,12-22 12:48"
)
MAJOR_TERMS = {
    2024: "01-20 22:07,02-19 12:13,03-20 11:06,04-19 22:00,05-20 21:00,06-21 04:51,07-22 15:44,08-22 22:55,"
    "09-22 20:44,10-23 06:15,11-22 03:56,12-21 17:21",
    2026: "01-20 09:45,02-18 23:52,03-20 22:46,04-20 09:39,05-21 08:37,06-21 16:25,07-23 03:13,08-23 10:19,"
    "09-23 08:05,10-23 17:38,11-22 15:23,12-22 04:50",
}


def _published() -> list[tuple[int, datetime]]:
    out = [
        ((22 + i) % 24, datetime.strptime(f"2015-{t}", "%Y-%m-%d %H:%M"))
        for i, t in enumerate(TERMS_2015.split(","))
    ]
    for year, times in MAJOR_TERMS.items():
        out += [
            ((23 + 2 * i) % 24, datetime.strptime(f"{year}-{t}", "%Y-%m-%d %H:%M"))
            for i, t in enumerate(times.split(","))
        ]
    return out


def _chart(local: str, offset: timedelta = HKT, **kwargs: Any) -> dict[str, Any]:
    at = datetime.strptime(local, "%Y-%m-%d %H:%M")
    return bazi_chart(julian_day(at - offset), at, **kwargs)


def _pillars(chart: dict[str, Any]) -> str:
    p = chart["four_pillars"]
    return " ".join(p[k]["stem"]["han"] + p[k]["branch"]["han"][0] for k in ("year", "month", "day", "hour"))


# ── solar terms ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize(("index", "local"), _published())
def test_terms_match_the_observatory(index: int, local: datetime) -> None:
    jd = julian_day(local - HKT)
    limit = TERM_ERROR_MINUTES / 1440
    before, after = next_term(jd - 1), current_term(jd + 1)
    assert before.index == after.index == index
    assert before.jd == pytest.approx(after.jd, abs=1e-5)
    assert abs(before.jd - jd) < limit


def test_months_only_skips_the_middle_terms() -> None:
    jd = julian_day(datetime(2015, 2, 25))  # after Yu Shui, before Jing Zhe
    assert SOLAR_TERMS[current_term(jd).index][1] == "雨水"
    assert SOLAR_TERMS[current_term(jd, months_only=True).index][1] == "立春"
    assert SOLAR_TERMS[next_term(jd, months_only=True).index][1] == "驚蟄"


def test_months_change_at_the_published_times() -> None:
    branches = "丑寅卯辰巳午未申酉戌亥子"
    limit = timedelta(minutes=TERM_ERROR_MINUTES)
    for i, text in enumerate(TERMS_2015.split(",")[::2]):
        at = datetime.strptime(f"2015-{text}", "%Y-%m-%d %H:%M")
        for moment, branch in ((at - limit, branches[i - 1]), (at + limit, branches[i])):
            assert _pillars(bazi_chart(julian_day(moment - HKT), moment)).split()[1][1] == branch


# ── births from 23:00 to 23:59 ───────────────────────────────────────────────
def test_late_zi_takes_the_hour_stem_of_the_next_day() -> None:
    """25 May 1990 is 庚寅 and the 26th 辛卯; the Zi hour of a 辛 day is 戊子 (丙辛從戊起)."""
    kst = timedelta(hours=9)
    assert _pillars(_chart("1990-05-25 22:59", kst)) == "庚午 辛巳 庚寅 丁亥"
    assert _pillars(_chart("1990-05-25 23:00", kst)) == "庚午 辛巳 庚寅 戊子"
    assert _pillars(_chart("1990-05-25 23:59", kst, late_zi="next_day")) == "庚午 辛巳 辛卯 戊子"
    for rule in ("same_day", "next_day"):
        assert _pillars(_chart("1990-05-26 00:30", kst, late_zi=rule)) == "庚午 辛巳 辛卯 戊子"
        assert _pillars(_chart("1990-05-25 00:30", kst, late_zi=rule)) == "庚午 辛巳 庚寅 丙子"


def test_late_zi_hour_stem_for_all_ten_day_stems() -> None:
    """五鼠遁 for the next day: 甲己→甲, 乙庚→丙, 丙辛→戊, 丁壬→庚, 戊癸→壬."""
    next_day = dict(zip("甲乙丙丁戊己庚辛壬癸", "丙戊庚壬甲丙戊庚壬甲", strict=True))
    seen = set()
    for day in range(1, 11):
        pillars = _pillars(_chart(f"2015-06-{day:02d} 23:30")).split()
        assert pillars[3] == next_day[pillars[2][0]] + "子"
        seen.add(pillars[2][0])
    assert len(seen) == 10


def test_late_zi_report() -> None:
    chart = _chart("1990-05-25 23:30", timedelta(hours=9))
    assert chart["late_zi"] == {"rule": "same_day", "applies": True, "other_day_pillar": "辛卯"}
    assert chart["day_master"]["han"] == "庚"
    other = _chart("1990-05-25 23:30", timedelta(hours=9), late_zi="next_day")
    assert other["late_zi"] == {"rule": "next_day", "applies": True, "other_day_pillar": "庚寅"}
    assert other["day_master"]["han"] == "辛"
    assert _chart("1990-05-25 12:00")["late_zi"]["applies"] is False


def test_late_zi_rule_is_checked() -> None:
    with pytest.raises(InputError, match="bazi_late_zi must be one of same_day, next_day"):
        _chart("1990-05-25 23:30", late_zi="midnight")


def test_late_zi_option_reaches_the_chart() -> None:
    data = {"year": 1990, "month": 5, "day": 25, "hour": 23, "tz": "Asia/Seoul", "systems": ["bazi"]}
    chart = calculate_full_profile({**data, "bazi_late_zi": "next_day"})["charts"]["bazi"]
    assert _pillars(chart) == "庚午 辛巳 辛卯 戊子"
    assert "bazi_late_zi" in calculate_full_profile({**data, "bazi_late_zi": "x"})["charts"]["bazi"]["error"]


# ── start of the luck pillars ────────────────────────────────────────────────
def _start(local: str, forward: bool) -> dict[str, Any]:
    at = datetime.strptime(local, "%Y-%m-%d %H:%M")
    return luck_start(julian_day(at - HKT), at.date(), forward)


@pytest.mark.parametrize(
    ("local", "forward", "term", "months", "start"),
    [
        # Li Chun was on 2015-02-04 at 11:58. Three days before it: 3 days = 1 year.
        ("2015-02-01 11:58", True, "立春", 12, date(2016, 2, 1)),
        # 8 days 6 hours after it: 8 days = 2 years 8 months, 6 hours = 1 month.
        ("2015-02-12 17:58", False, "立春", 33, date(2017, 11, 12)),
        # Jing Zhe on 2015-03-06 at 05:56, 21 days 11 hours 58 minutes later: 7 years, 59 days
        # 20 hours, that is 1 month to 12 March 2022 and nearly 30 days more.
        ("2015-02-12 17:58", True, "驚蟄", 86, date(2022, 4, 10)),
    ],
)
def test_luck_start_by_hand(local: str, forward: bool, term: str, months: int, start: date) -> None:
    got = _start(local, forward)
    assert got["solar_term"]["han"] == term
    age = got["start_age"]
    # The solar term may be off by up to 10 minutes, 5/6 of a day of age.
    assert abs((age["years"] * 12 + age["months"]) * 30 + age["days"] - months * 30) <= 1
    assert abs((date.fromisoformat(got["start_date"]) - start).days) <= 1


def test_published_examples() -> None:
    chart = _chart("1950-06-25 04:00", timedelta(hours=9), gender="male")
    assert _pillars(chart) == "庚寅 壬午 辛卯 庚寅"
    assert chart["luck_start"]["start_age_rounded"] == 4
    first = chart["luck_pillars"][0]
    assert (first["stem"], first["branch"], first["direction"]) == ("Guǐ", "Goat", "forward")

    chart = _chart("1945-08-15 12:00", timedelta(hours=9), gender="male")
    assert _pillars(chart).startswith("乙酉 甲申")
    assert 7 <= chart["luck_start"]["days_to_term"] <= 8  # Li Qiu fell on 7 or 8 August
    pillars = [(p["stem"], p["branch"], p["direction"]) for p in chart["luck_pillars"][:2]]
    assert pillars == [("Guǐ", "Goat", "reverse"), ("Rén", "Horse", "reverse")]


def test_both_directions_span_one_month() -> None:
    for day in range(0, 365, 9):
        jd = julian_day(datetime(1987, 1, 1, 5)) + day
        birth = jd_to_datetime(jd).date()
        spans = [luck_start(jd, birth, forward)["days_to_term"] for forward in (True, False)]
        assert 29 < sum(spans) < 32


def test_luck_pillars_follow_the_start_date() -> None:
    with clock.frozen(datetime(2016, 1, 25)):
        chart = _chart("2015-02-01 11:58", gender="male")
        assert not any(p["is_current"] for p in chart["luck_pillars"])
    with clock.frozen(datetime(2026, 2, 10)):
        chart = _chart("2015-02-01 11:58", gender="male")
    assert [p["is_current"] for p in chart["luck_pillars"]] == [False, True] + [False] * 6
    second = chart["luck_pillars"][1]
    assert (second["age"][:2], second["approx_years"]) in (("11", "2026–2035"), ("10", "2026–2035"))


def test_direction_and_time_that_are_not_known() -> None:
    assert _chart("1990-05-25 12:00")["luck_start"]["direction_assumed"] is True
    assert _chart("1990-05-25 12:00", gender="f")["luck_start"]["direction_assumed"] is False
    assert "two months" in _chart("1990-05-25 12:00", time_known=False)["luck_start"]["note"]


def test_leap_day_start_stays_in_the_month() -> None:
    from astro_engine.bazi.chart import _add_months

    assert _add_months(date(2020, 2, 29), 12) == date(2021, 2, 28)
    assert _add_months(date(2020, 1, 31), 1) == date(2020, 2, 29)
    assert _add_months(date(2020, 12, 31), 2) == date(2021, 2, 28)
