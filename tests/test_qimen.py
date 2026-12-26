"""Qimen Dunjia against charts and worked examples made by others.

* Two complete 拆補 charts: a program's printout for 2012-07-16 19:41 in Beijing (blog.sina.com.cn,
  "奇门遁甲实例") and the step-by-step example for 2020-06-08 10:25 (zyqmdj.com/81.html).
* 遁甲演義 (Ming dynasty, Wikisource): two worked hours and the rules quoted in the tests. That book picks
  the chart number by 置閏, so its examples are used from the chart number on.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest

from astro_engine import calculate_full_profile
from astro_engine.ephemeris import julian_day
from astro_engine.inputs import InputError
from astro_engine.qimen.chart import Plate, pair, qimen_chart, third_of
from astro_engine.qimen.data import CHART_NUMBERS, DEITIES, GATES, STARS
from astro_engine.solar_terms import SOLAR_TERMS

CST = timedelta(hours=8)


def _chart(local: str, offset: timedelta = CST) -> dict[str, Any]:
    at = datetime.strptime(local, "%Y-%m-%d %H:%M")
    return qimen_chart(julian_day(at - offset), at)


def _hour(name: str) -> int:
    return next(i for i in range(60) if pair(i) == name)


def _rows(chart: dict[str, Any]) -> dict[int, str]:
    return {
        p["palace"]: " ".join(
            [
                p["deity"]["han"],
                "".join(s["han"][1] for s in p["stars"]),
                p["gate"]["han"][0],
                "".join(p["heaven_stems"]) + "/" + "".join(p["earth_stems"]),
            ]
        )
        for p in chart["palaces"]
    }


# ── complete charts ──────────────────────────────────────────────────────────
def test_yin_chart_of_2012() -> None:
    chart = _chart("2012-07-16 19:41")
    assert list(chart["pillars"].values()) == ["壬辰", "丁未", "戊寅", "壬戌"]
    assert (chart["solar_term"]["han"], chart["chart_number"]["han"], chart["chart_number"]["number"]) == (
        "小暑",
        "陰遁",
        5,
    )
    assert (chart["chief_star"]["han"], chart["chief_star"]["palace"]) == ("天英", 1)
    assert (chart["chief_gate"]["han"], chart["chief_gate"]["palace"]) == ("景門", 1)
    assert _rows(chart) == {
        4: "玄武 心 開 乙/己",
        9: "白虎 蓬 休 壬/癸",
        2: "六合 任 生 丁/辛戊",
        3: "九地 柱 驚 丙/庚",
        7: "太陰 沖 傷 庚/丙",
        8: "九天 芮禽 死 辛戊/丁",
        1: "值符 英 景 癸/壬",
        6: "螣蛇 輔 杜 己/乙",
    }
    assert chart["centre"]["earth_stem"] == "戊"
    assert [p["pattern"] for p in chart["chart_patterns"]] == ["stars_opposite", "gates_opposite"]


def test_yang_chart_of_2020() -> None:
    chart = _chart("2020-06-08 10:25")
    assert list(chart["pillars"].values()) == ["庚子", "壬午", "壬午", "乙巳"]
    number = chart["chart_number"]
    assert (chart["solar_term"]["han"], number["han"], number["number"]) == ("芒種", "陽遁", 6)
    assert (number["third"]["han"], number["opened_by"]) == ("上元", "己卯")
    assert chart["leader"] == {"hour": "甲辰", "hidden_under": "壬"}
    assert (chart["chief_star"]["han"], chart["chief_star"]["palace"]) == ("天蓬", 2)
    assert (chart["chief_gate"]["han"], chart["chief_gate"]["palace"]) == ("休門", 2)
    assert _rows(chart) == {
        2: "值符 蓬 休 壬/癸乙",
        7: "螣蛇 任 生 庚/己",
        6: "太陰 沖 傷 丁/戊",
        1: "六合 輔 杜 丙/壬",
        8: "白虎 英 景 辛/庚",
        3: "玄武 芮禽 死 癸乙/丁",
        4: "九地 柱 驚 己/丙",
        9: "九天 心 開 戊/辛",
    }
    # 甲辰旬 leaves 寅 and 卯 void; the horse of a 巳 hour is 亥.
    assert (chart["void_branches"], chart["horse_branch"]) == (["寅", "卯"], "亥")
    assert [p["palace"] for p in chart["palaces"] if p["void"]] == [8, 3]
    assert [p["palace"] for p in chart["palaces"] if p["horse"]] == [6]


# ── 遁甲演義 ──────────────────────────────────────────────────────────────────
def _find(plate: Plate, stem: str) -> int:
    return next(p for p, home in plate.stars.items() if stem in plate.stems_from(home))


def test_worked_yang_hour() -> None:
    """陽遁二局, 丙午: 心星加離, 開門加艮; 丙奇到艮, 丁奇到兌, 乙奇到坤; 景門加兌, 杜門加坤."""
    plate = Plate(True, 2, _hour("丙午"))
    assert (plate.leader, plate.chief_home, plate.chief_star_at, plate.chief_gate_at) == ("壬", 6, 9, 8)
    assert [_find(plate, s) for s in "丙丁乙"] == [8, 7, 2]
    assert (GATES[plate.gates[7]][1], GATES[plate.gates[2]][1]) == ("景門", "杜門")


def test_worked_yin_hour() -> None:
    """陰遁三局, 丙申: 英星加坤, 景門加兌; 丙奇到兌, 丁奇到坎, 乙奇到離; 艮震巽得門不得奇."""
    plate = Plate(False, 3, _hour("丙申"))
    assert (plate.leader, plate.chief_home, plate.chief_star_at, plate.chief_gate_at) == ("辛", 9, 2, 7)
    assert [_find(plate, s) for s in "丙丁乙"] == [7, 1, 9]
    assert {GATES[plate.gates[p]][1] for p in (8, 3, 4)} == {"開門", "休門", "生門"}


@pytest.mark.parametrize(
    ("yang", "number", "expected"),
    [
        (True, 1, "蓬休 芮死 沖傷 輔杜 禽死 心開"),
        (False, 9, "英景 任生 柱驚 心開 禽死 輔杜"),
    ],
)
def test_chiefs_of_the_six_tens(yang: bool, number: int, expected: str) -> None:
    """陽遁一局 and 陰遁九局: star and gate in charge from 甲子, 甲戌, 甲申, 甲午, 甲辰 and 甲寅 on."""
    got = []
    for tens in range(6):
        home = Plate(yang, number, tens * 10).chief_home
        got.append(STARS[home][1][1] + GATES[2 if home == 5 else home][1][0])
    assert " ".join(got) == expected


@pytest.mark.parametrize(
    ("yang", "number", "chief", "heaven", "earth", "yin", "harmony"),
    [(True, 1, 8, 1, 6, 4, 9), (False, 9, 2, 7, 6, 4, 3)],
)
def test_deities(
    yang: bool, number: int, chief: int, heaven: int, earth: int, yin: int, harmony: int
) -> None:
    """丙寅 in 陽遁一局 and 陰遁九局: where 直符, 九天, 九地, 太陰 and 六合 stand."""
    where = {DEITIES[i][1]: p for p, i in Plate(yang, number, _hour("丙寅")).deities.items()}
    assert [where[d] for d in ("值符", "九天", "九地", "太陰", "六合")] == [
        chief,
        heaven,
        earth,
        yin,
        harmony,
    ]


def test_jade_maiden_at_the_gate() -> None:
    """玉女守門 in 陽遁一局: 庚午, 己卯, 戊子, 丁酉, 丙午 and 乙卯, one in each ten hours."""
    found = [
        pair(h)
        for h in range(60)
        if any(n == "jade_maiden_at_gate" for p in GATES for n, _ in Plate(True, 1, h).patterns(p))
    ]
    assert found == ["庚午", "己卯", "戊子", "丁酉", "丙午", "乙卯"]


def test_earth_escape() -> None:
    """地遁: 陽遁一局, 辛卯, 傷門 at 1 and 乙 with 開門 over 己 at 2."""
    plate = Plate(True, 1, _hour("辛卯"))
    assert plate.chief_gate_at == 1
    assert ("earth_escape", "乙己") in plate.patterns(2)


# ── chart number ─────────────────────────────────────────────────────────────
def test_chart_numbers() -> None:
    """陽遁歌 and 陰遁歌 of 協紀辨方書, vol. 35 (Wikisource)."""
    song = (
        "冬至驚蟄一七四 小寒二八五 大寒春分三九六 立春八五二 "
        "雨水九六三 清明立夏四一七 穀雨小滿五二八 芒種六三九 "
        "夏至白露九三六 小暑八二五 大暑秋分七一四 立秋二五八 "
        "處暑一四七 霜降小雪五八二 寒露立冬六九三 大雪四七一"
    )
    names = [t[1] for t in SOLAR_TERMS]
    seen = {}
    for verse in song.split():
        numbers = tuple("一二三四五六七八九".index(c) + 1 for c in verse[-3:])
        for i in range(0, len(verse) - 3, 2):
            seen[names.index(verse[i : i + 2])] = numbers
    assert [seen[i] for i in range(24)] == CHART_NUMBERS


def test_third_of_the_day() -> None:
    """甲己 days with 子午卯酉 open an upper, 寅申巳亥 a middle, 辰戌丑未 a lower third."""
    for day in range(0, 60, 5):
        assert pair(day)[0] in "甲己"
        expected = next(i for i, g in enumerate(("子午卯酉", "寅申巳亥", "辰戌丑未")) if pair(day)[1] in g)
        assert {third_of(day + i) for i in range(5)} == {expected}


def test_chart_number_changes_with_the_solar_term() -> None:
    """Xia Zhi 2015 was on 22 June at 00:38 in Hong Kong: yang before, yin after, on the same day."""
    before, after = _chart("2015-06-22 00:10"), _chart("2015-06-22 00:55")
    assert before["pillars"]["day"] == after["pillars"]["day"]
    assert (before["chart_number"]["polarity"], after["chart_number"]["polarity"]) == ("yang", "yin")
    close = _chart("2015-06-22 00:38")
    assert any("solar term" in w for w in close["warnings"])


def test_day_changes_at_23() -> None:
    late, next_day = _chart("2020-06-08 23:30"), _chart("2020-06-09 00:30")
    assert late["pillars"] == next_day["pillars"]
    assert (late["pillars"]["day"], late["pillars"]["hour"]) == ("癸未", "壬子")
    assert late["palaces"] == next_day["palaces"]
    assert any("23:00" in w for w in late["warnings"])


# ── every chart ──────────────────────────────────────────────────────────────
def test_all_1080_charts_are_complete() -> None:
    for yang in (True, False):
        for number in range(1, 10):
            for hour in range(60):
                plate = Plate(yang, number, hour)
                assert sorted(plate.earth.values()) == sorted("戊己庚辛壬癸丁丙乙")
                assert sorted(plate.stars.values()) == sorted(plate.gates.values()) == sorted(GATES)
                assert sorted(plate.deities.values()) == list(range(8))
                assert plate.stars[plate.chief_star_at] == (plate.chief_home if plate.chief_home != 5 else 2)
                if hour % 10 == 0:
                    assert {"stars_at_home", "gates_at_home"} <= set(plate.whole_chart_patterns(0))


def test_punishments_and_tombs() -> None:
    """奇門遁甲統宗: 甲子 3, 甲申 8, 甲戌 2, 甲午 9, 甲辰 4, 甲寅 4; 乙 in 坤, 丙 in 乾, 丁 in 艮."""
    seen = set()
    for hour in range(60):
        for number in range(1, 10):
            plate = Plate(True, number, hour)
            seen |= {(n, s, p) for p in GATES for n, s in plate.patterns(p) if n in ("punished", "in_tomb")}
    strikes = {("punished", s, p) for s, p in zip("戊庚己辛壬癸", (3, 8, 2, 9, 4, 4), strict=True)}
    assert seen == strikes | {("in_tomb", "乙", 2), ("in_tomb", "丙", 6), ("in_tomb", "丁", 8)}


def test_five_not_met() -> None:
    """五不遇時: the hour stem controls the day stem, with 庚 on a 甲 day."""
    assert "five_not_met" in Plate(True, 1, _hour("庚午")).whole_chart_patterns(0)
    assert "five_not_met" not in Plate(True, 1, _hour("辛未")).whole_chart_patterns(0)


# ── mode ─────────────────────────────────────────────────────────────────────
def test_mode_needs_the_time() -> None:
    data = {"year": 2020, "month": 6, "day": 8, "tz": "Asia/Shanghai", "mode": "qimen"}
    chart = calculate_full_profile({**data, "hour": 10, "minute": 25})["qimen"]
    assert chart == _chart("2020-06-08 10:25")
    for extra in ({}, {"hour": 10, "time_known": False}):
        with pytest.raises(InputError, match="needs the time of day"):
            calculate_full_profile({**data, **extra})
