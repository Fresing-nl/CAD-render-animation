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
