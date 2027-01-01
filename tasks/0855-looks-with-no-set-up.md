# 0855 – Pictures that look real with no set-up (0855a – c)

**From:** study 0676 (`tasks/0676-looks-with-no-set-up.md`, section 2 has every fix with its time). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** new projects get the better colours, older ones keep theirs until the user ticks it · rounded edges in Final and Best only · the owner's grey CAD colours are checked on one of his own models before a rule changes.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0855/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Colours, main light and sky exposure | Opus · Medium | done |
| **b** | Edges that catch the light | Opus · Medium | **now** |
| **c** | A check of the grey CAD colours, run by the owner | Sonnet · Medium | a |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0855a – Colours, main light and sky exposure

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/blissful-faraday-p2qj9g`
**Area:** `blender/render.py`, `blender/world.py`, `core/studio.py`, `props.py` (defaults + one field), tests, guide

1. **True paint colours (fix V):** the colour view becomes a stored choice of the project. New project: Khronos PBR Neutral. An older project keeps AgX and looks the same to the last bit; one tick "Use the new colours" changes it, and back.
2. **Main light on the camera's side (L):** a new project starts with the Product studio. An older one keeps its light.
3. **Sky without the glare (X):** sky, sea, deck and quay in sun get exposure −1 unless the user set one. New projects only.
4. **Everywhere the same:** render, Live preview, queue, video, Quick look, thumbnails, the 3D page's colours, the client pack. Say what cannot follow.
5. Look also at signal red, RAL 3020, white, black, lamps and LEDs (the study did not).
6. PC-check line: the boom's pixel lies within ΔE 5 of its CAD colour.

**Pictures for the owner's OK before queueing:** test crane, test mill, ship on the sea, factory hall: before and after, side by side.
**Done when:** an older project gives the same picture (test) · the list of places under 4 is checked one by one.


## Report 0855a (done; the owner's OK on the pictures 29 Dec 2026)

Branch `claude/blissful-faraday-p2qj9g`. Pictures `tasks/0855/sheet_*.jpg` (1280 x 720, Final, samples capped at 96, web machine, no
graphics card), made by `tasks/0855/pictures.py`.

- **How:** the settings' defaults stay the older projects' (AgX, Soft studio, 0); a new, empty project gets the new values
  written (`blender/view_colours.py`). Nothing of an older project is converted; test: same picture bit for bit.
- **Colour:** boom against its CAD colour #F9A800, CIEDE2000, middle of its pixels: 3.9 (before 11.0) in the picture; 3.7 (before
  10.0) in the PC-check line `looks.true_colours`. Single highlights lie further off (one pixel in ten above 20).
- **Exposure in the sun: −1**, the owner's pick in the study. **Open for the owner:** the ship's picture also showed −0.5, which
  the worker finds better with the new colours (at −1 the ship and the shadows are dark). His OK named neither, so the
  pick stays. To change it: `core/view_colours.GLARE`, one number, and the −1 in the light guide and the tests.
- **After his OK (`tasks/answers/2026-12-29.md`, "Tenth part"):** `true_colours` and `exposure_auto` moved from `props.py` to
  `SCENE_PROPS` in `blender/view_colours.py`; `queue.py` is `main`'s plus two lines; `main` (0.2.725) merged in.
- **A project of 0.2.700 looks the same:** three projects made and saved by the real 0.2.700 (crane in the studio, under a sunny
  sky, with Weather & time), opened in this version: every pixel the same (320 x 180, draft, web machine).
  By hand: `tasks/0855/old_project.py`.
- **Signal red, RAL 3020, white, black:** true and stronger; white is a little warmer. A glossy black top mirrors the Product
  studio's rim light and looks grey there. **Lamps:** a bright one still goes pale, a little less than before.

| Place (point 4) | Follows | How checked |
| --- | --- | --- |
| Render image, Render this view | yes | rendered |
| Live preview | yes | the scene's own view setting; not seen on a graphics card |
| Queue, video | yes | the queue runs the same render function; finished frames are joined without a second colour change (code read) |
| Quick look, Material preview | yes | drawn with the scene's colours (code read) |
| Quick look, Solid | no | Blender's Solid view has no light or paint of its own |
| Thumbnails of materials | always the new colours, older projects too | 105 pictures made again |
| 3D page | yes | page against render in a browser: mean 4.7 of 255 (old colours 4.6) |
| Simple model-viewer page | as before | it has used this colour view already |
| Client pack | – | not found in the app's code: nothing to change yet |

- Fixed on the way: Weather & time no longer overrides an Exposure the user set.
- Tests changed because their limits were measured in the old colours: fog, thick grille, plant switch, stand wall (they now
  set the old colours). In the new colours the far Italian cypress is 1.31 x as bright as the near one (limit 1.22): open.
- **Full runs: 3.** 51652396581 red (lessons whose step "pick Product studio" counted as done, and the tests above);
  51657002771 green; 52603921716 after `main` was merged in: two jobs stopped for reasons outside this task (a runner that
  could not reach Ubuntu's package server; Edge not answering in the PC check's `heavy.web3d_turn`), only those re-run: green.
- **Queued with `--as-merged`**, four differences, all meant: `true_colours` and `exposure_auto` stand under another file in
  `fields.json` (the move out of `props.py`), and two exposure curves of the steps dump ("Steps 0585g", "Afternoon to night,
  Rotterdam") start 1 lower, at −0.95 (new projects start with less glare; they are new on `main`, so written again here).
- Model and effort (Opus · Medium) were right. No subagents.
- The PC check will flag changed pictures once after this update: expected.

---

# 0855b – Edges that catch the light

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/materials.py`, `blender/assets_looks.py`, `blender/render.py` (`apply_quality`: off below Final), `pccheck/lines/looks.py`, tests. **Beside 0855a:** it owns the colour view in `render.py`, you only the switch for the edges

