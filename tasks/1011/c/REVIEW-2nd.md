# 1011c – Sea and water · interim verdict
**Do not land all four remaining tips together yet.**  
Keep 0850a on main. 0843b is first in the queue.  
Hold 0838d for Drive speed and check its carrier.  
0862e needs both sides of the two water conflicts.  
0863c comes last in this trial. Its dependency on 0850a is met.

## Findings

**Drive can lose all the fast effects while the wake still shows speed.** Use the quarter-scale public test hull from `tests/test_wake_fast_app.py`, water at 1 m, bow +X, Vessel at work set to Still. Drive as a copy of the RIB with top speed 45 kn and cruise 32 kn, straight 800 m at 40 kn. Build at 25 fps. Frame 487 gave 39.295 kn on both the drive and `fr_vw_ahead`, but `wake_fast.top_speed` returned 0. No fast boat, hollow modifier or spray. Clear and rebuild with the panel on Ahead 40. Same track, same speed, now one modifier and one spray object. The unrelated panel setting changes the film.

`blender/drive_sea.py:529–560` supplies the keyed speed but `blender/wake_fast.py:59–64,159–180` only looks for panel and Vessel at work speeds when deciding to install the effects. `blender/wake.py:588–596` can therefore show a mapped wake without them. **0838d with 0843b** should select the driven carrier and its actual speed range before rig and sea setup.

## Conflicts in train order

Detached copy of main `979f138ee`, 30 Dec 2026. Fetched 0850a `5ee84016b` (already in `b85603f85`), 0843b `d4d635135` (reports after the queued `ab5fc1b2a`), 0838d `b4bd9caa7`, 0862e `9b1abddf9`, 0863c `4407de191`. The middle two unqueued tasks still awaited picture or clip approval at the tips read. All line numbers refer to the combined tree under `fresing_render/`.

Plain Git stopped in `TASKS.md` each time. Use the train's row merge throughout and regenerate the shared lists from the combined source. Dump names below are under `tests/data/`.

- **0843b** – combine `docs/SEARCH-WORDS.md` and both ends of `guide_questions.json` (true colours and steering). Regenerate `steps_0585g/dump.json.gz` and `tour_dump_0585d3.json`.
- **0838d** – `pccheck_dump_0585d1.json` and the steps dump. Git combines the sailing code cleanly.
- **0862e** – combine the guide questions and regenerate the tour dump. Two source files need decisions.
  1. `blender/moving_water.py:1003–1006` – keep 0850a's `pieces` lookup, 0862e's hull fade setting and its key including size and free space. Append pieces to that key.
  2. At 1011–1017 keep 0862e's class choice, call 0850a's `patch.leave(pieces)` on the **whole** sheet immediately after laying it, then wrap it with `CH.going` when needed. The mesh reads the whole sheet at 114–127. Putting the cut only on the travelling window misses it.
  3. `core/moving_water.py:243–250` – take 0862e's optional non-default fade in the hash, then 0850a's conditional update for pieces, before the arrays. Otherwise old water can be reused after a change.
- **0863c** – functions, PC-check and tour dumps only besides the task rows. Already contains 0850a's water refresh hooks.
