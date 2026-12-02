# 0342 – Import popup options: part size, bolts / nuts / washers, sub-assemblies, floor, remember

> **Lead 30 Nov (0415):** for "Bolts as one set (faster)" (= 0381b) measure `stress.orbit` (0435) too, and weigh "every
> repeated part (≥ 4 copies) as instances" (~1.7–2.5 x view, −23 % memory, drag 5.4 ms) against bolts only (~1.3–1.5 x,
> 12.8 ms) – say which in the report before building it. 0342 stays before the baseline (same store as 0340).

**Who:** worker · **Status:** done (0.2.316, 2 Dec) · **Branch:** `claude/happy-clarke-4w9uhp`
**Started by:** lead, 25 Nov 2026. These are the owner's choices of 12:38–12:4x; they were split out of 0340 on 12:5x so
that 0340's paint part gets full attention.
· **Model:** Opus · effort High
**Area:** Import lane. These are 0340's files:
- `blender/import_settings.py`, `core/import_options.py` (rows added).
- `importer/runner.py` and `importer/step_reader.py`, additive: parts that are left out are dropped before meshing.
- `importer/step_meta.py`, additive: the sub-assembly tree.
- `blender/build.py`: the floor.
- `blender/props.py`, `blender/reimport.py`, additive.
- Settings, additive in `settings_store.py` and `ui_settings.py`: the switch "Ask for import settings at each import".
- `core/functions.py`, additive.
- Their tests, guide, PC-check line, tour stop and CHANGELOG.

**Not:** `place.py` (call `place.put_on_floor`, don't edit it), the paint rule (0340), `lock.py`.
**Starts after:** **0340** is merged (and 0295, for the Settings files).

## Goal

The import popup from 0340 gets the owner's other options, all with defaults that change nothing unless the user
changes them.

## What to do

1. **Part size:** **All parts** (default) / leave out parts smaller than **5 / 10 / 25 mm** / **a number the user
   types** (mm).
   - Size = the part's largest bounding-box side, in its real units.
   - Say "Leaves out about N parts" when it can be known quickly (e.g. the file is in the import cache). Otherwise say
     "Counted during the import".
2. **Bolts, nuts, washers** (found by their names, `core/fasteners.parse`): **Include** (default) / **Simple** /
   **Leave out**.
   - Simple = a light shape: a plain hex or socket head + shank from size and length when known, else the part at Draft
     detail.
   - Say what you built and the triangles saved on the stress model.
3. **More options** (folded):
   - **Sub-assemblies to include:** a **Choose…** button opens a tree with tick boxes, all ticked by default. Unticked
     branches are not imported, and the list counts the parts left out.
   - **Put the model on the floor, centred:** on for the first model in an empty project. **Off by default when the
     project already holds a model**, because separate files keep their CAD positions to each other. A model update
     never moves the model.
4. **Use these next time without asking** (tick box, bottom left). Ticked means:
   - the choices are saved as the user's defaults (not the per-file colour list – only 0340's rule);
   - the popup is skipped;
   - Settings gets the switch **Ask for import settings at each import** to bring it back;
   - the message line says "Imported with your saved import settings – change them in Settings".
5. **Left-out parts are not imported** (owner: fastest).
   - They are dropped before meshing and **listed in the import report** (count + names, grouped by reason: size,
     fasteners, sub-assembly, welds off).
   - A sub-assembly that loses all its parts is not made.
   - **Model update / Import again with other settings brings them in**, as "new" in the update report, not "missing".
6. All choices are stored per model (0340's storage) and reopen with Model update / Import again.

## Watch

- Real app at 2560 px; the tick tree with a large model (stress model: thousands of rows – it must stay quick).
- Speed on the stress model with "smaller than 10 mm" + fasteners Leave out: import time, part and triangle counts.
- Every visible change gets:
  - a tooltip
  - a guide entry
  - a PC-check line
  - a tour-stop / function-list entry with `since=` / `changed=`
  - screenshots with `tools/ui_screens.py`

## Done when

- [ ] Part size (presets + own number), fasteners Include / Simple / Leave out, sub-assembly tick tree, floor + centred,
      "Use these next time without asking" + the Settings switch
- [ ] Left-out parts listed in the import report and brought back by a model update
- [ ] Tests added/updated; full suite passes; GitHub run green; real-app check
- [ ] Report below filled in, merged, released

## Design (worker, 1 Dec)

**One "leave out" record** – plain data, `core/import_options.leave_options(...)`: `{"min_mm": 10.0, "fasteners":
"simple" | "leave", "skip": [sub-assembly uids]}`; the defaults (all parts, fasteners Include, nothing unticked) are
`{}`, so an import with the defaults is byte for byte today's (same cache key, same reader command).

- **Reader** (`step_reader.py`, additive): `--leave <json file>`. After the tree walk and before any meshing it drops
  the part nodes of an unticked sub-assembly, the fasteners (by name, `fasteners.parse`) and the parts whose own box's
  largest side is below `min_mm` (`_part_size`, only when asked), in that order of reasons; an assembly with no part
  left is not made; meshes nobody uses are not meshed. Uids stay the full file's. `tree.json` gets `"leave"` (the
  options) and `"left_out"`: `[{"uid", "name", "reason": "subassembly" | "fasteners" | "size", "size_mm"}]`, and
  `"skip_not_found"` (unticked uids the file does not have). Everything left out → a plain error, nothing built.
