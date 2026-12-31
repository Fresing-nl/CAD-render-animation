# 1026 – The sea makes room: hulls and other things displace water

**Started by:** owner, 30 Dec 2026, on the clip of 0890f: "a ship's hull and other objects should displace water."
**What there is:** the wake and hollow of a sailing vessel (0838), water that flows round things in rivers and harbours (0862), the wet band and foam at a hull (0864a), the sheet that runs off a deck (0890f). What nobody made: the sea as something that is **pushed away and comes back**.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | Where the sea goes through things today, how water really behaves there, and which ways there are in our sea (findings only) | GPT-6.3 Astra · High | **now** |
| **a** | Dry inside, wet in the shaft; over which edge the water comes – clip for his OK | Opus · High | 0838d, 0862e, 0890f, 1026c – e on `main` |
| **c, d, e** | What 1007k found: every flood counts · one order, the white line goes along · from harbour to wake (brief below) | GPT-6.3 Astra · High | **now**, from 0890f's branch |
| **b** | The sea is pushed away and comes back: ring, dip, level, splash – clip for his OK | Opus · High | a on `main` |

# 1026p – The reading

**Who:** second AI · no app code, no branch, no test run · **File:** `tasks/1026/REF-room.md` with small pictures, to `main` with `[skip ci]` early and again as it grows
Read `docs/dev/sea.md`, `tasks/layout/0838*`, `0862*`, `0864*`, and on `claude/practical-allen-ll88c4` `tasks/0890/MOVES-API.md`; work in a detached copy.
1. **Today, one by one, with a picture each:** an open boat, a hold below the waterline, a cargo ship's empty hold, a dock with its gate shut, a sinking deck with side walls, a deck that goes under by the stern first, a moon pool, a caisson, a pile, a pontoon set down fast, a car that drives into water, a load lifted out dripping, a wheel, a rock, the user's own STEP hull. Where does water stand inside that must be dry? Where is a hole that must be full? Does the surface move at all?
2. **How it really goes:** over which edge water comes first (the lowest one, from outside in, with a front that runs over the deck, meets the other one in the middle, and carries foam), how fast by height above the edge; the level round a thing that goes down slowly, and fast (a ring wave, a dip that falls shut, a splash); how waves run up a side, are thrown back and are calm behind; how a hull that comes up lets water off through its openings. Sources, with numbers that can be used.
3. **Ways in our sea** (one mesh with modifiers, keys only, no simulation while playing; the live view and a render of a 20 s film), at least five compared: a dry region cut by the hull's own inside; a height that is pushed out round the outline with the volume kept; a front over a deck worked out from its edges (shallow water on a small grid, baked); ready ring waves; the app's own water of 0862. For each: looks, cost in time and memory, what breaks, which files.
4. **Your proposal:** what a builds, in which order, for which of the cases of 1; which cases stay a picture trick, and how it says so.
End with "READY FOR THE LEAD: 1026p".

# 1026a – Dry inside, wet in the shaft

**Who:** worker · **Model:** Opus · effort High · **Starts:** 0838d, 0862e and 0890f on `main` · **Branch:** `task/1026a-dry-inside` · **Area:** new `core/sea_room.py`, `blender/sea_room.py`, one line each where the sea's modifiers are put in order, tests, clip
Read `tasks/1026/REF-room.md`, part 4 whole ("What I would give 1026a"); its proposal A with the existing ship's front.
1. **Where it is dry:** inside every open boat, hold, dock with its gate shut and between a sinking ship's side walls no sea, no foam, no underwater colour; a moon pool, the gap of a catamaran and the water over a closed roof keep theirs. For the app's own boats the maker says it; for the user's STEP hull the app finds it and **shows it before it is used**; what is not clear stays as it is today and is said.
2. **Which edge comes first:** the water comes in over the lowest edge where the sea really is (waves, wake, tide), and 0890f's front takes it from there. One answer for Build, the view and the render.
3. Edges are cut along the steel, a little inside it, also for a thin wall and a small shaft. One bow wave, one wet band, never two.
4. The hardest picture is the test: a boat lies still beside a moon pool, seen from above, over the edge, from inside and from under the keel, in calm and in waves, sea level −5, 0 and +5.
5. Nothing runs while playing: worked out at Build. A render whose keys are missing stops with a sentence, never a flooded boat half way through a film.
6. Numbers: seconds of Build, memory, time of a picture alone and beside 11,500 parts. **Clip for his OK,** one `[full run]`, queue.

