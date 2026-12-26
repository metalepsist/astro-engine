"""Outputs must stay byte-identical to the committed golden fixtures."""

from __future__ import annotations

import json
from types import ModuleType
from typing import Any

import pytest

from tests.golden import harness
from tests.golden.cases import CASES, ERROR_CASES

FIX = harness.FIXTURES


def _fixture(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def _assert_same(got: str, expected: str) -> None:
    if got == expected:
        return
    # Narrow the failure down to the differing top-level keys for a readable message.
    g, e = json.loads(got), json.loads(expected)
    if isinstance(g, dict) and isinstance(e, dict):
        diff = sorted(k for k in set(g) | set(e) if g.get(k) != e.get(k))
        pytest.fail(f"output differs from golden fixture in keys: {diff or '(formatting/order only)'}")
    assert got == expected


@pytest.mark.parametrize("case_id", list(CASES))
def test_case(engine: ModuleType, case_id: str) -> None:
    _assert_same(harness.run_case(engine, CASES[case_id]), _fixture(f"cases/{case_id}.json"))


def test_errors(engine: ModuleType) -> None:
    got = {cid: harness.run_error(engine, data) for cid, data in ERROR_CASES.items()}
    _assert_same(harness.dump(got), _fixture("errors.json"))


def test_functions(engine: ModuleType) -> None:
    _assert_same(harness.dump(harness.function_outputs(engine)), _fixture("functions.json"))


def test_mcp_tools(engine: ModuleType, mcp_module: Any) -> None:
    got = harness.mcp_outputs(engine, mcp_module, lambda name: getattr(mcp_module, name))
    _assert_same(harness.dump(got), _fixture("mcp.json"))


def test_rest_api(engine: ModuleType, rest_app: Any) -> None:
    _assert_same(harness.dump(harness.api_outputs(engine, rest_app)), _fixture("api.json"))


def test_every_mode_is_covered() -> None:
    modes = {data.get("mode", "natal") for data in CASES.values()}
    documented = {
        "natal",
        "transit",
        "synastry",
        "compatibility",
        "composite",
        "astrocartography",
        "horary",
        "event",
        "solar_return",
        "lunar_return",
        "planetary_return",
        "navamsa",
        "varga",
        "panchang",
        "moon_phase",
        "progressions",
        "planetary_hours",
        "transit_natal_aspects",
        "tibetan",
        "tibetan_year",
        "tibetan_compatibility",
        "ziwei",
        "ziwei_year",
        "ziwei_compatibility",
        "bazhai",
        "flying_stars",
        "purple_white",
        "qimen",
        "date_search",
        "eclipses",
        "retrogrades",
        "profections",
        "solar_arc",
        "firdaria",
        "zodiacal_releasing",
        "davison",
        "draconic",
    }  # the 37 modes of SKILL.md
    assert documented <= modes
