# Wake round 2 – notes of the prototype (study 0597, piece W)

State: **final** – the full-size pictures and the clip are in `img/` (section 0). Numbers: `results/*.json`; measured
on the web machine (4 cores, no graphics card): the measurements pinned to cores 2–3; the first ten finals on cores
1–3 with 3 threads while two other helpers' programs ran on the same machine (one core each – those render times are
upper values); `dp_current` and the clip on all 4 cores with the machine free.

## 0. The final pictures

All pictures: Cycles on the processor, 2560 x 1440, 24 samples + denoise, JPEG quality 88 (0.3–0.8 MB each); every
pair has the same camera, sea and moment; `crop_today_…` / `crop_round2_…` = 640 x 360 at 100 %. Camera places in
metres in the frame the model was built in (x from the transom to the bow, z above the water). The demo ship is 120 m
long and 27 m wide. Made by `render_final.py` (`results/renders_final.json` has every number).

| Picture (`img/today_…` / `round2_…` `.jpg`, `crop_….png`) | What it shows | Camera | Sea, sky | Speed, moment | Render today / round 2 |
| --- | --- | --- | --- | --- | --- |
| `aft_day` | The demo ship 10 minutes straight at 10 kn: the trail leading away to the horizon; crop = where today's band ends and round 2's goes on | eye (230, -130, 120) m → (-260, 20, 0) m, 24 mm | North Sea, clear day; detail Low | 10 kn, 600 s | 5.8 / 6.7 min (3 threads) |
| `top_turn` | From a drone: 150 s straight, a 90° turn to port (radius 300 m), 200 m straight on, still sailing. Today = the app's water with its wake fed the moved hull's place, heading and speed (`today_moving`; the app itself cannot move a vessel): a short straight band aft. Round 2: the curve she sailed | eye (-190, -760, 400) m → (-170, 40, 0) m, 20 mm | North Sea, clear day; detail Low | 10 kn, 280 s | 9.1 / 10.0 min (3 threads) |
| `stern_close` | Close over the stern: the propellers' churn (white with turquoise patches) against today's grey-white band | eye (-70, -32, 26) m → (-8, 0, 0) m, 30 mm | North Sea, clear day; detail Medium | 10 kn, 600 s | 12.3 / 11.1 min (3 threads) |
| `fast_day` | The invented 9 m RIB at 20 kn (the app's limit), both sides: today's 19.5° wedge with its stripes and the hull-foam belt; round 2's narrow V (10.1°), trough, stripe | eye (-13, -6.5, 4.2) → (-3, 0, 0) hull half lengths (4.2 m), 28 mm | Sheltered fjord, clear day; detail Low | 20 kn, 150 s | 7.9 / 8.4 min (3 threads) |
| `aft_overcast` | As aft_day under a closed sky | eye (230, -130, 120) m → (-260, 20, 0) m, 24 mm | North Sea, overcast; detail Low | 10 kn, 600 s | 5.7 / 6.1 min (3 threads) |
| `dp_current` | Holding her place, bow into a 0.5 m/s current for 10 minutes (through the water: 1 kn; today: Ahead 1 kn). No thrusters pushing sideways | eye (-230, -95, 135) m → (-45, 0, 0) m, 28 mm | North Sea, clear day; detail Low | 1 kn, 600 s | 5.4 / 5.9 min (4 threads) |

**The clip `img/turn.mp4`** (poster frame `img/turn_poster.jpg`): round 2 only – today's app cannot turn a vessel, so
there is nothing to put beside it. The turn scenario from 30 s on (she enters the picture), 7 minutes of sailing in
11.75 s + the last frame held 1.5 s: **x36 time-lapse** (a frame = 3 s of the sail), 12 frames a second, 141 frames,
854 x 480, 10 samples + denoise, H.264 (yuv420p, faststart, crf 23), 5.0 MB. Sailing 10 kn → the 90° turn →
straight → slowing down → lying still for 2 minutes while the trail ages; the elapsed time, "x36 speed" and what she
does are drawn into the frame. The drone of `top_turn`, looking 2.5° further down. North Sea, clear day, detail Low.
**16.8 s a frame, 39.6 min in all, 4 threads, the machine free.** In a time-lapse the sea's white caps jump from frame
to frame (3 s apart) – that is the speed-up, not a fault.

**What looks wrong in the finals** (for the pick page):
- **Fine parallel lines in the water close to a low camera** (`stern_close` both sides, bottom right of
  `dp_current`, the crops at 100 %): today's sea itself, see section 6a, 3.
- `top_turn`: a strip of hazy sky along the top edge (the horizon is just inside the picture) – the clip's camera
  looks 2.5° further down.
- `fast_day`, round 2: the RIB looks perched on her outboards' legs (lift + trim + the hollow behind her, all by
  eye); no spray. Today's side: the white sheet round the RIB is the app's hull-foam belt, 8–10 m wide at 20 kn.
