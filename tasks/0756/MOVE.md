# Moving a building by hand – study 0756 part A (for 0630b)

*Written 16 Dec 2026 by the worker session of study 0756. It is a study: nothing here is on `main` as app code. The
prototype is on the branch `claude/cad-render-animation-0756-c4mk4r`: `fresing_render/core/site_move.py` (snaps, typed
numbers, what goes along, the outline), `fresing_render/blender/ops_maker_move.py` (the drag tool),
`tests/test_site_move_0756.py` (15 tests), `tasks/0756/ui_trial_move.py` (the drag tried in the real app),
`tasks/0756/measure_move.py` (costs in Blender as a module). 0630b takes from it with `git show origin/<branch>:<file>`;
never merge the branch.*

## In short

- **Gesture: take hold of the building itself and drag it.** No button first. Pointing at a building shows its outline and
  the line "Press and drag to move the Store"; press, drag, let go. **R** turns it 15° while dragging (Shift+R back,
  R then a number = that many degrees), it **catches** on neighbours, yards and the road, **Ctrl** = no catching, a
  number + Enter = exactly that far, **Esc** puts it back, the release is **one undo step**. A click without dragging
  picks it: then a **turn handle** and the page's fields Place X / Y and Turn.
- **What follows the mouse: a light form drawn by the tool – never the real objects, never the ground.** Measured in the
  real app (below): moving the real objects makes Blender redraw every window at every step (about 4 x the time of the
  outline, even in a small project); the outline costs the same at 171 and at 25,000 objects. Walls, aprons, ground,
  plants and roads are made once, at the release (0.15–0.4 s in the real app).
- **30 pictures a second:** the tool's own work per mouse step is **0.07–0.27 ms** in the real app (under 1 % of a
  picture at 30 a second). What limits the rate is Blender drawing the view: on the web machine (4 cores, no graphics
  card, software drawing) **88 ms** a picture of this view with a small project, **145–170 ms** with 25,000 objects – so
  11.7 pictures a second at best there. On a graphics card a picture of this view is expected to take a few ms: 30 a
  second is an expectation for the owner's PC, to be confirmed there (a PC-check line, below).

## 1. The gesture – compared

"This store 6 m to the left and a quarter turn":

| Way | What the user does | Clicks / keys | Time (estimate*) | Found without the guide? |
| --- | --- | --- | --- | --- |
| **A. Grab and drag** (tried in the real app) | press on the store, drag 6 m (the line shows "5.81 m · 8 m from the Hall"), R × 6 (or R 9 0), let go | 1 drag + 6 keys (or 3) | ~5 s | yes for the move (outline + words under the mouse); the turn needs the help line ("R turns it") |
| **B. Click, then handles** | click the store, drag its move arrows, drag its turn ring a quarter round | 1 click + 2 drags | ~7 s | yes – the handles show what can be done |
| **C. A Move button first** | Move on the page, click the store, move, click; Turn on the page, drag, click | 4–5 clicks + 2 moves | ~9 s | yes, but slow, and the page is far from the building |

\* Estimates by the keystroke-level model (a point 1.1 s, a key 0.28 s, a decision 1.35 s), not measured with a person.
What WAS tried in the real app: A, end to end (`tasks/0756/ui_trial_move.py`): hover → press → 40 mouse steps → 6 × R →
release – the store stood 5.81 m to the left (caught at a whole-metre gap to the hall) and turned 90°, one undo step;
pictures `img/move_big0_2_hover.jpg` … `_5_after.jpg`.

