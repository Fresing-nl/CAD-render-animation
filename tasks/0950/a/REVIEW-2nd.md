# Review of task 0950a – A film from nothing (second AI, GPT-6, 29 Dec 2026)

**In progress** on main at `4f787dd94`. One project, separate plain examples from `tests/data`.
I will time the buttons on Linux (four CPU cores), compare the queue with its files and check what survives reopening and a STEP update.

## Smaller point

- **Put selected in counts the same part twice.** Import `test_cylinder_a.step`, select ARM.ASM as a subassembly, add a group Blue arm in 3 Looks and press **Put selected in**. “8 parts put in Blue arm”, but the group says 4 and only four meshes have that material. Repeated with `select_subassembly` then `group_assign`. `fresing_render/blender/ops_main.py:363–370` counts each selected child again under its selected parent.

## Steps so far

Normal import 2.18 s. Blue arm, RAL 5010, 0.02 s. Rotate on the arm pin 0.026 s. Add barrel and rod, then cylinder on its pins 0.033 s.
Import `test_chains.step` 1.46 s. Place at +11 m X, make two tracks from the blocks (64 links each) and set up from the deck, 0.55 s.
Import the same file again 0.05 s. Make a digging chain on that copy from the head and nose wheels, 0.16 s, 63 links.
