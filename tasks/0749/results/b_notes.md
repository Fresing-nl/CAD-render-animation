# Study 0749, piece B – review the motions: findings

Prototype: `tasks/0749/proto/motions_bpy.py` (on a real scene), `review/checks.py` (plain rules), proofs in
`tests/test_motions.py` (22 tests, all pass). Every number below was measured on the **4-core web machine, bpy module
(Blender 5.2.3), no graphics card**, unless a line says otherwise. Numbers: `b_*.json` beside this file.

## B1 – the card: what can be changed here, what must not, and why (corrected against the app's functions)

| On the card | Tried through | Side effect measured (the try's "also" rows) |
| --- | --- | --- |
| Joint: test value | `joints.set_value` (inside its limits) | a pose – never recorded; Apply leaves it, nobody claims it |
| Joint: lowest / highest value, limits on / off | the joint's own properties | **a smaller limit clamps the pose at once** (`apply_limits`: Boom at 20°, lowest angle 10° … the pose row is put back at Reset). The tried limit is also *shown* (the model stands at it) – that pose is put back at Apply too |
| Joint: the other way round | `joints.flip` | none on the crane (cylinder follows); parts stay within 7.2e-7 m. With a cylinder in drive mode the app rewrites the joint's limits (`cylinders.joint_changed`) – then an "also" row |
| Joint: axis and pivot | `joints.set_axis` | members' own places are rewritten (`fr_rest_basis`), riders' arrows too; put back with the whole frame matrix |
| Coupling: ratio, offset | properties | the offset moves the follower (pose row) |
| Cylinder: full stroke, closed length | properties | none in follow mode |
| Mechanism: its driving joint's limits and test value | the joint | as a joint |
| Lead motion: a row's values, window, easing; seconds | the row's own setters | **the row setter moves the joints to the slider's values** when the slider is not at 0 (two pose rows) and takes a standing Build off |
| Animation step: target, seconds, start, easing, on / off | properties | target: none (shown as a pose only) |

Must **not** be changed on a card:
- **Which parts a joint moves, turn / slide, the joint a coupling follows, a cylinder's pins or its mode, a mechanism's
  pins, the kind of a step or the joint it moves** – each rebuilds the thing (`joints.set_kind` resets couplings,
  `cylinders.rebuild`, `set_follows` checks loops): a new thing, not a value with a "before".
- **Axis / way round of a joint that drives a mechanism** – the app's button refuses it ("change it there"). The
  prototype offers the flip there only as the *repair*, when its check says the joint and its mechanism disagree.
- **A step's start** when its Starts rule is "after / with the one above", **its seconds** when Lasts is "whole" or "as
  above": the app works the number out again and the typed value is gone. Generic rule the prototype follows: *a try the
  app does not take is not opened – one line says so* ("Nothing to try: the app keeps …").
- **Anything while a film is built**: its keys hold the joints. The try refuses in words ("… is built … Stop it first").

## B2 – the try
- A save with a try open writes the **old** value and no stamp (save_pre resets, save_post opens it again): proved for
  a limit (37.6° → 80°), a flipped axis and a step target; saved file differs from the untouched project by ≤ 4.8e-7.
- A file written with the stamp in it (emulated: the save_pre handler taken off – Blender's own autosave calls no
  save handler) is put right by load_post, said once: "This file was saved while a try was open (Boom highest angle
  80°): the old value was put back – Boom highest angle 37.6°". Control: without the handler the file really shows 80°.
- `blocked()` = "A try is open: Boom highest angle 80° – Apply or Reset"; Build / render / export asked through the
  prototype's `gate` are refused with "<what> waits. " + that line. **The app's own buttons do not ask the gate** –
  that is the build's work (the precedent: `compat.blocked()`, asked in 21 places of 13 files).
