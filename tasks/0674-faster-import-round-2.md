# 0674 – Study: faster STEP import round 2 – where the time goes today (findings only)

**Who:** worker · **Status:** done – findings (14 Dec); waits for the owner's picks · **Branch:** `task/0674-faster-import-round-2`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0674-faster-import-round-2.md`, `tasks/0674/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

**0301** (`tasks/0301-study-faster-step-import.md`, branch `task/0301-study-faster-import`) measured import on 0.2.2xx;
since then 0341 (import speed options), 0342, 0345 (model update keeps objects), 0469, 0488, 0661 (16.5 → 2.4 s into a
crane project) and Normal 71.9 → 52.1 s on the owner's PC (7 Dec). Open: "0301 #2 split transfer – decide from the
owner's `heavy.import_stages`". Redo on the newest tag:
1. Time per stage (read, tessellate, transfer to Blender, materials / paint, tree, joints-ready, first draw) and per core
   count (1, 2, 4 – say what the web machine has) on the stress model, 0465's 25k and 100k ships, and an invented
   ~200 MB STEP (the owner's own files are ~211 MB).
2. Memory peak per stage (the 100k ship: 6.1 GB in 0552).
3. Each proposal of 0301 re-ranked: done / still worth it / dropped, with today's numbers; new ones (e.g. show the model
   while the rest loads, a cache keyed by the file's hash for a re-import, 0301 #2).
4. A prototype of the top one on the task branch with a before / after number. Choices for the owner.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0674/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0674/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 13–14 Dec 2026. No subagents (measurements; one small prototype).
App **0.2.523** (the newest tag, installed in a fresh settings folder). Runs: 0 GitHub runs (every push `[skip ci]`).

### In short

- **One cheap fix found, prototyped and measured: make an import's objects in name order.** Blender keeps its list of
  objects sorted by name and walks it for every new object; the app makes them in the tree's order, so on big models
  each new name lands in the middle of the list. On the 100k ship that alone cost **76 s**; in name order it is 7 s.
  Same objects, names, parents, meshes, places and slots, checked object by object. 100k ship from the stored import
  **154.7 → 71.1 s**, 25k ship 31.6 → 25.7 s, stress model 9.9 → 8.7 s (4-core web machine). It also helps every
  model update. Small, low-risk task: **build it first.**
- **After that, one stage is left that only one core does and that grows with the model: OpenCascade's "transfer".**
  It is 43–51 % of an import on your PC (expected): 26 s of the stress model's ~55 s here, 95 s of the 100k ship's. On
  the 100k ship 55 of those 95 s are OpenCascade handling 99,000 placements, not shapes. Splitting it over helpers
  (0301 #2) measured 2.3–5.2 × faster on 4 cores – the big change, risky: do it after your own file's numbers.
- **More cores help only the meshing**: stress 107 → 71 s from 1 to 4 cores, the parse, the transfer and Blender's side
  do not move. **2 cores = 1 core** today (the reader uses no helpers below 3 cores).
- **Memory:** the peak of an import is the weld search after it (100k ship: 1.4 → **6.1 GB** in that step), not the
  reader (4.1 GB with 3 helpers). On your PC the reader's 23 helpers add an expected ~6 GB while they run.
- First draw (software drawing here, no graphics card) 1.0–2.9 s, the B-spline model 6.7 s (12.7 M triangles); the
  first click of Add joint 0.15–0.8 s. Neither is where the time goes.

### What was measured, where

**4-core web machine** (Intel Xeon @ 2.1 GHz, 15 GB, no graphics card), real Blender 5.2.3 in the background with the
app 0.2.523 (`tasks/0674/time_import.py`: a fresh Blender per run, import cache cleared, Normal, every stage by a clock,
memory of Blender + reader + helpers sampled 5 × a second and tagged by stage). Cores limited with `taskset` (the reader
picks its helpers the app's own way). First draw in the real app under xvfb (`first_draw.py`). Models, all invented and
written at run time (`make_models.py`, nothing committed):

| Model | file | placed / unique parts | unique triangles | objects |
|---|---|---|---|---|
| **stress** – PC check Stress's topside | 206 MB | 11,228 / 1,995 | 1.15 M | 11,542 |
| **ship 25k** – 0465's work vessel | 132 MB | 23,840 / 3,227 | 0.93 M | 24,913 |
| **ship 100k** | 379 MB | 98,933 / 7,635 | 2.05 M | 101,782 |
| **B-spline 200** – Heavy maker × 4, every face a B-spline (CAD-like surfaces), the size of your own ~211 MB files | 195 MB | 11,968 / 2,400 | 12.73 M | 12,081 |

### 1. Time per stage and per core count (seconds, web machine)

All four models with 1 / 2 / 4 cores, every stage and the memory per stage: `tasks/0674/results/TABLES.md`. The 4-core
runs:

| Stage | cores | stress | ship 25k | ship 100k | B-spline 200 |
|---|---|---|---|---|---|
| reader starts (Blender's Python) | 1 | 0.8 | 1.0 | 0.8 | 1.0 |
| **parse** (OpenCascade reads the text) | 1 | 14.2 | 9.2 | 25.0 | 12.4 |
| **transfer** (shapes, names, colours, tree) | 1 | **26.2** | **19.4** | **94.9** | **26.4** |
| names, tree, part keys | 1 | 0.8 | 0.8 | 2.0 | 1.0 |
| **meshing** (3 helpers) | 3 | 18.0 | 9.4 | 28.0 | 47.5 |
| write cache, reader ends | 1 | 2.7 | 2.7 | 8.4 | 3.2 |
| Blender: cache read, meshes, **objects** | 1 | 3.1 | 8.2 | **74.4** | 6.3 |
| Blender: sorting | 1 | 1.7 | 3.1 | 11.3 | 2.2 |
| Blender: **weld search** after import | 1 | 1.1 | **14.2** | **26.6** | 1.0 |
| Blender: surroundings, structure, bounds, camera, rest | 1 | 2.1 | 4.0 | 16.4 | 2.4 |
| **whole import, 4 cores** | | **70.8** | **72.2** | **287.9** | **103.5** |
| whole import, 2 cores / 1 core | | 103.0 / 107.2 | 88.8 / 85.7 | 343.9 / 359.0 | 165.0 / 196.7 |
| meshing: all parts' seconds added / biggest part | | 53 / 1.4 | 26 / 0.9 | 79 / 1.0 | 139 / 0.25 |
| first draw / next draws (real app, software drawing) | | 1.05 / 1.0 | 1.12 / 1.1 | 2.92 / 3.0 | 6.73 / 6.8 |
| ready for joints: click boxes + first ray | | 0.15 | 0.21 | 0.82 | 0.77 |

- **Only meshing gets faster with cores.** With 2 cores the reader uses no helpers at all (`worker_count`: "none below
  2"), so 2 cores is 1 core; on 4 cores 3 helpers mesh and the main process waits.
- **The transfer is all geometry on the plain models, and placements on the big ship.** The shapes alone (each part's
  shape, no document) took 18.1 s of the 25k ship's 17.3 s transfer – names, colours and tree are free. On the 100k
  ship the shapes alone took **38.7 s** of 92–95 s; switching OpenCascade's colours off (89.4 s), names off (94.2 s),
  both (92.6 s) or reading without the document at all (87.5 s) changes nothing: ~55 s is OpenCascade translating
  99,000 placed copies (~0.5 ms each).
- OpenCascade switches the app does not set today: GD&T, materials, views and metadata off: 17.9 vs 17.3 s (no gain on
  these files; a real file with GD&T may differ – not measured). Shape healing cannot be switched off from Python in this
  build (its flags type is not bound); the old "sequence" setting does nothing any more (17.8 s).
- A content hash of the file is cheap: 0.17 s at 206 MB, 0.29 s at 379 MB (sha1, file in memory).

**Your PC (Ryzen 9 9900X, 24 threads, 47 GB) – an expectation, not measured.** One-core stages taken as ~1.8 × faster
per core than this Xeon, meshing = all parts' seconds / 23 helpers (at least the biggest part). Cross-check: 0465's ratio
from your 25 Nov Stress run gave 31 s for the stress model; this gives 31 s.

| Model | today, expected | of it: transfer / parse / Blender / meshing | with objects in name order |
|---|---|---|---|
| stress | ~31 s | 48 % / 26 % / 15 % / 4 % | ~30 s |
| ship 25k | ~35 s | 30 % / 14 % / 46 % (weld search 22 %) / 2 % | ~32 s |
| ship 100k | ~146 s | 36 % / 10 % / 49 % / 1 % | **~104 s** (transfer then 51 %) |
| B-spline 200 | ~34 s | 43 % / 20 % / 19 % / 10 % | ~34 s |

### 2. Memory peak per stage (4 cores, MB: Blender alone / Blender + reader + helpers)

| Stage | stress | ship 25k | ship 100k | B-spline 200 |
|---|---|---|---|---|
| reader starts (4 programs) | 401 / 1,212 | 404 / 1,392 | 401 / 1,236 | 404 / 1,352 |
| parse | 401 / 2,799 | 404 / 2,314 | 401 / 3,886 | 404 / 2,626 |
| transfer, meshing, write | 401 / 2,892 | 416 / 2,442 | 445 / 4,129 | 404 / 2,975 |
| Blender: meshes, objects | 490 | 626 | 1,427 | 1,175 |
| Blender: **weld search** | 1,059 | 1,933 | **6,086** | 1,622 |
| Blender: surroundings (end) | 1,371 | 2,238 | 6,062 | 2,103 |
| **whole import** | **2,892** | **2,442** | **6,086** | **2,975** |

The reader process holds the parsed file (1.1–2.7 GB); each helper starts at ~270 MB. On your PC (expectation): 23
helpers ≈ +5–6 GB during the read, so the stress model's reader phase ~8 GB, the 100k ship's ~10 GB – on your PC the
read, not the weld step, is then the peak; both fit in 47 GB. The 100k peak (0552: 6.1 GB) is the weld search: it copies every candidate part's mesh
into world space at once (`weld_cad.meshes_of`).

### 3. 0301's proposals re-ranked, and new ones

| # | Proposal | Status today | Gain, your PC (expected) | Risk / work |
|---|---|---|---|---|
| 0301 #1 | Blender build: attribute API, one walk for looks, bounds in NumPy | **done** (0366: meshes 4.5 → 1.8 s, sorting 2.9 → 1.4 s on Big) | – | – |
| 0301 #2 | **Split the transfer over helpers** (each parses the whole file, transfers and meshes its share; tree, names, colours and placements from the file text) | **still worth it – now the biggest stage.** Measured on 4 cores: transfer stress 24.9 → 11.8 s, 25k 17.3 → 7.4, B-spline 23.9 → 8.8, **100k 92.2 → 18.0** (it skips OpenCascade's placements); parse stays (each helper parses: 1.1–2.7 GB each, 100k parse 26 → 31 s with 4 at once) | stress −11 s, B-spline −12 s, 100k −47 s (with ~8 parsing helpers, memory-bound) | high: the tree, instances, colours on faces, mirrored placements, AP203 / 214 / 242 re-done from the text; today's reader kept as the oracle. L |
| 0301 #3 | Model update reuses unchanged parts | **done** (0324 mesh keys, 0345 keeps objects). Open: the update still parses and transfers the whole file – after #2 a helper could skip the shapes of unchanged parts | after #2: most of the transfer on an update | medium. M |
| 0301 #4 | Show the model early (Draft at once) | **dropped** – meshing is 1–10 % on your PC | ≤ 3 s | – |
| 0301 #5 / #6 / #7 | OpenCascade binary, shared memory, OpenCascade's own parallel options | **dropped** – measured again: no parallel read, the switches give nothing | 0 | – |
| **N1** | **Objects in name order** (`build.make_objects`) – **prototyped** | 100k objects 83.7 → 7.4 s, from the stored import 154.7 → 71.1 s; 25k 31.6 → 25.7; stress 9.9 → 8.7; identical result (object-by-object dump), 89 build / import / update tests pass | 100k −42 s, 25k −3 s, stress −1 s; every model update and Import again too | low. S |
| **N2** | **Weld search after import on big models**: read only the candidates' meshes, no world-space copy of all at once; on very big models after the model is shown | 25k 14 s (22 %), 100k 27 s, +4.7 GB on the 100k ship | 25k up to −8 s, 100k up to −15 s (run after the model is shown), peak memory 6.1 → ~2 GB (expected) | medium (welds lane). M |
| **N3** | **Stored import found by the file's content** (hash of the file's data, its header date left out), not by path + date | a copy of the same file elsewhere, a re-download, the ToolBox hand-over or an unchanged re-export are read again in full today | the whole read (stress ~26 s, 100k ~75 s) when it applies; 0.3 s hash | low. S–M |
| **N4** | **Helpers on small PCs**: 2–3 cores get helpers too (or the main process meshes beside them) | 2 cores = 1 core today; on 4 cores the main process waits while 3 helpers mesh | your PC: nothing; a 4–8-core laptop −20–30 % of the meshing | low. S |

### 4. Prototype (task branch `task/0674-faster-import-round-2`, never merged)

`fresing_render/blender/build.py` `make_objects`: the new objects are made first, in name order (stable sort, so every
copy of one name keeps the tree's order and gets the same ".001" … as before), then filled in in the tree's order as
before (`FR0674_PRESORT=0` = the old order, for the comparison). How it was found (`tasks/0674/link_test.py`, plain
Blender, 100,000 empties): unique names 7.1 s; the ship's real names in tree order **53.7 s**; numbered by the app
itself 54.6 s; numbered "#n" 57.5 s; **the same names sorted 2.9 s** – Blender's sorted list, not its name search.

| From the stored import (4 cores) | before | after |
|---|---|---|
| ship 100k: objects / whole | 83.7 / 154.7 s | **7.4 / 71.1 s** |
| ship 25k: objects / whole | 6.6 / 31.6 s | 1.2 / 25.7 s |
| stress: objects / whole | 1.9 / 9.9 s | 0.8 / 8.7 s |

Tests run on the branch: `test_build_speed.py`, `test_importer.py`, `test_update_keeps_objects.py`,
`test_model_update.py`, `test_model_update_names.py`, `test_update_reuse.py`, `test_hidden_inside.py` – 89 passed.
Not done: a second import into a project that already holds a big model (its names sort among the old ones – no worse
than today), the copy / bring-in paths (`copy.py`) that also make many objects.

### Choices for the owner

1. **Build "objects in name order" now?** ★ **Yes** – 42 s off a 100k import on your PC (expected), same result, small.
2. **The big reader change (split transfer) – decide after the numbers of one of your own ~211 MB files?** ★ **Yes,
   after** – the first task adds "Copy import times" to the import's report; you import one of your files once and
   paste the line (numbers only). If transfer is under a third of it, the big change waits.
3. **Find a stored import by the file's content** (a copy or a re-download of the same file opens from the store in
   seconds)? ★ **Yes** – cheap, and the ToolBox hand-over copies files. Say if you often import one file from two places.
4. **Very big models (over ~20,000 parts): weld search after the model is shown, or only on "Find in CAD file"?**
   ★ **After the model is shown, in the background** – the model is there sooner and nothing is lost; "only on the
   button" would save more but finds nothing by itself.

### For the lead

| # | Title | Files owned | Waits for | Model · effort |
|---|---|---|---|---|
|  | **Import: objects in name order + "Copy import times"** (N1 from the prototype; one line of stage times in the import's report, the reader's stats + `build.LAST_TIMES`; a test that a build in name order equals the old one object by object, and a speed test on a made-up 20k tree) | `blender/build.py`, `blender/ops_import.py` (report line), `tests/test_build_speed.py` | – | Sonnet · Medium |
|  | **Stored import found by content** (N3): key = hash of the file's DATA section + quality + options; the path index (Import again, the stored imports list) points at it | `importer/runner.py` (`cache_key`, `cache_dir_for`), `blender/ops_import.py` (again entries), `tests/test_importer.py` | after row 1 (both in `ops_import.py`) | Opus · Medium |
|  | **Weld search on big models** (N2): candidates' meshes only, world copies a chunk at a time; over ~20k parts after the model is shown (owner's pick 4) | `blender/weld_cad.py`, `core/weld_cad.py`, `blender/import_settings.py` (its call) | owner's pick 4; welds lane free | Opus · High |
|  | **Helpers on 2–4 cores** (N4): the main process meshes beside its helpers, 1 helper allowed | `importer/step_reader.py` (`worker_count`, `_Helpers.run`), `tests/test_importer.py` | – (before the split) | Sonnet · Medium |
|  | **Prep of the split transfer** (0301 #2): tree, placements, names, colours from the file text; A/B against today's reader on every test model; memory-bound helper count | prep: `tasks/NNNN_prep/`, prototype in a new `importer/step_text.py` + `step_reader.py` on its prep branch | owner's pick 2 (his numbers) | Opus · High |

- None of these touch a running task's files tonight (0585g: `props.py`, `animation.py`, `ui_motion.py`,
  `ops_motion.py`, `blender/steps/`). `build.py`, `reimport.py` and `importer/` are full-run files.
- Row 1 also speeds up a model update (it makes objects through `make_objects`); `copy.py` (bring in from another
  project, 0551c) makes many objects too – worth the same check in that lane.
- No pictures: nothing in this study changes what the owner sees.

**Open points:** your own file's stage numbers (pick 2); a real CAD file with GD&T (the GD&T / views switches); the
first draw on a graphics card (here software drawing); the stage times of a model update at 100k (0465: out of memory
on 15 GB – not tried again).

**Scripts and results:** `tasks/0674/` – `make_models.py`, `time_import.py`, `time_transfer.py`, `first_draw.py`,
`profile_build.py`, `link_test.py`, `table.py`; `results/` – `imports.jsonl` (every run), `TABLES.md`, `transfer.jsonl`,
`transfer_shapes_only.jsonl`, `first_draw.jsonl`, `presort.jsonl`, `link_test.txt`, `profile_build_100k.txt`.
