# 0596 – Study: the AI helper round 2 – looks like the real machine, shots a human would make, easy to animate (findings only)

**Who:** worker · **Status:** done – findings; waits for the owner's picks · **Branch:** `claude/intelligent-hopper-v752nr`
**Started by:** lead, 10 Dec 2026 (owner 18:43: "further research into the AI helper in the app, to actually make the
visuals human inspired and original, but making it easy to animate and change materials to look like the actual thing
and such"; box 18:4x: the photo route and the helper's own window included) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0596-study-ai-helper-looks.md`, `tasks/0596/`,
`tasks/0596_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Not:** deciding 0593's open choices (its pick page is still with the owner – build on its ★ answers and say where a
different pick changes this study); imitating a named living artist, studio, photographer or brand's look, or copying
anyone's renders, photos or presets; the owner's photos or models in the repository; the Fresing 400.
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0593 proved the helper can **do** things in the app (20 plain tools, 10 of 10 requests right with a stand-in
model). This round is about **how good the result looks**: the helper should help a user get a picture or film that
looks like the real machine and like an experienced person made it – with original choices per project, not one stock
look – and make materials and animation quick to change.

## Do

1. **Materials like the real thing:** from part names, the paint the STEP carries (0340), sizes and the user's words
   ("RAL 5010 frame, hot-dip galvanised grating, stainless covers, black rubber hoses") → the app's own looks / pack
   finishes (`core/` material ids, 0360's pack, the material picker 0273), wear / dirt where real machines get it.
   **The photo route (owner 18:4x: include it):** a photo of the real machine → suggested looks per part group, only
   when the user ticks it (0593 choice 5) – what leaves the PC, cost, how sure it is, how the user checks and corrects. Measure on invented models: how many parts get
   a right look with names only / + paints / + words / + a photo.
2. **Shots a human would make, original each time:** what experienced product photographers and animators do (camera
   height, lens, light direction, reflections on paint, background vs. machine size, pacing of a move, holds before and
   after a motion) written as the app's own rules – described in plain words from general practice, no one's work
   copied. How the helper varies them per project (the machine's shape, its use, the brand colour) so two projects do
   not look alike, and how the user says "more like this / less like that".
3. **Easy to animate:** the helper turns "show the boom going up, then the trolley out, then a slow orbit" into lead
   motions (0572), steps and camera moves (0580 / 0313); it checks the motion with 0593's "left behind / distance"
   checks and a check picture before the user accepts.
4. **The helper's own window (owner 18:4x):** it should look made by people, in the app's own style – not a generic
   AI chat box. Its place (0593's A3 Ask box / a function window), the step cards, how proposals show on the model,
   wording; light / dark modes (0549) and the side panel's look (0481a). A clickable mock-up (one HTML in `tasks/0596/`,
   embedded in the pick page) with 2–3 directions, original – no other product's chat look copied.
5. **Prototype (branch only):** with the app's real functions on two invented test models (e.g. the test crane and the
   gantry): names-only vs. +words materials, three shot proposals per model following the rules, one animated request
   – stills at 2560 px (+ 100 % crops of paint / metal) and a short clip. If the session has no API key, say so plainly
   and write the model's calls out by hand as 0593 did; mark what still needs a real model (0593's task A0).
6. **Report:** In short (plain words), what exists, ways compared on one table (rules in the app vs. the model's own
   taste vs. a picture model; cost per request; what leaves the PC), prototype with numbers and pictures, proposed
   tasks for the "Helper" lane cut as study 0585 says (after 0593's A-tasks), **Choices for the owner** (≤ 5, ★ each)
   as a pick page `tasks/0596_page/index.html` (one offline file, Copy bar), "For the lead" (shared files).

## Done when

- [x] report + pick page as above; pictures at 2560 px; what was measured vs. written out by hand said plainly
- [x] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Done – findings only** (10 Dec 2026, Claude Code on the web, branch `claude/intelligent-hopper-v752nr`). No app file
changed. Pick page: `tasks/0596_page/index.html` (one offline file, the mock-up inside it); mock-up also on its own:
`tasks/0596/mockup.html`; scripts in `tasks/0596/proto/`, results in `tasks/0596/results/`, pictures in `tasks/0596/img/`.
Measured on the 4-core web machine (Blender 5.2.3 as a Python module, Cycles on the processor), on invented models
only – not on the owner's PC. **No AI answered in this study: the session has no API key.** Every call "the helper"
made was written out by hand before the run (as 0593 did) and run through the app's real functions; what only a real
model can show is marked **(A0)** below.

### In short (for the owner)

- **Looks: your words are where the gain is.** On two invented machines (a hydraulic skid, 332 placed parts; a CNC
  router, 403), the app's sorting by names alone gets **72 % / 93 %** of the placed parts the right look. The paint
  the STEP file carries adds only **+2 %**, and on some parts it makes things worse (below). A sentence like
  "RAL 5010 frame, hot-dip galvanised platform and grating, yellow RAL 1003 handrails, stainless covers, black rubber
  hoses" brings it to **86 % / 95 %** with a words table in the app (no AI), **91 % / 96 %** with the helper reading it
  (stand-in), **94 % / 98 %** after the helper asks about what is left and you answer one line.
- **The photo route works for "which part is which colour", not for exact paint codes.** Read from a phone-like photo of the test crane, the colour in plain words (yellow, dark grey, dark blue …) was right for 5 of 6 painted parts – the exact RAL code for none (middle ΔE 26: sun, shade, the camera's tone curve and its colour cast all move the colour far more than the step between two RAL colours). Your RAL codes stay
  the truth; the photo fills in what your words did not say. It leaves the PC only when you tick it; one photo costs
  ≈ 0.5–1.3 US cents.
- **Shots: the app can make them itself, from its own rules – no AI needed.** Nine plain rules for a still and five for
  a move (camera at three-quarters, eye height by the machine's shape, key light from the other side, background
  against the paint, holds before and after a motion, speeds …), varied per project by its name, shape, use and main
  colour. 200 invented projects: **600 shots, 0 rule breaks, 0.2 % of project pairs got a similar hero shot**;
  "Three others" gave a new hero 196 times in 200; three "more like this" on a dark, low shot moved the dark share of
  the next proposals from 40 % to 75 %.
- **Motion: one sentence became a checked 23-second clip.** "Show the boom going up, then the trolley out, then a slow
  orbit" → 2 joints + the cylinder, 4 test moves (nothing left behind; the trolley 3.4 → 4.9 m from the boom's pin),
  one lead motion of 10.3 s and a 60° orbit of 10 s, built in 0.1 s with no warning, and a check picture of the end
  pose.
- **The helper's window: a clickable mock-up with three directions** (A: the Ask line in Search, 0593's ★; B: a Helper
  window of its own; C: cards beside the model) in the app's own look, dark and light. The steps are the side panel's
  step rows, not chat bubbles. Recommended: ask in Search, and open the Helper window when the answer has pictures or
  many steps.
- **Cost per request (estimates, 0593's counting):** looks ≈ 2.2 US ct, shots ≈ 1.6 ct, the motion request ≈ 2.8 ct on
  Sonnet 5.5 (Opus about double); a photo adds 0.5 ct (1920 × 1080) to 1.3 ct (a full phone photo).
- **Two import faults found on the way** (for the lead, not fixed here): a CAD material "Steel, Mild" beats the part's
  colour, so a painted frame renders as bare steel; the CAD material "Aluminum - Anodized Clear" is read as clear
  glass.

### What exists in the app today

| For | What is there | What the helper would use |
| --- | --- | --- |
| Looks | the sorting rules (`core/rules.py`: fasteners → part-type library → CAD material → CAD colour → Unsorted), 88 materials (`core/materials_lib.py`), 25 finishes (`core/finishes.py`), wear / rust / finish per group (`FRMaterialGroup`), RAL table + nearest colour by Lab (`core/ral.py`, `core/colour_words.py`), the pack looks under the same ids (0354–0365), the material picker (0273) | one tool `set_look(group or parts, material, colour, wear)` on top of `logic.ensure_group` / `apply_rules` / `refresh_group_materials` (the prototype's `set_look`) |
| Shots | `cameras.add_camera` + `fit`, 5 light looks and 6 lightings (`core/studio.py`, `rotation_for`), 11 backgrounds (studio colour, sky, HDRI, sea, deck, quay, halls), saved scenes; 0580's Cameras window (study), 0313's camera moves | the rules as `core/shot_rules.py` → three saved scenes; the helper only picks and explains |
| Motion | joints, cylinders, mechanisms; lead motions (0309, rows with windows and easing; 0572 = lead motions of lead motions); animation steps LEAD and CAMERA (orbit, path); `animation.bake`; 0593's tools with "left behind / distance" checks | `add_joint`, `set_joint` (test move), `lead_motion`, `build_animation` + the pacing rules (A1–A5) |
| Window | 0593 A3's Ask box in Search (0537c), function windows (0282), the side panel's look (0481a: step bars, shaded rows), light / dark modes (0549) | step rows with Accept / Skip / Undo, the cost line, what leaves the PC |

### Ways compared

| | Rules in the app | The model's own taste (text) | A picture model (it looks at pictures) |
| --- | --- | --- | --- |
| **Looks** | words table: RAL codes, colour / material words, part words in EN / NL / DE – 86 % / 95 % of placed parts | reads any wording, asks about the rest – 91–94 % / 96–98 % (stand-in; **A0**) | a photo of the real machine → which part is which colour – measured: colour family right for 5 of 6 parts, the exact RAL for none (**A0** for finding the parts) |
| **Shots** | 9 + 5 rules, varied per project: 0 rule breaks in 600, 0.2 % alike | free camera numbers: may vary more, may break rules (**A0**) | judges 3 small previews and picks (**A0**) |
| **Motion** | pacing rules: holds, speeds by size, overlap, orbit speed | splits the sentence into joints, steps and order – 0593 proved the tools; the split is **A0** | a check picture for the user, not needed by the model |
| **Original per project** | yes – the project picks the variation (seeded), "more / less like this" per user | yes, but not repeatable | – |
| **Cost per request** | nothing | looks ≈ 2.2 US ct, shots ≈ 1.6, motion ≈ 2.8 on Sonnet 5.5; Opus ≈ 2 x | + 0.5 ct a photo (1920 × 1080), + 1.3 ct a phone photo, + 0.5 ct three 1024 px previews |
| **What leaves the PC** | nothing | your words, part / group names, sizes (0593 choice 5 ★) | + the photo or the previews – a picture of the machine |
| **Without a key / offline** | works | – | – |

Prices: Opus 5.5 $4 / $20, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50 per million tokens in / out; a picture is
⌈w / 28⌉ × ⌈h / 28⌉ tokens (long edge up to 2,576 px, at most 4,784 tokens), billed as input
(platform.claude.com/docs: about-claude/pricing, build-with-claude/vision, read 10 Dec 2026). Anthropic says uploaded
pictures are not used to train models; the vision page warns of mistakes on small, rotated or low-quality pictures and
says nothing about colour accuracy – the app reads colours itself (below). Counting: `proto/cost.py` with 0593's
`cost.py` unchanged (characters / 3, 150 thinking tokens a turn, tools cached) – **estimates, A0 measures them**.

### Prototype (branch `claude/intelligent-hopper-v752nr`; scripts copied to `tasks/0596/proto/`)

**1 · Looks on two invented parts lists** (`parts_lists.py`, `bench_materials.py` → `results/materials.json`; pure
Python, the app's own `core/rules.py` sorting). Names mix English, Dutch and German ("Onderstel balk",
"Rahmen Quertraeger", "Roosterplaat", "Faltenbalg", "Kabelrups"), ISO fasteners and "Part47"-style leftovers. "Right"
= the right kind of look (paint, galvanised, stainless, rubber …) and, for paint, ΔE ≤ 10 to the true colour.

| What the helper has | Skid: placed parts | Skid: names | Router: placed parts | Router: names |
| --- | --- | --- | --- | --- |
| names only (the app today) | 239 / 332 (72 %) | 24 / 55 (44 %) | 376 / 403 (93 %) | 28 / 41 (68 %) |
| + the STEP's paint / material | 246 / 332 (74 %) | 28 / 55 (51 %) | 382 / 403 (95 %) | 31 / 41 (76 %) |
| + your words, rules in the app (`look_words.py`, no AI) | 287 / 332 (86 %) | 45 / 55 (82 %) | 384 / 403 (95 %) | 33 / 41 (80 %) |
| + your words, the helper (stand-in, written by hand) | 303 / 332 (91 %) | 48 / 55 (87 %) | 385 / 403 (96 %) | 34 / 41 (83 %) |
| + one answer to its question (stand-in) | 313 / 332 (94 %) | 52 / 55 (95 %) | 394 / 403 (98 %) | 38 / 41 (93 %) |

- The router scores high on names alone because its parts are mostly standard (profiles, rails, feet) – the library
  knows them; the skid is mostly welded and painted, and names say nothing about paint.
- **The STEP made 1 part worse on each machine:** the CAD material "Steel, Mild" / "S355J2" beats the part's colour
  (task 0287's order), so a painted frame becomes bare steel; and a grating that inherits its assembly's blue (as
  Inventor does) is painted blue instead of galvanised. A material says what a part is *made of*, not how it *looks*.
- The words table misses what it has no word for (a lifting lug, a knee rail, a hood) and once took "Hose fitting" for
  a hose; a model reads those from context (**A0**). Still wrong after the answer: a clevis pin, an M8 screw and
  "Part112" (skid); a collet nut, a sensor and "Part23" (router) – too small to matter in a picture.
- The helper's question is the cheap win: "Three parts are not in your words: ramp plate, gauges, cable glands – what
  are they?" One line back ("the ramp plate is galvanised too, gauges stainless, cable glands black, the nameplate
  aluminium") fixed 10 more placed parts on the skid, 9 on the router.

**2 · Looks in Blender, test crane and gantry** (`looks_bpy.py`): import, names only, then the words through one tool
`set_look`. Crane words: "yellow RAL 1003 boom and pedestal, anthracite base and trolley, the cover in RAL 5010 blue, a
black cylinder; it has been in service a few years" → 4 calls (wear 0.25 / 0.15 / 0.1 from "a few years"); gantry: "light
grey RAL 7035 machine stand and bed, the gantry in RAL 5015 sky blue, black servo motors, a brushed stainless spindle,
an aluminium block on the table" → 5 calls.
Pictures: `img/crane_names_only.jpg` vs `img/crane_shot1.jpg`, gantry likewise; 100 % crops of paint and metal
`img/*_crop1.png`, `*_crop2.png`. Render times (2560 × 1440, 64 samples + denoise, Cycles on the 4-core processor): crane 320 /
352 / 242 / 475 s, gantry 336 / 325 /
211 / 336 s (names only / shots 1–3); import 3 s / 1 s. The words changed what they should: the crane's
boom, pedestal, base, trolley and cover were all light grey (paint RAL 7035) on names alone – the cylinder was already
black (the library knows a hydraulic cylinder); the gantry's sides and beam went sky blue, its motors black. Light wear
0.25 is hardly visible at 100 % on a clean overcast picture (crop 1) – "a few years in service" may need more than the
app's wear gives today (a question for the looks lane, not this one).

**3 · The photo route** (`photo_pick_bpy.py` → `results/photo_pick.json`). The only "photo" this session can make: the
crane in its true look, rendered outdoors (quay, sun 30° high, 1280 × 720), then given what a phone photo has – a warm
cast (red × 1.10, blue × 0.86, white balance off) and ½ stop under. Each painted part's pixels were read where the part
is seen; its colour snapped to the nearest RAL by Lab (as the app names colours).

| Part | True paint | Read as it is | Lit third | Lit third, cast taken out (grey world) |
| --- | --- | --- | --- | --- |
| Boom | RAL 1003 (yellow) | Brown ✘ · RAL 8001 · ΔE 55 | Yellow ✔ · RAL 1020 · ΔE 57 | Yellow ✔ · RAL 1020 · ΔE 63 |
| Pedestal | RAL 1003 (yellow) | Brown ✘ · RAL 8000 · ΔE 55 | Orange ✘ · RAL 1011 · ΔE 42 | Yellow ✔ · RAL 1011 · ΔE 47 |
| Base | RAL 7016 (dark grey) | Dark grey ✔ · RAL 8014 · ΔE 14 | Dark grey ✔ · RAL 7013 · ΔE 16 | Dark grey ✔ · RAL 7043 · ΔE 13 |
| Trolley | RAL 7016 (dark grey) | Dark grey ✔ · RAL 7021 · ΔE 7 | Dark grey ✔ · RAL 7011 · ΔE 12 | Dark grey ✔ · RAL 7015 · ΔE 14 |
| Cover | RAL 5010 (dark blue) | Dark blue ✔ · RAL 5008 · ΔE 26 | Dark blue ✔ · RAL 7024 · ΔE 27 | Dark blue ✔ · RAL 5001 · ΔE 23 |
| Cylinder barrel | RAL 9005 (black) | Black ✔ · RAL 8022 · ΔE 12 | Dark grey ✘ · RAL 7039 · ΔE 40 | Dark grey ✘ · RAL 7012 · ΔE 40 |

✔ = the colour in plain words (the app's own `colour_words.plain`) is the true one. **Exact RAL: 0 of 6 in every
column. Plain colour: 4 / 4 / 5 of 6.** The middle
ΔE was 26 as read and grew to 40 after the "correction": grey world
assumes the picture averages grey, and a quay picture is mostly blue sky and sea, so it pushed every colour the wrong way.
What moves a colour in a photo – sun and shade on the same part, the camera's tone curve (here the app's own AgX, as a
phone has its own), white balance, exposure – is far bigger than the step between two RAL colours (ΔE ≈ 5–10). So a
photo can say *which part is yellow and which is dark grey*; the code comes from the user's words, the STEP file or the
user's pick in the material picker. Rendering the photo took 47 s.

What a real photo adds that this cannot test: which part is where (the model's job – **A0** with real photos of
invented or public machines), shadows across a part, dirt, glare, other things in front. How the user checks: the
helper shows the photo with a numbered dot on each part it read and the colour family it read ("yellow", "dark grey")
beside the look it proposes – never a RAL code taken from the photo alone (measured above: none came out right); where
the family agrees with the user's words it says so, where it differs it asks; every colour is a step to Accept or Skip,
and a RAL code in the user's words always wins.

**4 · Shots from rules** (`shot_rules.py`, `bench_shots.py` → `results/shots.json`; pure Python). The rules, in the
app's own words (general practice, no one's work copied):

| | Rule |
| --- | --- |
| S1 | A three-quarter view: 25–45° round from the machine's front, never straight on, never straight from the side |
| S2 | Eye height by shape: a tall machine from low (it looks big), a long one from a little above its top, a compact one from about its height |
| S3 | Lens by place: 35–55 mm for the whole machine outdoors, 50–85 mm in the studio, 85–135 mm for a detail – no wide-angle bulge |
| S4 | The key light from the side the camera is not on, 35–70° round from it, 25–45° high (the sun lower and more across) |
| S5 | Paint shows its colour, metal shows reflections: a light look with a soft source for paint, something bright to reflect in for metal |
| S6 | Background against the paint: a dark machine on a light ground, a light one on a dark ground, a faint opposite hue |
| S7 | Big machines in a place that fits their use (quay, deck, hall) or with a person for scale; small ones may stay in the studio |
| S8 | The machine fills 70–85 % of the picture's width – in an animation, the whole motion does (found by the check picture, below) |
| S9 | Sharp where it matters; a little blur only for a detail shot |
| A1 | Hold 0.8–1.2 s before a motion and 1.0–1.5 s after it |
| A2 | The far end of a moving part at most 0.6 m/s (0.25 m/s for parts under 1 m), × 1.6 for a smooth start and stop, at least 1.5 s |
| A3 | One motion at a time; the next starts in the last 10–20 % of the one before |
| A4 | A camera orbit at most 8°/s (6°/s "slow"); a full turn of a big machine 45 s |
| A5 | No cut shorter than 2 s or longer than 10 s without something happening |

How it varies per project: the project's name and part names pick the corner (left / right), the height in its band,
the lens, the light look and the ground colour; the machine's shape picks the bands, its use the places (lifting →
quay / deck; machining → hall), its main paint the background. "More like this / less like that" moves the middle of
each band (height, lens, dark / light, studio / place) and weights the light looks – kept per user, never in the project.

| Measured over 200 invented projects | |
| --- | --- |
| proposals / rule breaks | 600 / 0 (28 broke S6 before the background rule was fixed; a slow orbit broke A5 before 5 → 6°/s) |
| project pairs with a similar hero shot | 44 of 19,900 (0.22 %); 169 different heroes of 200 |
| same project, same proposals | 200 / 200 (repeatable) |
| "Three others" changed the hero | 196 / 200 |
| near-twin machines (same size, same paint, names one letter apart) with the same hero | 5 / 100 |
| three "more like this" on a low, dark, 55 mm shot | dark shots 40 → 75 %; camera height 1.07 → 1.01 × the machine; lens 67.5 → 63.7 mm |

The crane's three (long machine, lifting, main paint anthracite): **Hero** – overcast on the quay, from the front left,
camera at its top, 49 mm; **Other side, other light** – white studio, light warm-grey ground, 58 mm; **Detail** – the
quay again, 103 mm, a little blur. The gantry's (compact, machining, light grey): overcast in the factory hall, 39 mm;
product studio on a dark ground, 83 mm; detail 85 mm. All rendered at 2560 × 1440: `img/crane_shot1…3.jpg`,
`img/gantry_shot1…3.jpg`.

**5 · One animated request** (`looks_bpy.py --clip`, the crane): "Show the boom going up, then the trolley out, then a
slow orbit." The calls, written out by hand, run by 0593's `Helper` (`tasks/0593/proto/helper_bpy.py`) on the real
functions:

| # | Call | What the app said |
| --- | --- | --- |
| 1 | add_joint Boom, turn about BOOM.PIN, up = plus, −2 … 37° | Rotate joint 'Boom' on BOOM.ASM |
| 2 | add_joint Trolley, slide along the boom, riding on Boom, 0 … 1750 mm | Slide joint 'Trolley', riding on Boom |
| 3 | add_cylinder on PEDESTAL.LUFF.PIN / BOOM.LUFF.PIN | 'Boom' now stops at −1.5° … 37.6° (rod fully in / out) |
| 4–7 | test moves Boom 30°, Trolley 1.5 m, both back | left behind: nothing; the trolley 3.4 → 4.9 m from the boom's pin |
| 8 | lead_motion "Boom up, trolley out": Boom 0 → 30° at 0–67 %, Trolley 0 → 1.5 m at 61–100 %, 10.3 s | slider at 50 %: boom 25.5°, trolley 0; at 100 %: 30°, 1.5 m |
| 9 | build_animation: hold 1.0 s, the lead motion, a 60° orbit in 10 s, hold 1.2 s | 573 frames (≈ 23 s at 25 fps), no warnings, 0.1 s |

The times come from the pacing rules, not from the model: the boom's far end travels 2.6 m → 6.9 s; the trolley 1.5 m
→ 4.0 s; 15 % overlap → 10.3 s. Check picture of the end pose at 2560 px: `img/crane_clip_end_pose.jpg`; the clip:
`img/crane_clip.mp4` (640 × 360, 8 samples, 573 frames in 37 min – a check, not a finished film). **The check
picture caught a fault in the first run:** the camera was fitted to the crane at rest (rule S8), so at the end pose the
boom's tip and the trolley were out of the picture (`img/crane_clip_end_pose_v1_fit_at_rest.jpg`). Fixed in the
prototype: for an animation the camera is fitted to the whole motion – the crane at 0 %, 50 % and 100 % of the lead
motion (`img/crane_clip_end_pose.jpg`). The price: at rest the crane fills less of the picture; an orbit or a slow
push-in can win that back (A-rule to add when H0 is built).

**6 · The window** (`mockup_src.html` → `mockup.html` via `make_page.py`). Three directions, original, in the app's
colours (Blender 5.2.3 Dark and Light as measured in 0549), dark and light:
- **A · Ask line in Search** (0593's A3 ★): one line beside Find; the answer as short step rows; the model shows each
  step you accept. Smallest; three shot pictures and a photo get cramped.
- **B · Helper window** (Fresing › Helper…, made like Settings / the function windows, 0282): tabs Looks · Shots ·
  Motion · Done before; your words on one plain line ("You asked: …"); the steps as the side panel's step rows (0481a:
  a green bar with the number, a shaded row, amber for test moves, grey for a question); swatches, three shot pictures
  with Use / More like this / Less, the lead motion's slider, the check picture; at the bottom what leaves the PC and
  the cost.
- **C · Beside the model:** the same rows in the left panel; numbered marks on the parts the next steps touch and
  colour tags once accepted; the three shots as a strip under the view.
- What makes it look made by people and not a chat box: no bubbles, no avatar, no typing dots, no "AI" sparkle; the
  user's words as a plain line, the helper's work as the app's own step rows and buttons; every accepted step is one
  Ctrl+Z; the side panel's states change as if the user had clicked.

### What still needs a real model (0593's task A0, with a key)

- How well a real model reads looks from words in any wording and language, and which questions it asks (the stand-in
  calls were written to be right).
- Finding the parts in a real photo, and whether its colour judgement is any use beside the app's own reading (here
  the app read the colours; the model only has to say which part is which).
- Whether the model's own taste adds anything to the shot rules, or only breaks them.
- Splitting a motion sentence into joints, test moves and the order; the real tokens, seconds and cost.

### Proposed tasks (lane "Helper", after 0593's A-tasks; cut as study 0585: an API piece first, then pieces side by side, one owner per file)

| Task | What | Files | Model · effort | Order |
| --- | --- | --- | --- | --- |
| **H0** | **"Propose three shots" without AI:** the rules S1–S9 / A1–A5 as `core/shot_rules.py` (from `tasks/0596/proto/shot_rules.py`), three saved scenes in 0580's Cameras window, "Three others", "More like this / Less", the taste in a small per-user file (`<config>/fresing_taste.json`, never in the project); function entry, guide, tour stop, PC-check line | `core/shot_rules.py`, `blender/shot_proposals.py`, the Cameras window's file (0580's), `tests/test_shot_rules.py` | Opus · Medium | can start once 0580's window is merged – needs no key |
| **H1** | **The helper's look / shot / motion tools (the API piece):** `set_look`, `list_groups`, `ask` (a question card), `propose_shots` / `use_shot` (H0's rules), `lead_motion`, `build_animation` with the pacing rules; recorded answers for tests | `core/helper_tools.py` (adds to 0593's A1), `blender/helper.py` (A2's), `tests/test_helper_looks.py` | Opus · High | after 0593's A1 + A2; first of this lane |
| **H2** | **Looks from words without AI** (the fallback and the helper's first pass): `core/look_words.py` – RAL codes, colour and material words, part words in EN / NL / DE; a "Describe the looks" line in 3 Looks; the question about what is left | `core/look_words.py`, `blender/ops_looks_words.py`, `tests/test_look_words.py` | Sonnet · Medium | after H1, beside H3 / H4 |
| **H3** | **The photo route:** a ticked photo (one at a time), the app reads each part's colour family itself (plain words – no RAL code from a photo; no grey-world correction, it made colours worse), the model only says which part is where; dots on the photo, a step per colour; `COMPANY-USE.md` line (a picture leaves the PC) | `core/photo_colours.py`, `blender/helper_photo.py`, `docs/COMPANY-USE.md` | Opus · High | after H1 + A0's photo test |
| **H4** | **The window** in the direction the owner picks (mock-up `tasks/0596/mockup.html`): step rows with pictures, swatches, the shot strip, the slider, the check picture; light and dark | `blender/ui_helper.py` (0593 A3's file – after A3, never beside it) | Opus · Medium | after 0593's A3, beside H2 / H3 |
| **H5** | Guide chapter, search words, tour stop and PC-check lines with recorded answers, a lesson step | `docs/USER-GUIDE.md`, `tour.py`, `pccheck/checks.py`, `functions.py` | Sonnet · Low | last |

0593's choices that change this plan: **"A model on your own PC"** – the photo route (H3) then needs a local vision
model (not looked at); **"Nothing leaves the PC"** – no H3, the rest unchanged; **"Runs at once; undo afterwards"** –
the step rows lose Accept / Skip and the mock-up's Accept all is the only button; **A0 picks Haiku** – the words still
work with the app's table first (H2), the photo route needs testing again.

### Choices for the owner (the pick page)

1. **Where the helper's answers show** – ★ ask in Search (0593's Ask box); an answer with pictures or many steps opens
   the Helper window (A + B) · only the Ask line in Search · only a Helper window · beside the model (C).
2. **Looks from your words** – ★ the app's rules first, the helper reads your words for the rest and asks about what is
   left · rules only, no AI (a words table) · the helper decides every look.
3. **A photo of the real machine** – ★ only when you tick it, one photo; it gives each part's colour family (measured:
   5 of 6 right, exact RAL 0 of 6), shown on the photo as a step to accept · not at all · only on the PC: you click each
   part on the photo, no AI.
4. **Who makes the shots** – ★ the app's own rules make three (no AI); the helper picks, explains and nudges by your
   "more like this" · the helper chooses camera numbers by its own taste · the helper looks at small previews and picks.
5. **What comes first in the Helper lane** – ★ "Propose three shots" as a button in the Cameras window, no AI (H0) ·
   looks from words · motion requests.

### For the lead

- **Shared files the build touches:** 0580's Cameras window (H0), `core/helper_tools.py` / `blender/helper.py` /
  `blender/ui_helper.py` (0593's A1 / A2 / A3 – H1 and H4 come after them, never beside), `docs/COMPANY-USE.md` (H3),
  the function list, tour and PC check (H0, H5). No saved project data except saved scenes and looks the user
  accepts – the taste file is per user, outside the project (no `fields.json` entry).
- **Import lane (not this lane):** (1) "Steel, Mild" / "S355J2" as CAD material beats the part's colour – a painted
  frame renders as bare steel (0287's order: maybe "a CAD colour that is not the default grey wins over a plain steel
  material"); (2) `core/cad_materials.lookup("Aluminum - Anodized Clear")` gives `glass_clear` ("CLEAR" matches glass
  first); (3) a galvanised grating that inherits its assembly's colour is painted – the part-type library knew it was a
  grating. Each a small fix with a test.
- **0549 / 0481a:** the mock-up uses Blender Dark / Light as measured in 0549 and the step rows of 0481a; the amber of a
  test move should become a named colour in `core/colours.py` when H4 is built.
- **The pacing rules** (A1–A5) are useful beside the helper too: 0580 / 0313's camera moves and the product video
  (`product_video.py`) could use the same `core/shot_rules.motion_seconds` / `orbit_seconds`.
- **Not done here:** nothing ran with a real model; the clip is a check render (few samples), not a finished film; the
  owner's PC was not used.
- **How it was done:** one worker session; one helper agent read Anthropic's vision, pricing and data-retention pages
  (10 Dec 2026). No GitHub test run (only `tasks/` files). Leftover branch for the owner to delete once read:
  `claude/intelligent-hopper-v752nr` (the prototype and the pictures' scripts; everything the build needs is copied in
  `tasks/0596/`).
