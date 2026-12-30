# 0920 – The deep, narrow slot in the app

**Started by:** lead, 26 Dec 2026 · **Group:** "Tracked machine that digs and lays cable" (0868 – 0874, 0879) · **Before everything else; ready by 1 January 2027**
**Who:** worker · **Model:** Opus · effort High (new drawn geometry) · **Status:** done (29 Dec 2026): the owner's OK on the clip, queued by the lead · **Branch:** `claude/sweet-wright-eyxpwf`
**Starts from:** `main`, then merge `claude/dazzling-maxwell-xbndru` (0874, his OK) and `claude/task-0861c-cad-render-oxwfc4` (0861c), unless they are on `main` by then; queues when both are
**Area:** `blender/soil.py`, `soil_draw.py`, `ops_soil.py`, `ui_soil.py`, `soil_example.py`, `tour_sets/soil.py`; `core/soil.py` only for a fault; tests, PC check, guide. **Not:** `ground_cut.py` (0869b, in round 2), `paths_ground.py` (0870d), the looks (0861c), the tracks (0922)

## Why

0869a made the solver for a slot 0.3 – 3 m wide and up to 10 m deep with walls that stand (`core/soil.Slot`). **Nothing in the app calls it:** `blender/soil.py` makes every `C.Tool` without `slot`. So a digging chain that goes deep in sand still leaves a crater with sliding sides, many times wider than the machine. Named as open by 0869b; no task had it.

**Read:** `tasks/0861/SOIL-API.md` ("A deep, narrow slot"), `tasks/0861/APP-API.md`, `tasks/0861/LOOK-API.md` (`fr_slot`), `tasks/0861/CHAIN-HULLS.md`.

## What he gets

