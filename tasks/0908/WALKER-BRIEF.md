# 0908b – the walking excavator's look (a helper's part; the session of 0908b leads)

**Goal:** `machine_walker` (14 t, 0908a's plain one) taken for a real one from 3 metres and from 0.5 m, at the level of the 22 t excavator. Its joints stay 0908a's to the number.

**Read first, narrowly:** `tasks/0908/EXCAVATOR-WAY.md` (how the 22 t was made), `tasks/0908/JOINTS-API.md` part 3, `tasks/0908/REF-excavators.md` "Walking excavators", section "0908b – The 22 t excavator" in `tasks/answers/2026-12-26.md` (what the owner missed on the 22 t: do it right here at once),
"Smooth surfaces" at the end of `tasks/0885-simple-and-detailed-vehicles.md`, "The rule" in `tasks/0921-how-worn-and-how-dirty.md`. The drawing kit: `core/vehicles/excavator_kit.py` (`X`), examples `machine_parts/excavator_house.py`, `excavator_cab.py`, `excavator_bucket.py`, `digger_arms.py`.

**Your files (nobody else edits them):** `machine_kinds/walkers.py`; `machine_parts/walker_legs.py` (its shapes; not its numbers or rig unless a piece cannot be real otherwise: then say so); `machine_parts/digger_arms_more.py` (only the look of `digger_slide`);
new `machine_parts/walker_house.py`, `walker_cab.py`, `walker_frame.py`; new `tests/test_walker_look.py`; new `tools/walker_sheet.py` (import what you need from `tools/excavator_sheet.py`).
**Not yours:** `excavator_*.py`, `digger_arms.py`, `cylinders.py`, `machine_frame.py`, `machine_space.py`, `machine_tools/`, `kit.py`, `machine_kit.py`, `looks.py`, TASKS.md, `changes/`. Need a change there? Say it in your report; do not make it.

**What it must show:** short round upper part with a counterweight that hugs the engine, hood with gaps, grilles with depth, hinges, locks, filler caps, steps and rails; an own cab (big round-cornered panes in rubber, roof, wiper, mirrors, lamps, seat, two armrests with sticks, pedals, screen);
the frame between the legs: welded box, slewing ring with bolts, swivel and hoses out to every leg; legs as welded boxes with plate edges, welds, cast eyes, pins with keepers and grease points, all cylinders with their hoses on couplings, hose guards; wheels: big deep-lugged tyres (blocks with thickness, rim with bolts, hub motor);
front feet with claws in their sleeves, worn; stabiliser claws at the rear if real ones have them; the sliding stick with its inner beam bright where it slides, its cylinder, pipes and hose loop; pipes with clamps on boom and stick; own name "FRESING" and "FR 14 W" (`X.bold`). Own colour, no make, no logo.

**Rules:** sizes from real ones (`REF-excavators.md`; three real machines may be looked at on the web, only links in the repository, never a picture) · every size a number, no stretched mesh · Close-up at most 350,000 triangles, Normal 60,000, Traffic 6,000 (a module may ask for its own `budget`) · smooth: `tools/smooth_check.py machine_walker` 0 places on counterweight, hood, cab ·
nothing loose, nothing touching more than 12 mm at both ends of every move (`tests/machine_hits.py`; 0908a's joint tests stay green) · nothing worn is drawn in as a fixed look beyond the materials `worn` / `steel` where metal slides · `offered=False`.

**Rounds:** look at real ones, write the ten largest differences, mend, again; at least three rounds, the last from close by (bucket, leg, wheel, cab, frame).
**When done:** commit on your worktree's branch (attribution lines as in `git log -1`), **never push**, no `[full run]`. Report: what stands, counts, tests run with results, what is weak, what you need changed in files that are not yours. No pictures in the repository.
**The machine is shared:** one render at a time, `--width 1000 --samples 10` for looking, no test longer than about 3 minutes in one call.
