# 0760 – Split a STEP part into its bodies

**Who:** worker · **Status:** running (16 Dec 2026, branch `claude/upbeat-wright-q02ibq`) · **Branch:** `task/0760-split-bodies` or the session's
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

- [ ] both ways and the way back work in the real app, with pictures
- [ ] the update test with an added and a removed body
- [ ] off = exactly today's import, all test models; import time no slower than 2 % with it off
- [ ] guide ("Supplier files"), CHANGELOG, PC check line; merged after a green run

---

## Report (filled in by the chat that did the task)
