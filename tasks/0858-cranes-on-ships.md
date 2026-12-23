# 0858 – Cranes on a ship's deck (0858a – h)

**From:** study 0616 (`tasks/0616-study-cranes-on-a-ship.md`, section 6: SC1 – SC7, L9b). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** knuckle-boom, boom on a pedestal and A-frame first · a few invented ship cranes with SAMPLE charts · click the spot on the deck, the crane then belongs to that ship · slew range and no-go areas typed, with a button that proposes them · winch modes Off, Passive, Active and Constant tension · an active winch with its own limits · holds against the seabed or a chosen deck · all six new checks · checked on the sea in the scene · ship crane with quay crane allowed, with a clear warning · the splash zone is not calculated and the plan says so.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0858/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

**The plan's words stay:** never "safe". Sentences for the plan that rest on a search excerpt in the study are read at the source first, or left out.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (SC1) | The sums | Opus · High | **now** |
| **b** (SC2) | Kinds and set-up | Opus · High | a, 0813 |
| **c** (SC3) | Invented ship cranes | Opus · Medium | b, 0848 |
| **d** (SC4) | Riding the ship, winch modes | Opus · High | b |
| **e** (SC5) | The lift's checks and the plan | Opus · High | a, d |
| **f** (SC6) | Two cranes of a ship; ship and quay | Opus · Medium | d |
| **g** (SC7) | The passive unit as gear | Sonnet · Medium | a |
| **h** (L9b) | Foundation tools | Opus · High | e |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0858a – The sums

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/blissful-goodall-ox4oku`
**Area:** new `core/lifting_ship.py`, new rows in `core/lifting.py`, tests, `tasks/0858/SHIP-API.md`. **Not:** any file in `blender/`, the sheet, the path check (0833d)

From `tasks/0616/ship_cranes.py` and its tests:
1. How a point on the ship moves: place, speed, acceleration, from today's ship motion (0403) and from a sailing ship's track (0839a).
2. Off-lead and side-lead in the crane's own frame; the load's extra weight for a moment; the chart by wave height. Where a chart already holds the wave height, the factor is not counted twice (the study: C1).
3. The winch: passive unit (stroke, load range, own period), active winch with rope speed ÷ falls, acceleration and reaction time, constant tension. **What it cannot keep up with is worked out, never assumed.**
4. Slew range and no-go areas, also across 360°.
5. The six rows as `Result`s with inputs, formula and status; a missing input gives "not checked", never green.

**A wrong result here is expensive and hard to see. An independent tester** works 30 cases by hand from the formulas and their sources, and tries to get a green row that should not be.
**Done when:** the study's numbers come back (hook ±2.17 m; passive 82 %, active 93 %; the end stops at 1.5 × Rough) · each formula names its source.
