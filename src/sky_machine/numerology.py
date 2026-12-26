"""Pythagorean numerology: Life Path, Personal Year, Expression and Soul Urge."""

from __future__ import annotations

from typing import Any

NUMEROLOGY_MEANINGS = {
    1: {
        "keyword": "Leadership",
        "nature": "independent, pioneering, self-determined, original",
        "challenge": "avoid stubbornness, excessive self-reliance, dismissing others' input",
        "careers": "entrepreneur, CEO, inventor, freelancer, any pioneering role",
    },
    2: {
        "keyword": "Cooperation",
        "nature": "diplomatic, sensitive, harmonious, supportive",
        "challenge": "avoid indecision, over-sensitivity, dependency on others' approval",
        "careers": "mediator, counselor, diplomat, healer, team-building roles",
    },
    3: {
        "keyword": "Expression",
        "nature": "creative, joyful, communicative, artistic",
        "challenge": "avoid scattering energy, superficiality, emotional dramatization",
        "careers": "writer, performer, artist, teacher, communicator, entertainer",
    },
    4: {
        "keyword": "Foundation",
        "nature": "practical, disciplined, organized, reliable",
        "challenge": "avoid rigidity, overwork, stubbornness, excessive routine",
        "careers": "engineer, architect, accountant, project manager, builder",
    },
    5: {
        "keyword": "Freedom",
        "nature": "versatile, adventurous, curious, dynamic",
        "challenge": "avoid restlessness, overindulgence, inconsistency, escapism",
        "careers": "travel, sales, marketing, journalism, any role requiring adaptability",
    },
    6: {
        "keyword": "Responsibility",
        "nature": "nurturing, harmonious, compassionate, artistic",
        "challenge": "avoid self-sacrifice to the point of martyrdom, controlling behavior",
        "careers": "teacher, healer, counselor, hospitality, design, community service",
    },
    7: {
        "keyword": "Wisdom",
        "nature": "analytical, spiritual, introspective, perceptive",
        "challenge": "avoid isolation, overthinking, skepticism, emotional detachment",
        "careers": "researcher, philosopher, scientist, spiritual teacher, analyst",
    },
    8: {
        "keyword": "Power",
        "nature": "ambitious, authoritative, business-minded, strategic",
        "challenge": "avoid workaholism, materialism, power struggles, neglecting personal life",
        "careers": "executive, finance, real estate, law, management, entrepreneurship",
    },
    9: {
        "keyword": "Humanitarian",
        "nature": "compassionate, generous, idealistic, wise",
        "challenge": "avoid emotional detachment, self-righteousness, over-giving without boundaries",
        "careers": "nonprofit, healing, teaching, arts, philanthropy, global causes",
    },
    11: {
        "keyword": "Master Intuitive",
        "nature": "visionary, inspired, spiritually gifted, idealistic",
        "challenge": "avoid nervous tension, self-doubt, living too much in the abstract",
        "careers": "spiritual teacher, artist, healer, innovator, inspirational leader",
    },
    22: {
        "keyword": "Master Builder",
        "nature": "visionary architect, practical idealist, transformative leader",
        "challenge": "avoid being overwhelmed by the scope of your visions",
        "careers": "large-scale projects, architecture, global business, system design",
    },
    33: {
        "keyword": "Master Teacher",
        "nature": "compassionate healer, selfless service, spiritual upliftment",
        "challenge": "avoid self-sacrifice without boundaries, carrying others' burdens",
        "careers": "healing, teaching, spiritual leadership, humanitarian work",
    },
}


# Pythagorean letter values: a=1 … i=9, j=1 … (non-letters count 0)
_LETTER_VALUES = {c: (ord(c) - ord("a")) % 9 + 1 for c in "abcdefghijklmnopqrstuvwxyz"}
_VOWELS = set("aeiou")


def reduce_number(n: int) -> int:
    """Sum digits until one digit remains, keeping master numbers 11, 22 and 33."""
    while n > 9 and n not in (11, 22, 33):
        n = sum(int(d) for d in str(n))
    return n


def _keyword(n: int, default: str = "") -> str:
    return NUMEROLOGY_MEANINGS.get(n, {}).get("keyword", default)


def numerology(year: int, month: int, day: int, full_name: str = "") -> dict[str, Any]:
    """Life Path and Personal Year; Expression and Soul Urge when ``full_name`` is given."""
    life_path = reduce_number(reduce_number(day) + reduce_number(month) + reduce_number(year))
    personal_year = reduce_number(day + month + sum(int(d) for d in str(year)))
    lp_meaning = NUMEROLOGY_MEANINGS.get(
        life_path,
        {"keyword": str(life_path), "nature": "", "challenge": "", "careers": ""},
    )
    result: dict[str, Any] = {
        "life_path": {
            "number": life_path,
            "meaning": lp_meaning["keyword"],
            "nature": lp_meaning["nature"],
            "challenge": lp_meaning["challenge"],
            "vocations": lp_meaning["careers"],
        },
        "personal_year": {
            "number": personal_year,
            "note": f"Personal Year {personal_year} themes: {_keyword(personal_year, 'cycle')}",
        },
        "birth_date_numbers": {
            "day": reduce_number(day),
            "month": reduce_number(month),
            "year": reduce_number(year),
        },
    }
    if full_name:
        name_clean = full_name.lower().replace(" ", "")
        expression = reduce_number(sum(_LETTER_VALUES.get(c, 0) for c in name_clean))
        soul_urge = reduce_number(sum(_LETTER_VALUES.get(c, 0) for c in name_clean if c in _VOWELS))
        result["expression"] = {
            "number": expression,
            "note": f"Full name reveals talents and abilities: {_keyword(expression)}",
        }
        result["soul_urge"] = {
            "number": soul_urge,
            "note": f"Vowels reveal inner motivation: {_keyword(soul_urge)}",
        }
    return result
