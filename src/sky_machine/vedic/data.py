"""Vedic (Jyotisha) reference tables: nakshatras, dashas, lords, karakas, panchang names."""

from __future__ import annotations

from typing import Any

NAKSHATRAS = [
    {
        "name": "Ashwini",
        "lord": "Ketu",
        "deity": "Ashwini Kumaras",
        "symbol": "Horse's head",
        "quality": "swift healing, fresh starts, vitality, restless pioneering",
    },
    {
        "name": "Bharani",
        "lord": "Venus",
        "deity": "Yama",
        "symbol": "Yoni",
        "quality": "bearing burdens, fertility, restraint, transformation through endurance",
    },
    {
        "name": "Krittika",
        "lord": "Sun",
        "deity": "Agni",
        "symbol": "Razor / flame",
        "quality": "purifying fire, sharp focus, cutting through illusion, ambition",
    },
    {
        "name": "Rohini",
        "lord": "Moon",
        "deity": "Brahma",
        "symbol": "Ox-cart / chariot",
        "quality": "growth, beauty, sensual abundance, magnetism, materiality",
    },
    {
        "name": "Mrigashira",
        "lord": "Mars",
        "deity": "Soma",
        "symbol": "Deer's head",
        "quality": "seeking, gentle curiosity, wandering, artistic restlessness",
    },
    {
        "name": "Ardra",
        "lord": "Rahu",
        "deity": "Rudra",
        "symbol": "Teardrop / diamond",
        "quality": "storm and renewal, raw emotion, destruction that clears the way",
    },
    {
        "name": "Punarvasu",
        "lord": "Jupiter",
        "deity": "Aditi",
        "symbol": "Quiver of arrows",
        "quality": "return of light, resilience, optimism, expansion after loss",
    },
    {
        "name": "Pushya",
        "lord": "Saturn",
        "deity": "Brihaspati",
        "symbol": "Cow's udder / lotus",
        "quality": "nourishment, devotion, disciplined growth — most auspicious nakshatra",
    },
    {
        "name": "Ashlesha",
        "lord": "Mercury",
        "deity": "Nagas",
        "symbol": "Coiled serpent",
        "quality": "penetrating insight, kundalini, hypnotic power, possible cunning",
    },
    {
        "name": "Magha",
        "lord": "Ketu",
        "deity": "Pitris (ancestors)",
        "symbol": "Throne",
        "quality": "ancestral power, lineage, pride, the karma of the forefathers",
    },
    {
        "name": "Purva Phalguni",
        "lord": "Venus",
        "deity": "Bhaga",
        "symbol": "Front of a bed",
        "quality": "pleasure, romance, rest, creative enjoyment, generosity",
    },
    {
        "name": "Uttara Phalguni",
        "lord": "Sun",
        "deity": "Aryaman",
        "symbol": "Back of a bed",
        "quality": "contracts, partnership, patronage, generous service, stability",
    },
    {
        "name": "Hasta",
        "lord": "Moon",
        "deity": "Savitar",
        "symbol": "Hand",
        "quality": "skill, craft, healing hands, cleverness, manifesting by hand",
    },
    {
        "name": "Chitra",
        "lord": "Mars",
        "deity": "Tvastar",
        "symbol": "Bright jewel",
        "quality": "artistry, design, dazzling charisma, creating beauty/structure",
    },
    {
        "name": "Swati",
        "lord": "Rahu",
        "deity": "Vayu",
        "symbol": "Young shoot in wind",
        "quality": "independence, flexibility, trade, self-made movement",
    },
    {
        "name": "Vishakha",
        "lord": "Jupiter",
        "deity": "Indra-Agni",
        "symbol": "Triumphal archway",
        "quality": "goal-driven intensity, ambition, harvest after patient effort",
    },
    {
        "name": "Anuradha",
        "lord": "Saturn",
        "deity": "Mitra",
        "symbol": "Lotus / staff",
        "quality": "devoted friendship, organisation, success abroad, occult devotion",
    },
    {
        "name": "Jyeshtha",
        "lord": "Mercury",
        "deity": "Indra",
        "symbol": "Circular amulet",
        "quality": "seniority, protectiveness, responsibility, hidden power, isolation",
    },
    {
        "name": "Mula",
        "lord": "Ketu",
        "deity": "Nirriti",
        "symbol": "Bunch of roots",
        "quality": "getting to the root, dissolution, investigation, tearing down to rebuild",
    },
    {
        "name": "Purva Ashadha",
        "lord": "Venus",
        "deity": "Apas",
        "symbol": "Fan / winnowing basket",
        "quality": "invincibility, conviction, purification, early victory",
    },
    {
        "name": "Uttara Ashadha",
        "lord": "Sun",
        "deity": "Vishvadevas",
        "symbol": "Elephant tusk",
        "quality": "lasting victory, integrity, leadership grounded in principle",
    },
    {
        "name": "Shravana",
        "lord": "Moon",
        "deity": "Vishnu",
        "symbol": "Ear / three footprints",
        "quality": "deep listening, learning, connection, preservation of wisdom",
    },
    {
        "name": "Dhanishtha",
        "lord": "Mars",
        "deity": "Eight Vasus",
        "symbol": "Drum",
        "quality": "rhythm, wealth, music, group leadership, abundance, ambition",
    },
    {
        "name": "Shatabhisha",
        "lord": "Rahu",
        "deity": "Varuna",
        "symbol": "Empty circle / 100 stars",
        "quality": "healing, mysticism, solitude, secrets, scientific detachment",
    },
    {
        "name": "Purva Bhadrapada",
        "lord": "Jupiter",
        "deity": "Aja Ekapada",
        "symbol": "Front of a funeral cot",
        "quality": "spiritual fire, intensity, idealism, eccentric vision",
    },
    {
        "name": "Uttara Bhadrapada",
        "lord": "Saturn",
        "deity": "Ahir Budhnya",
        "symbol": "Back of a funeral cot",
        "quality": "deep calm, wisdom from depth, endurance, cosmic compassion",
    },
    {
        "name": "Revati",
        "lord": "Mercury",
        "deity": "Pushan",
        "symbol": "Fish / drum",
        "quality": "safe passage, nourishment, completion, gentle guidance, journeys' end",
    },
]


