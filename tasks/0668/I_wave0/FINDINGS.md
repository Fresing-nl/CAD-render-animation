# 0668 – area I: Wave 0 / CI tools / PC check (0583b, 0583d, 0585d1, 0585d2, 0585d3, 0585e, 0659a, 0659b, 0659c)
Measured on: the 4-core web machine, bpy module (no real app). Done by the worker itself (no helper), a light pass:
the split files' numbering, the registry, the graphics decision of the PC check.

## 0585d1 the PC check's lines in one file per area (0.2.468) – and every task since
1. **T** `pccheck/lines/*.py`: two pairs of Full lines share an `order=` number – 2580 (`lifting.own_gear_use`, task 0607,
   and `maker.terrain`, task 0627b) and 2590 (`app.switch`, task 0647, and a line of 0627b in `scene.py`). Two tasks
   running side by side each took "a free number between the neighbours" from the same `main`; nothing checks that the
   numbers stay unique (the merge driver only adds counts). Today harmless – `checks.py:285` sorts stably, so the run
   order falls back to the file names – but the rule "the lines run in `order=`" no longer says what runs first.
   Proven: `grep -ho 'order=[0-9]*' fresing_render/pccheck/lines/*.py | sort | uniq -d` → 2580, 2590.
   Fix idea: the precheck refuses a duplicate `order=` within one kind (PC-check lines; tour stops per set and function
   entries per family are unique today – checked). Still on main: yes.

Checked and fine:
- 0585d2 the function list: 348 entries, every one has an `order=`, no two of one family share one.
- 0585d3 the test tour: no two stops of one set and no two sets share an `order=` (`core/tour_files.read`).
- 0585e the registry: after `fresing_render.register()` every Operator / Panel / Menu / UIList / PropertyGroup /
  GizmoGroup with an idname that a `blender/` module defines is registered – 0 left out
  (`unregistered_classes.py` → `unregistered_classes.txt`).
- 0659a "built-in graphics only": `runner.decide_gpu` keeps FAILED for a real card Cycles cannot find and for
  Arc / Radeon 6x0M–8x0M chips (a driver to update), and never skips "CPU (Cycles add-on not loaded)" in the self-test.
  Windows-only (`wingpu.adapters`), so only read.
- 0659b nights archive: one JSON per night, written through a temporary file + `os.replace`; nothing is deleted.

## Summary
- 1 T. No user-visible fault found in this area. Files of the fix: `tools/ci_precheck.py` (+ its test).
