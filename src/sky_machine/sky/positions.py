"""Apparent geocentric positions, exact enough to date events.

An eclipse needs seconds of arc, because the Moon covers 0.1° in 12 minutes, and so does the day on which
a slow planet changes sign, because Pluto moves about 1' a day. :mod:`sky_machine.ephemeris` takes the
positions of the charts from here, so a chart and a date search agree.

Light time, aberration and nutation are included. ``tests/test_sky.py`` holds the positions against
JPL Horizons for :data:`FIRST_YEAR` to :data:`LAST_YEAR`. Times are Julian days in Terrestrial Time (TT);
:func:`tt_to_ut` turns them into clock time.
"""

from __future__ import annotations

import math
from functools import lru_cache

from ..angles import norm360
from .data import MOON_LATITUDE, MOON_LONGITUDE_DISTANCE, NUTATION, PLUTO, VSOP87

FIRST_YEAR, LAST_YEAR = 1600, 2200
#: The bodies this module knows.
BODIES = ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")

_J2000 = 2451545.0
_ARCSEC = math.pi / 648000
_LIGHT_DAYS_PER_AU = 0.0057755183
_Vector = tuple[float, float, float]


def _vsop(body: str, jd: float, most: int | None = None) -> _Vector:
    """Heliocentric x, y, z in au, mean ecliptic and equinox of date.

    ``most`` limits each series to its first terms: with 10, distances are good to 0.01 au.
    """
    t = (jd - _J2000) / 365250
    cos = math.cos
    values = []
    for series in VSOP87[body]:
        total = 0.0
        for terms in reversed(series):
            total = total * t + math.fsum([a * cos(b + c * t) for a, b, c in terms[:most]])
        values.append(total)
    lon, lat, r = values
    flat = r * cos(lat)
    return flat * cos(lon), flat * math.sin(lon), r * math.sin(lat)


def _pluto(jd: float) -> _Vector:
    t = (jd - _J2000) / 365250
    p = math.radians(238.95 + 1449.6 * t)
    jupiter = math.radians(34.35 + 30349.057 * t)
    saturn = math.radians(50.08 + 12221.138 * t)
    terms = [1.0, t, t * t]
    for k in range(1, 9):
        c, s = math.cos(k * p), math.sin(k * p)
        terms += [c, s, t * c, t * s, t * t * c, t * t * s]
    for angle in (jupiter, saturn, 2 * jupiter, 2 * saturn, jupiter - saturn):
        terms += [math.cos(angle), math.sin(angle)]
    x, y, z = (math.fsum([a * b for a, b in zip(row, terms, strict=True)]) for row in PLUTO)
    return x, y, z


def _from_earth(body: str, jd: float, most: int | None = None) -> _Vector:
    px, py, pz = _pluto(jd) if body == "Pluto" else _vsop(body, jd, most)
    ex, ey, ez = _vsop("Earth", jd, most)
    return px - ex, py - ey, pz - ez


def _moon_arguments(T: float) -> tuple[float, float, float, float]:
    """D, M, M', F in radians; ``T`` in Julian centuries from J2000."""
    return (
        math.radians(297.8501921 + T * (445267.1114034 + T * (-0.0018819 + T / 545868))),
        math.radians(357.5291092 + T * (35999.0502909 + T * (-0.0001536 + T / 24490000))),
        math.radians(134.9633964 + T * (477198.8675055 + T * (0.0087414 + T / 69699))),
        math.radians(93.2720950 + T * (483202.0175233 + T * (-0.0036539 - T / 3526000))),
    )


@lru_cache(maxsize=256)
def nutation(jd: float) -> float:
    """Nutation in longitude, in degrees."""
    T = (jd - _J2000) / 36525
    D, M, Mm, F = _moon_arguments(T)
    node = math.radians(125.04452 - 1934.136261 * T + 0.0020708 * T * T)
    total = math.fsum(
        [
            (a + b * T) * math.sin(d * D + m * M + mm * Mm + f * F + n * node)
            for d, m, mm, f, n, a, b in NUTATION
        ]
    )
    return total / 3.6e7


