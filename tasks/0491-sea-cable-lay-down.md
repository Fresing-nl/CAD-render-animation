# 0491 – Sea cable: the lay-down after the let-go lays a bight, not a fold (0486 F5 + 0408's open point 2)

**Who:** worker · **Status:** done (0.2.353) · **Branch:** `task/0491-sea-cable-lay-down`
**Started by:** lead, 4 Dec 2026 03:0x (0486's proposed fix task 3; the cable-lay line is the owner's main goal) ·
**Model:** Opus · effort High
**Area:** `blender/paths.py` (`_lay_down` ~2391, `_refresh_let_go` ~2683), `blender/paths_sea.py` if needed,
`core/catenary.py` (the PILED shape near / on the seabed), their tests.
**Not:** `core/spool.py` (0489), `blender/spool.py` / `props.py` `FRSpool` (0492), `rebake.py` / `animation.py` (0493 –
F6's false warning is theirs; do not change `_write_tight` / `_bake_steps` for it), the sea itself (0402: `core/sea.py`,
`surroundings.py`), vessel motion (`core/vessel_motion.py`).

## Why

0486 F5: in the Learn window's set "A cable on a moving part" (`test_moving.step`), from frame ~270 to the end the cable
on the seabed folds into a square hook – 79° over 50 mm, a bend radius of about 36 mm on a 120 mm cable, where the set
promises nothing under 10 × the diameter (1.2 m). 854 of 982 segments are shorter than 1 mm: points pile up on one
spot. Cause (code read): the let-go plans its lay-down once (`_lay_down`: a 9.33 m slide); afterwards the sheave it
still hangs from goes down to the seabed, the solve becomes PILED (more cable than depth + flat distance), and
`core/catenary`'s PILED shape hangs straight down, so with no height left the extra cable is drawn as points on one
spot. This may be 0408's open point 2 (the lay-line fold) in another form.

## Read first

`tasks/0486-cable-line-independent.md` row F5, "What worked" (the sea cable from calm to Bft 12 – must stay so), "Open
points"; scripts `tasks/0486/s10_*`, `s11_*`, `s12_*`, `s21_*` and picture `moving_end_fold.png`; 0408's report (open
point 2) and 0248's (the learning set's promise); `core/catenary.py`'s solve states.

## Do

1. **Reproduce** F5 with 0486's scripts (bend radius and segment lengths per frame, frames 230–289) and 0408's open
   point 2's case; say whether they share a cause.
2. **Fix:** a hang-off that reaches the seabed lays its extra length as a bight along the seabed (in the lay direction,
   or the way the cable already lies) no tighter than the cable's smallest bend radius (or 10 × d when none is set);
   no piled points; the change from hanging to lying is smooth over frames (no jump).
3. Keep 0486's "what worked": the sea cable at still / calm / rough / Bft 8 / 10 / 12 with vessel motion (hang moves ≤
   0.04 m a frame beyond the horn), Build 0.11–0.17 s, undo / redo, save / reopen, model update.
4. **Tests:** the learning set to its end – tightest bend ≥ the smallest bend radius, no segment under d / 4 on the
   seabed, no frame-to-frame jump over the seabed; a PILED case in `core/catenary` alone.
5. Guide: only if a message or a setting changes.

## Done when

- [x] F5 fixed (numbers before / after: tightest bend, shortest segment, frames 230–289); 0408's open point 2 fixed or
      named with its cause; the sea-cable numbers of 0486's "What worked" unchanged (named machine)
- [x] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (Learn… → "A cable on a moving part" → play to the
      end: the cable lies on the seabed in a smooth bight)
- [x] TASKS.md: this row done; the Flex + Paths lane line updated