# 1026b – The sea is pushed away and comes back

**Who:** worker · **Model:** Opus · effort High · **Starts:** a on `main` · **Area:** `core/sea_room.py` (its second half), new `core/sea_push.py`, `blender/sea_room.py`, tests, clip
Proposals B and a small D of the reading: what goes down lifts the water round it by as much as it takes (in a closed basin the level stays higher), the ring runs out and flattens; what comes up leaves a dip that closes; something set down fast throws a ring and a splash, slowly none. Volumes are counted: a test adds them up. A thing that is there from the start pushes nothing. What sails keeps 0838's wake, what stands in a river 0862's flow: never both. **Clip for his OK:** a pontoon set down slowly and fast, a caisson, a load lifted out dripping, a car driven into the water.

# 1026c, d, e – What the sea reading found, mended before 1026a builds on it (1007k)

**Who:** second AI, a chat a part, side by side · **Model:** GPT-6.3 Astra · High · **From** `claude/practical-allen-ll88c4` (0890f round 2; it holds 0864a), its chat leaves the files below alone · read `tasks/1007/k/REVIEW-2nd.md`: every fault has its scene and its numbers; repeat it first, exactly as it stands there
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.

| Part | Branch | Faults | Files that are yours |
| --- | --- | --- | --- |
| **c** – A deck floods every time, from the corner that goes under first | `task/1026c-every-flood` | 2, 3, 4, 5 | `core/ship_flood.py`, `core/ship_moves.py`, `blender/ship_flood.py`, `blender/ship_water.py`, `blender/ship_looks.py`, `blender/ship_moves.py` |
| **d** – One order for all that moves the sea; the white line goes along | `task/1026d-one-order` | 7, 8 | `blender/water_edge.py`, `blender/wading_look.py`, `blender/wake_waves.py`, `blender/wake_fast.py`, new `core/sea_order.py`; the few lines in `blender/surroundings.py` that set the order |
| **e** – From harbour water to wake and back | `task/1026e-harbour-to-wake` (merge `claude/admiring-clarke-1xxwan` (0862e) and `claude/epic-tesla-fryke3` (0838d) in first) | 6 | `blender/moving_water_hulls.py`, `core/moving_water_hulls.py`, `blender/wake.py`, `blender/vessel_sail.py`; in `blender/moving_water.py` only the decision who draws a hull |

- **c:** every time the edge goes under counts, also several in one step and with no limit of three; the first wet **corner** starts it, not the ship's middle, with trim and heel; a deck that is wet for a part at the last frame works; when the sea's level is moved after Build, the panel says so and the render does not start with old water. Same picture as today for 0890f's own clip (its frames compared).
- **d:** the order of `REF-room.md`, part 4 and 1007k's point 2, set in one place and checked by whoever adds one; the same after any order of changes, undo and reopening. The foam and wet band follow a thing that moves by hand, by keys or by a step, at a jump to any frame. Fault 1 (harbour and flood under one hull) stays for 1026a: say what your order gives it.
- **e:** for each moment one of the two draws the bow wave and never neither: a ship that lies still keeps the harbour's water, one that really has a wake gets it, the change goes over in a second or two without a double wave. Told by what the wake can really draw (outline, drive data), not by speed alone. A way from deep into shallow water and back gives the same in the middle whatever its ends are.
**All:** nothing runs while playing that did not before; times before and after; three pictures before beside after, small, in `tasks/1026/<part>/`; a test each that failed before; one `[full run]`; "READY FOR THE LEAD: 1026<part>". Lands after 0890f.

---

## Reports
