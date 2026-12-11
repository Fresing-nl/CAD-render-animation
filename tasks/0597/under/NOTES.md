# 0597 piece U – the camera under water, on today's sea (notes) – state: final

The final pictures (phase 2, one core) and one line each: `README.md`; times `results/renders_final.json`.

Everything here runs on the app's own scene (`setup.py`: the test vessel `test_thrusters.step` imported, Background
Open sea, an ocean type applied, Low quality, water level 5.15 m so the hull floats with its waterline at z = 0,
water depth 10–14 m) and adds the prototype at run time (`underwater.py`). No app file changed.
Trials: `trial/*.py`, pictures `img/trial_*.jpg`. Finals: `render_final.py` (not run at full size yet).

All times: web machine, bpy 5.2.3 as a module, Cycles on the processor, **one thread on one core** (`taskset -c 0`,
threads FIXED 1), denoise on, 16 samples, frame 36, while other subagents used the other cores (noisy, ±10 %).

## What the app gives today (camera 3 m under its sea)

`img/trial_today_north_sea.jpg`: the sea's surface seen from below is near black (the app's water is an opaque
Principled: from below it reflects the dark ground of the world), the seabed and the hull are lit as in air and stand
sharp to the horizon – no water at all. 48.5 s.

## 1. The water body – the sea's own sheet (works)

No box, no closed body: a **Volume output on the sea's own material**. Cycles finds the camera inside it by itself
(its start-up ray meets the sheet's back face above the camera); rays going down through the surface enter it, rays
going up leave it. 0405's rings round the camera and 0404's tiles need nothing.
- Volume: homogeneous absorption sigma = `core.sea.absorption(clarity)` (= 3 / clarity, the app's clarity) + an emission
  of the water's colour x sigma x the app's under-water light (`surroundings._light_now`) = `core.sea.seen_through`, as
  task 0081's cut-away. No scatter (volume bounces 0).
- Colour: the ocean type's own `fr_scatter` colour scaled so a North Sea gives `core.sea.UNDERWATER` (tuned by eye) –
  North Sea green-grey, Tropical turquoise come out of the types as they are.
- **The surface from below** needs three changes to the water material (all switched by the face / ray, so above
  water nothing changes): back face = Glass IOR 1.333 (Snell's window ~97° wide, total internal reflection outside it,
  which mirrors the hull and the water); **the waves' normal must be turned round on the back face** (Cycles turns
  its own normal round but not one fed into a node – without it no sky ever showed through); shadow rays pass the
  sheet as a Transparent BSDF (the sheet must take part in shadow rays, else a shadow ray never leaves the volume and
  everything under water is black).
- **Light on its way down loses less than a camera ray's beam** (Kd ~ a + b_b, against c = a + b): camera rays keep
  c = 3 / clarity, all other rays 0.3 x c and a little greener (Light Path "Is Camera Ray" in the volume). Physics in
  kind, the 0.3 and the tint tuned by eye. Without it the hull 3 m down was dark at clarity 12.
- **Brighter looking up, darker looking down**: the emission x a curve of the ray's direction (Geometry > Incoming:
  0.25 down / 0.8 level / 2.2 up, tuned by eye). Cost +29 % (Cycles then treats the volume as varying).
- **A white line at the eye's height** came out: a level ray meets 0405's curved far rings from below ~7 km out and
  leaves into the sky. Cure: a ring wall 3 km out under the water, emission in the water's colour, camera rays only
  (`far_wall`). An app version would rather end the sheet's volume there (or stop the curve under water).
- Time: 640 x 360 hull view 73 s (today 48–51 s): **x 1.4–1.5**, mostly the glass seen from below.
- Clarity: at the app's definition (5 % left at the clarity's distance) clarity 12 m leaves 29 % at 5 m and 8 % at
  10 m – a view from 5–8 m away; clarity 4 m needs the subject within ~2–3 m. The finals keep one view for 4 / 12 / 30.

## 2. The split shot (half above, half under) – the lens dome as a "portal" (works, costs nothing per frame)

