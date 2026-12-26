"""Geocentric ephemeris, sidereal time, ayanamsha and chart angles.

The built-in backend is a zero-dependency implementation of Paul Schlyter's
algorithms plus the standard perturbation terms: ~1-2 arcminutes for the Sun,
Moon and classical planets — far finer than the coarsest bucket the engine
reports (a 13°20' nakshatra). It is the only backend; no third-party
ephemeris is ever imported.

Time arguments are Julian days (UT). ``d`` in the private helpers is days
since 2000 Jan 0.0 (JD 2451543.5), Schlyter's epoch.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

from .angles import atan2d, cosd, norm180, norm360, sind, tand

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


def _planet_geo_lon(body: str, d: float, sun: dict[str, float]) -> float:
    N, i, w, a, e, M = _elements(body, d)
    xh, yh, _ = _orbit_xyz(N, i, w, a, e, norm360(M))
    lon = norm360(atan2d(yh + sun["ys"], xh + sun["xs"]))
    # Schlyter's perturbation terms for the gas giants
    Mj = norm360(19.8950 + 0.0830853001 * d)
    Msa = norm360(316.9670 + 0.0334442282 * d)
    Mu = norm360(142.5905 + 0.011725806 * d)
    pert = 0.0
    if body == "Jupiter":
        pert = (
            -0.332 * sind(2 * Mj - 5 * Msa - 67.6)
            - 0.056 * sind(2 * Mj - 2 * Msa + 21)
            + 0.042 * sind(3 * Mj - 5 * Msa + 21)
            - 0.036 * sind(Mj - 2 * Msa)
            + 0.022 * cosd(Mj - Msa)
            + 0.023 * sind(2 * Mj - 3 * Msa + 52)
            - 0.016 * sind(Mj - 5 * Msa - 69)
        )
    elif body == "Saturn":
        pert = (
            +0.812 * sind(2 * Mj - 5 * Msa - 67.6)
            - 0.229 * cosd(2 * Mj - 4 * Msa - 2)
            + 0.119 * sind(Mj - 2 * Msa - 3)
            + 0.046 * sind(2 * Mj - 6 * Msa - 69)
            + 0.014 * sind(Mj - 3 * Msa + 32)
        )
    elif body == "Uranus":
        pert = +0.040 * sind(Msa - 2 * Mu + 6) + 0.035 * sind(Msa - 3 * Mu + 33) - 0.015 * sind(Mj - Mu + 20)
    return norm360(lon + pert)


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
    """Chiron via a Keplerian orbit: ~3° accuracy, sign-level reliable.

    Elements calibrated to the JPL J2000 position (~267°, Sagittarius);
    perihelion ~mid-1994.
    """
    M = norm360(39.2 + 0.01955178 * d)  # mean anomaly; 39.2° at J2000
    xh, yh, _ = _orbit_xyz(208.70, 6.93, 339.62, 13.648, 0.3786, M)  # N, i, w, a(AU), e
    return norm360(atan2d(yh + sun["ys"], xh + sun["xs"]))


def _pluto_geo_lon(d: float) -> float:
    """Schlyter's series, valid roughly 1800–2050."""
    S = 50.03 + 0.033459652 * d
    P = 238.95 + 0.003968789 * d
    lon = (
        238.9508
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
    return norm360(lon)


def tropical_longitudes(jd: float) -> Longitudes:
    """Tropical geocentric longitudes from the built-in ephemeris.

    Keys, in order: Sun, Moon, Mercury … Neptune, Pluto, North Node,
    South Node, Chiron.
    """
    d = jd - _SCHLYTER_EPOCH
    sun = _sun(d)
    out = {"Sun": sun["lon"], "Moon": _moon_geo_lon(d, sun)}
    for p in ["Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]:
        out[p] = _planet_geo_lon(p, d, sun)
    out["Pluto"] = _pluto_geo_lon(d)
    node = _node_lon(d)
    out["North Node"] = node
    out["South Node"] = norm360(node + 180)
    out["Chiron"] = _chiron_geo_lon(d, sun)
    return out


def body_longitudes(jd: float) -> tuple[Longitudes, dict[str, float], str]:
    """``(longitudes, daily speeds, backend name)`` from the built-in ephemeris.

    Speeds are a one-day finite difference; negative means retrograde.
    """
    lons = tropical_longitudes(jd)
    lons2 = tropical_longitudes(jd + 1.0)
    speed = {b: norm180(lons2[b] - lons[b]) for b in lons}
    return lons, speed, "builtin"


def best_longitudes(jd: float) -> Longitudes:
    """Longitudes only (used by root finders)."""
    return tropical_longitudes(jd)


def ayanamsha_lahiri(jd: float) -> float:
    """Lahiri (Chitrapaksha) ayanamsha in degrees; ~1-2 arcmin built-in."""
    # linear fit: 23.853° at J2000, precessing 50.2388"/yr
    t = (jd - _J2000) / 365.25
    return 23.85304 + t * (50.2388 / 3600.0)


def gmst_deg(jd: float) -> float:
    """Greenwich mean sidereal time in degrees."""
    T = (jd - _J2000) / 36525.0
    g = 280.46061837 + 360.98564736629 * (jd - _J2000) + 0.000387933 * T * T - (T * T * T) / 38710000.0
    return norm360(g)


def ascendant_mc(jd: float, lat: float, lng: float, ayan: float = 0.0) -> tuple[float, float]:
    """``(ascendant, midheaven)`` longitudes; sidereal when ``ayan`` is given."""
    eps = obliquity(jd - _SCHLYTER_EPOCH)
    ramc = norm360(gmst_deg(jd) + lng)  # right ascension of the MC
    mc = norm360(atan2d(sind(ramc), cosd(ramc) * cosd(eps)))
    asc = norm360(atan2d(cosd(ramc), -(sind(ramc) * cosd(eps) + tand(lat) * sind(eps))))
    # the ascendant is the eastern intersection (≈ RAMC + 90°)
    if not (norm360(asc - ramc) < 180):
        asc = norm360(asc + 180)
    return norm360(asc - ayan), norm360(mc - ayan)
