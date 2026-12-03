# 0481 – Study: the side-panel look (0244) again on today's app – both panels, all 8 steps, 0477's colours (owner 3 Dec)

**Who:** worker · **Status:** running (3 Dec 2026) · **Branch:** `claude/modest-babbage-hxncst`
**Started by:** lead, 3 Dec 2026 23:3x (owner 23:1x: "should we start a new study for task 0244 to take all the new
changes of the app into account?" → yes, both panels and all 8 steps) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0481-study-side-panel-look-today.md` (this file's report), `tasks/0481/` (prototype
code, measurements, pictures) and `tasks/0481_page/` (the pick page) on your branch. No change to `fresing_render/`,
`tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; the owner's own STEP files.

## Why

Prototype **0244** (20 Nov, app 0.2.18x) showed the owner's chosen side-panel look: lighter step bars with a green
edge, darker indented function rows, green arrows, and an open function framed with a green line. It was shown only
for **steps 4 and 5 of the old single side panel**. Its page (`tasks/0244_page/`, published 29 Nov) has never been
picked, and the app has moved on ~155 versions since:

- **0260 (0.2.197, the day after): two panels.** The right panel keeps the Make row, the section tabs, Set-up window…
  and steps 1–8; everything else moved to a new **left panel** (`ui_left.py`, the 3D view's TOOLS region: quick row,
  Learning hub, …). 0260's own brief says 0244's look "must cover both panels". 0244's page shows neither.
- `blender/panels.py` grew from **492 to 822 lines** over 10 tasks (0260, 0271, 0273, 0276, 0278 + step 8, 0282, 0335,
  0367 …). `ui.py` grew from 1,358 to 1,509 lines (22 commits). 0244's prototype hooks (`_make_draw`, `_make_poll`, the
  toggle operator, `ui.fold`) no longer apply as they are.
- **0477 (study, 3 Dec)** decided where the colour comes from. The app colour is set by the user (Fresing Green ★,
  Blue, Violet, Blender blue, own), and 0244's arrows and lines take its **`line` shade** (Fresing Green → #91C37F,
  close to 0244's ★ #8cc46f). That settles 0244's pick 1. 0477 also re-ran 0244's overlay on today's app (step 4
  only): 1.4–3.0 ms a redraw, markers found in every preset. It nudged the shades off the marker colours, and it puts
  Blender's theme fields in one place, set at every start (0477a).
- **0476 (study, 3 Dec):** a click on a list row shows its parts in 3D. The clicked row needs a look of its own that
  must not clash with 0244's rows.
- 0278 (favourites fold on the right panel), 0367 (Blender's side-panel tabs hidden), 0271 (Settings window, "Side
  panel" tab), 0282 (function windows) changed what the panels hold.

The owner should not pick from a page that shows a layout that is gone. This study ports 0244's look onto today's app
and **makes one new pick page that replaces 0244's**.

**What stays from 0244 (the owner's choice of 20 Nov, keep it):** step bar a little **lighter** with a **3 px green edge
on the left**; closed function row **darker** and **indented** (~10 px) with a **green › arrow**; open function in a
**grey frame with a 3 px green line on the left** and a **green ⌄ arrow**; a fold inside a function with a green arrow,
no frame, a thin dashed grey line; **white text everywhere** (green titles, a green-tinted step bar, lighter greys,
number badges and a divider line were turned down). 0244's answers stand unless today's app changed them:
- functions stay Blender sub-panels and the look is drawn in `panels.draw_title`;
- the panel greys cannot come from Blender's theme (`HIDE_HEADER` panels draw no background);
- one theme field (`wcol_box.outline`) is changed;
- the step bar and the green line are an overlay (POST_PIXEL) that finds marker bars in an 80 px strip;
- there is a fallback without the overlay.

**Owner's rules that apply:** the app as simple as possible, Blender's own tools easy to open; looks very good with
no set-up; every function suits sales people, CAD engineers new to rendering and skilled animators; his screen is 2560
px wide (judge pictures at that size).

## Read first

- CLAUDE.md sections 2 (findings-only tasks), 5, 8
- **0244:** `tasks/0244-side-panel-look-prototype.md` (all of it: the look, the answers, the measurements, **the plan
  for the full change**), the page `tasks/0244_page/index.html`, pictures `tasks/img/0244/`; its prototype on branch
  `claude/peaceful-cray-57hntp`: `fresing_render/blender/look244.py`, the hooks in `panels.py` / `ui.py` /
  `__init__.py`, `tools/proto_0244_shots.py` (pictures + timings). Use them – port, don't rewrite what still works.
- **0477:** `tasks/0477-study-colour-settings.md` (the colour table, the shades, section "4. What it means for 0244's
  build", the marker rules, build task 0477a) + its prototype and page on branch `ccr-da2146a4-13tbso`
- **0476:** `tasks/0476-study-show-in-model.md` (the inventory of rows that stand for parts, the clicked-row state, the
  shared "show these parts" piece) + its prototype on branch `ccr-488c55f8-9mgm2n`
- **0260** (`tasks/0260-left-panel-learning-hub.md`), **0278**, **0367**, **0271** (the "Side panel" tab), 0062 / 0230
  (the lesson highlight: `blender/highlight.py`, its `_draw_side` handler on both UI and TOOLS regions)
- Today's code: `blender/panels.py` (`draw_title`, `PARENT`, `OPEN`, `LEFT`, `open_to`, the toggle operator),
  `blender/ui.py` (`fold`), `blender/ui_left.py`, `blender/usage.py` (favourites, declutter, hides), `blender/prefs.py`,
  `core/places.py`, `core/functions.py`

## Do

1. **0244 again on today's app (main, ≥ 0.2.339):** port `look244.py` and its hooks onto today's `main` (prototype in
   `tasks/0481/`, switchable at run time like 0244's `look244.set(…)` so today's and the new look come from the same
   app). List each of 0244's answers 1–6 and its plan's rows as **still true / changed (how) / done by NNNN**.
2. **All 8 steps on the right panel:** every step's bar and every function row in the new look, including the Make
   row, the section tabs, Set-up window…, the favourites fold (0278) and the "Show all of Blender" state (0367). Say
   where a row does not fit the pattern and propose its look. Recheck **one function open at a time** with today's
   function counts (how many in each step, the longest scroll with 1 and 3 open).
3. **The left panel (new):** what it holds today (0260's parts), and 2–3 looks to choose from: (a) the same look as
   the right panel; (b) a quieter one (green arrows only, no bars); (c) your own if better. Does the overlay run on the
   TOOLS region as cheaply as on UI (one handler per region, like `highlight._draw_side`)?
4. **Colours from 0477:** draw with 0477's ★ Fresing Green `line` shade and show the Blue preset too. Keep the
   marker colours away from every preset (0477's rule). The `wcol_box.outline` change goes through 0477a's one place
   that sets the theme – say how.
5. **One pixel read:** 0244's plan says the side-look overlay and the lesson highlight (`highlight._draw_side`) should
   share one read of the panel's pixels. Prototype it, or show why not. Lessons still find their buttons with the new
   rows (run `tests/test_highlight.py` against the prototype). **0476's clicked row:** show how a clicked row looks
   in the new look, and that it does not fool either overlay.
6. **Measure** (like 0244's table, plus the left panel): panel redraw ms and the overlay's own ms at 1920 × 1080 and
   2560 × 1440. Measure with 0 / 1 / 3 functions open, both panels open, on the test crane, Heavy (2,992 parts) and
   Stress (11,228). Check the fallback (no overlay) still looks right.
7. **Pick page `tasks/0481_page/index.html` that replaces 0244's page** (the owner then never picks the old one). The
   pick-page pictures have to be fresh. **2560 px wide + 100 % crops** of each of these:
   - the whole window with both panels;
   - steps 1–8 closed;
   - step 4 with one function open and a fold inside it;
   - step 5;
   - the left panel in each look offered;
   - Blue preset;
   - fallback without the line;
   - a clicked row (0476);
   - a lesson highlight over the new rows;
   - "Show all of Blender".

   Choices: one function open at a time (on + preference ★ unless the numbers say otherwise), the green line with /
   without, the left panel's look, anything new you find. Leave out the arrow colour – 0477 decides it; say so in one
   line. **Every pick: Pick if / Leave empty if / Why ★**, a Copy line `0481 pick: …` with the ★ default. Invented test
   models only. Make a contact sheet for the lead.
8. **Build tasks after the picks**, grouped by file set (two tasks never share a file), ordered (after 0477a; beside or
   after 0476's build), model · effort each. For each one, name the tests that click fixed spots in the side panel and
   need re-measuring. List the guide pictures to retake (`tools/guide_screens.py`), the tour / PC-check lines that
   change look, and the tooltips. Windows can't be tested here: list what the owner checks on his PC (2560 × 1440, UI
   scale, second monitor).

## Done when

- [ ] Report at the bottom of this file. It has:
  - **In short** (5–8 plain lines for the owner);
  - 0244's answers and plan marked against today's app;
  - the right and left panel findings;
  - the measurements;
  - open points;
  - the build tasks.
- [ ] `tasks/0481_page/` with pictures, choices and a contact sheet (the lead reads it and publishes it); prototype in
  `tasks/0481/` on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 23:3x):** 0480 (study, exploded views window – findings only), 0479 (Lifting G1 –
`core/lifting_*.py`), 0467 (Render this view – merging, claim 0.2.340), 0345 (Import: model update), 0402 (Sea S2,
waits for the owner's pictures), 0287 (plain steel plate look, waits for pictures), 0385 (clean-up). You change no
shared file.

---

## Report (filled in by the chat that did the task)
