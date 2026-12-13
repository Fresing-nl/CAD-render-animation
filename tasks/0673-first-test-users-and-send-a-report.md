# 0673 – Study: ready for the first test users – Send a report round 2 and the tester kit (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0673-first-test-users-and-send-a-report`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0673-first-test-users-and-send-a-report.md`, `tasks/0673/`, `tasks/0673_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

**0288** (`tasks/0288-study-user-feedback-data.md`, page on branch `task/0288-study-feedback-data` – never published)
studied learning from users on 0.2.2xx. Redo it on today's app and widen it to **the first test users** (owner 8 Dec:
after the baseline; no public release until it can be sold; never collect data for selling – "Send a report" first,
opt-in statistics later):
1. What the app already has: backups (0246), crash recovery (0563), the PC check, the update notice, logs, the Learning
   hub. What a tester hits that we would never hear about.
2. "Send a report": what it holds (version, PC, the log tail, the last crash log, a screenshot the user sees, the
   project only when he ticks it), how it is sent without a server of our own (e-mail draft, a GitHub issue form, a zip
   to attach – cost and privacy of each), what never goes in (CLAUDE.md, 0288's list).
3. The tester kit: who (a handful – the owner's colleagues? a student?), the installer route, a short "first hour"
   task list, what we ask them, how their findings become rows. Licence / company questions → name them, not legal advice.
4. A prototype of the report window on the task branch; **pick page** (radios ★, Copy line).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0673/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0673/`
- [ ] TASKS.md row "done – findings (pick page `tasks/0673_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
