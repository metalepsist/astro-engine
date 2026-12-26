"""Date search, eclipses and retrogrades against JPL Horizons and NASA. ``sky_events.json`` holds their
values and says where each comes from; nothing is fetched."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

from sky_machine import calculate_full_profile, clock, julian_day
from sky_machine.angles import norm180
from sky_machine.cli import main
from sky_machine.inputs import InputError
from sky_machine.sky.eclipses import eclipses
from sky_machine.sky.positions import BODIES, FIRST_YEAR, LAST_YEAR, delta_t, longitude, ut_to_tt

DATA = json.loads((Path(__file__).parent / "sky_events.json").read_text())

#: Largest accepted error in seconds of arc, from 1600 to 2200.
ARCSECONDS = {
    "Sun": 0.6,
    "Moon": 9.6,
    "Mercury": 1,
    "Venus": 2,
    "Mars": 4.5,
    "Jupiter": 2,
    "Saturn": 2.5,
    "Uranus": 4.5,
    "Neptune": 6,
    "Pluto": 3,
}
#: Largest accepted error of an event in minutes, by the slowest body in it.
MINUTES = {"Jupiter": 5, "Saturn": 20, "Uranus": 60, "Neptune": 60, "Pluto": 60}
MINUTES_BEFORE_1700 = 150


def _at(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def _run(mode: str, start: str | None = None, end: str | None = None, **fields: Any) -> dict[str, Any]:
    result = calculate_full_profile({"mode": mode, "start_date": start, "end_date": end, **fields})
    return result[mode]  # type: ignore[no-any-return]


def _search(start: str, end: str, *conditions: dict[str, Any]) -> dict[str, Any]:
    return _run("date_search", start, end, conditions=list(conditions))


def _aspect(a: str, b: str, aspect: str | float, orb: float = 1) -> dict[str, Any]:
    return {"planets": [a, b], "aspect": aspect, "orb": orb}


def _days(moment: datetime, margin: int = 3) -> tuple[str, str]:
    around = (moment - timedelta(days=margin), moment + timedelta(days=margin))
    return around[0].strftime("%Y-%m-%d"), around[1].strftime("%Y-%m-%d")


# ── Positions ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("body", BODIES)
def test_positions_match_horizons(body: str) -> None:
    worst = max(abs(norm180(longitude(body, jd) - lon)) for jd, lon in DATA["positions"][body])
    assert worst * 3600 <= ARCSECONDS[body]


def test_years_measured_are_the_years_offered() -> None:
    for rows in DATA["positions"].values():
        assert rows[0][0] < julian_day(datetime(FIRST_YEAR + 8, 1, 1))
        assert rows[-1][0] > julian_day(datetime(LAST_YEAR - 8, 1, 1))


@pytest.mark.parametrize(
    ("year", "seconds"),
    [(1600, 120), (1700, 9), (1800, 14), (1900, -3), (1950, 29), (2000, 63.8), (2026, 69.1)],
)
def test_delta_t(year: int, seconds: float) -> None:
    """NASA's table of historical values: eclipse.gsfc.nasa.gov/SEhelp/deltaT.html; IERS for 2026."""
    assert abs(delta_t(julian_day(datetime(year, 1, 1))) - seconds) < 1


# ── Events ──────────────────────────────────────────────────────────────────
def _found(event: dict[str, Any]) -> list[str]:
    """Our times for the kind of event, in the days around it."""
    day = _days(_at(event["utc"]))
    if event["kind"] == "aspect":
        condition = _search(*day, {"planets": event["planets"], "aspect": event["aspect"]})["conditions"][0]
        return [hit["utc"] for hit in condition["exact"]]
    if event["kind"] == "ingress":
        stays = _search(*day, {"planet": event["planet"]})["conditions"][0]["stays"]
        return [s["start_utc"] for s in stays if s["sign"] == event["sign"] and "began_earlier" not in s]
    rows = _run("retrogrades", *day, planet=event["planet"])["retrogrades"]
    return [row[event["kind"]]["utc"] for row in rows]


