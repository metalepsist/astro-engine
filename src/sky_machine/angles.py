"""Degree-based trigonometry and angle normalisation."""

from __future__ import annotations

import math


def sind(d: float) -> float:
    return math.sin(math.radians(d))


def cosd(d: float) -> float:
    return math.cos(math.radians(d))


def tand(d: float) -> float:
    return math.tan(math.radians(d))


def atan2d(y: float, x: float) -> float:
    return math.degrees(math.atan2(y, x))


def norm360(x: float) -> float:
    """Wrap an angle into [0, 360)."""
    return x % 360.0


def norm180(x: float) -> float:
    """Wrap an angle into (-180, 180]."""
    x = x % 360.0
    return x - 360.0 if x > 180 else x


def midpoint_lon(a: float, b: float) -> float:
    """Midpoint of two ecliptic longitudes along the shorter arc."""
    mid = (a + b) / 2
    if abs(a - b) > 180:
        mid = norm360(mid + 180)
    return norm360(mid)
