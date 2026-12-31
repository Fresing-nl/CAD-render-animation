# 0834 – Places: cranes, halls, ground and roads that keep together (0834a – i, the fix rows of 0829a and 0829b)

**Started by:** lead, 22 Dec 2026, from `tasks/0829-review-of-the-week.md`. "Finding An" = report 0829a, "Bn" = report 0829b; proofs in `tasks/0829/a/cranes/`, `tasks/0829/b/`.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | The overhead crane against doors, and a second crane in one room | **now** |
| **b** | Lift and move follows the hall, and says where the hook ends | after 0626a |
| **c** | Machine, building and ground keep one height; a move takes the hoses along | after 0800 |
| **d** | Saved workshops keep their yards and doors | **now** |
| **e** | Roof steel inside the hall, decks against walls and doors, loose walls | after 0820a |
| **f** | An older project keeps its background; no step round the terrain | after 0805 and 0815 |
| **g** | Map links and height files | **now** |
| **h** | A photo ground takes over the whole material | after 0800 |
| **i** | No ground through a road | after 0629d |

`workshop_crane.py` (both): 0626a → **b** → 0831a → 0803c, one after the other. 0626b after a and b.

## For every part

1. Repeat the finding with its own script first; it becomes a test, red before, green after.
2. What the app cannot do itself, it says in the page's list of problems, in plain words, with what to do. It never refuses to build a picture.
3. An older project opens as it was. One undo step per action.
4. One green `[full run]`, `changes/<part>.md`, guide where its text was wrong, report with model and effort, queued.

---

# 0834a – The overhead crane against doors, and a second crane

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** A9, A12, A13
**Area:** `core/workshop_runway.py`, `core/workshop_doors.py` (what an open door takes up), `blender/maker_simple.py`, `ops_maker_cranes.py`, tests, guide
**Not:** `workshop_crane.py`, `maker_cranes.py` (b) · new kinds (0626b, 0831b)

1. **Runway across a door** (A9): beams, brackets and columns are checked against every opening. The Simple page's own default hall must come out right by itself: the runway on the other walls, or the hall higher, or the door elsewhere, in that order; what it changed is said in one line. Settings the user typed are never changed: then the problem list says it, with the free height left.
2. **An open door** (A13): sectional, roller, sliding and swing doors have a room they take when open and on the way; the crane's room over its whole travel is checked against it. 0831b and 0639a will use the same call: write it down in the docstring.
3. **Add crane twice** (A12): in the same room the second goes on the same runway, apart from the first, or is refused with a sentence when it does not fit.
4. "Fits." only when all of this was checked.

**Done when:** 500 random halls (30 × 20 m default, L-shaped, all door kinds): whenever it says "Fits.", a separate box check finds no crane part inside a door, open or shut.

## Report 0834a (22 Dec 2026)

**What changed**
- **One call for the room a door takes:** `core/workshop_doors.py` `room_taken(spec, door)` / `taken_in` (in the world) –
  way through, leaf, gate, roll, track, window hole; shut, open and between; written down in its docstring for 0831b and 0639a.
  `core/workshop_runway.py` `crane_room(crane)` / `placed_room` = the crane's side of it (beams, brackets, the remote's
  stand; bridge, trolley, hook and pendant over the whole travel).
- **Runway and doors (A9):** new sentences with the free height; brackets step aside for a door or window by themselves.
  The Simple page's hall comes out right by itself – the other two walls, else higher eaves, else the doors in the end
  walls – and its line says which. A typed eaves height is never changed. Its doors now stand between the hall's columns.
- **Open doors (A13):** checked over the whole travel, the sentence says what meets what.
- **Add crane twice (A12):** the second goes on the same runway at the far end, else in a free bay, else a sentence. Two
  runways in one place (an older project) are said.
- **New choice** in 6 Cranes: **Runs: Along the hall / Across**. An older project has no such entry and plans as before.
- The tour's and PC check's hall: its roller door is 3.2 m high instead of 4.5 m – the old one stood under the runway.

