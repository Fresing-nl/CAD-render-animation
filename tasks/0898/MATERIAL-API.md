# Material in a bed, bucket or drum – how a vehicle names its inside, and what the numbers do

Task 0898a. **Section 1 is for whoever makes a vehicle or a machine that carries something** (0893c, 0894, 0891f, h): what to
write on which part, today. Sections 2 – 6 are for 0898b, which brings it into the app. No Blender in any of it, nothing in the
app yet. **The code is on `main` when 0898a is merged; until then write the text of section 1 as shown (branch
`claude/awesome-carson-k4htxs` has it to try).** **It looks right; it is no calculation of weight, forces or flow.**

## 1. A bed, bucket, hopper, drum or tank is one text on a part

```python
from fresing_render.core import carried_marks as cm                      # no Blender needed
tailgate = cm.lid([(0, -1.15, 0), (0, 1.15, 0), (0, 1.15, 1.2), (0, -1.15, 1.2)], "bottom", by="Tailgate", full=45)
ob[cm.MARK] = cm.mark("BED", lids=[tailgate], usual="Wet sand")
```

- `cm.MARK` = `"fr_holds"`: a custom property on **the part that IS the bed** (the shell the material lies in), not on the
  truck. What moves that part – a joint, a drive, the ship – carries the material along. Several shells = several marks.
- All places are in **that part's own coordinates, metres**. The text is a choice in the vehicle's model; nothing moves
  because of it.
- The inside is **found from the part's own shape**. That works for any mesh, open or closed, thin sheets or solid walls, when:
  - the walls and the floor are in **that one part** (a floor that is another part = a bed without a floor: join them), and
    gaps are no wider than about 3 % of its longest side;
  - every opening that a flap, slide or door shuts has a `lid` (below). An open top needs none.
- When you know the inside as numbers it is quicker and exact: `inside=("bed", dict(length=5.4, width=2.3, height=1.2))`.
  Makers: `bed` (x = 0 at the tailgate, forward to `length`, floor at z = 0, middle at y = 0; `front`, `rear`, `gate`), `trough` (an
  open line of x, z points and a width: bucket, skip), `hopper` (`top`, `bottom`, `height`, `box`), `turned` (x, radius points: drum,
  round tank;
  `close`). They must lie in the part's own axes.

| Kind | Also say |
| --- | --- |
| `BED` tipper, skip, trailer | a `lid` for the tailgate and for each side board that opens |
| `BUCKET` excavator, wheel loader | nothing; `up=None` when it is not drawn standing level (its open side is then found) |
| `GRAB` clamshell | one part for its inside (both shells shut), a `lid` over the split below, `by` = a shell |
| `HOPPER` silo, spreader, finisher | a `lid` over the hole below; `always=True` when nothing shuts it |
| `DRUM` mixer | needs an opening. `axis`, `at` = a point on it, `mouth` = a point near its opening, `out` = 1 when it empties turning right-handed about `axis`, else -1. Blades inside do no harm |
| `TANK` closed all round | a `lid` for a drain or a hatch when it has one |

**A lid:** its corners in order; `opens` = `"bottom"` (a tailgate that hangs from its top, a slide pulled up), `"top"` (a side board
let down), `"side"` (doors); a hole in the floor opens by its share, whatever you say. `by` = the name of the part that shuts it,
`full` = how far that part moves until it is wide open (degrees or metres; 0 = its whole joint).

**Check it** in your test: `c = cm.container(ob[cm.MARK], verts, tris)`; `c.shape.level` and `c.shape.heaped` = m3 that go in. A bed
without a floor raises `carried.NoInside` with a sentence that says so.

**Materials** (`carried.KINDS`): Dry sand · Wet sand · Clay · Gravel · Mud · Rubble · Grain · Wood chips · Snow · Rubbish · Asphalt · Fresh
concrete · Water.

## 2. A film

