# 1002b – The digging film (second AI, Codex GPT-6, 29 Dec 2026)

Review in progress. Local merge only, starting at `a497b68e7`.

## Where the branches meet

**The rack and the run both set the length behind the guide.** Merge 0925 (`85d00c9c9`) then 0879b (`8ac139fb6`). In `fresing_render/blender/paths_ground.py` the conflict is at the call to `lay`, but 0879b lines 335–336 *above* the conflict also replace the caller's `behind` even when the run gives no value. `cable_lift.py:418` explicitly asks for zero for a lift ahead. Taking the run side as written would substitute the project's length. Taking only main's call drops the run's end frame. For this rehearsal I kept the lift's explicit value, then the run's value, then the typed length, and kept the run's end frame. This is a merge decision, not a fault observed in a released film.
