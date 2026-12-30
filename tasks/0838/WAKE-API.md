# The wake's core – hand-over note (0838a, `fresing_render/core/wake.py`)

For 0838b – d (the sea draws it), 0839a / d (vessels that sail) and 0844 (the web page). Plain NumPy, no Blender.
Units everywhere: metres, seconds, m/s, radians; knots only where the name says so.

## In one minute

```python
from fresing_render.core import wake

hull = wake.Hull(length=119.84, hb=13.5,                    # waterline length, HALF beam
                 props=((5.5, 6.5, 3.4), (5.5, -6.5, 3.4)), # ahead of the transom, to port, diameter
                 foam_fade=4.0, trail=1.0)                  # the sea's Foam fade (s); the slider Trail 0 … 2

# a vessel that sails (0839): the hull's MIDDLE, one value a frame
tr = wake.track(t, x, y, psi, u, v, current=(cx, cy))
# or "Ahead": she stands at (x, y) in the scene and the water passes, at keyed speeds
tr = wake.ahead(key_times, key_knots, heading=0.0, x=0.0, y=0.0, current=(to_bow, to_port))

p = wake.passages(tr, hull, folder=cache_folder)            # at Build – or at every move of the Speed slider
f = wake.fields(p, x, y, t, hull, load=0.8)                 # f["foam"], f["slick"], … at places in the scene
```

## The track (0839 delivers this)

| Array | Meaning |
| --- | --- |
| `t` | seconds, going on; uneven steps are fine, one point is too; a point given twice counts once |
| `x`, `y` | the hull's middle in the scene (over the ground) |
| `psi` | where the bow points, from +x turning to +y; may pass ±π |
| `u`, `v` | speed **through the water**, to the bow and to **port**. Astern: `u` < 0. Leave both out: worked out from the places |
| `current` | (x, y) m/s in the scene: one pair, or two arrays |

Refused with `wake.WakeError` (a `ValueError`, plain words, ready to show): a value that is not a number, times that go
back, two places at one time, lists of different length, places and speeds that do not belong together (a forgotten
current). A straight piece between two points is sailed evenly: give one point a frame.

**The first frame:** faster than 0.5 kn there = she was already sailing. Her trail then reaches back as long as Trail
asks (`p.lead_s`: 15 min at 100 %), straight on her first course. Slower = it grows out of the stern.

**The trail point** is the middle of the transom, ahead and astern. Going sideways it moves to her middle (from 10° to 45° off
the bow or stern line), and the trail starts as wide as the hull is seen from her direction through the water. Her direction is the mean of 10 s, so
a vessel that holds her place does not swing about with every shake; below 0.5 kn she keeps the one she had and swings
over to the next while she lies still, in no less than 10 s. `way_at` is the way of the **trail point**: turning on the
spot adds way, though her middle stays put.

## `Passages`

| | |
| --- | --- |
| `kind` | `"STILL"`: nothing to draw · `"STRAIGHT"`: one course, one speed – closed form, **no picture** · `"MAP"` |
| `reach` | beyond this distance every field is 0 (150 m; more for a hull that goes sideways) |
| `way_at(t)` | the way sailed, 0 at the first frame: **the one new keyed number** |
| `knots_at(t)` | speed through the water now |
| `shift_at(t)` | (x, y): place in the scene + this = place **in the water's frame**, where the map lies still. (0, 0) for a vessel that sails without a current; minus current x time with one; for "Ahead" the way sailed, along the course (so the same keyed number) |
| `read(x, y, layer)` | places in the water's frame → `d, T, s, U, beam, lead` |
| `layers` | `("last",)`, or `("last", "first")` when she comes back near her own way |

**STRAIGHT**, with (`x0`, `y0`) the trail point at `t0` in the water's frame, `course` and `U`:
`r = p − (x0, y0)`; `s = r · c`; `d = c × r`; `T = t0 + s / U`. In the frame of the vessel that is simply `xs` = metres
behind the stern along the course, `d` = metres off it, `age = xs / U`: nothing to key, so a slider works live.
`wake.passages(wake.ahead([0], [knots]), hull)` gives it for one speed.

## The numbers of one place

