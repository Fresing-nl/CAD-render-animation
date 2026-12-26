# 0529 – Hoses in the clash check, and a track that follows a joint

**Who:** worker · **Status:** done (5 Dec, 0.2.374) · **Branch:** `claude/brave-pascal-ewqum9`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/clash.py`, `blender/ops_clash.py`, `blender/ui_clash.py`, the clash helpers (0474), `blender/tracks.py`, `blender/ops_tracks.py`, `blender/ui_tracks.py`, `blender/paths.py` only if the track's speed joint lives there; `props.py` additions; tests.
**Not:** the hose shapes themselves (`flex*.py`).

## Owner's picks (4 Dec 2026 21:52)

M5 check ★ · M6 couple ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

"Check hoses that avoid parts" leaves the other hoses out ("they bend on purpose"), so "no clashes" says nothing about them (B5 P2). A track or chain moves by its own made-up speed joint (B3 pick 6).

## Do

1. **Every hose in the clash check** (M5): each hose against the parts it does not end on (its two end parts and their own parents left out); on big models only the parts near it (0468's rule, the helpers of 0474); the result names the hose and the frame. Measure on the stress model.
2. **A track follows a joint** (M6): a track can follow a joint the user picks – a turning joint (drive sprocket, radius from the picked wheel or typed) or a cable joint's pay-out; the made-up speed joint stays for tracks with no drive. The coupling is stored as the joint's name (new field).
3. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] a hose through a part is found; a track driven by a motor joint moves with it in Build and the video
- [x] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [x] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 4 Dec 2026.

**Names in the brief, grepped on `main`:** `blender/clash.py`, `ops_clash.py`, `ui_clash.py`, `tracks.py`,
`ops_tracks.py`, `ui_tracks.py`, `core/clash_pairs.py` / `clash_pool.py` (0474) exist. "0468's rule" is a study
(`tasks/0468-study-big-model-actions.md`), not code: used as "only the parts whose boxes come near". The hose rows
already lived in `flex.clash_rows` (a `clash.ROW_HOOKS` entry since 0298), so the change went there although the
brief says "Not: `flex*.py`" – only the clash rows changed, not the hose shapes. The track's speed joint is in
`tracks.py` (`FRTrack.joint`), not in `paths.py`.

**What changed:**
- **M5 – every hose in the clash check.** 6 Animation > Clash check has a tick **Check hoses** (on by default; it
  replaces the old "hoses that avoid parts" tick). Each hose's built shape is checked at the check's own moments
  against every part whose box over the animation comes near the hose's box; its two end parts and their parents are
  left out, and 1.5 x the hose's diameter at each end. A row names the hose, the part, the frames and the depth.
- **M6 – a track follows a joint.** 4 Motion > Tracks and belts > **Follows** (new saved field `FRTrack.drive`, the
  joint's name): a turning joint – its radius typed (`drive_radius`) or **From wheel** (the selected wheel's), or none
  needed when it turns one of the track's own wheels –, or a cable's pay-out (direction read from the cable, derived
  `drive_flip`). Empty = the track's own speed joint, which stays. Add a Run motor step goes on the followed joint.
- Tour stops `hose_clash` and `track_drive` (sets flex_avoid and tracks `changed=`), PC-check lines
  `motion.hose_clash` and `motion.track_drive`, function entries `animation.clash_hoses` and `machines.track_drive`,
  guide sections `clash-hoses` and `track-drive`, two guide pictures, compat fields (choice: `check_hoses`, `drive`,
  `drive_radius`; derived: `drive_flip`; `FRClash.hoses` gone).
- Tests: `tests/test_tracks_drive.py` (5), `test_flex_avoid_independent.py` (every hose listed, none with the tick
  off), real-app `tools/ui_test_track_drive.py` (23 checks, group tour).

**Tested and measured** (4-core web machine):
- Stress model (11,228 parts, draft, 10 s animation, 251 moments), 3 hoses drawn between moving and standing parts
  (one 39 m long across the deck): clash check **17.6 s** with Check hoses off, **34.0 s** on – the hoses' part
  **14.5 s**, 1,715 parts near a hose, 14,388 part-moment tests; 49 hose rows.
- Avoid test model: HOSE x BLOCK, frames 31–76, 84 mm; the hoses' part 0.02 s. Belt on its motor: off by 0.000 mm.
- Locally: test_tracks_drive 5, test_tracks + independent 61, flex_avoid + independent 57 (1 xfail), test_tour_clash 63,
  the tour's new stops, real-app trackdrive 23/23, PC-check lines both OK.

**Runs:** 3 full runs – the first cancelled by my own push (a tour stop's title was too long for the side panel),
the second red (tour versions not recorded after that title change; PC-check lines dated with the claimed version
instead of today's), the third green (131 min while GitHub was busy). After the claim (0.2.374, waited ~5 h behind
other claims): the merge of main settled a conflict in the CI count files by hand, so the catch-up ran as a full run –
green (36 min); main's run (docs mode) published 0.2.374 and the update check passed. No subagents.

**Owner's check** (on your PC, after the update): 1. Help > Make test tour project, open it. 2. Test tour > "A belt
that follows a motor" > Go: the belt runs round with the motor, pulley A turns with it. 3. Test tour > "A hose in the
clash check" > Go: the clash list shows HOSE × BLOCK. 4. In 6 Animation > Clash check, untick Check hoses and press
Check for clashes: the row is gone.

**Open points / follow-up tasks:**
- Every hose is now checked: the private vessel kit's demo may list new hose rows – the lead may ask the owner to run
  the private workflow by hand.
- Long hoses on big models cost time (a 39 m hose ~5 s of the 14.5 s); a finer near test (per frame) could follow.
- Locally the tour stop `import_again` failed once because the user import cache held a newer copy of the crane
  made by the `leave_out` stop (cylinder left out); a fresh cache passed. Not changed here.
