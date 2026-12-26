"""Vedic doshas (Mangal, Kaalsarpa) and Namakaran name syllables."""

from __future__ import annotations

from typing import Any

from ..angles import norm360
from ..ephemeris import ascendant_mc, ayanamsha_lahiri, body_longitudes
from ..planets import SEVEN_PLANETS
from ..zodiac import SIGNS
from .data import NAK_ARC, NAKSHATRA_SYLLABLES, NAKSHATRAS, PADA_ARC

_MANGAL_HOUSES = (1, 2, 4, 7, 8, 12)


def mangal_dosha(jd: float, lat: float, lng: float, time_known: bool = True) -> dict[str, Any]:
    """Kuja (Mars) dosha: sidereal Mars in house 1, 2, 4, 7, 8 or 12 from the lagna.

    Without a birth time the sidereal Sun stands in for the lagna.
    """
    lons, _, _ = body_longitudes(jd)
    ayan = ayanamsha_lahiri(jd)
    mars_sid = norm360(lons["Mars"] - ayan)
    if time_known:
        asc_lon, _ = ascendant_mc(jd, lat, lng, ayan)
    else:
        asc_lon = norm360(lons["Sun"] - ayan)
    mars_idx = int(mars_sid // 30)
    mars_house = ((mars_idx - int(asc_lon // 30)) % 12) + 1
    has_dosha = mars_house in _MANGAL_HOUSES
    mars_sign = SIGNS[mars_idx]
    cancellations = []
    if mars_sign in ("Aries", "Scorpio"):
        cancellations.append("Mars in own sign (Aries/Scorpio)")
    if mars_sign == "Capricorn":
        cancellations.append("Mars in exaltation (Capricorn)")
    if mars_house in (2, 4) and mars_sign in ("Cancer", "Leo"):
        cancellations.append("Mars in Cancer/Leo in 2nd/4th — partial cancellation")
    if mars_house in (1, 7, 8):
        severity = "high"
    else:
        severity = "moderate" if has_dosha else "none"
    return {
        "has_mangal_dosha": has_dosha,
        "mars_house": mars_house,
        "mars_sign": mars_sign,
        "severity": severity,
        "cancellations": cancellations,
        "note": (
            "Mangal Dosha occurs when Mars occupies houses 1, 2, 4, 7, 8, or 12 from the "
            "ascendant. It affects marriage compatibility and can be cancelled by sign "
            "placements."
            if has_dosha
            else "No Mangal Dosha detected."
        ),
    }


def kaalsarpa_dosha(jd: float, lat: float, lng: float, time_known: bool = True) -> dict[str, Any]:
    """Kaalsarpa dosha: all seven planets hemmed on one side of the Rahu-Ketu axis.

    ``direction`` is rightward when they lie between Rahu and Ketu in the order of the signs, leftward
    when they lie between Ketu and Rahu, None without the dosha.
    Sidereal and house-independent, so ``lat``/``lng``/``time_known`` are unused.
    """
    lons, _, _ = body_longitudes(jd)
    ayan = ayanamsha_lahiri(jd)
    rahu_sid = norm360(lons["North Node"] - ayan)
    after_rahu = sum(norm360(lons[b] - ayan - rahu_sid) < 180 for b in SEVEN_PLANETS)
    outside_count = min(after_rahu, len(SEVEN_PLANETS) - after_rahu)
    has_kaalsarpa = outside_count == 0
    partial = outside_count <= 1
    if not partial:
        direction = None
    elif after_rahu > 3:
        direction = "rightward (Anulikta)"
    else:
        direction = "leftward (Viloma)"
    if has_kaalsarpa:
        severity = "full"
        note = (
            "Kaalsarpa Dosha: all planets hemmed between Rahu and Ketu, indicating karmic "
            "intensity and life obstacles."
        )
    elif partial:
        severity = "partial"
        note = "Partial Kaalsarpa — most planets between Rahu and Ketu."
    else:
        severity = "none"
        note = "No Kaalsarpa Dosha detected."
    return {
        "has_kaalsarpa": has_kaalsarpa,
        "partial_kaalsarpa": partial and not has_kaalsarpa,
        "rahu_sign": SIGNS[int(rahu_sid // 30)],
        "direction": direction,
        "severity": severity,
        "note": note,
    }


def namakaran(moon_lon_sidereal: float) -> dict[str, Any]:
    """Classical first syllable for a name from the Moon's nakshatra pada.

    Takes the *sidereal* Moon (tropical − :func:`~sky_machine.ayanamsha_lahiri`).
    """
    nak = NAKSHATRAS[int(moon_lon_sidereal // NAK_ARC) % 27]
    pada = int((moon_lon_sidereal % NAK_ARC) // PADA_ARC) + 1
    name = nak["name"]
    syllables = NAKSHATRA_SYLLABLES.get(name, ["?"])
    chosen = syllables[pada - 1]
    return {
        "nakshatra": name,
        "pada": pada,
        "primary_syllable": chosen,
        "all_pada_syllables": syllables,
        "lord": nak["lord"],
        "interpretation": (
            f"The Moon in {name} pada {pada} (lord {nak['lord']}) "
            f"vibrates to the syllable '{chosen}'. Classical Namakaran: begin "
            "the child's name (or a business/project name) with this sound "
            "for the strongest resonance with the natal lunar mansion."
        ),
    }