| | Meaning |
| --- | --- |
| `d` | distance to the trail, port of the way she went + (going astern: port of that way, so the hull's starboard) |
| `T` | when the trail point passed; `age = t − T` (< 0: not yet) |
| `s` | the way sailed there; `xs = way_at(t) − s` = metres behind the trail point along the way |
| `U` | her speed through the water there and then |
| `beam` | half the trail's width at its start (straight ahead: `hb`) |
| `lead` | from the trail point to her leading end (ahead: her length; astern: 0). Her waves start there: `kelvin(xs + lead, d, …)` |

## The map (`p.map`)

- Pictures `(H, W, 4)`, 32-bit, row 0 at the bottom, `texel` metres a point (2; coarser only past 8192 points a side or
  4 million in all).
  `last` and (only with two layers) `first`: **R d · G T · B s · A U**. `wide` (only when the width changes along the way): **R beam,
  G lead of `last` · B beam, A lead of `first`**; without it `map.beam` / `map.lead` hold everywhere.
- The picture is turned by `angle`: `a = x cos + y sin − x0`, `b = y cos − x sin − y0` (x, y in the water's frame), then
  `uv = (a / (W·texel), b / (H·texel))`. Linear, Extend, Non-Color, alpha "Channel Packed", half precision off.
- **Read it twice: Linear and Closest.** Where the two `d` differ by more than 1 x `texel`, take **all** numbers from Closest
  (that layer's part of `wide` too). Without this a hairline of foam shows where two passages meet: d jumps from −150 to +300
  and the smooth reading runs through 0. `PassageMap.read` does the same.
- "She never passed here": `d = 2 x reach`.
- One layer = the **nearest** passage (inside a bend that is not always the last). Two layers, when she comes back within
  reach of her own way: of all the passages of a place (one ends when the distance has risen by 1 m + 2 %) those that went
  **over** it (within half the trail's width at its start) – the first and the last of them –, else the two nearest; `last` is
  the younger, `first` the older. So the white behind her is always there on survey legs and in a figure of eight; only
  where she sails over the SAME water three times is the middle one gone.
  Her **waves** take the same two: with three or more legs within 150 m of each other her V ends about 1½ leg spacings to
  the side.
- How exact: on a straight way as the closed form; in and beside bends, within 2.5 half
  beams of the trail, d within 0.15 m, time within 0.2 s, way within 0.8 m (measured; 95 % of places within 0.03 m, 0.01 s,
  0.04 m). A trail narrower than about two points (a RIB) that passes close beside itself gets edges as coarse as
  the points (2 m).
- The map ends with the film: afterwards `shift_at` and `way_at` stand still (STRAIGHT goes on).

**In the cache folder** (`folder=`): `wake_<20 letters>_last.exr` (`_first`, `_wide`) and `wake_<20 letters>.json`, written last.
`p.map.files` = their paths, ready for `bpy.data.images.load`; empty when the folder cannot be written. Read again when the track, the
hull's length and beam, Trail and the version are the same, else made anew; damaged = made anew. `wake.tidy(folder, keep=20)`
takes the oldest out. Nothing of it belongs in the project.

## The fields

Each a formula on (d, age, U, xs) – "before the texture", so lace, patches and streaks are the shader's.

| Field | What | Range |
| --- | --- | --- |
| `foam` (+ `late`, the lace's threshold) | white | 0 … 1, e-fold 27 s at 10 kn and Foam fade 4 s |
| `bubbles` | turquoise | 0 … 1, e-folds 22 s and 130 s |
| `slick` | calm lane | 0 … 0.92, e-fold 400 s, fades to nothing between 10 and 15 min |
| `arms` | the V's two foam lines (drawn as loose patches along them: `blender/wake.arm_patches`, `ARM_LACE`) | 0 … 0.22 (fast boats up to 0.77) |
| `kelvin` | her waves, m | = `core/vessel_work.kelvin` below Froude 0.45 |
| `churn` | the propellers' streams, x `load` | 0 … 1 |
| `trough`, `rooster` | hollow (−) and rooster tail (+), m; the tail's white | planing boats only |

`Hull.trail` scales every lifetime of white, turquoise and calm lane, never the strength at the stern. Churn, trough and
rooster tail only where she went ahead (`goes_ahead(lead)`), and churn only where she made way (`speed_on(U)`,
0.5 – 2 kn; the wash of a vessel that lies still is 0838c's).
**Two layers:** foam, bubbles, calm lane and arms = the larger of the two; waves, churn, trough = `last` where
`xs + lead > 0` and `|d| < reach`, else `first`. `fields()` does all of this and is the reference for shader and page.
`wob` (metres, the shader's noise, up to 0.3 x beam) lets the bands' edges wander.

The propellers' water (ahead, holding place, turning) is `core/wash.py` since 0838c, below; `churn` here is drawn by nobody.

## What 0838b added (the sea draws it: `blender/wake.py`)

- `Track.seen_at`, `shown_speed`, `shown`: "Trail from current" (0403) – a vessel that lies still in a weaker current shows no trail.
- `front`, `thin`: a trail wider than the hull (she goes sideways, or lies still in a current) grows in along the way and its
  white and bubbles are fainter; ahead nothing changes.
- `kelvin`: the phase is `x − y tan θ` (it was `+` since task 0154: waves up to 2.8 x too short, a comb beside the stern);
  in the shader they fade by the picture's pixels (`KELVIN_SEEN`, task 0804).
- In the shader: one group node `wake.call(b, x, y, time, dist, lay, fade)` → `White, Turquoise, Calm, Slope X, Slope Y`
  (her waves as an exact slope, worked out once; no Bump node). Change a formula in `core/wake.py` and in
  `blender/wake.py` together: `tests/test_wake_nodes.py` compares them.
- **0839b (a vessel that sails):** put `fn(scene, frames, seconds) -> Track` (in the sea object's coordinates) into
  `blender/wake.TRACKS`; Build then makes the map from it. Per hull more than one wake (0839d): one group node each.
- **0838d (hollow, rooster tail; done):** real shape in the sea's mesh, from `core/wake_fast.py` (`shape`), not from `fields`'
  `trough` and `rooster` – those were by eye and nothing draws them. For 0839d: one boat a sea now (the scene's own vessel);
  her speed is the channel `fr_vw_ahead`, `wake_fast.source` is the one place that says so. **0844 (3D page):** `core/wake` gives the map; nothing of the wake goes on the page yet.

## What 0838c added: the propellers' streams (`core/wash.py`, `blender/vessel_work.py`)

One stream per propeller, whatever she does. A stream = 6 parcels of water of fixed ages (0, 1.5, 5, 14, 35, 80 s): each left
the propeller where it was *then*, the way it pointed and as hard as it turned *then*; since then it ran out along its jet
(speed ~ 1 / distance), drifted with the water and spread. The shader draws the chain through them.

- `wash.streams(thrusters, beam, both)`, `wash.moves(t, commands, mid, heading, current, pose)`, `wash.points(moves, stream, at)`
  → (moments, 6, 4) = x, y, half width, strength in the sea object's coordinates; `wash.water(x, y, points)` = the shader's
  formula (white, milky, before the texture). `VW.Thruster` has `dia` and `depth` (0 = not known, then from the beam).
- In the scene: channels `fr_vw_s<stream>_<parcel>` (4 numbers each) and `fr_vw_wx, wy, rx, ry` (the water's texture). The
  panel writes them at once (`sync_streams`); a film with a step or a sailing vessel keys them at Build (`key_streams`, thinned
  to 2 cm / 0.002), from the `t<i>`, `a<i>`, `ahead` channels, and again by itself when the sea is built anew.
- `water_nodes` → white, the boil's height, the boil's strength, milky. **Never put a stream into a Bump's Height**: a bump works
  its height out three times (17 % of a render against 4 %).
- A change of the nodes = `wash.VERSION` + 1. A formula changes in `wash.chain` and `vessel_work.chain_nodes` together
  (`tests/test_wash.py` compares them).
- **0839d / 0843b (a vessel that sails a line):** her place and heading come from `wake.TRACKS`, so her streams follow the bends by
  themselves. **Her propellers' loads do not come from her line yet**: they are what Vessel at work says (panel, steps). Whoever wants
  them to follow the line's speed keys `fr_vw_t<i>` / `fr_vw_a<i>` before `key_streams` runs.
- A tunnel that pushes to both sides somewhere in the project has two streams, one per opening (`layout["both"]`).

## 0838d, round 2: what came to it

| In `core/wake.py` | |
| --- | --- |
| ``wave_high(U, hull)`` | crest to trough, 1 m off her way; ``kelvin`` carries it on (÷ cube root of the distance, x ``WAVE_FADE``) |
| ``trains(xb, U, hull)`` | where her waves start: the bow, for a slow vessel the stern too |
| ``ridge(xb, y, U, hull)`` | a fast boat's straight ridges at ``RIDGE`` x the V's angle: (share of ``kelvin_parts``' size, tan of the way they run) |
| ``bow(xb, d, U, hull)`` | a ship's bow wave: (height, shape 0 … 1); field ``"bow"`` |
| ``outer`` / ``middle`` | a fast boat's bands of white; ``bend`` = how much longer the way is there than hers |
| ``threads`` / ``rows`` | a ship's thin foam along her side / the short breaking rows of her bow waves |

All are 0 … 1 or metres, at places like every other field (``fields``). The sea's mesh takes ``kelvin`` + ``bow``
(`blender/wake_waves.py`), the shader their exact slope. ``wash.Moves.seen``: how much of the propellers' streams is drawn – a
planing boat's are her middle band.
