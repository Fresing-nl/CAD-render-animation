# 0474 – Clash check: pair tests in helper processes, only moving parts and their neighbours (0468 T5)

**Who:** worker · **Status:** done 3 Dec 2026 – 0.2.331 · **Branch:** `task/0474-clash-helpers`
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

**Chat / date:** Claude Code on the web (worker), 2 Dec 2026, branch `claude/tender-meitner-1k1k5q`.

**What changed:**
- **Only what can touch (1):** `Check._plan` – the biggest body (the standing model) is the base; a base part whose box
  over the whole animation meets no other body's box over the whole animation (same margin as the loop) is left out
  before the loop. Exact (every box the loop makes lies inside those boxes). Stress 11k: 10,860 of 11,228 parts left
  out; ship 50k: 46,818 of 48,503. (A plain box sweep over the union boxes, not a tree: 0.1–0.3 s at 11k–50k.)
- **Pair tests in helpers (2):** the pair tests and the loop moved unchanged to `core/clash_pairs.py` (`Pairs`;
  `blender/clash.Check` is one). New `core/clash_pool.py` (0368's pool: its messages and Windows parts). A helper is
  **Blender's own program started empty** (`--background --factory-startup`, no project, no add-ons): the BVH trees the
  pair tests use (`mathutils`) exist only there – a plain Python cannot run them and a NumPy copy would not give the same
  depths. Tests: this Python with `bpy`. Helpers start when a big check starts and come up while the master reads the
  motion (0.6 s here, real Blender). The pairs are shared out by a fixed hash of the two part numbers (`owner`): every
  shard gets about the same work (the first split, by standing part, put 133 of 198 s into one shard – one long part
  meets most moving parts). Each shard runs the whole loop for its own pairs, also the "checked once per turn"
  set-up (`_still_pairs`: 21–60 s on the ship was serial). Every pair is worked out on its own, so the rows do not depend
  on the number of helpers. A helper that fails, stops or hangs only costs time; Stop / Esc kills them at once.
- **Memory (3):** `core.Motion` keeps every part's place at every moment, a part that never moves once, the read
  places as float32 (Blender's own numbers: exact): 361 → 6 MB on the stress model, 1.55 GB → 25 MB at 50k. Meshes
  are sent once per helper (their numbers, 3 MB at 25k). Helpers only as many as the free memory holds (estimate per
  helper from the kept meshes, 1 GB left for the app; `FRESING_CLASH_FREE_MB` for tests). No project per helper.
- **Stop and progress (4):** the progress line counts every shard's moments (never goes back when a helper's job is
  worked again); Stop closes the generator and kills the helpers (test: < 1 s).
- Rows exactly as deep from the same frame (copies of one bolt) are now ordered by name (`core.sort_rows`), so the order
  is the same however the pairs were shared out (before: the order they were found).
- PC-check line **`animation.clash_helpers`** (Full; Linux + Windows CI): same rows alone and with 2 helpers, helpers
  up and working. Stress line `stress.clash`: new metrics (parts left out, helpers, reading time, motion MB; the
  memory watch already counts helper programs). Guide: "Big models use all your cores" under the clash check.
  Function `animation.clash` `changed=`. Tests: `tests/test_clash_pool.py` (14: Motion = the array for every index
  form, rigid groups the same, pool with 0/1/2 helpers, a helper that fails / stops / hangs, Blender's start-up lines
  skipped, Stop, the same rows bit for bit with every part in one process and near-only with 0–3 helpers, too little
  memory); the other clash tests now patch constants in `core/clash_pairs`.
- Independent review (subagent, did not write the code): exactness of the plan and the sharding checked and found
  right; found 4 faults, all fixed: a float32 column could round a later float64 value, the progress could go back when
  a helper was lost, `_union_boxes` used ~1 GB on an 8,000-moment G-code animation (now a budget per moment), answers
  not tagged per call. Windows paths reviewed by reading (cannot run here); the Windows CI job ran the new PC-check line
  with Blender helpers: OK.

**Tested and measured** (web machine, 4 cores, 15 GB; 3 helpers + the app itself; rows compared with today's `main` in
a worktree, `tasks/0474/measure.py`):

| Model | Parts | `main` | 0474 | Left out | Main program's peak | Same rows |
| --- | --- | --- | --- | --- | --- | --- |
| Stress model (0315) | 11,228 | 68.0 s | **34.3 s** (27.7 s with the helpers started early) | 10,860 | 1.56 → 1.20 GB | 42 = 42 |
| 0465's ship 11k | 10,633 | 236.3 s | **96.0 s** (alone: 222.9 s) | 9,290 | 1.91 → 1.63 GB | 35 = 35 |
| 0465's ship 25k | 23,840 | 309.9 s | **117.8 s** | 22,312 | 2.87 → 2.21 GB | 35 = 35 |
| 0465's ship 50k | 48,503 | 397.3 s | **173.5 s** | 46,818 | 4.70 → 3.00 GB | 35 = 35 |

The ships were measured with the helpers started while the motion was read; the final code starts them after the
plan, only when the check is worth it (kept parts x moments ≥ 40,000; the first `[full run]` hit GitHub's 40-minute limit
in a group with many small checks of 2,000-part cranes, each starting and ending 3 helpers): ~5 s later here (a Python
with `bpy` takes ~5 s to start next to a busy master; Blender's own program 0.6 s). Each helper peaked at 0.66–0.92 GB (its own peak, VmHWM; ~0.28 GB of that is the empty program). What is left in the
app itself at 50k: reading the motion 53 s (Blender, one thread, as before), overlaps of parts that turn in place 25 s
(`_model_rows`), its own shard. Runs on GitHub: 1 lane run (green, Windows included; the new PC-check line ran on Windows with 2 Blender helpers: OK), 2 `[full run]`s (the first hit the 40-minute job limit: helpers started and thrown away for every small check of a 2,000-part crane – fixed; the second green), the catch-up after the claim ran full (0.2.331; `main` and this task both changed shared files): one failure in `test_lifting_drawing_independent.py::test_app_7_pdf…` – its PDF reader's pattern `\r?\nendstream` cuts a compressed stream that ends in a CR byte (the page holds the time it was made, so it comes and goes); passed on re-running that job. Subagents: one independent reviewer (read-only, its own scripts) – its 4 faults fixed by me.

**Open points / follow-up tasks:**
- Reading the motion (53 s at 50k) and `_model_rows` (25 s at 50k, turning parts against their carriers) stay on the
  main thread – next candidates (the reading is Blender's own: a frame set per moment).
- Milling (a cut workpiece) and checks a test changed run in the app alone, as before.
- The private demo kit's own copies of `tests/clash_windows_child.py` (if it has them) need the same two small changes
  as here (`near_only = False`, `helpers = 0`; `full.mats[:, :]`, `full.turning` in `hold_whole`): the lead may want
  the owner to run the kit's clash tests by hand once.
- Lifting lane: `tests/test_lifting_drawing_independent.py` `_check_content` reads a page stream with `\r?\nendstream` – a stream whose last byte is 0x0D is cut short (flaky on GitHub, which has no pdftoppm). Small fix: take the stream's /Length.
- Total memory goes up while the helpers work (25k: 2.2 GB + 3 × 0.9 GB here, before 2.9 GB); the free-memory budget
  limits the number of helpers.

**Owner's check:** on your PC, open a big model with an animation (your largest, or the Stress model of the PC check:
Help > Fresing Render PC check… > Stress), **Build & play**, then 6 Animation > Clash check > **Check for clashes**.
Expected on your 24 cores: about 9 workers instead of 1 – a check that took ~6 minutes should take ~1.5–2 minutes
(expectation, not measured: here 4 cores gave 2.3×). While it runs, Task Manager shows up to 8 extra "Blender"
processes of 0.3–1 GB each; they disappear when the check ends or when you press Cancel. Send the time from the
message line and the Stress run's text block.