```python
from fresing_render.core import carried, soil
truck = carried.Container(carried.bed(5.4, 2.3, 1.2), "Wet sand")        # full=0.5 or m3=4: there is something in it at the start
scoop = carried.Container(bucket_shape, digs=(0,))                       # it is filled by tool 0 of the ground
live = carried.Ground(soil.Field("Wet sand", cell=0.05), [soil.Tool(verts, tris, cell=0.05)])
world = carried.World([scoop, truck], [carried.Source("Gravel", width=0.8, speed=2.0)], ground=live)
film = carried.Film(world, path)                                         # path[k] = one carried.Frame per picture
film.work(k)                                                             # or work(k, 0.03): stops after 30 ms, False = call it again
```

`Frame(bodies, gates, tools, sources)`: a 4 x 4 world matrix (no scale) per container, `None` = hidden (it stays as it was and catches
nothing); per container
how far each lid is open, 0 … 1; the tools' matrices; per source `(matrix or point, loose m3 a second)`, `None` = off. A source throws
along its matrix's x. `Source(into=n)` fills container n without falling (a hose in a tank; a rate under 0 sucks it empty; a closed tank
takes
no more than goes in). From above, water also goes in through an open lid in the roof, and runs over there when it is full.

- **Played, jumped to, gone back to: the same to the last bit.** `film.change(path)` keeps what comes before the first changed
  picture. States every 5 pictures; past `limit_mb` every second one goes.
- `ground=None`: it lands on `floor` (a height, or a function of x, y arrays) as heaps of its own, `world.heaps[kind]`, each a `Ground`
  (= a `soil.Sim`: draw it as 0861b draws the live ground).
- The `Ground` steps inside `World.step`; do not step it yourself. **A bucket's tool** is the bucket's mesh; its `takes` is set by the
  world: a bucket takes while it goes mouth first and has room, a grab while it is open; what one deep cut brings too much falls back.
- **Walls count:** what falls or is thrown against a container's side or roof does not go through; from inside it drops there, from outside
  it falls off. Only the marked parts are walls: a cab or a chassis is none.

## 3. How much

The books are kept in **firm** m3 (soil before it was dug), as in `soil.py`; what one sees is **loose**: `container.volume` (it swells
10 – 30 %
when dug, shakes down again a little when carried). `container.holds` = what goes in, heaped; `world.parts()` = where it all is, firm;
`world.error()` =
lost or won so far, 0 but for rounding.

## 4. What to draw

| | |
| --- | --- |
| `container.surface(closed=False)` | points (its own axes: place it with `container.place` – for a drum that is **not** the part's matrix), faces of 4 corners, height over the floor per point; `None` = empty. Other points in every picture. `closed=True`: with sides and underside, for water or a render through glass |
| `world.streams()` | per container and side it runs over: `at`, `across`, `wide`, `thick`, `speed`, `much`, `born` per picture it left in. A gap in `born` = it stopped for a moment: draw two pieces |
| `world.wet` | where water landed in the last 5 s: arrays x, y, z, firm m3, when |
| `kind.lumps`, `kind.dust` | size of its lumps (m), how much dust |

`tasks/0898/make_sheet.py` draws all of it (`sheet.jpg`).

## 5. What it does not do

- **One material per container.** Another one on top: from then on it counts as what there is most of.
- On the live ground everything but water becomes that ground's soil (rubble tipped on clay is clay). Water runs off: no puddles.
- Heaps of different kinds on a floor do not lift each other; the highest is what one sees.
- Material does not push the machine, and a part that moves through the material in a bed does not stir it.
- A tank in the form of a ring is refused (it looks like a bed without its floor); give it as numbers or as two halves.
- Water is pressed out of an open hatch it stands over; sand and the like leave a tank through its hatch only when it is turned well over.
- At most 50 containers in one world. A truck being filled takes 1.6 – 4.3 ms a picture on the web machine (0.3 – 1 m³/s); the live
  ground comes on top (`soil.py`'s own 2 – 30 ms while a bucket digs).
- A container that jumps (more than 1.5 m or its own size in one picture) takes its material along without a jolt.

## 6. The inside by itself

`carried_shape.Shape(verts, tris, up=(0, 0, 1), lids=[(verts, tris), …], cell=None, name=…)`: `.level`, `.heaped` (m3, sides 1 : 2),
`.volume(slope)`, `.mouth`,
`.lids` (boxes). Finding one takes 0.02 – 0.2 s (web machine): once per part, not per picture; copies share it.