NAK_ARC = 360.0 / 27.0  # 13°20'


PADA_ARC = NAK_ARC / 4.0  # 3°20'


# Namakaran — nakshatra → pada → starting syllables for the child's name.
# Classical rule (Brihat Parashara Hora Shastra): the baby's name begins with
# the syllable of the Moon's birth-nakshatra pada. The syllable is also used
# for naming a business, art project, etc. (the *vibrational frequency* of
# the natal lunar mansion).
NAKSHATRA_SYLLABLES = {
    "Ashwini": ["Chu", "Che", "Cho", "La"],
    "Bharani": ["Li", "Lu", "Le", "Lo"],
    "Krittika": ["A", "E", "U", "O"],
    "Rohini": ["O", "Va", "Vi", "Vu"],
    "Mrigashira": ["Ve", "Vo", "Ka", "Ki"],
    "Ardra": ["Ku", "Gha", "An", "Chha"],
    "Punarvasu": ["Ke", "Ko", "Ha", "Hi"],
    "Pushya": ["Hu", "He", "Ho", "Da"],
    "Ashlesha": ["Di", "Du", "De", "Do"],
    "Magha": ["Ma", "Mi", "Mu", "Me"],
    "Purva Phalguni": ["Mo", "Ta", "Ti", "Tu"],
    "Uttara Phalguni": ["Te", "To", "Pa", "Pi"],
    "Hasta": ["Pu", "Sha", "An", "Tha"],
    "Chitra": ["Pe", "Po", "Ra", "Ri"],
    "Swati": ["Ru", "Re", "Ro", "Ta"],
    "Vishakha": ["Ti", "Tu", "Te", "To"],
    "Anuradha": ["Na", "Ni", "Nu", "Ne"],
    "Jyeshtha": ["No", "Ya", "Yi", "Yu"],
    "Mula": ["Ye", "Yo", "Ba", "Bi"],
    "Purva Ashadha": ["Bu", "Da", "Bha", "Dha"],
    "Uttara Ashadha": ["Be", "Bo", "Ja", "Ji"],
    "Shravana": ["Ju", "Je", "Jo", "Khi"],
    "Dhanishtha": ["Ga", "Gi", "Gu", "Ge"],
    "Shatabhisha": ["Go", "Sa", "Si", "Su"],
    "Purva Bhadrapada": ["Se", "So", "Dha", "Dhi"],
    "Uttara Bhadrapada": ["Du", "Tha", "Jha", "Na"],
    "Revati": ["De", "Do", "Cha", "Chi"],
}


DASHA_YEARS = {
    "Ketu": 7,
    "Venus": 20,
    "Sun": 6,
    "Moon": 10,
    "Mars": 7,
    "Rahu": 18,
    "Jupiter": 16,
    "Saturn": 19,
    "Mercury": 17,
}


