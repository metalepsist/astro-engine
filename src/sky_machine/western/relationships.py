"""Relationship astrology: synastry, compatibility scoring and the composite chart."""

from __future__ import annotations

from typing import Any

from ..angles import midpoint_lon, norm180
from ..ephemeris import ascendant_mc, body_longitudes
from ..planets import ALL_BODIES, SEVEN_PLANETS, dignity_western
from ..zodiac import SIGNS, sign_of, whole_sign_house
from .chart import compute_aspects, whole_sign_houses
from .data import ASPECTS, SIGN_DATA

_PERSONAL = {"Sun", "Moon", "Venus", "Mars"}


def synastry(jdA: float, jdB: float) -> dict[str, Any]:
    """Aspects from A's planets to B's (major = touches Sun/Moon/Venus/Mars)."""
    lonsA, _, _ = body_longitudes(jdA)
    lonsB, _, _ = body_longitudes(jdB)
    pts = SEVEN_PLANETS + ["North Node"]
    inter: list[dict[str, Any]] = []
    for a in pts:
        for b in pts:
            sep = abs(norm180(lonsA[a] - lonsB[b]))
            for asp, (ang, orb, desc) in ASPECTS.items():
                if abs(sep - ang) <= orb:
                    inter.append(
                        {
                            "personA_planet": a,
                            "personB_planet": b,
                            "aspect": asp,
                            "orb": round(abs(sep - ang), 2),
                            "weight": "major" if {a, b} & _PERSONAL else "minor",
                            "meaning": desc,
                        }
                    )
    inter.sort(key=lambda x: (0 if x["weight"] == "major" else 1, x["orb"]))
    # coarse harmony score over the top 25: trine/sextile +2, conjunction +1, square/opposition −1
    score = 0
    for it in inter[:25]:
        if it["aspect"] in ("trine", "sextile"):
            score += 2
        elif it["aspect"] == "conjunction":
            score += 1
        elif it["aspect"] in ("square", "opposition"):
            score -= 1
    return {
        "inter_aspects": inter[:25],
        "harmony_index": score,
        "note": (
            "Harmony index is a coarse heuristic, not a verdict; read the actual aspects — "
            "Sun/Moon/Venus/Mars contacts matter most."
        ),
    }


def compatibility_score(jdA: float, jdB: float) -> dict[str, Any]:
    """0-100 overall score with romantic/emotional/intellectual/physical/spiritual subscores."""
    lonsA, _, _ = body_longitudes(jdA)
    lonsB, _, _ = body_longitudes(jdB)

    def score_pair(pA: str, pB: str, weight: float = 1.0) -> tuple[float, str]:
        """Weighted score of the first aspect within orb between A's ``pA`` and B's ``pB``."""
        sep = abs(norm180(lonsA[pA] - lonsB[pB]))
        for asp, (ang, max_orb, _) in ASPECTS.items():
            d = abs(sep - ang)
            if d <= max_orb:
                quality = 1.0 if asp in ("conjunction", "trine", "sextile") else -0.7
                if asp == "conjunction" and pA in ("Mars", "Saturn") and pB in ("Mars", "Saturn"):
                    quality = -0.3
                return quality * weight * (1 - d / max_orb), asp
        return 0, "none"

    romantic = score_pair("Venus", "Mars", 2.0)[0]
    romantic += score_pair("Venus", "Venus", 1.0)[0]
    romantic += score_pair("Mars", "Venus", 1.5)[0] if score_pair("Venus", "Mars", 0)[1] == "none" else 0

    emotional = score_pair("Moon", "Moon", 2.0)[0]
    emotional += score_pair("Moon", "Venus", 1.5)[0]
    emotional += score_pair("Sun", "Moon", 1.5)[0]
    emotional += score_pair("Moon", "Sun", 1.5)[0]

    intellectual = score_pair("Mercury", "Mercury", 2.0)[0]
    intellectual += score_pair("Mercury", "Sun", 1.0)[0]
    intellectual += score_pair("Mercury", "Jupiter", 1.0)[0]

    physical = score_pair("Mars", "Mars", 1.5)[0]
    physical += score_pair("Sun", "Sun", 1.0)[0]
    physical += score_pair("Venus", "Mars", 1.5)[0]

    spiritual = score_pair("North Node", "North Node", 1.0)[0]
    spiritual += score_pair("North Node", "Sun", 1.0)[0]
    spiritual += score_pair("North Node", "Moon", 1.0)[0]
    spiritual += score_pair("Neptune", "Venus", 0.5)[0]

    def normalize(raw: float, max_possible: float) -> int:
        return max(0, min(100, round(50 + (raw / max_possible) * 50)))

    sub = {
        "romantic": normalize(romantic, 5.0),
        "emotional": normalize(emotional, 7.0),
        "intellectual": normalize(intellectual, 4.0),
        "physical": normalize(physical, 4.0),
        "spiritual": normalize(spiritual, 3.5),
    }
    overall = round(sum(sub.values()) / len(sub))
    if overall >= 80:
        desc = "Exceptional"
    elif overall >= 65:
        desc = "Strong"
    elif overall >= 50:
        desc = "Moderate"
    elif overall >= 35:
        desc = "Challenging"
    else:
        desc = "Difficult"

    personal = ["Sun", "Moon", "Venus", "Mars"]
    elemA = [SIGN_DATA[sign_of(lonsA[p])[0]]["element"] for p in personal]
    elemB = [SIGN_DATA[sign_of(lonsB[p])[0]]["element"] for p in personal]
    return {
        "overall_score": overall,
        "description": desc,
        "breakdown": sub,
        "element_harmony": {
            "shared_elements": len(set(elemA) & set(elemB)),
            "personA": elemA,
            "personB": elemB,
        },
        "key_contacts": [
            {
                "pair": "Sun-Moon",
                "aspect": score_pair("Sun", "Moon")[1],
                "note": "Core identity meets emotional needs",
            },
            {
                "pair": "Venus-Mars",
                "aspect": score_pair("Venus", "Mars")[1],
                "note": "Love language meets desire style",
            },
            {
                "pair": "Moon-Moon",
                "aspect": score_pair("Moon", "Moon")[1],
                "note": "Emotional compatibility at the gut level",
            },
        ],
        "note": (
            "Score is a heuristic from planetary geometry, not a verdict. Two 'difficult' charts "
            "can build something extraordinary; two 'exceptional' charts still need work."
        ),
    }


