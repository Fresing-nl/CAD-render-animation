# 0474 – Clash check: pair tests in helper processes, only moving parts and their neighbours (0468 T5)

**Who:** worker · **Status:** open – can start (lead 2 Dec 17:xx: 0425 has merged; no running task holds the clash files) · **Branch:** `task/0474-clash-helpers`
**Started by:** lead, 2 Dec 2026 (study 0468 fix 6 / T5; 0465 row 8) · **Model:** Opus · effort High
**Area:** `blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` (built like `core/weld_pool.py` / `liquid_pool.py`
– task 0368), their tests, guide, PC-check / Stress line.
**Not:** `blender/ui_clash.py`, `ops_clash.py` (only if a progress line needs it – then additively, say so); `pccheck/stress.py`
(0469 – add your Stress line after 0469 has merged: update your branch to `main` first).

## Why

The owner's goal is a whole cable-lay ship (50k–100k parts). The clash check reads the motion frame by frame and tests
part pairs on one core: 249 s at 11k parts here, ~6 min expected on big models. 0468 measured the split by windows of
frames with 3 Blender workers: 249 → 184 s, but each worker repeats the set-up and holds a whole Blender. **Owner (1 Dec):
on big models an action touches only the parts it affects or that are near; heavy pure calculation may go to helpers,
Blender's own work stays on its main thread.**

## Do

Read first: `tasks/0468-study-big-model-actions.md` (rows "Clash check", fix 6, T5; scripts `clash_par.py` on branch
`task/0468-study-big-model-actions`), `tasks/0465-*.md` row 8 (far / near split), `tasks/0425-*.md` (test loads,
what clash reads today), `core/weld_pool.py`'s header (how helpers start, Windows parts, `Pool.map` never fails).

1. **Only what can touch:** sort the standing parts into a box tree once; per moving body take only the boxes its swept
   box can reach over the checked frames. Far parts are never tested. Prove it: same clashes as today on the demo,
   stress and lifting test models (a test that compares both paths).
2. **Pair tests in helpers:** the main thread reads the motion (Blender data) and sends plain arrays (moving parts'
   meshes once, their matrices per frame, the near standing parts) to a pool; helpers do the pair tests (NumPy). Answers
   do not depend on the number of helpers (test). A helper that fails only costs time (the master does its jobs).
3. **Memory:** no whole Blender per helper; meshes sent once; float32 where it is safe (0414's "float32 clash matrices"
   point). Peak memory before / after in the report.
4. **Stop and progress:** Esc / Stop still stops within ~1 s; the progress line still counts frames.
5. **Measure:** stress model (11k) and 0465's ship at 25k / 50k if the web machine allows (generator on branch
   `claude/study-whole-ship-cad-hwl39x`): time, peak memory, helpers used. Add a Stress / PC-check line (see "Not").

## Done when

- [ ] Points 1–5 done, or a report line saying why not; numbers before / after in the report
- [ ] Same clash results as today's `main` on every test model (test); tests for the pool (helper fails, different
      helper counts, stop)
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, PC-check line
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (a clash check of a big model on his
      24-core PC: time and memory)

