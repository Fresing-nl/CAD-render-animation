# 1007k – The sea, all of it together

**Verdict – faults, follow-up needed before 1026a.** In a harbour the two cuts pushed water 19 m below the flooded deck (1). Even alone, the ship lost the sea on the fourth descent (2). Give the inside of a hull to one effect. Check the actual wake before releasing the harbour effect (6).

Second AI · 30 Dec 2026 · assigned GPT-6.3 Astra · High. High suits a fault that looks like a successful Build. The session identifies GPT-6. I cannot independently verify the picker suffix or effort.

Paths below start in `fresing_render/` except for repository documents, tests and tools.

## Faults

### 1. A harbour ship loses the water that just came aboard

Use the 217 m Heavy transport ship on a flat 520 × 340 m terrain, grid 2 m, bed −20 m. Detailed North Sea at 0, Beaufort 2, no current. On the waves and automatic dip zero. Tick **Moves the water** on the ship. Sink 6.293 m in 5 s, wait 5 s, come up in 4 s at 25 fps. Build, prepare the water and go to 225. No warnings, a check mark for the hull moving the sea, one window. The order was Horizon → Waves → Flood 1 → Moves.

The deck was at −3 m. The 38,139 sea vertices in the middle 40 × 20 m averaged 1.00 front coverage (`fr_fl.y`, rounded), yet lay **18.834 to 19.292 m below the plates**, median 19.110 m below. That puts the surface even below the bed. The evaluated sea leaves dry space where water has already arrived. At frame 249 the median was still 18.924 m below the plates.

**Control.** Return to 225 on the same keys, sync, switch off only Moves in the viewport. The same 38,139 points are now at world z = −1.402 to −0.643 m, median **1.838 m above** the deck. This isolates the second lowering. The solution must keep the harbour ripples outside.

`blender/ship_flood.py:313–354` finishes the front. `blender/moving_water.py:1119–1133` and `core/moving_water_hulls.py:578–594` still lower covered columns under a hull. `blender/wading.py:139–154,168–174,339–344` insists on going last and adds that offset to the finished deck. The corrected sea-level datum alone cannot arbitrate between these two cuts.

### 2. The fourth sinking leaves a dry hole in the sea

Put down **Heavy transport ship** in Detailed Sea, Beaufort 2, no current, On the waves and automatic dip zero. At 25 fps repeat these Big ship steps four times, starting at 0, 18, 36 and 54 s. Sink to 6.293 m in 6 s, hold for 4 s, return to 0 in 6 s. Build. I got 1,776 frames, **no warnings**. At 9 s into each cycle the deck was 3.000 m below still water. Count the evaluated sea vertices in the middle 40 × 20 m in ship coordinates.

| Frame | Sea vertices | Median water above plates |
|---|---:|---:|
| 226 | 38,140 | 1.508 m |
| 676 | 38,142 | 1.430 m |
| 1,126 | 38,141 | 1.422 m |
| 1,576 | **0** | no surface |

`core/ship_flood.py:219–241` finds each crossing. `blender/ship_flood.py:26,62,277–286` keeps three, with the last ending at 1,429 in this take. At 1,576 the inactive front sends interior points to the delete node (313–329,359–362). Rebuilding the same steps cannot put back the missing water. Even one descent with several separate dips across the sill needs a count of **entries**, independent of how many steps the user added.

I reopened the saved take in another process. A CPU Cycles render from (0, −120, 135) towards the origin showed water across the middle at 1,126 and an exposed rectangular deck at 1,576. The queue preparation path (`blender/queue.py:2932–2985`) baked all 1,776 frames again. At 1,576 all 36,735 sea vertices across the whole mesh came back byte for byte with zero front coverage. I rendered that frame too.

### 3. Trimming by the stern can switch the whole flood off

Same ship, a single **Goes deeper or comes up** step, 6 s, **Bow up 3°**, **Deeper 0 m**, then 6 s tail. At frame 300 the local point (−78, 0, 3.293) on her deck is at world z = −0.794 m. Build gave no warning, no Flood modifier, no carrier and zero parts with `fr_ship_wet`. Only Horizon and Waves remained. Water went straight through the boat. For example, inside the dry forward portion at x = −30 ± 1 m, |y| < 10 m, 329 sea vertices remained near mean level, below the plates.

