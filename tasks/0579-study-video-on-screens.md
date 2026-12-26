# 0579 – Study (findings only): a video playing on a screen – on a picked face or on ready-made monitor / HMI screens, with play, pause and start in renders and animations

**Who:** worker · **Status:** can start (findings only, `[skip ci]`) · **Branch:** your own
(`task/0579-study-video-on-screens` or the session's)
**Started by:** lead, 8 Dec 2026 (owner 11:33) · **Model:** Opus · effort High
**Area:** `tasks/0579-*.md` (this file – the report), `tasks/0579/` (prototype scripts, pictures, a small invented test
video), `tasks/0579_page/` (the pick page), the TASKS.md row. **No app code** – nothing under `fresing_render/`.
**Not:** a build (the build rows come from the owner's picks); sound in renders (say in one line what it would take –
later); real makers' screens, HMIs or control software (never a vendor's name, logo or screen layout in pictures, the
page or the report's app parts – CLAUDE.md "other companies' names", 0562's rule).


## The owner's picks (8 Dec 2026, 16:3x – all ★ + a note) → builds 0579a – 0579h

`0579 pick: 1 inside · 2 as-is · 3 six · 4 by-kind · 5 auto · 6 fit-then-drag · 7 fit · 8 monitor-first · 9 code ·
10 steps-now · 11 accept · 12 standby-app · 13 with-animation · 14 later · 15 none · 16 later · note: -can we get a menu
that opens like the other kinds of popups where the displays can be managed from, can click through each display
selectwhat it plays and when in the animation and renders. also a button view, that takes the users 3d view to the
location of this display infront of it.`

| # | Pick | Build |
| --- | --- | --- |
| 1 | the video inside the project up to 100 MB (the carrier), beside it above that | 0579b |
| 2 | the file as it is, frames follow the clock; "Make a lighter copy" above 1920 px | 0579a (rule), 0579b |
| 3 | all six glass types | 0579a (table), 0579b |
| 4 | glass by the kind of screen | 0579a, 0579b |
| 5 | brightness from the scene's light look × a slider | 0579a, 0579b |
| 6 | click a face → the largest rectangle of the shape, then drag its corners | 0579a (rules), 0579b, 0579c |
| 7 | fit (whole video, black bars) | 0579a, 0579b |
| 8 | the single monitor you size in five styles first; then the control desk; then the video wall | 0579e |
| 9 | made by the app's code from its size (pack models dress them later) | 0579e, 0579h |
| 10 | a Screen step now (play from, pause, go on, picture, standby, off); lead-motion pages later | 0579d (pages: later, 0579f) |
| 11 | keep AgX | – (nothing to build) |
| 12 | a calm standby picture made by the app | 0579b |
| 13 | screens play with the animation + one Play / Pause of all screens in the Client view | 0579f |
| 14 | the 3D page: decide later; a still meanwhile | 0579b (the still), 0579g (later) |
| 15 | no glow | – |
| 16 | sound later | – (later) |

**The owner's note → the Screens window** (0579b builds it, 0579d adds the "when"): a function window (the app's own
kind, `form_window.WINDOWS`) that manages all screens – click through them one by one; per screen what it plays (video,
standby, off, glass, brightness, start state) and **when** (its Screen steps, a jump to each on the time line); a
**View** button that brings the 3D view in front of the screen (looking straight at it, the screen filling most of the
view – 0564's view moves).
**In pictures (box 16:4x, ★):** a picture made outside the animation (Make > Picture, a saved shot) shows what the
Screen steps show at that frame – one rule everywhere, no own setting per screen.
**Licence (box 16:4x, owner's line "different displays Fresing for the Fresing licence"):** the app keeps the plain
screens made by code (free, GPL, always there – the app runs without the pack); **dressed screens** (frames, buttons,
stands per style, as 9-slices so every size stays right), the standby pictures and a few invented sample HMI videos
become **Fresing pack assets under the Fresing Assets Licence** → 0579h, after 0579e and the pack's first set (0365).
**Cameras:** in the same message the owner asked for a window like this for cameras → study **0580** (with 0313's
camera operator on one pick page).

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

- [x] steps 1–8 answered with measurements (where measured, on which machine) and pictures
- [x] the prototype and its pictures / clip in `tasks/0579/`; the pick page in `tasks/0579_page/` (+ artifact link)
- [x] report: "In short", findings per step, the build table, "Open points"; no vendor names in the app-facing parts
- [x] TASKS.md: this row "done – findings (pick page …)"; pushed to `main` with `[skip ci]`

## Report (filled in by the chat that did the task)

**Done 8 Dec 2026** (Claude Code on the web, Opus). Findings only: nothing in `fresing_render/` changed. Measured on the
4-core web machine (Intel Xeon @ 2.10 GHz, 4 threads, 15 GB, no graphics card): Cycles on the processor through the
venv's `bpy` 5.2.3, EEVEE through the real Blender 5.2.3 under xvfb (software OpenGL). Files in `tasks/0579/`:
`make_test_video.py` (the invented HMI video with a frame-number code strip), `hmi_720p25.mp4` (12 s, 0.8 MB, made by
it), `standby.png`, `exp_playback.py` (step 1's measurements), `screen_core.py` + `test_screen_core.py` (the core
prototype, 14 tests), `proto_panel.py` (the invented control desk, all pictures and clips), `make_page.py`,
`page_check.py` + `.js` + `.json`, `results/` (the numbers as JSON), `img/` (the pictures and the two clips). The pick
page: `tasks/0579_page/index.html` (one file, ~2,884 KB).
Run: `~/venv/bin/python -m pytest -q tasks/0579` (1 s); `~/venv/bin/python tasks/0579/proto_panel.py --out <dir>
--jobs stills` (see its docstring); `~/venv/bin/python tasks/0579/page_check.py`.

### In short

- **It works in plain Blender, scripts off.** The video goes into an ordinary Image Texture of the screen's material;
  play / pause / go on / jump are **keys on `image_user.frame_offset`** (CONSTANT while playing, LINEAR −1 per frame
  while paused). Proven by reading a frame code printed in the video back from the renders: 14 / 14 frames right
  (play, pause, go on, jump), 7 / 7 in the desk scene, 27 / 27 scrubbing backwards in random order, the same in EEVEE
  (7 / 7 in the desk scene – once each screen has its own Image datablock, see below). Off / standby / video is a keyed object property read by an Attribute node (the app's fade pattern).
- **EEVEE needs one Image datablock per screen** (measured): screens sharing one Image at different offsets all show
  the same frame in EEVEE (Cycles was right). With one each: 7 / 7.
- **Frame rates map by time:** Blender plays a movie one video frame per film frame (a 30 fps video in a 25 fps film
  runs at 83 % speed – measured); a LINEAR offset key fixes it: 30 and 60 fps videos land on exactly 30 / 60 video
  frames per second of film (measured), within one video frame for any rate (prototype, 150 random plans).
- **The file is the hard part.** Blender 5.2.3 *says* it packs a movie (`packed_file` set, the .blend grows by the
  video) but after reopening the screen is **pink** (measured). The bytes survive in a hidden **carrier** picture
  (source FILE, packed: same SHA-256 after reopening, read in 0–1 ms): the app writes them to its cache when a project
  opens and points the movie there. ★ inside the project up to 100 MB.
- **Cost:** a decoded frame adds 35 ms (720p), 88 ms (1080p), 282 ms (4K), 255–283 ms (four 1080p screens) to a
  frame – small against a final Cycles frame (5.3 s at 640 × 360, 16 samples) but felt in previews; 4K offers
  "Make a lighter copy". All of H.264, H.265, VP9, AV1, ProRes, MJPEG, MPEG-4, WMV and a portrait video open.
- **The look:** a Principled BSDF (near-black base, emission = the video, roughness / specular / coat = the glass);
  six glass types as one setting each; strength ~2.5 in a day hall, ~1 at night, ~6 in the sun; off = dark glass;
  standby = a calm app picture.
- **On a face:** click a face → the largest rectangle of the chosen shape (16:9, 16:10, 4:3, 21:9, own) that fits it,
  corners dragged in the view (shape kept, Shift free, snap to edges and corners, never off the face); fit / fill /
  stretch by UVs. An L-shaped face gets the largest rectangle that fits. Decals' anchoring carries over.
- **Ready-made screens:** one maker by code from diagonal + shape in five styles (desktop, HMI, wall TV, pendant,
  status display) – bezels keep their millimetres (7" HMI 17 mm, 55" TV 13 mm; a model scaled 3x would give a 21"
  panel a 51 mm frame).
- **Build:** seven tasks S1–S7 (table below); S1 (the core) can run now beside every lane.

### 1 · How Blender 5.2.3 plays a video on a surface

Set-up (`exp_playback.py`): a 16:9 plane, emission from an Image Texture (`Closest`), ortho camera, 320 × 180, Cycles 1
sample; the test video carries its frame number as a 12-bit code strip (`make_test_video.read_code`), so every render
is read back to the video frame it shows. Numbers: `results/exp_playback_*.json`.

| Case | Result (measured) |
| --- | --- |
| Plain, `use_auto_refresh` off / on | film frame f shows video frame f − 1 (0-based) – the same both ways in F12 / background renders. Auto refresh matters only for the 3D view's live playback (as the sea's sequence, `surroundings.py` ~l. 1899) |
| `frame_start` = 20 | frames 1–20 show video frame 0, then it plays |
| `frame_offset` = 30 | frame 1 shows video frame 30 |
| **Keys on `frame_offset`** (5.2's layered action on the node tree, slot made by `keyframe_insert`) | play 0–1 s, **pause** 1–2 s, **go on**, **jump** to 8 s: **14 / 14** frames exactly as planned |
| A driver `p - frame` on the offset | `is_simple_expression` True (scripts-off safe): holds the video at frame p – a pause by a driver works too, but keys are simpler and show on the time line |
| 30 / 60 fps video in a 25 fps film | **1:1** (30 fps plays at 83 %, 60 fps at 42 % speed). With a LINEAR offset key of slope (vfps / 25 − 1): 1 s of film = exactly 30 / 60 video frames (4 / 4 checks each) |
| Scrubbing: 27 frames in random order, then backwards | **27 / 27** right (no stale frame after a seek) |
| Before the start / after the end, not cyclic | **holds the first / the last frame** |
| … cyclic | **loops** (also before the start: it wraps backwards) |
| Image sequence (PNG frames) | plays the same way (frame n shows `000n.png`) – the fallback for a codec Blender cannot read |
| File gone | renders **magenta** (`has_data` False) – the app must say so before a render |
| EEVEE (real Blender, xvfb, software GL) | plays, keys work: **7 / 7** frames in the desk scene (check by ortho read-back of monitor 1). **But EEVEE keeps ONE frame per Image datablock:** with all four screens on one Image at different offsets, monitor 1 showed exactly the touch panel's frame (+40 on every check frame, 0 / 7 right) – Cycles was right with the same file. **Rule: one Image datablock per screen** (`images.load(check_existing=False)`); then 7 / 7 (`img/still_3s_eevee.jpg`; the wrong one: `img/still_3s_eevee_shared_image.jpg`). Times on software OpenGL (no graphics card): ~20 s per separate render call, 46–65 s for a 960–1280 px still at 64 samples – not a speed measure |

**Cost** (640 × 360, Cycles 1 sample, 40 frames each, median per frame; one process, cases in order):

| Screen(s) | s / frame | added by the video | process memory after |
| --- | --- | --- | --- |
| a still PNG | 0.073 | – | 339 MB |
| one 720p H.264 | 0.108 | +35 ms | 380 MB |
| one 1080p | 0.161 | +88 ms | 384 MB |
| one 4K (3840 × 2160) | 0.355 | +282 ms | 607 MB |
| four 1080p, one file (4 offsets) | 0.328 | +255 ms | 933 MB |
| four 1080p, four files | 0.356 | +283 ms | 939 MB |

A final Cycles frame of the desk (640 × 360, 16 samples, 4 screens) took 5.3 s, so the video is
about 3–5 % of it; at the owner's 1920 px frames it is less. In previews (EEVEE, Material Preview) it is the main
cost: keep 1080p or less and offer "Make a lighter copy" above 1920 px. Blender reads each screen's frame again at
every frame change (no frame cache across Cycles renders); memory grows ~8 MB per 1080p screen in Cycles' textures
plus Blender's movie cache (its own limit: Preferences > System > Memory Cache Limit).

**Where it plays:** F12 and the background queue (both measured here: `bpy` is a background Blender, the same path
as 0515's night queue, Make > Animation and the product video – they render through `queue_runner.py` on a saved copy
of the project); EEVEE (measured, see the table); the 3D view's Material Preview / Rendered with auto refresh on (not
measurable here: no graphics card – the owner's PC check line). **Solid view** shows no picture (the app's Solid
colours are material colours): the screen shows its standby colour there.

### 2 · The video's file

- **Packing is broken for movies in 5.2.3** (measured, `results/pack_test.txt`): `Image.pack()` on a MOVIE image
  sets `packed_file` (813,679 bytes) and the .blend grows to 896 KB, but after `open_mainfile` the image has no
  `filepath`, `packed_file` is None and the screen renders magenta – the bytes are thrown away at load.
- **The carrier works** (measured): an Image datablock with `source = 'FILE'` packed with the video's bytes (and a
  fake user) keeps them: after reopening, `bytes(packed_file.data)` has the same SHA-256 (0 ms for 0.8 MB). A Sound
  datablock as carrier works too. So ★: **inside the project** – Add video copies the file into a carrier
  `FR video <name>`; `load_post` writes the bytes to `<cache>/screens/<sha256>.<ext>` once (skipped when there) and
  points the screen's movie image there (an absolute path in the cache, never saved as the user's choice: the carrier
  is the choice). The queue's saved copy carries the carrier too (`save_copy` copies everything). A project from the
  app opens on a client's PC with the app – which writes the cache again. Without the app the screens are magenta.
