# Prep 0403 – what is here

- `DESIGN.md` – where it stands, the design (vessel motion on a Spec, cables in a current, wake in a current), the
  interfaces, the split into pieces, risks and the owner's questions Q1–Q8.
- `BRIEF-DRAFT.md` – the task brief as the lead would write it (**draft – lead review**).
- `proto/` – throw-away scripts (run from the repository root with `~/venv/bin/python`):
  - `motion_spec.py` – vessel motion from a Spec's rows with one fixed set of gains → `results/motion_types.json`
  - `roll_damping.py` – roll damping that grows with the roll, growth 0 / 0.5 / 1.0 / 1.5 → `results/roll_damping.json`
  - `types_table.py` – the 11 types with the prototype's rule (**needs branch `prep/0403-sea-s3`**, whose
    `core/vessel_motion.py` has `spec_motion`) → `results/types_table.json`
  - `rig_cost.py` – the rig's sine modifiers per frame change, 20 / 40 / 64 terms (bpy module) → `results/rig_cost.json`
  - `cable_current.py` – a sea cable's span in a current: closed form, honest normal drag by RK4 + Newton →
    `results/cable_current.json`
- Machine: the 4-core web machine (no graphics card), Blender 5.2.3 as a Python module, 10 Dec 2026, `main` at 0.2.448.
- Prototype app code: branch `prep/0403-sea-s3` (`core/vessel_motion.py` block "task 0403 (prep prototype)",
  `tests/test_vessel_motion_spec.py`, 9 tests; with `tests/test_vessel_motion.py` 40 passed locally). Never merged.
