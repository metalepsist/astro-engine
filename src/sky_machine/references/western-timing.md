# Western timing techniques — reading and sources

The techniques here divide a life into periods or give dates. Transits, returns and secondary
progressions are in `synastry-and-timing.md`.

## Which one answers the question

| The person asks | Use | In plain words |
| --- | --- | --- |
| "What is this year about?" | `profections`, then `solar_return` | which part of life is in the foreground from this birthday to the next, and which planet to watch |
| "What kind of period am I in?" | `firdaria` | life is shared out among the planets in blocks of 7 to 13 years; this is the planet of the present block |
| "When could something big happen?" | `solar_arc`, then `transit_natal_aspects` for the months it names | the whole birth chart moves about 1° a year; dates are when a moved point meets a birth point |

- **No technique here has a tested hit rate.** We know of no controlled study that confirms one. Give no
  percentages, and do not say that several techniques agreeing makes an event more likely: the more
  techniques, the easier it is for one of them to fit.
- Say in one plain sentence which technique you used and why, before the reading. Leave out the
  technical name if the person does not use such terms, or explain it in half a sentence.
- Pass on `warnings` first when they say that the birth time decides the result.
- If the engine refuses because the birth time is missing, tell the person what is missing and why. Do
  not run it again with noon.

## 1. Annual profections — `mode:"profections"`

Each year of life has a sign: the rising sign from birth to the first birthday, the next sign from the
first birthday to the second, and so on. After twelve years it starts again.

**How to read it**
1. `year.house` and `topics`: the part of life in the foreground.
2. `lord_of_the_year`: the planet that carries the year. Its natal sign, house and dignity show how
   easily. In dignity and a strong house, the topics move; in detriment or fall, they take work.
3. `natal_planets_there`: planets in that sign at birth are switched on for the year.
4. Run `transit` or `solar_return` for the same year and look first at what touches the lord of the year.
5. `month`: a finer division, with less agreement behind it. Use it for emphasis, not for dates.

**Rules used, and why**

| Question | Default | Other |
| --- | --- | --- |
| Counted from | the ascendant (Dorotheus IV 1) | `profection_from`: `sun`, `moon`, `fortune`, `midheaven`. Valens IV 11 counts from several points |
| Size of a step | a whole sign, as the engine's houses | `"profection_houses":"equal"`: 30° from the degree of the starting point (Lilly). Sign and lord stay the same; the planets switched on can differ |
| Change of year | the birthday. The texts say the Sun's return to its natal degree: see `sun_returns_utc`, at most a day or so away | for 29 February in common years, the day of that return |
| Months | 12 equal parts | Ptolemy gives a sign 28 days; Lilly divides the year into 13 |
| Rulers | the seven traditional planets | – |

Without a birth time the ascendant is unknown, and the technique cannot be used in its usual form.
`"profection_from":"sun"` is possible, but it is another way of counting (Manilius III mentions it);
say so.

