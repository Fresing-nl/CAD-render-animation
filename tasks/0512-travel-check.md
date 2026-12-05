# 0512 – Asset libraries 7: before a project, a 3D page or a Viewer file leaves the PC – what may not be passed on

**Who:** worker · **Status:** waits – after **0507** has merged (its `fr_lib` stamp); `ops_web3d.py` after **0364** if
0364 has started by then · **Branch:** `task/0512-travel-check`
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

- [ ] The 3D page export and the project export ask when an item may not travel; nothing changes for projects without
      outside assets
- [ ] tests; **one `[full run]`** green; merged; released; report with an **"Owner's check"** line (a project with a
      Blendkit item from 0511, if merged – else the test item: export a 3D page)
- [ ] TASKS.md: this row done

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
