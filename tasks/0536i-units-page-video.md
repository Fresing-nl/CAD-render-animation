# 0536i – Units 5a (U5): the 3D page and video labels in the project's output units

**Who:** worker · **Status:** open – can start (0536b 0.2.480: `units_choice.output_choice(scene)` is ready) ·
**Branch:** `task/0536i-units-page-video`
**Started by:** lead, 12 Dec 2026 17:2x (study 0536, picked 5 Dec 23:03; U5 split by the lead: the plan sheet family is
**0536k**) · **Model:** Opus · effort Medium
**Area:** `web/fr_measure.js`, `web/fr_page.js`, `web/fr_tools.js`, `web/fr_player.js` (a JavaScript twin of
`units.show` – new `web/fr_units.js` if the page's build takes a new file, else inside `fr_page.js`), `core/web3d.py`
(the page's data gets the output units), `blender/web3d.py` (**0579b3 runs there** – your lines are few; whoever merges
second merges `main`), `blender/ui_web3d.py` (the export window's "Units for outputs" line), the video labels / captions
(`video.py`, `render_pace.py`, `core/render_pace.py`, the label / caption makers – find them with the inventory),
tests (pytest twin tests + the page's own JS test pattern), guide (3D page + Make a video).
**Not:** the plan sheet, drawings, DXF, PDF (**0536k**); the app's own screen texts outside the areas above (done by
0536e–h); `props.py` (0536d); files programs read – the page's numeric data, glTF, JSON stay SI with a point
(`units.machine`).

## Goal

What the project hands to other people speaks the project's **"Units for outputs"** (0536b: "As my units" or a saved
set of units; 0536c: the organisation's standard as default): the 3D page's labels, its measure tool (with a **unit
button** to switch on the page itself), Film captions, size lines; and the labels / captions burnt into videos and
stills. A customer in the US gets feet and kip; the numbers inside the files stay SI.

## The owner's picks (5 Dec 2026 – the table at the top of `tasks/0536-study-units.md`)

Pick 2 ★ yours on this PC for the screen + **"Units for outputs" per project (plan sheet, 3D page, video labels)**.
Note "decimal sign": the organisation's choice is the default for project outputs; files programs read keep the point
(G-code, DXF, JSON, STEP, glTF, **the 3D page's data**).

## Background

- The study's report §1 ("web 3D page (`fr_measure.js`, `fr_page.js`): 34 places – the page's measure tool is mm
  only"), §6 U5 row, LATER list (dual display "13.5 mm [0.531 in]" – not now).
- 0536b's report open point: "`units_choice.output_choice(scene)` is ready, nothing reads it yet".
- Inventory 12 Dec: "web 3D page" 35 places (`fr_tools.js` 10, `fr_player.js` 8, `fr_page.js` 6, `core/web3d.py` 4,
  `ui_web3d.py` 3, `fr_measure.js` 3); "render, video, labels" 47 (`render_pace.py` 10, `core/render_pace.py` 9, the
  rest in `props.py` – 0536d's – and tour sets – metric).
- 0516 (0.2.400): the page as one file for the customer; 0572e: stop chips on the page. 0513 / 0514: Film captions,
  labels before.

## Do

1. **The page's data** carries the output choice (kinds, units, decimals, decimal sign, knot symbol – the stored form
   0536b uses); the page's numeric data unchanged (a test: the same data with Metric and Imperial except that block).
2. **JS twin** of `units.show` for the kinds the page shows (length Sizes / Distances, mass, angle, speed, sea speed);
   a **pytest that runs the twin** (the pattern of `core/web3d_lead.motion_values`, 0572e's Python twin of the page's `motionValues`, or a headless page run as `tests/test_web3d_read_page.py` does) against
   `units.show` for 200 values × Metric / Imperial / comma – equal strings.
3. **Measure tool on the page:** shows the output units; a small **unit button** (Metric · Imperial · as exported) for
   the viewer, kept per page view (no storage needed; `localStorage` only in try / catch if you keep it).
4. **Labels, size lines, Film captions** on the page and **labels / captions in videos and stills** through the output
   units (Python side `units.show(..., choice=output_choice(scene))`).
5. The export window shows one line "Units for outputs: <label>" with a link to the project's choice (0536b's place).
6. Tests; the page opens offline as before (0516's check); a real-app test exporting one page in Imperial and reading
   its labels; guide lines (3D page: the unit button; Make a video: labels follow "Units for outputs").

## Done when

- [ ] the 3D page and video labels in the output units; the page's measure tool with a unit button; data unchanged
- [ ] JS twin equal to `units.show` (tested); the page still one offline file
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [ ] TASKS.md: this row done

**Running beside it (lead 12 Dec 17:2x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files):**
- **0621b–e** workshop looks (`maker_looks*.py`, `floor_looks.py`, `core/workshop_looks.py`, `core/workshop_doors.py`,
  `core/floor_wear.py`, `tools/colour_inventory.py`, `fields.json`) – 0621f after them.
- **0579b1–b3** Screens (`ops_screens.py`, `ui_screens.py`, `logic.py`, `fade.py`, `reimport.py`, `remove.py`,
  `section.py`, `core/places.py`, `item_window.py`, `ops_screens_window.py`, `ui_screens_window.py`, **`ui_topbar.py`
  one menu line**, `__init__.py`, `ops_screen_video.py`, `travel_check.py`, **`web3d.py`**, `core/travel_check.py`,
  `tests/test_client_view_frozen.py`, `fields.json`, `core/functions/scene.py`) – 0579b4 after them.
- **0604f** slings made visible (`pccheck/lines/lifting.py`, `core/functions/lifting.py`, `props_scale.py`,
  `tour_sets/lifting_wrap.py`, guide).
- **0622d** doors that open (`maker_doors.py`, `ui_maker_workshop.py`, `pccheck/heavy.py`, `pccheck/lines/scene.py`,
  `core/functions/scene.py`, guide).
- **0659a / 0659b / 0659c** the test box (`pccheck/runner.py`, `selftest.py`, `pccheck/core.py`, new `nights.py`,
  `pccheck/stress.py`, new `stress_ship.py`).
- **The same wave (briefed together, 12 Dec 17:2x):** 0549b (Look: Light · Dark · Follow Windows), 0572d (Lead motions
  drop-down), 0612 (multi-crane plan sheets), 0608 (round faces keep their own radius), 0536c (company / department unit
  presets), 0536d (shown fields), 0536e (lifting texts), 0536f (cables / sea / weather texts), 0536i (3D page + video
  in output units); 0536k (plan sheet / drawings / DXF in output units) waits for 0536e and 0612.
- **Shared one-line entries** (the guide, `docs/SEARCH-WORDS.md`, `tests/data/functions_dump.json`,
  `tests/data/guide_questions.json`, `tests/data/tour_versions.json`, `tests/data/compat/fields.json`, the Client view's
  frozen lists, a PC-check `lines/*.py` file, a `core/functions/*.py` entry, a menu line): add yours; **whoever merges
  second merges `main` and keeps both.**

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
