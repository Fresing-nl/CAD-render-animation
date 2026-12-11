# 0585a – Wave 0: the PC-check line count worked out, and each real-app script declares its own checks

**Who:** worker · **Status:** waits – after **0583d** has merged (same CI files) · **Branch:** `task/0585a-counters`
**Started by:** lead, 10 Dec 2026 (owner's 0585 picks 17:57, all ★: Wave 0 before the next big wave) · **Model:** Opus
· effort Medium
**Area (Quality & delivery lane, CI tools):** `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`,
`tools/ci_precheck.py`, `tools/ci_groups.py`, a `META = {…}` header in each `tools/ui_test_*.py` (mechanical), new
`tools/pccheck_removed.txt`, `tests/test_ci_tools.py`, CLAUDE.md sections 2 / 5 / 6 (where they tell a task to raise a
count).
**Not:** the version / stamps (0585b with 0584c); the test-job layout itself (0583d's – read its report first).
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0585 rows A + B: `MIN_LINES_FULL` (68 conflict hunks) and `MIN_CHECKS` / `TESTS` / `GROUPS` (125 hunks) are
one-liners nearly every task edits. After this task no branch edits them: the judge counts what the code declares.

## Do

1. Read `tasks/0585-study-many-small-tasks.md` section 2 rows A + B and **0583d's report**. If 0583d's planner already
   packs the real-app groups from `ci_times.json`, do only what is left (the study: "if 0583 rewrites `GROUPS`, give
   that half to it").
2. **A:** the judge wants every PC-check line id the code declares at the same commit (the precheck already counts
   them: `full_pccheck_lines`). A line that disappears: the precheck compares the ids with `main`'s and refuses a drop
   unless the id is in `tools/pccheck_removed.txt` (append-only). `MIN_LINES_FULL` goes (or becomes computed).
3. **B:** each `tools/ui_test_*.py` carries `META = {"checks": N, "about": "…", "group": None, "alone": False}` at its
   top (read with `ast`, no Blender); `TESTS` / `MIN_CHECKS` are built from the scripts; `GROUPS` keeps only the
   pinned groups (pccheck, pccheck-b, tour, tour-b) and packs the rest from the recorded times.
4. The same guards as today, proven by tests: a script whose checks fall below its `META` fails; a PC-check line that
   vanishes without a `pccheck_removed.txt` entry fails; a new script is picked up with no list edit.
5. CLAUDE.md: every "raise `MIN_…`" sentence rewritten; a short "Wave 0" note: open branches that still raise a count
   drop that edit when they merge `main` (write the paste line for them in the report – 0548 is one).

## Done when

- [ ] no count to raise left in `ci_check_pccheck.py` / `ci_real_app.py`; guards as strong as before (tests)
- [ ] lane run, `[full run]` green at today's width; merged (tools only – no version); report + the paste line

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
