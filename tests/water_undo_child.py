"""Task 0631b: REAL undo / redo of the water and an open of a saved project in a real Blender 5.2.3 (background),
started by ``tests/test_maker_water.py``. Blender as a Python module keeps no undo stack; this one does.

    blender -b --factory-startup --python tests/water_undo_child.py -- <repo> <work folder>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end.
"""

import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)
sys.path += argv[2:]                             # (the test's own packages: the library parts need manifold3d)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import maker_water as MW  # noqa: E402
from fresing_render.blender import ops_maker_terrain as OT  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402
from fresing_render.core import water as W  # noqa: E402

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
    """{body id: the water mesh's points as bytes}"""
    out = {}
    for bid, ob in MW.objects(sc()).items():
        me = ob.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        out[bid] = co.tobytes()
    return out


def wets():
    out = {}
    for ob in MT.tiles(sc()):
        at = ob.data.attributes.get(MW.WET)
        if at is not None:
            a = np.zeros(len(ob.data.vertices), np.float32)
            at.data.foreach_get("value", a)
            out[ob.name] = a.tobytes()
    return out


def stroke_in_the_lake(dy=0.0):
    """What the brush does (ops_maker_terrain): dabs while stroking, then the stroke-end hooks, then its undo step."""
    t = MT.current(sc())
    sx, sy = t.stamp("lake 1").seed          # an island beside the point the lake fills round (on it: no lake)
    OT._TOOL["stroking"] = True
    try:
        for k in range(5):
            t.dab("raise", sx + 5.0 + 0.3 * k, sy + dy, 2.0, 1.0)
            MT.update(sc())
    finally:
        OT._TOOL["stroking"] = False
    for fn in OT.STROKE_END:
        fn(sc())
    push("Terrain stroke")


def main():
    check("handlers", MW.undo_post in bpy.app.handlers.undo_post and MW.load_post in bpy.app.handlers.load_post
          and MW.on_tiles in MT.AFTER_UPDATE and MW.stroke_end in OT.STROKE_END)
    workspaces.use_all(sc())
    MT.set_up_test(sc())
    MW.set_up_test(sc())
    push("water")
    s0, w0 = shapes(), wets()
    check("three_bodies", set(s0) == {"lake 1", "pond 1", "river 1"}, list(s0))
    stroke_in_the_lake()
    s1, w1 = shapes(), wets()
    check("stroke_changed_the_lake", 0 < len(s1["lake 1"]) < len(s0["lake 1"]) and s1["river 1"] == s0["river 1"])
    check("stroke_changed_the_band", w1 != w0)
    bpy.ops.ed.undo()
    check("undo_lake", shapes() == s0, {k: shapes().get(k) == v for k, v in s0.items()})
    check("undo_band", wets() == w0)
    # the terrain read back writes its tiles, plants and – since task 0628b's hooks – the water by itself: all three bodies
    # once, the same shapes, and nothing is left to write (this said "3 written now" and was never run on GitHub: 0862b)
    drawn = MW.water(sc()) is not None and [sorted(d) for d in MW._DRAWN.values()] == [["lake 1", "pond 1", "river 1"]]
    left = MW.refresh(sc(), new=False)
    check("undo_core", drawn and left == 0 and shapes() == s0, (drawn, left))
    bpy.ops.ed.redo()
    check("redo_lake", shapes() == s1)
    check("redo_band", wets() == w1)
    # a body added, then undone: its object goes, redone: it comes back
    t = MT.current(sc())
    cx, cy = MT._middle(t)
    outline = ((cx + 20, cy + 40), (cx + 30, cy + 40), (cx + 30, cy + 48), (cx + 20, cy + 48))
    MW.add(sc(), W.Pond(id="pond 2", outline=outline, level=W.pond_level(t, outline)))
    push("Add pond")
    s2 = shapes()
    check("added", "pond 2" in s2)
    bpy.ops.ed.undo()
    check("undo_add", "pond 2" not in shapes() and shapes() == s1 and MT.current(sc()).stamp("pond 2") is None)
    bpy.ops.ed.redo()
    check("redo_add", shapes() == s2 and MT.current(sc()).stamp("pond 2") is not None)
    n = 0
    while bpy.ops.ed.undo.poll() and n < 10:      # Ctrl+Z all the way back and forth: no crash
        bpy.ops.ed.undo()
        n += 1
    check("undone_back", n >= 2, n)
    for _ in range(n):
        bpy.ops.ed.redo()
    check("undo_redo_chain", shapes() == s2)
    # saved and opened again (as the render queue's background Blender opens it)
    path = os.path.join(WORK, "water.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    check("after_save", shapes() == s2)
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    check("open", shapes() == s2, sorted(shapes()))
    check("open_band", bool(wets()))
    push("opened")
    push("opened 2")
    stroke_in_the_lake(dy=-5.0)                  # another island
    check("stroke_after_open", 0 < len(shapes()["lake 1"]) < len(s2["lake 1"]))
    bpy.ops.ed.undo()
    check("undo_after_open", shapes() == s2)


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    FAILED.append(f"exception {e}")
print(f"DONE {len(FAILED)} {' '.join(FAILED)}", flush=True)
sys.stdout.flush()
os._exit(0)
