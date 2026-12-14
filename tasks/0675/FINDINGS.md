# 0675 – Ready-made camera moves on today's camera tools – findings

Study 0313 (23 Nov, page never published) redone on the app at 0.2.52x. Everything here was measured on the 4-core web
machine (no graphics card), Blender 5.2.3 as a Python module, unless it says otherwise. Clicks are **counted from the
panels' code** (`ui_motion.py` 6 Animation, `ui.py` 5 Scene & Render > Camera), not walked by a person.

## 1. What today's tools already make (0313's moves, one by one)

Today's camera tools: the Camera step (Cut to · Move to · Orbit · Ride along · Fly a path · Watch part), 0528's path as a
curve (Edit in the view, Make it a curve), 0551d's Closed loop and per-point lens / roll, the ready-made "Turn around" and
"Fly through the cameras" in the + (0480e), the turntable video, the product video's spots, the camera grid in 5 Scene &
Render (Frame Model / Selection, six standard views, Where I look now), blur with a clicked sharp spot.

Counted from an imported model, 6 Animation open with one animation, Build & play included:

| 0313 move | Today's way | Clicks | Verdict |
|---|---|---|---|
| Orbit (whole model) | + › Turn around (360°, 8 s) – or + › Camera › Orbit, Turn, Lasts | 3 – 8 | **made today**, but from wherever the camera already is: height and distance are not chosen (start camera / 5 Scene view first: +2–4) |
| Loop (closed orbit) | Turn around, then Make it a curve (Closed loop ticked by itself) | 4 | made; the curve is 7 points and **strays 2.4 % of the distance** (the model grows and shrinks each round; 5.7 m on the ship) |
| Orbit a part | not possible: Orbit always turns round the model's middle (`animation._model_centre`); by hand a Fly a path through ~8 views + Look at a part + Closed loop | ~25 + 8 view moves | **missing** |
| Push in / Pull out | two saved cameras from the same side (Frame Model + view, select part, Frame Selection + view), Cut to + Move to | ~15 | possible, slow; the aim jumps from middle to part at the same rate as the place |
| Crane up / down | two cameras placed by flying the view (low, high), Where I look now ×2, Cut to + Move to | ~11 + 2 view moves | possible, needs view skill |
| Hero arc | 3/4 hero low camera, lens 24, Cut to + Orbit | ~11 | close: the "low" view is fitted, not at a person's eye; the boom can leave the picture (not fitted along the arc) |
| Slide past | two cameras side by side by panning the view, Cut to + Move to | ~11 + 2 view moves | possible, needs view skill |
| Top-down to side | Top + Front cameras, Cut to + Move to | ~9 | **wrong shape**: Move to flies a straight line, so half way the camera is 0.71 × as far and the model grows 1.4 × (Make path from saved cameras through Top · Iso · Front with Look at the model is near: ~10) |
| Fly-over | Fly a path: 4 × (fly the view + Add this view) + Look | ~9 + 4 view moves | made, by hand |
| Follow a moving part | Ride along + Keep level (+ Look at a part) | 7 | **made** (0087), stiff: no lag, framing = where the camera was |
| Focus pull | two cameras at one spot, each a sharp spot, Move to (the sharp distance is keyed from one to the next, `animation.py` ~l. 2850) | ~16 | possible in theory, not tried |
| Fly-through a clicked path | Fly a path + Edit in the view (0528) | ~6 + drags | **made** (0528) |
| Shake | – | – | **missing** |

So 4 of 12 are made today in under 10 clicks (Orbit, Loop, Follow, Fly-through), 6 need 9–25 clicks and flying the view,
2 are missing (Orbit a part, Shake). With a ready-made move each is **2–3 clicks** (+ › Camera moves › the move, or a
right-click on a part; then Build & play).

## 2. The missing moves – options, size, starts and stops