`core/ship_moves.py:145–162` reads corners for runoff but computes the wet mark from the centre's translation alone. `blender/ship_water.py:405–410` requires that mark to reach 2 cm before it even asks which edge is under. A 1026a sill test behind that guard would never run.

### 4. A partly flooded last frame breaks the wet band

Change only **Deeper to 0.03 m** in 3. Build now returned “could not broadcast input array from shape (26,) into shape (25,)”. It left Flood 1 in place, **zero** parts with `fr_ship_wet` and 301 frames to play. The front now exists but the steel has lost its response.

When a dry part remains at the end, `core/ship_flood.py:230–241` can return end = n+1. In `blender/ship_water.py:413–424` met = 302, so the slice [276:302] of 301 numbers has 25 places for 26 values. `blender/ship_moves.py:431–434` turns that failure into a warning. A never-reached plate should remain dry. Merely shortening the ramp would still darken the entire deck.

### 5. Fit moves the sea 5.46 m and leaves the ship's wet line behind

Build the standard float-on with sea and four tugs (`blender/ship_example.py:60–75`), save at 180 and reopen. Use **Fit surroundings to the model** (`bpy.ops.fresing.env_place()`). Compare at 180, then undo.

| At frame 180 | Water surface datum | Deck at centre | Steel reads `fr_ship_sea` | Parts with 0864a | Flood 1 |
|---|---:|---:|---:|---:|---|
| Open | 0 m | −0.725 m | 0 m | 5 | active |
| Fit | **−5.463 m** | −0.725 m | **0 m** | 16 | active |
| Undo | 0 m | −0.725 m | 0 m | 5 | active |

Fit finished with the animation still marked built. The maximum arrival flag remained 1 despite the sea now lying metres below the plates. A 2,024-vertex hull strip appeared around the pontoon. I reproduced the change twice with `ensure(replace=True)` and rendered before and after. Undo of the operator restored all 55,825 coordinates.

Moving the surroundings is intentional. Keeping two different sea levels for the same shot is the fault. `blender/ops_surroundings.py:23–30` and `blender/surroundings.py:727–748,876–896` fit to the lowest model parts. The front is reattached (445) with the old timings. `blender/ship_water.py:417–424` stored the ship's level at Build. `blender/ship_moves.py:455–457` checks separation at the next Build. Flag stale water as soon as the levels separate.

### 6. A short departure loses both ends of a harbour shot

Make a 100 × 80 m flat patch, grid 2 m, bed −3 m. Use Detailed sea, Beaufort 2, level 0 and Water's edge on. Add the public 24 × 6 m barge from `blender/moving_water_harbour.py` at the origin. Tick Moves the water, fit surroundings. Key x by hand at frames 1, 13, 25, 37 with values 0, 0, 4, 4 m at 24 fps. Prepare at 1 and sync at 1, 19, 37, 19. These are Blender location keys, no Drive or sailing rig. The guide includes moving by hand (`docs/guide/100-scene/132-moving-water.md:65–80`).

“Sails 16 knots: the sea draws her wake itself” even at rest. Zero local windows, no Moves, no hull strip, empty `wake.shown`, no Wake waves at **any** of those frames. Horizon → Waves → Water's edge. The fast part has no replacement bow wave. The stopped periods also lost their harbour water. Changing 4 m to 0.55 m brings back one window and Moves at all three times.

`blender/moving_water_hulls.py:402–437` makes one decision per take. `blender/moving_water.py:1270–1294` can release a name without creating a wake. `blender/surroundings.py:4008–4064` needs an outline and `blender/wake.py:775–806` needs real driving data. Check those before promising the handover.

