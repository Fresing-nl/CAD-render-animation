# 0480f – Play an exploded view: a step "Explode to <view>", a still / saved scene with a view, the turntable; a sequence ends in a view (0480 picks P1 + S1)

**Who:** worker · **Status:** done (7 Dec, 0.2.392) · **Branch:** `ccr-1c7b1b01-e5j3bc`
**Started by:** lead, 6 Dec 2026 23:5x (study 0480 picked 4 Dec 20:35 – all ★) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/animation.py` (a new step kind **`XVIEW` appended at the end** of `props.BLOCK_KINDS`
with the next number, 16; its keys at Build), `blender/props.py` (FRAnimBlock additions: the view's name, from % → to %;
the shot / saved scene's view + %), `blender/states.py` (a saved scene keeps view + %), `blender/turntable.py` (a view at
a %), `blender/sequence.py` (S1: the sequence can take its end places from a view), `blender/ui_motion.py` (the step's
settings box only), `blender/xviews.py` (read-only use; a small public helper only if needed – say so); new
`tests/test_anim_xview.py`; appends as usual (`pccheck/checks.py`, `core/functions.py`, `blender/tour.py` product set,
`tests/data/compat/fields.json`, `docs/USER-GUIDE.md` 6 Animation).
**Not:** the Client view and web-page sliders (0480g, after 0516); trail lines (0480h, after this task); the
realistic take-apart (0480i – it adds a view kind, not a step kind); the ready-made steps (0480e); bars (0480d).

## Owner's picks (4 Dec 2026 20:35)

**P1 ★** – play a view: an animation step "Explode to <view>" from % → to %; a still or saved scene with a view at a %;
the turntable with a view at a %. **S1 ★** – an Assembly sequence step can end in a view (its parts fly to the view's
places, its order and times unchanged). The study's sketch ("Playing it", `tasks/0480-study-exploded-views-window.md`
~l. 300): keys per piece like the sequence step; Build only.

## Today (lead's check on `main` 0.2.389)

- 0480c's views: `scene.fresing.exploded_views` (`FRExplodedView`: name, target, kind, spread, parts) and
  `exploded_views_index`; `blender/xviews.py` has `plan(scene, view)`, `show(scene, shown)`, `slide`, `world_at(ob,
  offset, shown)`, `basis_at`, `reset`, `put_aside` / `show_again`, `big(scene)` (above ~20,000 objects the slider
  moves stand-ins and the parts on release); `core/xviews.py` is pure (`plan`, `local_at`, `explode_offsets`).
- 0480c's report, open point 4: **a shown view's places look like free moves** to the rest of the app – a pose or a
  scene saved while a view is shown keeps those places; Build with a view shown builds from the exploded places. This
  task makes the view + % part of what is saved, so a shot does not depend on that.
- `BLOCK_KINDS` ends with `("LEAD", …, 15)` – the new kind gets **16**; stored enums keep their numbers (the 0416
  lesson: never insert).

## Do

1. Step kind `XVIEW` "Explode to <view>": the view (by name, kept on rename – as lead-motion steps keep theirs), from %
   → to % (0 → 100 default), duration; at Build one key per moved piece (the view's offsets × %), never a key on a part
   the view does not move; Back to CAD (`CAD` step) undoes it. A view deleted later: the step says so in words and
   Builds nothing.
2. Still / saved scene: "Exploded view: <view> at N %" stored with the shot / saved scene; the 0480b "Start scene"
   label lists it; applying the scene shows the view at that %.
3. Turntable: a view at a % for the whole turn (one line in its box).
4. S1: an Assembly sequence step "Ends in: <view>" (none = today): its parts fly to the view's places instead of the
   sequence's own spread; order and times unchanged.
5. Big models (above `xviews.big`): Build writes keys only for the view's pieces; measure Build of a 100 % step on the
   stress model and on the 100k ship's one sub-assembly (0465's generator on `claude/study-whole-ship-cad-hwl39x`).
6. Fields: new names only (`tools/compat_fields.py --record`, mark them in `fields.json`). An old project opens
   unchanged.
7. PC-check line `anim.xview` (Full), a tour stop in the product set, guide 6 Animation > "Play an exploded view",
   function entry, tooltips; the crane lesson's saved-scene explode becomes a view + 100 % only if 0480c did not do it
   already (check).

## Done when

- [x] the step, the shot / saved scene, the turntable and S1 work and are tested (pure parts without Blender)
- [x] Build time measured on the stress model and a ship sub-assembly
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
- [x] TASKS.md: this row done; **0480h** (trail lines) and 0480e's "explode · hold · back" can be briefed (lead)

**Running beside it now (lead 6 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green / merging: **0526** (`material_picker.py` 6 lines, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`, `ui.py`
  4 lines) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – waits for the owner's OK on its pictures
