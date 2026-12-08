# 0551c – Add model from project: its form draws, it lists and brings fast on big projects; Place "by edge" true

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx; 0524 merged 0.2.391) · **Branch:** `task/0551c-from-project-place`
**Started by:** lead, 7 Dec 2026 (review 0551 "#### 0523 …" #1–5; AI user tests 0550 F1 = rows 1, 8; big models 0552 F1)
· **Model:** Opus · effort High
**Area:** `fresing_render/blender/copy.py` (`_Appended`, `read_project`, `bring`, `_paste`, `take_away`, `_keep_looks`,
`_tidy`, `_pose_objs`, `_make_objects`), `ops_copy.py`, `ops_from_project.py`, `project_name.py` (`first_model`),
`place.py` (`edge_direction`), `ops_place.py`, `ui_place.py` (the Move / turn window's text only), their tests.
**Not:** `handlers.py` / `logic.py` / `tree.py` (0556), `lock.py`, the Copy / Paste key handling of 0524 beyond the shared
core it calls.

## Why

**Add model from project** (0523 / 0524) is how the owner will bring a ship's modules together. Today it is broken and
breaks his big-model rule (owner 1 Dec: an action touches only the parts it affects):
- **0550 row 1 (3 of 3, cause found):** as soon as a project is picked the window shows the red "This window could not
  draw its form (cannot access local variable 'bpy' …)" – `ops_from_project.py` `picture()` (~64) has
  `import bpy.utils.previews` inside the function, so `bpy` is local there and its first line fails. No model list, no
  "Beside what is there"; Add brings the whole project at 0,0,0. No test draws the form with a picked project.
- **0551 #1 / 0552 F1:** listing appends the source's whole scene and every object (20k-object source: 65 s to list, 68 s
  to bring a 24-part crane, inside one click); bringing the same 1,643-part module takes **9 s into a small project, 29 s
  into the stress model, 92 s into the 25k ship, 341 s into the 100k ship** – the time grows with the *target*: append
  180 s (twice: list + bring), `bpy.data.objects.get` ×10,740 = 47 s, then loops over every object of the target
  (`_paste`, `apply_rules` over all 100,576 objects, `take_away`, `_keep_looks`, `_tidy` ×2, `_pose_objs`,
  `_make_objects`) and a sort of all objects again. Profile table: `tasks/0552-big-model-numbers.md` "Profiles of the
  slow rows".

## The work

1. **0550 row 1:** `import bpy.utils.previews` at the module top (or `bpy.utils.previews` used without a local import);
   a test that draws the form with a picked project and sees the model list + the tick.
2. **Listing without appending:** read the source's models from what the source file can tell without loading its
   objects (its stored model records / a sidecar written at save / `bpy.data.libraries.load(..., link=False)` asking only
   for names and the scene's custom properties – find the cheapest that is exact); never in a path `update` that blocks
   the window – if it takes longer than ~0.3 s, a progress line and Cancel.
3. **Bringing only what is chosen:** append the chosen models' objects (and what they need: materials, their joints'
   data, cables / drums of those models), not the source's scene; then every later step (`_paste`, rules, looks, pose,
   tidy, make objects, the sort) works **only over the brought objects** – one name map instead of `objects.get` per
   name. Target at 100k: **341 s → ~15–20 s** (0552's estimate: the 9 s into a small project + one relations rebuild);
   report what you get at 11k / 25k / 100k with 0552's driver (`tasks/0552/`).
4. **0550 row 8:** `project_name.first_model()` takes `min(PROP_IMPORTED)` – a brought model keeps its import time from
   the other project and becomes "first", so Save As proposes the module's name. A brought model does not count as first
   (or gets the time it was brought).
5. **0551 #2–5:** `place.py` `edge_direction` picks a CAD face's edge (the face's outline from the import's face map, not a
   triangle of the mesh – a 10 × 1 m deck is 5.7° off today); a stable sign; the test picks an edge at its middle and
   checks the angle; an older source project runs through `core/compat.STEPS` (empty today); `FRESING_OT_place_pick_edge`
   gets `UNDO`.
6. **0550 small rows (E):** the Copy tooltip names what comes along (cables, drums); the Move / turn window's text is not
   cut at the bottom ("…Update to new").

## Done when

- [ ] the form test, the edge test, the first-model test and a test that Add brings only the chosen models (objects in
      `bpy.data` before / after) fail before / pass after
