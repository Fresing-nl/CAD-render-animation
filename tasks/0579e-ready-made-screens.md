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

**Chat / date:** Claude Code on the web, 13 Dec 2026 (branch `claude/task-0579e-cad-render-q9v3t4`; the session's own
branch name instead of `task/0579e-…`).

**Findings (Do 1).** A ready-made screen is **one app-made part** (`fr_kind` "part", tag `fr_screen_model`, uid
`fr-screen/<n>`) in its own collection "Ready-made screens", **not a child of the part it sits on**: a child of a CAD
part lives inside the model tree a model update rebuilds, and its place would have to be carried; a free part keeps its
world place (kept as its CAD and rest basis, so poses and Build put it back) and a model update, Save → Open and the
sorting leave it alone (`logic.APP_MADE_TAGS`). Its body, bezel, stand and the picture face are **one mesh** made by
`core/screen_models.py` (triangles grouped by face with `fr_face_starts`, like an imported part); its pictures are
**ordinary screen items** on that part's face(s) – so everything of 0579b (video, glass, standby, brightness, keys, the
Screens window, View) works on them unchanged. "Only this copy" does not apply: it is one part, never copied by a CAD
instance. Open point: it does not follow a moving part or vessel motion (an arm with a joint is "later" in the brief).

**What changed:**
- `core/screen_models.py` (new, no Blender): the five monitor styles (desktop on its foot with a tilt, HMI touch panel
  with a sturdy frame, wall TV on a pedestal, pendant / tablet with grip, yellow collar, red mushroom emergency stop and
  three keys – lying back on a wedge on a surface –, status display on a small foot), each from 0579a's `Monitor`
  (bezel / chin / depth keep their millimetres at every size); flat on a face (back at y = 0) or on its stand (feet at
  z = 0); turns in 90° steps (portrait, picture upright); the **control desk** (a sloped console with a 15.6″ HMI in
  its top and 2–3 monitors on a shelf); the **video wall** (1 – 6 × 1 – 6 wall TVs with 3.5 mm seams, a frame and a
  back box; one picture over the wall with the seams drawn over it ★, or one per TV; flat or on two feet). `Choices`
  + `key()` (with `MAKER_VERSION`), `title()` ("Desktop monitor 24″ · 610 mm"), `read_size()` ("24", "15,6", "610 mm",
  "2 ft", "24″ · 610 mm").
- `blender/screen_models.py` (new): the choices on `Object.fresing_screen_model` (**a property group of its own** on
  the made part, not fields appended to `FRScreen` as the brief guessed – the choices belong to the part, which can
  carry 1 – 37 screen items; `FRScreen` is unchanged), the mesh written with `foreach_set`, the looks from the app's own
  library (group "Screens": RAL 7021 matt plastic; stand black anodised, glass black gloss, e-stop RAL 3020, collar
  RAL 1023, keys black rubber, desk RAL 7035), rebuilt in place on every choice (items kept by key, so videos stay) and
  at open when the mesh was made for other choices or an older maker; the object's name follows the size unless the
  user renamed it; `placement()` (an upward face = on its stand facing the viewer; any other face = its back on it);
  `set_up_test` / `check_test` for the tour and the PC check.
- `blender/ops_screen_models.py` (new): **Add ready-made screen ▸** (Monitor ▸ five styles, Control desk…, Video
  wall…) – click where it goes (any part, a wall of the surroundings, the floor; Esc cancels); in the Screens list a
  ready-made screen shows its kind, **Size** (typed) + the usual sizes as buttons, **Shape**, monitors / columns,
  rows, One picture over the wall, how it stands, **Turn 90°**, **Put elsewhere…**, bin.
- `blender/screens.py`: registers screen_models; a ready-made screen's item changed (shape, turn) rebuilds the model;
  removing its screen removes the whole ready-made; `check_test_model` counts only screens on model faces.
- `ui_screens.py` one menu line + the ready-made rows; `logic.APP_MADE_TAGS` + `fr_screen_model`.
- Saved fields recorded in `tests/data/compat/fields.json` (FRScreenModel.* choice, size derived, the add state
  derived / name, the keys); function entry `scene.screens_ready`; guide "Ready-made screens" (`#screens-ready`) in
  `docs/guide/100-scene/140-props.md` + picture `docs/img/screens_ready.jpg`; search words + 2 guide questions;
  PC-check line `scene.screens_ready`; tour stop `screen_ready` in the "operator" set (the screens set; changed=);
  `tests/data/functions_dump.json` rewritten (`tests/test_functions_split.py --write`).

