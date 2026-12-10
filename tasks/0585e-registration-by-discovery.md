# 0585e – Wave 0: modules registered by discovery, panels ordered by `core/places.py`

**Who:** worker · **Status:** waits – after **0585c** has merged (it builds its sets at register) ·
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

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
