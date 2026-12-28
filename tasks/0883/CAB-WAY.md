# From a drawing to a cab (for 0883c and d)

Read `cabs/long_round.py`, then `cabs/site.py`: the second took a tenth of the time of the first because everything below was known.

**The order that works**
1. Maker's drawing, front and side. Scale it by two printed sizes. Write tables: front line `(z, x)` in the middle, half width, back wall, roof, screen, door, windows, arch, lamps. x = 0 at the front axle, z = 0 on the road.
2. Put the tables in `tools/cab_measure.py` (`SIZES`, `STEPS`) **before** building. It says in 10 s what is off by more than 30 mm.
3. `Body` = the core: screen, doors, sides, roof, back. Below the screen it stands 40 – 80 mm **behind** the real front and is dark.
4. Every front piece is a block of its own before it: `B.piece(low, top, back, front line)` + `c.shell(...)`: the hatch (goes with the cab), the bumper and the steps (`fixed=True`, stay on the frame).
5. In each block cut the small things first (lamp, mouth, pockets), the big panel last: what is cut is taken away from what follows. `lift=` moves a piece out or in: that is the step in depth.
6. Behind every opening something dark or real: `mesh`, `across`, `upright`, `radiator`, `backing`.
7. `c.suspension(...)`, `c.back_wall(...)`, `c.inside(...)`, mounts, `c.done(...)`.
8. Look: `tools/cab_sheet.py shots <kind> --grey --shots corner,face`. If the pieces are not told apart in grey, no paint will help.

**What fooled the eye**
- One skin with holes looks like a toy however exact its outline is. Pieces with 10 – 30 mm between their surfaces made the difference, not more triangles.
- Paint between screen and grille needs a break: a band, a notch, a tray round the grille.
- Bumper corners that bulge look like a toy: small radius (≤ 20 mm) at the top edge, two pieces above each other.
- A crease is a bend 35 mm wide with extra lines through it (`FOLDS`). Thinning must keep those lines: `tol` ≤ 0.0011.
- Panes 10 – 14 mm behind the skin, in a black border; the whole pane, border included, is what a drawing shows.
- The black band (`COWL`, `HEADER`) must reach round the corner to the door joint.

**Traps**
- A block's core must not be deeper than the block, or its corner folds over itself and shows a black slit. Check: no triangle's normal against the field's (the test does it).
- `s2` cutters reach only the outer 0.55 m of each side; for something right through use `cutter(..., SIDE, -1.7, 1.7)`.
- `sheet()` functions return `(3, u, v)`.
- A clear cover hides everything in a grey picture: the tool leaves it out.

**Numbers**: a cab takes 5 – 8 s to make at Close-up, 10 – 13 s at Normal, Traffic and Distant each (thinning). Made once, then read from the disk by 0883a's frame.

**The tools**: `cab_sheet.py shots` (any place, `--grey --bare --pose tilt=1,hatch=1 --level --dusk --choice axles=8x4`), `cab_sheet.py round` (grey and a striped sky from 1.5 m), `cab_sheet.py film` (as large as a film shows it), `cab_outline.py kind:size` (how far the far levels are off), `cab_measure.py` (tables, cuts), `cab_sheet.py page --out …` (all pictures and the page; only what is missing).
- An edge rounded to less than ~20 mm must lie on the true shape (`onto`, `_true` in `cab_kit.py`); smoothing alone leaves it wavy. A pressing never runs over such an edge: it folds (`shield(ends=, to=)`).
- Let `test_nothing_of_the_cab_goes_through_the_frames_parts` run after every change of bumper, hatch or pivot: tilting and springing find what no picture shows.

## Part 2: edges, and the cab from far away

**Looking for rough places.** Grey pictures hide a bump, a striped sky shows it: `cab_sheet.py round <kind> --size … --level close|near`, twelve places all round. A kink in a stripe = a bump; a wedge of another
stripe = a wrong triangle; a stripe that jumps at a joint is right. Look at **every size and at Normal too**: most faults were made by the thinning, not by the drawing.
- Smoothness is in the **normals**: they are worked out from the shape, evened over the sheet, and only a real crease of 20 – 35 degrees stays (`even`, `evened`, `shaded`).
- **Thin by how far the shape is really off, never by a share of its triangles.** A share takes corners from small parts (a seat of 12 triangles, a pane without its corner, step wells of splinters).
  `coarse.ladder` makes ever coarser versions and measures each; `pick` takes the one that is within the tolerance; `cab_kit.fewer` (Normal) and `far_off` (Traffic, Distant) look for the ONE tolerance at which the whole cab fits its limit.
