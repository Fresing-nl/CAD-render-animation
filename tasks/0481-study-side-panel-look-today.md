# 0481 – Study: the side-panel look (0244) again on today's app – both panels, all 8 steps, 0477's colours (owner 3 Dec)

**Who:** worker · **Status:** done – findings (4 Dec 2026) · **Branch:** `claude/modest-babbage-hxncst`
**Started by:** lead, 3 Dec 2026 23:3x (owner 23:1x: "should we start a new study for task 0244 to take all the new
changes of the app into account?" → yes, both panels and all 8 steps) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0481-study-side-panel-look-today.md` (this file's report), `tasks/0481/` (prototype
code, measurements, pictures) and `tasks/0481_page/` (the pick page) on your branch. No change to `fresing_render/`,
`tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; the owner's own STEP files.

## Owner's picks (4 Dec 2026 19:12 – all ★)

`0481 pick: one open at a time on+pref · green line with · left panel quiet · titles left · own arrows green`

→ build **0481a** (`tasks/0481a-side-panel-look.md`, after 0476a) and **0481b** (guide pictures, after 0481a).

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

- [x] Report at the bottom of this file. It has:
  - **In short** (5–8 plain lines for the owner);
  - 0244's answers and plan marked against today's app;
  - the right and left panel findings;
  - the measurements;
  - open points;
  - the build tasks.
- [x] `tasks/0481_page/` with pictures, choices and a contact sheet (the lead reads it and publishes it); prototype in
  `tasks/0481/` on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 23:3x):** 0480 (study, exploded views window – findings only), 0479 (Lifting G1 –
`core/lifting_*.py`), 0467 (Render this view – merging, claim 0.2.340), 0345 (Import: model update), 0402 (Sea S2,
waits for the owner's pictures), 0287 (plain steel plate look, waits for pictures), 0385 (clean-up). You change no
shared file.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 3–4 Dec 2026. Branch `claude/modest-babbage-hxncst` (every push `[skip ci]`,
GitHub runs: none). App: `main` at 0.2.339. Subagents: none (one prototype module, measured in the real app).

### In short

- **Your look of 20 Nov works on today's app** – all 8 steps on the right, and the new left panel too: lighter step
  bars with a green edge, darker indented function rows, green arrows, an open function in a frame with a green line,
  folds with a green arrow and a dashed line.
- **Cost:** 1.5–3 ms each time a panel is drawn on the slow test machine (software drawing), the same on the crane, Heavy
  (2,992 parts) and Stress (11,228 parts), at 1920 and 2560. Without the green line (the fallback) it costs nothing.
- **Lessons keep working** on the new rows (the app's own highlight tests: 25 of 25 pass once two lines about Blender's
  own fold are changed) – but only if the look and the lesson read the panel's picture **once together**; read
  separately, a lesson pointing at a folded step shows nothing (picture on the page).
- **One function open at a time: on, with a setting to turn it off** – step 4 has 11 functions; three open is nearly
  two screens at 2560 × 1440 and almost three at 1920 × 1080.
- **Colours from 0477:** arrows and lines in the `line` shade of the app colour (Fresing Green #91C37F; Blue shown too).
  No preset comes near any marker colour, and no marker colour is left in any of the 46 panel pictures.
- **New choices for you:** the left panel's look (★ quiet: green arrows only), where a title sits (★ at the left, as in
  0244's pictures; today it is centred), and green arrows also on Make / Workspace / What's next (★).
- **Build:** one build task after 0477a (the look, both panels, the shared read, one-open + its setting, the tests),
  then one for the guide pictures. Page: `tasks/0481_page/index.html` (replaces 0244's page).

### What was built (branch only, `tasks/0481/`)

- `look481.py` – 0244's `look244.py` ported onto today's `main`, loaded into the running app and switched at run time
  (`look481.set(look="old"|"new"|"fallback", left="same"|"quiet"|"boxes", colour=, accent=, one_open=,
  overlay=, shared=, title=)`), so today's and the new look come from the same app. It patches `panels.draw_title`,
  `panels.set_open` (one open at a time), `ui.fold` (in every module that imported it), the function sub-panels' draw
  (the frame), and three panels that draw their own arrows (Make, Workspace, What's next – a layout stand-in swaps
  their icons). One `POST_PIXEL` handler per region (UI and TOOLS, like `highlight._draw_side`) does ONE read, then the
  look, then the lesson highlight.
- `shots481.py` – the real-app driver (xvfb, `--app-template fresing_render`, test crane / Heavy / Stress):
  pictures, scroll lengths, timings. `crops481.py`, `page481.py` (page pictures + contact sheet), `times481.py`
  (tables), `marker_check.py` + `colour477.py` (0477's, with the two new markers), `hl_plugin.py` +
  `test_highlight_0481.py` (the app's highlight tests with the look on).

### 0244's answers – against today's app

1. **Functions drawn inside the step? → still true, small change.** The look is still drawn in `panels.draw_title`;
   functions stay Blender sub-panels. 0335's `_Toggling` / `_Stand` stand-ins are reused as they are; `ui.HOOKS["header"]`
   is kept. New: a function that has its own sub-functions (CNC machine: 4, Milling: 2) draws them below its frame –
   its title carries a marker of its own (`fnk`) so the green line runs on down to the next row. In section-tab mode
   (one step shown, it cannot fold) the title gets a marker without an arrow.
2. **Greys from Blender's colours → still true.** `HIDE_HEADER` panels draw no background in 5.2.3; ONE theme field
   (`wcol_box.outline` #575757) is still all the look changes. **Changed (0477):** it goes through 0477a's one place
   that sets theme fields (its `EXTRA_FIELDS` hook), set at every start – not 0244's idea of the app template's
   `load_post`.
3. **Green arrows as icons → still true, changed in two ways.** The colour is 0477's `line` shade of the app colour
   (0244's pick 1 is settled by 0477). The icons must be **made in memory** (`previews.new` + `icon_pixels_float`,
   colour premultiplied by alpha): icons loaded from PNG files show Blender's loading spinner for the first draws, so
   the overlay found no marker at all in the timing runs until this was changed.
4. **Frame + green line as an overlay on an 80 px strip → still true, changed.** Looking for the marker colours one at
   a time (0244 / 0477's way) cost 12–15 ms with today's five markers; one pass (a marker has one channel at 0 and one
   at 255, no grey or preset shade has) costs 2–3 ms. Two new markers: a function with sub-functions (128, 0, 255) and
   a closed fold (255, 128, 0). The fallback still works.
5. **One open at a time → still true:** on by default, a setting to turn it off (numbers below).
6. **The full change → the build tasks below** (the plan's rows next).

### 0244's plan – row by row

| 0244's plan row | Today |
| --- | --- |
| One task, Opus · Medium, Start & learn lane, after 0241 | **Changed:** after **0477a**; beside 0476's tasks A / B, not beside its C (both touch `ui.py`); Opus · High (two panels, the shared read, the tests' click spots) |
| `panels.py`: `draw_title` gets the rows, `_make_draw` frames an open function, keep `HOOKS["header"]`; level 2 sub-panels look like folds | **Still true** (prototyped). Changed: since **0335** the title fills the row and is centred – the build keeps the whole row clickable with the title at the left (a filler button after it; owner's pick 4) |
| `open_to`, `show_only`, `PARENT`, `OPEN`, section tabs: no change; one open in `FRESING_OT_panel_toggle` + a preference | **Still true** – the prototype did it in `panels.set_open` (the toggle and `open_to` both go through it) |
| `ui.fold`: the app's own fold row; `highlight.fold_open` asked; every `fold()` id keeps working | **Still true** – 54 `fold(...)` calls in 18 files keep their arguments. A fold opened by a lesson must hand the lesson's stand-in layout to its body (prototyped) |
| New `side_look.py`; theme field set by the app template | **Changed:** the theme field through 0477a's `app_colour.py` (`EXTRA_FIELDS`) |
| `highlight.py`: share ONE read; section look "4" sits where the green edge is | **Shared read: now prototyped and needed** (see "Right panel"). Look "4" (a bar on the title's left edge) still sits on the green edge – the default is "5", so: draw "4" on the right edge, or drop it |
| Favourites, declutter, hides: no change, only their tests' pixel spots | **Still true.** Favourites now sit on the **left** panel (0260), not the right |
| Function anchors, places, PC-check lines, tour stops: no change; their pictures change look | **Still true:** 136 tour stops, none reads pixels |
| Real-app tests clicking fixed spots: 0197 counted 19 files | **Still about that:** 18 files today (list below) |
| Guide pictures: 132 files | **Changed:** 91 side-panel pictures in the guide today (of 192 in `docs/img/`) |
| Not in it: the top of the side panel; Blender's side-panel tabs (0222 C) | Blender's tabs: **done by 0367**. The top of the panel: still not in it |

### Right panel – findings

- **All 8 steps** take the look with no exception: step bars (lighter, green edge), function rows (darker, indented
  ~10 px, green ›), an open function (frame, green line, green ⌄). Function counts: 1 Import 0, 2 Structure 3,
  3 Looks 8, 4 Motion 11 (CNC machine with 4 sub-functions, Milling with 2), 5 Scene & Render 10, 6 Animation 9,
  7 Render queue 0, 8 Lifting 7. The steps sit a little closer together (no box gap): the eight closed steps take
  390 px instead of 400.
- **Make row, section tabs, Set-up window…:** stay as they are (buttons, not rows). Make's own fold arrow turns green
  (pick 5). **Section tabs:** the one step shown cannot fold – its title keeps the green edge, no arrow; its state text
  touches the right edge (the build keeps the usual right margin).
- **Show all of Blender (0367):** Blender's own tabs come back on the right and the panel narrows; the look stays and
  finds its markers.
- **Titles:** at the left (★) the 292 px default width holds every step title; step 5 ("5 Scene & Render" + icon +
  "Solid colour") is the tightest. In the fallback (boxed) it is cut to "Scene & Rend…" – the build shortens the
  state or lets it drop first.
- **0476's clicked row** (Blender's picked list row in the app colour's `fill`) reads well beside the green line;
  neither overlay takes it for a marker (0 false spots in all 46 pictures, both marker tests).
- **One read for the look and the lesson:** the lesson highlight finds a folded step's title by walking the title
  row's **box** colour. The new step rows have no box, so with its own read it finds no header: the cyan marker stays
  and nothing lights up (picture `lesson_header_two_reads`). With ONE read the lesson takes the look's own row as the
  header's box and draws over the same pixels: it works on the right and the left panel, and costs less (one read).
- **The app's highlight tests with the look on:** 24 of 25 pass; the 25th checks that a fold is drawn by Blender's
  `layout.panel` – with that check (two lines) written for the app's own fold row, 25 of 25 pass
  (`tasks/0481/test_highlight_0481.py`).
- **Folds:** green arrows, body indented, dashed grey line. 0244's open point stands: the dashed line can run on beside
  buttons drawn after the fold (the build marks a fold's end).

### Left panel – findings

- **What it holds today (0260 and later):** the quick row (Live preview / Build & play), messages (the update notice),
  Workspace (a plain box with its own arrow), the Learning hub (a title row), the test tour or the lesson while one runs
  (title rows), Favourites when there are some (title row), What's next (a plain box with its own arrow and ×).
- **Three looks** (pictures): A **quiet** – green arrows only (★: 2–5 short parts, none a step; bars would make it look
  like a second list of steps); B the **same** as the right panel; C **boxes** as today with green arrows.
- **The overlay on TOOLS costs what it costs on UI:** one handler per region; 1.4–1.8 ms a draw with look B; look A
  and C need no overlay on the left at all (only the green arrows).
- Today there is a gap of ~40 px between Workspace and the Learning hub (not this look's).

### Measurements

Web test machine, 4 cores, Blender 5.2.3 under xvfb – **software drawing, no graphics card**; UI scale 100 %; side
panel 292 px wide (1,258 px high at 2560 × 1440, ~900 at 1920 × 1080); left panel 250 px. Each value: the mean of 2
rounds of 20 redraws of one panel (`wm.redraw_timer` `DRAW_SWAP`, the region tagged before each). The new look's
cases have the left panel open with it; "open" = functions of step 4 open (0 = step 4 open only; 1 = Cylinders with its
set-up fold; 3 = Joints, Cylinders, Poses).

| Model · screen | Look | Open | Side panel: redraw ms | of it the overlay ms | Left panel: redraw ms | of it the overlay ms |
| --- | --- | --- | --- | --- | --- | --- |
| Crane 2560 | today | 0 | 51.4 | – | 46.3 | – |
| Crane 2560 | today | 1 | 58.0 | – | 49.8 | – |
| Crane 2560 | today | 3 | 67.5 | – | 48.9 | – |
| Crane 2560 | fallback | 0 | 51.5 | – | 50.3 | – |
| Crane 2560 | fallback | 1 | 66.7 | – | 47.8 | – |
| Crane 2560 | fallback | 3 | 72.8 | – | 48.8 | – |
| Crane 2560 | new, left quiet | 0 | 55.2 | 2.2 | 51.0 | – |
| Crane 2560 | new, left quiet | 1 | 65.9 | 2.1 | 48.8 | – |
| Crane 2560 | new, left quiet | 3 | 76.4 | 2.0 | 47.2 | – |
| Crane 2560 | new, left same | 0 | 55.8 | 2.1 | 52.2 | 1.7 |
| Crane 2560 | new, left same | 1 | 69.3 | 2.2 | 52.5 | 1.8 |
| Crane 2560 | new, left same | 3 | 75.5 | 1.9 | 51.2 | 1.7 |
| Crane 1920 | today | 0 | 34.9 | – | 28.7 | – |
| Crane 1920 | today | 1 | 39.7 | – | 28.9 | – |
| Crane 1920 | today | 3 | 47.6 | – | 31.9 | – |
| Crane 1920 | fallback | 0 | 37.4 | – | 30.7 | – |
| Crane 1920 | fallback | 1 | 45.8 | – | 29.8 | – |
| Crane 1920 | fallback | 3 | 59.4 | – | 30.0 | – |
| Crane 1920 | new, left quiet | 0 | 38.1 | 1.9 | 32.7 | – |
| Crane 1920 | new, left quiet | 1 | 52.6 | 2.0 | 34.2 | – |
| Crane 1920 | new, left quiet | 3 | 57.9 | 1.8 | 29.4 | – |
| Crane 1920 | new, left same | 0 | 36.5 | 1.9 | 33.9 | 1.5 |
| Crane 1920 | new, left same | 1 | 47.6 | 1.8 | 31.4 | 1.5 |
| Crane 1920 | new, left same | 3 | 56.1 | 1.7 | 29.7 | 1.4 |
| Heavy 2560 | today | 0 | 58.3 | – | 48.5 | – |
| Heavy 2560 | today | 1 | 63.4 | – | 47.8 | – |
| Heavy 2560 | today | 3 | 69.6 | – | 49.1 | – |
| Heavy 2560 | fallback | 0 | 60.0 | – | 47.7 | – |
| Heavy 2560 | fallback | 1 | 66.2 | – | 47.2 | – |
| Heavy 2560 | fallback | 3 | 69.0 | – | 48.2 | – |
| Heavy 2560 | new, left quiet | 0 | 61.0 | 2.1 | 46.6 | – |
| Heavy 2560 | new, left quiet | 1 | 65.5 | 2.7 | 49.7 | – |
| Heavy 2560 | new, left quiet | 3 | 75.3 | 2.1 | 48.6 | – |
| Heavy 2560 | new, left same | 0 | 60.8 | 2.1 | 49.9 | 1.7 |
| Heavy 2560 | new, left same | 1 | 66.4 | 2.6 | 50.8 | 1.8 |
| Heavy 2560 | new, left same | 3 | 72.8 | 2.0 | 52.4 | 1.8 |
| Heavy 1920 | today | 0 | 39.0 | – | 27.0 | – |
| Heavy 1920 | today | 1 | 41.0 | – | 28.2 | – |
| Heavy 1920 | today | 3 | 47.4 | – | 26.5 | – |
| Heavy 1920 | fallback | 0 | 37.8 | – | 26.7 | – |
| Heavy 1920 | fallback | 1 | 42.8 | – | 27.9 | – |
| Heavy 1920 | fallback | 3 | 48.8 | – | 26.5 | – |
| Heavy 1920 | new, left quiet | 0 | 39.2 | 1.8 | 27.2 | – |
| Heavy 1920 | new, left quiet | 1 | 46.3 | 2.3 | 29.8 | – |
| Heavy 1920 | new, left quiet | 3 | 49.5 | 1.5 | 26.9 | – |
| Heavy 1920 | new, left same | 0 | 38.4 | 1.7 | 30.9 | 1.4 |
| Heavy 1920 | new, left same | 1 | 45.3 | 2.3 | 29.6 | 1.4 |
| Heavy 1920 | new, left same | 3 | 51.3 | 1.6 | 30.2 | 1.4 |
| Stress 2560 | today | 0 | 72.8 | – | 47.6 | – |
| Stress 2560 | today | 1 | 80.4 | – | 48.9 | – |
| Stress 2560 | today | 3 | 86.4 | – | 46.2 | – |
| Stress 2560 | fallback | 0 | 74.7 | – | 47.3 | – |
| Stress 2560 | fallback | 1 | 81.2 | – | 46.9 | – |
| Stress 2560 | fallback | 3 | 85.4 | – | 46.9 | – |
| Stress 2560 | new, left quiet | 0 | 77.2 | 2.1 | 48.2 | – |
| Stress 2560 | new, left quiet | 1 | 81.5 | 2.6 | 45.9 | – |
| Stress 2560 | new, left quiet | 3 | 90.0 | 1.9 | 46.8 | – |
| Stress 2560 | new, left same | 0 | 77.2 | 2.0 | 48.0 | 1.6 |
| Stress 2560 | new, left same | 1 | 80.9 | 2.7 | 49.5 | 1.7 |
| Stress 2560 | new, left same | 3 | 86.2 | 1.9 | 47.3 | 1.5 |

| Model · screen | Case | | |
| --- | --- | --- | --- |
| Crane 2560 | drag a joint, whole window, today | whole window 312.1 ms | both overlays 0.0 ms |
| Crane 2560 | drag a joint, whole window, new, left same | whole window 321.9 ms | both overlays 3.37 ms |
| Crane 2560 | new + lesson, one shared read | side panel 68.7 ms | look + lesson 3.6 ms + the highlight's own 0.0 ms |
| Crane 2560 | new + lesson, two reads | side panel 67.2 ms | look + lesson 2.2 ms + the highlight's own 2.3 ms |
| Crane 1920 | drag a joint, whole window, today | whole window 190.0 ms | both overlays 0.0 ms |
| Crane 1920 | drag a joint, whole window, new, left same | whole window 199.3 ms | both overlays 3.23 ms |
| Crane 1920 | new + lesson, one shared read | side panel 48.4 ms | look + lesson 2.9 ms + the highlight's own 0.0 ms |
| Crane 1920 | new + lesson, two reads | side panel 48.4 ms | look + lesson 1.7 ms + the highlight's own 1.6 ms |
| Heavy 2560 | new + lesson, one shared read | side panel 69.6 ms | look + lesson 4.4 ms + the highlight's own 0.0 ms |
| Heavy 2560 | new + lesson, two reads | side panel 68.7 ms | look + lesson 2.8 ms + the highlight's own 2.1 ms |
| Heavy 1920 | new + lesson, one shared read | side panel 48.8 ms | look + lesson 3.7 ms + the highlight's own 0.0 ms |
| Heavy 1920 | new + lesson, two reads | side panel 47.8 ms | look + lesson 2.4 ms + the highlight's own 1.6 ms |
| Stress 2560 | new + lesson, one shared read | side panel 83.8 ms | look + lesson 4.2 ms + the highlight's own 0.0 ms |
| Stress 2560 | new + lesson, two reads | side panel 86.2 ms | look + lesson 2.7 ms + the highlight's own 2.5 ms |

**How to read it:** most of a redraw here is the software copy of the whole window (~45 ms at 2560 even for the left
panel). Compare looks with each other. The overlay's own ms is the number that matters; on the owner's RTX 3090 the
copy is a few ms at most, so expect the overlay to be a larger share there but smaller in ms (the pixel read is the
graphics card's; the search is NumPy on the processor).

**The Python each side-panel redraw runs** (crane, 2560, measured under Python's profiler – which slows it about 2 x –
mean of 2 rounds; "of it the look" = `look481.py`'s own functions):

| Look | 0 open | 1 open | 3 open | of it the look |
| --- | --- | --- | --- | --- |
| Today | 4.1 ms | 4.6 ms | 6.0 ms | 0.2 ms (the patched calls passing through) |
| Fallback (no overlay) | 4.5 ms | 5.2 ms | 6.1 ms | 1.0 ms |
| New look (overlay) | 6.8–6.9 ms | 7.9–8.0 ms | 8.6–9.1 ms | 2.1–2.3 ms |
| New look + a lesson pointing, one read / two reads | – | 9.9 / 10.7 ms | – | 2.2 / 2.3 ms |

So the new rows themselves cost ~0.5 ms more Python than today's; the rest is the overlay. (The first timing runs of this
study showed 10 ms more: the prototype worked out 0477's colour shades again for every arrow on every draw – the build
works them out once per colour change.) The whole-window redraws differ by less than their own spread (±10 ms).

**Scroll length of the side panel** (from step 1's title to the end, 2560 × 1440; the panel shows 1,258 px):

| Open in step 4 | Today | New |
| --- | --- | --- |
| nothing (all 8 steps closed) | 400 | 390 |
| step 4 only | 774 | 654 |
| Cylinders with its set-up fold | 1,293 | 1,471 |
| Joints | 1,240 | 1,163 |
| 3: Joints, Cylinders, Poses | 2,140 | 2,395 |
| every function | 5,759 | 5,959 |

One function open is about one screen at 2560 × 1440 (1.6 at 1920 × 1080); three open 1.9 screens (2.7). So one open
at a time stays ★ on, with a setting.

**Fallback (no overlay):** looks right on every step and on the left (pictures `fallback`, `fallback_closed`); it
costs no overlay time.

### Open points

- **Speed on a real graphics card is not measured here** – the owner's PC check after the build (a timing line).
- The overlay ran in the **side windows** too (Set-up window, output windows, Settings): the build skips them
  (`panels.side_window`).
- `wm.redraw_timer(type="DRAW_SWAP")` without tagging the region first did **not** redraw the side panel in 5.2.3
  (the handler ran once in 20 redraws, 3 ms "per redraw"): 0244's ~1 ms panel redraws were probably mostly redraws that
  drew nothing. Tag the region before each (`region.tag_redraw()`), as `shots481.py` now does. For CLAUDE.md section 8.
- Icons from `bpy.utils.previews` loaded from files show a spinner until Blender's job has read them; made in memory
  they need the colour **premultiplied** by alpha (else a filled square). For CLAUDE.md section 8.
- Scroll lengths read after many picture steps came out stale (1,611 px for "all closed" – old panel records); the
  table above is from a clean run (`P481_SHOTS=0 P481_SCROLL=1`).
- The section-tab title's state text touches the right edge; step 5's title is cut in the fallback (above).
- Lesson section look "4" sits where the green edge is (above).
- Arrow colour: not asked – 0477 decides it (the page says so in one line).

### Build tasks (after the owner's picks)

**0481a – The side-panel look, both panels** (Opus · High). **After 0477a** (needs `core/colours.py`'s shades and
`app_colour.py`'s `EXTRA_FIELDS`); may run beside 0476's A and B, **not** beside 0476's C (Zoom buttons in `ui.py` /
`ui_*.py`) or any task in `panels.py`, `ui.py`, `ui_left.py`, `ui_top.py`, `highlight.py`, `prefs.py`, `ui_settings.py`,
the lessons or the guide pictures.
- **Files:** new `blender/side_look.py` (from `tasks/0481/look481.py`: icons made in memory, the one-pass marker search,
  the two region handlers, the shared read with the lesson), `core/side_look.py` (the marker table + the search, no
  Blender, tested); `panels.py` (`draw_title`, the function frame, one open at a time in `set_open`), `ui.py` (`fold`:
  the app's own fold row, open state kept like `panels.OPEN`), `ui_left.py` (the left panel's picked look),
  `ui_top.py` (Make's arrow), `highlight.py` (`_draw_side` hands its read to `side_look` – or the other way round;
  section look "4" moved), `prefs.py` + `ui_settings.py` (Settings > Side panel: "One function open at a time"),
  `app_colour.py` (its `EXTRA_FIELDS` filled); `core/functions.py` (the setting), `tests/test_highlight.py` (the fold
  test's two lines), new `tests/test_side_look.py`, a real-app test `tools/ui_test_side_look.py` (markers found and
  painted over – no marker colour left in the panel; one open at a time; the theme field set and put back; a fold's
  state kept; a lesson pointing at a folded step lights it), `tools/ci_real_app.py` (its group).
- **Real-app tests that click fixed spots in the side panel – re-measure** (rows move ~2 px, functions ~10 px right;
  found by their fixed offsets, check each): `ui_test_app.py`, `ui_test_decals.py`, `ui_test_faces.py`,
  `ui_test_flex.py`, `ui_test_highlight.py`, `ui_test_joint_fold.py`, `ui_test_keys.py`, `ui_test_lead_motions.py`,
  `ui_test_left.py`, `ui_test_lesson.py`, `ui_test_measure.py`, `ui_test_paths.py`, `ui_test_quiet.py`,
  `ui_test_rule_sets.py`, `ui_test_setup.py`, `ui_test_spool.py`, `ui_test_usage.py`, `ui_test_welds.py`. Tests that
  find a row by its text are not affected.
- **PC check:** a Full line "side panel look" (markers found and painted over on the crane, ms per redraw as a metric)
  – the owner's numbers on the RTX 3090. **Tour:** one stop (the look, one open at a time) in the crane set; the other
  136 stops do not read pixels – only their pictures change look (`tools/tour_versions.py --record` for the changed
  set).
- **Tooltips:** the fold row's toggle ("Opens or closes this part …"), the setting "One function open at a time",
  every changed title button keeps its tooltip.
- **Function list + guide anchor:** the setting's entry; the guide's side-panel chapter (the look in words).

**0481b – Guide pictures in the new look** (Sonnet · Low; after 0481a, docs only – a docs run). Retake the 91
side-panel pictures of `docs/USER-GUIDE.md` with `tools/guide_screens.py` (with `FRESING_WORKSPACE_START="All
functions"`), look at each panel's crop.

**What the owner checks on Windows** (after 0481a, PC check + by eye):
1. At **2560 × 1440, UI scale 100 %**: the step bars, the green line of an open function, the arrows – sharp, no
   coloured dot left on any row (a left-over marker is a small pink, blue or green square at a row's left).
2. **UI scale 125 % and 150 %** (Blender: Edit > Preferences > Interface > Resolution Scale): the green line still on
   the frame's edge, the bars as high as the rows.
3. **A second monitor** with another scaling: drag the window there – the look still lines up.
4. **A lesson** (Learn > Show me on the crane) pointing into a folded step: the step's row lights up.
5. The PC check's "side panel look" line: its ms on the RTX 3090.

**Leftover branch** for the owner to delete after the report is on `main`: `claude/modest-babbage-hxncst` (holds the
prototype). 0244's branch `claude/peaceful-cray-57hntp` is no longer needed either.