- started 6 Dec 23:4x: **0476a** (new `part_show` files; `joint_show.py`, `prefs.py`, `ui_settings.py` Colours tab) ·
  **0508** (`material_picker.py`, `ops_material_picker.py`, `ui_material_picker.py`, `core/libraries.py`,
  `blender/libraries.py`, `world.py`, `ui.py` strips) · **0516** (new `core/outputs.py`, `render.py`, `video.py`,
  `queue.py` output path, `ops_web3d.py`, `web3d.py`, `web3d_film.py`, `ui_web3d.py`, `core/web3d.py`, `web/fr_page.js`) ·
  **0524** (`ops_copy.py`, `copy.py`) · **0512** (new `travel_check` files, one call in `ops_web3d.py` and the
  save-for-sending places)
- this wave (briefed 6 Dec 23:5x): **0532b** (`blender/paths.py`, `core/paths.py`, new `tools/make_test_lay.py` + its
  test data) · **0480d** (new `anim_bars.py`, `ops_anim_bars.py`; reads `animation.py`) · **0480f** (`animation.py` a
  kind at the end, `states.py`, `turntable.py`, `sequence.py`, `ui_motion.py` step box, `props.py` additions) · **0480i**
  (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py` one row, `props.py` an item at the end of the view
  kinds) · **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks /
  welds / import / house / clash / measure files) · studies **0550–0553** (`tasks/` only)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 6–7 Dec 2026 · released as **0.2.392**

**What changed:**
- **Explode to view** (`XVIEW`, number 16 at the end of `BLOCK_KINDS`): `FRAnimBlock.xview` (the view's name),
  `xview_from` / `xview_to` (%, 0 → 100). Build (`animation._bake` → `xview_step`) writes keys only for the view's pieces
  that move (start + end key per piece, the step's Motion), never for a part the view does not move. 100 → 0 is told to
  the clash check as a jump at the step's start (a cut, no motion), and so is any From that differs from where the
  piece stands. Back to CAD after it brings the pieces home. Names in the list: "Explode to X", "Together from X",
  "X 20 % → 80 %" (`core/xview_play.py`, pure). A deleted view: "the exploded view 'X' is gone (deleted): pick another
  one; this step moves nothing" under Build and on the step's box; a view that moves nothing is said too.
- **Renames follow:** `FRExplodedView.name` has `update=_renamer("xview")` – steps, Ends in, saved scenes and the
  turntable follow (every path that makes a view sets `v.name`, so the old name is stamped).
- **Saved scene:** `FRShot.xview` / `xview_shown` (%). Save scene with a view shown stores the view + % and **not** its
  places (0480c open point 4 closed: the view is taken away for the capture and shown again); Use shows it again
  (`states.show_shot_view`); the Start scene list says "Front · Crane taken apart at 60 %" (`props._shot_label`); the
  scene's box (5 Scene & Render > Saved scenes) has one row: Exploded view + %.
- **Turntable:** `FRSceneSettings.turntable_xview` / `turntable_xview_shown` – one row in its box; Make turntable shows
  the view first (the camera fits the exploded machine) and stores it in the turntable's scene.
- **S1:** `FRAnimBlock.seq_view` ("Ends in" in the Assembly sequence box): `sequence.plan_now` takes each part's way
  from the view (its own offset + those of the sub-assemblies above it, turned into the world:
  `xview_play.world_offset`); order, times and rank unchanged; the preview key includes the view.
- **Build with a view only shown in the window** starts from the CAD places: `_bake` resets it first.
- Small helpers in `blender/xviews.py`: `plan_of(scene, view)` (any view's plan without touching the window's cache),
  `show_view(scene, view, shown)`, `shown_view(scene)`, `_S["shown"]`. Outside the brief's file list: `ops_motion.block_add`
  picks the open view for a new step; `ui.py` one row in the turntable box; `ui_motion.py` the saved scene's row.
- PC-check line `anim.xview` (Full; `MIN_LINES_FULL` 215), tour stop `play_view` in the product video set (`MIN_LINES_TOUR`
  158, `MIN_CHECKS["tour"]` 158; set `changed=`), function `animation.xview_step` (in the animator and video producer
  workspaces too), guide 6 Animation > "Play an exploded view" (no new picture – the box is two rows; see Owner's check),
  7 new fields recorded as choices in `fields.json`. The crane lesson already explodes with a view (0480c): unchanged.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a Python module):
- `tests/test_anim_xview.py` (6, the spindle unit): the step and Back to CAD (linear: exactly the slider's place half
  way; no key on an unmoved part), 100 → 0 as a jump, rename and delete, a saved scene at 60 % (no places stored, Use,
  the Start scene label, a step from 60 % with no jump), the turntable all the way round, S1 (order and times equal, each
  part at its view place), Build with a view shown. `tests/test_xview_play.py` (4, pure).
- PC-check line on the crane: OK, 19 pieces, Build 21 ms. Tour: the product set builds, both its stops' checks pass,
  `test_tour_clash` for the set passes (0 clashes).
- **Build of a 2 s animation, one step 0 → 100 %** (`tasks/0480f/measure.py`; the models made at run time, nothing
  committed):

  | | Stress (11,228 parts, 11,542 objects) | 100k ship (98,940 parts, 101,782 objects) |
  | --- | --- | --- |
  | A camera step only (Blender's own cost of a Build) | 2.0 s | 15.8 s |
  | Whole model view (By levels) | 171 pieces: Build 2.3 s (the step 0.54 s) | 710 pieces: Build 35.9 s (the step 4.4 s) |
  | One sub-assembly | the transformer (262 parts, Radial, 135 pieces): 1.8 s (0.12 s) | a deck line (294 parts, Stack, 293 pieces): 21.9 s (1.0 s) |
  | Objects with keys | only the pieces (171 / 135) | only the pieces (710 / 293) |
  | Stop (keys off) | 1.5 s / 1.1 s | 53 s / 29 s |

  On the ship most of the time is Blender's: each keyed object gets an action (a change of the scene's relations, ~1.7 s
  at 25k, ~7 s at 100k per batch – CLAUDE.md section 8), and the step's own work (the view's plan + the keys) is 1–4 s.

**Runs:** 2 full runs, both green. 47715932859 = the branch's `[full run]` (87 min: it ran narrow while other tasks
built). After the claim (0.2.392, 7 Dec 01:50) the merge of `main` needed two count conflicts settled by hand
(`MIN_LINES_FULL`, `MIN_LINES_TOUR` / the tour's `MIN_CHECKS` – main had added a line and a stop too), so that push ran
full: 47725264919 green (33 min). `main` had moved by task files only meanwhile: merged once more, fast-forwarded;
`main`'s docs run 47729096164 published 0.2.392, the Windows update check passed, the release is offered to the apps.
Lane runs: none – the task changes `props.py` / `animation.py` / `ui.py` edits, which always run full; local runs of the
touched areas instead. Subagents: none (Medium task; no Windows code).

0550's finding "a shown exploded view makes Build film it exploded" is fixed by this task (Build takes the view away
first – `test_build_with_a_view_shown_starts_from_the_cad_places`).

**Owner's check:** in the product video tour set, stop "Play an exploded view": Go and play – the spindle's parts slide
up out of the housing together and come home. Then in your own project: 4 Motion > Exploded views, make a view; in
6 Animation, + > Explode to view (the view is picked), Build & play. Save scene with the view at 60 % and pick it as an
animation's Start scene; Make turntable with Exploded view set in its box. Tell me if the step's box or the two new
rows look crowded.

**Open points / follow-up tasks:**
- The guessed Stack of the spindle unit sends the lower bearing and the spacer down through the housing and the base
  plate, and puts the cover's screws below the cover (they hit its head when played): the tour's view keeps / lifts them
  by hand. A guess that plays without clashes is for 0480i (realistic take apart) or the exploded-views lane.
- S1 flies each part straight to its view place in the sequence's order: a part may pass one still in place – Build
  says "runs into" as always (0480i's free ways would fix the path).
- 100k ship: a Build that keys 710 objects costs ~20 s more than a camera-only Build, Stop 53 s – Blender's per-object
  action cost, not this step's; a lighter key writer for many objects would be a performance task.
- 0480h (trail lines) and 0480e's "explode · hold · back" can be briefed now.
