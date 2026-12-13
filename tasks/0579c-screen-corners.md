# 0579c – Screens S3: drag a screen's corners

**Who:** worker · **Status:** open – can start (0579b0–b4 merged, 0.2.515) · **Branch:** `task/0579c-screen-corners`
**Started by:** lead, 13 Dec 2026 (study 0579's S3, pick 6 "fit, then drag") · **Model:** Opus · effort Medium
**Area:** new `blender/ops_screen_shape.py` (the drag modal + its drawing); **one line** in `ui_screens.draw_row` (the
button – the side panel and the Screens window share that row); `core/screens.py` only where `snap` / `drag_corner` /
`rect_in` need a fix (tests first); the guide `docs/guide/100-scene/140-props.md#screens` (a "Shape" paragraph + the
missing side-panel picture `panel_5_screens`); a PC-check line, a function entry, a tour stop on the screens set;
tests.

## Goal

After **Add screen…** fills the largest rectangle of a face (pick 6, done in 0579b), the user can grab the screen's
corners in the 3D view and make it smaller, move it or give it another shape – it always stays on the face and clear of
the face's holes, and one Ctrl+Z puts a whole drag back.

## The owner's pick and words

Pick 6 ★ "click a face → the largest rectangle of the shape, then drag its corners". His addition (8 Dec 11:41): "when
placing a screen on a face a user can change the aspect ratio or drag the corners".

## Background (facts on `main`, 0.2.517)

- `blender/screens.py`: `FRScreen.rect` = x0, y0, x1, y1 in the anchor face's frame (m; `face_frame(item)`),
  `fit_rect`, `refit`, `rebuild(item)` (writes the screen mesh), `face_outline(part_or_mesh, face, fr)`,
  `aspect_of(item)`; `_set_quiet` writes a field without its update.
- `core/screens.py` (0579a): `Rect`, `rect_in(rect, poly, holes)`, `snap(pt, poly, tol)`, `drag_corner(rect, k, to,
  poly, aspect=None, tol=0.0, …)`, `fit_in`, `face_margin`, `FACE_MARGIN` – the corner rules already exist and are
  tested in `tests/test_screens_core.py`; the study's prototype is `tasks/0579/screen_core.py`.
- `blender/ops_screens.py`: `spot_of(context, event)` (the ray to the face under the pointer), `picked()` /
  `set_picked(key)`, the row operators (`fresing.screen_row`, `screen_turn`, `screen_remove`) on the `_OnScreen` base.
- Other drags in the app to copy the pattern from (pointer, Esc / right-click cancel, one undo step, header text):
  0480c's Exploded views drag (`blender/xviews*.py`), 0519's / 0564's view code (`blender/view_nav.py`).
- 0579b's open point: no picture of the side-panel box in the guide (`guide_screens.py` refused every "panels" picture
  in that session – the machine, not the change; shot `panel_5_screens` is written).

## Do

1. **The button:** "Shape" (icon `FULLSCREEN_ENTER` or another icon from Blender's list – check it) on the screen's row
   → the modal starts on that screen; also a double-click on the lit screen in the 3D view if it fits the app's click
   rules (say so if not).
2. **Handles** drawn with `gpu` on the face: four corners, four edge middles, the middle (move). Size in pixels (stays
   the same when zooming), the app's highlight colour (0477a `core/colours`), a hover state.
3. **Dragging:** a corner keeps the screen's shape (the video's aspect, pick 7 "fit"); **Shift = free shape**; an edge
   handle moves that edge; the middle moves the whole rectangle. **Snaps** to the face's edges and corners and to the
   face's middle lines (`core.snap`; the tolerance in pixels, shown by a small mark); **Ctrl = no snap**. **Never off the
   face, never over a hole** (`rect_in` – the handle stops at the border, it does not jump). A minimum size (say which –
   e.g. 20 mm).
4. **While dragging:** the header / status bar shows the size "485 × 303 mm · 22.5″" in the user's units
   (`core/screens.size_text`, `units_fields` / `core/units` – the Learning hub draws Metric) and the keys (Shift free,
   Ctrl no snap, Esc / right-click cancel, Enter / click done).
5. **Done / cancel:** one undo step for the whole drag (`bl_options = {'REGISTER', 'UNDO'}`, the rect written once at the
   end); Esc and right-click put the rect back; **Fit again** (one more button or a key in the modal) = `refit`.
6. **"Only this copy" / all copies:** the drag changes the item the row shows (per part or per copy, as 0579b stores it);
   a model update keeps the dragged rect (0579b's `carry_over` – add a test).
7. **Big models:** the drag touches only that screen's mesh (owner's rule 1 Dec) – measure a drag step on the screens tour
   model and on a 20k-part model with one screen (ms per step in the report).
8. **Visible:** tooltip on every button; guide "Shape" paragraph + the side-panel picture `panel_5_screens` (+ one
   picture of the handles); function entry (`core/functions/scene.py`, `since=` new); PC-check line
   `scene.screens_shape` (drag a corner by the operator's own call, rect still on the face, one undo puts it back);
   a tour stop on the screens set (`order=` free number).

## Done when

- [ ] corners / edges / middle drag, shape kept, Shift free, snaps (Ctrl off), never off the face or over a hole
- [ ] one undo per drag; Esc / right-click cancel; Fit again; a model update keeps the shape
- [ ] tests: the modal driven in the real app (a corner, Shift, a hole on the face, cancel, undo); core rules from the brief
- [ ] guide paragraph + pictures checked; tooltip check; function entry, PC-check line, tour stop with `since=`
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (click by
      click on his PC: Add screen… on a face, Shape, drag a corner, Shift, Ctrl+Z)
- [ ] TASKS.md: this row done

## Not in this task

The Screen step on the time line (0579d), ready-made screens (0579e – runs beside you), Client view Play / Pause (0579f),
the 3D page (0579g).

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
