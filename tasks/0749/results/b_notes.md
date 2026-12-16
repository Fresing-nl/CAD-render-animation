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

## Repair round after the independent tester (break.md B1–B10, X1, X2) – 16 Dec

Measured on the 4-core web machine, bpy module (Blender 5.2.3). The tester's tests run as plain tests
(`--runxfail -k "test_b_ or test_ab_"`): **13 pass, 3 do not** (below). My own file: 26 tests (22 + 4 new).

**What changed in the rules (all in `motions_bpy.py` / `review/checks.py`):**

| Row | Rule now | How |
| --- | --- | --- |
| B1–B4 | The try's stamp holds a **lasting address** per value: kind, the thing's id (given when the try opens – rule L1), its name at that moment, the field – separate JSON items. A step is its `fr_step_id` inside its animation's id; no index, no text cut at "\|". | `at_of` / `key_now`; put back, Apply, the save and `load_post` all find the thing by id at that moment. A rename, a "\|" in a name and a step moved in its list change nothing. The line "A try is open: …" and "put back: …" use the name the thing has NOW. |
| B6 | The tried thing gone at Reset: **"The joint is gone – there is nothing to put back"**; the try closes; what else the try moved (poses of other joints) is still put back. Apply on a gone thing: the try closes and "… there is nothing to apply". | `reset_try`, `apply_try` |
| B2 / B8 | Save with a try open: `save_pre` writes the before-values (found by id) and takes the stamp off; `save_post` **and `save_post_fail`** (Blender 5.2.3 has it; it does fire for a path that cannot be written) put the tried state and the very same stamp back. The tried state is written back from a snapshot taken in `save_pre` – not by opening the try again, so nothing can "refuse". Nothing is held for a later save (`_HELD` lives only between the two handlers; every entry point empties it first). | `_on_save_pre`, `_after_save`, `_on_save_fail`, `_restore` |
| B2 / B8 | When the old value **cannot** be put into the file: a handler cannot stop Blender's write (an exception in `save_pre` is only printed). So (1) the app's own Save asks first – `save_refusal(scene)` / the wrapper `save()` raise `SaveRefused` in words ("Save waits: The joint is gone – there is nothing to put back. Reset the try first"; also when a film was built under the try); (2) a save that still comes through Blender's own path leaves memory untouched and **the file carries the stamp** – opening it puts the old value back and says so (the load handler, proved before). Said once: "This save holds a try (…): the old value could not be put into the file (…)". | proved with a setter made to fail |
| B5 | A tried value that is not a finite number (NaN, ±inf, also inside an axis) is refused **before anything is touched** – an already open try stays: "'nan' is not a number: nothing was tried on Boom". A value far outside gets a remark on the try (`remarks`): "720° is more than a full turn – check the number", more than 100 m for a slide, and "The app holds '…' at X (asked: Y)" when the property clamped it. | `_finite`, `_remarks` |
| B7 | Apply records what **stands**: `written` = `proposed` = the value in the project at that moment, `tried` = what the try asked (new field), the title says the written one, `says` tells the story ("tried: 80° – the value was changed by hand to 60° while the try was open; the record holds what stands"). | `apply_try` |
| B9 | Two numbers that differ are never printed the same: `checks.show_pair` adds decimals until they differ (at most 6): "takes 'Boom' to 35°, its limit stops it at 34.96°". Used in the limit sentences and the hand-edit lines. | `review/checks.py` |
| X1 / X2 | `try_on(scene, kind, thing_id, thing_name, field) -> str`: "Boom highest angle is being tried (80°)" / "Trolley the other way round is being tried" / "" – matched by id (by name only when one side has no id); `field` "" = any value of the thing; "flip" / "axis" / "pivot" all mean the axis; a setting the try dragged along answers too ("… – this value changed with it"). Reset under a changed value: the old value goes back **and it is said**: "put back: Boom highest angle 37.6° – the value was changed by hand to 79.96° while the try was open". | `try_on`, `_hand_words` |

**The three tester tests that do not pass, and why:**
- `test_b_a_failed_save_does_not_bring_the_old_try_back_later` – raises the tester's own `SetUp` ("the failed save left
  the try open (then this attack does not apply)"): under the new rule a failed save leaves the try open, so the attack
  cannot be set up. The rule is proved in `test_a_failed_save_leaves_the_try_open_and_unchanged`. The tester's test needs
  rewriting (or dropping) by its owner.
- `test_ab_take_back_while_a_try_is_open_then_reset`, `test_ab_a_record_applied_while_a_try_is_open_then_reset` – piece A
  (`changes_bpy.take_back` / `apply`) does not ask `motions_bpy.try_on` yet; not my file. With the decided rule (Reset
  puts the before-value back and says the value was changed) they can only pass once piece A refuses while `try_on`
  answers a text. `try_on` itself is proved in `test_apply_and_reset_say_what_stands_…`.

**Numbers after the repair** (same tests as before): put back after a try – largest difference **7.2e-7** (crane, the
flip), 2.4e-7 (gantry), 6.7e-16 (linkage): unchanged. Try open / reset, two runs after the repair: crane 3.9–4.4 /
1.7–2.5 ms (was 3.4 / 1.8), gantry 1.6–1.7 / 0.8–1.0 ms (was 1.7 / 0.8), linkage 4.6–6.7 / 2.4–3.2 ms (was 3.4 / 2.0);
stress project (~11,000 parts) 91–104 ms open, 79–101 ms reset (was 84–95 / 80–91). Single runs each, with two other
agents on the same 4 cores: on the small projects the ids and the look-up by id cost about a millisecond; on the stress
project no difference can be told from what one run swings. The JSON files hold the last run.

**Still open (honest rows):**
- A lead motion's **rows** have no id: a row is named by its place in its lead motion. A row moved or removed while a
  try on a row is open is not followed (a row beyond the end counts as gone). Rows need an id in the app (v2) or the
  card must not offer rows while another edit is possible.
- `candidates()` / `choose()` still carry the step by name between the two calls (a rename between "tried in turn" and
  "choose" is not followed) – one call apart, no user edit in between in the prototype.
- "Far outside" is a fixed rule of thumb (a full turn, 100 m), not read from the model's size.
- `save_refusal` is what the APP's Save would ask; Blender's own File > Save cannot be refused from a handler – only
  made safe (the stamp travels with the file). The real app has the same limit today for `compat.blocked()`.

**DESIGN.md changes proposed (section 4, the try):** the stamp's `thing` is an address {kind, id, name, field} (+
`anim_id` for a step) – never a name key or an index; "Reset / Apply / save / open find the thing by id"; "the thing
gone = the try closes, in words"; "save: before-values into the file, the same stamp back after `save_post` and
`save_post_fail`; the app's Save asks `save_refusal` first"; "Apply records what stands (`tried`, `proposed` = `written`)";
"a value that is not a finite number is refused before anything is touched"; section 5: "numbers in a sentence are
printed with enough decimals to differ"; section 3 / piece A: "apply and take back ask `try_on` first and refuse while
it answers".