**Tested and measured** (4-core web machine, bpy module):
- `tests/test_screen_models_core.py` (25): every shape closed and outward, the picture face flat, facing its normal and
  exactly w × h; the frame keeps its mm (7″ / 21″ HMI, 55″ TV, 24″ desktop); turns; desk / wall counts; limits; the key
  names every choice; names and typed sizes.
- `tests/test_screen_models.py` (8): every kind made with its screens; resize in place keeps the video, the place and
  the user's name; turn / frame shape / one picture ↔ per screen keep the first screen's key; Save → Open keeps all and
  makes a stale mesh again; a model update (decals_a → _b) leaves it as it was; a click puts one (stand / flat) and moves
  it; removing its screen removes only it.
- **20,000-part file** (copies of a box): add 0.23 s (the very first add of a session 2.2–3.0 s: 0579b's standby
  picture reads its font once – 1.8 s in `decals.glyphs`), resize 0.14–0.21 s, the scene update after the add 1.7–2.5 s
  (Blender's own: a new object changes the relations – CLAUDE.md's 1.7 s at 25k); no other object changed.
- PC-check line `scene.screens_ready` (bpy, CPU): OK – "frame 26 – HMI touch panel 15.6″: video frame 26; Video wall
  2×2: video frame 26"; add both 0.26–0.37 s, resize 5–9 ms, a 480 px render 2.1–2.4 s.
- Tour: `test_tour.py -k "screen or operator"` 5 passed; `test_tour_clash.py -k operator` passed (0 clashes);
  `test_screens.py` 13 passed; compat / functions / client view / form window / registration tests passed; tooltip check
  clean; precheck OK.

**Pictures** (Cycles, CPU, 64 samples, 2560 × 1440, the test video at frame 26; `tools/screen_models_pictures.py`;
each with a 100 % crop `*_crop.jpg`): `tasks/0579e/img/lineup.jpg` (status display, pendant, HMI, desktop, wall TV),
`sizes.jpg` (HMI 7″ and 21″, wall TV 55″, flat), `desk.jpg` (control desk, 3 monitors + HMI), `wall.jpg` (3 × 3 of 55″,
one video). Looked at at 100 %: the pictures are sharp, the seams of the wall are thin dark lines over the one video,
the frames keep their millimetres. **What still looks fake:** the plastics are plain (no logo, no vents, no buttons on
the frames, no cables or plugs), the desk is a plain light grey block with sharp edges, the wall TVs' back box shows as
a light strip under the wall from a low view, the stands are simple shapes – the dressed models of 0579h are for that.

**Runs:** 3 GitHub runs. `[full run]` 1 red: the new PC-check line's `since=` was ahead of the branch's version, and
the tour / PC-check split dumps needed `--write` (both mine), plus two timing pieces outside this change.
`[full run]` 2: only those two timing pieces red (`test_lifting_path_app::test_drag_is_no_slower_with_the_plan`
0.458 vs 0.449 s – passes on the web machine; real app `liftdrawing` "76 passes" – 13/13 on the web machine, its drag
step there 390 ms, under the 0.3 s stand-still rule's limit only on a slow runner): re-run of the failed jobs green.
Version claim 0.2.520 from the queue; the merge of `main` + version ran as a full run (green, 9.2 min); fast-forward →
reuse run published 0.2.520 (release, Windows update check, offered to the apps: green).
Release: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.520
No subagents were used. `tests/test_guide_search.py`: the search-word list's sanity bound raised 80 → 100 (this task
added the 81st row).

**Open points / follow-up tasks:**
- A ready-made screen stands still: it does not ride on a moving part or the vessel (an arm with a joint – later).
- 0579h (pack): see its TASKS.md row – what a dressed model must bring.
- The first add of a session costs ~2 s for the standby picture's font (0579b's `standby_image`); worth caching the
  glyphs across files in a Screens-lane follow-up.

**Owner's check** (on your PC, after the update):
1. Open the test tour project, chapter Machining, stop **Ready-made HMI and video wall**, press **Go**. You should see,
   behind the mill, a dark grey 15.6″ panel and a wall of 4 TVs with thin black seams, both playing the machine display.
2. Fresing > 5 Scene & Render > Screens: press **Add ready-made screen ▸ > Monitor ▸ > Desktop monitor (24″)…**, click the
   floor in front of the mill. A 24″ monitor on its foot appears, facing you.
3. In the Screens list click it, type **32** in **Size** and press Enter: it grows in place and is called
   "Desktop monitor 32″ · 813 mm". Press **Turn 90°**: it faces the next way round.
4. **Add ready-made screen ▸ > Video wall…** and click a wall of the hall (or the floor): a 3 × 3 wall of 55″ TVs. Pick
   a video for it as for any screen; untick **One video over the whole wall** – each TV gets its own picture.
5. Render a picture (F12) with the GPU: the screens show the video, the frames look like dark plastic.