**Sources**: Dorotheus, *Carmen Astrologicum* IV 1 (table of ages and houses; the year begins when the Sun is back at its
natal minute), in [an edition of Pingree's translation](https://archive.org/details/carmen_202408);
Ptolemy, [*Tetrabiblos* IV 10](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Ptolemy/Tetrabiblos/4C*.html);
Valens, [*Anthologies* IV 11](https://archive.org/details/vettius-valens-anthologies) (Riley);
Manilius, *Astronomica* III (the first year goes to the Sun's sign, with a mention of those who start from
the ascendant), in the old English translation; Lilly, [*Christian Astrology*](https://archive.org/details/ChristianAstrologyByWilliamLilly), book III, on profections.

## 2. Solar arc directions — `mode:"solar_arc"`

All points of the chart move forward by the same distance: as far as the Sun travelled in as many days
after birth as years have passed. When a moved ("directed") point is in exact aspect with a natal point,
the two combine.

**How to read it**
1. Start with contacts that involve the Ascendant, the Midheaven, the Sun or the Moon.
2. The directed planet acts, the natal point receives: directed Uranus on the natal Midheaven is a break in
   the working life; directed Midheaven on natal Venus brings Venus's matters into public view.
3. Conjunction, opposition and square are strongest.
4. Say the period, not the day: "around spring 2028, give or take some months". `within_1_degree` is two
   years wide. Use transits to narrow it, and say that this is interpretation, not measurement.
5. Every year has some contacts (with the default settings, about five). A person's life has events every
   year too. So a match proves little, and an empty stretch does not mean that nothing happens.
6. `days_per_minute_of_birth_time` is about 90 for the angles: a birth time rounded to a quarter of an
   hour moves those dates by years. Say so before naming them.

It differs from secondary progressions, in which each planet moves at its own pace: Saturn to Pluto
hardly move there, and here they move as far as the rest.

**Rules used, and why**

| Question | Default | Other |
| --- | --- | --- |
| Arc | the Sun's real motion, 57 to 61 minutes of arc a day by season. Ebertin and Tyl work with it, and fixed rates only approximate it | `"solar_arc_rate"`: `naibod` (mean motion) or `degree` (1° a year). By middle age the dates can differ by more than a year |
| Aspects | multiples of 45° ("hard"), as in the German school and Tyl | `"solar_arc_aspects":"major"`: adds sextile and trine, drops 45° and 135° |
| Orb | 1° | – |
| Not included | midpoints, converse arcs, the hypothetical planets of the Hamburg school | – |

**Sources**: the mean motion of 0°59′08″: [M. Erlewine, Astro*Dictionary, "Naibod"](https://astrologysoftware.com/community/learn/dictionary/naibod.html);
method, 1° orb and use beside progressions: [D. Coleman, "On Solar Arc Directions"](https://astralvisions.wordpress.com/2024/01/31/on-solar-arc-directions/);
the hard aspects after N. Tyl, *Solar Arcs* (Llewellyn 2001), as reported by [Astrology Weekly](https://www.astrologyweekly.com/astrological-techniques/solar-arcs.php).
The books of Tyl and Ebertin themselves were not available to us.

## 3. Firdaria — `mode:"firdaria"`

Seventy-five years are shared out among the seven planets and the two lunar nodes. A birth by day starts
with the Sun, a birth by night with the Moon; then the planets follow in descending order of their spheres
(Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon).

| | Sun | Venus | Mercury | Moon | Saturn | Jupiter | Mars | North Node | South Node |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Years | 10 | 8 | 13 | 9 | 11 | 12 | 7 | 3 | 2 |
| Ages, day | 0–10 | 10–18 | 18–31 | 31–40 | 40–51 | 51–63 | 63–70 | 70–73 | 73–75 |
| Ages, night | 39–49 | 49–57 | 57–70 | 0–9 | 9–20 | 20–32 | 32–39 | 70–73 | 73–75 |

**How to read it**
1. The lord of the period is the background of those years. Read it from the birth chart: sign, house,
   dignity, aspects. The table itself is the same for everyone born by day, so never present it as a
   personal discovery.
2. The sub-period lord colours a shorter stretch. If the two are in aspect at birth, that theme comes up.
3. Name when the period ends and which planet comes next.
4. It is a backdrop. For a single year use `profections`.

**Beside other systems.** The Vedic dasha has 120 years, starts from the Moon's nakshatra and divides
its periods by their length. BaZi luck pillars last ten years each and start from a solar term. All three
answer "what kind of period am I in?"; use the one of the tradition the person asked for, and if several,
report them side by side without blending.

**Rules used, and why**

| Question | Default | Other |
| --- | --- | --- |
| Nodes in a night birth | at the end, ages 70–75. Al-Biruni's table puts them there "whether day or night", and Abu Ma'shar says the same | `"firdaria_nodes"`: `after_mars` (ages 39–44, a reading of Bonatti taught by Zoller), or `none` (70 years) |
| Sub-periods | seven equal parts, the first of the lord alone. None for the nodes | shares by length of period are a modern variant (2019), not included |
| Length of a year | birthday to birthday | the texts give no number of days |
| Day or night | the Sun's centre above the geometric horizon; within 1° of it, or within 15 minutes, there is a warning | `birth_sect` |

**Sources**: al-Biruni, [*Elements of Astrology*](https://archive.org/details/al-birini-elementsof-astrology)
§395 and the table at §438–439 (Wright), seen in the scan. Some of the days and hours in its last column do not follow
from the years, so the engine divides the years itself. Abu Ma'shar IV 7 and the dispute about the nodes, as quoted in
[Stellium, "Firdaria: Sources, Values, and Contested Points"](https://stellium.readthedocs.io/en/stable/methodology/research/firdaria.html).
