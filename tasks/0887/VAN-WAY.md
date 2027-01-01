# The way a van is drawn (task 0887b) – for 0887c, d and i

Worked example: `fresing_render/core/vehicles/vans_new/large.py`. Tools: `core/vehicles/van_kit.py`. How a van type is handed to the frame: `tasks/0887/VAN-API.md` (0887a).

## The order that worked

1. **Get the maker's four-view drawing** (brochure PDF; the lines are vectors: read them as points in metres, x forward from the front axle, y left, z up). Beside it one photo from the front corner and one from the front. **None of it goes into the repository – links only.** `tasks/0887/REF-vans.md` has measured numbers too.
2. **`Form(...)` first, nothing else:** the outline from the side, the plan at three heights, the half width by height, the rear corner. Lay it over the drawing; stop only when it lies on the lines.
3. **Glass next.** Outline of the pane from the front (windscreen) or the side (doors), points straight from the drawing, `through()` for even curves. The bend comes from the form's plan, never from the outline.
4. **Pressings** (`Pressed`): `kick` = flares and the fold between them as ONE line; `crease` = a sharp fold with its hollow; `field` = a pressed panel; `ribs` for the roof.
5. **Pieces**: `s.cut` / `s.panel` (a piece with its edge turned in, a gap, dark behind it), `s.sunk` (a recess with walls), `s.inset` (a trim plate behind a cover), `s.pane` (glass, print, dots, rubber), `s.strip` / `bar` (mouldings).
6. **Measure** (`tools/van_measure.py`: a block of real numbers in `REAL`), **look** (`tools/van_sheet.py`), compare with the photo from the same camera, mend; three rounds, the last by somebody who did not build it.

## What makes it real, by how much it helped

- **The light runs along folds.** A soft side is the first thing that says "model". The fold through the handles: hollow 22 – 25 mm deep, sharp at the top. The flares: 28 mm out, foot sharp, crown round.
- **Corners start at nothing** (`Form` rounds with a power of 2.5, not a circle): else the shine breaks at every corner.
- **Glass you can look through**, black print round it, the frame standing 5 – 10 mm before it; seats, wheel and wall behind it.
- **A filled lamp**: cover, trim plate with an opening, ringed lenses deep in it, flat guides of light let into the trim. Never tubes in an empty box.
- **Handles** (`Sheet.handle`): bowl and grip of ONE width (ours 0.25 m), the grip on a hinge at one end, a lock in the other, rounded towards the hand, following the door's bend with room for four fingers behind it; the bowl is the door's own paint, its edge folded into the sheet. Never a bar wider than its hole.
- Mirrors: one closed housing, one flat arm, a foot. Hinges: a flat leaf, a pin, two bolts. Tyres: 88 sides or more, no pressed shoulder.

## Traps

- **A pressing must fade to nothing before it meets another face** (`smoothstep`, never an on/off condition such as `z > .95`): a step of 1 mm gives a bright shard. A prism in `scores` must not end inside the skin.
- `s.line(..., look)` meets the form, not the pieces. What is laid on a piece that stands out needs that much more.
- **Thinning ruins shine**: at Close-up the painted pieces with folds keep every point (`PRESSED`), black frames and prints give theirs. Bars of a few hundred triangles are never thinned.
- Traffic: outlines are simplified *before* they are cut (`cutter`), then thinned.
- The drawing shows the van laden: ours stands 50 mm higher on its springs (`ride`).
- `import bpy` before `fresing_render.core.vehicles`.

## Learned while mending the large van (part 2)

- **The lining runs behind the sheet at 26 and 42 mm.** Every recess deeper than that must be a hole in it: `Sheet.sunk` does this by itself (30 mm round it); a recess made another way adds itself to `Sheet.holes`. The lining is thinned tighter than other hidden things, else its edge creeps back into the recess. `tests/test_vans_new.py` looks out of every recess.
- **Cutting leaves slits a hair wide** where two pieces' points miss each other; rounded, they become bright hairlines and splinters. `sewn` closes them before the edges are turned in. Do not hide such a line with paint or a cover: look for the slit.
- **Dark triangles at a border** come from one normal shared over a fold: every piece keeps its own normals, and thinning never pulls a point over a fold (`turn`).
- **A flare grows out of the side**: widest over the wheel (ours 34 mm), its top runs into the fold, its foot into the sill; the lip round the wheel 45 – 50 mm wide. Check by cuts (y at ten heights, at ten places along the van), not by eye alone.
- **Traffic needs the folds as lines of its mesh** (`scores`), else they come out as blotches; with them a coarse sheet of 0.08 m shows folds, fields and flares at 9,000.
- **Further away (from 70 m) is not Traffic thinned once more**: `far_off(make, v)` draws the van again on the smooth sheet without pressings and joins it to one skin per colour. A design file gives it as `distant(v)`.
- **A light smudge beside a pressed edge** means there is no row of points on the flat beside it: the step's slope then colours a triangle a metre long. `field` puts one on each side of its edge; a pressing of your own needs the same. `smear` in `decimate` keeps the thinning from doing it again.
- Look at grey AND at the striped sky, all round, from 1.5 m, every size: each shows faults the other hides.

## Learned while making the medium and the electric van (0887c)

- **Say the nose's parts in one place** (`bumper_in`, `lamps_in`, `grille_in`, called by `front` and `face` with a `style`): the parts for the slots are then the same drawing with another style (`van_parts/_nose.shape`),
  so their joints fit by themselves on every size.
- **Compare a picture and the van at the same height**: a windscreen's corner measured 40 mm lower is 25 mm further out. Read the four corners of a pane from an enlarged piece of the drawing, not from the whole sheet.
  What stands out from the body (handles, mirrors, aerial) is no body width.
- **A part has 1,800 triangles at Normal.** Paint keeps its folds, so all thinning falls on the slats and tears them. Draw bars lean from the start there (seven points, four corners), let the paint give way early, and look
  at every part at Normal too: Close-up shows nothing of it.
- **What pokes out below**: boxes of the underside and the arches' liners must end 14 mm and more behind the sheet. Look from 0.3 m above the ground at all four corners.
- **A closed wheel** is made of two discs: from far away it is drawn once (`distant_wheels`).
- A van without an engine has no box under its nose; its belly is flat and black, its sill cover runs from arch to arch.
## Learned from the classic van (0887i): no drawing, only photos

- **The camera behind each photo can be worked out**: mark 15 – 25 points seen in several photos, let one calculation find the cameras and the points together, the wheelbase as the scale (rest 10 – 20 mm on the van). Render ours through the same camera and lay both on each other. **Leave widths free too**: one width taken from memory put a nose 5 cm out on each side.
- A photo shows the van as it stands: 0.7° nose-down is its springs, not its shape.
- **The corner of roof and side needs one radius along the whole van**: two radii meeting at the rear corner gave a crumpled strip.
- **Cut a door seam from the side it faces**: a seam on the side, cut from the front, comes out wavy.
- The first things that say "toy": wheels too plain, rubber too thick, lamps too big, wipers standing off the glass.

## Limits

| | the van itself | whole van | a wheel |
| --- | --- | --- | --- |
| Close-up | 145,000 | 200,000 | 9,000 |
| Normal | 48,500 (+ what is under it, about 1,500) | 60,000 | 2,200 |
| Traffic (25 – 70 m) | 9,000 | 12,000 | 500 |
| further away (70 – 250 m), `distant` | 1,000 | 1,500 | 90 |

Making one takes 45 – 60 s at Close-up, 25 – 30 s at Normal, 3 – 4 s at Traffic (4-core web machine).
