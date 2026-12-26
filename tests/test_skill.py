"""The skill folder: what Claude Code lists, and what SKILL.md points to."""

import re
import subprocess
import sys
from pathlib import Path

from sky_machine import MODES, __version__, calculate_full_profile

SKILL_DIR = Path(__file__).parents[1] / "sky-machine"
TEXT = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
BIRTH = {"year": 1990, "month": 6, "day": 15, "hour": 14, "lat": 40.7, "lng": -74.0, "tz": "America/New_York"}


def test_listing_text_is_not_cut_off() -> None:
    """Claude Code truncates description + when_to_use at 1,536 characters."""
    match = re.search(r"description: >-\n(.*?)when_to_use: >-\n(.*?)allowed-tools", TEXT, re.S)
    assert match
    assert len(" ".join(" ".join(match.groups()).split())) <= 1536


def test_version_matches_the_package() -> None:
    assert f'version: "{__version__}"' in TEXT


def test_modes_and_files_exist() -> None:
    listed = set(re.findall(r'^- `"(\w+)"`(?!, `)', TEXT, re.M)) | set(re.findall(r'use mode `"(\w+)"', TEXT))
    assert len(listed) > 20
    assert listed <= set(MODES)
    names = set(re.findall(r"`([\w-]+\.md)\b", TEXT))
    assert "western.md" in names
    assert all((SKILL_DIR / "references" / name).is_file() for name in names - {"SKILL.md"})
    assert (SKILL_DIR / "assets/profile-template.md").is_file()


def test_script_runs_from_another_folder(tmp_path: Path) -> None:
    link = tmp_path / "sky-machine"
    link.symlink_to(SKILL_DIR, target_is_directory=True)
    run = subprocess.run(
        [sys.executable, "-S", str(link / "scripts/sky_machine.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert '"big_three"' in run.stdout


def test_unknown_mode_is_named() -> None:
    result = calculate_full_profile({**BIRTH, "mode": "tarot"})
    assert "'tarot'" in result["mode_error"]
    assert result["supported_modes"] == list(MODES)
    assert "western" in result["charts"]
    assert "mode_error" not in calculate_full_profile({**BIRTH, "mode": "natal"})
