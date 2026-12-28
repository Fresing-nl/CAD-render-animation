# Review of task 0933a – Digging and laying cable (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. Follow-up needed. Review in progress on main at `a20266d8c`.

## Faults, worst first

1. **Stopping a second print can spoil the first set of files.** Use the block in `tests/test_print_model.py:99–114`. Write at 1 : 100, then at 1 : 200 to the same folder. I interrupted `write` at its 97% “Drawing the picture sheet” callback. The listing still said **100 × 50 × 20 mm**. Both the STL and 3MF now measured **50 × 25 × 10 mm**. The first sheet stayed there. The folder ignores scale and Esc kills the worker (`blender/print_model.py:407–424,491–502`). It writes over good files before the new set is complete (`core/print_model.py:849–886`).
2. **The moving guide is missed when deciding which cables to leave out of a print.** Build `ground_cable_example.set_up_test`, go to frame 320, leave Guide depth ticked, call `print_model.collect`. The guide was body 1, all five cables went into body 0 and the omissions list was empty. The window counted a 90.81 m span including loose cable. `blender/print_model.py:122–125` checks the wheels alone. The ends belong to the guide (`blender/paths_ground.py:1244`). This breaks the promise in `docs/guide/060-import.md:445`. I checked the job sent to the printer software, not a physical print.

## Checks still in progress

The 0869b pictures used hand-placed cables. The 0870b report tried the moving cables without the cut. Check their depth marks together, then the combined beach film. The deep slot is a numerical test until 0920 lands.

## Suggested fixes

| Task | Files under fresing_render | Size |
| --- | --- | --- |
| Keep the last complete print until the replacement passes | core/print_model.py, blender/print_model.py | M |
| Include the guide when checking what moves in a print | blender/print_model.py | S |
