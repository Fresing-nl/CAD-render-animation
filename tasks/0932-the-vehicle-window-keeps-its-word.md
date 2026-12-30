# 0932 – The vehicle window keeps its word: locks, several at once, changes that wait

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – after 0927 is on `main` (same files; 0883m is there) · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0836g/REVIEW-2nd.md` (the second AI's review of 0836g, faults 2, 4 and 5; read by the lead)
**Area:** `core/vehicles/page.py`, `blender/ops_vehicles.py`, `blender/vehicle_ahead.py`, `blender/vehicle_sets.py` (Change set); tests, `changes/0932.md`

## What to mend (repeat each first with the review's steps)

1. **Random and a locked choice.** `another` passes over what does not fit without a word: Length locked at L1 became L5 on a larger van. A lock holds: Random picks only what can have the locked values; when nothing else can, it says which lock stops it and changes nothing.
2. **Several at once: only what was chosen changes.** One colour set on two trailers copied the whole paint record: the second lost its stripes, name and other colours; lamps set to Off stayed on parking light while "2 vehicles changed" was said. Each colour, name, logo and the lamps on their own; the count is what really changed. The same in Change set.
3. **A change that waits for shapes** finds its vehicle again by name: renamed meanwhile, another one is changed. Hold on to the vehicle itself in a way that lives through undo (CLAUDE.md section 8), and ask the Client-view lock again just before the change. Gone or locked: one line, nothing changed.

4. **From `tasks/0933/c/REVIEW-2nd.md`, smaller points:** a copy of a vehicle of a set (Shift+D) is a thing of its own for Shuffle, not a second one at the same place; a vehicle that was only scaled counts as changed by hand (0931 may have done this: look first).
5. **From `tasks/0954/REVIEW-2nd.md`, 1 and 2 (0893a's doors and hatches, the same two faults):** changing one door on two trucks gives the second one the first one's whole list, its own fittings are gone; Random drops a locked door without a word. One door, hatch or lamp is changed by itself on each vehicle; a lock on Doors and windows holds, or Random says why not.
6. **From `tasks/0959/c/REVIEW-2nd.md`, 10:** Only mine and Each its own, at random, with no saved vehicle that fits: nothing is changed and it says so; today two unsaved designs come.

## Done when

- [ ] Each case as a test that fails before; every `Field` of every kind: lock it, 50 times Random, it is the same or it says why not
- [ ] One green `[full run]`, `changes/0932.md`, report, queued (no OK needed)

---

## Report (filled in by the chat that did the task)
