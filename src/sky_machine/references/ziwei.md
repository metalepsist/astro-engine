# Zi Wei Dou Shu (紫微斗數, 자미두수, Purple Star) — interpretation guide

Zi Wei Dou Shu turns a **lunar** birth date, the two-hour period of birth and the gender into a chart of
12 palaces and reads the stars placed in them. The stars are symbols placed by arithmetic, not positions
in the sky, so never relate them to the planets of the other systems.

Reading order: **palace (where) → star (what) → transformation (how it moves) → ten-year period (when)**.

Engine modes: `ziwei` (birth chart), `ziwei_year` (yearly chart), `ziwei_compatibility` (two people).
`"ziwei"` can also be listed in `systems` for a natal chart.

---

## 1. Check the birth data first

- **The birth time is required.** The life palace moves with every two-hour period. The engine refuses an
  unknown time. Do not send noon instead; help the user find the time, or use another system.
- **Calendar.** The engine converts the Gregorian date with the Korean calendar of the Korea Astronomy and
  Space Science Institute, 1939-12-11 to 2050-12-13. Outside it there is an error, not an estimate.
  The Chinese calendar differs in 97 of the 1,373 months, so a Chinese chart site can show another chart for
  the same Gregorian birthday. For someone born outside Korea, say that the Korean calendar was used.
- **Year.** It changes at the lunar new year, not at Li Chun. The year can differ from the BaZi year pillar
  for births in January and February.
- **Time.** The local clock time is used as given. There is no true solar time correction, and daylight saving
  time is only reported. For a time close to an odd hour (01:00, 03:00 …), also run the neighbouring period.

### Rules on which schools differ

| Input | Default | Other value |
| --- | --- | --- |
| `ziwei_leap_month` | `split`: days 1-15 of a leap month count with that month, the rest with the next | `next_month`: the whole leap month counts with the next (the *Quanshu*) |
| `ziwei_late_zi` | `next_day`: 23:00-23:59 belongs to the next day | `same_day`. The BaZi module does this by default (`bazi_late_zi`) |
| `ziwei_geng` (庚 years) | `yin_tong`: ke on Tai Yin, ji on Tian Tong | `tong_yin`: ke on Tian Tong, ji on Tai Yin |
| `ziwei_ren` (壬 years) | `zuo_fu`: ke on Zuo Fu | `tian_fu`: ke on Tian Fu |

`rules` shows what was applied. `warnings` lists what is open for this birth, and `other_rules` gives the
chart in brief under each other value. If `differs` is true, tell the user before reading, and ask which
of the two descriptions fits. Do not pick one silently.

The sources disagree about the 庚 editions themselves: Chinese Wikipedia gives `tong_yin` as the *Quanshu*
version, while the *Quanshu* text on Wikisource reads 庚日武陰同, which is `yin_tong`.

## 2. The twelve palaces

| Palace | Chinese | Korean | Read it for |
| --- | --- | --- | --- |
| Life | 命宮 | 명궁 | character, direction of life |
| Siblings | 兄弟宮 | 형제궁 | siblings, close colleagues |
| Spouse | 夫妻宮 | 부처궁 | love, marriage, the kind of partner one looks for |
| Children | 子女宮 | 자녀궁 | children, juniors, things one creates |
| Wealth | 財帛宮 | 재백궁 | how money is earned and used |
| Health | 疾厄宮 | 질액궁 | strain and rest, never a diagnosis |
| Travel | 遷移宮 | 천이궁 | movement, life outside, public image |
| Friends | 奴僕宮 | 노복궁 | friends, staff, network |
| Career | 官祿宮 | 관록궁 | work, achievement |
| Property | 田宅宮 | 전택궁 | home, real estate, family base |
| Fortune | 福德宮 | 복덕궁 | inner contentment, how one rests |
| Parents | 父母宮 | 부모궁 | parents, superiors, documents |

- **Body palace** (身宮, `is_body_palace`): not a 13th palace but a second emphasis on one of the twelve.
  Read it as what the person grows into.
- **Three sides and four corners** (三方四正): never read a palace alone. Add its `opposite` and two `trines`.
  For the life palace these are Travel, Wealth and Career.
- **Empty palace** (`empty`): no major star. It is not a bad sign. Read `borrowed_stars` from the opposite
  palace, more lightly.

## 3. The fourteen major stars

