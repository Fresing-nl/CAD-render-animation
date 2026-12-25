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
- **Handles**: a bar over a *black* bowl showing above and under it; the bowl is cut before the door.
- Mirrors: one closed housing, one flat arm, a foot. Hinges: a flat leaf, a pin, two bolts. Tyres: 88 sides or more, no pressed shoulder.

## Traps

- **A pressing must fade to nothing before it meets another face** (`smoothstep`, never an on/off condition such as `z > .95`): a step of 1 mm gives a bright shard. A prism in `scores` must not end inside the skin.
- `s.line(..., look)` meets the form, not the pieces. What is laid on a piece that stands out needs that much more.
- **Thinning ruins shine**: at Close-up the painted pieces with folds keep every point (`PRESSED`), black frames and prints give theirs. Bars of a few hundred triangles are never thinned.
- Traffic: outlines are simplified *before* they are cut (`cutter`), then thinned.
- The drawing shows the van laden: ours stands 50 mm higher on its springs (`ride`).
- `import bpy` before `fresing_render.core.vehicles`.

## Limits

Close-up 200,000 · Normal 60,000 · Traffic 6,000 triangles for the whole van (`CLOSE`, `NEAR`, `LIGHT`). Making one takes 20 – 60 s at Close-up and Normal, 4 – 8 s at Traffic (4-core web machine).
