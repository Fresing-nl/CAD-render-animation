# From photographs and sizes to a train (task 0905b; for 0905c, d, 0907b, c)

The look the owner said yes to on 28 Dec 2026 ("Looks good"): the goods locomotive, page `tasks/0905_page/b/`. **Start from `claude/great-noether-tznltb`** until 0905b is on `main` (merge its later pushes). The second one, the container wagon, is on it too.
Read `TRAIN-API.md` first (places, limits, how a module is written), then `trains/body_box.py` and `trains/cab_box.py`. Sizes of the first two: `REF-looks.md`.

## The order that works

1. **Sizes first, as tables.** Overall sizes from a data sheet or a dimensioned drawing. What has none is measured in a photograph from the side with a long lens, scaled by two known sizes (wheel, distance of the axles): good to about 50 mm; say so. x, z from the rail's top.
2. **Write the check before the shape:** `SIZES` (name, mm, D drawing / P photograph, allowed) and `STEPS` (how far one surface lies behind another, at least) for your vehicle as in `tests/train_measure.py`. It says in seconds what is off.
3. **The whole outline in plain blocks,** a grey picture from the corner beside the photograph, camera fitted. Go on only when the proportions are right: no detail mends a roof that is 80 mm too high.
4. **Pieces before and behind each other**, never one skin with lines on it. Everything has thickness, a gap round it, something dark or real behind it.
5. Bogies, then the two ends, then the roof, then under the floor, then writing. In this order the eye finds the next largest fault each time.
6. **Grey picture after every piece** (`--grey`): what cannot be told apart in grey needs depth, not colour.
7. Level Normal and Traffic, then the tests, then someone who did not build it.

## Which tool for what

| For | Take | Where it was used |
| --- | --- | --- |
| a painted body with bends in two directions: cab, nose | `cab_kit.Body` + `Shell` (curves from tables, panels cut out with a rolled edge) | `cab_box.py` |
| anything with one cross-section: side wall, roof hatch, sole bar | `machine_kit.slab(name, mat, outline, FRONT / SIDE / TOP, from, to, edge, holes=)` | `body_box.py` |
| castings: hook, axle box, bogie frame's corner | `machine_kit.cast` of `ext`, `rod`, `join(r=)`, `less` | `end_screw.py`, `gear_loco.py` |
| round parts: wheel, buffer, insulator, tank | `machine_kit._revolved`, `turned`, `kit.revolve` | all |
| pipes, hoses, rails, springs | `kit.tube(..., spline=)`, `machine_kit.hose`, `clip` | `end_screw.py`, `gear_loco.py` |
| panes | `machine_kit.pane_in` (rubber, black border, thick glass) | `cab_box.py` |
| bolts, hinges, pins, rams | `machine_kit.bolt`, `hinge`, `pin`, `ram` | all |

`trains/_look.py`: put `@drawn` on the module's function and draw with `s = Look(v, LIMITS["body"], zone)`: `s.put(…)`, `s.both(…)` (also on the other side), `s.close(…)` (only at Close-up), `s.boxes` (the far shape), `return s.ready()`.
It thins by itself to the limits, by how far a shape is off, the same for all. Names in `KEEP` are thinned last: put in what one sees bend at once (grille, frames, contact strips), few of them. **Better than thinning: draw less at Normal** (`v.pick(close, normal, traffic)`, no rounded edges under 5 mm).
Materials: `core/vehicles/looks/trains.py` and `machine_kit.py`; a new one is a line there. Never one with a colour of its own for what the user should paint: that is `body`.

**Zones:** the cabs' painted sheets are zone 0, the body between them zone 1. The paint schemes tell "front in another colour" from it.

## What made it look real

- **The bogie is not a mirror image:** one long damper to an arm on the body, one upright on its foot, a brake disc with its bolts, sand pipes before the wheel, gear and motor cases that close the daylight between the wheels.
- **The wheel:** tread bright and narrow, rim face rusty brown, disc brown and matt, a ring on the axle's cover.
- **Buffers:** head 25 mm thick or more, a smear of grease with no edge, sleeve in two steps, bolts of the plate. **The coupling hangs in its place**, bow parked, hoses unequal: two hang free, two are hung up; red and yellow taps large enough to see.
- **The roof:** hatches in sections with clamps, one line of insulators that ends somewhere at both ends, pantograph with one tapered tube, not a lattice; its knee over the cab.
- **Under the floor no two boxes alike:** other depth, height, lid; one with pipes, cables that go into the frame.
- **Dark behind glass is wrong:** light walls, a blind half down, seats.
- **Colour:** nothing is copper-red or pure black; steel under a train is brown-grey. Dirt .15 in the pictures.
- **A long wall is not empty** (owner, 28 Dec): joints between the sheets, a slight wave, a row of small covers, an air grille, a mark in the middle, small writing under the cab window. Three ready looks, plain among them.