**Running beside it now (lead 4 Dec 03:0x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.343): **0482** `blender/ui.py` (the 1 Import and 2 Structure headers), `ui_motion.py` (the
  "Explodes:" line), `house_import.py`, new `blender/panel_cache.py`, `pccheck/stress.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml` · **0350b** `blender/build.py`,
  `logic.py`, `materials.py`, `rule_sets.py`, `handlers.py`, `gcode.py` · **0362** `blender/animation.py` (2 lines),
  `assets_scene.py`, `cameras.py`, `lock.py`, `ops_people.py`, `ops_surroundings.py`, `people.py`, `person_rig.py`,
  `props_place.py`, `props_scale.py`, `surroundings.py`, `core/surroundings.py`, `pccheck/assets_test_pack.py` ·
  **0304** `blender/lesson.py`, `lessons/`, `ops_learning.py`, `tour.py`, `ui_lesson.py`, `ui_tour.py`,
  `hub_progress.py`, `tools/ci_real_app.py`, `tools/ui_test_lesson_basics.py`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json` · **0487** (after 0385) `tests/test_update_reuse.py`, `decals.py`,
  `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py`
- this wave (lead 4 Dec): **0488** `blender/joints.py` (+ `build.py` `ensure_bases` and `logic.py`'s tree cache –
  both after 0350b has merged) · **0489** `core/spool.py` · **0490** `blender/lifting.py`, `lifting_rig.py`,
  `lifting_path.py`, `lifting_zones.py` (the plan sheet's red row only), `ops_lifting.py`, `ops_lifting_rig.py`,
  `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `core/lifting_hang.py` (only if needed) · **0491**
  `blender/paths.py`, `paths_sea.py`, `core/catenary.py` · **0492** `blender/spool.py`, `ui_spool.py`, `props.py`
  (`FRSpool` only) · **0493** `blender/rebake.py`, `animation.py` (after 0362 has merged) · **0494**
  `blender/project_lock.py`, `project_name.py` · **0495** `blender/cylinders.py`, `ops_cylinders.py`, `ui_motion.py`
  (the Cylinders sub-panel only; after 0482 has merged) · **0496** `blender/updates.py`, `ui_settings.py`,
  `ops_locations.py`, `first_setup.py`, `welcome.py` · **0497** `blender/lock.py` (after 0362 has merged),
  `context_menu.py`, `ui_topbar.py`, `ops_tour.py` (the tester entry's label only), `ui_tour.py` (the stops panel's
  `poll` only; after 0304 has merged)
