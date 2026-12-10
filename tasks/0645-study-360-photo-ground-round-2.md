# 0645 – Study: the 360° photo background round 2 – the machine really stands in the photo (findings + prototype + pick page)

**Who:** worker · **Status:** done – findings (pick page `tasks/0645_page/`) · **Branch:** `task/0645-photo-ground-round-2`
**Started by:** lead, 10 Dec 2026 (owner 22:36 + "Go" 22:57) · **Model:** Opus · effort High
**Area:** findings only: this file (report), `tasks/0645/` (scripts, measurements), a pick page `tasks/0645_page/`
(index.html + img/). Every push `[skip ci]`, touching only these and this task's TASKS.md row. **No change to
`fresing_render/`** – prototypes patch the app's own code at run time in a script, as study 0570 did
(`tasks/0570/fixes.py`).
**Not:** the photo libraries and the picker (0506–0512, done); a paint layer that takes a photo ground (0632 – a
ground *texture*, another thing); the ground under Sky and under a 360° photo with no photo picked (0638, F5); built
backgrounds (Backgrounds lane); terrain (0627).

## The owner's words (10 Dec 2026, lead chat 22:36)

He showed two commercial Blender add-ons for HDRI domes ("HDRIs are captured from the ground … so why are we using
spherical projection?") – **as inspiration only: "not to directly use or copy them".**

**Rule for this study:** never install, buy, open or read those add-ons or any other add-on's code or node groups.
Their public product pictures may be looked at to see what users expect. Everything here is built from the geometry
and from Blender's own manual.

## What the app has today (lead, grepped 10 Dec, `main` at 2e62fd41)

- **It already does the basic thing.** Background "360° photo" has **"Stand on its ground"** (`photo_ground`, on by
  standard) and **"Photo taken at"** (`photo_height`, 1.7 m): `blender/surroundings._build_photo` makes a dome round
  the photo's camera point whose lower part is flattened onto the floor – "FR Photo dome" (emission, seen from inside)
  and "FR Photo ground" (a disc out to where the dome meets the floor, **plain diffuse**, the photo's colour scaled by
  π / the photo's own light from above so the photo's light re-lights it and the machine's shadow falls on it).
  Radius = max(40 m, 3 × the model's size). Turn and strength follow the light's settings.
- **Study 0570 never looked at it with a photo:** its 360° photo pictures were made with no photo picked (a dark
  void), and its line "the photo's ground is never under the machine's shadow" is not what the code does. So nobody
  has judged this background with real photos on models of several sizes. That is this study.
- Photos: Poly Haven's 360° photos are in the picker (0509: 1k · 2k · 4k, the 2k set), own photos by "Add my own…"
  (0507), pack photos (0361). The owner has an Insta360 X5 for his own 360° photos (the camera height is known then).
- Rules that bind a later build: ≤ ~1.3 × today's render time unless the owner says yes (0344); a project stores
  choices, meshes are rebuilt; a project never changes its look by itself (CLAUDE.md 6); `world.py` belongs to the
  Scene & Render lane, `blender/surroundings.py` (not the sea) to the Backgrounds lane.

## Do

1. **Today's result, judged honestly.** 6–8 Poly Haven photos (CC0 – read the licence at its source and say so; name
   each photo): open ground round the tripod (a quay or harbour, an industrial yard, a field, a car park or road), one
   with things close to the camera (a fence, a car), one indoors (a hall or workshop), one at dusk. On three invented
   models – the **test mill** (small), the **test crane** (mid) and the **Lifting AT-100 in its Working pose** (large);
   never the Fresing 400. Per picture: what reads as fake. Look for at least: the ground soft or stretched at the
   machine's feet (per photo size 2k / 4k / 8k / 16k – crops at 100 %); upright things in the photo smeared along the
   ground; the seam where the flat ground turns into the dome; the horizon not level or not at eye height; the shadow's
   darkness and colour against the photo's own shadows; double light on the ground; no reflection of the machine on wet
   or glossy ground; the machine's scale against things in the photo; the tripod patch under the camera; the camera
   moved away from the photo's point (2 m, 10 m, 30 m; up to 20 m high) – where the picture falls apart.
2. **A limits table the user guide can use:** how big a machine, how far and how high a camera, which photo size, which
   kind of photo – "works / works with care / use a built background".
3. **Improvements, prototyped with before / after pictures** – at least:
   - the **ground's surface**: a little relief and gloss read from the photo itself (bump from its brightness, a
     roughness guess), **wet ground / puddles** as an option, so the machine reflects in it;
   - the **shape**: how far the ground stays flat before it rises into the dome, a soft turn instead of a crease,
     sized from the machine and the photo's height; a horizon / tilt correction; hiding the tripod patch;
   - the **shadow**: what makes it sit right (shadow-catcher mixing against the diffuse ground of today);
   - **sharpness**: the ground from a bigger photo than the light (light from 2k, the ground and what the camera sees
     from 8k–16k) – download size, memory, load time; expectation for the owner's RTX 3090 (24 GB) said as an
     expectation;
   - **"Photo taken at" found by the app**: can the height and the horizon be read from the photo, or from Poly
     Haven's own data (check at the source whether it publishes the capture height)? Else a simple way to set it by
     eye (a person prop at real size next to the machine, 0155);
   - the **other way to do it**, compared: the projection inside the world shader (no dome mesh) – what it can and
     cannot do against today's dome (shadows, reflections, the 3D view, a moving camera, render time);
   - a **camera-matched backplate**: a sharp ordinary photo behind the machine with the 360° photo only lighting it –
     worth a mode of its own? (what the user would have to give: the photo, its lens, the camera's height.)
4. **The owner's own 360° photos** (Insta360 X5): what a user must do when taking one so the machine stands right in
   it (height, level, where to stand, time of day, the selfie stick / tripod patch, exposure, which export) – a short
   how-to for the guide. Use no photo of his here; if you want one to try, ask with "WAITING FOR YOU:" – it would be
   attached in a chat and never committed.
5. **Elsewhere in the app:** how the photo ground looks in the 3D view while working (Show in the view), in an
   animation with a camera ride, and in the Web 3D export – say what each does today and what a build must keep.
6. **Numbers:** render time and memory before / after per improvement on the web machine (4 cores, no graphics card –
   say so; the times only compare), against the 1.3 × rule.
7. **Build tasks:** a table (what, files, model · effort, what it waits for) – fix packs for today's function first,
   new modes after.
8. **A pick page** `tasks/0645_page/index.html`: before / after per improvement (click-to-zoom), the limits table,
   an explanation per choice, **radios with ★ on your recommendation and a Copy bar** (`0645 pick: …`), fixed light
   colours (`:root{color-scheme:light}html,body{background:#fff}`), checked headless at 1280 and 390 px. Pictures
   1920 px wide + 100 % crops where one render takes ≤ ~6 min on the web machine, else 1280 px + crops (say which).

## Done when

- [ ] today's function judged with real photos on three model sizes; the limits table
- [ ] the improvements prototyped with before / after pictures and numbers; the two other ways compared
- [ ] the how-to for own 360° photos; the 3D view / animation / Web 3D notes
- [ ] build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0645_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 10 Dec 2026. Branch `task/0645-photo-ground-round-2` (tasks/ only).

**In short:**
- **Today's "Stand on its ground" works for a small machine at eye height** (the test mill looks real on 6 of 8
  photos). Mid-size (test crane, camera 12 m out): the ground in front smears radially, upright things in the photo
  (crates, bollards, planes) lie smeared on the floor. Large (AT-100, camera 56 m out): the foreground is streaks on
  every photo but plain asphalt. Indoors (hangar) is the hardest case. That is geometry: one 2k pixel covers 1 cm of
  ground 2 m from the photo's point, 19 cm at 10 m, 73 cm at 20 m (`tasks/0645/ground_texels.txt`).
- **Two faults (fix pack):** **F1** the photo is projected from the scene's origin, not from above the machine's floor
  (`surroundings._photo_update` sets `fr_origin` = (0, 0, h) in world space): the mill acts as if photographed at
  2.6 m, the crane's photo point lies 4.3 m to its side, the AT-100's 6.4 m. Fixed in the prototype, the crane stands
  on the path instead of smeared sand – the biggest single gain. **F2** the ground colour (photo × π ÷ E) is not
  capped: up to ~4 in the hangar (2.5 % above 1), the floor burns out white – cap at 0.9 (no outdoor photo changes).
- **Worth building:** a flat part sized from the machine + a soft rise into the dome (crates stand up); "Photo taken
  at" measured from two clicked ground points of known distance (Poly Haven publishes no height; every ground distance
  scales with it – Mall Parking Lot measured 1.52 m from its 2.5 m bays); puddles (1.15 ×); a 4k ground with 2k light;
  "Hide the tripod" for own photos; two Level values; the ground in the Web 3D page (three.js `GroundedSkybox`, already
  in the bundled model-viewer 4.4.0).
