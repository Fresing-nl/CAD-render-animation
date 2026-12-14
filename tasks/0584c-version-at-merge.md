# 0584c – The version at merge time

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `claude/fervent-lovelace-69439k` (the web session's branch)
**Started by:** lead, 14 Dec 2026 (study 0584 picks, 0585 row C; prep `tasks/0584c_prep/`; prototype on
`prep/0584c-version-at-merge` – take `tools/stamps.py`, `tests/test_stamps.py` and the small edits of `ci_precheck.py`,
`tour_versions.py`, `functions/__init__.py`, `ci_status.py` and the three `test_*_split.py` from it with
`git checkout prep/0584c-version-at-merge -- <file>`, then do this brief's additions)
**Model:** Opus · effort High · **Place:** Claude Code on the web
**Area:** `tools/stamps.py` (new), `tools/ci_precheck.py`, `tools/tour_versions.py`, `tools/ci_status.py` (the
"Next:" line only), `fresing_render/core/functions/__init__.py` (`VERSION` only), `tests/test_stamps.py` (new),
`tests/test_tour_versions.py`, `tests/test_tour_split.py`, `tests/test_pccheck_split.py`, `tests/test_functions_split.py`,
`changes/README.md` (new), `CLAUDE.md` · Quality & delivery lane · **no version** (`--claim --no-version`)
**Waits for:** nothing (0584a, 0584b, 0583d, 0585a are merged). **Before:** 0584d (the train reuses `stamps.stamp`).

## Lead's review (14 Dec 2026)

- DESIGN §10, all as the prep recommends: **one session** with the breaker subagent (§8); **no version** for 0584c;
  **`--land` pushes itself** (`--no-push` to skip); the three move-guard dumps leave out the version words now, their
  retirement is a small later task.
- **The switch-over touches every running branch:** your report ends with ONE paste line for sessions that are open
  when you merge (what to change on their branch – `"next"` instead of a number, a `changes/<task>.md` – and the
  command they run at their claim). The lead hands it out.
- **Running beside it (14 Dec):** 0579d, 0585f, 0621f (app code; they still write versions the old way until you
  merge); findings only: 0669, 0670, 0676, 0679, 0680. CLAUDE.md: re-read it from `main` right before your edit and
  change only the sections named in Do 6.


## Goal

A branch never writes a version number. New entries say `"next"`, the What's new text lives in `changes/<task>.md`, and
after the version claim one command – `python3 tools/stamps.py --land` – merges main and writes every number. The owner
sees nothing different: What's new reads as today.

## Background

- Study 0584 (owner's picks, all ★: own train, one version per train run) and study 0585 row C (0585b, folded in here).
- Today (CLAUDE.md section 2 step 3, section 6 "Version fields"): after the claim the session merges main, raises both
  version files, writes the CHANGELOG heading, sets every stamp it guessed, raises the changed tour sets' `changed=`,
  runs `tour_versions.py --record` – by hand (median 1.6 min; in 4 of 84 merges a fix of one of these after the land,
  `tasks/0584c_prep/after_land.txt`). A batch (0584d) cannot do that per task.
- The prep replayed 84 real releases through the prototype (DESIGN §6): the tool writes the same tree as the sessions
  did, finding the changed tour sets from their fingerprints alone.

## Do

1. **`tools/stamps.py`** from the prototype (DESIGN §4), plus:
   - `--land` pushes once itself (`--no-push` to skip), without a pipe; prints the push's result and "wait for the
     catch-up: `ci_status.py --wait`".
   - `--land` refuses a versioned claim with neither a `changes/` file nor an own CHANGELOG heading ("write
     `changes/<task>.md`: `# <title>`, then the lines"), and a `no version` claim with any `"next"` / fragment.
   - `to_next` checks the CHANGELOG (more than one own section → refuse) **before** it writes anything.
   - `--land` after a conflict: exit 4 with git's list; run again after the merge commit continues at the stamps.
2. **The checks** (prototype edits, DESIGN §3): `changes/` a document path; `stamps_only` takes `"next"` → V and one
   inserted `changed="V"`; `check_next` (problem on `main` and a raised push, note on a branch) **plus a backstop**: any
   `(since|changed|added)\s*=\s*"next"` or a PC-check `line(` third argument `"next"` anywhere under `fresing_render/`
   on `main` / a raised push is a problem, also outside `STAMP_FILES`; `tour_versions.check` on a branch: a changed
   set is a note ("the land step writes it"); the function list's `VERSION` takes `"next"`; the move guards of
   0585d1 / d2 / d3 leave out the version words; `test_tour_versions.py`'s two repository tests run as a branch.
3. **`ci_status.py`**: `_after_claim`'s "Next:" names `tools/stamps.py --land` (prototype). Nothing else there.
4. **Tests** – the prototype's 13, plus: `--land` end to end on a clone with a local origin (the claim line read from
   `tasks/MERGING.md`, merge, push; a conflict → exit 4, then again → done; no claim → exit 3); the backstop; a land
   whose push the precheck then judges `catchup` (`beyond_merge` = []), with a set that had no `changed=`.
5. **An independent breaker** (subagent, Sonnet · Medium, CLAUDE.md section 2 "Subagents"): it gets this brief's
   rules and DESIGN §2 / §4, not the code's tests, and tries to make `--land` write a wrong number, miss a `"next"`,
   touch a stamp main has, or turn a catch-up into a full run. Its findings go back to you; say in the report what it
   found.
6. **`CLAUDE.md`** – rewrite in place (short): section 2 "Take the version number last" and "One merge at a time" step 3
   (`--land` instead of the hand edits; step 3's guide-carry and recount lines stay as notes inside `--land`'s
   behaviour), "Catch-up runs" (what a land changes); section 6 "PC check line" (`since="next"`), "Test tour stop" /
   "Version fields" (`"next"`, no hand `changed=` for a set, no `--record`), "Function list" (`since="next"`); section 7
   steps 1–2 (the claim step writes them); section 3's layout (`tools/stamps.py`, `changes/`); the command list in
   section 5. `tasks/TEMPLATE.md`'s "version fields" line. `changes/README.md`: the fragment's form.
7. **The switch-over:** your own merge is the first real `--land` (with `--no-version` it only merges and checks);
   then, in the report, the paste line of DESIGN §9 for the lead.

## Done when

- [ ] `tools/stamps.py` with `--check`, `--land`, `--to-next`; the brief's four additions
- [ ] precheck / tour rule / function list / move guards as in Do 2; `"next"` refused on `main` and a landed push, also
      outside the known calls
- [ ] tests of Do 4 + the breaker's; the lane runs green; ONE `[full run]` green
- [ ] CLAUDE.md, `tasks/TEMPLATE.md`, `changes/README.md`
- [ ] merged with `--claim --no-version` (queue first, CLAUDE.md section 2); the paste line in the report
- [ ] Report: runs needed and why, the breaker's findings, what is left for 0584d

## Not in this task

The train itself (0584d: workflow, token, batches); `release_tools.py` (it reads CHANGELOG.md as today); the app's
readers of `since=` / `changed=`; retiring the three move-guard dumps (a later small task); anything in `blender/`.
