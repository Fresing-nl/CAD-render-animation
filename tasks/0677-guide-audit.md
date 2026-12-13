# 0677 – Study: the user guide against today's app – stale pictures, missing features, search (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0677-guide-audit`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · Medium
**Area:** findings only. Pushes to `main` touch only `tasks/0677-guide-audit.md`, `tasks/0677/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The guide lives in `docs/guide/` since 0537b; 0537d added "How do I …". ~130 versions changed the app since many
pictures were taken.
1. For each chapter / section: does the text match what the app does now (button names, menus, tooltips – read the
   code, run the real app where it is quick)? List mismatches with the right words.
2. Pictures: every `docs/img/` picture the guide uses – taken before which version (git log), does the app still look
   like that (Light / Dark 0549, colours 0477a / 0481a, the header buttons 0519 / 0553b / 0564)? Mark "retake" rows.
3. Every function-list entry (`core/functions/`) has a guide anchor that exists; every guide anchor is linked.
4. The search: 30 questions a user would type (sales, engineer, animator) – does the top hit answer it?
5. Fix rows by chapter folder (they can run side by side since the split), retakes grouped by window.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0677/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0677/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