- **Size:** every save and every backup writes the video. ★ up to **100 MB** inside; above: "Keep it beside the
  project" (a folder `<project> screens/` beside the .blend, relative path; Save As copies it; the travel check names a
  missing file). A 12 s 720p H.264 is 0.8 MB, 1080p ~1 MB per 10 s at screen-recording quality, so 100 MB is minutes.
- **Codecs Blender's FFmpeg reads** (`bpy.app.ffmpeg` avcodec 62.28, measured here on Linux; the Windows build ships
  the same FFmpeg libraries): H.264 .mp4, H.265 .mp4, VP9 .webm, AV1 .mp4, ProRes .mov, MJPEG .avi, MPEG-4 .avi, WMV2
  .wmv, a portrait H.264 (720 × 1280) – all 50 / 50 frames. **To confirm on Windows** (PC check line): H.264 and H.265
  from a phone, and a screen recording from Windows (Game Bar, H.264). A file Blender cannot read: `has_data` False /
  0 frames → "Fresing Render cannot read this video (<file>). Save it as MP4 (H.264) – most screen recorders and phones
  do." Nothing is added.
- **A still and an image sequence** are the same thing: a still = a screen whose video is one picture (packed as a
  decal's picture is), a sequence = a folder of numbered pictures (carrier per picture would be heavy: ★ beside the
  project, or "Make a video of it" – the queue's own encoder).
- **Travel check (0512)**: today it checks licences only; S2 adds "videos": a screen whose video is beside the project
  and missing is named, with the words above.

### 3 · The screen's look

**Material** (`proto_panel.screen_material`): Principled BSDF – base colour near black (0.004), **emission colour =
mix(standby picture, video) by the state, strength = brightness × (state > 0)**, roughness / Specular IOR Level / coat
/ coat tint = the glass. The emission sits under the coat (5.x Principled), so a glossy coat reflects over the picture
as real glass does. State = `Object["fr_screen_state"]` (0 off, 1 standby, 2 video, 3 picture) read by an Attribute
node (OBJECT) and keyed CONSTANT – no driver. No shadow from the lit quad (`visible_shadow` off).

**Glass types** (`screen_core.GLASS`, pictures `img/glass_*`, 1280 px + 100 % crops of a 2560 px render, day hall: three
light strips above, a tall window on the left):

| Type | Settings | Seen |
| --- | --- | --- |
| Matt / anti-glare | roughness 0.38, specular 0.5 | lamps become a soft milky haze over the panel facing them; the monitors stay calm |
| Normal glass (glossy) | roughness 0.02, coat 1 | a sharp white lamp across the sloped touch panel; the window's edge on the monitors |
| Touch film (plastic) | roughness 0.18, specular 0.45, a fine bump | a smeared sheen – between the two |
| Rugged cover glass | glossy + a 4 mm pane 4 mm in front (transmission) | two reflections, a little depth at the edges; costs ~nothing measurable (39 s against 36 s for glossy at 1280 px) |
| Dark-tinted / privacy | coat tint 0.45 | darker picture, deeper blacks, the reflection stands out more |
| No glass (bare) | roughness 0.55, specular 0.25 | almost no reflection: looks printed – fits e-paper / status displays |

**Brightness** (`img/light_grid_cycles.jpg`, matt glass, strength 1 / 2.5 / 6): day hall – 2.5 reads as a lit screen,
1 looks dull, 6 starts to bleach the colours (AgX, below); night – 1 is enough (2.5 and 6 light the desk – Cycles lights
the room with the screen, no compositor needed); outdoors in the sun – 6 holds its own against the sky, 2.5 looks dim,
and the touch panel facing up still shows the sky's sheen. ★ Brightness from the scene's light
look (day 2.5, night 1, outdoors / sea 6) × a slider (0.25 – 4). The light looks are in `core/studio.py` / `world.py`:
S2 maps each to one of the three.

**Colour (AgX).** Measured (`exp_colour.py`, `results/colour_agx.json`: a flat screen straight on, black world, the
video's own pixels against the render, mean error over four spots in 0–255 steps): **Standard view, strength 1: 1.7 –
true colours.** The app's **AgX: strength 1: 13.1** (the HMI's green 58·198·119 → 102·174·125, amber duller),
**strength 2.5: 29.1** (green → 158·208·172: washed out, the dark background lifted 17·23·30 → 27·36·45). A counter
boost in the screen's material does not undo AgX – it fades bright saturated colours toward white by design: saturation
1.6 → 25.3, + gamma 1.3 → 22.5, saturation 1.8 / gamma 1.2 / strength 1.6 → 16.8 (and crushes the dark background to
black), AgX "Punchy" look 25.7 / 18.2. A photographed real screen does the same, which is why the day-hall pictures
still read as "a lit screen". So it is a choice (pick 16): ★ keep AgX with the modest auto brightness; or a "True
screen colours" tick that renders a close-up shot in Standard view (the whole picture changes); or screens always dim.

**Off / standby / playing** (`img/state_*`): off = the dark glass with its reflections (the near-black base);
standby = the app's calm picture ("Ready", a power symbol); playing. No moiré seen at 640–2560 px in Cycles: the video
is sampled once per pixel with the default (Linear) filtering and the denoiser does not smear it; EEVEE's mip-mapping
blurs a far small screen slightly (seen in the EEVEE pictures; fine).

### 4 · On a picked face

- **Picking** reuses `hover.look` (a click gives the CAD face, `fr_face_starts`, flat or round) and decals'
  `face_triangles` / `hover.face_shape` (the outline). **What carries over from decals:** the anchor (`anchor`,
  `normal`, `up` in part coordinates), `decal_geometry.frame` / `upright_axes`, per part (`Mesh`) or per copy
  (`Object`), the object as a child of the part with the MAX hide drivers, `relocate` / `carry_over` at a model update
  (1 mm, `lost` when the face is gone), the 0.2 mm lift. **What does not:** the cut-to-outline mesh (a screen is a
  rectangle, not the face's shape), the picture as packed image (the movie needs the carrier), the material (emission,
  glass), wrapping round a cylinder (a curved screen is later: refused with a line "Screens go on flat faces").
- **Fitting** (`screen_core.fit_in`): the largest axis-aligned rectangle of the shape inside the face outline
  (a margin, default 4 % of the short side), centres on a 13 × 13 grid + refinement, 40 halvings each – exact for a
  rectangular face, the largest that fits for an L-shape (tested: 16:9 in an L, `img/face_L`). The face's own "up"
  = decals' `make_upright`; "Turn 90°" swaps it (a portrait screen).
- **Shape:** 16:9 · 16:10 · 4:3 · 21:9 · own (width × height). **Video in it:** fit (black bars – CLIP extension),
  fill (crop), stretch – by the screen's UVs (`screen_core.video_uv`; `img/face_*`). Rounded corners: a mask in the
  material (a rounded-box distance node), radius in mm – a later nicety.
- **Corner drag** (`screen_core.drag_corner`, tested): the opposite corner stays, the shape is kept (the larger pull
  wins; Shift = free), a corner within a tolerance (6 px on screen) of a face corner snaps to it, else to an edge's line,
  and the rectangle never leaves the face (shrinks towards the fixed corner until it fits: "clamped"). The modal copies
  0298's Shape the route (`ops_route.py`: a POST_VIEW draw handler with the gpu UNIFORM_COLOR shader, `location_3d_to_
  region_2d` for the hit test, `region_2d_to_location_3d` at the handle's depth while dragging, Enter / right-click
  = done, Esc = back) – here the mouse ray is cut with the face's plane. Middle handles move one edge, a drag inside
  moves the screen. One undo step per drag (0565's rule for modals). **Stored:** only choices – face index, anchor
  frame (as decals), the rectangle in face coordinates (x0, y0, x1, y1 in mm), shape, fit mode, glass, brightness,
  the video's carrier name – the mesh is made from them.
- **A face that is not a rectangle:** the largest rectangle of the shape that fits; the rest of the face keeps its
  own look. A round face: refused (above). **Several copies of a part:** per part (every copy plays, ★ – a machine's
  HMI on every copy) or per copy (one copy), as decals; per-copy screens may play different videos.

### 5 · Ready-made screens

- **The single monitor you size** (`screen_core.Monitor`, `img/lineup_cycles.png`): diagonal in inches or mm and the
  shape; the active area from those; **bezel, depth, chin and stand by rules per style that keep their millimetres**:
  desktop 7 + 0.25 mm/" (24": 13 mm, chin 1.6x), HMI 14 + 0.45 mm/" (7": 17 mm, 15.6": 21 mm), wall TV 6 + 0.12 mm/"
  (55": 13 mm), pendant 18 + 0.5 mm/" (a grip frame), status 8 + 0.5 mm/". **By code** – a pack model scaled to size
  gets every millimetre wrong (the 7" HMI's frame scaled to 21" = 51 mm). The pack can later bring a dressed model per
  style as a "9-slice" (corners kept, edges stretched) – that keeps both a 7" and a 55" right; the code maker stays the
  fallback (CLAUDE.md "the app runs without the pack").
- **The set** (in order of use): HMI touch panel 7 / 10 / 15 / 21" (front-mounted in a cabinet door or on an arm);
  desktop monitor 22–27"; **control desk with two or three monitors** (the desk in the pictures: a sloped console face
  for an HMI + monitors on stands); wall TV / **video wall** (n × m of the TV, thin seams); handheld pendant / tablet
  10" (grip frame, an emergency-stop knob – invented shape); small status display 4–5" on a cabinet door.
- **Placing:** on a face (the HMI in a door: a cut-out is not needed – the body sits on the face, its back on it), on
  a surface ("put on floor" as props do: its stand on the surface under the mouse), on a wall, on an arm (a joint
  for the arm later). Sizes shown as "24″ · 610 mm" (0536's `units.show` for the mm; screens are named in inches
  everywhere, so the inch stays). Each ready-made screen is one object tree with the lit quad as a child – the same
  screen item as on a face, so steps, glass and video work alike.

### 6 · Start and pause – the user's controls

- **The screen's row** (a list "Screens" in the scene, like decals' list): video (Add video… / Use another), start
  at (mm:ss), loop, speed (0.25–4), shape, fit, glass, brightness, state when the animation starts (off / standby /
  playing). Simple first.
- **A "Screen" step** (kind `SCREEN`, the next free number at the end of `BLOCK_KINDS` – 17 today): which screen, and
  one of **Play from mm:ss · Pause · Go on · Show a picture · Standby · Off**; Build writes the offset and state keys
  from all of a screen's steps at once (`screen_core.plan_keys`: two keys per stretch, the state as CONSTANT keys;
  prototype checked against the rule on 150 random plans, the page on 200 × 300 frames). The step has a start, no
  length (a pause lasts until the next step). Clearing the keys at Build is the step's own job (only the screens' own
  offset / state curves).
- **The 3D view while posing:** auto refresh on; play / pause in the view are the time line's (the same keys).
- **Lead motions (0572) / stops:** a screen can show a **page** per stop ("Boom up" page = a time in the video, or a
  still): the Lead motion step's bake (`lead_motions.bake_step`, a key per frame) also keys the screen's offset to the
  page of the last stop passed; live, `lead_motions.apply` sets it (Python in the UI is fine there). Needs 0572a's
  stops in Blender (`FRLeadMotion` has none yet) – **later** (S6), after the steps.

### 7 · Client view and the 3D page

- **Client view:** the play key (`fresing.space_key`, in `lock.ALLOWED`) already plays the animation, and the screens
  play with it – nothing to build. ★ One extra button "Pause screens" (`fresing.screen_pause_all`, into `ALLOWED`)
  that sets a live, unsaved override (all screens hold their frame; mutes the offset curves while on) – for a
  presenter who wants to talk over a frozen HMI.
- **The 3D page:** measured in the pre-installed Chromium 158 (headless, `tasks/0579` scratch test): a muted
  `<video>` from a base64 blob inside the page autoplays (H.264, VP9 and AV1 all "probably", all play), a seek takes
  73–116 ms. A three.js `VideoTexture` on the screen's material (the .glb gets the first frame as its emissive
  picture; the page swaps the video in by the material's name) is ~40 lines in `fr_page.js`. Sizes: 0.8 MB for 12 s
  of 720p (+33 % as base64); phones decode 720p H.264 in hardware; iOS needs `muted playsinline` (autoplay rules).
  With the Film playing, the video's time follows the Film's (a seek per cut, play in between). ★ **decide later**;
  until then the page shows the screen's frame at the Film's start as a still (today `_SKIP_PROPS` drops `image_user`,
  so a movie would bake as frame 0 – S2 must make the still explicit).

### 8 · What else is near (short)

- **A camera move that ends on a screen** (0313's camera operator): worth it – a "Look at the screen" end pose that
  fills the picture with the screen's rectangle (the rectangle is known). The 10 s clip ends that way by hand.
- **The machine's own camera on a screen** (picture-in-picture): a second scene / camera rendered to a sequence and
  played on the screen – doable with the queue (render the camera first, then use its frames as the video); later.
- **The app's own render on a screen** ("the screen shows the machine"): the same as above with the main camera;
  a nice demo, later.
- **Touch highlights** (a finger tap mark): a ring decal on the screen keyed by the step ("Tap at …"); small; later
  with the pendant.
- **Sound:** Blender renders no sound from a picture on a surface; it would be a sound strip in the video editor,
  cut and silenced by the Screen steps (`video.py` has the music strips) – its own task, later.

### 9 · Prototype

`proto_panel.py` builds an invented hall corner, a control desk with a sloped console face (its top face is the
"picked face": `fit_in` gives a 16:10 area of 485 × 303 mm (22.5″) on a 900 × 373 mm face), two 24" monitors on stands, a 55" wall
screen, three invented push buttons; the HMI video at different offsets per screen. Jobs and times (Cycles CPU,
32 samples + denoise unless said):

| Job | Result |
| --- | --- |
| glass | 6 × 1280 px (36–44 s each) + 12 crops of 2560 px renders (border render, 7–13 s each) |
| light | 9 × 640 px, day / night / outdoors × 1 / 2.5 / 6 |
| states | off / standby / playing, 960 px (Cycles + EEVEE) |
| stills | play from 0, pause at 2 s, go on at 4 s; stills at 0 / 3 / 6 s (1280 px, Cycles + EEVEE); exact check by an ortho read-back of monitor 1: frames 1, 26, 51, 76, 101, 126, 151 show 0, 25, 50, 50, 50, 75, 100 = the plan (7 / 7) |
| clip | 10 s, 250 frames, 640 × 360, camera push-in ending on the HMI: Cycles 16 samples 5.3 s a frame median (first 5.9, max 8.5), 22 min in all; EEVEE 8 samples, one animation render call: 5.3 s a frame on average (1,316 s for 250 frames) on software OpenGL – no graphics card, so not a speed measure |
| lineup | 6 sizes made by code, 1.75 m pole (1600 px) |
| face | fit / fill / stretch, 21:9, L-shape (480 px) |

### 10 · Pick page

`tasks/0579_page/index.html` – one offline file: the stills, the two clips, the glass grid with crops, brightness,
states, sizes, the face cases, a working mock-up (steps on a time line drive the real test video by the prototype's
rule), 16 choices with ★ defaults and a Copy bar (`0579 pick: 1 inside · 2 as-is · …`). Checked headless at 1280 and
390 px (`page_check.py`, result in `page_check.json`): no script errors, no sideways scroll, every picture loads, the
page's rule = the prototype's on 60,000 frames of 200 random plans (4 frame rates, loops), the mock-up shows playing /
paused / standby at 1 / 3 / 6 / 9 s with the `<video>` at 4.02 s for 6 s. Artifact: https://claude.ai/artifact/5R5jQrF66KB2YfwwPLtbhd (private to the owner)

### 11 · Build table (after the picks)

| Task | What | Files | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| **S1** core | `screen_core.py` made the app's: sizes and styles, glass table, play plan → keys, fit / fill / stretch, rectangle on a face, corner-drag rules; tests | new `core/screens.py`, `tests/test_screens_core.py` | Opus · Medium | nothing – **can run now**, beside every lane |
| **S2** screen on a face | the screen item (per part / per copy), the screen material (one Image datablock per screen – EEVEE), the video carrier + writing it out at `load_post`, the Screens list and row, Add screen… (click a face), model update carry-over, brightness from the light look, travel check words, Solid view colour; saved fields recorded (`compat_fields.py`); tour stop, PC check line (incl. Windows codecs), function entry, guide section, lesson step if on a learning set | new `blender/screens.py`, `ops_screens.py`, `ui_screens.py`; additive `props.py`, `reimport.py` (one call), `travel_check.py`, `places.py`, `functions.py`, `tour.py`, `pccheck/checks.py` | Opus · High | S1; the decals lane free (anchoring shared); the baseline note (a new saved family: `FAMILY_DATA`, `COMPAT_SETS`) |
| **S3** corners | the corner-drag modal: handles, snapping, Shift free, move / edge handles, one undo step per drag | new `blender/ops_screen_shape.py` | Opus · Medium | S2 |
| **S4** Screen step | kind `SCREEN` at the end of `BLOCK_KINDS`, keys at Build from all steps of a screen, the step's box, clear on Stop | `props.py`, `animation.py`, `ui_motion.py`, `blender/screens.py` | Opus · High | S2; the animation lane free (`animation.py`, `ui_motion.py` – 0480 chain) |
| **S5** ready-made screens | the monitor maker in five styles, the control desk (2–3 screens), the video wall; on a surface / face / wall; inches + mm | new `core/screen_models.py`, `blender/screen_models.py`, `ops_screens.py` (add) | Opus · Medium | S2; pack twins later (Assets lane, 0362 kind) |
| **S6** Client view, pages | "Pause screens" in the Client view; lead-motion pages (if picked) | `lock.py` (ALLOWED), `lead_motions.py`, `blender/screens.py` | Sonnet · Medium | S4; 0572b for pages |
| **S7** 3D page | only if picked: VideoTexture, still fallback, Film sync | `web3d.py`, `fr_page.js`, `core/web3d.py` | Opus · Medium | S4; the Web 3D lane free |

S1 is pure Python and touches nothing shared. S2 and S5 add new files and only append to shared ones (lane runs).
S4 edits `animation.py` (core shared: a full run). Sound is not in the table (pick 15 = later).

### Open points

- **Windows:** codecs from a phone and from a Windows screen recorder, and live playback in Material Preview /
  Rendered on the RTX 3090 – only the owner's PC (a PC check line in S2: a screen plays 10 frames, frame code read
  back).
- **A 4K or long video in a preview:** +0.28 s a frame on 4 cores here; on the owner's 24 cores less – measure in S2.
- **The carrier** keeps the bytes in RAM while the project is open (0.8 MB here; 100 MB at the limit) – S2 measures a
  100 MB save / open.
- **Matt glass on a panel that faces the ceiling lamps** turns milky (pictures) – true to life, but the default per
  kind may need the owner's eye.
- Not measured: the Image editor / VSE paths, motion blur across a pause (keys are on whole frames, so a sub-frame
  sample sees the same video frame – fine), EEVEE's live viewport on a real GPU.
