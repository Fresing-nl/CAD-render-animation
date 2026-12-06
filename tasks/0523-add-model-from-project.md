# 0523 – Bring a model from another project, and copies land beside

**Who:** worker · **Status:** done (0.2.382, 6 Dec) · **Branch:** `task/0523-add-model-from-project`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** `blender/copy.py` (a shared core: bring a set of objects with its set-up from a project file), `blender/ops_copy.py`, a new `blender/ops_from_project.py` (the window), `blender/ops_import.py` / the 1 Import panel (one button "Add model from project…"), `blender/place.py` + `ops_place.py` ("Move by…"), `form_window.WINDOWS` (one entry, after 0480c if it is running); `props.py` additions; tests.
**Not:** Ctrl+C / Ctrl+V across projects (0524 – but build the core so it only needs a file path); the model update itself.

## Owner's picks (4 Dec 2026 21:52)

F2 add ★ (owner's note: also Ctrl+C / Ctrl+V across projects, same core, after the window → 0524) · F3 beside ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Copy / Paste (0293) works inside one project only: `ops_copy.clipboard()` keeps object names of the open scene, so another project finds nothing; Import again brings only the bare model – no joints, cables, drums or looks (B4 P6, B6 P3 (a): "pull my drum project into my vessel project"). A second import lands exactly on the first (B3 pick 1). **Why it matters:** a whole ship will be built from modules, one STEP per module, each with its own set-up (0465 point 7).

## Do

1. **The core** (`copy.py`): from a project `.blend` on disk, bring one model (or sub-assembly) with everything 0293's copy carries – joints (pose, limits, couplings inside), cylinders, mechanisms, way covers, hoses / drag chains, cables, drums / spools, labels, logos, groups, looks, paint schemes it uses – appended (not linked), names made unique (" (2)" as 0293), what reaches outside the model left out and said. Shapes shared where 0293 shares them. One undo step. Big models: only the brought objects are touched (owner's rule, 0468).
2. **The window** "Add model from project…" in 1 Import: pick a project file → its models listed with a small picture (the project's saved thumbnail) and part count → Add. Recent projects listed first.
3. **Where it lands** (decided by the lead with the owner's ship case): **at its own coordinates by default** – modules cut from one ship model share its origin and line up by themselves; a tick "Beside what is there" for the other case. Then Move / turn opens.
4. **Beside** (F3): a Copy / Paste and a second import of the same file land beside the first (clear of its bounding box, along X, 10 % gap); **"Move by…"** in Move / turn takes a distance + direction (X / Y / Z or a picked edge).
5. **The model update** of a brought model follows its own STEP (the source path comes along); say in the guide what happens when the other project changes later (nothing – it is a copy).
6. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] the drum project's drum + cable brought into the vessel project works (spool turns, cable pays out); two modules of 0465's ship generator brought from two projects line up at their own coordinates; a copy lands beside
- [x] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [x] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026 (one worker session, no subagents).

**What changed:**
- **The core** (`copy.py`): `copy.bring(scene, path, uids=None, scene_name="", beside=False)` brings models,
  subassemblies or parts of a project file on disk with everything Copy / Paste carries (joints with pose, limits and
  couplings inside, cylinders, mechanisms, way covers, hoses / drag chains, cables read from CAD with their drums,
  labels, logos, welds) and their looks. It appends the other project's scene for a moment (every appended datablock
  renamed with a temporary prefix at once, so nothing is found by name instead of this project's), reads the set-up
  there with the paste's own code in that scene's context, makes the copies here, then removes the appended scene and
  every appended datablock nothing uses; what the copies use stays (appended, never linked) and gets its own name back.
  One undo step; a failure rolls everything back. `copy.read_project(path)` lists a file's models (name, part count,
  first subassemblies) without leaving anything behind (read once per file version). **0524 only needs a file path:**
  `bring` takes a path and part IDs.
- **Looks:** a brought part keeps its look: when this project's group of the same name looks different, its parts go
  to "<name> (2)" with their own look (the window says so); own materials and the paint schemes naming its groups come
  along.
- **Refused, in plain words:** no file, not a .blend, the open project, a project from a newer app (its format stamp is
  read and taken off the appended scene, so this project never turns look-only).
- **The window** (`ops_from_project.py`, 1 Import > **Add model from project…**, a function window – the one entry at
  the end of `form_window.WINDOWS`): Recent projects first (Blender's own list), the file, its saved thumbnail, its
  models with part counts (ticks; an arrow shows the subassemblies), **Beside what is there**, Add; Move / turn opens
  for it.
- **Where it lands:** at its own coordinates by default (modules line up); ticked, beside. **Beside** for Copy / Paste
  and for a second import of the same file (STEP and mesh, `ops_import._beside`): along +X, clear of every model's box,
  a tenth of its width between (Paste used 20 %).
- **Move by** in Place / Move / turn: Distance + X / Y / Z (World or Model axes) or **Edge** (Pick an edge: click an
  edge of a part in the view; works from the Move / turn window too). New saved fields `FRPlaceSettings.by_distance`,
  `by_axis` (items X 0, Y 1, Z 2, EDGE 3), `by_edge`, `by_edge_part` – in `tests/data/compat/fields.json`.
- A brought whole model keeps its STEP source path, so Update to new revision… follows its own file; a brought
  subassembly is frozen as a copied one ("copy of BOOM.ASM (module 1.blend)").
- Guide: new section "Add model from project" (anchor `from-project`), Move by in Place, "beside" for Paste and a second
  import; pictures `panel_1_import.png`, `panel_2_place.png`. Function `import.from_project` (+ `structure.place`,
  `import.two_copies` changed); PC-check line `place.from_project` (`MIN_LINES_FULL` 203); tour set + stop
  `from_project` (`MIN_LINES_TOUR` 146); the import set's second crane now lands beside by itself (its manual shift
  removed, its check tests that they do not overlap).

