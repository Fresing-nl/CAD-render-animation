# 0579e – Screens S5: ready-made screens (one monitor you size, five styles; then a control desk, then a video wall)

**Who:** worker · **Status:** open – can start (0579b0–b4 merged, 0.2.515) · **Branch:** `task/0579e-ready-made-screens`
**Started by:** lead, 13 Dec 2026 (study 0579's S5, picks 8 and 9) · **Model:** Opus · effort Medium
**Area:** new `core/screen_models.py` (the shapes by code), new `blender/screen_models.py` (objects, placing, rebuild),
new `blender/ops_screen_models.py` (the Add operators); fields **appended** to `FRScreen` in `blender/screens.py`
(kind, diagonal, aspect, style – `tests/data/compat/fields.json` recorded); **one line** in `ui_screens.py` (the Add
menu / button) – the side panel and the Screens window share it; guide `docs/guide/100-scene/140-props.md#screens`
("Ready-made screens"); PC-check line, function entries, a tour stop on the screens set; tests.

## Goal

Next to "Add screen…" on a CAD face, the user can add a **ready-made screen** that the app makes by code: first the
single monitor whose size he types (7″ HMI to 55″ wall TV) in five styles, then a control desk with 2–3 screens, then a
video wall. Each one plays a video, a picture or standby exactly like a screen on a face (same item, glass, brightness,
Screens window).

## The owner's picks and words

Pick 8 ★ "the single monitor you size in five styles first; then the control desk; then the video wall". Pick 9 ★ "made
by the app's code from its size (pack models dress them later – 0579h)". His addition (8 Dec 11:41): "also have a single
monitor asset, that you can change the size of". His box (8 Dec 11:4x): all four matter – HMI touch panel, control desk
with two or three monitors, wall TV / video wall, handheld pendant / tablet. **Not first priority, but done well.**

## Background (facts on `main`, 0.2.517)

- `core/screens.py` (0579a) already has the sizes: `KINDS` = HMI, DESKTOP, TV, PENDANT, STATUS with `KIND_TITLES`,
  `SIZES`, `DEFAULT_ASPECT`, `ASPECTS`, `default_size(kind)`, `size_text(d)` ("24″ · 610 mm" through `core/units`), and
  `Monitor` (diagonal, aspect, kind → `active`, `bezel`, `chin`, `depth`, `outer`; bezel rules per style that keep their
  millimetres – the study's §5). Build on it; do not make a second table.
- The study's §5 "Ready-made screens" (`tasks/0579-study-video-on-screens.md`) and its prototype
  `tasks/0579/proto_panel.py` (the invented control desk, `img/lineup_cycles.png`): read them first.
- `blender/screens.py` (0579b): the screen item `FRScreen` (per part / per copy), `add(part, face, …)`, `rebuild`,
  `build_material`, `standby_image`, glass by kind (pick 4: `core.Glass`), brightness from the light look; the Screens
  window (0579b2, `ui_screens_window.py`) lists every screen.
- Placing "on a surface under the mouse" as props do: `blender/props_place.py` (0362) / the props picker's put-on-floor.
- Saved data small (CLAUDE.md 6): the screen's shape is **made again** from its stored choices (kind, diagonal, aspect,
  desk / wall layout) – never the mesh in the project as the truth; new fields appended, enum items with explicit numbers.
- Invented designs only – no maker's monitor, HMI or pendant copied (an emergency-stop knob on the pendant is fine as
  an invented shape).

## Do

