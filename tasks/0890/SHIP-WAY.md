# From photos to a big ship (for 0890c, d and e)

**Where the pieces are:** until 0890b is on `main`, `plain.py`, `steel_house.py`, `ship_parts/heavy_*.py`, `ship_looks.py` and `tools/ship_pictures.py` stand on the branch `claude/zen-fermi-65v24t` (`main` of 28 Dec is merged in). Merge that branch into yours first, and queue after it.
**The owner's OK (28 Dec 2026)** is on this look. What he still missed, so look at it before you show yours: ropes through the middle of their openings, never through the plate; a lifeboat and a crane with all their small parts; a bridge with things and people in it; large walls that are not bare.
**Configurable:** what differs between real ones is a `Field` with a plain name and a standard (the vehicles' page draws it by itself: `tasks/0836/PAGE.md`); paint and logo by `tasks/0883/PAINT-API.md`, parts that can be swapped by `tasks/0903/PARTS-API.md`; a choice that does not fit is refused with a sentence.

Read `SHIP-API.md` first, then `ship_parts/heavy_hull.py` and `heavy_house.py`. The frame does sizes, places and thinning; this note is about looks.

**The order that works**
1. A maker's sheet with side and top view gives the numbers; one good photo gives the look. Scale from one known size, check on a second.
2. Fit a camera to the photo: ten corners that are on both (stem, house corners, wing ends, deck edge aft) → place, aim, lens, roll. Seen from the other side? Mirror the photo, not the ship. `tools/ship_pictures.py --cam '{…}'` renders through it; lay the two under each other. The photo never goes into the repository.
3. Silhouette first (hull line, house blocks, wings, masts), then what stands in front of what, then the paint, then small things. Ten largest differences, change, again. Three rounds; the last list by someone who did not build her.
4. Look at grey before colour (`--shots grey,grey_house,grey_deck`), Close-up and `--level near`.
5. After every change of a part: nothing out of its room, no clash, at five lengths (a script of 15 s). Then `tests/test_ship_frame.py`.

**What made her large** (most effect first)
- **Plates.** `looks.SHIP` has the steel: `shell` (side with boot-top), `topside`, `belly`, `brow` (white bow), `upper` (house), `casing`, `laydeck`. Weld seams in rows of 2.3 – 2.9 m, upright seams 12 m apart and shifted, each plate a shade of its own, a slight sag between frames. Matt (roughness .5): a satin side looks like a toy.
- **Small signs at their real size.** Draught figures .28 m, thruster marks .8 m across, name 1.9 m high. Double size makes her half as long. Windows .52 x .74 m, rims 3 cm.
- **Rails, ladders, doors, bollards of people's size, very many of them.** They are units: drawn once, they cost nothing. Whatever repeats (a drum with its rope) becomes a `Unit`.
- **Wear by use**, not by noise: hard-edged squares where loads stood, more at one end; rust that runs from seams; clean plates between.
- **No bare wall behind a wing or beside a boat:** galleries, brackets, stairs, pipes, a cable tray, lamps.
- **What an independent look finds first** (0890d): a stern standing in the water with sharp corners; house and funnel as two loose towers; a door high up without a landing; windows at random on a new house; gear on the foredeck in one heap; a raised bow that ends in a cut.
- **Dark behind every opening**: rooms behind windows (`steel_house.Walls` cuts them and puts the room there), pipes with a dark inside, louvres with depth.

**The pieces to use again**: `steel_house.py` – `Walls` (windows, doors, louvres in one outline; `row(shut=…)` keeps windows clear of doors and boxes), `deck_plate`, `parapet`, `awning`, `stairs`, `pipes`, `cabinet`, `rooms_lit` (one lamp that lights the cabins from dusk). `heavy_hull.py` – `lettering` / `_name` (block letters that follow the side), `metres`, `decal`, `_anchors` with bolster, `_bulwark`, `_notches`. `heavy_gear.py` – `drum_winch`, `chain`, unit `rope_drum`.

**Normal is a drawing of its own.** Draw every shape with `plain.py` (`PL.slab`, `PL.cyl`, `PL.tube`, `PL.rbox`) and end a module with `PL.trimmed(Model(…))`: at Normal no small roundings, few sides, tiny things left out; Close-up is not touched. The automatic thinning must have nothing left to do: it crumples a hull and closes windows. A test counts it (`test_at_normal_nothing_large_is_thinned`); a large module says `normal=1.6`. What repeats at one size goes into a unit (window rims: 17,600 triangles became none).

**Ready to use on any ship** (0890b, second half)
- **Ropes to a quay:** `mooring.lines(layout, model, (distance, height), bollards, side)`; your hull says where its openings are: `fairleads(v)` -> `[mooring.Lead(…)]`, each with its bollards on deck. A rope that would touch anything is not given. `clearway(v)` = room no rope may hang in (over a ramp). Test: `tests/test_ship_ropes.py`.
- **Lifeboat** `ship_lifeboat.boat` (alone) / `on_davits`; **folding deck crane** `ship_crane.folding`; **inside of a bridge** `ship_bridge.room` with desks, chairs, screens and people; **walls that are not bare** `steel_house.dress`. The car carrier's house shows how the bridge of `heavy_house._bridge(at=…)` is used under another house.
- **A crane must be able to work:** its boom goes up, then round, through its whole range, and touches nothing (owner, 28 Dec: one lay under the bridge's wing, between its stays). Add your ship to `SHIPS` in `tests/test_ship_cranes.py`. The same for a ramp: `tests/test_ship_carrier.py` turns it from folded to lowered.
- **An opening in a flared bow:** the room behind it must slope with the plates (`car_hull._under`), or its floor comes out under the opening.

**Traps**
- Two faces in one plane show as a black strip or a black deck: let a wall end inside the deck plate (8 cm lower), draw a parapet as one strip.
- Over its limit at Close-up a shape is thinned as well: small stripes and figures fold into triangles first. Say `fine=…`, or make repeated things units.
- A hull part that the frame's rail or drive relies on is measured by `form(v)`: cut into the solid, never move the form.
- Two paints on one side: split the solid at the paint line, or triangles across it show both.
- The way round the bow for seams is `x - |y|`, not `x + y`; right at the stem leave upright seams out, they turn into arcs.
- A new material key only at the end of `KEYS` once that is on `main`: shapes are kept with the number of the key.
- A thing that stands on the free deck belongs to `stands`, never to the deck: a load would stand in it.
- Text that finds no plate under one corner is left out whole: give `_name` a second and third place.
- Picture tool: its sea, foam and quay are for the page only.

**Numbers**: whole ship 12 s at Close-up, 8 s at Normal, 2 s at Light; one picture 20 – 60 s on 4 cores. Budgets per part: `ship_frame.BUDGET`.
