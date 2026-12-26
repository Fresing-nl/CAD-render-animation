# 0667 – animation lane (0480d–j, 0551b, 0559, 0566): findings

Reviewer agent "anim", 14 Dec 2026, 4-core web machine, Blender 5.2.3 as a Python module and the real app under xvfb. Line
numbers on today's `main` (app 0.2.523). Proofs and what they printed: `proofs/README.md` – each proof asserts what goes
wrong today, so a fix makes it fail (the worker re-ran three: 4 passed = the faults still there).

#### 0480f play an exploded view (0.2.392)
1. **W / L** `blender/xviews.py:766–782`: `show_view` makes the saved scene's view the active one through
   `exploded_views_index`, whose update (`props.py:5727` `_xv_clicked`) is 0480g's `refuse` (`xview_client.py:103–134`): in
   the Client view the index is put back and `show` shows **the other view** at the scene's %. Crane, views A (Levels) and
   B (Radial), scene "B at 60": Full access → B; Client view ("Use scene" is allowed there) → **A at 60 %, 1.30 m from B's
   places, no warning**. The Turntable (allowed there too) goes through the same `show_view` (reading). **Proven**
   (`proofs/test_client_use_scene_view.py`).
2. **O (pre-baseline)** `blender/props.py:647–656`: `_renamer("xview")` reads the old name from `_old_name`, which only a
   name set since 0.2.392 stamps: a view made by 0.2.391 or older loses every user at its FIRST rename (an Explode to view
   step, an "Ends in", the turntable's view keep "Old view"; Build: "the exploded view 'Old view' is gone"). Allowed
   before the baseline; the fix is small (stamp `_old_name` at load). **Proven** (`proofs/test_old_view_rename.py`).
3. **S** `blender/props.py:2042–2049`: the step's From / To % (and `turntable_xview_shown`, `FRShot.xview_shown`) are
   sliders with `update=`: each drag step re-evaluates the whole scene – 6 / 99 / 245 ms at 1k / 11k / 25k objects.
   **Proven** (`proofs/drag_step_cost.py`). **0585g's files.**

Checked and fine: XVIEW appended as 16; keys only on pieces that move; a deleted view says so; a 0.2.391 project opens,
builds and plays its old view in a new step (`proofs/test_old_391_opens.py`); a model update then Build gives the same
places at every frame (`proofs/test_update_then_build.py`); the 7 fields recorded.

#### 0480d the animation's steps as bars on the time line (0.2.401)
4. **S** `blender/ops_anim_bars.py:84–91`: `Drag.to` (every mouse move) writes `FRAnimBlock.start` / `duration`, fields with
   `update=_anim_block_timing` (`props.py:1645–1650`): one drag step 2.8–5.8 ms at 1k objects, **64–76 ms at 11k,
   158–244 ms at 25k** (the raw write 0.0 ms). 0480d measured only the drawing. **Proven** (`proofs/drag_step_cost.py`).
   **0585g's files** (`props.py`, `animation.timing_changed`).

Checked and fine: the drag modal swallows keys while held and is one undo step; refused in the Client view; the hover
operator changes nothing; `anim_bars` recorded.

#### 0480i a realistic take-apart (0.2.402)
5. **U** `blender/freeways.py:331–381`: `fresing.xv_realistic` is a modal with the `UNDO` flag that passes every key but Esc
   through and writes the view's places when it ends – the 0565 pattern. Real app: Mark 1–3, Explode (the job on the
   spindle), Ctrl+Z twice while it ran: the 2nd undid Mark 3, the job placed 11 pieces on the Mark-2 state and pushed its
   own step – **Mark 3 lost**. No crash. The job runs from 150 pieces up. **Proven in the real app**
   (`proofs/ui_undo_anim.py`).

Checked and fine: REALISTIC appended (6); the 5 row fields recorded; plays round by round, also after a model update.

#### 0559 the Video box: Time test with progress and Stop (0.2.411)
6. **M** no `changed="0.2.411"` on `queue.time_test` / `animation.finish_in_view` (What's new does not list the progress,
   Stop, Quick look offer or the card choice Still); no PC-check line or tour stop (the report says so). Reading.

Checked and fine: `STILL` appended as 3; `test_changed` / `test_is_long` / `test_progress` by hand; Esc's poll.

