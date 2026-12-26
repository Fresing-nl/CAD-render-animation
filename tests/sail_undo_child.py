"""Task 0839b: REAL undo with vessels that sail, in a real Blender 5.2.3 (background; Blender as a Python module keeps no
undo stack). Started by ``tests/test_vessel_sail_undo.py``.

    blender -b --factory-startup --python tests/sail_undo_child.py -- <repo> <work folder>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import os
import sys
import traceback

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import animation, build, panel_cache, vessel_motion as VM, vessel_sail as VS  # noqa: E402
from fresing_render.blender import workspaces  # noqa: E402

BARGE = os.path.join(REPO, "tests", "data", "test_thrusters.step")
FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def push(msg):
    bpy.ops.ed.undo_push(message=msg)


def back(redo=False):
    (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()
    panel_cache.drop()
    whole()
    VM.sync(sc())                    # (what the live handler does a moment later)
    bpy.context.view_layer.update()
    whole()


def whole():
    """Every pointer of the rigs is a datablock of this file (a freed one stops Blender a moment later)."""
    have = {o.as_pointer() for o in bpy.data.objects}
    acts = {a.as_pointer() for a in bpy.data.actions}
    bad = []
    for col in bpy.data.collections:
        bad += [f"{col.name}: an object" for o in col.objects if o.as_pointer() not in have]
    for o in sc().objects:
        for c in o.constraints:
            t = getattr(c, "target", None)
            if t is not None and t.as_pointer() not in have:
                bad.append(f"{o.name}: {c.name}")
        ad = o.animation_data
        if ad is not None and ad.action is not None and ad.action.as_pointer() not in acts:
            bad.append(f"{o.name}: its keys")
    check("whole", not bad, bad[:4])


def roots():
    panel_cache.drop()
    return sorted(build.model_roots(sc()), key=lambda r: r.name)


def place(f):
    sc().frame_set(f)
    bpy.context.view_layer.update()
    return [tuple(round(c, 4) for c in r.matrix_world.translation) for r in roots()]


def main():
    workspaces.use_all(sc())
    s = sc().fresing
    s.out_folder = WORK
    s.water_level = 4.0
    for y in (0.0, 60.0):
        assert bpy.ops.fresing.import_step(filepath=BARGE, quality="draft") == {"FINISHED"}
        r = next(r for r in roots() if abs(r.matrix_basis.translation.y) < 1e-6 and (y == 0.0 or r.name.endswith("001")))
        r.matrix_basis = Matrix.Translation((0, y, 0)) @ r.matrix_basis
    s.background = "SEA"
    bpy.context.view_layer.update()
    a = s.animations.add()
    a.name, a.fps, a.tail = "Film", "25", 0.0
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.vw_mode = "VESSEL", 0.0, 6.0, "STILL"
    push("Ready")
    rest = place(1)

    # the buttons, one undo step each
    for i, r in enumerate(roots()):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = r
        r.select_set(True)
        got = bpy.ops.fresing.ship_add("EXEC_DEFAULT", True)
        check(f"added_{i}", got == {"FINISHED"} and len(VS.ships(sc())) == i + 1, got)
    ids = [x.uid for x in VS.ships(sc())]
    for sh in VS.ships(sc()):
        x, y = VS.start_of(sc(), sh)
        VS.set_line(sh, [(x, y), (x + 200.0, y + 20.0)])
        sh.begins = "SAILING"
    push("Lines")
    animation.bake(sc(), sc().fresing.animations[0])
    push("Build")
    sails = place(140)
    check("they_sail", all(abs(p[0] - q[0]) > 15.0 for p, q in zip(sails, rest)), (sails, rest))

    back()                                                    # Build taken back
    check("undo_build", not any(VS.is_keyed(x) for x in VS.ships(sc())), "still keyed")
    near = place(140)
    check("undo_build_place", all(abs(p[0] - q[0]) < 2.0 for p, q in zip(near, rest)), (near, rest))
    back(redo=True)
    check("redo_build", all(VS.is_keyed(x) for x in VS.ships(sc())) and place(140) == sails, (place(140), sails))

    # a choice changed after Build, then all the way back and forth
    sc().fresing.vessel.strength = 20.0
    VM.sync(sc())
    push("Strength")
    weak = place(140)
    back()
    check("undo_strength", place(140) == sails, place(140))
    back(redo=True)
    check("redo_strength", place(140) == weak, place(140))
    sc().fresing.vessel.ships_index = 0
    got = bpy.ops.fresing.ship_remove("EXEC_DEFAULT", True)
    check("removed", got == {"FINISHED"} and [x.uid for x in VS.ships(sc())] == ids[1:], got)
    back()
    check("undo_remove", [x.uid for x in VS.ships(sc())] == ids and place(140) == weak, place(140))
    for _ in range(5):
        back()
    check("undo_all", len(VS.ships(sc())) == 0 and VM.rig("vessel") is None, len(VS.ships(sc())))
    check("undo_all_place", place(140) == rest, (place(140), rest))
    for _ in range(5):
        back(redo=True)
    check("redo_all", [x.uid for x in VS.ships(sc())] == ids and place(140) == weak, (place(140), weak))
    path = os.path.join(WORK, "undo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    check("saved", place(140) == weak, place(140))


try:
    main()
except Exception:
    traceback.print_exc()
    FAILED.append("error")
print(f"DONE {len(FAILED)}", flush=True)