**Repeat through Build on a sailing line.** Import `tests/data/test_thrusters.step` as in `tests/sail_scenes.py:31–46`, then make flat ground at −8 m, 130 × 80 m, grid 2 m. Detailed North Sea, level setting 4 m (actual z = −1.15), Beaufort 2, no current, bow +X. Add as a Vessel, Begins sailing, line 36 m along +X, Moves the water ticked. Use a 2 s film at 25 fps with Vessel at work Still, as `blender/vessel_sail.py:1355–1361` advises for a sailing line.

Request 10 kn. Build correctly warns there is room for 4.8. At frame 35 she has gone 3.262 m. “Sails 5 knots: the sea draws her wake itself”. There **is** a hull strip (1,221 vertices), three edge marks and a wake node. Its group is **FR wake none**, with only Horizon and Waves on the sea and no harbour window. This case has a valid outline. It is independent of the Drive exclusion in 1011c.

Clear the keys and Build at **2 kn**. No warning. At 35 she has gone 1.399 m. One harbour window, Horizon → Waves → Moves, no hull strip, no wake group, the same three edge marks. Peak `fr_df.y` = 0.148. The slow side has one source of hull disturbance.

**Separate the depth change from speed.** To exercise the decision directly, use `blender/moving_water_hulls.place` and `outside` on a 200 × 80 m grid at 2 m, sea 0, bed −12 m for x < 0 and −3 m elsewhere, no dry land. Give the 24 × 6 m barge a 1.1 m draught. Translate along x at 1 m/s, 24 fps for 70 s. The first 10 s alone give open sea and the last 10 s alone give harbour on both routes.

| Way | Median depth used | Answer for the whole trip, also in reverse |
|---|---:|---|
| −45 to +25 m | 12 m | Open sea even at +25 |
| −25 to +45 m | 3 m | Harbour even at −25 |

Both ways cover the same 50 m in the middle. Extending one end changes who draws the water along that entire shared stretch. I tested the route decision directly.

### 7. The edge foam stays where the hand-keyed barge started

Use the 4 m and 0.55 m hand-keyed trips in 6. Measure the x extent of sea points with length of `fr_edge.xy` below 0.45 m and `fr_edge.z` above 0.9. At 1 it spans −12.44 to 12.44 m. At 37 it spans **−12.45 to 12.41 m** with the centre of the barge at +4 m. Even in the slow case the span stays −12.45 to 12.45 m at +0.55 m. The wet material rides on the hull while the contact strip stays behind. In `tests/test_moving_water_hulls_app.py:215–235`, enable the edge, move by 8 m from frame 1 to 40 and Fit there. Change the end to 1.5 m, prepare at 1 and sync at 40. The mean x of the same 489 nearby points moved from 2.912 to 10.912 m, following the last Fit, a full 8 m.

`blender/water_edge.py:347–365,417–453,543–568` takes the prop into a static skin in this case. Moving skins depend on the built flag, ride and part type. Preparing the moving water alone does not recut that skin. At 19 on the slow trip, **229 of 1,292** nearby points also had `fr_df.y` above 0.01. This proves overlapping inputs. The shader also reads distance and noise (`blender/water_edge.py:473–499`), so the count cannot tell how many pixels are white twice.

### 8. Updating the same effects in a different order changes the stack

To the Detailed 25 kn example below add the barge from 6 at (0, 9, sea level). Fit. Changing speed 6 → 25 → 35 → 25 restores Horizon → Waves → Wake waves → Fast boat → Water's edge. Now call `water_edge.sync`, `wake_waves.sync`, `wake_fast.sync`, `water_edge.sync` on that scene. **Fast boat is now after Water's edge.** Fit restores the original order. The 60,403 coordinates matched throughout at 25 in this placement. This is a repeatable ordering fault in the helpers, with no visible fault established here.

`blender/wake_waves.py:197–200` aims one from last with Fast boat present. `blender/wake_fast.py:260–270` wants last. `blender/water_edge.py:690–694,711–724` wants last before the view cut but returns on a cache hit. `blender/ship_flood.py:147–149` enforces only Flood before Water's edge. Moves takes last on the next active write (1). See also `blender/surroundings.py:442–446,4034–4047` for the two stages of creation.

## Do they merge?

