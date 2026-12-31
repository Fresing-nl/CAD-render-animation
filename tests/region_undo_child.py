"""Task 0818d: REAL undo / redo of the plants' region in a real Blender 5.2.3 (background), started by
``tests/test_plants_region_ui.py`` (Blender as a Python module keeps no undo stack).

    blender -b --factory-startup --python tests/region_undo_child.py -- <repo> [<packages>…]

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end.
"""

import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.path.insert(0, argv[0])
sys.path += argv[1:]

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_scatter as MS  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_maker_scatter as P  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def state(lid):
    """(the region, the plants' places, the meshes their layer draws)"""
    col = MS.layer_object(sc(), lid).modifiers[MS.MOD]
    detailed = MS.get_input(col, "Detailed")
    keys = sorted({ob.data.get(MS.SHAPE_KEY, "").split(":")[0] for ob in detailed.objects})
    return MS.region(sc()), MS.layer_points(sc(), lid)["x"].tobytes(), keys


workspaces.use_all(sc())
MT.make(sc(), 120.0, 120.0, 1.0)
bpy.ops.ed.undo_push(message="start")
ly = MS.add_layer(sc(), "broadleaf")
lid = ly.id
P.plants_stroke(sc(), lid, [(-20.0, 20.0), (20.0, 20.0)], radius=15.0, strength=1.0)
bpy.ops.ed.undo_push(message="paint")
before = state(lid)
check("painted", len(before[1]) > 0 and before[0] == "", before[0])
bpy.ops.fresing.plants_region("EXEC_DEFAULT", True, region="mediterranean")
after = state(lid)
check("region_set", after[0] == "mediterranean" and after[1] == before[1] and after[2] != before[2], after[2])
bpy.ops.ed.undo()
MS.forget()
got = state(lid)
check("undo", got == before, (got[0], got[2]))
bpy.ops.ed.redo()
MS.forget()
got = state(lid)
check("redo", got == after, (got[0], got[2]))
print(f"DONE {len(FAILED)} {' '.join(FAILED)}", flush=True)
sys.exit(0)