- `stern_close`, round 2: the two propellers' streams run into one white-and-turquoise field right behind the
  transom; they read as two streams only at low load (`crop_round2_dp_current.png`).
- `dp_current`, round 2: the trail is straight and even like a ruler and probably stronger than a real DP wash; its
  strength is the speed gate's (26 % at 1 kn), not a propeller load.
- `aft_day` / `aft_overcast`: towards the horizon the slick is subtle – a lighter band, not a mirror (section 6).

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
| Kelvin stripes and arms as today, bent along the path | **Fast for her length (Froude 0.9 → 1.2): the stripes fade to 15 %, the two arms get up to 3.5 x whiter** (`FAST_MUTE`, `FAST_ARMS`; phase 2) | Behind the RIB the pattern's crests drew a fan of parallel white lines; a planing boat shows two crisp arms, a flat foamy trough and the stripe. |
| The fast boat at ~25 kn | **Both sides at 20 kn** in the final picture | Today's app stops at 20 kn (Weather & time > Vessel speed): same speed, same sea on both sides. Round 2 was also tried at 25 kn (`trials/fast_rib_*_round2_b.jpg`, `W_FAST_KNOTS=25`): the V is 8.1° instead of 10.1°, otherwise the same. |

## 3. The constants (`wake2.py`, `shader2.py`)

**Physics with a source** (the three sources were checked by the worker by web search, not by me):
- `WIDTH_P` 0.2 – a ship's turbulent wake widens as distance^(1/5): Milgram et al. 1993 (field measurements).
- `KELVIN` 19.47°, the wave numbers of the Kelvin pattern – as today's `core/vessel_work.kelvin` (test: equal below
  Froude 0.45).