## What fooled the eye

- A window corner with too few points looks bent: 200 and more round one pane at Close-up.
- A straight thing that thinning turned into a slightly crooked one shows at 20 m (grille blades, wipers, handrails). Handrails: 8 sides are enough, never fewer.
- Two surfaces in one plane flicker or show a black triangle where a pocket ends: let one stand 2 mm back, close pockets all round.
- Writing at Normal: strokes fall apart first. Keep the number, drop the small print.

## What can be chosen (the owner's rule for all vehicles, 28 Dec: "configurable")

What one sees different on real ones is a `Field` with a plain name and a standard, in the module that draws it; the page (0836g) then shows it by itself. What does not go together is refused with a sentence. Nothing beside these ways:

| | How |
| --- | --- |
| **Paint schemes** | 0883k's `paint` (`tasks/0883/PAINT-API.md`): `body` and the right zone, nothing else. What suits a train: `paint.RAIL` (twelve) |
| **Typed text** (number, name, owner's mark) | the vehicle's: `says=("number", "name", "mark")` on your `Body` or `Head`, and the choices are there. In the shape an empty strip, `s.put(words.strip("number", .105, 1.62, (x, y, z), (0, 1, 0)))` = letters 0.105 m high, at most 1.62 wide, looking to the left (`on=` for a bent face, as in `cab_box.py`). A thing's own (a container's number): a `Text("number", …)` field of the module and a strip with the source `"own"` or `"mark"`. The text stands on the vehicle, not in the shape: forty numbers cost one shape |
| **Mark on the side** (Fr, own logo, a word, nothing) | `s.logo += [(side, x, z, width, height, y)]` and `"mark"` in `says` |
| **Parts** (lamps, buffers or automatic coupling, plough, pantographs) | another module for the same role, or a field of the module; both exist in `TRAIN-API.md` |
| **Sides, covers, grilles** | a field of the body with ready looks (`body_side`), not one switch per cover |
| **Dirt, lamps on** | there for every vehicle; nothing to do |

A list of at least six fields a user would look for on your vehicle goes on your page. No railway company's colours, mark or number: `FR`, invented names, numbers that begin with 905.

## Checks

- `~/venv/bin/python tools/train_sheet.py <design> --shots corner,side,face,cab,bogie_near,coupling,roof,under --out <dir>`: `--grey`, `--dusk`, `--level near|light`, `--only head`, `--cam "x,y,z x,y,z mm shape"`, `--set '{"body_side": "grille"}'`. 50 s a picture at 1100 px on 4 cores; two at once at most.
- `tests/test_train_looks.py` takes every size and step from the tables, and holds the outline of Normal and Traffic beside Close-up. Then `test_train_frame.py` and `test_train_note.py`.
- **A reviewer who did not build it**, with the photographs and your pictures: "the ten largest differences, largest first; what is drawn wrongly; would you take it for real at 5 m, at 20 m?" That list on the locomotive found what 30 of our own pictures had not (report 0905b).
- No picture, drawing or badge of a maker in the repository: links only.

## The second one: what the wagon taught (28 Dec)

- **One photograph from the side is worth ten sizes.** Our frame had all published sizes right and looked like a flat car: the real one is three times as deep between the bogies, with one long soft bend. No table says so.
- **Things that hold something stand where it is held.** Our pins stood at even distances; `body_wagon.corners` works out every row of containers that fits and puts a pin under every foot. A test loads the wagon in nine ways.
- **Bogies are nearly black**, also under a coloured wagon; springs tight, nearly a solid drum; the frame between the axles hangs in one bend (`gear_goods.py`: use it for every goods wagon with two bogies).
- **Two surfaces in one plane** where two bars of a door frame crossed gave black squares: end one bar at the other.
- **A new wagon looks like a toy.** Pictures with `--dirt .35 --paint '{"scheme": "one", "c1": "#5A2A22", "wear": "worn"}'`.
- Lamps, the grille and number strips are never thinned (`_look.KEEP`, `KEEP_CLOSE`): a lamp with eight corners shows at 5 m.
- Ready for you: `end_auto` (`auto`, `both`), `gear_goods`, `body_wagon.pins / brake / steps`, `containers.py` (20, 30, 40, 45 ft).

## What it cost

Locomotive: 296,800 triangles close by, 56,200 at Normal, 3,200 in traffic. A shape is made once, afterwards read from the disk. Container wagon with a 40 ft and a 20 ft container: 118,000 · 28,000 · 1,200.
