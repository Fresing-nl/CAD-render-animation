# 0585e – Wave 0: modules registered by discovery, panels ordered by `core/places.py`

**Who:** worker · **Status:** done (11 Dec) ·
**Branch:** `task/0585e-registration`
**Started by:** lead, 10 Dec 2026 (owner's 0585 picks 17:57, all ★) · **Model:** Opus · effort Medium
**Area:** `fresing_render/__init__.py` (imports + the `CLASSES` chain), `core/places.py` (read; an order field only if
it lacks one), a new registration-order test, CLAUDE.md sections 3 / 6.
**Not:** what any class does; the version line handling (0584c).
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0585 row E: every task that adds a module edits `__init__.py`'s import list and `CLASSES` chain (12 hand-settled
conflicts in 70 merges, and `__init__.py` beyond its version line made 13 merge runs full). After this task a module
with `CLASSES` in `blender/ops_*.py`, `ui_*.py` (+ a short named list of others) is found by name; panels are ordered by
`core/places.py`; the update notice first and the test tour on top by a flag.

## Do

1. Read `tasks/0585-study-many-small-tasks.md` section 2 row E and CLAUDE.md section 8's lessons on registration order
   (sub-panel order, the notice on top).
2. **First:** a test that records today's registered class order from `main` (names, in order) and the panel order
   per region – committed from `main`. The new registration must give exactly that order.
3. Discovery by file name, deterministic (sorted), a module may opt out; `unregister` in the reverse order.
4. A new module needs no `__init__.py` edit – proven by a test module added in the test only.
5. CLAUDE.md: where a new module's classes are found. Report: the paste line for open branches that still add to
   the chain. Version per CLAUDE.md (inner change).

## Done when

- [ ] the registered order equals today's exactly (test); the app starts, the PC check Quick and the tour run green
- [ ] lane run, `[full run]` green; merged the same day; report + paste line

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 11 Dec 2026.

**What changed:**
- `fresing_render/blender/registry.py` (new): every top-level module of `blender/` whose source has a line starting
  `CLASSES =` / `PANELS =` is found by its text (not imported to ask) and its `CLASSES`, then `PANELS`, are registered;
  a class two modules list comes once, at its first place. Order: `BEFORE_0585E` = the old chain's modules in its order
  (never added to; a gone module is skipped), then every other module by name. `REGISTERS_ITSELF = True` opts out
  (props, decals, welds, measure, gear_window, ops_gear_nodes – their own `register()` registers them).
- `fresing_render/__init__.py`: `_classes()` is 3 lines; the ~80 import lines, the `CLASSES` chain, the Looks splicing
  and `ops_setup_classes()` are gone. `_all_classes()` unchanged in what it does (head = panels / lock / workspace,
  the Fresing tab by `core/places.py`, the left panel by its order, Make's popovers, the two page panels last).
- I kept the old module order as data (not sorted from scratch) because the brief asks for today's order exactly:
  929 classes, the same 929 names in the same order as `main` at 0.2.451 (`tests/data/registration_order_0585e.json`).
- The update notice / test tour stay on top through the left panel's existing order list (`left_order` in
  `_all_classes`); no new flag was needed.
- CLAUDE.md section 3 (`registry.py`) and section 6 ("A new module's classes").

**Tested and measured:**
- `tests/test_registration_0585e.py` (4 tests): the order of every class in both lists equals 0.2.451's (a class added
  or removed later does not fail it; a moved one does); every module declaring classes is found or opts out; the old
  chain first then by name; a new module in a temporary package is registered with no edit (CLASSES then PANELS, a
  self-registering one left out, a file without CLASSES never imported).
- Locally: test_places, test_panel_order, test_app_layout, test_part_zoom, test_form_window, test_client_view_frozen,
  test_unregister_lock_first_0399 (72 passed); test_tour, test_workspaces, test_quiet_menus_0367 (335 passed); real app
  applayout 19/19, ui1 (quick) 28/28, tourui 36/36.
- GitHub: 3 runs – the `[full run]` (green, 28 min; ~30 jobs at once tonight), the catch-up after merging main (green,
  13.5 min) and a docs run after main moved by one CHANGELOG line (green, 4 min). Merged as 0.2.454.

**Open points / follow-up tasks:**
- **Paste line for open branches that add to the chain:** "0585e (0.2.NN) removed the `CLASSES` chain from
  `fresing_render/__init__.py`: when you merge `main`, take main's `_classes()` and drop your import + `X.CLASSES` lines –
  a module with `CLASSES` is found by `blender/registry.py`. Do not add it to `BEFORE_0585E`."
- The per-module `register()` / `unregister()` hook calls in `__init__.py` (handlers, keys, menus – ~60 lines each way,
  order matters) are still a hand list and still conflict; a follow-up could discover them the same way with an
  explicit order key.
- The branch is `task/0585e-registration` as the brief says (not the session's default branch).
