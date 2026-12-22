# 0655 – Slings round a part W4: from a spreader's hooks (0655a – 0655d)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0655a, 0655b, 0655c, 0655d, 0655e

- **The owner's answers to DESIGN §6:** asked one by one 14 Dec 23:3x – 23:5x – Q1 the card "Beam + 2 slings round a part" yes (0655b) · Q2
  a sling > 5° off the plumb = amber · **Q3 a basket across TWO padeyes now – piece 0655e** (a sling node
  with two parents in the gear builder; today a node has one parent – findings first inside the task) · **Q4 lift points
  + slings round a part under one spreader: build it now – row 0656** (brief by the lead after 0655a merged; 0655a keeps
  the two-body hang general enough).
- **Four pieces, not one** (the gear window is busy: 0690 and 0709 run in it).
- **Order:** **0655a now** (`core/lifting_wrap.py`, `blender/lifting_wrap.py` – no running branch; **0657a** adds
  `sling_of`'s node values in the same core file beside you – your functions only, whoever merges second merges
  `main`) → **0655b after 0655a, 0690 and 0709** (`lifting_set.py`, `gear_window.py`, `gear_nodes.py`) ∥ **0655c**
  after 0655a (`lifting_rig.py` only) → 0655d after both → **0655e** the two-padeye basket (after 0655d) → **0656** (the mixed rig, brief later). Each with
  a version (0655a draws the spreader).
- **0584c's rules apply** (they may post-date the draft): never a version number on the branch – `since="next"`,
  `changes/<task>.md`, the claim by `python3 tools/ci_status.py --claim --when-free` in the background, then
  `tools/stamps.py --land`. Where a piece below says "merged with a version" / "no version", that is the land step's
  job (`--claim --no-version` for an API piece that ships nothing visible).
- **Take files from the prep branch with `git show origin/<prep branch>:<file>`; never merge the prep branch.**
- **Running beside it (14 Dec 23:xx – re-check `git for-each-ref` at your start):** 0623b (`ui_maker_workshop.py`,
  `maker_simple.py`, `props.py` FRMaker, `ops_maker_cranes.py`) · 0623c (`maker_cranes.py`, `maker_workshop_draw.py`,
  `ops_maker_workshop.py`) · 0699 (`maker_doors.py`, `core/workshop_doors.py`, `joints.py`) · 0690 (gear window:
  `gear_nodes.py`, `gear_window.py`, `ops_gear.py`, `ui_gear.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_pictures.py`) · 0691 (`lifting_plan.py`, `lifting_path.py`, `core/lifting_sheet.py`) · 0693 / 0715
  (`paths*.py`) · 0695 (`core/web3d_lead.py`, `web/fr_page.js`) · 0702 (sea) · 0703 (`queue.py`) · 0704 (asset picker
  files) · 0706 (backups) · 0708 (`models_listing.py`, `copy.py`) · 0711 (`travel_check.py`, `pick.py`) · 0713
  (lessons) · 0714 (decals) · 0718 (`web3d.py`, `ui_web3d.py` – merging) · waiting: 0700 (`maker_workshop.py`,
  `ops_maker_workshop.py`, `maker_simple.py`, `props.py` `_ws_*`), 0705 (units), 0623d. In a shared file: your
  functions only; whoever merges second merges `main`.


**Was the draft of prep P0655 (`tasks/0655_prep/`, prototype on `prep/0655-slings-spreader`); now the brief.**

> **DRAFT – lead review.** Written by prep session P0655 (14 Dec 2026) from `tasks/0655_prep/DESIGN.md`. The lead turns
> it into `tasks/0655-slings-spreader.md`, fixes models and the order, and gives the start sentences. Owner's questions:
> DESIGN.md section 6 (answers change 0655b's card and 0655a's amber line only).

**Started by:** lead (from P0655) · **Owner's answer behind it:** 11 Dec, 0604 answer 2 ("W4: 0602's core hangs spreader
+ wraps as two bodies, then the window allows it") · **Prep:** `tasks/0655_prep/` (DESIGN, `results/times.json`),
prototype on branch `prep/0655-slings-spreader` – take files from it with `git show origin/prep/0655-slings-spreader:<file>`,
**never merge that branch**.

**Order** (0585 rules – one owner per file):

```
0655a (API, nothing visible)  ──►  0655b window  ∥  0655c Hang on the hook  ──►  0655d visible
```

