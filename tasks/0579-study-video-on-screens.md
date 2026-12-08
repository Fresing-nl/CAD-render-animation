# 0579 – Study (findings only): a video playing on a screen – on a picked face or on ready-made monitor / HMI screens, with play, pause and start in renders and animations

**Who:** worker · **Status:** can start (findings only, `[skip ci]`) · **Branch:** your own
(`task/0579-study-video-on-screens` or the session's)
**Started by:** lead, 8 Dec 2026 (owner 11:33) · **Model:** Opus · effort High
**Area:** `tasks/0579-*.md` (this file – the report), `tasks/0579/` (prototype scripts, pictures, a small invented test
video), `tasks/0579_page/` (the pick page), the TASKS.md row. **No app code** – nothing under `fresing_render/`.
**Not:** a build (the build rows come from the owner's picks); sound in renders (say in one line what it would take –
later); real makers' screens, HMIs or control software (never a vendor's name, logo or screen layout in pictures, the
page or the report's app parts – CLAUDE.md "other companies' names", 0562's rule).

## The owner's words (8 Dec 2026, 11:33)

"Video playback on selected face. And premade monitor/screen assets. A user can play a video in the renders. And can
pause and start the video. There should be a research task for this. (Not the first priority but important to do it
well. Good for rendering machine controls. And just to show off a control system)"

**Box 8 Dec 11:4x:** start now · ready-made screens that matter: **all four** – HMI touch panel, control desk with two
or three monitors, wall TV / video wall, handheld pendant / tablet · the 3D page: **study it, decide later**.

**Owner's additions (8 Dec 11:41, before the start):** "also have a single monitor asset, that you can change the size of. And also when placing a screen on a face a user can change the aspect ratio or drag the corners. And adjustable monitor glass types, matt, normal glass and others." → steps 3, 4 and 5 below.

Points: (1) a video on a face the user picks; (2) ready-made monitor / screen assets; (3) the video plays in renders
and animations; (4) the user can start and pause it (and say where it starts); (5) done well – machine controls and a
control system shown off.

## Facts on `main` (lead, 8 Dec 11:4x – check, don't trust)

- **Decals (task 0024, `blender/decals.py`, `core/decal_geometry.py`, `core/decal_art.py`):** a picture on a CAD face
  – per part (`Mesh.fresing_decals`) or per copy (`Object.fresing_decals`), anchored to the CAD face with `anchor`,
  `normal`, `up`, offset / angle / size; a decal object = the face cut to the decal's outline, lifted 0.2 mm, a child of
  the part, hides with it by MAX drivers (scripts-off safe); the picture is a **packed** image. A video on a face is
  close to a decal – find out how much of it carries over.
- **Face sets (task 0010, `blender/faces.py`):** a click picks a whole CAD face (`fr_face_starts`).
- **Animation steps:** `props.BLOCK_KINDS` (l. ~1214: JOINT … LEAD); Build keys them (`animation.py`); steps have
  start, length, motion. A "Screen" step (start / pause / go on / stop) would be a new kind – **at the end, with an
  explicit number** (CLAUDE.md 6).
- **Assets pack:** `core/assets_pack.py` has a `prop` kind (contract 1, objects); Fresing's own props are owned files
  (0343 / 0344); the app must run without the pack.
- **Travel check (0512, `blender/travel_check.py`)** – a project must open on a client's PC; decals pack their pictures.
  Blender cannot pack a movie file into a .blend the way it packs images (check in 5.2.3).
- **Keep saved data small** (CLAUDE.md 6); **big models:** a screen touches only its own objects.
- The 3D page (Web 3D, `web3d.py`, `fr_page.js`, one offline file since 0516) skips `image_user` today (l. ~52).

## Do

1. **How Blender 5.2.3 plays a video on a surface** – in real Blender (bpy as a module on the web machine, CPU): an
   Image Texture with a movie (mp4 H.264, and an image sequence as the fallback), `image_user` frame start / offset /
   duration / cyclic / auto refresh; Cycles and EEVEE, the 3D view, F12, the background render queue (0515's night
   queue), Make > Animation and the product video. **Prove** what can be keyed or driven for start / pause / go on
   (keys on `frame_offset`? a driver? a frame sequence remapped per step?) – scripts-off safe (CLAUDE.md: plain drivers
   / keys, no Python at playback). Measure: ms per frame the decode adds (1080p and 4K video, one and four screens),
   memory; what happens at a seek (scrubbing the time line backwards), at the video's end (hold last frame / loop /
   black), with a video of another frame rate than the film (25 vs 30 vs 60 fps – frames must map by time).
