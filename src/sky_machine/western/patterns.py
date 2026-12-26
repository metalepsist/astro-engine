"""Aspect-pattern detection (Grand Trine, T-Square, Yod, Kite, Stellium, …)."""

from __future__ import annotations

from typing import Any

from ..angles import norm360
from ..planets import TEN_PLANETS
from ..zodiac import SIGNS, sign_of
from .chart import compute_aspects
from .data import SIGN_DATA


def _only_or_mixed(values: set[str]) -> str:
    return next(iter(values)) if len(values) == 1 else "mixed"


def detect_aspect_patterns(lons: dict[str, float], ayan: float = 0.0) -> list[dict[str, Any]]:
    """Multi-planet configurations among the ten planets, tightest first.

    Detects Kite, Grand Trine, Grand Cross, T-Square, Yod, Stellium and
    Mystic Rectangle. ``tightness`` (0-100) scores the average orb. A Grand
    Trine that is the base of a Kite, and a T-Square inside a Grand Cross,
    are reported only as the larger pattern.
    """
    bodies = TEN_PLANETS
    L = {b: norm360(lons[b] - ayan) for b in bodies if b in lons}
    aspects_list = compute_aspects(lons, ayan, bodies)
    patterns: list[dict[str, Any]] = []

    def has_aspect(a: str, b: str, asp_type: str | None = None) -> dict[str, Any] | None:
        for asp in aspects_list:
            if (asp["a"] == a and asp["b"] == b) or (asp["a"] == b and asp["b"] == a):
                if asp_type is None or asp["aspect"] == asp_type:
                    return asp
        return None

    def tightness(avg_orb: float, max_orb: float = 8.0) -> int:
        return max(0, min(100, round(100 * (1 - avg_orb / max_orb))))

    signs_of = {b: sign_of(L[b])[0] for b in L}
    elements_of = {b: SIGN_DATA.get(signs_of.get(b, ""), {}).get("element", "") for b in L}
    modalities_of = {b: SIGN_DATA.get(signs_of.get(b, ""), {}).get("modality", "") for b in L}

    found_trines: list[dict[str, Any]] = []
    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            for k in range(j + 1, len(bodies)):
                a, b, c = bodies[i], bodies[j], bodies[k]
                ab = has_aspect(a, b, "trine")
                bc = has_aspect(b, c, "trine")
                ac = has_aspect(a, c, "trine")
                if ab and bc and ac:
                    elems = {elements_of.get(p, "") for p in [a, b, c]}
                    is_dissociate = len(elems) > 1
                    avg = (ab["orb"] + bc["orb"] + ac["orb"]) / 3
                    found_trines.append(
                        {
                            "planets": [a, b, c],
                            "avg_orb": avg,
                            "element": _only_or_mixed(elems),
                            "dissociate": is_dissociate,
                        }
                    )

    for tr in found_trines:
        a, b, c = tr["planets"]
        for d in bodies:
            if d in (a, b, c):
                continue
            # the apex opposes one trine corner and sextiles the other two
            opp_to, opp = next(
                ((p, asp) for p in (a, b, c) if (asp := has_aspect(d, p, "opposition"))), (None, None)
            )
            if opp_to and opp:
                others = [x for x in (a, b, c) if x != opp_to]
                sext1 = has_aspect(d, others[0], "sextile")
                sext2 = has_aspect(d, others[1], "sextile")
                if sext1 and sext2:
                    avg = (tr["avg_orb"] + opp["orb"] + sext1["orb"] + sext2["orb"]) / 4
                    patterns.append(
                        {
                            "kind": "KITE",
                            "name": "Kite",
                            "planets": [a, b, c, d],
                            "apex": d,
                            "base_trine": [a, b, c],
                            "tightness": tightness(avg, 6),
                            "interpretation": (
                                f"Kite pattern with apex {d}: the Grand Trine talent finds directed "
                                f"expression through {d}'s focus."
                            ),
                        }
                    )
                    break

    grand_trine_planets = set()
    for p in patterns:
        if p["kind"] == "KITE":
            grand_trine_planets.update(p.get("base_trine", []))
    for tr in found_trines:
        tp = set(tr["planets"])
        if tp & grand_trine_planets == tp:
            continue
        avg = tr["avg_orb"]
        patterns.append(
            {
                "kind": "GRAND_TRINE",
                "name": "Grand Trine",
                "planets": tr["planets"],
                "element": tr["element"],
                "dissociate": tr["dissociate"],
                "tightness": tightness(avg),
                "interpretation": (
                    f"Grand Trine in {tr['element']}: natural talent and ease among "
                    f"{', '.join(tr['planets'])}, but may lack motivation."
                ),
            }
        )

    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            opp = has_aspect(bodies[i], bodies[j], "opposition")
            if not opp:
                continue
            for k in range(len(bodies)):
                if k in (i, j):
                    continue
                sq1 = has_aspect(bodies[k], bodies[i], "square")
                sq2 = has_aspect(bodies[k], bodies[j], "square")
                if sq1 and sq2:
                    mods = {
                        modalities_of.get(bodies[k], ""),
                        modalities_of.get(bodies[i], ""),
                        modalities_of.get(bodies[j], ""),
                    }
                    avg = (opp["orb"] + sq1["orb"] + sq2["orb"]) / 3
                    for extra in bodies:
                        if extra in (bodies[i], bodies[j], bodies[k]):
                            continue
                        ex_sq1 = has_aspect(extra, bodies[i], "square")
                        ex_sq2 = has_aspect(extra, bodies[j], "square")
                        if ex_sq1 and ex_sq2:
                            avg2 = (opp["orb"] + sq1["orb"] + sq2["orb"] + ex_sq1["orb"] + ex_sq2["orb"]) / 5
                            patterns.append(
                                {
                                    "kind": "GRAND_CROSS",
                                    "name": "Grand Cross",
                                    "planets": [bodies[i], bodies[j], bodies[k], extra],
                                    "modality": _only_or_mixed(mods),
                                    "tightness": tightness(avg2, 7),
                                    "interpretation": (
                                        "Grand Cross: intense tension demanding constant action and "
                                        "integration among "
                                        f"{', '.join([bodies[i], bodies[j], bodies[k], extra])}."
                                    ),
                                }
                            )
                            break
                    patterns.append(
                        {
                            "kind": "T_SQUARE",
                            "name": "T-Square",
                            "planets": [bodies[i], bodies[j], bodies[k]],
                            "apex": bodies[k],
                            "modality": _only_or_mixed(mods),
                            "dissociate": False,
                            "tightness": tightness(avg, 7),
                            "interpretation": (
                                f"T-Square focused on {bodies[k]} in {signs_of.get(bodies[k], '')}, tension "
                                f"between {bodies[i]} and {bodies[j]} demands resolution at the apex."
                            ),
                        }
                    )

    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            q1 = has_aspect(bodies[i], bodies[j], "quincunx")
            if not q1:
                continue
            for k in range(len(bodies)):
                if k in (i, j):
                    continue
                q2 = has_aspect(bodies[k], bodies[i], "quincunx")
                sext = has_aspect(bodies[k], bodies[j], "sextile")
                if q2 and sext:
                    avg = (q1["orb"] + q2["orb"] + sext["orb"]) / 3
                    patterns.append(
                        {
                            "kind": "YOD",
                            "name": "Yod (Finger of Fate)",
                            "planets": [bodies[i], bodies[j], bodies[k]],
                            "apex": bodies[i],
                            "tightness": tightness(avg, 4),
                            "interpretation": (
                                f"Yod with apex {bodies[i]} in {signs_of.get(bodies[i], '')}: a fated sense "
                                f"of purpose that requires constant adjustment between {bodies[j]} and "
                                f"{bodies[k]}."
                            ),
                        }
                    )
                    break

    for s_idx in range(12):
        sign_start = s_idx * 30
        sign_end = sign_start + 30
        in_sign = [b for b in bodies if b in L and sign_start <= L[b] < sign_end]
        if len(in_sign) >= 3:
            orbs = [L[b] % 30 for b in in_sign]
            spread = max(orbs) - min(orbs)
            patterns.append(
                {
                    "kind": "STELLIUM",
                    "name": "Stellium",
                    "planets": in_sign,
                    "sign": SIGNS[s_idx],
                    "planet_count": len(in_sign),
                    "spread_deg": round(spread, 1),
                    "tightness": max(0, min(100, round(100 * (1 - spread / 30)))),
                    "interpretation": (
                        f"Stellium of {len(in_sign)} planets in {SIGNS[s_idx]} ({', '.join(in_sign)}): "
                        "concentrated energy in "
                        f"{SIGN_DATA[SIGNS[s_idx]]['element']}/{SIGN_DATA[SIGNS[s_idx]]['modality']} "
                        "affairs."
                    ),
                }
            )

    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            opp1 = has_aspect(bodies[i], bodies[j], "opposition")
            if not opp1:
                continue
            for k in range(len(bodies)):
                if k in (i, j):
                    continue
                for m_idx in range(k + 1, len(bodies)):
                    if m_idx in (i, j):
                        continue
                    opp2 = has_aspect(bodies[k], bodies[m_idx], "opposition")
                    if not opp2:
                        continue
                    sext1a = has_aspect(bodies[i], bodies[k], "sextile")
                    sext1b = has_aspect(bodies[j], bodies[m_idx], "sextile")
                    sext2a = has_aspect(bodies[i], bodies[m_idx], "sextile")
                    sext2b = has_aspect(bodies[j], bodies[k], "sextile")
                    tr1a = has_aspect(bodies[i], bodies[k], "trine")
                    tr1b = has_aspect(bodies[j], bodies[m_idx], "trine")
                    tr2a = has_aspect(bodies[i], bodies[m_idx], "trine")
                    tr2b = has_aspect(bodies[j], bodies[k], "trine")
                    if (sext1a and tr1b and sext2b and tr2a) or (sext2a and tr2b and sext1b and tr1a):
                        avg = (opp1["orb"] + opp2["orb"]) / 2
                        if sext1a:
                            avg = (avg + sext1a["orb"]) / 2
                        if tr1b:
                            avg = (avg + tr1b["orb"]) / 2
                        patterns.append(
                            {
                                "kind": "MYSTIC_RECTANGLE",
                                "name": "Mystic Rectangle",
                                "planets": [
                                    bodies[i],
                                    bodies[j],
                                    bodies[k],
                                    bodies[m_idx],
                                ],
                                "tightness": tightness(avg, 7),
                                "interpretation": (
                                    "Mystic Rectangle: two oppositions linked by harmonious aspects, "
                                    "creating tension that finds productive expression through "
                                    f"{', '.join([bodies[i], bodies[j], bodies[k], bodies[m_idx]])}."
                                ),
                            }
                        )

    deduped: list[dict[str, Any]] = []
    seen = set()
    for p in patterns:
        key = (p["kind"], tuple(sorted(p["planets"])))
        if key not in seen:
            seen.add(key)
            deduped.append(p)

    gc_planets = {frozenset(p["planets"]) for p in deduped if p["kind"] == "GRAND_CROSS"}
    ts_to_remove = []
    for idx, p in enumerate(deduped):
        if p["kind"] == "T_SQUARE":
            ts_set = frozenset(p["planets"])
            if gc_planets and any(ts_set.issubset(gc) for gc in gc_planets):
                ts_to_remove.append(idx)
    kite_trines = {frozenset(p.get("base_trine", [])) for p in deduped if p["kind"] == "KITE"}
    gt_to_remove = []
    for idx, p in enumerate(deduped):
        if p["kind"] == "GRAND_TRINE":
            gt_set = frozenset(p["planets"])
            if any(gt_set == kt for kt in kite_trines):
                gt_to_remove.append(idx)
    for idx in sorted(ts_to_remove + gt_to_remove, reverse=True):
        if idx < len(deduped):
            deduped.pop(idx)

    return sorted(deduped, key=lambda x: -x["tightness"])
