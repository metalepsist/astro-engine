"""Western reference tables: signs, archetypes, houses, aspects, dignities, lots, stars."""

from __future__ import annotations

from typing import Any

SIGN_DATA = {
    "Aries": {
        "element": "Fire",
        "modality": "Cardinal",
        "ruler": "Mars",
        "polarity": "Yang",
        "keywords": "boldness, initiative, raw energy, pioneering drive, impatience",
    },
    "Taurus": {
        "element": "Earth",
        "modality": "Fixed",
        "ruler": "Venus",
        "polarity": "Yin",
        "keywords": "stability, sensuality, patience, material security, stubbornness",
    },
    "Gemini": {
        "element": "Air",
        "modality": "Mutable",
        "ruler": "Mercury",
        "polarity": "Yang",
        "keywords": "duality, curiosity, communication, adaptability, restlessness",
    },
    "Cancer": {
        "element": "Water",
        "modality": "Cardinal",
        "ruler": "Moon",
        "polarity": "Yin",
        "keywords": "nurturing, intuition, emotional memory, home, defensiveness",
    },
    "Leo": {
        "element": "Fire",
        "modality": "Fixed",
        "ruler": "Sun",
        "polarity": "Yang",
        "keywords": "creativity, leadership, pride, warmth, generosity, ego",
    },
    "Virgo": {
        "element": "Earth",
        "modality": "Mutable",
        "ruler": "Mercury",
        "polarity": "Yin",
        "keywords": "precision, service, health, discernment, self-criticism",
    },
    "Libra": {
        "element": "Air",
        "modality": "Cardinal",
        "ruler": "Venus",
        "polarity": "Yang",
        "keywords": "balance, justice, partnership, harmony, indecision",
    },
    "Scorpio": {
        "element": "Water",
        "modality": "Fixed",
        "ruler": "Mars/Pluto",
        "polarity": "Yin",
        "keywords": "depth, transformation, power, hidden truths, control",
    },
    "Sagittarius": {
        "element": "Fire",
        "modality": "Mutable",
        "ruler": "Jupiter",
        "polarity": "Yang",
        "keywords": "expansion, philosophy, freedom, truth-seeking, excess",
    },
    "Capricorn": {
        "element": "Earth",
        "modality": "Cardinal",
        "ruler": "Saturn",
        "polarity": "Yin",
        "keywords": "ambition, discipline, structure, authority, coldness",
    },
    "Aquarius": {
        "element": "Air",
        "modality": "Fixed",
        "ruler": "Saturn/Uranus",
        "polarity": "Yang",
        "keywords": "innovation, humanitarian ideals, detachment, originality",
    },
    "Pisces": {
        "element": "Water",
        "modality": "Mutable",
        "ruler": "Jupiter/Neptune",
        "polarity": "Yin",
        "keywords": "compassion, spirituality, imagination, dissolution, escapism",
    },
}


PLANET_ARCHETYPES = {
    "Sun": "identity, ego, vitality, the father, conscious will",
    "Moon": "emotion, instinct, the mother, subconscious, needs, habits",
    "Mercury": "mind, communication, intellect, learning, siblings",
    "Venus": "love, beauty, values, art, money, what we attract",
    "Mars": "drive, desire, action, conflict, sex, the warrior",
    "Jupiter": "expansion, luck, philosophy, faith, abundance",
    "Saturn": "discipline, karma, restriction, time, responsibility, fear",
    "Uranus": "rebellion, innovation, sudden change, awakening, freedom",
    "Neptune": "dreams, illusion, spirituality, compassion, dissolution",
    "Pluto": "transformation, power, death/rebirth, shadow, obsession",
    "North Node": "soul's growth edge, karmic direction, the unfamiliar",
    "South Node": "karmic past, innate gifts, comfort zone to release",
    "Chiron": "the wounded healer — deepest wound becomes greatest medicine",
}


