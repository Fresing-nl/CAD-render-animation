# 0585a – Wave 0: the PC-check line count worked out, and each real-app script declares its own checks

**Who:** worker · **Status:** done (11 Dec 2026) · **Branch:** `claude/sweet-feynman-qz8j8n` (the session's branch)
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

- [x] no count to raise left in `ci_check_pccheck.py` / `ci_real_app.py`; guards as strong as before (tests)
- [x] `[full run]` green at today's width; merged (tools only – no version); report + the paste line

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 11 Dec 2026.

**What changed:**
- **A – PC-check lines:** `MIN_LINES_FULL` / `_HEAVY` / `_TOUR` are gone. `ci_pccheck_lines.declared()` reads every
  line id the code declares (Full, Heavy, tour stops – today 251 / 26 / 182, the same as the old counts), in the working
  tree or at a git commit; it already reads `pccheck/lines/*.py` too, ready for 0585d1. The judge
  (`ci_check_pccheck.judge(text, min_lines, want)`) wants every id: a whole run every declared id of its mode, a
  GitHub piece every id of the piece (was only their number). "DID NOT FINISH" and an empty block still fail.
- **Precheck:** compares the ids with where the branch left `main` (on `main`: the commit before) and refuses a Full /
  Heavy line or tour stop that is gone unless `tools/pccheck_removed.txt` (new, append-only) names it.
- **B – real-app tests:** each of the 99 scripts carries `META = {"key", "checks", "run", "about"}` (+ `checks_quick` for
  the 6 quick ones) at its top, written mechanically from the old lists. `ci_real_app.scan()` reads them with `ast`;
  `TESTS` / `MIN_CHECKS` / `MIN_CHECKS_QUICK` are built from them – identical to the old lists (checked). A new script is
  picked up by itself; a bad META, a key used twice, or a `ui_test_*.py` without META that no other script starts
  fails the precheck. `GROUPS` was already gone since 0583a. The PC check / tour entries keep a fixed entry (no script).
- CLAUDE.md: the four "raise `MIN_…`" sentences rewritten (new test, PC check line, tour stop, the job table) and a
  "Wave 0" note for older branches.

**Tested and measured:** 10 new tests in `tests/test_ci_tools.py` (META read / new script picked up / 9 kinds of wrong
META / duplicate key / judge wants every id / vanished line refused, accepted with a `pccheck_removed.txt` entry);
`test_ci_tools.py`, `test_pccheck.py` (judge, Heavy), `test_merge_driver.py`, `test_tour_split.py`, `test_functions.py`
… green locally; real app `paths` + `search` run locally with the new headers (8/8, 20/20). GitHub: **one run** – the `[full run]` of e420231 (run 48825165705): 124 jobs green, 39.5 min (it
waited in GitHub's queue); `main` brought only task files, so no catch-up run; no version, merged by fast-forward.

**Open points / follow-up tasks:**
- **Paste line for open branches that still raise a count** (0548 is one): "When you merge `main`: drop your edits of
  `MIN_LINES_FULL` / `MIN_LINES_HEAVY` / `MIN_LINES_TOUR` (`tools/ci_check_pccheck.py`) and of `TESTS` / `MIN_CHECKS`
  (`tools/ci_real_app.py`) – take `main`'s files – and give each real-app script your branch adds a header
  `META = {\"key\": \"<name>\", \"checks\": <the number it reports>, \"run\": \"app\", \"about\": \"Real app: …\"}`
  at its top (task 0585a)."
- `merge_train.py` still lists the two files as count files; harmless (nothing to count there now), could be trimmed
  with 0584c.
- `ci_check_selftest.MIN_CHECKS` (self-test, 15) is a separate count nobody raises often – left as it is.
