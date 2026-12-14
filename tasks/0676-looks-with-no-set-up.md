# 0676 – Study: looks with no set-up – a realism audit of every default (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0676-looks-with-no-set-up`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0676-looks-with-no-set-up.md`, `tasks/0676/`, `tasks/0676_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner's standard: a sales person imports a model and the first Final picture already looks real. Audit it:
1. Render every test-tour set's start view and every ready-made background (studio, sea, quay, hall, workshop, outdoor,
   360° photo) with **the defaults only**, Final, at 2560 px (Cycles on the CPU here – say the samples and the time).
2. Judge each against what a real photo of such a scene shows (light, shadows' softness, reflections, metal / paint /
   rubber, scale cues, ground contact, haze, noise, the horizon, colour) – one table row per picture: what gives it away
   as CG, how sure, the likely cause in code (look, light, world, camera, denoise, exposure).
3. Ranked fixes (≤ 1.3 × render time unless worth more – say so): each with a before / after pair from a prototype on
   the task branch for the top 5.
4. Check against running / planned work (0621 looks, 0638 – 0643 backgrounds, 0365 the pack, 0570 picks) – no
   duplicates; a fix in their area goes to their next brief as a note.
5. **Pick page** with the before / after pairs (radios: take it / later / no, ★ per row; Copy line).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0676/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0676/`
- [ ] TASKS.md row "done – findings (pick page `tasks/0676_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

*In progress (14 Dec 2026): the survey renders of all 71 tour sets and 11 backgrounds are running on the web
machine; scripts in `tasks/0676/`. This line is replaced by the report.*