A dome port is a sphere of air round the lens: a camera ray that would cross the water's surface **closer to the lens
than the dome's radius** has really left the dome below (or above) the water. So on the sea's material: Transparent
where Is Camera Ray and Camera Data's View Distance < 0.35 m. Exactly the test 0312's Boolean made, for any wave
shape, with nothing made per frame (0312: a Boolean each frame, 8.5 s a frame). Cycles keeps the volume's stack
through a transparent pass. The lens is put on the drawn surface by a ray down onto the evaluated sea (measured again
once the camera stands there – the rings follow it); 2 cm under it. `img/trial_split_20.jpg`: 640 x 360 64.7 s.

## 3. The sun-disc spot 0312 saw – cause and cure

Cause (by reasoning, then seen in a test): a glass dome reflects ~2 % straight back at the lens' place for every ray
(a ray from the sphere's centre meets it square); that reflected ray leaves through the dome's far side. For the pixel
that looks at the **anti-sun point** (in 0312's picture: 28° under the horizon, in the water half) it goes up along the
sun's direction into the air – 2 % of the sun disc, ~10^4 x the sky, is a bright spot. The test (`trial/sunspot.py`,
a 0.35 m glass sphere round the lens, camera looking at the anti-sun point) shows a dot exactly there (dark in that
test – the reflected ray hit the sea's glass from below and bent away from the sun – but at the place the cause
predicts), and the glass also brightened the whole picture (median 0.52 against 0.24). Cure: **no dome surface at all**
(the portal: no spot possible, median 0.235); if a visible dome is ever wanted (drops on it), make it transparent /
refract-only for camera rays (`glass_cured`: 0.235, same as the portal), or put a camera body behind the lens.

## 4. Moving light and specks

| Effect | How (cheapest that looks right) | Extra time | Verdict |
| --- | --- | --- | --- |
| (b) caustics on the seabed / hull sides / specks | on the sea's surface **for shadow rays only**: the Transparent colour becomes a caustic net (two 4D Voronoi edge patterns, warped, sliding along the sea's main wave direction with the sea's own clock `fr_time`); strength by the shadow ray's length to the surface (Light Path Ray Length: none just under the surface, full 2–8 m, washed out by 25 m). Lies on everything under water in the sun's direction, no object, no handler | +7 % (640 x 360 seabed view: 69.6 → 74.4 s) | **worth it** – the most "under water" of all; colour > 1 in a Transparent BSDF works in Cycles |
| (a) light shafts | a box of water round the camera (60 x 60 x 16 m) with an emission-only volume: noise of the point projected across the sun's direction under water (refracted elevation), the sea's clock, fading with depth and to the box's sides | **+110–120 %** (320 x 180: 25.0 → 53.2 s; step rate 4 or 12 no cheaper) | looks right looking towards the sun; **an option, off by default** (or EEVEE / the page). True scatter through the wavy surface not tried (slower still) |
| (c) specks | 600 small ico spheres (4–14 mm) in a box of ±6 m round the active camera, drifting with a current + a wobble, wrapped round the camera – all Geometry Nodes (Active Camera, Scene Time: scripts-off safe, 0405's trick) | ~0 (320: 25.0 → 22.2 s, noise) | **worth it**, subtle; the caustics play on them |

## 5. What the app would need (short)

- **Settings**: nothing new is needed to start: **automatic when the camera is under the waterline** (per frame, in the
  shader: the volume, the back face and the portal are all ray / face tests, so a camera that dives during a clip just
  works). Kept choices (project): Clarity (exists, `sea_clarity`), **"Lens dome" (split shot) on/off + radius**, "Light
  shafts" on/off (slow), "Specks" on/off; caustics always on under water. The colour comes from the ocean type.
- **`surroundings.py` (shared, Sea lane)**: `_water_shader` / `_water_material` gain the back-face glass with the turned
  normal, the shadow-ray transparent with the caustic net, the volume output (and its haze nodes) and the portal; the
  sea's `visible_shadow` goes on; the far end of the volume (wall or the curve). New file for the rest
  (e.g. `blender/under_water.py`: shafts box, specks node group, the far wall; `core/sea.py`: the Kd factor, the haze
  curve, caustic numbers). Material version raised so old sea materials are made again (derived data: nothing saved).
- **Saved**: only the choices above (fields.json kinds: choice). Shafts box, specks, patches: made from them.
- **Scripts-off**: no Python driver needed (time = the sea's existing `fr_time` simple driver; specks by Scene Time;
  my shafts' clock is a simple expression).
- **Render queue / background**: nothing per frame, so the queue renders it as it is.
- **Above water nothing changes** (front face = today's material) – but with `visible_shadow` on, things under the
  surface seen from above now get dimmer light (more correct; to be looked at in the cut-away pictures).
- **The 3D page** already has "Camera under water" (task 0143, `fr_page.js`): the same haze formula through three's fog
  (sigma, `UNDERWATER`, lighter looking up / darker looking down 0.75–1.25). It could match: the type's colour, our
  0.25/0.8/2.2 curve, and a caustic texture in the same fog chunk; Snell's window would need the water seen from below
  (a back-face pass) – a separate small task.

## 6. Finals (script only, `render_final.py`)

2560 x 1440, 24 samples, denoise: `under_today`, `under_hull` (clarity 12, caustics + specks + shafts),
`under_clarity_4 / 12 / 30`, `split_day_today`, `split_day`, `tropical_today`, `tropical`; crops of `under_hull` and
`split_day`; clip `under.mp4` 640 x 360, 12 fps, 96 frames, 16 samples (under water → rising → split, dome on all the
way). Dry run (`--small`: 320 x 180, 4 samples, 6 frames, 1 thread) ran every picture and the clip
(`results/renders_small.json`). **Estimate on 4 cores: ~1 h 55 min** (stills ~78 min – the one with shafts ~17 min –,
clip ~34 min); ~1 h 30 min with `--samples 16` for the stills (`results/estimate.json`). Clarity 4 m shows next to
nothing at this view (the thrusters are 6–8 m away: 1–2 % left) – that is the app's clarity as defined; a closer view
would favour 4 m but lose the hull.

## Physics vs. tuned by eye

Physics: IOR 1.333 (Snell's window, total reflection), beam attenuation = the app's clarity, the sun's refracted
elevation for the shafts, the dome portal (exact geometry). Tuned by eye: the colour scale from the type, Kd = 0.3 x c
and its tint, the up/level/down curve, the caustic net (cells 1.1 / 0.7 m, line width, gain, drift 0.8 m/s, depth
ramp), the shafts' strength and cell, the specks' sizes and count.

## Phase 2 – the final set (core 0, 1 thread, 16 samples)

Measured: today_hull 343 s vs under_hull 638 s at 1920 x 1080 – **x 1.86** for water body + caustics + specks (caustics
+7 %, specks ~0, so the water body alone ~x 1.7 at this view; x 1.4 in the 640 trial). split_day 422 s, under_bed 631 s,
under_shafts 540 s at 1280 x 720 (tropical, same size without shafts: 278 s – about x 1.9, a different view). Clarity
strip 70–76 s each at 640 x 360. Shaft strength 2.0 in the finals (3.0 washed the view out).
Clip `under.mp4`: 48 frames 480 x 270, 12 samples, 1600 s (33 s a frame, one core), 4 s, 69 kB, H.264 yuv420p faststart;
poster = its last frame. The whole phase 2 took 81 min on core 0 (20:40–22:01).

**Watch on the page:** a pale flat patch seen from below in the clip and the split (the app's hull-foam / spray sheet,
opaque from below – an app version must give those the back-face treatment too); the far sea above water in the split
views is pale and flat; clarity 4 m shows next to nothing (the app's clarity at 6–8 m); the shafts picture is soft and
milky by nature; all are 16 samples + denoise on the processor (some blotches in the haze at 100 %).