1. **4 Motion > Live ground, for the picked part: "Digs a narrow slot".** Under it, always as high: width (★ the part's own) · stays open behind it for … m · falls shut within … m · how much falls shut (★ as the soil does) · soil that comes up in % · heaps: both sides, left, right, taken away. The defaults alone give a good film. "Presses" and "Takes away" do not count for such a part and are grey.
2. **It says so when it is needed:** a part that goes deeper than about twice its width without the tick gets one line, "Digs deep and narrow: tick Digs a narrow slot". Nothing is switched by itself.
3. **A made digging chain (0868b) with one tick,** also while the boom tilts or slides out, and a CAD chain or a plain block.
4. **A cable guide or box behind it:** its length goes into "stays open". Ticked as an ordinary digging part inside the slot it is refused with the reason.
5. **Drawn right:** straight, upright walls from every side, also in a bend and at the slot's end (`Field.walls`), no steps, no gap at a tile's edge, no flicker; `fr_slot` written, so 0861c's scratched walls show. Heights stay exact to 5 mm over a range of 12 m.
6. **While dragging** and in the film, Ctrl+Z, save and open, the queue, the server: as Live ground does today.

## Together with the rest (this is the point of the task)

One film with an invented machine, from the dry beach through the water line: tool down to 4 m, on to **10 m**, back to 2 m, tool up; 60 m of way with one bend; three cables. Check with numbers, at 1, 4, 8 and 10 m:
- the cables (0870b) lie on the slot's bottom within 3 cm and are covered when it shuts;
- the slot under water (0874): the sea stands in it, no hole in the sea;
- the look into the ground (0869b, its branch `claude/focused-allen-ljg4j6`): the cut shows slot, mixed soil, chain and cable whole, and the depth line says the true depth;
- the tracks beside the slot neither float nor sink more than today.
What another branch must mend: a line in its report's section, and tell the lead.

**Note early on `main`** (`[skip ci]`): `tasks/0920/SLOT-APP.md`, one page: which setting, what 0879b and the private practice film call.

**Measure** (web machine): a picture in the film at 10 m deep, alone and beside 11,500 parts; Build of 60 s of film; memory. Aim: at most 10 ms a picture more than today's Live ground.
**An independent tester** (a subagent that did not write it): two slots that cross, driving backwards, a stop with the tool down, a tool pulled up on the spot, a machine that leans, a slot 0.3 m wide, a 3 m one, tick on and off after Build, undo in between.
**Not:** forces, stability, how deep a real machine can dig. Panel and guide say "It looks right, it is no calculation".

**Done when:** the film above · a clip of 10 s **for the owner's OK ("WAITING FOR YOU:")**, from above and with the ground cut open · tour stop, PC-check line, guide · one green `[full run]`, `changes/0920.md`, report, queued.

## Design (26 Dec 2026)

Merged first: 0874 and 0861c. No new solver: `core/soil.Slot` gets its button.

- **Choices** on the part's row (`FRSoilPart`, table in `tasks/0920/SLOT-APP.md`). `soil._slot(row, across)` makes the `C.Slot`; it is one more
  part of `Shape.key`, so a tick after Build, Ctrl+Z and the queue go today's way.
- **Sideways**: from the film's places at every Build (`C.across`). By hand: a made chain's own axis, else square to the slide joint that
  carries the part, else the part's thin side.
- **A made chain** = `chain_make.hull_of`, not its thousand teeth. **A boom that slides out** changes the body, and a core tool is rigid: the
  hull at the shortest boom stands there two or more times, the copies moved along the boom by a share of its length now
  (`Shape.slide`). Together they are the long hull; none of them ever goes away, so the slot never thinks its part left.
- **The guide in the slot**: `soil.in_slot` looks from the slot part's side: within its width, down into its depth. Refused at the tick, and
  at Build when the slot was ticked after it.
- **Hand-dug ground** kept over a change of the parts: the slots' owner numbers are translated; a slot whose part is no longer one is
  finished first (what waits in it falls in).
- **Drawing**: a tile's picture gets a third block of rows: dx, dy (`Field.walls`), and which cells stand open. In the node tree only
  tiles with a slot take the second way: points moved onto the wall, wall faces split along their short diagonal (no steps in a bend), flat
  normals there, `fr_slot` = 1. The slopes beside a wall are taken from its own side, so its edge is sharp.
- **The line "Digs deep and narrow …"**: at the bottom with the other lines, from the film's places or where the part stands.
- **Example** `blender/slot_example.py` on `tools/make_test_slot_box.py`: a plain box on two long tracks, a boom with a made chain, a cable
  shoe, one cable. The film of the brief, the tour, the PC check and the guide all use it.

---

## Report (filled in by the chat that did the task)

### Fourth lot (29 Dec 2026, "Third part, from the lead": `main` with 0934's clouds)

1. **`main` (0.2.713) is merged in.** `core/soil_air.py` and `blender/soil_air.py` are 0934's (`cell_of`, `_storeys`, `box(… surface)`). Mine is one thing it lacked: **a puff that
   starts deep in a slot starts at the ground's level**, where 0934's own next picture puts it anyway (`Air.puffs`). In that one picture it lay up to 13 m down, and `cell_of`
   doubled the cells for it, in single pictures. Test: soil moved anywhere in a slot 13 m deep, 30 pictures: one cell size, the block starts within 15 cm; fails without the lines.
2. **Ten pictures beside each other** (the plain example box, 10 m deep, in the sea, camera 9 m away, pictures 690 – 699; made on the web machine): `tasks/img/0920_cloud.jpg`,
   above without, below with the lines. Above, the cloud gets thin in 692 and 695 (the "0 m" shines through).

   | picture | 690 | 691 | 692 | 693 | 694 | 695 | 696 | 697 | 698 | 699 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | size of a cell, without, cm | 14 | 14 | 28 | 14 | 14 | 28 | 14 | 14 | 14 | 14 |
   | with, cm | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 14 | 14 |
   | soil in the drawn cloud, without | 15.6 | 15.6 | 18.2 | 15.6 | 15.6 | 18.2 | 15.5 | 15.6 | 15.6 | 15.5 |
   | with | 15.6 | 15.5 | 15.5 | 15.5 | 15.5 | 15.5 | 15.5 | 15.5 | 15.5 | 15.6 |

3. **0934's cloud is drawn faster, the same cloud.** The full run 52482995997 was red on one thing, `heavy.slot` on Windows: 116 ms with the slot, 71 ms with a furrow, 40 more allowed.
   0934 blurs all cells of a storey with running sums; now only the cells the puffs reach, with one matrix a side (`_blur`, `_boxes` and a part of `_fill`; its storeys, cell sizes and
   the water's surface are untouched). Beyond "only what it lacks", but without it the check fails, and its limit stays. Five clouds drawn both ways: the same to 0.0000008.

   | 4-core web machine | 0934 | now |
   | --- | --- | --- |
   | one cloud of 3,000 puffs, 4 m high | 564 ms | 171 ms |
   | `heavy.slot` at full size: slot / furrow | 63 / 49 ms | 38 / 33 ms |

### Third lot (29 Dec 2026: after 0942a, and the plain example of 0949)

1. **0842c is merged in.** `soil_draw.py`: three bands (the slot) and seven blocks (0842c), `VERSION` 5. Test: a project whose trees carry the older mark (3 and 4), opened, dug
   3 m deep: the wall stands upright; with `VERSION` 4 it fails.
2. (0934's way took the place of this one: fourth lot.) **The cloud under water jumped up in single pictures** (seen in the second clip): over a slot deeper than the cloud's block (4.5 m) the block's place came from its deepest
   puff, a new one every picture, and cut the cloud's top off. It hangs from the cloud's top now, soft downwards. Test: three deeper puffs move nothing.
   **And a third of it stood over the sea like mist** (0861c's own fault, hidden until now): it ends at the water's surface. Test: nothing over the surface; below it as before, a little thinner in the last decimetres.
3. **The example is a plain box on two long tracks** with the boom, made chain, sliding tip and shoe at their old sizes, and **one cable over one arc**: `test_slot_box.step` (173 parts,
   1.0 MB instead of 3.0), `render_deep_slot.jpg`. The old model, its maker, picture and names are gone. Its film gives the same numbers:

   | 60 m film, one cable | over the slot's bottom, 5 / 50 / 95 % |
   | --- | --- |
   | 3.6 – 4.6 m deep | −1.5 / −0.6 / +0.8 cm |
   | 7.5 – 9 m, going down | −2.9 / −0.8 / +1.4 cm |
   | 9.3 – 11 m | −1.5 / +0.3 / +1.2 cm |
   | first steep metres | 11 – 40 cm above it |

   Slot 9.97 m deep, 0.67 – 0.79 m wide, shoe within 1 cm of the bottom, tracks sink 17 mm at most (two long stiff tracks on a beach that bends; four short sets: 2 mm).

   | What the old example checked | Now |
   | --- | --- |
   | three cables of two thicknesses side by side through one shoe, 3 cm over the bottom, covered behind | the same test: `test_slot_film.py` lays two thinner ones beside the example's over bare arcs it makes itself (`more_cables`) |
   | slot 4 m deep, as deep as the chain, width, tick's defaults | the same tests, same limits |
   | the cable in the tour's and the PC check's words | asked per cable (20 places each, as 60 for three) and on more of the slot (its deepest 0.5 m, was 0.35 m) |
   | tracks on the ground beside the slot (four sets on pivots) | the same test on two tracks fast in the frame; sets on pivots: `test_track_ride.py` on `test_tracksets.step`, as before |
   | sea without a hole over the slot, a jump = playing, chain runs the right way, Build's lines | the same tests |

   Mended on the way: `ops_track_ride.test_check` stopped on a machine without pivots.

**For the lead / 0861c's lane:** the cloud's block is 13 m wide and lies at the camera's end of the puffs, not at the tool: after a long way through water a camera behind the
machine sees a pale lump at the old place and none where it digs now. Not in the clip. Fix: let the block follow the newest puffs. Not changed here (other tasks' pictures).

### Second lot (28 – 29 Dec 2026, after the second AI's look at the clip)

1. **The digging chain stood still: it was not driven.** The example had steps for boom, length and shoe, none that runs the chain (0.0 m in every picture).
   Its speed was not to blame: at 1.5 m/s it goes on 0.28 of a link a picture. Now a Run motor step runs it the whole film, **and the other way round**:
   the app's default took the side that digs down; it has to carry the soil up, the teeth lean with it. Test on the drawn chain over ten pictures: 6.0 cm
   a picture, up on the side that digs, down on the other, never near whole links. The old clip showed every second film picture; the new one shows
   every one, so the speed is the true one.
   **Build says it in one line, any user can meet it:** a made digging chain that digs but stands still ("press Add a Run motor step"), and a made track or
   chain that moves on by almost whole links a picture, with a speed that is seen running.
2. (0934's way took the place of this one: fourth lot.) **`heavy.slot`: the slot costs less, the limit stays at 40 ms.** The difference was the dust cloud, not the slot. `soil_air.box` now blurs only the cells the puffs
   reach, with one matrix a side: the same cloud (to 0.0000005 of its thickness; a test works it out the slow way), 3 – 6 times faster. The check takes the best of three rounds.

   | web machine, middle of 60 pictures | before | now |
   | --- | --- | --- |
   | furrow 1 m deep, alone | 50 ms | 22 ms |
   | slot 10 m deep, alone | 71 ms | 31 ms |
   | the check itself: slot against furrow beside 3,000 parts | – | 44 against 34 ms: 10 ms more |

   0925 has an early stop in the same file (`soil_air.nothing`): both fit together; in a merge keep its `_widths` / `nothing` and this `_boxes` / `_blur` / `box`.
3. **The first shot says its depth:** "Slot 10.0 m deep", worked out for each picture from the ground beside the slot to the chain's lowest tooth (9.99 – 10.05 m).

**Clip:** `Fresing-nl/fresing-render-clips`, `0920/clip.mp4` (both shots, same cameras, 5 s each, every film picture). Put there on 29 Dec, 03:14; the one of 01:04 had the jumping
cloud. The second AI looked at that one (`0920/CLIP-2nd.md` there): nothing wrong in the first shot; its cloud point is mended, the others are 0925's. The branch is one commit on `main`: the first clip and the old model are in no
commit of it. The clip still shows the old machine (0949 allows it).
**For 0868b's lane:** a new digging chain runs down on the side that digs when its wheels are clicked head first; the app could choose the way by itself.

**Built (26 Dec 2026).** 4 Motion > Live ground has the box **Digs a narrow slot** for the picked part (always as high): Width, Stays open,
Shuts within, As the soil does / Falls shut, Comes up, Heaps; Presses and Takes soil away are grey for such a part. **The chain on it** ticks a
chain the app made from a click on one of its wheels or plates. A part that digs deep and narrow without the tick gets one line. A cable
guide ticked as a digging part inside the slot is refused, with the reason and the metres to type. Names and script use: `tasks/0920/SLOT-APP.md`; what
was learned: `tasks/layout/0920.md`. New: `slot_example.py` (its film), tour stop
`deep_slot`, PC-check lines `motion.slot` and `heavy.slot`, function entry, guide section with picture, two guide questions, 21 tests of the app.

**The film with the first example** (web machine; dry beach through the water line, 60 m with one bend, 4 m → 10 m → 2 m → up, three cables):

| Slot | Cables over its bottom, 5 / 50 / 95 % | Soil on them when shut (middle) |
| --- | --- | --- |
| 4 m | −1.3 / −0.3 / +0.7 cm | 3.9 m |
| 8 m, going down | −2.6 / −0.6 / +1.7 cm | 7.8 m |
| 10 m | −1.1 / −0.5 / +1.2 cm | 8.6 m (part of it still open) |
| first steep metres (0.5 – 2.6 m) | up to 38 cm above it | 0.6 – 2 m |
| where the tool comes up again (8.5 – 9.7 m) | up to 12 cm above it | |

So the 3 cm hold at 4 and 10 m, **not at 1 m and not everywhere at 8 m**: there the slot's bottom is steeper than the cables' smallest bend follows. Build
says so in one line (0870b's message); it is right. The shoe's floor stands 0 – 3 cm off the bottom. The slot measures 0.74 – 0.85 m for a typed 0.65 m
where the machine leans on the slanting beach: a leaning tool cuts wider.

- **Under water:** the sea is whole over the slot; the water's bed is 9.8 m deeper there; the surface dips up to 0.43 m where the slot opens.
- **Tracks beside the slot:** sink 2.2 mm, hang 0, lean 1.1° at most.
- **Drawn:** wall faces lie on the wall to 0.001 mm in five directions; heights to 5 mm at 10 m deep; no gap between tiles; a jump gives the
  same ground as playing, saving and opening too.
- **Found in the clip, mended (a fault of `core/soil.py`'s slot as it is drawn):** on a bend a leaning boom's upper end goes a few cm beside its
  foot; the outermost cells were dug to its depth only and stood as dark bars, up to 2.5 m high, in the wall. `Field.foot` draws them as deep as
  the cells inside them; nothing dug changes. Its test failed before.
- **Made chain with one tick** while its boom tilts to 80° and slides out 1.2 m (test_chains.step): the slot follows it.

**Measured** (web machine, 4 cores, no graphics card, middle of 60 pictures):

| A picture of the film | furrow 1 m deep (Live ground as before) | slot 10 m deep |
| --- | --- | --- |
| alone, dust off | 7.5 ms | 10.2 ms |
| alone, dust as it is set | 42 – 50 ms | 58 – 67 ms |
| beside the 3,000-part test machine | 76 ms | 80 ms |
| beside 11,500 parts | 92 ms | 110 ms |

**The slot itself costs under 3 ms a picture (aim: 10). With dust on it is 4 – 24 ms:** the dust cloud (0861c) costs 35 – 50 ms a picture and more over
a deep slot, also where nothing of it is seen. Build of the 60 s film 25 s (setting the machine up 30 s before it), the ground to its middle
picture 40 – 45 s, memory 1.45 GB at the most.

**Independent tester** (subagent, did not write it): no crash, hole, seam or lost soil; crossing slots, backwards, a stop of 120 s, up and down on the
spot, 15° of lean, 0.05 – 3 m wide, tick on and off, undo all held. Found and **mended**, each with a test: left and right were swapped after a small move back (also
while a boom goes down); a turn on the spot with the tool in the air made the whole slot up to 3× too wide; wheels, levelling shares and machines
25 m away were refused as "stands in the slot"; one reason came twice; values a script writes past the limits. **Left as it is:** dragged by
hand without a joint, a block wider than long takes its thin side as the width (in the film it is right); hand moves of 3 m at a time leave steps in the
soil that falls back; where a deep slot crosses a shallower one the wall leans one cell (0.1 m over 2 m).

**What others must mend**
- **0869b (a look into the ground)**, tried in a throw-away merge; it cuts this slot right from both sides (chain, shoe, cable, mixed soil, scale) when the machine
  is picked by hand. (1) `ground_cut.machine()` picks the boom instead of the machine that drives: the cut opens in the wrong place. (2) A boom that
  **slides out** is read at its shortest: 6.4 m instead of 10 m, and the slot is drawn to 6.4 m (`_hull_of`; the places of `soil.run_of(scene).shapes` are right).
  (3) `core/ground_cut.digging` takes 127 – 137 s for the 60 s film. (4) The depth line's text plate came out as an empty dark box in a background render.
  (5) The hole in the **sea's flat seabed** comes and goes from picture to picture (166 or 328 points; 13 of 28 pictures without it): then the seabed
  covers the cut from 2 m down. In the clip the seabed is switched off by hand.
  Its branch and this one conflict in `soil_draw.py` (`_dressed` beside 0874's `at_rest` / `_floor_of`), `pccheck/lines/motion.py`, `tests/test_tour.py`.
- **The sea on a beach (shore waves):** the sea lies under the whole beach; a slot dug below its level on the dry sand shows its surf as a white
  band on the bottom (standing water there should be still and clear). The tour's and the PC check's short film therefore have no sea.
- **0861c (the looks):** `soil_air.box` works the whole cloud out before it says "nothing to see": let it stop early.

**Not tested here:** Windows, the graphics card, the view while playing on the owner's PC (flicker), real mouse Ctrl+Z.

**Runs on GitHub:** three `[full run]`s. 51997559647 red: the PC check's slot line took 148 s because of moving water in it (its group passed 10 minutes; now
~50 s without it) and `test_chips` (its render stood still once; green here and in the next runs). 52000701512: two machines hung while fetching the
code. **52005903233 on f905f4ef5: green**, 174 jobs, 14.6 minutes, with the wall mended after the clip showed it.

**Runs of the second and third lot:** 52401628539 (before 0842c; every job OK, only its verdict open when last looked at) and **52430793116 on fe434db71: green**, the branch as one
commit on `main` 0.2.709, 186 jobs, 46 minutes (GitHub was short of machines). The second was needed because 0842c had to be in. `heavy.slot` on Windows: 39 ms with the slot,
26 ms with a furrow: 13 ms more, allowed 40. The steady cloud costs about 4 ms of that (web machine, three runs each way: 24 against 20 ms).

**Runs of the fourth lot:** 52482995997 red (`heavy.slot`, above; everything else green); **52494766806 on 13038b3d0 green**, on `main` 0.2.716 (one job, real app r2, hung 17 min in fetching the code before any test: that job alone run again). `heavy.slot` on Windows: slot 52 ms, furrow 37 ms, 15 more, allowed 40.

**Waits for:** the owner's OK on `0920/clip.mp4` in `Fresing-nl/fresing-render-clips` (10 s: from above at 10 m deep, then the ground cut open at 4 m; made on the web machine); then the merge train. Lands before 0925 and 0879b.

**Model and effort:** Opus · High was right (drawn geometry, a film with five other modules). **Subagent:** one, the independent tester; its findings were mended here.
