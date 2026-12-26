"""Geocentric ephemeris, sidereal time, ayanamsha and chart angles.

From 1600 to 2200 the Sun, the Moon and the planets come from
:mod:`sky_machine.sky.positions`, the same positions as in the date search.
Outside those years, and for Chiron always, simpler formulas are used: Paul
Schlyter's (https://stjarnhimlen.se/comp/ppcomp.html) with their perturbation
terms, and a fitted orbit for Chiron. ``tests/test_ephemeris.py`` states the
error of each against JPL Horizons. No third-party ephemeris is ever imported.

Time arguments are Julian days (UT). ``d`` in the private helpers is days
since 2000 Jan 0.0 (JD 2451543.5), Schlyter's epoch.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import lru_cache, partial

from .angles import atan2d, cosd, norm180, norm360, sind, tand
from .sky.positions import BODIES as _PRECISE_BODIES
from .sky.positions import FIRST_YEAR, LAST_YEAR, nutation, ut_to_tt
from .sky.positions import longitude as _precise_longitude

Longitudes = dict[str, float]

_SCHLYTER_EPOCH = 2451543.5  # 2000 Jan 0.0
_J2000 = 2451545.0


def julian_day(dt_utc: datetime) -> float:
    """JD (UT) from a naive UTC datetime."""
    y, m = dt_utc.year, dt_utc.month
    d = (
        dt_utc.day
        + dt_utc.hour / 24
        + dt_utc.minute / 1440
        + dt_utc.second / 86400
        + dt_utc.microsecond / 86400e6
    )
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def jd_to_datetime(jd: float) -> datetime:
    """Naive UTC datetime for a Julian day (inverse of :func:`julian_day`)."""
    return datetime(2000, 1, 1) + timedelta(days=jd - 2451544.5)


def obliquity(d: float) -> float:
    """Obliquity of the ecliptic in degrees; ``d`` = days since 2000 Jan 0.0."""
    return 23.4393 - 3.563e-7 * d


def _kepler(M_deg: float, e: float) -> float:
    """Solve Kepler's equation E - e·sin E = M (Newton, in radians); degrees in/out."""
    M = math.radians(norm360(M_deg))
    E = M + e * math.sin(M) * (1 + e * math.cos(M))
    for _ in range(12):
        dE = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= dE
        if abs(dE) < 1e-11:
            break
    return math.degrees(E)


def _orbit_xyz(N: float, i: float, w: float, a: float, e: float, M: float) -> tuple[float, float, float]:
    """Heliocentric ecliptic rectangular coordinates from orbital elements (deg)."""
    E = _kepler(M, e)
    xv = a * (cosd(E) - e)
    yv = a * (math.sqrt(1 - e * e) * sind(E))
    v = atan2d(yv, xv)
    r = math.hypot(xv, yv)
    xh = r * (cosd(N) * cosd(v + w) - sind(N) * sind(v + w) * cosd(i))
    yh = r * (sind(N) * cosd(v + w) + cosd(N) * sind(v + w) * cosd(i))
    zh = r * (sind(v + w) * sind(i))
    return xh, yh, zh


def _sun(d: float) -> dict[str, float]:
    """Sun's longitude plus the values other bodies need (geocentric x/y, M, L)."""
    w = 282.9404 + 4.70935e-5 * d
    e = 0.016709 - 1.151e-9 * d
    M = norm360(356.0470 + 0.9856002585 * d)
    E = _kepler(M, e)
    xv = cosd(E) - e
    yv = math.sqrt(1 - e * e) * sind(E)
    v = atan2d(yv, xv)
    r = math.hypot(xv, yv)
    lon = norm360(v + w)
    return {
        "lon": lon,
        "r": r,
        "xs": r * cosd(lon),
        "ys": r * sind(lon),
        "M": M,
        "L": norm360(w + M),
    }


