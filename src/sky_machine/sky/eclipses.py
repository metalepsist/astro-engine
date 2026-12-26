"""Solar and lunar eclipses for the Earth as a whole; where they can be seen is not computed."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from ..angles import norm180
from .positions import moon, sun

_EARTH_KM = 6378.137
_AU = 149597870.7 / _EARTH_KM  # lengths below are in equatorial radii of the Earth
_SUN_RADIUS = 696000 / _EARTH_KM
#: Radius of the Moon: mean, and as seen between the valleys of its edge (deciding total or annular).
_MOON_RADIUS, _MOON_RADIUS_UMBRA = 0.272508, 0.272281
_FLATTENING_SQUARED = 0.00669438
_NEW_MOON = 2451550.09766  # mean new moon of 2000-01-06, lunation 0
_MONTH = 29.530588861

_Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Eclipse:
    kind: str  # "solar" or "lunar"
    type: str
    tt: float  # greatest eclipse, Julian day in TT
    gamma: float
    #: Solar: share of the Sun's diameter covered, or for a central eclipse the ratio of the diameters.
    #: Lunar: share of the Moon's diameter inside the umbra; negative if it stays outside.
    magnitude: float
    penumbral_magnitude: float | None
    saros: int
    sun: float
    moon: float


def _dot(a: _Vector, b: _Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _minus(a: _Vector, b: _Vector, scale: float = 1.0) -> _Vector:
    return a[0] - scale * b[0], a[1] - scale * b[1], a[2] - scale * b[2]


def _xyz(lon: float, lat: float, r: float) -> _Vector:
    lon, lat = math.radians(lon), math.radians(lat)
    return r * math.cos(lat) * math.cos(lon), r * math.cos(lat) * math.sin(lon), r * math.sin(lat)


def _axis(jd: float) -> tuple[_Vector, _Vector, _Vector]:
    """Sun, Moon and the unit vector from the Sun to the Moon."""
    lon, lat, r = sun(jd)
    s = _xyz(lon, lat, r * _AU)
    lon, lat, r = moon(jd)
    m = _xyz(lon, lat, r / _EARTH_KM)
    away = _minus(m, s)
    length = math.sqrt(_dot(away, away))
    return s, m, (away[0] / length, away[1] / length, away[2] / length)


def _solar_offset(jd: float) -> _Vector:
    """From the Earth's centre to the nearest point of the axis of the Moon's shadow."""
    _, m, u = _axis(jd)
    return _minus(m, u, _dot(m, u))


def _lunar_offset(jd: float) -> _Vector:
    """From the axis of the Earth's shadow to the Moon."""
    s, m, _ = _axis(jd)
    r2 = _dot(s, s)
    return _minus(m, s, _dot(m, s) / r2)


def _greatest(offset: Callable[[float], _Vector], jd: float) -> float:
    """The time near ``jd`` at which ``offset`` is shortest (its square is a parabola in time)."""
    for h in (0.05, 0.01, 0.01):
        a, b, c = (_dot(v, v) for v in (offset(jd - h), offset(jd), offset(jd + h)))
        jd += h * (a - c) / (2 * (a - 2 * b + c))
    return jd


def _cones(jd: float) -> tuple[float, float, float]:
    """Radii of penumbra and umbra where the axis passes the Earth's centre, and the slope of the umbra.

    The umbra's radius is negative while its tip lies beyond the Earth, which makes a total eclipse.
    """
    s, m, u = _axis(jd)
    away = _minus(m, s)
    gap = math.sqrt(_dot(away, away))
    z = -_dot(m, u)
    f1 = math.asin((_SUN_RADIUS + _MOON_RADIUS) / gap)
    f2 = math.asin((_SUN_RADIUS - _MOON_RADIUS_UMBRA) / gap)
    penumbra = z * math.tan(f1) + _MOON_RADIUS / math.cos(f1)
    umbra = z * math.tan(f2) - _MOON_RADIUS_UMBRA / math.cos(f2)
    return penumbra, umbra, math.tan(f2)


def _edge(jd: float, offset: _Vector) -> float:
    """Distance of the Earth's edge in the direction of ``offset``; the Earth is flattened."""
    tilt = math.radians(23.4393 - 0.0130 * (jd - 2451545) / 36525)
    length = math.sqrt(_dot(offset, offset)) or 1.0
    north = (offset[1] * math.sin(tilt) + offset[2] * math.cos(tilt)) / length
    return math.sqrt(1 - _FLATTENING_SQUARED * north * north)


