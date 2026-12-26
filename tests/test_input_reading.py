"""What the engine says and does when the input is incomplete, unusual or unreadable."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from sky_machine import calculate_full_profile, clock
from sky_machine.cli import main
from sky_machine.inputs import InputError, normalize_birth, to_utc

DAY: dict[str, Any] = {"year": 1990, "month": 6, "day": 15}


def test_iso_date_keeps_its_time() -> None:
    assert normalize_birth({"date": "1990-06-15T14:30:00"}) == {
        "date": "1990-06-15T14:30:00", "time": "14:30:00", **DAY, "hour": 14, "minute": 30,
    }  # fmt: skip


@pytest.mark.parametrize("time", ["2:30 PM", "unknown", "14h30", "2026-01-01"])
def test_unreadable_time_is_refused(time: str) -> None:
    with pytest.raises(InputError, match="24-hour clock"):
        calculate_full_profile({**DAY, "time": time})


def test_unreadable_date_is_refused() -> None:
    with pytest.raises(InputError, match="YYYY-MM-DD"):
        calculate_full_profile({"date": "15/06/1990"})


def test_missing_hour_is_noon_and_says_so() -> None:
    for data in ({**DAY, "tz": "UTC"}, {**DAY, "tz": "UTC", "hour": None, "minute": None}):
        utc, info = to_utc(data)
        assert utc == datetime(1990, 6, 15, 12)
        assert "noon was assumed" in info["note"]


def test_unknown_time_has_no_ascendant_in_the_summary() -> None:
    known = calculate_full_profile({**DAY, "hour": 12, "tz": "UTC", "mode": "moon_phase"})
    unknown = calculate_full_profile({**DAY, "time_known": False, "tz": "UTC", "mode": "moon_phase"})
    assert known["summary"]["big_three"]["ascendant"]
    assert unknown["summary"]["big_three"]["ascendant"] is None


def test_unknown_zone_is_named() -> None:
    assert "'Mars/Base'" in to_utc({**DAY, "hour": 1, "tz": "Mars/Base"})[1]["tz_note"]
    utc, info = to_utc({**DAY, "hour": 10, "tz": "Mars/Base", "utc_offset": 9})
    assert utc == datetime(1990, 6, 15, 1)
    assert "'Mars/Base'" in info["tz_note"]


@pytest.mark.parametrize(
    ("moment", "flagged"),
    [((2024, 11, 3, 1, 30), True), ((2024, 3, 10, 2, 30), True), ((2024, 11, 3, 3, 30), False)],
)
def test_clock_changes_are_flagged(moment: tuple[int, ...], flagged: bool) -> None:
    data = dict(zip(("year", "month", "day", "hour", "minute"), moment, strict=True))
    info = to_utc({**data, "tz": "America/New_York"})[1]
    assert ("tz_note" in info) == flagged


def test_bazi_year_now_turns_at_li_chun() -> None:
    data = {**DAY, "hour": 12, "tz": "UTC", "systems": ["bazi"]}
    for now, year, animal in (
        (datetime(2027, 1, 20), 2026, "Horse"),
        (datetime(2027, 2, 10), 2027, "Goat"),
    ):
        with clock.frozen(now):
            current = calculate_full_profile(dict(data))["charts"]["bazi"]["current_year"]
        assert (current["year"], current["animal"]) == (year, animal)


def test_a_failing_extra_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*args: Any) -> None:
        raise RuntimeError("broken")

    monkeypatch.setattr("sky_machine.profile.vertex", broken)
    result = calculate_full_profile({**DAY, "hour": 12, "tz": "UTC", "systems": ["western"]})
    assert "broken" in result["extras_errors"]["western"]
    assert "special_points" not in result


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--json", "{"], "not valid JSON"),
        (["--json", ""], "not valid JSON"),
        (["--json", "[1]"], "must be a JSON object"),
        (["--json", '{"month": 1, "day": 1}'], "missing required field: 'year'"),
        (["--json", '{"year": 2023, "month": 2, "day": 30}'], "day must be between 1 and 28"),
        (["--file", "no-such-file.json"], "no-such-file.json"),
    ],
)
def test_cli_errors_are_one_line(argv: list[str], message: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(argv) == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert message in err and err.count("\n") == 1


def test_saving_profiles_is_all_or_nothing(tmp_path: Path) -> None:
    from sky_machine.server.common import load_profiles, save_profiles

    path = tmp_path / "profiles.json"
    save_profiles(str(path), {"a": {"year": 2000}})
    path.chmod(0o640)
    with pytest.raises(TypeError):
        save_profiles(str(path), {"a": object()})
    assert load_profiles(str(path)) == {"a": {"year": 2000}}
    save_profiles(str(path), {"b": 1})
    assert json.loads(path.read_text()) == {"b": 1}
    assert path.stat().st_mode & 0o777 == 0o640
    assert [p.name for p in tmp_path.iterdir()] == ["profiles.json"]
