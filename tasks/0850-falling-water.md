# 0850 – Falling water in the app: waterfalls and weirs (0850a – c)

**Started by:** owner, 22 Dec 2026, on the pictures of 0631e round 2: **"way 1"** = R1, drops worked out from the time.
**Before it:** 0631e (findings, two rounds). Branch `claude/water-animation-0631e-v5x12k`, `tasks/0631e/round2/`: `FINDINGS-2.md`, `r1.py`, `lib2.py`. A design to learn from; it was never app code.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | The fall and the weir: shapes, drops, foam, in the scene | **now** |
| **b** | In the Water step: pick, change, tour, guide | after a |
| **c** | Study: water that reacts to what is in it (wheels, legs, piles) | after a, 0846a, 0847a |

**Not:** R2 (simulated water) · the shore's surf (0842) · the sea.

---

# 0850a – The fall and the weir

**Who:** worker · **Model:** Opus · effort High (new geometry, render time) · **Status:** done (30 Dec) · **Branch:** `claude/elegant-hypatia-8rd6o6`
**Area:** new `core/falls.py` (no Blender), new `blender/maker_falls.py`, tests; `blender/maker_water.py` only its hook. No button yet, no version

**First push:** `tasks/0631e/` of the branch above, to `main` (`[skip ci]`), so its scripts and findings are kept.

1. **From the river itself:** `core/water.py` already lists where a river drops (`Fall`: place, height, width). Every such place can become a waterfall or a weir; both follow when the river, its level or the ground changes.
2. **Mend what still looked fake in way 1** (the lead's and the worker's own words):
   - it falls too evenly, like heavy rain: **thick ropes, thin places and holes**, that change slowly in place and time;
   - the foot is too quiet: it **heaves, boils and splashes off the stones**, foam breaks into rafts and drifts down the river;
   - no hard line between slope and foam at the weir.
   Way 2's pictures show what is wanted in both places.
3. **Rock and lip:** stones in the lip that split the flow, stones at the foot, dark wet rock beside and behind the water, no gap at the banks. The same number gives the same rocks; Shuffle gives others.
4. **The weir:** a concrete sill with side walls and a plain gate; it holds the level above it.
5. **From 0.3 to 10 m high and 1 to 30 m wide.** A low one is a rapid, not a tiny waterfall. Say where it stops looking right.
6. **No simulation, no bake, no file.** Played from the time by nodes: right at any frame, in the render queue, backwards. What is worked out is not saved, only the choices. Ready in 5 s (the study: 11 – 29 s).
7. **Render time**, against the same picture without falls, web machine, Cycles, 1600 px:

   | | Study, Detailed | Goal, Detailed | Goal, Simple |
   | --- | --- | --- | --- |
   | Whole fall | 3.0 x | 2 x | 1.5 x |
   | Weir | 2.5 x | 2 x | 1.5 x |
   | Foot, close | 7.3 x | 3 x | 2 x |

   Close by, the cost is many see-through layers behind each other: fewer and larger mist puffs, drops that are not see-through, only what the camera sees. A goal that cannot be met without losing the look: show both pictures and the numbers.
8. EEVEE: not black, not thin. Its speed only counts on the owner's PC.
9. An older project with a river looks as before until a fall is added.
10. A subagent tries to break it: a river that bends at the fall, two falls close together, a fall into a lake, a level dragged up until the fall is gone, undo at each step.

**Pictures for the owner's OK before queueing** (`tasks/0850/`): fall 2 m and 6 m, foot close by, weir, a rapid, way 1 of the study beside each; **a 4-second clip** of fall and weir. Then `[full run]`, report, queue with `--no-version`. `FALLS-API.md` for b.

## Report 0850a (23 Dec 2026)

**Chat / date:** Claude Code on the web, Opus · High, 22 – 23 Dec 2026. The effort was right: new geometry, and the tester found faults that all of the
author's tests had passed.

