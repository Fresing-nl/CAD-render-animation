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

**Chat / date:** worker (Claude Code on the web, branch `claude/friendly-maxwell-47yco1`), 10–11 Dec 2026. Version
**0.2.456**.

**What changed:**

- **New `core/lifting_multi.py`** (no Blender): shares for 1–3 hooks by statics, 4 or more refused with the picked
  sentence; the live hang for two cranes in one plane and the 3-D hang across hooks (`lifting_hang.solve`, hooks as
  fixed tops, started from the planar / the plan's pose); the load on push-only supports (shares ramp from 0, "Off the
  saddles" where the reaction reaches 0, "Set down" where it touches again); each crane's own checks with its share
  (`Checks.at`); the rows **Tandem limit** (entered per crane + who; none = amber; above = red; no default in the
  core), **Rope off plumb** (entered limit; none = amber) and **Between the cranes** (booms, ropes, hook blocks as
  centre lines against an entered distance); **After the hand-over** (the set-down trap: a crane that let go and takes
  load again = red, in words); the hand-over band (10 cm of hook place moves > 0.3 t) with its warning; events found
  and renamable by id; each crane's worst moment (0348's `search`, moments shared, keys = bar ends + events);
  **propose from the load's poses** (one lead motion per crane per phase + the master Sequence, keys added until every
  rope is within 1° and every hook within 10 cm of its planned place – no key count; a key at every via pose); the recipes "Upend with a tailing crane" and "Tandem: lift, travel, set down";
  three cranes; a spreader beam between two cranes; the sheet's sentences; the plan as data.
- **`core/lifting_hang.py`** (additive): `solve(..., start=, supports=, several_hooks=, tol=)`, `Support` /
  `SupportResult` (push-only), `Hang.supports`, `Hang.residual`, the words for a load between several hooks. With
  supports or several hooks the Hessian keeps the pulling legs fixed across its difference steps (a rope only just
  tight made the search creep: 0.9 s for one moment before, 6–25 ms after). One-hook calls give what they gave.
- **`core/lead_motions.py`** (additive): `to_data` / `from_data` keep a Sequence's events (written only when there are
  any; data without events reads as before), `stops_at_events`.
