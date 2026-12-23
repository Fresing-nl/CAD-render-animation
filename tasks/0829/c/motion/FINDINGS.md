# 0829c – group "motion": 0751, 0753, 0754, 0759, 0760, 0761, 0762, 0768, 0769, 0787, 0532e

Run on the working tree (main, bpy module, Linux, web machine). Each script runs by itself:
`~/venv/bin/python tasks/0829/c/motion/<script>.py 2>&1 | grep -vE "^(Info|Fra|Saved)"` (`common.py` = the shared start,
`models.py` = the invented STEP files, written to the scratchpad). No real-app window was used.
Kinds: W wrong result / lost work · S slow · K words. 14 proven findings; no crash found.

## 0769 / 0787 Use this set-up on…

1. **W · `blender/same_setup.py` ~643-651 (the sign rule for a follower of a joint outside).** A copy turns or slides the
   wrong way, with no word, whenever its turn does not reverse the leader's own direction: the rule looks at the
   follower's axis only.
   `same_chuck.py`: a 4-jaw chuck, jaw 1 follows the scroll, set-up used on jaws 2-4 → 1, 2, 4 go +2.50 mm to the
   middle, **jaw 3 -2.50 mm (outwards)**. `same_cage.py`: the same guide roller upside down over the cable, cable +10 mm →
   **-98.48 mm** at the touch point where +98.48, as on the original, is right (the size is the ratio the script typed) (the one turned round under the cable is right).
   Fix: the sign from the leader's direction carried by the copy's placement against the leader's own direction; ask
   ("unsure") when the leader turns. File: `blender/same_setup.py`, its test.
2. **W · `blender/same_setup.py` `_mesh_key` (~77-95).** Same = the same number of points and faces and the same box size:
   a mirrored part passes. `same_doors.py`: the right-hand door (leaf mirrored) is listed as the same and ticked; its
   joint stands at x = 0.05 while its hinge eyes are at x = +0.85 (0.8 m off). "Not the same" is empty.
   Fix: compare the shape too (a few points of the mesh, or the round faces' axes in the part). File: the same.
3. **W · `blender/same_setup.py` `_moved` (what counts as "has its own set-up").** Hoses do not count: use it twice, or
   on a unit that has its own hose → two hoses on one part. `same_hose_twice.py`: the second look lists UNIT 2 as the
   same, nothing busy; after it 'HYDRAULIC HOSE (UNIT 2)' and '… (UNIT 2) (2)' on one part.
   Fix: hose parts, cable parts and way-cover sections count too. File: the same.

## 0760 Split into its bodies / One part again

4. **W · `blender/bodies.py` ~500-506 (`manual = next(…)`), `losses`.** Split, put ONE body in a group, One part again →
   the WHOLE part has that body's look, while the window said "Nothing hangs on one body alone: nothing is lost".
   `bodies_back.py`: before 'Unsorted' 100 % → after 'My red' 100 %, as chosen by hand.
   Fix: only when all bodies have that group, else the part's own look from before; name it. Files: `bodies.py`.
5. **W · `blender/bodies.py` `_faces_to_part`.** Faces painted on ONE copy survive the split and are lost at One part again;
   the window says nothing is lost. The set gets a new key ('hand:1~0'), the copy's own choice keeps the old one.
   `bodies_back.py`: per copy {'hand:1': 'Painted by hand'} → {}. Fix: rename the key there too. File: the same.
6. **K/W · `blender/bodies.py` `losses(split=False)`.** One part again does not name the milling workpiece, a screen on a
   body, a body moved by hand – and the split's own window tells the user to choose a body as workpiece.
   `bodies_workpiece.py`: "nothing is lost"; after it the workpiece is gone, the screen is gone, the 50 mm move is gone
   (the first two are said only afterwards). Fix: the list of uses the split already has, for the way back too.
7. **K small · `blender/ops_bodies.py`.** Split takes a built animation off without a word (`bodies_workpiece.py`: keys
   True → False). Joint values and places are kept.

## 0754 (with 0751, 0753) Find joints…

8. **W · `blender/auto_joints.py` `make` / `_joint` (~760-800).** The model moved or turned between the look and Make (the
   window stays open): the arrows go along, the joints are made at the OLD place. `find_moved_between.py`: test mill
   moved 2 m in X → arrows at x = 2.0, the spindle's joint at x = 0; "Made 4 joints".
   Fix: carry origin, direction and pins by the model's move since the look, or ask to look again. File: the same.
9. **W small · `core/auto_joints.py` (sizes compared in world numbers).** What is found depends on where the model stands.
   `find_off.py`: the test mill 5 or 10 m from the origin → "Y.ASM slide" (ticked) takes the fixed front way covers
   along (23 parts, not 17), at 0, 2 and 20 m not; the slider-crank turned 10° or 33° loses 2 of its 7 rows, at 1° and
   90° not. The cause was not traced to a line. Fix idea: look in the model's own coordinates. File: `blender/auto_joints.py` (what it hands
   over) or the finder.
