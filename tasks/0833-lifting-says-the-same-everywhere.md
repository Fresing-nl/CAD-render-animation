# 0833 – Lifting: one honest number everywhere (0833a – e, the fix rows of review 0829a)

**Started by:** lead, 22 Dec 2026, from `tasks/0829-review-of-the-week.md`, report 0829a. "Finding n" = that table; proofs and scripts in `tasks/0829/a/`.
**Order:** a now · c now · b after 0813 · d after a and 0813 · e after 0807b, c, d · then 0656a (after a and b)

## For every part

1. Run the finding's own script first and see the fault. Turn it into a test that is red before and green after.
2. Never greener than before without a hand calculation beside it, in the test, with its source.
3. The app never says "safe". Words stay those of the plan's rows.
4. One green `[full run]`, `changes/<part>.md`, the guide line that promised something else, the report with model and effort, queued for the merge train.
5. A file named under "Not" is somebody else's: say what you need there in the report.

---

# 0833a – The gear window and the sheet's list say what the plan says

**Who:** worker · **Model:** Opus · effort High · **Status:** done (22 Dec) · **Branch:** claude/quirky-gauss-s7s2bc
**Findings:** 1, 2, 3, 4 (window and list), 5 · rows A and B
**Area:** `blender/gear_nodes.py`, `gear_window.py`, `lifting_plan.py`, `lifting.py` (`load_changed` only), `core/lifting_gear_list.py`, `core/lifting_set.py`, tests, guide
**Not:** `lifting_rig.py`, `core/lifting_hang.py`, `lifting_path.py` (0813, then b and d) · `ops_gear.py` (c) · how gear looks (0825)
**Beside it:** 0813 is finished and waits for the train; it changes three other places in `lifting.py`. Merge `main` once when it has landed.