**Taking 0864a separately needs two code files settled.** In a detached copy of main `224de922d`, take 0838d round 2 `0c3dd821c`, 0862e `1aa7a35e9`, 0890f round 2 `869d90880`, then 0864a `4a8c4a3db`. The last is already an ancestor of 0890f. In this order no app code needs hand editing. This hides clashes that matter when 0864a goes first.

**0864a first.** Repeat with `git merge-tree --write-tree 224de922d 4a8c4a3db`. Same five files if taken after 0838d and 0862e. The resolution of the three code hunks is already visible in 0890f. Use independent conditions for both settings in each hunk. Dropping either changes the lighting or adds wet edges to an old picture.

| Clash in the 0864a merge | Keep from main and from 0864a | Combined result to check |
|---|---|---|
| `blender/ops_main.py:653` | On applying an older template keep main's explicit exposure fallback to OLDER. For SEA, DECK or QUAY missing water_edge also set it false. | `ops_main.py:653–656` |
| `blender/states.py:690,740` | Save exposure_auto when exposure is requested and differs from OLDER. Also save water_edge with background only if explicitly set. On read retain the older exposure rule and default a missing sea edge to false. | `states.py:401–405,690–693,737–740` |
| `tests/data/guide_questions.json:438` | Keep main's questions through drive-ship. Include the truck door once, add “foam and a wet band round a quay wall or pile” → sea-edge. | Combined file 442–445,487–489 |
| `tests/data/tour_set_seconds.json:124` | Retain cablelift through vehicle_drive and add sea_edge = 6.0. | 124–132 |
| `tests/data/tour_dump_0585d3.json:4958` | Branch wants sea_edge at 158, main already numbers a longer tour. Regenerate including sea_edge. | Final combined Motion stop 170, separate from Look stop 57 |

**In the order in the question**

- `TASKS.md:878` on main. Merge 0838d. The branch still says “open – can start”, main says “round 2 built (30 Dec), waits for his look”. Keep main's 0838d row.
- `tests/data/tour_dump_0585d3.json:4934` onwards in the attempted 0890f merge. The list with the harbour stop and the list with the ship and water's edge stops both number the later stops. Keep all the stops and regenerate in their combined order (the train's settle step). For example `ship_float_on` must survive before `vessel_work`. Choosing either whole list loses coverage.

The combined tour from `tests/test_tour_split.py --write` has water_edge 57, moving_water_harbour 60, ship_float_on 164, vessel_work 165, ship_roll_on 166. This is the order in this copy. Land 0864a before 0890f as its report asks. The ancestry check alone would miss that release dependency.

There is a separate local check on the generated steps. Running settle on the first merge reported changes in the crane curves. I ran `tools/steps_dump_0585g.py` with `--sets crane --jobs 1` on unmodified main and on the combination. Both produced 50 keys and the same digest for the barrel's vertical position, versus 48 recorded. I would not attribute that to this merge or replace the reference on this evidence.

## Checks that held and their limits

Local Blender 5.2.3 LTS (bpy, Linux CPU). Sea vertex counts refer to evaluated meshes. All render comparisons used 200 × 128, two samples, CPU Cycles.

- **Simple sea, undo works.** Use `tests/test_wake_waves.py:27–42`, quarter scale at 6, 25 and 40 kn. Push undo states, undo twice and redo. The sea has 1,441 / 3,139 / 1,503 vertices. The coordinates came back byte for byte at 25 and 6, then at 25 after redo, save/open, Fit surroundings, 26 → 25. One hull strip and one wake group. Fast boat leaves at 6 kn. Simple has no 0864a skin even with the tick on (`blender/water_edge.py:73`).
- **1026p's height warning was taken up.** At this 0862e tip `core/moving_water_hulls.py:582–594` subtracts the drawn sea before lowering the interior. Keep the distinction between a river's world height and a sea offset. The −5, 0, +5 m wave cases and harbour boundary cases in `tests/test_moving_water_hulls.py` passed locally. The thin-side exception in 0862e's report is separate.
- **The border is one decision for the entire take.** `blender/moving_water_hulls.py:402–437`, `core/moving_water_hulls.py:625–633`. Maximum half-second horizontal speed above 1.5 m/s rules out harbour water even during a long stop. Otherwise median depth up to 3 draughts or nearest dry ground within max(length, 10 m) admits it for the whole way. Vertical sinking alone never trips the speed limit. A saved ring name alone does not establish a rendered bow wave.

