"""Task 0862b: moving water in a REAL Blender 5.2.3 (background) with its undo stack, a save and an open; started by
``tests/test_moving_water_app.py``. The window's timer does not run here: ``turn`` calls it by hand, as it would.

    blender -b --factory-startup --python tests/moving_water_undo_child.py -- <repo> <work folder> <site-packages>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import os
import shutil
import sys
import traceback

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)
sys.path.append(argv[2])                         # (the test's own packages: the library parts need manifold3d)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_water as WA  # noqa: E402
from fresing_render.blender import moving_water as MW  # noqa: E402
from fresing_render.blender import moving_water_bench as B  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def push(msg):
    bpy.ops.ed.undo_push(message=msg)


def turn(frames=4):
    """What the window's timer does until the frame shown is there and a few more are worked out."""
    rt = MW.runtime(sc())
    rt.due = 0.0
    for _ in range(4000):
        d = MW._turn(sc(), rt)
        if d is None or (not rt.dirty and rt.mode == "film" and MW.frames(sc())[0] >= frames):
            return
        rt.due = 0.0


def sound():
    """Every object pointer still leads to one of the file's own objects and meshes, and the river has its hole."""
    obs, mes, mats = set(bpy.data.objects), set(bpy.data.meshes), set(bpy.data.materials)
    for c in [*bpy.data.collections, sc().collection]:
        for o in c.objects:
            assert o in obs, f"{c.name} points at an object that is gone"
            if o.type == "MESH":
                assert o.data in mes, f"{o.name}: a mesh that is gone"
                for m in o.data.materials:
                    assert m is None or m in mats, f"{o.name}: a material that is gone"
    bpy.context.view_layer.update()
    return True


def river():
    return len(WA.objects(sc())["river 1"].data.polygons)


def sheet():
    ob = MW.objects(sc()).get("river 1")
    if ob is None or not len(ob.data.vertices):
        return None
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.attributes["position"].data.foreach_get("vector", co)
    return co


def step(name, fn):
    try:
        got = fn()
        check(name, got is not False, "")
    except Exception as exc:  # noqa: BLE001
        traceback.print_exc()
        check(name, False, repr(exc))


def pick(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def main():
    d = B.set_up(sc())
    s = sc().fresing.moving_water
    s.parts.clear()
    sc().frame_end = 30
    whole = river()
    d["rock"].name = "Rock"
    push("Ready")
    pick(d["pile"])

    def tick():
        bpy.ops.fresing.moving_water_tick("EXEC_DEFAULT")
        push("Moves the water")
        turn()
        assert river() < whole, "no hole"
        assert sheet() is not None, "no water"
        S["first"] = sheet()
        return sound()

    S = {}
    step("tick", tick)

    def undo_tick():
        bpy.ops.ed.undo()
        sound()
        turn()
        assert not len(sc().fresing.moving_water.parts), "the tick is still there"
        assert river() == whole, f"the river has {river()} of {whole} faces"
        assert sheet() is None, "water without a tick"
        return sound()

    step("undo_past_the_tick", undo_tick)

    def redo_tick():
        bpy.ops.ed.redo()
        sound()
        turn()
        assert len(sc().fresing.moving_water.parts) == 1
        assert river() < whole and np.abs(sheet() - S["first"]).max() < 1e-6, "the water is not the same again"
        return sound()

    step("redo_the_tick", redo_tick)

    def twice():
        """A second water gets its own objects from the timer, not from a button: they go before the undo loads."""
        o = bpy.data.objects["Rock"]
        o.location = (-30.0, -31.0, WA.water(sc()).body("pond 1").level)
        push("Move")
        pick(o)
        bpy.ops.fresing.moving_water_tick("EXEC_DEFAULT")
        push("Moves the water")
        turn()
        assert {"river 1", "pond 1"} <= set(MW.objects(sc())), list(MW.objects(sc()))
        bpy.data.objects["Rock"].location.x += 1.0
        push("Move")
        MW.soon(sc())
        turn()
        for _ in range(3):
            bpy.ops.ed.undo()
            sound()
            turn()
            sound()
        for _ in range(3):
            bpy.ops.ed.redo()
            sound()
            turn()
            sound()
        return len(MW.runtime(sc()).areas) == 2

    step("two_waters_undo_redo", twice)

    def rename():
        laid = MW.STATS["laid"]
        o = next(o for o in MW.nodes(sc()) if o.name.startswith("Rock"))
        o.name = "Stone 7"
        push("Rename")
        MW.soon(sc())
        turn()
        assert MW.ticked(sc(), bpy.data.objects["Stone 7"]) is not None, "the tick was lost with the name"
        assert MW.STATS["laid"] == laid, "a new name laid the water again"
        return True

    step("rename", rename)

    def edit_river():
        """The river changed after the tick: whole at once, then the water moves on the new one."""
        from fresing_render.blender import ops_maker_water as OW
        OW.change(sc(), "river 1", width=6.0)
        push("River wider")
        b = WA.water(sc()).body("river 1")
        turn()
        a = next(a for a in MW.runtime(sc()).areas if a.win.body == "river 1")
        assert a.body is b, "the water still runs on the old river"
        gap, n = B.edge_gap(sc())
        assert n and gap < 0.1, f"{gap} mm at the edge"
        bpy.ops.ed.undo()
        sound()
        turn()
        gap, n = B.edge_gap(sc())
        assert n and gap < 0.1, f"{gap} mm at the edge after the undo"
        return sound()

    step("river_edited", edit_river)

    def delete():
        bpy.data.objects.remove(bpy.data.objects["Stone 7"])
        push("Delete")
        MW.soon(sc())
        turn()
        assert [a.win.body for a in MW.runtime(sc()).areas] == ["river 1"], "the pond still moves"
        bpy.ops.ed.undo()
        turn()
        assert len(MW.runtime(sc()).areas) == 2
        return sound()

    step("part_deleted", delete)

    def save_open():
        p = os.path.join(WORK, "water.blend")
        before = sheet()
        bpy.ops.wm.save_as_mainfile(filepath=p)
        assert sheet() is not None and np.abs(sheet() - before).max() < 1e-6, "the save took the water away"
        cut = river()
        q = os.path.join(WORK, "seen.blend")
        shutil.copy(p, q)
        with bpy.data.libraries.load(q, link=True) as (src, dst):
            dst.meshes = [n for n in src.meshes if n.startswith(MW.NAME)]
        assert dst.meshes and not any(len(m.vertices) for m in dst.meshes), "the water was saved"
        bpy.ops.wm.open_mainfile(filepath=p)
        assert sheet() is None
        MW.prepare(sc())
        assert river() == cut and np.abs(sheet() - before).max() < 1e-6, "another picture after the open"
        return sound()

    step("save_and_open", save_open)

    def off():
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in MW.nodes(sc()):
            o.select_set(True)
        bpy.context.view_layer.objects.active = MW.nodes(sc())[0]
        bpy.ops.fresing.moving_water_tick("EXEC_DEFAULT")
        push("Off")
        turn()
        assert not MW.objects(sc()) and river() == whole, "something of the water is left"
        left = [i.name for k in ("meshes", "materials", "node_groups") for i in getattr(bpy.data, k)
                if i.name.startswith(MW.NAME) and i.library is None and i.users == 0]
        assert not left, left
        return sound()

    step("all_ticks_off", off)


try:
    main()
except Exception as exc:  # noqa: BLE001
    traceback.print_exc()
    FAILED.append(repr(exc))
print(f"DONE {len(FAILED)} {FAILED}", flush=True)
sys.stdout.flush()
os._exit(0)
