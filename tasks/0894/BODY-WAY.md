# How a special body is made again (0894b; his OK on the mixer: 28 Dec 2026)

For the workers of 0894d – h. **Until 0894b is on `main`, merge `claude/nice-galileo-5cy35a` first** (it holds `_works.py`, the mixer, `Body.over` / `clear`; `main` of 28 Dec is in it). The tools are in `core/vehicles/bodies/_works.py` (look at its docstrings, then at `mixer.py`); add new ones at its end.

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

## What one sees different on real ones is a choice

His words on the mixer: "configurable: different drum looks, own logo, different paint scheme presets." So for every body:

- **Parts and looks of the body** = `Field`s in its `MODULE` (plain label, the standard first, a weight as often as it is seen). The vehicle page draws them by itself. What does not go together is refused with a sentence.
- **Paint** is never a field of the body: material `body` for all that is painted, and 0883k's schemes run over it (`tasks/0883/PAINT-API.md`). Give a piece `body` when a real one is sprayed in the customer's colour, a look of
  `core/vehicles/looks/` when it is not (steel, rubber, plastic). A look you miss = a line in a file of that folder (`works.py` holds dried concrete and worn steel); names of other files are taken.
- **Parts in a colour of their own** (built): a piece's `zone` 4 = `vessel` (drum, container), 5 = `second` (its second colour, frames, ribs), 6 = `works` (hopper, chute, tail). Say in the `MODULE`
  `painted={"vessel": "Container", …}`: the page then has a colour row for each. Two colours on one skin = cut the plate (`Bands`), never lay one on the other.
- **Ready paints** (built): `ready=(Ready(id, label, paint, {"field": value}), …)`, at least six; see `READY` in `mixer.py` and `refuse.py`.
- **Names and own logo**: `lettering.free` finds the largest flat painted rectangle; keep one free, or say it with `letters=lambda v: [["side", x0, x1, z0, z1, 0.0]]`. What is round or turns: `spots=lambda v: [Spot(…)]`
  and `logo_at=("drum", "tank")` (`core/vehicles/spots.py`). `gives=("low_tail",)`: the body hangs down behind the frame and has its own lamps and plate; "Rear" is then not offered as a place.
- `over=` metres it must reach past the last wheel; `check(v, lay)` = what does not go together, with a sentence and the fields to blame.
- Lamps, bars, guards, boxes on the truck are `extras/`, not yours. A body says what it brings along with `usual`.

## Looking at it

- `tools/body_paint_sheet.py --out <scratch> --body mixer` = every ready paint in the app's own materials; `"refuse ready=orange kit=Halmerick at=side,cab @rear"` = a name on it.
- `tools/truck_special_sheet.py --out <scratch> "mixer … @rear"`; close: `@cam=x,y,z,tx,ty,tz,lens` (body metres: x to the rear, y left, z above the frame). Three at once ~40 s.
- Put your picture beside the photo from the same side. Ten largest differences, three rounds; the **last by an agent that did not build it**, with the photos and eight renders.
  It found in one go what I no longer saw: the hood's shape, loose hose ends, a rib sticking through the chute.
- What gives a model away, by how often it happened: smooth where the real one is folded · a piece that ends in the air · a rib or plate through the skin it holds · two faces in
  one plane (black lines or triangles, also where two braces cross: keep 3 mm between them) · a ram's rod that ends without a fork and pin · too thick (rails, rims, seams) · one blank box where the real one has a lid, bolts and hoses · no air between things.

## Triangles

`count` per kind before you save anywhere. Close ≤ 80,000, Normal ≤ 9,000, Traffic ≤ 900. `Works.done` drops whole kinds of small pieces by itself; name in `b.keep` what
must stay. The big eaters were dried concrete, hoses, plates full of holes and chequer plate; not the shapes.

## Before the page

`tests/test_truck_bodies_special.py -k <id>` (size, height, wheels, lamps, triangles, every choice at every length), a test file of your own as `tests/test_truck_mixer.py`
(the sheet's numbers, both states, faces the right way round), the page as `make_page_b.py`: before and after, corners, side, close, at work, lengths, grey, every choice.
