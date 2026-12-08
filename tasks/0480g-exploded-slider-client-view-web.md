# 0480g – An exploded view's slider in the Client view and on the 3D web page; the window can't change a locked project

**Who:** worker · **Status:** done – 0.2.420 (8 Dec), branch `claude/zealous-mendel-b1alez`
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

- [x] #3's test fails before / passes after; the Client-view slider leaves the project unchanged (test); the page's
      slider test (headless page test as 0310's)
- [x] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (Client view > Lead motions: the view's slider; try typing in the Exploded views window – refused; export the 3D
      page with a view and play its slider)
- [x] TASKS.md: this row done; 0551b's row "can start"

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

## Report

**Released in 0.2.420** (8 Dec 2026). Branch `claude/zealous-mendel-b1alez` (the session's branch; the brief's
`task/0480g-…` name was not used).

**What changed**
- **#3 – the window can't change a locked project.** `xviews.locked()`; every `update=` / setter that writes refuses
  under the lock and puts the value back from a note taken when the lock came on (`blender/xview_client.py`
  `lock_on` / `refuse`): the list's row (`_xv_clicked`), a view's name (`_xv_renamed`), kind and spread
  (`_xv_field`), Shown (`_shown_changed`), X / Y / Z mm (`_mm_set`), the window (`_win_set`); `ui_xviews.draw_page` is
  greyed with "Client view: read only – Lead motions on the top bar plays the views"; the window closes 0.25 s after
  the lock goes on (`lock._xview_hook` → `lock_on`). `xv_explode` stays refused (not in `lock.ALLOWED`).
  `tests/test_xview_client.py::test_the_window_changes_nothing_under_the_lock` failed before (the list's row changed),
  passes now – a field-by-field compare.
- **P2 – Client view.** The top bar's Lead motions popover lists every exploded view under the lead motions (also when
  the project has no lead motion): name, slider Together … Apart (a `WindowManager` vector with get / set: nothing is
  stored), ▶ (`fresing.xv_slide`, the last line in `lock.ALLOWED`; 3 s, at Apart back). The slider shows the view one
  at a time, its plan worked out from the CAD places (`xviews.show(view=)` – the active view is never changed); above
  20,000 objects the stand-ins move and the parts follow 0.35 s after the last move. Leaving the Client view puts the
  model back as it stood (`lock_off`). Changes nothing of the project, also a save in between (test).
- **P3 – web page.** `blender/web3d_xview.py` + `core/web3d_xview.py` (beside `web3d_lead.py`): one glTF clip per view
  (translation + rotation tracks, only for the parts that move, thinned by `node_track`), the view's name in the clip's
  `extras.fr_xview` (clips named "Exploded view N" under Hide part names); read at 0 %, 100 %, every realistic round's
  start and end, and 24 even steps where a piece hangs on a cylinder's frame (it turns with the pins). On the page each
  view is a "motion" with a joint of kind XVIEW (applied before the lead motions' joints); `fr_page.js` shows one view
  at a time (moving one puts the others at 0 %, `core/web3d_xview.one_view` is the same rule in Python). The view shown
  in the app stands in the file at its % and its slider starts there. The export puts the app back exactly (places
  and kept plan). Web 3D panel: **Motion sliders** also lists the views.
- **Found and fixed on the way:** `xviews.show` left a piece hung on a cylinder's frame (the crane's luffing rod) one
  show behind – 0.35 m on the crane: it is placed again once the others stand.

**For 0551b (its area, not changed here):** a view's plan depends on what stands when it is worked out – a cylinder's
frames turn with the pieces another view moved (`rest_local` → `_conj`), so a plan made while another view is shown
differs (0.17 m on the crane's PEDESTAL). My two callers (the Client slider, the web export) reset to the CAD places
first; the window's own `view_clicked` path (and an Explode-to-view step) still work the plan out from what stands.

**Tests** (web machine, 4 cores): `test_xview_client.py` 7, `test_web3d_xview_blender.py` 9 (the page's sum of the
clips = Blender's places within 0.5 mm / 2e-4 at 0 / 25 / 50 / 77.7 / 100 % of both views, mixed with a lead motion,
a realistic take-apart's rounds, and in headless Chromium at 50 %); PC-check line `web3d.explode` OK in 9 s (export
2.7 s, worst 0.00 mm, the page in Chromium); real app `clientkeys` 25/25 (7 new checks: the window closes, typed values
put back, both views listed with slider and ▶, slider and ▶ change no setting, Full access puts the parts back),
`leadmotions` 28/28, `xviews` 25/25. `MIN_LINES_FULL` 224, `MIN_CHECKS["clientkeys"]` 25.

**Page size** (measured here): test crane, 2 views + 1 lead motion: 186,668 → 200,676 B (+14 KB, +7.5 %). Stress
model (11,542 objects, draft) with a Levels view of "TRANSFORMER 66/33 kV 120 MVA" (261 pieces): 6,244,452 →
6,363,600 B (+119 KB, +1.9 %), the views read in 2.4 s of a 39 s export.

**Not done / open:** no test-tour stop (the brief did not ask for one; `tour.py` belongs to other tasks this wave);
`ui_web3d.py` got a 2-line change (Motion sliders lists the views) – 0364 also works there. Subagents: none.

**Runs:** 5 full runs + lane runs while building. Red full runs: 1) the test tour's web3d stop still counted only the lead motions (fixed in `tour.py`), 2) `tour_versions.json` not recorded again, 3) the PC-check line's `since` newer than the branch's version; run 4 green (47936002999); run 5 = the merge of `main` + 0.2.420, full because `main` brought core files and `lock.py` needed a hand merge – green (48010430785, 34 min). The claim was held by six other tasks one after another first (~4.5 h waiting).

**Owner's check:** 1) Workspace > Client view, top bar **Lead motions ▾**: under the lead motions each exploded view has
a slider Together … Apart and ▶ – move it, the parts go apart; Unlock… puts them back. 2) In the Client view open
Fresing > Exploded views… (if it opens) and type a name or a Spread – it is put back. 3) 5 Scene & Render > Web 3D
model > Export with an exploded view: on the page, Motions lists the view; its slider and ▶ take the model apart.
