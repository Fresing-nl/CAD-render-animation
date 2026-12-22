# 0805 – A detailed ocean floor, with a switch

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `task/0805-detailed-ocean-floor`
**Started by:** lead, 22 Dec 2026 (owner: "More detailed ocean floor? a setting to toggle this. stones objects and such.")
**Area:** new `core/ocean_floor.py` (no Blender), new `blender/ocean_floor.py`; in `blender/surroundings.py` only the seabed's functions (`_seabed_material`, `_seabed_mesh`, `_stones_mesh` and where they are called); additive: `props.py`, `ui_sea.py`, functions, tour, PC check, guide.
**Not:** the rest of `blender/surroundings.py`: **0638 runs there** · sand that moves (0795) · water, light and the camera under water (0597 F, 0646) · fish and other life that moves (study 0806) · the terrain's own rocks (0628: use its shapes, do not change them).
**Order:** build everything in the new files first. Put the hook into `surroundings.py` last, on a `main` that has 0638 if it is merged by then.

## Goal

The ocean floor looks like a real one wherever it shows: in the cut-away, and later from a camera under water. One switch turns the detail on or off.

## Background

- **Today** (task 0081): a flat square 2 km wide in one sand look. Ripples lie only in a patch round the cut-away box, in Detailed. 420 low grey stones, all of one kind.
- Study 0676: **the seabed in the cut-away glows, brighter than the sea above it.** That repair belongs to this task (taken out of 0804).
- **The floor can move.** A ship that lays cable stands still in the scene and the seabed slides aft under her (`FR seabed motion`, `seabed_objects()`). Everything on the floor must slide along, and new floor must keep coming in front, without a jump or a visible repeat.
- **The cable lies on this floor** (`seabed_ripples` gives its height). Nothing may stand in the cable's way or stick through it.
- To reuse: 0628's stones and boulders (`core/plant_shapes.py`), its rules for scattering and for leaving out what the camera does not see (`tasks/0628/SCATTER-API.md`), and the ground looks (0627b).

## Do

1. **What a real floor looks like:** North Sea sand, gravel and stones, clay and mud, rock. Sources with links. What must a viewer see to believe it, at 3 m, 20 m and 100 m?
2. **The switch** "Detailed ocean floor" beside Water depth. New projects: on. Projects that exist keep their look (off).
3. **One choice of floor:** Sand · Gravel and stones · Stones and boulders · Mud · Rock. One slider for how much lies on it. No more settings in the first row.
4. **The ground itself:** sand waves of several sizes, patches of coarser ground, small hollows and scour round stones and piles.
5. **What lies on it:** pebbles, shells, stones, boulders half sunk in, seaweed on stones. A tick **"Things people left behind"** (off): an old anchor, a piece of rope or chain, a tyre, a lobster pot. All shapes made by the app; nothing downloaded.
6. **A clear way** for the cable, for piles and for everything of the model that touches the floor. The width follows the cable or part.
7. **No glow:** the floor in the cut-away is never brighter than the water makes believable.
8. **Pictures for the owner's OK before queueing** (`tasks/0805/`, before beside after): each floor in the cut-away with a cable on it, one with a monopile, one close by, and a 4-second clip of a ship laying cable over it.

## Done when

