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

**Who:** worker · **Model:** Opus · effort High · **Status:** running (22 Dec) · **Branch:** claude/quirky-gauss-s7s2bc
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
- [ ] a test compares window, list and plan on at least 200 random sets with contingency, wraps, spreaders and side pull: the window and the list are never greener than the plan or the hand rules (`tasks/0829/a/ratings/hand_vs_rate.py`, with spreader mass, baskets and side pull added)
- [ ] findings 1 – 5 repeated: the numbers above
- [ ] a Claude subagent that did not write it tries to find a green tick that a hand calculation calls red
- [ ] a drag in the window stays as quick as before (say both times)

---

# 0833b – A shackle pulled sideways, in the plan

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0813 merged · **Branch:** the session's
**Findings:** 4 (plan) · row C
**Area:** `blender/lifting_rig.py`, `core/lifting_hang.py`, tests, one guide line
**Not:** the files of 0833a

1. The plan's C4 uses the share a shackle keeps when it is pulled out of its bow's plane: the numbers of Put on (`core/lifting_snap`), read again at their source. One function for both.
2. The row names the shackle, its angle and the share ("pulled 38° sideways: carries 70 %").
3. The box of 3.6 t: C4 says 108 % red, as Put on's 3.33 t does. Straight shackles stay as they were (test on every example set).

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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0833a and 0813 merged (`lifting_plan.py`, `lifting_path.py`) · **Branch:** the session's
**Findings:** 7, 8 · row E
**Area:** `core/lifting.py`, `blender/lifting_path.py`, `lifting_plan.py` (the note), the sheet, tests, guide
**Not:** offshore checks and heave compensation (study 0616)

1. With vessel motion on, the plan, the sheet and the gear list say in one line that the ship's motion is not in the numbers, and that an offshore lift needs its own calculation. The sentence exists (`NOT_DONE`) and is never shown.
2. The check along the path takes the clearance over the ship's motion too: worst over a full stretch of waves, with the frame. The example reads 2.96 m red at frame 37, not 3.17 m.
3. Its result is not "out of date" only because another frame is shown.

---

# 0833e – Ropes that can carry what the hook's plate says

**Who:** worker · **Model:** Opus · effort High (reeving geometry, 12 crane files) · **Status:** open – waits: 0807b, c and d merged · **Branch:** the session's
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
