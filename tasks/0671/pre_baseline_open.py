"""Task 0671 dry run: a project stamped below the baseline (format 1) and one with no stamp, opened and saved by a
version with FORMAT = BASELINE_FORMAT = 2. What does the user see, what stamp does the save write?

    ~/venv/bin/python tasks/0671/pre_baseline_open.py <scratch folder>      (on the dry-run branch)
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

out = sys.argv[-1]
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import compat  # noqa: E402
from fresing_render.core import compat as core  # noqa: E402

print("FORMAT", core.FORMAT, "BASELINE_FORMAT", core.BASELINE_FORMAT)
for name, stamp in (("stamped_1", 1), ("no_stamp", None)):
    bpy.ops.wm.read_homefile(use_empty=True)
    path = os.path.join(out, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc = bpy.context.scene
    for k in (core.STAMP, core.STAMP_APP, core.STAMP_APP_OLD):     # write the old stamp by hand, as an old version did
        if k in sc:
            del sc[k]
    if stamp is not None:
        sc[core.STAMP], sc[core.STAMP_APP] = stamp, "0.2.400"
    bpy.app.handlers.save_pre.remove(compat._before_save) if compat._before_save in bpy.app.handlers.save_pre else None
    bpy.ops.wm.save_mainfile()
    bpy.app.handlers.save_pre.insert(0, compat._before_save)
    bpy.ops.wm.open_mainfile(filepath=path)
    st = dict(compat.STATE)
    print(f"{name}: read stamp {compat.project_format()}, ran {st.get('ran')}, failed {st.get('failed')}, "
          f"newer {st.get('newer')}, note {st.get('note', '')!r}")
    bpy.ops.wm.save_mainfile()
    print(f"{name}: after a save the stamp is {bpy.context.scene.get(core.STAMP)} "
          f"({bpy.context.scene.get(core.STAMP_APP)})")
fresing_render.unregister()