HOUSE_MEANINGS = {
    1: "Self, body, identity, vitality, first impressions, how the world sees you",
    2: "Money, possessions, values, self-worth, material security, talents",
    3: "Communication, siblings, short trips, local life, early learning, the mind",
    4: "Home, roots, family, ancestry, the inner foundation, one parent",
    5: "Creativity, romance, children, pleasure, play, self-expression",
    6: "Health, daily work, routine, service, habits, the body's maintenance",
    7: "Partnership, marriage, open enemies, contracts, the significant other",
    8: "Death/rebirth, shared resources, intimacy, the occult, others' money, crisis",
    9: "Philosophy, higher study, long travel, religion, meaning, the foreign",
    10: "Career, public role, reputation, authority, legacy, one parent",
    11: "Friends, groups, networks, hopes, causes, the collective, gains",
    12: "The unconscious, solitude, spirituality, self-undoing, institutions, the hidden",
}


ASPECTS = {  # name: (exact angle, default orb degrees, nature)
    "conjunction": (0, 8, "fusion — energies merge, amplified, unified"),
    "opposition": (180, 8, "tension & awareness through the other; need for balance"),
    "trine": (120, 7, "natural flow, ease, talent, harmony — can be lazy"),
    "square": (90, 7, "friction, drive, growth forced through struggle"),
    "sextile": (60, 5, "opportunity, cooperation if acted on"),
    "quincunx": (
        150,
        3,
        "awkward adjustment, unrelated energies needing constant tuning",
    ),
}


# Essential dignities (classical) — rulership, exaltation, detriment, fall
DIGNITY = {
    "Sun": {
        "rule": ["Leo"],
        "exalt": ["Aries"],
        "detri": ["Aquarius"],
        "fall": ["Libra"],
    },
    "Moon": {
        "rule": ["Cancer"],
        "exalt": ["Taurus"],
        "detri": ["Capricorn"],
        "fall": ["Scorpio"],
    },
    "Mercury": {
        "rule": ["Gemini", "Virgo"],
        "exalt": ["Virgo"],
        "detri": ["Sagittarius", "Pisces"],
        "fall": ["Pisces"],
    },
    "Venus": {
        "rule": ["Taurus", "Libra"],
        "exalt": ["Pisces"],
        "detri": ["Aries", "Scorpio"],
        "fall": ["Virgo"],
    },
    "Mars": {
        "rule": ["Aries", "Scorpio"],
        "exalt": ["Capricorn"],
        "detri": ["Taurus", "Libra"],
        "fall": ["Cancer"],
    },
    "Jupiter": {
        "rule": ["Sagittarius", "Pisces"],
        "exalt": ["Cancer"],
        "detri": ["Gemini", "Virgo"],
        "fall": ["Capricorn"],
    },
    "Saturn": {
        "rule": ["Capricorn", "Aquarius"],
        "exalt": ["Libra"],
        "detri": ["Cancer", "Leo"],
        "fall": ["Aries"],
    },
}


SATURN_RETURN_AGES = [29, 58, 87]  # ~29.5 yr Saturn cycle


NODE_RETURN_AGES = [
    18.6,
    37.2,
    55.8,
    74.4,
]  # ~18.6 yr nodal cycle (incl. ~mid 'nodal reversal')