Nothing saved changes (no `fields.json`, no FORMAT step, no cache). Claim: `python3 tools/ci_status.py --claim
--when-free` (never `--claim` alone).

---

## 0655a – W4 P0: the core and the app's calls

**Who:** worker · **Status:** open · **Branch:** `task/0655a-wrap-spreader-api`
**Model:** Opus · effort High · **Area:** `core/lifting_wrap.py` (additive), `blender/lifting_wrap.py`, new
`tests/test_lifting_wrap_spreader.py`, `tests/test_lifting_wrap_app.py` (additions).

### Goal
0602's wrap hang carries a spreader as a second body; the app's `lifting_wrap.solve` / `put_on` / `balance` use it when
the set has one. The refusals stay (0655b / c lift them) – nothing visible.

### Background
- DESIGN.md sections 2–3 are the contract. From the prototype take `core/lifting_wrap.py`'s additions (`End.top_on` as
  the **last** field, `solve(bodies=)`, `_top_world`, `_leg_top`, `balance(**hang)`, section 11: `spreader_rest`,
  `SpreaderHang`, `from_spreader`, `spreader_plan`, `SPREADER_PLUMB`) and `tests/test_lifting_wrap_spreader_prep.py`
  (rename to `test_lifting_wrap_spreader.py`, keep every check).
- Measured on the prototype (web machine): from a spreader 75–91 ms vs 41–62 ms to the hook, 2 rounds.

### Do
1. The prototype's core, plus: the plumb checks into each path's `rating.checks`; `tops[*]["target"]` `spreader` /
   `shackle`; a shackle between padeye and sling adds its `inside_length` to the leg (planning, DESIGN 3);
   `Result.spreader`.
