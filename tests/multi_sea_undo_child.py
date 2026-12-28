"""Task 0858f, written by the independent tester: REAL undo and redo of a load on two cranes at sea, in a real Blender 5.2.3
(background; Blender as a Python module keeps no undo stack). Started by ``tests/test_lifting_multi_sea_undo.py``.

    blender -b --factory-startup --python tests/multi_sea_undo_child.py -- <repo> <work folder> <folder of manifold3d> quay|ship

Every step is one undo step; the state after it is what the user sees: the winches' modes, where the load is and how far each drawn
leg is off its length at a few frames, read from Blender's matrices. Then Ctrl+Z and redo, one by one, all the way and many at once.
Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import contextlib
import faulthandler
import os
import sys
import traceback

faulthandler.enable()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK, LIBS, KIND = argv[:4]
sys.path.insert(0, REPO)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

sys.path.append(LIBS)
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import animation, joints, lead_motions, lifting, lifting_multi as ML  # noqa: E402
from fresing_render.blender import lifting_multi_gear as MG, lifting_multi_sea as MS, multi_sea_example as X  # noqa: E402
from fresing_render.blender import panel_cache, vessel_motion as VM, winch_sea as WS, workspaces  # noqa: E402

FAILED, STATES = [], []
FRAMES = (1, 30, 70, 110, 150)


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)[:600]}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def lift():
    return next(iter(lifting.plan(sc()).multi_lifts), None)


def update():
    bpy.context.view_layer.update()


def settle():
    """What the app does by itself a moment later."""
    panel_cache.drop()
    update()
    WS._tick()
    update()


def whole() -> list:
    """Every pointer is a datablock of this file."""
    have = {o.as_pointer() for o in bpy.data.objects}
    bad = []

    def see(o, what):
        if o is not None and o.as_pointer() not in have:
            bad.append(what)
    for o in sc().objects:
        see(o.parent, f"{o.name}: its parent")
        for c in o.constraints:
            see(getattr(c, "target", None), f"{o.name}: {c.name}")
        for fc in o.animation_data.drivers if o.animation_data is not None else ():
            for v in fc.driver.variables:
                for t in v.targets:
                    if t.id is None:
                        bad.append(f"{o.name}: a driver without its source")
    for c in lifting.plan(sc()).cranes:
        see(c.root, f"{c.name}: root")
    return bad


def seen() -> dict:
    s = sc().fresing
    out = {"joints": tuple((j.name, round(joints.get_value(j), 4)) for j in s.joints if not j.follows),
           "modes": tuple((c.name, c.sea_mode, round(c.winch.speed, 3)) for c in lifting.plan(sc()).cranes),
           "built": bool(s.anim_baked), "lifts": tuple(i.name for i in lifting.plan(sc()).multi_lifts),
           "sea": VM.effective(sc()), "asks": bool(sc().get(animation.STALE))}
    it = lift()
    ld = next((x for x in lifting.plan(sc()).loads if x.name == "Beam"), None)
    legs = [o for o in MG.objects(it) if o.get(MG.KEY) == "leg"] if it is not None else []
    out["curves"] = tuple(len(MS._curves(e)) for e in MS._empties(sc(), it)) if it is not None else ()
    where, off = [], []
    now = sc().frame_current
    for f in FRAMES:
        sc().frame_set(f)
        where += list(np.array(ld.box.matrix_world)[:3].ravel()) if ld is not None and ld.box is not None else []
        for o in legs:
            c = o.constraints[0]
            off.append((o.matrix_world.translation - c.target.matrix_world.translation).length - c.rest_length)
    sc().frame_set(now)
    out["where"], out["legs"] = tuple(where), tuple(off)
    if it is not None:
        MS.line(sc(), it)                              # what the panel asks at a redraw
        ML.problems(sc(), it)
    return out


def same(a, b) -> list:
    out = []
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if k in ("where", "legs"):
            if len(x) != len(y) or len(x) and float(np.abs(np.array(x) - np.array(y)).max()) > 0.004:
                out.append((k, len(x), len(y), float(np.abs(np.array(x) - np.array(y)).max()) if len(x) == len(y) else None))
        elif x != y:
            out.append((k, x, y))
    return out


def back(redo=False):
    (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()
    w = whole()
    settle()
    return w + whole()


@contextlib.contextmanager
def late():
    """The curves follow after the undo step was pushed, as with a screen."""
    WS._STATE["busy"] = True
    try:
        yield
        update()
    finally:
        WS._STATE["busy"] = False


def step(name, fn, push=True, wait=False, changes=True):
    with late() if wait else contextlib.nullcontext():
        got = fn()
        if isinstance(got, set):
            check(f"{name}_done", got == {"FINISHED"}, got)
        update()
        if push:
            bpy.ops.ed.undo_push(message=name)
    settle()
    now = seen()
    before = STATES[-1][1] if STATES else None
    STATES.append((name, now))
    if before is None:
        return
    if changes:
        check(f"{name}_changes", bool(same(before, now)), "nothing changed")
    w = back()
    check(f"{name}_undone", not w and not same(before, seen()), w[:3] or same(before, seen())[:2])
    w = back(redo=True)
    check(f"{name}_redone", not w and not same(now, seen()), w[:3] or same(now, seen())[:2])


def mode(m, i=0):
    lifting.plan(sc()).crane_index = i
    return bpy.ops.fresing.lifting_sea_mode("EXEC_DEFAULT", True, mode=m)


def slide(p):
    lead_motions.apply(sc(), ML.master_of(sc(), lift()), p)


def sea(on):
    VM.settings(sc()).enabled = on
    VM.changed(sc())


def bake():
    animation.bake(sc(), sc().fresing.animations[0])


def main():
    bpy.context.preferences.edit.undo_steps = 256
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(sc())
    sc().fresing.out_folder = WORK
    it = X.set_up(sc(), KIND == "quay", "OFF")
    for c in lifting.plan(sc()).cranes:
        c.winch.unit_stroke, c.winch.unit_period, c.winch.modes = 2.0, 20.0, {"passive", "active", "tension"}
    X.film(sc(), it, "Film", 6.0)
    sc().frame_end = 176
    sc().frame_set(1)
    settle()
    bpy.ops.ed.undo_push(message="Ready")
    step("ready", lambda: None, push=False)
    step("slid", lambda: slide(40.0), wait=True)
    step("active", lambda: mode("ACTIVE"), push=False)
    both = [c.sea_mode for c in lifting.plan(sc()).cranes]
    check("the_mate_goes_along", both == (["ACTIVE", "OFF"] if KIND == "quay" else ["ACTIVE", "ACTIVE"]), both)
    step("slid_on", lambda: slide(60.0), wait=True)
    step("passive", lambda: mode("PASSIVE"), push=False)
    step("active_again", lambda: mode("ACTIVE"), push=False)
    step("slower", lambda: setattr(lifting.plan(sc()).cranes[0].winch, "speed", 0.5), changes=True)
    step("sea_off", lambda: sea(False))
    step("sea_on", lambda: sea(True))
    step("build", bake)
    step("off_on_the_built_film", lambda: mode("OFF"), push=False)
    step("build_again", bake)
    step("propose_on_the_built_film", lambda: bpy.ops.fresing.multi_propose("EXEC_DEFAULT", True, lift=lift().name), push=False)
    step("active_after", lambda: mode("ACTIVE"), push=False)
    step("build_3", bake)
    step("stop", lambda: animation.clear_keys(sc()))
    step("slid_back", lambda: slide(20.0), wait=True)
    step("build_4", bake)
    step("lift_removed", lambda: bpy.ops.fresing.multi_remove("EXEC_DEFAULT", True, lift=lift().name), push=False)
    check("no_curves_left", not [o.name for o in bpy.data.objects if o.animation_data is not None and
                                 any(f.data_path == "delta_rotation_quaternion" for f in o.animation_data.drivers)])
    lifting.plan(sc()).crane_index = 0
    step("crane_removed", lambda: bpy.ops.fresing.lifting_remove("EXEC_DEFAULT", True), push=False)

    bad = []
    for name, was in reversed(STATES[:-1]):
        w = back()
        d = same(was, seen())
        if w or d:
            bad.append((name, w[:2], d[:2]))
    check("all_the_way_back", not bad, bad[:3])
    bad = []
    for name, was in STATES[1:]:
        w = back(redo=True)
        d = same(was, seen())
        if w or d:
            bad.append((name, w[:2], d[:2]))
    check("all_the_way_forth", not bad, bad[:3])
    for _ in range(9):
        bpy.ops.ed.undo()
    w = whole()
    settle()
    was = STATES[-10]
    check("many_at_once", not w and not same(was[1], seen()), (was[0], w[:2], same(was[1], seen())[:2]))
    now = seen()
    path = os.path.join(WORK, "undo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    check("saved", not whole() and not same(now, seen()), same(now, seen())[:2])


try:
    main()
except Exception:
    traceback.print_exc()
    FAILED.append("error")
print(f"DONE {len(FAILED)}", flush=True)
