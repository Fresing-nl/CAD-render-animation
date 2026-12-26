# 0512 – Asset libraries 7: before a project, a 3D page or a Viewer file leaves the PC – what may not be passed on

**Who:** worker · **Status:** done (0.2.399, 7 Dec) · **Branch:** `claude/cad-render-task-0512-t4gzuj`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, pick travel-check) · **Model:** Opus · effort Medium
**Area:** new `core/travel_check.py` (no Blender), new `blender/travel_check.py` (the walk + the window),
`blender/ops_web3d.py` (one call before the export), the place(s) where a project is saved for sending / exported (find
them: Export… / Save a copy – one call each); appends to `core/functions.py`, `pccheck/checks.py`; tests, guide.
**Not:** `core/libraries.py` (read `fr_lib` with 0507's `read_stamp`; never edit the table); 0364's pack cap in outputs
(the pack's own half-size rule stays its own); the Viewer export (it does not exist yet – the Viewer tasks V1–V6 get a
line "call `travel_check` before writing a Viewer file" when the lead briefs them).

## Owner's pick (4 Dec 2026 20:48)

**travel-check ★** – before sending a project, a 3D page or a Viewer file: list any asset whose licence does not allow
passing it on. It protects the user and Fresing; it sits beside 0364, not instead of it.

## Do

1. `core/travel_check.py`: `check(items, target)` with target `project` / `page` / `viewer`; an item = what `fr_lib`
   says (+ linked library files whose path is inside a library cache, + Blendkit files in the project's sub-folder).
   Rules: `pass_on` false → listed; unknown source / licence → listed for `page` and `viewer` as "unknown – check its
   licence"; Blendkit Royalty Free → fine in a `project` sent to a client (their users' terms allow it "as part of the
   project" – one info line), listed for `page` / `viewer` until Blendkit answers; CC0, own, Company → fine. Plain
   words per row, tested.
2. `blender/travel_check.py`: walks only datablocks that carry `fr_lib` and the project's linked libraries (never every
   object – big models); a window when something is listed: "These 2 Blendkit models may not be put in a public web
   page: **Leave them out** · **Replace by a grey box** · **Export anyway (your responsibility)**"; nothing listed →
   no window, no delay.
3. One call before the Web 3D export (`ops_web3d.py`) and before each place a project is saved / exported for sending.
4. Tests (pure rules; real-app: a project with a stamped RF item → the page export asks, the project export does not),
   PC-check line (the walk's time on the stress model), guide (what the check looks at, what it never does: it does not
   upload or report anything), function entries.

## Done when

- [x] The 3D page export and the project export ask when an item may not travel; nothing changes for projects without
      outside assets
- [x] tests; **one `[full run]`** green; merged; released; report with an **"Owner's check"** line (a project with a
      Blendkit item from 0511, if merged – else the test item: export a 3D page)
- [x] TASKS.md: this row done

**Running beside it now (lead 4 Dec 21:0x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.360): **0402** `__init__.py`, `blender/form_window.py`, `locations.py`, `ops_sea.py`, `props.py`,
  `sea_settings.py`, `surroundings.py`, `ui.py`, `ui_sea.py`, `ui_vessel_motion.py`, `core/functions.py`,
  `locations.py`, `sea.py`, `sea_types.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`
- running: **0360** `blender/assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` … · **0477a** (colours: `prefs.py`, `ui_settings.py`, `joint_show.py`, new `app_colour.py`,
  `tint_draw.py` …) · **0480a** `product_video.py`, `ops_product_video.py`, `props.py`, `ui_gcode.py`, `ops_gcode.py` ·
  **0501** `props.py`, `spool.py`, `ui_spool.py`, `core/spool.py`
- green, claim queue: **0499** `hub_progress.py`, `ops_toolbox.py`, `ops_tour.py`, `project_name.py`, **`tour.py`** ·
  **0498** `animation.py`, `fade.py`, `props.py`, `tree.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`,
  `joints.py`, `logic.py` … · **0385** `.github/workflows/assets-release.yml`
- briefed, not started: 0502, 0476a–c, 0481a (`prefs.py`, `ui_settings.py`, `ui.py` `fold`), 0480b, 0480c; this lane's
  own 0506 → 0512
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions): add only; whoever merges second adds one more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 6–7 Dec 2026, branch `claude/cad-render-task-0512-t4gzuj`.