2. `blender/lifting_wrap.py`: `_setup` returns the plan (0607's `lifting_rig.lookup`), `solve` → `from_spreader` with a
   plan (`hook_over` raised by the spreader), `draw_spreader` (G1 / 0603 shapes, load's rest frame, removed by
   `take_off`), `put_on` draws it, `balance` passes the spreader.
3. Optional one line: a wrap's too-short leg says "Sling A is too short to reach the hook …" (DESIGN 5.4).

### Done when
- [ ] The prototype's 7 checks green under their new names; + a frame (LF-20, 4 padeyes, 2 used) hangs level; + Put on
      with a spreader in the bpy module draws 2 wraps + the spreader (a test: nothing of the spreader inside the load's
      boxes, the wraps' tops at the padeyes ±2 mm)
- [ ] 0602's, 0603's, 0604a's tests unchanged and green
- [ ] Times measured again (same machine kind) in the report; merged with a version

### Not in this task
The refusals, the canvas, the window, Rigging (0655b / c); `core/lifting_shapes.py` (call it).

### Report – 0655a (filled in by the worker)

**Chat / date:** Claude Code on the web, 14–15 Dec 2026, branch `task/0655a-wrap-spreader-api`.

**What changed:**
- `core/lifting_wrap.py` (additions only): the prototype's core (`End.top_on`, `solve(bodies=)`, `_top_world`,
  `_leg_top`, `balance(**hang)`, `spreader_rest`, `SpreaderHang`, `from_spreader`, `spreader_plan`, `SPREADER_PLUMB`)
  plus: `End.top_extra` (new last field – a shackle between padeye and sling lengthens the leg by its inside length;
  the sling's drawn top is that much below the padeye, in line with the leg); `spreader_hang` (the rest place, the
  ends' `top_on`, the top legs and body – shared by `from_spreader` and the app's `balance`); `plumb_checks` → each
  path's `rating.checks` (amber, owner Q2); the sling's top named `spreader` / `shackle`; `Result.spreader`;
  `spreader_plan` also gives `wll`, `height`, `top_nodes`, `extra` (inside lengths: the node's, its item's, else the
  0232 rule). DESIGN 5.4 done: a wrap's too-short leg says "Sling A is too short to reach the hook (… short): choose a
  longer sling, or hang it from a spreader." (`_sling_words`; the only visible change, in `changes/0655a.md`).
- `blender/lifting_wrap.py`: `_setup(with_plan=)` (keeps its 3-tuple for Rigging's call; `WRAP_UNDER_SPREADER` is no
  problem there – the window's `GP.refusal` and Rigging's `wrap_refusal` still refuse, a test says so), `plan_of`
  (0607's lookup; Rigging's `top_length` when the set names none), `spreader_args`, `hook_over_spreader`, `solve` →
  `from_spreader` (`res.plan`, `res.spreader`), `draw_spreader` / `spreader_pieces` (G1's spreader stretched so its
  holes sit at the plan's padeye heights, a top leg per top padeye, the master link on the hook; in the load's rest
  frame, children of the first end's part, tagged `fr_wrap_spreader`), `drawn_spreader`, `take_off` removes them,
  `put_on` returns them under `"spreader"` (`"objects"` stays the wraps), `balance` hangs the spreader too.
- `tests/data/compat/fields.json`: `fr_wrap_spreader` = derived. Nothing saved changes, no FORMAT step.

**Tested and measured** (web machine, 4 cores, venv Python / bpy module):
- `tests/test_lifting_wrap_spreader.py`: the prototype's 7 checks + 4 new (LF-20 with 2 of its 4 padeyes – the diagonal
  – hangs level, beam and frame < 0.5°, the frame turned 21° to its diagonal, legs within 2 %; a shackle between: legs
  +0.1 m, tops "shackle" 0.1 m under the padeye; the plan's inside length and the built-in SB-10; two spreaders / ends
  half under one refused in words) – 11 green.
- `tests/test_lifting_wrap_app.py` + 4: the box beam under SB-10 (2 web slings 1 t × 2 m choked at ±2.0 m, pads) put on:
  2 wraps + Spreader, Top leg 1 / 2, Link drawn, beam tilt 0.24°, each sling's top at its padeye < 2 mm, no plumb
  amber, nothing of the spreader inside the beam's box; Take off removes all; a shackle between; Over the balance point
  under the spreader (A at −2.0, B at +1.7 → level < 0.1°); the window and Rigging still refuse.
- 0602's, 0603's, 0604a–f's and the gear tests unchanged: 1,288 passed (19 files, `-n 3`).
- Times (median of 5, the prep's script cases): pipe Ø610 2 round slings – to the hook 48 ms, **from a spreader 70 ms**
  (prep: 62 / 91); box beam 2 web slings – 34 / **61 ms** (prep: 41 / 75); 2 rounds each. In the bpy module: Put on
  under SB-10 576 ms (solve + 2 wraps + 4 spreader pieces drawn), Over the balance point 1.15 s.
- Looked at one small Cycles render of the put-on beam (not committed): the SB-10 level over the beam, the slings
  straight down from its padeyes, the top legs to the link.

**Runs:** 3 full / catch-up runs, merged as **0.2.560** (15 Dec). (1) `[full run]` red only in `test_stamps_breaker.py` – the date rolled past midnight; `main` already had 0695's fix, so `main` was merged in. (2) `[full run]` 49426559568 green after one "re-run failed jobs" of real-app `names` (Ctrl+S file-name dialog, not this change). (3) the catch-up 49492237202: `test_step_kinds_0585g` dump (lay set's Build; passed locally in 2 min) green on the first re-run, `test_drag_is_no_slower_with_the_plan` (0.451–0.453 vs ~0.446 s) on the second. Then a merge of main's task files only and the fast-forward.

**Open points:**
- The spreader is drawn with its plain own shape even for an own spreader with a model (0607): 0655c draws Rigging's
  with `_draw_own_model`; the window's drawing could use it too (0655b).
- A shackle between padeye and sling is counted in the leg length but not drawn here (0655b / c draw shackles).
- Top legs are drawn as 16 mm wire unless the set names legs above the spreader.

---

## 0655b – W4 P1: the gear window allows it

**Who:** worker · **Status:** done (0.2.565, 15 Dec) · **Branch:** `task/0655b-wrap-spreader-window` (built on `claude/task-0655-slings-spreader-a79xy2`)
**Model:** Opus · effort Medium · **Area:** `core/lifting_set.py`, `core/gear_points.py`, `blender/gear_window.py`,
`blender/gear_nodes.py`; their tests (`test_gear_points.py`, `test_gear_layout.py`, `test_gear_window_wrap.py`,
`test_lifting_set.py`).

### Goal
In the Lifting gear window a sling round a part may hang from a spreader's padeye; Put on the load draws the slings and
the spreader; the spreader's node shows its use.

### Do
1. `wrap_refusals` without `WRAP_UNDER_SPREADER`; `spreader_plan`'s refusals in `problems(solving=True)`;
   `gear_points.refusal` without `UNDER_SPREADER`. `gear_layout.decide` follows by itself – its test changes.
2. `put_on_wraps` draws the spreader (`lifting_wrap.draw_spreader`); a spreader over its WLL red in the words.
3. Node dots: the spreader's use %; the padeye-plumb amber on the end's dot.
4. (Owner's question 1) the card "Beam + 2 slings round a part" in `ROUND_TEMPLATES` (SB-10, two web slings 1 t × 2 m
   choked, pads).

### Done when
- [x] The four refusal tests now prove the opposite (allowed, put on, drawn); two spreaders / ends half under it are
      refused in words
- [x] `test_gear_window_wrap.py`: a set under SB-10 picked, Put on, the spreader drawn, Take off removes it
- [x] Merged with a version

### Not in this task
`lifting_rig.py` (0655c); lift points + round parts in one set (0656, still refused).

### Report – 0655b (filled in by the worker)

**Chat / date:** Claude Code on the web, 15 Dec 2026, branch `claude/task-0655-slings-spreader-a79xy2`; merged as
**0.2.565**.

**What changed:**
- `core/lifting_set.py`: `wrap_refusals` no longer says `WRAP_UNDER_SPREADER` (the constant stays, unused, for older
  callers); it says `core/lifting_wrap.spreader_plan`'s refusals instead (two spreaders; some ends under it and some
  not) – so `problems(solving=True)`, the canvas (`gear_layout.decide`) and the window say them in one wording. New
  card set `beam_round_part_set` / `BEAM_ROUND` = "beam 2 round part" in `ROUND_TEMPLATES` (owner's Q1: SB-10, two web
  slings 1 t × 2 m choked, pads).
