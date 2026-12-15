# 0740 – Demo clip: the overhead crane lifts a machine in the workshop (1080p, from the P0639 prototype)

**Who:** worker · **Status:** done (14 Dec 23:5x) – film on the branch · **Branch:** `demo/0740-workshop-lift` (made from `prep/0639-workshop-crane`;
**never merged**)
**Started by:** lead, 14 Dec 2026 14:4x – owner: a film for a meeting tomorrow morning ("Could we do the democlip but
1080p?") · **Model:** Opus · effort Medium
**Area:** only the branch `demo/0740-workshop-lift` (the prototype's code as it is, plus a render script in
`tasks/0740/`). Pushes to `main`: this task file and its TASKS.md row only, each `[skip ci]`.
**Not:** no app change on `main`, no `[full run]`, no version, no claim, no merge. The real feature is 0623a–d + 0639.
**Deadline:** the film on the branch by **07:00 tomorrow (15 Dec, Amsterdam time)** – the owner shows it in the morning.

## Goal

A 10–15 s film, **1920 × 1080, 24 fps, H.264 MP4**, that a sales audience reads at once: a machine standing in a
real-looking workshop, the hall's double-girder overhead crane picks a load up in the bay inside the open end door,
the bridge and trolley carry it across, and it comes down over the machine. Plus 3 stills at 1920 × 1080. The owner
plays them in his own player (Fresing Showcase) – they must look real (the owner's bar for the maker: "must look real").

## Facts (from prep P0639 – check, don't trust)

- Branch `prep/0639-workshop-crane` (`daf1ecbe`): new background "Workshop with overhead crane" – the hall sized round
  the machine, a 10 t double-girder crane (0617's, yellow, capacity plate), columns, high-bay lamps, roof lights, two
  roller doors + a personnel door, the end door open to an asphalt yard, welding bays, a rack with steel, benches; the
  lead motion **"Lift and move"** (0617's `lift_and_move`: pick in the load bay 1 m up, place 0.6 m over the machine's
  top; the hook stays 2 m above the machine's top while it travels). `tasks/0639_prep/DESIGN.md` §1, §9; its pictures
  `tasks/0639_prep/img/` (1280 × 720, 32 samples, Cycles CPU, 21–87 s each – `img/times.json`).
- F8 in DESIGN.md: the lead motion's slider runs 0 … 100 %, not 0 … 1.

## Do

1. Branch `demo/0740-workshop-lift` from `prep/0639-workshop-crane`. Run its prototype test once
   (`tests/test_bg_workshop_proto.py`) to know it works on this machine.
2. **The scene:** the invented test mill (`fresing_render/data/`, the tour's mill or the VMC from
   `tools/make_test_mill.py`) – **no other model**: nothing of a customer, never the Fresing 400. The background
   "Workshop with overhead crane", Lift and move as the animation (Build), the machine's own doors closed. Neutral names
   only. Choose the load the crane carries: a plausible part (a pallet with a machine part, a steel frame) – invented.
3. **The camera:** one slow camera move that keeps the hook, the load and the machine in the picture: start from the
   open door's corner (as `inside.jpg`), follow the load across, end close enough on the set-down that the machine
   reads. No cuts. Lens 24–35 mm. Daylight through the open door and the roof lights, the lamps on.
4. **Look first:** render 3 stills at 1920 × 1080 (start, middle, set-down) at your final settings, **push them** to the
   branch (`tasks/0740/stills/`) and write their times in this file. Do not stop for an answer – go on with the film.
5. **Fit the deadline:** measure the time per frame; frames × time must end before ~06:00. Keep 1080p and 24 fps;
   cut samples (Cycles + OpenImageDenoise, adaptive sampling), bounces, the film's length (10 s at least) – in that
   order. Render to PNG frames with the frame number in the name (a stopped render goes on where it stopped), then
   encode once with ffmpeg (`-c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p`). Keep the session alive while it
   renders (`ci_status.py`-style foreground waits are not needed here: render in chunks of ≤ 9 min per tool call, or one
   background command with a long timeout and check it).
6. **Fallback for the owner's own PC:** save a **render-ready `.blend`** (animation built, everything the film needs in
   the file, pictures packed, relative paths) that opens in **plain Blender 5.2.x without the extension** and renders the
   same frame 1 (check it: plain Blender `--factory-startup -b <file> -f 1`, compare with your frame 1). If it is
   under 95 MB, push it to the branch (`tasks/0740/workshop_lift.blend`).
7. **Deliver:** push the MP4 and the stills to the branch (`tasks/0740/`), then the task file's report on `main`. Your
   last line: **"WAITING FOR YOU:"** + the three GitHub download links (MP4, stills folder, `.blend` if pushed) and, for
   the `.blend`, numbered steps to render it on the RTX 3090 in his own Blender 5.2.2 (Render Properties > Device: GPU
   Compute, Output folder, Render > Render Animation) with the expected time.

## Done when

- the 3 stills pushed early, then the MP4 (1920 × 1080, 24 fps, ≥ 10 s) on the branch before 07:00
- the `.blend` fallback checked in plain Blender (frame 1 the same), pushed if under 95 MB
- the report below: settings (samples, bounces, denoise), time per frame, total time, what you cut to fit, anything
  that looked wrong in the frames (named plainly – the owner decides whether to show it)

## Report (filled in by the chat that did the task)

**Done 14 Dec 23:5x** – the film is on the branch `demo/0740-workshop-lift`, 7 h before the deadline.

**What is in it.** `tasks/0740/workshop_lift_1080p.mp4`: 13.0 s, 312 frames, 1920 × 1080, 24 fps, H.264
(`-crf 18 -preset veryfast -pix_fmt yuv420p`, 8.2 MB). The invented test mill in its enclosure
(`test_mill_cabinet.step`) stands in the prototype's "Workshop with overhead crane" hall (30 × 15 × 7 m, 10 t
double-girder crane). The crane picks an invented load in the load bay just inside the open end door – a blue steel
pallet with wood blocks and a rotary table, on four chain legs – lifts it, carries it ~11 m down the hall and lowers it
over the machine. The camera (24 mm) starts in the doorway and moves slowly with the load, one move, no cuts, daylight
+ the hall's lamps. Made by `tasks/0740/make_scene.py` on the branch (the prototype's code as it is; the scene's own
Lift and move replaced by one of 11 s from the load bay to the machine; the cut-away walls set to 0).

**Settings.** Cycles CPU, 20 samples, adaptive threshold 0.05, OpenImageDenoise (albedo + normal), bounces total 4 /
diffuse 2 / glossy 2 / transmission 4 / volume 0, caustics off, indirect clamp 10, light tree on, persistent data.

**Times** (4-core web machine, plain Blender 5.2.3 `--factory-startup -b` on the `.blend`): stills (frames 1, 156,
312) 110 / 132 / 117 s, pushed ~15:1x. Film frames: 102 s on average, 78–147 s (the doorway frames slowest, the hall
frames fastest); render 15:15 → 23:53 = 8 h 38 min for 312 frames; encode a few seconds. Measured before choosing:
64 samples with bounces 6 / 3 / 3 = 432 s a frame (≈ 37 h for the film); 24 samples 157 s, looking almost the same as 64.
(The interim note said "16:2x / 16:3x / ~03:00": wrong times, these are the right ones.)

**What was cut to fit:** samples 64 → 20 and bounces 6 / 3 / 3 → 4 / 2 / 2. Resolution, 24 fps and length (13 s)
were kept. Some fine grain stays in the dark corners and on the floor; the denoiser hides most of it.

**`.blend` fallback** (`tasks/0740/workshop_lift.blend`, 1.7 MB, everything packed, no Python drivers): opens and
renders in plain Blender 5.2.3 without the extension. Frame 1 at 30 %: plain Blender vs Blender with the extension
RMSE 0.0009, no pixel more than 5 % apart; frame 200: RMSE 0.003, 56 of 186,624 pixels > 5 % apart (noise). Every
film frame was rendered from this file in plain Blender.

**What looks wrong or odd (owner decides):**
- The load ends **hanging 0.35 m above the machine's roof**, not set down on it. From the camera's end height it reads
  as hanging a little behind / above the machine rather than clearly over it.
- The machine is a plain boxy enclosure; I painted it blue-grey (`#3A4A5C`) because in its light grey it vanished
  against the white walls.
- The trolley moves only 2.2 m; almost all of the travel is the bridge.
- In the first ~2 s only the hook and ropes show, the crane bridge comes into view after that.
- In frame 1 the door's edge fills the left ~10 % of the picture.
- The bridge carries a large "10 t" plate.

Runs: none (every push `[skip ci]`, no app change on `main`). Branch left on GitHub: `demo/0740-workshop-lift` (never
merge).
