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

### 1026d · The white line goes along

**Branch** `task/1026d-one-order`. The two wake files are absent on 0890f alone. Started the published change at `5d1fa9611`, the shared prerequisites on 1026e before its fix. It includes 0890f `d5a802d83`, 0862e `89410063d` and 0838d `1f0f0db0a`. Land after those dependencies. No queue or merge by this worker.

**One order.** Horizon → Waves → Shore → Wake waves → Fast boat → Moves → Flood 1, 2, … → Water's edge → FR view cut. The builders use `core/sea_order.py` and move existing modifiers in place. A cached edge checks too. The owner allowed the ordering calls in **`blender/wading.py`** and **`blender/ship_flood.py`**. The latter is the only overlap with 1026c, at the old “before Water's edge” block. No change to its flood calculation.

**Playback check.** I kept to the one ordering change in each shared file. The existing `wading.write` check still asks for setup whenever Moves is followed by another modifier. On reopening the public beach-machine film and jumping to 155 → 154 → 156, the order stayed Horizon → Waves → Shore → Moves → Water's edge. The repeated setup cost 0.53–0.66 ms per active frame. Removing the last-position check in `write` would avoid this extra call. It is a second change in `wading.py`.

**For 1026a.** In fault 1, Moves now runs before Flood. It can no longer subtract the harbour depth after the deck replacement. It can still lower the water fed into Flood. The same hull needs a single owner of the inside, keeping the harbour ripples outside. Ordering alone cannot do that.

**The moving edge.** Props bind to their evaluated mesh at Fit, even before the user adds keys. Parent keys also work without Build. The existing contact search reads the sides in sea space at the requested frame. The wet material reads the shaded point there. Build still supplies drying history. Moving water uses only the foam amount above the lace already drawn. The original moving-skin limits still apply (40 moving meshes, 60,000 faces per mesh). No new Python frame handler.

**1007k repeats.** Linux CPU, Blender 5.2.3 LTS as bpy, four CPU quota. Used the review revisions of 0838d (`0c3dd821c`) and 0862e (`1aa7a35e9`) with 0890f in a separate checkout. The three pairs plot evaluated sea points with length of `fr_edge.xy` below 0.45 m and `fr_edge.z` above 0.9. Orange outlines the public 24 × 6 m barge. These measure contact, including points hidden by the hull, before shading.

| Shot | Before, x span in m | After, x span in m |
| --- | --- | --- |
| [4 m trip, frame 37](1026/d/trip.png) | −12.45 to 12.40 | −8.43 to 16.38 |
| [0.55 m trip, frame 37](1026/d/slow.png) | −12.45 to 12.40 | −11.88 to 13.00 |
| [Fit at 8 m, change end to 1.5 m, frame 40](1026/d/refit.png) | −4.25 to 20.25 | −10.75 to 13.75 |

Both flat trips went 1 → 19 → 37 → 19. Each returned to the same span. In the slow trip at 19, 155 of 4,516 contact points also had `fr_df.y` above 0.01 before the change. The review counted 229 of 1,292. The inputs overlapped in both runs. The sampling density differed. The edited route reproduced its 489 points at mean x = 10.912 m before the fix. After it, contact is measured on the extra vertices made by Moves.

At 6 → 25 → 35 → 25 kn, then edge → wake waves → fast boat → edge, the last two modifiers used to swap. Now each call and Fit leave Fast boat before Water's edge. The 25 kn sea had 60,403 vertices either way.

**Time.** One public hand-keyed barge, Detailed at Beaufort 2, 57,857 sea points, no harbour solver. I alternated the old and new contact node groups in the same scene, 12 frames per pass (13–24), six passes each. On the four-core Linux machine with no other tests running, the median frame change through evaluated mesh access was **63.3 ms before and 71.3 ms after**. Individual pass medians ranged from 42 to 100 ms. With other tests sharing the machine, the same comparison pinned to one CPU gave 222.6 and 215.8 ms. No Windows or GPU timing.

**Checks.** 69 distinct local tests passed across the sea order, water edge, wake, wading and flood selections. Before the fix a manual −3 m move left the measured centre at 0.002 m and a cached sync left the edge ahead of Shore. Both regression tests now pass. All 720 insertion orders passed. The 25 kn test compares the actual coordinates after each sync, undo/redo and reopening. The prop test covers a move by hand, parent keys added after Fit, jumps in both directions, reopening and a full set of moving slots. The public crate covers a built step. The harbour test now requires Moves immediately before the edge. The user guide built and the local function, compatibility, test group, stamp and task-list checks passed.

**Run and effort.** One final `[full run]` push. The cloud workspace permits Git over HTTPS for selected repositories and blocks the GitHub Actions API, so the lead needs to check the verdict. Assigned GPT-6.3 Astra · High. The session identifies GPT-6 and does not expose the picker suffix or effort. High was appropriate for the interactions between independently updated node groups. No subagents.
