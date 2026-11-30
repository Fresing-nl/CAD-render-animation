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
