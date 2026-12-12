# 0661 – White screen for minutes: importing a model into a crane project, and making it the load

**Who:** worker · **Status:** done (0.2.507) · **Branch:** `task/0661-import-freeze`
**Started by:** lead, 12 Dec 2026 17:3x (owner's report on 0.2.492, his PC) · **Model:** Opus · effort High
**Area:** findings first – then the file(s) the cause is in. Likely candidates: `blender/handlers.py` (load / depsgraph
handlers after an import), `blender/lifting_zones.py` / `lifting_path.py` / `lifting_plan.live_outlines` (clearance and
outlines against every new part), `blender/ops_import.py` / `build.py` (what runs after the parts are made), the part
tree / panel caches, hover's boxes, `units_choice.apply_scene` (0536b added a call after import). **0660 runs beside you
in the lifting live files:** if the cause is there, write the finding in your report, fix it in your own file if you
can, else stop with "WAITING FOR YOU: cause is in 0660's files" (the lead hands it over).

## Goal

Importing a STEP into a project that already holds a crane (or other models) takes about as long as importing it into
an empty project, and Windows never shows "Not Responding" / a white veil – the app stays drawn and the progress line
moves.

## The owner's words (12 Dec 2026 17:24, screenshot)

"White screen when importing, an engine STEP model when the Crane was loaded. Took a few minutes for a 1170 part model
(159 different parts)." The screenshot: title "* (Unsaved) – Blender 5.2.3 LTS **(Not Responding)**", the whole window
greyed (Windows' veil), status line "Importing Engine V8-XT Turbo.step: Import finished (100%) – Esc to cancel", the
side panel already reads 1 Import AT-500 · 2 Structure 83 parts · 8 Lifting plan 1 crane · 0 loads – so **the reader
had finished; the minutes went after it**, on Blender's main thread.

**Second case, same session (17:31): "Selecting the engine as the load"** – screenshot: Not Responding again, the
whole engine selected (orange, "Engine V8XT Turbo (1168 parts)" at the top of 2 Structure, Pick level "1"), 8 Lifting
plan open at **Load: none** with **Use selected parts…** – so either the selection of the 1,168-part model or **Use
selected parts** (the load made from them: mass, CoG, outline, rigging, the live rows / zones re-worked) hung the app.
Reproduce both steps separately and time them.

## Do

1. **Findings first:** reproduce on the web machine: a project with the AT-500 (Make a crane / the tour's crane) and
   the Lifting plan in use (zones on – the old default), then import an invented model of ~1,170 placed / 159 unique
   parts (a maker in `tools/`; never the owner's file). Profile the main thread from "reader done" to "idle"
   (`cProfile` around the import's finishing steps and the handlers that fire after; time each handler). Repeat
   without the crane, and with the crane but the zones off. Name the cause with numbers.
2. **Fix it:** whatever runs over all parts after an import must touch only what it needs (CLAUDE.md, owner 1 Dec);
   heavy follow-up work goes to a timer in small steps or a helper; nothing that waits on the main thread for more than
   ~0.5 s without the progress line moving. Measure before / after (crane + engine, and the 11,228-part stress model
   into the crane project).
3. **Never "Not Responding":** if a step must stay long, the progress line says what it is doing and the window keeps
   redrawing (as the import's own stages do).
4. **The load case:** select the invented 1,170-part model whole (a click at Pick level Top / 1) and press Use selected
   parts in 8 Lifting plan > Load – profile both; the fix as in step 2 (making a load reads only that model's parts, once).
5. Tests: a test that imports the invented model into a crane project and asserts the after-import time (generous box)
   and that the slow function is not called per part; a Heavy line `heavy.import_into_project` (import into a project
   with a crane; ms).
6. Guide: nothing unless something visible changed.

## Done when

- [ ] the causes named and measured; import into the crane project ≈ import into an empty project; selecting the model
      and Use selected parts as the load in seconds, not minutes (numbers)
- [ ] no long main-thread step without a moving progress line
- [ ] tests; Heavy line
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (his
      engine STEP into the AT-500 project – time it, no white veil)
- [ ] TASKS.md: this row done

## Not in this task

The lag while moving a crane and the header button (0660); the reader's own speed.

**Running beside it (lead 12 Dec 17:3x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
0621b–e (workshop looks), 0579b1–b3 (Screens; `web3d.py`, `ui_topbar.py` one line), 0604f (slings: `pccheck/lines/lifting.py`),
0622d (doors), 0659a–c (PC check `runner.py`, `core.py`, `stress.py`), and the 17:2x wave: 0549b (Look; `prefs.py`,
`ui_settings.py`, one `ui_topbar.py` line), 0612 (multi-crane sheets: `lifting_plan.py` write functions,
`core/lifting_sheet.py`, `core/lifting_drawing.py`), 0536e (lifting **texts** in `core/lifting*.py`, `lifting_zones.py`,
`lifting_path.py` …), 0608 (importer), and later 0536d (`props.py` + labels), 0536f, 0536c, 0572d, 0536i.
**Shared one-line entries** (guide, search words, function / tour / PC-check lists, `fields.json`, a menu or header
line): add yours; whoever merges second merges `main` and keeps both.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (one session), 12 Dec 2026.

**Causes** (4-core web machine, real app 5.2.3 under xvfb, AT-500 at (8, 0, 0); invented model = the stress model's
small form, 1,643 placed / 332 unique parts – `tools/make_test_stress.py --small` –, at Normal; never the owner's file):
1. **After the import:** not the import itself (bpy module: 1.42 s with the crane, 1.89 s without). The minutes went
   into the 3D view's lifting drawing (`lifting_zones._draw` → `lifting_plan.live_outlines` → `outlines` →
   `_obstacles`): the 3-D support (2,048 directions × all points) of **every obstacle part** worked out again at every
   change – 11.5 s of `argmax` for 1,649 parts, + `LD.outline` 1.2 s. Main-thread gap after "Import finished":
   **16.5 s** (empty project 1.9 s). Blender's own NumPy has no BLAS: these products are ~4× slower in the app than
   in the tests' NumPy (2,048 × 300,000 points: 1.67 s against 0.37 s).
2. **Use selected parts:** `lifting.load_parts`, `load_of_object` and `lifting_rig.ignored` called `logic.descendants`
   without a part tree – a whole-scene tree per call; `new_load` asked per selected part per load: **21,024 trees,
   167 s**; then every load part's support (19.5 s) and the outline (10 s). The button **57 s**, then gaps of
   192 + 33 + 9 s: **~4.8 min**.
3. Selecting the whole model: 0.02 s – not a cause.

**What changed:**
- `blender/lifting.py`: `load_parts`, `load_of_object`, `new_load` read ONE kept part tree (`logic.cached_tree`);
  `new_load` checks the selection's top objects against the other loads' parts once (a name map). `forget()` (load,
  undo, redo) also drops the points kept per mesh.
- `blender/lifting_rig.py` `ignored`: the same tree, each sub-assembly opened once.
- `blender/lifting_plan.py`: `support` in blocks (memory bounded); a part's support once per mesh in its own space
  (`_support_of`) and put in place; the load's (and rigging's) parts ONE outline item (`_merged`), sets that cannot
  reach the outside left out exactly (`_reaching`, one NumPy pass: 0.38 s for 11,000 sets); obstacles kept between
  changes (`_OBST`) and drawn from Blender's 2-D hull in C (`_flat`: 0.07 s for 1,600 parts against 10 s) – **one
  line in `outlines()` (0660's function): `_obstacles(clr, flat=True)`**.
- `core/lifting_drawing.outline` (0612's file, two lines): the same directions in blocks – same points, memory bounded.
- `tests/test_import_freeze_0661.py` (8): the shortcuts give the long way's answers; a 327-part load builds the part
  tree ≤ 3 times (**3,598 times on the old code** – the test fails there); obstacles worked out once; the kept points
  go at load / undo / redo. PC check Heavy line **`heavy.import_into_project`** (ms: outlines after the import, after
  a change, Use selected parts, outlines with the load; part tree ≤ 5 builds). Scaled down here: 300 parts, outlines
  863 ms, Use selected parts 447 ms.

**Tested and measured** (4-core web machine, real app under xvfb, gaps = the main thread not answering > 0.4 s):

| | before | after |
| --- | --- | --- |
| 1,643 parts into the AT-500 project: gap after "Import finished" | 16.5 s | 2.4 s (empty project 1.9 s) |
| 1,643 parts: Use selected parts | 57 s + gaps 192 + 33 + 9 s (~4.8 min) | 1.0 s + 3.4 s |
| 11,228 parts (stress model, from the cache) into the AT-500 project: gap after the import | 51 s | 10.2 s |
| 11,228 parts: Use selected parts | not run (hours by the old count) | 4.7 s + gaps 7.6 + 9.5 + 2.7 + 2.4 s |

Existing lifting tests (188) pass locally. Runs: 1 lane run (green); `[full run]` red once – the PC check's line dump (`tests/data/pccheck_dump_0585d1.json`) had to be written again for the new Heavy line – then green (86 min: GitHub short of runners); after the claim (0.2.507) the merge of `main` ran full (shared files from `main`), green in 9.7 min.

**Open points – for 0660 (its file `lifting_zones.py`, not touched here):** at 11,228 parts what is left is there:
`clearance_for` builds the BVH trees of every obstacle (6.2 s: `BVHObstacles` ×3 with `.tolist()` 1.3 s and
`FromPolygons` 1.5 s, `without` 2.2 s) whenever the fingerprint changes, and **`fingerprint` walks every object of the
scene, ~205 ms a call at 11,700 objects, ~10 calls per live look** (`_plan_key`, `_live_key`, `live_rows`,
`bar_numbers`, `outlines`) – the repeated 2–3 s gaps after an 11k import (before and after this task alike), and the
sluggishness while such a model stands beside a crane. With the owner's 1,170 parts it is ~0.5 s. Also for a big load
once: `Parts` 4.8 s at 11,228 parts (support per unique mesh 2.9 s) and `core/lifting_load._edges_closed` 2.4 s.

**Owner's check:**
1. Install the update, open Fresing Render, File > New project.
2. 8 Lifting plan: place the AT-500 (as on 12 Dec).
3. 1 Import: import your engine STEP (Normal).
4. You should see: the progress line runs to "Import finished" and **within about 2–3 s** the window draws again –
   no white veil, no "Not Responding". Note the time from "Import finished" to a moving window.
5. Click the engine at Pick level 1 so it is all selected, 8 Lifting plan > Load > **Use selected parts**.
6. You should see: the load made within a few seconds (it was ~5 min). Note the time.
7. Send both times. A model of 10,000+ parts next to the crane will still stutter – that is task 0660.
