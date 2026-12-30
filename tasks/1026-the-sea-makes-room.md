# 1026 – The sea makes room: hulls and other things displace water

**Started by:** owner, 30 Dec 2026, on the clip of 0890f: "a ship's hull and other objects should displace water."
**What there is:** the wake and hollow of a sailing vessel (0838), water that flows round things in rivers and harbours (0862), the wet band and foam at a hull (0864a), the sheet that runs off a deck (0890f). What nobody made: the sea as something that is **pushed away and comes back**.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | Where the sea goes through things today, how water really behaves there, and which ways there are in our sea (findings only) | GPT-6.3 Astra · High | **now** |
| **a** | Dry inside, wet in the shaft; over which edge the water comes – clip for his OK | Opus · High | 0838d, 0862e and 0890f on `main` |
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

---

## Reports