- **Detailed at 25 kn.** In that same quarter-scale scene switch to Detailed, camera at (−14, −7, 11) looking at (0, 0, 1). The 60,403 sea vertices matched exactly after 25 → 35 → 25, undo twice, redo twice and reopen. Eleven objects marked for 0864a. The pictures at 25 before and after reopening and after Fit matched at every RGB pixel.

- **Float-on by itself.** Use `blender/ship_example.py:60–75` with sea on, four tugs. Both Builds gave 1,571 frames without warnings. Frames 145 → 146 → 147 → 180 → 300 → 500 → 180, second Build, undo, redo and reopen all returned the same 55,825 vertex coordinates at 180. Undoing the first Build removed Flood 1 and its material node. The picture after reopening matched every RGB pixel. Queue preparation baked 1,571 again with identical sea coordinates at 180. Clear keys removed Flood 1. The built order was Horizon → Waves → Flood 1 → Water's edge. The 43 parts with ship wetness and the five with edge wetness (four tug bodies and the pontoon hull) were disjoint. See `blender/ship_water.py:417–424`, `blender/ship_looks.py:45–67`, `blender/water_edge.py:342–365`.
- **Missing data control.** Remove only “Flood, deck” from a disposable copy of 2 after opening, call surroundings.ensure and render 1,126 directly. Horizon and Waves remained, the flood node disappeared and Cycles still finished (`blender/ship_flood.py:38–47,125–140`). This was forced damage. The normal animation queue rebuilds, so this alone does not demonstrate a broken queued video.

- **Slow harbour trip in 7.** One edge-marked object, one Moves and no hull strip. The 70,954 sea vertices at 19 matched after the reverse jump, undoing the change to 4 m and reopening with prepare. The two rendered pictures at 19 were RGB identical. This also reproduces the misplaced line.

## What 1026a needs before starting

Use part 4 of `tasks/1026/REF-room.md` with these changes from the merged scene.

1. **Resolve the outside per hull and time first.** For a trip with stops, record which producer can actually supply a wave and when. Blend the change without summing two bow waves. `moving_water.ringed` and `wading.names` alone are insufficient (6). `blender/moving_water.py:1914–1956` remeasures the outline on a changed decision after Build, whereas prepare just plans and syncs. Check both directions after editing a route. Keep the known Drive exclusion from 1011c point 5 in the test as a separate case.
2. **Have one place set the order.** Horizon → Waves → Shore → external disturbances → one cut and deck replacement → Water's edge → view cut. For one hull use Wake waves then Fast boat where applicable, or the outside of Moves. Allow both for different hulls. Separate 0890f's exterior swell from its interior replacement, count it once and disable the 0862e lowering where the new cut owns the inside (1). Simply swapping Flood and Moves still lets the wrong water level into the front.
3. **Decide which side is dry in three dimensions.** Take inside walls and sills from the maker. Preview connected spaces and uncertain gaps on selected STEP solids. Keep a wet shaft beside a dry hold, water under the keel, between hulls and above a closed roof. Split crossing faces even with all corners outside. A single lowest-skin map with small holes filled (`core/moving_water_hulls.py:105–152`) cannot decide that. Use the same air boundary on strips, spray origins, foam, tint and underwater camera.
4. **Bake entry after pose.** Use world metres at the actual sill after parent motion, trim, heel, heave, steps, tide, shore and incident waves including wakes. Use shared boundary samples at both mesh qualities. Exclude the ship's own response from its entry test. Replace the centre guard, three-entry limit and first-front-only wet ramp (2–4). Key arrival, retained depth and drying by position. Keep the existing sheet and falls on emergence (`blender/ship_water.py:386–404`) in that same water budget. Pass the volume already taken aboard to 1026b.
5. **Keep one white line and one wet history.** `blender/surroundings.py:2902–2924` takes the maximum of caps, surf, edge, wake and wash. The separate hull strip, the wrap reading `fr_df.y` (`blender/wading_look.py:19–35,51–67`) and the flood wrap (`blender/ship_flood.py:415`) sit outside that comparison. Clip and combine at the final contact. 0864a's `sea_rows` (86–90) reads waves and swell. 0890f's vertical white line reads the stored ship sea level. Neither measures the finished disturbed surface. Preserve the split between ship steel and tug/load materials seen on float-on.
6. **Require the keys.** Include a change of fitted origin (5). Check after the last rebuild, including `world.apply` in `blender/queue.py:2983`, and on direct render. Missing or stale helper, pose, selection, openings, level, sea, fps or duration must stop the picture with a rebuild message. Read keys in either direction. Stop and undo must restore the original materials. The live patch empties geometry on save and recreates it on demand (`blender/moving_water.py:2082–2111`). Its frame callback gets 45 ms in the view and unlimited work in background (55,1973–1987). It cannot serve as the keys-only record.
7. **Acceptance.** Keep the four views of boat and shaft together, calm and waves at −5, 0, +5 m. Add the faults above, a fast boat passing a different moored ship and a stale-key render. Compare actual height, first wet frame, foam and wet line through Play, jumps, a second Build, undo, reopen, Fit and render. Time Build and a frame with and without the 11,500 parts, record peak memory. Those are gates for 1026a.