- **Not worth it:** relief and gloss from the photo (hardly visible, 1.34–1.42 ×); the shadow catcher (shows the photo
  from the wrong place, 1.37 ×); the world-shader way (same picture, no surface for wet ground, 1.20 ×). A
  camera-matched backplate gives the sharpest still but one fixed view, matched by eye – a later mode.
- **Found on the way:** when the camera stands outside the dome, Blender shows the plain photo there – at eye height
  that reads better than the stretched ground for a big machine (AT-100). The build must choose on purpose.
- Pick page `tasks/0645_page/index.html`: 14 picks with ★, the limits table, the how-to for own 360° photos
  (Insta360 X5), a build-task table (a fix pack · b ground looks · c measure / level · d sharp ground · e Web 3D ·
  f guide · g backplate later · h JPG photos later).

**Tested and measured** (name the machine and the model): the web machine, 4 cores, **no graphics card**, Cycles on the
processor, 64 samples, Blender 5.2.3 as a Python module with the app's own import, `render.render_still` and set-up;
the prototypes patch `blender/surroundings` at run time (`tasks/0645/protos.py`), no app code changed. Models: test
mill, test crane, Lifting AT-100 in Working pose. Photos: 8 from Poly Haven (CC0, licence read at
polyhaven.com/license on 10 Dec), downloaded with the app's `core/polyhaven.py` at 1k / 2k / 4k, 8k / 16k for
Factory Yard and Mall Parking Lot; not committed. 24 base renders + 32 prototypes (1280 × 720; the sharpness series
1920 × 1080 with 100 % crops) + 9 camera sweeps (960 × 540) – **pictures are 1280 wide, not 1920**: a render took
20–120 s, so 1920 would have fitted the 6-minute rule; I kept 1280 to fit 65 renders into the session (≈ 2.25 × more
time at 1920), and the sharpness question was rendered at 1920. Render time per change in section 8 of the page
(e.g. puddles 1.15 ×, wet all over 1.27 ×, relief 1.34–1.42 ×, catcher 1.37 ×, world shader 1.20 ×, F1 / shape /
softer shadow / tripod / bigger ground ≤ 1.06 ×). Memory (whole process peak, 1920 px): ground from 2k 2.33 GB, 4k
2.47, 8k 2.86, 16k 4.40, light and ground 16k 8.02 GB. Downloads: 2k 4.7 MB, 4k 19 MB, 8k 77 MB, 16k 287 MB. Build of
the photo ground 0.13–0.3 s, every prototype adds < 0.1 s. Page checked headless (Chromium) at 1280 and 390 px: no
console errors, no sideways scroll, every picture present, the Copy bar line follows the radios.

**Open points / follow-up tasks:**
- Not checked here (no graphics card): the 3D view in Material Preview / Quick look (the dome is a wire cage there by
  code), and every time on an RTX 3090 – the GPU memory numbers on the page are expectations.
- No camera-ride animation was rendered; the animation row of the limits table comes from the geometry and the still
  sweep.
- The shape's rule (dome round the camera vs plain photo beyond the flat part) needs a decision in build task a.
- The Insta360 X5 facts in the how-to are marked "check in the camera's manual"; no photo of the owner's was used.
- F1 changes how existing projects look (allowed before the baseline; say it in What's new).
- Runs: none (tasks/-only pushes, `[skip ci]`). Subagents: none.