def _elements(body: str, d: float) -> tuple[float, float, float, float, float, float]:
    """Orbital elements ``(N, i, w, a, e, M)`` of ``body`` at day ``d``."""
    return {
        "Mercury": (
            48.3313 + 3.24587e-5 * d,
            7.0047 + 5.00e-8 * d,
            29.1241 + 1.01444e-5 * d,
            0.387098,
            0.205635 + 5.59e-10 * d,
            168.6562 + 4.0923344368 * d,
        ),
        "Venus": (
            76.6799 + 2.46590e-5 * d,
            3.3946 + 2.75e-8 * d,
            54.8910 + 1.38374e-5 * d,
            0.723330,
            0.006773 - 1.302e-9 * d,
            48.0052 + 1.6021302244 * d,
        ),
        "Mars": (
            49.5574 + 2.11081e-5 * d,
            1.8497 - 1.78e-8 * d,
            286.5016 + 2.92961e-5 * d,
            1.523688,
            0.093405 + 2.516e-9 * d,
            18.6021 + 0.5240207766 * d,
        ),
        "Jupiter": (
            100.4542 + 2.76854e-5 * d,
            1.3030 - 1.557e-7 * d,
            273.8777 + 1.64505e-5 * d,
            5.20256,
            0.048498 + 4.469e-9 * d,
            19.8950 + 0.0830853001 * d,
        ),
        "Saturn": (
            113.6634 + 2.38980e-5 * d,
            2.4886 - 1.081e-7 * d,
            339.3939 + 2.97661e-5 * d,
            9.55475,
            0.055546 - 9.499e-9 * d,
            316.9670 + 0.0334442282 * d,
        ),
        "Uranus": (
            74.0005 + 1.3978e-5 * d,
            0.7733 + 1.9e-8 * d,
            96.6612 + 3.0565e-5 * d,
            19.18171 - 1.55e-8 * d,
            0.047318 + 7.45e-9 * d,
            142.5905 + 0.011725806 * d,
        ),
        "Neptune": (
            131.7806 + 3.0173e-5 * d,
            1.7700 - 2.55e-7 * d,
            272.8461 - 6.027e-6 * d,
            30.05826 + 3.313e-8 * d,
            0.008606 + 2.15e-9 * d,
            260.2471 + 0.005995147 * d,
        ),
    }[body]


def _perturbation(body: str, d: float) -> float:
    """Schlyter's correction (degrees) to the *heliocentric* longitude of a gas giant."""
    Mj = norm360(19.8950 + 0.0830853001 * d)
    Msa = norm360(316.9670 + 0.0334442282 * d)
    Mu = norm360(142.5905 + 0.011725806 * d)
    if body == "Jupiter":
        return (
            -0.332 * sind(2 * Mj - 5 * Msa - 67.6)
            - 0.056 * sind(2 * Mj - 2 * Msa + 21)
            + 0.042 * sind(3 * Mj - 5 * Msa + 21)
            - 0.036 * sind(Mj - 2 * Msa)
            + 0.022 * cosd(Mj - Msa)
            + 0.023 * sind(2 * Mj - 3 * Msa + 52)
            - 0.016 * sind(Mj - 5 * Msa - 69)
        )
    if body == "Saturn":
        return (
            +0.812 * sind(2 * Mj - 5 * Msa - 67.6)
            - 0.229 * cosd(2 * Mj - 4 * Msa - 2)
            + 0.119 * sind(Mj - 2 * Msa - 3)
            + 0.046 * sind(2 * Mj - 6 * Msa - 69)
            + 0.014 * sind(Mj - 3 * Msa + 32)
        )
    if body == "Uranus":
        return +0.040 * sind(Msa - 2 * Mu + 6) + 0.035 * sind(Msa - 3 * Mu + 33) - 0.015 * sind(Mj - Mu + 20)
    return 0.0


def _planet_geo_lon(body: str, d: float, sun: dict[str, float]) -> float:
    N, i, w, a, e, M = _elements(body, d)
    xh, yh, _ = _orbit_xyz(N, i, w, a, e, norm360(M))
    pert = _perturbation(body, d)
    if pert:  # turn the heliocentric position before moving the origin to the Earth
        xh, yh = xh * cosd(pert) - yh * sind(pert), xh * sind(pert) + yh * cosd(pert)
    return norm360(atan2d(yh + sun["ys"], xh + sun["xs"]))


def _moon_geo_lon(d: float, sun: dict[str, float]) -> float:
    N = 125.1228 - 0.0529538083 * d
    w = 318.0634 + 0.1643573223 * d
    M = norm360(115.3654 + 13.0649929509 * d)
    xh, yh, _ = _orbit_xyz(N, 5.1454, w, 60.2666, 0.054900, M)
    lon = norm360(atan2d(yh, xh))
    # perturbation arguments
    Lm = norm360(N + w + M)
    Ms = sun["M"]
    Mm = M
    D = norm360(Lm - sun["L"])
    F = norm360(Lm - N)
    dlon = (
        -1.274 * sind(Mm - 2 * D)
        + 0.658 * sind(2 * D)
        - 0.186 * sind(Ms)
        - 0.059 * sind(2 * Mm - 2 * D)
        - 0.057 * sind(Mm - 2 * D + Ms)
        + 0.053 * sind(Mm + 2 * D)
        + 0.046 * sind(2 * D - Ms)
        + 0.041 * sind(Mm - Ms)
        - 0.035 * sind(D)
        - 0.031 * sind(Mm + Ms)
        - 0.015 * sind(2 * F - 2 * D)
        + 0.011 * sind(Mm - 4 * D)
    )
    return norm360(lon + dlon)


