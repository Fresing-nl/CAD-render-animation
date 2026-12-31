"""Task 1015a: REAL undo / redo of the pieces of a place (change, remove, all gardens away), and save / open, in a real Blender
5.2.3 (background), started by ``tests/test_maker_extras.py``.

    blender -b --factory-startup --python tests/extras_undo_child.py -- <repo> <work folder> [<packages>]

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import hashlib
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)
sys.path += argv[2:]

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_extras as MX  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_extras as OX  # noqa: E402
from fresing_render.core import area_pieces as A  # noqa: E402
from fresing_render.core import extra_pieces as X  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)[:300]}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def state():
    """What is drawn and what is known, piece by piece."""
    out = {}
    for ob in MX.objects(sc()):
        co = np.zeros(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", co)
        out[str(ob[MX.TAG])] = (hashlib.sha1(co.tobytes()).hexdigest()[:10], len(ob.data.polygons), tuple(m.name for m in ob.data.materials))
    out["known"] = tuple(sorted(str(s.to_data()) for s in MX.pieces(sc())))
    return out


def same(name, want):
    got = state()
    check(name, got == want, [k for k in {*got, *want} if got.get(k) != want.get(k)][:6])


t = MT.make(sc(), 80.0, 60.0, 0.5, centre=(0.0, 0.0))
MX.add(sc(), X.Barrier(points=((-30, 10), (0, 10), (0, 25)), style="hedge", gates=((10.0, 2.0, "swing", 0.0),), id="hedge 1"))
MX.add(sc(), A.Fence(points=((5, 10), (30, 10)), style="mesh", id="fence 1"))
MX.add(sc(), X.Bridge(points=((-30, -15), (30, -15)), levels=(4.0, 4.0), piers=(20.0, 40.0), id="bridge 1"))
for i in (0, 1):
    MX.add(sc(), X.Garden(outline=((10 + 12 * i, -8), (20 + 12 * i, -8), (20 + 12 * i, 4), (10 + 12 * i, 4)), style="hedge",
                          shed=(18 + 12 * i, 2, 0, 2.5, 2.0), id=f"garden {i + 1}"))
bpy.ops.ed.undo_push(message="start")
A0 = state()
check("made", len(A0) == 6, list(A0))
steps = [A0]
for name, do in (
        ("change", lambda: MX.change(sc(), "hedge 1", height=2.2)),
        ("restyle to a wall", lambda: OX.restyle(sc(), "hedge 1", "brick", 1.8)),
        ("restyle to a wire fence", lambda: OX.restyle(sc(), "hedge 1", "mesh", 1.8)),
        ("remove", lambda: MX.remove(sc(), "bridge 1")),
        ("no gardens", lambda: MX.remove_gardens(sc()))):
    do()
    bpy.ops.ed.undo_push(message=name)
    now = state()
    check(name, now != steps[-1])
    steps.append(now)
check("left", set(steps[-1]) == {"hedge 1", "fence 1", "known"}, list(steps[-1]))
for k in range(len(steps) - 2, -1, -1):
    bpy.ops.ed.undo()
    same(f"undo {k}", steps[k])
for k in range(1, len(steps)):
    bpy.ops.ed.redo()
    same(f"redo {k}", steps[k])
for _ in range(2):
    bpy.ops.ed.undo()
want = state()
MX.change(sc(), "garden 1", height=0.7)              # a change after an undo works on what stands
check("change after undo", state() != want and MX.pieces(sc()))
want = state()
path = os.path.join(WORK, "pieces.blend")
bpy.ops.wm.save_as_mainfile(filepath=path)
same("saving changes nothing", want)
bpy.ops.wm.open_mainfile(filepath=path)
same("opened again", want)
MX.remove(sc(), "garden 1")
check("removed after opening", "garden 1" not in state())
print("DONE", len(FAILED), flush=True)
