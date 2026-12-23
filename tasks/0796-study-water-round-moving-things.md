# 0796 – Study: water that moves round things – hull, rocks, tyres in a river, live in the 3D view

**PICKED by the owner, 23 Dec 2026: all ★ → 0862.**

**Who:** worker + the owner's PC · **Model:** Opus · effort High (a new solver, live) · **Status:** done – findings (22 Dec); the owner's PC test and picks open · **Branch:** `claude/intelligent-allen-plxbz0`
**Started by:** lead, 22 Dec 2026 (owner: "And water moving around objects? like ship hull, rocks, tires of vehicle driving through river etc.")
**Area:** findings + prototype: `tasks/0796-*.md`, `tasks/0796/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0795 (sand) owns the helper program's interface: read `tasks/0795/HELPER-API.md` as soon as it is on `main`; until then keep the solver a plain module without a program round it. **0631e** (waterfalls) runs: leave its files alone, reuse its drops and mist later.

**This repository is public:** public test models only. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

Water reacts to what stands or moves in it: it piles up in front of a rock, splits, swirls behind it; a hull pushes a bow wave and leaves a wake; tyres push water aside, throw spray and leave a trail that closes. **Live in the 3D view**, finer in the final render, switched on per part.

## Background – much is there already; do not make it twice

- **0597** (vessels round 2, done 10 Dec): bow wave, wake, slick, propeller churn on the app's one sea – **waits for the owner's picks**. A hull on open sea is its subject; here only what it cannot do (a hull in a river, close to a quay, stopping and turning in its own wake).
- **0646** (water at the edge, done): foam and wet band at quay, hull, pile and shore – waits for picks.
- **0598** (vehicles round 2, done): wheels on terrain, one drive tool – waits for picks. The tyres' path comes from there.
- **0631a–d**: ponds, lakes, rivers on the terrain (`core/water.py`: levels, flow, shore). The river's surface does not react to anything in it.
- **0251 / 0255** (`core/liquid.py`): a shallow-liquid height field with walls, drains and drops, on the processor.

## Do

1. **What must be seen** for each case: rock in a fast and a slow river · bridge pile · tyre and track through 10 / 30 / 60 cm of water · hull at the quay and in a river · a crane hook, a pipe or a cable going into the water · a tool leaving the water, dripping. Sources with links.
2. **Compare the ways, with numbers:** (a) a shallow-water height field round the objects + spray particles (the likely live level) · (b) real 3D water in a box round the object (particles / FLIP) · (c) made of points and shapes from the known path, no simulation. Licences read at the source.
3. **Three levels like 0795's:** Live · Live + 3D water near the object · Final. Aim for Live: 25 pictures a second or more in the 3D view on the owner's RTX 3090; without an NVIDIA card a simpler Live still works.
4. **Prototype of the Live level in the real 3D view** for two cases: a rock in 0631's river, and a wheel driven through it. Drag, play, scrub back, Ctrl+Z.
5. **The seam** between the moving patch and the app's sea or river: no visible border, no jump in height.
6. **The picture in Cycles:** stills and 3-second clips of both cases. Water is judged in motion. One line each: what still looks fake.
7. **Easy set-up:** a tick **Moves the water** on a part; the app finds the water it stands in. A mock-up beside 0795's, the same words and order.
8. **Together with sand:** wet tracks, mud, the cloud a trencher leaves in the water – only a plan: what 0795 and 0796 must agree on.
9. **Kit for the owner:** at most 15 minutes, numbered clicks: speed at three sizes, clips.

## Done when

- [ ] (web machine: done; the owner's PC: kit sent, waiting) the Live level moves in the real 3D view for both cases (clips), measured on the web machine and the owner's PC
- [x] checked against known behaviour: water piles up before a pile and drops behind it, the wake's angle behind a moving object, no water made or lost
- [x] an independent subagent tried to break the prototype
- [x] what 0597, 0646 and 0598 already cover is named; nothing proposed twice
- [x] report: In short · clips · table of time and memory · recommended level per case · build tasks · at most 6 choices for the owner
- [x] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 21–22 Dec 2026. Page with the clips, a set-up to try and the picks:
`tasks/0796_page/index.html`. Prototype (branch only): `tasks/0796/proto/`, the independent tests `tasks/0796/tester/`.

### In short

- **It works: water that moves round things, in the real 3D view, on the app's own river.** A rock makes the water pile up,
  split and swirl; a small carrier drives through and leaves spray and a trail that closes. Drag, play, scrub and Ctrl+Z work.
- **The way: (a)** a shallow-water height field in a patch round the part, with spray points. It runs on the processor, and
  on the graphics card without anything to install; both give the same water (tried here on a software card only, not on a real one).
- **Border:** the patch's outer edge lies exactly on the app's river (0.0 mm). An empty patch stays the river within 2 mm.
- **Speed on the owner's RTX 3090 is not measured yet** – the kit is ready. Here, with no graphics card: a new picture takes 24 ms with
  10 cm cells, 137 ms with 5 cm cells; a picture already worked out takes about 2 ms.
- **Real 3D water (b)** cannot be live without an NVIDIA card (1.5 s a picture for only 7,200 drops). Later, for close-ups.
- **Not finished water:** 7 faults the independent tester found are left for the build (list below).

### 1. What must be seen

| Case | What the eye looks for | Source |
| --- | --- | --- |
| Rock, slow river | a smooth bulge before it, a dip behind, a quiet swirl | [Riviere et al. 2017](https://www.scribd.com/document/461461724/Riviere-et-al-2017) |
| Rock, fast river | water over the top, a white standing wave (jump) behind it that stays in place | [USGS 87-96](https://pubs.usgs.gov/of/1987/0096/report.pdf), [boulders and jumps](https://core.ac.uk/download/2769013.pdf) |
| Bridge pile | a rise at its face, a roll close to the surface, swirls leaving left and right in turn | [FHWA](https://www.fhwa.dot.gov/publications/research/infrastructure/hydraulics/12022/003.cfm), [USGS piers](https://pubs.usgs.gov/wri/1996/4142/report.pdf) |
| Tyre / track, 10 – 30 – 60 cm | 10 cm: a flat fan of spray; 30 cm: a bow wave as high as the hub; 60 cm: a wall of water pushed ahead, a hollow behind that closes | [SAE 2021-01-0205](https://saemobilus.sae.org/content/2021-01-0205), [Virginia Tech](https://vtechworks.lib.vt.edu/bitstream/10919/50471/1/SURF2012_0090.pdf) |
| Hull at a quay / in a river | a small bow wave, water running faster along the side, churn at the stern; thruster wash that turns up at the quay wall | [TU Delft](https://repository.tudelft.nl/record/uuid:a3768fea-74e0-42e7-b2c4-b4c5a85ea98e) |
| Hook, pipe, cable going in | rings; fast: a crown and an air hole that closes | [DTU](https://orbit.dtu.dk/en/publications/cylinder-water-entry-on-a-perturbed-water-surface/), [DNV-RP-H103](https://home.hvl.no/ansatte/gste/ftp/MarinLab_files/Litteratur/DNV/rp-h103_2011-04.pdf) |
| Tool leaving the water | a sheet, then strings, then single drops of about the same size from the lowest edges; the part stays wet and dark | [drop size](https://arxiv.org/abs/physics/0408096), [dripping](https://arxiv.org/abs/2507.06800) |

### 2. The ways compared

| | (a) Height field + spray | (b) Real 3D water in a box | (c) Shapes from the known path |
| --- | --- | --- | --- |
| Water splits, swirls, piles up by itself | yes | yes | no, every case drawn by hand |
| Curls over, runs over a tyre | no | yes | no |
| Time a picture, processor here | 24 ms (125 × 105 cells of 10 cm) · 137 ms (250 × 210 of 5 cm) | 1.5 s (7,200 drops, 20 cm) · 5.6 s (55,800 drops, 10 cm) | not made here; 0597's wake map changes a frame no slower than today |
| Blender's own liquid (0631e) | – | 27–29 min for one 3 s loop, 25–45 MB | – |
| Kept data | 0.5 MB a picture (10 cm), 2 MB (5 cm) | not measured | almost none |
| Needs | a graphics card of any make, or none (real card: not tried yet) | NVIDIA card + about 190 MB download | nothing |
| Good for | rocks, piles, wheels, hulls in a river, hooks | close-ups for film | a ship on the open sea (0597) |

Method (a) follows [Chentanez & Müller 2010](https://matthias-research.github.io/pages/publications/hfFluid.pdf) and
[Jeschke & Wojtan 2023](https://research-explorer.ista.ac.at/record/14240); all code is our own.
Licences read at the source: Newton 1.9.0 and Warp 1.20.1 Apache-2.0 (graphics card: NVIDIA only) · SPlisHSPlasH MIT ·
DualSPHysics LGPL-2.1 · FLIP Fluids: engine MIT, add-on GPL (sold) · PhysX 5 and Project Chrono BSD-3 · Taichi 1.7.4 Apache-2.0.

### 3. The three levels, and the recommended one per case

- **Live** = (a). Cells by themselves: 5 cm with a graphics card, 10 cm without.
- **Live + 3D water near the object** = (a) with a box of (b) in it, in 0795's helper program. NVIDIA only.
- **Final** = (a) with half the cell size, worked out before the render starts. The solver ran at 2.5 cm; no 2.5 cm picture was compared.

| Case | Recommended | Tried here? |
| --- | --- | --- |
| Rock, slow and fast river · pile | Live; Final for film | rock: window + clip; pile: numbers + still |
| Tyre 10 / 30 / 60 cm | Live; close-up: + 3D water | carrier at 45 cm: window + clip; the three depths: numbers only |
| Track | Live | not tried |
| Hull in a river, at a quay, turning in its own wake | Live | one moored barge: still only |
| Hull on the open sea | 0597, not this | – |
| Hook, pipe | Live rings + spray | hook block at 0.5 m/s: numbers only |
| Cable | Live, cells ≤ its thickness, else only a ring drawn on it | numbers: **bad** at 5 cm cells (below) |
| Tool leaving, dripping | drops from the wet part + 0646's wet band | not made; a plan only |

### 4. Checked against known behaviour (web machine, final code)

| Check | Prototype | Book |
| --- | --- | --- |
| Pile 0.8 m, water 0.6 m deep: rise in front at 0.6 / 1.2 / 2.0 m/s | 24 / 94 / 250 mm | 18 / 73 / 204 mm (v²/2g) |
| the same, drop behind | 17 / 48 / 208 mm | drops, yes |
| Swirls leaving the pile (Strouhal) | 0.12 / 0.12 / 0.19 | about 0.2 |
| Wave angle behind a moving body, deep water | 22.4° | [19.5°](https://www.wikipedia.org/wiki/Kelvin_wake_pattern) |
| shallow water, 1.75 and 2.6 × the wave speed | 37.9° / 24.4° | 34.9° / 22.4° (our own step: the Mach angle) |
| Dam break on a dry bed | 3.4 mm off on 300 mm | Ritter's solution |
| Closed box, a wheel racing round, 4 s | 0.00001 % of the water changed | 0 |

- **What does not fit:** the swirls behind the pile leave too slowly (Strouhal 0.12–0.19, books say about 0.2) and the rise is 22–30 %
  above v²/2g. For the picture that is fine; for engineering numbers it is not.
- **A wheel (0.36 m wide) through still water**, bow wave: 10 cm deep 15 / 31 / 8 cm at 1.5 / 3 / 6 m/s (at 6 m/s it becomes spray, 5,800
  drops); 30 cm deep 21 / 40 / 39 cm; 60 cm deep 30 / 47 / 48 cm. The hollow behind reaches the bed in 30 and 60 cm.
- **Hook block** lowered at 0.5 m/s: rings of 2.7 cm up, 2.0 cm down. A **10 cm cable** drawn through at 1 m/s made waves up to 35 cm
  – far too high, a thing of 2 cells is too coarse.

### 5. The border with the app's river

Every picture of both cases: **0.0 mm** height jump at the edge; in the first four cells inside at most 16 mm (rock) and 0.4 mm
(carrier) of change; foam at the edge ≤ 0.002. Tried on a river only – not on a lake, the sea, or across a waterfall.

### 6. The picture

- **Cycles clips**, 3 seconds each, 768 × 432, 12 samples: `tasks/0796/img/clip_rock.mp4`, `clip_wheels.mp4`. 20 s a picture on 2 cores, of which the water
  0.2 s. Stills of a pile and a moored barge: `pile.jpg`, `hull.jpg`. (Made just before the last two cures, which do not touch these cases.)
- **The 3D window**, Material preview, taken picture by picture, not at real speed: `win_rock.mp4`, `win_wheels.mp4`.

**What still looks fake.** Rock: the waves behind it are a bit smooth and steep, and the foam is a flat white skin, not bubbles.
Carrier: water does not run over or drip off the tyres, and the bow wave looks like a sheet, not a tumbling edge.
Both: ripples get streaky where the water speeds up.

### 7. The set-up

On the page, to click. **Two clicks: pick the part → tick "Moves the water".** The app names the water it found ("River 1"). Everything
else is in **More**: Fineness, Downstream, Foam, Spray, Wet and dripping after, Real 3D water near it. Sand (0795) has the
same order with two steps more (pick the ground, its kind); 0795 had no mock-up on GitHub yet, so the wording follows its brief.

### 8. Sand and water together – what 0795 and 0796 must agree on

1. One order per picture: the part's place → sand → water; neither waits for the other (0795's `HELPER-API.md`, section 9).
2. The water reads `ground` as its bed at every picture, so a rut fills by itself. It writes only `water` and `flow`, and carries `cloud`.
3. **Wet tracks:** water writes "wet since" per ground cell; sand turns Dry sand into Wet sand there; the look darkens it (0646's wet band).
4. **Mud:** kind 4 under less than about 5 cm of water; the water takes its colour from `cloud`.
5. **Trencher's cloud:** sand puts it in, the water moves it, it settles with time.
6. **Wishes for the helper** (0795 decides): the 3D water's skin as a mesh; water in and out at the box's sides from (a); a size per spray point.

### 9. The owner's kit

`tasks/0796/kit/FresingWaterTest-1.zip` (7 MB, branch), 7 numbered steps, about 10–15 minutes. It measures the graphics card against the
processor, the rock at 5 / 2.5 / 1.25 cm cells, the carrier, moving by hand, a Cycles picture, 3D water at 4 sizes, and films the view.
Its quick form ran without an error here, from the unpacked zip, in the real Blender on Linux (part 1). **It has not run on Windows or on a graphics card.**

### What 0597, 0646, 0598 and 0631 already cover (not proposed again)

0597: ship on open sea – bow wave, wake, slick, churn. 0646: wet band, edge foam, reflected waves, clear shallow water. 0598: the drive
tool and the wheels' path. 0631a–d: the river itself; 0631e: waterfalls, drops and mist. New here: only water that reacts to a part.

### Independent test

A subagent that did not write the code found 12 faults. It confirmed: no water made or lost (≤ 1.7e-6, spray on 1 cm cells aside), no
runaway, scrubbing exact in 75 random jumps, still water stays still.

| Cured, and its own test run again | Was → is |
| --- | --- |
| In a render the wheels stood still for the water | 213 mm off → the same |
| An empty patch was not quite the river | 29 mm → 2 mm (deeper than 5 cm) |
| A creeping pile (5 mm/s) threw splashes | 94 → 6 mm, 3 cells away |
| After a drag the water never came to rest, then Blender froze | rests after 4 s; settling goes on in small bites |
| A longer frame range, an NLA strip were not noticed | the same water as played |
| Fast water ran through a tall pile | 7–15 % at 3–4 m/s → none |

Cured but not proven: a changed first frame (needs the window), taking the water away cleanly.
**Left for the build:** a move without a key is put back, also of other parts · an open hull without a deck counts as a thin
skin · a river edited later fills the hole again · parts are found by name, hidden parts still push, modifiers are ignored · Undo past the tick and Redo
leaves dead water · objects without faces crash the tick · kept pictures are never thrown away (138–173 MB for 3 s at 5 cm).

### Tested and measured (web machine: 4 cores, no graphics card; test river of 0631, invented carrier, rock, pile, barge)

| | 10 cm cells | 5 cm cells | 2.5 cm cells |
| --- | --- | --- | --- |
| Cells (rock) | 125 × 105 | 250 × 210 | 500 × 420 |
| New picture, processor | 24 ms | 137 ms | 928 ms |
| of which the flow / the surface | 16 / 3 ms | 108 / 13 ms | 811 / 54 ms |
| Kept picture shown again | 2 ms | 7 ms | 28 ms |
| Kept data a picture | 0.5 MB | 2.0 MB | 8.1 MB |
| Owner's RTX 3090 | waiting | waiting | waiting |

- **Real Blender window:** play, scrub back and forth, changed keys, dragging the rock, Ctrl+Z, Ctrl+Shift+Z and 16 quick Ctrl+Z – all right on the
  last full run (both cases, 10 cm cells). Ctrl+Z brings the same water back (0.0) in 0.6 s. The window itself draws only 2–5 pictures a second here.
- **Graphics-card version = processor version:** ≤ 0.05 mm in 60 pictures (on a software card, so its speed says nothing).
- **Not tested:** a real graphics card, Windows, Vulkan, a big model open beside it, lakes and the sea, two waters at once.

### Build tasks (after the picks; models by the table in CLAUDE.md)

| | What | Model |
| --- | --- | --- |
| W-A | Solver as `core/moving_water.py` + the card's version; exact covered share per cell; closed / open hulls; thin things; tests = these checks | Opus · High |
| W-B | The tick, finding the water, the patch's life in the project (undo, edits of the river, hidden parts, Build, queue), memory limit | Opus · High |
| W-C | The look: foam, ripples, spray; less memory (16-bit numbers) | Opus · Medium |
| W-D | Wheels and tracks on 0598's path; wet tyres, wet tracks | Opus · Medium |
| W-E | Hulls in rivers and harbours: reads 0597's vessels, walls of a quay; patches on lakes and the sea | Opus · High |
| W-F | Hook, pipe, cable; dripping afterwards (reuses 0631e's drops) | Opus · Medium |
| W-G | 3D water near the part in 0795's helper – only after pick 3 and the kit's numbers | Opus · High |

W-A first; then W-B; C – F after that, side by side.

### Choices for the owner (5; on the page, ★ = recommended)

1 what first · 2 where it is worked out · 3 real 3D water · 4 when a part moves the water · 5 how much white water.

**Found beside it, for the lead (water lane):** the **app's own river turns white for one picture** now and then in Material preview while playing (3 times in
50 pictures), also without this prototype: seen in the carrier view, not in the rock view. The app's water materials are marked as changed at
every picture, which may be why. Seen only on the test machine's software graphics; the owner's films from the kit will show whether his card does it too. In `win_wheels.mp4` those
7 pictures (and each film's first) are replaced by a neighbour.

**Open points / follow-up tasks:** the owner runs the kit and sends `Water results.zip` – then the RTX 3090 column and pick 3 can be
filled in. "Done when" item 1 is half done until then. 0795's mock-up: compare the words when it is there.

**Runs, model:** no GitHub run (findings only). Opus · effort High: right for the solver and the cures; the page and kit texts could have been
Medium. One subagent (the independent tester).