**What changed:**
- `core/travel_check.py` (no Blender): the rules – licence says no → listed for project, page and Viewer; Fresing,
  own, company, CC0 or "may be passed on" → fine; Blendkit Royalty Free → one info line in a project copy ("may go to a
  client as part of the project"), listed for a page / Viewer file; unknown → listed for a page / Viewer file only
  ("unknown – check its licence"); a linked file → info line in a project copy (it is not inside it). The question in
  plain words ("These 2 Blendkit models may not be put in a public web 3D page"), one row per item. Items from 0507's
  stamp (`read_stamp`), an `asset.json`, a library cache's listing, a Blendkit download folder.
- `blender/travel_check.py`: the walk – a "has `fr_lib`" test per datablock (objects, collections, materials, images,
  worlds, node groups; nothing else is read of an unstamped one) + the project's linked library files; for a page only
  what the page holds (shown models, a 360° photo only with Surroundings "As in the project"). The question
  `fresing.travel_ask` (a popup: Leave them out · Replace by a grey box · Export anyway (your responsibility), Go on);
  `apply` / `Applied.restore`: a page hides a model, a project copy unlinks it for the moment (and its own mesh), looks /
  pictures / skies become a plain grey stand-in (`user_remap` both ways), a listed 360° photo leaves the page, Grey box
  puts a grey box at the model's bounds. The open project never changes.
- **Web 3D model > Export…** (`ops_web3d.py`): `travel_check.ask` at the top of `invoke`, `apply` before the job,
  `restore` in `_stop` and the direct path; the answer travels in a hidden `travel` property (also through the shadows
  question). **File > Save Copy…** is now `fresing.save_copy` (`quiet.py`, `FILE_KEEPS`): the check, a file window, then
  Blender's own `save_as_mainfile(copy=True)`; refused over the open project and for a look-only project
  (`compat.blocked`).
- Function entry `help.travel_check`, guide section "Before it leaves your PC: the travel check" (anchor
  `travel-check`), PC-check lines `libraries.travel_check` (Full; `MIN_LINES_FULL` 215) and `stress.travel_check`,
  `form_window.POPUPS` += `fresing.travel_ask`. No saved field (operator properties only).

**Tested and measured** (4-core web machine, bpy module 5.2.3): `tests/test_travel_check.py` 26 tests (rules, the
question's words, items from stamp / sidecar / listing / Blendkit folder, the walk, page invoke asks and an RF item in a
project does not, Leave out / Grey box / anyway + restore, a 360° photo leaves the page, Save Copy leaves the items out
of the file while the project keeps them); test_functions, test_form_window, test_stress, test_quiet*, test_pccheck,
test_user_guide, test_project_name green. PC check `libraries.travel_check` OK (2.1 s; the walk on the plain crane
0.06 ms); Stress (small model, 1,754 objects) `stress.travel_check` 0.8 ms. bpy module: the walk over 20,000 objects
with no stamp well under 0.5 s (~12 ms for 100,000 measured by hand). No subagents, no independent review (no
Windows code, a contained change).
GitHub runs: full run 1 red (one test: the new function entry was shown in the Client view, where Save Copy is locked – now kept out of it), full run 2 green (47720765126, long – queued behind other tasks' merges); after the claim (0.2.399, ~5 h of waiting for it) a full run again because `MIN_LINES_FULL` in `tools/ci_check_pccheck.py` was settled by hand (main 218 + 1 = 219), green (47783864222); a task-list merge of main on top, then the fast-forward. 0516 has not merged: it merges main for `ops_web3d.py` (6 small places of this task).

**Owner's check:** 1. Open the test crane, 5 Scene & Render > Background: **+** (Add my own) one of your photos and use
it. 2. Web 3D model: Surroundings **As in the project**, **Export…** – nothing is asked (your own photo). 3. With a
Blendkit model from 0511 (once merged) in the project: **Export…** asks "This Blendkit model may not be put in a public
web 3D page" – pick **Replace by a grey box**, Go on: the page shows a grey box there, your project still has the model.
4. File > **Save Copy…**: no question for that model; the message says it may go to a client as part of the project.

**Open points / follow-up tasks:**
- The real-app test of the window itself (a click on Go on) was not added: the invoke path is tested in the bpy module
  with the window opener replaced; the PC check runs the rest in the real app.
- In Full access, Blender's own File menu keeps Blender's Save Copy (no check) – the quiet menu (every other workspace)
  has the checked one.
- Leave out in a project copy drops the model and its own mesh; pictures used only by an unstamped look of that model
  still travel (0511 should stamp a Blendkit model's looks and pictures too, then they are listed and greyed).
- The Viewer file (V1–V6): call `travel_check.ask(context, "viewer", self)` / `apply(scene, "viewer", choice)`.
- `ops_web3d.py` changed in 6 small places beside 0516: whoever merges second merges `main`.
