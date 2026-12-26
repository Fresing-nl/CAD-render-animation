# 0551e – Camera view labels fast on big models; the e-mail clip asks first and works in the Client view

**Who:** worker · **Status:** open – can start (brief 7 Dec) · **Branch:** `task/0551e-overlay-email-clip`
**Started by:** lead, 7 Dec 2026 00:5x (review 0551, section "0514 labels before the video + e-mail clip (0.2.384)")
· **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/finish_view.py`, `callouts.py` (only to take a kept `boxes`), `ops_video.py`
(`FRESING_OT_email_clip`'s `invoke` / `execute`), `email_clip.py`, **one line in `lock.py` `ALLOWED`** (0476a also
changes `lock.py` – your line last; whoever merges second merges `main` first), their tests.
**Not:** `queue.py` (0516's now): finding 0514 #4 (`encode_mp4`'s `buffersize` 7,000 – Blender clamps to 2,000) goes to
the queue-safety task 0551a. `core/part_boxes` or any whole-scene pass outside the camera view.

## Why

Review 0551 measured that with labels on, the camera view re-reads every object's box at every played frame, drag step
or selection – 150–200 ms on the 11,000-part stress model, about 5 pictures a second. That breaks the owner's big-model
rule (an action touches only the parts it affects or that are near, owner 1 Dec). And the e-mail clip – made for the
sales user – changes the project before its "this takes N minutes" question and is refused in the Client view, the very
place it was made for.

## The findings (from `tasks/0551-review-378-389.md`, "#### 0514 …")

1. **S** `finish_view.py:70` (`_labels`) calls `callouts.draws_at()` without `boxes`: `model_outline` builds
   `PartBoxes(scene)` (a loop over every object's `bound_box`) whenever the key (frame + depsgraph generation) changes.
   Measured with `tasks/0551/proofs/pb.py`: 150–200 ms on 11,000 objects.
   **Fix:** keep one `PartBoxes` for the camera view and update only the objects that moved since the last draw
   (depsgraph updates with `is_updated_transform` / `is_updated_geometry`, or the animated objects of the built film –
   whichever 0482 / 0498's big-model code already offers: reuse it, don't write a second one). A frame where nothing
   moved reads no boxes at all.
2. **U** `ops_video.py:249–255`: `invoke` runs `email_clip.make()` (animation, camera, saved scene; `clear_keys` takes
   the film's Build off) **before** `estimate.before()`; a cancel at its question leaves it all, with no undo step.
   **Fix:** ask first (estimate from the clip's length and the render settings, without making anything), make only
   after the yes; or make it inside one undo step and take it back on a cancel – say which.
3. **L** `fresing.email_clip` is not in `lock.ALLOWED` (turntable, queue_add, queue_start are): refused in the Client
   view. **Fix:** allow it **only if it leaves the customer's project as it was** apart from the clip's own animation /
   camera / saved scene (the same as the turntable): it must not take the film's Build off or change any key of the
   film. If "Start of my film" cannot work without touching the film, make that mode work on a copy, or keep it refused
   in the Client view with one plain line ("In the Client view the clip turns round the model – the start of the film
   needs the full app") and allow "Turn round". Test both.

## Do

1. Tests that fail before: (1) a count of `bound_box` reads per played frame on a 2,000-object test scene with labels on
   (0 when nothing moved, only the moved ones otherwise); (2) cancel at the question → the scene's animations, cameras,
   saved scenes and the film's Build unchanged; (3) Client view on → the clip is made, and a field-by-field compare of
   the project before / after shows only the clip's own new data.
2. Measure before / after on the stress model (`tools/make_test_*` / the PC-check Stress set-up, web machine): ms per
   played frame in the camera view with labels on. **Target ≤ 10 ms** (report what you get).
3. The guide's e-mail clip line: say it works in the Client view (and which mode, if only one). PC-check line
   `video.email_clip`: add the Client-view case if it fits its check.

## Done when

- [ ] the three tests fail before / pass after; the stress numbers in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (a big model, labels on, play in the camera view – smooth; Client view → Make > E-mail clip works and the film is
      unchanged)
- [ ] TASKS.md: this row done

**Running beside it now (lead 7 Dec 00:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging / green: **0526** (holds the claim: `material_picker.py`, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`,
  `ui.py`) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – retaking pictures with bigger node pictures, then the claim