**What changed**

- `core/falls.py` (no Blender): works out rock, water surfaces and the start of every drop for a waterfall, a weir or a rapid from the river's own drop
  (`water.Fall`), the terrain and a few choices. `blender/maker_falls.py`: puts them in the scene and follows the river. `blender/maker_falls_look.py`: the nodes
  that play the drops, foam and mist from the scene's time, and the materials (the pool's and the falling water's patterns each worked out only where they show, plain for shadows). `maker_water.py`: three hooks and the hole in the river's own mesh.
- **The even rain is gone:** thick torn ropes, thin places and holes that wander; the foot heaves and boils, splashes off the stones, foam rafts drift down the
  river. The weir and its foam are one surface without a line between them.
- Stones in the lip and at the foot, dark wet rock, concrete weir with side walls, a gate and piers (one per 6 m). Same number = same rocks.
- Only the choices are saved (one short text). No bake, no file.
- **A long slope is a rapid:** where the river runs down a slope instead of over a step (longer than 1.6 m and than half its height), white water is drawn on the
  river's own surface, whatever kind was picked, and `words` says how to get a real step.
- Hand-over for 0850b: `0850/FALLS-API.md`. No button, no version, no tour, no guide.

**Second round, after the owner's "Improve further" (23 Dec)** – the author went over the pictures at full size:

- Stones in the lip were balls on a shelf: now broken pieces of the ledge set into it. Bank stones sit in the ground; none hangs over it.
- The foot is lower and more broken, with bursts of spray haze where the water lands (most at 6 m and 10 m high: the big foot is no longer quiet).
- Drops from fine to big, the fine ones slowed by the air: before, one size looked like sprinkles. No sharp blue patches in the pool; whiter and greener tongues
  run down with the water.
- A fault found in the clip, on `main` never: a grey veil over the whole fall in 6 of 100 frames. The torn water had by chance the same number of points at the
  two moments of a picture, and the motion blur took one moment's points for the other's. The numbers can no longer be equal (`_own_count`), with a test. The
  still pictures and times are from just before this mend; none of them shows the veil.
- The falls are worked out about twice as fast; Simple costs about 15 % less than it did at the start of this round.

**Tested and measured** (web machine, 4 cores, no graphics card; Cycles, 1600 x 900, 32 samples, frame 40; second round)

| Picture | Without falls | Detailed (goal) | Simple (goal) | Study |
| --- | --- | --- | --- | --- |
| Whole fall, 2 m | 232 s | 359 s = **1.6x** (2x) | 326 s = **1.4x** (1.5x) | 3.0x |
| Weir (the 2 m fall in the back) | 151 s | 284 – 298 s = **1.9x** (2x) | 219 – 253 s = **1.6x** (1.5x; rounds 1.67, 1.45) | 2.5x |
| Foot, close by | 343 s | 906 s = **2.6x** (3x) | 663 s = **1.9x** (2x) | 7.3x |

  Ratios from processor time, the three kinds taking turns (weir 2 rounds, fall and foot 1): the machine's own speed drifts within an hour, so the seconds
  are not comparable with other days. **Simple at the weir is just over its goal** (1.56x on average): a plain white surface instead of the water already
  costs about 70 % of it, so the material has little left to save. Detailed beside Simple: `0850/simple_weir.jpg`.

- Ready: 2 m x 5 m fall and 1 m weir together 2.6 – 3.5 s in the scene (Simple 1.9 – 3.3 s); 6 m x 8 m 3.0 s; the largest, 10 m x 30 m, 5.3 s – **just over the
  5 s goal**.
- EEVEE (drawn by the processor, 960 x 540, `fall_eevee.jpg`): nothing black, the water is not thin. Its speed is for the owner's PC.
- Undo and redo in the real Blender after every step, a level dragged until the fall is gone and back, save and open: all right (`tests/falls_undo_child.py`),
  plus random runs of 45 steps each: 9 by the tester on the first version, 2 more on the mended one, no fault.
