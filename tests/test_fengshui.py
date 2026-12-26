"""Feng shui against tables made by others.

``fengshui_tables.json`` holds 214 flying star charts and the life numbers of 120 years; its ``source`` says
where they come from. The songs and the monthly table are quoted from Wikisource.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from astro_engine import calculate_full_profile, clock
from astro_engine.ephemeris import julian_day
from astro_engine.fengshui.bazhai import bazhai_chart, life_trigram
from astro_engine.fengshui.common import Facing, Moment, fly
from astro_engine.fengshui.data import AROUND, MOUNTAINS, PALACES
from astro_engine.fengshui.flying_stars import flying_star_chart, house_stars, patterns, period_of
from astro_engine.fengshui.purple_white import month_star, purple_white, year_star
from astro_engine.inputs import InputError

TABLES = json.loads((Path(__file__).parent / "fengshui_tables.json").read_text(encoding="utf-8"))
KST = timedelta(hours=9)


def _moment(local: str, time_known: bool = True) -> Moment:
    at = datetime.strptime(local, "%Y-%m-%d %H:%M")
    return Moment(at, julian_day(at - KST), time_known)


# ── Eight Mansions ───────────────────────────────────────────────────────────
@pytest.mark.parametrize("year", TABLES["life_numbers"])
def test_life_numbers(year: str) -> None:
    for gender, expected in zip(("male", "female"), TABLES["life_numbers"][year], strict=True):
        assert expected in life_trigram(int(year), gender)


#: 遊年歌 in 玉匣記 (Wikisource): the stars clockwise, starting next to one's own trigram.
YOU_NIAN = (
    "乾六天五禍絕延生 巽天五六禍生絕延 坎五天生延絕禍六 離六五絕延禍生天 "
    "艮六絕禍生延天五 坤天延絕生禍五六 震延生禍絕五天六 兌生禍延絕六五天"
)


def test_directions_follow_the_song() -> None:
    short = {"生氣": "生", "天醫": "天", "延年": "延", "禍害": "禍", "六煞": "六", "五鬼": "五", "絕命": "絕"}
    seen = set()
    for verse in YOU_NIAN.split():
        palace = next(p for p, row in PALACES.items() if row[1] == verse[0])
        year = next(y for y in range(1990, 2000) if life_trigram(y, "male")[1] == palace)
        life = bazhai_chart(_moment(f"{year}-06-01 12:00"), "male")["life"][0]
        assert life["trigram"] == verse[0]
        start = AROUND.index(palace)
        around = [life["directions"][(start + i) % 8] for i in range(8)]
        assert around[0]["star"] == "Fu Wei"
        assert "".join(short[d["han"]] for d in around[1:]) == verse[1:]
        assert sum(d["lucky"] for d in around) == 4
        seen.add(palace)
    assert len(seen) == 8


def test_birth_before_li_chun_takes_the_year_before() -> None:
    """Li Chun 1990 was on 4 February; the lunar new year on 27 January."""
    before, between = _moment("1990-01-20 12:00"), _moment("1990-02-01 12:00")
    assert bazhai_chart(before, "male")["life"][0]["number"] == 2  # as in 1989
    chart = bazhai_chart(between, "male")
    assert (chart["year_used"], chart["life"][0]["number"]) == (1989, 2)
    assert chart["other_year_basis"]["numbers"] == {"male": 1}
    after = bazhai_chart(_moment("1990-02-10 12:00"), "male")
    assert (after["year_used"], after["life"][0]["number"], after["other_year_basis"]) == (1990, 1, None)


def test_unknown_time_on_the_day_of_li_chun_is_flagged() -> None:
    unknown = bazhai_chart(_moment("1990-02-04 12:00", time_known=False), "male")
    assert unknown["year_boundary"]["uncertain"] and "may also be" in unknown["warnings"][0]
    known = bazhai_chart(_moment("1990-02-04 20:00"), "male")
    assert not known["year_boundary"]["uncertain"]


def test_unknown_gender_and_number_five() -> None:
    chart = bazhai_chart(_moment("1986-06-01 12:00"), None)
    assert [(p["gender"], p["number"], p["trigram"]) for p in chart["life"]] == [
        ("male", 5, "坤"),
        ("female", 1, "坎"),
    ]


def test_house_and_person() -> None:
    house = bazhai_chart(_moment("1990-08-02 12:00"), "male", Facing.from_data({"facing": "午"}))["house"]
    assert (house["trigram"], house["group"], house["matches"]) == ("坎", "east", {"male": True})


# ── flying stars ─────────────────────────────────────────────────────────────
@pytest.mark.parametrize("key", TABLES["charts"])
def test_house_charts(key: str) -> None:
    directions = [PALACES[p][0] for p in AROUND]
    sitting = directions.index(key[1:-1]) * 3 + int(key[-1]) - 1
    stars = house_stars(int(key[0]), (sitting + 12) % 24)
    order = (4, 9, 2, 3, 5, 7, 8, 1, 6)
    assert " ".join("".join(map(str, stars[p])) for p in order) == TABLES["charts"][key]


def _named(period: int, facing: str) -> list[str]:
    return patterns(period, next(i for i, m in enumerate(MOUNTAINS) if m[0] == facing))


def test_patterns() -> None:
    assert _named(8, "巽")[0] == _named(8, "乾")[0] == "prosperous"
    assert _named(9, "午")[0] == "double_sitting"
    counts = Counter(p for period in range(1, 10) for f in range(24) for p in patterns(period, f))
    assert sum(counts[p] for p in ("prosperous", "reversed", "double_facing", "double_sitting")) == 216


def test_periods() -> None:
    assert [period_of(y) for y in (1864, 1883, 1884, 2003, 2004, 2023, 2024, 2043, 2044)] == [
        1, 1, 2, 7, 8, 8, 9, 9, 1,
    ]  # fmt: skip
    facing = Facing.from_data({"facing": "午"})
    # Li Chun 2024 was on 4 February at 17:27 in Seoul (16:27 in Hong Kong).
    assert flying_star_chart(_moment("2024-02-04 17:00"), facing)["period"]["number"] == 8
    assert flying_star_chart(_moment("2024-02-04 18:00"), facing)["period"]["number"] == 9
    unknown = flying_star_chart(_moment("2024-02-04 12:00", time_known=False), facing)
    assert any("Li Chun" in w for w in unknown["warnings"])


@pytest.mark.parametrize(
    ("facing", "mountain", "edge"),
    [
        (0, "子", 7.5),
        (352.4, "壬", 0.1),
        (352.5, "子", 0),
        (180, "午", 7.5),
        (360, "子", 7.5),
        (337.5, "壬", 0),
    ],
)
def test_compass_degrees(facing: float, mountain: str, edge: float) -> None:
    got = Facing.from_data({"facing": facing})
    assert MOUNTAINS[got.mountain][0] == mountain
    assert got.to_edge == pytest.approx(edge)
    assert (got.sitting - got.mountain) % 24 == 12


def test_map_bearing_is_turned_into_a_compass_bearing() -> None:
    """Where the needle points 8.5° west of true north, a true 180° reads 188.5° on the compass."""
    got = Facing.from_data({"facing": "180", "magnetic_declination": -8.5})
    assert (got.degrees, MOUNTAINS[got.mountain][0]) == (188.5, "丁")


def test_readings_near_an_edge() -> None:
    def chart(degrees: float) -> dict[str, Any]:
        return flying_star_chart(_moment("2010-05-01 12:00"), Facing.from_data({"facing": degrees}))

    middle = chart(180)
    assert middle["if_compass_is_off"] is None and not any("替卦" in w for w in middle["warnings"])
    assert any("替卦" in w for w in chart(185)["warnings"])
    near = chart(173.5)  # 1° into 午, next to 丙
    assert near["if_compass_is_off"]["facing"]["han"] == "丙"
    assert near["if_compass_is_off"]["patterns"][0]["pattern"] == "double_sitting"
    assert near["patterns"][0]["pattern"] == "double_facing"
    assert any("two of the eight directions" in w for w in chart(158)["warnings"])


@pytest.mark.parametrize("facing", [None, "south", -1, 361, "nan"])
def test_facing_is_checked(facing: Any) -> None:
    with pytest.raises(InputError, match="facing"):
        Facing.from_data({"facing": facing})


# ── purple-white stars ───────────────────────────────────────────────────────
def test_year_stars() -> None:
    """上元甲子 starts at 1, 中元 at 4, 下元 at 7 (古今圖書集成). 2026: 1 in the centre, 5 south."""
    assert [year_star(y) for y in (1864, 1924, 1984, 2024, 2025, 2026)] == [1, 4, 7, 3, 2, 1]
    assert fly(year_star(2026))[9] == 5


def test_month_stars() -> None:
    """選擇要略 (Wikisource): first month 8, 5, 2 and so on, for 子午卯酉, 辰戌丑未 and 寅申巳亥 years."""
    table = "八五二 七四一 六三九 五二八 四一七 三九六 二八五 一七四 九六三 八五二 七四一 六三九"
    digits = {c: i + 1 for i, c in enumerate("一二三四五六七八九")}
    for month, row in enumerate(table.split()):
        for year, star in zip((2026, 2027, 2028), row, strict=True):  # 午, 未, 申
            assert month_star(year, month) == digits[star]


def test_month_changes_at_the_solar_term() -> None:
    """Jing Zhe 2015 was on 6 March at 06:56 in Seoul."""
    before, after = (purple_white(_moment(f"2015-03-06 {t}"))["month"] for t in ("06:30", "07:20"))
    assert (before["branch"], after["branch"]) == ("寅", "卯")
    assert after["centre"]["number"] == before["centre"]["number"] - 1
    assert before["ends"]["solar_term"]["han"] == after["begins"]["solar_term"]["han"] == "驚蟄"
    january = purple_white(_moment("2015-01-20 12:00"))
    assert (january["year_used"], january["month"]["branch"]) == (2014, "丑")
    assert purple_white(_moment("2015-03-06 12:00", time_known=False))["warnings"]


# ── modes ────────────────────────────────────────────────────────────────────
def test_modes() -> None:
    data = {"year": 2010, "month": 5, "day": 1, "tz": "Asia/Seoul"}
    with clock.frozen(datetime(2027, 1, 20)):
        chart = calculate_full_profile({**data, "mode": "flying_stars", "facing": "Wu"})["flying_stars"]
        assert chart["year_shown"] == 2026  # 2027 starts at Li Chun
    with pytest.raises(InputError, match="facing is required"):
        calculate_full_profile({**data, "mode": "flying_stars"})
    assert calculate_full_profile({**data, "mode": "bazhai"})["bazhai"]["house"] is None