10. **W small · `core/find_joints.py` (`already`).** A joint the user made on the biggest moving part only is not taken as
    this movement: a second one is made beside it, ticked, no word. `find_partial2.py`: 'Mine' holds SPINDLE HOUSING,
    "Z.ASM slide" is made too and moves it as well – the two add up. Nothing falls apart.
    Fix: say "'Mine' already moves part of it", not ticked. File: the same.

## 0768 cable rollers and drums

11. **W · `blender/paths_rollers.py` ~527-531 + `_slides_of` (`still_pay`, `from_b`).** The rollers turn under a cable
    dragged by a carriage only when the cable pays out NOTHING in the whole animation. One later step that pays out even
    1 mm and they stand still during the drag. `cable_both.py`: carriage 3 m in 0-2 s → rim travel at 2 s 3.0 m; the
    same with a step at 2-4 s that pays 0.001 m → **0.0**, with 1 m → **0.0**.
    By hand: 3.0 m in all three. Fix: choose the held end per moment (where the payout stands), not per Build. File: the
    same, its test.

## 0762 free end (and drawn routes)

12. **W · `blender/paths.py` `_ends` (~1140: `wheels[k]["carrier"] if wheels else flex._stay_part(part)`).** A free end of a
    route over plain rollers only (no sheave or chute) stays in the world, not with the last roller as the guide says
    ("stays with the last thing the cable touches"): `wheels` holds only the kinds that shape the cable, and a drawn
    cable has no parent. `cable_both.py`: the model moved 5 m by the app's own move → the cable spans y -5.03 … 0.03 in
    the model, off its rollers, no status line; built then, they stand still. Fix: the last ROLLER's carrier. File: the same.

## 0532e Lay line window

13. **K/W small · `blender/lay_window.py` `_of_cable` (`item.length`).** The length jumps when Make the cable is pressed:
    25.777 m → **24.972 m** (0.8 m) for the same list; take a station out and it says 25.777 again. The brief's own
    number is 25.78 ± 10 mm. `lay_remove_roller.py`. The two are measured differently (which part of the reel's first
    turn counts was not traced). Fix: one way of measuring for both.
14. **K small · `blender/lay_window.py` `_update`.** A roller taken out of the list is back after Update when the cable still
    lies on it: "FINISHED", the same list, no word why. `lay_remove_roller.py`. Fix: one sentence ("the cable still
    lies on it"). A deleted chute says "use 'From CAD cable' again" for a cable drawn in the app, which has none
    (`lay_window_cases.py`).

## Checked and held

- 0751/0753: seven models turned (33° + 20°) and 30 m off: no axis or direction changes except finding 9 (`find_turned.py`).
  Held-still parts with joint words (guard rail, DIN rail, slewing ring cover, hinge bracket …): nothing, or a row that is
  **not ticked** and says "by its name" (`find_words.py`).
- 0759: colours on a compound inside a compound, on a middle and an inner one, on a shell inside a coloured solid, on one body of a grey
  part: right (`nested_colours.py`). One body three times in one part with three colours: the file OpenCascade wrote
  had only one of the colours, so nothing to judge.
- 0760: split with a joint at 100 mm keeps place and value; faces painted on one copy survive the split itself.
- 0761: read only (report, tests, `round_parts.py`: the key is the mesh, counts, axes, points; dropped at a load).
- 0762: a pulley reached later: length within 0.5 mm, wrap within 0.04° of plain geometry at 0 … 14° up and back, model as is and
  turned (`later_hand.py`).
- 0768: drag only: 3.0 m of rim for 3 m; pay only: 1.0 m for 1 m (`cable_carried.py`).
- 0769: a copy turned half round, jaws at 90° and 270°: right. 11,003 objects, 499 copies: look 0.27 s, window redraw 2 ms,
  use 26 s without progress shown (`big_time.py`).
- 0532e: found, checked and measured the same with the model moved 40 m, turned 37° and 180° (`lay_window_cases.py`).

## Suspected (not proven)

- 0769: when the ratio's sign flips, a follower's lowest and highest are not swapped (read, not run); a follower "by
  table" of a joint outside gets no sign handling and no warning.
- 0769: a ticked target that got its own joints meanwhile is left out without a word.
- 0754: a model update between the look and Make keeps the names, so the old axes would be used (as finding 8).
- 0760: parts of different shape that share a name ("PART") are all split and called "copies".
- 0760: two bodies with different groups for one CAD colour: the last one wins at One part again.

## Known open points counted (from the Reports, not findings)

0754 5 · 0769 2 · 0787 2 · 0760 2 · 0532e 5 · 0751 / 0753 the missed joints they list · 0761 1 (1,000,000 triangles, an
empty part) · 0759 1 (colour of an open surface's cap) · 0768 2 (table values not from the standard, the offset not
reproduced).

## Not looked at

Ctrl+Z after Split, One part again, Use this set-up on… and Make the ticked (needs the real app; by reading each is one
step); picks ended by opening another project; Client view; the real app at all; Windows; Find joints' time on 10,000+
parts; way covers and cables pressed twice in Use this set-up on…; 0761 with an own hard shape; Add drum / `drum_parts`
and the D/d rule by hand; missing entries (tour, PC check, function list, fields.json); whether each test can fail.
