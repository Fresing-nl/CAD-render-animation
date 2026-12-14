# 0602 → 0603 / 0604: the wrap path (one plain result per sling round a part)

Task 0602 (W1, the core) works out where a sling lies round a part; **0603 draws it** (shapes + look) and **0604 puts it
in the app**. This file is the hand-over: the shape of the result, fixed before the code. 0603 never imports
`core/lifting_wrap.py` in its tests – it builds hand-made paths of this shape (the dict form below).

Code: `fresing_render/core/lifting_wrap.py` – `WrapPath` (dataclass), `WrapPath.data()` → the dict form,
`WrapPath.from_data(d)` ← it. Units: **metres, degrees**. Nothing of it is stored in a project: it is worked out again
from the end's choices (part, spot, turn, hitch, wraps, choke place, pads) and the sling above it.

## Frames

- `points`, `normal`, `side`, the choke and the corners are in the **load's rest frame**: the coordinates the part's
  mesh, the clicked spot and the load's CoG are given in when the wrap is worked out (`lifting_hang`'s "world
  coordinates of the body at rest"). The wrap rides with the part: draw it once in the part's coordinates.
- `pose` (4 × 4) maps rest → hanging world (the hang solver's `Hang.poses[i]` of the load the part belongs to).
- `tops[i].point` is the top end in the **hanging world** (the crane hook, a shackle's bow, a spreader's hook);
  `tops[i].point_rest` is the same point seen in the rest frame (= inverse(pose) @ point). The path's own top points
  equal `point_rest`: only the legs (the `leg` stretches) change when the load moves on a lift path.

## The line

`points` (n × 3) is the sling's **middle line** – for an endless round sling the middle of its two strands, for a web
sling the middle of the band, for a chain the line through the links' centres. On the part it follows the part's
section grown by half the sling's loaded `thickness` (so the sling's face touches the part, never cuts in).

| Hitch | Order of `points` |
| --- | --- |
| **choke** | `points[0]` = the eye / bight / chain hook **at the choke point** → round the part (`on_part`) → back to the choke point (`choke.index_through`, the line passes through there) → straight up the standing part → the last point = the top (`tops[0]`) |
| **basket** | `points[0]` = the top of the first leg (`tops[0]`) → down → round under the part → up → the last point = the top of the second leg (`tops[1]`; one hook: the same point) |
| **wraps = 2** | one more full turn round the part, beside the first: the turn is shifted along the part's axis by `lay_width × 1.1` (a helix), never through itself. A choke's extra turn comes before it passes through; a basket's lies under the part between its legs |

Per point (all n × 3 unit vectors, or n booleans):

| Field | What |
| --- | --- |
| `on_part` | True where the sling bears on the part (the band lies flat on it here) |
| `normal` | on the part: **the part's outward normal** at that point (the band's face lies square to it); off the part: the band's face direction carried on smoothly (square to the line) |
| `side` | across the band: on the part the part's axis at the spot (the plane's normal), in the free run kept square to the line. An endless round sling's two strands lie at `± strand_width / 2` along `side`; a web sling's band spans `± strand_width / 2` |

`stretches`: a list of `{"what", "first", "last"}` (indices into `points`, both included, in order, covering the line):

| `what` | |
| --- | --- |
| `on_part` | bearing on the part |
| `free` | in the air between two bearing stretches or from the part to the choke point (no load straight along it) |
| `leg` | the straight leg from the part (a tangent point or the choke point) up to a top |

## The sling

| Field | Round sling (EN 1492-2) | Web sling (EN 1492-1) | Chain (grade 8 / 10) |
| --- | --- | --- | --- |
| `kind` | `round_sling` | `web_sling` | `chain` |
| `strands` | **2** (the endless loop, doubled) | 1 | 1 |
| `strand_width` | one strand flattened where it bears | the band's width | the link's outside width (3.35 d) |
| `lay_width` | both strands side by side (2 × strand width) | the band's width | the link's outside width |
| `thickness` | one strand's loaded thickness on the part | the webbing's thickness | the link's outside width (alternate links stand up) |
| `diameter` | one strand's round diameter in free air (rounds up off the part) | 0 | the chain's d |
| `length` | effective length, bearing point to bearing point | eye to eye (bearing points) | top to choke hook |
| `wll` | straight WLL, kg | | |
| `colour` | EN 1492-2 colour by WLL (`lifting_gear.ROUND_COLOURS`) | the same code (EN 1492-1) | "" |

