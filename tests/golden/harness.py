"""Turn the golden cases into exact output strings.

The same functions are used to *generate* fixtures (``generate.py``) and to
*check* them (``tests/test_golden.py``), so a fixture always means
"what this harness printed for that case".
"""

from __future__ import annotations

import contextlib
import copy
import inspect
import io
import json
import os
import random
import tempfile
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

from .cases import API_CASES, CASES, FROZEN_NOW, MCP_CASES, PEOPLE

FIXTURES = Path(__file__).parent / "fixtures"


def dump(obj: Any) -> str:
    """Serialise exactly like the CLI (``--json`` prints this plus a newline)."""
    return json.dumps(obj, indent=2, default=str)


@contextlib.contextmanager
def frozen_clock(engine: ModuleType, now: datetime = FROZEN_NOW) -> Iterator[None]:
    """Pin the engine's notion of "today"."""
    with engine.clock.frozen(now):
        yield


# ── engine (calculate_full_profile) ─────────────────────────────────────────
def _safe(fn: Callable[..., Any], *args: Any) -> Any:
    """Call ``fn``; an exception becomes part of the recorded output."""
    try:
        return fn(*args)
    except Exception as exc:  # noqa: BLE001 - the error *is* the output
        return {"__error__": f"{type(exc).__name__}: {exc}"}


def run_case(engine: ModuleType, data: dict[str, Any]) -> str:
    with frozen_clock(engine):
        return dump(_safe(engine.calculate_full_profile, copy.deepcopy(data)))


def run_error(engine: ModuleType, data: dict[str, Any]) -> str:
    with frozen_clock(engine):
        return _safe(engine.calculate_full_profile, copy.deepcopy(data)).get("__error__", "no error")


def run_cli(cli_main: Callable[[list[str]], Any], engine: ModuleType, argv: list[str]) -> str:
    buf = io.StringIO()
    with frozen_clock(engine), contextlib.redirect_stdout(buf):
        cli_main(argv)
    return buf.getvalue()


# ── direct function calls ───────────────────────────────────────────────────
def _r(x: float, nd: int = 10) -> float:
    # Raw ephemeris floats are rounded so that last-ulp libm differences between
    # platforms (macOS vs Linux CI) cannot cause false failures.
    return round(x, nd)


def _jd_sweep(engine: ModuleType, n: int, start: float, step: float) -> list[float]:
    return [start + i * step for i in range(n)]


def _synthetic_charts() -> list[dict[str, float]]:
    bodies = [
        "Sun",
        "Moon",
        "Mercury",
        "Venus",
        "Mars",
        "Jupiter",
        "Saturn",
        "Uranus",
        "Neptune",
        "Pluto",
        "North Node",
    ]
    spread = {b: 17.0 + 33.7 * i for i, b in enumerate(bodies)}

    def chart(**pos: float) -> dict[str, float]:
        c = dict(spread)
        c.update({k.replace("_", " "): v for k, v in pos.items()})
        return c

    charts = [
        chart(Sun=10, Moon=130, Mars=250.5),  # grand trine
        chart(Sun=10, Moon=130, Mars=250, Venus=190.5, Mercury=5),  # kite
        chart(Sun=0, Moon=90, Mars=180, Saturn=270),  # grand cross
        chart(Sun=0, Moon=180.5, Mars=91),  # t-square
        chart(Sun=0, Moon=150, Mars=210.5),  # yod
        chart(Sun=0, Moon=60, Mars=180, Venus=240.5),  # mystic rectangle
        chart(Sun=100, Moon=101, Mercury=105, Venus=118, Mars=119),  # stellium
        chart(
            Sun=0,
            Moon=0.5,
            Mercury=1,
            Venus=2,
            Mars=3,
            Jupiter=4,
            Saturn=5,
            Uranus=6,
            Neptune=7,
            Pluto=8,
            North_Node=9,
        ),  # everything conjunct
    ]
    rng = random.Random(20031226)
    for _ in range(300):
        charts.append({b: rng.uniform(0, 360) for b in bodies})
    # clustered random charts trigger multi-planet patterns far more often
    for _ in range(300):
        anchors = [rng.choice([0, 60, 90, 120, 150, 180, 240, 270]) for _ in range(4)]
        base = rng.uniform(0, 360)
        charts.append({b: (base + rng.choice(anchors) + rng.uniform(-4, 4)) % 360 for b in bodies})
    return charts