| Star | Chinese | Korean | Strength | Where it strains |
| --- | --- | --- | --- | --- |
| Zi Wei | 紫微 | 자미 | takes charge, dignity | needs recognition, finds it hard to ask for help |
| Tian Ji | 天機 | 천기 | plans, adapts, sees links | overthinks, changes course |
| Tai Yang | 太陽 | 태양 | gives, acts in the open | gives too much, tires |
| Wu Qu | 武曲 | 무곡 | decides, handles resources | blunt, carries things alone |
| Tian Tong | 天同 | 천동 | ease, warmth | puts off what is unpleasant |
| Lian Zhen | 廉貞 | 염정 | intensity, political sense | entangles feelings and principles |
| Tian Fu | 天府 | 천부 | keeps, stabilises | cautious, slow to change |
| Tai Yin | 太陰 | 태음 | sensitivity, patient saving | keeps worries inside |
| Tan Lang | 貪狼 | 탐랑 | curiosity, charm, many talents | wants too much at once |
| Ju Men | 巨門 | 거문 | speech, analysis, healthy doubt | disputes, mistrust |
| Tian Xiang | 天相 | 천상 | mediates, keeps order | depends on those around it |
| Tian Liang | 天梁 | 천량 | protects, holds to principle | lectures, takes on others' troubles |
| Qi Sha | 七殺 | 칠살 | breaks through, acts | abrupt, all or nothing |
| Po Jun | 破軍 | 파군 | clears away and rebuilds | costs and upheaval |

Auxiliary stars returned by the engine:

| Star | Chinese | Korean | Meaning |
| --- | --- | --- | --- |
| Zuo Fu, You Bi | 左輔, 右弼 | 좌보, 우필 | help from others |
| Wen Chang, Wen Qu | 文昌, 文曲 | 문창, 문곡 | study, writing / arts, expression |
| Lu Cun | 祿存 | 녹존 | steady resources; careful, somewhat alone |
| Qing Yang, Tuo Luo | 擎羊, 陀羅 | 경양, 타라 | open clash / delay and going over the same ground |
| Hong Luan, Tian Xi | 紅鸞, 天喜 | 홍란, 천희 | courtship / joyful events |
| Tian Kui, Tian Yue | 天魁, 天鉞 | 천괴, 천월 | help from seniors, openly / behind the scenes |
| Huo Xing, Ling Xing | 火星, 鈴星 | 화성, 영성 | sudden heat / slow-burning tension; with Tan Lang also a sudden chance |
| Tian Ma | 天馬 | 천마 | movement, travel, change of place; with Lu, earning through movement |

Schools differ on two of these. Some place Kui and Yue of 庚 years in 寅 and 午 (庚辛逢馬虎); the engine follows the
*Quanshu* (甲戊庚牛羊). Tian Ma is the one of the birth **year** branch; some also use one of the month.

The key words are short descriptions of commonly shared meanings and vary between schools.

## 4. The four transformations (四化)

The stem of the birth year marks four stars (`transformations`):

| Mark | Meaning |
| --- | --- |
| `hua_lu` 化祿 | flows, grows, comes more easily |
| `hua_quan` 化權 | control, responsibility, drive |
| `hua_ke` 化科 | good name, help from able people, refinement |
| `hua_ji` 化忌 | attachment, blockage, something never felt to be enough |

Lu is not simply good and ji is not simply bad. The star and the palace decide: lu on Po Jun, a star of
spending, also enlarges what is spent; ji in Career can be someone who cannot let go of work.

## 5. Ten-year periods (大限, `decades`)

- The first period starts at the number of the bureau (2 to 6) in the life palace, and each one moves a palace.
  Ages are nominal: 1 in the lunar birth year. `start_year` and `end_year` are lunar years.
- Men born in yang years and women born in yin years go forward, the others in reverse. This is the traditional
  rule and it needs one of two genders. Without one, `direction` is null and both series are returned: let the
  person compare past decades, and do not guess.
- The *Quanshu* on Wikisource starts the count in the palace next to the life palace. The engine follows current
  practice, which starts in the life palace.
- Read the birth chart first, then the period's palace with its opposite and trines. A period is the subject of
  ten years, not an event.

### The year (流年, `ziwei_year`)

Give the lunar year as `target_year` (default: the current one, by the date in Korea).

- The yearly life palace is the birth-chart palace on the branch of the year (太歲), and the other eleven follow
  as in the birth chart. Everyone's yearly life palace is on the same branch; what differs is the `birth_palace`
  it falls on and the stars there.
- `transformations` come from the stem of the year. Some schools use the stem of the yearly life palace instead.
- `yearly_stars` are Lu Cun, Qing Yang and Tuo Luo of the year stem (流祿, 流羊, 流陀).
- `decades` holds the ten-year period, whose palace stem gives its own transformations. Without a gender
  both directions are listed. Before the first period starts there is none.
- `marks` in each palace collects the transformations by layer: `birth`, `decade`, `year`.

Reading order: birth chart, then the ten-year period, then the year. A year only stirs what is in the birth chart. A
palace marked in two or three layers is the subject of the year; ji (化忌) there asks for care and predicts
no event. Months, days and small limits (小限) are not computed, and the *Quanshu* reads the year together with the
small limit, so say that this is one of two traditional views.

## 6. Two people (`ziwei_compatibility`)

There is **no score**. No scoring table shared by the schools was found, so do not make one up.

Order of reading, as the practitioners describe it: the two life palaces, then each spouse palace, and the
Tai Sui overlay **last**.

