# 0862 – Water that moves round things (0862a – g)

**From:** study 0796 (`tasks/0796-study-water-round-moving-things.md`: sections 2 – 8, faults left for the build). Prototype: branch `claude/intelligent-allen-plxbz0`, `tasks/0796/proto/`. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** rocks, piles and wheels in rivers and ponds first, live, with foam and spray; hulls right after · worked out on any graphics card inside Blender, on the processor when a card cannot (coarser cells) · real 3D water later, for close-ups, after the owner's test on his card · only a part that is ticked moves the water; a part that stands in water says so in grey · white only where water breaks, gone after about two seconds, a slider Foam.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0862/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

This is for water round rocks, wheels, piles, hooks and hulls in rivers and harbours. A ship on the open sea is 0838 / 0839; falling water is 0850.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (W-A) | The solver, no Blender | Opus · High | **now** |
| **b** (W-B) | The tick "Moves the water", in the app | Opus · High | a |
| **c** (W-C) | The look: foam, ripples, spray | Opus · Medium | b |
| **d** (W-D) | Wheels and tracks, wet tyres | Opus · Medium | b, 0847c |
| **e** (W-E) | Hulls in rivers and harbours, lakes and sea | Opus · High | b, 0839b |
| **f** (W-F) | Hook, pipe, cable; dripping | Opus · Medium | b, 0850a |
| **g** (W-G) | Real 3D water near the part | Opus · High | 0861d, the owner's test |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0862a – The solver, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** done (23 Dec 2026) · **Branch:** `claude/great-pascal-b1f2cj`
**Area:** new `core/moving_water.py` (processor) and its twin for the graphics card in a file of its own, tests, `tasks/0862/WATER-API.md`

