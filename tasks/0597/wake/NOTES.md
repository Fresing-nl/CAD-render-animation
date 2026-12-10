# Wake round 2 – notes of the prototype (study 0597, piece W)

State: **phase 1** – everything works at small size (640 x 360); the full-size pictures and the clip are not rendered
yet (`render_final.py`). Numbers: `results/*.json`; measured on the web machine (4 cores, no graphics card), my jobs
pinned to cores 2–3 while other work ran on 0–1.

## 1. What round 2 is

1. **The vessel really moves; the sea is the water's frame.** Today the vessel stands and the water moves past it, so
   nothing can remember where it was. In the prototype the model rides on one keyed empty along a track.
2. **A passage map** – one still picture per Build, in the water's frame: per texel `d` (distance to the stern's
   track, port +), `T` (when the stern passed the nearest point), `s` (arc length there), `U` (speed through the water
   there). RGBA float32 EXR, read Linear / Extend with a border of "no passage" (`d` = 300 m).
3. **Everything is drawn from (d, age = t − T, U, xs = s_now − s)** – also the Kelvin waves, the propellers' churn,
   the trough and the rooster tail: "track coordinates". So there is **one new keyed number** (`s_now`, the stern's
   arc length now) beside the speed channel the app already has (`fr_vw_ahead`). No picture sequence, no Python while
   playing, works with scripts off. Measured: the round 2 water material has **1,169 nodes against today's 1,213**
   (the thrusters' jets are left out while sailing – the churn replaces them), **1 picture read** (2 when the track
   crosses itself), 7 noise textures against 5.
4. **Two layers only when the track comes back near itself** (first and last passage): foam / bubbles / slick take the
   larger of the two; waves, churn and trough come from the passage the bow has reached. An older wake is never wiped
   by a later passage before it happens (test `test_a_track_that_crosses_itself_keeps_both_passages`).

## 2. Changes to the worker's design, and why

| Design | What I did | Why |
| --- | --- | --- |
| Near the stern a formula in the vessel's frame (churn) | Churn, trough and rooster tail in **track coordinates** from the map | No seam between "near" and "map", bends with the path, no vessel-pose channels in the shader. |
| float16 or float32 | **float32** | A half float steps 1 m in arc length at 3 km; the Kelvin waves are 17 m long at 10 kn and need ~0.1 m. On disk ZIP: 0.8 MB (straight) – 7 MB (circle, 2 layers). |
| Texel 1 m or 2 m | **2 m is enough** (1 m used for the pictures) | d and s are smooth: read bilinear, a 2 m map is within 1.5 cm of exact (99 % of points), a 4 m map within 6–12 cm. What a coarse map loses is the 2-texel rim at the edge, sharp crossings and the time right at a stop. |
| Nearest point on the track's chords | The place **between the lines square to the path** at a segment's ends (`_along`, the path's own direction kept per vertex) | On chords alone the time and arc length jumped 1.3 m from texel to texel 100 m inside a 300 m turn; now within 0.1 m. |
| Slick lowers the roughness | It also **damps the waves of 6–70 m** in four classes by wavelength, stops white caps, and adds a faint colour of its own | The app's far sea has almost no roughness to lower (0.02–0.09): "glassier" alone shows nothing at a flat angle. |
| Width ~ distance^(1/5) from the stern | The same law, but 1.1 half beams at 4 half beams (`WIDTH_C` 0.83) | The first try (1.1 at 1 half beam) gave a band 77 m wide behind a 27 m ship after 5 min, and wider than the boat right at a RIB's transom. |
| – | The band's white is 45 % right behind the stern and grows to full over 3 beams (`FOAM_NEAR`) | Otherwise the white band hides the propellers' two streams. |
| – | The Kelvin waves fade with the speed **now** (0.5–3 kn) | After a stop the pattern stood frozen behind the ship. |
| – | The band's edges wander (noise, up to 0.3 half beams) | Ruler-straight edges read as a ribbon laid on the water. |

## 3. The constants (`wake2.py`, `shader2.py`)

**Physics with a source** (the three sources were checked by the worker by web search, not by me):
- `WIDTH_P` 0.2 – a ship's turbulent wake widens as distance^(1/5): Milgram et al. 1993 (field measurements).
- `KELVIN` 19.47°, the wave numbers of the Kelvin pattern – as today's `core/vessel_work.kelvin` (test: equal below
  Froude 0.45).