## What I did not prove

- I stepped consecutive frames, jumped and reversed in background Blender. I did not time interactive Play, its 45 ms fallback or Windows GPU output. The broad local test selection was stopped after 18 passes in 16 minutes to concentrate on the combined scenes. No full-suite result. No GitHub run.
- I ran the animation job setup and rendered individual frames locally. No remote queue, full movie, motion blur or production-quality comparison. The job-prepared pictures at 180 and 1,576 differed in RGB from the direct renders. The coordinates matched and the dry fourth deck remained visible. I did not isolate the pixel differences from the changed render settings.
- Counts of strips, groups and attributes cannot establish one visible crest, one white pixel or one wet band everywhere, especially in overlapping wakes. I tested a hand-keyed stop and departure, separate sailing speeds and the depth crossing at the route decision. No continuous voyage from deep water through a harbour, sinking and back in a single Build. No private models or clips. The proposed 1026a cases are future checks.

## Fix rows

| Title | Files in addition to regression tests | Size |
|---|---|---|
| 1 · Keep harbour water outside the ship's own flood | `blender/moving_water.py`, `blender/wading.py`, `core/moving_water_hulls.py`, `blender/ship_flood.py`, 1026a sea_room | Large |
| 2 · Keep every deck entry, or stop Build at the limit | `blender/ship_flood.py`, `core/ship_flood.py` | Medium |
| 3–4 · Trigger on the first wet sill and finish a partial front safely | `core/ship_moves.py`, `core/ship_flood.py`, `blender/ship_water.py`, `blender/ship_looks.py` | Medium |
| 5 · Invalidate ship water when Fit moves the datum | `blender/surroundings.py`, `blender/ship_moves.py`, `blender/ship_water.py` | Small |
| 6 · Hand a moving hull to a real wake and back at rest | `blender/moving_water_hulls.py`, `blender/moving_water.py`, `blender/wading.py`, `blender/vessel_sail.py`, `blender/wake.py` | Large |
| 7 · Move the skin with the prop and combine contact foam | `blender/water_edge.py`, `blender/wading_look.py`, `blender/surroundings.py` | Medium |
| 8 · Restore one modifier order on every sync | `blender/surroundings.py`, `blender/wake_waves.py`, `blender/wake_fast.py`, `blender/wading.py`, `blender/ship_flood.py`, `blender/water_edge.py` | Medium |
| 1026a · Validate the dry spaces and water keys before a picture | `core/sea_room.py`, `blender/sea_room.py`, `blender/underwater.py`, `blender/queue.py`, `blender/render.py` | Large |
