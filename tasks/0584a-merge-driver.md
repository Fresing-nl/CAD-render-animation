# 0584a – The counts settle themselves: a merge driver for the "everybody appends" files

**Who:** worker · **Status:** done · **Branch:** `task/0584a-merge-driver`
**Started by:** lead, 10 Dec 2026 (owner's 0584 picks, all ★: "0584a + 0584b this week") · **Model:** Sonnet · effort
Medium
**Area (Quality & delivery lane, CI tools – no app code):** new `tools/merge_train.py` (the **driver part only**),
`.gitattributes` (new lines), `tools/web_setup.sh` (one line), new `tests/test_merge_driver.py`, CLAUDE.md section 2
(the merge steps) and section 8 (one bullet).
**Not:** `tools/ci_status.py`, `tools/ci_precheck.py` (0583d has them; the claim loop is **0584b**); the queue, the
train, the version at merge time (0584b / c / d); any count's value.
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

When a session merges `main`, git settles the one-line counts and list ends that nearly every task raises
(`MIN_LINES_FULL`, `MIN_CHECKS`, version lines, …) by itself – no hand edits, no silently lost raise. Study 0584:
96 such conflicts on the real merges, the prototype driver settled 94 as the sessions did, 1 better (0506's red run),
and adds the two raises git merges silently today (240 → 241 on both sides must give 242).

## Do

1. Read `tasks/0584-study-merges-without-waiting.md` sections 5 + 6 and the prototype on branch
   `task/0584-study-merges-without-waiting` (`tools/merge_train.py`, `tests/test_merge_train.py`,
   `tasks/0584/driver_check.py`). Take **only** the driver: `merge_files` / `merge_lines` / `merge_text`, `recount`,
   `--merge-driver %O %A %B`, plus a new `--install-driver` that writes the driver into the clone's `.git/config`
   (`merge.frcounts.driver`, idempotent). Queue / train / version functions stay out (0584b–d add them to this file).
2. `.gitattributes`: `merge=frcounts` on exactly the files the study names (the six "everybody appends" files – check
   the list against `driver_check.txt` and today's `main`; name each in the report). A clone without the driver
   installed falls back to git's normal merge – nothing breaks.
3. `tools/web_setup.sh` runs `--install-driver`. CLAUDE.md section 2's merge steps: "before `git merge origin/main`:
   `python3 tools/merge_train.py --install-driver`" (sessions opened before this lands have not re-run the set-up).
4. Tests: the prototype's driver cases (two raises of one count add up, two insertions at one place both kept, version
   lines → the higher, a real conflict stays a conflict) + a temp-repo merge through git with the driver installed.
   `tasks/0584/driver_check.py` on the real merges again: report the counts (target ≥ 94 / 96 as the sessions did).
5. CLAUDE.md section 8: one bullet – git merges two equal raises of a count silently; the driver's `recount` fixes it.

## Done when

- [ ] the driver settles the counts in a real `git merge` with no hand edit; real conflicts still stop the merge
- [ ] driver check on the real merges ≥ the prototype's numbers; tests green; lane run green, then `[full run]` green
- [ ] merged (tools only – no version: claim "no version" per CLAUDE.md section 2); report with the file list

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026.

**What changed:** `tools/merge_train.py` (driver part only: `merge_files` / `merge_lines` / `merge_text`, `recount`, `--merge-driver %O %A %B %P`, `--install-driver`, `--recount`); `.gitattributes` `merge=frcounts` on the six files: `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, `fresing_render/__init__.py`, `fresing_render/blender/tour.py`, `fresing_render/pccheck/checks.py`, `fresing_render/core/functions.py` (same six as study 0584's check); `tools/web_setup.sh` runs `--install-driver`; `tests/test_merge_driver.py`; CLAUDE.md section 2 (merge step) and section 8 (one bullet); `tasks/0584a_check/` (the real-merge check + its numbers). The driver also gets the path (`%P`): two equal raises are added only in the two count files, never in version lines or stamps (`changed="0.2.5"` on both sides stays one change).

**Tested and measured:** 17 tests (1.8 s): driver cases + real `git merge` in a temp repo (counts settle, real conflict stops, no driver = git as before, install idempotent, `--recount`). Real merges (`tasks/0584a_check/driver_check.py`, 68 merges, 96 with a git conflict): 94 settled as the sessions did by hand (75 identical, 19 same with both sides in the other order), 2 differ (`ci_real_app.py` 0506 / 0508, as in the prototype); 130 clean merges the same. Full run on the branch green (run 48608572666, 15.4 min, 61 jobs). Used on this task's own merge of main (docs only).

**Open points / follow-up tasks:** a clone must run `--install-driver` once (web_setup does it; sessions opened earlier: CLAUDE.md step). 0584b may now start (also waits for 0583d). One run was needed.