- New tests: `test_falls.py` 88, `test_maker_falls.py` 15.

**Where it stops looking right:** 0.3 – 6 m high looks right close by and from afar. At 10 m x 30 m it is right from some 30 m away. Below 0.8 m it is always a rapid. Above 10 m or 30 m the app says so in words.

**The independent tester** (a subagent that did not write the code) found eight things; mended, each with a test: a hole of 45 – 60 m² in a lake below a fall; a fall
that jumped to the neighbouring drop when its own was dragged away; a wall of water on a long slope; an open slot beside a weir in a bend; the lower end
standing above a steep river; rocks floating beyond the terrain's edge; a damaged text that raised an error. Its small ones: the corner at a bend is closed;
two drops 1 – 2 m apart still show a water edge up to 23 cm high (was 75). Not changed: moving the river's first point works the falls out again
(the ripples count from there).

**Runs on GitHub, rounds 1 and 2:** lane runs only (8 finished: 7 green; 1 red – the widest 10 m fall had more drops than its test allows, now at most 450,000; 1 cancelled by a newer push). No `[full run]` yet: after the owner's OK.

**Also mended:** `tests/water_undo_child.py` asked for the river to be drawn three times after an undo; it failed on `main` too.

**Open points**
- Plants are not kept off the rocks: a plant layer may put a tuft on a stone (0850b or the plants lane).
- Cycles logs "closures exceeded" – the river alone does it too – and leaves the unbroken water sharp in motion blur (its mesh tears differently each moment). The
  drops do blur.

---

## 0850a – third round: river and fall are one water (owner, 23 Dec 2026)

**"Improve the water moving between the river and the waterfall, to make it look more fitting to each other. This should happen automatically when a waterfall is created in the final app."** The fall itself, the rocks and the foot are good; the two places where river and fall meet are not. What the pictures show (lead):

1. **Above the edge** the river lies calm and mirrors the sky up to a straight line, and there the fall begins. In a real river the water feels the edge before it gets there: over a length of about three to six times its depth at the edge it runs faster, sinks, gets thinner, its ripples stretch into long lines towards the gaps between the stones; the stones draw a V in it; then it bends over the edge as a smooth dark tongue and **tears into white only on the way down, at a different height everywhere**.
2. **Below the foot** white and waves end where the fall's own piece ends. They should die out: boil, then foam in lanes that drift off with the river, get thinner and close, waves that run out, then the river's own quiet ripples, over a length that grows with height and amount of water.
3. **One water:** colour, clearness, mirror and small ripples are the same above, on the fall and below. In the weir picture the water above is light blue, below it dark green, and the strip in the wall's shadow looks like another material.
4. **One movement:** what drifts on the river speeds up towards the edge, falls, and slows down after the foot. Nothing slides at another speed on either side of a line, nothing appears or disappears at one.
5. **At the banks** the water meets ground and rock without a cut edge, with a wet band, in the river and beside the fall alike.

**By itself, no button and no setting:** it is part of `MF.add`, for waterfall, weir and rapid; it follows the river's width, bend, depth and speed and the amount of water; it is worked out again when the river, its level or the ground changes; falls that stand already get it. Two falls close together share the water between them. No river before or after (a lake above, a pool below): it still fits.

**Show it from where it is seen:** from upstream over the edge · from the side along the water · from above · from downstream · each before and after, fall 2 m and 6 m and the weir. **A clip of 6 s in which the camera goes along with the river, over the edge and on.** Measured at both seams in a test: height, slope, colour and speed have no jump. The time goals of point 7 stay; say what this round costs.

**The owner's OK on these pictures, then** `[full run]`, report, queue.

### Report of the third round (24 Dec 2026)

