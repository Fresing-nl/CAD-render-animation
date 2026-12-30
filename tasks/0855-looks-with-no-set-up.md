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