Where each size comes from: the task report of 0602 (sources named; planning numbers marked).

## The ends

`tops`: one entry (choke) or two (basket), in the order of the line (`points[0]` side first for a basket):

| Field | |
| --- | --- |
| `role` | `bight` (a round sling's loop over a hook / shackle), `eye` (a web sling's sewn eye), `link` (a chain's top: its master link or the hook above) |
| `target` | the kind of the node it hangs on: `crane_hook`, `hoist_hook`, `hook`, `shackle`, `master_link`, `quad_set`, `spreader` (a spreader's hook / padeye), `fixed_point` |
| `node` | that node's id in the set (graph) |
| `point` | the top in the hanging world (m) |
| `point_rest` | the same in the rest frame |
| `index` | its index in `points` (0 or n − 1) |

`choke` (None for a basket):

| Field | |
| --- | --- |
| `point` | the choke point (rest frame) |
| `index_eye` | 0 – where the eye / bight / chain hook sits |
| `index_through` | where the line comes back and passes through it, turning up to the hook |
| `passes` | **which end passes through which**: `bight_through_bight` (round sling: one bight through the other), `band_through_eye` (web sling: the band through its own eye), `hook_on_chain` (chain: the end's choke hook hooked back on the chain) |
| `angle` | the choke angle, degrees (120 = natural; below 120 derated, ASME B30.9) |
| `natural` | True when it sits where the three pulls balance (put "towards the hook") |
| `slid` | degrees it slid round from where it was put (0 when friction held it) |
| `lean` | degrees the standing part leans along the part (0 = in the sling's plane). **The drawing twists the choke by it; the core keeps the path in the plane** |

`corners`: the section's edges the sling lies on – `{"at", "radius", "turn", "sharp", "padded"}` (`at` rest frame; radius
m; turn degrees; `sharp`: rounder than the sling is thick → False; `padded`: the end's "Pads on the edges" is ticked and
the edge is sharp – 0603 draws a plain pad there).

`plane`: `{"origin", "axis", "e1", "e2"}` – the clicked spot, the plane's normal (the part's axis, turned by the end's
turn), across and up in the plane.

`lean` (degrees, the largest of the legs), `rating` (`{"wll", "factor", "words", "checks": [[status, text], …]}`; status
`ok` / `amber` / `red`), `notes` (plain sentences).

## The dict form (`WrapPath.data()`)

```json
{"end": "n9", "name": "A", "kind": "round_sling", "hitch": "choke", "wraps": 1,
 "strands": 2, "strand_width": 0.06, "lay_width": 0.12, "thickness": 0.012, "diameter": 0.04, "length": 4.0,
 "wll": 2000.0, "colour": "green",
 "points": [[x, y, z], ...], "normal": [[...], ...], "side": [[...], ...], "on_part": [true, ...],
 "stretches": [{"what": "on_part", "first": 0, "last": 61}, {"what": "leg", "first": 61, "last": 62}],
 "tops": [{"role": "bight", "target": "crane_hook", "node": "n1", "point": [..], "point_rest": [..], "index": 62}],
 "choke": {"point": [..], "index_eye": 0, "index_through": 61, "passes": "bight_through_bight", "angle": 120.0,
           "natural": true, "slid": 0.0, "lean": 0.0},
 "corners": [{"at": [..], "radius": 0.305, "turn": 360.0, "sharp": false, "padded": false}],
 "plane": {"origin": [..], "axis": [..], "e1": [..], "e2": [..]},
 "pose": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
 "lean": 0.0, "rating": {"wll": 1600.0, "factor": 0.8, "words": "...", "checks": []}, "notes": []}
```

Plain lists and numbers only (JSON-safe). The sizes in the example are placeholders – take the real ones from
`lifting_wrap.sling_of` / the report.
