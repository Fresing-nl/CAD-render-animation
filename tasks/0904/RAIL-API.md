# RAIL-API – railway tracks without Blender (task 0904a)

For 0904b (rails, sleepers, bed drawn), 0904c (drawing them in the app), 0904d (turnouts that move), 0904f (beside the track),
0905 (trains), 0906 (real railways) and 0907 (work on the track). The code is on 0904a's branch until it has merged:
`core/rail_types.py` tables · `rail_line.py` the line · `rail_net.py` the net · `rail_points.py` what lies in a turnout ·
`rail_make.py` yards, crossovers, loops, heights · `rail_fit.py` a line from a map's points · `rail_bed.py` the terrain stamp.
**It looks right; it is no design tool.** The tables' numbers come from `REF-track.md`; each row says how sure they are.

SI and radians; x, y, z in the world. **+ = to the left** of the direction of travel, everywhere (bend `k` = 1/radius, offset,
cant). Two exceptions, as they are written beside a real track: **speed km/h, cant mm**. All in NumPy, no Blender, the
same numbers on every computer.

## In one example

```python
from fresing_render.core import rail_net as N, rail_make as M

net = N.Net("NL", (N.Track("t1", ((0, 0), (300, 0), (600, 120)), use="side"),))   # the points are the corners
net, turnout, siding = M.branch(net, "t1", 60.0, ((250, -20), (450, -20)), use="yard")
text = N.to_text(net)                                   # THE ONE thing to save; N.from_text(text) == net
w = N.work(net)                                         # everything worked out (0.2 s for a ten-track yard)
for p in w.problems: print(p.words, p.x, p.y)           # said, never blocked
here = w.tracks["t1"].at(np.arange(0, 100, 0.6))        # .mid .ahead .left .up .left_rail .right_rail .k .slope .cant
way = w.route(N.Place("t1", 0), N.Place(siding, 150, 0))
way.sets                                                # [(metre of the way, turnout, drive, position)]
way.at(12.5)                                            # the same as a track's .at, as the train sees it
```

## The choices (saved) – `Net(country, tracks, points)`, `Track`, `Points`

Frozen; change with `net.put(track_or_points)` (same id = in its place), `dataclasses.replace`, `net.without(id)`,
`net.free_id("t")`. Ids: any text without `: . /`; `name` is what the user reads. A meaningless setting raises `RailError`
in words; something that only does not fit is a `Problem`.

`Track`: `points` corners (x, y) · `radii`, `transitions` ((before, after) or one number), `cants` per corner, 0 / None = the
app chooses · `use` (a row of `USES`) · `type` ("" = the country's usual one: a guess) · `speed` (0 = the use's) · `start` / `end`
· `closed` · `beside` = (track, metres to its left[, from, to]; from > to = it runs the other way) · `heights` ((metre, z), …) of the lower
rail's top, one per metre · `name`.

**A ring** (`closed`, or `beside` a whole ring) has no ends: any metre is right, below 0 or past its length it goes on round;
`w.tracks[id].closed`. A turnout may lie over the place where it begins.

