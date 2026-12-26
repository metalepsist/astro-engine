# Tibetan elemental astrology ('byung-rtsis) — interpretation guide

Tibetan astrology has two branches. Keep them apart:

1. **Elemental or "black" calculation** ('byung-rtsis, nag-rtsis), related to Chinese astrology:
   the 60-year element-animal cycle, the five forces, the nine mewas and the eight parkhas.
   **This is what the engine computes.**
2. **Kalachakra or "white" calculation** (skar-rtsis), related to Indian astrology: the calendar,
   planets, lunar mansions and the natal chart. The engine uses its calendar rules only to find
   where a year begins. It does not cast a Tibetan planetary chart.

Engine modes: `tibetan` (birth), `tibetan_year` (yearly reading), `tibetan_compatibility` (two people).
`"tibetan"` can also be listed in `systems` for a natal chart.

---

## 1. Which year was the person born in?

| Basis | The year changes | Used for |
| --- | --- | --- |
| `month_11` (default) | Day 1 of Tibetan month 11: December, or the first days of January | Elemental astrology (Tactus, Berzin) |
| `losar` | Day 1 of Tibetan month 1: early February to early March | The civil year and popular usage |

- **Do not take the year from the BaZi year pillar.** BaZi changes at Li Chun (about 4 February).
  Births from December to early March can fall in different years.
- Losar is not always the Chinese New Year. In 2026 they are one day apart (18 and 17 February),
  and in some years a month apart.
- If `boundary.bases_differ` is true, tell the user and show both years. `other_basis.result` has the second one.
- If `boundary.near_boundary` or `timezone_sensitive` is true, say the year is uncertain and ask for
  the exact date and time. A Tibetan day begins at dawn, taken as 05:00 local time.
- Dates follow the **Phugpa** calendar. Tsurphu, Bhutanese and Mongolian calendars can differ by a
  day or a month. The Tsurphu calendar also names the months differently, so the month-11 rule does not carry over.

## 2. The five forces

Each year gives every force an element. Iron is the same element as BaZi's Metal.

| Force | Tibetan | Fixed by | Read it for |
| --- | --- | --- | --- |
| Life force | srog | animal | vitality, danger to life |
| Body | lus | animal and power element (30-year cycle) | health |
| Power | dbang thang | the element in the year's name (10-year cycle) | work, business, wealth |
| Luck, wind-horse | klung rta | animal (4-year cycle, never Earth) | fortune, travel, reputation |
| Soul | bla | mother of the life-force element | stability, the centre of life |

Compare like with like: this year's wind-horse with the birth wind-horse, **not** with the element in the year's name.

## 3. White and black stones

The question is always "what is the **other** element to **mine**?" Direction matters.

| The other element is my… | Stones | Reading |
| --- | --- | --- |
| Mother (produces mine) | ○○○ | best |
| Friend (the one mine overcomes) | ○○ | good |
| Same, for Earth and Water | ○ | slightly good |
| Child (mine produces it) | ○● | neutral |
| Same, for Wood, Fire and Iron | ● | slightly bad |
| Enemy (overcomes mine) | ●● | worst |

Sources: Tactus and tibastro.be print the same table.

## 4. Yearly reading (`tibetan_year`)

1. Read the five forces **one by one**. The sources give no rule for a total, so do not add them up.
2. Read `animal_relation`, the distance between the birth sign and the year's sign:

   | Steps apart | Name | Stones |
   | --- | --- | --- |
   | 0 | own obstacle (rang skeg) | ●● |
   | 1 | diseases and enemies | ● |
   | 2 | resolution | ○● |
   | 3 | enemy of the fourth | ●● |
   | 4 | harmony, compatible signs | ○○○ |
   | 5 | fruit of the sixth | ○ |
   | 6 | seventh-removed, opposite sign (bdun zur) | ●●● |

   These marks come from one source (tibastro.be), and its page on yearly horoscopes marks some
   relations differently. Treat them as secondary to the five forces.
3. **Obstacle years** (`obstacle_year`) are the year of one's own sign, every 12 years, and the year of the opposite sign.
4. A compatible-sign year is not purely good. The wind-horse element is then the same as at birth, and
   one ritual text counts that as a disturbance of its own.
5. `age.nominal_age` counts the birth year as 1 and goes up at the change of the Tibetan year.
   `age.parkha` is the trigram for that age: males count clockwise from li, females anticlockwise from kham.

## 5. Mewa (sme-ba)

The birth mewa goes **down by 1 every year for everyone**: 2025 is 2, 2026 is 1, 2027 is 9.
The Tibetan element follows the **colour** of the mewa. Japanese Nine Star Ki uses the trigram, so its elements differ.

| Mewa | Colour | Element | Direction |
| --- | --- | --- | --- |
| 1 | white | Iron | N |
| 2 | black | Water | SW |
| 3 | blue | Water | E |
| 4 | green | Wood | SE |
| 5 | yellow | Earth | centre |
| 6 | white | Iron | NW |
| 7 | red | Fire | W |
| 8 | white | Iron | NE |
| 9 | maroon | Fire | S |

The engine returns the body (birth), life and power mewas. It does **not** return a mewa by age, because
the sources contradict each other: Berzin goes by the person's gender, tibastro.be by the gender of the
birth year, and they count round the square in opposite directions.

## 6. Parkha (spar-kha)

| Parkha | Sign | Direction |
| --- | --- | --- |
| li | fire | S |
| khon | earth | SW |
| dwa | iron | W |
| khen | sky | NW |
| kham | water | N |
| gin | mountain | NE |
| zin | wood | E |
| zon | wind | SE |

A parkha depends on **age and gender**, never on the birth year alone. The birth parkha is the mother's
parkha at the age she had that year, so it needs her birth date, and schools count it in three ways.
The engine does not compute it.

## 7. Two people (`tibetan_compatibility`)

- **Four forces.** Tradition reads life force and luck from the groom, and body and power from the bride.
  This comes from old gender roles. The engine returns both assignments, so anyone can be read either way:
  present both, and mention `traditional_direction` only if the user wants the traditional reading.
  The soul element is not part of this comparison.
- **Animal signs.** The same table as in section 4.
- **Birth mewa pair.** The evidence is weak: the table comes from a single personal blog. One pair printed
  there twice (3-4) is read as 3-6. Mewa 5 is replaced by another number, and the sources disagree for
  women (7 or 8). `readings` lists every version and `ambiguous` shows when they lead to different verdicts.
- The layers can contradict each other. The sources give **no weights and no pass mark**, so never announce
  a total score or tell a couple they should not marry.

---

## Limits and ethics

- The engine returns relations and stones, not fortunes. Traditional text for each combination was not
  available, so do not present your own wording as a classical quotation.
- Tibetan texts include lifespan calculations. The engine leaves them out on purpose. Never predict death.
  A low life-force mark means "take care of yourself this year", nothing more.
- Practices such as generosity, prayer flags or saving animals are traditional responses to a hard year.
  Offer them as options, never as something the user must buy or do out of fear.
- In the Buddhist frame a chart shows tendencies. Close with what the person can do.

## Reading recipe

1. Run `tibetan` and check `boundary` first. Settle the year before anything else.
2. Name the year (for example Iron-Horse) and the five elements.
3. For a year ahead, run `tibetan_year` and go through the five forces, then the sign relation and any obstacle year.
4. For a couple, run `tibetan_compatibility`, show both directions, and label the mewa pair as weakly sourced.
5. Say what is strong, what needs care, and one practical step.

## Sources

- S. Janson, *Tibetan Calendar Mathematics*, arXiv 1401.6285: calendar rules, year elements and mewas (appendix E)
- A. Berzin, *Details of Tibetan Astrology* 3 and 4 (studybuddhism.com): forces, relations, age, parkha, marriage
- Tactus, *Elemental Horoscope* (tactus.dk): stones, elemental New Year
- tibastro.be: stones, sign relations, marriage comparison
- Lotsawa House, *Averting Periodic Obstacles*, notes citing Gyurme Dorje: own-sign and opposite-sign obstacles
- Bhutan Traveler blog, *Marriage Astrology*, translated by Phub Dorji Wang: mewa pairs (weak source)
