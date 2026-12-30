# How real cranes reeve their largest loads (task 0833e)

Looked up 22 – 23 Dec 2026 in the makers' load tables and data sheets, **through a web search only: the numbers come from the
search's excerpts. None of the documents could be opened from the test machine** (its network does not allow the makers' and
dealers' sites; tried again 23 Dec), so no number here was checked in the document itself. Where a link leads only to a site's
front page, the excerpt named the file but not its address. The names of makers stay in this file: the app's cranes are invented.

## Mobile cranes

| Real crane | Line pull, rope | Its blocks: load · sheaves / falls · mass |
| --- | --- | --- |
| Liebherr LTM 1040-2.1 (40 t) | 33 – 34 kN, 13 mm | 35 t · 5 / 10 · 265 kg; 22.4 t · 3 / 7 · 165 kg; 10 t · 1 / 3 · 145 kg |
| Grove GMK4100L-2 (100 t) | – | 100 t · 7 sheaves, 2 – 15 falls · ~1,000 kg |
| Liebherr LTM 1230-5.1 / 1250-5.1 | 105 kN, 23 mm | (1250-6.1: blocks of 7, 3 and 1 sheaves) |
| Liebherr LTM 1500-8.1 (500 t) | 126 kN, 25 mm | 274 t · 13 / 27 · 6.1 t; 248 t · 11 / 23 · 3.7 t; 171 t · 7 / 15 · 2.7 t; 85 t · 3 / 7 · 2.6 t |

