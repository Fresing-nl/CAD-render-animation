# 0768 – Cable rollers and drums: carried cables, Speed from, a wire rope's bend, Add drum

**Who:** worker · **Status:** open – can start (0762 done, 0.2.600) · **Branch:** `task/0768-cable-rollers-and-drums`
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

- [ ] the four cases and items 5 – 9 in the real app, a picture each (`tasks/0768/`)
- [ ] old projects open with the same motion where it was right; cable, spool and lesson tests green
- [ ] tooltips for the D/d check; guide 4 Motion > Cables and paths; `changes/0768.md`; function list stamps
- [ ] merged after a green run; report below filled in

## Not in this task

Gaps 1 (a scissor lift's Lowest / Highest in open slots), 3 and 5 (0769). Anything of the private kits.

---

## Report (filled in by the chat that did the task)