Prototype: `moves.py` (no Blender; every move is an exact formula of place / aim / lens over the share of the way, flown
with today's ramp rule `core/camera_path.ramped`). Each move has 2–4 options in plain words; everything else follows from
the model's box and its **ground** (floor, quay or water).

| Move | Options (★ default) | What a skilled animator expects | What a sales person needs in one click |
|---|---|---|---|
| Orbit | Turn 90 · ★180 · 360° · Height person's eye · ★middle · high · Distance close · ★normal · roomy · Round ★the model · a part | a true circle, one distance (no breathing), a choice of height, ease in / out | "Orbit" – it fills the picture at once |
| Loop | Height · Distance · seconds a round | no seam, even speed | a showroom screen that plays for ever |
| Push in / Pull out | How close a little · ★half · close-up · In / out · From side / front / above | the aim leads the move a little; slow out at the end | right-click a part › Push in to this |
| Crane up / down | Up / down · How high a little · ★above the top · drone · push on / off | rises from eye height, tilts down as it rises | "Crane up" |
| Hero arc | Lens ★24 · 35 · Turn 40 · ★60 · 90° · way | eye height, wide lens, the machine towers; fitted at every point | – (an engineer's / marketing pick) |
| Slide past | How far half · ★0.8 · whole · Look ★at the model · straight ahead | parallax: near parts pass the far ones | – |
| Top-down to side | Ends at front · side · ★3/4 · down / up | one even arc, steady distance | "From the plan to the machine" |
| Fly-over | ★along · across · height · Look ★ahead · at the model | low in, over, low out; banks gently | – |
| Follow (chase) | Lag none (= Ride along) · ★soft · loose · From side · behind · above · distance | a lag so a swinging hook does not shake the picture; aim catches up quicker than the seat | right-click a moving part › Follow this |
| Focus pull | Near part · far part · when early · ★middle · late | long lens, near part close so the far one is well behind | – |
| Shake (on any move) | Kind ★hand-held · walking · vehicle · on deck · strength · seed | the same every Build, turned by fractions of a degree, no jitter | "hand-held" tick |

**A 3 m mill vs a 130 m ship** (measured on the 8 m test crane and the invented 130 m ship of study 0465, size tiny):
- Every place is a share of the model's box, fitted with the rule of `cameras.fit` (the corners in the picture) – the
  same move frames both. The camera's top speed in the 180° orbit: 8.1 m/s on the crane, 97 m/s on the ship (results
  `timings.json` `clips` › `camera_speed_mps_max`) – it **looks** the same speed because the turn is the same.
- **Height = the ground, not the model's lowest point.** A person's eye (1.7 m) above the floor or the quay is the
  strongest size cue (`orbit_eye`, `hero`, `crane_up` start there). The ship's lowest point is its keel under water: the
  move must take its ground from the water / surroundings (`scene["fr_waterline_z"]` or the floor), else the eye-level
  orbit and the hero arc go under water.
- **Pace:** the prototype adds +25 % per ten times the size (6.0 s → 6.6 s on the crane, 8.6 s on the ship) with Quick /
  Normal / Calm. Real films of big ships and cranes move slowly; the same seconds made the ship look like a model.
- **Shake** is a turn (0.35° hand-held) plus a place offset in a share of the distance: the same look at both sizes
  (0313 measured the place in metres per metre of distance – kept; the turn was already angular).
- **Focus pull:** the blur at 2560 px (thin-lens rule, 50 mm): crane 10.7 px at f/1.4, 5.3 px at f/2.8, 2.7 px at
  f/5.6; ship 7.5 / 3.7 / 1.9 px (`results/timings.json` `focus_blur_px_2560`). The ship's pull only shows because the
  move puts the camera close to the near part (a deck box in front of the crane). A part 100 m away against one at
  130 m blurs by under a pixel. So the move must pick its own spot near the near part and use a wide aperture (f/2.8
  or wider), and say so in its tooltip. The clips show it in Cycles; the 3D view's Workbench look showed no blur in a
  render from the Python module.

**Smooth starts and stops:** every move uses today's step Motion (Smooth = slow start and stop, Ramp in seconds), a
loop runs at an even speed (no ramp, `orbit_even` shows the difference). Moves chained one after the other glide by
today's Blend in.

**Exact arcs.** Today's Orbit step IS an exact circle (it turns the camera's matrix about the model's middle). The curve
form is not: today's smooth path through few points strays (`stray.py`, `results/stray.json`):

| Through | Orbit 90° | Orbit 180° | Orbit 360° loop | Hero 60° | Top-down |
|---|---|---|---|---|---|
| 4 points | 2.0 % | 8.5 % | 10.9 % | 0.9 % | 1.6 % |
| 7 points | 0.5 % | 2.0 % | 1.4 % | 0.2 % | 0.4 % |
| 13 points | 0.15 % | 0.5 % | 0.4 % | 0.09 % | 0.14 % |

(of the camera's distance). Make it a curve picks 6 / 8 / 7 points for 90 / 180 / 360° and strays 0.7 / 1.35 / 2.4 %. So a
ready-made move should stay a formula until the user edits it, and an edit should give it a point every ~30° (≤ 0.5 %),
and the open ends should leave in the arc's own direction (today's path mirrors its end points – the ends stray 4–5 ×
more than the middle).

## 3. Where they live

- **★ Three doors to one step:** (1) the Camera step's box: a 7th choice **Ready-made ▾** with picture tiles, the move's
  2–4 options under it (sliders update the built camera at once – camera keys only, as 0528's drag: 2.5 ms on the crane,
  63–83 ms at 99k parts per 0580); (2) the + of 6 Animation: **Camera moves ▸** under Ready-made (0480e's group: one click
  adds the step after the last one); (3) right-click on a part (context_menu.py): **Fly around this · Push in to this ·
  Follow this**.
- A strip of looping tiles above the steps (B): pretty, but 11 moving tiles cost a redraw each frame and take room the
  steps need; a static tile picture in the drop-down does the same job.
- Only in the Cameras window (C, 0580 C4 "A move…"): the window is not built yet; the window can call the same step later.
- 0601 (drag onto the time line, picks pending): a move is an ordinary Camera step, so Add at the playhead / a drop gives
  it a start and a length like any other – nothing here pre-empts those picks.

## 4. Speed

Placing a move needs only the model's box (`logic.cached_bounds`, kept since 0551d) and the part's box; sampling it is a
few ms (`timings.json` `place_ms`). Keying the camera alone: 5–9 ms per clip here. On big models the cost is Blender's
update after the keys (0580: 12–17 ms at 11k, 63–83 ms at 99k parts for camera keys only) – a Build of a camera-only
animation was 2.2 s / 19.4 s there, so option sliders must re-key the camera only, never run Build.

Measured per clip (`results/timings.json` `clips`; crane 26 objects, ship 3,078 objects):

| | Crane (8 m) | Ship (130 m) |
|---|---|---|
| Read the model's box + ground once | 0.2 ms | 38 ms |
| Place a move (all its frames) | 0.6 – 4.2 ms | 0.7 – 32 ms |
| Key the camera, whole clip | 3.4 – 9.6 ms | 20 – 27 ms |
| Render a clip, Workbench 480 × 270 | 13 – 58 s (~0.2 s a frame, AA 8) | 52 – 177 s (~1 s a frame, FXAA, 10 frames a second) |
| One 2560 px still, Workbench | 2.0 – 3.9 s | 2.2 – 4.5 s |
| Focus pull, two key frames 960 px, Cycles 16 samples | 22 s | 16 s |

The ship's clips play at 10 frames a second (the crane's at 20) to keep the run inside an hour. The ship's first full
Workbench run (AA 8, cavity) took ~4.7 s a frame and was stopped.