- `core/gear_points.py`: `refusal` without `UNDER_SPREADER` (constant removed); `core/gear_layout.py`: docstrings only.
- `blender/gear_window.py`: `WrapPut.spreader` (the spreader, top legs, link that `lifting_wrap.put_on` draws);
  `spreader_carries` / `spreader_words` – the load + gear below the spreader against its WLL: red over it, amber from
  80 %, first line of the Put on words (said, still drawn – as a lift-point set below its load is).
- `blender/ops_gear.py`: the card "Beam + 2 slings round a part" (picture: the 2-eye spreader beam).
- Node dots: nothing new needed – once the refusal went, G1's `rate` gives the spreader its use % (0.85 t beam: 8.5 %
  of SB-10), and 0655a's plumb amber is in each path's checks, so `gear_nodes.rated` puts it on the end's dot.
- `blender/lifting_wrap.py`: one docstring line. `docs/guide/130-lifting.md`: the card in step 1, the last paragraph
  says slings may hang from a spreader (0655d writes the section "From a spreader" with its picture).

**Tested:** turned round: `test_gear_layout.py::test_round_parts_below_a_spreader_are_allowed` (drop, spreader in
between, a sling moved under one – allowed; half under and two spreaders refused in words, on the canvas and in the
core), `test_gear_points.py::test_round_parts_under_a_spreader_are_allowed`, the card in `test_the_round_part_templates`,
`test_lifting_wrap_app.py` (window allows, Rigging still refuses until 0655c). New in `test_gear_window_wrap.py`: the
card; the box beam under SB-10 – both spots clicked, Put on: 2 wraps + Spreader / Top leg 1 / 2 / Link, tilt < 1°,
the spreader's dot 8.5 %, the ends green, Take off removes all; a spot 0.6 m off its padeye: amber "off the plumb" on
A's dot; a 0.8 t spreader: red "The spreader carries 0.8x t – more than its WLL 0.80 t"; ends half under: refused at
Put on. Locally: the lane's 31 pytest files 759 passed; real-app gear 51/51, gear_end 15/15, wrap 32/32, gearnodes
45/45 (unchanged scripts). Put on under SB-10 in the window: see `TIMES` (bpy module, ~0.6 s as 0655a measured).

**Runs:** 2. `[full run]` 49622611912: two timing flakes only (`test_drum_side_0409_independent` wind speed 1.545 s vs
1.5 s – red on `main` the same hour; `test_lead_dropdown` 5.8 ms vs 5.0 ms) – one "re-run failed jobs" green. Land
23a59ef: run 49626488604 ran as **docs** (main had brought only task files) – green; then a merge of a queue-only main
commit and the fast-forward (7f9ff28).

