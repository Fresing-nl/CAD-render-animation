# 0585d1 / 0585d2 / 0585d3 – Wave 0: one file per area – PC-check lines, function list, tour sets

Three tasks, one brief (each its own session, branch, row and report section below). Each is **a pure move**: the same
ids, order, texts and fingerprints after it as before – proven by a test – and merged the same day it is green.

| Task | Move | Status | Model · effort | Branch |
|---|---|---|---|---|
| **0585d1** | `fresing_render/pccheck/checks.py` (12,064 lines) → `pccheck/lines/<area>.py`, imported in name order; a line's place in the run by `order=` / `needs=` | **waits – after 0583d** (it edits `checks.py`) | Sonnet · Medium | `task/0585d1-pccheck-lines` |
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

## Report 0585d1 (filled in by the chat that did the task)

**Chat / date:** · **What changed:** · **Tested and measured:** · **Open points:**

## Report 0585d2

**Chat / date:** · **What changed:** · **Tested and measured:** · **Open points:**

## Report 0585d3

**Chat / date:** · **What changed:** · **Tested and measured:** · **Open points:**