- in their full runs: **0476a** (new `part_show` files; `joint_show.py`, `lock.py`, `prefs.py`, `ui_settings.py`) ·
  **0516** (`queue.py`, `core/queue_store.py`, `queue_runner.py`, `render.py`, `props.py`, `ops_web3d.py`, `web3d.py`,
  `web3d_env.py`, `ui_web3d.py`, `core/customer.py`) · **0524** (`copy.py`, `ops_copy.py`, `clip_file.py`) · **0512** (new
  `travel_check` files, `form_window.py`, `quiet.py`, one call in `ops_web3d.py`) · **0480f** (`animation.py`,
  `ops_motion.py`, `states.py`, `sequence.py`, `turntable.py`, `ui.py`, `ui_motion.py`, `xviews.py`, `props.py`) ·
  **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks / welds /
  import / house / clash / measure files, `ui_xviews.py`, `ops_place.py`, `ops_camera_path.py`)
- no code pushed yet: **0508** (`material_picker.py`, `core/libraries.py`, `blender/libraries.py`, `world.py`) ·
  **0532b** (`blender/paths.py`, `core/paths.py`, `tools/make_test_lay.py`) · **0480d** (new `anim_bars.py`; reads
  `animation.py`) · **0480i** (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py`, `props.py`) · studies
  **0550, 0552, 0553** (`tasks/` only)
- this wave (briefed 7 Dec 00:5x): **0551e** (`finish_view.py`, `ops_video.py`, `email_clip.py`, one line in `lock.py`)
  · **0551f** (`gear_pictures.py`, `core/lifting_pictures.py`) · **0404** (`core/sea.py`, new `core/sea_detail.py`,
  `surroundings.py` water / foam, `sea_settings.py`, `ui_sea.py`, `ops_sea.py`, `core/sea_types.py`) · **0350c**
  (`surroundings.py` `refresh_view_cuts` only, `handlers.py` its call, `sea_view_cut.py` the old-group finder,
  `tests/test_sea_view_cut.py`)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Sonnet), 7 Dec 2026

**What changed:**
- Camera view labels (`finish_view.py`, `callouts.py`, `video.py`): `PartBoxes` is kept between frames (read again only when
  the object count or a mesh changes) and keeps each part's world corners, working out only parts whose matrix changed;
  the camera view no longer builds the still's labels a second time through `finishing_for_still(labels=False)`.
- E-mail clip (`ops_video.py`, `estimate.py` new Make kind "EMAIL" / `email_seconds`, `email_clip.py`): the time question
  comes first, nothing is made before the answer (a cancel leaves the project as it was).
- Client view (`lock.py` ALLOWED, `email_clip.make(keep_build=True)`): "Turn round the model" works and leaves the film's
  Build and keys as they were; "Start of my film" needs the Build taken off, so it says "In the Client view the clip turns
  round the model – the start of the film needs the full app". Guide line + PC-check line (Client view allowed).

**Tested and measured** (web machine, 4 cores, bpy module, 11,000-object scene, one label):
ms per played frame in the camera view: **426 ms → 9.1 ms** (first frame ~200 ms, the one-time box read). Three new tests
failed before and pass now (boxes read once; cancel at the question; Client view clip with a field compare of film /
keys / blocks) + one for kept corners after a move and a hide. 92 local tests green. Runs: lane 1 red (my comment in the
lock list swallowed two entries), lane 2 red (two UI tests – lead motions drop-down, quiet header – flaky, green on re-run),
lane 3 green, `[full run]` green (run 47834470068, 54 min).

**Owner's check:** open a big model, switch labels on, play in the camera view – smooth. Switch to the Client view →
Make > E-mail clip → Turn round works, and the film in 6 Animation is unchanged.

**Open points / follow-up tasks:** the two flaky UI tests (lead motions click, quiet header redo panel) failed once each
on lane runs of this branch with no related change.