- [ ] 0552's numbers again at 11k / 25k / 100k for list + bring, in the report (before / after)
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (in a big project: File > Add model from project… > a small project: the list appears at once, Bring takes seconds;
      Save As proposes the project's own model name)
- [ ] TASKS.md: this row done

**Running beside it now (lead 7 Dec 15:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green, waiting for the claim: **0476a** show a row's parts (new `part_show` files; `joint_show.py`, `lock.py`,
  `prefs.py`, `ui_settings.py`, `pccheck/heavy.py`, `pccheck/stress.py`)
- running: **0508** asset picker – retaking its pictures (`libraries.py`, `core/libraries.py`, `material_picker.py`,
  `ops_material_picker.py`, `ui_material_picker.py`, new `asset_*` / `ops_asset_picker.py` / `ui_asset_picker.py`,
  `props_place.py`, `lock.py`, `ui.py`, `ui_settings.py`, `tour.py`, `lessons/mill.py`) · **0551e** camera-view labels +
  e-mail clip (`finish_view.py`, `callouts.py`, `email_clip.py`, `estimate.py`, `ops_video.py`, `video.py`, `lock.py`) ·
  **0546** the Lifting gear window (new `gear_window.py`, `ops_gear.py`, `ui_gear.py`)
- this wave (briefed 7 Dec 15:xx): **0551a** queue safety (`core/queue_store.py`, `queue.py`, `ops_queue_pc.py`, lines in
  `lock.py`) · **0551c** Add model from project + Place (`copy.py`, `ops_copy.py`, `ops_from_project.py`,
  `project_name.py`, `place.py`, `ops_place.py`, `ui_place.py`) · **0551d** Build record + hand keys + camera curve
  (`core/hand_keys.py`, `animation.py`, `camera_path.py`, `ops_camera_path.py`, `rebake.py`, `ops_scene.py`,
  `ops_motion.py` – the Build question only) · **0480g** exploded slider in the Client view + web page
  (`ui_lead_motions.py`, `web3d.py` – the motion clips, `fr_page.js`, `fr_player.js`, `xviews.py` `_mm_set` /
  `ui_xviews.py` / `props.py` `exploded_views_index` – the lock, a line in `lock.py`) · **0554** sea speed + Hs / Tp
  up front (`surroundings.py`, `sea_settings.py`, `ui_sea.py`, `core/sea_types.py`) · **0555** Build / Stop hooks
  (`people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py` `prepare`, `air.py`, `coolant.py`) · **0556** part tree kept on
  a click (`handlers.py`, `logic.py`, `tree.py`) · **0557** text size kept (`view_start.py`, `first_setup.py`, one row in
  `ui_settings.py`) · **0558** animator round (`ops_motion.py` Show its keys, `joints.py`, `ui_motion.py`, `gcode.py`
  Build result line) · **0560** share + Structure words (`project_lock.py`, `ui_left.py` the read-only strip, `ui.py`
  the Structure row menu, `ops_main.py` the save question) · **0364** pack caps in the 3D page (`web3d_env.py`
  `sky_block`, `web3d.py` `Baker`, `ui_web3d.py`)
- briefed, waiting: **0551b** (after 0480g) → **0480e** → **0480h** → **0480j** (Exploded views lane, one after
  another) · **0405** (after 0554, Sea lane) · **0559** Video box (after 0551e)
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `pccheck/heavy.py`,
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL` / `MIN_LINES_HEAVY`, `tools/ci_real_app.py`, `__init__.py` module lines,
  `props.py` additions, `blender/tour.py` new stops, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`,
  `lock.ALLOWED`): add only; whoever merges second merges `main` and settles the counts by hand.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 7–8 Dec 2026 – branch `claude/funny-goldberg-rxflhd`. **Version 0.2.421.**

**What changed:**
- **0550 row 1 – the form draws:** `ops_from_project.py` imports `bpy.utils.previews` at the top (the local import made
  `bpy` local in `picture()`).
- **Listing without appending:** every save writes the project's model list into it (hidden text `.fresing models`,
  new `blender/models_listing.py`, a `save_pre` handler in `copy.py`). The window reads only that text. When the open
  project is big (≥ 8,000 objects – reading even the text costs a pass over it: 0.3 s at 11k, 0.6 s at 25k, 1.7 s at
  100k) or the other project has no list (saved by an older version), a **background Blender** reads it
  (`blender --background --factory-startup --python models_listing.py -- <out> <project>`, started like
  `first_setup.py`): "Reading the project… N s" + **Cancel**, the window stays free; 0.6–0.9 s (warm) on the web
  machine. Without a Blender program (bpy module) it is read in place.
- **Bring only what is chosen:** `_Linked` links the other project's scene for a moment, `_paste` reads its set-up in
  that scene's context, copies only the chosen models' objects, makes local copies of exactly the meshes / materials /
  pictures / node groups they use (`user_map(subset=…)`, pointers set by hand), then removes the link in one
  `batch_remove`. Everything after works over the brought objects only: `sort_parts` sorts only the copies,
  `_keep_looks` only their groups, `_tidy` makes no pass over the file, the copies go into a new collection linked into
  the scene once it is full, `clear_keys` only when something is built, looks + groups before the one update. The old
  `_Appended` and its temporary names are gone (`copy.TMP` kept as a name the tests look for).
- **0550 row 8:** a brought whole model gets the time it was brought as its import time – `first_model` keeps the
  project's own model.
- **0551 #2–5:** `place.edge_direction` takes the clicked CAD face's outline from the face map (the whole straight
  edge through the click, collinear pieces joined), sign: largest component positive; an older source project runs
  through `core/compat` (`copy._upgrade`, in memory only); `FRESING_OT_place_pick_edge` has `UNDO`.