@pytest.mark.parametrize("kind", ["ingress", "aspect", "retrograde_start", "retrograde_end", "shadow_end"])
def test_events_match_horizons(kind: str) -> None:
    events = [e for e in DATA["events"] if e["kind"] == kind]
    assert len(events) >= 18
    for event in events:
        bodies = event.get("planets") or [event["planet"]]
        allowed = max(MINUTES.get(b, 2) for b in bodies)
        if allowed == 60 and event["utc"] < "1700":
            allowed = MINUTES_BEFORE_1700
        off = min(abs(_at(t) - _at(event["utc"])) for t in _found(event))
        assert off <= timedelta(minutes=allowed), event


def _near(found: list[str], expected: list[str]) -> None:
    """Same number of events, each within a day and a half of a date known only to the day."""
    assert len(found) == len(expected), found
    for text, day in zip(found, expected, strict=True):
        assert abs(_at(text) - datetime.fromisoformat(day)) <= timedelta(days=1.5), (text, day)


def test_uranus_trine_pluto_five_times() -> None:
    """Dates found independently with Swiss Ephemeris in steps of one day."""
    hits = _search("2026-01-01", "2029-12-31", _aspect("Uranus", "Pluto", "trine"))["conditions"][0]["exact"]
    _near([h["utc"] for h in hits], ["2026-07-19", "2026-11-30", "2027-06-16", "2028-01-14", "2028-05-11"])


def test_pluto_in_aquarius_four_times() -> None:
    """Dates found independently with Swiss Ephemeris in steps of one day."""
    stays = _search("2020-01-01", "2050-12-31", {"planet": "pluto", "sign": "aquarius"})["conditions"][0][
        "stays"
    ]
    _near([s["start_utc"] for s in stays], ["2023-03-24", "2024-01-22", "2024-11-20", "2043-09-02"])
    _near([s["end_utc"] for s in stays], ["2023-06-12", "2024-09-02", "2043-03-10", "2044-01-20"])
    assert [(s["enters"], s["leaves"]) for s in stays] == [
        ("direct", "retrograde"),
        ("direct", "retrograde"),
        ("direct", "direct"),
        ("retrograde", "direct"),
    ]


def test_saturn_conjunct_neptune() -> None:
    result = _search("2025-01-01", "2027-12-31", _aspect("Saturn", "Neptune", "conjunction"))["conditions"][0]
    assert [h["utc"][:10] for h in result["exact"]] == ["2026-02-20"]
    assert result["exact"][0]["positions"]["Saturn"] == {"sign": "Aries", "deg": 0.75, "retrograde": False}
    # in 2025 they came close and drew apart again without meeting
    near, met = result["within_orb"][0], result["within_orb"][-1]
    assert near["closest"]["utc"][:7] == "2025-07" and 0.1 < near["closest"]["orb"] < 0.3
    assert met["closest"]["orb"] == 0


# ── The search itself, against stepping through the days ────────────────────
@pytest.mark.parametrize(
    ("a", "b", "angle", "orb", "start", "end"),
    [
        ("Mercury", "Venus", 0, 2, "2020-01-01", "2023-12-31"),
        ("Mars", "Saturn", 90, 3, "1890-01-01", "1899-12-31"),
        ("Sun", "Moon", 180, 5, "2025-01-01", "2025-12-31"),
        ("Jupiter", "Pluto", 175, 8, "1990-01-01", "2020-12-31"),
        ("Venus", "Mars", 4, 6, "2017-01-01", "2022-12-31"),
    ],
)
def test_search_agrees_with_brute_force(
    a: str, b: str, angle: float, orb: float, start: str, end: str
) -> None:
    result = _search(start, end, _aspect(a, b, angle, orb))["conditions"][0]
    first = ut_to_tt(julian_day(datetime.fromisoformat(start)))
    days = (datetime.fromisoformat(end) - datetime.fromisoformat(start)).days + 1
    step = 0.25
    apart = [
        abs(norm180(longitude(a, t) - longitude(b, t)))
        for t in (first + i * step for i in range(int(days / step)))
    ]

    hits = sum((x - angle) * (y - angle) < 0 for x, y in pairwise(apart))
    if angle not in (0, 180):  # at 0 and 180 the distance only touches the angle
        assert len(result["exact"]) == hits
    inside = sum(abs(x - angle) <= orb for x in apart) * step
    found = sum(p["days"] for p in result["within_orb"])
    assert abs(found - inside) <= step * (len(result["within_orb"]) + 1)
    assert result["closest"]["orb"] <= min(abs(x - angle) for x in apart) + 0.01


