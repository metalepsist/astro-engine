"""Birth-data normalisation and local → UTC conversion."""

from __future__ import annotations

import re
from calendar import monthrange
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

BirthData = dict[str, Any]


class InputError(ValueError):
    """The input is well-formed but not usable (the REST server answers 400 instead of 500)."""


def checked_datetime(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, *, prefix: str = ""
) -> datetime:
    """``datetime(...)``, with our own message for a value out of range.

    The standard library words these errors differently from one Python version
    to the next. ``prefix`` goes before the field name in the message.
    """
    try:
        return datetime(year, month, day, hour, minute)
    except ValueError:
        for name, value, low, high in (
            ("year", year, 1, 9999),
            ("month", month, 1, 12),
            ("hour", hour, 0, 23),
            ("minute", minute, 0, 59),
        ):
            if not low <= value <= high:
                raise InputError(f"{prefix}{name} must be between {low} and {high}, got {value}") from None
        last = monthrange(year, month)[1]
        raise InputError(
            f"{prefix}day must be between 1 and {last} for {year:04d}-{month:02d}, got {day}"
        ) from None


def parse_datetime(name: str, text: str, *, with_time: bool = False) -> datetime:
    """Read the input field ``name``: ``YYYY-MM-DD``, followed by ``HH:MM`` if ``with_time``."""
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M" if with_time else "%Y-%m-%d")
    except ValueError:
        shape = r"(\d{4})-(\d{1,2})-(\d{1,2})" + (r" (\d{1,2}):(\d{1,2})" if with_time else "")
        if m := re.fullmatch(shape, text):
            checked_datetime(*map(int, m.groups()), prefix=f"{name} ")
        expected = "YYYY-MM-DD HH:MM" if with_time else "YYYY-MM-DD"
        raise InputError(f"{name} must be written as {expected}, got {text!r}") from None


def to_utc(data: BirthData) -> tuple[datetime, dict[str, Any]]:
    """Return ``(naive UTC datetime, time_info)``.

    The offset comes from, in order: the IANA ``tz`` name, a numeric
    ``utc_offset`` in hours, or an estimate of ``round(lng / 15)``. When
    ``time_known`` is false the clock time is replaced by local noon.
    """
    y = data["year"]
    mo = data["month"]
    d = data["day"]
    h, mi = _clock_time(data)
    info: dict[str, Any] = {"time_known": data.get("time_known", True)}
    if not info["time_known"]:
        h, mi = 12, 0
        info["note"] = "birth time unknown — defaulted to local noon; houses/Asc/Moon-degree are approximate"
    elif data.get("hour") is None:
        info["note"] = (
            "no hour given — noon was assumed; if the birth time is unknown, pass time_known: false, "
            "otherwise the ascendant and houses are arbitrary"
        )
    tz = data.get("tz")
    off = data.get("utc_offset")
    naive_local = checked_datetime(y, mo, d, h, mi)
    if tz:
        try:
            local = naive_local.replace(tzinfo=ZoneInfo(tz))
            utc = local.astimezone(timezone.utc).replace(tzinfo=None)
            info["tz_used"] = tz
            other = naive_local.replace(tzinfo=local.tzinfo, fold=1).utcoffset()
            if other != local.utcoffset() and info["time_known"]:
                info["tz_note"] = (
                    "the clocks changed at this local time, so it happened twice or not at all; "
                    "the offset from before the change was applied"
                )
            info["utc_offset_applied"] = local.utcoffset().total_seconds() / 3600  # type: ignore[union-attr]
            return utc, info
        except (KeyError, ValueError, OSError, TypeError):
            pass  # unknown zone name: fall through to offset / estimate
    problem = f"unknown timezone {tz!r}" if tz else "no timezone given"
    if tz and off is not None:
        info["tz_note"] = f"{problem} — used utc_offset instead"
    if off is None:
        off = round(data.get("lng", 0.0) / 15.0)
        info["tz_note"] = (
            f"{problem} — estimated UTC offset {off:+d}h from longitude (may be off; ask user for tz)"
        )
    utc = naive_local - timedelta(hours=off)
    info["utc_offset_applied"] = off
    return utc, info


def _clock_time(data: BirthData) -> tuple[int, int]:
    """``(hour, minute)`` as given; noon when ``hour`` is absent or None."""
    hour, minute = data.get("hour"), data.get("minute")
    return (12, 0) if hour is None else (int(hour), int(minute or 0))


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
    return checked_datetime(data["year"], data["month"], data["day"], *_clock_time(data))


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
        m = re.match(r"(\d{1,4})-(\d{1,2})-(\d{1,2})(?:[T ](.+))?$", d["date"].strip())
        if not m:
            raise InputError(f"date must be written as YYYY-MM-DD, got {d['date']!r}")
        d["year"], d["month"], d["day"] = (int(x) for x in m.groups()[:3])
        if m[4] and "time" not in d:
            d["time"] = m[4]
    if "hour" not in d and isinstance(d.get("time"), str):
        m = re.match(r"(\d{1,2})(?::(\d{1,2})(?::\d{1,2}(?:\.\d+)?)?)?$", d["time"].strip())
        if not m:
            raise InputError(
                f"time must be written as HH:MM on the 24-hour clock, got {d['time']!r}; "
                "for an unknown time leave it out and pass time_known: false"
            )
        d["hour"], d["minute"] = int(m[1]), int(m[2] or 0)
    if isinstance(d.get("partner"), dict):
        normalize_birth(d["partner"])
    return d
