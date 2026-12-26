# 0536e – design (worker, for the subagents)

Helpers: `fresing_render/core/units_text.py` (0536h's `mm()`, `m()`, `deg()` + 0536e's `t()`, `kg()`, `kn()`, `tm()`,
`kpa()`, `speed()`, `size()`, `dist()`, `cm()`, `angle()`, `number()` at its end). Each takes the value in the unit the
old text was written in (except `mm()`, `size()`, `cm()`, `m()`, `dist()`: metres) plus the old decimals
(`"g"` = the old `:g`), and on the Metric standard gives the old text exactly; Imperial: lb, kip, kip·ft, psi, mph, in,
ft (the units' own decimals); the decimal sign is the user's. Rule Sizes / Distances: a text written in mm is a Size,
in m a Distance, in cm `cm()`.

Owners (one per file):
- agent A: core/lifting.py, core/lifting_zones.py, core/lifting_gear.py, core/lifting_hoist.py, core/lifting_library.py,
  core/lifting_setup.py, core/lifting_hang.py + tests/test_units_texts_lifting_a.py
- agent B: core/lifting_own.py, core/lifting_wrap.py, core/lifting_multi.py, core/lifting_path.py, core/lifting_reach.py,
  core/lifting_set.py, core/lifting_snap.py, core/lifting_shapes.py + tests/test_units_texts_lifting_b.py
- agent C: blender/ui_lifting.py, lifting_rig.py, lifting.py, ops_lifting.py, lifting_zones.py, setup_crane.py,
  lifting_rope.py, lifting_path.py, ops_setup_crane.py, crane_example.py, ops_lifting_rig.py, ui_lifting_multi.py,
  lifting_multi_sets.py + tests/test_units_texts_lifting_c.py
- worker: core/units_text.py, blender/ui_lifting_make.py, lifting_model/params.py, tests/test_units_texts_lifting.py
Not ours: props.py, tour_sets, pccheck, lifting_plan.py, core/lifting_sheet.py, lifting_drawing.py, lifting_gear_list.py.
