# 0654 – Version claim: read every task number (0585d3 too) and never let a second claim in

**Who:** worker · **Status:** done (11 Dec, branch `claude/magical-goldberg-k75qoe`) · **Branch:** `task/0654-claim-task-numbers`
**Started by:** lead, 11 Dec 2026 01:3x (owner 01:1x: "show me first"; the double claim of 0.2.452 at 00:14) ·
**Model:** Opus · effort Medium
**Area:** `tools/ci_status.py` (the version-claim part only: `CLAIM_LINE`, `read_claim`, `write_claim`, the
`--claim` / `--check` / `--wait` / `--unclaim` paths, the branch → task number at line ~672), `tools/ci_usage.py` (its
task-number patterns, lines ~124 and ~193–194), any other task-number pattern in `tools/` and `.github/` (grep),
`tests/test_ci_tools.py`, one lesson line in CLAUDE.md section 8. **CI lane.**
**Not:** `SLOTS` and the run widths (that is 0653, waiting for GitHub's answer); `wait()` / `record()` / the job pages
(0583d is in them).

## Goal

The version claim works for every task number we use, and two tasks can never hold it at the same time again.

## Background – what happened on 11 Dec (found by the lead, 01:2x)

- 00:14 task **0585d3** claimed 0.2.452. Its line went into `tasks/MERGING.md`, but `CLAIM_LINE` reads a task number
  as `\d{4}[a-z]?` – **"0585d3" does not match**, so `read_claim` sees the claim as **free**. Proof:
  `read_claim(git show 7eb32f10:tasks/MERGING.md)` → `None`.
- The same minute task **0600** ran `--claim`, saw "free", took the next number – **0.2.452 again** – and wrote its line
  under 0585d3's (commit 655e55d4, parent 7eb32f10).
- 01:10 task **0652** ran `--claim --no-version`, found 0600's line expired and took it over (795d6b8b). `write_claim`
  keeps every line it cannot read, so **0585d3's line is still first in the file** and two claims stand now. 0585d3's
  own `--check` prints "does not hold the version claim" but exits 0; its `--unclaim` will say "Not yours" (it sees
  0652's line) and leave its own line behind.
- The branch rule `task/(\d{4}[a-z]?)` turns `task/0585d3-…` into **0585d** – the wrong task.
- Same short pattern in `tools/ci_usage.py` (lines ~124, ~193, ~194): its numbers for d1 / d2 / d3 tasks are wrong too.
- Tasks with such numbers still to come: **0585d1, 0585d2** (both wait after 0583d) – this task must merge before them.

## What to do

1. **One task-number pattern** in one place (e.g. `TASK_NO` in `ci_status.py`, imported by `ci_usage.py`) that reads
   0585, 0551a, 0480j, 0585d3 and the like; use it in every pattern above and any other your grep finds (`tools/`,
   `.github/`, the precheck). The branch rule takes the whole number up to the next `-` (`task/0585d3-x` → 0585d3).
   Tests with each of these numbers, in claim lines, take-over notes, commit messages and branch names.
2. **Anything that looks like a claim counts as a claim.** A line starting `<version> · task ` or `no version · task `
   that the strict pattern cannot read still means "held" (`--claim` refuses, names the line) – never "free".
3. **`--claim` re-reads `main` right before it writes**, and after its push reads it again: if its own line is not the
   only claim line, it takes its line back out at once and says who holds the claim. A test that `MERGING.md` never
   ends with two claim lines (two claimers started from the same `main`).
4. **`--check` and `--wait` exit 3 when this task's line is not the one and only claim** (today: only for "lost").
   The printed line says what to do (don't fast-forward; claim again when free, new number).
5. **`--unclaim` removes only its own line**; `--unclaim --force` (the lead) can also remove a line it cannot read.
   A claim line whose task has merged (main has its branch head) is freed by the next `--claim`, readable or not.
6. **Today's leftover:** if 0585d3's line is still in `MERGING.md` when you merge and 0585d3 has merged, your first
   claim frees it (step 5) – say in the report what you found.
7. **CLAUDE.md section 8:** one lesson line (a task number with more than one letter/digit after the four digits broke
   the claim on 11 Dec; any new numbering must pass the claim tests).
8. Tests in `tests/test_ci_tools.py`: today's three `MERGING.md` states (7eb32f10, 655e55d4, 795d6b8b – copy their text
   into the test) read as "held by 0585d3" / "two claims" / "two claims"; the cases of steps 1–5.

## Running beside it

- **0583d** (`claude/tender-newton-i1m65m`, running) changes `ci_status.py` in the run / job / times parts (`show`,
  `pieces`, `layout_times_of`, `merge_file_times`, `record`, `main()`'s arguments, `wait()`) and
  `tests/test_ci_tools.py`. Stay out of those functions; add your tests at the end of the test file. Whoever merges
  second merges `main` first.
- **0585d3** adds one test to `tests/test_ci_tools.py` (it is merging now).
- 0584b (waits after 0583d) will change `ci_status.py` too – it starts after both.

## Done when

- [ ] Every task-number pattern in `tools/` and `.github/` reads 0585d3 as 0585d3; tests for each
- [ ] A claim line that cannot be read counts as held; `--claim` refuses with the line named
- [ ] `--claim` re-reads before writing and undoes itself when a second claim line shows up; `MERGING.md` never ends
      with two claim lines (test)
- [ ] `--check` / `--wait` exit 3 when this task's line is not the only claim; `--unclaim` removes only its own line
- [ ] Today's three `MERGING.md` states as tests; CLAUDE.md lesson line; full run green; report (runs needed and why)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/magical-goldberg-k75qoe`, 11 Dec 2026.

**What changed:**
- `tools/ci_status.py`: one task-number pattern `TASK_NO` (`\d{4}(?:[a-z][a-z0-9]*)?` – 0585, 0551a, 0480j, 0585d3);
  `task_of_branch` takes the whole number up to the next `-`. `claim_blocks` / `read_claims` read EVERY claim line (with
  its notes); a line that only looks like a claim (`<version> · task …` / `no version · task …`) counts as held, with
  `unreadable` = the line, named by `--claimed` / `--claim`. `--claim`: an expired or merged line is freed whether it
  can be read or not; any live other line → refused; after its push it reads main again and, when its line is not the
  only claim line, takes it back out ("Version claim: taken back by task …") and exits 1. `--check` exits 3 unless the
  task's line is the one and only claim (a merged-and-freed task still 0); `--wait` (`check_lost`) exits 3 when the
  task's line stands beside another. `--unclaim` takes out only its own line (and its notes); `--force` without an own
  line takes out every line, readable or not. `lost_claim` looks through every claim line.
- `tools/ci_usage.py` imports `TASK_NO` (task of a run, the claim / free commit patterns incl. the two new messages);
  `tools/ci_precheck.py` uses it for TASKS.md's "task twice in a table" check (0585d1 etc. were not checked).
  `.github/` had no task-number pattern.
- CLAUDE.md: section 2 step 4 (`--check` exit 3) and one lesson line in section 8.

**Tested and measured** (4-core web machine): `tests/test_ci_tools.py` 137 passed (7 new: every task number in
branches / claim lines / notes / commit messages / ci_usage / precheck; the three MERGING.md states 7eb32f10 / 655e55d4 /
795d6b8b → "0585d3" / two claims / two claims; unreadable lines held; two claimers from the same main against a local
git "GitHub" – the second is refused, one line stays; a claim that takes itself back when an old tool writes a second
line; --check / --wait / --unclaim / --force with two lines; a merged unreadable line freed). Runs: 2 – one `[full run]` (48682799197, green, 37 min, 61 jobs) and, after the claim, one lane run on the merge with main (green, 5 min). The claim waited ~3 h behind 0572e, 0585e, 0605, 0609 and 0619 (slow CI night).

**Today's leftover:** when this task merged, main's `MERGING.md` still had 0585d3's line (0.2.452 – 0585d3 had merged,
0.2.452 is on main) above 0652's. The other tasks still ran the old tool, which could not read that line and kept writing theirs under it (0609, 0619 – two claim lines each time). This task's first `--claim` (11 Dec 05:00) freed it ("task 0585d3 had merged … claim freed"); from now on the claim file holds at most one line.

**Open points / follow-up tasks:**
- `ci_precheck.on_merge_path` still looks only at the first claim line (run widths, task 0653's area); with at most one
  claim line from now on that is enough.
