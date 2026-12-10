# 0585 – Study: many small tasks at once – where tasks collide today and how to cut a feature into parallel pieces (findings only)

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** `task/0585-study-many-small-tasks`
**Started by:** lead, 10 Dec 2026 03:3x (owner: GitHub Team → Enterprise Cloud on 10 Dec, 500 jobs at once; research
overnight, the lead compares 0583 / 0584 / 0585 in the morning) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0585-study-many-small-tasks.md`, `tasks/0585/` and this
task's TASKS.md row, each `[skip ci]`. No version, no claim, no app code.
**Not:** the test-job layout (0583); the claim / merge-queue / version mechanics (0584 – CHANGELOG and the version files
are 0584's; mention them only as a count).
**Running beside it:** 0583 and 0584 – findings only, no shared files.

## The owner's words (10 Dec 03:0x)

> "Spread each task much wider and do many small jobs."

Today a "lane" runs one task at a time and big shared files queue whole features behind each other (e.g. the colours
chain 0477a → 0502 → 0476a → 0481a, all in `prefs.py` / `ui_settings.py`; `lock.py`; `ui_header.py`; `ui_motion.py`).
With 500 test jobs and faster merges (0583 / 0584), the next limit is **how many tasks can run at once without touching
the same lines**.

## Do

1. **Hotspots from history:** for every task merged 25 Nov → 9 Dec (`git log` on `main`, the "merge main" commits and
   the task reports): which files each task changed, which files appear in most tasks, and **where "merge main" had to
   resolve conflicts** (re-do merges with `git merge-tree` on the branch heads if they still exist). Rank the top 20
   files / one-line shared entries (`form_window.WINDOWS`, `lock.ALLOWED`, `MIN_LINES_FULL`, the function list, the
   guide's pages, PC-check line versions, `props.py`, `ui.py`, `prefs.py`, `ui_settings.py`, `keys`, …) by how many
   tasks waited or conflicted on them.
2. **For the top 10: how to make them additive** (each new task adds a file or a block instead of editing shared
   lines): a registry per module, settings rows declared next to their feature, guide / function-list entries per file,
   … – what each change costs, what it could break, and which can be done by one small task before the big waves.
3. **How the lead should cut a feature into 3–6 parallel pieces:** rules (core in `core/` with tests first, then UI,
   guide + PC check, …), what each piece needs from the others, and **two worked examples on real open rows** (pick
   two from TASKS.md that are "brief later (lead)", e.g. 0553b / 0553d or 0549a) – the pieces, their file sets, which
   run at once.
4. **How many at once:** with your proposed changes, how many code tasks could run beside each other without sharing
   lines (from the current open rows), vs. today's lanes.
5. Proposed build tasks (file sets, model · effort, order) and **"Choices for the owner"** (≤ 4 questions, a ★
   recommendation each).

## Done when

- [ ] the report: In short, the hotspot table (file, tasks touching it, conflicts, hours waited), the additive designs,
      the cutting rules + two worked examples, how many at once, proposed build tasks, Choices for the owner, "For the
      lead"; scripts + results in `tasks/0585/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