**Tested and measured** (web machine, 4 cores)
- `tests/test_crane_doors_0834.py`, 33 tests. Its check uses the drawn shapes (crane pieces swept over the travel, leaves,
  curtain and panels at 7 positions), never the boxes the app judges by. **500 random halls:** in 338 a crane stands;
  149 were called clear, **0 of them with a crane part in a door**; 189 got a sentence, 179 of those true by the real shapes.
- That check found faults of mine before the push: the remote's stand in a doorway, a door opening outwards, the columns'
  base plates, five small pieces outside the crane's box (then held against ~360 random cranes).
- A second test found that trying out a second crane changed the project's own list; fixed.
- The findings' scripts (`tasks/0829/a/cranes/`) on the new code: every hall of `simple_page.py` clear of its doors and
  "Fits." rightly; `door_and_crane.py` and `two_cranes.py` now get their sentences.
- Real app `maker_cranes` 12 of 12; PC check lines maker.crane, .workshop, .presets, .doors OK; tour clash of the maker sets 0.
- Full runs: one, 51197269305 (`f3642c9`). Everything green at once but `crashstart` (restart after a crash; the fixed 9 s
  of task 0832, not about this task): red twice at different steps, green on the third try, only that job run again; 16 of 16
  on the web machine.

**For the lead / the owner**
- **The order "other walls first" gives a very long bridge.** The default 30 × 20 m hall gets a 29.0 m span with its hook
  at 3.7 m at most; a 24 × 12 m hall a 23.0 m span and so 10 t instead of 5 t. "Higher eaves first" would keep the short
  bridge (18.6 m). It is one swap in `workshop_runway.fit_new`; built as the brief says.
- A sectional door or gate in an end wall often gets a sentence because the **hook** can be lowered onto the open door, also
  when bridge and girders pass over it. True over the whole travel, as asked, but strict.