# Western anatomy — zodiac sign → body part (classical rulerships)
# Used in medical astrology: avoid surgery when Moon transits the sign ruling
# the body part, and to read which body systems a chart emphasises.
ANATOMY = {
    "Aries": {
        "region": "head, brain, eyes, face, adrenals",
        "system": "nervous / muscular, acute inflammation, fevers",
    },
    "Taurus": {
        "region": "neck, throat, vocal cords, thyroid, jaw, ears",
        "system": "throat, lymphatic, lower jaw",
    },
    "Gemini": {
        "region": "lungs, shoulders, arms, hands, nervous system",
        "system": "respiratory, peripheral nerves",
    },
    "Cancer": {
        "region": "chest, breasts, stomach, ribs, womb, lymph",
        "system": "digestion, fluids, the body's emotional barometer",
    },
    "Leo": {
        "region": "heart, upper back, spine, circulation",
        "system": "cardiovascular, vitality",
    },
    "Virgo": {
        "region": "abdomen, intestines, spleen, solar plexus, hands",
        "system": "digestive, assimilation, hygiene, daily routine",
    },
    "Libra": {
        "region": "kidneys, lower back, adrenals, skin, buttocks",
        "system": "filtration, balance, glucose regulation",
    },
    "Scorpio": {
        "region": "reproductive organs, bladder, rectum, pelvis, nose",
        "system": "eliminative, sexual, transformative",
    },
    "Sagittarius": {
        "region": "hips, thighs, liver, sciatic nerve, sacrum",
        "system": "locomotion, hepatic, the traveller's body",
    },
    "Capricorn": {
        "region": "knees, bones, joints, teeth, skin, hair",
        "system": "skeletal, structural, chronic",
    },
    "Aquarius": {
        "region": "ankles, calves, circulation, electrical system",
        "system": "nervous, circulatory, sudden/electrical",
    },
    "Pisces": {
        "region": "feet, toes, lymphatic, immune system, the psyche",
        "system": "immune, psychosomatic, the body's porous boundary",
    },
}


ARABIC_PARTS = {
    "Pars Fortuna": {
        "day": ("Asc", "Moon", "Sun"),
        "night": ("Asc", "Sun", "Moon"),
        "meaning": "Natural prosperity, joy, physical well-being",
    },
    "Pars Spiritus": {
        "day": ("Asc", "Sun", "Moon"),
        "night": ("Asc", "Moon", "Sun"),
        "meaning": "The soul's purpose, spiritual calling, inner vision",
    },
    "Pars Amoris": {
        "day": ("Asc", "Venus", "Sun"),
        "night": ("Asc", "Sun", "Venus"),
        "meaning": "Love nature, romantic destiny, capacity for intimacy",
    },
    "Pars Fidei": {
        "day": ("Asc", "Moon", "Saturn"),
        "night": ("Asc", "Saturn", "Moon"),
        "meaning": "Faith, religion, philosophical convictions, trust",
    },
    "Pars Valetudinis": {
        "day": ("Asc", "Moon", "Mars"),
        "night": ("Asc", "Mars", "Moon"),
        "meaning": "Health vulnerabilities, physical constitution",
    },
    "Pars Magistrix": {
        "day": ("Asc", "Jupiter", "Sun"),
        "night": ("Asc", "Sun", "Jupiter"),
        "meaning": "Career authority, professional recognition, vocation",
    },
    "Pars Victus": {
        "day": ("Asc", "Moon", "Mercury"),
        "night": ("Asc", "Mercury", "Moon"),
        "meaning": "Daily life, livelihood, routine patterns",
    },
    "Pars Sororis": {
        "day": ("Asc", "Venus", "Moon"),
        "night": ("Asc", "Moon", "Venus"),
        "meaning": "Sisters, close female friends, feminine bonds",
    },
    "Pars Fratris": {
        "day": ("Asc", "Jupiter", "Saturn"),
        "night": ("Asc", "Saturn", "Jupiter"),
        "meaning": "Brothers, close male friends, masculine bonds",
    },
    "Pars Nuptiae": {
        "day": ("Asc", "Venus", "Saturn"),
        "night": ("Asc", "Saturn", "Venus"),
        "meaning": "Marriage, committed partnerships, vows",
    },
}