- findings only, no shared file: studies **0480**, **0481** (done, pages wait for the owner's picks); **0483–0486**
  done. Lifting G2 (0458) is briefed after 0478's picks and after 0490.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 4 Dec 2026.

**What changed:**
- **F5 and 0408's open point 2 had one cause:** the catenary's touch-down always lay ON the lay line, so a hang-off
  beside the line met it at a corner (0408: 18.9°; at the end of F5, with the sheave flat on the seabed 0.5 m beside the
  line, 90°). On top of that, after the let-go: the free bend off the sheave was cut by the seabed (a 20–90° corner
  where the sheave came down onto it), the hang's ~850 points were spread over a hang of 2 mm (piled), and the hang's
  bottom bent at the catenary's own a (a few cm).
- `core/catenary.hang(turn_r=)`: from the touch-down the cable on the seabed turns by φ on the radius `turn_r` onto
  the lay line (closed form: tan(φ/2) = η / (X + √(X² + η(2R − η)))); the solve keeps the length; `points` / `bight`
  draw the arc, then the straight (and a PILED cable's bight after the arc). `turn_r` 0 gives exactly the old answer.
  `paths_sea` passes the cable's smallest bend (10 × Ø when none is set) for every sea moment.
- From a wheel let go (`land` False): the free bend may come down onto the seabed itself, keeps settling (no "lands
  after 8 rounds"), and leans down only as far as the room under the sheave lets it turn – it bends along the seabed as
  the sheave comes down onto it. The hang's bottom bends no tighter than the smallest bend, eased in with the settle
  (`paths_sea._settled_bend`, the settle's own share; a probe at a share gives the same as the frame with it).
- `paths_sea.solve`: the hang's points stay ¼ Ø apart (`spread_hang`, `SPREAD` 0.26 × Ø, at least 5 mm); a short hang
  lends the rest to the seabed part after it.
- Speed: the arc's bisection runs on plain numbers for ≤ 8 moments and with fewer, cheaper rounds for many
  (`ARC_ROUNDS` 44: 2e-12 of a).
- `_lay_down` itself is unchanged. Its forward slide now stops at 6.6 m (was 9.3 m): with the extra length no longer
  hidden in the hook, its first one-for-one step lands where the sheave has come back over the horn (the same rule as
  before – the old run only got past it inside the flicker band), so it bisects to that point; the 3.5 m left lies in
  the bight next to the touch-down (3.16 m sideways, R ≥ 1.8 m; 0248's test's "not a loop" bound is now that bight's
  own reach, BIGHT_EASE × r_min × (1 − cos 140°)).

**Tested and measured** (4-core web machine; learning set "A cable on a moving part" = `test_moving.step`, sea CALM,
15 m deep, as `paths.set_up_moving_model`; vertex radii of the drawn cable from the touch-down on):

| Frames | | Tightest from the touch-down | Shortest piece on the seabed | Pieces < ¼ Ø | Largest corner | Largest move a frame |
| --- | --- | --- | --- | --- | --- | --- |
| 230–231 (before the let-go) | before | 0.372 m | 18 mm | 3 | 2.9° | 0.062 m |
| | after | 0.362 m | 31 mm | 0 | 4.9° | 0.062 m |
| 232–260 (settling) | before | 0.031 m | 6 mm | 1 | 91.5° | 0.062 m |
| | after | 0.196 m (≥ the eased bend each frame) | 31 mm | 0 | 11.1° | 0.062 m |
| 261–280 | before | 0.002 m | 0.4 mm | 661 | 91.5° | 0.062 m |
| | after | 0.814 m | 31 mm | 0 | 3.3° | 0.062 m |
| 281–289 (settled) | before | 0.001 m | 0.6 mm | 607 | 91.6° | 0.062 m |
| | after | 1.200 m beyond the sheave (0.485 m = the cable round the 0.5 m sheave itself, lying flat) | 31 mm (2.3 mm in the sheave's own bend: a point per 0.5°) | 0 beyond the sheave | 3.3° | 0.062 m |

- Core cases (`tests/test_catenary_lay_down.py`): the corner at the touch-down 20.6° / 0.8° / 78.0° / 21.5° and a PILED
  case 60.7° → 0.15° / 0.15° / 0.05° / 0.10° / 0.12°, never tighter than the bend radius on the seabed.
- 0486's "What worked" (`tasks/0486/s9_sea.py`, test_sea.step, same machine, main run beside it): the hang moves
  ≤ 0.040 m a frame beyond the horn at still / calm / rough / Bft 8 / 10 / 12 (unchanged numbers); Build 0.11 s still,
  0.19–0.22 s with vessel motion (main on this machine: 0.10 / 0.17–0.21 s; 0486 measured 0.11–0.17 on its machine).
  Learning set Build 0.93 s (main 0.46 s): the slide search's 12 solves instead of 2 (above).
- Locally: `test_catenary*.py`, `test_paths_settle.py` (new test: every frame from the let-go to the end), the sea /
  moving / seabed / web3d-moving / rebake / kept / speed tests (271 passed), `test_tour.py -k moving` +
  `test_tour_clash.py -k moving`, real app `cables` (36/36, undo / redo, save and open) and `undorebake` (4/4).
  Save / reopen and Build / jump / live pose agree (`test_every_way_to_a_frame_gives_the_same_shape`); model update:
  `test_paths_sea.py::test_model_update_keeps_the_sea_end_and_the_rider`.

**Runs:** 3 test runs. (1) `[full run]` 47253693237: green after one re-run of the failed job – the real-app
`renderstop` control (Blender's own render stopped 3.45 s after Esc, limit 3 s, on a runner at 3× its usual time;
task 0487's known flake, nothing of this task). (2) After the claim: full, not a catch-up (main had brought
`animation.py`, `build.py`, `handlers.py`), 47338739326 green. (3) Main's run 47348833411 after the fast-forward failed
in the precheck on a TASKS.md row of 0495's report (6 cells in the 3-column Done table): fixed in this report push, with
a CHANGELOG line so a docs run publishes 0.2.353. Waited ~5 h for the version claim (0494, 0495, 0304, 0488, 0490, 0489
went first).

**Open points / follow-up tasks:**
- Before the let-go the hang's bottom still bends at the catenary's a (0.36 m at frame 230): nothing gives a sea cable
  a bend limit while it hangs – out of this task's brief.
- The forward slide's search (`_lay_down`) costs 10 extra solves when its first step lands past the horn (+0.47 s on
  the learning set's Build); it could start from where the sheave comes back over the horn.
- The cable round a sheave lying flat on the seabed bends at the sheave's radius (0.5 m here, under the cable's 1.2 m)
  – the test model's sheave is smaller than its cable may bend.

**Owner's check:** Learn… → "A cable on a moving part" → play to the end: the cable lies on the seabed in a smooth
bight (no hook or corner at the sheave).