- The exception: a painted sheet with pressed lines keeps `decimate` + `evened`; the measured way put dents beside the lines, because a dent of 2 mm is within tolerance and still shows in the paint.
- Left and right are worked out once (`coarse.once`): draw the left, mirror it.

**From far away.** Limits: Traffic (`light`) 6,500 triangles, Distant 900. Nothing to draw for it: the same parts are thinned, and what nobody sees is dropped (`UNDER`, `HIDDEN`, `DISTANT`).
- What shows at 25 – 70 m is the outline and the horizon in the paint, in that order. Crooked reflections on a door give Traffic away before any corner does: `shaded` spreads the normals evenly over a sheet of few triangles.
- A dark joint needs its dark seal behind it (`FAIRING SEAL`), else a slit of sky shows.
- What stands out by itself (air intake, mirrors, beacons) keeps its corners whatever the others need: `far_off`, `most`. What is black or thin may be off more (`COARSE`), so that doors and windows get the triangles.
- Distant only: the cab's sheet has no holes any more (`coarse.closed`): a window is a dark field of the side itself, one line round it instead of two rims; flaps are gone, handle and louvres are dark fields. That halved the
  triangles of a side and took the bent window corners away. Its reflections are made even near each point (`shaded(around=)`), because there the sheet goes round the whole cab.
- **Look at 70 m beside Normal at 70 m,** not beside the old one, and once at 14 m from both sides: what is wrong there shows as a kink at 70.

**Checks that found what no picture showed** (all in `tests/test_vehicle_cabs*.py`; a new cab gets them by itself, by its `CAB =` line):
- `cab_outline.worst`: how far the outline of a far level is off, per side, and which part.
- `cab_outline.slits`: rays past the edge of a pane that land inside the cab.
- The steered wheel, 50 degrees each way, with the widest tyre of the truck, against steps, bumper, springs and linings. The step box and the springs behind the day cab had to move for it.

**Into the frame:** `MODULE = Cab("<id>", …, lambda v: cab_kit.as_module("<id>", v, size), seam=…, gives=…)`, see the ends of both files. Roof markers and position lamps must stand within 400 mm of the vehicle's side (UN R48); the frame's test says so.

## Task 0883c: two more, with slots from the start

- **Slots are read off the shape, not typed in:** `cab_kit.front_slot(Q, name, outline, ys, zs, back, out)` and `side_slot(...)` take zero, bow and lean from the piece the part lies on. Move the bumper and its slot follows.
  Every slot names what of the cab stands in it (`drawn`); `slots.check_type` and `check_part` say what is wrong in words. An outline becomes a hole in every other bumper: few corners.
- **Parts that fit several cabs** are drawn on `cab_parts/_shaped.py` `Face`: plates, strips, bars, nets and wells in the slot's own (across, up, out); the bow of the cab comes in at the end. A bumper that goes round the corners needs a slot with
  `back=` and the tag "wrap". Dipped lamps go outside, main beams inside: UN R48 wants the dipped one within 400 mm of the side.
- **Four doors:** `rear_doors` after `c.door`, `rear_linings` after `c.inside`. Look at them open: they were never made in the tests until a picture was.
- **Manifold's triangulation fills a hole now and then** when it lies near the edge, on one side only (the steel bumper went over the left lamp, all checks green): `_shaped._filled` compares the area. Compare left and right of every new part.
- **A small cab wants small wheels:** give the steered-wheel test its own tyres (`tests/test_vehicle_cabs_near.py`), and a door edge that ends above the arch wants a black sill under it, or a strip of paint shows behind the flare.
- **At dusk** the pictures' scene has no clock: `cab_sheet.py --dusk` now switches dipped beam and small lamps on by hand; before, only the daytime lamps showed.
- **Open doors, open lid (`cab_kit.doorways`, `behind_hatch`, `intake_bellows`):** `c.inside` leaves a black wall in the doorway. `doorways`, last before `c.done`, opens it and gives floor edge, sill, tread, handles and a real door lining. 0883b's two cabs
  do not call it yet. The lid's names are ("HATCH", "GRILLE", "BADGE"): the corners stay on the cab, the badge goes along.
- **A lamp's cover is one face.** Two faces of glass behind each other go black when one looks along them: the far lamp was an empty plate.