- Ready-made halls (0834d's files) only get the sentence; the app does not rearrange them.
- Only the columns that carry the crane are judged against doors, not the hall's others.
- Not tested: Windows, a graphics card (nothing here depends on them).

**Model · effort:** Opus · Medium, no subagents; right for this task.

# 0834b – Lift and move follows the hall

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** A10, A11, the plate of A22 · **Waits:** 0626a merged
**Area:** `blender/maker_cranes.py`, `blender/workshop_crane.py`, `core/workshop_crane.py`, tests, guide

1. The hall, crane or machine changes → "Lift and move" is made again when it is still the app's own; one the user changed stays and is marked "made for the hall as it was: Make again".
2. The words say what happens: "over the machine" only when the hook gets there; else how far it stops short, and why (0.59 m too low; machine outside the crane's reach).
3. The hook never ends inside the machine (test with the case 8 → 6 m).
4. The plate rounds down (4.996 t is not "5 t").

## Report 0834b (25 Dec 2026)

**What changed**
1. **Lift and move is made again** when the hall, the crane or the machine changes, as long as it is still the app's own;
   the slider keeps its place, and a film built on it is taken off and said so. One the user changed stays, and the crane's
   page says it was made for the hall as it was; its button then reads **Make again**.
2. **The words say where the hook really ends:** "over the machine" only when it gets there with the hook block, trolley
   and bridge all clear on the way; else how far it stops short and why (outside the crane's reach, or too low to pass).
3. **The hook never ends inside the machine.** Where it cannot pass above, it stops beside it; no room beside it either:
   no motion is made, and the page says so. The review's case (eaves 8 → 6 m) is a test.
4. **The plate rounds down:** 4.996 t reads 4.99 t, no longer 5 t.

New: `core/crane_lift.py` (where the hook can end, no Blender); the record of what the app made lies on the lead motion
(`fr_lift_made`). Notes for other tasks: `tasks/layout/0834b.md`.

**Tested and measured** (4-core web machine, unless said)
- The review's own script before the change: after a wall moved, the hook still ended at the old place. Now a test, with
  the lower and the higher hall: `tests/test_lift_follows_0834b.py`.
- Random halls, cranes and machines against the drawn shapes: seeds 1 – 7, 125 each. Seed 2 found one fault (the words, not
  the place), fixed; seeds 2, 5, 6, 7 ran after that fix, seeds 1, 3, 4 only before it. 80 more run in the suite.
- 68 related test files: 1,244 passed; the files touched after that run once more: 46 passed. Workshop animations: 0 clashes.
- PC check `maker.crane`, `scene.overhead_crane` OK; the real app's crane test 12 of 12; both states of the page looked at.
- 25,000 parts: making the motion again takes 0.21 s; a change of the eaves 0.55 s in all, moving the machine 0.5 s.
- **Not tested:** Windows by hand, a graphics card, a real STEP model of the owner's.

**Open**
- A pendant (it hangs down to 1.25 m) is not checked against the machine. Several machines count as one box.
- Jib and gantry cranes: only the hook is checked, not the arm or the legs.
- A machine moved with Blender's own tools is not followed at once; the page says "Make again".
- A motion from an older project that the app cannot recognise as its own is never overwritten, only marked.

**GitHub:** one `[full run]`, green the first time (run 51690067007, 178 jobs, 34 min: GitHub was short of runners).

**Sent back once by the merge train** (25 Dec, conflicts in `maker_cranes.py` and `place.py`) and merged by hand: the cranes
now come before the doors (0860b), and what a change takes away is thrown out before the hook's way is worked out again.
New test: Generate… six times over with a Lift and move standing. 20 affected test files: 295 passed.
A second `[full run]` (run 51846829774, 180 jobs) is green; one job had hung in GitHub's own checkout and was run once more.

**Model · effort:** Opus as the brief says; the session stood at effort Low, not Medium. It was enough. No subagents.

# 0834c – Machine, building and ground keep one height

**Who:** worker · **Model:** Opus · effort High (saved projects, several tools) · **Branch:** the session's · **Findings:** B1, B2, B3, B16, B19 and the suspected cables, drums and vessel motion · **Waits:** 0800 merged (`maker_terrain.py`)
**Area:** `blender/maker_site.py`, `ops_maker_site.py`, `ground_drag.py`, `maker_terrain.py` (the pad), `maker_presets.py` (`use`), `ops_maker_plan.py` (clicks in a raised hall), tests, guide
**Not:** `core/workshop_presets.py` (d) · speed with many buildings (0820c)

1. **One place that knows the height a machine stands on** (its floor, pad or ground). Everything that today takes 0 asks it. Moving a hall, Fit the pad, a ready-made hall and a saved hall with a raised floor end with the machine on the floor, not in or above it.
2. **A move with an animation built:** what follows a machine (hoses, cables, drums, ropes, vessel motion) moves with it, or the build is taken off and the page says "Build & play again". Never hoses 6.2 m behind. The same way as Place does it; one function for both.
3. Adding or removing a building says when it takes the film off (B16).
4. A building moved wholly inside another gives the right sentence (B19). Clicks in a raised hall land on its floor (suspected).
5. A breaker subagent: random rows of drag, move, fit, preset, undo, save and open; after each the machine's lowest point is on what it stands on within 1 mm.

# 0834d – Saved workshops keep their yards and doors

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** B4, B5, B15
**Area:** `core/workshop_presets.py`, `blender/ops_maker_presets.py`, tests, guide
**Not:** `maker_presets.py` (c: name in the report what it needs there) · looks and sets (0820b)

1. "Add to it" and a hall round a machine 50 m away bring yards, aprons and buildings along, moved the same way.
2. A shared wall keeps each opening at its own side, also hinge side and swing; the four ready-made halls against all four walls, turned and mirrored.
3. A damaged `.frsurr`: one plain sentence, nothing half added (1,500 copies with one bit changed: no Python error).

### Report 0834d

**Chat / date:** Claude Code on the web, 22 Dec 2026, Opus · effort low instead of the Medium in the brief (that is what
the session stood at); it was enough. No subagents. Branch `claude/sleepy-dijkstra-89lhyp`.

**What changed** (`core/workshop_presets.py`; one full stop in a tooltip in `blender/ops_maker_presets.py`):
1. **Yards (B4):** `placed` moves and turns a yard's corners and its sloping plane, so every corner keeps its height;
   `merge` brings the yards in with ids of their own. Aprons and other buildings follow by themselves (tested).
   `beside` (Add to it) now also looks at yards: a hall never lands on the other's yard – it then goes 2 m right of it –,
   and two halls whose floors are not level share no wall.
2. **Doors in a shared wall (B5):** an opening keeps its place in the hall when the wall there runs the other way, and
   its leaf's side (`Opening.flip`; hinge side and swing are seen from that side). This holds for the doors of the hall
   that was there too: a higher hall added behind the wall used to turn them.
3. **Damaged `.frsurr` (B15):** whatever the zip reader raises becomes one plain sentence; a file whose floor plan is
   gone is refused as damaged; a damaged picture or snapping lines never raise.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a module):
- `tests/test_workshop_presets_0834d.py`, 15 tests, ~6 s: all 15 fail on `main` as it was, pass now. Four ready-made
  halls x 4 sides x 4 turns x mirrored or not x leaf on either side x 3 pairs of eaves (768 merges): every opening at its
  place and side. 1,500 copies with one bit changed: no Python error; each read whole or refused.
- The review's own scripts (`repeat_workshop.py`, `s1`, `s5`, `s7`, `s16`) repeated: yards 2 of 2, doors at −2 / −7 m,
  0 tracebacks of 1,500 (138 before).
- Not tried by hand in the app's window. Guide and What's new updated. One `[full run]`, green at the first try (14.7 min).

**Open points:**
- For 0834c (`maker_presets.py`): `use` stores where the workshop came from before it builds it; a build that stopped
  half-way would leave that note. A saved hall's floor level and its yards' heights come in as saved, on any ground.
- A curved and a straight wall between the same two corners still count as one wall when workshops are added.
- `top_picture` (the picture in the list) shows no yards.

# 0834e – Roof steel, decks and loose walls

**Who:** worker · **Model:** Opus · effort High (geometry) · **Branch:** the session's · **Findings:** B7, B8, B9, B14, B21 · **Waits:** 0820a merged (same files)
**Area:** `core/workshop_steel.py`, `core/workshop_mezz.py`, `core/workshop.py` (`changes`), tests, guide

1. Trusses, rafters and purlins follow the room's outline: none outside an L, T or U shape; inner corners get a column or a girder that carries them.
2. Steel in front of a tall door, a deck through a deck, wall, corner or door, a stair through a deck: each a line in the problem list that names both things.
3. No stair flight over the app's own 3 m, for every deck height in cm.
4. A moved building takes its loose walls' doors along (B14): `changes` names every part that differs from a fresh build (1,600 random edits).

### Report 0834e

**Chat / date:** Claude Code on the web, 24 Dec 2026, Opus · effort High: right for the steel (part 1); Medium would have
done for the rest. No subagents. Branch `claude/busy-darwin-x7j9eo`.

**What changed**
1. **Roof steel (B7):** in a room that is no plain rectangle, trusses, rafters and purlins are cut to its outline. At each
   inner corner a girder runs on to the other side and carries what ends there; a column stands under the corner when the
   room has columns. A crane's runway stands on the rows of columns as before, not on these.
2. **In each other's way (B8, B9):** new lines in the problem list, each with both names: steel in front of a door or in
   its way as it opens; a deck through a deck, or too little head room between two; a deck through a wall, an inner
   corner or a room standing in the hall; a deck across a door; a stair through or too low under another deck; a stair
   into a wall now names the wall. Those about doors are remarks (nothing is refused because of them). Everything is still
   built. Add stair shows a stair through another deck in red and does not put it, as with a wall.
3. **Stairs (B21):** one lower step more where a flight came out over 3 m. All other deck heights keep their stair.
4. **Loose walls (B14):** a moved building's loose walls take doors, windows and flashings along. The longer random run
   found two more parts that stayed behind: a mezzanine that stands in no room, and floor markings where a floor's edge
   passes them. Both fixed.

**An older project:** a plain rectangular hall is built exactly as before (441 halls and decks compared, part by part). An L, T or U
shaped hall with roof steel gets the new steel, and a deck whose stair had a flight over 3 m the new stair, at its next rebuild.

**Tested and measured** (4-core web machine)
- New tests: `tests/test_workshop_0834e_steel.py` (22), `_decks.py` (19), `_loose.py` (5) and one in `test_maker_site.py` (in Blender).
  On the old code 42 of these 47 fail; all pass now. The random halls are judged by the built meshes.
- Flights: every cm from 1.80 to 12.00 m at three widths. Before, 14 of the 205 heights in steps of 5 cm were over 3 m.
- Random edits: 1,600 in the test and 3,600 more with other seeds: 0 parts left behind.
- The generator's workshops (2,940 numbers): the same settings, no new line in the problem list.
- All 73 workshop and maker test files: green but one, `test_maker_water.py`'s undo in the real Blender. It fails the same
  way on this machine without this task's changes, and is green on GitHub.
- One `[full run]`, green at the first try (30 min: its jobs waited for runners).
- One picture of an L-shaped hall looked at. Not tried by hand in the app's window.

**Open points**
- **Question for the owner:** all four ready-made halls, used wider than 15 m, start with trusses (his answer of 0624), and
  their roller door stands in the gable right in front of the first one, so the new line shows at once: 30 x 20 x 6 m:
  4.35 of 4.50 m stays free; 60 x 40 x 7 m: 4.00 of 5.50 m. Should they start with rafters? With those the line is gone,
  but for the 60 x 40 x 7 m hall, where the door still rolls up into the rafter: that one needs a lower door too.
- Not checked: steel through a tall room standing in the hall; a mezzanine's post or stair in front of a door.
- A spiral stair and a ladder have no landings, whatever their height.

# 0834f – An older project keeps its background

**Who:** worker · **Model:** Sonnet · effort Medium · **Branch:** the session's · **Findings:** B6, B18 and the suspected places (`house_bake`, `shot_proposals`, `sales`, `asset_use`) · **Can start** (0805, 0815 merged)
**Area:** `blender/lock.py` (`_put_look`), `blender/props.py` (`_background_changed`), `blender/surroundings.py` (`_hole_key`), the suspected places if proven, tests

1. Only a click of the user on a background sets "Real". Putting a look back, a bake, a proposal or a sales picture never does: save, visit the Client view, leave, compare every background field.
2. "Floor lower by" with a terrain under Sky: no step round the terrain.

# 0834g – Map links and height files

**Who:** worker · **Model:** Sonnet · effort Medium · **Branch:** the session's · **Findings:** B10, B11, B12, B20
**Area:** `core/geo.py`, `core/geotiff.py`, tests

1. Heights in feet are known from the vertical system too (key 4096; EPSG 6360, 8228 and the other feet systems, list from its source). Unknown unit: ask, do not guess.
2. −9999 and its like never become pits, also in the reduced pictures and between them.
3. A link with a view and a pin gives the **pin**. Google, Apple, Bing, OpenStreetMap: at least four forms each, read at the makers' own descriptions.
4. The refused but readable coordinates of B20 are read. What stays unclear is asked, as today.

# 0834h – A photo ground takes over the whole material

**Who:** worker · **Model:** Sonnet · effort Medium · **Branch:** the session's · **Finding:** B13 · **Waits:** 0800 merged
**Area:** `blender/ground_photo.py`, tests

Copy every node setting: Value, Colour, curves, ramps, muted nodes, node groups. A test makes one of each, copies, renders both small and compares. A node that cannot come along is named.

# 0834i – No ground through a road

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Finding:** B17 · **Waits:** 0629d merged
**Area:** `core/workshop_site.py`, `core/roads.py`, `core/site_move.py`, tests, guide

A new building or yard beside or over a road leaves the ground at least 3 mm under it, or the problem list says where they meet and what to do. Junctions of 0629d too. Time for adding a building with 10 roads before and after.

---

## Report 0834g – Map links and height files (22 Dec 2026)

**What changed** (`core/geo.py`, `core/geotiff.py`; no button uses either yet):
- A link with a view and a pin gives the pin: Google (8 forms in the test), Apple (5), Bing (4), OpenStreetMap (5).
- Now read: DMS in a link's `q=` / place path, `/search/lat,+lng`, "53.5373 N, 9,9180 E", brackets, "/", Z = south,
  "-33 S". "O" (was refused) is now **asked** (east or west).
- Heights: the vertical system (key 4096) is read. 16 EPSG systems in feet are refused, depth systems too; a system the
  app does not know raises `HeightUnitUnknown`, answered with `Request(..., metres=True)`. List: EPSG v12.029 from
  PROJ 9.8.1 (pyproj).
- −9999: a file that does not say its mark for "nothing here" is read from its full picture only (its smaller copies hold
  blends), so such a file's very large area is refused with "Take a smaller area". −9999.x counts as −9999.

**Measured** (web machine): the review's `s2` files: the −7,732 m pit is now −0.38 m at worst (the same as without
smaller copies); feet files by vertical system are refused. New tests fail on the old code (15 links, 12 heights).

**Not checked / open:**
- The makers' own link descriptions could not be opened (hosts blocked); the forms rest on web-search summaries, the
  review's list and existing tests. No link was tried against the live sites.
- Feet are refused, not converted: converting would let US files be read (a follow-up if wanted).
- "52,37,4,89" and "53 32 14 9 55 5" stay refused.

**Model:** Sonnet · Medium – right. No subagent for review (pure functions, tests); one to read web pages.
**Runs:** one `[full run]` (51194209994); one job re-run: `tourui` over its 600 s box, the known slow test, not this change.

---

## Report 0834f – An older project keeps its background (23 Dec 2026)

**What changed**
- One guard, `props.keep_look()`: a background the app sets itself is not the user's click. Used by the Client view's
  putting back (`lock._put_look`, also round a save), the house bake and moment (`house_bake`, `house_import.set_weather`),
  the brochure picture (`sales`), a proposed shot's light (`shot_proposals`) and a downloaded environment (`asset_use`).
- The Client view now also remembers whether a Look was ever chosen, and takes a tried one away again.
- A light look no longer sets the background it already has (that counted as a click on it).
- "Floor lower by" with a terrain under Sky: the ground is made again, so it meets the terrain's edge
  (`surroundings` key `gap`, only when there is a terrain or workshop hole and the gap is not 0).

**Tested** (web machine): `tests/test_background_keeps_0834f.py`, 13 tests, 10 of them red on `main`'s code, all green.
126 related test files, 2,883 passed. One `[full run]` (51281222340), green at the first try, 17.7 min. No picture,
speed, Windows or graphics-card test by hand.

**For the lead / the owner**
- As the brief says ("only a click of the user on a background sets Real"): a **new** project where no background was
  picked now keeps the plain look after a brochure picture or a proposed shot's light (before: Real). The guide says
  to press Real.
- Not changed, because they are the user's own actions and were not in the brief: importing a house, "Make the
  terrain" and adding a building can still set Sky and with it the Real look in an older project.

**Model · effort:** Sonnet · Medium as in the brief (the session stood at effort low); right. No subagents.

---

## Report 0834c – Machine, building and ground keep one height (23 Dec 2026)

**What changed** (new: `blender/machine_floor.py`, the ONE place that knows the height a machine stands on):
- Moving or turning a hall, Fit the pad, a ready-made or saved hall with a raised floor, Place the machine: the machine
  ends on the floor (B1, B3). A hall that is moved keeps its floor's height.
- A move takes hoses, cables, drums and joints along (Place's way, `machine_floor.carry`). A built animation is taken
  off and the page says so; the same when a building is added or removed (B2, B16).
- A building moved wholly inside another: "cannot stand inside" with what to do (B19). Clicks, corner drags and cameras
  in a raised hall work on its floor.
- What cannot be put right is said in the page's problems, also for a second machine in the same building.

**The suspicions:** hoses were left 6.2 m behind before this task: true. Cables and drums, also on a moving ship and with
a film, already moved correctly.

**The breaker** (one subagent, about 190 random rows, 4,370 actions) found nine faults the author's own tests had
passed; all are fixed and its rows stay as a test (`tests/test_places_height_break_0834c.py`):
1. With a film built, a machine was measured at the frame shown, not where it stands (up to 0.3 m off).
2. An old pad came through the floor of a building put over it.
3. A machine 2 – 100 mm off its floor stopped the page with an error.
4. Fit the pad took the height of another machine's hall.
5. Put on the floor with a film measured the frame, not the machine.
6. A floor climbed to a machine on the roof; "Add to it" moved the floors of other halls.
7. A second machine off the floor was not named.
8. A building beside a pad dug into it.
9. A machine drawn on its side was looked for in the wrong place.

After the fixes, rows with new numbers showed one more fault: a cancelled corner drag could leave the ground changed
where a machine had been dragged out before. Fixed. Every other row that went red was a wrong expectation of the test
(a wall straight through the machine, two halls with one name, a pad under the other machine); those were corrected in
the test, the last one after its row 5011.

**Tested and measured** (web machine, 4 cores, no graphics card):
- 25 tests of its own. The first 20 fail on the old code (three or four of them only because the new module is missing there).
- Related tests: 1,865 passed, 2 failed: `test_maker_water.py` and `test_terrain_save_breakers.py`, each its real undo in a
  real Blender. Both fail the same way on the old code on this machine; GitHub's run below is the judge.
- 29 tour tests; real app on the final code: drag over the ground, buildings, terrain, ready-made halls. The other 11
  real-app tests and the 10 PC-check lines ran before the breaker's fixes, then again in GitHub's run.
- Speed with 20,000 parts: a hall moved 0.7 – 0.9 s before, 0.9 s now; a hall added 6.2 s before, 5.1 s now.

**Open:**
- A film built with an older version holds no heights: the machine's drawn pose is used until the next Build.
- The random rows hold no hoses, cranes, yards or mouse clicks; not tried on Windows by hand or with a real STEP model.
- Buildings that partly overlap stay allowed; the page's problems name them.
- `tools/ui_test_move.py` (G / R in the view): under heavy load its last step still fails now and then; when the test first
  deselects the boom, its click after Stop never selects it again (3 of 3, three runs at once). Not looked into.

**Model:** Opus · High – right (many files, saved places). One subagent, the breaker; its faults were fixed by the session.
**Runs:** two `[full run]`s. 51445517032 was red: two drawing tests and one ground test still held the old rule (mine: they
were not among the tests I had picked locally), and "Lock it again" in `ui_test_move.py`, which looked after a fixed
second; `main` without this task fails it the same way on a busy machine (3 of 3), it now waits for the popup. 51455383867: green.

---

## Report 0834h – A photo ground takes over the whole material (24 Dec 2026)

**What changed** (`blender/ground_photo.py`):
- Every node is copied with what was typed into it, Value and Colour nodes, curves (RGB, Float, Vector), colour ramps,
  muted nodes and muted links, node groups.
- A node that cannot be a ground is named in red under the swatch: a second shader mixed in, a shader read as a colour,
  a repeat / simulation zone, a node group that places its picture by the object (seams at the tiles).
- A ground made before keeps its look. Picking the photo again copies the material as it is now (also after the material
  was changed). `maker_terrain.look_info` / `ui_maker_outdoor.draw_look`: the message wraps.

**Tested** (web machine, no graphics card): the finding's script gives the material's own values on all four lines.
`tests/test_ground_photo_copy_0834h.py`, 9 tests: one material of each kind, rendered 32 px as the material and as the
ground's group, colour and roughness within 0.02; 8 of the 9 fail on the old code (the muted Bump one passed there).
Real app `photo_ground` 12 of 12. Not tried by hand, on Windows or on a graphics card; the red line was not looked at
in the panel.

**Open:** downloaded textures (Poly Haven, ambientCG, a texture folder) use none of the lost settings. A picture inside
a node group gets no repeat breaker, as before.

**Model · effort:** Sonnet, as in the brief; right. No subagents.
**Runs:** two `[full run]`s. 51670441757 was red from this change (the two new saved keys were not classified in
`fields.json`; an older test expected the red message on one line). 51673115195: green.


## Report 0834i – No ground through a road (30 Dec 2026)

**What was wrong** (finding repeated first, `tasks/0829/b/site`): a building's or yard's ground bent the road beside it, and
the ground came up to 28 mm through the drawn road. Neither page said a word.

**What changed:**
- **Where there is room**, the building's and yard's ground leaves the road's own strip as it is; the bank lies between
  the two. Roads, crossings and roundabouts.
- **Where there is no room** (under 3 ground cells between road and wall, or one over the other), the drawn road is lifted
  just over the ground, and Buildings and Roads both say who is in whose way and what to do: a building on a road, a door's
  paved strip on a road, a yard that hides over 5 m of it, a wall right beside a road at another height. At most 4 lines,
  then "N more places". Nothing is refused.
- "Stands on" goes by the road as drawn (bends, pavements, crossings, roundabouts).
- Nothing new is saved. Files outside the brief's list: `real_place.py` (its houses follow the same rule),
  `maker_roads.py`, `maker_site.py`, `ops_maker_roads.py`, and two speed-ups (`roads.Road.line`, `real_shapes.area`).

**Measured** (web machine, 4 cores, no graphics card):
- 31 cases (store or yard; lane or street; flat and sloping; crossing and roundabout; 0–16 m): the app's own check gives
  −2.9 mm or lower in every one. That is also its value for a road with no building near.
- Adding a building with 10 roads there, before → after (median of 5): beside with room 0.40 → 0.39 s, no room
  0.34 → 0.41 s, on a road 0.35 → 0.34 s. The list of problems the first time: 3 → 6–9 ms.
- A square kilometre of town (1,000+ buildings) from map data: as fast as before (8.2 s both). The first version was
  1–3 s slower and broke that test's 10 s limit; the limit is unchanged.

**Tested:** `tests/test_roads_beside_0834i.py`, 21 tests. Locally 40 test files of the area, 1,695 tests, green.
Not looked at in the running app or on Windows by hand.

**Open:**
- Without room the road still tilts there, as before; it is said when the two differ by more than 20 cm. The largest lift
  of a drawn road was 14 cm (a pavement by a crossing, the store 0.3 m away and 0.55 m lower), a case that is said.
- Interchanges are said, and get their strip back where there is room; where there is none they are not lifted.
- An older project gets the new ground beside its roads at the next change of the ground there; until then it is drawn as saved.

**Model · effort:** Opus · Medium, as in the brief; right. No subagents.
**Runs:** two `[full run]`s. 52817593525: green. Its job "test suite 45 + packaged self-test" was cut off at its 19-minute
limit (`tests/test_train_frame.py` alone took 17 minutes on a slow runner; all 33 files of the piece were green) and was
run again by itself.
A second `[full run]`, 52874171288, green the first time: `main` (0.2.740) clashed in one line of imports in
`blender/maker_site.py`; both stay (31 Dec).
