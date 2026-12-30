"""Task 0850a: REAL undo / redo of the falls at every step, and save / open, in a real Blender 5.2.3 (background), started by
``tests/test_maker_falls.py``.

    blender -b --factory-startup --python tests/falls_undo_child.py -- <repo> <work folder>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import hashlib
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)
sys.path += argv[2:]                             # (the test's own packages: the library parts need manifold3d)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import maker_falls as MF  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import maker_water as MW  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402
from fresing_render.core import water as W  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def state():
    """Everything drawn: each fall object's and river's points, its material's name; the choices."""
    out = {}
    for key, ob in [*MF.objects(sc()).items(), *MW.objects(sc()).items()]:
        co = np.zeros(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", co)
        out[key] = (hashlib.sha1(co.tobytes()).hexdigest()[:10], tuple(m.name for m in ob.data.materials))
    out["choices"] = tuple((c.id, c.kind, c.seed, c.row) for c in MF.choices(sc()))
    return out


def sound(name):
    """No pointer at something that is gone (task 0810)."""
    have = {k: set(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "node_groups")}
    bad = []
    for c in bpy.data.collections:
        bad += [o.name for o in c.objects if o not in have["objects"]]
    for o in bpy.data.objects:
        if o.type == "MESH":
            bad += [o.name] if o.data not in have["meshes"] else [m.name for m in o.data.materials if m is not None and m not in have["materials"]]
        bad += [m.name for m in o.modifiers if m.type == "NODES" and m.node_group is not None and m.node_group not in have["node_groups"]]
    check(f"sound_{name}", not bad, bad)


def main():
    workspaces.use_all(sc())
    t = MT.make(sc(), 80.0, 56.0, 0.5, centre=(0.0, 0.0))
    X, _Y = t.grid(t._all())
    t.base += np.where(X < -6, 4.0, np.where(X < 14, 2.0, 1.0)).astype(np.float32)
    t._changed(t._all())
    MT.update(sc())
    lv = [3.2, 3.1, 1.1, 1.08, 0.08, 0.0]
    MW.add(sc(), W.River(id="river 1", points=((-38.0, 0.0), (-6.0, 0.0), (-6.0, 0.0), (14.0, 0.0), (14.0, 0.0), (38.0, 0.0)),
                         levels=tuple(lv), width=5.0, depth=0.8))
    steps = []

    def step(name, fn):
        fn()
        bpy.ops.ed.undo_push(message=name)
        steps.append((name, state()))

    def island():
        t = MT.current(sc())
        for _ in range(3):
            t.dab("raise", -5.0, 4.5, 2.0, 1.0)
        MT.update(sc())
    step("river", lambda: None)
    step("add", lambda: MF.add(sc(), MF.places(sc())[0].fall, detail="simple"))
    step("add_weir", lambda: MF.add(sc(), MF.places(sc())[1].fall, "weir", detail="simple"))
    step("gate", lambda: MF.change(sc(), "fall 2", gate=0.5))
    step("shuffle", lambda: MF.shuffle(sc(), "fall 1"))
    step("kind", lambda: MF.change(sc(), "fall 1", kind="rapid"))
    step("ground", island)
    for k, z in enumerate((2.5, 1.6, 1.15, 1.1)):                      # the upper level dragged down until nothing drops
        step(f"level{k}", lambda z=z: MW.move(sc(), "river 1", levels=[3.2, z, *lv[2:]]))
    check("gone", not [k for k in MF.objects(sc()) if k[0] == "fall 1"], list(MF.objects(sc())))
    step("back", lambda: MW.move(sc(), "river 1", levels=lv))
    check("came_back", bool([k for k in MF.objects(sc()) if k[0] == "fall 1"]))
    step("remove", lambda: MF.remove(sc(), "fall 1"))
    step("no_river", lambda: MW.remove(sc(), "river 1"))
    check("no_river_no_falls", not MF.objects(sc()))
    check("steps_differ", all(a[1] != b[1] for a, b in zip(steps[:-1], steps[1:]) if a[0] not in ("level2",)), "")

    def same(name, want):
        got = state()
        check(name, got == want, [k for k in set(got) | set(want) if got.get(k) != want.get(k)][:4])
    for i in range(len(steps) - 2, -1, -1):
        bpy.ops.ed.undo()
        same(f"undo_to_{steps[i][0]}", steps[i][1])
        sound(f"undo_{steps[i][0]}")
        MW.refresh(sc(), new=False)                                    # (what a redraw or a save asks after it)
        same(f"still_{steps[i][0]}", steps[i][1])
        bpy.context.view_layer.update()
    for i in range(1, len(steps)):
        bpy.ops.ed.redo()
        same(f"redo_to_{steps[i][0]}", steps[i][1])
        sound(f"redo_{steps[i][0]}")
    for _ in range(len(steps) - 1 - 4):                                # back to the gate: a change there, then undone
        bpy.ops.ed.undo()
    want = state()
    MF.change(sc(), "fall 1", water=1.6)
    bpy.ops.ed.undo_push(message="more water")
    check("changed", state() != want)
    bpy.ops.ed.undo()
    same("undo_after_undo", want)
    sound("undo_after_undo")
    path = os.path.join(WORK, "falls.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    same("after_save", want)
    bpy.ops.wm.read_homefile(use_empty=True)
    MF._MADE.clear()
    bpy.ops.wm.open_mainfile(filepath=path)
    same("open", want)
    sound("open")


try:
    main()
except Exception as e:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    FAILED.append(f"exception {e}")
print(f"DONE {len(FAILED)} {' '.join(FAILED)}", flush=True)
sys.stdout.flush()
os._exit(0)
