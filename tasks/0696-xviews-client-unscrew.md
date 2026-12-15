# 0696 – Exploded views × the Client view and unscrew; Build skips an untouched reset

**Who:** worker · **Status:** done (0.2.540) · **Branch:** `claude/cad-render-animation-0696-rz4n9v`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/xviews.py` (incl. G3: `reset` returns at once when no piece moved), `blender/xview_client.py`, `blender/ops_xviews.py`, `core/unscrew.py`, tests
**Not:** `animation.py` (0694 / 0697 – the call in `animation._bake` stays)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row D – anim 1/7, 14, 16, 18
- `tasks/0669-big-model-numbers-round-2.md` – G3 (−1.7 s off every Build at 100k)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each of row D with a failing test first.
4. G3: `reset` returns before `model(scene)` when `_S["touched"]` is empty; measure a Build at 25k.

## Done when

- Build time before / after at 25k (100k if the session has room)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0696.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed** (`blender/xviews.py`, `xview_client.py`, `ops_xviews.py`, `core/unscrew.py`):
- **anim #1/7 – fixed.** `xviews.show_view` under the Client view's lock shows the scene's (or turntable's) own view with
  `show(view=)` – as the lock's sliders do – and never sets `exploded_views_index` (whose update is the lock's `refuse`,
  which put it back so the *active* view stood at the scene's %). `xview_client.shown_by_app` marks the lock's snapshot
  "moved", so Unlock puts the model back. Test: crane, views A (Levels) / B (Radial), scene "B at 60", Client view, Use →
  B's places within 1e-4 m (was 1.30 m off), the active index unchanged, after the lock off the CAD places again.
- **anim #14 – fixed.** Duplicate copies every stored field of the view and of each row through `bl_rna` (`_copy_fields`;
  skips the name, collections and the get/set `unscrew`), so a field added later is copied too. Test: trail on, dashed,
  2.5, red, Unscrew Off all on the copy.
- **anim #16 – fixed.** `_measure` takes the thread from the fastener's own round faces on its axis line
  (`fr_axis_radii`, task 0608), the smallest; the line's radius only when the mesh has no own radii. M8x30 cap screw
  13 → **8.0 mm**, KM 5 locknut 38 → **25.0 mm**. Named without a size: "SOCKET HEAD CAP SCREW" pitch 2.0 → **1.25 mm**;
  "LOCK NUT" 4.0 → **3.0 mm** (the coarse pitch nearest Ø25 – a fine 1.5 mm cannot be known without a size in the name;
  with its sized name it stays 1.5 mm).
- **anim #18 – fixed.** `unscrew.words(n, capped, nuts=)` counts screws and nuts apart ("4 screws and 1 nut turn out",
  "2 nuts turn out"); `Thread.nut` added (a plain field, not saved). `test_unscrew_blender.py`'s expected line updated.
- **G3 – fixed.** `xviews.reset` returns before `model(scene)` when `_S["touched"]` is empty (the call in
  `animation._bake` stays). **Measured** on the 4-core web machine, bpy module, ship 25k (24,913 objects, Draft), one
  slide-joint step, Build twice each way: **before 2.43 / 2.69 s, after 2.14 / 2.44 s**; the reset alone **0.20–0.22 s →
  0.0 s**. 100k not measured (an import there is ~5 min and ~6 GB; study 0669 measured that reset at 1.7 s).

**Tests:** `tests/test_xviews_0696.py` (4, Blender module) + `test_unscrew.py::test_words_count_screws_and_nuts_apart`;
all 6 (with the changed `test_unscrew_blender` line) fail on `main`'s code (stashed) and pass now. The neighbours –
`test_xview*`, `test_xviews*`, `test_anim_xview`, `test_freeways*`, `test_web3d_xview_blender` – 111 passed locally;
`test_functions`, `test_user_guide` 48 passed.

**What the owner sees:** guide `010-layout.md` (Client view: Use scene / turntable show the scene's view),
`090-motion/100-exploded-views.md` (the thread measured from the shank / bore, never the head); function entries
`poses.exploded_views`, `poses.unscrew`, `motion.xview_sliders` `changed="next"`; `changes/0696.md`. No new PC-check
line or tour stop (no new function; the existing `motion.realistic` / `bolts_unscrew` cover unscrewing).

**Runs:** 2 – the `[full run]` 49322931971 green at once (152 jobs, waited ~1.5 h for runners); the land run
49389115339 (it ran full, 153 jobs) red in two real-app pieces outside this change – `liftdrawing` (6 passes vs 4, the
known runner-speed flake) and `ui_test_move.py` ("Lock it again in the top left", 26/27) – "Re-run failed jobs" green.
Version 0.2.540; no lane run (the whole change was tested locally first, then pushed once with `[full run]`).

**Open:** the review's proofs in `tasks/0667/anim/proofs/` that assert the fault (`test_client_use_scene_view.py`,
`test_xv_duplicate.py`) now fail – as their README says a fix makes them. Not mine: anim #2, #3, #13 (rows F / props),
#5, #9–#11, #17 (other rows).