#: ``lon`` is the ecliptic longitude at J2000, from the Hipparcos positions.
FIXED_STARS: dict[str, dict[str, Any]] = {
    "Regulus": {
        "lon": 149.83,
        "mag": 1.4,
        "nature": "Mars/Jupiter",
        "meaning": "Royalty, success, then downfall if revenge-seeking",
    },
    "Spica": {
        "lon": 203.84,
        "mag": 1.0,
        "nature": "Venus/Mars",
        "meaning": "Gifts, talent, wealth, potential for brilliance",
    },
    "Sirius": {
        "lon": 104.08,
        "mag": -1.5,
        "nature": "Jupiter/Mars",
        "meaning": "Fame, honor, wealth, loyalty, devotion to duty",
    },
    "Canopus": {
        "lon": 104.96,
        "mag": -0.7,
        "nature": "Saturn/Jupiter",
        "meaning": "Travel, voyages, positions of authority",
    },
    "Arcturus": {
        "lon": 204.23,
        "mag": -0.05,
        "nature": "Jupiter/Venus",
        "meaning": "Prosperity through travel, honors, self-determination",
    },
    "Vega": {
        "lon": 285.32,
        "mag": 0.03,
        "nature": "Venus/Mercury",
        "meaning": "Artistic talent, charisma, idealism",
    },
    "Capella": {
        "lon": 81.86,
        "mag": 0.08,
        "nature": "Mars/Mercury",
        "meaning": "Honor, wealth, public position, independence",
    },
    "Rigel": {
        "lon": 76.83,
        "mag": 0.13,
        "nature": "Jupiter/Saturn",
        "meaning": "Benevolence, honor, lasting fame through inventive mind",
    },
    "Procyon": {
        "lon": 115.79,
        "mag": 0.34,
        "nature": "Mercury/Mars",
        "meaning": "Quick rise followed by potential sudden fall",
    },
    "Betelgeuse": {
        "lon": 88.75,
        "mag": 0.5,
        "nature": "Mars/Mercury",
        "meaning": "Military honor, ambition, but potential for rashness",
    },
    "Altair": {
        "lon": 301.78,
        "mag": 0.77,
        "nature": "Mars/Jupiter",
        "meaning": "Boldness, ambition, courage, sudden fortune",
    },
    "Aldebaran": {
        "lon": 69.79,
        "mag": 0.85,
        "nature": "Mars",
        "meaning": "Honor, integrity, public prominence, but potential for failure",
    },
    "Antares": {
        "lon": 249.76,
        "mag": 1.1,
        "nature": "Mars/Jupiter",
        "meaning": "Obsessive focus, extremes, military honor or downfall",
    },
    "Pollux": {
        "lon": 113.22,
        "mag": 1.1,
        "nature": "Mars",
        "meaning": "Shrewdness, courage, boxing/martial skill, but cunning",
    },
    "Fomalhaut": {
        "lon": 333.86,
        "mag": 1.2,
        "nature": "Venus/Mercury",
        "meaning": "Spiritual gifts, fame, idealism, but vulnerability to deceit",
    },
    "Deneb": {
        "lon": 335.33,
        "mag": 1.25,
        "nature": "Venus/Mercury",
        "meaning": "Intelligence, artistic talent, changeable fortune",
    },
    "Algol": {
        "lon": 56.17,
        "mag": 2.1,
        "nature": "Saturn/Jupiter",
        "meaning": "Intense passion, confronting the shadow, potential for violence or transformation",
    },
    "Achernar": {
        "lon": 345.31,
        "mag": 0.5,
        "nature": "Jupiter",
        "meaning": "Success in public office, religious authority",
    },
    "Alcyone": {
        "lon": 59.99,
        "mag": 3.0,
        "nature": "Moon/Mars",
        "meaning": "Emotional depth, vision, but potential for blindness or obsession",
    },
    "Alphecca": {
        "lon": 222.30,
        "mag": 2.2,
        "nature": "Venus/Mercury",
        "meaning": "Artistic talent, honor, fame, but shame if dishonorable",
    },
    "Algorab": {
        "lon": 193.45,
        "mag": 3.1,
        "nature": "Saturn/Mars",
        "meaning": "Destruction, cunning, deceit, but also forensic intelligence",
    },
    "Deneb Algedi": {
        "lon": 323.54,
        "mag": 2.9,
        "nature": "Saturn/Jupiter",
        "meaning": "Legal authority, business acumen, but potential for hardship",
    },
    "Alkaid": {
        "lon": 176.93,
        "mag": 1.9,
        "nature": "Mars/Moon",
        "meaning": "Mourning, loss, but also intellectual achievement through sorrow",
    },
}