- **E rows:** the Copy / Paste tooltips name cables with their drums and welds; the Move / turn window's copy note is
  the short form (no cut text).
- `linkages.cad_leave`, `welds.copy_to(rebuild_now=)` + `rebuild_copied`: the paste's pieces built in one go.
- `tests/data/compat/fields.json` re-recorded (the old bring's `fr_0523_by` / `fr_0523_format` keys are gone).
- CLAUDE.md "Things learned": `temp_data` + `libraries.load` crashes while another Python thread runs; how a bring
  links and what it costs. User guide: Add model from project (list at once / read in the background, only what you
  ticked comes in).

**Tested and measured** (web machine, 4 cores, Blender as a Python module; source = the 1,643-part module
"OSS-TOPSIDE-M01" of 0465's ship test models, 1,752 objects; targets = 0552's projects; the models are not committed):

| into | bring before (0552) | bring now (2 runs) | list before | list now |
| --- | --- | --- | --- | --- |
| empty project | 9 | 2.3 / 3.4 | – | 0.19 in place |
| stress 11.5k | 29.3 | 6.3 / 6.8 | 11.6 | window: background read (0.6–0.9); 0.21 in place |
| ship 25k | 92.2 | 11.0 / 14.6 | 59.5 | window: background read; 0.51 in place |
| ship 100k | 341.1 | 35.2 / 36.5 | 192.9 | window: background read; 1.5 in place |
| ship 100k, source saved by an older version (no list) | – | 31.8 | – | window: background read (0.85 on the web machine); 8.8 in place |

Seconds. At 100k the bring is **9.5x faster but not the brief's ~15–20 s**. What is left there (timed per step):
removing the link 8–10 s (Blender's own cost of deleting objects in a 100k file: 1,754 *local* objects take 9.9 s too;
one `batch_remove` was the cheapest of four ways tried), Blender's one update for the 1,750 new objects 8.9 s (a
relations rebuild – it would come at the next redraw anyway), making the copies 2.5–3.7 s, the part tree 2.5–3 s
(`tree.py`, 0556's), linking 1.7–2.2 s, landing beside (bounds) ~2.5 s. None of it loops over the target in Python any
more.

Tests: 9 new tests in `tests/test_from_project.py` (the form draws with a picked project; the list is read without
opening the project; only the chosen model comes into `bpy.data`; a brought model is not the first model; an older
project runs through the chain; an edge picked at its middle – angle < 0.001°; the tooltip; the listing's names = the
importer's; a background read ends after another project is opened). 8 fail on the old code (run on a worktree of
`main`), the 9th fails with the old timer. Locally: `test_from_project`, `test_copy*`, `test_paste_across`,
`test_weld_copy`, `test_place*`, `test_project_name*` – 169 passed; real app `fromproject` 20/20 (+1 check: an older
project is read in a background Blender).

Independent review (subagent) of the background reader's Windows parts: one bug – the poll timer was dropped when
another project was opened, so "Reading…" never ended – and two small ones (temp files left after Cancel on Windows,
no time limit); all fixed. Spaces / accents in paths, `CREATE_NO_WINDOW`, `console_exe`, JSON encoding: judged fine.

**Owner's check:** in your big project, **1 Import > Add model from project…** → click a small project: its models
appear at once (a project last saved by an older version shows "Reading the project… N s" for a second or two – you
can keep working); tick one, **Add**: it takes seconds, not minutes. Then **File > Save As**: it proposes your
project's own model name, not the brought one. **Move / turn > by edge**: click the middle of a long deck edge – the
part turns along that edge exactly.

**Open points / follow-up tasks:**
- 100k bring 35 s, not 15–20 s: the rest is Blender's own cost of deleting the linked objects (~9 s) and of one
  relations rebuild (~9 s). Going further needs another way in – e.g. the background Blender writes only the chosen
  objects to a small file that is *appended*, so nothing has to be deleted. A follow-up if the owner wants it.
- The part-tree rebuild after a bring (2.5–3 s at 100k) rebuilds the whole tree (`tree.py`, 0556's area).
- A project saved before this version lists through the background read until it is saved once.

**Runs:** lane runs while building; the `[full run]` 47861940547 green after one re-run of "Linux - real app pccheck"
(it hit its 25-min box on a slow Xeon 8370C runner – every line ~10 % slower, also lines this task does not touch; the
re-run took 25.5 min and passed). Then ~11 h waiting for the version claim (held by 13 other tasks in turn; it went
from one to the next within 6–14 s). After the claim: merge of `main` with one conflict in `tools/ci_real_app.py`'s
`MIN_CHECKS` (settled by hand, so a **full** run instead of a catch-up): run 48022927070 green, 37 min. Main then moved
by a task-list commit only; merged, fast-forward = docs run + release.

**Subagents:** one – the independent review of the background reader (read-only, Sonnet); I fixed its three findings.
