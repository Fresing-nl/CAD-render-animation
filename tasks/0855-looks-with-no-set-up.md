# 0855 – Pictures that look real with no set-up (0855a – c)

**From:** study 0676 (`tasks/0676-looks-with-no-set-up.md`, section 2 has every fix with its time). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** new projects get the better colours, older ones keep theirs until the user ticks it · rounded edges in Final and Best only · the owner's grey CAD colours are checked on one of his own models before a rule changes.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0855/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Colours, main light and sky exposure | Opus · Medium | **now** |
| **b** | Edges that catch the light | Opus · Medium | **now** |
| **c** | A check of the grey CAD colours, run by the owner | Sonnet · Medium | a |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0855a – Colours, main light and sky exposure

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/render.py`, `blender/world.py`, `core/studio.py`, `props.py` (defaults + one field), tests, guide

1. **True paint colours (fix V):** the colour view becomes a stored choice of the project. New project: Khronos PBR Neutral. An older project keeps AgX and looks the same to the last bit; one tick "Use the new colours" changes it, and back.
2. **Main light on the camera's side (L):** a new project starts with the Product studio. An older one keeps its light.
3. **Sky without the glare (X):** sky, sea, deck and quay in sun get exposure −1 unless the user set one. New projects only.
4. **Everywhere the same:** render, Live preview, queue, video, Quick look, thumbnails, the 3D page's colours, the client pack. Say what cannot follow.
5. Look also at signal red, RAL 3020, white, black, lamps and LEDs (the study did not).
6. PC-check line: the boom's pixel lies within ΔE 5 of its CAD colour.

**Pictures for the owner's OK before queueing:** test crane, test mill, ship on the sea, factory hall: before and after, side by side.
**Done when:** an older project gives the same picture (test) · the list of places under 4 is checked one by one.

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