- [x] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [x] switch off = the same picture as today except the repaired glow; an older project keeps its look
- [x] a lay film over 500 m: no jump, no hole, no repeat to be seen, nothing through the cable; the same film twice
- [ ] at most 1.3 x today's render time for the same picture; playing the film not slower than 1.1 x; both measured, machine named – **partly:** usual view 1.23 – 1.29 x, a close-up 1.36 x; playing 1.14 x (the owner was told before his OK)
- [x] soil section, vessel motion, clash check and the 3D page still work (on the page a light version, or left out and said so)
- [x] new saved fields recorded (CLAUDE.md section 6); tests, PC-check line, tour stop, function entry, guide with pictures; `changes/0805.md`
- [x] full run green, report, queue for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/sweet-brown-s71x0m`, 22 Dec 2026 (Opus · effort: see the end).

**What a real floor looks like** (Do 1)

| Floor | What the sources say | What the app draws |
| --- | --- | --- |
| Sand | ripples centimetres high, decimetres long; megaripples 10–25 m, sand waves 100–200 m long ([Brown Bank](https://www.mdpi.com/2076-3263/9/3/142/html), [Langeraar](https://www.defensie.nl/binaries/defence/documenten/publications/2019/10/17/sand-waves-in-the-north-sea.-w.-langeraar/Tekst%20Langeraar.pdf)) | ripples 0.28 m apart, megaripples ~6 m apart in patches, long waves ~18 m (shorter than real: a cut-away is 20–60 m wide) |
| Gravel, stones, boulders | cobbles 64–256 mm, boulders 256–4096 mm ([Remote Sensing 14, 2069](https://epic.awi.de/56026/1/remotesensing-14-02069.pdf)); a mosaic of sand, gravel, shells and big stones ([Cleaver Bank](https://europe.oceana.org/reports/protecting-north-sea-cleaver-bank/), [Borkum](https://europe.oceana.org/reports/protecting-north-sea-borkum-stones/)) | pebbles 3–10 cm, stones 12–50 cm, boulders 0.4–2.6 m, more of them in the coarse patches |
| Mud | 0.35–0.52 burrows per m² ([NIFCA 2025](https://nifca.gov.uk/wp-content/uploads/2026/04/NIFCA-Burrow-Count-Survey-2025-Report.pdf)) | about 0.6 burrows per m² in low mounds |
| Scour at a pile | 1.3 x the pile's width is the design guidance, measured ~1.05 and up to 0.44 x ([WES 2025](https://wes.copernicus.org/articles/10/2189/2025/wes-10-2189-2025.pdf), [Garcia 2025](https://tethys.pnnl.gov/sites/default/files/publications/Garcia_et_al_2025.pdf)) | 0.22 x, at most 1 m: shallower on purpose, a deep hole hides the pile's foot |

At 3 m a viewer must see ripples, shells and pebbles; at 20 m stones, their hollows, patches of coarser ground; at 100 m the
patches, the long waves and the boulders. How deep the plants grow: round 2.

**What changed**

- New `core/ocean_floor.py` (the five floors as numbers, the light on the bed, the clear ways, the shapes) and
  `blender/ocean_floor.py` (Geometry Nodes for the ground and the things, materials, ways). Everything lies on cells counted in the
  seabed's own coordinates, in a window that stays with the vessel: ground comes in for ever, no repeat, the same every time.
- `surroundings.py`: the hook in `_build_under_water`, the bed's light in the seabed's and stones' materials, the soil
  section's and the water's lower edge follow the floor. **The hook was made before 0638 merged** (it still runs).
- Settings: `sea_floor` (off in every older project, on in a new one), `sea_floor_kind`, `sea_floor_much`, `sea_floor_left`.
- Function `scene.ocean_floor`, tour stop `sea_floor`, PC-check line `scene.ocean_floor`, guide section with a picture.

**Tested and measured** (4-core web machine, no graphics card)

All on public test models (`test_sea`, `test_paths`-moving, the tour's marine model).

| Check | Result |
| --- | --- |
| Render time, the usual cut-away view (800 x 450 draft; plain sand 33.9–36.1 s in three runs) | Sand 34.7 · Gravel 35.5 · Boulders 39.8 · Mud 38.1 · Rock 42.9 s = 1.0–1.23 x. Measured before the ground's look was made lighter |
| Render time, worst case: 5 m from the bed, floor fills the picture (480 x 270; plain sand 8.3–8.7 s) | Gravel 9.3 · Sand 10.0 · Mud 10.0 · Boulders 11.0 · Rock 10.6 / 11.1 s = 1.1–1.3 x (it was 1.4–1.5 x first) |
| Playing the lay film, real app, Material view 1916 x 1063, per frame | plain sand 145 / 134 / 131 ms, Sand 135 / 131, Boulders 138 / 137 ms: not slower. On a graphics card only the owner's PC can tell |
| A real cable, 500 m laid in 1,500 frames (15 moments looked at, most stones, lost things on) | the bed under it flat, the cable resting on it as deep as today (3.6 cm); nearest thing 1.2 m or more; ground everywhere under it |
| The bed slid 500 m (test) | another picture every 100 m, back at the start exactly the same |
| Clash check of the tour's lay film | 0 clashes |
| Vessel motion, soil section, sea cut-away, web page (their test files) | 106 passed |
| PC-check line / tour stop | OK / OK |
| Saved project | + 0.4 MB with the floor on |

Faults found on the way and fixed, each with a test: stones gone when the whole surroundings were made again; a second set of
stone shapes after a save, open and change.

Pictures: `tasks/0805/` – `floor_*.jpg`, `monopile.jpg`, `close.jpg` (before beside after), `left_behind.jpg`, `lay_4s.mp4`.
GitHub: lane runs 50950417693 and 50957792608 green (round 1). The `[full run]` waits for the owner's OK. 0638 is merged (0.2.625): merge `main` first.

**Round 2** (`tasks/0805/ROUND2.md`; the owner on the first pictures: better anchor, more variety in plants and rocks)

- **Anchors, two kinds:** an old one with its stock (tapered shank, bent stock with balls, curved arms with palms, one arm dug in, ring,
  shackle) and a stockless ship's anchor (heavy head, two flukes). Rust in layers, crusts, weed, chain links running into the sand.
  The rope is laid in three strands with a frayed end, the tyre has tread and sand in it, the lobster pot slats and a net.
- **Plants, four kinds of three shapes each,** on the stones, in patches, bent over to the same side by the current:

| Plant | Whole down to · none from | Source |
| --- | --- | --- |
| Short green turf | 6 · 10 m | green threads 0–10 m ([MarLIN 157](https://www.marlin.ac.uk/habitats/detail/157)) |
| Kelp | 8 · 18 m | kelp forest gives way to dense red weed from about 15 m ([MarLIN 171](https://www.marlin.ac.uk/habitats/detail/171)); 18 m is an assumption |
| Bushy brown weed | 10 · 20 m | sea oak 0–20 m ([MarLIN 258](https://www.marlin.ac.uk/habitats/detail/258)) |
| Fine red weed | 18 · 30 m | an assumption (deeper than kelp, as MarLIN 171 says) |

  Where each starts to thin out is an assumption too. Below 30 m the stones carry only pale crusts.
- **Stones:** 14 shapes (worn round, sharp-edged, slabs in layers, broken with the piece beside it) in 8 colours, bare or
  overgrown, sand on the lee side; many small, few large, in heaps. Neighbouring places never take the same shape.
- The cable's clear way counts how far a plant can bend over.

| Check (4-core web machine, no graphics card) | Result |
| --- | --- |
| Render time, close-up of the ground (plain 15.2 s) | Rock 18.5, Mud 18.0 s = 1.2 x; at 360 x 200: Boulders 8.9, Sand 8.6 s against 8.0 s = 1.1 x |
| Render time, worst case: one big boulder fills the picture at 3 m | 15.8 / 18.0 s against 13.3 / 12.5 s = 1.3 x (single runs 1.2–1.45); a plain grey boulder without plants costs the same |
| Playing the lay film, real app, Material view, per frame | 197–199 ms against 184–204 ms plain (median 187) = 1.05 x |
| A real cable, 500 m laid, most stones, 3D-view set of things | the bed under it flat; nearest thing 1.2 m or more |
| Tests of the floor / PC-check line | 25 passed / OK |

Pictures: `tasks/0805/round2_*.jpg` (before beside after).

**Round 3** (`tasks/0805/ROUND3.md`; the owner on round 2: "more varied")

- **The ground changes over metres.** One node group ("FR floor place") says at every spot what it is: tongues of smooth sand,
  ripples that fade out, gravel pans with dark heaps, shell banks, dark patches, clay. The ground's colour and ripples and every
  kind of thing ask the same map, so what belongs together lies together. Each of the five floors has its own layout.
- **Places:** stones in fields; broken pieces, shells and wrack behind a boulder; nearly bare sand flats; pebbles in drifts and ripple troughs.
- **Pebbles:** 12 own shapes (flat, long, round, broken), 10 colours, one in four with bands; the grit is drawn in the look only.
- **Small things:** 5 shells (scallop, mussel, razor, whelk, broken), wood, twigs, dead weed, worm casts, tracks. No animals (0806).
- **What people left:** 12 kinds (new: fishing net, crate, cable end, oil drum, chain in a heap, steel plate), rust and growth
  different each time, at least 3.5 m apart. Growth on the stones and the weed's colour change over the site; some stones sit half in the sand.
- **Shuffle** (0–99): another layout of the same floor (`sea_floor_shuffle`).
- **The shapes are no longer saved** (`save_pre` / `save_post` / `load_post`, as the plants of 0628b).

| "Not alike" (20 x 20 m, usual amount, no lost things) | Sand, round 2 · 3 | Gravel, round 2 · 3 |
| --- | --- | --- |
| Things lying there | 807 · 1,020 | 3,589 · 2,896 |
| Of the 4 nearest stones: same shape and size within 15 % | 0.5 · 0.5 % | 1.4 · 0.0 % |
| Things per 5 x 5 m, fewest – most | 24–70 · 23–137 | 134–244 · 46–287 |
| Their spread (standard deviation / mean) | 0.24 · 0.53 | 0.18 · 0.40 |
| Spread of the ground's brightness between those squares (0–255) | 1.9 · 6.3 | 1.8 · 9.0 |

| Check (4-core web machine, no graphics card) | Result |
| --- | --- |
| Render time, usual cut-away view, best of 3, alternating with plain sand | Gravel 1.19 x, Sand 1.19 x |
| Render time, 8 m close-up on gravel | **1.36 x** (round 2: 1.20 x): over 1.3 – the ground's own look; the limit is set for the usual view |
| Playing the lay film, real app, Material view 1916 x 1063 | 151 against 147–150 ms plain = 1.02 x (the 3D view's ground has a point every 1.6 m, was 1.2) |
| The same in a small window (1276 x 693), before that last change | 1.2 x (92–99 against 78–83 ms); not measured again |
| Saved project | + 0.50 MB (round 2 as it stood: + 1.34 MB) |
| A real cable, 500 m laid, 8 moments, lost things on | the bed under it as before; nearest thing 1.2 m or more |
| Tests of the floor / PC-check line | 30 (5 new) / OK |

Pictures: `tasks/0805/round3_*.jpg` (round 2 left, round 3 right). The guide's picture is still round 2's: made again after the OK.

**Round 4** (owner, in the chat, 22 Dec: "make the placement amount a bit more realistic. And take another look at the plants")

- **How much:** boulders over half a metre per hectare, window of the tests: Sand 10, Gravel 73, Boulders 287, Rock 99 (site
  surveys call 40 a boulder field: Energinet, ens.dk/media/5247). Many small ones and few big ones; stones in denser fields with
  emptier ground between them; far fewer and smaller white flecks. Things people left behind: one in 12 m cells (was 8 m) –
  still far closer together than real (66 – 166 per km² in trawls, edepot.wur.nl/701896): who ticks the box wants to see one.
- **Plants, made again:** kelp on upright stalks with leaves like a hand, frilled sugar kelp, young ones in a group (6 shapes);
  bushy brown weed that branches (4); red weed as feathers, flat leaves and a carpet on top of a stone (4), browner and smaller.
  They stand in groups over a boulder's top: one boulder carries up to 20, the next none. On the floor Rock they hold on to the rock itself.
- Boulders without the jagged broken faces; clay without its map-like lines.

| 20 x 20 m, usual amount, no lost things | Sand, round 3 · 4 | Gravel, round 3 · 4 | Boulders, round 3 · 4 |
| --- | --- | --- | --- |
| Things lying there | 1,020 · 969 | 2,896 · 2,912 | 2,664 · 2,689 |
| of them stones and boulders | 38 · 26 | 232 · 433 | 161 · 289 |
| of them plants | 25 · 3 | 162 · 196 | 149 · 128 |

| Check (4-core web machine, no graphics card) | Result |
| --- | --- |
| Render time, usual cut-away view, 8 pairs with / without in turns, middle one | Gravel **1.23 x**, Boulders **1.29 x** (limit 1.3; single pairs 1.06 – 1.48) |
| The same, 8 m close-up on gravel | 1.36 x (as round 3) |
| Playing the lay film, real app, Material view 1916 x 1063 | 164 against 144 ms = **1.14 x**; round 3 in the same test 176 against 162 ms = 1.09 x (limit 1.1). The working-out per frame is as round 3; the rest is drawing, by the processor here |
| Saved project | + 0.51 MB (limit 0.5) |
| A real cable, 500 m laid, Boulders, lost things on, 15 moments | nearest thing's box 0.9 m or more from the cable |

First try of the lighter 3D view left nothing on the floor (a switch of the wrong type); the floor's own tests caught it, and its
numbers were thrown away. Pictures: `tasks/0805/round4_*.jpg` (round 3 left, round 4 right).

**Owner's OK to the pictures:** rounds 1, 2 and 3 not OK; **round 4 OK (22 Dec 2026)**. He was told that playing the film
(1.14 x, limit 1.1) and the saved project (0.51 MB) lie just over their limits.

**After the OK:** `main` merged (690 commits, 0638 and 0814 among them, then 0815). 0814's faster mesh buffer took only faces
of one size at a time: the floor's shapes now sort theirs (`ocean_floor.MeshBuf`). The guide picture is round 4's.
**A fault the first full run found:** "on in new projects" ran the update meant for a click, so every new project in the app's
window worked out its sky once for nothing (opening 0.89 s instead of 0.04 s, 4-core web machine). Repaired (0.03 s),
with a test that failed before (`test_a_new_project_does_not_work_out_the_world`).

**GitHub runs:** two full runs. 51191830826 red in two pieces (`lessoni`, `tourui` over its 10 minutes); `lessoni` failed the same
way on the web machine and passed on `main`'s code, so it was the fault above and not a random stop. 51198193134, with the
repair and 0815 merged: green, `tourui` in 7.0 instead of 11.1 min (part of that may be the runner). `TASKS.md`: row 0815 stood
above the Done table's divider on `main`; put straight here.
Queued with `--as-merged`: in `fields.json` the row of the saved key `fr_s0` differs from `main`'s on purpose – `compat_fields.py
--record` added `blender/web3d_doors.py`, which reads that key since 0736 and was missing from its list. No row was lost.

**Open points / follow-up tasks**

- The 3D view draws the ground and the boulders only (playing stays quick); stones, pebbles, shells and seaweed come in a render.
- The web 3D page keeps its own plain sand (said in the guide).
- Study 0597 F / 0646 (a camera under water without the cut-away): `ocean_floor.make` takes any box; without a cut-away
  only the plain square is made, as nobody sees it from above.
- Owner, 22 Dec: ocean floors and sea plants for other areas on earth, for a later task – noted in `TASKS.md` for the lead.
- 0795 (moving sand) can add to the height group "FR floor height".

**Model and effort:** Opus · Medium as the brief says. Right for the build; the time went into render speed and pictures.