def test_sign_stays_fill_the_period() -> None:
    stays = _search("2025-01-01", "2026-12-31", {"planet": "Mercury"})["conditions"][0]["stays"]
    assert all(a["end_utc"] == b["start_utc"] and a["sign"] != b["sign"] for a, b in pairwise(stays))
    assert stays[0]["began_earlier"] and stays[-1]["continues"]
    assert stays[0]["start_utc"] == "2025-01-01 00:00" and stays[-1]["end_utc"] == "2027-01-01 00:00"
    assert "retrograde" in {s.get("enters") for s in stays}


def test_conditions_together() -> None:
    signs = [{"planet": "Pluto", "sign": "Aquarius"}, {"planet": "Uranus", "sign": "Gemini"}]
    together = _search("2024-01-01", "2035-12-31", *signs)["all_conditions"]
    _near([p["start_utc"] for p in together], ["2025-07-07", "2026-04-26", "2032-12-12"])
    _near([p["end_utc"] for p in together], ["2025-11-08", "2032-08-03", "2033-05-22"])
    assert "tightest" not in together[0]


def test_three_outer_planets_at_60_60_120() -> None:
    triple = (("Uranus", "Neptune", 60), ("Neptune", "Pluto", 60), ("Uranus", "Pluto", 120))
    result = _search("2024-01-01", "2031-12-31", *(_aspect(a, b, angle, 2) for a, b, angle in triple))
    together = result["all_conditions"]
    assert len(together) == 5
    for period in together:
        at = ut_to_tt(julian_day(_at(period["tightest"]["utc"])))
        for (a, b, angle), row in zip(triple, period["tightest"]["orbs"], strict=True):
            off = abs(abs(norm180(longitude(a, at) - longitude(b, at))) - angle)
            assert off <= 2 and abs(off - row["orb"]) < 0.01
        for c in result["conditions"]:
            assert any(
                p["start_utc"] <= period["start_utc"] and period["end_utc"] <= p["end_utc"]
                for p in c["within_orb"]
            )


# ── Eclipses ────────────────────────────────────────────────────────────────
def test_eclipses_match_nasa() -> None:
    """Type and Saros number of each; 45 seconds, and a few thousandths in gamma and magnitude."""
    for text, kind, kind_type, saros, gamma, *magnitudes in DATA["eclipses"]:
        jd = julian_day(datetime.fromisoformat(text))
        found = list(eclipses(jd - 1, jd + 1, (kind,)))
        assert len(found) == 1, text
        e = found[0]
        assert (e.type, e.saros) == (kind_type, saros), text
        assert abs(e.tt - jd) * 86400 < 45, text
        assert abs(e.gamma - gamma) < 0.002, text
        ours = [e.magnitude] if kind == "solar" else [e.penumbral_magnitude, e.magnitude]
        assert all(abs(x - y) < 0.004 for x, y in zip(ours, magnitudes, strict=True)), text


def test_no_eclipse_is_added_or_missed() -> None:
    listed = [row for row in DATA["eclipses"] if "2001" <= row[0][:4] <= "2040"]
    start, end = (julian_day(datetime(year, 1, 1)) for year in (2001, 2041))
    assert [e.saros for e in eclipses(start, end)] == [row[3] for row in listed]


def test_eclipses_of_2026() -> None:
    result = _run("eclipses", "2026-01-01", "2026-12-31")
    assert [(e["kind"], e["type"], e["greatest_utc"], e["saros"]) for e in result["eclipses"]] == [
        ("solar", "annular", "2026-02-17 12:12", 121),
        ("lunar", "total", "2026-03-03 11:34", 133),
        ("solar", "total", "2026-08-12 17:46", 126),
        ("lunar", "partial", "2026-08-28 04:13", 138),
    ]
    assert result["eclipses"][2]["sun"] == {"sign": "Leo", "deg": 20.03}
    assert "not computed" in result["note"]
    assert _run("eclipses", "2026-01-01", "2026-12-31", kind="lunar")["count"] == 2


