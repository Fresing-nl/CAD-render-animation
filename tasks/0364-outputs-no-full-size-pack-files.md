# 0364 – Assets pack P12: a 3D page never carries a full-size pack file

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx; 0360 merged 0.2.362, 0516 0.2.400) · **Branch:**
`task/0364-pack-caps-in-outputs`
**Started by:** lead, 7 Dec 2026 (owner's 0344 pick **13 "half"**, 25 Nov 21:41; `tasks/0344-study-assets-pack-plan.md`
row P12) · **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/web3d_env.py` (`sky_block`, `light_picture`), `blender/web3d.py` (only the `Baker`'s
size per look – 0480g adds motion clips in the same file: different functions, whoever merges second merges `main`),
`blender/ui_web3d.py` / `ops_web3d.py` (one grey line in the export window), tests.
**Not:** the pack format and registry (`core/assets_pack.py`, `core/assets_registry.py`, `blender/assets*.py` – read
only), `travel_check` (0512's), the queue / customer folder (0516's).

## Why

The owner's money plan (25 Nov): companies pay for **Fresing's own assets pack**; the licence lets assets inside an
output be used only as part of that output, and **exports never carry the full-size files** (pick 13 "half"). A 3D web
page is an output that ships the pictures it uses – today a pack 360° photo or a baked pack look would go into the page
at whatever size the export asks (Best / 2,048), so a page could be used to lift the pack's files.

## The rule (0344, line 50 + row P12)

- In the Web 3D export, a **pack photo background ≤ 2,048 px** wide, and **pack looks baked ≤ 1,024 px per 0.2 m**,
  whatever the export's quality asks. A pack item = a datablock stamped `fr_asset` (`core/assets_keep.py` `read_stamp`;
  `blender/assets.py`). Outside CC0 items (Poly Haven / ambientCG, `fr_lib`) and the user's own pictures are not capped.
- The export window says so in **one grey line** when it lowered something: "Fresing assets pack: the 360° photo is
  sent at 2,048 px (licence)". No line when nothing was lowered.
- 0344's measurement: a page with the capped background was 1.75 MB instead of 2.65 MB.

## Do

1. Find where the background picture and the baked look textures get their size (`sky_block` → `light_picture`;
   `Baker` per look) and cap pack items there – one function `pack_cap(datablock, asked_px) -> px` in a pure module
   (tested).
2. A test with a project that uses a pack material and a pack 360° photo (from the pack's test set, as 0360's tests do),
   exported at Best / 2,048: the page holds **no pack file byte-for-byte** (hash every embedded picture against the pack's
   files) and no picture above the caps; the same export with a CC0 / own photo keeps its size.
3. Check the other outputs once and write it in the report: stills / videos (renders – fine), the project copy for the
   customer (0516: a project, not an output – the pack's 2k copies are allowed there by 0344 pick 2), Export mesh.
4. Guide (5 Scene & Render > 3D page): one line. PC-check: none needed (no visible change without the pack) – say so.

## Done when

- [ ] the tests fail before / pass after; the page sizes before / after in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done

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

## Report (worker, 7 Dec 2026)

**What changed.** New `core/assets_caps.py` (pure: `pack_cap(is_pack, asked_px, kind)`, `lowered`, the grey line). A pack
item = a datablock stamped `fr_asset`. `web3d_env.sky_block`: the background photo's width goes through `pack_cap`
(≤ 2,048 px). `web3d.Job`: jobs of a pack material (`is_pack_material`: a pack group in its tree, or a stamped picture)
are baked in atlases of their own at ≤ 1,024 px per 0.2 m (also pack decals and a pack marine look's own bake); the rest
keeps the export's size. `web3d_env.caps_line` + `ui_web3d._caps_hint`: one grey line at the bottom of the export area,
only when something is lowered. Guide: one sentence under Texture size. The light picture the page lights with is
≤ 1,024 px wide already (`min(1024, …)`, 256 px after shrink), so it is below the cap.

**Tests.** `tests/test_assets_caps.py` (8): the rule; a 4,096 px pack photo comes out 2,048 px wide at Best and Balanced,
the same photo unstamped keeps 4,096 / 2,048; a crane with pack looks exported at Texture size 2,048: the baker was asked
only ≤ 1,024 px for pack looks and no embedded picture equals a pack file byte for byte (sha256 over the whole test
pack); without the pack the looks keep 2,048. Ran locally 8 passed; test_web3d_panel / env / looks-pack neighbours green.
Page sizes before / after: not measured here (the test pack's photo is 2k, its looks are tiny); 0344's own figure was
2.65 → 1.75 MB for the capped background.

**Other outputs (checked, no change).** Stills and videos: renders, fine. Project copy for the customer (0516): a project,
not an output; the pack's 2k copies are allowed there (0344 pick 2). Export mesh: writes geometry and the app's own
colours, no pack picture. PC check: none needed – no visible change without the pack.

**Open.** A tile key shared by a pack and a non-pack material is baked once, at the size of the first job that named it.
**Owner's check:** none needed on your PC for this task (pack-only, nothing changes without the pack); with the pack
installed, export a page at Texture size 2048: the grey line should appear under Export….
