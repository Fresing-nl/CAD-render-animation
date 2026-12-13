# 0674 – Study: faster STEP import round 2 – where the time goes today (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0674-faster-import-round-2`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0674-faster-import-round-2.md`, `tasks/0674/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

**0301** (`tasks/0301-study-faster-step-import.md`, branch `task/0301-study-faster-import`) measured import on 0.2.2xx;
since then 0341 (import speed options), 0342, 0345 (model update keeps objects), 0469, 0488, 0661 (16.5 → 2.4 s into a
crane project) and Normal 71.9 → 52.1 s on the owner's PC (7 Dec). Open: "0301 #2 split transfer – decide from the
owner's `heavy.import_stages`". Redo on the newest tag:
1. Time per stage (read, tessellate, transfer to Blender, materials / paint, tree, joints-ready, first draw) and per core
   count (1, 2, 4 – say what the web machine has) on the stress model, 0465's 25k and 100k ships, and an invented
   ~200 MB STEP (the owner's own files are ~211 MB).
2. Memory peak per stage (the 100k ship: 6.1 GB in 0552).
3. Each proposal of 0301 re-ranked: done / still worth it / dropped, with today's numbers; new ones (e.g. show the model
   while the rest loads, a cache keyed by the file's hash for a re-import, 0301 #2).
4. A prototype of the top one on the task branch with a before / after number. Choices for the owner.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0674/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0674/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