# ── Retrogrades ─────────────────────────────────────────────────────────────
@pytest.mark.parametrize("planet", ["Mercury", "Venus", "Mars", "Jupiter", "Pluto"])
def test_retrogrades_are_complete_and_in_order(planet: str) -> None:
    rows = _run("retrogrades", "1990-01-01", "2009-12-31", planet=planet)["retrogrades"]
    steps = ("shadow_start", "retrograde_start", "retrograde_end", "shadow_end")
    for row in rows:
        times = [_at(row[s]["utc"]) for s in steps]
        assert times == sorted(times)
        places = [longitude(planet, ut_to_tt(julian_day(t))) for t in times]
        assert abs(norm180(places[0] - places[2])) < 0.002 and abs(norm180(places[1] - places[3])) < 0.002
    # days moving backwards, counted one by one
    start = ut_to_tt(julian_day(datetime(1990, 1, 1)))
    lons = [longitude(planet, start + i) for i in range(20 * 365 + 6)]
    backwards = sum(norm180(y - x) < 0 for x, y in pairwise(lons))
    inside = sum(
        max(0.0, (min(_at(r["retrograde_end"]["utc"]), datetime(2010, 1, 1))
        - max(_at(r["retrograde_start"]["utc"]), datetime(1990, 1, 1))).total_seconds() / 86400)
        for r in rows
    )  # fmt: skip
    assert abs(backwards - inside) <= len(rows)


def test_retrogrades_default_to_all_planets_and_the_coming_year() -> None:
    with clock.frozen(datetime(2026, 11, 25, 9, 30)):
        result = _run("retrogrades")
    assert result["range"] == {"start_date": "2026-11-25", "end_date": "2027-11-25"}
    assert len({r["planet"] for r in result["retrogrades"]}) == 8
    # the shadow of the Mercury retrograde of October 2026 still runs
    assert result["retrogrades"][[r["planet"] for r in result["retrogrades"]].index("Mercury")]["shadow_end"][
        "utc"
    ].startswith("2026-11-30")


def test_whole_range_can_be_searched_to_its_edges() -> None:
    for year in (FIRST_YEAR, LAST_YEAR):
        assert _run("retrogrades", f"{year}-01-01", f"{year}-12-31")["count"] >= 8
        assert _run("eclipses", f"{year}-01-01", f"{year}-12-31")["count"] >= 4


# ── Input and output ────────────────────────────────────────────────────────
TRINE = _aspect("Uranus", "Pluto", "trine")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"mode": "date_search"}, "conditions is required"),
        ({"conditions": [TRINE]}, "start_date is required"),
        ({"conditions": [TRINE], "start_date": "2026-01-01"}, "end_date is required"),
        ({"conditions": [TRINE], "start_date": "2026-13-01", "end_date": "2027-01-01"}, "start_date month"),
        ({"conditions": [TRINE], "start_date": "1599-12-31", "end_date": "1610-01-01"}, "years 1600 to 2200"),
        (
            {"conditions": [TRINE], "start_date": "2027-01-01", "end_date": "2026-01-01"},
            "is before start_date",
        ),
        (
            {"conditions": [TRINE], "start_date": "1600-01-01", "end_date": "2199-12-31"},
            "limit for .* is 300 years",
        ),
        ({"conditions": [_aspect("Moon", "Mars", 0)]}, "limit for Moon is 20 years"),
        ({"conditions": [_aspect("Mercury", "Mars", 0)]}, "limit for M.* is 100 years"),
        ({"conditions": [TRINE] * 7}, "at most 6 conditions"),
        ({"conditions": [_aspect("Uranus", "Chiron", 0)]}, "must be one of Sun, Moon"),
        ({"conditions": [_aspect("Uranus", "uranus", 0)]}, "twice"),
        ({"conditions": [_aspect("Uranus", "Pluto", "trigon")]}, "conjunction, opposition"),
        ({"conditions": [_aspect("Uranus", "Pluto", 200)]}, "angle from 0 to 180"),
        ({"conditions": [_aspect("Uranus", "Pluto", 0, 12)]}, "at most 10 degrees"),
        ({"conditions": [_aspect("Uranus", "Pluto", 0, float("nan"))]}, "at most 10 degrees"),
        ({"conditions": [{"planet": "Pluto", "sign": "Ophiuchus"}]}, "must be one of Aries"),
        ({"conditions": [{"planet": "Pluto"}, TRINE]}, "sign is required"),
        ({"conditions": [{"planet": "Pluto", "house": 1}]}, "unknown fields: house"),
        ({"mode": "eclipses", "kind": "stellar"}, "kind must be one of all, solar, lunar"),
        ({"mode": "eclipses"}, "limit for eclipses is 100 years"),
        ({"mode": "retrogrades", "planet": "Sun"}, "must be one of Mercury"),
        (
            {"mode": "retrogrades", "start_date": "1950-01-01", "end_date": "1999-12-31"},
            "more than 200 results",
        ),
    ],
)
def test_errors_say_what_to_change(data: dict[str, Any], message: str) -> None:
    if data.get("conditions") and "start_date" not in data and message != "start_date is required":
        data = {**data, "start_date": "1700-01-01", "end_date": "1899-12-31"}
    if message.startswith("limit for eclipses"):
        data = {**data, "start_date": "1700-01-01", "end_date": "1899-12-31"}
    with pytest.raises(InputError, match=message):
        calculate_full_profile({"mode": "date_search", **data})


