"""Zi Wei Dou Shu: the Korean lunar table, charts against iztro, worked examples and bad input.

``iztro_charts.json`` holds charts printed by iztro 2.7.1 (MIT, a JavaScript library that is not a
dependency) for the same lunar dates. It has dates on which the Korean and Chinese calendars agree,
since iztro uses the Chinese one. Branches and stems are strings indexed from 子.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from astro_engine import (
    ZiweiBirth,
    ZiweiRules,
    calculate_full_profile,
    clock,
    lunar_to_solar,
    solar_to_lunar,
    ziwei_chart,
)
from astro_engine.inputs import InputError
from astro_engine.ziwei.calendar import FIRST_DAY, LAST_DAY, MONTHS, LunarDate
from astro_engine.ziwei.chart import Layout, bureau_of, zi_wei_branch
from astro_engine.ziwei.data import BRANCHES, MAJOR_STARS, STAR_GROUPS, STARS, STEMS
from astro_engine.ziwei.lunar_table import MONTH_LABELS, MONTH_LENGTHS
from astro_engine.ziwei.relationships import tai_sui_overlay
from astro_engine.ziwei.timing import ziwei_year

IZTRO = json.loads((Path(__file__).parent / "iztro_charts.json").read_text(encoding="utf-8"))
WOMAN_1990 = {
    "year": 1990,
    "month": 5,
    "day": 7,
    "hour": 14,
    "minute": 0,
    "tz": "Asia/Seoul",
    "gender": "female",
}


def run(mode: str = "ziwei", **extra: Any) -> dict[str, Any]:
    return calculate_full_profile({**WOMAN_1990, "mode": mode, **extra})[mode]


def person(day: str, time: str | None = None, **extra: Any) -> dict[str, Any]:
    return {"date": day, "tz": "Asia/Seoul", **({"time": time} if time else {}), **extra}


def chart(day: str, time: str, **extra: Any) -> dict[str, Any]:
    return calculate_full_profile({**person(day, time, **extra), "mode": "ziwei"})["ziwei"]


# ── Korean lunar calendar ───────────────────────────────────────────────────
def test_every_lunar_month_round_trips() -> None:
    assert (len(MONTHS), FIRST_DAY, LAST_DAY) == (1373, date(1939, 12, 11), date(2050, 12, 13))
    expected = FIRST_DAY
    for m in MONTHS:
        assert m.start == expected and m.length in (29, 30)
        for n in range(1, m.length + 1):
            day = m.start + timedelta(days=n - 1)
            assert solar_to_lunar(day) == LunarDate(m.year, m.month, n, m.leap)
            assert lunar_to_solar(m.year, m.month, n, m.leap) == day
        expected += timedelta(days=m.length)


def test_lunar_months_follow_each_other() -> None:
    assert (len(MONTH_LENGTHS), len(MONTH_LABELS)) == (1373, 1374)
    for before, m in zip(MONTHS, MONTHS[1:], strict=False):
        if m.leap:
            assert (m.year, m.month, before.leap) == (before.year, before.month, False)
        else:
            assert (m.year * 12 + m.month) - (before.year * 12 + before.month) == 1
    assert sum(m.leap for m in MONTHS) == 41


@pytest.mark.parametrize(
    ("solar", "lunar"),
    [
        ("1990-05-06", (1990, 4, 12, False)),
        ("2000-01-01", (1999, 11, 25, False)),
        ("1940-01-01", (1939, 11, 22, False)),
        ("1985-02-20", (1985, 1, 1, False)),
        ("2001-06-06", (2001, 4, 15, True)),
        ("2023-03-22", (2023, 2, 1, True)),
        ("2023-04-19", (2023, 2, 29, True)),
        ("2050-12-13", (2050, 10, 30, False)),
    ],
)
def test_published_lunar_dates(solar: str, lunar: tuple[int, int, int, bool]) -> None:
    assert solar_to_lunar(date.fromisoformat(solar)) == LunarDate(*lunar)


def test_leap_months_are_korean_not_chinese() -> None:
    leap = {m.year: m.month for m in MONTHS if m.leap}
    assert (leap[2012], leap[2017]) == (3, 5)  # the Chinese calendar has 4 and 6


@pytest.mark.parametrize("day", [date(1939, 12, 10), date(2050, 12, 14)])
def test_no_estimate_outside_the_table(day: date) -> None:
    with pytest.raises(InputError, match="outside the Korean lunar calendar table"):
        solar_to_lunar(day)


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ((1990, 4, 1, True), "is not in the Korean lunar"),  # the leap month of 1990 is the 5th
        ((2023, 1, 30), "has 29 days"),
        ((2023, 2, 30, True), "has 29 days"),
        ((2023, 2, 0), "has 30 days"),
        ((2051, 1, 1), "is not in the Korean lunar"),
    ],
)
def test_impossible_lunar_dates(args: Any, message: str) -> None:
    with pytest.raises(InputError, match=message):
        lunar_to_solar(*args)


# ── charts against iztro ────────────────────────────────────────────────────
def _check_against_iztro(expected: dict[str, Any], rules: ZiweiRules) -> None:
    index = expected["time_index"]  # 0 = 00:00-00:59, 1 = 01:00-02:59, … 12 = 23:00-23:59
    day = date.fromisoformat(expected["solar"])
    lunar = solar_to_lunar(day)
    assert [lunar.year, lunar.month, lunar.day, lunar.leap] == expected["lunar"]
    for hour in {0: [0], 12: [23]}.get(index, [2 * index - 1, 2 * index]):
        result = ziwei_chart(ZiweiBirth(day, hour, expected["gender"]), rules)
        palaces = {p["branch"]: p for p in result["palaces"]}
        where = {
            s["name"]: b for b, p in palaces.items() for s in p["major_stars"] + p["minor_stars"]
        }  # fmt: skip
        assert result["year"]["stem_branch"] == expected["year"]
        assert result["life_palace"] == expected["life"]
        assert result["body_palace"]["branch"] == expected["body"]
        assert result["bureau"]["number"] == expected["bureau"]
        names = list(STARS)[:23]  # the file was made before the last five stars were added
        assert "".join(where[s] for s in names) == expected["stars"]
        assert [t["name"] for t in result["transformations"].values()] == [
            names[i] for i in expected["transformed"]
        ]
        assert "".join(palaces[b]["stem_branch"][0] for b in BRANCHES) == expected["palace_stems"]
        (periods,) = result["decades"]["periods"].values()
        starts = {p["branch"]: p["start_age"] for p in periods}
        assert [starts[b] for b in BRANCHES] == expected["decade_starts"]


@pytest.mark.parametrize("expected", IZTRO["default"], ids=lambda e: f"{e['solar']}-{e['time_index']}")
def test_iztro_charts(expected: dict[str, Any]) -> None:
    _check_against_iztro(expected, ZiweiRules())


@pytest.mark.parametrize("expected", IZTRO["other_rules"], ids=lambda e: f"{e['solar']}-{e['time_index']}")
def test_iztro_charts_with_the_other_rules(expected: dict[str, Any]) -> None:
    _check_against_iztro(expected, ZiweiRules(late_zi="same_day", geng="tong_yin", ren="tian_fu"))


def test_zi_wei_table() -> None:
    # days 1-30 for the bureaus of water 2, wood 3, metal 4, earth 5 and fire 6
    table = {
        2: "丑寅寅卯卯辰辰巳巳午午未未申申酉酉戌戌亥亥子子丑丑寅寅卯卯辰",
        3: "辰丑寅巳寅卯午卯辰未辰巳申巳午酉午未戌未申亥申酉子酉戌丑戌亥",
        4: "亥辰丑寅子巳寅卯丑午卯辰寅未辰巳卯申巳午辰酉午未巳戌未申午亥",
        5: "午亥辰丑寅未子巳寅卯申丑午卯辰酉寅未辰巳戌卯申巳午亥辰酉午未",
        6: "酉午亥辰丑寅戌未子巳寅卯亥申丑午卯辰子酉寅未辰巳丑戌卯申巳午",
    }
    for bureau, row in table.items():
        assert "".join(BRANCHES[zi_wei_branch(bureau, d)] for d in range(1, 31)) == row


def test_na_yin_of_known_pairs() -> None:
    known = {"甲子": 4, "丙寅": 6, "戊辰": 3, "庚午": 5, "丙子": 2, "丙戌": 5, "壬戌": 2}
    assert {k: bureau_of(STEMS.index(k[0]), BRANCHES.index(k[1]))[0] for k in known} == known


# ── worked example ──────────────────────────────────────────────────────────
def test_worked_example() -> None:
    result = run()
    assert result["lunar_date"] == {
        "birth_day": {"year": 1990, "month": 4, "day": 13, "leap_month": False},
        "used": {"year": 1990, "month": 4, "day": 13, "leap_month": False},
        "month_counted_as": 4,
    }
    assert (result["year"]["stem_branch"], result["hour_branch"]) == ("庚午", "未")
    assert (result["life_palace"], result["body_palace"]["branch"]) == ("戌", "子")
    assert (result["bureau"]["number"], result["bureau"]["ko"]) == (5, "토5국")
    life = result["palaces"][0]
    assert [s["name"] for s in life["major_stars"]] == ["Lian Zhen", "Tian Fu"]
    assert (life["stem_branch"], life["opposite"], life["trines"]) == ("丙戌", "Travel", ["Career", "Wealth"])
    decades = result["decades"]
    assert (decades["start_age"], decades["direction"]) == (5, "reverse")
    assert decades["periods"]["reverse"][1] == {
        "palace": "Siblings",
        "branch": "酉",
        "start_age": 15,
        "end_age": 24,
        "start_year": 2004,
        "end_year": 2013,
    }


def test_empty_palaces_borrow_from_the_opposite_one() -> None:
    result = run()
    palaces = {p["palace"]: p for p in result["palaces"]}
    empty = [p for p in palaces.values() if p["empty"]]
    assert empty
    for p in palaces.values():
        assert p["empty"] is (not p["major_stars"])
        opposite = [s["name"] for s in palaces[p["opposite"]]["major_stars"]]
        assert p["borrowed_stars"] == (opposite if p["empty"] else [])


def test_direction_of_the_decades() -> None:
    def directions(day: str, gender: str | None) -> list[str]:
        extra = {"gender": gender} if gender else {}
        return list(chart(day, "14:00", **extra)["decades"]["periods"])

    assert directions("1990-05-07", "male") == ["forward"]  # yang year
    assert directions("1990-05-07", "female") == ["reverse"]
    assert directions("1991-05-07", "male") == ["reverse"]  # yin year
    assert directions("1991-05-07", "female") == ["forward"]
    assert directions("1991-05-07", None) == ["forward", "reverse"]  # never guessed


# ── rules on which schools differ ───────────────────────────────────────────
def _alternatives(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f"{o['rule']}={o['value']}": o for o in result["other_rules"]}


def test_year_changes_at_lunar_new_year_not_li_chun() -> None:
    # Li Chun 2024 was on 4 February, the lunar new year on the 10th.
    assert chart("2024-02-05", "12:00")["year"]["stem_branch"] == "癸卯"
    assert chart("2024-02-10", "12:00")["year"]["stem_branch"] == "甲辰"
    assert chart("2024-02-09", "23:00")["year"]["stem_branch"] == "甲辰"
    assert chart("2024-02-09", "23:00", ziwei_late_zi="same_day")["year"]["stem_branch"] == "癸卯"


def test_late_zi_hour() -> None:
    early, late = chart("1990-05-07", "00:30"), chart("1990-05-07", "23:30")
    assert [w["rule"] for w in early["warnings"]] == ["geng"]
    assert [w["rule"] for w in late["warnings"]] == ["late_zi", "geng"]
    assert late["lunar_date"]["birth_day"]["day"] == 13 and late["lunar_date"]["used"]["day"] == 14
    other = _alternatives(late)["late_zi=same_day"]
    assert other["differs"] is True
    assert other["result"]["zi_wei"] == _zi_wei(early)
    assert _zi_wei(late) != _zi_wei(early)
    same = chart("1990-05-07", "23:30", ziwei_late_zi="same_day")
    assert same["palaces"] == early["palaces"]


def _zi_wei(result: dict[str, Any]) -> str:
    return next(p["branch"] for p in result["palaces"] for s in p["major_stars"] if s["name"] == "Zi Wei")


def test_leap_month() -> None:
    # Leap 2nd month of 2023: day 15 is 5 April, day 16 is 6 April.
    def counted(day: str, time: str = "10:00", **extra: Any) -> int:
        return chart(day, time, **extra)["lunar_date"]["month_counted_as"]

    assert [counted("2023-04-05"), counted("2023-04-06")] == [2, 3]
    assert counted("2023-04-05", "23:00") == 3  # already day 16
    assert counted("2023-04-05", ziwei_leap_month="next_month") == 3
    assert counted("2023-03-01", ziwei_leap_month="next_month") == 2  # the ordinary 2nd month stays
    first, second = chart("2023-04-05", "10:00"), chart("2023-04-06", "10:00")
    assert first["warnings"][0]["rule"] == second["warnings"][0]["rule"] == "leap_month"
    assert _alternatives(first)["leap_month=next_month"]["differs"] is True
    assert _alternatives(second)["leap_month=next_month"]["differs"] is False
    assert (chart("2023-04-10", "10:00")["life_palace"]) == "亥"


def test_whole_leap_month_equals_the_next_month() -> None:
    rules = ZiweiRules(leap_month="next_month")
    for m in (m for m in MONTHS if m.leap):
        for n in (1, 15, 16, 29):
            got = ZiweiBirth(m.start + timedelta(days=n - 1), 10).layout(rules)
            assert got == Layout(m.year, m.month + 1, n, 5, rules)


def test_geng_and_ren_editions() -> None:
    def stars(day: str, **extra: Any) -> list[str]:
        return [t["ko"] for t in chart(day, "14:00", **extra)["transformations"].values()]

    assert stars("1990-05-07") == ["태양", "무곡", "태음", "천동"]
    assert stars("1990-05-07", ziwei_geng="tong_yin") == ["태양", "무곡", "천동", "태음"]
    assert stars("1992-05-07") == ["천량", "자미", "좌보", "무곡"]
    assert stars("1992-05-07", ziwei_ren="tian_fu") == ["천량", "자미", "천부", "무곡"]
    assert [w["rule"] for w in chart("1992-05-07", "14:00")["warnings"]] == ["ren"]


def test_ordinary_birth_has_no_warnings_and_dst_is_reported() -> None:
    plain = chart("1991-05-07", "14:00")
    assert plain["warnings"] == [] and plain["other_rules"] == []
    assert [w.get("topic") for w in chart("1988-08-03", "11:50")["warnings"]] == ["daylight_saving"]


def test_last_day_of_the_table_at_23h() -> None:
    with pytest.raises(InputError, match="2050-12-14 is outside"):
        chart("2050-12-13", "23:30")
    result = chart("2050-12-13", "23:30", ziwei_late_zi="same_day")
    other = _alternatives(result)["late_zi=next_day"]
    assert other["result"] is None and "2050-12-14 is outside" in other["note"]


# ── comparison of two people ────────────────────────────────────────────────
def test_partner_born_in_1988() -> None:
    result = run("ziwei_compatibility", partner=person("1988-06-21"))
    overlay = result["tai_sui"]["personB_in_personA_chart"]
    assert overlay["partner_year"] == {"year": 1988, "stem_branch": "戊辰"}
    tai_sui = overlay["tai_sui_palace"]
    assert (tai_sui["palace"], tai_sui["branch"], tai_sui["stars"]) == ("Travel", "辰", ["Qi Sha"])
    assert tai_sui["aspects"] == {"life": "opposite", "spouse": "trine"}
    assert [(p["item"], p["star"], p["palace"], p["branch"]) for p in overlay["placements"]] == [
        ("hua_lu", "Tan Lang", "Fortune", "子"),
        ("hua_quan", "Tai Yin", "Parents", "亥"),
        ("hua_ke", "You Bi", "Children", "未"),
        ("hua_ji", "Tian Ji", "Health", "巳"),
        ("Lu Cun", "Lu Cun", "Health", "巳"),
        ("Qing Yang", "Qing Yang", "Wealth", "午"),
        ("Tuo Luo", "Tuo Luo", "Travel", "辰"),
    ]
    areas = {a.pop("palace"): a for a in overlay["areas"]}
    assert areas["Health"] == {"support": ["Lu Cun"], "lead": [], "friction": ["hua_ji"]}
    assert areas["Parents"] == {"support": [], "lead": ["hua_quan"], "friction": []}
    assert areas["Travel"] == {"support": [], "lead": [], "friction": ["Tuo Luo"]}
    assert set(areas) == {"Children", "Wealth", "Health", "Travel", "Fortune", "Parents"}
    # the partner's birth time is unknown
    assert result["tai_sui"]["personA_in_personB_chart"] is None
    assert result["star_groups"] is None
    assert len(result["missing"]) == 1 and "personB" in result["missing"][0]


def test_both_directions_and_mirror_symmetry() -> None:
    ab = run("ziwei_compatibility", partner=person("1988-06-21", "09:00"))
    ba = calculate_full_profile(
        {**person("1988-06-21", "09:00"), "mode": "ziwei_compatibility", "partner": dict(WOMAN_1990)}
    )["ziwei_compatibility"]
    assert ab["missing"] == []
    assert ab["tai_sui"]["personB_in_personA_chart"] == ba["tai_sui"]["personA_in_personB_chart"]
    assert ab["tai_sui"]["personA_in_personB_chart"] == ba["tai_sui"]["personB_in_personA_chart"]
    assert ab["star_groups"]["matches"]["personA"] == ba["star_groups"]["matches"]["personB"]
    assert ab["star_groups"]["shared_life_groups"] == ba["star_groups"]["shared_life_groups"]
    assert ab["star_groups"]["people"]["personA"]["life"]["groups"] == ["zi_fu_lian_wu_xiang"]


def test_one_known_time_on_either_side() -> None:
    unknown = {k: v for k, v in WOMAN_1990.items() if k != "hour"}
    result = calculate_full_profile(
        {**unknown, "mode": "ziwei_compatibility", "partner": person("1988-06-21", "09:00")}
    )["ziwei_compatibility"]
    assert result["tai_sui"]["personB_in_personA_chart"] is None
    assert result["tai_sui"]["personA_in_personB_chart"]["partner_year"]["stem_branch"] == "庚午"
    assert [w["rule"] for w in result["people"]["personA"]["warnings"]] == ["geng"]


def test_no_score_anywhere() -> None:
    text = json.dumps(run("ziwei_compatibility", partner=person("1988-06-21", "09:00")))
    assert not any(word in text for word in ('"score"', '"total"', '"verdict"'))


def test_romance_stars() -> None:
    host = ZiweiBirth(date(1990, 5, 7), 14).layout(ZiweiRules())
    found = {}
    for year in range(1984, 1996):
        star = tai_sui_overlay(host, year)["tai_sui_palace"]["romance_star"]
        if star:
            found[star] = BRANCHES[(year - 4) % 12]
    assert found == {"Hong Luan": "酉", "Tian Xi": "卯"}  # born in a 午 year: 3 - 6 = 9


def test_partner_born_on_new_years_eve() -> None:
    def year(**extra: Any) -> tuple[int, list[Any]]:
        p = run("ziwei_compatibility", partner=person("2024-02-09", **extra))["people"]["personB"]
        return p["year"]["year"], [w.get("rule") or w.get("topic") for w in p["warnings"]]

    assert year() == (2023, ["new_year_eve"])
    assert year(time="22:00") == (2023, [])
    assert year(time="23:00") == (2024, ["late_zi"])


def test_star_groups_cover_every_major_star_once() -> None:
    assert sorted(s for group in STAR_GROUPS.values() for s in group) == sorted(MAJOR_STARS)


# ── integration and bad input ───────────────────────────────────────────────
def test_natal_system_is_opt_in() -> None:
    assert "ziwei" not in calculate_full_profile(dict(WOMAN_1990))["charts"]
    charts = calculate_full_profile(dict(WOMAN_1990, systems=["ziwei"]))["charts"]
    assert charts == {"ziwei": run()}


@pytest.mark.parametrize(
    ("mode", "data", "message"),
    [
        ("ziwei", person("1990-05-07"), "needs the birth time"),
        ("ziwei", person("1990-05-07", "14:00", time_known=False), "needs the birth time"),
        ("ziwei", person("1939-12-10", "14:00"), "outside the Korean lunar calendar table"),
        ("ziwei", person("2050-12-14", "14:00"), "outside the Korean lunar calendar table"),
        ("ziwei", person("1990-05-07", "14:00", ziwei_late_zi="noon"), "ziwei_late_zi must be one of"),
        ("ziwei", person("1990-05-07", "14:00", ziwei_geng="fu_tong"), "ziwei_geng must be one of"),
        (
            "ziwei_compatibility",
            person("1990-05-07", partner=person("1988-06-21")),
            "birth time of at least one person",
        ),
        (
            "ziwei_compatibility",
            person("1990-05-07", "14:00", partner=person("1935-06-01")),
            "1935-06-01 is outside",
        ),
    ],
)
def test_bad_input(mode: str, data: dict[str, Any], message: str) -> None:
    with pytest.raises(InputError, match=message):
        calculate_full_profile({**data, "mode": mode})


def test_rest_never_reads_a_missing_hour_as_noon(rest_app: Any) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(rest_app)
    body = {"year": 1990, "month": 5, "day": 7, "tz": "Asia/Seoul", "time_known": True}
    profile = dict(body)
    partner = {"year": 1988, "month": 6, "day": 21}
    for path, extra in (("/chart/ziwei", {}), ("/chart", {"mode": "ziwei"})):
        refused = client.post(path, json={**body, **extra})
        assert refused.status_code == 400 and "needs the birth time" in refused.json()["detail"]
        assert client.post(path, json={**body, **extra, "hour": 14}).status_code == 200
    natal = client.post("/chart/natal", json={**body, "systems": ["ziwei"]}).json()
    assert "needs the birth time" in natal["charts"]["ziwei"]["error"]
    pair = client.post("/chart/ziwei-compatibility", json={**body, "hour": 14, "partner": partner}).json()
    assert pair["ziwei_compatibility"]["tai_sui"]["personA_in_personB_chart"] is None
    assert client.post("/chart/ziwei", json={**body, "hour": 14, "ziwei_ren": "x"}).status_code == 422
    for question in ({"profile": profile, "session_id": "zw"}, {"session_id": "zw"}):
        chat = client.post(
            "/interact", json={"messages": [{"role": "user", "content": "my Zi Wei chart"}], **question}
        ).json()
        assert chat["actions_run"] == ["ziwei"]
        assert "needs the birth time" in chat["errors"][0]["error"]


# ── Tian Kui, Tian Yue, Huo Xing, Ling Xing, Tian Ma ─────────────────────────
def test_kui_and_yue_by_year_stem() -> None:
    """安天魁天鉞訣 (Quanshu, vol. 2): 甲戊庚牛羊 乙己鼠猴 六辛虎馬 壬癸兔蛇 丙丁豬雞."""
    verse = {"甲戊庚": "丑未", "乙己": "子申", "辛": "寅午", "壬癸": "卯巳", "丙丁": "亥酉"}
    for stems, pair in verse.items():
        for stem in stems:
            stars = Layout(1984 + STEMS.index(stem), 1, 1, 0).stars
            assert {BRANCHES[stars["Tian Kui"]], BRANCHES[stars["Tian Yue"]]} == set(pair)


def test_huo_ling_and_ma_by_year_branch() -> None:
    """安火鈴二星訣 gives the Zi hour (寅午戌 丑卯, 申子辰 寅戌, 巳酉丑 卯戌, 亥卯未 酉戌)."""
    verses = {"寅午戌": "丑卯申", "申子辰": "寅戌寅", "巳酉丑": "卯戌亥", "亥卯未": "酉戌巳"}
    for branches, (huo, ling, ma) in verses.items():
        for branch in branches:
            year = 1984 + BRANCHES.index(branch)
            for hour in range(12):
                stars = Layout(year, 1, 1, hour).stars
                assert stars["Huo Xing"] == (BRANCHES.index(huo) + hour) % 12
                assert stars["Ling Xing"] == (BRANCHES.index(ling) + hour) % 12
                assert BRANCHES[stars["Tian Ma"]] == ma


# ── yearly chart ─────────────────────────────────────────────────────────────
def _year(target: int | None, gender: str | None = "female", **rules: str) -> dict[str, Any]:
    return ziwei_year(ZiweiBirth(date(1990, 5, 7), 14, gender), ZiweiRules(**rules), target)


def test_yearly_stars_of_the_quanshu_example() -> None:
    """安流祿流羊流陀訣: in a 己丑 year Lu is in 午, Yang in 未, Tuo in 巳."""
    got = _year(2009)
    assert got["year"]["stem_branch"] == "己丑"
    assert "".join(s["branch"] for s in got["yearly_stars"]) == "午未巳"


def test_yearly_palaces() -> None:
    """2025 is 乙巳: the yearly life palace is 巳, and 乙 marks 機梁紫月 in the order lu, quan, ke, ji."""
    got = _year(2025)
    assert got["yearly_life_palace"]["branch"] == "巳"
    assert (got["year"]["begins"], got["year"]["ends"]) == ("2025-01-29", "2026-02-16")
    assert [t["name"] for t in got["transformations"].values()] == [
        "Tian Ji",
        "Tian Liang",
        "Zi Wei",
        "Tai Yin",
    ]
    assert "".join(p["branch"] for p in got["palaces"]) == "巳辰卯寅丑子亥戌酉申未午"
    birth = {p["branch"]: p for p in ziwei_chart(ZiweiBirth(date(1990, 5, 7), 14, "female"))["palaces"]}
    for palace in got["palaces"]:
        natal = birth[palace["branch"]]
        assert palace["birth_palace"] == natal["palace"]
        assert palace["major_stars"] == [s["name"] for s in natal["major_stars"]]
        assert palace["minor_stars"] == [s["name"] for s in natal["minor_stars"]]
    layers = [m["layer"] for p in got["palaces"] for m in p["marks"]]
    assert {x: layers.count(x) for x in set(layers)} == {"birth": 4, "decade": 4, "year": 4}


def test_yearly_chart_and_the_ten_year_period() -> None:
    first = _year(1994)  # bureau 5: the first period starts at nominal age 5
    assert (first["nominal_age"], first["decades"][0]["start_age"]) == (5, 5)
    young = _year(1993)
    assert young["decades"] == [] and young["warnings"][-1]["topic"] == "before_first_period"
    both = _year(2026, gender=None)
    assert [d["direction"] for d in both["decades"]] == ["forward", "reverse"]
    assert not any(m["layer"] == "decade" for p in both["palaces"] for m in p["marks"])


def test_yearly_chart_warns_about_disputed_stems() -> None:
    """2022 is a 壬 year; the birth year 1990 is 庚."""
    rules = [w.get("rule") for w in _year(2022)["warnings"]]
    assert rules == ["geng", "ren"]
    assert _year(2022, ren="tian_fu")["transformations"]["hua_ke"]["name"] == "Tian Fu"


def test_target_year_limits_and_default() -> None:
    with pytest.raises(InputError, match="before the lunar birth year 1990"):
        _year(1989)
    assert _year(2050)["year"]["ends"] is None
    with pytest.raises(InputError, match="outside the Korean lunar calendar"):
        _year(2051)
    with clock.frozen(datetime(2026, 2, 16, 14, 59)):  # 23:59 in Korea on the last day of the year
        assert _year(None)["year"]["year"] == 2025
    with clock.frozen(datetime(2026, 2, 16, 15, 0)):
        assert _year(None)["year"]["year"] == 2026
