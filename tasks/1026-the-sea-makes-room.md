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

### 1026c – A ship's deck floods every time

Second AI · 30 Dec 2026 · `task/1026c-every-flood` from 0890f round 2 (`d5a802d83`, includes 0864a). Assigned GPT-6.3 Astra · High. High suited the geometry and the risk of a wrong film after a successful Build. The session identifies Codex, GPT-6. I could not verify the picker suffix or effort.

Build checks both sides of the actual deck rim, including the end corners, against the fitted sea. It records each crossing, its front and when the ship rises. A frame points straight to its crossing in the existing hidden mesh. No new playback handler or solver. Storage grows with the number of entries. For a partial flood a packed image records the first arrival at each plate. Clear restores the shared paint. A full crossing keeps the float-on's wet band and runoff.

**1007k repeated before and after** on the public 217 m heavy transport ship, 25 fps.

| Fault | Before | After |
| --- | --- | --- |
| 2 · [Fourth dip](1026/c/repeat.png) | At 226, 676 and 1126 the middle 40 × 20 m had 38,140, 38,142 and 38,141 sea vertices. At 1576 it had zero. | The first three counts held. At 1576 there were 38,147, median 1.424 m above the plates, also after jumping back. Nine entries in one continuous heave track each selected their own front. |
| 3 · [Bow up 3°, Deeper 0](1026/c/trim.png) | At 300 the deck at x = −78 m was 0.794 m under. No front or wet parts. I counted 72 sea vertices in the dry strip at −30 ± 1 m, within 10 m of centre, versus 329 in the review. | A front at the stern, 43 parts with wet keys, zero sea vertices in that strip. With trim and heel together the exact low corner started the event a frame before the inside grid point. |
| 4 · [Deeper 0.03 m](1026/c/partial.png) | Build tried to fit 26 values into 25 places. No wet keys at 301. | No warning, 43 parts keyed. At 301 the sea had reached −90 m and left −30 m dry. Both stern cases reopened with identical evaluated coordinates. Clear removed the extra paint and image. |
| 5 · Fit at 180 after reopening the four-tug float-on | Sea 0 → −5.463 m, steel still 0 m, no warning. | Big ships warns. Undo restored the sea coordinates and cleared the warning. A separate 0.4 m move followed by Build updated the stored level and cleared the warning. |

The three extra calls approved by the owner are in `blender/ui_ship_moves.py` (Big ships), `blender/render.py` (still) and `blender/queue.py` (animation). Both render paths check after the surroundings are applied. The decision stays in `blender/ship_moves.py`. The animation test forced a change after its own rebuild. No job was queued. The guard covers app renders. Blender's own F12 bypasses it. I also reopened a round-two bake, checked that the old three-entry data prompts for Build and stops a render, then rebuilt it and checked that the warning cleared.

**Checks.** All five original regression cases failed on round 2. All six cases in `test_ship_every_flood.py` passed here, including the added nine-entry case. Another 34 passed in `test_ship_works.py` and `test_ship_flood.py`. I stopped a wider run during the separate fleet and joints suite (`test_ship_moves.py`). The guide built and the layout check gave 163 jobs with room for 15. Updated Big ships and What's new.

**0890f comparison.** `tools/ship_clip.py --only 3 --width 256 --samples 2` with separate output folders. First, middle and last of each of eight shots matched in every decoded RGB pixel, 24/24. I also compared evaluated sea coordinates at ten float-on frames. Maximum difference 0 m. The three pairs above use the same cameras before and after, Cycles CPU at 384 × 216, four samples.

**Seconds on Linux, Blender 5.2.3 Python module, CPU.** Same saved scenes loaded separately. Round 2 already had its own nodes. The first Build here creates the replacement nodes. The next Build reuses them. Jump times are median wall seconds for `scene.frame_set` on the same frames before and after the first Build (four jumps per case, seven for the float-on). Single runs on a shared machine.

| Scene | Build before | First Build here | Next Build here | Jump before → after |
|---|---:|---:|---:|---:|
| Four dips | 4.40 | 13.87 | 4.98 | 0.124 → 0.218 |
| Trim only | 0.40 | 7.79 | 1.60 | 0.030 → 0.265 |
| Trim and 0.03 m | 1.28 | 8.41 | 1.99 | 0.107 → 0.137 |
| Float-on | 8.51 | 14.55 | 6.78 | 0.313 → 0.249 |

The fourth dip and trim now draw water where the old scene skipped it. The partial case used to stop with an error. Frame jumps in those scenes cost more.

**Limits and handoff.** Checked panel drawing with a test layout in Blender's Python module. No Windows GUI, GPU or full-length movie check. The desktop had Blender 4.3.2 and the 5.2.3 download returned HTTP 403. One `[full run]` requested with this branch push. Git access here excludes the Actions API, so the verdict is unverified. Lead to review and land after 0890f. No queue or merge.

#### 31 December – Lead's follow-up on run 52857649648

Reproduced all three failures. The PC check builds the film before adding the sea. Build had recorded the ship's home height (0 m) as if a sea were already there. The first sea arrived at −3.467 m and triggered the warning. A sea present at Build still sets the reference immediately. Otherwise the first sea to receive the front sets it once, including the wet steel. Moving that sea later still stops the render. The extended regression failed before the fix.

The unchanged `motion.big_ships` PC check passed in 17.9 s on Linux with Blender 5.2.3 LTS (Python module, Cycles CPU), including the picture and Stop. Windows remains for the combined run. Marked `fr_ship_arrivals` as derived in `tests/data/compat/fields.json` and classified the deck's data texture in `tools/colour_inventory.py`.

All 36 local tests passed across `test_ship_flood.py`, `test_ship_every_flood.py`, `test_compat_fields.py` and `test_colour_inventory.py`. The follow-up carries `[skip ci]` for the lead's combined run. No separate run, queue or merge.
