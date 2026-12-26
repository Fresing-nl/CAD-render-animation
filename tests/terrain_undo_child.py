"""Task 0627b, independent tester: REAL undo / redo of the terrain in a real Blender 5.2.3 (background), started by
``tests/test_terrain_save_breakers.py``. Blender as a Python module keeps no undo stack; this one does.

    blender -b --factory-startup --python tests/terrain_undo_child.py -- <repo> <work folder>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end.
"""

import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_maker_terrain as OPS  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def base():
    return MT.current(sc()).base.copy()


def paint():
    return MT.current(sc()).paint.copy()


def full():
    return all(MT._full(ob) for ob in MT.tiles(sc()))


def push(msg):
    bpy.ops.ed.undo_push(message=msg)


def stroke(pts, brush="RAISE", **kw):
    OPS.brush_stroke(sc(), pts, brush=brush, strength=1.0, radius=4.0, **kw)


def picture():
    """A tiny render: the pieces' nodes are made for it (task 0800)."""
    from fresing_render.blender import ground_pieces as GP
    r = sc().render
    r.engine, r.resolution_x, r.resolution_y, r.filepath = "CYCLES", 48, 32, os.path.join(WORK, "p.png")
    sc().cycles.samples, sc().cycles.device = 1, "CPU"
    bpy.ops.render.render(write_still=True)
    return len(GP.find(sc()).modifiers[0].node_group.nodes)


def pieces():
    """Shapes and nodes made at a render – after the last undo step – and undo, redo, a save round them."""
    from fresing_render.blender import ground_pieces as GP
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location, cam.rotation_euler = (0.0, -6.0, 2.0), (1.2, 0.0, 0.0)
    sc().collection.objects.link(cam)
    sc().camera = cam
    push("camera")
    n = picture()
    check("pieces_made_for_a_render", n > 50, str(n))
    stroke([(-3, -3), (3, -3)], brush="PAINT", target=1)
    push("gravel")
    more = picture()
    check("pieces_follow_the_grounds", more > n, f"{n} -> {more}")
    for step in ("undo", "undo", "redo", "redo", "undo"):
        getattr(bpy.ops.ed, step)()
        check(f"pieces_there_after_{step}", GP.find(sc()) is not None)       # (a step made after a render holds nodes
        if sc().camera is not None:                                         # and their shapes: both come back)
            check(f"pieces_again_after_{step}", picture() > 50)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "pieces.blend"), copy=True)
    check("pieces_not_in_a_save", len(GP.find(sc()).modifiers[0].node_group.nodes) == 1)


def main():
    assert MT.undo_post in bpy.app.handlers.undo_post, "the terrain's undo handler is not registered"
    workspaces.use_all(sc())
    MT.make(sc(), 40.0, 40.0, 0.5)
    push("make")
    b0, p0 = base(), paint()
    stroke([(0, 0), (4, 4)])
    push("raise")
    b1 = base()
    stroke([(-6, -6), (-2, -2)], brush="PAINT", target=2)
    push("paint")
    b2, p2 = base(), paint()
    bpy.ops.ed.undo()
    check("undo_paint", np.abs(paint() - p0).max() < 1e-6 and np.array_equal(base(), b1),
          f"paint diff {np.abs(paint() - p0).max()}")
    bpy.ops.ed.undo()
    check("undo_raise", np.array_equal(base(), b0), f"max diff {np.abs(base() - b0).max()}")
    check("undo_tiles_full", full())
    bpy.ops.ed.redo()
    bpy.ops.ed.redo()
    check("redo_both", np.array_equal(base(), b2) and np.abs(paint() - p2).max() < 1e-6)

    # a stroke after an undo (a new branch), then the tiles must agree with the core
    bpy.ops.ed.undo()
    stroke([(8, 8), (12, 8)], brush="LOWER")
    push("lower")
    b3 = base()
    MT.forget()
    check("branch_reads_back", np.array_equal(base(), b3))

    # grow / set_kind / set_pad undone
    n0 = len(MT.tiles(sc()))
    MT.grow(sc(), 10.0)
    push("grow")
    bpy.ops.ed.undo()
    check("undo_grow", len(MT.tiles(sc())) == n0 and np.array_equal(base(), b3) and full(),
          f"{len(MT.tiles(sc()))} tiles, want {n0}")
    MT.set_kind(sc(), 4, "mud")
    push("kind")
    bpy.ops.ed.undo()
    check("undo_kind", MT.slot_kind(sc(), 4) == "concrete", MT.slot_kind(sc(), 4))
    bpy.ops.ed.redo()
    check("redo_kind", MT.slot_kind(sc(), 4) == "mud", MT.slot_kind(sc(), 4))

    # undo across a save: the save empties and refills the tiles in between
    path = os.path.join(WORK, "undo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bs = base()
    stroke([(0, -10), (4, -10)])
    push("after save")
    b4 = base()
    bpy.ops.ed.undo()
    check("undo_across_save", np.array_equal(base(), bs) and full())
    bpy.ops.ed.redo()
    check("redo_across_save", np.array_equal(base(), b4))

    # open the file, stroke, undo back to the opened state
    bpy.ops.wm.open_mainfile(filepath=path)
    bl = base()
    check("open_equal", np.array_equal(bl, bs))
    push("opened")
    stroke([(-8, 0), (-12, 4)], brush="LOWER")
    push("after open")
    bpy.ops.ed.undo()
    check("undo_after_open", np.array_equal(base(), bl) and full())

    # a save that failed (save_pre, never save_post), a stroke, the safety timer, undo / redo
    bpy.ops.wm.open_mainfile(filepath=path)
    push("o")
    MT.save_pre()
    stroke([(0, 8), (4, 12)])
    push("stroke after failed save")
    b5 = base()
    MT.refill_empty()
    check("failed_save_refilled", full() and MT.STORE not in MT.collection(sc()))
    push("refilled")
    bpy.ops.ed.undo()
    bpy.ops.ed.redo()
    check("failed_save_stroke_kept", np.array_equal(base(), b5))
    path2 = os.path.join(WORK, "undo2.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path2)
    bpy.ops.wm.open_mainfile(filepath=path2)
    check("failed_save_then_save_reopen", np.array_equal(base(), b5))

    # undo of Make: no terrain, no tile left; redo: the terrain back
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(sc())
    push("empty")
    push("empty 2")
    MT.make(sc(), 30.0, 30.0, 0.5)
    stroke([(0, 0), (3, 0)])
    push("make + stroke")
    bm = base()
    bpy.ops.ed.undo()
    check("undo_make", MT.current(sc()) is None and not [m for m in bpy.data.meshes
                                                          if m.name.startswith(MT.PREFIX) and m.users])
    bpy.ops.ed.redo()
    check("redo_make", MT.current(sc()) is not None and np.array_equal(base(), bm) and full())


try:
    main()
    pieces()
except Exception as e:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    FAILED.append(f"crashed: {e}")
print(f"DONE {len(FAILED)} {FAILED}", flush=True)
sys.stdout.flush()
os._exit(0)