**Open points:**
- Under a spreader the core's "leans along the part … or use a spreader" amber can show next to the plumb amber; its
  advice "use a spreader" reads odd when there already is one (core words, 0655a's file) – the lead may want 0655d or
  0657a to reword it.
- The spreader is drawn with its plain own shape even for an own spreader with a model (0655a's open point stays).
- Merge train: CLAUDE.md on main still says "until the lead's switch-over" – the queue + claim way was used.

---

## 0655c – W4 P2: Hang on the hook with a spreader

**Who:** worker · **Status:** done (0.2.571) · **Branch:** `claude/epic-cray-icv9pw`
**Model:** Opus · effort Medium · **Area:** `blender/lifting_rig.py`, `tests/test_lifting_wrap_rigging.py`.

### Do
1. `wrap_refusal` without `WRAPS_SPREADER`; `_solve_wraps` with a spreader: `used["spreader"]`,
   `used["spreader_rest"]` (the lift-point path's keys – 0607's own-model drawing works unchanged).
2. `_draw`: after `LW.draw`, the top legs (`at_hook`), the master link and the spreader on the hook object.
3. `_wrap_results`: the spreader's C4 row, the top legs' rows, `rigging_mass` with the spreader; the plan's gear list
   names it.

### Done when
- [x] `test_lifting_wrap_rigging.py`: the box beam under SB-10 HUNG, 2 wraps + spreader drawn, both slings < 1° off the
      plumb, C4 rows green, Set down / Remove take the spreader off; an own spreader (0607) is drawn with its model
- [x] `WRAPS_MULTI` still refused; merged with a version

### Report – 0655c (filled in by the worker)

**Chat / date:** Claude Code on the web, 15 Dec 2026, branch `claude/epic-cray-icv9pw`; merged as **0.2.571**.

**What changed:**
- `blender/lifting_rig.py`: `WRAPS_SPREADER` gone; `wrap_refusal` asks `core/lifting_wrap.spreader_plan` (two
  spreaders etc. still refused, `WRAPS_MULTI` / wraps + lift points unchanged). `_solve_wraps` with a spreader uses
  `LW.spreader_args` + `from_spreader` and keeps `used["spreader"]`, `used["spreader_rest"]`, `used["plan"]`.
  `_draw`: the spreader, master link and top legs on the hook object (an own spreader with its model, 0607's
  `_draw_own_model`). `_wrap_results`: the spreader's C4 row (load it carries vs its WLL), the top legs' rows (1 leg /
  2-leg / 3–4-leg as the lift-point path), the own-gear rows; the plan's gear list has the spreader's row.
- `rigging_height` counts the slings round a part (before: 0 → "Above the load" left no room for the rigging, the beam
  hung 2.1 m into the ground); `ops_lifting.py`'s Above-the-load words follow.
- `lifting_wrap._setup` and `core/lifting_set.wrap_refusals` pass the project's `lookup` (an own spreader copied into
  the project was refused: "no bottom padeye 1").
- Guide 130-lifting: two sentences; `changes/0655c.md`.

**Tested:** `test_lifting_wrap_rigging.py` 12 (5 new: beam under SB-10 – tilt 0.24°, slings 0°, spreader use 8.5 %,
follows the hoist, gear list, Set down, Remove –; top legs rated + a sling off the plumb amber; own yoke drawn with its
model; Above the load leaves room); 9 nearby files 244 passed, 11 more 211 passed. Hang ~0.75–0.85 s on 4 cores.
**Runs:** 1 `[full run]` green first time (49643840730), the catch-up ran full and green (49661091369), no re-runs.
**Subagents:** none (small change, one file).

**Open points:**
- `gear_layout.decide` / `GP.refusal` still call `wrap_refusals` without `lookup`: an own spreader copied into the
  project may still be refused in the window's canvas (not in Rigging).
- The gear list calls the spreader "Spreader" (WLL, mass), not its item name (SB-10 / own name).
- "Leans along the part … or use a spreader" can be said under a spreader (0655b's open point).
- Above the load now also lifts the pipe tour set / PC check `lifting.wrap` by the slings' height (the pipe hangs
  at the clearance): 0655d should look at its picture.

---

## 0655d – W4 P3: visible

**Who:** worker · **Status:** done (0.2.590, 16 Dec) · **Branch:** `claude/stoic-shannon-2kgxgu`
**Model:** Sonnet · effort Medium · **Area:** `blender/tour_sets/lifting_wrap.py`, `pccheck/lines/lifting.py`,
`core/functions/lifting.py`, `docs/guide/130-lifting.md` + `docs/img/`, `docs/SEARCH-WORDS.md`,
`tests/data/guide_questions.json`, `tools/ui_test_wrap.py`, `tests/data/tour_versions.json`.

### Do
1. Tour stop `lifting_wrap_spreader` in the set `lifting_wrap` (no new model: the box beam of `test_wrap.step` under the
   built-in SB-10, two web slings 1 t × 2 m choked at ±2.0 m, pads, on the AT-40); `since=`, the set's `changed=`,
   `tools/tour_versions.py --record`; 0 clashes (`test_tour_clash.py`).
2. PC check `lifting.wrap_spreader` (Full, after `lifting.wrap`), the same steps, a CPU still.
3. Function entry (lead's pick: new `lifting.wrap_spreader`, recommended), its guide anchor and section "From a
   spreader" with a picture (`tools/guide_screens.py`), a search word, a guide question (top 3).
4. `ui_test_wrap.py`: the card, Put on, Hang on the hook – its `META["checks"]` raised.

### Done when
- [ ] Tour stop, PC-check line, function entry, guide, real-app test green on GitHub; merged with a version
- [ ] Report: what the owner should look at on his PC (the stop's picture: the beam level under the SB-10)



### Report – 0655d (filled in by the worker)

**Chat / date:** Claude Code on the web, 15–16 Dec 2026; merged as **0.2.590**.

**What changed:** new tour set + stop `lifting_wrap_spreader` ("Lifting: slings from a spreader"; a set of its own, since a stop's camera belongs to its set's build – same model `test_wrap.step`, the box beam under SB-10 on the AT-40, 0 clashes); PC-check line `lifting.wrap_spreader` (Full, order 247, a CPU still); function entry `lifting.wrap_spreader`; guide section "Slings round a part from a spreader" (`lifting-wrap-spreader`, picture `docs/img/gear_wrap_spreader.png` made by `ui_test_wrap.py`; the spreader paragraph moved there from "lifting-wrap"); search words + one guide question; `ui_test_wrap.py` 15 → 20 checks (second load, the card, two clicks on the beam, Put on draws 2 slings + spreader/legs/link, Take off); frozen dumps rewritten.

**Tested:** tour stop Go + check, `test_tour_clash`, PC-check line locally (OK, 6.7 s: card to Put on 0.84 s, hang 0.67 s), real-app wrap 20/20, user-guide and search tests, precheck.

**Runs:** 2 full runs + the catch-up. Run 1 red: stop title longer than 32 characters (my local run had skipped that test – fixed). Run 2: real-app `switch` red once (known flaky), one re-run green. Catch-up green; the land merge conflicted only in the frozen dumps (regenerated). Main's run green.

**Open points:** `tests/test_pccheck.py` two heavy tests fail under xdist on main too (circular import, order-dependent). **For the owner's PC:** open the test tour stop "Lifting: slings from a spreader": the beam should hang level under the SB-10, each sling straight down from a spreader padeye.

---

# 0655e – Slings W4 P4: a basket across two padeyes (lead's brief, 14 Dec)

**Who:** worker · **Status:** running (21 Dec) · **Branch:** `claude/compassionate-maxwell-xuw94r`
**Model:** Opus · effort High · **Area:** `core/lifting_wrap.py` (a basket whose two legs end on two tops), the gear
builder's node rule (`core/lifting_set.py`, `core/gear_layout.py`, `blender/gear_nodes.py` – a sling node with two
parents), `blender/lifting_wrap.py`, `blender/lifting_rig.py`, tests, visible bits.
**Findings first (≤ 1 h):** what a second parent changes in the set's format (`lifting_set` saves nodes with one parent
– a new field, additions only, an old set reads the same), the canvas drawing (one node, two lines up), the solve (the
sling slides round the part until both legs share the load – friction rule from 0602).
**Goal:** under a spreader (or two hooks of one block) one sling round a part with a leg up to each of two padeyes;
Put on the load and Hang on the hook draw and rate it. **Done when:** the box beam under SB-10 in one basket across two
padeyes hangs level, both legs within 2 % of each other; an old set opens unchanged; a real-app test; report.

### Findings and design (0655e)

- **Format:** a second link into the sling's node, both links with `in` 0 / 1 (which end of the sling). `in` existed
  already (a spreader's top padeyes), so there is no new field and the version stays 1.0; a set without it is read,
  written, rated and hung as before. An older app says "Two ways meet again …" for such a set and does not hang it.
- **Canvas:** drew two lines up without a change; the node rule is in `lifting_set._sling_across_problems` (two ways
  at most, round / web sling, only a basket round a part under it, two different bottom padeyes of ONE spreader).
- **Solve:** each leg leaves the part where its own padeye pulls it. The sling's middle is put where the part hangs
  level (`End.mark`) and stays there; the legs may differ by e^(μα) (0602), past that the sling slides (`_slide`,
  `End.split`) until friction holds – or it is said that it slides out / the load would roll over. When it is the
  load's only sling, each leg goes to the hang as its band's two edges, so the band's width holds the part level.
- **"Two hooks of one block"** (the goal's other case): no crane block with two hook points exists in the app; both ends
  on one hook is today's basket. Not built, refused in words.

### Report – 0655e (filled in by the worker)

**What the owner can do now** (8 Lifting plan > Rigging > Lifting gear…): one round or web sling round a part, one end up
to each of two padeyes of the spreader – select the part's end on the canvas, Hitch > **2 padeyes** (Choke / Basket
bring it back). Put on the load and Hang on the hook draw and rate it. From the card "Beam + 2 slings": Remove the
second end and its sling first, then 2 padeyes. Own card: not made (not asked).

**Measured on the web machine (4 cores), the 5 m box beam under SB-10, 6 m web sling:** hangs level (tilt 0.0°), legs
5.45 / 5.45 kN (0 % apart; the brief: 2 %), 0.2 s; rated as a basket at the legs' ~40° (1.4). SB-10's padeyes are 4 m
apart: the words say amber (legs > 5° off the plumb, one place holds the part). Old sets: 145 results the same bit for
bit as on `main` (the tester's comparison), and a test.

**Independent tester** (one subagent, did not write the code; brief: break it). Six faults, all fixed, each with a test
in `tests/test_lifting_across.py`: two slings accepted 5.0 : 1 where friction holds 2.2; a slide that went too far called
a hanging load "would roll over"; a hang taken before it had come to rest; a slope along the part read as a roll; the
shackles of such a sling counted too low with three drops or more (0.44 instead of 0.65); "needs at least 1.11 m" said to
a 1.11 m sling. What held: its own statics solver, ~2,300 random edits of a set, the rating of single slings.

**Tests:** 38 new ones in two files (the core; Blender with the buttons, save + reopen, gear list), the real-app test
`wrap` goes on with the button and Put on the load (28 checks), PC-check line `lifting.wrap_across`, tour set and stop
"Lifting: a sling on two padeyes" (0 clashes), guide section with a picture from the real app.

**Runs:** the first `[full run]` had two red pieces: real-app `quiet` (the redo panel, a known flaky one, not this
task's) and `test_tour.py`'s time box of a quarter of all tour sets – 102.0 s against 102.0 s on a slow runner; the clock
counted, not the work. That box now reads the clock on the yardstick, as the clash box does since 0745b; the limit is
as it was. Proved: passes on the web machine (then ~1.8 x slower than the yardstick's), fails with every set made
twice as slow (182 s on the yardstick). The new set takes 3.4 s.
Second `[full run]` 50909861603 green (161 jobs, 13.8 min). Landed as **0.2.620** (22 Dec 2026): the merge of `main` had
conflicts in `tests/test_tour.py` (two new sets' times, both kept) and the two dumps (written again), so GitHub ran it
full once more: 50946548909 green (162 jobs, 11.0 min). Release run 50948346210 green: published, an installed old
version updated itself to it, offered to the apps. Three hours in the queue for the version number.

**Left open / known**
- A single sling holding a part on padeyes much wider apart than the part is touchy: a CoG 1–3 cm beside the middle
  tilts or rolls it. That is so in the model (balance checked by the tester), and the words say it.
- An awkward case (an L-shaped part, two slings of unlike length) can take 5–11 s; a plain one 0.2 s.
- Older than this task, not changed: with three or more **shackled** drops a normal drop's shackle and sling count a
  third of the load, while the words say two carry – a point for the lead (it reads milder than the unshackled set);
  a sling wound twice round a part is drawn 0.12–0.17 m too long.
- Two hooks of one crane block: no such block in the app, not built. Lift points + round parts in one set: 0656.

**Model:** Opus · High was right (statics with friction; the author's tests passed while six faults were still in).