def composite_chart(
    jdA: float, jdB: float, latA: float, lngA: float, latB: float, lngB: float
) -> dict[str, Any]:
    """Midpoint composite: every planet and angle at the midpoint of the two charts."""
    lonsA, speedA, _ = body_longitudes(jdA)
    lonsB, speedB, _ = body_longitudes(jdB)
    ascA, mcA = ascendant_mc(jdA, latA, lngA)
    ascB, mcB = ascendant_mc(jdB, latB, lngB)
    comp_asc = midpoint_lon(ascA, ascB)
    comp_mc = midpoint_lon(mcA, mcB)
    planets: dict[str, dict[str, Any]] = {}
    for nm in ALL_BODIES:
        if nm in lonsA and nm in lonsB:
            mid = midpoint_lon(lonsA[nm], lonsB[nm])
            sign, _, deg = sign_of(mid)
            planets[nm] = {
                "longitude": round(mid, 3),
                "sign": sign,
                "degree_in_sign": round(deg, 2),
                "house": whole_sign_house(mid, comp_asc),
                "retrograde": speedA.get(nm, 0) < 0 or speedB.get(nm, 0) < 0,
                "dignity": dignity_western(nm, sign),
            }
    asc_sign, _, asc_deg = sign_of(comp_asc)
    mc_sign, _, mc_deg = sign_of(comp_mc)
    asc_idx = int(comp_asc // 30)
    return {
        "system": "Composite Chart (midpoint method)",
        "note": (
            "The composite chart represents the relationship itself as a third entity. Each "
            "planet is the midpoint of its positions in both natal charts."
        ),
        "ascendant": {"sign": asc_sign, "degree": round(asc_deg, 2)},
        "midheaven": {"sign": mc_sign, "degree": round(mc_deg, 2)},
        "chart_ruler": SIGN_DATA[asc_sign]["ruler"],
        "descendant": {"sign": SIGNS[(asc_idx + 6) % 12], "degree": round(asc_deg, 2)},
        "imum_coeli": {
            "sign": SIGNS[(int(comp_mc // 30) + 6) % 12],
            "degree": round(mc_deg, 2),
        },
        "planets": planets,
        "houses": whole_sign_houses(comp_asc),
        "aspects": compute_aspects({nm: p["longitude"] for nm, p in planets.items()})[:20],
    }