**What changed** – all of it by itself, part of `MF.add`; standing falls get it (`core/falls.VERSION` 2, `maker_falls_look.VERSION` 5):
- **Above the edge** the fall's own water now begins 6 m up a small river (more at a deeper one, never past another drop's share): it speeds up from the
  river's speed, sinks up to 15 cm, draws together towards the gaps, bends over the edge smooth and dark, and tears 0.03 – 0.3 s after the edge – another moment everywhere.
- **Below the foot**: boil, foam in lanes, waves that run out, over 14 m below the 2 m fall and 20 m or more below 6 m, longer with more water.
- **One water**: the fall's water is the river's own material. Its separate "churned" colour is gone; the flow's ripples come in from 0 and go out to 0.
- **One movement**: the pattern's time is added up from the water's speed, from the calm river to the calm river. A river with falls now runs at the speed of its calm
  water (its drops were counted in: 3 m/s on the test site instead of 0.8).
- **Banks**: the last centimetres thin out over the wet ground on an uneven line, in the river and beside the fall. Pale flecks that lay on the river like rain
  (light through crests of a millimetre) are off on a river with falls.
- **Round bends** the water follows its river; its hole in the river's mesh is a chain of four-cornered pieces (`core/falls.Frame`, `cut_mesh`). **Two falls close together**: the
  upper one hands its foam, ripples and pattern to the lower one.
- `maker_water.py`: two hooks more (`DRIFTS`, `LOOKS`). A river without a fall keeps its material and mesh (tested; also after its last fall is removed).

**Measured at both seams** (`tests/test_falls.py`, 5 sizes x 2 speeds, waterfall, weir, rapid): height within 4 mm, slope within 0.02, white and the flow's ripples 0, speed within 6 %
of the river's. The test found a gap of up to 3 cm where a wide fall's water began and a step in speed at the edge; both mended.

**What it costs** (web machine, 4 cores, Cycles, 1600 x 900, 16 samples; processor time against the same picture with the river whole and no falling water):

| | Detailed (goal) | Simple (goal) | round 2, Detailed / Simple |
| --- | --- | --- | --- |
| 2 m fall | 1.71x (2x) | 1.29x (1.5x) | 1.55x / 1.41x |
| Weir | 1.79x (2x) | 1.54x (1.5x) | 1.93x / 1.56x |
| Foot, close by | 2.18x (3x) | 1.57x (2x) | 2.64x / 1.93x |

The rounds are not quite like for like: round 2's comparison picture had an empty river bed under the fall, this one has the river.

**Ready in** 3.9 s for the 2 m fall and the weir together, 3.7 s for 6 m, 5.0 s for 10 m x 30 m (goal 5 s; round 2: 2.6 – 3.5 s for the two, 5.3 s for the largest). Another number of rocks: 1.2 – 2.8 s.

