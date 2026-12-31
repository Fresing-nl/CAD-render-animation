# 0842 – Waves that break on a shore (0842a – c)

**Started by:** owner, 22 Dec 2026 (0597 picks: group E; "shore wait" = on the user's **own terrain**, which is in the app now)
**Private vessel:** no.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Core: how waves turn, grow and break on this coast | **now** (new files only) |
| **b** | The sea draws it: rollers, white water, run-up | after a, 0838b, 0805 and the owner's 0646 picks |
| **c** | Wet sand; a changed coast | after b and 0800 |

**Goal:** paint a beach on the Outdoor tab beside the sea and the waves come in, stand up, break and run up the sand; in a bay softer than on a headland. For a cable landfall.

**Read first:** 0597's report point 6 · `tasks/0597/shore/README.md`, `INTERFACE-0571.md` · **`tasks/0631/WATER-API.md` section 6** (`core/water.shore()` gives band, line, slope and run-up already: use it, never a second sea level) · `tasks/0627/TERRAIN-API.md`.

**Rules:** maps in the cache folder, never in the project · no Python while playing · no coast in the project = nothing extra · one green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0842a – Core: waves on this coast

**Who:** worker · **Model:** Opus · effort High (solver) · **Status:** done · **Branch:** `claude/tender-mayer-go85w7`
**Area:** new `core/shore.py`, tests, `tasks/0842/SHORE-API.md`. No Blender file, no version
**Not:** `core/water.py` (read it; a wish goes in the report)

1. Wave rays over the terrain's depth (prototype `rays.py`, `shore2.py`); per group of waves a map of phase and height. A row's period holds the current: take it out first (up to 31 % off otherwise).
2. Breaking, white water, run-up. On a straight beach equal to the closed form within 0.02 rad / 0.3 %.
3. **The checker's cases as tests:** waves along the shore or coming from the land gave an empty map, exactly 90° stopped it.
4. **Behind an island or breakwater** the study had no waves at all. Let some go round it, simply, and say how it was done.
5. Where the terrain ends the open sea goes on without a step.
6. At most 12 s for 1 km² on one core, in pieces that can be stopped; the same input gives the same maps; only what a dug or raised place changes is made again when that is safe.
7. Formulas read again at their source (Stockdon 2006, breaker height), with links: the study wrote them from memory.
8. A subagent that did not write it tries to break it.

## Report (0842a)

**Chat / date:** Claude Code on the web, 22–23 Dec 2026, Opus · effort High – right for this one (a solver; the first version passed all its own tests and still had ten faults).

**What changed** (new files only): `fresing_render/core/shore.py` (no Blender), `tests/test_shore.py` (25), `tests/test_shore_breakers.py` (47, written by the independent tester), hand-over note `tasks/0842/SHORE-API.md`, one layout line in `CLAUDE.md`. No version, nothing the user sees yet.
- Rays of 12 groups of waves over the terrain's depth give per group a map of phase, height and timing; the current is taken out of each row's period first.
- Breaking (loss along the rays, height never over 0.78 x depth), white water, run-up with `water.runup`.
- Behind an island, headland or breakwater: a fan of rays starts at its end; the height is Fresnel's formula for how much longer the way round is; two ends add up.
- Past the ground's sides the coast goes on along itself for 1 km; the maps go over into the open sea in a 64 m wide apron (step 0.0000 m).

**Tested and measured** (web machine, one core)
- Straight 1 : 30 beach, waves up to 60° off: phase within 0.002 rad (asked 0.02). Height within 0.3 % at 99 of 100 points; **the worst single points 0.4–0.8 %**, so the 0.3 % is not met everywhere.
- Waves along the shore, at exactly 90° and from the land: full maps. Lower in the bay than on the headland.
- Time for 1 km² (limit 12 s): test coast 8–9 s; with 9 piers 10–11 s; with 12 islets 11 s. 60–70 pieces, the longest about 1.5 s. 260 m site about 4 s. File 21 MB in the cache folder.
- Same input = same maps bit for bit; with the old maps at hand = bit for bit the fresh ones.
- Formulas read again, links in `SHORE-API.md` section 4. **The papers themselves were blocked from here**: read in open packages, a manual and lecture notes, checked by numbers where possible.

**Subagents:** one read the formulas; one that did not write the code tried to break it. It found 20 failing cases, all fixed: thin walls let waves through, a coast askew on the ground bent the waves, higher waves behind a headland than before it, several islands darkened the sea before them, a level bed worked as a lens, same key for different maps, run-up 38 m on a quay wall, plain Python errors for wrong numbers, up to 23 s with many obstacles.

**GitHub runs:** 2 – one lane run while building (51193431277, green) and the one `[full run]` (51202405222, green, 25 min, 165 jobs). None repeated.

**Open points**
- **Wish for `core/water.py`:** `shore()` adds the set-up to R2, but Stockdon's R2 already holds it (`maker_water.py` shows the same sum), so run-up is told too high; and `runup` has no limit on the slope (38 m on a quay wall; `shore.py` takes 1 : 5 at most).
- After digging in the surf nearly every group is made again, so it takes nearly the whole time; only dry ground and deep places are saved.
- 12 groups instead of every wave on its own: heights within 1–3 %, but the drawn surface differs 14 % (deeper than 8 m) to 30 % (1–8 m). 24 groups halve that for about 1.7 x the time. 0842b's pictures should say whether 12 is enough.
- Inside a small lagoon or harbour the height is spotty near the shore; two crossing wave trains are not drawn (the first counts); no waves thrown back by walls.

---

# 0842b – The sea draws the surf

**Who:** worker · **Model:** Opus · effort High (shape and render time; big) · **Status:** done · **Branch:** `claude/cad-render-task-0842b-jcjldj`
**Area:** new `blender/shore.py`, one hook in `surroundings.py`

1. In the shore band the sea's own mesh and material read the maps. One sea, no seam at the band's edge.
2. Waves stand up, lean and break as white water that rolls in and thins out. A curling tube is not asked.
3. The fine sea reaches the whole surf zone when the camera looks at it (up to 180 m; today's ring is 60 m).
4. The maps are made in the background; the 3D view shows the old ones until then and says so.
5. Times: frame change, render, against the open sea.
6. **Pictures and a clip for the owner's OK, early** – one still before the rest is built: the study has no render of surf.

## Report (0842b)

**Chat / date:** Claude Code on the web, 24 Dec 2026, Opus · effort High – right for this one. Owner's OK on the pictures: 24 Dec.
**Pictures:** `tasks/0842/0842b-beach.jpg`, `-low.jpg`, `-air.jpg` (North Sea), `-atlantic.jpg`, `0842b-clip.mp4` (6 s, 24 fps).

**What changed:** new `core/surf.py` (the drawn surf's formulas), `blender/shore.py` (net, nodes, the water's look),
`blender/shore_maps.py` (background job, cache, words in the view); hooks in `surroundings.py`, `render.py`, `queue.py`,
`instructions.py`, `ui_sea.py`, `__init__.py`. Modules: `tasks/layout/0842b.md`; hand-over: `tasks/0842/SURF-API.md`.
- The sea has a net of its own over the terrain's coast: 4 m cells, down to 12 cm near the camera, as far as 240 m (a longer
  lens: 400 m). At its rim it is the open sea's own water.
- `surroundings._Replay` puts a part of a node tree in or takes it out without making the rest anew (7.5 → 3.3 s).

**Measured** (web machine, 4 cores, no graphics card; 320 m test site, North Sea)
- Render 640 x 360, 12 samples: 11.4 s with the shore, 6.2 s the open sea. Still 1280 x 720, 32 samples: 97 – 141 s.
- Frame change: 323 ms with the shore (82,000 points), 25 ms the open sea: the view plays at about 3 frames a second.
- Putting the shore on the sea: about 6 s with the maps from the cache folder; making them took 5 s more.
- On the owner's PC: not measured.

**Are 12 groups of waves enough?** Yes for these pictures: nothing in the stills or the clip shows the grouping. Only judged by
eye on one site with two seas.

**Tested:** `tests/test_surf.py` (10), `tests/test_shore_scene.py` (15: nodes = formulas, no crack between finenesses, rim = open
sea, no new datablock after the last undo step, beside 0841's look from under water), real app `ui_test_shore.py` (22: background
job, Ctrl+Z / Ctrl+Shift+Z x5). No subagent; the independent check is the second AI's review after the merge.

**A fault found late:** thin white lines on the wet sand (the foam's grain where no wave rolls). The first repair was wrong and was
taken back: it had been looked at in other frames than the faulty ones (the scene runs at 24, not 25 frames a second).

**Open points**
- Small angular patches of water at the far edge of the wet sand (the run-up map's grid): for 0842c.
- A vessel, floating things, the hull's foam, the web page and "is the camera under water" read the open sea without the shore.
- The frame change could be quicker; playing a beach in the view is slow.
- `test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` ("undo_core") fails on the web machine, on `main` too.
- Tour stop, guide section, function entry and PC-check line come with 0842c, as its brief says.

---

# 0842c – Wet sand, and a coast that changes

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, clip OK by the owner 29 Dec, queued for the merge train · **Branch:** `claude/bold-davinci-h6goqs`
**Area:** `blender/shore.py`, the ground's material, tour, PC check, functions, guide

Sand darkens and shines where the last waves reached and dries again; gravel and rock each in their own way. A brush stroke in or before the band says "waves are being worked out again" and does it; one on dry land does not. Tour stop "A beach", guide section, times on the web machine. Pictures for his OK.

## Report (0842c)

**Chat / date:** Claude Code on the web, 25 Dec 2026, Opus · effort Medium – right for this one.
**Pictures:** `tasks/0842/0842c-beach.jpg` (sand, gravel, rocks), `-sand.jpg` (close over the wet sand), the clip (8 s, 12 fps, real speed): `0842c/clip.mp4` in the private `fresing-render-clips`.

**What changed** (modules: `tasks/layout/0842c.md`)
- **Wet sand:** new `core/wet_sand.py` works out for any place and moment how long ago the water left it; `blender/shore_sand.py` puts
  that in the ground's material. Sand darkens, shines, dries; gravel drains at once; rock stays wet longest; all 8 grounds have their own numbers.
  Nothing is stored in the project, nothing runs in Python while playing, no coast = nothing extra.
- **A changed coast:** a stroke on dry land says nothing and leaves the waves alone; one in the water says "being worked out" and does it.
- **0842b's angular patches are gone:** the wash's timing jumped from grid point to grid point; it is evened along the shore now.
- **The sides of a Beach…:** sea and sand had a hard line where the terrain ends and the coast goes on. Now both go on (about 60 m).
- The live digging ground on a beach carries the same wet sand.
- Tour stop "A beach" (new set), PC-check line `scene.beach_waves`, function entry, guide section, two search questions.

**Measured** (web machine, 4 cores, no graphics card; the test beach, 224 x 448 m)
- Render 640 x 360, 12 samples: 7.9 s with the wet sand, 7.9 s without. Frame change: 289 ms with, 285 ms without (the surf itself is the slow part).
- Writing the ground's numbers when new waves arrive: 0.19 s. Waves worked out again after a stroke in the water: 3.4 s.
- On the owner's PC: not measured.

**Tested:** `test_wet_sand.py`, `test_shore_sand_scene.py`, `test_beach_waves.py` (new), `test_surf.py`, `test_shore_scene.py`, live ground, maker
water / coast; real app `ui_test_shore.py` 28 of 28 (strokes, Ctrl+Z / Ctrl+Shift+Z x5).
GitHub: one `[full run]` (51852816586), green; one test piece (suite 25) was stopped at its 15 minutes on a slow runner, 87 % through with
no failure, and was run again alone.
No subagent; the independent check is the second AI's review after the merge.

**Continued 28 Dec on 0.2.698 (0861c and 0874 merged in):**
- One conflict in code, `blender/soil_draw.py`: 0861c's new looks of the live ground stay, and the ground under them still gets the wet sand.
- **The pictures changed, so they were made again:** since 0874 the sea bed goes on at the beach's own depth (4 m on the test beach), so the
  waves come at other moments. The looks are the same. The guide's picture is new too.
- Run here again: the shore, wet sand, live ground, machine in the sea, maker water and coast tests: 446 passed; one does not run on the web
  machine (its Blender has no `manifold3d`, on `main` too). GitHub: one
  `[full run]` (52333795308), green; the real-app piece r15 stopped at its 10 minutes (26 of 27 lines done) and was green when run again alone.
- **For the lead: `tour.make_3` (Learning hub 3 of 6) is near the limit** – 434 and 381 s against 210 s recorded, by newer stops ("Into the sea"
  66 s, a boat that bumps 63 s, cables from the ground 53 s), none of them 0842c's. Its recorded time wants renewing, or the line a further cut.
- The times above are from 25 Dec, not measured again.

**Mended after the second AI's review of the clip (`tasks/0842c/CLIP-2nd.md`), 28 Dec:**
- **It was the sand turning wet too early,** not clear water in front of the foam: with the water hidden the grey patches were still there.
- **Why:** the sea is drawn from the machine's middle, the shore's maps counted from the world's zero. So the drawn waves ran on a beach 4.3 m
  beside the real one (in 0842b already), while the sand was right. The water stood on average 87 - 104 mm off the ground it runs on; now 4 mm.
- **Mended:** the maps count from the sea's own place, and so do the wet sand and the machine in the sea (0874), which would else have
  met other waves than the drawn ones. A second, small fault: sand shone where the last wave had not been, because its strength was taken from
  the wave of now.
- **Seen in the new clip:** pictures 4 - 16 right and 84 - 95 below left: no grey ahead of the white edge. Shine and drying are as they were.
  The two stills and the guide's picture were made again; the close one shows another moment (frame 112), the old one is mostly water now.
- **What follows from it:** when the machine's middle moves and the surroundings are built again, the waves on the shore are worked out again.
- Render 640 x 360, 12 samples, five each: median 7.4 s with the wet sand, 7.1 s without; single ones scatter by up to 2 s.
- New tests: the drawn water stands on the real ground with a machine beside the zero; no shine where no water came; the machine meets the wave
  at its place in the world. Shore, wet sand, surf and machine-in-the-sea tests: 81 passed here.
- GitHub: two `[full run]`s. The first (52383469622) was red: two new names were missing in the list of saved fields (mine); r10 stopped at its
  10 minutes on the Learning hub 3 of 6 again (451 s; see above, for the lead) and suite 39 hung while fetching the repository. The second
  (52391502583), with the clip and pictures in it: green, all 178.
- Main was merged in before (its newest then); only lists the train settles were in conflict.

**Open points**
- A vessel, floating things and the web page still read the open sea without the shore (as 0842b). Playing a beach in the view is slow.
- Beach… made in a project whose sea is **Custom** (the app's own test projects, older ones) has no surf until a sea type is picked; new projects
  start on North Sea. The guide says it.
- The wash reaches far inland on a nearly flat beach (up to 40 m on the test beach with a North Sea): 0842a's run-up numbers, not changed here.