DASHA_SEQ = [
    "Ketu",
    "Venus",
    "Sun",
    "Moon",
    "Mars",
    "Rahu",
    "Jupiter",
    "Saturn",
    "Mercury",
]


DASHA_TOTAL = 120


RASHI_LORDS = {
    "Aries": "Mars",
    "Taurus": "Venus",
    "Gemini": "Mercury",
    "Cancer": "Moon",
    "Leo": "Sun",
    "Virgo": "Mercury",
    "Libra": "Venus",
    "Scorpio": "Mars",
    "Sagittarius": "Jupiter",
    "Capricorn": "Saturn",
    "Aquarius": "Saturn",
    "Pisces": "Jupiter",
}


GRAHA_KARAKAS = {
    "Sun": "Atma (soul), father, authority, vitality, government",
    "Moon": "mind, mother, emotions, the public, nourishment",
    "Mars": "energy, siblings, courage, land, conflict",
    "Mercury": "speech, intellect, business, education",
    "Jupiter": "wisdom, children, wealth, dharma, the guru",
    "Venus": "spouse, love, luxury, art, vehicles, pleasure",
    "Saturn": "longevity, discipline, suffering, service, karma",
    "Rahu": "obsession, foreign things, illusion, sudden gain, ambition",
    "Ketu": "liberation, spirituality, loss, past-life skill, moksha",
}


VEDIC_HOUSE = {
    1: "Tanu — self, body, personality, life-direction",
    2: "Dhana — wealth, family, speech, food, early life",
    3: "Sahaja — courage, siblings, effort, skills, communication",
    4: "Sukha — mother, home, happiness, vehicles, heart, schooling",
    5: "Putra — children, intelligence, romance, past-life merit (purva punya)",
    6: "Ari — enemies, debt, disease, service, daily work, obstacles overcome",
    7: "Yuvati — spouse, partnership, business, the public, travel",
    8: "Ayur — longevity, transformation, the hidden, inheritance, sudden events",
    9: "Bhagya — fortune, dharma, father, guru, higher learning, pilgrimage",
    10: "Karma — career, status, reputation, action in the world",
    11: "Labha — gains, income, networks, elder siblings, fulfilment of desire",
    12: "Vyaya — loss, expense, foreign lands, solitude, liberation, the bed",
}


EXALT_SIGN = {
    "Sun": "Aries",
    "Moon": "Taurus",
    "Mars": "Capricorn",
    "Mercury": "Virgo",
    "Jupiter": "Cancer",
    "Venus": "Pisces",
    "Saturn": "Libra",
    "Rahu": "Taurus",
    "Ketu": "Scorpio",
}


DEBIL_SIGN = {
    "Sun": "Libra",
    "Moon": "Scorpio",
    "Mars": "Cancer",
    "Mercury": "Pisces",
    "Jupiter": "Capricorn",
    "Venus": "Virgo",
    "Saturn": "Aries",
    "Rahu": "Scorpio",
    "Ketu": "Taurus",
}


KARANAS = [
    "Bava",
    "Balava",
    "Kaulava",
    "Taitila",
    "Gara",
    "Vanija",
    "Vishti",
    "Shakuni",
    "Chatushpada",
    "Naga",
    "Kinstughna",
]


KARANA_NATURE = {
    "Bava": "auspicious — good for beginnings, travel, financial matters",
    "Balava": "auspicious — good for religious activities, learning, ceremonies",
    "Kaulava": "auspicious — good for relationships, family, agreements",
    "Taitila": "mixed — acceptable for routine work, avoid major beginnings",
    "Gara": "mixed — good for hard work, discipline, avoid leisure",
    "Vanija": "auspicious for commerce — good for trade, business deals",
    "Vishti": "inauspicious (Bhadra) — avoid all auspicious activities",
    "Shakuni": "mixed — good for healing, legal matters, resolving disputes",
    "Chatushpada": "auspicious — good for stability, completion, endings",
    "Naga": "inauspicious — associated with hidden matters, avoid beginnings",
    "Kinstughna": "auspicious — the 'pinch of goodness', brief but positive window",
}


SOLAR_YOGAS = [
    "Vishkambha",
    "Priti",
    "Ayushman",
    "Saubhagya",
    "Shobhana",
    "Atiganda",
    "Sukarma",
    "Dhriti",
    "Shula",
    "Ganda",
    "Vriddhi",
    "Dhruva",
    "Vyaghata",
    "Harshana",
    "Vajra",
    "Siddhi",
    "Vyatipata",
    "Variyana",
    "Parigha",
    "Shiva",
    "Siddha",
    "Sadhya",
    "Shubha",
    "Shukla",
    "Brahma",
    "Indra",
    "Vaidhriti",
]