- **Simple fasteners**: the part is meshed at the coarsest settings (Draft, 6 segments round), then
  `core/simple_fasteners.py` (pure, NumPy) replaces it by a plain head + shank (hex bolt / screw, socket / cheese /
  pan / button head, countersunk, nut, washer, stud / rod / set screw) along the round face whose radius fits the
  size's d/2, its extent read from the coarse mesh; anything it cannot read stays the coarse mesh. Mesh key: the
  `facets` dict gets `"simple": 1` (a model update never takes a full bolt's mesh for a simple one).
- **Runner** (`runner.py`): `ImportJob(..., leave=…)`; the cache key takes the options only when there are any; the
  older-cache prune keeps caches whose options differ.
- **Scan** (`step_meta.scan`): `"tree"` = the placed sub-assemblies `[uid, name, depth, parts, parent row]` (checked:
  the same uids as the reader on all 60 test models), fastener copies counted by name in `core/import_options`.
- **Window** (`import_settings.py`): Part size (All / < 5 / 10 / 25 mm / own number + "Leaves out about N parts" from
  a stored import of the file, else "Counted during the import"); Bolts, nuts, washers (Include / Simple / Leave out,
  with the count); More options (a fold): Sub-assemblies to include – Choose… shows the tick tree in the window (a
  UIList over `WindowManager` rows, filtered by folded branches with `foreach_get`), Put the model on the floor,
  centred (on for the first model of an empty project); bottom left "Use these next time without asking".
- **Stored per model**: `FRImportSettings` (props.py, additive) `min_mm`, `fasteners`, `skip` (JSON), `floor`; a
  model update / Import again opens the window with them, and without the window uses them.
- **Saved defaults**: prefs `import_ask` ("Ask for import settings at each import", Settings > General) and
  `import_saved` (JSON of the choices, no colour rows) – kept by `settings_store` like every pref. With ask off the
  window is skipped: new imports use the saved choices, a model update / Import again the model's own.
- **Floor** (`build.py` helper `put_on_floor_centred`): x/y centre of the model's box to 0, then `place.put_on_floor`.
- **Report**: `scene.fresing.report_left` lines (reason, count, names); a fresh import with parts left out shows the
  report box ("Imported X: N parts left out"); a model update lists parts the new settings leave out under "Left out"
  instead of "Missing", and parts left out before come in as "New".
- **0381b** (bolts as one set) is not built here: the report gives the weighing asked for (instances of every repeated
  part vs bolts only) from 0415's numbers; `stress.orbit` (0435) is not on `main` yet.

---

**Running beside it now (1 Dec 22:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
**The repository moved to `Fresing-nl` on 1 Dec. Until 0384 has merged, `tools/ci_status.py` on `main` still calls
`smholte/cad-render-animation`, which a web session's proxy refuses (claim, run status, logs).** Do your local work
first; **before your first `tools/ci_status.py` call, merge `origin/main` into your branch once
`git show origin/main:tools/ci_status.py | grep -c Fresing-nl` prints more than 0** (if it prints 0, keep working
locally and check again later). 0384 changes only address lines (in `learning.py` and `ui.py` among your files) – a
conflict there: take 0384's line.
**0384** org move steps 10–11, merges first (address lines: CLAUDE.md, docs, `core/repo.py`, `about.py`, `updates.py`,
`outputs.py`, `installed_apps.py`, `core/house_*.py`, `core/toolbox.py`, `core/tbf/`, `learning.py`, `ui.py`, the
installer, `tools/ci_*.py`, `tools/build_site.py`, `tools/assets_check.py`, `site/`) · **0342** import options
(`importer/runner.py`, `step_reader.py`, `step_meta.py`, `build.py`, `import_settings.py`, `core/import_options.py`,
`reimport.py`, `settings_store.py`, `ui_settings.py`) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) ·
**0409** drum side (`spool.py`, `core/spool.py`, `paths.py`, `core/paths.py`) · **0422** animation edits
(`animation.py`, `ui_motion.py`, `ops_motion.py`) · **0424** lifting (`lifting.py`, `lifting_zones.py`,
`core/lifting_zones.py`, `core/lifting_path.py`) · **0434** learning sets (`tour.py` sets, `tools/tour_versions.py`) ·
**0435** PC check orbit (`pccheck/stress.py`, `pccheck/orbit_child.py`) · **0445** queue (`queue.py`,
`ops_queue_schemes.py`, the queue rows of `ui.py`) · **0446** lessons (`lesson.py`, `highlight.py`, `lessons/`) ·
**0447** Learning hub (`learning.py`, `ops_learning.py`, `ui_tour.py`, `ops_tour.py`, `hub_progress.py`) · **0448**
start + set-up (`first_setup.py`, `locations.py`, `core/locations.py`, `ui_setup.py`, `ops_setup.py`, `panels.py`,
`backups.py`, `core/backups.py`, `ops_backups.py`) · **0449** Client view (`lock.py`, `ui_left.py`, `quiet.py`,
`ops_workspace.py`) · **0451** product video (`product_video.py`, `ops_product_video.py`) · **0452** pictures
(`cameras.py`, `states.py`, `weather.py`, `ops_scene.py`, `ui_weather.py`) · **0453** engineer points (`ops_tracks.py`,
`tracks.py`, `weld_symbols.py`, `core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py`, `place.py`) · **0454** sales
points (`ui_web3d.py`, `web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`,
`core/web3d_env.py`) · **0459** house looks (`logic.py`, `ui_top.py`) · **0461** G43 (`gcode.py`, `core/gcode.py`,
`core/toolchange.py`) · **0462** CNC Check (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
`ops_toolpath.py`) · **0463** Save as (`project_name.py`) · **0469** what a joint moves (`joint_show.py`;
`pccheck/stress.py` after 0435).
**Shared, additive only:** `props.py` (0342, 0422, 0451's index names), `pccheck/checks.py` (0435, 0461),
`core/functions.py`, `ui_topbar.py` (0447), the guide, the function list, CHANGELOG. **Waiting, not started:** 0460
(after 0422), 0450 (after 0434), 0468's T2–T6, 0467, 0287, 0360, 0370 – do not touch their planned files beyond your
Area.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 1–2 Dec 2026, branch `claude/happy-clarke-4w9uhp`.

**What changed:**
- **Import settings window** (`import_settings.py`): Part size (All / < 5 / 10 / 25 mm / Own number, with "Leaves out
  about N parts of M" when a stored import of the file tells, else "counted during the import"); Bolts, nuts, washers
  Include / Simple / Leave out (with the file's count by name); More options: Sub-assemblies to include (Choose… → a
  tick tree in the window, folds, search, Tick all / Untick all, "N unticked: leaves out M parts"), Put the model on the
  floor, centred (on for the first model of an empty project, off with a model already there, greyed for a model
  update); "Use these next time without asking" bottom left. The window opens at 620 × 1040.
- **Reader** (`step_reader.py`, `--leave <json>`): parts of unticked sub-assemblies, fasteners (Leave out) and parts
  under the size are dropped after the tree walk, **before meshing**; an assembly left without parts is not made; uids
  stay the file's own. `tree.json` gets `leave`, `left_out` (uid, name, reason, size) and `skip_not_found`. Everything
  left out → a plain error.
- **Simple fasteners** (`core/simple_fasteners.py`, new, pure NumPy): the fastener is meshed at Draft first, then
  replaced by a plain shape along its main round face: hex head + 8-sided shank, round / cone heads, rods, hex nut,
  flat washer; anything it cannot read keeps the Draft mesh. Its own mesh key (`facets["simple"]`).
- **Runner**: `ImportJob(leave=)`, options handed over in a file; the cache key carries the options only when there are
  any (an all-defaults import has today's key); the prune of older caches keeps caches made with other options.
- **Scan** (`step_meta.scan` → `tree`): the placed sub-assemblies with the reader's uids – checked equal on all 60 test
  models and on the Stress model (311 rows).
- **Stored per model** (`FRImportSettings.min_mm / fasteners / skip / floor`, marked "choice" in
  `tests/data/compat/fields.json`); a model update / Import again open the window with them and, without the window,
  use them. Import again with other options reads the file again; with the file gone it takes the stored copy and
  keeps its options.
- **Saved defaults**: prefs `import_ask` + `import_saved` (kept by `settings_store` like every pref); Settings >
  General > Import: the switch "Ask for import settings at each import", the saved line, "Forget them and ask again".
  With ask off: new files come in with the saved choices ("Imported X with your saved import settings – change them
  in Settings"), a model update / Import again with the model's own.
- **Report**: `scene.fresing.report_left` – "Left out: 4876 bolts, nuts and washers: ISO 4032 M20 – 8 HDG ×724, …",
  per reason (sub-assemblies, fasteners, size, weld bodies with Welds off, unticked uids not found). A new import with
  parts left out opens the report box; a model update lists parts the new options leave out as left out, not missing,
  and parts left out before come back as **new**.
- **Floor** (`build.put_on_floor_centred`): box centre to x = y = 0, then `place.put_on_floor`; the place becomes the
  model's rest basis. A model update never moves it.
- Guide section "Import options" (+ picture `window_import_options.png`, `window_import_settings.png` again),
  function `import.leave_out`, PC-check line `import.leave_out`, tour set + stop `leave_out`, real-app steps in
  `ui_test_import_settings.py` (16 → 24 checks), tests `test_import_leave_out.py`, `test_import_popup_options.py`,
  `test_import_options_independent.py`.

**Tested and measured** (4-core web machine, no graphics card; Stress model of `pccheck/stress_scene.py`, revision A,
11,228 parts, 206 MB, Normal):
- Scan before the window: 2.6 s; 311 sub-assemblies; 4,876 bolts, nuts and washers by name.
- Reader (helper processes on 3 cores), two runs each: all parts 63.2 / 64.7 s, "< 10 mm + bolts left out" 63.9 / 63.4 s,
  "bolts Simple" 64.2 / 63.4 s. **The read does not get faster**: 44 s is OpenCascade reading the file (every part,
  before anything can be left out), and the 4,876 bolts are only ~34 unique shapes, so meshing stays ~18 s.
- In the app (build + sort from the cache): all parts 7.3 s, 11,542 objects, 4.14 M placed triangles; "< 10 mm + bolts
  left out" **4.3 s, 6,666 objects, 3.29 M triangles** (no other part of the model is under 10 mm); "bolts Simple" 7.0 s,
  bolt triangles **0.84 M → 0.26 M** (−70 %), all 4.14 M → 3.55 M. On the floor, centred: +1.1 s (the lowest point read
  from every vertex), lowest point 0.000 mm.
- Simple shapes on the test crane: socket cap M24 216 → 72 triangles, hex bolt M30 120 → 48, same box (< 0.2 mm).
- The tick tree: 311 rows fill and refresh at once (one NumPy pass per tick).
- Tests: the new files (11 + 9 + 48), the import / update / settings / tour / function-list / compat-fields files;
  real app `--only importsettings` 24/24 (window picture checked at its size). Independent tester (a subagent that did
  not write the code, 48 tests from the brief): found 3 faults – a skip given as one string read as letters; Import
  again from a missing file stored the window's options instead of the stored copy's, so a later plain update brought
  8 bolts in unasked – fixed, all 48 pass.
- **0381b weighing (asked by the lead):** `stress.orbit` (0435) is not on `main`, so not measured here. From 0415's
  numbers: every repeated part (≥ 4 copies) as instances ~1.7–2.5 x pictures/s, −23 % memory, drag 5.4 ms, against
  bolts only ~1.3–1.5 x, 12.8 ms. **Recommendation: every repeated part**, with the bolts as its first case – the
  extra work is the same identity code (pick by matrix, hide / colour per instance) and it also covers chain links,
  gratings clips and repeated brackets.

**Open points / follow-up tasks:**
- Leaving parts out does not shorten the read itself (44 of 64 s on Stress): only skipping their transfer in
  OpenCascade would (0301 #2's reading work) – the options give the Blender side (objects, triangles, drag, view).
- "Leaves out about N parts" needs a stored import of the file; a first import says "counted during the import".
- Simple shapes cover hex / round / countersunk heads, rods, hex nuts, plain washers; eye bolts, T-bolts, cap / castle
  / square nuts, split pins keep the Draft mesh.
- The real-app test's window picture: the colours picture is cropped to its old size; on the owner's 2560 × 1440 screen
  the whole window (1040 px) fits.

**Version and runs:** released as **0.2.316** (2 Dec). GitHub runs: 3 – one cancelled (an early push by mistake), the
`[full run]` (green, 253 min end to end: it waited for runners behind other tasks), and
the run of the version commit (green, 31 min). That last one ran full, not catch-up: `main` had brought one more PC-check
Full line, so `MIN_LINES_FULL` went 180 → 181 after the merge, which is more than a version stamp. Waited ~1 h for the
version claim (0470, 0434, 0422 held it in turn).

