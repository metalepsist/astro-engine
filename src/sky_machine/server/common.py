"""Helpers shared by the MCP and REST servers: reference texts, saved profiles, geocoding."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import urllib.parse
import urllib.request
from importlib import resources
from typing import Any

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search?name={}&count=1&format=json"


def reference_names() -> list[str]:
    """Names of the bundled interpretation references (file stems)."""
    folder = resources.files("sky_machine") / "references"
    return sorted(p.name[:-3] for p in folder.iterdir() if p.name.endswith(".md"))


def read_reference(name: str) -> str:
    """Text of ``references/<name>.md`` (raises ``FileNotFoundError`` if absent)."""
    return (resources.files("sky_machine") / "references" / f"{name}.md").read_text(encoding="utf-8")


def load_profiles(path: str) -> dict[str, Any]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)  # type: ignore[no-any-return]


def save_profiles(path: str, profiles: dict[str, Any]) -> None:
    """Replace the file in one step, so an interrupted write cannot destroy the saved profiles."""
    path = os.path.realpath(path)
    fd, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".astro_profiles.")
    try:
        with open(fd, "w", encoding="utf-8") as f:
            json.dump(profiles, f, indent=2)
        if os.path.exists(path):
            shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def geocode(city: str, user_agent: str, timeout: float | None = None) -> dict[str, Any] | None:
    """First open-meteo match for ``city`` as ``{city, country, lat, lng, timezone}``, or None."""
    req = urllib.request.Request(
        _GEOCODE_URL.format(urllib.parse.quote(city)), headers={"User-Agent": user_agent}
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = json.loads(response.read().decode())
    if not data.get("results"):
        return None
    res = data["results"][0]
    return {
        "city": res.get("name"),
        "country": res.get("country"),
        "lat": res.get("latitude"),
        "lng": res.get("longitude"),
        "timezone": res.get("timezone"),
    }
