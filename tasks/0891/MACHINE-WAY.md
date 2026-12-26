# How to make a machine that is taken for a real one (task 0891b, for 0891c – g)

The owner likes the first one (25 Dec 2026): `forklift_diesel`. Page: `tasks/0891_page/b/index.html` on branch `claude/blissful-goodall-75q6rt`. **Start from that branch** (commit `b008c1a2c` or newer; merge it) and from
0891a's / h's (`MACHINE-API.md` = how a piece gets into the frame). This page = how it is drawn. Colour, name, badge and face are our own; **links, never a picture or drawing of a maker in this public repository.**

1. **Choose one real machine per size** with a data sheet that has a side and a top or rear view, and 6 – 10 photos (corner, rear, cab door, mast). Links and sizes → `tasks/0891/REF-<kind>.md`, each number marked measured or from the sheet.
2. **Read the outlines from the sheet** scaled by its own wheelbase, height and width (good to ± 5 mm): side, front, rear, glass. Put them in the look's table; `tools/machine_measure.py <id>` says how far ours is off. Within 20 mm, glass within 30.
3. **Draw the big skin first**, as one body (`hull()`), and cut covers, counterweight and sills from it: then they lie flush and the gaps are even (4 – 6 mm). Smooth lines: `tasks/0885/SMOOTH.md`.
4. **What makes it real is depth**, every time: glass 12 – 30 mm behind its frame, a rubber seal, door gap with a dark inside, lamps with a cup, a rail inside a rail, plate edges that show their thickness, bolts where something is bolted.
   Then what a user looks for: chains on their wheels, hoses that begin and end in a fitting, cylinders with eyes and pins, step, handles, mirrors, a belt, pedals, data plate, a filler cap, the driver's view.
5. **Black is not one black:** paint (`blackpaint`), plastic, rubber, vinyl, chassis, dark gaps – at least five side by side. Castings a little rough, sheet not.
6. **What moves is a piece with a hinge, limits and a plain name**; look at both ends and half way (`--pose lift=1`). Nothing may hang loose or run through another piece.
7. **Pictures, three rounds at least:** `tools/machine_sheet.py <id> --shots corner,rear,mast,door,weight --out <folder>` (900 px, 10 samples ≈ 10 s a picture; `--grey`, `--dusk`, `--level near`) beside the photo from the same place. Write the ten
   largest differences, mend them, again. The last round by a helper that did not build it: it found ten on the forklift that its maker no longer saw (hoses ending in the air, torn mirrors, tyres like gear wheels).
8. **Smooth check** at Close-up and Normal, nothing left that is not named; triangles ≤ 200,000 / 60,000 / 6,000 / 300. Working on one group: `machine(id, "close", only="weight")` – seconds instead of a minute.
9. **Page for the owner:** `tools/machine_page.py` – before and after, corners, close pictures, poses, grey, the tables, links, a tick and a remark per part. Look at it at 390 px wide.

**Tools in `machine_kit.py`** (docstrings say how): `ext meet less join` → `cast` · `slab sheet turned` · `faired soft ease` · `pane_in` (glass, seal, print) · `tyre leaf_chain hose ram bolt letters` · `hit against` = where a line meets the skin, and a frame to set a lamp or cover on it.
**What cost the most time:** a body drawn from arcs (bumps, drawn twice); triangles spent where nobody looks; full pictures rendered to judge one corner (use `--only`-like groups and close shots).
