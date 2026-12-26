"""Task 0858d, written by the independent tester: REAL undo and redo with a crane's winch at sea, in a real Blender 5.2.3
(background; Blender as a Python module keeps no undo stack). Started by ``tests/test_lifting_sea_undo.py``.

    blender -b --factory-startup --python tests/sea_winch_undo_child.py -- <repo> <work folder> <folder of manifold3d>

Every step is one undo step. After it the state is written down as the user sees it: the mode, what the hook holds against, the
crane's values, where the hook is over the film (read from Blender's matrices). Then Ctrl+Z and redo one by one and all the way,
and each time the state is the one that was there, and no pointer leads to a datablock that is gone. In the app the winch's curve
is written a moment AFTER the undo step of a pose (a timer): ``late`` does it so here.

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import contextlib
import faulthandler
import math
import os
import sys
import traceback

faulthandler.enable()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK, LIBS = argv[0], argv[1], argv[2]
sys.path.insert(0, REPO)
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

sys.path.append(LIBS)          # manifold3d: the installed app brings it as a wheel, a bare Blender has none
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import animation, build, deck_example as DE, joints, lifting, lifting_sea as LS  # noqa: E402
from fresing_render.blender import panel_cache, vessel_motion as VM, vessel_sail as VS, workspaces  # noqa: E402

BARGE = os.path.join(REPO, "tests", "data", "test_thrusters.step")
NAME = "TEST PEDESTAL CRANE"
FAILED, STATES = [], []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)[:500]}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def crane():
    return lifting.crane_named(sc(), NAME)


def update():
    bpy.context.view_layer.update()


def settle():
    """What the app does by itself a moment later."""
    panel_cache.drop()
    update()
    LS._tick()
    update()


def whole() -> list:
    """Every pointer is a datablock of this file (a freed one stops Blender a moment later)."""
    have = {o.as_pointer() for o in bpy.data.objects}
    scenes = {s.as_pointer() for s in bpy.data.scenes}
    bad = []

    def see(o, what):
        if o is not None and o.as_pointer() not in (scenes if isinstance(o, bpy.types.Scene) else have):
            bad.append(what)
    for col in bpy.data.collections:
        for o in col.objects:
            see(o, f"{col.name}: an object")
    for o in sc().objects:
        see(o.parent, f"{o.name}: its parent")
        for c in o.constraints:
            see(getattr(c, "target", None), f"{o.name}: {c.name}")
        for fc in o.animation_data.drivers if o.animation_data is not None else ():
            for v in fc.driver.variables:
                for t in v.targets:
                    if t.id is None:
                        bad.append(f"{o.name}: a driver without its source")
                    see(t.id, f"{o.name}: a driver")
    for c in lifting.plan(sc()).cranes:
        see(c.root, f"{c.name}: root")
        for r in c.rope_objects:
            see(r.obj, f"{c.name}: rope")
    for j in sc().fresing.joints:
        see(j.frame, f"{j.name}: frame")
        see(j.motion, f"{j.name}: motion")
    return bad


def seen() -> dict:
    """The state in plain numbers. The curves are not compared but what they do."""
    s = sc().fresing
    out = {"joints": tuple((j.name, round(joints.get_value(j), 4)) for j in s.joints if not j.follows),
           "ships": tuple(x.name for x in VS.ships(sc())), "built": bool(s.anim_baked), "asks": bool(sc().get(animation.STALE)),
           "curves": tuple(sorted(o.name for o in sc().objects if LS._curve(o) is not None))}
    c = crane()
    if c is not None:
        j = LS.hoist(sc(), c)
        out["crane"] = c.sea_mode, c.sea_on_name, round(c.winch.speed, 3)
        hook, drum = [], []
        d = joints.find(sc(), lifting.prefix(c) + "Winch drum")
        for f in (1, 11, 27, 40, 58):
            sc().frame_set(f)
            hook.append(tuple(round(v, 2) for v in j.motion.matrix_world.translation))
            drum.append(round(d.motion.rotation_euler.z, 1) if d is not None and d.motion is not None else None)
        out["hook"], out["drum"] = tuple(hook), tuple(drum)
        sc().frame_set(1)
        try:
            LS.line(sc(), c)                                # (what the panel asks at a redraw)
            LS.against(sc(), c)
        except Exception as exc:  # noqa: BLE001
            out["line"] = repr(exc)
    return out


def same(a, b) -> list:
    """The keys that differ (the hook within 2 cm: the last digit of a rounded place may turn over)."""
    out = []
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if k in ("hook", "drum") and x is not None and y is not None:
            flat = [(p, q) for i, l in zip(x, y) for p, q in (zip(i, l) if k == "hook" else ((i, l),))]
            if any((p is None) != (q is None) or p is not None and abs(p - q) > (0.02 if k == "hook" else 0.15) for p, q in flat):
                out.append((k, x, y))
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
    """The winch's curve follows after the undo step was pushed, as with a screen."""
    LS._STATE["busy"] = True
    try:
        yield
        update()
    finally:
        LS._STATE["busy"] = False


def step(name, fn, push=True, wait=False, changes=True):
    """One thing the user does."""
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


def pose(**values):
    DE.set_to(sc(), crane(), **values)