- **`tasks/0609/MULTI-LIFT-API.md`** on `main` since the first day: the calls, the rows' and warnings' words, what a
  lift item holds (0610's saved fields), the model's limits.
- No saved field, no panel, no button: nothing in `blender/`, no tour stop / PC-check line / guide text (0610–0612).

**Choices made where the brief left room** (the lead may want another):
- The **tandem row is green up to the entered limit and red above** – no amber zone below an entered limit (pick 5:
  "red above it"). It applies through the whole lift, also while a crane carries alone after the hand-over.
- The **supports give way over 5 cm** (`Load.give`; rope stretch and boom deflection that statics does not know) –
  that is what makes the shares ramp. Supports on one line are taken 0.5 m wide and the give is shortened for a tall
  load on a small base (1 cm for the standing column), so the load stands on them. 0611 should say "ramp" beside it.
- The **band** is measured with plumb statics at the played hooks, any carrying hook moved 10 cm either way: for the
  study's column 70–84 % of the slider, up to 7.6 t (the study moved only the tail hook: 73–85 %).
- Joint values are the crane file's **degrees / mm**; 0610 converts to the app's rad / m.
- **Keys also by the hooks' place** (10 cm, `PLACE_TOL`), not only by the rope's 1° (pick 3): where both hooks move
  alike no rope leans, and the load then cut the corner of a planned way by metres (the tester's fault 3).
- **A crane at its slew stop**: a boom at one end of a whole-turn slew range starts at the other end when that is the
  short way; a lift that passes the stop is refused in words that name the crane and its range (the built-in cranes'
  files give ±180° / ±200° – whether a real crane slews on is the file's to say).
- **Problem sentences are not rows**: a moment's colour comes from its rows; "the load tips", "three hooks on one
  line", "does not hang as planned" are in `problems` – 0610 / 0611 must show them with the rows (in the API document).
- A hook's share is **signed** (hooks + supports = the load's mass): below 0 means the rope pulls the hook up, and a
  sentence says so.
- `lifting_set.py`, `lifting_gear.py`, `lifting_path.py`, `lifting_reach.py`, `lifting_zones.py`: not touched, nothing
  needed from them.

**Tested and measured** (4-core web session, Intel Xeon 2.1 GHz; the study's 20 t / 24 m column, CC-300 + AT-100):

| What | Result |
| --- | --- |
| Shares at lift-off | 10.67 / 9.33 t (live and 3-D) |
| Hand-over found | 84.99 % (16 even keys, as the study) |
| Worst moment | crane 1 58 % of its chart (alone, 85–90 %), crane 2 63 % (while it follows in) |
| Ropes off plumb with the proposal | 0.82° at most (19 stretches placed by the 1° / 10 cm rule, 0.36 s to propose) |
| Supports | shares 0 at 0 %, growing in the lever rule's proportion, "Off the saddles" at 2.0 %, "Set down" at 99.4 % |
| One slider step, two cranes (live) | 4.0 ms median, 8 ms max (target ≈ 10) |
| One step with the 3-D hang, same lift | 13 ms median |
| One step, two cranes outside the load's plane / three cranes (3-D only) | 49 ms / 23 ms (the study: ~26 ms) |
| One step with a spreader beam between two cranes | 71 ms median, 161 ms max |
| Worst-moment search, two cranes | 0.85 s; the whole check (events + band + worst, 270 moments) 1.9 s (target ≤ ~4 s) |
| Check, three cranes / with a spreader | 6.4 s / 8.2 s |

- **0611, where the 3-D hang is the live one** (cranes outside the load's plane, three cranes, a spreader): show the
  planned share while the slider is dragged and work the played one out when the mouse rests.
- Tests: `tests/test_lifting_multi.py` (44: statics by hand, the planar hang, the study's numbers, every pick with its
  words, no forbidden word in any sentence, 4 cranes refused, the trap, three cranes, the spreader, events in data both
  ways, the recipes, the plan as data, the slew stop, a load that tips, three hooks on one line),
  `tests/test_lifting_multi_indep.py` (89, by the independent tester: its own loads – a beam on trestles, a vessel,
  a module on three hooks, a skid under a spreader, a gearbox on hooks 1.5 m apart – with its own statics by hand).
  The prototype's 18 tests (`tasks/0573`) and the hang's 53 still pass.
- **Subagents: one, the independent tester** (it did not see the code being written and wrote only its test file).
  All 39 of the author's tests passed when it started; **it found 8 real faults** (marked as failing tests), all
  fixed in the core before the merge – its 89 tests are plain tests now:
  1. the live share was wrong for a steeply tilted load and depended on what was asked before (279 kg instead of
     3,514 kg of 8 t) – the planar hang now looks all round when it has no near guess;
  2. a load turned more than a quarter turn in plan was played upside down – the side is taken from the load;
  3. a via pose was not on the played way (5.5 m off) – keys at via poses + the 10 cm rule;
  4. a boom pointing along its own −x could not follow a sideways move (the slew took the long way round) – see
     "slew stop" above;
  5. a tandem limit of 0 read "none entered" in the row and "entered" on the sheet – one reading (`Crane.entered`);
  6. a leg to a body that is not there gave a traceback – refused in words;
  7. two phases of one name lost one phase's keys – "Move", "Move (2)";
  8. a load that tips (CoG outside its lift points) got no word and its live shares did not add up – three sentences
     and signed shares.
  Its doubts, also taken: three hooks on one line showed green tandem numbers (now "not checked" with the reason),
  `tilt` counted a turn in plan (now only the lean), the spreader's step time was missing in the document.
- GitHub runs: 2 lane runs while building (the second red only on the real-app lead-motions test, because the
  branch was behind `main` – it passes on `main` with this task's three files; so `main` was merged before the full
  run), **1 `[full run]`** (53 of 54 pieces green at once; one piece red on a timing test this task does not touch,
  `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`, 0.475 s against 0.464 s – that one job re-run:
  green; the run took 61 min because GitHub ran few jobs at once that night), the version push (ran **full**, not
  catch-up: 17 min, green), a documents-only merge of `main` (0605's report) and the fast-forward (docs run on
  `main`, release). **The claim: 2 h 40 min of waiting** (11 Dec 00:15–02:56) behind five tasks – the slot was taken
  within seconds each time it came free, also when this session tried every 30 s; it got it trying every ~5 s.

**Open points / follow-up tasks:**
- The 3-D hang is 25–50 ms a step, 70–160 ms with a spreader (its search zigzags along the stiff ropes): fine for
  Check, slow for dragging – see the advice for 0611 above. A faster solver (ropes as constraints) would be a task
  of its own.
- "Not steady between its hooks" (CoG above the line between the lift points) comes from the exact hang: it shows
  at Check, not while two cranes in one plane are dragged live.
- A moment's colour (`Moment.status`) is its rows' worst; problem sentences do not colour it. If the lead wants a
  problem to make the moment red, that is one line in the core – say so in 0610's brief.
- Hooks are fixed points: a rope off plumb is reported, the hook is not pulled sideways and no side load on the boom
  is worked out.
- The upending recipe leaves the load as it hangs at the hand-over (1.6° past upright for the column) and sets it down
  so; a "stand it upright" pose is the planner's own last pose for now.
- In the plan a spreader moves with the load as one piece (the played hang lets it hang as it does).
