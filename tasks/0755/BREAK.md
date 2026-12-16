# Task 0755 – trying to break the building generator (independent tester)

Tests: `tasks/0755/tests/test_break.py` (67 tests, ~8 s; `~/venv/bin/python -m pytest -q tasks/0755/tests/test_break.py`).
A failing test = a real fault (each carries a one-line comment). Prototype as on disk 16 Dec 2026 ~01:00; nothing in `proto/` was
changed. **Result: 30 failing, 37 passing.** The claim "the checks pass only for unbroken buildings and catch every broken
one" does not hold: 13 kinds of broken building pass the checks, and 4 checks give false alarms.

| What I tried | Result | Fault? | Severity |
| --- | --- | --- | --- |
| Map rectangle 9 × 7 m at any angle not on a half degree (`from_map(rotate(rect, 17.2°), {"building": "house"})`) | main angle rounded to 0.5°, the rest never snapped: sliver roof parts, "0.01 m wide at its narrowest"; 98 of 100 angles fail | real (false alarm, map input unusable) | high |
| 2-storey house, walk from the front door (`generate("detached", 0, "nl", fixed={"storeys": 2})`) | hall 1.10 m, stair 0.90 m in it: 0.10 m left each side; every hall door past the stair foot (always the living room) unreachable; check_inside passes (door graph only) | real | high |
| 3 storeys (`generate("row", 0, "nl", fixed={"storeys": 3})`) | flight 2 drawn over flight 1; its foot is in "void1", a cupboard reached only through a bedroom; passes | real | high |
| Generator vs its own checks, seed only | offices fail on ~½ the seeds, schools ~¼, some NL rows: window wider than bay − 0.3 m (`generate("office", 8, "nl")`); the mesh shrinks the window silently | real | medium |
| Rear annex (`generate("row", 0, "nl")`) | solid box over the whole back wall, 2.9 m high: ground-floor back windows open into it (28 rows in 40 seeds); its face lies on the back wall facing in | real | medium |
| Annex when the road is behind (`from_map(5.5×10, terrace, roads=[[(-20,16),(30,16)]])`) | annex built on the front wall, 2.5 m from the road's centre line; passes | real | medium |
| Window against a neighbour, full wall (`from_map` + touching outline) | wall made party, no windows | fine | – |
| Neighbour along 40 % of a wall | not a party wall (needs ≥ 50 %), check probes only the wall's middle: 2 windows into the neighbour pass | real | medium |
| Neighbour 0.7 m away | check's comment says 1 m, probe is 0.5 m: passes | real | low |
| `street()` side +1 | no windows into neighbours | fine | – |
| `street()` side −1 | party edges given to the wrong ends after the 180° turn: group-end houses get windows into the next house (found only when neighbours are passed) and a blank wall to the open air | real (generator) | medium |
| `street()` round a corner `[(0,0),(100,0),(100,100)]` | buildings inside each other, one on the road; no check compares buildings | real | medium |
| Terrace from `street()` | each house draws its own pitch (41–47°), eaves, overhang, even ridge direction; overhangs reach over the party wall into the next roof | real | medium |
| 2 m wide house | refused | fine | – |
| 3 m wide strip at 45° (`generate("detached", 1, outline=rotate(3×40, 45°))`) | 'narrowest' = 4·area/perimeter reads 5.58 m: passes | real | medium |
| 10 × 10 m with a 0.4 m step at the back; 1 × 1 m light well in a 30 × 30 m block | "0.40 / 1.00 m wide at its narrowest" | real (false alarm) | low |
| Yard, L, T, U, clockwise, duplicate points, long thin | valid buildings, all levels drawn | fine | – |
| Self-crossing, tiny, 2 points, all points on a line | refused | fine | – |
| `from_map` placement at 10 angles, RD-size coordinates, OSM closing node | back within 1 mm | fine | – |
| Door on storey 1 by hand; `again()` | caught, kept | fine | – |
| Window in a party wall by hand | caught; after `again()` the party walls of a generated (`party=[1,3]`) building are dropped and the window passes | real | medium |
| Storeys 0 / 50 / −1 by edit | caught | fine | – |
| `fixed={"storeys": 0}` | IndexError, no sentence | real | low |
| `edit(d, "storeys", "two" / 2.5)` | TypeError (check() also raises on text) | real | low |
| Edits plinth 5, eaves 0, eaves 50, sill −1, wall 5 | all pass the checks (door 5 m up, windows above the walls / under the ground) | real | medium |
| Edit a corner 3 m out, or a roof part to 1 × 1 m | roof no longer over the outline (pitched over a skew outline): passes | real | medium |
| Same seed → same dict (3 processes, PYTHONHASHSEED 0 / 1 / 4242); inputs not changed | identical | fine | – |
| Mesh faces: < 3 corners, NaN, zero area, not flat; block ≤ light ≤ full | none / always | fine | – |
| Face direction (`generate("detached", 0, "uk")`, full) | bay window and porch boxes built in a left-handed frame: all faces inside out, roof face points down | real | medium |
| Openings above the eaves (`generate("farm", 0 / 1, "nl")`) | window top 2.59 > eaves 2.57, door 2.58 > 2.41 (eaves_low vs storey height); passes | real | medium |
| Openings wider than the wall / below ground (generated) | none | fine | – |
| Flat roof over yard / U / comb / star | triangles cover exactly the area | fine | – |
| Furniture overlapping, outside its room, in a door swing | none | fine | – |
| Product keep zone (3 products) | always free and in its room, or a problem | fine | – |
| Rooms overlapping / outside the building | none | fine | – |
| WC as a passage (`generate("detached", 1, "nl")`) | kitchen's only door is through the toilet; passes | real | medium |
| Room smaller than its furniture (`generate("detached", 2, "nl", fixed={"width": 7, "depth": 7, "storeys": 1})`) | 0.9 × 1.8 m kitchen, no kitchen run, passes | real | medium |
| Inside of flats / office / shop | one family house: 27 m wide bedrooms, a kitchen behind the shop window; no problem | real | medium |

