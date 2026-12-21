# 0760 – Split a STEP part into its bodies

**Who:** worker · **Status:** done – 0.2.594 (16 Dec 2026, branch `claude/upbeat-wright-q02ibq`) · **Branch:** `task/0760-split-bodies` or the session's
**Started by:** lead, 16 Dec 2026 (owner 13:09; his "yes" 15:09) · **Model:** Opus · effort High
**Area:** `importer/step_reader.py`, `importer/step_meta.py` (the count), the Import settings window, `context_menu.py`, the part's row in 2 Structure, `reimport.py` (names after an update); tests, guide, one PC check line.
**Not:** cutting one solid into pieces; mesh import (has "Split by loose parts", 0117); weld beads (0323). **Waits for:** nothing (beside 0761: other files)

## Why

A supplier often sends a whole machine as **one part** of many bodies. The app can only move, hide or colour it as a whole. The owner asked for a button that makes the bodies parts of
their own, so the pieces can get joints.

## Read first

0759's report, "For the next task" (how often, cost, where the button sits) and its `tools/make_test_composite.py`.

## Do

1. **At import:** a tick in Import settings, "Split parts of several bodies into parts of their own", with the count from the quick scan. **Off at first**; remembered like the other choices.
2. **Later, on one part:** right-click > **Split into its bodies**, and on its row in 2 Structure; and the way back, **One part again**.
3. **What it becomes:** the part turns into a sub-assembly of the same name at the same place, with one part per body: the body's own name from the file where it has one, else "NAME body 1 …",
   biggest first. Colour, material group, hidden state and place as before. Loose surfaces stay together as one part "… surfaces". A part used several times: every copy splits the same way.
4. **What already hangs on the part** (joint, cable, label, weld, pose, animation step): stays on the new sub-assembly or the right body. What cannot be carried is named **before** he presses OK.
5. **A model update** finds the same bodies again, also when the supplier adds or removes one, and keeps the joints. This is the hard part: say how bodies are recognised and where it fails.
6. **Very many bodies** (more than about 1,000): a question with the number first; the smallest together as "… small pieces", as the mesh import does.
7. Screws and nuts among the bodies: the usual recognition and sorting must work on them.

## Try it

One invented machine saved as one part: split, then a joint, a cylinder and a cable on its pieces, saved, reopened, updated with a changed file. An agent that did not write it tries to break 4 and 5.

## Done when

- [x] both ways and the way back work in the real app, with pictures
- [x] the update test with an added and a removed body
- [x] off = exactly today's import, all test models; import time no slower than 2 % with it off
- [x] guide ("Supplier files"), CHANGELOG, PC check line; merged after a green run

---

## Report (filled in by the chat that did the task)

**What changed.** A STEP part of several bodies can be split into one part per body, at the import (a tick in the Import
settings, off at first, remembered, with the count from the quick scan: "2 parts of several bodies (24 bodies in all)")
or later by right-click > **Split into its bodies…** / **Split…** on its row in 2 Structure; the way back is
**One part again…**. The part becomes a sub-assembly of the same name at the same place, one part per body (the file's
name, else "NAME body 1 …" biggest first; loose surfaces "NAME surfaces"; past 1,000 bodies a question with the number
first, the rest "NAME small pieces"); every copy splits the same way; bolts among the bodies are sorted as usual.
- Reader: cache 13 keeps the body of every meshed face (`b{mid}`) and the bodies' names; `core/bodies.py` does the cut
  at Build; the choice lives on the model root's import settings (`split`, `split_names` by part name); a right-click
  changes the choice and runs a model update on the same cache, so joints, looks and keys come along by the update's
  own pairing (`reimport._split_pairs`).
- What hangs on the part: joint, cylinder, cable, pose, animation steps stay on the sub-assembly; labels, decals and
  painted faces go to the body they sit on. Named in the window **before OK** (every copy): a weld bead on the part, a
  part that is a milling bit / the workpiece / a CNC tool. One part again names first what hangs on one body (joint,
  cylinder, a pose's move, a camera step aimed at it, labels grouped).
- **How a model update recognises the bodies:** a body with its own name in the file by that name; a body without one
  (or a name several bodies share, e.g. four "ISO 4017 - M10 x 30") by its shape and the place of its middle (5 mm;
  bodies share the sub-assembly's origin, so the middle of their box is used, not their origin). A whole split
  assembly is paired with the old one when most of its bodies pair (`_renamed_splits`), and a by-hand split follows a
  renamed part when its body count and body names are the same (`core.bodies.follow_renames`).
  **Where it fails:** a body whose shape AND place both changed is not found: it shows as missing + a new body, and its
  joint is removed (the report says so) – never handed to another body. A renamed part whose bodies also changed loses
  a by-hand split (the tick at the import still splits it). Bolts that move AND swap places keep the right joints but
  the note says "4 parts changed shape – their work is kept".
- Guide `docs/guide/060-import.md` (#split-bodies, Supplier files), function `structure.split_bodies`, tour set
  "bodies" (stop "bodies"), PC check line `import.split_bodies`, real-app test `tools/ui_test_split_bodies.py`
  (14 checks: import tick, both right-click menus, both windows, joint + update to rev B, pictures), test models
  `test_bodies_a/_b.step` (+ `_c` in tests/data: a renamed part, a body removed, an unnamed one added).

**Measured (web machine, 4 cores).** Off = today's import: all 74 STEP models of `tests/data` read by `main`'s and this
reader – every cache array the same apart from the new `b` arrays, tree.json the same apart from the bodies' names, npz
the same size. Sum of read times 98.1 s against 98.1 s (+0.0 %, one run each); counting the bodies costs 0.001 s over
all 74. Best of 7 per model: CPU time −1.2 … +3.7 % (atc, 4axis, cabinet, crane), wall time −1.7 … +7.6 % – within the
±15 % a single run swings here. Not measured on the owner's PC.

**Independent test** (a subagent that did not write the code, items 4 and 5) found 9 faults, all fixed with a test each:
splitting a milling bit / workpiece crashed; welds were never named; One part again checked one copy only; a pose's
move or a camera aim on a body was lost silently; bodies matched by their origin (all at 0,0,0) so a removed motor's
joint went to the new bracket and bolts swapped; a renamed part lost its split and joints; the limit counted one piece
too few; "POST is now called POST".

**Runs:** 2 full runs – the first red only on the guide / app search (the new question found Import options), fixed in
the search words; then the catch-up after the claim (green, 7 min). Released as 0.2.594.

**Open:** One part again also names a cable contact on a body though the cable runs over the whole part again; an
update's notes are repeated per copy.