**Running beside it now (lead 2 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging / waiting for the claim: **0469** `blender/joint_show.py`, `pccheck/stress.py` · **0470** `tools/ci_precheck.py`,
  `tools/ci_usage.py` · **0424** `blender/lifting*.py`, `core/lifting_zones.py`
- running: **0401** `blender/surroundings.py`, `core/sea.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`,
  `ops_tour.py`, `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0450** `blender/ops_web3d.py`, `blender/tour.py` ·
  **0451** `blender/product_video.py`, `ui_motion.py` · **0452** `blender/cameras.py`, `ops_scene.py`, `states.py`,
  `tour.py`, `ui.py`, `ui_motion.py`, `ui_weather.py`, `weather.py`, `core/weather.py` · **0453** `blender/callouts.py`,
  `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`, `ui_waycover.py`, `waycover.py`, `workspaces.py`,
  `core/callouts.py`, `core/workspaces.py` · **0460** `blender/lead_motions.py`, `ops_lead_motions.py`,
  `ui_lead_motions.py`, `ui_motion.py`, `core/lead_motions.py` · **0463** `blender/backups.py`, `project_name.py` ·
  **0472** `blender/form_window.py`, `ops_toolbox.py`, `toolbox_inbox.py`, `ui_house.py`, `winplace.py`,
  `tools/ci_real_app.py`, `tools/ui_test_toolbox.py`
- starting now: **0341** `blender/import_settings.py`, `core/import_options.py`, `importer/runner.py`, `blender/build.py`,
  `blender/reimport.py` · **0462** `blender/ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
  `ops_toolpath.py` · **0454** `blender/ui_web3d.py`, `web/fr_page.js`, `blender/demo_park.py`, `ops_demo.py`, `usage.py`,
  `ui_usage.py` · **0287** `core/cad_materials.py`, `core/part_types_data.py`, `core/rules.py`, `core/colour_words.py`,
  `core/materials_lib.py`, `core/toolmarks.py`, `blender/materials.py`, `blender/material_pictures.py` · **0474**
  `blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` · **0385** `.github/workflows/assets-release.yml`,
  `tests/test_site.py`, docs
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `CLAUDE.md`, the version files at merge time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it
  first, add one more.

## Design (worker, 2 Dec)

Measured first (4-core web machine, today's `main`): stress model 11,228 parts, 251 frames: **70 s** (read 11 s, every
part's box at every moment ~15 s, pair tests ~35 s), peak 1.56 GB. The pair tests use Blender's BVH trees
(`mathutils.bvhtree`), which exist only inside Blender: a plain-Python helper cannot run them, and a NumPy copy would not
give the same depths. So a helper is **Blender's program started empty** (`blender -b --factory-startup`, no project,
no window, ~0.3 GB) – as a Python module (tests): this Python with `bpy`. It only calculates; Blender data is read on the
main thread only.

Every pair of parts is worked out on its own (its own memo, last place, cost counters, windows): no pair's answer depends
on another pair's. So pairs can be shared out over processes and each process runs the whole time loop for its pairs –
the answers are the same however they are shared out.

1. **Motion** (`core/clash.py` `Motion`): every part's place at every moment, but a part that never changes (bit for bit)
   is kept once; the read places are Blender's float32 numbers, kept as float32 (exact); places the check works out
   itself (parts held still) as float64. Indexing gives the same float64 arrays as the old (T, P, 4, 4) array.
2. **Only what can touch** (`Check._plan`): the biggest body (the standing ship / topside) is the *base*. A base part
   whose box over the whole animation meets no other body's box over the whole animation (grown by the near-miss
   margin) can never be a candidate: it is left out before the loop. Moving parts and their neighbours stay. Exact (a
   superset of every box test the loop makes); proved by a test comparing with the check on all parts.
3. **Pair tests** (`core/clash_pairs.py`, moved from `blender/clash.py` unchanged): `Mesh`, `narrow`, `separation`,
   and the loop (`Pairs`: `_moment`, `_check_pairs`, `_between`, windows …). `blender/clash.Check` inherits it and
   keeps the Blender parts (set-up, reading, held-still parts, model overlaps, milling's workpiece tiles).
4. **Shards** (`Check._plan`): shard j = every non-base part + its share of the near base parts (same mesh together,
   balanced by triangles); pairs between two non-base parts are shared by a fixed rule on their numbers. A shard is a
   job: the master sends the non-base parts (places, meshes) once per helper, each job its base parts. The helper
   returns its rows (deepest moments measured there), counts and the moments between frames it added.
5. **Pool** (`core/clash_pool.py`, on 0368's pool: messages, Windows parts): helpers start while the master reads the
   motion; jobs handed out one by one; progress messages ("moment k of job j"); a helper that fails, hangs or stops only
   costs time (the master works its job); Stop kills the helpers at once. `FRESING_CLASH_HELPERS=<n>`; default all
   cores but one, at most 8; the master alone when the model is small, milling is on, or a test changed the loop.
6. **Same results**: tests compare all-parts-in-one-process with near-only-in-helpers (0, 1, 2, 3 helpers) on the test
   models; the stress / ship / demo rows compared with `main` by `tasks/0474/measure.py`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
