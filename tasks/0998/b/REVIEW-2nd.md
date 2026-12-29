# 0998b – Queue, files and server · 29 Dec 2026

**Verdict – faults need follow-up.** A copied project can take frames from two films and keep them as one. Reviewed main `6390e1a5c` (0.2.725) on Linux. Paths below start in `fresing_render/`.

## Faults

1. **0952 × 0937/0964 – the old folder can change while frames come across.** Use two folders `first/old_job1` and `second/new_job1`, both stamped A by `queue.keep_frames`. Put `render_farm.png(1)` and `png(2)` in the first as frames 1 and 2. Call `bring_frames` for job1 with first in dirs, second as out_dir, stamp A and range 1–2. In its first progress callback let the original project run `keep_frames` with stamp B on the old folder and write PNGs 9 and 10 there. The copy took **1 and 10 under stamp A**. `broken_frames` at 4 × 4 found no fault and the next A run kept both. `blender/queue.py:3415–3439` checks the source stamp once before the loop. I controlled the order through the callback.

2. **0952 – damage in an old folder blocks a new render.** In the same example replace the old `fingerprint.txt` with one byte FF and request frames 1–3. Even with no third picture there, `bring_frames` raised `UnicodeDecodeError`. `blender/queue.py:3423–3429` only catches OS errors. The same read in `keep_frames` is at lines 3392–3396.