def test_too_many_results() -> None:
    with pytest.raises(InputError, match="more than 200 results .*shorten the period"):
        _search("2010-01-01", "2019-12-31", _aspect("Moon", "Venus", "square"))


def test_no_birth_data_in_the_output() -> None:
    result = calculate_full_profile(
        {"mode": "eclipses", "start_date": "2026-01-01", "end_date": "2026-12-31"}
    )
    assert set(result) == {"_meta", "mode", "eclipses"}
    assert result["_meta"]["reliable_years"] == "1600-2200"
    note = result["_meta"]["precision_note"]
    assert "10 arcseconds for the Moon and 6 for" in note
    assert ARCSECONDS["Moon"] <= 10 and max(v for b, v in ARCSECONDS.items() if b != "Moon") <= 6


def test_command_line(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json", '{"mode": "eclipses", "start_date": "2026-01-01", "end_date": "2026-12-31"}']) == 0
    assert json.loads(capsys.readouterr().out)["eclipses"]["count"] == 4
    assert main(["--json", '{"mode": "date_search"}']) == 2
    assert capsys.readouterr().err.startswith("sky-machine: error: conditions is required")


def test_unknown_fields_are_named() -> None:
    result = calculate_full_profile({"mode": "eclipses", "start": "2000-01-01", "end": "2001-01-01"})
    assert result["ignored_fields"] == ["end", "start"]
    assert "start (did you mean start_date?)" in result["input_warning"]
    result = calculate_full_profile({"mode": "retrogrades", "year": 1990, "planet": "Mars"})
    assert result["ignored_fields"] == ["year"]
    assert "ignored_fields" not in calculate_full_profile({"mode": "eclipses", "systems": ["western"]})


def test_mcp_refuses_unknown_arguments(mcp_module: Any) -> None:
    import anyio

    async def call(arguments: dict[str, Any]) -> Any:
        return await mcp_module.mcp.call_tool("get_eclipses", arguments)

    with pytest.raises(Exception, match="(?s)start.*[Ee]xtra"):
        anyio.run(call, {"start": "2026-01-01"})
    assert "2026-02-17" in str(anyio.run(call, {"start_date": "2026-01-01", "end_date": "2026-12-31"}))


def test_rest(rest_app: Any) -> None:
    from fastapi.testclient import TestClient

    client = TestClient(rest_app)
    body: dict[str, Any] = {"start_date": "2026-01-01", "end_date": "2026-12-31"}
    assert client.post("/eclipses", json=body).json()["eclipses"]["count"] == 4
    assert client.post("/retrogrades", json={**body, "planet": "Mars"}).json()["retrogrades"]["count"] == 1
    found = client.post("/date-search", json={**body, "conditions": [TRINE]}).json()["date_search"]
    assert len(found["conditions"][0]["exact"]) == 2
    bad = client.post("/date-search", json={**body, "conditions": [{"planet": "Vulcan"}]})
    assert bad.status_code == 400 and "must be one of Sun" in bad.json()["detail"]
    assert client.post("/eclipses", json={"start": "2026-01-01"}).status_code == 422
    birth = {"year": 1990, "month": 6, "day": 15, "mode": "date_search"}
    assert "use POST /date-search" in client.post("/chart", json=birth).json()["detail"]
