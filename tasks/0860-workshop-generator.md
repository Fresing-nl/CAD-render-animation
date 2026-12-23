# 0860 – A generator for workshops and yards (0860a – h)

**From:** study 0635 (`tasks/0635-study-workshop-generator.md`, section 10; prototype `tasks/0635/proto/`, tests `tasks/0635/tests/`). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** Generate… and Again, always a normal workshop afterwards · all seven kinds, from shed to shipyard hall · a yard, a quay and a field outdoors · one drydock you can change (built in 0641) · loose things you can move · it asks before it replaces your changes · the number is shown and can be typed.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0860/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

0820b's sets of looks, 0624's steel and mezzanines, 0622's doors and 0623's cranes were built after the study: use them, do not make them again. 0820a's new hall shapes join when it has landed.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (G1) | The generator, no Blender | Opus · High | **now** |
| **b** (G2) | Generate… in the Workshop tab | Opus · Medium | a, 0639a |
| **c** (G3) | Small fittings outside: vents, door lamps, bollards, sign | Opus · Medium | a, 0820a |
| **d** (G4) | Things inside | Opus · Medium | a |
| **e** (G5) | Cranes, mezzanines and doors in it | Sonnet · Medium | a, 0626a |
| **f** (G6) | The number in saved workshops | Sonnet · Medium | b |
| **g** (A1) | Outdoor pieces: surface in an outline, pads, quay edge, fence line | Opus · High | **now** |
| **h** (A2) | Generated yards, quays and fields | Opus · Medium | a, g |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0860a – The generator, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/workshop_gen.py`, new `core/workshop_kinds.py`, tests, `tasks/0860/GEN-API.md`. **Not:** `core/workshop.py` beyond calling it, any file in `blender/`

1. Kind, size, detail and a number → 0618's ordinary `Workshop`. Same number, same workshop, on every PC and in every later version; an improved rule gets a new version and old numbers keep the old one (golden tests).
2. The seven kinds with the study's tables. Each must look like its kind from outside: doors, roof, rows of windows, steel.
3. **What the user fixed stays** ("6 m eaves", "two doors at the end") through Again.
4. **Never wrong:** no door on a column or over a corner, roof steel clear of doors and cranes, people can reach every room, `workshop.check` empty. 2,000 numbers per kind; a count of what was left out, and why.
5. What changed by hand is known, so Again can ask: everything, only looks, only things inside.
6. Under 0.2 s for the biggest hall.

**An independent tester** draws 100 random plans and lists what a builder would laugh at.
**Done when:** a sheet with 6 examples per kind is in `tasks/0860/`, for the owner to see.

---

# 0860g – Outdoor pieces

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/area_pieces.py`, small additions in `core/terrain.py`, tests, `tasks/0860/AREA-API.md`. **Not:** `blender/`, roads (0629d, e), grounds that blend (0800)

Read first what 0627, 0629a – c, 0630b and 0631 already give (stamps, yards, pads, roads, water); build only what is missing:
1. A surface inside a drawn outline (asphalt, concrete, gravel) with an edge, a fall for the water and kerbs.
2. A pad at any height and angle under a building, with a slope to the ground around it.
3. A quay edge along a line: wall, coping, bollards, fenders, ladder, water on one side.
4. A fence along a line, up and down slopes, with gates and corners.
5. Everything as data with an id: change one piece, only its tiles are made again. A real place (0863) and a generated yard (h) write the same data.

**Done when:** each piece on flat, sloping and stepped ground has a test · a picture sheet from the numbers.
