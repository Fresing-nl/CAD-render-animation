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

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/sharp-turing-kdx9g1`
**Area:** new `core/workshop_gen.py`, new `core/workshop_kinds.py`, tests, `tasks/0860/GEN-API.md`. **Not:** `core/workshop.py` beyond calling it, any file in `blender/`

1. Kind, size, detail and a number → 0618's ordinary `Workshop`. Same number, same workshop, on every PC and in every later version; an improved rule gets a new version and old numbers keep the old one (golden tests).
2. The seven kinds with the study's tables. Each must look like its kind from outside: doors, roof, rows of windows, steel.
3. **What the user fixed stays** ("6 m eaves", "two doors at the end") through Again.
4. **Never wrong:** no door on a column or over a corner, roof steel clear of doors and cranes, people can reach every room, `workshop.check` empty. 2,000 numbers per kind; a count of what was left out, and why.
5. What changed by hand is known, so Again can ask: everything, only looks, only things inside.
6. Under 0.2 s for the biggest hall.

**An independent tester** draws 100 random plans and lists what a builder would laugh at.
**Done when:** a sheet with 6 examples per kind is in `tasks/0860/`, for the owner to see.

## Report – 0860a

**Chat / date:** Claude Code on the web, branch `claude/sharp-turing-kdx9g1`, 23 Dec 2026. Opus · High: right for it (new
algorithm, frozen for ever once it is out).

**What changed** (nothing in the app yet – no version):
- `core/workshop_kinds.py`: the seven kinds as numbers. `core/workshop_gen.py`: kind + size + number → an ordinary workshop with
  roof, steel, doors, people's doors, windows, offices, mezzanine, crane, floor marks, one of 0820b's sets of looks and loose
  things; **Again** (everything / looks / things), what was changed by hand, 15 things the user can fix, the number shown and typed.
- `tasks/0860/GEN-API.md` = the note for 0860b – f and h. **Version 1 of the rules is frozen once this is on `main`.**
- The sheets: `tasks/0860/img/<kind>.jpg`, six workshops of each kind, outside and inside. The loose things are plain shapes there
  (their models are 0860d's).

**Tested and measured** (web machine, 4 cores, no graphics card):
- **2,000 numbers per kind (14,000 workshops): 0 problems** in the maker's own checks, the doors' checks and a separate builder's
  check (`tests/workshop_gen_checks.py`: columns, corners, steel over doors, mezzanines, every room reachable, a people's door,
  daylight, things in the way, the machine's floor). Again 14,000 with one to four random wishes, also the smallest and largest
  allowed: 0. (`tasks/0860/measure.py`, 1.5 min each; every full run on GitHub takes 500 + 250 numbers per kind.)
- **Left out** without any wish: only the mezzanine in a machine shop, 541 of 2,000 – too low under its crane. With wishes: mostly
  a crane, wider doors or offices where there is no room (`tasks/0860/numbers.txt`, `numbers-wishes.txt`); every one has its sentence.
- **Time:** 0.3 – 4 ms for a workshop, the largest warehouse (300 x 120 m, with its racking) 0.054 s of the 0.2 s allowed.
- The same number gives the same workshop: recorded for 90 numbers per kind (`tests/data/workshop_gen_golden.json`).
- **GitHub:** one `[full run]`, green the first time (run 51437635880, 170 jobs, 14.7 min). The generator's 72 tests also pass on
  this branch put together with `main` of 23 Dec, 0820a's new hall shapes included (web machine): the recorded workshops stay the same.

**The independent tester** (a subagent that did not write the code) drew 105 plans with their outside views, wrote its own checks and
tried to break Again: 20 findings. **Fixed, each with a test or in the builder's check:** small workshops without a window; the
machine's floor under a mezzanine or on racking; Again put the hall elsewhere after an inner wall was drawn; Again of the things
ignored hatches and stairs drawn by hand; saw-tooth roofs too low to walk under; no people's door with many big doors; shelves before
the only window; racking chopped up at the inner columns; the walkway through a keep-clear hatch; a roof angle typed on a flat roof
lost; "changed" named looks or things that were not touched; stops on damaged data.

**Left as it is, for the lead:**
- **A large shipyard hall has no overhead crane**: it is about 50 m wide, our crane spans at most 35 m. A wider crane first (0860e).
- The office floor upstairs and the mezzanines stand empty (0860d); offices are one open room.
- A machine shop with a crane is 8.4 m high on average (5.8 m without): the crane runs over the doors.
- Far to a people's door in the largest halls (up to about 50 m from the middle); no windows or doors in the far end wall.
- `workshop_presets.placed` / `merge` and `maker_site.move` do not move the loose things (GEN-API.md): 0860d.
- 0820a's hall shapes reached `main` while this was tested, 0626a has not: neither is in the generator, they join as version 2.
- `compat`: nothing new in `props.py`, no `fr_` key; the generator's record sits inside the workshop's own settings.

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
