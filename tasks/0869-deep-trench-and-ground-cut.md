# 0869 – A deep trench, and a look into the ground (0869a, b)

**Started by:** lead, 23 Dec 2026 · **In the app by 2 January 2027.** The rules of 0868 hold.
**Reads:** `tasks/0861/SOIL-API.md`. **Looks right, is no calculation** of trench depth, forces or stability: say so where it is shown.

---

# 0869a – A deep, narrow trench (no Blender)

**Who:** worker · **Model:** Opus · effort High · **Status:** **done** (23 Dec 2026; no version, nothing in the app yet) · **Branch:** the session's
**Area:** `core/soil.py`, `tests/test_soil.py`, `tasks/0861/SOIL-API.md`

0861a's sand slides to its slope. A slot 1 m wide and 8 m deep would become a crater about 25 m wide. A real chain trencher keeps the slot narrow: soil stays in it, stirred, or a box holds the walls; behind the machine it falls shut.

1. **A tool that holds the walls:** inside its box the slot stays open and upright. Up to 10 m deep, 0.3 – 3 m wide, in every soil.
2. **Behind it:** ★ falls shut within a set number of metres, leaving a shallow dip and loose soil on top · stays open (clay) · a share between. The books stay right to 0.1 %.
3. **What comes up:** a part of the soil goes to heaps on one or both sides, or is taken away. The share is a setting; the default looks like a chain trencher in sand.
4. **Depth changes while it goes:** the tool goes down at the start, to another depth half way, and up at the end.
5. **A profile for 0869b:** at any place, the bottom of the slot, its walls, and what is disturbed soil and what is not, also where the slot is shut again. A height map alone cannot tell this.
6. 200 m of slot 8 m deep: at most 25 ms a picture, under 200 MB; a jump gives what playing gives. All tests of 0861a stay green.

**An independent tester:** a slot across a slope, one that crosses itself, a turn, standing still, the tool pulled out straight up, two machines behind each other.
**Done when:** the checks are tests · a sheet of pictures from the numbers · SOIL-API brought up to date, with the lines 0861b needs to offer it.

## Report 0869a (23 Dec 2026)

**What there is:** `soil.Slot`, a part that digs a deep, narrow slot. The walls stand upright, the slot falls shut behind the
part by the **metres** it goes on (never by time), a share of the soil comes up to heaps on both sides, one side, or is taken
away. `Field.profile(x, y)` = bottom, walls, disturbed and undisturbed soil at any place, also where the slot is shut (0869b).
`Field.walls` = where to draw the walls, so they are straight in a bend too. Pictures: `tasks/0869/sheet.jpg`, made from the
numbers by `tasks/0869/make_sheet.py`. The note with what 0861b needs: `tasks/0861/SOIL-API.md`, "A deep, narrow slot".
It looks right; it is no calculation of depth, forces or stability (said on the sheet, in the code and in the note).

| Asked | Measured (4-core web machine) |
| --- | --- |
| Up to 10 m deep, 0.3 – 3 m wide, every soil, walls upright | 8 × 1, 10 × 0.3 and 5 × 3 m in all five soils |
| Shut · open · a share between; books to 0.1 % | sand, gravel, mud shut within 6 m (setting), clay stays open, 0 – 100 % between; books within 0.01 % |
| What comes up | 10 % by itself (8 m of dry sand: a dip of about 0.4 m); both sides, left, right, away |
| Depth changes while it goes | down, 4 m, then 8 m, up: the long cut on the sheet |
| 200 m of slot 8 m deep: ≤ 25 ms a picture, < 200 MB | 6 – 13 ms from the first metre to the last; ground 5 MB, kept states 60 – 110 MB (limit 150) |
| Dearest case | clay, 10 m deep and 0.3 m wide: 15 – 20 ms |
| A jump gives what playing gives | to the bit, also with four parts, blades and random jumps |
| 0861a's tests | all 71 pass |

**Tests:** `tests/test_soil_slot.py`, 92. **Independent tester** (a subagent that did not write the code: slope, crossing itself, turns,
standing still, pulled straight up, two machines behind each other, and more). It found eight faults and some small things,
while all 61 of the author's tests passed. Mended, each with a test that failed before:
1. mud: a second slot beside the first left places without a height;
2. soil a blade pushed into an open slot stood there upright; now it runs level;
3. a digging part thinner than a cell left bars standing across the slot;
4. "nearly shut" (about 93 %) was shut in one spot and open in the next;
5. a part that jumped shut its old slot at one stroke;
6. lifting the boom on the spot shut the slot behind it;
7. settings that are no numbers were taken; 8. two legs of one part dug all the ground between them.
Also: walls across an old shut slot, and heaps of a leaning part. Its own random runs were done again on the mended code: clean.