From `flowpatch.py` and `flow_gpu.py` of the prototype:
1. A patch of shallow water round the part that lies exactly in the app's river (0.0 mm at its edge); an empty patch stays the river.
2. **The report's list "Left for the build":** here an open hull without a deck, a river edited later, and kept pictures that are never thrown away (a limit on memory), each with a test that failed. The others (undo, names, hidden parts, modifiers, a move without a key) go to b.
3. **Exactly how much of a cell is covered** by a body, so nothing jumps as it moves; hulls open or closed; a thing thinner than two cells makes a ring, never a 35 cm wave (the study's cable).
4. Reads the ground at every picture (a rut fills by itself: 0861), carries the cloud, gives back foam and spray points.
5. The same film from the same input; states kept, a jump gives what playing gives. Steady for tools that race, stop, leave and come back.
6. Known behaviour as tests: rise at a pile, dam break, wave angle, closed box. Say what does not fit (swirls leave too slowly).
7. Processor: at most 25 ms a picture at 10 cm cells on the web machine. The card's twin gives the same water; not tried on a real card is said.

**An independent tester** tries to blow it up: dry bed, a wall of water, a body as wide as the river, a step of 1 s.

## Report 0862a (23 Dec 2026)

**Done.** The solver, its twin for the graphics card and the hand-over note **`tasks/0862/WATER-API.md`** (for 0862b – f and
0861). Nothing in the app yet: no button, no version, no saved field.
- `core/moving_water.py`: `Patch` (a window of shallow water), `lay` / `without` (into the app's river), `Film` (the pictures of an
  animation). `core/moving_water_things.py`: `Thing`, how much of every cell a part takes up.
- `blender/moving_water_gpu.py`: `CardPatch`, the same water on the graphics card; it goes on with the processor when the card fails.

**The three from "Left for the build"**, each with a test that fails without the fix: an open hull keeps the water out
(the study's code: 0.18 of 1.8 m³) · a river edited later is noticed · kept pictures stay under a limit.

**Measured (web machine, one core)**

| What | Result |
| --- | --- |
| Edge against the app's river | 0.0 mm (measured on the mesh: 0.00002 mm); an empty patch is the river to the bit |
| A picture at 10 cm cells, 14 x 13 m | 19 – 25 ms (limit 25); at 5 cm 95 – 140 ms |
| 10 cm cable at 1 m/s | ring of 1 – 2 cm (study: 35 cm) |
| Rise at a pile, 0.6 / 1.2 / 2 m/s | 29 / 100 / 261 mm (book 18 / 73 / 204) |
| Dam break · V in shallow / deep water · closed box | 3 mm off · 33.5° / 19.7° (34.9° / 19.5°) · nothing lost (1 part in 80 million) |
| After the last thing left | the river again within 12 s |
| The card's twin against the processor | height within 0.001 mm in the author's case, at most 0.4 mm in the tester's 18 – **on a software card only, not tried on a real one** |

**The independent tester** (a helper that did not write it, two rounds) broke it in 13 ways after all 35 of the author's tests
had passed; the worst: a part coming in over the edge where the river comes in made a wave of 11 m. In the second round it found
four more in the repairs (a small wet pocket at the stern made a whole ship vanish from the water). All are put right and are
tests now, but two that are named below. 68 tests (`tests/test_moving_water*.py`), ~16 s.

**What does not fit** (all in WATER-API 7): a wall thinner than two cells lets water seep through (10 cm thick at 10 cm cells: 88 %)
· water under a thing pressed down onto the bed stays partly inside it · swirls behind a pile standing exactly between cells in
dead even flow hardly start · in a waterfall, a sharp corner or where two rivers meet the water is led back to the app's: a part makes a smaller wake there · not tried on a real card.

**For 0862b:** its brief can be written now; take the numbers and calls from WATER-API 1 – 4. A new reading of a big hull's shape
costs ~0.1 s, once per lean (a 6 m hull that pitches and rolls: 39 ms a picture on average): work a film out in small bites (`Film.work`).

**Runs:** one `[full run]` (51316094842), no lane runs; its only red piece, twice, was the test tour's 10-minute limit on
GitHub's slowest processor (AMD EPYC 7763; the hub's build alone 539 s – known from other tasks, nothing of the app uses this code
yet); that job run again: green on the third go · **Model · effort:** Opus · High – right (new solver, and the tester's faults needed real thought).

---

# 0862b – The tick "Moves the water" (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running (23 Dec 2026) · **Branch:** `claude/jolly-ride-zmcm7u`
**Area:** new `blender/moving_water.py`, `ops_moving_water.py`, `ui_moving_water.py`; `props.py` (adds), `fields.json`; small hooks in `handlers.py`, `maker_water.py` (the river's own mesh with its hole: `without`), `places.py`; tests, tour, PC check, guide. **Not:** foam, ripples and spray beyond a plain white (0862c), hulls in harbours (0862e), 0861b's files

`tasks/0862/WATER-API.md` sections 1 – 4 give every call; study 0796 section 7 the clicks.
1. **Pick the part, tick "Moves the water".** The app names the water it found ("River 1"). A part that stands in water without the tick says so in grey, on a row that is always there. More: Fineness, Downstream, Foam.
2. **The patch is laid by itself** round the whole movement, about three widths free, more downstream. Too big for one patch: it says what it leaves out. A part beside the water, or under a waterfall: refused in the core's own words.
3. **Live while dragging;** in a film worked out in a timer in small bites with its progress, then played and jumped freely. A changed movement: only what comes after it.
4. **The list from the study that is yours:** undo, renamed parts, hidden and faded parts, parts with modifiers, a move without a key, a river edited later (`set_water`).
5. **Graphics card or processor** by itself (`patch_class`), coarser on the processor; the panel says which. A fault on the card goes on with the processor. **Not tried on a real card yet:** a PC-check line does it on the owner's PC and says the numbers of both.
6. Nothing of the water is saved, only the choices. The queue works it out again with the same picture.
7. A film's memory stays under its limit; two patches in one river; a patch where 0861b's ground lies (order: parts, ground, water).
8. Say what does not fit (WATER-API 7) in the guide, and that it is no calculation.
9. Beside it: `tests/test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` fails on web machines on `main` too (0863a's report). Find out why, as it guards the file you hook into.

**An independent tester** (a subagent that did not write it) breaks it in the real app.
**Done when:** a pile, a rock and a wheel in the test river as a tour set · 0.0 mm at the edge in the built film · numbers alone and beside the stress model · a short clip for the owner's OK before queueing ("WAITING FOR YOU:").

## Design 0862b (23 Dec 2026)

`tasks/0862/APP-API.md` is the design as built. In short: the choices are object pointers + three settings; `core/moving_water_plan.py`
lays one window round a part's whole way (three widths free, more downstream, cut to where the water is, coarser and then shorter when
too big, in words); one `Film` a window, worked out by a timer (shown picture first), played by the frame handler; by hand while a part is
moved without a key; the drawn mesh lies over a hole that `maker_water` cuts each time it writes the river. Undo: only the tick's button
makes objects in an undo step.

## Report 0862b (24 Dec 2026)

**Done.** 5 Scene & Render > **Moving water** with the tick **Moves the water**: live while a part is dragged; in a film worked out once
by a timer, then played and jumped freely; the render queue, Render image, Quick look and the instructions show the same water.
Hand-over note for 0862c – f and 0861: **`tasks/0862/APP-API.md`**. Tour set and stop `moving_water` (pile, rock, wheel), PC-check line
`scene.moving_water`, guide section, search words, 2 questions, a picture mode `moving_water_panel`.

**Measured (web machine, 4 cores, no graphics card; 23,000 cells of 10 cm)**

| What | Alone | Beside 11,500 objects |
| --- | --- | --- |
| Water of one picture | 44 ms | 44 – 65 ms |
| A finished picture shown (the same frame change without the water) | 13 ms (0.1) | 37 – 47 ms (17 – 24) |
| Reading the movement | 0.2 ms a frame | 19 ms a frame |
| Looking whether anything was edited (after an edit, at most a tenth of the time) | – | 16 ms; 85 ms with 300 parts ticked |

- Edge against the river in the built film: **at most 0.009 mm** (the tester: 0.011 mm at the worst place).
- About 70 pictures take 96 MB; the limit is 400 MB, then the oldest go.
- Beside a big model a finished picture first took 95 ms: writing a mesh *attribute* makes Blender go over all objects. The numbers now
  travel on a UV layer (CLAUDE.md 8).
- The graphics card's twin gives the processor's water to 0.0 mm **on a software card only; not tried on a real one**. The PC check's
  line does that on the owner's PC and gives both times.

**Item 9** – `test_real_undo_redo_and_open_in_a_real_blender`: the app was right, the test counted refreshes as they were before a later
task. The test is put right.

**Five full runs.** The third and fourth were red for reasons outside the water: `test_workshop_gen.py::test_quick` (0860a) scaled its limit the
wrong way round, so a slow runner made it stricter (now the time is scaled; the limit stays 0.2 s), and
`ui_test_lifting_make.py` left its own folders in the settings for `ui_test_locations.py`, which my new test had packed into the same
job (it now puts them back). The second was red for a stored list (the PC check's) not written again after the tour stop moved; `main` was
merged in before the third (a conflict in `props.py`). The first was red for four reasons: Blender crashed in the new PC-check line on GitHub's Windows, which has no graphics
card (starting the graphics without a window does that; the render queue on such a PC would have crashed too: now guarded, with a
test), the tour stop's title and place, and a list changed while it was read.

**Later full runs**, for the foam (new code after the owner's answers), on top of `main` of 24 Dec (0.2.662): the sixth was stopped by
the push of the foam he then picked from, the seventh is that foam's (run 51627256154). **The owner's OK to the clip: 24 Dec** ("Release the water"). **Sent back by the train** (24 Dec 20:56, `tools/guide_screens.py`): `main` merged in
(0.2.668), the settings moved out of `props.py` into `moving_water_settings.py` (0880b's rule; saved projects read the same), this task's
lines in the files other waiting tasks add to moved away from theirs, so that they do not stop each other; an eighth full run.

**The foam (owner, 24 Dec, on the first clip: "Improve the foam first").** Item 1 of 0862c's brief is done here: no plain white any
more but froth: walls round holes of three sizes, made of small bubbles, dense where the water breaks and torn where there is less,
with lighter water under it. The owner picked it from a sheet of four (B, "torn froth"; its numbers: `moving_water_look.FROTH`). Two patterns in turn are carried by the water's own drift (`c1`, `c2`, `mix`: three UV layers more), so the foam never
slides over the water. Tests: `tests/test_moving_water_foam.py` (drawn from above: none = the river, lace, dense, goes with the water,
no pulsing). Cycles in a close view (640 x 360, 4 cores): 3.7 – 4.0 s a picture, 3.3 – 3.5 s with the plain white; EEVEE shows the same.

**The independent tester** (a helper that did not write it, 43 minutes) found 14 faults after the author's 27 tests and 21 real-app checks had
passed: no crash of Blender, no wrong edge. Most were one kind: an edit the app did not notice (the film's range, a turn beside the
keys, a constraint, a modifier, a part resized or deleted) while the panel said "Ready". The app now compares what the water was made
from after every edit. All 14 are put right and stay as a real-app test of 19 cases (`tools/ui_test_moving_water_faults.py`).

**Not tried:** a real graphics card and Windows; a part on a mechanism or a crane hook; the job through the render queue's own program
(tried: another Blender that opens the saved file, the same water bit for bit).

**Model:** Opus · High, right for this one (undo, live updates, speed beside big models).

**Left open**
- After a change at the film's start the water first flows in for 3 s of film: some 3 – 6 s "Working: 0 of …" on the processor, the old
  picture stays meanwhile.
- A part that changes its shape in the film moves the water with its largest shape (said in the panel and the guide).
- Of the look 0862c has left: ripples, stirred-up mud, better spray, the wet band, foam at a waterfall's edge.

---

# 0862c – The look: foam, ripples, spray (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **starts from 0862b's finished branch**: if `main` does not have 0862b yet, merge `claude/jolly-ride-zmcm7u` into yours first; queue only when 0862b is on `main` (the owner said OK to its clip, 24 Dec). Its session merges `main` into it right now: `git fetch` it again before you merge it, and once more before your `[full run]`. · **Branch:** the session's
**Area:** `blender/moving_water_look.py`, `moving_water.LAYERS` (more rows), tests, one row in `ui_moving_water.py`, tour, PC check, guide. **Not:** `core/moving_water.py` beyond a fault found, the river's own material (0850a), the sea (0874)

`tasks/0862/APP-API.md` section 3 names the layers and the call that makes Blender slow. Today foam is a plain white and the water between is the river's.

1. *(Built in 0862b at the owner's wish, 24 Dec: see its report; left here: foam at a waterfall's edge.)* **Foam as in a river:** a dense white edge where water breaks at a pile or wheel, tearing into lace, then lanes that drift off with the current and die out in seconds. It moves with the water, never slides over it, never ends at the patch's border.
2. **Ripples** ride on the moving water: stretched where it runs fast, crossing behind a thing, gone in its lee.
3. **Stirred-up water:** brown over sand and mud when a wheel or leg stirs the bed, clearing downstream.
4. **Spray:** drops of many sizes with a short life, denser at a wheel than at a pile; motion blur right; no string of equal balls.
5. **A wet band** on the thing itself up to where the water was, drying slowly.
6. At the patch's border and beside a fall (0850a's third round) the same colour, shine and foam on both sides.
7. At most 4 ms a picture more beside a big model; render time before and after, Cycles and EEVEE.

**Done when:** pile, rock and wheel from 2 m, 8 m and above, before and after, and a clip of 6 s **for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.

## Report 0862c (25 Dec 2026)

**Done; the owner's OK on round 2: 29 Dec 2026.** Before and after: `tasks/0862/look_before_after.jpg` (left 0862b, right now).

- **Edge and foam:** white where water piles up at a part; foam and mud thin out over 2 m before the window's border.
- **Ripples** on the moving water: drawn out where it is fast, crossing behind a part, the river's own waves lie down in its lee.
- **Stirred-up soil:** by the metres a part goes through the bed; most in mud, little in gravel, none on rock or paving.
- **Spray:** each drop of the solver is one lump and 16 finer drops; they carry their speed, so motion blur draws streaks (before, it
  drew lines between unrelated drops).
- **Wet band** on every part, dries from the top (2.5 cm a second); a jump shows exactly what playing shows. One new setting for mud and
  wet band: **More > Mud and wet parts** (on).
- **A fault of 0862a found and put right:** the river ran straight through an open pipe pile. One that leans still lets it through.

**Measured (web machine, 4 cores, no graphics card)**

| What | 0862b | Now |
| --- | --- | --- |
| Drawing a finished picture beside 11,500 objects | 9.6 ms | 11.5 ms (**+1.9**, limit 4) |
| Drawing it alone | 11.5 ms | 10.8 ms |
| Cycles, 480 x 270, 24 samples: rock · pile · wheel from 2 m | 5.2 · 5.4 · 5.8 s | 7.6 · 8.3 · 7.5 s |
| The same, all three from 8 m | 3.9 s | 5.5 s |
| EEVEE on a software card, 640 x 360, rock from 2 m | 8.1 s | 8.0 s |

So a close view of moving water takes 30 – 55 % longer in Cycles: ripples (about 2 s of it) and spray.

**Not tried:** a real graphics card, Windows.
**Beside a waterfall (item 6):** not seen together, 0850a is not on `main`; who lands second carries its numbers over (`tasks/0862/APP-API.md`).
**In EEVEE** the ripples stand out harder than in Cycles, and the wet band is grainy at few samples (seen at 8).
**No soil is stirred while a part is dragged by hand**, only in a film.
**Independent check:** the second AI's review after the merge. **Model:** Opus · Medium.

### Round 2 (26 Dec 2026; owner's answer in `tasks/answers/2026-12-26.md`)

**1. Shapes.** What the water sees against the real part, 10 cm cells, largest distance of the outlines at half depth
(`tasks/0862/shapes_round2.jpg`, from above and from the side):

| Part | Before | Now, still | Now, moving 1 m/s |
| --- | --- | --- | --- |
| Pile 0.7 m | 14 mm | 20 mm (3 %) | 28 mm (4 %) |
| Open pipe 0.6 m | 36 mm | 40 mm (7 %) | 45 mm (8 %) |
| Rock 1.2 m | **125 mm** | 40 mm (4 %) | 45 mm (4 %) |
| Wheel 1.1 m | **320 mm**: two posts, the river ran through its dish | 100 mm (10 %), at its corners | 100 mm (10 %) |
| Pile with a cap that dips 15 cm | 10 mm | 20 mm (4 %) | 20 mm (4 %) |

"Before" was measured with a finer sampling (pile, pipe and overhang were not changed). The mended faults: a wheel is read as the closed
disc it sweeps; a flank that hangs over the bed is no longer softened away; a wave at one end of a rock no longer takes the wall away at
its other end. Yes, the app can show it: **More > Show what the water sees** (off by default; tried in the real app under Linux).

**2. Picture by picture** (three cameras). Found and mended: white curl standing off the stone with a brown ring between; foam as large
as the wheel; brush strokes and fingerprint rings in the foam (the pattern was wound up too long); foam made on the drowned flank of a
part; ripples and foam that stopped at the window's end down the river (now fade over 4 m). Foam is weaker everywhere (rate 5.0 to 2.0; two tests' limits lowered with it).
Not mended: the pale green flecks are the river's own look, also with moving water off.

**2b. An independent agent that did not write it** looked at the stills of three cameras up to picture 112 (its list, and what came of it):

| Seen | Answer |
| --- | --- |
| A pit round the rolling wheel, far too deep | **True, a fault of the flow**: 0.68 m of 0.8 m, where the speed allows about 0.3. Water now wells up into such hollows from beside (none made or lost): **0.44 m** at the wheel, behind a rock 0.49 -> 0.30 m, behind a still wheel 0.36 -> 0.29 m. The pile was right and stayed |
| A muddy mound behind the wheel | Measured: 5 - 12 cm high. An eddy; its swirling foam makes it look taller. Not changed |
| Flashing white blobs, haze | Sun glitter smeared at 640 x 360 with 6 samples; fine sparkle at 1280 x 720. A faint haze before the rock is left in some pictures |
| Pale green dashes | The river's own look, not this task's |
| A flat wet patch on top of the rock | **True**: the wet line reached to the rock's middle. It now falls off inwards |
| Thin blue posts beside the wheel in the overlay | **True**: cells the wheel just rolls into. Gone. Also mended: the red walls ended at height 0 instead of at the water |
| Grey sheet at the far bank, mud too even, bow wave at the rock hardly flickers, smooth beside rippled water at the start | Its "maybe" list; not changed |

**3. Against real water.** No footage with a known speed could be watched from this machine, and the measured papers could not be
opened; so this compares with the known rules, not with a film.

| | Rule | Ours, 1.97 m/s, 0.8 m deep |
| --- | --- | --- |
| Bow wave at the pile | v2/2g = 0.20 m (Bernoulli, the upper limit named by Chaplin & Teigen 2003) | 0.21 m (0.19 - 0.24) |
| Bow wave at the rock | the same, 0.20 m | 0.22 m (0.16 - 0.27) |
| Eddies behind the pile (0.61 m) | Strouhal 0.2: 0.65 a second | 0.53 - 0.59 a second (about 13 % slow) |
| Wake behind the pile | no measured length found | half the speed back 4.7 m behind it, two thirds after 6.7 m |

**5. Clip** of 10 s, 1280 x 720, with and without the overlay beside each other (sent in the chat, not in the repository). Seen in it and left:
the thin sheet the wheel throws on the far bank still lies there 5 s later with a sharp edge; now and then a bright spot on the tyre.
The independent look was at the test pictures before the last mending, not at this clip.

**What the filling of hollows costs:** about 1 ms a picture worked out (22.3 -> 23.3 ms, 230 x 100 cells).

### The merge with `main` (29 Dec 2026, after the owner's OK on round 2)

- **Kept both:** the sea is one of the waters, a track is one hull (0874), and the river keeps its foam, mud and wet band.
- **One wet look per part, by the water it stands in:** the sea's ("FR wet") for what stands in the sea, the band for what stands in a
  river, pond or lake; no band on a track (it is one hull in the water). Test: a pile in a river and a machine that drives into the sea in one
  scene. A part that comes out of the sea and goes into a river shows no band there until the sea's film has dried.
- **Two faults of the merge found and mended:** the river's mud was gone (0874 lays the live ground under every water, and that knows no mud);
  in the sea the fade at the window's edge would have hung on the picture shown first.
- **0850a** is not on `main`: its cut and this one in `maker_water.py` are its to join.
- The guide's `moving_water_view.jpg` is new; the tour set and its check needed no change.
- **Run of 26 Dec (51990369764):** one failure was this task's (`test_colour_inventory`: the new drawing "Show what the water sees" was not in
  the colour list; added). The others were not: `test_library_keep`, `test_map_to_pieces` (by the clock), a piece stopped at 15 minutes.
- **For the lead:** `test_module_props::test_undo_and_redo` fails on a web machine whose bare Blender has no `manifold3d`
  (`core/vehicles/kit.py` takes it in at the start); not this task's.
- **Runs:** one `[full run]` after the merge (52593185508): green at the first try, 60 minutes.
- **Model:** Opus · Medium. Right for the look; the flow faults of round 2 (hollows, shapes) were nearer to High.

**State:** done; full run green, queued for the merge train.

In words, from river guides for canoeists: a smooth cushion before a rock, white seams from its shoulders, broken water behind. So is ours.

---

# 0862e – Hulls in rivers and harbours, lakes and the sea (brief 29 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running (30 Dec 2026) · **Branch:** `claude/admiring-clarke-1xxwan`
**Area:** `blender/moving_water.py`, `core/moving_water_things.py`, `core/moving_water_plan.py`, new `blender/moving_water_hulls.py`; `core/wading.py` only `SeaPatch` for a hull; tests, tour, PC check, guide. **Not:** `blender/wake*.py`, `vessel_work.py` and the sea's own foam (0838c, d, 0839d, 0864a wait there), wheels and wet tyres (0862d), falls (0850)

**What the owner gets:** a ship, barge or boat that lies or sails in a river, canal, harbour or lake moves the water round her: a small bow wave, water that runs faster along her side, a wake that comes back from the quay.

Read first: `tasks/0862/APP-API.md`, `WATER-API.md` (3, 5, 7), `tasks/0874/WADING-API.md`, `tasks/0839/SCENE-API.md`.

1. **A vessel can be ticked.** "Moves the water" on any part of a vessel (`vessel_sail.ship_of`) takes the whole hull as one body, never her deck cargo or cranes; the panel names her. Her outline at the water line and her draught come from her shape, also while she rolls and pitches. Bow and stern thrusters and propellers that throw water: only the push on the water, and only where 0838's churn does not draw it already; say which of the two is seen.
2. **Her way** is the built film's (`VS.trip`), as for every other part: a line sailed, a turn on the spot, ahead then astern through her own wake, moored. Before Build: moved by hand, live.
3. **The window goes along.** A river trip of 500 m does not fit one patch at 10 cm. Decide by measuring: a window that travels with her, or several one after the other; the water it leaves behind dies out without a seam. Cells by the size of the hull (a 100 m ship needs no 10 cm); at most 60 ms a picture on the web machine, memory under 0862b's limit.
4. **Walls:** quay, lock, dolphins, another hull beside her. Water does not run through a quay thinner than two cells (`WATER-API.md` 7: today a thin wall lets it seep): a wall that belongs to the app's own quay or terrain counts as closed ground. Waves come back from it. Between hull and quay (1 m of water) it stays calm and falls right as she moves off.
5. **Lakes and ponds:** no current, own waves (0646) drawn on top; the water comes to rest and stays at rest. **The harbour in the app's sea:** `SeaPatch` for a hull that lies or goes slowly. **On the open sea nothing changes:** there a vessel keeps 0838's wake, and the panel says so in grey in place of the tick. The border between the two is one rule in one place (depth against draught, speed, a wall near), written in the note.
6. **No double foam:** a hull with moving water gets no ring of hull foam from the sea (`surroundings`, as `wading.names` does it), and keeps it without.
7. Shallow: under a keel with little room the water sinks and runs faster; the known sinking of the ship herself (squat) is not shown, and the guide says so. It is a picture, no calculation.

**Measured and in the report:** bow wave of a hull at 1, 2 and 3 m/s against v²/2g as the upper limit · wave angle in deep and shallow water against the study's table · water lost or made in a closed harbour basin over 60 s · 0.0 mm at the edge, also while the window travels · a picture alone and beside 11,500 parts · Build twice and a jump give the same.
**An independent tester** who did not write it: a hull as wide as the canal, one that runs aground, two that pass, a 400 m ship, a rowing boat, a hull without a deck, undo, a line changed after Build.
**Done when:** test vessel and harbour made from plain shapes (a box hull and a plain barge: no vessel equipment, `CLAUDE.md` 6) as a tour stop and PC-check line · a clip of 12 s: a barge comes up a river, turns before the quay and moors, from above and from the quay, **for the owner's OK** (private clips repository, the four lines of `tasks/OWNER-PAGES.md`) · then `[full run]`, report, queued · `tasks/0862/APP-API.md` gets a section "Hulls".

## Design 0862e (30 Dec 2026)

Measured first (4-core web machine, one core used; box hull 90 × 11.4 m, 2.5 m deep in 4 m of water, window 250 × 70 m): a picture
costs 14 ms at 1 m cells, 23 ms at 0.75 m, 42 ms at 0.5 m (reading the hull 0.1 s, once). Drawing: the points of a sheet cost
0.14 ms per 1,000 whatever changed, the UV layers next to nothing.

- **One window that goes along, over one sheet for the whole way.** The water, the ground and the push that holds the river are laid once
  for the whole trip (`rect`, one hole in the river, one mesh: no seam can come). Worked out is a window of a fixed size in it that the
  hull pushes along (`core/moving_water_hulls.going`): it moves only when she would come nearer than a margin to its side, so astern she goes
  back through her own wake. Several windows in a row would each start from still water (a jump in the wake) and cut the river again
  at every change. The window's place is part of a kept state: a jump gives what playing gives.
- **Cells by the hull** (`hull_cell`): about a 20th of her beam, 0.1 … 1 m, coarser until the window and the sheet fit the budget.
- **The hull = one body** (`core.Hull`): per upright column her lowest skin; all above it up to her rail counts as hull. So an
  open barge stays dry, plates and frames inside cost nothing, and rolling and pitching need no new reading.
- **Which parts** (`blender/moving_water_hulls.py`): the vessel's fixed parts (`VS._members`, `_fixed`) that reach down to the water. A
  vessel = one of the vessels' list, a boat of the app, what drives level; the tick chooses "One hull" for what floats clear of the ground
  (never a machine on tracks), and a tick on her cargo goes to her hull. Everything else by the choice "Counts as".
- **Her propellers** = a push on the water, in rivers and lakes, for the vessel "Vessel at work" is about; in the sea 0838's churn is seen.
- **Open sea or harbour** = `core.moving_water_hulls.harbour(…)`, the only place.
- Two hulls whose ways meet: one still window round both, coarser cells.

## Report 0862e (30 Dec 2026)

**What is there.** All seven points of the brief. The border between moving water and the sea's own wake, and what was learned:
`tasks/layout/0862e.md`; for other tasks: `tasks/0862/APP-API.md` 8. A tour stop "A ship moves the river", a PC-check line, a guide part.

**Measured** (4-core web machine, processor, bench of still water unless named):

| What | Got | Against |
| --- | --- | --- |
| Bow wave, barge 24 x 6 m, 1.1 m deep in 4 m, at 1 / 2 / 3 m/s | 0.03 / 0.08 / 0.12 m at most | v2/2g: 0.05 / 0.20 / 0.46 m |
| The same, hull 2.5 m deep in 4 m | 0.12 / 0.30 / 0.57 m at most (mean 0.05 / 0.24 / 0.50) | **over the limit at single cells**, by a third at 2 and 3 m/s, more at 1 |
| Wave angle, shallow (Froude 1.75) / deep | 33.8° / 15.6° | book 34.9° / 19.5°, prototype 37.9° / 22.4° |
| Water lost or made in a closed basin, 60 s | 0.03 millionths | 0 |
| At the window's edge, app / core, also while it travels | 0.007 mm / 0.003 mm | 0.0 mm |
| Build twice; a jump against playing | the same to the last bit | the same |
| A picture alone (test film) | ~55 ms: water 33, drawing 22; the whole step 66–68 ms | 60 ms |
| Beside 11,500 parts | 92 ms the whole step (water 31, drawing 23); a kept picture 47 ms | – |
| Memory | under 400 MB | 400 MB |

**The deep waves run at a narrower angle than the book's** (15.6° for 19.5°): the hull's cells are coarse for the short waves at the edge.

**The independent tester** (a subagent that did not write it) found nine faults, all mended, each with a test
(`tests/test_moving_water_hulls_tester.py`): a pit of 1.3 – 3.6 m that ran behind a fast hull in shallow water (now less than half her draught) ·
half a hull with Mirror and auto smooth · a rudder with keys: 4.5 s a picture · hulls without a bottom flooded · a scaled box read four
times too broad · a crane on deck made her 24 m broad · coarse cells stayed after a second hull went · capsizing read all anew ·
lamp glows counted as hull. What it tried that held: a hull as wide as the canal, aground, two that pass, moored side by side, 400 m,
a 4 m boat, no deck, loose plates, undo and redo in the real Blender, a line changed after Build, save and open again.

**Found by the author's own runs:** the film was read again at every picture (11,500 parts: 20 s each); a tracked machine in the sea counted as a ship.

**Left open**
- A film of one single picture shows no bow wave: there is no way to read her speed from.
- A hull hidden and shown again in the film pushes the water away at once: a wave of up to 0.65 m runs off.
- A wall of the terrain narrower than its own grid is no wall for the water (the guide says how thick it must be).
- Not tried: the graphics card, the model update with a ticked hull, a lock with gates.
- In the app's own sea a thin side of an open hold may still let a strip of water through (the river's sheet: mended after the clip).
- **Reading 1011c, finding 5** (a driven ship on the open sea loses her wake as soon as a terrain lies under it: `wading.names` leaves every drive
  out) comes from 0843b, stands under no task in the lead's answers, and is not mended here: for the lead.

**The clip** (private clips repository, `0862e/clip.mp4`): the owner's OK on 30 Dec 2026.

**After his OK, with `main`** (0862c, 0850a, 0843b, 0925): the three decisions for the merge as in `tasks/1011/c/REVIEW-2nd.md`, and its four points for
this task, each with a test that failed on the old code: the propellers' rows have two more numbers (preparing a river stopped with an error) – and
`JET_SPEED` was gone from `main` too, which the reading had not reached · a copy keeps "Counts as" · a hull that sails to a waterfall says that the water
there is its own · the shore is put on once with a ship in its water (it went round in a circle). Also: a driven ship's propellers push where she
lies, not only along x.

**Found in reading 1026p, real, mended before landing:** in the app's sea the water in a hull's hold was cut at a height in the world, while the
sea's picture counts from the sea as it is drawn. A sea at +5 m: the water stood in the hold; at -5 m: cut 4.6 - 5.3 m too deep; at 0 m: off by the
wave's height. Now the same at -5, 0 and +5 m with a wave of Hs 0.6 m: 1.11 m or more under the still level, the test barge's hold floor lies at 0.85
(`tests/test_moving_water_hulls.py::test_the_sea_is_under_her_hold_whatever_its_level`, red on the old code at all three). A river was never touched by it.

**Runs:** four. The first red (a guide picture was missing, a tour title one letter too long), the second red (one stored array written the wrong way),
the third green before the clip; after the merge with `main` the one `[full run]` (its first try, 52821239366, never got a machine
and was replaced when the sea's level was mended). **Its result, 52826910566 on 1aa7a35e9: everything green, Windows and the
real app too, but suite 45, stopped at its 19 minutes three times.** All its 1,286 tests passed each time; it holds 45 - 47 minutes of computing
(train frames, a crane, halls: all from `main`, none of this task) and was planned at 9. Task 1022 mends that. **Not queued yet:** the queue asks for a green run.
To queue once suite 45 is through: `gh api -X POST repos/Fresing-nl/CAD-render-animation/actions/runs/52826910566/rerun-failed-jobs`, green, then
`python3 tools/merge_train.py --queue --task 0862e`; or, when 1022 is on `main` first: merge `main`, one `[full run]`, queue.
**Model and effort:** Opus · High – right: the window that goes along, the tester's nine faults and the pit behind a fast hull needed it.

# 0862d – Wheels and tracks in water, wet tyres (brief 29 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – starts when 0862e is on `main` (same file `blender/moving_water.py`) · **Branch:** the session's
**Area:** `blender/moving_water.py` (`_wheels`, `_turning`, `_tracks_whole`), `core/moving_water_things.py`, `core/moving_water_look.py` (`Skin`, `Wet`), `blender/wading_machine.py` and `core/wading.wet_paths` for rivers and ponds; tests, tour, PC check, guide. **Not:** hulls (0862e), the live ground's own files beyond `BEDS`, falls

**What the owner gets:** a car, truck or machine on tracks that drives through a ford, a puddle or a river: a fan of spray at 10 cm, a bow wave as high as the hub at 30 cm, a wall of water pushed ahead at 60 cm; wet tyres and wet tracks on the road behind her.

What is there: a wheel is a closed disc for the water (0862c, round 2), its wet band turns with it, a track set is one hull (0874), parts get wet and dry in the sea (0874, 0934).

1. **A vehicle with one tick.** Ticking any part of a vehicle takes all its wheels (`vehicle_rig`, trailers too) or both tracks; the body only where it touches the water. The panel says "Truck, 6 wheels".
2. **Spray off the tyre:** leaves where the tread leaves the water, forward and to the side at low speed, a fan at high speed, more at 10 cm than at 60 cm (there it is pushed, not thrown); drops from the tread for some metres after the water. Steered wheels throw where they point. Tracks: water carried up by the links and falling off at the top wheel.
3. **Wet as in the sea, in rivers and ponds too:** 0874's way (`fr_wet_*`, "FR wet") for driving machines, so one look for both; 0862c's band stays for things that stand still. The mark belongs to the part and turns with the wheel.
4. **Wet tracks on the ground:** prints of the tyre's or track's width, dark, fading as the tread dries (by the metres rolled), drying in a minute or so. On the terrain, a road and a plain floor. On the live ground dry sand becomes wet sand there (0861's kinds); a rut fills by itself (`BEDS`).
5. **How deep it may go:** nothing is worked out, but the line "In the water: 0.45 m, hub at 0.52 m" stands in the panel, as "In the sea" does.
6. At most 6 ms a picture more for a truck with six wheels; the prints cost nothing while nobody drives.

**Measured:** bow wave of one wheel at 10, 30, 60 cm and 1.5, 3, 6 m/s against the study's numbers (`tasks/0796-…`, section 4) · a jump gives what playing gives, prints and drops too · beside 11,500 parts.
**Done when:** a tour stop on the library's own van and a plain box on two tracks · PC-check line · a clip of 10 s, van through a ford at 30 cm, then the tracks through 60 cm, wheel height and from above, **for the owner's OK** (private clips repository, the four lines of `tasks/OWNER-PAGES.md`) · then `[full run]`, report, queued.

