# 0579b0–b4 – Screens S2: a screen on a face + the Screens window (five pieces)

**Started by:** lead, 11 Dec 2026 (study 0579 picked 8 Dec + the owner's note; 0579a done .431; prep P0579b `tasks/0579b_prep/` – DESIGN, `results/`; prototype on `prep/0579b-screens-s2`) · **Pieces and models:** each piece's header below.

## Lead's review (11 Dec 2026) – read first

**The owner's answers (11 Dec 22:5x, DESIGN.md "Questions for the owner" – all ★):**
1. **The Screens box** lives in **5 Scene & Render > Screens** (next to Props for scale); the window opens from it.
2. **A new screen on a part used several times** goes on every copy; "Only this copy" ticked for one.
3. **An overcast sky counts as day** (screen strength 2.5).
4. **"Show a picture"** (state PICTURE): the user picks one still picture per screen (packed, as a decal's).
5. **Above 100 MB:** "Keep it beside the project" in a folder `<project> screens/` (relative path; Save As / Save Copy
   copies it; the travel check names it when missing).

**Numbers and order:** the draft's P0 … P4 are tasks **0579b0 … 0579b4**:

```
0579b0 (API, alone) ──► 0579b1 screen on a face ∥ 0579b2 the Screens window ∥ 0579b3 the video's file ──► 0579b4 visible
```

- **0579b0 can start now.** b1, b2, b3 get their start sentences together once b0 has merged; b4 after b1–b3.
- 0579b2 makes the shared item window (`blender/item_window.py`, 0580's W0) – the Cameras window's build reuses it later.
- After 0579b: 0579c (corners), 0579d (the Screen step), 0579e (ready-made screens) – briefs later.

**Running beside it (11 Dec 22:4x):** no running task is in `decals.py`, `core/view_nav.py` (b0 appends at the end),
`reimport.py`, `travel_check.py` or `web3d.py`. b1's one-word kind lines in `logic.py`, `section.py`, `fade.py`,
`remove.py`, `weather_look.py` – **0553d** (briefed at the same time) changes `logic.py`'s `Tree.members`; different
lines. 0579b2's `form_window.WINDOWS` / `lock.ALLOWED` lines become class declarations with 0585c.

**For every piece (lead, 11 Dec):**
- **Wave 0 is in** (0585c .451, 0585d3 .452, 0585e .454, 0585d1 .468; 0585d2 queued 11 Dec 22:04): a tour stop goes
  in its own `blender/tour_sets/<set>.py`; a PC-check line in `pccheck/lines/<area>.py`; function entries in
  `core/functions/<family>.py` once 0585d2 has merged (before that in `core/functions.py`); classes by a `CLASSES` tuple
  (`blender/registry.py` finds the module); a new operator declares `fr_client_view` / `fr_form` on its class (0585c)
  instead of a line in `lock.ALLOWED` / `form_window.WINDOWS`. Where the draft below names `tour.py`,
  `pccheck/checks.py`, `core/functions.py`, `__init__.py`'s module chain or `lock.ALLOWED`, read it as these.
- **Re-check every name on `main` at the start:** the prep read 0.2.448 – 0.2.450; .451 – .468 have merged since.
- **The prep branch** is read with `git show origin/<prep branch>:<file>` – take what the draft names; never merge it.
- **CI (11 Dec, task 0653):** GitHub runs about 90–95 jobs at once (not Enterprise's 500); a full run is ~129 jobs and
  waits behind the others. Work with lane runs; push `[full run]` once, when the work is done.
- **The claim:** `git fetch origin && git merge origin/main` first (so you run the newest `tools/ci_status.py`), then
  `python3 tools/ci_status.py --claim --when-free` – never `--claim` alone (0584b's queue; on 11 Dec a branch older than
  0584b claimed past the queue with its old copy of the tool).
- **Saved data:** before the baseline only new fields under new names, enum items at the end with explicit numbers;
  refresh `tests/data/compat/fields.json` after merging `main` (others add fields too).

---

*Below: the prep's brief, checked by the lead. Where it differs from the review above, the review wins.*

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

## Report (filled in by the chat that did the task)

### 0579b0 – the screen API

**Chat / date:** Claude Code on the web, 11–12 Dec 2026. No version raised (nothing visible yet: `--no-version`).

**What changed:**
- `blender/screens.py` (new, `REGISTERS_ITSELF`, registered after decals in `__init__.py`): `FRScreen` on Mesh (every
  copy) and Object (one copy, as decals), `FRScreenSettings` on Scene; enums with DESIGN.md's explicit numbers. The
  carrier (packed video, `fr_video_sha/ext/name`), `write_out` / `relink` into `<cache>/screens/`, `video_info`,
  `frame_pixels`, `lighter_copy`; the material (Principled with the glass's numbers, emission = standby / picture /
  video by `fr_screen_state`, strength = state × `fr_screen_light` × `fr_screen_bright`), the RUGGED cover pane (a
  second quad, Fresnel mix); the standby picture from `core.standby_art`, packed once per file; `add` / `rebuild` /
  `sync` / `sync_item` / `remove` / `items_of` / `all_screens` / `find` / `objects_of` / `carry_over`; `plan_of` /
  `shows` / `write_keys`. Handlers of its own: `load_post` (relink), `depsgraph_update_post` (light + the keys' (fps,
  frame_start) stamp – only on `id_type_updated("SCENE")`), `render_init` (relink, a file cleared away is written again).
- `blender/decals.py` – helpers 1–6 shared, decals' behaviour unchanged: `hide_with_part`, `new_child`, `upright_up`,
  `locate_face`, `carry_over_items` (decals' `carry_over` is now a call of it, same notes word for word), `surface_hit`
  / `through` take a screen to its part's face (`fr_on_face`). `_add_hide_driver` stays (a test uses it).
- `core/screens.py`: the prep's `holes=`, `outline_loops`, `face_outline`, `loop_area`, `light_class`, plus
  `standby_art`; `core/view_nav.py`: `q_from_matrix`, `in_front` (appended).
- `tests/data/compat/fields.json`: recorded and marked (FRScreen choices; `lost`, `mesh`, `material`, `movie`,
  `standby` derived; settings `only_copy` choice, `placing` / `count` derived; every new `fr_` key derived).

**Differences from DESIGN.md, and why:**
- Two added choices from the owner's answers: `FRScreen.picture` (answer 4: one packed still per screen, state
  PICTURE) and `FRScreenSettings.only_copy` (answer 2). `placing` / `count` are derived (for P1's box).
- `own_w` / `own_h` are ratio parts (default 16 : 9), not metres; `turned` makes the screen portrait, the video stays
  upright on it. `add(..., shape=)` added; `glass` rebuilds the mesh (RUGGED has the cover pane).
- `carry_over_items(pairs, old_objects, *, attr, kind, copy, relocate, rebuild, sync, set_lost, lost_note, gone_note)`
  – two note texts and a `set_lost` instead of one `word`, so decals' notes stay word for word.
- Extra calls P1–P3 will want: `set_video`, `set_picture`, `write_plan_keys(item, plan)` (0579d's steps), `refit`,
  `fit_rect`, `face_outline`, `aspect_of`, `rewrite_all_keys`, `movie_info`, `standby_image`, `build_material` /
  `update_material` / `cover_material` (the prototype's `make_material`, `face_outline_2d`, `quad_mesh` renamed).
- `WindowManager.fresing_screens_win` is left to P2 (nothing reads it yet). `light_class`: overcast = day (answer 3);
  no "night" from the weather – only Lighting "Dark" gives NIGHT.

**The LINEAR extrapolation finding:** Blender holds the last key's own interpolation after it – with LINEAR
extrapolation a CONSTANT last key still gives a flat line (the offset stops growing). So the offset curve's last key
is set LINEAR when the piece before it is LINEAR (`_set_interp`); then a film made longer than the keys plays right
without new keys. `test_the_offset_curve_runs_on_past_its_last_key` proves it for speed 2, a pause and pause + go on:
keys written for 100 frames give the right video frame at every frame up to 300.

**Tested and measured:** `tests/test_screens.py` 12 tests (the prototype's six kept – plays / pauses / travels with
a Cycles read-back of the frame code at 6 frames, save, cache folder deleted, reopen; off / standby / light; lighter
copy – plus every copy / only this copy, a hole kept clear (test_decals_r door, 10 holes) and a round face refused,
the offset curve, row keys + a new fps rewrites them, `carry_over` test_decals_a → _b, a click through a RUGGED screen
and through a second screen, the render queue's runner in its own process plays the right frame, 3,000 other parts
untouched); `tests/test_screens_core.py` +4 (35). Decals' tests unchanged and green; 309 tests of the neighbouring
areas (copy, hover, model update, section, fade, tree maps, Client view, compat, backups) green locally. Measured
on the 4-core web machine: `add` 0.16 s (0.35 s beside 3,000 parts), `sync` 5 ms, `video_info` 35 ms, `frame_pixels`
21–79 ms, reopen + write-out 35 ms, a 300-frame 720p lighter copy 2.2 s, a queue-runner open + render 2.7 s.
GitHub: lane run 48892080109 green; `[full run]` see below.

**Open points / follow-up tasks:**
- The app's "Clear cache" deletes `<cache>/screens/` too; a screen's file comes back at the next load or render
  (`relink` in `load_post` and `render_init`), but a 3D view showing the video sees a missing file until then (P3 /
  P4 may relink after Clear cache).
- The test video is still read from `tasks/0579/` (P4 moves it to `tests/data/`).
- `reimport.py` does not call `screens.carry_over` yet (P1, one call after decals'); the tests call it by hand.
- No buttons, no panel, no tour stop, no PC-check line, no function entry (P1–P4).

**Runs:** 3 + one on `main` – lane run 48892080109 (green, 15.4 min), `[full run]` 48894521365 (green, 19.9 min, 136 jobs), after the claim the merge of `main` 969799e: lane run 48922215488 (green, 7.3 min, 19 jobs; a task with no version gets a lane run there, not a catch-up). No failures. The merge of `main` had a conflict only in `tests/data/compat/fields.json`'s file lists: recorded again, every mark kept from both sides. The fast-forward's last commit carried `[skip ci]` (a merge of task-list files), so `main` got no run from the push: started by hand, run 48923025015. **It went red** in one piece: the Blender switch's real-app test (task 0647) – the pill not drawn after the setting went on (21/23), twice, and on the branch alone too, while it passed on the 4-core web machine. Split on GitHub after one lane run that showed it on the branch (48925027771), in three lane runs (48925423726, 48925894680, 48926268873): screens not registered → green; settings without handlers → green; every handler but `depsgraph_update_post` → green. The screens' depsgraph handler, even doing nothing, made the difference (why is not found – something in the top bar's redraw depends on that list; an open point for the Blender switch's owner). **Fix** (run 48926771908 green, the switch test 23/23): the handler is in Blender's list only while the file has screens (`screens._set_active`: the first screen, a load of a file with screens, a render; the last screen removed or a file without takes it out); a test says so. `tools/ui_test_switch.py`'s failing check now prints the kept top bars and regions. Merged as a follow-up through the queue (no version). Open point for 0579b1: with a screen in the file the handler is there again – check the switch's pill in a file with screens. **Correction (12 Dec, after the follow-up merged):** the handler was not the cause. The fix's own merge of `main` went red on the same check once (lane run 48950579758, green on a re-run of that job), and so did `main`'s run of the fast-forward a57e4f4 (full run 48952136328, only that piece; green on a re-run). Over 25 recent jobs that ran the switch test, 9 failed the same way – among them a branch without any screens code (48917225055, 02:09, before 0579b0 was on `main`) and branches with the fix. The split above was one run per variant, too few for a test that fails about one run in three. So the Blender switch's "pill drawn with no mouse move" check is flaky on GitHub's runners by itself (open point for the Blender switch's owner, task 0647); the fix stays (it costs nothing and keeps the handler out of files without screens). **Runs of the follow-up:** lane run 1f0b585 green; after the claim the merge of `main` 855c8b3 red on that check, green on a re-run; the fast-forward a57e4f4's full run on `main` red on it, green on a re-run. 

### 0579b1 – a screen on a clicked face, the Screens box, model update

**Chat / date:** Claude Code on the web, 12 Dec 2026, branch `claude/task-0579b1-screens-s2-lv0vg7`. **A version is
raised** (the box is visible in the side panel, so the next release carries it either way; and a panel of the Fresing
tab must be named by a function entry with a guide anchor – `test_workspaces_independent` – so the entry and a short
guide section came into this task, not P4).

**What changed:**
- `blender/ops_screens.py` (new): `fresing.screen_add` – a modal on `hover.start(point=True, note=flat_note)` ("Screen on
  PANEL – lies flat" / "PANEL: round – screens go on flat faces"), the click through `hover.pick` + `decals.surface_hit`
  (welds, decals and screens looked through), `screens.add`, one undo step (`{"REGISTER","UNDO"}`, the project changes
  only at the click). A refused click (round face, no room, not a part) says why and waits for another click; Esc /
  right-click = nothing added. With `key=` it is **Place again** (a screen whose face changed in a model update – only
  on a part it is on). `fresing.screen_turn` (Turn 90°), `fresing.screen_remove`, `fresing.screen_row` (the list's
  pick). `click(context, spot, key)` is the click's work, called by the modal and the tests.
- `blender/ui_screens.py` (new): `FRESING_PT_screens` in 5 Scene & Render after Props for scale (`core/places.py`):
  header "N screens" / "click a face…", `missing()` without a model, How it works, Only this copy, Add screen…, the list
  (radio, name, its part, lost mark, eye = Off, remove), the picked screen's box: video name, shape + Turn 90°, own
  width / height, fit, glass, brightness, at the start + start at / speed / loop, Off; a lost screen shows only "Place
  again". **0579b2's "Screens…" and 0579b3's "Add video… / Use another… / Make a lighter copy" are drawn by their ids
  only once their operators are registered** (`_has_op`), so the box works before and after they merge.
- `reimport.py`: `screens.carry_over` right after `decals.carry_over` (its notes go into the report with the decals'),
  `_State.screens_moved` + `screens.sync` of the old parts on a rollback, as decals.
- `"screen"` in the kind lines: `logic.Tree` (not in the structure tree), `section._decals_of` + the no-cap mark (cut
  with its part, never capped), `fade.decals_of` (fades / X-rays with its part), `remove.py` l. 216 + 382 (removed with
  its part). **`weather_look.py` unchanged:** its line lists what gets the weather; a screen is not in it, which is what
  the brief wants ("no weather on it") – the test proves it.
- `tests/test_screens.py`: the model-update test no longer rides on decals' call (reimport calls screens itself; it
  would have run twice) and reads the notes from the update's report.

- Function entry `scene.screens` (`core/functions/scene.py`, family row's workspaces, button `fresing.screen_add`,
  guide `screens`), `tests/data/functions_dump.json` rewritten (`test_functions_split.py --write`; it also took up
  `help.about`, which `main` had added without rewriting it), the guide section **"Screens"** (text only – P4 adds the
  pictures), a search question ("video on a screen" → `screens`). The section is a `####` under Props for scale: as a
  `###` the 5 Scene & Render chapter's contents were 1048 px, over the 1032 px the guide test allows (the workshop
  maker's long titles fill it); a line in `docs/SEARCH-WORDS.md` was refused too (the list holds at most 80 rows) and is
  not needed – the question finds the section by its function's title. P4 / the lead may want to tidy the chapter.
- `tests/data/compat/fields.json`: the two fold ids `fr_how_screens`, `fr_screens_more` (kind name);
  `tools/colour_inventory.py`: `ui_screens` among the alert-only files.

**Differences from the brief, and why:**
- **No UIList.** A UIList needs ONE collection; screens live on meshes (every copy) and objects (one copy). The list is
  drawn as rows (decals' pattern, ≤ 60 rows + "… and N more"), and `ui_screens.rows` keeps where each row's screen is
  (owner, index, key) while the screen count and the file's object / mesh counts stay the same: a redraw looks each
  row up directly, no pass over the file (test: 5 redraws and a rename read nothing; a remove reads once).
- **The picked screen is window state** (`ops_screens.picked()`, a module value – never saved, never undone, no new
  field in `fields.json`), like 0580's rule for the window. It is not shared with 0579b2's `fresing_screens_win.picked`
  yet: one line in P4 can make the box follow the window's pick if the owner wants that.
- **Place again** (not named in the brief) – the carry-over's note says "off until you place it again (5 Scene &
  Render > Screens)", so the box needed the button.

**Tested:** `tests/test_screens_panel.py` 6 tests (bpy): a click on a flat face adds a screen (and a second one
clicked through the first), a round face refused with the reason and nothing added, the hover notes; Only this copy;
Turn 90° (16:9 → 9:16, fitted again), Remove, the list's pick; the list's rows read once; **the real model update**
`test_decals_a → _b`: the screens move, the moved face's screen is lost with one line in the update's report, Place
again refused on another part and taken on its own part; the screen object not in the tree, in the cut's and the fade's
lists, no weather material, gone with its removed part. The model-update and kind-line tests failed with the shared-file
edits taken out (checked). 166 tests of the neighbouring files green locally (screens, decals, fade, section, remove,
tree maps, weather look, places, panels, functions, registration, Client view frozen). Screenshot of the box in the real
app (test_decals_a, a screen with the test video, default side-panel width): nothing cut off.

**Open points:**
- The Blender switch's pill check (0647) is flaky on GitHub by itself (b0's correction) – not looked at again here.
- P4: guide, tour stop, PC-check line, function entries (`scene.screens` → `FRESING_PT_screens`, button `Add screen…`).
- A part whose screen is "Only this copy" and whose object is removed by Remove leaves the screen's mesh / material /
  movie as orphan data until the next save (Blender drops them) – the same as decals.

**Merged with 0579b2 / b3:** both merged before this branch; the box now shows their buttons (Screens…, Add video… /
Use another…, Make a lighter copy). The first catch-up showed that the Screens… button's icon `WINDOW_NEW` is no
Blender icon (a Python error in two real-app tests, only once 0579b2's window was registered) – now `WINDOW`; every icon
of the two files checked against Blender's list.

**Runs:** 5 – `[full run]` 48982405837 red (fields.json fold ids, the colour list, a panel without a function entry),
`[full run]` 48990581538 red (the Client view's list named Screens), `[full run]` e63fe7b green (87 min, GitHub busy);
after the claim (0.2.498): merge + version e2f1023 red (the icon), 49012491462 red in one piece – the
lessons' Ctrl+Z after Build (`ui_test_lesson_independent.py`, 32/38) – which passed 38/38 on the web machine on the same
commit and green on a re-run of that job (a timing flake, not this change). Fast-forward of `main` to 8ea03ba (a merge
of task-list commits on top of the green commit), claim given back after `main` had it.

### 0579b2 – the Screens window

**Chat / date:** Claude Code on the web, 12 Dec 2026. No version raised (nothing reaches the owner before 0579b4:
`--no-version`).

**What changed:**
- `blender/item_window.py` (new, 0580's W0): `Page` (rows, the picked item's draw, its picture, what the picture
  depends on), `opening(PAGE)` for the operator's `form_window.open(self, context, **opening(PAGE))`, `draw`, `pick`,
  `picked`, `rows` (kept per file state: `panel_cache.state_key` + the page's stamp; plain values only, so nothing
  stale survives an undo), the picture timer (only while a page's window is open; a new pick at the next step, a new
  frame once it stood still 0.3 s, never while playing), square `bpy.utils.previews` pictures (256 px), freed at
  unregister (one added line in `__init__.unregister`). The Cameras window (0580 C1) adds a `Page` and its operators.
- `blender/ui_screens_window.py` (new): the screens grouped by part ("PANEL · 2 screens", "on 3 copies"), each row's
  state ("Video 0:12", "Standby", "Off", "Place again"); the picked screen's picture = what it shows at the frame
  (`screens.shows`): the video's frame, the standby or still picture or dark glass, laid as its quad lays it (fit /
  fill / stretch, black bars; the standby repeats as the material's does); View; what it plays; name, shape, turned,
  fit, glass, brightness; at the start, start at, loop, speed; Off. Add video… / Make a lighter copy (0579b3) and Remove
  (0579b1) are drawn by their ids once registered. **This is the window's own copy of the screen's row** – 0579b4 may
  make 0579b1's side-panel row and this one call one function.
- `blender/ops_screens_window.py` (new): `fresing.screens_window` (Fresing menu, one line in `ui_topbar.py`; poll: a
  model), `fresing.screen_pick` (INTERNAL, no undo step), `fresing.screen_view` (`ops_setup.main_view`, a camera or
  flat view → the free perspective view, `view_nav.in_front` with the view's own angles, fill 0.8, `clip_near`; a view
  locked to an object / the cursor says so). All three declare `fr_client_view`; the window `fr_form = "window"`.
- `tests/test_client_view_frozen.py`: the three ids in the frozen Client view list, the window in the frozen window list
  (117 / 50 / 25). `tools/colour_inventory.py`: two rows (pictures of content).

**Differences from DESIGN.md, and why:**
- **The picked key is a Python value in `item_window`, not `WindowManager.fresing_screens_win`:** it cannot be saved
  or undone by construction, needs no registration and no `fields.json` entry. A key that is gone falls back to the
  first row.
- **The picture does not call `screens.frame_pixels`:** that loads and removes a helper Image each time, and removing a
  datablock made Blender rebuild its relations – 0.5–0.75 s per picture on a file with 11,000 more objects (measured
  here). The window keeps ONE helper texture ("FR screens window frame", no users – never saved, a test proves it)
  that reads the screen's own movie Image: 13–27 ms per picture on that file, 6–7 ms on the test panel.
- View leaves an orthographic view for the perspective one too (a view "in front of" a screen is a perspective view).
- **Return closes the window** (`confirm=None`, as Exploded views and About) – kept: the window has no Make to run.
- No `MIN_CHECKS` / `TESTS` edit: the real-app test declares itself (`META`, Wave 0).

**Tested and measured** (4-core web machine): `tests/test_screens_window.py` 12 tests – rows grouped and kept per file
state, the window opens, a pick selects nothing / leaves the camera / no undo step, the picture's frame code read back
= `screens.shows` at frames 1, 26, 113 (start at 2 s), off / standby / still, black bars of a 16:9 video on a square
screen and none with Fill, View's eye on the screen's normal within 0.1 mm on a tilted part (centre on the quad, 80 %
fill), the Client view, the helper texture not saved; a pick + row lookup on a file with 11,000 more objects
0.3–1.5 ms (≤ 20 ms asked), a picture there 13–27 ms. Real app `tools/ui_test_screens_window.py` 25 / 25 locally:
Fresing > Screens… opens, both screens listed, a pick (no selection, camera kept, no undo step), its picture after the
click, a new frame waits 0.3 s then the picture shows frame 40 (frame code 39 / 39 read back), View 0.0000 mm also from
a camera view, the Client view (settings greyed, window / pick / View work), Esc closes it. Neighbours green:
`test_screens.py`, `test_form_window.py`, `test_client_view_frozen.py`, `test_registration_0585e.py`,
`test_colour_inventory.py`; tooltip report: 0 missing. No helper agent (no Windows code, nothing risky in the project
data: the window only reads).

**Runs:** 4 + one on `main`. Lane run 48983084380 (green, 5.7 min, 15 jobs). `[full run]` f20cacc 48983744964: red in two pieces – my own fault, `test_workspaces_independent.py` caps the Client view's allow list (< 181) and the window adds 3 operators (cap raised to < 184 with the reason), and a speed box outside this task (`test_drum_side_0409_independent.py`, 1.5007 s against 1.5 s); pushed the fix as `[full run]` bda44e7 before the rest finished. Run 48988635894: one real-app piece red (lessoni: Ctrl+Z after the lesson's Build – 38 / 38 on the web machine with this branch), green on a re-run of that job. After the claim (no version) the merge of `main` 4ce8de4: lane run 48999397558 green (6.4 min, 15 jobs); `main` fast-forwarded to 8ea60bb (that merge + two task-list commits). GitHub was short of runners: each full run took 50–85 min.

**Open points / follow-up:**
- 0579b4: the guide picture of the window, the function entry (`scene.screens_window`, panel `TOPBAR_MT_fresing`), the
  tour stop / PC-check line; one row function shared by the side panel (0579b1) and this window.
- The picture is a square icon (Blender draws preview icons square): a wide screen leaves grey above and below.
- `screens.frame_pixels` has the same datablock-removal cost; 0579b3 (the 3D page's still) and the PC check may want
  `ui_screens_window.movie_frame`'s kept-texture way on big files.
- "When" (the Screen steps) is 0579d's: the window shows one grey line for it.

### 0579b3 – the video's file

**Chat / date:** Claude Code on the web, 12 Dec 2026. No version raised (no button draws it yet: `--no-version`).

**What changed:**
- `blender/ops_screen_video.py` (new, found by `registry.py`): **`fresing.screen_video`** (Add video… / Use another;
  file browser for videos and pictures; operator property `key` = the screen's key, `filepath`) – a file Blender reads
  as 0 frames (or cannot open) is refused with DESIGN.md's sentence and nothing changes; ≤ 100 MB → `screens.set_video`
  (the message says "kept inside the project – every save and every backup carries it" and, above 1920 px, points to
  the lighter copy); a picture → `screens.set_picture` (and "At the start: Picture" when the screen has no video).
  **`fresing.screen_beside`** (`key`, `filepath`; an `invoke_confirm` question "Keep it beside the project", not a
  form): copies the video into `<project> screens/` and sets `video_beside` = `//<project> screens/<file>`; an unsaved
  project is asked to save first. **`fresing.screen_lighter`** (`key`) + **`fresing.screen_lighter_cancel`**: a modal
  job – `screens.lighter_copy` in a Blender of its own (`screen_lighter_run.py`, progress from Blender's "Video append
  frame N" lines, Esc / Cancel kills it and deletes the half file, Ctrl+Z swallowed by `longjob`), one undo step at the
  end; the copy replaces the video (inside when ≤ 100 MB, else beside; the old carrier goes when unused).
  `lighter_progress()` gives P4 / P1 the text and share to draw.
- **Save As / Save Copy:** `save_pre` / `save_post` handlers (installed by the operator class's own `register`, so no
  line in `__init__.py`): a save to another file copies every used beside video into that file's own
  `<name> screens/` and the saved file points there; Save As moves the open project to the new folder, a copy leaves
  the open project's paths as they were. The app's own copies – a backup (`backups.saving()`) and the render queue's
  copy (a path with `_queue`) – get a full path, nothing copied. `load_post` finds a video again when the project was
  moved or renamed with its folder (`<new name> screens/<file>`), else keeps whatever path works (the movie's own).
- **Travel check:** `core/travel_check.py` kind `video` (`item_of_video`, `Item.note`), always an info row, never a
  licence question: a beside video that is missing ("… put it back in the folder "X screens" next to the project, or
  pick it again (Add video…)"), and for a project copy "send the folder "X screens" along with the copy". Listed first
  so an export's message shows it.
- **The 3D page:** `web3d.objects()` puts the shown screens with the decals; `Job._steps` calls `web_begin` / `web_end`:
  each screen gets a stand-in look whose colour is the picture it shows at the animation's first frame
  (`screens.shows` → `frame_pixels`, the picture, the standby picture; off = the dark glass), a rugged screen its
  picture quad only. The screen's own material, mesh and movie never change (the brief's "movie node swapped" became
  a stand-in look on the object's slot – the movie Image's `image_user` frame is not touched at all).

**Tested and measured:** `tests/test_screen_video.py` 13 tests: refusals (unreadable, missing, no such screen, unsaved
above the limit); inside + picture; beside plays, Save As to another folder and name, the app's Save Copy, the copy
opened with the originals deleted; a project renamed with its folder; the queue's copy and a backup keep a full path
and copy nothing; the travel check (missing → both targets, the export's message; inside → nothing); the lighter copy
replaces the video, frames 0 / 1 / 149 / 299 exact, the old carrier removed; the helper Blender: progress, frames
exact, Cancel leaves no file, a failure says so (a stand-in program on GitHub, where pytest has no Blender); the page's
still decoded from the .glb's WebP = frame code 50 (matt and rugged glass), everything put back; a screen off. 156
tests of the neighbours green locally (screens, travel check, web 3D, registration, forms, Client view). **Measured
on the 4-core web machine:** a 4K minute (1500 frames, 3840 × 2160, 20.6 MB) → 1920 × 1080 in its own Blender **64.5 s**
(first frame after 1.2 s), every frame there; 300 frames 720p → 1000 px here 3.4–3.8 s; one 4K frame as a picture
0.31 s.

**Not done / open points:**
- No button draws these operators yet (P1's row / P4). Their ids and the `key` property are what P1 / P2 call.
- `queue.busy_job` does not name the lighter copy: the job changes nothing in the project until its last step (the
  helper Blender only reads the video file), so the queue need not wait. Say so if P4 wants it in that list.
- The app's Clear cache: a beside video is not in the cache, nothing to do; a video inside comes back at load (0579b0).
- A project saved by Blender's own File > Save As outside the app's menus takes the same handlers (they are Blender's).

**Runs:** 4 + one on `main`. Lane run cancelled by my own second push (the lighter-copy job's test would have
skipped on GitHub's pytest pieces – one skip allowed each – so it now falls back to a stand-in program).
`[full run]` 48983206762 red in one piece: `test_colour_inventory` wanted a row for `ops_screen_video.py` (the page's
still is a picture made in memory) – added (content, out of scope). Second `[full run]` 48991609939 green (~85 min:
GitHub ran few jobs at once that evening). Queued, claimed at once (no version); merge of `main` (conflict only in
this file: 0579b2's report beside mine) – lane run 49003567613 green; `main` had moved by one queue line (tasks only):
merged, fast-forwarded to 34a157b, `main`'s run 49005490382 started; unclaimed.

### 0579b4 – visible: tour stop, PC-check line, guide, function entries

**Chat / date:** Claude Code on the web, 13 Dec 2026. **Version 0.2.515** (the first release with screens).

**What changed:**
- `blender/screens.py`: `test_video`, `set_up_test_model` (a screen on the test mill cabinet's CONTROL PANEL recess –
  the face is picked by its middle, because the key field's recess lies in the same plane and `welds.face_at` found
  that one first), `check_test_model`; `core/screens.py`: `frame_code`, `TEST_VIDEO`.
- Tour stop **"screen"** in the set `operator` (own camera + saved scene "Tour screen"; set `changed=0.2.515`); the
  check reads the video's own frame code. `test_tour_clash` unchanged (0 clashes).
- PC-check line **`scene.screens`** (Full): 10 Cycles renders at 320 px, frame code read back from each, metrics
  `screens.decode_frame` (36 ms on the web machine) and `screens.render` (0.6 s); no Heavy line (b2 measured no cost).
- Function entries: `scene.screens` now names its stop + line, new `scene.screens_window` (`TOPBAR_MT_fresing`, anchor
  `screens-window`); guide: the Screens window paragraph, `screens.jpg`, search question "screens window".
- The test video (`hmi_720p25.mp4`), its standby picture and the maker moved to `tests/data/`, `fresing_render/data/`
  and `tools/make_test_video.py`; the screen tests read them there. Dumps re-recorded.
- `tools/guide_screens.py`: mode `screens` (the picture) and `panel_5_screens`.

**Differences / open points:**
- **No picture of the side-panel box or of the Screens window** in the guide: `guide_screens.py` "panels" refused
  every picture in this session ("nearly empty" – `panel_5_props` too, so the machine, not the change). The guide has
  the view picture only. A later task can add `panel_5_screens` (shot already written) and a window picture.
- At 24 fps (the tour's scene) frame 26 shows video frame 26, at 25 fps 25: the check accepts 25 or 26 by the scene's
  rate, the brief's "frame 26 = 25" assumed 25 fps.
- A screen's test of the Windows codecs runs in the PC check on Windows (not seen here).

**Runs:** `[full run]` red once on `tests/test_lifting_ground_0660.py::test_thinning_is_quick` (a speed ratio, 5.7 ms
against 25 ms, unrelated), green on a re-run of that job; after the claim the merge + version push (full mode, not
catch-up) red on the same test, green on a re-run. `main` fast-forwarded to 4fe2a5a (queue-only merge on top of the
green commit); the claim given back after `main` had it.
