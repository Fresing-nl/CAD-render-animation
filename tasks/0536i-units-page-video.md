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

- [x] the 3D page and video labels in the output units; the page's measure tool with a unit button; data unchanged
- [x] JS twin equal to `units.show` (tested); the page still one offline file
- [x] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [x] TASKS.md: this row done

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

**Chat / date:** Claude Code on the web (worker), 12 Dec 2026.

**What changed:**
- **The page's data carries the choice:** `core/web3d_env.units_block` = the project's Units for outputs in their stored
  form (`Choice.as_units`), written as `ST.units` by the export (`blender/web3d.py`, two lines). Everything else of the
  page and the model is unchanged (tested: a Metric and an Imperial export differ only in that block and in a label's
  card).
- **JS twin of `units.show`:** new `web/fr_units.js` (all 13 kinds, Python's rounding – half to even on the exact
  binary value –, grouping with a no-break space, "−", feet + inches, knot symbol). `tests/test_web3d_units.py` runs it
  under node against `units.show`: 200 values x 6 kinds + decimals / trim / sig / no word / ft+in, for 6 choices
  (Metric, Imperial, comma, Imperial + comma + kt, an own set with ft+in / km / short tons / rad, a mixed set) – all
  strings equal.
- **Measure tool, part cards, slice:** `fr_measure.js` writes lengths with the app's measure rule (below 1 m Sizes,
  from 1 m Distances – `core/measure.mine`) and angles in the Angle unit once the page has units; a page without the
  block keeps its old mm texts. The Measure panel has a **unit button** (As exported / Metric / Imperial; an export
  that already is Metric or Imperial shows two buttons), kept for the visit only (no storage). The slice's Move field
  is in the Sizes unit (ft+in → in).
- **Labels' live numbers** ({load}, {radius}, {hook}, {top}, {bottom}, {layback}, {depth}, {laid}, {hanging},
  {angle}, {speed}) in videos, stills and the page's Film (all through `callouts.label_text`): imperial output
  converts and replaces the unit typed after the field ("Load {load} t" → "Load 27 558 lb"; a cable's {speed} in
  ft/min, not mph); metric keeps the typed unit, only the decimal sign and grouping follow. No choice = exactly as
  before (`core/callouts.fill(..., choice=None)`).
- **Motion sliders' end labels** on the page ("0 mm" … "1000 mm") in the output units (`lead_motions.unit_text`
  takes an optional `choice`; `web3d_lead.py` passes it).
- **Export window:** a line "Units for outputs: Imperial" / "As my units (Metric)" with a button to Settings > Units.
- New PC-check line **web3d.units** (Full; the function entry `web.tools` names it); guide: 3D page Measure (Units,
  part card, slice's Move), Labels ("Labels follow Units for outputs").

**Tested and measured** (4-core web machine, test mill + the made-up tools model of `test_web_tools.py`):
- `tests/test_web3d_units.py` (13 tests: the twin, the tables, Metric / Imperial on the page keep the export's sign,
  fr_measure with and without units, the page's block, the label fields, the unit button in headless Chromium:
  "Between the planes 1.969 in" ⇄ "50.0 mm" ⇄ back) and `tests/test_web3d_units_app.py` (Blender as a module: the test
  mill exported in Metric and Imperial – settings block, same .glb apart from the label card "Load 27 558 lb\nRadius
  6,6 ft", the export window's line). PC-check line web3d.units: OK in 4.0 s (bpy module).
- Ran locally: test_functions, test_user_guide, test_web_player, test_label_fields, test_lifting_path_app,
  test_units_inventory, test_lead_motions*, test_web_tools, test_measure, test_paths_sea, test_web3d_env, test_site,
  test_pccheck_split, test_pccheck_web_pages, test_functions_split, test_tour_versions: all green.

**Version:** 0.2.509 (released 13 Dec 2026, https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.509).

**GitHub runs:** 4 pushes with code. `[full run]` 1 red: my PC-check line had `since="0.2.495"`, newer than the
branch's 0.2.494 (`test_every_line_is_complete`), plus `test_drum_side_0409_independent` speed 1.501 s vs 1.5 s (not
touched). `[full run]` 2 green (86 min; GitHub short of runners). After the claim, the merge of `main` ran **full**
(not catch-up: `main` had brought shared files) – green after three "re-run failed jobs" of
`test_lifting_path_app::test_drag_is_no_slower_with_the_plan` (0.445–0.470 ms vs a 0.45 ms limit; on the web machine
0.34 ms on this branch, 0.37 ms on `main` – the known flaky piece, worth its own fix task). Then a task-list-only
merge of `main` and the fast-forward (docs run + release; "Offer the release" re-run once: GitHub's latest address
still said 0.2.508 for a moment).

**Open points / follow-up tasks:**
- `test_lifting_path_app::test_drag_is_no_slower_with_the_plan` is red on GitHub in most runs today (5 % limit at the
  edge of a slow runner): a small fix task for the Lifting lane (lead).
- `tests/test_pccheck.py::test_peak_memory_is_read` fails when run alone on `main` too (circular import
  `pccheck.stress` ↔ `pccheck.heavy`); passes inside the full file order on GitHub.
- Not changed on purpose: the export window's own screen texts ("about N mm per pixel" – 0536h's), the render
  pacing's °C (temperature is not one of the 13 kinds), plan sheets / drawings / DXF (0536k).
- Label fields with no kind ({use} %, {worst}, the cable's {weight} kg/m) stay as typed.
- A label whose unit word was typed differently from the field's own (e.g. "{layback} ft") is not converted in metric.

**Owner's check:**
1. Open a project, **Fresing menu > Settings > Units**, at "This project: Units for outputs" pick **Imperial**.
2. **Make > Web 3D model**: under "View names" the line reads **Units for outputs: Imperial**. Click **Export…**, then
   **Open page**.
3. On the page click the **ruler** (Measure) and two faces: the number is in **in** (below 1 m) or **ft**. Under
   "X / Y / Z parts as arrows" click **Metric**: the same measurement in mm / m; **Imperial** brings it back.
4. With a crane plan's lift data box label (or a sea cable's label) in a video: render a still – the label reads
   pounds and feet. Set Units for outputs back to **As my units** afterwards.