1. A rounded edge in the shading only (Bevel node before the normal), no geometry. About one pixel wide at the model, at least 1 mm, less on parts under 50 mm. The study's fixed 3 mm was under a pixel on the whole crane: the width follows the picture.
2. On for Final and Best, off for Draft, Preview and the Live preview. One switch in the quality settings.
3. Works with tool marks, finishes, painted faces, decals, clear coat, glass (off there) and thin sheets. Milled faces keep their marks.
4. Time: at most 1.25 times on crane, mill and factory set; a line in the PC check measures it on the owner's graphics card. Say at which model size it costs more.
5. An older project: off, with a tick to switch it on.

**Pictures for the owner's OK before queueing:** at 100 %, before and after: crane, mill, a close-up of bolts, a painted cover.

### Report 0855b

**Date:** 24 Dec 2026, Claude Code on the web. **State: waits for the owner's OK on the pictures; no `[full run]` yet, not queued.**

**What changed**
- 5 Scene & Render > Image size & render has the tick **Rounded edges** under Quality. On in a new project, off in an older one. Works in Final and Best only.
- `core/round_edges.py` = how wide; `blender/round_edges.py` = Bevel nodes put into the parts' looks when a Final / Best picture starts and taken out when it ends. Nothing of it is saved; the Live preview, Quick look, web 3D page and baked looks never see it.
- Width: 1.5 pixels at the part's distance, at least 1 mm; never above 2 % of the part's longest side or 40 % of its thinnest.
- Left out: glass, lamps, cable looks, materials the user made in Blender.
- Guide text + panel picture, tooltip, tour stop `round_edges`, PC-check line `looks.round_edges` (measures the time on the owner's card), function entry, field recorded.

**Measured** (4-core web machine, processor only, 960 x 540, 32 samples, mean of 3 each, on ÷ off)

| Picture | Off | On | Times |
| --- | --- | --- | --- |
| Test crane, whole | 19.9 s | 23.1 s | 1.16 |
| Test mill, whole | 21.5 s | 23.2 s | 1.08 |
| Crane in the factory set | 32.2 s | 34.0 s | 1.06 |
| Crane CC-1600, whole | 19.7 s | 21.9 s | 1.11 |
| CC-1600, its base fills the frame (320 x 288) | 6.8 s | 8.3 s | 1.21 |
| Crane's cover fills the frame | 19.3 s | 24.2 s | **1.26** |
| Mill's table fills the frame | 22.0 s | 28.3 s | **1.28** |

What costs is the share of the picture the machine fills, not the size of the model: a close-up that fills the frame is just over 1.25. Nothing is measured on a graphics card.

**Looked at, before and after:** crane, mill, bolt, painted cover (`tasks/0855/0855b-*.jpg`); finishes, painted faces, decals, tool marks, cylinder: unharmed. Glass (left out) and thin parts (width capped) were not looked at in a picture of their own.
The line is clear on a bolt close by, thin on the cover, hardly visible on a whole machine: the test models have their chamfers drawn.

**Tested here:** `test_round_edges.py` (9) and the tests of functions, fields, guide, settings, PC check and tour lists, undo, looks, tool marks, decals, estimate, render view, queue, instructions, condition; the new tour stop; the PC-check line. **Not run:** the web page's tests, the real app, the full suite, Windows (the `[full run]` does).

**Open points**
- Blender's own F12 render in Full access has no rounded edges.
- A project made by a background run starts with the tick off.

**Model and effort:** Opus · Medium was right.

---

# 0855c – Do your grey CAD colours mean bare metal? (brief 30 Dec, lead)

**Who:** worker, then the owner · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** new `tools/grey_check.py` and its test; `tasks/0855/`; nothing in the app, no version

Study 0676, fix **M** and question Q2: light, neutral grey from CAD on plates and blocks became grey satin paint; on the test mill bare metal was right. Whether that is so on the owner's own models only they can say. **This part measures; it changes no rule.**
1. A small script that the owner runs once on **a project he has open or a STEP file he picks**, on his PC. It writes one text file with **numbers only: no name of a part, a file, a folder or a person, no picture**. In it: for each neutral grey (how grey and how light: say the limits) how many parts, their kind by shape (plate, block, tube, profile, turned, fastener, casting), the CAD material by its class only (steel, aluminium, stainless, cast, plastic, none), the look the app gave them, the look M would give.
2. He sees on the screen, in his own words, what the file holds before he sends it.
3. Steps for him, click by click, and what he should see at the end. One double click, no typing.
4. Tried on the test models and the public demo here; its text file for those in the report, with what one would conclude from each.
**Test:** a model with made-up names nobody else has: none of them stands in the file.
**Done when:** the script and the steps are ready, "WAITING FOR YOU:" with the steps. The rule, or nothing, is a task after his numbers.

## Report 0855c (30 Dec 2026)

Branch `claude/optimistic-gates-46l12j`. Nothing in the app, no version.

- **What he runs:** `tasks/0855/GreyCheck.zip` (`Grey check.bat`, `grey_check.ps1`, `grey_check.py` = `tools/grey_check.py`);
  his steps: `tasks/0855/grey/STEPS.md`. One double click and one file pick. It uses the installed app's own import and
  sorting, writes `grey_check_numbers.txt` next to itself and opens it in Notepad. A STEP import goes into a temporary
  cache that is removed; nothing is saved.
- **Limits:** grey = R, G, B differ by at most 14 of 255; bands up to 59 / 109 / 175 / 215 / 255. The "look with M" column
  is the study's rule: satin paint, grey 110 to 215, group "Plates, blocks & brackets" or "Colour #…"; aluminium from 176.
- **Not looked at:** single painted faces, merged sub-assemblies (counted). The shape kind is worked out from the mesh;
  "casting" only when the CAD material or the sorting says cast (a shape cannot show it).
- **Tried on** (web machine, the zip's script in the real Blender; text files in `tasks/0855/grey/results/`):

| Model | Parts | Grey | Would become metal | What one would conclude |
| --- | --- | --- | --- | --- |
| test_crane_a | 20 | 12 | 0 | the greys are very dark or already have a metal look |
| test_mill / mill_cabinet | 44 / 51 | 38 / 45 | 4 / 4 | table and blocks: the case the study saw; metal is right there |
| test_atc / 5axis / gantry | 100 / 47 / 32 | 92 / 41 / 27 | 4 / 3 / 2 | the same few machined pieces |
| test_car / truck | 33 / 32 | 28 / 31 | 4 / 6 | light grey turned parts to aluminium |
| test_weldment | 7 | 5 | 5 | a welded frame in mid grey would turn bare steel: probably wrong (painted) |
| test_painted | 9 | 6 | 1 | the CAD material says steel; M picks aluminium by lightness: the material should decide first |
| test_print_crane | 55 | 45 | 2 | small effect |
| test_machine | 11 | 0 | 0 | no grey CAD colour |
| demo wind park (STEP) | 764 | 178 | 14 | mostly plates in one mid grey: painted in reality, M would be wrong there (expectation) |
| demo vessel (STEP) | 199 | 133 | 13 | the same for a ship's grey |

- **First conclusion, before his numbers:** M is right on milled tables and blocks and doubtful on welded frames and ship
  or park structures. None of the test models except one carries CAD materials; where his do, a rule should use them.
  The demo was checked as its STEP files import, not as the built demo project.
- **Independent check** (one Sonnet subagent, launcher and privacy): no name could be got into the text file. Fixed from
  it: a left-over `.old` Blender folder could be picked; a STEP import stayed in the app's cache; the screen log stayed
  in the temp folder. The `.bat` / `.ps1` were read, **not run on Windows**.
- **Test:** `tests/test_grey_check.py` (made-up names in part, assembly, material, group, file and folder; none in the file).
- Model and effort (Sonnet · Medium) were right. Full runs: 1.
