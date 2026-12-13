# 0672 – Study: navigation like the user's CAD program – view cube, mouse schemes, view keys (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0672-cad-style-navigation`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0672-cad-style-navigation.md`, `tasks/0672/`, `tasks/0672_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner works in Inventor and Fusion; many users come from a CAD program and expect its mouse and a view cube.
0564 built the pointer pivot, double-click middle mouse / Home = the whole model (`core/view_nav.py`,
`blender/view_nav.py`). **Findings:**
1. The mouse schemes of the common CAD programs (turn / pan / zoom buttons and modifiers, zoom direction, wheel
   steps, orbit centre) – **in research notes only, dated; the app, guide, site and pick page use neutral names** ("Scheme
   A – middle drag turns", CLAUDE.md, the 0562 rule; never copy their pictures or icons).
2. A view cube in the 3D view's corner: Blender's navigation gizmo vs an own drawn cube (`gpu`): faces / edges /
   corners clickable, a home, a smooth turn, its cost per redraw; where it sits beside the header buttons (0519 / 0564 /
   0553b's level row); the Client view.
3. View keys (front / top / iso, the numpad and a laptop without one – the owner's small keyboard, Page Up / Down kept).
4. One Settings > View section (after 0585f's sections registry – say what it needs), per user, kept at a restart.
5. A prototype on the task branch (an own cube drawn + one mouse scheme switch), pictures at 2560 px.
6. **Pick page `tasks/0672_page/`** (radios with ★, an explanation per choice, a Copy line – the way 0553's page works).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0672/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0672/`
- [ ] TASKS.md row "done – findings (pick page `tasks/0672_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
