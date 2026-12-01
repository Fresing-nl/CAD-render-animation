# 0465 – Study: a whole ship (50,000–100,000 parts) – where the app slows down or breaks, and what to do about it

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** the session's own (e.g.
`task/0465-study-whole-ship`)
**Started by:** lead, 30 Nov 2026 (owner 17:1x: a whole cable-lay vessel with its cable-lay spread may come up as a
real job – tens of thousands to ~100,000 parts; a strong showcase for the app) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0465-study-whole-ship.md` (this file's report), `tasks/0465/` (prototype scripts,
numbers, pictures) on **your branch**. Every push `[skip ci]`. Copy your report to `main` at the end (a `tasks/`-only
push).
**Not:** any change to `fresing_render/`, `tools/`, `tests/`, workflows or docs on `main`. No merge, no version claim.
Never the owner's or anyone's real ship, never the demo vessel's private equipment (`fresing-render-vessel` – do not
attach it), never a company name. An **invented** ship only.

## Why

Our biggest test is the stress model (0315): an invented substation topside, **11,228 parts**. On the owner's PC
(25 Nov, 0.2.257): import Normal 55 s, model update 70 s, drag 51 ms/step, clash 38 s with a 7 GB peak, render 17.6 s,
3D page 47 s / 29 MB. A whole ship is **5–10 times** that. Straight-line guesses say ~8–10 min import, ~0.5 s per drag
step and a clash that needs more than his 47 GB – but nobody has measured it. Before a real ship job starts (after the
baseline, ~2–3 weeks), we want to know where the walls are, which planned tasks move them, and what to ask the CAD side
to send.

## Do

1. **An invented whole ship, in sizes.** Start from `tools/make_test_stress.py` (0315's maker; copy it into
   `tasks/0465/`, do not change the original). Make an invented cable-lay vessel ~130 m: hull and decks (large
   B-spline-ish plates – real hulls mesh slowly, see 0301's "Heavy as B-splines"), accommodation block, piping and
   railings, deck crane, and a cable-lay spread (carousel, tensioners, chute / overboarding wheel, A-frame) – the moving
   parts. A realistic mix: many repeated parts (bolts, grating, railing posts, pipe fittings, ladders) beside unique
   ones. Sizes: **~11k (check against 0315), ~25k, ~50k, ~100k** parts. Same ship, more detail – not just more copies.
2. **Measure each size** with the Stress run's lines (`pccheck/stress.py`) on your machine: import Draft / Normal (+
   where the time goes, 0301's `heavy.import_stages`), memory peak, objects / triangles, open the 3D view, drag a joint,
   clash, model update, save / open / backup time and project size, one Cycles and one EEVEE still (memory, time), the 3D
   web page export (time, size), and the moving sea with the ship in it. **Stop a size where your machine runs out**
   and say so; give each number with the machine it came from.
3. **A second form of the biggest size you reached: "simplified".** Everything that never moves (hull, accommodation,
   piping) as a few large shrink-wrapped parts, fasteners left out, only the cable-lay spread and crane in full detail.
   Same measurements. This number tells the owner what to ask for.
4. **For the owner's PC** (Ryzen 9 9900X, 47 GB RAM, RTX 3090 24 GB): from your numbers and his 25 Nov Stress run,
   estimate each line at 50k and 100k, full and simplified. Mark what would not fit (RAM, VRAM, a step longer than a
   user waits).
5. **What moves the walls.** For each wall: which planned task helps and by roughly how much – 0341 (one object per
   sub-assembly), 0342 / 0381b (bolts as one set, part-size filter, leave sub-assemblies out), 0345 (model update keeps
   unchanged parts), 0301 #2 (split transfer), 0381a (hidden parts disabled), 0435 (turning the view), 0397 (sea cost),
   0425 (clash). Then what is **missing**: e.g. instances for every repeated part, a light stand-in for far-away parts,
   clash only between moving and nearby parts, importing a ship in pieces (hull once, spread later), render memory. Rank
   them: gain · could break · when it is worth it. Mark each as **before** or **after the baseline** (CLAUDE.md 6 –
   saved-data changes before the baseline are cheap).
6. **What to ask the CAD side** (plain list for the owner, Inventor and generic): which parts to send in full detail,
   which simplified (Inventor Simplify / shrinkwrap, Level of Detail, substitutes, suppressed fasteners), AP214 or AP242,
   one STEP or several, file size to expect, what the camera never sees.

7. **A modular spread (added 30 Nov 17:4x – owner).** The real case is a **modular** cable-lay system: about 10 large
   frame modules, installed on a ship in 1–3 days with a large onshore crane, set up per job (the full spread, or only
   part of it, e.g. a cable repair job); cables up to **500 mm** diameter. Build your invented ship's spread the same way
   and measure / answer:
   - **~10 modules as separate STEPs** (plus the ship): import them one by one into one project – time, memory, and
     whether one changed module can be updated alone (today's model update; what 0345 adds).
   - **Configurations:** the full spread vs a repair set (a few modules, another deck layout) – one project with several
     set-ups, or one project per film? What the app has today for this, what is missing (a "configuration" list?).
   - **Mobilisation scene at the quay:** the onshore crane lifts the modules onto the deck one by one (time-lapse of 1–3
     days) – what today's Lifting workspace (0412 → 0424) does, what 0458's lifting-gear builder adds (spreader, slings,
     shackles), and whether simplified modules are enough for this film (numbers).
   - **500 mm cable:** a cable path with a realistic minimum bend radius (several metres) through tensioners, chute and
     overboarding wheel – does today's cable tool (0408 / 0409) keep the bend radius, look stiff and keep its speed?
     What is missing.
   Add these rows to the report's table and the ranked list.

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 lines, plain), the table of sizes × lines (machine named) + point 7's rows,
  the owner's-PC estimate, the ranked list with task numbers, "What to ask the CAD side", open points
- [ ] Prototypes and pictures in `tasks/0465/` on your branch (the generator, a contact sheet of the ship at each size)
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it:** the merge train 0464, 0340, 0384 (org move – prepared, unmerged) and the open code tasks. You
change no shared file. If the repository moves to the `Fresing` organization while you run, GitHub redirects the old
address – just go on.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 30 Nov 2026 (point 7 added by the lead the same day), app **0.2.300** (`main` at `b351a90`). Findings only: no
change outside `tasks/`. Branch `claude/study-whole-ship-cad-hwl39x`, every push `[skip ci]` (0 GitHub runs). No
subagents. Everything measured was measured on **this web machine: 4-core Intel Xeon 2.3 GHz, 16 GB, no graphics card,
Linux, real Blender 5.2.3 in the background under a virtual screen** (as `tools/ci_stress.py` runs the Stress check);
the owner's-PC column is an **expectation**, worked out as described under it.

### In short (for the owner)

1. **A whole ship of 100,000 parts imports and works, but slowly.** On your PC (expected): import ~2.5 min, reopening
   from the import cache ~3 min, dragging a joint ~0.2 s per step, playing an animation ~5 pictures a second, turning
   the view ~3–7 pictures a second, the clash check ~6 min, **a model update ~18 min (measured 33 min here)**. Memory up to ~14–20 GB: fits
   your 47 GB; this 16 GB test machine ran out at the 100k model update.
2. **The walls are the number of Blender objects – not triangles, not the file size.** Five things grow much faster
   than the parts (twice the parts → 2–5 times the time): a model update (Blender's own deletion of the old objects is
   most of it), building the objects at import, dragging / playback, the hover highlight and the view.
3. **The same ship "simplified" (hull, accommodation and piping as a few shrink-wrapped parts, no bolts, crane and
   cable-lay spread in full: 947 parts) is quick everywhere:** import 4 s, drag 1 ms, model update 3 s on your PC.
   Only the clash check stays at ~1.5 min – it is set by the moving equipment, not by the ship.
4. **So the first lever is what you ask the CAD side for** (list below): the ship's outside as a light shrinkwrap,
   the spread and the crane as separate full-detail files without fasteners. That works with today's app.
5. **Planned tasks that move the walls, by gain:** 0345 (model update keeps unchanged parts – removes the worst wall),
   0341 (one object per sub-assembly – drag, playback, view, hover), 0342 / 0381b (bolts as one set, leave out small
   parts and sub-assemblies), 0301 #2 (faster reading). **Missing:** a fix for object creation that grows with the
   square of the count, and a clash check that skips the far, standing parts of a ship.
6. **The modular spread (point 7):** ten module files imported one by one into the ship work today (each ~10 s on your
   PC in a 50k ship, ~4 s with a simplified ship); **updating one module alone took 27 s here against 516 s** for the
   whole ship in one file – ask for one STEP per module. A **500 mm cable is not possible yet** (both the drawn route
   and the CAD cable are refused above ~300 mm; the bend radius is only warned about; tensioners are not contacts);
   configurations and a 10-lift quay time-lapse need a "Set-ups" list and a lift sequence (missing), simplified
   modules are enough for that film (its lift check 9 s instead of 135 s).

### The invented ship (`tasks/0465/ship_scene.py`, pictures `tasks/0465/contact_sheet.jpg`, `ship_100k_side.jpg`, `eevee_50k.jpg`)

An invented 130 m cable-lay vessel (no real ship, no company): hull of **B-spline shell plates** by block and strake,
bottom, main / tween deck and tank-top plates (each its own part with its own cut-outs), web frames, side and deck
longitudinals, deck transverses, double-bottom floors and girders, collar plates at the crossings, bulkheads; a forward
accommodation block (cabins as one shared sub-assembly: walls, door, berth, lockers, desk, wet unit, ceiling panels,
sockets, detectors …), wheelhouse with consoles and two wing doors; an engine room (gensets, pumps, a switchboard of
0315's cabinets, piping with flanged joints, small-bore lines with compression fittings, cable trays with B-spline
cables, gratings, ladders); railings, mooring gear, lifeboats on davits, deck piping, floodlights; **0315's deck crane**;
and the **cable-lay spread** – a below-deck carousel on bogies with its coil, two track tensioners (pads on bolts), a
roller route, an overboarding wheel, a stern A-frame with cylinders, the product cable as one long B-spline. 12 joints:
crane Slew / Boom luff / Hoist, Carousel turn, 2 × Squeeze, Wheel turn, A-frame tilt, 2 × Davit slew, 2 × Swing.
Built on 0315's maker (loaded by its path, unchanged). **Same ship, more detail:** the sizes add internal structure,
outfitting, cabin interiors, piping and fasteners (`SIZES` in the file), not copies. The animation of the Stress run
(10 s): slew 120°, luff 20°, hoist 4 m, carousel 90°, A-frame −40°, wheel 60°, squeeze, doors. Revision B (model
update): tensioner pads, one block's collar plates, one railing side, one pipe line's spools – **0.7–1.2 %** of the
parts at 25k–50k (3.0 % at 11k: the lockers were still in it then; removed before the 25k run).

Run on the web machine: `tasks/0465/run_stress.py` starts the app's own Stress lines (`pccheck/stress.py`, unchanged)
in a real Blender with the ship as the model, plus three study lines (where the import's time goes – 0366's stage
clocks; an EEVEE still; the moving sea, 0396's way). Deviations: the Solid view turns 2 pictures, not 12 (software
drawing: 16–35 s a picture says nothing about a graphics card); the Cycles stills are the no-graphics-card form of the
lines (Live 960 × 540 4 samples, Render 480 × 270 Draft, CPU).

### Measured – sizes × lines (web machine: 4-core Intel Xeon 2.3 GHz, 16 GB, no graphics card; app 0.2.300)

"topside" = 0315's stress model on today's app, as the comparison for 11k. The 100k column joins three runs
(`merge_runs.py`): the 16 GB machine stopped the first at the Live picture (my profiler ran beside it) and the second at
the model update (out of memory); the model update at 100k comes from a third run with only import, joints, save and
update. Raw numbers per run: `tasks/0465/results/`.

| Line | topside | ship:11k | ship:25k | ship:50k | ship:100k | ship:100k-simple |
| --- | --- | --- | --- | --- | --- | --- |
| Parts placed / unique | 11,228 / 1,995 | 10,633 / 2,131 | 23,840 / 3,224 | 48,503 / 5,855 | 98,933 / 7,628 | 947 / 69 |
| STEP file MB / made s | 206 / 58.0 | 89.7 / 21.6 | 132 / 31.0 | 269 / 60.2 | 379 / 81.1 | 2.6 / 1.2 |
| Fasteners % | 44 | 32 | 33 | 39 | 33 | 0 |
| Import Draft s | 51.5 | 26.2 | 57.7 | 113 | 264 | 6.0 |
|   triangles M (Draft) | 2.1 | 1.1 | 2.9 | 5.7 | 10.7 | 0.1 |
|   peak MB app / +helpers | 1,283 / 2,864 | 1,279 / 2,142 | 2,061 / 2,422 | 3,345 / 3,345 | 5,720 / 5,720 | 751 / 773 |
| Import Normal s | 56.2 | 26.6 | 60.1 | 125 | 255 | 7.3 |
|   from cache (build + sort) s | 7.4 | 6.0 | 29.1 | 53.1 | 134 | 2.7 |
|   triangles M placed / unique | 4.1 / 1.1 | 1.9 / 0.7 | 5.3 / 0.9 | 10.5 / 1.6 | 19.1 / 2.0 | 0.4 / 0.3 |
|   peak MB app / +helpers | 1,396 / 3,425 | 1,365 / 2,677 | 2,269 / 3,512 | 3,775 / 5,445 | 6,410 / 6,410 | 777 / 920 |
|   reader parse / transfer / mesh s | 11.3 / 17.0 / 14.0 | 5.5 / 8.8 / 5.4 | 7.4 / 13.4 / 7.9 | 14.7 / 28.0 / 17.8 | 20.3 / 66.0 / 25.9 | 0.6 / 0.2 / 1.5 |
|   Blender meshes / objects / sorting s | 0.9 / 1.4 / 0.5 | 1.0 / 1.1 / 0.6 | 1.7 / 5.5 / 1.1 | 3.1 / 29.6 / 1.9 | 5.0 / 81.3 / 4.5 | 0.1 / 0.0 / 0.1 |
| Lists: one redraw ms | 1.1 | 1.6 | 2.8 | 4.2 | 6.4 | 0.3 |
| Hover ms mean / slowest | 6.8 / 12.2 | 8.6 / 16.8 | 26.0 / 38.1 | 57.1 / 69.1 | 121 / 131 | 1.4 / 16.8 |
| Solid view first picture s (software GL) | 6.8 | 5.1 | 10.1 | 18.5 | 35.1 | 1.6 |
| Live first picture s (CPU) | 8.1 | 8.5 | 11.6 | 16.0 | 29.0 | 5.9 |
| Joints / make joints s / Build s | 8 / 1.7 / 0.9 | 12 / 1.7 / 1.0 | 12 / 4.6 / 2.6 | 12 / 11.0 / 4.5 | 12 / 20.9 / 10.1 | 10 / 0.2 / 0.1 |
| Playback ms/frame | 13.2 | 22.2 | 78.9 | 130 | 286 | 1.9 |
| Drag ms/step (slowest) | 12.9 / 19.4 | 22.1 / 25.4 | 78.4 / 88.6 | 125 / 151 | 266 / 304 | 1.3 / 1.5 |
| Clash s / moments / clashes | 45.3 / 845 / 42 | 170 / 7,245 / 35 | 232 / 10,590 / 35 | 301 / 11,008 / 35 | 508 / 10,941 / 35 | 137 / 7,253 / 22 |
|   clash peak MB | 2,928 | 3,170 | 5,019 | 8,074 | 12,193 | 1,767 |
| Sea: still / moving ms/frame | 20.5 / 19.8 | 20.3 / 14.7 | 61.6 / 47.0 | 121 / 126 | 294 / 313 | 3.8 / 2.4 |
| Save s / open s / project MB | 0.9 / 1.4 / 17.0 | 0.8 / 1.5 / 13.9 | 2.2 / 3.1 / 19.7 | 4.3 / 6.7 / 31.5 | 6.6 / 10.5 / 48.1 | 0.1 / 0.1 / 7.0 |
| Backup s | 0.2 | 0.2 | 0.3 | 0.9 | 1.4 | 0.0 |
| Undo s | 0.7 | 0.8 | 1.5 | 3.1 | 5.9 | 0.1 |
| Cycles still s (480x270 Draft, CPU) / peak MB | 10.0 / 2,999 | 9.6 / 2,609 | 12.1 / 4,490 | 17.2 / 7,471 | 24.5 / 11,754 | 8.0 / 1,260 |
| EEVEE still s (960x540, software GL) / peak MB | 49.0 / 4,798 | 26.8 / 4,058 | 57.6 / 5,727 | 148 / 8,642 | 245 / 13,573 | 7.8 / 2,569 |
| Web 3D export s / MB | 27.8 / 8.6 | 22.4 / 9.5 | 32.7 / 15.0 | 53.1 / 26.2 | 70.2 / 44.6 | 8.3 / 2.4 |
| Model update s / parts changed / reused | 75.0 / 103 / 1,899 | 53.8 / 319 / 2,123 | 187 / 277 / 3,216 | 516 / 352 / 5,846 | 2,002 / 754 / 7,617 | 6.0 / 193 / 67 |
|   update peak MB app / +helpers | 4,117 / 6,439 | 3,964 / 5,548 | 5,826 / 7,252 | 9,160 / 10,640 | 11,127 / 11,127 | 1,994 / 2,257 |
| Whole run, minutes | 9.0 | 7.8 | 15.5 | 30.6 | 93.4 | 3.5 |

- **Where this machine stopped:** 100k, at the model update (Blender 11.9 GB + the reader's helpers > 16 GB), after the
  Live picture, clash check, EEVEE still and web export had pushed Blender's memory to 12–13.6 GB. A third run with only import, joints, save and update (Blender at ~7 GB before the update) got through: **2,002 s, of which removing the old objects 1,356 s and building the new ones 357 s; Blender 11.1 GB**.
- The 100k ship's Blender objects: 101,783 (98,933 parts + 2,850 sub-assembly empties), 7,629 meshes; 50k: 50,208;
  25k: 24,914; 11k: 11,307; simplified 1,230 (picture script `picture.py`).
- Profiles (Blender as a Python module, 25k, `profile_build.py`): an import into an empty project from the cache 25 s
  – the weld check 14.4 s (its search by shape, capped at 10 s), `build` 5.2 s; a **model update 349 s – 246 s in
  Blender's own `bpy.data.batch_remove`** of the old objects, 41 s building the new objects while the old ones still
  exist, 17 s carrying welds over, 9 s `_take_names`.
- Blender's deletion alone (`delete_speed.py`, bare objects sharing 50 meshes, parented to empties):

  | objects | create | `batch_remove` all at once | in chunks of 1,000 | one by one |
  | --- | --- | --- | --- | --- |
  | 5,000 | 0.2 s | 0.2 s | 0.5 s | 4.9 s |
  | 10,000 | 0.3 s | 1.6–3.3 s | 6.6 s | 19 s |
  | 20,000 | 1.1 s | 11.5–17 s | 29 s | 56 s |
  | 40,000 | 2.6 s | 55–67 s | 98 s | 261 s |

  The cost goes with *objects removed × objects in the file* – removing a few hundred changed parts from a 100k file
  costs seconds (each chunk of 1,000 ~2.5 s at 40k), removing all of them ~7 min (expected at 100k, bare objects).

### The owner's PC (Ryzen 9 9900X, 47 GB, RTX 3090 24 GB) – expected, not measured

Each line's time here × the ratio owner / web machine on the same model (0315's topside: his Stress run 25 Nov,
0.2.257, against 0315's web run, 0.2.234 – the nearest pair): import Normal × 0.55, Draft × 0.87, open from cache
× 1.29 (Blender's side was slower on his PC), drag / playback / hover / save × 0.66, clash × 0.71, web export × 0.62,
model update × 0.54; memory the same. `~` = extrapolated from 25k → 50k (a power law per line). **!** = longer than a
user waits for it (interactive > 40 ms, open > 60 s, update > 2 min, clash / export > 5 min) or more memory than
40 GB. `tasks/0465/estimate.py`.

| Line (owner's PC, expected) | topside | ship:11k | ship:25k | ship:50k | ship:100k | ship:100k-simple |
| --- | --- | --- | --- | --- | --- | --- |
| Import Normal | 31 s | 15 s | 33 s | 69 s | 141 s **!** | 4.0 s |
| Open from the import cache (build + sort) | 9.6 s | 7.8 s | 38 s | 69 s **!** | 173 s **!** | 3.5 s |
| Drag a joint | 8.5 ms | 15 ms | 52 ms **!** | 82 ms **!** | 175 ms **!** | 0.9 ms |
| Playback of a built animation | 8.7 ms/frame | 15 ms/frame | 52 ms/frame **!** | 86 ms/frame **!** | 189 ms/frame **!** | 1.2 ms/frame |
| Hover highlight | 4.5 ms | 5.6 ms | 17 ms | 38 ms | 80 ms **!** | 0.9 ms |
| Clash check (10 s animation) | 32 s | 120 s | 164 s | 213 s | 359 s **!** | 97 s |
| Save / open | 0.9 s | 1.0 s | 2.0 s | 4.4 s | 6.9 s | 0.1 s |
| Web 3D export | 17 s | 14 s | 20 s | 33 s | 44 s | 5.2 s |
| Model update (~1 % changed) | 40 s | 29 s | 100 s | 277 s **!** | 1,073 s **!** | 3.2 s |
| Memory after import (app) | 1.4 GB | 1.4 GB | 2.3 GB | 3.8 GB | 6.4 GB | 0.8 GB |
| Memory, clash check | 2.9 GB | 3.2 GB | 5.0 GB | 8.1 GB | 12.2 GB | 1.8 GB |
| Memory, model update (+ helpers) | 6.4 GB | 5.5 GB | 7.3 GB | 10.6 GB | 11.1 GB | 2.3 GB |

Not in the table (expectations):
- **Turning the 3D view** (0415's costs per object on his PC: ~1.3–3.1 µs per object, +10–40 ms for 19 M triangles on
  the card): 11k ~25–60 pictures a second, 25k ~12–30, **50k ~6–15, 100k ~3–7 (choppy)**, simplified 60 (the screen's
  limit). 0435's PC-check line will measure it.
- **Graphics-card memory** (24 GB): the Solid view's drawing data of the 100k ship was +4.3 GB here (in RAM, software
  drawing), EEVEE +5 GB, Cycles' scene +4.7 GB (Live) – together under ~15 GB: **fits the RTX 3090**; an 8 GB card
  would not hold the 100k ship in EEVEE and the view at once.
- **Renders:** the 100k ship has 19.1 M placed / 2.0 M unique triangles at Normal – Cycles instances shared meshes, so
  a 4K Preview on his card ~1.5–2 × the topside's 17.6 s (expected); EEVEE stills 960 × 540 took 245 s here in software
  drawing – on his card seconds, not minutes (expected).
- **RAM:** the 100k ship peaks at ~13.6 GB (EEVEE) and ~16–20 GB during a model update (expected) – fits his 47 GB;
  **a 16 GB PC cannot update a 100k model** (measured here), a 32 GB PC is near the limit.

### Point 7 – a modular spread (added 30 Nov 17:4x)

**What was built** (`tasks/0465/modules_scene.py`, `modules_run.py`; raw numbers `tasks/0465/results/mod*.json`): the
ship **without** its spread as one STEP (the 50k ship: 46,410 parts, 267 MB; or simplified: 140 objects, 3 MB) and
the spread as **10 module STEPs** on skids (a beam grillage, four padeyes with shackles, sea-fastening clamps with
bolts): M01 carousel (1,262 parts), M02 loading tower with a 6 m chute (67), M03 / M04 tensioners (404 each), M05 / M06
roller skids (98 / 83), M07 overboarding wheel (106), M08 A-frame (62), M09 power pack (145), M10 control cabin (67) –
2,698 parts, 0.4–1 MB each – plus **M11** a jointing container for the **repair set-up**, and the product cable as a
CAD cable (Ø 500 and Ø 300 mm, straight runs and true arcs, wrapped round the chute and the wheel). Every module is
drawn in ship coordinates (its place in the full set-up), as a yard's general arrangement gives it. The invented
modules are lighter in parts than real ones (a real module with its frame, walkways, piping and hydraulics is
probably 1–5k parts); the per-part costs above apply to the rest.

**Measured** (web machine; one Blender, the steps one after the other in one project):

| Step | 50k ship (46,410 parts) | Simplified ship (140 objects) |
| --- | --- | --- |
| Import the ship | 126 s | 9 s |
| Import one module (67–1,262 parts), each | **15–18 s** (10 modules: 162 s) | 6–7 s (10 modules: 68 s) |
| … of which the weld-bead search at the end | **10 s every time** ("stopped after 10 s") | not run |
| Update **one** module alone (M03, 404 parts, new pads) | **36 s** (the update itself 27 s: take apart 7, remove old 6, bounds 3.4, faces / welds 3, set aside 2.8) | 8 s (update 1.7 s) |
| for comparison: update the whole 50k ship *with* its spread (one file) | 516 s | – |
| Repair set-up: 6 modules imported, 5 moved to their repair places (Place) | 100 s + 0.3 s | 35 s + 0.01 s |
| Project file, full set-up | 31 MB | 7 MB |
| **Draw cable route** (click the coil, the chute, two rollers, the wheel), **Ø 500 / 400 mm** | **refused**: "the path that can be read lies 205 / 229 mm beside the cable as it is drawn, ~30 m from its start" | the same |
| Draw cable route, **Ø 300 mm** | drawn in 34 s: 68.4 m, 1 sheave (the wheel), 34 rollers (its rim rollers), 1 chute, 2 bends; 29 new joints | 2.9 s |
| Re-solve after a change (live, a pose or a setting) | **2.4–2.8 s** | 0.12–0.15 s |
| Smallest bend (MBR) 4 m / 10 m | warns "bends tighter than its smallest bend … at 'Bend 2': **286 mm**" (the cable kinks over the roller where it comes down from the chute); the route itself is not changed | the same |
| Run motor step (6 s), Build / playback | 8.0 s / 134 ms a frame | 0.4 s / 5.6 ms |
| The **CAD cable** (lines + true arcs, 6.25 m wrap round the chute) Ø 500 / Ø 300 | **refused**: 4.45 / 4.51 m beside the cable, 12.2 m from its start (the wrap round the chute) | the same |
| Quay lift: place a CC-750 crawler crane (library) on the quay | **127 s** | 8 s |
| The tensioner module as the load (404 parts, volume × density, CoG) | 0.2 s (282 t: the invented frames are solid plate) | 0.01 s |
| Propose the lift path (hoist, slew, lower onto its deck place) and check it, 298 moments, clearance against everything | **135 s** (search 111 s) | **8.9 s** (search 4.5 s) |

The lift's checks came out red (the invented 282 t over the sample chart's capacity at that radius, the crane placed
1.1 m too close for "Hook to here", the load not hung on rigging): the timing is the point, not the plan.

**Answers:**

- **~10 module STEPs, one by one:** works today. Each import costs a fixed ~6 s plus what grows with the project:
  in the 46k-part project 15–18 s each, of which **10 s is the weld-bead search** that runs out of its budget at
  every import (a 67-part tower included). **Updating one module alone took 27 s against 516 s** for the same change
  in a one-file ship – splitting into module files is today's cheapest form of what 0345 does. 0345 adds: no removal
  and rebuild of the module's unchanged parts (the 6 s remove + 7 s take apart), and its joints / cables kept by
  identity. Owner's PC (expected, × 0.54–0.66): a module import ~10 s, an update of one module ~15–20 s in a 50k
  project; ~4 s and ~1 s with a simplified ship.
- **Configurations (full spread vs repair set):** what the app has today – one project holds every module;
  **Visibility sets** hide the modules a set-up does not use; **Saved scenes** keep visibility, pose, camera and
  background per set-up. What it lacks: **module places per set-up** – a Place move is for every scene, and a whole
  model's place is never part of a pose (0093). Today's ways round it: a **Copy** of the module at its repair place
  (shares its shapes, follows its model updates – measured nothing, it is 2 Structure > Copy), hidden in the other
  set-up's visibility set; or **one project per set-up** (Save As), with the module files shared. Missing: a
  **"Set-ups" list** (per set-up: which modules, where, its deck layout; switching like a saved scene; a module update
  reaches every set-up) – new saved data, an added kind: after the baseline is fine.
- **Mobilisation at the quay (1–3 days as a time-lapse):** today's Lifting plan (0412 → 0424) does one lift at a time:
  a crane from the library (sample charts up to CC-1600), a module as the load (mass by volume × density **or entered**,
  CoG), Hook to here, a proposed path as an animation "Lift <load>", the checks along it (clearance against everything
  near – 0424 limits that to real obstacles). **0458's builder** adds the rigging as one parametric set (spreader beam,
  slings, shackles, master link) snapped onto the padeyes. Missing for this film: **a lift sequence** (ten loads one
  after another in one animation, each checked; the crane walking or re-rigging in between) and a **time-lapse**
  frame rate (the Weather & time step already moves the sun and the light over a step). **Simplified modules are
  enough for this film** (the crane, the rigging and the module's outline are what the camera sees): the check above
  took 135 s against the full ship and 9 s against the simplified one; placing the crane 127 s against 8 s. A
  shrink-wrapped module's volume × density is wrong (holes filled): its **mass must be entered** (weighed or from the
  drawing) – ask for it with each module.
- **500 mm cable:** **not today.** Both ways in are refused at Ø 400–500 mm: the drawn route ("205 mm beside the cable
  as drawn") and the CAD cable with real wrap radii ("4.5 m beside", also at Ø 300 mm). At Ø 300 mm the drawn route
  works and runs (Build 0.4 s, 5.6 ms a frame with a simplified ship). **The bend radius is checked, not kept:** the
  route is a tight string – straight between contacts, round only on a sheave, chute or drum – so where it comes down
  from the chute over a roller it kinks (286 mm), and an MBR of 4 or 10 m only gives the red warning. **A tensioner is
  not a contact** (its tracks are not round): the tight cable does not pass between its pads, it lies on the rollers
  before and after. Speed: 2.4–2.8 s per re-solve in the 46k-part project (0.12 s with a simplified ship) – what
  grows with the project there is not found yet. A round part exported with **B-spline faces** (as 0315's "castings")
  is refused as "no round face" by Draw cable route; the test files use true cylinders and tori.

**Rows for the ranked list:** 15–22 below.

### Where it slows down – the walls (this machine; "x" = how much the time grows when the parts double)

| Wall | 11k → 25k → 50k → 100k (this machine) | Grows | Why (measured) |
| --- | --- | --- | --- |
| **W1 Model update** | 54 → 187 → 516 s → 2,002 s (remove old 1,356 s, build new 357 s, 0.8 % changed) | ~3 x per doubling | **Removing the old objects**: Blender's own `bpy.data.batch_remove` – 246 of 349 s in a profiled update at 25k (`tasks/0465/profile_build.py`). Its cost goes with *objects removed × objects in the file*: 10k → 1.6 s, 20k → 11.5 s, 40k → 54.5 s for bare objects (`delete_speed.py`); in chunks or one by one it is *slower*, not faster. Then building the new objects while the old ones still exist (38 s at 25k against 5 s in an empty project) |
| **W2 Building Blender's objects at import** | objects 1.1 → 5.5 → 30 → 81 s; open from cache 6 → 29 → 53 → 134 s | ~2.5–5 x | grows faster than the parts in a real Blender; the cause is not found yet (open point): a profile of the 25k import with Blender as a Python module showed `build` at 5.2 s; bare objects of one name are made in 2.6 s per 40k (`delete_speed.py`) |
| **W3 Drag a joint, playback** | drag 22 → 78 → 125 → 266 ms; playback 22 → 79 → 130 → 286 ms | ~2–3.5 x | every scene update walks every object (0381: ~1.5–2 µs each, faster than linear); the moving parts are the same 12 joints at every size |
| **W4 Hover highlight** | 8.6 → 26 → 57 → 121 ms | ~2–3 x | a ray against every object at each mouse move |
| **W5 Clash check** | 170 → 232 → 301 → 508 s (simplified 137 s); 3.2 → 5.0 → 8.1 → 12.2 GB | ~1.3 x | driven by the **moving** parts (carousel, wheel, crane, tensioners: 7,000–11,000 moments between frames because the carousel and wheel turn all the time); the standing ship adds less, but memory grows with it |
| **W6 Memory** | update peak (app + helpers) 5.5 → 7.3 → 10.6 GB → 11.1 GB (Blender alone; the maker of revision B used another 3.7 GB beside it); EEVEE still 4.1 → 5.7 → 8.6 → 13.6 GB | ~1.5 x | the whole project in memory twice while updating; Blender's drawing data for the Solid view / EEVEE |
| **W7 Import reading** | Normal 27 → 60 → 125 → 255 s (parse + transfer 14 → 21 → 43 → 86 s) | ~2 x (linear) | parse + transfer on one core (0301); meshing on all cores; linear, no wall on its own |
| W8 Weld check at import | 1 → 14 → 17 s (50k) | capped | ship parts that look like weld beads start the search by shape, capped at 10 s (`core/weld_cad.SHAPE_BUDGET`) – bounded, not a wall |
| W9 Moving sea | moving 15 → 47 → 126 → 313 ms a frame, still (playback) 20 → 62 → 121 → 294 | – | the frame time with the sea is the playback's (W3); 0397's ~21 ms of hull foam did not show in this set-up (Simple, Rough, after Build) |
| W10 Solid view (turning) | not measurable here (software drawing) | – | 0415: per picture ~1.2 µs per object sharing a mesh, ~4 µs with its own mesh, 0.3 µs per instance + triangles; for 100k parts (+ ~15k sub-assembly empties) that is ~150–350 ms → **3–7 pictures a second on the owner's PC** (expectation); 50k: ~6–12; simplified: smooth |

### What moves the walls – planned tasks and what is missing (ranked: gain · could break · when it is worth it)

| # | Step | Moves | Gain (expected, 100k ship) | Could break | When | Baseline |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **Ask the CAD side for a simplified ship** (list below) – no app work | all | 100k → ~1k parts: every line in seconds (measured: simplified column) | nothing | **now**, for the real job | – |
| 2 | **0345** model update keeps unchanged parts' objects | W1, W6 | update ~18 min → ~3 min on the owner's PC (expected: removing and building only the ~750 changed parts takes seconds – removal costs *removed × objects in the file*; what is left is reading the STEP, ~2.5 min, which 0301 #3 'read only changed parts' would cut further) | joints, welds, cables, looks on kept parts (its brief lists the hooks) | before a ship job starts | **before** (already planned so) |
| 3 | **0341** one object per sub-assembly (off by default) | W3, W4, W10, W2 | drag / playback 266 → ~5–20 ms here (0381: 25 → 0.6 ms on the topside), view ~3–4 x, fewer objects to build and remove | picking one part, looks per part, welds, clash, web export (0381: ~90 files assume one part = one object) | before a ship job | after is fine (an added kind, off by default; owner 30 Nov) |
| 4 | **0342 / 0381b** bolts as one set, part-size filter, leave sub-assemblies out | W2, W3, W5, W6 | the ship is 33–39 % fasteners: 100k → ~65k objects (bolts as instances: 0.3 µs each instead of 1.2–4 µs); "leave out" the inside structure / engine room / cabins → ~5–15k | left-out parts back only by a model update | before a ship job | **before** (it stores what was left out) |
| 5 | **Missing: faster creation and removal of objects** – find what makes creation grow with the project (W2), avoid `batch_remove` on many objects (e.g. remove the model's collection as a whole, or keep old objects for reuse – 0345 does the latter for updates) | W1, W2 | open from cache 150 s → ~30 s here at 100k (expected), Undo / re-import too | Blender behaviour (test per Blender version) | after 0345 | after (no saved data) |
| 6 | **Missing: import a ship in pieces** – several models in one project already work (Imported models); a guide section + Stress line "add the spread to a ship already in the project" | W1, W2, W7 | a change of the spread re-reads 2k parts, not 100k | nothing new | with 1 | – |
| 7 | **0301 #2** split the transfer over helpers | W7 | reader ~−40 % (0301: Big 43 → 31 s on 4 cores; 24 cores more) | memory: each parsing helper holds the file (~1 GB per 100 MB of STEP) | after 2–4 | after |
| 8 | **Missing: clash check only between moving and nearby parts** – the standing ship's 95k parts are first sorted into a box tree once; per moving body only the boxes it can reach | W5, W6 | memory 8 → ~3 GB at 50k (expected), time −20–50 % | missing a clash with a far part (none can reach it) | when a ship is checked | after |
| 9 | **0425** grouped model overlaps + where the time goes | W5 | rows readable; its time point (18.6 → 59.7 s with the tick on stress small) | – | running | after |
| 10 | **0381a** hidden parts "disabled in viewports" | W3 | only for what the user hides (e.g. the inside of the hull hidden: −50–80 % per drag step) | stale matrices (fixed in it) | running | – |
| 11 | **0435** PC-check line "turning the 3D view" | W10 (measures) | the owner's real view speed per size | – | waits for 0381a | – |
| 12 | **Missing: a light stand-in for far-away parts** (one joined, decimated mesh per block that stands in until a part is clicked) | W10, W3 | view and drag like the simplified ship | everything that picks a part | only if 1–4 are not enough | after (derived data) |
| 13 | **0397** sea hull foam | W9 | not seen here | – | as planned | – |
| 14 | **Missing: render memory** – Cycles' device memory for 19 M placed / 2 M unique triangles is ~1.2–2 GB (CPU here) – fits the RTX 3090's 24 GB with room; EEVEE / Solid view drawing data is in graphics memory on the owner's PC (here 8.6 GB of RAM for EEVEE at 50k with software drawing) | – | no wall on the owner's PC (expectation); a PC with an 8 GB card would be near the limit at 100k | – | – | – |
| 15 | **Missing (point 7): the weld-bead search at every import runs over a big project** – 10 s at each module import into the 46k-part project (stopped by its budget), not run in a small one | modules | 10 modules: −100 s here (~−60 s on the owner's PC) | welds a model really has (search only the new model's parts) | before a modular job | after (no saved data) |
| 16 | **Missing (point 7): cable Ø 400–500 mm** – the drawn route and the CAD cable are refused ("205–229 mm" / "4.5 m beside the cable"); the reading's tolerances look made for 6–300 mm; repeat files: `tasks/0465/modules_scene.py` | 500 mm cable | the cable-lay film at real size | the exactness checks of 0408 / 0409 | with 0408 / 0409 (Cables lane) | after |
| 17 | **Missing (point 7): the smallest bend as a rule of the route**, not only a warning – where the cable changes direction off a roller or an edge it takes at least its MBR (an arc), as a real cable does | 500 mm cable | looks right; the warning becomes the exception | the tight-string solver's exactness (0078) | with 16 | after |
| 18 | **Missing (point 7): a tensioner as a contact** – two tracks that hold the cable straight between them (today it is not round, so not a contact; the tight cable ignores it) | 500 mm cable | the cable runs through the tensioners | contacts of other kinds (chutes, rollers) | with 16 | after |
| 19 | **Missing (point 7): "Set-ups"** – per set-up the modules and their places (full spread, repair set), switched like a saved scene; a module's update reaches every set-up | configurations | one project for every job; no copies, no second project | saved scenes, visibility sets, Place | when the modular job starts | after (an added kind) |
| 20 | **Missing (point 7): a lift sequence** – several loads lifted one after another in one animation, each checked; with 0458's rigging and the Weather & time step a 1–3 day time-lapse | mobilisation film | the quay film as one animation | the lift checks per load | after 0458 G1–G2 | after |
| 21 | **Missing (point 7): round faces drawn as B-splines** taken as round (fit a cylinder / torus) – Draw cable route refuses such a roller ("no round face") | cables, joints | CAD files that export castings / rollers as B-splines | the hover's axis (0088) | when a real file shows it | after |
| 22 | **Missing (point 7): live re-solve of a cable grows with the project** (2.4–2.8 s in 46k parts, 0.12 s in 140 objects) – find what it reads beyond its own parts | cables | live posing of a cable in a whole ship | – | with 16 | after |

### What to ask the CAD side (plain list for the owner)

Send **several STEP files, not one**, each a model of its own in the same project (1 Import > Imported models):

| File | What is in it | Detail | Expected size |
| --- | --- | --- | --- |
| 1. Ship – outside | hull outside skin, decks, superstructure outside, railings, masts, lifeboats, deck equipment that stands still | **Simplified** (Inventor: Shrinkwrap / Simplify of the whole ship model, "remove internal parts", "remove parts by size" < 50 mm, holes filled; one or a few solids per block / deckhouse) | a few hundred parts, 5–50 MB |
| 2. Cable-lay spread | carousel, loading arm, tensioners, chute / overboarding wheel, A-frame, rollers, hoses on them | **Full detail** of what moves and what the camera sees close up; **fasteners suppressed** (Content Center bolts, nuts, washers) | 2–10 k parts, 30–150 MB |
| 3. Deck crane | the crane | full detail, fasteners suppressed | 0.5–2 k parts |
| 4. Only when the animation goes inside | engine room, a cabin, a hold | full detail of that room only | as needed |

How, in **Inventor** (2022 and newer):
- **Model States** (older Inventor: Level of Detail representations) with the fasteners and the inside structure **suppressed**, then
  *File > Export > CAD Format > STEP* from that model state. Or **Simplify** (Assemble tab > Simplification > Simplify):
  envelopes or a single solid body, "remove parts by size", "remove holes / pockets", output a single body or one body per
  part. **Shrinkwrap substitute** in a model state does the same and keeps the link to the full model.
- **Content Center fasteners:** filter them in the browser (or `Select > Component Size`) and suppress them in the model state
  that is exported. The camera never sees a bolt on a 130 m ship from more than 3 m away.
- STEP options: **AP242** (or AP214) – both carry colours, names and the assembly tree; **not AP203** (no colours).
  "Include sketches" off. Units mm.
- Keep the assembly structure (sub-assemblies per module); keep part names (they sort the parts into groups).
- One file per module so that a change of the spread is a small model update, not a whole ship.

Generic (any CAD system): the same split – a shrink-wrapped / "light" export of the ship (one solid per block, holes and
inside parts removed), and the moving equipment as separate full-detail STEP files without fasteners.

What the camera never sees (leave it out or shrink-wrap it): everything inside the hull (frames, longitudinals, floors,
brackets, tanks, double bottom), the engine room and its piping, cabin interiors (furniture, ceilings, sockets), cable
trays and small-bore piping, bolts / nuts / washers anywhere, parts under covers.

For the **modular spread** (point 7):
- **One STEP per module** (frame module, tensioner, chute, A-frame, power pack, …), each with its origin at a fixed deck
  reference (or in the ship's coordinates of the general arrangement), so that a changed module is a small model update
  (27 s here against 516 s for one big file).
- With each module: its **weighed or calculated mass and CoG** (a shrinkwrap's volume gives a wrong mass) and its
  **padeyes named and placed** (the lifting plan's lift points).
- The **product cable**: its diameter, its **minimum bend radius** (installation and storage) and its route as a
  centre line – not as a swept solid (the app refuses a 400–500 mm solid today; see open points).
- Which modules make which **set-up** (full spread, repair set) and where each stands on deck in each.

### Open points

- **The 100k model update** was measured only in a third, light run (import, joints, save, update). After a working session (Live picture, clash check, EEVEE, export) the same update did not fit 16 GB: a 16 GB PC cannot update a 100k model in practice, a 32 GB PC can.
- **W2 (building objects grows with the square of the count) is measured, not explained**: 1.1 → 5.5 → 30 → 81 s for
  11k → 100k in a real Blender; an import of the 25k ship into an empty project with Blender as a Python module took
  only 5.2 s for `build`. A profile of the 50k / 100k build in a real Blender (one run, ~10 min) finds the line – it did
  not fit beside the 100k runs on this 16 GB machine. Candidates: Blender's unique-name search for thousands of parts
  with the same name ("ISO 4017 M12 x 40.0815"), linking to collections, the per-part custom properties.
- **The owner's-PC column is an expectation** from one pair of runs of another model; the Stress check on his PC with
  this ship would replace it. If wanted: a PC-check option "Stress with a whole ship (50k)" that makes this generator's
  ship instead of the topside – the generator would move from `tasks/0465/` into `pccheck/` (a small task; the 100k
  size needs ~20 GB free and ~1 h on his PC).
- **Clash time is set by the moving equipment's motion**, not the ship's size: the simplified ship still took 137 s
  here, because the carousel and the wheel turn during the whole animation (7,000–11,000 moments between frames). Worth
  a look in 0425's time point or after it: a turning body that is not round (sectors, spokes, rollers) is checked at
  every in-between moment against everything near it.
- The invented ship's hull is light in triangles (1.9 M at 11k against the topside's 4.1 M): its shell is 104–416
  B-spline plates and boxes. A real hull from Inventor (many curved plates, cut-outs, chamfers) would add triangles,
  meshing time and render memory, not objects – the walls above stay where they are.
- In the 100k runs 4 of the 8 engine-room platforms stood outside the hull (the grey plates aft in the contact sheet);
  fixed in the generator afterwards – no count changed, no effect on the numbers.
- Sea: the moving Simple sea added 0–20 ms a frame over playback here (W9); 0397's 21 ms of hull foam did not show in
  this set-up – 0397 should keep its own measurement.
- Nothing of this study is on `main` except this report (`tasks/`-only push); the scripts and pictures are on the
  branch `claude/study-whole-ship-cad-hwl39x` (`tasks/0465/`).