**Names in the brief that differ on main:** `ops_copy.clipboard()` is `copy.CLIP` (a dict); 0465's ship generator is
not on main, so the modules test makes its own two module projects (the test crane at x 5 m, the cable paths model at
y -3 m turned 90°); the "vessel project" is private / too heavy for a test: the drum + cable case is the cable paths
model's winch drum and wire rope brought into a crane project (pure test, PC-check line, real-app test).

**Tested and measured** (4-core web machine, Blender 5.2.3 as a module and the real app under xvfb):
- `tests/test_from_project.py` (9 tests): the winch's drum + rope brought into a crane project – the rope pays out, the
  drum turns, no appended scene or datablock left; two modules from two projects at their own coordinates (same world
  matrices to 1e-5); beside (whole steps of width + 10 %, along X only); a different look kept in "<group> (2)"; a
  subassembly frozen; refusals (not a .blend, no file, the open project, a newer format); a second import beside; Move
  by along Y and along a picked edge; names this project has too ("Scene", "TEST.PATHS").
- Real app `fromproject` (`tools/ui_test_from_project.py`, 19 checks, ~40 s): Recent projects, the window, Add,
  beside, Move / turn opens, Ctrl+Z one step, the Client view refuses. Its first run found two faults the module tests
  had not: a project whose scene and model have this project's names listed them as "Scene.001" / "TEST.PATHS.001"
  and Add then failed – fixed (each appended object's and scene's own name is read from the file).
- PC check `place.from_project` here: OK, 10.5 s (read 0.06 s, bring with a cable 1.4 s).
- Tour sets `import` and `from_project`: built, Go + check, no clashes.
- Runs: 2 full runs. Run 47545009660 red: `place.from_project`'s `since=` was a version later than the app's, the
  from_project stop's title was 55 characters (the side panel fits 32) – both fixed – and
  `test_drum_side_0409_independent.py::test_wind_speed_ten_layers_twenty_turns[LEBUS]` took 1.517 s against its 1.5 s
  box (core/spool.py, not touched here; it passed 3 of 3 here – a timing test near its limit on a slow runner:
  spool lane). Run 47559797087 green (every job). Claim 0.2.380 at 01:49 (after waiting about 4 h behind other tasks); the merge of main ran full (run 47590080326 – conflicts in `tools/ci_*` settled by hand); the same spool timing test failed again (1.553 s) and its job was re-run – green. In the gap between that job and the verdict no run counted as going, the claim had passed 45 min, and task 0480c took it over (02:55): so a second claim, a merge of main with 0480c and 0531 and the version 0.2.382 (claimed 04:14). Run 47602397030 (full: conflicts in `tools/ci_*` again) red: `test_tour.py::test_every_stop_is_complete` caps the tour at 150 stops and this task's stop is the 151st – the cap is 200 now. Run 47605302369 green (full), fast-forward of main at e565d012. In all 6 full runs (2 before the claim, 4 after, one of them a re-run job).
- Local: `test_copy*`, `test_place*`, `test_form_window`, `test_import_again`, `test_same_step_twice`, `test_mesh_import`,
  `test_weld*`, `test_model_update_names`, `test_tour.py` (182), `test_tour_clash` (import, from_project).

**Open points / follow-up tasks:**
- Painted faces (face groups) of a brought part keep their face data, but a face group that only the other project has
  is not created here: such faces take this project's look (small; 0524 can take it).
- A second import of the same file lands beside without a word in the message (the import tests read its exact
  text); the guide says it.
- `logic.apply_rules` runs over the whole scene after a bring (as Paste does); on a very big project that is the slow
  part (not measured on the stress model).
- A cable into the sea, drawn cables, tracks, animation steps and cameras are left out and said (as Paste).
- Spool lane: `test_drum_side_0409_independent.py::test_wind_speed_ten_layers_twenty_turns[LEBUS]` (1.5 s box) took 1.517 s and 1.553 s on two slow runners – a timing box near its limit, not this task's code.
- CI tools: the claim timed out while a re-run of one failed job had just finished and the verdict was not yet queued (no run counted as going for that moment) – `claim_expired` could count a run whose jobs were re-run in the last minutes.

**Owner's check** (on your PC, ≤ 5 steps): 1. Open a project with a model and its joints, save it, then File > New
project. 2. 1 Import > **Add model from project…**: your project is at the top – click it, the model is ticked. 3. Click
**Add**: the model stands where it stood, with its joints (4 Motion) – Move / turn opens. 4. Import the same STEP file
twice: the second lands beside the first. 5. In Move / turn: Distance 2000 mm, Edge, **Pick an edge**, click a long
edge, **Move by**: it moves 2 m along that edge.
