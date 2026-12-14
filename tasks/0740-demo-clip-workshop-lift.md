# 0740 – Demo clip: the overhead crane lifts a machine in the workshop (1080p, from the P0639 prototype)

**Who:** worker · **Status:** running (14 Dec 14:4x) · **Branch:** `demo/0740-workshop-lift` (made from `prep/0639-workshop-crane`;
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

_Running (14 Dec)._ **Stills pushed 16:2x** (`tasks/0740/stills/` on the branch = film frames 1, 156, 312 at the final
settings): 110 s, 132 s, 117 s each (Cycles CPU, 4-core web machine, plain Blender 5.2.3 `--factory-startup` on the
`.blend`). Film render started 16:3x, ~120 s a frame → expected done ~03:00.