YOGA_NATURE = {
    "Vishkambha": "mixed — supports endurance and overcoming obstacles",
    "Priti": "auspicious — love, harmony, pleasant interactions",
    "Ayushman": "auspicious — longevity, health, vitality",
    "Saubhagya": "auspicious — good fortune, success, marriage",
    "Shobhana": "auspicious — beauty, refinement, auspicious ceremonies",
    "Atiganda": "inauspicious — obstacles, complications, avoid new ventures",
    "Sukarma": "auspicious — good actions, charity, virtuous deeds",
    "Dhriti": "auspicious — patience, steadfastness, perseverance",
    "Shula": "inauspicious — pain, sharp conflict, surgical procedures only",
    "Ganda": "inauspicious — moral challenges, avoid major decisions",
    "Vriddhi": "auspicious — growth, increase, expansion",
    "Dhruva": "auspicious — stability, permanence, firm decisions",
    "Vyaghata": "inauspicious — obstacles, aggression, accidents",
    "Harshana": "auspicious — joy, happiness, celebrations",
    "Vajra": "mixed — powerful but rigid, good for decisive action",
    "Siddhi": "auspicious — accomplishment, perfection, success",
    "Vyatipata": "inauspicious — disasters, avoid all activities",
    "Variyana": "auspicious — comfort, wealth, increase",
    "Parigha": "mixed — obstacles that can be overcome with effort",
    "Shiva": "highly auspicious — spiritual activities, meditation, worship",
    "Siddha": "auspicious — accomplishment, perfection, spiritual merit",
    "Sadhya": "auspicious — attainable goals, achievable ambitions",
    "Shubha": "highly auspicious — purity, auspicious for all activities",
    "Shukla": "auspicious — brightness, clarity, intellectual pursuits",
    "Brahma": "highly auspicious — creation, knowledge, spiritual growth",
    "Indra": "auspicious — power, authority, leadership activities",
    "Vaidhriti": "mixed — restrictive, good for introspection only",
}

TITHI_NAMES = [
    "Pratipada",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashti",
    "Saptami",
    "Ashtami",
    "Navami",
    "Dashami",
    "Ekadashi",
    "Dwadashi",
    "Trayodashi",
    "Chaturdashi",
    "Purnima/Amavasya",
]

#: Supported divisional charts: divisions per sign, name and signification.
VARGAS: dict[str, dict[str, Any]] = {
    "D2": {
        "divisions": 2,
        "name": "Hora",
        "meaning": "Wealth, resources, financial patterns",
    },
    "D3": {
        "divisions": 3,
        "name": "Drekkana",
        "meaning": "Siblings, courage, self-effort",
    },
    "D4": {
        "divisions": 4,
        "name": "Chaturthamsa",
        "meaning": "Property, fixed assets, fortune",
    },
    "D7": {
        "divisions": 7,
        "name": "Saptamsa",
        "meaning": "Children, progeny, creativity",
    },
    "D9": {
        "divisions": 9,
        "name": "Navamsa",
        "meaning": "Marriage, dharma, inner strength",
    },
    "D10": {
        "divisions": 10,
        "name": "Dasamsa",
        "meaning": "Career, profession, public status",
    },
    "D12": {
        "divisions": 12,
        "name": "Dwadashamsa",
        "meaning": "Parents, ancestry, lineage",
    },
    "D16": {
        "divisions": 16,
        "name": "Shodasamsa",
        "meaning": "Vehicles, comforts, luxuries",
    },
    "D20": {
        "divisions": 20,
        "name": "Vimsamsa",
        "meaning": "Spiritual pursuits, devotion",
    },
    "D24": {
        "divisions": 24,
        "name": "Chaturvimsamsa",
        "meaning": "Education, learning, knowledge",
    },
    "D30": {
        "divisions": 30,
        "name": "Trimsamsa",
        "meaning": "Misfortunes, health challenges",
    },
    "D40": {
        "divisions": 40,
        "name": "Khavedamsa",
        "meaning": "Auspicious/inauspicious events",
    },
    "D45": {
        "divisions": 45,
        "name": "Akshavedamsa",
        "meaning": "Overall character, conduct",
    },
    "D60": {
        "divisions": 60,
        "name": "Shashtiamsa",
        "meaning": "Karmic legacy, past life influences",
    },
}

#: First divisional sign for each element (Aries, Capricorn, Libra, Cancer).
ELEMENT_START_SIGN = {"Fire": 0, "Earth": 9, "Air": 6, "Water": 3}