- [LTM 1040-2.1](https://www.bernardhunter.com/downloads/40t%20Crane%20-%20LTM1040-2.1.pdf) ·
  [GMK4100L-2](https://www.manitowoc.com/media/11606/download) ·
  [LTM 1230-5.1](https://www.taylorcrane.com) (Liebherr-275T-Load-Charts.pdf) ·
  [LTM 1500-8.1](https://www.stevensoncrane.com/wp-content/uploads/600-Ton-Crane-Liebherr-LTM_1500-8.1-Load-Charts.pdf),
  [the same, metric](https://www.raptortechinc.com/wp-content/uploads/2020/07/liebherr-ltm-1500-8-1.pdf)
- **One rope runs in 27 falls at the most.** The 500 t that give the crane its name are lifted at 3 m only, with special
  gear: a second winch, a second block. So AT-500 has two ropes from two winches, 26 falls each.

## Crawler cranes

| Real crane | Line pull, rope | Its largest block |
| --- | --- | --- |
| Liebherr LR 1250 / LR 1300 | 175 kN, 26 mm / 150 kN, 28 mm | 250 t and 300 t · 11 sheaves (22 falls) |
| Liebherr LR 1600/2 | 180 kN, 28 mm | 400 t · 2 x 5 sheaves, 2 x 11 falls · 6 – 11 t |
| Liebherr LR 1750 | 2 x 170 kN, 28 mm | 750 t · 2 x 11 sheaves, **2 x 22 falls** · 8.2 – 16 t |
| Liebherr LR 11350 (1,350 t) | 310 kN, 38 mm | 1,350 t · 26 sheaves, **2 x 26 falls** · 30 – 40 t |
| Demag CC 8800-1 (1,600 t) | 316 – 352 kN, 40 mm | 1,600 t · 2 x 13 sheaves, **2 x 26 falls** · 44 t |

- [LR 1300](https://www.tntcrane.com) (Liebherr_LR-1300.pdf) · [LR 1600/2](https://www.sarens.com) (BrochureLR1600-2.pdf) ·
  [LR 1750](https://www.bms.dk/media/3j4i510t/750-ton-lr1750.pdf) · [LR 11350](https://www.weldex.co.uk) ·
  [CC 8800-1](https://www.tuttbryant.com.au) (CC8800-1_Load_Chart), [twin](https://www.bigge.com) (Terex-CC8800_1_Twin)
- From about 400 t up: two winches, two ropes, one block of two halves.

## Loader cranes

- Winches of 1.5 – 4.5 t line pull; the hook block hangs in **1, 2 or 4 falls**
  ([rope tension control, Palfinger](https://pdf.directindustry.com/pdf/palfinger/rtc-rope-tension-control/17586-497761.html)).
- The 200 tm crane PK 200002 L SH has a page of its own for "load capacity – rope winch 4.5 t"
  ([its lifting diagram](https://www.palfinger.com/sv-se/wp-content/uploads/2020/08/PK-200002-L-SH-Lyftdiagram.pdf)), PK 92002 SH
  one for a 3.5 t winch ([its diagram](https://www.palfinger.com/sv-se/wp-content/uploads/2020/08/PK-92002-SH-Lyftdiagram.pdf)): the
  rope carries a part of what the crane lifts. Its heaviest loads hang on the hook at the end of the boom.
- Nothing found that reeves a loader crane's rope in 7 – 11 falls, which KB-20 … 200 would need for their plates.

## The numbers the app works with

- **Friction:** 2 % per sheave on roller bearings (0.98), DIN 15020-1
  ([Liebherr, design manual for winches](https://www-assets.liebherr.com)). Worked back from the tables above the makers count
  1.0 – 1.8 % per sheave. Until now the app counted 4 % (API RP 9B, oilfield blocks); a crane file without its own number
  keeps that.
- **Rope strength:** breaking force at least 4.5 x the line pull (ISO 4308-1, class M5; mobile cranes ISO 4308-2: 3.55 – 5.6).
  A compacted rotation-resistant rope is taken to break at 0.86 kN per mm² of diameter squared; check against a real crane: LTM
  1500-8.1's 25 mm rope at 126 kN gives 0.86 x 625 / 126 = 4.3.

**Two of these are choices of this task, and the plates hang on them.** Finding 14 counted 4 % per sheave and an ordinary 6x36
rope (it breaks at 0.63 kN/mm²). The same cranes counted both ways:

| Crane | Before, 2 % / 4 % per sheave | Now, 2 % | Now, 4 % | Rope safety, compacted rope | Rope safety, 6x36 rope |
| --- | --- | --- | --- | --- | --- |
| AT-40 | 43 % / 41 % | 101 % | 91 % | 5.0 | 3.7 |
| AT-100 | 48 % / 44 % | 103 % | 90 % | 5.0 | 3.7 |
| AT-250 | 36 % / 32 % | 100 % | 80 % | 4.7 | 3.5 |
| AT-500 | 27 % / 23 % | 100 % | 80 % | 4.7 | 3.5 |
| CC-100 | 59 % / 54 % | 108 % | 97 % | 4.9 | 3.6 |
| CC-300 | 48 % / 42 % | 103 % | 84 % | 4.5 | 3.3 |
| CC-750 | 37 % / 31 % | 101 % | 81 % | 4.7 | 3.5 |
| CC-1600 | 33 % / 26 % | 100 % | 80 % | 4.6 | 3.4 |
| KB-20 | 15 % / 14 % | 101 % | 98 % | 4.7 | 3.4 |
| KB-50 | 12 % / 12 % | 102 % | 99 % | 6.3 | 4.6 |
| KB-100 | 11 % / 11 % | 100 % | 96 % | 4.9 | 3.6 |
| KB-200 | 9 % / 9 % | 100 % | 96 % | 5.7 | 4.2 |

(% = what the winch lifts of the load on the hook's plate; the KB cranes now: of the rope hook's own plate. Finding 14's script
does not know two ropes: it counts 52 falls on one and says 54 – 55 % for AT-500, CC-750, CC-1600.)

## The 12 cranes, before and now

"Lifts" = falls x line pull less 2 % per sheave (before: less 4 %, as finding 14 counted it).

| Crane | Plate | Before: falls x pull → lifts | Now: falls x pull → lifts | Rope | Safety | Block |
| --- | --- | --- | --- | --- | --- | --- |
| AT-40 | 40 t | 4 x 4.5 t → 16 t (41 %) | 10 x 4.5 t → 40.3 t | 16 mm | 5.0 | 0.45 → 0.45 t |
| AT-100 | 100 t | 8 x 6.5 t → 44 t (44 %) | 14 x 8.5 t → 102.6 t | 22 mm | 5.0 | 1 → 1 t |
| AT-250 | 250 t | 12 x 8.5 t → 80 t (32 %) | 26 x 12.5 t → 250.3 t | 26 mm | 4.7 | 2.3 → 3.5 t |
| AT-500 | 500 t | 16 x 10 t → 117 t (23 %) | 2 ropes x 26 x 12.5 t → 500.6 t | 26 mm | 4.7 | 4.5 → 9 t |
| CC-100 | 100 t | 8 x 8 t → 54 t (54 %) | 10 x 12 t → 107.6 t | 26 mm | 4.9 | 1.3 → 1.3 t |
| CC-300 | 300 t | 14 x 12 t → 127 t (42 %) | 22 x 17.5 t → 307.7 t | 30 mm | 4.5 | 3.2 → 4.5 t |
| CC-750 | 750 t | 20 x 17 t → 231 t (31 %) | 2 ropes x 26 x 19 t → 760.9 t | 32 mm | 4.7 | 7.5 → 14 t |
| CC-1600 | 1600 t | 28 x 25 t → 417 t (26 %) | 2 ropes x 26 x 40 t → 1601.9 t | 46 mm | 4.6 | 15 → 44 t |
| KB-20 | 2.3 t on the rope, **8 t** on the fixed hook (was 8 t on the rope) | 1 x 1.2 t → 1 t (14 %) | 2 x 1.2 t → 2.3 t | 8 mm | 4.7 | 0.05 → 0.05 t |
| KB-50 | 3.8 t on the rope, **16 t** on the fixed hook (was 16 t on the rope) | 1 x 2 t → 2 t (12 %) | 2 x 2 t → 3.9 t | 12 mm | 6.3 | 0.1 → 0.1 t |
| KB-100 | 13.3 t on the rope, **30 t** on the fixed hook (was 30 t on the rope) | 1 x 3.5 t → 3 t (11 %) | 4 x 3.5 t → 13.3 t | 14 mm | 4.9 | 0.25 → 0.25 t |
| KB-200 | 19 t on the rope, **52 t** on the fixed hook (was 52 t on the rope) | 1 x 5 t → 5 t (9 %) | 4 x 5 t → 19.0 t | 18 mm | 5.7 | 0.4 → 0.4 t |

KB cranes: "block" is the rope's hook; the fixed hook weighs 0.08 / 0.15 / 0.26 / 0.42 t. CC-750 and CC-1600 carry their luffing jib in
the model; its own charts end at 225 and 480 t – the plate's load belongs to the crane without the jib.