def _node_lon(d: float) -> float:
    """Mean ascending lunar node (Rahu)."""
    return norm360(125.1228 - 0.0529538083 * d)


def _chiron_geo_lon(d: float, sun: dict[str, float]) -> float:
    """Chiron on a Keplerian orbit with linear drift, fitted to JPL Horizons over 1900-2100.

    Within 0.8° there. Saturn bends the orbit, so the fit fails outside: up to 20° off by 1800.
    """
    T = d / 36525
    xh, yh, _ = _orbit_xyz(
        210.098 - 9.660463 * T,
        7.390925,
        338.5326 + 11.64026 * T,
        13.66218,
        0.3805438 + 0.0006910057 * T,
        27.67501 + 0.01953078 * d,
    )
    return norm360(atan2d(yh + sun["ys"], xh + sun["xs"]))


#: Schlyter's Pluto drifts from JPL's before 1880: degrees to add at 1700, 1715, … 1880.
_PLUTO_EARLY = (-0.75, -0.9, -1.23, -1.14, -1.02, -0.73, -0.66, -0.52, -0.45, -0.43, -0.34, -0.29, 0.0)


def _pluto_early(d: float) -> float:
    step = (2000 + d / 365.25 - 1700) / 15
    if step >= len(_PLUTO_EARLY) - 1:
        return 0.0
    i = max(0, int(step))
    share = max(0.0, step - i)
    return _PLUTO_EARLY[i] * (1 - share) + _PLUTO_EARLY[i + 1] * share


def _pluto_geo_lon(d: float, sun: dict[str, float]) -> float:
    """Schlyter's series for the heliocentric position, seen from the Earth (1700-2100)."""
    S = 50.03 + 0.033459652 * d
    P = 238.95 + 0.003968789 * d
    lon = (
        _pluto_early(d)
        + 238.9508
        + 0.00400703 * d
        - 19.799 * sind(P)
        + 19.848 * cosd(P)
        + 0.897 * sind(2 * P)
        - 4.956 * cosd(2 * P)
        + 0.610 * sind(3 * P)
        + 1.211 * cosd(3 * P)
        - 0.341 * sind(4 * P)
        - 0.190 * cosd(4 * P)
        + 0.128 * sind(5 * P)
        - 0.034 * cosd(5 * P)
        - 0.038 * sind(6 * P)
        + 0.031 * cosd(6 * P)
        + 0.020 * sind(S - P)
        - 0.010 * cosd(S - P)
    )
    lat = (
        -3.9082
        - 5.453 * sind(P)
        - 14.975 * cosd(P)
        + 3.527 * sind(2 * P)
        + 1.673 * cosd(2 * P)
        - 1.051 * sind(3 * P)
        + 0.328 * cosd(3 * P)
        + 0.179 * sind(4 * P)
        - 0.292 * cosd(4 * P)
        + 0.019 * sind(5 * P)
        + 0.100 * cosd(5 * P)
        - 0.031 * sind(6 * P)
        - 0.026 * cosd(6 * P)
        + 0.011 * cosd(S - P)
    )
    r = (
        40.72
        + 6.68 * sind(P)
        + 6.90 * cosd(P)
        - 1.18 * sind(2 * P)
        - 0.03 * cosd(2 * P)
        + 0.15 * sind(3 * P)
        - 0.14 * cosd(3 * P)
    )
    flat = r * cosd(lat)
    return norm360(atan2d(flat * sind(lon) + sun["ys"], flat * cosd(lon) + sun["xs"]))