**Left open**
- Walls are always upright, never leaning. Driving back counts as metres too.
- Clay slots that cross spill their heaps into each other. That is meant; look at it once in the app.
- At 10 cm cells the crawlers' prints are coarse. With much soil coming up (40 %) the hollow gets wide: right, the soil is gone.
- In a bend of 4 m radius a few drawn faces of the outer wall fold a little; not seen in a picture.
- `test_soil.py`'s 25 ms check for the V share in clay at 45° has no room: 20 – 23 ms on main's own code, over 25 when the machine
  is busy (seen 2× with this code, 1× with main's). It may go red by chance; the limit or the share's cost wants a look (0861f).

**Runs:** one small lane run; one `[full run]` (51449155803, 52 min, GitHub short of runners): 158 jobs green, real app `setupcrane` red once ("AT-40: the Set-up window is open (0 windows)", 31/32; no app file uses `soil.py`), that job run again: green.
**Model · effort:** Opus · High; right for the solver (the tester's round changed how soil gets into a slot). One subagent (the tester).

---

# 0869b – A look into the ground

**Who:** worker · **Model:** Opus · effort High · **Status:** open – 0869a is in; **starts from 0861b's finished branch**: if `main` does not have 0861b yet, merge `claude/peaceful-ptolemy-3kq2eg` into yours first, and queue only when 0861b is on `main` (lead, 24 Dec); pictures for the owner's OK · **Branch:** the session's
**Area:** new `core/ground_cut.py`, `blender/ground_cut.py`, `ops_ground_cut.py`, `ui_ground_cut.py`; reads the sea's cut-away (0148), does not change it

The picture that explains the machine: the earth cut open along the way it goes, with the digging tool and the cables visible under the ground.

1. **Cut the ground open:** along a drive or a line, at a chosen distance beside the machine, or as a window that travels along with it. Moves smoothly open and shut in a film.
2. The cut face shows **layers** (1 – 5, name, thickness, colour and grain; top sand, sand, clay, gravel), the disturbed soil of the slot in another shade, the groundwater line when asked.
3. What is under the ground (chain, guide, cables) is seen whole: the cut goes in front of it, never through it, unless asked.
4. **Depth marks:** a scale in metres and one dimension line "to the cable", which follows the depth while it changes. Font and colours of the app's labels.
5. Without live sand it works too: a still terrain and a slot of given size.
6. Cycles and EEVEE, the queue and a saved scene give the same picture. **Works on a beach and under the sea** (owner, 23 Dec: the machine drives from the beach into the water): sea and ground cut open together along one plane, water above, layers below, no gap and no flicker where the water line crosses the cut.

**Done when:** three stills and a clip of 5 s for the owner's OK (**"WAITING FOR YOU:"**), then `[full run]` · tour stop, guide.

### Report 0869b (24 Dec 2026) – round 1

**What it does** (4 Motion > Look into the ground; the step "Cut the ground" in 6 Animation)
- Cuts the ground open along the machine's way (also round a bend) or along a line; the opening goes along, stays, or is the whole
  way. It slides open and shut in a film. As a pit, or with all ground in front taken away.
- Up to five layers, the slot's mixed soil in another shade, groundwater as a dashed line. A layer's name is its kind of soil.
- The face stands behind the chain, the guide and every cable, unless a distance is typed.
- A scale in metres and a depth line that lands on the cable and follows it.
- Works on a terrain, a beach, the seabed, the bed of Live ground and a workshop floor, with or without live ground.

**How** (tasks/layout/0869b.md): worked out once at Build or at a choice; the objects then follow by geometry nodes. No Python while
it plays or renders. Nothing but choices is needed again; the drawing objects are saved along and made anew when a choice changes.

**Checked on the 4-core web machine**
- 17 tests in the app, 12 of the sums. Undo and redo through 7 steps, twice, in the real Blender: each state came back.
- The opening's whole edge has a wall: 236 pictures, machine straight and turned 30, 45 and 189 degrees, live ground on a terrain.
- EEVEE and Cycles cut the same shape (one picture of each, 640 px). EEVEE's picture was darker, as its light is elsewhere in the app.
- One picture of the invented trencher on a terrain with live ground: about 100 ms, 19 ms without the cut. On a still terrain 22 ms.

**Faults found on the way, mended**
- In the first clip two of 126 pictures had a corner of the opening a few cm open: ground of two grid sizes met there. Faces are now
  split exactly on the edge. Blender's own mesh boolean was tried and lost whole faces of the terrain.
- A tool whose foot swings back while it is lowered turned the line the wrong way round; the slot read up to 5 cm too shallow.
- A hall's walls were cut far above the floor.
- Up the beach a shard of the sea, which goes on under the sand, stood in the pit's corner: the sea is split exactly too (new test).
- A hair-thin triangle on the edge drew three walls on top of each other; in water that showed as a darker rectangle (new test).

**Left open**
- With live ground the view plays at about 10 pictures a second here; not measured on the owner's PC.
- A plain floor lies at the machine's lowest point, so nothing is dug there: the panel says to make a terrain.
- 0869a's deep narrow slot (`core/soil.Slot`) has no button in the app yet: a tick in Live ground would do it (0861's lane).
- A web 3D page shows the machine without the cut ground, and Export says so.

**Runs so far:** one run on GitHub was red (51639268368, run in full by itself, not the `[full run]`). Four frozen lists did not know
the new step, stop, line and list yet: mended. Real app `locations` failed because `liftingmake`, now before it in the same job, left its
own folders behind: `liftingmake` puts them back. Real app `liftdrawing`: 30 ms against 20 on a runner whose screen took 685 ms a step;
the lifting plan's code is not touched here.


### Report 0869b, round 2 (26 Dec 2026) – the owner's OK on the pictures 26 Dec

`main` merged (0861b, 0880b, 0834c, 0841 and more). The owner's points (`tasks/answers/2026-12-26.md`):
1. **Layers:** six ready-made grounds as pictures (Beach, Sand on clay, Clay coast, Peat on sand, Gravel and rock, Seabed), then changed
   as before; a name of its own per layer; borders Straight / Slightly wavy / Uneven.
2. **Looks of the marks:** Technical, Clean, Bold for film, My brand kit, as pictures. Then: which marks (names, thickness, scale, depth
   line, groundwater), text size, line thickness, bold, plate / edge / nothing behind the text, the scale as a staff or a line, side, colours.
3. **Save my style / Saved styles:** a file in the new Locations folder "Styles of marks". Done, not left for later.
4. **Panel:** the pictures on top, "Change the layers", "Change the marks" and "More" folded.
5. **Pictures:** `tasks/0869/img/0869b_r2_*.jpg` (four styles, three grounds, the panel). Cables laid by 0870a's sums, started by hand.

**Found on the way:** since 0834c a new terrain lies at the lowest shown point of the machine: with the tool drawn in the ground nothing
was dug. The panel and the guide say what to do; the example hides the buried parts while the terrain is made.
**Tested** (4-core web machine): `test_ground_cut` + `test_ground_marks` (rules), `test_ground_cut_app` 17, `test_ground_cut_styles` 17
(grounds, styles, brand kit follows, nothing overlaps on either side, a saved style in another scene, broken files refused), the lists.
**After the OK:** the real render queue made a short film with it: shut at the start, open at the end, its last picture the app's own
(0.1 % of the pixels differ; `tests/test_ground_cut_queue.py`, ~50 s). The guide's picture is rendered; the example's camera and scale
moved, because in the tour and the PC check the layer names stood outside the picture.
**Model and effort:** Opus · High; right for the cut itself, round 2 alone would have done with Medium.
**Runs in round 2:** three. 51978484068 (before the OK, full by itself): two reds, both this task's, mended (a guide picture over 250 KB,
the tour's limit of stops). `[full run]` 51983080152: green, after its one red job ran again (real app `hide`, "from a window without a 3D
view"). 51990288166, full again after the merge of 0.2.691 (a list settled by hand): green, after its one red job ran again
(`test_library_keep.py::test_mine_has_the_two_folders`).
**Queued with `--as-merged`:** the queue named `files` of five saved keys (fr_env, fr_kind, fr_prop, fr_ws_part, fr_uw_role) in
`fields.json` as lost in my merge of `main`. Nothing was: that note says which modules use a key, and `compat_fields.py --record` had
written it fresh from the code in that merge. Every field and key `main` had at each merge is still there, with its kind (compared).
**For the lead:** two checks that go red at random, not touched here. `tools/ui_test_hide.py` looks for the Settings window after a fixed 1.5 s
(it should wait for the window; the cause is likely, not proved). `test_mine_has_the_two_folders` got an empty list, as in 0883b's run on 25 Dec.
**Left open:** ~10 pictures a second with live ground here, not measured on the owner's PC; a web 3D page shows no cut (Export says so);
the cables' own lay by 0870a and 0869a's deep slot have no button yet (0920).
**Test machine:** the software graphics stopped with "Illegal instruction"; `GALLIUM_OVERRIDE_CPU_CAPS=avx` before `xvfb-run` helps.
