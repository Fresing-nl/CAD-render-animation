# 0480f – Play an exploded view: a step "Explode to <view>", a still / saved scene with a view, the turntable; a sequence ends in a view (0480 picks P1 + S1)

**Who:** worker · **Status:** open – can start (0480b merged 0.2.375, 0480c 0.2.380) · **Branch:** `task/0480f-play-a-view`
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

- [ ] the step, the shot / saved scene, the turntable and S1 work and are tested (pure parts without Blender)
- [ ] Build time measured on the stress model and a ship sub-assembly
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done; **0480h** (trail lines) and 0480e's "explode · hold · back" can be briefed (lead)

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Owner's check:**

**Open points / follow-up tasks:**
