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
| **g** (A1) | Outdoor pieces: surface in an outline, pads, quay edge, fence line | Opus · High | done |
| **h** (A2) | Generated yards, quays and fields | Opus · Medium | a, g |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0860a – The generator, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** the session's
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

**Who:** worker · **Model:** Opus · effort High · **Status:** done (23 Dec 2026) · **Branch:** `claude/exciting-cerf-of74uv`
**Area:** new `core/area_pieces.py`, small additions in `core/terrain.py`, tests, `tasks/0860/AREA-API.md`. **Not:** `blender/`, roads (0629d, e), grounds that blend (0800)

Read first what 0627, 0629a – c, 0630b and 0631 already give (stamps, yards, pads, roads, water); build only what is missing:
1. A surface inside a drawn outline (asphalt, concrete, gravel) with an edge, a fall for the water and kerbs.
2. A pad at any height and angle under a building, with a slope to the ground around it.
3. A quay edge along a line: wall, coping, bollards, fenders, ladder, water on one side.
4. A fence along a line, up and down slopes, with gates and corners.
5. Everything as data with an id: change one piece, only its tiles are made again. A real place (0863) and a generated yard (h) write the same data.

**Done when:** each piece on flat, sloping and stepped ground has a test · a picture sheet from the numbers.

## Report 0860g (23 Dec 2026)

**What there is now** (no Blender, nothing to see in the app yet; how to use it: `tasks/0860/AREA-API.md`; pictures from the
numbers: `tasks/0860/area_sheet.jpg`):
- **Surface:** asphalt, concrete or gravel in any outline, on the best plane through its ground. The rain runs to one side, to
  drain channels or off a ridge. Edge: none, an edging, or a kerb that is lowered where one drives in. Gravel frays out.
- **Pad:** level or tilted ground at any height and angle, with banks to the ground round it. Without a height it takes the one
  with about as much dug away as filled in. `pad_under` fits one of the workshop's buildings, its doors' aprons too.
- **Quay:** a concrete or sheet-pile wall along a line, or closed as a basin or a pier: coping, yellow kerb, bollards, fenders,
  ladders. The berth is dug in front; at the wall's ends the bed slopes up round it.
- **Fence:** mesh or palisade, corners, swing and sliding gates at any opening; it follows slopes and stands in steps on a cliff.
- **As data:** plain dicts with an id, all or none. One change works out only its own tiles and its own mesh.
- What roads, buildings, workshop yards and water already gave (0627, 0629, 0630, 0631) is used, not made again.
- `core/terrain.py`: one addition, a saved terrain loads these pieces' module by itself.

**Tested** (`tests/test_area_pieces.py`, 141 tests, 18 s): every piece on level, sloping, stepped and hilly ground, grid 0.25 – 2 m: no ground
comes through paving, nothing stands in the berth, the ground's step stays inside the quay wall, no gap or wire in the ground
under a fence, rain runs off, meshes whole, data out and in gives the same ground bit for bit, 240 random pieces.
The first run of the tests found four faults, all fixed: the pad under a building was too small for a lorry door's apron, the
bank began right against a quay's back on a 1 m grid, a basin kept a hump in its middle, a fence's edge dipped 5 cm into a cliff.

**Measured** (4-core web machine, 300 × 300 m of hills, 0.5 m grid, one run): surface 50 ms, pad 30 ms, quay of 240 m 112 ms, fence
22 ms, moving a surface 108 ms, all meshes 84 ms.

**Runs:** two full runs. The first was red in one job only: the new test file left out 9 combinations as "skipped" and a piece may skip
one; every test had passed. The combinations are now listed, none is skipped.

**Open points:**
- The sizes (falls, kerbs, fenders, ladders, posts) are usual values, **not checked at a source**; only the quay's height over the
  water has one (0635). It looks right, it is no design.
- The 15 kinds of surface have plain colours; they need looks when the pieces come into the app. No brief does that yet: **the
  Outdoor tab needs a task of its own for these pieces** (buttons, drawing, looks).
- A road's end does not join a surface by itself: the caller gives the height (`at=`). 0860h does that.
- **Not from this task:** `test_real_undo_and_redo_in_a_real_blender` (`tests/test_terrain_save_breakers.py`) fails on a web machine, also
  without this change. It needs the real Blender in the home folder and is skipped where there is none. Likely
  cause: since 0800's last fix (commit aad94e89) the ground's small pieces are made by the app's own render buttons, while the test still
  starts Blender's render and expects them. A small test fix (Sonnet · Medium).

**Model:** Opus · High, right for the quay and the banks. No subagent and no independent tester (the brief names none); the second AI's
review after the merge is the independent check.