2. **The video's file:** where it lives so a project travels (beside the project in a folder the app manages? copied at
   Save? the travel check's words), size limits, codecs Blender's FFmpeg reads on Windows, what the app tells a user
   whose file it cannot read; a still image and an image sequence as plain cases of the same thing.
3. **The screen's look** (it must look real with no set-up; **the glass is a choice – the owner's addition**: at least
   **matt / anti-glare**, **normal (glossy) glass**, and what else is worth it – e.g. a touch panel's plastic film, a
   rugged thick cover glass with a gap, a privacy / dark-tinted glass, no glass (bare panel); each as a setting the
   user switches, with pictures side by side in the same light): emission strength against the scene's light (day hall,
   night, the sea), a glass / anti-glare cover with reflections, bezel, a slight glow at night, off = dark glass, on but
   no video = a calm "standby" picture; no moiré / blown-out whites in Cycles and EEVEE; colour management (Filmic /
   AgX: a screen must not look washed out). Pictures at 2560 px + 100 % crops for each option.
4. **On a picked face:** pick one CAD face (or a face set) → the video fills it: fit / fill / stretch, **the aspect
   ratio as a choice (16:9, 16:10, 4:3, 21:9, own) and the screen's corners dragged in the 3D view (owner's addition) –
   how a corner drag works in Blender (a modal with handles, as 0298's "Shape the route"; snapping to the face's
   edges; the screen stays on the face), and what is stored (choices only)**, rounded corners,
   turned 90°, a face that is not a rectangle (say what happens), several copies of a part (per part or per copy, as
   decals). Reuse decals' anchoring where it fits – say what carries over and what not.
5. **Ready-made screens** (invented designs, Fresing-owned files later in the assets pack; the app's code fallback when
   the pack is missing). **First a single monitor whose size the user changes (owner's addition):** diagonal in inches
   / mm and the aspect ratio, the bezel and stand following the size (built by the app's code, or a pack model
   scaled in parts – say which keeps a 7" and a 55" both looking right); then propose a set – e.g. an industrial HMI touch panel (7 / 10 / 15 / 21"), a desktop monitor, a
   control desk with two or three screens, a wall TV / video wall, a handheld pendant / tablet, a small status display
   on a cabinet door. How a user places one (on a face, snapped to a surface, on a stand / arm), scales it to real
   sizes (inches and mm – 0536's units), and fills it with a video.
6. **Start and pause** – the user's controls: in the screen's own row (video, start at …, loop, speed) and as animation
   steps ("Screen: play from 0:12", "pause", "go on", "show picture"), the 3D view's live playback, and **lead motions
   (0572) / stops**: can a screen's content follow a lead motion's stop (e.g. the HMI shows the page for "Boom up")?
   Say what is simple first and what is later.
7. **Client view and the 3D page:** play / pause in the Client view (lock rules); the 3D page – a `<video>` texture in
   the one-file page (size, phones, autoplay rules) or a still: findings and a recommendation, no build.
8. **What else is near:** a camera move that ends on a screen (the camera operator, 0313), a picture-in-picture of the
   machine's own camera, showing the app's own render on a screen (a "screen shows the machine" loop), touch highlights
   (a finger tap mark). Short – which are worth it later.
9. **Prototype** (`tasks/0579/`): a script that builds an invented machine-control panel with a playing video (an
   invented, Fresing-made test video: a made-up HMI with gauges, a trend line, buttons – **never a real product's
   screen**), renders stills at 0 / 3 / 6 s with a pause between, and a 10 s clip (Cycles + EEVEE, CPU); the numbers
   of step 1.
10. **Pick page** (`tasks/0579_page/`, the 0549 / 0553 / 0572 kind): pictures, an explanation per choice, ★ defaults,
    radios + a Copy bar (`0579 pick: …`), checked headless at 1280 and 390 px; **publish it as a private claude.ai
    artifact if your session can** (else the lead does) and put the link in the report.
11. **Build table:** the build tasks with files, model · effort and what each waits for (decals / faces, the animation
    lane, the assets pack, Settings), so the lead can brief them after the picks; which can run beside today's lanes.

## Done when

- [ ] steps 1–8 answered with measurements (where measured, on which machine) and pictures
- [ ] the prototype and its pictures / clip in `tasks/0579/`; the pick page in `tasks/0579_page/` (+ artifact link)
- [ ] report: "In short", findings per step, the build table, "Open points"; no vendor names in the app-facing parts
- [ ] TASKS.md: this row "done – findings (pick page …)"; pushed to `main` with `[skip ci]`

## Report (filled in by the chat that did the task)
