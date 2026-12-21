# 0768 – Cable rollers and drums: carried cables, Speed from, a wire rope's bend, Add drum

**Who:** worker · **Status:** done (21 Dec 2026, 0.2.607) · **Branch:** `claude/relaxed-curie-l12puh`
**Started by:** lead, 21 Dec 2026 (0757's report, app gaps 4, 9 and 10 – found while the owner built a quadrant set-up)
· **Model:** Opus · effort High
**Area:** `blender/paths.py` (roller turning, the cable's speed), `blender/ui_paths.py` (`_speed_from`), `blender/spool.py`
(Add drum, the bend check on a drum), `core/` maths beside them if needed; tests; guide 4 Motion > Cables and paths.
**Not:** the free end, a wheel reached later, the grip's place (0762) · the sea cable (0532 lane) · the private kits.
**Waits for:** nothing (0762 merged). Start from the newest `main`.

## Goal

What the owner builds for customers – a quadrant or handler carried over the deck, winches on a ship that sails – moves
right without hand work: the rollers under a carried cable turn, the cable's speed is counted once, a wire rope's bend
on its drum is judged by wire-rope rules, and Add drum turns only the drum.

## What happens (0757's words, general)

1. **Rollers under a cable that a moving part carries do not turn.** The cable's own speed is 0 (it lies still on the
   carried part), so every roller it touches stands still, also those on the deck it slides over.
2. **"Speed from" a slide joint counts its travel twice when the ship also sails:** the layback fell from 38 m to 0.
3. **A wire rope's bend on its drum** is checked against 10 × Ø since 0.2.589 unless a Min. bend is typed. Wire ropes
   have their own D/d rules (a drum or sheave ratio for the rope, not a cable's MBR).
4. **Add drum** puts the drum's joint on the sub-assembly above the barrel: a drum that is not its own sub-assembly
   turns its whole winch.

5. **(from 0758, 21 Dec) "Only when the cable reaches it" keeps the row's side:** a contact added by a click on a
   wheel's top is drawn under it, so the wire runs through the frame for about 1 s until the user presses Flip side.
6. **(from 0758) After Add drum on a wire read from CAD, "From CAD cable again" is still needed:** without it a short
   wire lost its path (0.2.599) or its drum shows a fleet angle of 90° (0.2.601).
7. **(from 0758) A drawn cable's note says "the CAD cable does not lie exactly on …"** although there is no CAD cable.
8. **(from 0764) A drum wire read from its far end** couples its lower sheave with a negative ratio and says it "turns
   the other way … left as it is"; typing the ratio at a pose other than 0 adds an offset.
9. **(from 0764) A click on a drum's flange or on its wound wire** quietly makes a wrong drum.

## Do

1. Reproduce all four on invented models (a carriage on a slide with a cable lying on it over two deck rollers; the
   same on a sailing ship – Vessel at work; a winch whose drum is a part of the winch sub-assembly, not its own).
   Tests that fail today.
2. **A roller turns at the speed the cable slides over it:** the cable's speed relative to that roller – the carried
   part's motion counts where the roller does not ride along with it. A roller that rides along with the carrier and
   has no slip stands still. Pick the rule from the motion of the two (cable stretch, roller axis), not from names.
3. **The speed is counted once:** a joint chosen in "Speed from" gives the cable's speed relative to its own parent;
   the ship's motion is not added again. Check the layback on a sailing ship before and after (numbers in the report).
4. **Wire rope on a drum or sheave:** the check uses D/d for wire ropes. Find the usual values (crane and offshore
   winch standards; give the source in the report and in the tooltip); a typed Min. bend still wins. The words say
   "D/d" for a wire rope and "MBR" for a cable. Old projects keep any value they had typed.
5. **Add drum turns the drum only:** the joint goes on the barrel part(s) the user picked – a new sub-assembly made for
   them if needed, as the app already does for other joints – never on the winch above. The way back (undo, Remove)
   leaves the model as it was.
6. **Items 5 – 9:** a contact added by a click takes the side the click was on (top of a wheel = over it); Add drum on a
   CAD wire keeps the wire's path and fleet angle with no second click; the note names a CAD cable only when there is
   one. Items 8 – 9: the wire's direction is found from its path, not from which end was read; a typed ratio is the
   ratio at every pose; a click on a flange or wound wire finds the barrel (or says it cannot). Each a test that fails today.
7. Every route and drum in `tests/data`, the lessons and the tour keeps its motion where it was right (say in the report
   which changed and why).

## Done when

- [x] the four cases and items 5 – 9 in the real app, a picture each (`tasks/0768/`)
- [x] old projects open with the same motion where it was right; cable, spool and lesson tests green
- [x] tooltips for the D/d check; guide 4 Motion > Cables and paths; `changes/0768.md`; function list stamps
- [x] merged after a green run; report below filled in

## Not in this task

Gaps 1 (a scissor lift's Lowest / Highest in open slots), 3 and 5 (0769). Anything of the private kits.

---

## Report (filled in by the chat that did the task)

**Model and effort:** Opus · High – right for the roller drag (new maths in `paths_rollers.slides`) and the drum work;
items 3, 5, 7 alone would have done with Medium. No subagents (no independent tester: the brief named none, and the
second AI's review after the merge stays). Measured on the web machine (4 cores, Blender 5.2.3 as a Python module);
nothing here is measured on the owner's PC, and the pictures are drawn from the app's own numbers with matplotlib (no
screenshots of the panel).

**What changed and what was measured** (invented test models only; `tests/data/test_carried.step` new –
`tools/make_test_carried.py`: a carriage carrying a cable over two deck rollers, and a winch whose drum is no
sub-assembly with a wire over a lead sheave to a post)

1. **Rollers under a carried cable turn** (`paths_rollers`: `slides`, `end_moves`, `_slides_of`; `paths.carried`). At
   Build a wheel the cable is dragged over – an end that a part holds moves, and not with the wheel – turns by the
   slide as well as by the payout; a wheel riding along stands. The carriage moves 3 m: each deck roller turns
   1146° = 3 m / r 0.15 m (before: 0). Picture `tasks/0768/carried_rollers.png`. Clear keys puts the couplings back.
2. **Speed from a slide joint counted once** (`paths.pay_map`, used by every payout reader): a cable whose speed joint
   moves the part it is fixed on pays nothing out. test_moving at 3 kn, Speed from = "Travel" (10.5 m aft), layback at
   frames 1 / 51 / 101 / 151 / 226 / 289: before 20.00 / 2.47 / 0.00 / 0.00 / 0.00 / 1.42 m, after 20.00 / 12.93 /
   10.67 / 11.35 / 1.15 / 36.05 m – the same as the cable with a speed joint of its own. `speed_from_ship.png`.
3. **Wire rope by D/d** (`core/flex_kinds.rope_min_radius`, `paths_sea.min_bend(drum=)`, `lay_line.limit_of`): no Min.
   bend typed → a sheave at least D/d 20 (R = 10 d), its drum 18 (R = 9 d); the warning says "sheave D/d 17.0 – a wire
   rope asks at least D/d 20 on a sheave (D/d rule for a wire rope, ISO 4308-1 / FEM 1.001, group M5 (now ISO 16625)
   …)", the panel "(D/d 20, drum 18)"; a typed Min. bend wins; tooltip of Min. bend says it. **Source:** ISO 4308-1
   (cranes, selection of wire ropes, drums and sheaves; group M5: h1 = 18 drum, h2 = 20 sheave) and FEM 1.001;
   ISO 4308-1 was withdrawn and replaced by ISO 16625 (iso.org 37643 → 57301). The withdrawal was checked online; the
   table values themselves come from the standard as widely quoted, **not** read from the standard's text here.
4. **Add drum turns only the drum** (`spool.drum_parts`, `barrel_of`, `_make_joint`): barrel, flanges, shaft – never the
   winch's frame and motor; the question "What turns with the drum?" (0767) is gone. Remove leaves the winch as it was.
5. **"Only when the cable reaches it"** (`paths.approach_side`): takes the side facing the straight run between what is
   before and after the wheel. On test_later with both sides clear (0758's case): under → over. `reaches_later.png`.
6. **Add drum on a CAD wire** keeps its path and end: the cable's own barrel joint gives way to the drum's and the wire
   is read again at once (before on the old model: the end was lost and the fleet angle read 90°; after: end on the
   post, 6.9° = atan(0.5 / 4); on the new model with the lead sheave 13.8°). `winch_add_drum.png`.
7. **Drawn cable notes** name no CAD cable ("… off the route as drawn"; no gap notes).
8. **Drum wire read from its far end**: a first read whose path is wound on a wheel at one end only starts there
   (`read_cad`, `_direction` returns its voters) – paying out leaves the drum, the lead sheave turns −266°/m about +Y
   before and after Add drum (before: +266°/m until Add drum turned it round, then "turns the other way … left as it
   is" on a sheave joint the app had coupled). A coupling the app keeps gets no such note. **The offset on a typed
   ratio was not reproduced:** a ratio typed with 2 m paid out gives offset 0 and the ratio at 2, 0 and −1 m (test).
9. **A click on a flange or on the wound wire** finds the barrel; a wire with no drum under it: "'…' is the wire, not
   the drum: click the drum's barrel".

**Existing routes, drums, lessons, tour (Do 7):** a wheel gets keys at Build only when an end that a part holds
(a fixed point or a wheel) moves against it; spool leave points and sea ends do not count (the lay lesson found that:
its wheels were keyed and the next cable setting took the build off – fixed before the push). Every other route keeps
its couplings as before. The test model test_carried changed only for this task's tests. Old projects: no saved field
was added; a cable read before keeps its direction (the new first-read rule runs only on a first read).

**Tests:** new `test_cable_carried_0768.py` (4), `test_rope_dd_0768.py` (5), `test_add_drum_0768.py` (7),
`test_cable_items_0768.py` (3); locally 1,259 of the cable / spool / drum / lesson / lay / sea-bend tests green and the
lay lesson again after its fix. No new PC-check line or tour stop: no new function – fixes of existing ones (their
lines and stops run on GitHub).

**Runs:** 3 – a full run red (test_sea_after_build: a cable change after Build re-coupled the keyed rollers; fixed), a full run green, the catch-up (full) green; the release run on main (docs) green.

**Open:** the offset of item 8 (not reproduced – the lead may ask the guide's author for the exact steps); a wire
rope's D/d is checked against the drum's barrel radius only (the layers above are not judged separately).