**Proposed: A and B together** (as the app's chess-piece feel and as discoverable as a handle):
1. In the maker's view, with no other tool running, **pointing at a building** draws its outline (orange) and says
   "Press and drag to move the Store · click to pick it" on the help line; the mouse pointer becomes a hand.
2. **Press and drag** = A. **Click** = it is picked: a **turn ring** at its corner (drag round: 15° steps, catches a
   neighbour's / the road's direction), move arrows on its sides, and the page shows Place X / Y and Turn as typed
   fields (in the user's units) and Level.
3. The same in the **Workshop tab** (plan from above – today it has no whole-building move: a press on a corner still
   drags the corner, a press inside a room or on a wall drags the building), the **Outdoor tab** (3D, the floor point is
   the ray onto the building's level, then onto the terrain), the **Map view** (from above, like the Workshop tab), and
   for an **imported house** (one building whose walls come from its model: it is moved as one object – see 5).

## 2. Smooth at once – what follows the pointer

Measured in the **real app** (Blender 5.2.3 under xvfb on the web machine, 4 cores, software drawing; the test mill +
a 160 × 160 m terrain at 0.5 m + three buildings; the store dragged 6 m in 40 steps, each step only after the picture
of the step before was drawn):

| What follows the mouse | Objects in the file | Pictures a second | Step → picture | Tool's own step | Release |
| --- | --- | --- | --- | --- | --- |
| the real building (its 19 objects moved) | 171 | 2.8 | 354 ms | 0.23 ms | 0.15 s |
| the real building | 11,171 | 2.4 | 416 ms | 0.21 ms | 0.17 s |
| the real building | 25,171 | 1.8 | 551 ms | 0.23 ms | 0.41 s |
| **the outline only (the tool draws it)** | 25,171 | **11.7** | **85 ms** | **0.07 ms** | 0.19 s |
| (one picture of the view, nothing changed) | 171 / 25,171 | – | 88 / 145–170 ms | – | – |

(The 25,000 objects are a stand-in for a big model: small boxes, 20 copies per shape. Files: `trial_*.json`.)

In **Blender as a module** (no drawing; `measure_move.py`, `move_numbers_*.json`), per mouse step:

| Per step | 0 extra objects | 11,000 | 25,000 |
| --- | --- | --- | --- |
| today's path: move + walls + aprons + terrain stamp + dirty tiles (0630a) | 123 ms (8 / s) | 254 ms | 582 ms |
| the real building's objects moved + Blender's update | 0.3 ms | 25 ms | 89 ms |
| the outline worked out | < 0.01 ms | < 0.01 ms | < 0.01 ms |
| the release (once) | 0.15 s | 0.74 s | 1.6 s |
| one mesh changed anywhere + Blender's update (a tile, a wall, a door) | 1 ms | 92–97 ms | ~300 ms |

**Why the outline:** the profile of the real-building drag (`trial_prof.json`): 0.85 s of Python in 40 steps, most of
it the help line's text; the rest of the 13 s was Blender drawing BOTH windows and the side panel at every step – moving
objects tags every view of the scene. The outline tags only the maker's view. And a mesh changed during the drag costs
~0.1–0.3 s a step with a big model (Blender's own update), so nothing is made while the mouse moves.

**Proposed (0630b):**
- **Follows the mouse:** the building's **light form** drawn by the tool's draw handler: its outer faces as a
  translucent box up to the eaves (a line where the roof starts), every outside door as a gap with a short bar out, each
  apron's outline, a cross at its middle, the distance and turn beside it; red when it overlaps another building or
  leaves the terrain. One GPU batch made at the press (a few hundred triangles), moved by a matrix uniform: no scene
  change, so the cost is the same with any model. The real building stays where it was, dimmed by nothing – it is the
  "where it was" reference until the release.
- **Waits for the release:** walls, roof, doors (their joints), aprons, the level fit, the ground stamp, plants (they
  follow the tiles), the road ends at its doors, cranes. One `move_building` + one `rebuild(changes(level=…))` + one
  `sync` – then one undo step (0565's rule: the tool lets keys pass, so it pushes a step after the change and has no
  UNDO flag).
- **The release on a big model:** 0.15–0.4 s in the real app here. Show "Putting the store down …" on the help line
  for that moment. Make nothing new: doors are moved in place (0622's change rules), aprons and stamps rewritten in
  place, so no object is made or removed – that keeps Blender's relations (CLAUDE.md 8: 1.7 s at 25k for a new object).
- **PC check line (0630b):** `outdoor.move_building` – drag the test site's store 6 m in 40 steps with the mouse
  simulated, report the pictures per second and the release time (`ctx.metric`); the owner's PC shows whether 30 a
  second holds. A Heavy line with the 25k stand-in.

## 3. Snapping that helps (`core/site_move.py`, tested)

Along the building's own two axes, each on its own, the nearest catch within 12 pixels (the same on screen at every zoom):

| Catch | Rule | Words on the help line |
| --- | --- | --- |
| walls in line | an outer face continues a neighbour's face or a yard's edge (parallel within 1°) | "in line with the Hall" |
| a set distance | facing walls of two buildings a whole number of metres apart, at least 1 m, for neighbours within 15 m | "8 m from the Hall" |
| the road | a face along the road, a whole number of metres from its edge, within 25 m of a road | "4 m from road 1" |
| the turn | 15° steps from where it was; within 4° of a neighbour's or the road's direction it takes that | "square to the Hall" / "along road 1" |
| yard edges | as walls in line | "in line with the yard y1" |

- **Ctrl** held: nothing catches (the app's rule for every tool).
- **Typed while dragging** (`typed`): "6" = 6 m along the drag, "-6; 0" = a shift x; y, "R 90" = a turn – in the user's
  units (`core/units.read`: "20 ft" works). Shown on the help line as it is typed; Enter puts it down.
- A guide line (dashed) is drawn along the face it caught on.

## 4. What goes along, what stays (`site_move.along`)

| Thing | Goes along? | When |
| --- | --- | --- |
| walls, roof, floor, doors, windows, columns, steel, mezzanines, floor markings, lamps | yes | the outline at once; made at the release |
| aprons at its doors | yes | outline at once; made at the release |
| cranes on its runways | yes | at the release (0623's hold) |
| things inside it (a machine, props, lead items) | yes when they stand in it | at the release |
| the ground under the new place | fitted again (cut ≈ fill, 0630a) | at the release |
| the ground where it stood | comes back as the user made it – **proved bit for bit** (`test_moved_there_and_back…`, `test_the_ground_it_left…`) | at the release |
| plants | where it stood they come back, under it they give way (the terrain's `keep`) – bit for bit | at the release |
| a road that ends at one of its aprons | its last point follows the apron's far edge (0629 F4) | at the release |
| other roads, yards, water, other buildings | stay | – |

**The machine's building** (level 0 – the machine's floor): **the machine goes along** with its building (its model's
root is moved; its own motion is relative to the root) and its floor stays at 0 m: the ground is dug and filled to it,
not it to the ground. On the screen while dragging: "The machine's building: the machine goes along · its floor stays at
0 m · the ground is fitted to it" (with the deepest cut or fill when it is over 1 m). After the release the terrain's pad follows the machine (0627b).
Owner's question 1 (★ this way).

**Exceptions found (named, not fixed in the study):**
- A building dropped **on a road** flattens the road's ground under it (building 80 > road 30), but the road's ribbon
  (0629b's mesh) still runs through it: 0630b says it in words ("The store stands on road 1") and 0629c may cut the
  ribbon there. Moved away, the road's ground comes back bit for bit (tested).
- A building dropped **in water**: the pond's stamp is under the building's (pond < building): its floor stands on a
  levelled pad in the pond and the water surface mesh still covers the pad's edge – say it in words ("The store stands
  in pond 1"); piles at the water are part B's question.
- **Trees** are never moved: under the new place they give way, where it stood they grow again exactly as before.

## 5. Several at once, copy, undo, the other views

- **Several:** Shift+click adds a building to the picked ones; dragging any of them moves all as one (one outline each,
  snaps from the one under the mouse). One undo step.
- **Copy while dragging:** **Alt** held at the release puts a copy there and leaves the building where it was ("+ copy"
  on the help line). (Ctrl stays "no catching", as in every maker tool.)
- **Esc** while dragging: the outline goes, nothing changed, no undo step. **Ctrl+Z** while dragging is swallowed; after
  the release it takes the whole move back (walls, ground, plants – one step). Tried in the real app: the release
  (one undo step pushed); Esc and Ctrl+Z are in the prototype but were not pressed in the trial.
- **Workshop tab:** the same tool is the default of the Pick tool (press inside a room or on a wall = the building; on a
  corner = the corner, as today).
- **Map view:** from above, the same outline; the release the same.
- **An imported house** (house-scene format): one building, moved and turned as one object with its own stamp; the
  outline is its footprint.
- **Many map buildings** (0636: hundreds to thousands): only the one under the mouse is a workshop building; map
  buildings are "mass" (part B 8) – moving one turns it into a workshop building first, or is not offered (owner's
  question in the pick page).

## 6. What 0630b should take in at once

1. The gesture A + B in its Buildings step and the Workshop tab's Pick tool (no Move button first).
2. The outline that follows the mouse (draw handler, no scene change) and everything made once at the release.
3. `core/site_move.py`'s snaps and `typed` (with its tests) – put into `core/workshop_site.py` or a file of its own.
4. The machine's building: goes along, floor stays at 0 (unless the owner picks otherwise).
5. Words: what caught, distance and turn beside the mouse; the machine's line; "stands on road 1 / in pond 1".
6. The PC-check line with the pictures per second.

Later pieces (not 0630b): several at once and copy (small, after 0630b), the Map view (with 0627b's Map), part B's
foundations, neighbours and the line at the wall.
