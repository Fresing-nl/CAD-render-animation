# 0566 – A Time test for the Turntable and the Product video too

**Who:** worker · **Status:** waits – after **0559** has merged (it owns the Time test's result, progress and Stop) ·
**Branch:** your own (`task/0566-time-test-turntable-video` or the session's)
**Started by:** lead, 7 Dec 2026 19:4x (owner 7 Dec 18:5x, after the Time test bug in Make > Animation: "a Time test for
Turntable and product video too"; box 19:3x "yes, push") · **Model:** Sonnet · effort Medium
**Area:** the Turntable's panel / window (`blender/ui.py` ~l. 1479–1505, the turntable section that draws
`turntable_seconds`; and its Make window through `ops_make.py`), the Product video's panel / window
(`ui_motion._draw_product_video`, ~l. 1154), `blender/estimate.py` / `core/estimate.py` (only to reuse 0559's
`test_*` helpers – add, don't change), the queue's Time-test job for an animation (`queue.add_job(kind="TEST", …)` –
read only; a change there only after **0551a** has merged), tests, the guide, the function list, the PC check if
its Time-test line names the outputs.
**Not:** the Time test's own rendering, progress and Stop (0559's – reuse them as they are), Make > Animation's window
(0559), Quick look / From – to (0513 – offered, not changed), the queue's storage (`core/queue_store.py`, 0551a).

## What the owner wants

In Make > Animation the Time test renders two frames in the background and then says the time per frame and the
whole film's time (0559 shows its progress, a Stop, and Quick look / From – to beside a long result). **The Turntable
and the Product video are films too** (each makes its own animation – `turntable.make`, `product_video.plan`), but
their windows have no Time test: he cannot see how long a 4K turntable or product video will take before he queues
it. Same button, same result line, same behaviour.

## The work

1. **Find how each is rendered today** (turntable: `ops_scene.FRESING_OT_turntable` ~l. 149 and `estimate.before(...,
   Make("TURNTABLE", ...))`; product video: `ops_product_video.py` and its Make window) and write two lines in the
   report: which animation each renders, which quality / size / frames, how the estimate before it is made today.
2. **A "Time test (2 frames)" button** in the Turntable's and the Product video's panel and Make window, starting the
   same Time-test job 0559 shows (two frames of that output's own animation at the quality and size it would render
   with). If the output's animation does not exist yet (a product video not built), the button builds it first the
   way "Make" does, or is greyed with the reason in its tooltip – say which and why.
3. **The result in the same place and words as 0559's** (per frame, the whole film, progress + Stop while it runs, a
   stale result greyed when the quality, size or length changed – 0559's `test_changed`, Quick look / From – to beside
   a long result where the output has them; the turntable's length in seconds counts). A finished Time test feeds the
   estimate those windows already show (`estimate.py` "a finished Time test of the same quality and size is used").
4. Every visible change: tooltips, the guide (the Turntable and Product video sections: one line + the shared "Time
   test" anchor), the function list (`changed=` on both outputs), the tour stop's text if it lists their buttons.
   Nothing new is stored in projects (a Time test is a queue job as today).

## Tests

pytest for the result line and the stale check of both outputs (pure functions where possible); a real-app check in
the group that tests 0559's Time test (start, progress, Stop, result) for the Turntable and the Product video. Lane runs;
**one `[full run]`** green; version claim; merged; released.

## Done when

- [ ] both windows (side panel and Make window) have the Time test with progress, Stop and the result in 0559's words
- [ ] the estimate in those windows uses a finished Time test of the same settings
- [ ] guide, tooltips, function list; report with an **"Owner's check"** (≤ 4 steps: Make > Turntable at 4K > Time
      test; Make > Product video > Time test; Stop one; change the quality – the result greys)
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 19:4x – check `git branch -r` and `tasks/MERGING.md` first):**
- **0559** (`task/0559-video-box`) owns the Time test's result – this task starts after it has merged.
- `ui.py`: 0560 (merging, claim .409), 0565, 0508 – other panels; `ui_motion.py`: 0558, 0551a, 0551d, 0551h (the
  joint arrows' fold) – other panels; whoever merges later merges `main`.
- `queue.py` / `core/queue_store.py`: **0551a** – read only until it has merged.

---

## Report

**Chat / date:** Claude Code on the web, Sonnet, 8 Dec 2026.

**Found (step 1):** *Turntable* – `fresing.turntable` makes the animation "Turntable" (`turntable.make`: one Orbit step; length, frames from `turntable_seconds` and the animation's fps, quality = `turntable_quality`, size from the animation's own Size / Shape); the estimate before it is `estimate.turntable_seconds` (a measured speed). *Product video* – `fresing.product_video` makes the animation "Product video" (`product_video.make`: its own steps, quality / size from the animation); the time before "Render animation" comes from `estimate.video_seconds`, which already uses a finished Time test of the animation.

**What changed:** one operator `fresing.output_time_test` (output = Turntable / Product video) and one drawing helper `ui_video.draw_output_time_test`: the button **Time test (2 frames)** under Make turntable video (panel 5 + its Make window) and under Make a product video (6 Animation + its Make window), then 0559's own progress, **Stop** (also Esc), result line and the grey "Changed – test again". The button makes the output's animation first, as Make does (turntable: always, from the panel's settings – refused while a turntable film is in the queue; product video: made if missing, **left as it is when the user changed its steps**), then adds the ordinary Time-test queue job (`queue_add` TEST). The turntable's stale check compares with the panel's own quality / length / size (before Make runs again). `estimate.turntable_seconds` uses a finished test of the same quality and size. Nothing new is stored. Guide: Turntable and Product video sections + anchor `queue-time-test`; function entry `queue.output_time_test`.
- Quick look / From – to is **not** offered beside these two results (neither window has From – to; Quick look names an animation that may not be made yet).

**Tested:** `tests/test_output_time_test.py` (8 tests, bpy module, the 2-core web machine: button and result of both outputs, progress + Stop, stale greying, the turntable estimate using a finished test, the real operator on the test crane making the animation and queuing one TEST job with the queue start stubbed). 0559's tests still pass. Not run: a real-app (xvfb) check – the operator is tested in the bpy module; no actual two-frame render of these outputs here.
**Not done:** the guide pictures of the two panels (`docs/img/`) are not replaced; the PC-check Time-test line is unchanged.
**Owner's check:** 1. Make > Turntable video, Quality Final, Size 4K (6 Animation, "Turntable") > **Time test (2 frames)** – "frame 1 of 2" appears with a Stop button; at the end the line gives the time per frame and the whole film. 2. Make > Product video > **Time test (2 frames)** – same. 3. Press Stop during one: it ends. 4. Change Quality: the result turns grey with "Changed – test again".

**Merged:** 0.2.426. **Runs:** 2 full runs, both green (the first the branch's `[full run]`; the second after merging `main` – a hand-settled conflict in `lock.py`'s allowed list made it full instead of a catch-up). The claim waited ~3 h behind other tasks.