1. **Findings first (short, in the report):** how a ready-made screen is one object tree (body, bezel, stand / arm, the
   lit quad as a child) that the existing screen item drives; where it hangs in the part / copy world (its own app-made
   part like 0362's props, or a child of the part it sits on) – pick one, say why, and check it survives Save → Open, a
   model update and "Only this copy".
2. **The single monitor, five styles** (desktop, HMI touch panel, wall TV, pendant / tablet, small status display):
   diagonal in inches or mm (typed in the user's Sizes unit; the inch stays in its name everywhere), aspect (16:9, 16:10,
   4:3, 21:9 from `ASPECTS`), style-correct bezel / chin / depth / stand from `Monitor`; changing the size **rebuilds**
   it in place (a 7″ and a 55″ both look right – a picture of each).
3. **Placing:** on a face (the body's back on the face – an HMI in a cabinet door), on a surface under the mouse (its
   stand on the floor / desk), on a wall; turn in 90° steps (reuse `fresing.screen_turn`).
4. **Then the control desk** with 2 or 3 monitors (a sloped console face with an HMI + monitors on stands – the study's
   desk), and **the video wall** (n × m of the TV with thin seams; one video over the whole wall or one per screen –
   ask nothing: the whole wall ★, per screen as a choice, say what EEVEE's one-frame-per-Image limit means for it).
5. **Looks:** matt black / dark grey plastics from the app's own looks (no pack needed – the app runs without it), the
   glass by kind (pick 4), the standby picture (0579b). Pictures at 2560 px + 100 % crops in the report: the five styles
   side by side, the desk, a 3 × 3 wall, each in Cycles; the 7″ / 21″ / 55″ size row.
6. **Visible:** "Add ready-made screen ▸" (menu: Monitor…, Control desk…, Video wall…) with tooltips; the Screens window
   shows the kind and "24″ · 610 mm"; guide section "Ready-made screens" + pictures; function entries (`since=` new);
   PC-check line `scene.screens_ready` (add a 15.6″ HMI and a 2 × 2 wall, both play frame 25 of the test video – the
   way 0579b4's `scene.screens` line checks it); a tour stop on the screens set.
7. **Big models:** adding / resizing touches only the screen's own objects – time it on a 20k-part model (report).

## Done when

- [ ] the single monitor in five styles, sized by typing, rebuilt in place; placed on a face, a surface or a wall
- [ ] the control desk (2–3 screens) and the video wall (n × m), each playing like any screen
- [ ] stored as choices (fields appended, `fields.json`), rebuilt at open / model update; Only this copy works
- [ ] pictures checked by you at 100 % (say what still looks fake); tooltip check; guide; function entries, PC-check
      line, tour stop with `since=`
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [ ] TASKS.md: this row done; 0579h's row: note what a pack model must bring (the 9-slice rule from the study)

## Not in this task

Dressed screens from the assets pack (0579h), the corners of a screen on a face (0579c – runs beside you), the Screen
step (0579d), an arm with a joint (later).

**Running beside it (lead 13 Dec 13:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files; whoever merges second merges `main` first):**
- **0537d** "How do I …" chapter (one new chapter file at the start of `docs/guide/`, the guide's search test data).
- **0621f** workshop looks in the tab (new `blender/ui_maker_looks.py`, one call per place in 0620's tab files, the
  workshop's tour set, `pccheck/lines/scene.py`, `core/functions/`, `docs/guide/100-scene/05*`, `docs/SEARCH-WORDS.md`,
  `tests/data/compat/fields.json`).
- **0510** ambientCG in the picker – restarted 13 Dec from its 10 Dec branch (`core/ambientcg.py`,
  `blender/lib_ambientcg.py`, `tests/test_ambientcg.py`, `tests/test_polyhaven.py`, `docs/COMPANY-USE.md`, the licence
  notices, `pccheck/lines/`, `core/functions/`, the guide's asset-library section).
- **0536j** units in lessons, guide and tooltips (`blender/lessons/*.py` texts, `docs/guide/020-start-here.md#units`,
  one-word tooltip edits in many files – single lines).
- **0535** learning set "Lay vessel" (new `blender/lessons/lay.py`, new `blender/tour_sets/lay.py`, `lessons/__init__.py`
  one import, `tools/make_test_lay.py` + `tests/data/test_lay*.step` + the copy in `fresing_render/data/`, guide
  `docs/guide/030-learn.md`).
- **0579c** screen corners (new `blender/ops_screen_shape.py`, one line in the screens' shared row) and **0579e**
  ready-made screens (new `core/screen_models.py`, `blender/screen_models.py`, `blender/ops_screen_models.py`, fields
  appended to `FRScreen` in `blender/screens.py`, one line in the shared row / the Add menu): **0579c and 0579e run side
  by side** – only 0579e edits `blender/screens.py`; each adds its own one line in `ui_screens.py`; both add a paragraph
  to `docs/guide/100-scene/140-props.md#screens` (0579c under "Shape", 0579e under "Ready-made screens").

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
