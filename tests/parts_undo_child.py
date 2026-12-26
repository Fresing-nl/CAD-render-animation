"""Task 0859a: real undo / redo of library parts in a real Blender 5.2.3 (background), started by ``test_parts.py``.

    blender -b --factory-startup --python tests/parts_undo_child.py -- <repo> <folder with manifold3d>
"""
import sys

sys.path[:0] = sys.argv[sys.argv.index("--") + 1:]
import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import joints, parts, workspaces  # noqa: E402


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)


def push(what):
    bpy.ops.ed.undo_push(message=what)


def sc():
    return bpy.context.scene


def root():
    return next((r for r in parts.roots(sc()) if parts.data(r)["kind"] == "gears"), None)


def now():
    """Every shape as it stands, and no object that points at something undo has freed."""
    bpy.context.view_layer.update()
    meshes = set(bpy.data.meshes)
    assert all(o.data in meshes for o in bpy.data.objects if o.type == "MESH")
    r = root()
    if r is None:
        return None
    return (parts.settings(r)["z1"], len(parts.objects(r)["Gear 1/Gear"].data.vertices), tuple(parts.turns(sc(), r)),
            round(joints.find(sc(), parts.turns(sc(), r)[1]).couple_ratio, 4), parts.host(r) is not None)


workspaces.use_all(sc())
parts.make(sc(), "beam")
push("beam")
push("again")
states = [now()]
parts.make(sc(), "gears", turns=True)
push("gears")
states.append(now())
for z in (12, 60):
    parts.change(sc(), root(), {"z1": z})
    push("change")
    states.append(now())
beam = next(r for r in parts.roots(sc()) if parts.data(r)["kind"] == "beam")
parts.attach(sc(), root(), next(iter(parts.objects(beam).values())))
push("attach")
states.append(now())
check("different", len(set(states)) == len(states), states)
for k in range(len(states) - 2, -1, -1):
    bpy.ops.ed.undo()
    check(f"undo_{k}", now() == states[k], (now(), states[k]))
for k in range(1, len(states)):
    bpy.ops.ed.redo()
    check(f"redo_{k}", now() == states[k], (now(), states[k]))
print("DONE", flush=True)