**Pictures** (`tasks/0850/`): `round3_2m.jpg`, `round3_6m.jpg`, `round3_weir.jpg` (before | now, from upstream, the side, above, downstream), `clip_flight.mp4` (6 s, along with the river, over the edge and on),
`round3_eevee.jpg` (nothing black or thin; its speed only on the owner's PC). Again: `pictures.py <view> … cam=up|side|top|down|flight`.

**Runs on GitHub:** two lane runs: one red (two new data names not listed in `fields.json`), then green on the final app code. `[full run]` after the owner's OK. No independent tester this round: the seams are measured.

**After the owner's OK (29 Dec): the merge with `main`** (30 Dec 2026)
- **The falls' cut and moving water's holes (0862) are both in the river's mesh**, whichever is written again (`maker_water._write_body`). More was needed: a window of moving water also lay
  over the fall's own water, two surfaces on each other. Now no moving water is drawn where a fall draws the water; at that border it is the river's to the last digit.
- **Tested** (`test_maker_falls.py::test_moving_water_and_a_fall_never_lie_on_each_other`, fall first and pile first): one water surface over 99.5 % of 1,270 points and more, height at the border
  within 5 mm, also after the fall or the pile's tick is taken away and put back. Pictures looked at: no line at the border; the 2 m fall as he approved it.
- **What it leaves out:** a pile that stands in the falls' own water (up to 14 m below a 2 m fall) makes no waves there; the panel says so in one line. 0862f can carry them through.
- `fr_a` **and** `fr_n` were in use on `main`: now `fr_fall_a`, `fr_fall_n`. Two undo tests in a real Blender (falls, water; skipped on GitHub) stopped on a missing library since `main` has the parts library: mended.
- Times for the two new test files are recorded by hand in `tools/ci_times.json` (75 s, 105 s).
- **Runs on GitHub:** one `[full run]` (52653782406), green. One piece needed a re-run: a time limit of the test tour (`test_tour_go_2.py`, 118 s of 114 allowed) on a slow machine; none of its projects has a waterfall, and the ones measured here take as long as on `main`.
- **Queued with `--as-merged`:** the queue's check named five keys of `tests/data/compat/fields.json` (`fr_cable`, `fr_kind`, `fr_max`, `fr_min`, `fr_toolpath`). Nothing was taken out: the list
  was written again from the merged code (`compat_fields.py --record`), which added files that `main`'s list lacks (`lifting_ship_rows.py`, `gear_slings.py`, `lifting_shapes.py`, `gcode.py`). Compared row by row: all of `main`'s are there.
- Model and effort: Opus · High, right for the solver-like water; the merge alone was Medium work.

**Open points of this round**
- A river without a fall keeps the pale flecks and its too fast ripples: `maker_water`'s look, for its own task.
- In the clip fine drops show as light dots over the smooth water at the edge for a moment, and the sun's glint there is drawn in small steps by motion blur.
- The bank line is soft by a few centimetres; the wet band on the ground is the terrain's (12 cm above the water), on its 0.5 m grid.

---

# 0850b – In the Water step

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (30 Dec 2026) · **Area:** `ui_maker_water.py`, `ops_maker_water.py`, functions, places, tour, PC check, guide

1. Where a river drops, a small mark in the view and a row: **Nothing · Rapid · Waterfall · Weir**. The app proposes; it never adds one by itself.
2. First rows: kind, how much water, Simple / Detailed. The rest under More: stones, mist, gate open, Shuffle.
3. Click on a river where there is no drop: **Make a drop here**, with the height.
4. The 3D page: a still picture of the fall or left out with a line that says so.
5. Tour stop, PC-check line, guide with pictures. Every step one undo. Client view: look only.

### Report 0850b (30 Dec 2026)

**What changed**
- **7 Water, a river picked:** a line says how many drops it has, with a row for each ("Drop 1 · 2.00 m · nothing (a waterfall fits)"). For the picked one: **Nothing · Rapid ·
  Waterfall · Weir**, **Water** (Little, Normal, Much, Flood), **Detail**. Under **More**: Stones, Mist, Gate, Shuffle. The app never adds a fall by itself.
- **Marks in the view:** blue over every drop, orange over the picked one; a click picks it.
- **Make a drop:** type the height (0.3 – 10 m), click on the river. Above it the water stands level, below it the bed is dug until the river is as low by itself.
- **Buttons instead of sliders** for the settings: each change is worked out again (0.2 – 4 s), and a slider would do that at every mouse move.
- **Remove the river** is the button's new name at a river: under the drop's rows "Remove" read as if it took the drop.
- **3D page:** the falls stand still, without drops and mist, and the line "Not on the page" says so.
- Tour set "falls" with one stop, PC-check line `scene.falling_water`, two functions, guide with three pictures, four search questions.

**Found on the way and mended**
- **On a whole 3D page the falling water was missing**, though the test of its pieces passed: one 2 m waterfall is 420,000 triangles, more than the page may have, so its water was left out.
  A fall now goes along with at most 45,000. The test page with the crane, a waterfall and a weir: 210,660 triangles, 3.8 MB; looked at in Chrome.
- A drop of exactly 0.3 m vanished by rounding.

**Tested** (web machine, 4 cores, no graphics card)
- Real app: 22 of 22 checks, 8 of them new (Make a drop clicked, undo and redo as one step each, both kinds, a mark clicked).
- New tests: `test_water_drop.py`, `test_maker_falls_step.py` (15). The tests of water, falls, 3D page, guide, tour, PC check and saved fields pass.
- `test_module_props.py::test_undo_and_redo` fails on this machine, and on `main` here too.
- Measured: a waterfall and a weir with their two drops made in 3.8 – 4.5 s; one setting changed in 0.2 – 1.3 s.

**Open points**
- **Wet patches on a river's bank** (older than this task, a river without a drop has them too): along a slanted river the wet edge comes and goes every few metres, because it is
  judged on the ground's 0.5 m grid (`core/water.bank_height`). At a low camera it looks like flat blue patches in the grass; seen in the guide's picture on the upper stream. Worth a small task.
- **A river on the 3D page is a flat dark strip** like a road. Older too, but beside a white waterfall it shows.
- Plants are not kept off the rocks (0850a's open point): the guide says to erase them there.
- Speed in the view and in renders on a graphics card: only on the owner's PC.

**Runs on GitHub:** one `[full run]` (52673908397, on 41efd92ba), green. One piece needed a re-run: the lesson tester (`lessoni`, 39/40, "side panel closed: Show me still does the
step"); this task touches no lesson, and the same check was red by chance in 0824 and 0883b. Its cause is still not looked for.


**Model and effort:** Opus · Medium, right.

### 0850b, second round: in a real place (30 Dec 2026, afternoon)

**What changed** – `main` (0.2.736) and 0863c's branch (a24ecc69) merged in; `fresing_render/__init__.py` has both start-ups. Tried on three invented places from map data (600 x 600 m, streams of 2 m):
- **The buttons work there:** weir and waterfall on each stream, 1.5 – 5 s for a drop and its kind; rendered and looked at. Making the place again leaves nothing of the falls behind.
- **A thin stream is easy to hit now:** with the whole place in the view a click up to 12 pixels beside the water counts (at least 1 m, at most 15 m; before always 1 m = 2 or 3 pixels).
- **A drop that costs the one above it says so:** a stream that ends in a lake cannot go deeper, so its water rises. A 2 m drop below a 1 m weir left 0.51 m of it, without a word.
- **A wide river from the map is a lake** with one level. A click on it says that now, instead of "Click on a river's water".

**Tested:** `tests/test_falls_real_place.py` (3, new); the tests of real place, water, guide, tour, PC check, saved fields; real app: Water step 22 of 22, Real place 24 of 24.

**Open points**
- The village that ships with the app has no stream, so the PC check does not try the falls in a real place. One stream in its map would do it (the map belongs to 0863).
- "Make" takes the user's falls away without a word: 1015a.

**Runs on GitHub, second round:** one `[full run]` (52764534788, on dc0f0feaa), green. "Test suite 43" needed a re-run: it was stopped at its time limit after all
32 of its files had ended "ok" (none of them this task's).

**Not queued yet:** 0863c was not on `main` (11th in the train's queue at 15:36). When it is: `python3 tools/merge_train.py --queue --task 0850b`.

---

# 0850c – Study: water that reacts to what is in it

**Who:** worker · **Model:** Opus · effort High · **Status:** brief later (lead) – after 0850a, 0846a, 0847a. Findings and pictures only.

The owner asked on 21 Dec whether a vehicle driving through the river does anything to the water (today: nothing), and on 22 Dec for water that moves round objects: a hull, rocks, tyres. To look into: bow wave, wake and foam round wheels and legs · drops thrown up by the wheels, with 0850a's drops · wet tyres and tracks on the bank · a warning when it is too deep · the cost, worked out at Build and only near the vehicle and camera.