- Put-back after Reset, every field above, three projects (37 tries): largest difference **7.2e-7** (flip on the
  crane; 2.4e-7 gantry; 7e-16 linkage) on every object's world place, own place and every setting. Limit of the test:
  1e-5 (the print's step).
- Ctrl+Z (`b_undo.json`, the real Blender 5.2.3 in the background, `ed.undo` / `ed.redo`): a try opened with **its own
  undo step** – undo takes the tried value and the stamp back together, redo brings both back together. The stamp and
  the value are both project data, so they cannot come apart. Not proved: the key press in a window; a try opened
  without a step (the run was ambiguous). The design should push one step at open, Apply and Reset (task 0565's rule).

## B3 – the checks (words, three levels)
- **A remark inside what the film and the lead motions ask is a problem; one that only the limits allow is "look"**
  ("… – only beyond what the film and the lead motions use (0° … 15°); its limits allow it"). Without this grading the
  unplanted linkage raised 3 problems; with it: 0 problems, 2 distinct "look" remarks (below).
- Planted and found (each repaired through a try + Apply, a record appended to the review folder, afterwards the same
  remarks as before planting):
  - crane, limit 20°: "Limit too small: the step 'Boom goes up' of 'Boom up' takes 'Boom' to 35°, its limit stops it at
    20° – and 10 more remarks like it"; crane, flipped: "The wrong way round: the step 'Boom goes up' of 'Boom up' should
    go up, but 'Boom' goes down" + "'BOOM' goes 250 mm into 'BASE' at 35°" + "Rod pushed in too far: 'Luffing cylinder'
    would have to be 581 mm shorter than fully in".
  - gantry, limits 0 … 40 mm: "Limit too small: the program of 'G-code' (line 6) takes 'Y' to -30 mm, its limit stops it
    at 0 mm" (read from the program with the app's reader, no Build); gantry, X flipped: "'X' is the machine's X axis,
    but its + goes the program's −X way. Programs still run right (the app turns them round); limits, steps and lead
    motions typed by hand go the other way".
  - linkage, limit 10°: "Limit too small: the step 'Platform to 1.5 m' … takes 'Scissor lift drive' to 15°, its limit
    stops it at 10°"; linkage, drive flipped (`joints.flip` – the button would refuse): "'Four-bar drive' turns the other
    way than its mechanism 'Four-bar' was set up for – its links no longer meet".
- **False alarms on the unplanted projects: crane 0, gantry 0, linkage 0 problems.** Linkage: 2 "look" remarks, both
  true of the test model – at the end of the drive joint's limits (75°, set by the app from the mechanism's reach) the
  lift cylinder would have to come out 621 mm of its 182 mm, and arms go 14.9 mm into the base pin at both ends of the
  reach. The film (to 1.5 m, 15°) stays clear: 171 of 182 mm.
- Where "+ should go" comes from: the crane role, the joint's name, a Move joint step's label ("Boom goes up"), a
  one-row lead motion's name, the CNC machine's own sign, a mechanism's set-up. A joint nobody says anything about
  ("Slider-crank drive") gets "+ lowers … – nothing says which way it should go: look at it" (fine, not a remark).
- Left behind (0593's rule, 150 mm / 3 × + 100 mm): a Trolley joint made on the body alone → "Left behind: 'WHEEL' stays
  where it was when 'Trolley' moves". Only still parts are looked at; 0593's known weak spot (a post a sliding door
  leaves) was not measured here.
- Clashes on the way, this motion's parts only (the app's pair test `clash_pairs.narrow`, 5–9 moments, start depth
  taken off): crane flipped 0.51 s, 71 pair tests, 9 pairs; the app's Build + full check of the same 2 s film 10.2 s,
  12 pairs. **All 9 are in the full check's 12; the 3 it misses are between parts that both move but not together**
  (boom / cylinder barrel / rod) – the quick check tests moved against standing only. The tool cutting its workpiece is
  left out and counted. Past 400 pair tests it stops and says "Not all of the way was looked at".
- Rod: crane with a 500 mm cylinder → "has to come out 686 mm when 'Boom' is at 35°, its stroke is 500 mm – the rod
  leaves the barrel"; linkage with the film to 2 m → 258 of 182 mm.
- Against each other: two steps on one joint ("both move 'Boom' between 1 s and 2 s – the later one takes over"), a
  step on a follower ("… follows 'Boom' and moves with it: the step does nothing"), two lead rows (the app's own
  `core.lead_motions.overlaps` sentence).
- Limits typed the wrong way round (lowest 40°, highest 10°): said; the app itself sorts them silently (10 … 40°).

## B4 – the mark
- A `mark` line in the review folder: thing, print, the print's seven part-prints, who, when. Read = print worked out
  now; nothing is written into any button.
- **Stands** after: save + reopen, a rename, its own value, another joint's value, the joint below changing its value.
- **Falls**, saying why: "its limits changed" · "its axis or pivot changed" (and for what rides on it or is its cylinder:
  "what it sits on changed its axis") · "what it follows, or the ratio, changed" · "the parts it moves changed" · "its
  values changed" (a step's target, a lead row) · after the real model update to the crane's revision B: Boom "one of
  its parts was moved or replaced in the model" (the new lamp under BOOM.ASM), Trolley and cylinder stand · gone: "… is
  no longer in the project – its mark went with it".
