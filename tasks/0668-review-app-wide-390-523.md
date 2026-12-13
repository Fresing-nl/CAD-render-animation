# 0668 – Independent review: the app-wide merges 0.2.390 – 0.2.523 (units, guide, colours, click pick, screens, settings, assets) (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0668-review-app-wide-390-523`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0668-review-app-wide-390-523.md`, `tasks/0668/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Do it the way **0551** did (read `tasks/0551-review-378-389.md` "Do", "How" and its report's grouping): per merge
read its task file's report and its diff (`git log --merges` / the version commits in `CHANGELOG.md`), then hunt for:
wrong results, the big-model rule broken (an action touching all parts – CLAUDE.md, owner 1 Dec), old projects (open
a project saved before the merge – CLAUDE.md section 6), Client view leaks, undo (Ctrl+Z after each new operator – the
0565 crash), errors in words / tooltips / guide, missing PC-check / tour / function-list entries, saved fields not in
`fields.json`, Windows-only paths. **Prove each finding** with a pytest, a real-app script or a minimal repro on the web
machine; unproven ones are listed as "suspected". Independent helper agents (CLAUDE.md "Subagents"), at most 3 at once,
one area each. Group the findings into **fix rows by file set** (the 0551 lesson: one row per file set, each naming what
it waits for), and check first whether a later merge already fixed a finding.

**This review's merges:** every version 0.2.390 – 0.2.523 not in 0666's or 0667's lanes (units, guide, colours, modes,
click pick, view navigation, Settings, screens, asset libraries, keys, Client view, Wave 0 / CI tools 0583–0585, 0659) –
list them first. Extra checks: every text shown in imperial units at 125 % and 150 % UI scale; Light mode on every
window; the guide's search finds each function entry; a new setting survives a restart.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0668/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0668/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