- `wake_angle` = min(19.47°, 1 / (2·sqrt(2π)·Fr)) ≈ 0.20 / Fr rad – Rabaud & Moisy, Phys. Rev. Lett. 110, 214503 (2013),
  prefactor Moisy & Rabaud 2014 (arXiv 1406.0422); Fr = speed / sqrt(g · waterline length). The ship (120 m, 10 kn):
  Fr 0.15 → 19.5°; the crew boat (23 m, 25 kn): 0.86 → 13.3°; the RIB (8.4 m): 1.14 → 10.1° at 20 kn (the final
  picture), 1.42 → 8.1° at 25 kn.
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
  beams high at 1.25 trough lengths; trim 4.5°, lift 0.4 x draught (`fast.py`). `FAST_MUTE` (Froude 0.9 → 1.2: the
  Kelvin stripes x 0.15), `FAST_ARMS` 2.5 (the arms' white x 3.5 there).

## 4. Measured

- **Making the map** (one core): 10 min straight at 10 kn (3.1 km): 0.16 s at 1 m (3,395 x 308, 16.7 MB in memory),
  0.03 s at 2 m (4.3 MB). The turn (1.3 km): 0.55 s / 0.17 s (16 / 4 MB). A circle that crosses itself (2 layers):
  2.6 s / 0.8 s (28 / 7 MB). **A 512-wide map of the 3 km sail (texel 6.8 m, 0.4 MB): d within 6 cm.**
- **Frame change** (`scene.frame_set`, median of 30, one core, the ship on one keyed empty in both): today 164 and
  174 ms, round 2 129 and 165 ms (two runs each) – equal within the scatter; the map costs nothing per frame.
- **Render time**, same picture and samples, 640 x 360, 12 samples, 2 threads (`results/renders_trial.json`): today
  22.7 / 24.4 / 26.4 / 25.5 / 22.5 s, round 2 24.0 / 22.1 / 26.0 / 24.0 / 26.5 s – no difference beyond the scatter.
  Building the round 2 material takes 10–14 s once. **At full size** (2560 x 1440, 24 samples, 3 threads, the machine
  shared; `results/renders_final.json`): today 5.8 / 9.1 / 12.3 / 7.9 / 5.7 / 5.4 min, round 2 6.7 / 10.0 / 11.1 / 8.4 / 6.1 / 5.9 min
  (aft_day, top_turn, stern_close, fast_day, aft_overcast, dp_current) – round 2 is 4 % slower in sum, between 10 %
  faster and 15 % slower per picture; two other programs shared the machine, so this is scatter as much as cost.
  Setting a scene up: 13–42 s today, 28–36 s round 2 (12–13 s of it the material); the Medium detail's bake adds
  ~35 s. All twelve with their set-up: 102 min.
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
- The fast pictures use the ocean type **Sheltered fjord** (Beaufort 2), not the North Sea: a RIB does not run 20 kn
  in 1.5 m waves, and the wake reads clearly.
- **In the final picture** the RIB looks perched on her outboards' legs: the lift, the trim and the trough's depth
  (0.27 m) are tuned by eye and add up to a hull that shows much of her bottom. A build task should take them from the
  hull (draught, deadrise) and look at it from the side.

## 6. What did not work

- Glassier alone (roughness) – invisible at a flat angle. The slick is strong from above and subtle towards the
  horizon; that is how the app's sea reflects, and stays so.
- A strong slick colour – a flat teal ribbon from a drone; lowered twice.
- Half floats; nearest point on chords; one layer for a crossing track (the younger passage wiped the older).
- The first width law and the full-white band at the stern (section 2).
- **Not done:** DP with thrusters pushing sideways. A hull moving sideways through the water needs the band as wide
  as her length and the track of her middle – the map's four channels do not hold that yet. The shader's shift of the
  map by current x time (`cfg["current"]`) is still untested in an animation (one still needs no shift).

## 6a. Phase 2: the four fixes

1. **`top_turn` while she still sails** (200 m past the turn, 10 kn): today's side now shows what the app draws for a
   turned ship – a short straight band aft of her (e-fold 140 m), nothing where she sailed; round 2 the curve. The
   turn's lead was made 150 s (was 90) so that the trail begins outside the picture. The stop and the ageing trail
   are in the clip.
2. **`fast_day` at 20 kn on both sides, no fan of stripes** – see the two rows in section 2. What drew the stripes:
   the Kelvin pattern's crests, as bump and as foam on the crests, inside the narrow V.
3. **The fine parallel lines near the camera in `stern_close`: today's sea itself.** One test (`render_final.py
   --moire`, the same corner of today's picture): the lines are there at full size with 24 and with 96 samples, the
   same lines in the same places (`trials/moire_full_24.jpg`, `moire_full_96.jpg`), and also with the sea's Low detail
   (`moire_full_24_low.jpg`) – so not the sample count, not the picture's size, not the Medium tiles. At a quarter
   of the size they turn into a moiré (`moire_quarter_12.jpg`). They are evenly spaced (about 8 pixels apart in the full-size picture) and
   run towards the camera's foot point: most likely the sea mesh's own lines (its cells are 2.45 % of the distance from
   the camera's foot, so very fine close to a low camera) showing in the shading. Not looked into further; it is on
   both sides of every close picture (also bottom right in `dp_current`).
4. **`dp_current` – one try, it works.** Holding her place over the ground with the bow into a 0.5 m/s (1 kn)
   current is, in the water's frame, sailing straight at 1 kn: the map already holds that. Round 2: the churn at the
   stern and a faint lacy trail drifting away down-current, 10 minutes long (308 m), about a quarter as strong as at
   sailing speed (`SPEED_ON`). Today (Ahead 1 kn, the app's way to say it): a patch of thin lace behind the stern
   that is gone within about half a ship's length (its e-fold is 32 m at 1 kn) – no trail. Left out: thrusters pushing sideways, the propellers' real
   load on DP (the churn's load is the speed's own), a current on the beam.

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
8. Medium / High sea detail: the round 2 shader works with the Medium tiles (`stern_close`, both sides: the bake
   took ~30 s a picture); High not tried.
9. The fine lines in the sea near a low camera (section 6a, 3) – today's sea, but every close wake picture shows them.
10. The fast boat's lift, trim and trough depth from the hull instead of by eye; spray.

## 8. What the 3D web page needs

- **The map as one texture:** 512 px on the long side is enough for a 3 km sail (d within 6 cm); RGBA **float32**
  (or the arc length split over two channels – half floats step 1 m at 3 km). Linear filter, clamp to edge.
- **Per frame:** the time, `s_now`, the speed now; the map's place and texel size once; the hull's length, half beam,
  propellers and Foam fade once.
- **The formulas:** `wake2.py` as it stands – `foam`, `bubbles`, `slick`, `arms`, `kelvin2`, `churn`, `trough` are a
  few lines each on (d, age, U, xs); the lace and streak noise can be any tiling noise.
- A second texture only when the track crosses itself.
