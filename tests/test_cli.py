"""The CLI prints exactly the engine output (the golden fixture) plus a newline."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import astro_engine
from astro_engine.cli import main
from tests.golden import harness
from tests.golden.cases import CASES

ROOT = Path(__file__).resolve().parents[1]


def _expected(case_id: str) -> str:
    return (harness.FIXTURES / "cases" / f"{case_id}.json").read_text(encoding="utf-8") + "\n"


@pytest.mark.parametrize(
    "case_id",
    [
        "natal__seoul_2000_unknown",
        "transit__sydney_1985_female",
        "synastry__nyc_1990_male__busan_1991",
        "varga_D60__sydney",
    ],
)
def test_json_argument(case_id: str) -> None:
    out = harness.run_cli(main, astro_engine, ["--json", json.dumps(CASES[case_id])])
    assert out == _expected(case_id)


def test_file_argument(tmp_path: Path) -> None:
    path = tmp_path / "birth.json"
    path.write_text(json.dumps(CASES["natal__busan_1995_january"]), encoding="utf-8")
    assert harness.run_cli(main, astro_engine, ["--file", str(path)]) == _expected(
        "natal__busan_1995_january"
    )


def test_demo_without_arguments() -> None:
    # the demo input is the demo chart (fixture natal__nyc_1990_male)
    assert harness.run_cli(main, astro_engine, []) == _expected("natal__nyc_1990_male")


def test_example_file_matches_fixture() -> None:
    example = json.loads((ROOT / "examples" / "seoul_2000-01-01.json").read_text())
    assert example == CASES["natal__seoul_2000_unknown"]


@pytest.mark.parametrize(
    "cmd",
    [
        [sys.executable, "-m", "astro_engine"],
        [sys.executable, str(ROOT / "astrology" / "scripts" / "astro_engine.py")],
    ],
    ids=["python -m astro_engine", "legacy skill script"],
)
def test_entry_points_run(cmd: list[str]) -> None:
    proc = subprocess.run(
        [*cmd, "--file", str(ROOT / "examples" / "seoul_2000-01-01.json")],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    result = json.loads(proc.stdout)
    assert result["summary"]["big_three"]["sun"] == "Capricorn"
    assert result["charts"]["bazi"]["year_animal"] == "Rabbit"  # before Li Chun 2000