#### 0480g exploded views as sliders in the Client view and on the 3D page (0.2.420)
7. **W / L** = #1 (the lock's `refuse` undoes `show_view`'s index). Proven.
8. **M** `core/functions/motion.py:78–81` `motion.xview_sliders` names no tour stop and no PC-check line (only the real-app
   test `clientkeys`). Reading.

Checked and fine (0551 0480c #3): with the real lock every field of the window is put back (`tests/test_xview_client.py`, 7
passed); the page drawn disabled; `xv_explode` / `xv_window` refused; the slider stores nothing.

#### 0566 a Time test for the Turntable and the Product video (0.2.426)
9. **L** `blender/ops_scene.py:207, 232`: `fresing.output_time_test` is allowed in the Client view ("changes nothing in the
   model"), but its PRODUCT branch runs `product_video.make` – Make a product video itself is refused there. Client view,
   Time test of the Product video: a new animation (0 → 1) and a new camera (26 → 27 objects) in the locked project.
   **Proven** (`proofs/test_time_test_product.py`).
10. **W** `blender/product_video.py:384–395`: "steps you changed are kept" – `_sig` compares only kind / name / joint / pose
    / camera mode / target / on / start / duration / angle / distance / camera: a changed easing, an Assembly sequence's
    direction / order / distance, a camera's look or a fade colour is not seen, and the Time test makes the video again
    over it (Motion SMOOTH → back to LINEAR). **Proven** (`proofs/test_time_test_product.py`).
11. **T** `tests/test_output_time_test.py:166` checks "the user's own change" only for a duration, which `_sig` holds – it
    passes with #10 present. Reading.

Checked and fine: the Turntable branch makes the turntable as Make does; the stale check compares the panel's own settings.

#### 0551b exploded views keep their places, faster (0.2.432)
No findings of its own. 0551's 0480c findings re-run with 0551's own proof (`proofs/test_0551_rerun.py`): **#1 fixed**
(0.0 m, was 2.06 m), **#2 fixed** (0.0 m off CAD, was 2.69 m), **#3 fixed** by 0480g (real lock), **#4 fixed** (1 overlay
build in 10 drag steps, was 10), #5 fixed by 0551b's measured 0.005 / 0.04 s (reading), **#6 fixed** (BASE's hand move
kept); #7 / #8 reading, `tests/test_xviews_fixes.py` 10 passed.

#### 0480e ready-made steps (0.2.444)
12. **K** `blender/ops_anim_presets.py:82–89`: Take apart · hold · back's Put together starts "At a time" (2 s after the
    take-apart as made); stretch the take-apart (Time per part, its bar) and Put together starts while parts still fly
    out, with no warning. Chosen on purpose by the task; a word in the step's box or "after above + gap" would keep the
    hold. Reading.

Checked and fine: one Ctrl+Z after each of the five entries (real app, 5/5); refused in the Client view; after a model
update the steps keep their view and target.

#### 0480h trail lines on an exploded view (0.2.448)
13. **S** `blender/props.py:5800–5815`: Width (slider) and Colour (picker) have `update=_xv_trail_changed`: each drag step
    5 / 69–77 / 182–248 ms at 1k / 11k / 25k objects; the callback only redraws. **Proven** (`proofs/drag_step_cost.py`).
14. **W** `blender/ops_xviews.py:131–143`: Duplicate drops the trail lines (on, dashed, width, colour) and 0480j's Unscrew
    choice: a red dashed view with unscrew Off → the copy has no lines, unscrew "As the kind says". **Proven**
    (`proofs/test_xv_duplicate.py`).
15. **M** no function entry, tour stop or PC-check line of its own and no `changed="0.2.448"`. Reading.

Checked and fine: the four fields recorded; the lines object exists only while a render runs.