def function_outputs(engine: ModuleType) -> dict[str, Any]:
    """Outputs of the public helper functions, keyed by a descriptive name."""
    e = engine
    out: dict[str, Any] = {}
    with frozen_clock(e):
        jds = _jd_sweep(e, 1000, 2415020.5, 73.05)  # 1900 → 2100
        out["tropical_longitudes"] = [{k: _r(v) for k, v in e.tropical_longitudes(jd).items()} for jd in jds]
        out["body_longitudes"] = []
        for jd in jds[::10]:
            lons, speed, backend = e.body_longitudes(jd)
            out["body_longitudes"].append(
                [backend, {k: _r(v) for k, v in lons.items()}, {k: _r(v) for k, v in speed.items()}]
            )
        out["ayanamsha_lahiri"] = [_r(e.ayanamsha_lahiri(jd)) for jd in jds[::5]]
        out["gmst_deg"] = [_r(e.gmst_deg(jd)) for jd in jds[::5]]
        out["obliquity"] = [_r(e.obliquity(jd - 2451543.5)) for jd in jds[::25]]
        out["ascendant_mc"] = [
            [_r(x) for x in e.ascendant_mc(jd + h, lat, lng, ayan)]
            for jd in jds[::40]
            for h in (0.0, 0.3, 0.6, 0.9)
            for lat in (-66.0, -33.9, 0.0, 37.57, 51.5, 69.65)
            for lng in (-122.4, 0.0, 126.98)
            for ayan in (0.0, 24.1)
        ]
        out["vertex"] = [
            e.vertex(jd, lat, lng)
            for jd in jds[::50]
            for lat in (-40.0, 10.0, 60.0)
            for lng in (-75.0, 30.0, 150.0)
        ]
        out["black_moon_lilith"] = [e.black_moon_lilith(jd) for jd in jds[::20]]
        out["julian_day"] = [
            _r(e.julian_day(datetime(1900, 1, 1) + timedelta(days=d, minutes=m)))
            for d in range(0, 73000, 997)
            for m in (0, 61, 719, 1439)
        ]

        out["sign_of"] = [list(e.sign_of(lon)) for lon in [x * 7.3 - 30 for x in range(80)]]
        out["whole_sign_house"] = [
            e.whole_sign_house(p, a) for p in range(0, 360, 29) for a in range(0, 360, 41)
        ]
        out["norm180"] = [e.norm180(x) for x in (-540, -181, -180, -1, 0, 179.9, 180, 180.1, 359, 721)]
        out["midpoint_lon"] = [_r(e.midpoint_lon(a, b)) for a in range(0, 360, 37) for b in range(0, 360, 53)]
        out["to_utc"] = {
            pid: [str(x) for x in e.to_utc(copy.deepcopy(d))] for pid, d in PEOPLE.items() if "year" in d
        }

        out["ten_god"] = {
            f"{a}/{ap}/{b}/{bp}": e.ten_god(a, ap, b, bp)
            for a in ["Wood", "Fire", "Earth", "Metal", "Water"]
            for ap in ["Yang", "Yin"]
            for b in ["Wood", "Fire", "Earth", "Metal", "Water"]
            for bp in ["Yang", "Yin"]
        }
        animals = [
            "Rat",
            "Ox",
            "Tiger",
            "Rabbit",
            "Dragon",
            "Snake",
            "Horse",
            "Goat",
            "Monkey",
            "Rooster",
            "Dog",
            "Pig",
        ]
        out["tai_sui"] = {f"{a}/{b}": e.tai_sui(a, b) for a in animals for b in animals}

        out["namakaran"] = [e.namakaran(x * 1.7) for x in range(212)]
        out["numerology"] = [
            e.numerology(y, m, d, name)
            for y in (1900, 1977, 1982, 1999, 2000, 2003, 2024)
            for m in (1, 2, 9, 11, 12)
            for d in (1, 9, 11, 22, 29)
            for name in ("", "Kim Min Ji")
        ]
        out["life_phase"] = [
            e.life_phase(FROZEN_NOW - timedelta(days=int(age * 365.25)))
            for age in [x * 0.5 for x in range(0, 200)]
        ]

        synth = _synthetic_charts()
        out["detect_aspect_patterns"] = [e.detect_aspect_patterns(c) for c in synth]
        out["detect_aspect_patterns_sidereal"] = [e.detect_aspect_patterns(c, 23.9) for c in synth[:50]]
        out["compute_aspects"] = [e.compute_aspects(c) for c in synth[:60]]
        out["fixed_star_conjunctions"] = [e.fixed_star_conjunctions(c) for c in synth[:200]]
        out["fixed_star_conjunctions_wide"] = [e.fixed_star_conjunctions(c, 6.0) for c in synth[:30]]
        out["compute_arabic_parts"] = [
            e.compute_arabic_parts(c, (i * 13.0) % 360, i % 2 == 0) for i, c in enumerate(synth[:60])
        ]
        out["compute_arabic_parts_partial"] = e.compute_arabic_parts({"Sun": 10.0, "Moon": 200.0}, 95.0)
        out["part_of_fortune"] = [
            e.part_of_fortune(s, m, a, d)
            for s in (0, 100, 300)
            for m in (45, 200)
            for a in (10, 250)
            for d in (True, False)
        ]
        out["equal_houses"] = [e.equal_houses(a) for a in (0.0, 29.999, 123.456, 359.9)]

        moon_jds = _jd_sweep(e, 120, 2460000.5, 1.37)
        out["moon_phase"] = [e.moon_phase(jd) for jd in moon_jds]
        out["upcoming_moon_phases"] = [
            e.upcoming_moon_phases(jd, n) for jd in moon_jds[::6] for n in (1, 4, 6)
        ]
        out["panchang_elements"] = [
            _safe(e.panchang_elements, jd) for jd in _jd_sweep(e, 400, 2460000.5, 0.173)
        ]
        out["planetary_hours"] = [
            e.planetary_hours(jd, lat, 0.0)
            for jd in moon_jds[::10]
            for lat in (-70.0, -33.9, 0.0, 51.5, 70.0)
        ]
        out["mangal_dosha"] = [e.mangal_dosha(jd, 28.6, 77.2, tk) for jd in jds[::8] for tk in (True, False)]
        out["kaalsarpa_dosha"] = [e.kaalsarpa_dosha(jd, 28.6, 77.2) for jd in jds[::4]]
        out["navamsa_chart"] = [
            e.navamsa_chart(jd, 28.6, 77.2, tk) for jd in jds[::100] for tk in (True, False)
        ]
        out["varga_chart_unknown_time"] = e.varga_chart(jds[500], "d3", time_known=False)
        out["astrocartography"] = e.astrocartography(jds[512], 37.5, 127.0)
        out["horary"] = [
            e.horary(datetime(2026, 6, 7, 12, 30) + timedelta(hours=7 * i), 37.5, 127.0, "q")
            for i in range(30)
        ]
        out["synastry"] = e.synastry(jds[450], jds[460])
        out["compatibility_score"] = [e.compatibility_score(jds[i], jds[i + 3]) for i in range(400, 460, 6)]
        out["composite_chart"] = e.composite_chart(jds[450], jds[460], 37.5, 127.0, -33.9, 151.2)
        out["secondary_progressions"] = e.secondary_progressions(jds[450], 33, 37.5, 127.0)
        out["transits"] = e.transits(jds[450], 37.5, 127.0, datetime(2026, 1, 1))
        out["transit_to_natal_aspects"] = e.transit_to_natal_aspects(jds[450], jds[480])

        western = e.western_chart(jds[450], 37.5, 127.0)
        out["anatomy_chart"] = [
            e.anatomy_chart(western["planets"]),
            e.anatomy_chart(
                {
                    "Mars": {"sign": "Taurus", "dignity": "detriment"},
                    "Saturn": {"sign": "Aries", "dignity": "fall", "house": 3},
                    "Moon": {},
                    "Venus": {"sign": "Nowhere"},
                }
            ),
        ]
        out["event_chart"] = e.event_chart(copy.deepcopy(CASES["event__company_launch"]))
    return out


