# 0671 – Baseline readiness round 2: what still has to happen before the baseline day (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0671-baseline-readiness-round-2`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0671-baseline-readiness-round-2.md`, `tasks/0671/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner said "wait a bit longer" (6 Dec) with the baseline day (the first version with full backward compatibility,
CLAUDE.md section 6; the progress note "Old projects – the baseline"). Since then ~130 versions merged. Redo **0416**
(`tasks/0416-baseline-readiness.md`) on the newest tag:
1. Every field a project stores (`tests/data/compat/fields.json`, `core/compat_fields.py`) vs the code today: fields
   not recorded, `guess:` kinds left, enums without explicit numbers, defaults that changed, fields that store derived /
   big data (bakes, meshes, caches – CLAUDE.md "keep saved data small"), names we'd regret (unclear, vendor names,
   a typo), the per-user stores (JSON files) that should never be in a project.
2. The open rows (TASKS.md) that would change saved data – which must land before the baseline, which may come after
   (only adding), and which would break old projects. The "must before" list of 0416 (b): all still met?
3. The baseline day itself (0416 (d)): write it as a step list a worker can run in one session (FORMAT, BASELINE_FORMAT,
   the compat folder, CLAUDE.md, README, the owner's two projects remade – 0351) and **dry-run it on a branch** (never
   merged) to find what breaks.
4. Choices for the owner: a proposed baseline window ("after X and Y merge"), with what it costs to wait.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0671/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0671/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