## Round 2

The fixed prototype (16 Dec 2026 ~01:12): `tasks/0755/tests/test_break2.py`, 32 tests, ~10 s. **21 failing, 11 passing.**
Every round-1 test still passes. Of the fixes, the ones that held: map squaring (40 angles), street side −1, rooms never
through a wet room or cupboard, the hall walkway (≥ 0.85 m), doors on shared walls, furniture and keep zones, inside
refusing non-houses and 3+ storeys, `check()` never raising (600 random bad values), straight and corner streets.

| What I tried | Result | Fault? | Severity |
| --- | --- | --- | --- |
| Where the front door opens, in plans that pass (`inside.plan(generate("detached", 0, "nl"))`) | when the first layout fails, "near" / "far" move the hall to a side wall but the front door stays: it opens into the kitchen (door x 6.61, hall 8.47–10.27). `_walk_ok` clamps the door into the hall's raster, so no check sees it; 83 of 237 good plans | real | high |
| A shopping street (`street([(0,0),(300,0)], 1, "nl" / "uk", {"shop": 1}, 3)`) | `[]` – shops stand at the pavement (3.0 m from the centre line), the new road clearance wants 3.5 m, every group is skipped (rows with setback < 0.5 m too) | real | high |
| A terrace round a bend (circle r = 30 m side 1; S-bend side 1; zigzag side −1; seed 1) | houses of one group overlap each other – the new clash test only compares a group with what was placed before it | real | medium |
| A 0.9 m × 12 m wing on an 8 × 8 m house | narrowest reads 8.0 (cells under 1 m skipped as "jogs"): passes | real | medium |
| An L with 3 m arms turned 45° (3.2 m arms at 30°) | narrowest 5.55 (6.06): passes a detached | real | medium |
| Roof part 1 edited onto part 0 of an L | cover = sum of part areas (144 ≥ 84 m²): the wing has no roof, passes | real | medium |
| A roof part over a 4 × 4 m notch in a back wall | only 4 corners + centre are tested: passes | real | medium |
| Sill 2.4 / 3.0 by hand | a 0.32 m slit / a window whose bottom is above its top: passes (no upper bound) | real | medium |
| Extras and overhang by hand (porch 5 or "x", overhang None or 1e9, a dormer on edge 9, a bay window in bay 99) | none checked: pass, then `mesh.build` crashes (IndexError / TypeError) or draws nonsense | real | medium |
| Outline corner = inf | passes every check (NaN caught by accident, via the roof parts) | real | low |
| Annex on an L row house (`generate("row", 0, "uk", outline=[(0,0),(6,0),(6,6),(4,6),(4,10),(0,10)], front=[0])`) | annex spans the bounding box's back: its x 4–6 part floats 4 m behind the house; passes | real | medium |
| Annex coping in a terrace | 5 cm over the party line into the neighbour's coping | real | low |

### What the worker did with round 2

All 21 failing tests pass after the fixes below (`pytest tasks/0755/tests`: 107 passed, 1 skipped). The tests were not
changed.

- **Front door:** the hall reaches the door where it is (up to 1.2 m wider); if it cannot, the door moves to the front's
  bay that lies in the hall. That is a change to the **outside**, so `plan()` returns it as edits (`outside`) with a
  sentence (`notes`), and the picture applies them. 2-storey NL houses: door moved in 6 of 30 semis, 12 of 30 detached.
- **Shops:** the road rule is "no corner inside the road and pavement" (3.0 m), not 3.5 m. A shop street now has 38
  (NL) and 33 (UK) shops on 300 m.
- **Bends:** a group's houses are tested against each other too; a group that bends into itself is left out whole.
- **Width:** no cell is skipped any more. A cell less than 1 m deep towards a wider neighbour is a jog in that
  neighbour's wall; a cell that runs further than 1 m is a wing, however thin. A right-angled outline at an angle is read
  in its own frame.
- **Roof:** checked on a 0.25 m raster (every sample of a part on the building; every sample of the building under
  exactly one part, 2 % slack).
- **Numbers:** a window must fit its storey with 0.25 m for the floor above, and its sill must be at most 1.8 m. The
  generator now draws window heights that fit (rules 3, new golden hashes); before, the drawing silently cut them off.
  Every outline corner must be a finite number. The overhang goes from 0 to 1 m. Porch, dormers, bay windows and
  extensions are checked against the walls they name.
- **Annex:** only along the longest back wall, and at least 2.5 m long. It is checked to stand against the house over its
  whole width. The coping has no overhang over a party line.