_BODIES: dict[str, Callable[[float, dict[str, float]], float]] = {
    "Sun": lambda d, sun: sun["lon"],
    "Moon": _moon_geo_lon,
    **{
        p: partial(_planet_geo_lon, p)
        for p in ("Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
    },
    "Pluto": _pluto_geo_lon,
    "North Node": lambda d, sun: _node_lon(d),
    "South Node": lambda d, sun: norm360(_node_lon(d) + 180),
    "Chiron": _chiron_geo_lon,
}


#: Moments (UT) for which :mod:`sky_machine.sky.positions` has been measured.
_PRECISE_FROM, _PRECISE_TO = julian_day(datetime(FIRST_YEAR, 1, 1)), julian_day(datetime(LAST_YEAR + 1, 1, 1))
#: Half the days over which speeds are measured, as in the search for stations.
_SPEED_DAYS = 0.05


def is_precise(jd: float) -> bool:
    """Whether the Sun, the Moon and the planets at ``jd`` come from :mod:`sky_machine.sky.positions`."""
    return _PRECISE_FROM <= jd < _PRECISE_TO


def equinox_shift(jd: float) -> float:
    """Nutation in longitude in degrees, or 0 where the simpler formulas are used.

    Precise positions count from the true equinox. Whatever is counted from the mean equinox needs this
    added to match them: the nodes, the ayanamsha and sidereal time.
    """
    return nutation(ut_to_tt(jd)) if is_precise(jd) else 0.0


def _longitude(body: str, jd: float, precise: bool) -> float:
    if precise and body in _PRECISE_BODIES:
        return _precise_longitude(body, ut_to_tt(jd))
    d = jd - _SCHLYTER_EPOCH
    lon = _BODIES[body](d, _sun(d))
    if precise and body in ("North Node", "South Node"):
        lon = norm360(lon + nutation(ut_to_tt(jd)))
    return lon


def body_longitude(body: str, jd: float) -> float:
    """Tropical geocentric longitude of one body (for root finders)."""
    return _longitude(body, jd, is_precise(jd))


@lru_cache(maxsize=256)
def _table(jd: float, precise: bool) -> tuple[float, ...]:
    return tuple(_longitude(body, jd, precise) for body in _BODIES)


def tropical_longitudes(jd: float) -> Longitudes:
    """Tropical geocentric longitudes from the built-in ephemeris.

    Keys, in order: Sun, Moon, Mercury … Neptune, Pluto, North Node,
    South Node, Chiron.
    """
    return dict(zip(_BODIES, _table(jd, is_precise(jd)), strict=True))


def body_longitudes(jd: float) -> tuple[Longitudes, dict[str, float], str]:
    """``(longitudes, daily speeds, backend name)`` from the built-in ephemeris.

    A negative speed means retrograde. With precise positions the speed is that of the moment itself, so a
    planet turns when the ``retrogrades`` mode says so; otherwise it is the change over the next day.
    """
    precise = is_precise(jd)
    lons = tropical_longitudes(jd)
    before, after = (jd - _SPEED_DAYS, jd + _SPEED_DAYS) if precise else (jd, jd + 1)
    first, last = _table(before, precise), _table(after, precise)
    speed = {b: norm180(y - x) / (after - before) for b, x, y in zip(_BODIES, first, last, strict=True)}
    return lons, speed, "builtin"


def best_longitudes(jd: float) -> Longitudes:
    """Longitudes only (kept for callers of the earlier name)."""
    return tropical_longitudes(jd)


def ayanamsha_lahiri(jd: float) -> float:
    """Lahiri (Chitrapaksha) ayanamsha in degrees.

    It was set at 23°15'00.658" for 21 March 1956, nutation of 16.8" included, and grows by the general
    precession (IAU 1976). Counted from the true equinox, like the longitudes it is subtracted from.
    """
    if is_precise(jd):
        T = (jd - _J2000) / 36525
        return 23.857052 + (5029.0966 + 1.11113 * T) * T / 3600 + equinox_shift(jd)
    # linear fit: 23.853° at J2000, precessing 50.2388"/yr
    t = (jd - _J2000) / 365.25
    return 23.85304 + t * (50.2388 / 3600.0)


def gmst_deg(jd: float) -> float:
    """Greenwich mean sidereal time in degrees."""
    T = (jd - _J2000) / 36525.0
    g = 280.46061837 + 360.98564736629 * (jd - _J2000) + 0.000387933 * T * T - (T * T * T) / 38710000.0
    return norm360(g)


def sidereal_time(jd: float) -> float:
    """Greenwich sidereal time in degrees, from the equinox that the longitudes of :mod:`ephemeris` use."""
    return norm360(gmst_deg(jd) + equinox_shift(jd) * cosd(obliquity(jd - _SCHLYTER_EPOCH)))


def ascendant_mc(jd: float, lat: float, lng: float, ayan: float = 0.0) -> tuple[float, float]:
    """``(ascendant, midheaven)`` longitudes; sidereal when ``ayan`` is given."""
    eps = obliquity(jd - _SCHLYTER_EPOCH)
    ramc = norm360(sidereal_time(jd) + lng)  # right ascension of the MC
    mc = norm360(atan2d(sind(ramc), cosd(ramc) * cosd(eps)))
    asc = norm360(atan2d(cosd(ramc), -(sind(ramc) * cosd(eps) + tand(lat) * sind(eps))))
    # the ascendant is the eastern intersection (≈ RAMC + 90°)
    if not (norm360(asc - ramc) < 180):
        asc = norm360(asc + 180)
    return norm360(asc - ayan), norm360(mc - ayan)


def is_day_chart(sun_lon: float, asc_lon: float) -> bool:
    """Whether the Sun is above the horizon: it has risen when it stands behind the ascendant."""
    return norm360(asc_lon - sun_lon) < 180
