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

#### 31 December evening · Follow-up to run 52984919444

**Seven together.** Merged main `9e85f675c` through 0.2.752 into the task branch, including 0.2.750. All seven Done rows and What's new entries remain. Kept the quay foam and truck cab questions and rebuilt the tour. All 156 sets, 378 stops and 1,022 guide questions from both sides appear once. The only step differences were the same 11 crane curves reported below. Main had no change to that reference. Kept the branch copy.

**Why the run stopped.** The local precheck skips the timing rule. I ran it separately for a full push on this branch. It named 19 files before and none of ours afterwards. The remaining warning concerns files already on main.

**Timing.** The first measurements shared the machine. The normal plan fit, but the test with a third more work wanted 181 jobs of 178. Repeated the six longest files individually with `tools/ci_status.py --time`. Three still exceeded four minutes. Separated the river film from the other hull checks and split both big-ship files by subject. Reran all six pieces. The 22 files now take at most 229 seconds each here. The growth test passed with the original limits. No change to app code or the planner in this follow-up.

**253 tests passed locally** on Linux, four CPUs, Blender 5.2.3 as a Python module. All 239 ship and water cases still collected once. Compared all 189 test functions including decorators before and after the moves. Their code is identical. Another 14 checks covered tour and PC references, guide questions, timing and job planning. The local precheck passed with 178 jobs. It compared versions with main only.

**Undo.** The standalone Blender archive and checksum returned HTTP 403. A temporary launcher ran the unchanged fast-boat script in a separate background process using the module and factory settings. All three Undo and Redo rounds passed. The standalone executable, Windows and GPU remain unverified.

**Handoff.** One new full run requested after the red precheck. Only the running row went to main. This workspace allows Git over HTTPS for selected repositories and blocks the GitHub Actions API. The lead needs to check the verdict. No queue or merge into main. Assigned GPT-6.3 Astra · High. This session identifies GPT-6 without a visible picker suffix or effort. Medium would have sufficed for this timing follow-up. No subagents.

#### 31 December afternoon · Follow-up to run 52968536672

**All seven together.** Brought main `ebfa21b77` into the task branch after 1022 landed in 0.2.748. Kept the far shore update before the deck flood and final edge update, and kept both the 0890f report and the 0890f3 brief. Main's whole Learning hub sets stay. The shared list tool again reported the same 11 crane curves described below. Main had no change to the stored step reference since the fork. Kept the branch reference, including its ship settings.

**Delete, Undo and Redo.** Blender may unlink the container or clear its reference completely. In the latter case the old code could no longer reach the foam through the container. The new test failed with its wet band still visible. The app now uses the key on the floating rig to hide just that object's foam and band in the view and render. The existing update after Undo and Redo checks them again. No new work during playback. Both forms of deletion passed twice through Undo and Redo with the buoy still visible.

**Guide.** One contents entry for **Poses & exploded views**. The link and search result for **Exploded views** still go straight to it. Motion went from 1,009 to 992 pixels in local Chromium at 1920 × 1080. The limit stays 1,032. The ground marks question came fourth with twenty extra sections. Joining the headings also moved the bearing question to fourth. With both suggested rows in the word list, both now come first in the built guide. All 46 guide and search tests passed. Chromium blocks local file URLs here, so Playwright loaded the test HTML in memory.

**Local checks.** Linux CPU, Blender 5.2.3 LTS as a Python module. All 143 tests passed in this follow-up, including the 46 above, 67 float, sea, wake and flood tests, four more on the moving edge and 26 on compatibility and the shared lists. The local precheck passed with 177 jobs planned. It compared versions with main only.

**Window test.** The standalone download and checksum returned HTTP 403. The module has no interactive window and crashed with the window override. With the background context and explicit undo steps, the float UI script's checks for Build, Stop, deletion and two rounds of nine steps back and forward passed. The full window test, Windows and the GitHub verdict remain for the lead. This environment permits Git over HTTPS for selected repositories and blocks the Actions API.

**Runs and effort.** One new full run requested after the combined run failed. No queue or merge into main. Assigned GPT-6.3 Astra · High. The session identifies GPT-6 without a visible picker suffix or effort. High was appropriate for Blender's two deletion paths and repeat Undo. No subagents.

#### Earlier work

**31 December · Seven tasks together on `task/1026d-one-order`.** The original 1026d change (`74a6db4b0`) started with the common water work on 1026e. It now includes 1026c `b76b3c041` and 1026e `9e503cefd`, then 0890f `5b601ec1f` (including 0864a `4a8c4a3db`), 0862e `89410063d` and 0838d `890fce268`. Updated through main `830f5a8e9`. All seven have their own What's new file and a Done row on this branch. Only the running line went to main. The lead handles the queue and merge after approval of 0890f and 0838d.

