# Western timing techniques — reading and sources

The techniques here divide a life into periods or give dates. Transits, returns and secondary
progressions are in `synastry-and-timing.md`.

## Which one answers the question

| The person asks | Use | In plain words |
| --- | --- | --- |
| "What is this year about?" | `profections`, then `solar_return` | which part of life is in the foreground from this birthday to the next, and which planet to watch |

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
