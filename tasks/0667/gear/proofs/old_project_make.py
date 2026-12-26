"""Review 0667 (gear): make a lifting project with the app as it was at 0.2.389 (before the gear window): the pump
skid hung on the AT-40 by the old fields (sling / shackle), plus a load whose ``fr_gear_set`` is missing. Run with the
OLD tree first on the path:

  git archive v0.2.389 fresing_render tests/test_lifting_rigging.py tests/data | tar -x -C <old>
  cd <old> && ~/venv/bin/python -I <this file> <old> <out.blend>
"""

import os
import sys

old, out = sys.argv[1], sys.argv[2]
sys.path.insert(0, old)
sys.path.insert(0, os.path.join(old, "tests"))
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

import fresing_render  # noqa: E402

assert os.path.dirname(fresing_render.__file__).startswith(old), fresing_render.__file__
print("app", fresing_render.__version__)
fresing_render.register()
import test_lifting_rigging as T  # noqa: E402

from fresing_render.blender import lifting as BL, lifting_rig as RG  # noqa: E402

sc = T._new()
c = T._crane(sc)
ld = T._skid(sc)
ld.sling = "builtin:CH8-4L-10"
ld.shackle = "builtin:SH-4.75"
T._above(sc, c, ld, 4.6 - ld.clearance)
h = RG.hang(sc, c, ld)
print("hung", getattr(h, "ok", h), "state", ld.rig_state, "points", len(ld.points))
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out)
