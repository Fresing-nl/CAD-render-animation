# 0609 – Multi-crane lift M1: the core (shares across hooks, checks per crane, events, propose from the load's poses)

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
**Started by:** lead, 10 Dec 2026 (study 0573 picked 21:55, all ★ – picks table at the top of
`tasks/0573-study-multi-crane-lift-plans.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/lifting_multi.py`; `core/lifting_hang.py` (additive: a start pose, a
support that only pushes, words for a load held by several hooks); `core/lead_motions.py` (additive: a `Sequence`'s
events kept in its data, stops at the events); new `tests/test_lifting_multi.py` + an independent test file
`tests/test_lifting_multi_indep.py`. Pure Python, no Blender.
**Read, do not edit:** `core/lifting_path.py` (`Checks.at`, `search`), `core/lifting_reach.py` (`hook_to`),
`core/lifting_set.py` (several start nodes), `core/lifting_zones.py` (0349's CLR row). A real bug there: the smallest
fix, named in the report.
**Not:** anything in `blender/`, `props.py`, a window or a button (0610 / 0611); the plan sheet (0612); the 3D page and
the clip (0613); overhead cranes and hoists (0614 / 0615); the mesh clash check along the slider (later, 0572 pick 11);
cranes on a ship (study 0616).
**Running beside it (10 Dec 22:0x):** **0602** (`core/lifting_wrap.py`, `core/lifting_set.py`, `core/lifting_gear.py`),
**0603** (`core/lifting_shapes.py`), **0605** (`core/lifting_own.py`, `core/lifting_gear.py`, `core/lifting_library.py`)
– none of your files. If you find you need a change in `lifting_set.py` or `lifting_gear.py`, put it in
`lifting_multi.py` instead and name it in the report. Whoever merges second merges `main`.

## Goal

The core under a multi-crane lift: from two or three cranes, a load and a few poses of the load, the app proposes each
crane's lead motions and one master slider; at any slider position it gives each crane's share, its own checks and the
new rows (tandem limit, rope off plumb, distance between the cranes), finds the events and each crane's worst moment.
Nothing is drawn yet.

## Background

- Read the report of `tasks/0573-study-multi-crane-lift-plans.md` in full (§1–§6, Open points) and its prototype
  `tasks/0573/` (`multi_lift.py`, `test_multi_lift.py`, `experiments.py`). **The prototype is the design**; its 18 tests
  are your first tests.
- Read 0572a's report (`tasks/0572a-lead-motions-core.md`) for the final names of `Sequence`, `machines_lib`, `Event`,
  `state_at`, `crossed` – the prototype was checked against 0572a's branch at 8d15699, before its merge.
- **Owner's picks (10 Dec 21:55), all ★:** `0573 pick: 1 lift-item · 2 load-first · 3 rope-1deg · 4 played-live ·
  5 entered-75 · 6 found-renamed · 7 band-warn · 8 3-calc-4-refused · 9 row-2deg · 10 now · 11 mobile-first ·
  12 per-crane-plus-combined · 13 dropdown-and-client`. Yours:
  - **2 load-first** – the plan is made by the load's poses, the cranes follow; a crane's lead motion may then be
    touched up by hand, and the check plays what is there (never the plan).
  - **3 rope-1deg** – keys are placed until every rope stays within 1° of plumb (adaptive, between the poses); no key
    count anywhere.
  - **4 played-live** – the share comes from where the hooks really are: the planar two-rope hang live (~8 ms), the
    plan's share alongside it (for 0611's dashed mark), the 3-D hang at Check and at the hand-over.
  - **5 entered-75** – a tandem limit **per crane**, entered, with who entered it; red above it. The core never has a
    default: no limit entered = an amber row that says so. (75 % is what 0611's window offers.)
  - **6 found-renamed** – events found (off the ground, handed over, a rope going slack, set down) with default names;
    the name is data the user may change; the events are the lift's stops.
  - **7 band-warn** – the slider ranges where 10 cm of hook place moves more than 0.3 t, with the warning's words.
  - **8 3-calc-4-refused** – 1–3 hooks calculated; 4 or more refused with the page's sentence: "With 4 hooks the shares
    depend on how stiff the ropes and the load are – statics cannot say. Use a spreader or equaliser, or ask the
    engineer."
  - **9 row-2deg** – a "rope off plumb" row against a limit entered (2° offered by 0611; none entered = amber).
  - **10 now** – the distance between the cranes (booms, ropes, hook blocks as segments) at every moment as a check
    row, like 0349's CLR; the mesh clash stays later.
- 0180's rule stays: the app **computes** the share and compares it with a limit the planner **entered**; it never
  calls a lift safe.

## Do

1. **`core/lifting_multi.py`** from the prototype made proper:
   - shares: plumb shares for 1–3 hooks, 4+ refused in words; the planar hang (live) and the 3-D hang across the hooks
     (`lifting_hang.solve` with fixed tops, started from the planar hang's pose);
   - **the load on its supports** (study open point): before lift-off and at set-down the load rests on its saddles –
     a support that only pushes, so the shares ramp up from 0 and "Off the saddles" is where its reaction reaches 0;
   - each crane's own checks with its share as the load (`Checks.at`); the three new rows (tandem limit, rope off
     plumb, distance between the cranes) with their words and levels; the hand-over band;
   - events found; worst moment per crane (0348's `search`, moments shared between the cranes, keys = the bars' ends
     and the events);
   - **propose from the load's poses** → each crane's lead motions (one per phase, its own joints) and the `Sequence`;
     two recipes as pose makers for 0611: "Upend with a tailing crane" and "Tandem: lift, travel, set down";
   - **the set-down trap** (study §3): every crane that still holds a rope after its hand-over is checked – a tail crane
     that catches the load again is a red row in words, and the proposal lowers it further than the set-down.
   - three cranes (study open point – not prototyped): a 3-hook case and three cranes in one `Sequence`, tested; a
     spreader beam between two cranes, computed and tested.
2. **`core/lifting_hang.py`** (additive): `solve(..., start=None)`; the push-only support; the hang's notes worded for a
   load held by several hooks (an upending load is tilted on purpose – no "CoG not under the middle of its lift
   points"). One-hook results unchanged: the existing tests stay as they are and green.
3. **`core/lead_motions.py`** (additive): a `Sequence`'s `to_data` / `from_data` keep its events (today they are
   dropped); "stops at the events" for a lift (not "After Crane 1 › Lift off"). Data without events reads as before;
   test both ways. If any saved field changes, follow CLAUDE.md section 6 (`tools/compat_fields.py --record`).
4. **Speed** (say which machine): one slider step with two cranes (shares + all rows) ≈ 10 ms; the 3-D hang with a warm
   start for **cranes standing outside the load's plane** (study open point, ~26 ms) – measured; if it is too slow for
   dragging, say what 0611 should do (planar live, 3-D at release). Worst-moment search for two cranes ≤ about 4 s.
   Only the lift's own cranes and load are read (owner's rule, 1 Dec).
5. **Texts for the sheet** (0612 puts them on paper): "Shares from statics with ropes as the plan places them; the
   limit per crane entered by <name>. A multi-crane lift is a planned, directed lift: name the person who directs it."
   No quote from a standard goes into a text in this task (the study's quotes were not read at their source – 0612
   checks them).
6. **The hand-over** `tasks/0609/MULTI-LIFT-API.md` on `main` **early** (`[skip ci]`): the calls, the data a lift item
   holds (what 0610 will save), each row's and warning's words – 0610 / 0611 / 0612 are briefed from it.

## Done when

- [ ] the prototype's numbers again on the core: 10.67 / 9.33 t at lift-off, hand-over at 84.99 %, worst 58 % (crane 1)
      / 63 % (crane 2), ropes ≤ 1° with the proposal – and the support ramp from 0
- [ ] every pick above tested with its words; no limit entered = amber, above it = red; 4 hooks refused; never "safe"
- [ ] three cranes and a spreader between two cranes tested; the set-down trap tested
- [ ] `Sequence` events kept in data, both ways; compat recorded if a saved field changed
- [ ] `MULTI-LIFT-API.md` on `main` early; the independent test file by a helper that did not write the code
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0610 "brief by the lead
      (0609 done)"

## Not in this task

Saved fields, the item, the drop-down, the Client view (0610); the window, the recipes' buttons, the bars (0611); the
sheet (0612); the 3D page (0613); overhead cranes and hoists (0614 / 0615); cranes on a moving ship (study 0616).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
