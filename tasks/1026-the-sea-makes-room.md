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

### 1026e – From harbour water to wake and back

Branch `task/1026e-harbour-to-wake`, with 0890f (including 0864a), 0862e and 0838d. Only the running row went to main.
The assignment says **GPT-6.3 Astra · High**. This Codex session identifies itself as GPT-6 and does not expose the picker suffix or effort. High fits this work. A convincing ring of foam can hide the absence of a bow wave.

**What changed.** Build and preparation check which vessel owns the Drive map, the actual sea outline, shader and wave modifier, the pictures and keys, and the movement at each frame. With no usable map a ticked hull keeps its local water. With a map, speed, depth, draught and distance to land near each position decide. The choice blends over 1.5 s, with a full return to local water by a stop or a gap. The scene keys and the harbour solver use complementary shares. Only this hull fades in a shared sea window. No new playback handler, route search or map checks during play. The existing nodes read one more keyed value.

**1007k, fault 6.** Repeated the review's three cases on the combined base. The hand keys and the sailing line lost their water there. The two depth routes gave opposite answers for the whole trip. All three regression tests failed on that base.

- **Hand keys.** Flat −3 m bed, public 24 × 6 m barge, 4 m in 12 frames. Before, “Sails 16 knots” even at rest, zero windows, no map. Now one window and Moves at 1, 19, 37 and back at 19. Peak `fr_df.y` is 0, 0.712, 0.373, 0.712. The two frame 19 height arrays agree exactly. With 0.55 m the window stays, peak at 19 goes from 0.311 to 0.312.
- **Sailing line.** Public `test_thrusters.step`, −8 m bed, sea at −1.15 m, Vessel at work Still. Requesting 10 kn still warns of 4.8 kn and gives 3.262 m at frame 35. Before, a 1,221-vertex strip, FR wake none and no window. Now one window, Moves, no strip and peak 0.570. Clear and Build at 2 kn gives 1.399 m and one window as before, peak 0.151 both times.
- **Depth alone.** At 1 m/s on the −12 to −3 m bed, with a wake supplied to the decision, the old medians were 12 and 3 m. Now routes −45 to +25 and −25 to +45 m agree at all 1,201 shared samples, also reversed. There are 36 mixed frames at 24 fps.
- **Real Drive.** 60 m, 12 kn requested, 408 frames. The local share at 1, 25, 100 and 408 was 1, 0.28, 0 and 1. Checked the complementary keys at every frame, the wave modifier on jumps in both directions, a missing outline, muted speed keys and removing the tick. A separate two-hull test checks the neighbour's displaced water cell by cell.

**Before on the left, after on the right.** Blender Cycles, four samples, same camera in each pair.

![Hand keys at frame 19, the barge leaving](1026/e/hand.jpg)

![The barge stopped at frame 37, foam still settling](1026/e/rest.jpg)

![Sailing line at frame 35 with 10 knots requested](1026/e/line.jpg)

**Seconds measured on Linux, four CPUs, Blender 5.2.3.** Frame times include setting the frame, water sync and view update. These are individual wall times. Other tests shared the machine during some runs. The missing windows had cost almost nothing. Restoring them adds real simulation work, especially on the first jump.

| Operation | Before | After |
| --- | ---: | ---: |
| 4 m hand keys, Prepare | 0.093 | 10.363 |
| Jump to 19, then 37, then back to 19 | 0.067 / 0.035 / 0.039 | 1.257 / 1.778 / 0.236 |
| Sailing line at 10 kn, Build | 1.403 | 26.262 |
| Same, jump to 35 | 0.095 | 18.183 |
| 60 m Drive, Build | 44.870 | 55.630 |

**Scope.** The Drive test uses a second moored model to retain an outline on terrain. The separate outline exclusion in 1011c point 5 remains. With no outline this task keeps a ticked ship local. Flood water inside the hull belongs to 1026a. The pictures cover the repaired departures and stop. No full movie or GPU comparison.

**Checks.** 96 distinct tests passed locally across focused runs. The 86 in wake nodes, wake app, wake waves and the two moving-water hull suites took 918.77 s. The additional shared-window test, five harbour/wake tests, one Drive test and three tour checks passed separately. The guide built. The combined tour reference was regenerated. The saved-field check passed after recording 0838d's two mesh attributes `fr_wr` and `fr_wz` as derived. Local checks for tasks, groups, counts, functions, compatibility and pending version stamps gave no errors. The last push requests one [full run]. GitHub Actions status is unavailable in this workspace. The lead has the branch for review, queue and merge.

#### 31 December – follow-up on run 52857948648

**Detailed sea.** Repeated the failure in `test_sea_in_place`. On the first Hs edit the last two node groups swapped places. Wake waves and Water's edge both tried to be last. The wake builders now use 1026d's order. `core/sea_order.py`, `blender/wake_waves.py` and `blender/wake_fast.py` match 1026d at `74a6db4b0` byte for byte. The original identity and read-count checks stay. The test also requires Wake waves before Water's edge before the first edit.

**The ten-minute PC check.** Reconstructed the first PC piece from the branch's full plan. It held only `tour.make_3`. I timed that line locally to completion under Blender 5.2.3 as a Python module. It took **1,099.7 s**, including 562.3 s to create its 36 projects. All 62 stops worked. The two moving-water plans for the tracked machine on the beach took 5.74 s together. The check never called `wake.mapped` for a hull. The harbour handover cannot account for this overrun.

The six lines still cover all 368 stops in order, once each, including every project's build. The new boundaries at Sea cable and Drums separate the beach crossing, the big ships and the cable lessons. The coverage test now calls the real split and caught all three together before the change. The planner reserves a separate PC piece for each changed line. Previously it would have put 49 other lines with part 2 and 18 with part 4 based on the old timings. No change to the ten-minute limit or recorded history. The full plan here went from 164 to 165 jobs, one more on Linux. Its estimated duration stayed at 10.0 minutes.

| PC line | Stops | Projects | Build, s | Whole line, s |
| --- | --- | ---: | ---: | ---: |
| tour.make_2 | 62–147 | 39 | 223.4 | 508.2 |
| tour.make_3 | 148–174 | 13 | 251.4 | 553.7 |
| tour.make_4, shared machine | 175–245 | 35 | 422.9 | 628.3 |
| tour.make_4, alone | 175–245 | 35 | 288.3 | 489.1 |

All three lines finished with every check OK. Wall times are single measurements on a four-CPU Linux workspace. Other Blender processes shared the machine during the original run and the first pass of each revised line. Part 4 exceeded 600 s on that pass. I repeated it alone, as each PC piece runs sequentially on its runner. The local PC runner let the longer lines finish so I could see their results. Timing on GitHub remains to be checked in the combined run.

**Verification.** 20 distinct local tests passed. These include the full `test_sea_in_place` file, the two 1026d order tests and its 25 kn sync, Undo and reopen test, both PC reference tests and four checks of the plan and coverage. I fetched main at `f31b5372e` and followed the lead's answer. Every follow-up push carries `[skip ci]`. No separate run, queue or merge.
