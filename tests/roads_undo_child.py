"""Task 0629b: REAL undo / redo of the roads' ribbons in a real Blender 5.2.3 (background), started by
``tests/test_maker_roads.py``. Blender as a Python module keeps no undo stack; this one does.

    blender -b --factory-startup --python tests/roads_undo_child.py -- <repo> <work folder>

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
from fresing_render.blender import maker_roads as MR  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def push(msg):
    bpy.ops.ed.undo_push(message=msg)


def shapes():
    """{road id: the ribbon's points as bytes}"""
    out = {}
    for ob in MR.ribbons(sc()):
        me = ob.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        out[str(ob[MR.TAG])] = co.tobytes()
    return out


def main():
    assert MR.undo_post in bpy.app.handlers.undo_post, "the roads' undo handler is not registered"
    workspaces.use_all(sc())
    t = MT.set_up_test(sc())
    MR.set_up_test(sc())
    push("roads")
    s0, c0 = shapes(), MR.check_test(sc())
    check("start", len(s0) == 3 and MR.ground_missing(sc()) == 0, c0)
    side = t.stamp("Side street")
    x, y = side.points[0]
    MR.drag_point(sc(), "Side street", 0, (x + 3.0, y))
    push("drag")
    s1 = shapes()
    check("drag_changes_the_ribbon", s1["Side street"] != s0["Side street"])
    MR.add(sc(), "lane", MR._rel(MT.current(sc()), ((-40.0, 10.0), (-10.0, 14.0))), rid="Lane")
    push("add")
    check("add_makes_a_ribbon", len(shapes()) == 4)
    bpy.ops.ed.undo()
    check("undo_add", sorted(shapes()) == sorted(s1) and shapes() == s1, sorted(shapes()))
    bpy.ops.ed.undo()
    check("undo_drag", shapes() == s0 and MR.check_test(sc()) == c0, MR.check_test(sc()))
    check("undo_nothing_missing", MR.ground_missing(sc()) == 0)
    check("undo_ground_under", MR.ground_through(sc(), per_road=800) < 0.0)
    bpy.ops.ed.redo()
    check("redo_drag", shapes() == s1)
    bpy.ops.ed.redo()
    check("redo_add", len(shapes()) == 4)
    bpy.ops.ed.undo()
    bpy.ops.ed.undo()
    # undo across a save: the save empties the ribbons and writes them again
    path = os.path.join(WORK, "roads.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    check("save_keeps_ribbons", shapes() == s0)
    MR.drag_point(sc(), "Side street", 0, (x - 3.0, y))
    push("after save")
    bpy.ops.ed.undo()
    check("undo_across_save", shapes() == s0 and not any(MR._empty(ob) for ob in MR.ribbons(sc())))
    # open the file: the ribbons written again, then an undo after a change
    bpy.ops.wm.open_mainfile(filepath=path)
    check("open_equal", shapes() == s0, MR.check_test(sc()))
    push("opened")
    MR.change(sc(), "Country road", markings="edges")
    push("markings")
    style = {str(ob[MR.TAG]): ob[MR.STYLE] for ob in MR.ribbons(sc())}
    bpy.ops.ed.undo()
    check("undo_after_open", shapes() == s0 and MR.ground_missing(sc()) == 0)
    was = {str(ob[MR.TAG]): ob[MR.STYLE] for ob in MR.ribbons(sc())}
    bpy.ops.ed.redo()
    now = {str(ob[MR.TAG]): ob[MR.STYLE] for ob in MR.ribbons(sc())}
    check("redo_after_open", now == style and was["Country road"] != now["Country road"]
          and now["Country road"] == MR.STYLES["edges"], (was, now))


try:
    main()
except Exception as ex:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    check("ran", False, repr(ex))
print(f"DONE {len(FAILED)} {' '.join(FAILED)}", flush=True)
sys.stdout.flush()
os._exit(0)
