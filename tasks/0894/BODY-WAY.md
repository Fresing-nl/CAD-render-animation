# How a special body is made again (0894b; draft until the owner's OK on the mixer)

For the workers of 0894d – g. The tools are in `core/vehicles/bodies/_works.py` (look at its docstrings, then at `mixer.py`); add new ones at its end.

## The order that worked

1. **Numbers first.** Take the maker's drawing out of the sheet that `REF-special.md` names (keep it in your scratch folder, never in the repository). Find its scale from two
   printed sizes, and read the *places* of everything off it: where the axis lies, where plates end, how high each edge is. Put them in one function `shape(v)`; everything else
   is worked out from it, in the drawing's own coordinates (the mixer's `D(…)`, `Z(…)` turn them into ours), so one can check it against the drawing at any time.
2. **Real steps.** `SIZES` = the maker's sizes. A longer body is another real size (thicker, flatter, more parts), never the same one stretched.
3. **How is it made?** Ask it of every piece: rolled, folded, pressed, a box beam, bent tube, a casting, a bought part. Use the tool that makes it that way. The mixer's hood
   was "a nice bowl" for two rounds; it became right the moment it was folded from flat plates.
4. **What hangs on what.** Each piece ends on another one. A hose starts and ends in a fitting; a plate stands on a gusset; an arm ends with a lid.
5. **Moving parts** with `move` (nested), pivots at real pins, limits, plain names. Look at both states.
6. **Wear last**, where it runs: `crust(where=…, run=3–4)` gives streaks along the flow. Round patches read as camouflage paint. Thin (4 mm), small and few outside.

## Looking at it

- `tools/truck_special_sheet.py --out <scratch> "mixer … @rear"`; close: `@cam=x,y,z,tx,ty,tz,lens` (body metres: x to the rear, y left, z above the frame). Three at once ~40 s.
- Put your picture beside the photo from the same side. Ten largest differences, three rounds; the **last by an agent that did not build it**, with the photos and eight renders.
  It found in one go what I no longer saw: the hood's shape, loose hose ends, a rib sticking through the chute.
- What gives a model away, by how often it happened: smooth where the real one is folded · a piece that ends in the air · a rib or plate through the skin it holds · two faces in
  one plane (black lines: keep 3 mm between them) · too thick (rails, rims, seams) · one blank box where the real one has a lid, bolts and hoses · no air between things.

## Triangles

`count` per kind before you save anywhere. Close ≤ 80,000, Normal ≤ 9,000, Traffic ≤ 900. `Works.done` drops whole kinds of small pieces by itself; name in `b.keep` what
must stay. The big eaters were dried concrete, hoses, plates full of holes and chequer plate; not the shapes.

## Before the page

`tests/test_truck_bodies_special.py -k <id>` (size, height, wheels, lamps, triangles, every choice at every length), a test file of your own as `tests/test_truck_mixer.py`
(the sheet's numbers, both states, faces the right way round), the page as `make_page_b.py`: before and after, corners, side, close, at work, lengths, grey, every choice.