`start` / `end`: "" free · `"w1"` a turnout (`"w1:left"` / `"w1:right"` at a wye or three-way) · `"d1"` a turntable · `"t2.end"`,
`"t2.start"` goes on from another track. **With a joined end the first point is not that end**: a track from a turnout begins
at its beginning (metre 0 = where the blades' front joint lies), runs through the turnout, then to its points.

`Points(id, row, on, m, way, hand, other, set)`: a turnout lies **on** a track, which goes straight on through it. `m` = the
metre where it begins, `way` 1 = a train to higher metres meets the blades first, `hand` as that train sees it. On a bent
track the same row is the curved turnout. A crossing or slip: `on` + `other`, `m` = near where they cross. `set` = how its two
drives stand (0 … 1; 0 = straight on; a wye 0 = left; a turntable: the number of the track it stands at).

Rows: `RT.POINTS` (`shape` simple | wye | three_way | diamond | single_slip | double_slip | table | traverser | derailer |
buffer), `RT.usual_points(use, country)`; `RT.LATER` = what has no row yet. A buffer: `Points("b1", "buffer", "t3")` = at the end
(`way=-1`: at the start).

## Worked out – `w = N.work(net)`

- `w.tracks[id]` → `Laid`: `.length .gauge .apart` (between the rail heads' middles) `.rail .sleeper .type .use .speed .lead`
  (metres of it inside the turnout at its start, end) `.bends`; `.at(m)` → `Where` (arrays; any shape of `m`), `.height(m)` →
  (lower rail's top, slope), `.cant(m)`; `.line` = its `Line` in plan.
- `Where`: `.mid` between the rail heads on their tops, `.left_rail .right_rail` the heads' middles, unit vectors `.ahead .left
  .up`. A leaning track turns about its lower rail.
- **Ids with "/" are the app's own short tracks**: `"x1/1"`, `"x1/2"` a slip's inner bends, `"d1/0"` … a turntable's bridge as it
  stands for each track. A train drives over them; 0904b draws no sleepers for them, `gear` has a slip's rails.
- A turntable's tracks must end at one height; else it is said ("height").
- `w.problems` → `Problem(kind, track, m, x, y, value, limit, words)`; kinds: bend, room, slope, rounding, turnout, overlap,
  close, under, cross, height, cant, s_bend, end.
- `w.nodes[id]` → `Node`: `.shape .row .track .m .m2` (where it begins and ends on its track) `.way .time` (s its drives take).
- `w.gear(id)` → `Gear`: `ways` name → (track, metre where it begins, ±1, its line, …) – "main", "left" / "right", at a crossing "a",
  "b", "1", "2" –, `blades`, `frogs`, `checks`, `sleepers` (x, y, direction, length: until the ways lie a sleeper's length apart),
  `machine` (x, y, direction). `RP.blade_line(gear, blade, position, gauge)` = the running edge of a
  blade at any position 0 … 1, `RP.blade_open(blade, metres, position)` = how far it stands off there.

- **`w.own_sleepers(id)` = the metres of a track where its own sleepers lie**, those of its turnouts left out: draw these and
  every gear's, and each track has one under it everywhere.

**Which drive does what** (`needs`, `sets`): simple: drive 0 at 1 = to the branch. Three-way: drive 0 = left, 1 = right. Slip:
drive 0 = the blades where `on` begins, 1 = where it ends; both 0 = straight across, both 1 = change over.

## Driving

- `w.move(Place(track, m, way), metres, stand=None)` → (place, metres it could not go, turnouts that stood wrong). Below 0 =
  backwards, still looking the same way. A turnout entered from its rear standing wrong is driven through and named.
  `stand` = {(turnout, drive): position}, `w.stands()` = as saved.
- `w.route(a, b, turn_back=None, avoid=())` → `Route` or None. `turn_back` = metres to run past a turnout before the train may
  change direction (its length); None = it never does. `b.way` 0 = either. A place past a track's end: None.
- `Route`: `.length .legs .sets .stops` ((metre, turntable, from, to): stand still there) `.turns` (metres where it changes
  direction) `.stand()` · `.at(s)` for any metres, also below 0 and past the end (where the train's rear stands before it
  starts) · `.places(s)`. **A wagon = two or more `at` on one route**; a film is a list of `s` per frame: a jump needs nothing.
- After a change of direction the train's rear leads: `.at` looks the way the leg runs.

## Making

`rail_make`: `branch(net, on, m, points, row="", way=0, use="")` · `crossover(net, a, b, m, way)` · `scissors(net, a, b, m)` ·
`passing(net, on, m0, m1, side)` = a loop · `yard(net, on, m, tracks, length, side, both=)` · `edit(net, id, points=…)` keeps the turnouts
on it where they lay in the world · `fit_heights(net, ground, only)`: `ground(x, y)` → heights; the heights become choices.
A branch begins with the height and slope of the track it leaves, tracks within 6 m of each other get the same heights; each
change of slope has room for its rounding. What stays too steep then (a yard off a main track that climbs) is said.
Each gives (new net, the ids it made). Pass a `Worked` instead of a `Net` where you have one: it saves the work.

`rail_fit.fit(points, within=1.5, use="side", speed=0, closed=None)` → `Fit`: `.points .radii .transitions .closed` for a `Track`
(for 0906), `.off .mean` (m, how far the map's points lie from it), `.ok` (none farther than `within`), `.line`. The fewest bends
it finds; the same points give the same line. **1 – 1.5 s per km: run it in a thread or a helper program**, one call per track; `stop=` a function that says True ends it
(`rail_fit.Stopped`).
A map drawn far more wildly than `within` gives its best line with `ok` False.

## In the ground

`rail_bed.put(terrain, net)` lays all tracks into the terrain as ONE stamp ("rails"): dam or cutting, the ballast's shape, gravel
painted, plants kept off; again after a change – only the changed tracks' boxes are worked out again. The ballast's own mesh
near the camera is 0904b's. `rail_make.lift(laid)` = from the ground to the rails' top. `rail_bed.take_out(terrain)`. Settings:
`sink` how much lower the ballast is made (room for its own mesh), `fill` / `cut` the slopes, `open` = ((track, from, to), …)
metres that touch no ground (a bridge, a tunnel; where a track runs 5.5 m or more over another it opens by itself). The stamp
comes after roads and rivers (order 36): **a level crossing needs a stamp of its own above it** (0904f). A turntable's pit is dug since 0904d (`rail_bed.tables`).
`wide` = ((track, from, to, side, metres beside its middle), …): level ground under a platform (task 0904f2); `blender/rail_side.level_ground` sets it, nobody else.

## Changed late (26 Dec 2026) – for a branch that started from 0904a's before that

Merge `claude/youthful-hawking-tzkctz` (from `7894f729f` on) once more, then: the French kinds are called `france_main` / `france_side` ·
a ring has no ends (`Laid.closed`, `Laid.within`, `Line.on`) · `route` past a track's end = None · `fit(stop=)` · a lean that changes
too quickly, tracks too close beside a turnout and a turntable's tracks at two heights are said · a corner the app chooses may
get a wider bend than before, so that nobody is pushed aside at the track's speed · a branch begins with its track's slope.

## Not there yet

Two gauges parting (`RT.LATER`; gauntlet track, expansion joints and moving frogs came with 0904d: `POINTS-API.md`); the gauge widened in tight bends; the long
sleepers of a crossover and a scissors crossing are each turnout's own, so in the middle some lie over each other: draw one of
two nearer than 0.3 m. Two tracks do not move apart in tight bends (0.1 – 0.3 m really).
