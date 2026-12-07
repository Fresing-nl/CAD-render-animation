# 0480g – An exploded view's slider in the Client view and on the 3D web page; the window can't change a locked project

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx; 0480c .380, 0480f .392, 0480i .402, 0516 .400 merged)
· **Branch:** `task/0480g-xview-slider-client-web`
**Started by:** lead, 7 Dec 2026 (owner's 0480 picks **P2 + P3**, 4 Dec 20:35; review 0551 "#### 0480c …" **#3**)
· **Model:** Opus · effort High
**Area:** `fresing_render/blender/ui_lead_motions.py` (the views beside the lead motions in the top bar's popover), one
operator for the view's slider + its line in `lock.ALLOWED` (0476a, 0508, 0551e, 0551a add lines too – yours last),
new `blender/web3d_xview.py` + `core/web3d_xview.py` (or additions beside `web3d_lead.py` – your choice, say which),
the call in `blender/web3d.py` (only where the lead motions' clips are added), `fresing_render/web/fr_page.js` /
`fr_player.js` (sliders), for #3: `blender/xviews.py` `_mm_set`, `ui_xviews.py`, `props.py` `exploded_views_index`'s
`update=`, the lock's hook that closes function windows; tests.
**Not:** the plan / kinds / drag in `xviews.py` / `core/xviews.py` / `core/freeways*.py` (0551b comes next and owns
them), `animation.py`, `web3d_env.py` / `Baker` (0364 – different functions in `web3d.py`: whoever merges second merges
`main`).

## Why

The owner picked (0480, all ★): **P2** – in the Client view the customer can play an exploded view with one slider;
**P3** – the 3D web page gets the same slider. And review 0551 proved the Client view can **change a locked project**
through the Exploded views window: its fields (X / Y / Z mm, Shown, the list, Kind, Spread, rename) are properties, not
operators – with the lock on, typing in X mm wrote a saved row and moved the trolley 0.94 m (`tasks/0551/proofs/`).

## Read first

`tasks/0480-study-exploded-views-window.md` ("Playing it", the open points on big models), `tasks/0480c-…`,
`tasks/0480f-play-exploded-view.md` and `tasks/0480i-realistic-take-apart.md` reports (Shown, `plan_of`, the
realistic kind's windows on the slider, `xview_play.world_offset`), `blender/web3d_lead.py` + `core/web3d_lead.py` and
`fr_page.js` ~1728 / ~1930 (task 0310: lead motions as sliders – copy that way of working).

## The work

1. **#3 first (a test that fails before):** with the lock on, nothing in the Exploded views window changes the project:
   the fields are drawn read-only and every `update=` that writes refuses when the lock is on (put the value back), the
   window closes or turns read-only when the lock goes on, `xv_explode` stays refused. A field-by-field compare of the
   project before / after a try in the Client view.
2. **P2 Client view:** the project's exploded views listed **beside** the lead motions in the top bar's Lead motions
   popover (a view is not a joint), one slider each (0–100 %); moving it shows the view at that % (realistic views
   round by round, as 0480f's step plays them) – **never** writes a row, a field or a key, and the project stays
   unchanged (the lock's rules: compare before / after). Above ~20,000 objects the slider moves the drawn stand-ins and
   the real objects on release (0480c's way). Leaving the Client view puts the model back as it was.
3. **P3 web page:** one translation clip per piece (+ rotation where 0480j later adds it – leave room) and the view's
   name in extras; the page shows each view as a slider among its motion sliders; a realistic view keeps its windows
   on the slider. Only the pieces travel (no clip for a part that does not move). The page's size grows by the clips
   only – report it for the crane and the stress model's transformer view.
4. PC-check line `web3d.explode` (Full: export the crane with a view, the page lists its slider, 50 % puts a piece half
   way); a Client-view check in the existing Client-view real-app test; guide 5 (3D page) and the Client view section;
   function entry; tooltips.

## Done when

- [ ] #3's test fails before / passes after; the Client-view slider leaves the project unchanged (test); the page's
      slider test (headless page test as 0310's)
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (Client view > Lead motions: the view's slider; try typing in the Exploded views window – refused; export the 3D
      page with a view and play its slider)
- [ ] TASKS.md: this row done; 0551b's row "can start"

**Running beside it now (lead 7 Dec 15:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green, waiting for the claim: **0476a** show a row's parts (new `part_show` files; `joint_show.py`, `lock.py`,
  `prefs.py`, `ui_settings.py`, `pccheck/heavy.py`, `pccheck/stress.py`)
- running: **0508** asset picker – retaking its pictures (`libraries.py`, `core/libraries.py`, `material_picker.py`,
  `ops_material_picker.py`, `ui_material_picker.py`, new `asset_*` / `ops_asset_picker.py` / `ui_asset_picker.py`,
  `props_place.py`, `lock.py`, `ui.py`, `ui_settings.py`, `tour.py`, `lessons/mill.py`) · **0551e** camera-view labels +
  e-mail clip (`finish_view.py`, `callouts.py`, `email_clip.py`, `estimate.py`, `ops_video.py`, `video.py`, `lock.py`) ·
  **0546** the Lifting gear window (new `gear_window.py`, `ops_gear.py`, `ui_gear.py`)
- this wave (briefed 7 Dec 15:xx): **0551a** queue safety (`core/queue_store.py`, `queue.py`, `ops_queue_pc.py`, lines in
  `lock.py`) · **0551c** Add model from project + Place (`copy.py`, `ops_copy.py`, `ops_from_project.py`,
  `project_name.py`, `place.py`, `ops_place.py`, `ui_place.py`) · **0551d** Build record + hand keys + camera curve
  (`core/hand_keys.py`, `animation.py`, `camera_path.py`, `ops_camera_path.py`, `rebake.py`, `ops_scene.py`,
  `ops_motion.py` – the Build question only) · **0480g** exploded slider in the Client view + web page
  (`ui_lead_motions.py`, `web3d.py` – the motion clips, `fr_page.js`, `fr_player.js`, `xviews.py` `_mm_set` /
  `ui_xviews.py` / `props.py` `exploded_views_index` – the lock, a line in `lock.py`) · **0554** sea speed + Hs / Tp
  up front (`surroundings.py`, `sea_settings.py`, `ui_sea.py`, `core/sea_types.py`) · **0555** Build / Stop hooks
  (`people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py` `prepare`, `air.py`, `coolant.py`) · **0556** part tree kept on
  a click (`handlers.py`, `logic.py`, `tree.py`) · **0557** text size kept (`view_start.py`, `first_setup.py`, one row in
  `ui_settings.py`) · **0558** animator round (`ops_motion.py` Show its keys, `joints.py`, `ui_motion.py`, `gcode.py`
  Build result line) · **0560** share + Structure words (`project_lock.py`, `ui_left.py` the read-only strip, `ui.py`
  the Structure row menu, `ops_main.py` the save question) · **0364** pack caps in the 3D page (`web3d_env.py`
  `sky_block`, `web3d.py` `Baker`, `ui_web3d.py`)
- briefed, waiting: **0551b** (after 0480g) → **0480e** → **0480h** → **0480j** (Exploded views lane, one after
  another) · **0405** (after 0554, Sea lane) · **0559** Video box (after 0551e)
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `pccheck/heavy.py`,
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL` / `MIN_LINES_HEAVY`, `tools/ci_real_app.py`, `__init__.py` module lines,
  `props.py` additions, `blender/tour.py` new stops, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`,
  `lock.ALLOWED`): add only; whoever merges second merges `main` and settles the counts by hand.