# ── MCP server tools ────────────────────────────────────────────────────────
def _normalise_schema(tool: Any) -> dict[str, Any]:
    props = tool.parameters.get("properties", {})
    return {
        # Python 3.13+ strips docstring indentation at compile time; compare the cleaned text.
        "description": inspect.cleandoc(tool.description),
        "required": sorted(tool.parameters.get("required", [])),
        "params": {k: v.get("default", "<required>") for k, v in props.items()},
    }


def mcp_outputs(
    engine: ModuleType, server: ModuleType, tool_lookup: Callable[[str], Callable]
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    tools = server.mcp._tool_manager.list_tools()
    out["__tools__"] = {t.name: _normalise_schema(t) for t in tools}
    with frozen_clock(engine):
        for cid, (name, kwargs) in MCP_CASES.items():
            out[cid] = tool_lookup(name)(**copy.deepcopy(kwargs))
        with tempfile.TemporaryDirectory() as home:
            old = os.environ.get("HOME")
            os.environ["HOME"] = home
            try:
                out["profile_missing"] = tool_lookup("get_profile")(name="nobody")
                out["profile_save"] = tool_lookup("save_profile")(
                    name="me", year=2003, month=2, day=26, lat=37.5665, lng=126.978, tz="Asia/Seoul"
                )
                out["profile_get"] = tool_lookup("get_profile")(name="me")
            finally:
                if old is None:
                    del os.environ["HOME"]
                else:
                    os.environ["HOME"] = old
    return out


# ── REST API ────────────────────────────────────────────────────────────────
def api_outputs(engine: ModuleType, app: Any) -> dict[str, Any]:
    from fastapi.testclient import TestClient

    out: dict[str, Any] = {}
    client = TestClient(app)
    with frozen_clock(engine):
        for cid, (method, path, body) in API_CASES.items():
            resp = client.request(method, path, json=body)
            out[cid] = {
                "status": resp.status_code,
                "price": resp.headers.get("X-Tool-Price"),
                "tool": resp.headers.get("X-Tool-Name"),
                "body": resp.json(),
            }
    return out