**What changed since run 52858361052.** The marks for `fr_wr` and `fr_wz` came with 1026e. Both are derived wake data. The speedboat question used to put the demo, deck cranes and big ships first. It now finds **A fast boat** first. When the guide joined the chapters, the last list in **Big ships** took in the anchor of **Poses & exploded views**. That lost two pose questions in the app. Closed the list before the anchor, also before **Let it float**. Checked the headings in the built page.

**The first sea after Build.** The combined PC check still warned when nobody moved the sea. At the first flood sync the surroundings stood at −5.467 m and the sea at +2 m inside them. Blender still reported 0 m in world coordinates. The next sync and render saw −3.467 m. The first attachment now lets Blender update the scene before saving the height on the ship and its wet steel. Existing references stay fixed. The new test failed at 0 m before the change. The unchanged `motion.big_ships` check passed in 36.3 s including the render and Stop. The pontoon came up on its timber after a 10.9 m dip.

**Learning hub.** Kept main's `_tour_make_part`, tests and planning for whole sets. The six pieces cover 154 projects and 372 stops. The earlier timing splits in the 1026e report below are superseded. The list tool flagged the six different descriptions. They agree with main. It also wrote different key counts for 11 crane curves. Both crane projects built from clean main `fe7467f06` on this machine gave the same 11 counts and matching curves as the combined code. Kept the shared reference from 0890f, including its ship settings, without recording machine-specific crane changes.

**One order.** Horizon → Waves → Shore → Wake waves → Fast boat → Moves → Flood 1, 2, … → Water's edge → FR view cut. The builders use `core/sea_order.py` and move existing modifiers in place. A cached edge checks too. The owner allowed the ordering calls in **`blender/wading.py`** and **`blender/ship_flood.py`**. The latter is the only overlap with 1026c, at the old “before Water's edge” block. No change to its flood calculation.

**Playback.** In the first build the old last-position check asked for setup on every active picture with an edge. On the beach-machine film that cost 0.53–0.66 ms each time. The builders already put Moves in place. Writing a picture now only sets it up if the modifier or its node group is missing. A test that refuses a second setup failed before this change.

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

**Original checks.** 69 distinct local tests passed across the sea order, water edge, wake, wading and flood selections. Before the fix a manual −3 m move left the measured centre at 0.002 m and a cached sync left the edge ahead of Shore. Both regression tests now pass. All 720 insertion orders passed. The 25 kn test compares the actual coordinates after each sync, undo/redo and reopening. The prop test covers a move by hand, parent keys added after Fit, jumps in both directions, reopening and a full set of moving slots. The public crate covers a built step. The harbour test now requires Moves immediately before the edge. The user guide built and the local function, compatibility, test group, stamp and task-list checks passed.

**Combined checks on Linux.** Blender 5.2.3 LTS as a Python module, CPU only. Across the selections and reruns, **241 distinct tests passed**. The first 167-test water selection had 165 passes, the first-sea failure and one skip. After the fix, all 16 flood tests passed together, including the new test. Moving the sea 40 cm still warns and putting it back clears the warning. Fit still stops a stale render and queue setup. Three beach-machine checks passed, including frame jumps and reopening. The other three PC checks passed too, for the pile and crate, the fast boat and a mooring barge.

All 37 guide and search checks passed, as did 33 checks of field marks, colours, lists, tour coverage and test planning. The local precheck passed with 176 jobs planned. The one skip was the standalone fast-boat Undo and Redo test. This machine has the 4.3.2 executable and the official 5.2.3 archive and checksum returned HTTP 403. Check that test on GitHub.

**Timing.** The midday note moves 1012 to 1032. Checked 1012's changes. They cover tour builds and PC check Heavy, leaving the separate `vehicle_ride` clash test and its 150 s allowance unchanged. That test passed here in 251.03 s on the clock, within its processor-adjusted limit. No test limit changed here.

**Runs and effort.** The original full run 52858361052 was red. One combined full run requested for this follow-up. This cloud workspace allows Git over HTTPS for selected repositories and blocks the GitHub Actions API. The lead needs to check the verdict, including Windows. No GPU or Windows check here. Assigned GPT-6.3 Astra · High. The session identifies GPT-6 without a picker suffix or visible effort setting. High was appropriate for the order of scene updates across branches. No subagents.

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
