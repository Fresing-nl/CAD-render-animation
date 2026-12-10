# 0579b – briefs (DRAFT – lead review)

**Draft – lead review.** Written by the prep of 0579b (10 Dec 2026) from `tasks/0579b_prep/DESIGN.md`. The lead turns
these into the real task files (`tasks/0579b0-…md` … or one 0579b with pieces – the lead's choice), fixes the numbers
and gives the start sentences. The owner's five questions are at the end of DESIGN.md; the drafts use the ★ defaults.

**Order** (0585 rules): **P0** first and alone → **P1 ∥ P2 ∥ P3** (one layer, three start sentences together) → **P4**.
Each piece takes from the prep branch `prep/0579b-screens-s2` what it names (`git show prep/0579b-screens-s2:<file>`);
never merge that branch.

---

## 0579b0 – Screens S2 P0: the screen API (carrier, material, a screen on a face, decals' helpers shared)

**Who:** worker · **Status:** open · **Branch:** `task/0579b0-screens-api`
**Model:** Opus · effort High · **Area:** new `blender/screens.py`, `core/screens.py`, `core/view_nav.py` (additive at
the end), `blender/decals.py` (helpers made public, behaviour unchanged), `fresing_render/__init__.py` (registration),
`tests/data/compat/fields.json`, new `tests/test_screens.py`, `tests/test_screens_core.py`.

### Goal
The API every other screen piece calls: a screen on a flat CAD face that plays a video from the start, carried inside
the project and written out when it opens – in code and tests, no buttons yet.

### Background
- DESIGN.md "Interfaces" is the contract: `FRScreen` fields with their enum numbers, the `blender/screens.py` calls, the
  operator ids, the decals helpers 1–6, the material and light, the keys.
- Take from the prep branch: `blender/screens.py` (prototype: carrier, `relink` + `on_load`, `video_info`,
  `frame_pixels`, `lighter_copy`, `make_material`, `face_outline_2d`, `quad_mesh`, `write_keys`), the additions to
  `core/screens.py` (`outline_loops`, `face_outline`, `loop_area`, `light_class`, `holes=`) and `core/view_nav.py`
  (`q_from_matrix`, `in_front`), and `tests/test_screens_prep.py` (rename, keep every check).
- Measured on the prep branch (`tasks/0579b_prep/results/measure.json`): Cycles read-back 6 / 6, reopen + write-out
  27–30 ms, `frame_pixels` 17–48 ms, 100 MB carrier open 0.07 s / write 0.17 s.

### Do
1. `FRScreen` / `FRScreenSettings` in `blender/screens.py` on `Mesh` / `Object` / `Scene` (as decals register theirs),
   enums with the explicit numbers of DESIGN.md; `compat_fields.py --record` + mark the kinds.
2. The decals helpers 1–6 (DESIGN.md) – decals call the new shared ones; `tests/test_decals*.py` unchanged and green.
3. `add` / `rebuild` / `sync` / `remove` / `items_of` / `all_screens` / `find` / `objects_of` / `carry_over` on top;
   `write_keys` from the row (`start`, `start_at`, `speed`, `loop`), LINEAR extrapolation of the offset curve (prove it);
   the RUGGED cover pane; the standby picture `core.standby_art` (decal_art shapes, Blender's font) packed once.
4. Handlers of its own (not `handlers.py`): `load_post` (`relink`), `depsgraph_update_post` (`fr_screen_light` and the
   keys' `(fps, frame_start)` stamp – `id_type_updated("SCENE")`, never `u.id`), `render_init`.
5. Tests (`tests/test_screens.py`, bpy): the prototype's six, plus per part / per copy, a hole kept clear, a round face
   refused, `carry_over` across a model update of `test_decals_a` → `_b`, a project opened by the render queue's
   runner (`queue_runner.py` as a Python module) plays the right frame, a second screen clicked through a first.
   Measure `add` and `sync` on a stress model part: a screen touches only its own objects.

### Done when
- [ ] the calls and fields of DESIGN.md on `main`; decals' tests unchanged and green; `fields.json` marked
- [ ] tests above; GitHub green; merged (no version raised if nothing visible – `--claim --no-version`)
- [ ] report: what changed from DESIGN.md and why; the LINEAR extrapolation finding

### Not in this task
Buttons, panels, the window (P1, P2), the video's beside / lighter copy / travel / page (P3), tour / PC check / guide (P4).

---

## 0579b1 – Screens S2 P1: a screen on a clicked face, the Screens box, model update

**Model:** Opus · effort Medium · **Branch:** `task/0579b1-screen-on-face` · **Needs:** 0579b0 on `main`
**Area:** new `blender/ops_screens.py`, new `blender/ui_screens.py`, `core/places.py` (one line), `blender/reimport.py`
(one call + its rollback flag), `"screen"` in the kind tuples of `logic.py` (l. ~300), `section.py` (l. 118, 604),
`fade.py` (l. 167), `remove.py` (l. 216, 382), `weather_look.py` (l. 536).

### Goal
In 5 Scene & Render > **Screens**: "Add screen…" → click a flat face → a screen playing the picked video (or standby
until one is picked); the list of screens with the picked one's row; Remove, Turn 90°, "Screens…" (P2's window).

### Do
1. `fresing.screen_add`: a modal on `hover.start(point=True, note=…)` ("lies flat" / "round – screens go on flat
   faces"), the click through `hover.pick` (welds and decals looked through), `screens.add(...)`, one undo step
   (`{"REGISTER","UNDO"}`; 0565's rule – it changes the project only at its end). Esc = nothing added.
2. `ui_screens.py`: `FRESING_PT_screens` (draw_header / draw_header_preset "2 screens" / draw – CLAUDE.md "a new
   panel"), a UIList of `screens.all_screens` (`foreach_get` in `filter_items`), the picked screen's row: video (P3's
   buttons by id), shape, fit, glass, brightness, start + start at, loop, speed, Off. `missing()` with no model.
3. `reimport.py`: `screens.carry_over(...)` right after `decals.carry_over` (l. 1583), its notes into `report_notes`,
   the rollback as decals'. Test: `test_decals_a` → `_b` keeps the screen, a removed face → "lost" + a note.
4. The kind tuples (one word each) – each with the test that shows why (a screen not cut as a part, not faded alone,
   not removed as a part, no weather on it, not in the tree).
5. Screenshots of the panel (`tools/ui_screens.py`, `UISHOT_TAB=5`).

### Not in this task
The window (P2), the file's beside / lighter copy (P3), tour / PC check / guide / function entry (P4).

---

## 0579b2 – Screens S2 P2: the Screens window (+ the shared item window, 0580 W0) and View

**Model:** Opus · effort High · **Branch:** `task/0579b2-screens-window` · **Needs:** 0579b0 on `main` (may run beside
P1 and P3) · **Area:** new `blender/item_window.py`, new `blender/ops_screens_window.py`, new
`blender/ui_screens_window.py`, `form_window.py` (`WINDOWS`, one line), `lock.py` (`ALLOWED`, one line).

### Goal
The owner's note: one window that manages every screen – click through them, see and change what each plays (video,
standby, off, glass, brightness, start state), a picture of what the picked screen shows at this frame, and **View**,
which puts the 3D view straight in front of it.

### Background
DESIGN.md "The Screens window" and 0580's "Shared window helper" (`tasks/0580-study-cameras-window.md`, pick 13; its
prototype `tasks/0580/proto_real.py` ran the same base, 12 / 12 checks). Pattern: `fresing.xv_window` (Exploded
views: `form_window.open(confirm=None)` + a `draw_page`). **Return closes a `confirm=None` window** (form_window l.
567–570) – say whether that stays.

### Do
1. `item_window.py` as DESIGN.md (`Page`, `open`, grouped rows with the picked one depressed, the picture of the picked
   item in a timer step after the click has drawn, remade when the frame stands still ~0.3 s, `bpy.utils.previews`
   freed at unregister). Written so 0580's Cameras window (C1) only adds a `Page`.
2. `fresing.screens_window` (Fresing menu + the Screens box's "Screens…"), `fresing.screen_pick` (window state only –
   no undo step, never selects objects, never sets `scene.camera`), `fresing.screen_view` (`view_nav.in_front` on
   `ops_setup.main_view`, `view_nav.free` first, `clip_near`, fill 0.8).
3. The page: groups by part ("Control panel · 2 screens"), the picked screen's rows (as P1's row, drawn by the same
   function if P1 is merged, else its own copy flagged for P4), a line "Steps: come with the Screen step (0579d)".
4. Client view: View works, the rest greyed. Esc closes.
5. Tests: open, pick, View puts the eye on the screen's normal at the computed distance (0.1 mm), the picture's frame
   code = `screens.shows` at 3 frames, a pick costs nothing on the 11k stress model (≤ 20 ms), Client view. A real-app
   test (`tools/ui_test_screens_window.py`, `TESTS` + `MIN_CHECKS`).

### Not in this task
The Screen step / "when" (0579d), camera pages (0580 C1), the side-panel box (P1).

---

## 0579b3 – Screens S2 P3: the video's file – beside the project, lighter copy, codecs, travel check, the 3D page's still

**Model:** Opus · effort Medium · **Branch:** `task/0579b3-screen-video` · **Needs:** 0579b0 on `main` (may run beside
P1, P2) · **Area:** new `blender/ops_screen_video.py`, `blender/travel_check.py`, `core/travel_check.py`,
`blender/web3d.py` (a hook only).

### Do
1. `fresing.screen_video` (Add video… / Use another): file browser for videos and pictures; `video_info` → the refusal
   sentence when it reads 0 frames; ≤ 100 MB carried; above: `fresing.screen_beside` asks "Keep it beside the project"
   (folder `<project> screens/`, relative path; say that every save and backup carries a video kept inside).
2. `fresing.screen_lighter`: shown when wider than 1920 px; `screens.lighter_copy` as a modal job with progress and
   Cancel (a render job: `longjob.py`'s rules, the queue waits); the copy replaces the video (the old carrier removed
   when unused). Measure a 4K minute on the web machine.
3. Save As / Save Copy: the beside folder copied with the project (the app's own Save Copy is `travel_check.save_copy`;
   Blender's Save As – find the hook that keeps relative paths right).
4. Travel check "videos": a screen whose video is beside and missing is named, with what to do.
5. The 3D page: `web3d.py` bakes a screen's movie node from `frame_pixels` at the Film's first frame (a packed PNG
   swapped in for the bake, put back after) – today `_SKIP_PROPS` drops `image_user` and a movie would bake as its
   first frame by accident.
6. Tests: each refusal, beside + missing in the travel check, the lighter copy's frames exact, the page's still has the
   right frame code (decode the .glb's picture).

---

## 0579b4 – Screens S2 P4: integration – tour stop, PC-check line, guide, function entries

**Model:** Sonnet · effort Medium · **Branch:** `task/0579b4-screens-integration` · **Needs:** 0579b1–b3 on `main`
**Area:** `blender/tour.py`, `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` + `docs/img/`,
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, the test
video into `tests/data/` + `fresing_render/data/` (maker moved from `tasks/0579/make_test_video.py` to `tools/`).

### Do
1. Function entries: `scene.screens` (Add screen…, panel `FRESING_PT_screens`), `scene.screens_window` (Screens…,
   `TOPBAR_MT_fresing`), guide anchors, `since=`, family `scene`.
2. Tour stop "screen" in the set **operator** (`test_mill_cabinet.step`: its CONTROL PANEL has a recessed screen face of
   about 340 × 270 mm, ~2 mm deep – `tools/make_test_mill_cabinet.py` `control_panel`): a screen on it playing the test video; check = the frame code at frame 26 = 25. The set's
   `changed=`; `tour_versions.py --record`. `tests/test_tour_clash.py` stays 0 clashes.
3. PC-check line `scene.screens` (Full): a screen plays 10 frames, each frame code read back from a small Cycles render
   (on Windows: the shipped H.264 plays – codecs); `ctx.metric` the decode cost per frame; `ctx.picture`. A Heavy line
   only if P2's measurement says a busy window costs.
4. Guide section "Screens" (pictures from `tools/guide_screens.py`), the window's picture, a search question.
5. `MIN_LINES_FULL`, `MIN_LINES_TOUR`, `MIN_CHECKS["tour"]` raised (the precheck says by how much).
6. Release with a version (the first visible screen) – CHANGELOG in the owner's words.

### Not in this task
The corners (0579c), the Screen step (0579d), ready-made screens (0579e).
