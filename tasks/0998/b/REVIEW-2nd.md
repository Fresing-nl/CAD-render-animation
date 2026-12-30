# 0998b – Queue, files and server · 29 Dec 2026

**Verdict – faults need follow-up.** A copied project can take frames from two films and keep them as one. Reviewed main `6390e1a5c` (0.2.725) on Linux. Paths below start in `fresing_render/`.

## Faults

1. **0945 × 0952 – the server receives pictures from an earlier project folder outside the requested range.** In `tests/test_render_server_0945.py` use Place and `make_queue` with piece [1, 2], dirs [archive]. In archive/old_job1 put fingerprint.txt saying “superseded” and frame_0765.png made with `png(7)`. Call `Sender.send()`. After over.json, the local server had **frame 765 byte for byte** under out/job1/old_job1. Even the stand-in’s full film ends at 12. `core/queue_store.py:562–581` finds every stamped job folder. `server/sender.py:302–324` uploads its frames before checking whether the film needs them. Changing output folder can send old work along with the new.

2. **0957 × 0939 – making the plate thicker makes the bolt warning disappear.** Use `tests/test_parts_guide.py:65–108` and type M30. Scale PEDESTAL only along Z about its own origin, transform both points of HOLE_RAY with it. The four vertical **26 mm** holes keep the same XY diameter. At Z scale 1 the hand warns, at 2 it calls them 32.76 mm, at 2.2 both preview and placement accept four M30 bolts without warning. The lesson still says 26 mm, choose M24 or smaller. `blender/parts_put.py:210–223` multiplies diameter by the cube root of the volume scale. The STEP placement check correctly refuses that transform (`blender/ops_parts_own.py:404–408`).

3. **0937 × 0964 – changing the render UV map mixes old and new frames.** Use the six-frame crane of `tests/test_film_stamp_0964.py:49–117` with the red chequered board. Before saving, add a second UV map with every loop at (0.18, 0.05), keep UVMap active for rendering. Stop after three frames. Reopen, select the second map for rendering and resume. Only 4–6 rendered. Against a fresh run, **491, 547, 588, 0, 0, 0 pixels** differed in the six 32 × 32 images, up to 178/255. `blender/film_stamp.py:308–313,331–351` reads both maps’ coordinates but misses which one the texture uses.

4. **0952 – Current view silently follows an edited drive.** Use `tests/test_drive_app.py`’s trolley on a flat pad with the crane moved 50 m away. Build a glide (0,0) → (12,0) m. Queue Current view at frame 266. Clear keys, use `drive.write` to change the end to (0,12), rebuild, save a queue copy and run `tests/test_queue_view_0952.py`’s `queued`. No Build warnings. At the render call the trolley was **17 m away**, at (0,12). Only “Rendering image”, no change warning. `blender/states.py:990–1003,1034–1050` compares joint values and free moves. This drive passes. `blender/queue.py:2869–2876` then skips the warning promised in guide 120, lines 51–56.

5. **0938 – coupling loses the trailer’s return to view.** Start `tests/test_vehicle_combos_keep.py:48–50` with tractor and one-mesh semi_flat. Key trailer hide_render true at 1, false at 11. Couple at 1. At 11 the new empty correctly reads false but **all nine meshes remain hidden**. `blender/vehicle_combos.py:317,331–335,350–377` copies keys to the empty and freezes the current hidden flag on every piece.

6. **0952 × 0937/0964 – the old folder can change while frames come across.** Use two folders `first/old_job1` and `second/new_job1`, both stamped A by `queue.keep_frames`. Put `render_farm.png(1)` and `png(2)` in the first as frames 1 and 2. Call `bring_frames` for job1 with first in dirs, second as out_dir, stamp A and range 1–2. In its first progress callback let the original project run `keep_frames` with stamp B on the old folder and write PNGs 9 and 10 there. The copy took **1 and 10 under stamp A**. `broken_frames` at 4 × 4 found no fault and the next A run kept both. `blender/queue.py:3415–3439` checks the source stamp once before the loop. I controlled the order through the callback.

7. **0952 – damage in an old folder blocks a new render.** In the same example replace the old `fingerprint.txt` with one byte FF and request frames 1–3. Even with no third picture there, `bring_frames` raised `UnicodeDecodeError`. `blender/queue.py:3423–3429` only catches OS errors. The same read in `keep_frames` is at lines 3392–3396.

## Checks and limits

- **0937, 0944, 0945, 0952.** 103 server, update and queue tests passed with local sockets enabled. Six were left out. I used a local server with stand-in workers. In point 1 I verified the file arrived, not that anyone opened it.
- **0938, 0939, 0951, 0957, 0962–0964.** 369 tests passed covering coupling, parent and child picks, the parts guide, STEP files, old lift rules, raised and lowered landing beds, deck movement, wash and four film restarts. Three more wire checks passed. Turning a joint axis or moving a load hook made the warning run again. A still scene reused it.
- Blender 5.2.3 through Python on Linux CPU. Point 3 used real renders. Point 4 checked position at the render call and point 5 checked mesh flags. Point 6 used a controlled change between copies. I did not run two renderers against a network share, a Windows install, GPU tests or the full suite. Public fixtures only. No private equipment seen in the reviewed changes.
- Second AI, Codex (GPT-6). The brief assigns GPT-6.3 Astra · High. Exact picker and effort unavailable. High suited the frame comparisons and file checks.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Send only earlier frames needed for this job and range | server/sender.py, core/queue_store.py | M |
| Measure across the hole or refuse unequal scales | blender/parts_put.py | S |
| Include the UV map selected for rendering in the film stamp | blender/film_stamp.py | S |
| Warn when the drive in a queued view changes | blender/states.py, blender/queue.py | M |
| Carry visibility keys onto replacement meshes | blender/vehicle_combos.py | M |
| Recheck the old stamp and discard copies if it changed | blender/queue.py | M |
| Skip unreadable old stamps and report damaged current ones | blender/queue.py | S |