### Star groups (`star_groups`, needs both birth times)

| Group | Stars | Style |
| --- | --- | --- |
| `sha_po_lang` | Qi Sha, Po Jun, Tan Lang | change, breakthroughs |
| `ji_yue_tong_liang` | Tian Ji, Tai Yin, Tian Tong, Tian Liang | steadiness, care |
| `zi_fu_lian_wu_xiang` | Zi Wei, Tian Fu, Lian Zhen, Wu Qu, Tian Xiang | leading, managing |
| `ju_ri` | Ju Men, Tai Yang | speech, public matters |

- `shared_life_groups`: a similar temperament. A difference is **not** a verdict against the couple; it
  shows where each has to explain themselves.
- `matches`: do my spouse stars appear in the partner's life or body palace, and do the partner's life and
  body stars stand in the frame (own palace, opposite, trines) of my life palace? More hits mean a more familiar type.
- `same_bureau`: a minor point about pace.

### Tai Sui overlay (`tai_sui`, 太歲入卦)

The partner's lunar birth year is placed in my chart. Only my birth time is needed. Both directions are returned
when both times are known, and they can differ: what A brings B is not what B brings A.

| Result | Reading |
| --- | --- |
| `tai_sui_palace` | the area of my life where this person is most visible |
| its `aspects.life` is set | their manner feels close to mine, if the stars there are supportive |
| its `aspects.spouse` is set | I can accept their manner in a relationship, under the same condition |
| neither is set | does **not** mean a poor match; the life palaces count for more |
| `romance_star` | their year falls on my Hong Luan or Tian Xi: a traditional sign of romance |
| `hua_lu` reaching life or spouse | they make things easier for me / affection flows |
| `hua_quan` reaching spouse | one side tends to lead; agree on how you decide |
| `hua_ji` in life or reaching spouse | a burden or sore point to handle with care |
| `Lu Cun` / `Qing Yang`, `Tuo Luo` | support / friction in that palace |

`aspects` values: `same` palace, `opposite`, `trine`, or null for no contact. `areas` sorts everything by
palace into `support`, `lead` and `friction`. Describe both sides of each area: one palace often has several.

Everyone born in the same lunar year gives the same overlay, so it says little on its own.

## 7. How strong are the sources?

| Part | Basis |
| --- | --- |
| Yearly palace, 流祿 流羊 流陀 | The *Quanshu*, vol. 2, for the stars; practitioners' articles for the palace order and the transformations |
| Star placement, bureau, transformations, periods | Classical text (*Ziwei Doushu Quanshu*, vol. 2) and current practice; checked against the open-source library iztro |
| Korean lunar dates | Calendar data of the Korea Astronomy and Space Science Institute |
| Palace and star key words | Commonly shared meanings, summarised; schools differ |
| Star groups in matching | An article on the blog of a Taiwanese Zi Wei Dou Shu association; the grouping is a common convention |
| Tai Sui overlay | Weak: articles and blogs by practitioners, crediting the modern teacher Zi Yun (紫雲). His own books were not checked |

The tradition credits Chen Tuan (10th century), which is not proven. Its texts are known from the 16th century on.

## 8. Limits and ethics

- Not computed: brightness of stars, the remaining auxiliary stars, monthly and daily charts, small limits,
  flying-star and Qin Tian methods. Do not add them from memory, and do not call a star "bright" or "fallen".
- The old texts contain flat statements about early death, widowhood, divorce and remarriage. Do not repeat them.
- The Health palace is not medical advice. Real symptoms belong with a doctor.
- Do not sort traits by gender. Gender is used only for the direction of the ten-year periods.
- Never tell a couple to marry or to separate. Name the support, the friction and one thing to try.

## Reading recipe

1. Confirm date, time and place. Run `ziwei`, then go through `warnings` and `other_rules`.
2. Life palace with its opposite and trines, then the body palace.
3. Where lu, quan, ke and ji fall, as one story.
4. The palace the question is about, with its frame.
5. The current ten-year period: the one whose lunar years include now.
6. For a couple, run `ziwei_compatibility` and follow the order in section 6.
7. Close with one practical step.

## Sources

- *Ziwei Doushu Quanshu* 紫微斗數全書, vol. 2 (Chinese Wikisource): placement rules, leap months, transformations
- Chinese Wikipedia, 紫微斗數: editions of the transformations, the late zi hour
- iztro (github.com/SylarLong/iztro, MIT): used in development to check the calculations, not a dependency
- Korea Astronomy and Space Science Institute lunar calendar, through the `korean-lunar-calendar` library
- Blog of the Zi Wei Dou Shu association 中華民國紫微斗數協會, 紫微斗數合婚的原則: star groups in matching
- 范陽盧, 太歲入卦法 (divinehere.com) and 紫雲派太歲入卦法 (xuanmen.com.cn): Tai Sui overlay (weak sources)
