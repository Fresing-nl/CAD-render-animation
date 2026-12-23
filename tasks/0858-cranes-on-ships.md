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

**Who:** worker · **Model:** Opus · effort High · **Status:** done (merge train) · **Branch:** `claude/blissful-goodall-ox4oku`
**Area:** new `core/lifting_ship.py`, new rows in `core/lifting.py`, tests, `tasks/0858/SHIP-API.md`. **Not:** any file in `blender/`, the sheet, the path check (0833d)

From `tasks/0616/ship_cranes.py` and its tests:
1. How a point on the ship moves: place, speed, acceleration, from today's ship motion (0403) and from a sailing ship's track (0839a).
2. Off-lead and side-lead in the crane's own frame; the load's extra weight for a moment; the chart by wave height. Where a chart already holds the wave height, the factor is not counted twice (the study: C1).
3. The winch: passive unit (stroke, load range, own period), active winch with rope speed ÷ falls, acceleration and reaction time, constant tension. **What it cannot keep up with is worked out, never assumed.**
4. Slew range and no-go areas, also across 360°.
5. The six rows as `Result`s with inputs, formula and status; a missing input gives "not checked", never green.

**A wrong result here is expensive and hard to see. An independent tester** works 30 cases by hand from the formulas and their sources, and tries to get a green row that should not be.
**Done when:** the study's numbers come back (hook ±2.17 m; passive 82 %, active 93 %; the end stops at 1.5 × Rough) · each formula names its source.

**Report** (0858a, 23 Dec 2026, Opus · High: right – the tester found much; web machine, 4 cores)
- **What there is:** `core/lifting_ship.py` (new, NumPy) and the rows C11 – C16 in `core/lifting.py`; how to use them: `tasks/0858/SHIP-API.md`.
  No version: nothing in the app uses it yet.
- **The study's numbers come back:** Rough ±2.17 m, 1.50 m/s, 1.11 m/s² at the boom's tip; active winch 93.3 % taken out (±0.15 m left),
  passive 82.2 %; at 1.5 × Rough active 91.6 % (±1.08 m left), the passive unit runs onto its end stops and makes it worse (−45 %).
- **Time:** the six rows of one moment 0.06 s with compensation off, 0.08 s passive, 0.31 s active, 0.39 s active with a range of rope lengths.
- **Sources.** The mechanics are derived in the code beside each formula and compared with hand calculations; the pendulum's period and the
  falls were also found on a page. HSE HSG221 paragraphs 23, 25, 79 and 189 were read. The study's search excerpts (DNV, EN, API) were not read
  at the source, so nothing rests on them.
- **Independent tester** (a subagent that did not write the code, two rounds; `tests/test_lifting_ship_independent.py`). The formulas held.
  It found **13 ways to a green row that should not be green**, a red one that was hidden, a lean too small and several unclear crashes. All are
  fixed, its cases stay as tests. The worst: the next wave-height column was another boom's; hoisting took no rope speed; a load standing beside
  the tip did not count; numbers of another ship were taken; a swell under the wind sea was hidden in one mean period. C16 now also works out
  the swing for the whole range of rope lengths. Two of its expected values were changed with the interface (`at` must be given; a period is a
  pair). **The fixes of round two were not given to it again** – worth a look by the second AI.
- **Other subagent:** one read web pages for the formulas' sources.
- **Tests:** 98 own cases, 105 of the tester's; neighbouring lifting tests green before the tester's fixes, and in the full run after them.
  One `[full run]` (51434262447), green at the second attempt: the red piece was real-app `startupdate`, over its 10 minutes.
- **For the lead: `startupdate` is at its limit.** Seven other runs that evening took 6 – 9 min for that job, 8.2 on my re-run. It makes the sets
  changed since 0.2.150, so it grows with the tasks: it needs a split or a newer start version.
- **Assumed, said in the code:** 2 % swing damping, 15 % for a passive unit without its maker's number, how a winch catches up, "in step" =
  within 25 % of a period or 2.5 times beyond the swing out of step.
- **Not in it, printed with the rows:** the ship's own surge and sway (the app's ship motion has none), wind on the load, drifting apart, heel from the
  load, water, picking up from the seabed or a quay, starting and stopping the hoist, a swing that heave alone builds up.
- **Open:** in the app's Rough sea C16 is amber for ropes of about 10 to 80 m, because the waves' long periods count too (0858e: is that too often?). The
  wave height typed is not compared with the sea the ship moves in (0858e). The A-frame is left for 0858b, two hooks for 0858f; a least
  boom angle per area was not picked. `ride_trip` with the film's camera leaves waves out: 0858d must not use it for the checks.