def moon(jd: float) -> _Vector:
    """The Moon's apparent longitude and latitude in degrees, and its distance in km."""
    T = (jd - _J2000) / 36525
    D, M, Mm, F = _moon_arguments(T)
    L = math.radians(218.3164477 + T * (481267.88123421 + T * (-0.0015786 + T / 538841)))
    a1, a2 = math.radians(119.75 + 131.849 * T), math.radians(53.09 + 479264.290 * T)
    a3 = math.radians(313.45 + 481266.484 * T)
    e = 1 - T * (0.002516 + 0.0000074 * T)
    by_m = (1.0, e, e * e)
    lon = 3958 * math.sin(a1) + 1962 * math.sin(L - F) + 318 * math.sin(a2)
    lat = (
        -2235 * math.sin(L)
        + 382 * math.sin(a3)
        + 175 * (math.sin(a1 - F) + math.sin(a1 + F))
        + 127 * math.sin(L - Mm)
        - 115 * math.sin(L + Mm)
    )
    distance = 0.0
    for d, m, mm, f, in_lon, in_distance in MOON_LONGITUDE_DISTANCE:
        angle = d * D + m * M + mm * Mm + f * F
        scale = by_m[abs(m)]
        lon += in_lon * scale * math.sin(angle)
        distance += in_distance * scale * math.cos(angle)
    for d, m, mm, f, in_lat in MOON_LATITUDE:
        lat += in_lat * by_m[abs(m)] * math.sin(d * D + m * M + mm * Mm + f * F)
    return norm360(math.degrees(L) + lon / 1e6 + nutation(jd)), lat / 1e6, 385000.56 + distance / 1000


def sun(jd: float) -> _Vector:
    """The Sun's apparent longitude and latitude in degrees, and its distance in au."""
    x, y, z = _vsop("Earth", jd)
    r = math.sqrt(x * x + y * y + z * z)
    lon = math.degrees(math.atan2(-y, -x)) - 20.4898 / 3600 / r + nutation(jd)
    return norm360(lon), math.degrees(math.asin(-z / r)), r


def longitude(body: str, jd: float) -> float:
    """Apparent geocentric longitude of ``body`` in degrees, true equinox of date."""
    if body == "Moon":
        return moon(jd)[0]
    if body == "Sun":
        return sun(jd)[0]
    # Seen from the Earth of the same earlier moment, the planet shows light time and aberration at once.
    delay = _LIGHT_DAYS_PER_AU * math.hypot(*_from_earth(body, jd, 10))
    x, y, _ = _from_earth(body, jd - delay)
    return norm360(math.degrees(math.atan2(y, x)) + nutation(jd))


def delta_t(jd: float) -> float:
    """TT - UT in seconds.

    The polynomials of F. Espenak and J. Meeus up to 2005, measured values up to 2025. After that the last
    value stays, as in JPL Horizons, because the rotation of the Earth cannot be predicted: by 2100 the
    clock time of an event can be a minute or two off, by 2200 several minutes.
    """
    y = 2000 + (jd - _J2000) / 365.25
    if y >= 2005:
        for (y0, v0), (y1, v1) in zip(_DELTA_T, _DELTA_T[1:], strict=False):
            if y < y1:
                return v0 + (v1 - v0) * (y - y0) / (y1 - y0)
        return _DELTA_T[-1][1]
    origin, coefficients = next((o, c) for start, o, c in _DELTA_T_POLYNOMIALS if y >= start)
    total = 0.0
    for c in reversed(coefficients):
        total = total * (y - origin) + c
    return total


#: Measured TT - UT1 in seconds (IERS).
_DELTA_T = ((2005, 64.69), (2010, 66.07), (2015, 67.64), (2020, 69.36), (2025, 69.14))
#: From this year on: origin, then coefficients by power (https://eclipse.gsfc.nasa.gov/SEhelp/deltatpoly2004.html).
_DELTA_T_POLYNOMIALS: tuple[tuple[float, float, tuple[float, ...]], ...] = (
    (1986, 2000, (63.86, 0.3345, -0.060374, 0.0017275, 0.000651814, 0.00002373599)),
    (1961, 1975, (45.45, 1.067, -1 / 260, -1 / 718)),
    (1941, 1950, (29.07, 0.407, -1 / 233, 1 / 2547)),
    (1920, 1920, (21.20, 0.84493, -0.076100, 0.0020936)),
    (1900, 1900, (-2.79, 1.494119, -0.0598939, 0.0061966, -0.000197)),
    (1860, 1860, (7.62, 0.5737, -0.251754, 0.01680668, -0.0004473624, 1 / 233174)),
    (
        1800,
        1800,
        (13.72, -0.332447, 0.0068612, 0.0041116, -0.00037436, 0.0000121272, -0.0000001699, 0.000000000875),
    ),
    (1700, 1700, (8.83, 0.1603, -0.0059285, 0.00013336, -1 / 1174000)),
    (-math.inf, 1600, (120, -0.9808, -0.01532, 1 / 7129)),
)


def ut_to_tt(jd: float) -> float:
    return jd + delta_t(jd) / 86400


def tt_to_ut(jd: float) -> float:
    return jd - delta_t(jd) / 86400
