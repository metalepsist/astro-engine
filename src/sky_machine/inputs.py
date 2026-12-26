"""Birth-data normalisation and local → UTC conversion."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

BirthData = dict[str, Any]


class InputError(ValueError):
    """The input is well-formed but not usable (the REST server answers 400 instead of 500)."""


def to_utc(data: BirthData) -> tuple[datetime, dict[str, Any]]:
    """Return ``(naive UTC datetime, time_info)``.

    The offset comes from, in order: the IANA ``tz`` name, a numeric
    ``utc_offset`` in hours, or an estimate of ``round(lng / 15)``. When
    ``time_known`` is false the clock time is replaced by local noon.
    """
    y = data["year"]
    mo = data["month"]
    d = data["day"]
    h = int(data.get("hour", 12))
    mi = int(data.get("minute", 0))
    info: dict[str, Any] = {"time_known": data.get("time_known", True)}
    if not info["time_known"]:
        h, mi = 12, 0
        info["note"] = "birth time unknown — defaulted to local noon; houses/Asc/Moon-degree are approximate"
    tz = data.get("tz")
    off = data.get("utc_offset")
    naive_local = datetime(y, mo, d, h, mi)
    if tz:
        try:
            local = naive_local.replace(tzinfo=ZoneInfo(tz))
            utc = local.astimezone(timezone.utc).replace(tzinfo=None)
            info["tz_used"] = tz
            info["utc_offset_applied"] = local.utcoffset().total_seconds() / 3600  # type: ignore[union-attr]
            return utc, info
        except Exception:
            pass  # unknown zone name: fall through to offset / estimate
    if off is None:
        off = round(data.get("lng", 0.0) / 15.0)
        info["tz_note"] = (
            f"no timezone given — estimated UTC offset {off:+d}h from longitude (may be off; ask user for tz)"
        )
    utc = naive_local - timedelta(hours=off)
    info["utc_offset_applied"] = off
    return utc, info


def gender_of(value: Any) -> str | None:
    """``"male"``, ``"female"`` or None for anything else (same spellings as the BaZi chart)."""
    text = str(value).strip().lower()
    if text in ("m", "male", "man"):
        return "male"
    if text in ("f", "female", "woman"):
        return "female"
    return None


def local_datetime(data: BirthData) -> datetime:
    """The naive local birth datetime as given (noon when ``hour`` is absent)."""
    return datetime(
        data["year"], data["month"], data["day"], int(data.get("hour", 12)), int(data.get("minute", 0))
    )


def normalize_birth(d: Any) -> Any:
    """Coerce common aliases to the canonical input fields, in place.

    LLMs often send ``lon``/``longitude`` instead of ``lng`` or ISO
    ``date``/``time`` strings instead of numeric fields; this maps them so a
    guessed shape still produces a correct chart. Canonical fields win when
    both are present. Recurses into ``partner``.
    """
    if not isinstance(d, dict):
        return d
    if "lng" not in d:
        for alias in ("lon", "long", "longitude"):
            if alias in d:
                d["lng"] = d[alias]
                break
    if "lat" not in d and "latitude" in d:
        d["lat"] = d["latitude"]
    if "year" not in d and isinstance(d.get("date"), str):
        try:
            y, mo, dy = d["date"].strip().split("T")[0].split("-")[:3]
            d["year"], d["month"], d["day"] = int(y), int(mo), int(dy)
        except Exception:
            pass
    if "hour" not in d and isinstance(d.get("time"), str):
        try:
            hh, mm = (d["time"].strip().split(":") + ["0"])[:2]
            d["hour"], d["minute"] = int(hh), int(mm)
        except Exception:
            pass
    if isinstance(d.get("partner"), dict):
        normalize_birth(d["partner"])
    return d