- `wake_angle` = min(19.47°, 1 / (2·sqrt(2π)·Fr)) ≈ 0.20 / Fr rad – Rabaud & Moisy, Phys. Rev. Lett. 110, 214503 (2013),
  prefactor Moisy & Rabaud 2014 (arXiv 1406.0422); Fr = speed / sqrt(g · waterline length). The ship (120 m, 10 kn):
  Fr 0.15 → 19.5°; the crew boat (23 m, 25 kn): 0.86 → 13.3°; the RIB (8.4 m, 25 kn): 1.42 → 8.1°.
- That a bubble / slick trail lasts minutes is real: Ocean Science 17, 1285 (2021) found the bubbles 10–30 min behind
  a 12 kn ship. **How long the eye sees it from the air is tuned by eye** (below) – shorter than the measurements.

**Tied to today's app** (so old and new foam are one sea):
- `FOAM_TAU` – the white's e-fold = the app's (12·kn + 20 m) / speed × Foam fade / 4 s: 27 s at 10 kn (test).
- `FOAM_BAND`, `FOAM_LATE`, `ARM_FOAM`, `ARM_WIDTH`, `SPEED_ON`, `CHURN_BOIL` – the app's own wake band, lace, arms
  and jet numbers; the white, the lace noise and the foam colour are the white caps' own.

**Tuned by eye** (start values of the brief → final):
- `BUB_NEAR` (0.55, 22 s) + `BUB_FAR` (0.45, 130 s) – the milky water close behind, the turquoise that stays 1–3 min.
- `SLICK_TAU` 400 s, `SLICK_FULL` 0.92 – 22 % left after 10 min. `SLICK_BAND` (0.75, 1.35) x the wake's width.
- `TURQUOISE` (0.045, 0.30, 0.29), `SLICK_TINT` (0.016, 0.060, 0.064), `CALM` (ripples 0.92, caps 0.92, rough 0.55),
  `DAMP_FROM / TO` 6 / 70 m, `STREAK`, `BUB_PATCH`, `WOBBLE` (0.3 half beams, grown in over 20 s).
- `CHURN_*` – cells 0.9 per propeller diameter, e-fold (1.2 + 3.5·load) beams, two streams into one between 1 and 4
  beams. `FOAM_NEAR` (0.45, 6 half beams).
- Fast boat: `FAST` (0.45, 0.9) blends Kelvin's pattern into the narrow V, `PLANE` (0.6, 1.0) Froude for the dry
  transom, `TROUGH_LEN` (2 + 4·Fr) half beams (7 m for the RIB), `TROUGH_DEPTH` 0.3 half beams, `ROOSTER` 0.55 half
  beams high at 1.25 trough lengths; trim 4.5°, lift 0.4 x draught (`fast.py`).

## 4. Measured

- **Making the map** (one core): 10 min straight at 10 kn (3.1 km): 0.16 s at 1 m (3,395 x 308, 16.7 MB in memory),
  0.03 s at 2 m (4.3 MB). The turn (1.3 km): 0.55 s / 0.17 s (16 / 4 MB). A circle that crosses itself (2 layers):
  2.6 s / 0.8 s (28 / 7 MB). **A 512-wide map of the 3 km sail (texel 6.8 m, 0.4 MB): d within 6 cm.**
- **Frame change** (`scene.frame_set`, median of 30, one core, the ship on one keyed empty in both): today 164 and
  174 ms, round 2 129 and 165 ms (two runs each) – equal within the scatter; the map costs nothing per frame.