def against(word):
    """The entry of the menu Holds still against whose word begins so, picked as the menu does."""
    from fresing_render.blender import ops_lifting_sea as OPS
    items = OPS._decks(None, bpy.context)
    key = next(k for k, w, _t in items if w.startswith(word))
    return bpy.ops.fresing.lifting_sea_against("EXEC_DEFAULT", True, deck=key)


def mode(m):
    return bpy.ops.fresing.lifting_sea_mode("EXEC_DEFAULT", True, mode=m)


def main():
    bpy.context.preferences.edit.undo_steps = 256
    workspaces.use_all(sc())
    s = sc().fresing
    s.out_folder = WORK
    roots = []
    for y in (0.0, 24.0):
        had = {r.name for r in build.model_roots(sc())}
        assert bpy.ops.fresing.import_step(filepath=BARGE, quality="draft") == {"FINISHED"}
        r = next(r for r in build.model_roots(sc()) if r.name not in had)
        r.matrix_basis = Matrix.Translation((0, y, 0)) @ r.matrix_basis
        roots.append(r.name)
    s.water_level = 4.0
    s.background = "SEA"
    s.sea.type = "CUSTOM"
    update()
    for r, name in zip(roots, ("Anna", "Berta")):
        VS.add(sc(), [bpy.data.objects[r]], name)
    memo = {}
    deck = max((o for o in build.iter_parts(sc()) if build.model_root_of(o, memo).name == roots[0]), key=lambda o: o.dimensions.x)
    lifting.place(bpy.context, DE.item("pedestal"), (0.0, 0.0, 5.0), math.radians(90.0), on=deck)
    pose(Slew=0.0, Main_boom=40.0, Knuckle=-45.0, Extension=1000.0, Hoist=8000.0)
    w = crane().winch
    w.speed, w.accel, w.delay, w.modes = 6.0, 5.0, 0.05, {"passive", "active", "tension"}
    a = s.animations.add()
    a.name, a.fps, a.tail = "Film", "25", 0.0
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.vw_mode = "VESSEL", 0.0, 2.6, "STILL"
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.to_dist = "JOINT", 0.4, 1.2, 6.0
    b.joint = LS.hoist(sc(), crane()).name
    sc().camera = None
    sc().render.fps = 25
    sc().frame_end = 70
    sc().frame_set(1)
    update()
    bpy.ops.ed.undo_push(message="Ready")

    step("ready", lambda: None, push=False)
    step("active", lambda: mode("ACTIVE"), push=False)
    step("passive", lambda: mode("PASSIVE"), push=False)
    step("active_again", lambda: mode("ACTIVE"), push=False)
    step("against_berta", lambda: against("Berta"), push=False)
    step("tension", lambda: mode("TENSION"), push=False, changes=True)
    step("posed", lambda: pose(Slew=60.0, Hoist=5000.0), wait=True)
    step("posed_twice", lambda: pose(Main_boom=30.0), wait=True)
    step("slower_winch", lambda: setattr(crane().winch, "speed", 0.4))
    step("build", lambda: animation.bake(sc(), sc().fresing.animations[0]) and None)
    step("mode_on_the_built_film", lambda: mode("ACTIVE"), push=False)
    step("seabed_on_the_built_film", lambda: against("The seabed"), push=False)
    step("build_again", lambda: animation.bake(sc(), sc().fresing.animations[0]) and None)
    step("off_on_the_built_film", lambda: mode("OFF"), push=False)
    step("build_off", lambda: animation.bake(sc(), sc().fresing.animations[0]) and None)
    step("stop", lambda: animation.clear_keys(sc()))
    step("on_again", lambda: mode("TENSION") if crane().sea_on else mode("ACTIVE"), push=False)
    step("against_berta_again", lambda: against("Berta"), push=False)
    berta = [x.uid for x in VS.ships(sc())][1]
    step("berta_gone", lambda: VS.remove(sc(), berta))
    lifting.plan(sc()).crane_index = 0
    step("crane_removed", lambda: bpy.ops.fresing.lifting_remove("EXEC_DEFAULT", True), push=False)
    check("nothing_left", not STATES[-1][1]["curves"] or not any("Hoist" in n for n in STATES[-1][1]["curves"]), STATES[-1][1]["curves"])

    bad = []
    for name, was in reversed(STATES[:-1]):                                  # all the way back …
        w = back()
        d = same(was, seen())
        if w or d:
            bad.append((name, w[:2], d[:2]))
    check("all_the_way_back", not bad, bad[:3])
    bad = []
    for name, was in STATES[1:]:                                             # … and forth
        w = back(redo=True)
        d = same(was, seen())
        if w or d:
            bad.append((name, w[:2], d[:2]))
    check("all_the_way_forth", not bad, bad[:3])

    # ten steps back in one go without the app's own timer in between, then the timer once
    for _ in range(12):
        bpy.ops.ed.undo()
    w = whole()
    settle()
    was = STATES[-13]
    check("many_at_once", not w and not same(was[1], seen()), (was[0], w[:2], same(was[1], seen())[:2]))
    path = os.path.join(WORK, "undo.blend")
    now = seen()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    check("saved", not whole() and not same(now, seen()), same(now, seen())[:2])


try:
    main()
except Exception:
    traceback.print_exc()
    FAILED.append("error")
print(f"DONE {len(FAILED)}", flush=True)
