# 0585d1 / 0585d2 / 0585d3 – Wave 0: one file per area – PC-check lines, function list, tour sets

Three tasks, one brief (each its own session, branch, row and report section below). Each is **a pure move**: the same
ids, order, texts and fingerprints after it as before – proven by a test – and merged the same day it is green.

| Task | Move | Status | Model · effort | Branch |
|---|---|---|---|---|
| **0585d1** | `fresing_render/pccheck/checks.py` (12,064 lines) → `pccheck/lines/<area>.py`, imported in name order; a line's place in the run by `order=` | **done 11 Dec, 0.2.468** | Sonnet · Medium | `task/0585d1-pccheck-lines` |
| **0585d2** | `fresing_render/core/functions.py` → `core/functions/<family>.py`; the id lists that conflict (`"help.fr_mark", …`) become fields on the entry (`headline=True`, `order=`); `functions.ALL` unchanged for its readers | **waits – after 0583d** (it edits `functions.py`) | Sonnet · Medium | `task/0585d2-functions-files` |
| **0585d3** | `fresing_render/blender/tour.py` (9,758 lines, 65 sets, 179 stops) → `blender/tour_sets/<set>.py` (each set's build + stops together); `tour.py` = the framework | **open – can start** (no open branch touches `tour.py`) | Opus · Medium | `task/0585d3-tour-sets` |

**Started by:** lead, 10 Dec 2026 (owner's 0585 picks 17:57, all ★)
**Not:** any change of what a line / function / stop does; registration (0585e); the guide's split (0537b – may run
beside d3).
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0585 rows F, G, H: these three files are where almost every task appends; split per area, a new task adds a file
or a block in its own area instead of a line at a shared end.

## Do (each task)

1. Read `tasks/0585-study-many-small-tasks.md` section 2, rows F / G / H, and the readers of the file you move
   (`tools/ci_pccheck_lines.py`, the precheck's `read_repo()`, the site / guide link builders, `tools/tour_versions.py`).
2. **Before moving:** write a test that dumps today's result – d1: the PC check's run order + ids + the two CI halves;
   d2: `functions.ALL` (ids, order, every field); d3: every set / stop id, order and **`tour_versions` fingerprint**
   (`tour_versions.py` takes them from function source – teach it the new files so the fingerprints stay the same).
   Commit the dump from `main`; the moved code must give it byte for byte.
3. Move; keep the old module name importable if anything outside imports it (a thin re-export); no logic edits.
4. CLAUDE.md sections 3 / 6: where new lines / entries / stops go now (one sentence each). Report: a paste line for
   open branches that still add to the old file (move their block into the new area file when they merge `main`).
5. Version per CLAUDE.md (inner change; the PC check's and the tour's visible texts unchanged).

## Done when (each)

- [ ] the dump test passes unchanged; lane run, `[full run]` green; merged the same day; report + paste line

---

## Report 0585d1

**Chat / date:** Claude Code on the web, 11 Dec 2026, branch `claude/relaxed-brahmagupta-2iptv8` (the session's branch), Sonnet.

**What changed:**
- `pccheck/checks.py` 12,451 → ~300 lines: the test-model paths, `LINES`, the `line` decorator (new `order=`), the 12
  helpers more than one area (or Heavy / Stress) uses. At its end `_load_lines()` imports `pccheck/lines/*.py` (name
  order), copies what they define into `checks`' own names (so `checks._ob`, `checks.MILL`, `checks.<line function>`
  still work) and sorts `LINES` by `order=` (10, 20, 30 … = today's run order; none = last); then Heavy and Stress as
  before. `core.Line` got a field `order`.
- Ten area files, 253 Full lines moved by a script (AST: each line to its area by id prefix, each helper / constant to the
  one area that uses it, shared ones stay), text unchanged except `order=` and one more dot on relative imports inside
  functions (`from ..blender` → `from ...blender`); one `__file__` use became `CHECKS_FILE`: `app` 58, `motion` 46,
  `looks` 38, `scene` 36, `animation` 34, `milling` 30, `importing` 21, `workspaces` 19, `lifting` 15, `web3d` 14 chunks.
- `core/pccheck_files.py` (no Blender) reads checks.py + the area files + heavy.py in run order; used by
  `tools/ci_layout.py` (`lines`, `requires`), `tools/ci_pccheck_lines.py` (`full_ids`, `line_ids`, hence `declared`,
  the precheck) and `functions.read_repo`. `COMPANY-USE.md` (both copies) names the Update check's new place.
- CLAUDE.md sections 3 and 6: where a new line goes now.

**Tested and measured:** `tests/test_pccheck_split.py` – the dump written from `main` before the move (257 lines with
every field and a fingerprint of each function's code, the names `checks` offers, what the planner / precheck / function
list read) equals the result after it. Locally: test_ci_tools, test_pccheck, test_functions, test_apptools,
test_web3d_read_page, test_pccheck_web_pages, test_first_setup, test_start, test_pccheck_split 307 passed. Real PC-check
lines (bpy module, 20 lines over all ten files, e.g. import.crane, lifting.plan, motion.flex, gcode.round, web3d.small,
demo.cancel) gave the same result on `main` and on the branch (19 OK; `scene.ocean_types` fails the same way on both:
"Hs typed: 1.0 s, not under 1 s" – not caused by the move).

**Runs:** 2 full runs – `[full run]` 8716ae7 green (133 jobs, 32 min); version push 20c77fa (merge of main brought task 0610's new line `lifting.multi_slider`, which I moved into `lines/lifting.py`, `order=255`) red once on `web3d.surroundings` (browser without a window: no answer in 45 s, unrelated), green after re-running that one job. Fast-forward to `main` 6deb770 (merged two tasks-only queue pushes first), version 0.2.468.

**Open points:**
- **Paste line for open branches that add or change PC-check lines in checks.py** (0583d, 0548, 0578, 0525 and later):
  *"After merging main (task 0585d1 split pccheck/checks.py), move your new or changed `@line(...)` functions (and the
  constants / helpers only they use) from checks.py into `fresing_render/pccheck/lines/<area>.py` (the file of the line's
  area; a new area: a new file with the header of its neighbours), give each line `order=` (a free number between its
  neighbours – the lines are numbered 10, 20, 30 … in run order; `python3 -c "import sys; sys.path.insert(0,'tools');
  import ci_layout; print(ci_layout.lines('F'))"` lists them), write relative imports inside functions with three dots
  (`from ...blender import x`), import shared helpers with `from ..checks import …`, then `~/venv/bin/python
  tests/test_pccheck_split.py --write`."*
- `area` files are by id prefix (`app` is the biggest, 2,800 lines); a later task may split it.
- The dump test pins today's lines: a task that adds or changes a line writes it again with `--write`.

## Report 0585d2

**Chat / date:** Claude Code on the web, 11 Dec 2026, branch `task/0585d2-functions-files`.

**What changed:**
- `core/functions.py` (1,623 lines) → package `core/functions/`: `__init__.py` = the framework (FAMILIES, workspace
  tables, `Function`, `fn`, `problems`, `read_repo` …) and one file per family with the 318 entries moved as they were
  (`import_.py` for "import", a module cannot be called `import`; panel 23, scene 33, help 56, import 22, looks 24,
  motion 17, machines 17, offshore 14, cnc 16, milling 9, animation 27, web 16, lifting 25, house 2, video 7, queue 10).
  `_load_families()` at the end of `__init__` imports every file next to it by name and puts `FUNCTIONS` in the order of
  `order=` (10, 20, 30 … = today's side-panel order; the entries of one family were spread over the old file).
- The two id lists that every task appended to (`_COMMON`, `TASK_WORKSPACES`) are fields of the entry: `common=True`,
  `task_ws=("sales", …)`; both names are still there, worked out from the entries (same ids; the list order is now the
  entry order). `functions.FUNCTIONS` and everything else the readers use is unchanged; `read_repo` only needed
  `from .. import tour_files`.
- CI: `tools/ci_groups.py` treats `core/functions/` like `tour_sets/` (lane / catch-up: `test_functions.py` +
  `test_functions_split.py`; `__init__.py` shared as the old file was), `.gitattributes` + `merge_train.DRIVER_FILES`
  give the count / stamp merge driver to `core/functions/*.py`. CLAUDE.md sections 3 and 6: where a new entry goes.

**Tested and measured:** `tests/test_functions_split.py` – `tests/data/functions_dump.json` was written from `main`
before the move (every entry with its 18 old fields, the order, FAMILIES, workspace tables, task-workspace lists sorted,
NO_CLIENT, MENUS, READING) and equals the moved list; a second test: every entry is in the file of its family, `order=`
unique and ascending. Locally: test_functions*, test_workspaces_* (4 files), test_ci_tools, test_merge_driver, test_site,
test_user_guide, test_compat_projects, test_learning, test_usage, test_places, test_start green; `ci_precheck.py` exit 0.

**Runs:** 3 full runs of the branch: the first `[full run]` (6531007) was green; after merging `main` (three new entries
had come into the old file – moved into the family files, dump rewritten) the `[full run]` 4c3cbb2 had ONE red piece, a
Blender segfault at teardown in `test_project_files.py` (exit 139, not this change) – re-run of that job only, green;
the version push 53fb98f (0.2.469) ran full, not a catch-up, because `main` had changed `core/functions.py` (a conflict
outside documents: 0585d1's `read_repo` change carried into `core/functions/__init__.py`), green in 18.9 min. The
fast-forward was refused three times by tasks-only pushes (queue lines, briefs) – merged each time, no new run needed;
`main` = bf23bf3, a docs-mode run. The claim waited ~1 h 15 min in the queue (0585d1, 0620b, 0620c in front).

**Open points:**
- **Paste line for open branches that add to `core/functions.py`** (0548, 0578, 0583d, 0585b and any later): *"After
  merging main (task 0585d2 split `core/functions.py`), move your new or changed `fn(...)` entries into
  `fresing_render/core/functions/<family>.py` (the file of the entry's `family=`; `import_.py` for import), give each
  `order=` (a free number between its neighbours: 10, 20, 30 …), write a line you added to `_COMMON` or a
  `TASK_WORKSPACES` tuple as `common=True` / `task_ws=("sales", …)` on the entry, then
  `~/venv/bin/python tests/test_functions_split.py --write`."*
- The dump pins today's list: a task that adds or changes an entry rewrites it with `--write` (said in its docstring).
- `WORKSPACE_KEYS`, `FAMILY_WORKSPACES` and `READING` are still lists in `__init__.py` (shared append points, rarely
  touched).

## Report 0585d3

**Chat / date:** Claude Code on the web, 10 Dec 2026, branch `claude/fervent-curie-5yp3bh` (the session's branch).

**What changed:**
- `blender/tour.py` 9,806 → 1,454 lines: the framework (Stop / TourSet, `stop`, `@tour_set`, paths, results, Build,
  Go, `build_all`) and the 132 names more than one set (or the framework) uses. At its end `_load_sets()` imports every
  `blender/tour_sets/<set>.py` (65 files, name order, afresh each time `tour` is imported), sorts sets and stops by
  `order=`, numbers the stops, then the Live / Makes flags and the milling check as before. What a set file defines is
  copied into `tour`'s names, so every `tour.<name>` used elsewhere (pccheck, lessons, tests) still works.
- Each set file: its build, its stops and the helpers only it uses, moved by a script (dependency closure over
  functions and constants), unchanged except `from . import x` → `from .. import x` inside functions. Two crane checks
  that read `ui.py` next to their file through `__file__` (`_check_add_own`, `_check_asset_picker`) stay in tour.py.
- `order=` on every `@tour_set` and `stop` (10, 20, 30 … = today's order); a stop without one comes last.
- `core/tour_files.py` (no Blender): reads tour.py + the set files in tour order. Used by `ci_layout.tour_stops`,
  `ci_pccheck_lines.tour_ids`, the precheck's tour count, `functions.read_repo`, `assets_registry.tour_sets` and
  `tools/tour_versions.py` (which reads a set file's relative imports one level up and ignores `order=`, so every
  fingerprint is the same; its messages name the set's file). `ci_groups`: `tour_sets/` is checked like `tour.py`
  (lane: test_tour, test_tour_clash, test_tour_versions, test_tour_split).
- CLAUDE.md sections 3 and 6: where a new stop / set / shared helper goes.

**Tested and measured:** `tests/test_tour_split.py` – the dump written from `main` before the move (65 sets, 180 stops
with every field, every set and stop fingerprint and own-helper list, the five static readers) is equal after it; the
readers agree with the imported tour. Locally: test_tour.py 284 passed (8.9 min), test_ci_tools + test_functions +
test_tour_versions + test_workspaces_small_points 172 passed, `tour_versions.py`: "changed since the record: nothing".
GitHub: `[full run]` 48614860214 green (61 jobs; 116 min wall time – Linux jobs waited ~1 h for runners); the version push 48670622744 ran **full** (not a catch-up: `main` had brought `app_template/__init__.py` and `tools/web_setup.sh`), green in 67 min; the fast-forward to `main` (6ec4e56, after two refusals because `main` moved with tasks-only pushes – merged each time, no new run) ran as main run 48682138606. Runs: 2 full, no red one.

Version claim: `ci_status.py` cannot read the task number "0585d3" (`CLAIM_LINE` takes `\d{4}[a-z]?`), so task 0600 wrote a second claim for 0.2.452 and 0652 took over its line; on the owner's word I went on with my real claim line. `--unclaim` refused ("not yours"): the 0585d3 line is left in `tasks/MERGING.md` for task 0654 to clean.

**Open points:**
- **Paste line for open branches that add to tour.py** (0548, 0578, 0525, 0583d and any later): *"After merging main
  (task 0585d3 split blender/tour.py), move your new or changed `stop(...)` / `@tour_set` / set-only helpers from
  tour.py into `fresing_render/blender/tour_sets/<set>.py` (a new set: a new file), give each stop `order=` (a free
  number between its neighbours: the stops are numbered 10, 20, 30 …; `python3 -c "from fresing_render.core import
  tour_files; print(tour_files.stops())"` lists them), write relative imports inside functions with two dots
  (`from .. import x`), then `~/venv/bin/python tests/test_tour_split.py --write` and `python3 tools/tour_versions.py
  --record`."*
- `LIVE_STOPS`, `MAKES_STOPS`, `MILLING_SETS` are still lists in tour.py (shared append points; could become stop /
  set fields in a later Wave task).
- The dump test pins today's tour: a task that adds or changes a stop rewrites it with `--write` (said in its
  docstring).
