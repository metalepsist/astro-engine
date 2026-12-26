"""Reference data copied from S. Janson, "Tibetan Calendar Mathematics", arXiv 1401.6285."""

from __future__ import annotations

# Table 23: power element (from the name), animal, life, body, fortune and spirit elements
# of years 1-60 of the Chinese cycle (year 1 = 1984).
YEAR_CYCLE = """
Wood Mouse water iron wood iron
Wood Ox earth iron water fire
Fire Tiger wood fire iron water
Fire Rabbit wood fire fire water
Earth Dragon earth wood wood fire
Earth Snake fire wood water wood
Iron Horse fire earth iron wood
Iron Sheep earth earth fire fire
Water Monkey iron iron wood earth
Water Bird iron iron water earth
Wood Dog earth fire iron fire
Wood Pig water fire fire iron
Fire Mouse water water wood iron
Fire Ox earth water water fire
Earth Tiger wood earth iron water
Earth Rabbit wood earth fire water
Iron Dragon earth iron wood fire
Iron Snake fire iron water wood
Water Horse fire wood iron wood
Water Sheep earth wood fire fire
Wood Monkey iron water wood earth
Wood Bird iron water water earth
Fire Dog earth earth iron fire
Fire Pig water earth fire iron
Earth Mouse water fire wood iron
Earth Ox earth fire water fire
Iron Tiger wood wood iron water
Iron Rabbit wood wood fire water
Water Dragon earth water wood fire
Water Snake fire water water wood
Wood Horse fire iron iron wood
Wood Sheep earth iron fire fire
Fire Monkey iron fire wood earth
Fire Bird iron fire water earth
Earth Dog earth wood iron fire
Earth Pig water wood fire iron
Iron Mouse water earth wood iron
Iron Ox earth earth water fire
Water Tiger wood iron iron water
Water Rabbit wood iron fire water
Wood Dragon earth fire wood fire
Wood Snake fire fire water wood
Fire Horse fire water iron wood
Fire Sheep earth water fire fire
Earth Monkey iron earth wood earth
Earth Bird iron earth water earth
Iron Dog earth iron iron fire
Iron Pig water iron fire iron
Water Mouse water wood wood iron
Water Ox earth wood water fire
Wood Tiger wood water iron water
Wood Rabbit wood water fire water
Fire Dragon earth earth wood fire
Fire Snake fire earth water wood
Earth Horse fire fire iron wood
Earth Sheep earth fire fire fire
Iron Monkey iron wood wood earth
Iron Bird iron wood water earth
Water Dog earth water iron fire
Water Pig water water fire iron
""".split("\n")[1:-1]

# Table 1: Gregorian month/day of the Phugpa Losar, 1927-2046.
LOSAR_FROM_1927 = """
3/4 2/22 2/10 3/1 2/18 2/7 2/25 2/14 2/4 2/23
2/12 3/3 2/20 2/9 2/26 2/16 2/5 2/24 2/13 3/4
2/21 2/10 2/28 2/17 2/7 2/26 2/14 2/4 2/23 2/12
3/2 2/19 2/8 2/27 2/16 2/5 2/24 2/14 3/4 2/21
2/10 2/29 2/17 2/7 2/26 2/15 3/5 2/22 2/11 3/1
2/19 2/8 2/27 2/17 2/5 2/24 2/13 3/3 2/20 2/9
2/28 2/18 2/7 2/26 2/15 3/5 2/22 2/11 3/2 2/19
2/8 2/27 2/17 2/6 2/24 2/13 3/3 2/21 2/9 2/28
2/18 2/7 2/25 2/14 3/5 2/22 2/11 3/2 2/19 2/9
2/27 2/16 2/5 2/24 2/12 3/3 2/21 2/10 2/28 2/18
2/7 2/26 2/14 3/5 2/22 2/12 3/2 2/19 2/9 2/27
2/15 3/6 2/23 2/13 3/3 2/21 2/10 2/29 2/17 2/6
""".split()