- **Render time**, same picture and samples, 640 x 360, 12 samples, 2 threads (`results/renders_trial.json`): today
  22.7 / 24.4 / 26.4 / 25.5 / 22.5 s, round 2 24.0 / 22.1 / 26.0 / 24.0 / 26.5 s – no difference beyond the scatter.
  Building the round 2 material takes 10–14 s once.
- **The sea's mesh beside a boat 21 m from the camera:** edges 0.3–0.6 m (2.45 % of the distance from the camera's foot
  point). A RIB's trough is 1.8 m wide and 7 m long, its rooster tail 0.8 m wide: too coarse.

## 5. The fast boat – what can be shown how

- **Works:** the narrow V (bump + foam arms), the bright white-and-turquoise stripe far behind, the boat trimmed and
  lifted. **The trough as real shape:** a Geometry Nodes modifier after the app's "Waves" cuts the faces behind the
  boat two levels finer (~0.1 m) and moves them by the same formula – it rides the waves, no second water surface.
- **Weak:** the rooster tail reads as a white hump only close by; spray (drops in the air) is not shown at all – that
  needs points or a small mesh of its own.
- **Found on the way (today's app):** Ahead stops at **20 kn**; the hull-foam belt grows 0.35 m per knot whatever the
  boat's size – a white sheet 8–10 m wide round a 9 m RIB (left out in round 2); the wedge is 19.5° for every boat;
  "Bow: from the hull" read the RIB's bow at the wrong end – its outboards make the stern's waterline narrow (set to +x by hand).
- The fast pictures use the ocean type **Sheltered fjord** (Beaufort 2), not the North Sea: a RIB does not run 25 kn
  in 1.5 m waves, and the wake reads clearly.

## 6. What did not work

- Glassier alone (roughness) – invisible at a flat angle. The slick is strong from above and subtle towards the
  horizon; that is how the app's sea reflects, and stays so.
- A strong slick colour – a flat teal ribbon from a drone; lowered twice.
- Half floats; nearest point on chords; one layer for a crossing track (the younger passage wiped the older).
- The first width law and the full-white band at the stern (section 2).
- **Not done:** DP with thrusters pushing sideways in a current, and the `dp_current` picture. The shader shifts the
  map by current x time (`cfg["current"]`, untested in a picture). A hull moving sideways through the water needs the
  band as wide as her length and the track of her middle – the map's four channels do not hold that yet.

## 7. What a build task must decide

1. **The vessel moves** (a track step in the animation) or the app keeps "the water moves past" and only the trail is
   drawn as if – the map needs the track through the water either way.
2. More than two passages over one place (a survey grid): the middle ones are lost today – a third layer, or accept.
3. Sailing astern, and a hull drifting sideways (DP, a current on the beam): which point leaves the trail, how wide.
4. Kelvin waves while the speed changes (today: the speed stored where the stern passed, faded by the speed now).
5. Map size as a setting or automatic: 2 m texels by default, 1 m near the camera only if a picture shows a need.
6. The hull-foam belt and the speed limit for small fast boats; whether the trough modifier ships (it re-meshes the
   sea behind the boat at every frame it moves – not measured in an animation).
7. Where the map is kept (beside the project, rebuilt at Build – derived data, no upgrade step).
8. Medium / High sea detail: the round 2 shader was tried once with the Medium tiles (works); High not tried.

## 8. What the 3D web page needs

- **The map as one texture:** 512 px on the long side is enough for a 3 km sail (d within 6 cm); RGBA **float32**
  (or the arc length split over two channels – half floats step 1 m at 3 km). Linear filter, clamp to edge.
- **Per frame:** the time, `s_now`, the speed now; the map's place and texel size once; the hull's length, half beam,
  propellers and Foam fade once.
- **The formulas:** `wake2.py` as it stands – `foam`, `bubbles`, `slick`, `arms`, `kelvin2`, `churn`, `trough` are a
  few lines each on (d, age, U, xs); the lace and streak noise can be any tiling noise.
- A second texture only when the track crosses itself.