**Goal:** whatever shows a rating or a tick (window, dots, the sheet's gear list, 3D page) gives the plan's number for the same load, and never an old one.

1. **One input, one place.** Today `gear_nodes.solve` and `lifting_plan.gear_of` each gather mass, angles and hitch in their own way. Make one function that returns everything `core/lifting_set.rate` needs for a load: mass × contingency, the hang's real angles, the hitch factors, the side-pull share (`derate`), the 3 / 4-leg rule. Both call it. The gear on the 3D page is checked against it.
2. **Contingency** (finding 1): the box of 6 t at 1.3 reads 111 % in all three places.
3. **Angle and hitch round a part** (2): Put on stores the angles and factors it found; `solve` passes them. Try the suspected cases too: a basket at 45 – 60°, a choke tighter than 120°.
4. **A spreader's, beam's or block's own mass** (3) counts for everything above it, in `rate`: 4.9 t under one 5 t leg reads 105 % with SB-10, 150 % with SB-50. A piece without a mass is named, not taken as 0.
5. **Side pull on a shackle** (4) lowers the window's and the list's rating as Put on's words already do. The plan's own row is part b; until it lands the window may be redder than the plan, never greener.
6. **Never an old tick** (5): mass, contingency, the 3 / 4-leg rule, a sling table or a pose changed → the set is worked out again before anything shows it, also with the window closed. What cannot be worked out again shows "not checked", no tick.
7. The same holds in words for: a piece without a WLL (today skipped unsaid), slings and shackles in a lift with several cranes (today never rated, unsaid): one plain line "not checked".

**Done when:**
- [x] a test compares window, list and plan on at least 200 random sets with contingency, wraps, spreaders and side pull: the window and the list are never greener than the plan or the hand rules (`tasks/0829/a/ratings/hand_vs_rate.py`, with spreader mass, baskets and side pull added)
- [x] findings 1 – 5 repeated: the numbers above
- [x] a Claude subagent that did not write it tries to find a green tick that a hand calculation calls red
- [ ] a drag in the window stays as quick as before (say both times) – **not to the letter:** 3.6 ms a step before, 5.1 ms now


## Report (0833a)

**What changed.** One place, the new `blender/gear_rating.py` (`of(load)`), gathers what a set is rated with: mass × contingency,
each sling's angle and pull (at rest as Put on works it out; hung also the hang on the hook, the harder of the two), the hitch
round a part, a shackle's side share, the 3 / 4-leg rule, a spreader's own top slings. The window, the sheet's gear list and Put
on all ask it. `core/lifting_set.rate` counts the own mass of spreaders and hoists for everything above them. A result is kept
under everything it was made from; a drawing asks whether that is still so and shows no number and no tick when it is not.

**The findings again** (web machine)

| Finding | Before (window / list / plan) | Now |
| --- | --- | --- |
| 1 · 6 t × 1.3 on two 5 t slings | 86 / 86 / 111 % | 111 / 111 / 111 % |
| 2 · pipe 1.15 t in one basket, 0.75 t sling | 77 % + tick / 110 / 110 % | 110 / 110 / 110 % |
| 3 · 4.9 t under one 5 t leg, SB-10 / SB-25 / LF-20 / SB-50 | 98 % each | 105 / 120 / 126 / 150 % |
| 4 · 3.6 t, shackles pulled sideways | 6.65 t + tick | 3.33 t, 108 %, red (window and list; the plan's row is part b) |
| 5 · 3 t put on, then 12 t typed | "load 3 t" + tick | red at once, also with the window closed |

**Against the hand.** 1,200 random sets with spreader mass, hoists, hitches and side pull (`tests/gear_hand_0833a.py`, hand rules
written apart from the app): 567 were rated better than by hand before, none now (`tasks/0833/before.py`). 240 random loads in
Blender: list = window, never greener than the plan's rows or the forces of the plan's own hang.

**Drag in the window** (a number of a node, 4 legs, per mouse step, `tasks/0833/drag.py`): before 3.6 ms, now 5.1 ms (median of three runs each on the web machine) – so **about 1.5 ms slower**, still well inside a screen frame. The angles are worked out once the
mouse rests: 10 – 80 ms for most sets, 0.1 – 0.3 s with a spreader, up to 2 s for a few lopsided ones (that solver is not new;
Put on has always taken as long).

**The independent tester** (a Claude subagent) found 9 more green ticks that a hand calculation calls red, all repeated by it;
all 9 are fixed and are tests now: the CoG moved while the load hangs · a library spreader's 1.4 t read as 1.4 kg by Put on
(`core/lifting_snap.py`, outside my list: this line and the beam's order of points) · Leg lengths typed in Rigging · legs flatter on the hook · their shackles · the
hook's own WLL · a removed load's old tick · two slings in one leg with the CoG off centre · the CoG beside the middle of 3 or 4
legs. 

Its second round on the fixed code found more, all fixed and tests now: typed leg lengths under a spreader (76 % and a tick, by hand
130 %) and the shackles there · 4 slings round a part with the CoG off centre (76 %, by hand 107 %) · slings above a tilted frame (94 %,
by hand 102 %) · **a beam straight over its two points read "stands 90°, not rated"** – wrong red on the commonest beam lift, older than
this task. It found no wrong red on 26 ordinary sets. The fixes of the second round were checked by my tests and its scripts, not
by a third round.

**What the window says that the plan does not**
- With 3 or 4 legs the window keeps the plan's number and adds a line, in amber or red, when the CoG beside the middle can put more on
  one leg (by statics).
- The window rates with the sling tables' steps, the plan with real forces: the window can be redder (103 % beside 78 % for two
  chokes with steep legs), never greener.

**Open – for the lead**
1. **The plan's C3 row takes the CoG in the middle** (`lifting_hang.design_force`, not mine): 4.2 t on four 3 t slings with the CoG
   halfway to a corner reads 78 % in the plan, by hand 107 %. Equalised legs the same. For 0833b or d; `lifting_set.most_shares` has the
   statics ready.
2. The plan's stamp (`lifting_rig._key`) does not hold the CoG: moved while the load hangs, the plan's rows stay old without "out of
   date".
3. Slings above rings with legs of their own (0824's open point): no tick any more, "Not checked: the angle of …" – the angle itself
   still has to come from `lifting_snap.place`.
4. Slings and shackles of a multi-crane lift are still not rated – the sheets and Check now say so.
5. The 3D page shows no rating of the gear, so there was nothing to change there.

**Runs:** one `[full run]` (51196513959), green the first time: 165 jobs, 38 min (GitHub was short of runners). Locally the lifting and gear
tests (4,234; one real failure in my new words, fixed; two speed checks failed beside a left-over process of mine and passed on a quiet
machine) and the real app's gear, canvas, settings and wrap tests (158 checks).

**Model:** Opus · High was right. One subagent (the independent tester).

---

# 0833b – A shackle pulled sideways, in the plan

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (26 Dec) · **Branch:** claude/dreamy-cerf-02uzi9
**Findings:** 4 (plan) · row C
**Area:** `blender/lifting_rig.py`, `core/lifting_hang.py`, tests, one guide line
**Not:** the files of 0833a

1. The plan's C4 uses the share a shackle keeps when it is pulled out of its bow's plane: the numbers of Put on (`core/lifting_snap`), read again at their source. One function for both.
2. The row names the shackle, its angle and the share ("pulled 38° sideways: carries 70 %").
3. The box of 3.6 t: C4 says 108 % red, as Put on's 3.33 t does. Straight shackles stay as they were (test on every example set).

## Report (0833b)

**What changed.** The plan's shackle row (C4) counts the share a shackle keeps when its leg pulls it out of its bow's plane.
One sum for Put on and the plan: `lifting_snap.side_pull` (each shackle with its own table when its library file has one). The
row, the side panel and the lift path's line name it: "Shackle A, pulled 46° sideways: carries 50 % of its WLL". Shackles the app
picks itself are picked big enough for it. A hang from lifting eyes made before this is "out of date" once.

**The box of 3.6 t:** C4 was 54 %, ok; now **108 %, red**. By hand: leg 1.4 m, 1 m aside = 45.6°, so 50 % of 4.75 t = 2.375 t;
the leg pulls 2.57 t. Put on's 3.33 t is also 108 %, but by another way: it starts the leg at the shackle's bow (43°, 70 %) and
rates by the sling table's step.

**The numbers at their source.** The makers' sites are blocked from a web session; read through a web search only, not on the page
itself: WAC 296-155-33905 (Washington State) 0 – 5° none, 6 – 45° 30 % off, 46 – 90° 50 % off, over 90° not permitted; Green Pin
45° 70 %, 90° 50 % (from copies of its table, not the maker's own page). They match the table the app had.

**Straight shackles** keep their numbers: checked on the window's cards 2 legs, 4 legs, hoist and spreader.

**`blender/gear_rating.py` (on the "Not" list) was changed, with the owner's OK in the chat (26 Dec):** in 3 of the 6 groups of
0833a's 240 random loads the window became milder than the plan where a leg crosses 5° or 45°. While the load hangs, the window now takes the
harder of the two shares (4 lines).

**Tested** on the web machine: 1,850 lifting tests before that last change, 0833a's and this part's tests after it; the rest by the
`[full run]`. No independent tester (the brief asks for none). The new line in the side panel was not looked at on a picture.

**Open – for the lead**
1. Put on and Hang on the hook use the same leg length from two starts (bow, pin): about 2° apart on a 1.4 m sling. Before the load
   hangs, Put on can still say 70 % where the plan will say 50 %.
2. Crosby gives a stricter table for its largest shackles (over 3 in: 6 – 10° 15 % off, above that an analysis) and says not to
   side load its round pin shackles G/S-213 and 215 (also from the search). The app has one table for all, unless the library file has its own.
3. More than 20° sideways the shackle is still drawn level and square to its leg (`lifting_hook.shackle_at`), so the picture does not
   show the pull the row names.
4. 0833a's open points 1 and 2 (the CoG in the C3 row and in the hang's stamp) are not in this part.

**Runs:** one `[full run]` (51976748253), green: 183 jobs, 37 min; "test suite 25" hung in GitHub's checkout before any test and was run
again by itself, green.

**Model:** Opus · Medium, as the brief asks; right for it. No subagents but one that tried to read the makers' pages.

---

# 0833c – Sling tables: units, and no lost work

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (merge train) · **Branch:** claude/determined-fermat-ekp7yq
**Findings:** 6, 15, 16, 17, 18, 20, 21 and the row label of 22 · row D
**Area:** `core/sling_standard.py`, `core/sling_draft.py`, `blender/ops_sling_tables.py`, `ui_sling_tables.py`, `ops_gear.py` (the Size list), tests, guide
**Not:** `core/lifting_set.py`, `gear_window.py` (a) · new table kinds (0657e)

1. **Units** (6): a table says t, kg or lb and is read as that; no unit, or numbers that make no sense for the unit → refused with a plain sentence. 500 kg is 0.5 t.
2. **Save never writes over something else unasked** (15): the same name with another identity, or another kind of item, asks: Replace · Save under another name · Cancel. New tables get a free name ("My slings 2").
3. **Two people, one table** (16): before writing, the file is read again; newer than what was opened → the same question, naming who and when if the file says it. The version only goes up.
4. **Save a separate table** (17) gives it its own identity; it is never offered as a newer version of the old one.
5. **Automatic** (18) takes the first table in Settings' order, as the text there says.
6. **Sizes** (20): what the Size list offers, the button takes, also from lb and typed values.
7. **Unsaved edits** (21): Open… and New table ask first. A redraw writes nothing to disk.
8. A row's label shows its own WLL (22).

**Done when:** each finding repeated as a test; a folder that is read-only, on a share, or gone gives a sentence; old tables open the same.

## Report 0833c

**What changed**
- **Units (6):** a table is read as t, kg or lb and m, mm or ft; the app shows and saves t and m. Refused in a sentence: no unit, an unknown one, or a load that gives less than 0.5 MPa or more than 1000 MPa in the sling's own section (the built-in EN 1492 slings: 18 – 55 MPa).
- **Save (15, 16):** the file is read again first. Another table or other gear of that name, or your table saved by somebody after you opened it → Replace · Save under another name · Cancel, with when and by whom. New tables get a free name. The version is always the highest of both plus one.
- **A changed name (17)** makes a table with its own identity; it is not offered as a newer version. Two tables an older app saved with one identity and two names are kept apart too.
- **Automatic (18)** takes the first in the list; **sizes (20)** come from the list as exact numbers, a typed one finds its row to 6 figures; **a row (22)** shows its own load, and a label that names another load gives a warning.
- **Unsaved edits (21):** Open… and Start from EN 1492 ask; closing the window keeps the changes until the app quits. A redraw writes nothing (the try-out file is written only when the window opens or a button is pressed).
- A folder that is gone, read-only or refuses the write: a sentence, and the table stays in the window.
- Guide section, function entry, `changes/0833c.md`.

**Tested** – on the 4-core web machine: each finding as a test (`tests/test_sling_tables_0833c.py`, two more files extended); the review's own scripts (`tasks/0829/a/page_sea_tables/`) stop at their first repaired fault, because they rely on it; the later faults are proven by the new tests, not by those scripts. The real app: 16 checks (2 new: the question, Cancel), its picture looked at. Old tables: every earlier sling test passes unchanged. "On a share" was tested as a folder that refuses the write and one that goes away, not on a real network share and not on Windows by hand.

**Runs:** one `[full run]`, green the first time ([51194541548](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/51194541548), 34 min, 175 jobs, much of it waiting for runners). No lane run.

**Outside the named area:** `core/lifting_library.py` (two field names, `saved_by` and `saved_on`, so that they are no "unknown field") and `blender/sling_tables.py` (the "newer table" offer).

**Open**
- `saved_by` is the Windows user name, as in the project lock; it stands in the table's file, which a company shares.
- A table that says "t" but holds kg is caught (1000 x); kg and lb mixed up (2.2 x) cannot be.
- Replace over an item of own gear leaves that item's model file in the folder.
- Two people who press Save in the same second: the later one still wins (no lock on a share).
- Finding 19 (one broken file stops the whole library, `core/lifting_library.py`) is not in this part.

**Model:** Opus · effort Medium – right. No subagent.

---

# 0833d – At sea: say what is left out, and follow the ship

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (26 Dec) · **Branch:** claude/wonderful-galileo-50g954
**Findings:** 7, 8 · row E
**Area:** `core/lifting.py`, `blender/lifting_path.py`, `lifting_plan.py` (the note), the sheet, tests, guide
**Not:** offshore checks and heave compensation (study 0616)

1. With vessel motion on, the plan, the sheet and the gear list say in one line that the ship's motion is not in the numbers, and that an offshore lift needs its own calculation. The sentence exists (`NOT_DONE`) and is never shown.
2. The check along the path takes the clearance over the ship's motion too: worst over a full stretch of waves, with the frame. The example reads 2.96 m red at frame 37, not 3.17 m.
3. Its result is not "out of date" only because another frame is shown.

## Report (0833d)

**What changed**
1. With vessel motion on, one line stands in Lift path & checks, on the plan sheet (page 1 and under the gear list), on the HTML plan
   sheet, on the sheet of a lift with several cranes and under the Lifting gear window's summary: *"At sea: the ship's motion is not in
   these loads (crane use, line pull, slings and gear). An offshore lift needs its own calculation by a competent person."*
2. **Check along the path** works the clearance out with the ship's motion at every moment it looks at: what rides on her deck keeps its
   distance, a quay, a platform or another ship does not. After a short film the waves go on: the 3 closest poses are held over
   2 minutes of the same waves. The row says when that comes closer, and takes it when its colour is worse.
3. The result is out of date after a real change (a part moved, the sea or the strength of the motion changed, motion on or off), no
   longer because another frame is shown. A result from an older version made at sea asks for the check once more.

The plan's drawings and their distances are those of a still sea, whatever frame is shown; a note on the sheet says so.

**Measured** (4-core web machine; the finding's own script `s2_clearance_at_sea.py`, its scene)

| | before | now | measured apart from the app |
| --- | --- | --- | --- |
| Check along the path | 1.60 m red, frame 301 | 1.55 m red, frame 41 | 1.55 m, frame 39 |
| Out of date at frames 2 and 37 | yes | no | |

The brief's 3.17 → 2.96 m does not come back on today's `main`: since 0852l other surfaces count in that scene. The change of colour is
in the new test's scene: before 3.07 m amber, now 3.02 m red; the row for the pose shown, frame by frame, says 3.02 m red at frame 40.
Time of a check: on land 0.17 s before and now; at sea 0.23 s before, 1.9 – 2.5 s now (the 2 minutes of waves; only on the button).

**Tested.** `test_lifting_sea_0833d.py` (7; on `main` 6 of them fail, the seventh – all riding along – was right before) and
`test_lifting_sea_ways_0833d.py` (4: the gap to a quay by hand, two sailing vessels against the places Blender draws, before and after
Build). Locally the path, zones, plan, sheet, several-crane, gear window and at-sea tests. No subagent: the brief names none.

**Left open**
- The loads take nothing of the motion: no tilt of the deck, no heave in the hook load, nothing in the ground pressure (study 0616).
- The load hangs as in a still sea, it does not swing in the check.
- The row under "Now (the pose shown)" is that of the frame shown and changes with the frame; the path's row is the one for the lift.
- When the 2 minutes come closer without a worse colour, the row keeps the film's number and says the other in its words.
- A ship that sails on her line is looked at over the film only; there is no motion after it.

**Runs:** two full runs. 51974156819: red in three guide-search tests, my own new question did not find its section (a line in
`docs/SEARCH-WORDS.md`; I had not run those tests here first). 51979744647: green, after three jobs stopped at their 15 minutes were
run again: two hung at `git fetch`, before any test; the third was `test_tour_clash_5.py`, which also stopped train 0.2.689 twice.
**For the lead:** that file needs cutting again (`vehicle_ride` alone took 194 s there).

**Model and effort:** Opus · Medium was right.

---

# 0833e – Ropes that can carry what the hook's plate says

**Who:** worker · **Model:** Opus · effort High (reeving geometry, 12 crane files) · **Status:** done (24 Dec), waits for the owner's OK on the pictures · **Branch:** claude/fervent-euler-91j62s
**Finding:** 14 · row I. **The owner's choice, 22 Dec 2026: more ropes, not a lower number.**
**Area:** `lifting_model/classes.py`, `equipment.py`, `hooks.py`, `common.py` (heads), `blender/lifting_rope.py`, `core/lifting_reeve.py`, `data/lifting/` made again, tests
**Not:** charts, capacities, joints · the gear library's own blocks (0825c) · the overhead crane

**Today** (`tasks/0829/a/cranes/reeving.txt`): the winch and falls of all 12 classes lift 9 – 54 % of the plate.

1. **Look up how real cranes do it,** at the source: falls, line pull, rope Ø and hook-block weights of three makers' load tables per kind and size (mobile, crawler, loader crane). Write them with links in `tasks/0833/REEVING.md`. Known from the start: the largest loads of a big crane are lifted with a second winch, a second block or special gear, and a loader crane lifts its heaviest loads on a fixed hook at the boom, not on its rope.
2. **Per class:** as many falls as a real block of that size has, the line pull and rope that go with it, two winches or two blocks where real ones have them. Falls × line pull × efficiency ≥ the plate, rope strength ≥ the usual safety factor, both as a test over all 12.
3. **Loader cranes (KB):** a rope with 1 – 4 falls carries its own, smaller hook with its own honest plate; the fixed hook at the boom carries the chart's maximum. Which one hangs there follows the load. With today's winches the four classes would else need 7 – 11 falls; check whether anyone builds that.
4. If a class still cannot reach its plate in a way that exists, its plate shows what the falls carry. **Say which, with the numbers, to the owner** before queueing.
5. Sheaves, head and block get the room for the falls: no rope through steel over the whole range of boom angle and length, hook height unchanged where possible. A project with today's crane keeps its falls until its crane is updated.
6. The hoist's turning drum, the 3D page's rope and the sheet read the new falls. Time per frame before and after (28 falls and more).

**Done when:** the table of the 12 classes with plate, falls, line pull, rope, safety; pictures of AT-500, CC-1600, KB-200 head and block; **the owner's OK on them before queueing**.


## Report (0833e)

**What changed.** The 12 cranes have the falls, winch and rope their hook's plate asks for; AT-500, CC-750 and CC-1600 hang on two ropes
from two winches. The loader cranes have two hooks: the rope's own with its own plate, and a fixed one at the boom's end for the chart's
maximum. The app hangs on the one the load needs (`blender/lifting_hook_choice.py`; By the load / On the rope / Fixed in 8 Lifting plan >
Equipment). With the fixed hook the lift path moves the boom only, and the line pull says "not checked" with the reason. The rope runs
over guide rollers along the boom. The files of all 12 and their list pictures are made again (15 MB). Table, sources and their limits: `tasks/0833/REEVING.md`; pictures: `tasks/0833/e/`.

**Counted how – the owner has to know.** Every plate is reached with 2 % friction per sheave (roller bearings, DIN 15020-1). With the
4 % finding 14 used, the winches lift 80 – 99 % of the plate. The rope's safety of 4.5 and more takes a compacted hoist rope; for an
ordinary 6x36 rope it is 3.3 – 4.6. Both choices come from search excerpts, no maker's document could be opened here.

**No class needed a lower plate,** but the ropes of the loader cranes carry 2.3 / 3.8 / 13.3 / 19 t, not the crane's 8 / 16 / 30 / 52 t.

**What is different to work with**
- The heavier blocks count as load: CC-1600 15 → 44 t, CC-750 7.5 → 14 t, AT-500 4.5 → 9 t, AT-250 2.3 → 3.5 t, CC-300 3.2 → 4.5 t. A real
  crane takes a smaller block for a light load far out; the app has one per crane.
- The fixed hook does not come low close to the truck: 2.5 m above the ground only from about 4.2 / 5.5 / 6.8 / 8.0 m out.
- One hook per crane for a whole film; in a lift with several cranes it is picked by hand.
- The hoist's range is as before, so the drums hold up to 22 layers – more than a real one.
- Charts, joints, hook points and hook heights are as they were. A crane already in a project keeps its rope and block; its line pull
  reads "not checked" and says why (tried with a project saved by the version on `main`).

**Measured** (4-core web machine, one hoist + boom move per frame): CC-1600 2.0 ms with 28 falls before, 1.9 ms with 52 now; KB-200 1.4 ms.

**Tested.** All 12: plate, falls and safety against a formula written apart (`test_lifting_falls_0833e.py`); no rope through steel over
boom angle and length (`test_lifting_rope_way.py`, all 12 by hand with `FRESING_ALL_ROPES=1`; GitHub runs six);
no two solids overlap (`tools/model_overlaps.py`, all 12: 0).

**Subagents.** One independent tester who had not written the code: ten faults, among them a lift with several cranes that took the
fixed hook 0.55 m wrong, and the wrong hook left on after a refused move. All ten are fixed or said in the app, each app fault with a
test (`test_lifting_two_hooks_app.py`). One reader for the makers' documents: none could be opened (their sites are blocked here).

**Left open**
- Cranes made from your own numbers: with 11 of 400 random telescopic cranes the drawn rope touches the second section when the boom is
  fully in and stands at 78 – 85°. None of the 12 does. A made loader crane's rope meets its own truck only where the boom is down in it.
- For the lead: the ground pressure under tracks counts in 8 pieces, up to 1.4 % too little on one track where the pressure ends inside a
  piece (seen on CC-750 with its heavier block; `lifting_zones`, not this task's file). The test now also checks with 160 pieces.
- The demo kit in the private repository was not tried; no function it uses was renamed.

**Runs:** two of all jobs on GitHub: 51447258911 while building (33 red jobs, all from this task: made cranes refused, the tests' clash check
seeing both hooks, the rope's end in the boom head) and the `[full run]` 51463759197, green at the first try.

**Model:** Opus · High – right: new geometry on 12 cranes, two hooks through the app and many clash checks.