- **A mark comes back** when the thing is again exactly as it was checked (limit typed back, axis flipped back, the
  part taken out again). That follows from "computed when read"; the owner should know it.
- Cost of reading all marks: crane 27 marks 13 ms, gantry 5 in 1.8 ms, linkage 10 in 6 ms; stress (11,558 objects) 8
  marks 50 ms (one pass over the objects for the CAD tree, shared by all marks); one print alone there 41–45 ms.
- **A printed list, honestly:** paper cannot fall off. A printed "checked" is true for the print it was made on. Print
  the date and each motion's short print code beside its mark; the app can then say for a printed list which lines no
  longer hold ("3 of 27 changed since 12 Dec"), and the page should say "as the project stood on <date>".

## B5 – order and speed
- Order (`b_order.json`): Boom → its luffing cylinder → Trolley; Y → X → Z; each drive joint → its mechanism → its
  cylinder; then lead motions (the one that runs others last), then every film's motion steps. A wrong first axis comes
  before what rides on it. `joints.tree_order` gives the Trolley depth 0 (it sits on a *part* the Boom moves): the
  carrier is the nearest joint above the arrow in the parent chain.
- Small projects: list < 1 ms; all cards 1–4 ms; all checks without a test move 4–32 ms; with the test moves 284 ms
  (crane, 27 steps), 126 ms (gantry), 926 ms (linkage); again (next / back, test moves kept) 15 / 9 / 180 ms; a try open
  2–3 ms, reset 1–2 ms. Two candidates in turn, with all checks: 378 ms.
- Stress project (11,558 objects, 8 joints): list 0.7 ms; a card 5 ms; checks from the settings 3–4 ms; **the test move
  0.7–0.8 s** (5–9 moments); left behind 0.1–0.2 s; clashes on the way 0.6 s (door, 12 parts, 143 pair tests) and 4.8 s
  (crane slew, 216 parts, stopped at 400 pair tests); the same card again 50 ms; a try open 84–95 ms, reset 80–91 ms.

## B6 – two candidates
Each is a try in turn with the same checks; the record holds both with what each check said; the project holds
"before" until one is chosen (put-back checked). **Side by side** would need two poses of one scene at once: two views
of one scene always show the same pose, so it needs a second (linked-copy) scene posed differently – a second
evaluation of the whole model (memory and ~15 ms per update at 11,000 objects, twice) – or two pictures taken in turn
and shown beside each other. In turn costs one test move per candidate (0.19 s each on the crane).

## Facts for B7 (where it lives)
- The try and the test move change the **real model in the main 3D view**; the list beside it must stay usable while
  the model moves. A separate window on another scene would not show the try.
- The list itself is cheap (ms); the first look at a motion on a big model costs ~1–6 s and should be a job with
  progress and Stop, then kept.
- While a film is built the try refuses; while a try is open Build / render / save / export must ask the gate.
- One open try at most; next / back / closing resets it and says so in one line.

## Found in the app (not changed)
1. `joints.set_axis` takes origin + direction only; putting an axis back exactly needs the whole frame matrix (only
   `joints.create` has `frame_world`). The prototype carries its own `set_axis_basis`.
2. `joints.flip` / `set_axis` (the functions) do not refuse a joint that drives a mechanism – only the button does. After
   it the mechanism says nothing (`status` empty) while its links no longer meet.
3. A scissor lift's drive limits come from the mechanism's reach only, not from the cylinder that follows it (the
   linkage test model: 621 mm asked of a 182 mm rod at the limit).
4. Limits typed lowest above highest are sorted silently.
5. Read in `props.py`, not tested here: a step's target (`to_angle`, `to_dist`) has no update callback, so changing it
   does not mark a built film as out of date the way start / seconds do.
6. The stress model's door D-1 swings its leaf 30 mm into a wall panel at 50° (an invented model; a "look" remark).

## Emulated or not proved
- The autosave is emulated (a save without the handler); Blender's timer autosave itself was not run.
- Render / Build refusal is the prototype's gate, not the app's buttons.
- Ctrl+Z: operators in a background Blender, not the key in a window.
- Pose, Cylinder and Motor steps are listed and counted in "against", their targets are not checked against limits.
- No test project has a coupling: the tests make one (Trolley follows Boom).
