# 0584 – Study: merges without waiting – the claim taken by itself, merges in batches, the version set at merge time (findings + prototype)

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** `task/0584-study-merges-without-waiting`
**Started by:** lead, 10 Dec 2026 03:3x (owner: GitHub Team → Enterprise Cloud on 10 Dec, 500 jobs at once; research
overnight, the lead compares 0583 / 0584 / 0585 in the morning) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0584-study-merges-without-waiting.md`, `tasks/0584/` and
this task's TASKS.md row, each `[skip ci]`. Prototype scripts on the branch only. No version, no claim, no merge, **no
repository setting changed** (rulesets / merge queue are the owner's – propose them).
**Not:** the test-job layout (that is 0583); the app's code.
**Running beside it:** 0583 (CI for 500 jobs) and 0585 (many small tasks at once) – findings only, no shared files.

## The owner's words (10 Dec 03:0x – 03:22)

> "Spread each task much wider and do many small jobs." · "Split the jobs, start jobs quickly. And use the 500 jobs as
> quickly as possible."

More, smaller tasks only pay off if a merge stops being the narrow door. Today every task merges alone.

## Facts the lead found (10 Dec 03:1x)

- **The claim, 5 → 9 Dec (git log of `tasks/MERGING.md` on `main`):** 72 merges in 111 h; the claim held a median
  **41 min** (p25 38, p75 52); **free for 31.6 h** of the 111, mostly in long gaps (71, 164, 303, 511, 679 min – nights
  and mornings: green sessions waited for the owner to paste a claim line). Ceiling at 41 min ≈ 33 merges a day; done ≈
  15 a day.
- The flow (CLAUDE.md section 2: "ONE `[full run]` per task", "Catch-up runs", "One merge at a time"; section 7): build
  with lane runs → one `[full run]` green at G → `ci_status.py --claim` → merge `main`, raise the version (`__init__.py`
  + manifest), CHANGELOG heading, function-list `changed=` / PC-check versions, `MIN_LINES_FULL` → catch-up run → push
  to `main` → release jobs → `--unclaim`. A take-over after 45 min of a quiet claim. Merge trains (0464, 0473 lesson:
  they only help when the waiting sessions are told not to claim).
- **GitHub's merge queue** is available for **public repositories owned by an organization** (so already on Team);
  it needs pull requests and required checks, and groups several PRs into one test run.
- After the upgrade (500 jobs) and 0583's split, the merge run may drop from ~28–34 min to ~12–15 min (0583 measures it).

## Do

1. **Where a merge's 41 min go:** from 15–20 recent merges (git log times of claim → merge push → release → free, and
   their runs): waiting for the catch-up's slots, the catch-up itself, the release jobs, the report push, the human /
   session gaps. Which parts shrink with 500 jobs, which with 0583's split, which with neither.
2. **The idle hours:** why green tasks sat unclaimed (read the TASKS.md rows / reports of the merges after the five
   long gaps). Design **a claim taken by itself**: e.g. the session, once its `[full run]` is green, polls and claims
   when free (what keeps it alive – a web session stops when idle?), or a workflow on `main` that hands the claim to the
   next green branch in a queue file. What can a web session really do unattended? Say what you tested.
3. **Batches:** (a) GitHub's merge queue with PRs (what our version / CHANGELOG / function-list / `MIN_LINES_FULL`
   edits do to a group – they conflict today; how to make them merge-free: version and CHANGELOG written by a job on
   `main` after the merge, CHANGELOG fragments per task, …); (b) our own train (0464) made automatic. For each: the
   merges per day at a 30 min and a 15 min merge run, what a red batch costs (bisect / drop one), what changes for
   workers and for CLAUDE.md, risks to "`main` is always tested".
4. **The catch-up's scope:** can a task whose `[full run]` is green and whose merge with `main` has no conflicts merge
   on a smaller run (only the jobs the other merged tasks' files touch)? What would it miss? Numbers from the last 72
   merges: how often did a catch-up go red when the `[full run]` was green?
5. **Prototype** on your branch: the pieces the best route needs (a queue file + `ci_status.py --queue`, a fragment
   CHANGELOG + the release script reading it, or a merge-queue workflow), with pytest tests, run locally.
6. A recommended route in steps (what can start right after the upgrade, what after 0583), proposed build tasks (file
   sets, model · effort, order) and **"Choices for the owner"** (≤ 4 questions, a ★ recommendation each) – including
   the repository settings he would have to switch on.

## Done when

- [ ] the report: In short (numbers first), where a merge's time goes, the idle-hours cause, the routes compared
      (merges / day at 30 and 15 min runs, risks), the catch-up scope numbers, the prototype, proposed build tasks,
      Choices for the owner, "For the lead"; scripts + results in `tasks/0584/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`); the branch keeps the prototype

---

## Report (filled in by the chat that did the task)
