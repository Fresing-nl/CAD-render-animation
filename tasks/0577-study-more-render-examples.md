# 0577 – Study: more examples to render (web page + pitch) – a pick page by Tuesday 08:00

**Who:** worker · **Status:** can start (7 Dec 2026) · **Branch:** your own (`task/0577-study-render-examples` or the
session's) · **Findings only** (`[skip ci]`; push the report, the page and the TASKS.md row to `main`)
**Started by:** lead, 7 Dec 2026 23:5x (owner 23:34: "And come with more examples to render"; box 23:4x: **a pick page
by the morning**, he ticks them, the picked ones join the render kit (0574) by the afternoon; render Tuesday night;
"yes, push") · **Model:** Opus · effort High
**Area:** `tasks/0577-…md`, `tasks/0577/` (scripts, draft pictures), `tasks/0577_page/` (the pick page). Nothing else.

## Why

The web page shows three models (Thor, the brick press, the IEA 15 MW turbine) and the CNC hero video. Since 17 Nov the
app learned much more (lifting plans with built-in cranes, the gear set, exploded views that play, the fine sea and
ocean types, weather presets, hoses / cables / drag chains, 4- / 5-axis milling with chips and coolant, Client view,
the 3D page, the units, the Learning hub's samples …). The owner wants **more examples to render** – for the page and
for his **Dockwize pitch on Wednesday 9 Dec** (table stand, Fresing Showcase on a laptop). He renders on **Tuesday
night** on his RTX 3090 through the site render kit (`site/render_kit/`, task 0574 owns it).

## Deadline (hard)

**The pick page on `main` and, if you can, published as a private claude.ai artifact by Tuesday 8 Dec 08:00**
(Amsterdam). He picks in the morning; 0574 adds the picks to the kit before 18:00. A late page = no new examples this
week.

## The work

1. **~12 proposed scenes**, each a still and / or a short clip, that **show what the app does** and look very good with
   no set-up. Only **public, licence-clean or invented models** – what the repository already has: the kit's models
   (Thor, brick press, IEA 15 MW offshore + **onshore**, Mekanika EVO CNC router, OpenArm, FarmBot – credits in
   `site/render_kit/models.ini`), the invented test models of `tools/make_test_*.py` (5-axis / 4-axis / gantry / ATC
   mills, crane, linkage, cylinders, flex / hoses, lay line `make_test_lay.py`), `tools/make_lifting_cranes.py`'s
   built-in cranes, the Learning hub's sample projects, study 0465's invented ship generator (25k / 100k – a hull with
   generic blocks; check its look first). Ideas to weigh (not a list to copy): a lift plan with a built-in crane lifting
   a machine; Thor or the press **taking itself apart** (exploded view that plays, 0480f / 0480i); a 5-axis mill cutting
   with chips + coolant; the onshore turbine at sunset; the offshore turbine in a storm (weather preset); the EVO router
   in the CNC hall; hoses / a drag chain following a moving axis; the gear set with slings round a part; the 3D page on a
   phone (a screenshot scene); before / after of painted / bare / partly painted import.
2. **Per scene, a row in the report's table:** what it shows (functions, in sales words), model + licence + credit, the
   kit's `[section]` sketch (look, surroundings, weather, views, video kind, pose / take_apart), **a draft picture**
   made with the real app on this machine (bpy, EEVEE or Cycles CPU draft, 1280 px – small, but true to the framing),
   the expected time on the RTX 3090 (from the kit's own timing rules), risks (a model that does not move yet, a look
   that needs work, licence notes). Mark **★ your recommended ~6** (the best story for a pitch: offshore / heavy
   machinery first – the owner's industry).
3. **Can the kit make it on 0.2.403?** (He keeps that version until Wednesday.) Say per scene: yes / needs a kit
   script change (0574 can do it) / needs an app change (→ not this week, say so).
4. **The pick page** (`tasks/0577_page/index.html` + `img/`): one card per scene with its draft picture (click to zoom),
   a plain explanation, a tick (★ ones ticked), a free note field, a **Copy line**
   `0577 picks: <ids> · note: …`. Light page (`:root{color-scheme:light}`), works at 390 px. Check it headless (Playwright
   + Chrome) – the Copy line, every picture loads. **Publish it as a private claude.ai artifact if your session can**
   (then put the link at the top of the report), else the lead publishes it.

## Rules

- **Never the Fresing 400** or a look-alike / its size class; **never the private cable-lay demo** (that is 0576);
  never a company or client name; brands of real makers not in pictures.
- Nothing in the app or the kit changes here – the build is 0574's step 4.

## Done when

- [ ] ~12 scenes in the report's table, ★ ~6, draft pictures made with the real app
- [ ] the pick page on `main` (+ private artifact if possible) **by Tue 8 Dec 08:00**
- [ ] TASKS.md row "done – findings (pick page …)"

## Running beside it (7 Dec 23:5x)

- **0574** owns `site/render_kit/` and adds your picks (you write no kit files). **0575** (CNC web page), **0576**
  (private ship set) – nothing shared. You run no CI (`[skip ci]`).

## Report (filled in by the chat that did the task)