def _solar(lunation: int, jd: float) -> Eclipse | None:
    jd = _greatest(_solar_offset, jd)
    offset = _solar_offset(jd)
    distance = math.sqrt(_dot(offset, offset))
    penumbra, umbra, slope = _cones(jd)
    edge = _edge(jd, offset)
    if distance >= edge + penumbra:
        return None
    if distance >= edge:  # the axis misses the Earth; at most the rim of the umbra touches it
        magnitude = (penumbra - (distance - edge)) / (penumbra + umbra)
        touches = distance < edge + abs(umbra)
        kind = "partial" if not touches else "annular" if umbra > 0 else "total"
    else:
        height = math.sqrt(1 - (distance / edge) ** 2)
        here = umbra - height * slope
        there = penumbra - height * slope
        magnitude = (there - here) / (there + here)
        if here > 0:
            kind = "annular"
        else:
            kind = "hybrid" if max(_umbra_at_ends(jd, distance)) > 0 else "total"
    gamma = math.copysign(distance, offset[2])
    return Eclipse(
        "solar", kind, jd, gamma, magnitude, None, _saros(lunation, _SOLAR_SAROS), sun(jd)[0], moon(jd)[0]
    )


def _umbra_at_ends(jd: float, distance: float) -> tuple[float, float]:
    """Radius of the umbra where the central line enters and leaves the Earth, at sunrise and sunset."""
    later = _solar_offset(jd + 0.01)
    speed = math.sqrt(max(0.0, _dot(later, later) - distance * distance)) / 0.01
    half = math.sqrt(max(0.0, 1 - distance * distance)) / speed
    return _cones(jd - half)[1], _cones(jd + half)[1]


def _lunar(lunation: int, jd: float) -> Eclipse | None:
    jd = _greatest(_lunar_offset, jd)
    offset = _lunar_offset(jd)
    s, m, _ = _axis(jd)
    far = math.sqrt(_dot(m, m))
    distance = math.sqrt(_dot(offset, offset))
    # angles seen from the Earth's centre; the shadow is enlarged by the atmosphere (Danjon's rule)
    apart = math.asin(distance / far)
    moon_radius = math.asin(_MOON_RADIUS / far)
    parallax = 1.01 * math.asin(1 / far) + math.asin(1 / math.sqrt(_dot(s, s)))
    sun_radius = math.asin(_SUN_RADIUS / math.sqrt(_dot(s, s)))
    penumbral = (parallax + sun_radius + moon_radius - apart) / (2 * moon_radius)
    umbral = (parallax - sun_radius + moon_radius - apart) / (2 * moon_radius)
    if penumbral <= 0:
        return None
    kind = "total" if umbral >= 1 else "partial" if umbral > 0 else "penumbral"
    gamma = math.copysign(distance, offset[2])
    return Eclipse(
        "lunar", kind, jd, gamma, umbral, penumbral, _saros(lunation, _LUNAR_SAROS), sun(jd)[0], moon(jd)[0]
    )


#: Lunation number and Saros number of one eclipse of each kind, and the middle of the numbers now running:
#: the eclipses of 2026-08-12 (Saros 126) and 2026-08-28 (Saros 138).
_SOLAR_SAROS = (329, 126)
_LUNAR_SAROS = (329, 138)


def _saros(lunation: int, known: tuple[int, int]) -> int:
    """Saros number, from two whole-number cycles.

    A Saros is 223 lunations and keeps the number; an inex is 358 lunations and adds one. Of the numbers
    that fit, 223 apart, only the one near those of the present can be running between 1600 and 2200.
    """
    steps = (lunation - known[0]) * pow(358, -1, 223) % 223
    return known[1] + (steps - 223 if steps > 111 else steps)


def eclipses(start: float, end: float, kinds: tuple[str, ...] = ("solar", "lunar")) -> Iterator[Eclipse]:
    """Every eclipse with its greatest moment in ``[start, end]`` (TT), in order."""
    half = math.floor((start - _NEW_MOON) / _MONTH * 2) - 1
    while (mean := _NEW_MOON + half * _MONTH / 2) < end + 2:
        lunation, full = divmod(half, 2)
        half += 1
        if ("lunar" if full else "solar") not in kinds:
            continue
        # far from the nodes the shadow misses by a wide margin
        node_distance = math.radians(160.7108 + 390.67050284 * (lunation + full / 2))
        if abs(math.sin(node_distance)) > 0.4:
            continue
        jd = mean
        for _ in range(4):
            jd -= norm180(moon(jd)[0] - sun(jd)[0] - 180 * full) / 12.19
        found = (_lunar if full else _solar)(lunation, jd)
        if found and start <= found.tt <= end:
            yield found