#### 0480j screws and nuts unscrew (0.2.449)
16. **W** `blender/xviews.py:400–411` `_measure` takes the "thread diameter" from `fr_axes`, which holds the line's LARGEST
    radius (CLAUDE.md, task 0608; a face's own radius is `fr_axis_radii`): M8x30 cap screw reads **13 mm** (its head), KM 5
    locknut **38 mm**. A fastener named without a size ("SOCKET HEAD CAP SCREW", "LOCK NUT") gets a bigger size's pitch:
    **2.0 mm** instead of 1.25, **4.0 mm / 1.75 turns** instead of 1.5 mm / 4.67. **Proven** (`proofs/test_unscrew_diameter.py`).
17. **K** `blender/animation.py:2533` `xview_step` reuses the piece counter for a turning screw's key count:
    `XVIEW_STATS["pieces"]` (read by the PC-check line `anim.xview` and tests) says 65 where 11 objects are keyed. **Proven**
    (`proofs/test_xview_stats_pieces.py`). **0585g's files.**
18. **K** `core/unscrew.py:176–183` `words`: "2 screws and nuts turn out" for two nuts. Reading.

Checked and fine: right-hand turn direction (measured); the pitches, the cap of 8 turns and left-hand words (table);
`unscrew_mode` 0–2 recorded; the setter refuses under the lock.

## Extra checks
- Client view: the window changes nothing under the real lock (0551 #3 fixed); still through: #1 and #9.
- Ctrl+Z: ready-made 5/5; step-bar drag swallows keys; Time test job and Stop are queue operators; the realistic job
  passes Ctrl+Z through (#5); the Client view's ▶ plays from a timer and stores nothing (reading).
- Big model: #3, #4, #13 – the same `update=` floor as the lead reviewer's 0572b #4.
- Model update with an exploded view and ready-made steps, then Build: no warning, settings kept, the trolley's places
  at 7 frames identical. Old project (0.2.391): opens, builds; only #2. The 3D page's slider: not re-run (0480g / 0480j
  compare page and app within 0.5 mm in their own tests). Saved fields: 17 checked by name, enums only appended.

Hand numbers (`core/unscrew.thread_of` / `angle`: turns = threaded length / pitch, capped at 8; angle = 360° × frac(turns ×
share), negative for left-hand):

| Case | App | Hand |
| --- | --- | --- |
| ISO 4762 M8x30 | 1.25 mm, 8 turns (24 capped), 0° at 50 % | 30 / 1.25 = 24 → 8; 4.0 turns → 0° |
| SKF KM 5 M25x1.5, 7 mm high | 1.5 mm, 4.667 turns, 120° at 50 % | 7 / 1.5 = 4.667; 2.333 → 120° |
| ISO 4032 M16 nut, 13 mm | 2.0 mm, 6.5 turns, 90° at 50 % | 13 / 2 = 6.5; 3.25 → 90° |
| Nut M20 LH, 16 mm | 2.5 mm, 6.4 turns, −72° at 50 % | 16 / 2.5 = 6.4; 3.2 → −72° |
| Set screw M6x10 | 1.0 mm, 8 turns (10 capped) | 10 → 8 |
| Spindle screw at 1/32 of its way (real) | 90.0° about +Z, moved +Z | 8 / 32 = 0.25 turn, right-hand |
| Ready-made Explode · hold · back | 3 steps, 8 s | 3 + 2 + 3 |
| Ready-made Take apart · hold · back, trolley (2 parts) | 2 + 2 + 2 = 6 s; Put together at 12.0 s "At" | 1 s a part × 2 each way, hold 2 s |
| Time test "too long" (0559) | per frame × frames > 1,800 s | 25 s × 90 = 2,250 s → long |

## Fix rows

| Fix task | Files | Findings | Model · effort |
| --- | --- | --- | --- |
| Exploded views × Client view and saved scenes | `blender/xviews.py` (`show_view` past the lock's refuse; `_measure` from `fr_axis_radii`), `blender/xview_client.py`, `blender/ops_xviews.py` (Duplicate), `core/unscrew.py` (`words`), `blender/props.py` (`_renamer` fallback; trail fields' `update=`) | 1/7, 2, 13, 14, 16, 18 | Opus · Medium |
| Realistic job undo | `blender/freeways.py` (`xv_realistic`: swallow Ctrl+Z while it runs, or no `UNDO` flag + a push at the end) | 5 | Sonnet · Medium |
| Time test of the outputs | `blender/ops_scene.py` (PRODUCT branch under the lock), `blender/product_video.py` (`_sig` over every saved field of a step), `tests/test_output_time_test.py` | 9, 10, 11 | Sonnet · Medium |
| Animation fields on big models | `blender/ops_anim_bars.py` (raw writes while dragging, the update at release), `blender/props.py` FRAnimBlock start / duration / xview_from / xview_to, `blender/animation.py` (`xview_step`'s counter) – **after 0585g** | 3, 4, 17 | Opus · Medium |
| Missing entries | `core/functions/*.py` (stamps for 0559 / 0480h, a trail-lines entry), a tour stop and PC-check line for the Client view's slider and the trail lines | 6, 8, 15 | Sonnet · Low |
| Words only | `blender/ops_anim_presets.py` / guide: the hold of Take apart · hold · back | 12 | Sonnet · Low |
