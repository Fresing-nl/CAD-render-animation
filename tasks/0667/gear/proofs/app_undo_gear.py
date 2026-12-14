"""Review 0667 (gear) – real app: Ctrl+Z (ed.undo) right after each project-changing operator of the Lifting gear
window (0546) and of own lifting gear (0606 / 0607), called as a button calls it (its own undo step), then the project
touched again (the 0565 crash class: a pointer kept across an undo). Each undo must put back exactly the state before,
one step each, no crash; a redo brings the operator's result again.

  ~/venv/bin/python tools/web_install_app.py --user <user>          (once)
  flock <lock> env BLENDER_USER_RESOURCES=<user> UITEST_OUT=<out> xvfb-run -a -s "-screen 0 1920x1200x24" \\
      ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1920 1200 --app-template fresing_render \\
      --enable-event-simulate --python tasks/0667/gear/proofs/app_undo_gear.py
"""

import importlib
import os
import sys
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.environ.get("UITEST_OUT", "/tmp/undo_gear")
os.makedirs(OUT, exist_ok=True)
RES = []
STEPS = []
S = {}


def log(*a):
    print("[UNDO]", *a, flush=True)


def check(name, ok, detail=""):
    RES.append((name, bool(ok)))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))


def mod(n):
    return importlib.import_module(pkg() + "." + n)


def win0():
    return bpy.context.window_manager.windows[0]


def ov():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    r = next(r for r in a.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=r)


def op(idname, **kw):
    cat, name = idname.split(".")
    with ov():
        return getattr(getattr(bpy.ops, cat), name)("EXEC_DEFAULT", True, **kw)


def undo():
    with ov():
        bpy.ops.ed.undo()


def redo():
    with ov():
        bpy.ops.ed.redo()


def step(f):
    STEPS.append(f)
    return f


def the_load():
    return mod("blender.gear_window").the_load(bpy.context.scene)


def state():
    """What the gear lane keeps in the project, as plain values (and every pointer read once – the 0565 class)."""
    GW = mod("blender.gear_window")
    GN = mod("blender.gear_nodes")
    ld = the_load()
    if ld is None:
        return None
    objs = [r.obj.name for r in ld.rig_objects if r.obj is not None]
    for o in bpy.context.scene.objects:                  # touch every object and its data after the undo
        _ = (o.name, o.data.name if o.data is not None else "", len(o.material_slots))
    return {"set": len(GN.graph(ld).nodes), "points": sorted(p.node for p in ld.points if p.node),
            "drawn": len(objs), "put": bool(ld.get(GW.PUT)), "state": ld.rig_state,
            "own": [g.name for g in bpy.context.scene.fresing.lifting.own_gear]}


def around(name, call, want_change=True):
    """call → s1; undo → must equal s0; redo → must equal s1; undo again for the next step's start? no: stay at s1."""
    s0 = state()
    got = call()
    s1 = state()
    check(f"{name}: did something", (s1 != s0) == want_change, f"{got} {s0} -> {s1}")
    undo()
    su = state()
    check(f"{name}: one Ctrl+Z puts the state before back", su == s0, f"{su} vs {s0}")
    redo()
    sr = state()
    check(f"{name}: Ctrl+Shift+Z brings it again", sr == s1, f"{sr} vs {s1}")
    undo()
    undo_twice = state()
    redo()
    check(f"{name}: undo / redo once more, project still readable", state() == s1, f"{undo_twice}")


@step
def s_import():
    BL = mod("blender.lifting")
    op("fresing.import_step", filepath=os.path.join(REPO, "fresing_render", "data", "test_loads.step"), quality="draft")
    return 1.0


@step
def s_wait_import():
    build = mod("blender.build")
    S["waits"] = S.get("waits", 0) + 1
    if not build.model_roots(bpy.context.scene) and S["waits"] < 120:
        STEPS.insert(0, s_wait_import)
    return 1.0


@step
def s_load():
    BL = mod("blender.lifting")
    build = mod("blender.build")
    logic = mod("blender.logic")
    sc = bpy.context.scene
    part = next(o for o in logic.descendants(build.model_roots(sc)[0]) if o.get(build.PROP_NAME) == "PUMP SKID.ASM")
    ld = BL.new_load(sc, [part], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    mod("blender.gear_window").set_load(ld)
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    return 0.3


@step
def s_card():
    around("Start from a card (4 legs)", lambda: op("fresing.gear_card", card="4 legs"))
    return 0.3


@step
def s_points():
    GW = mod("blender.gear_window")
    build = mod("blender.build")
    pads = sorted((o for o in bpy.context.scene.objects if o.get(build.PROP_NAME) == "PADEYE"), key=lambda o: o.name)
    for ob in pads[:4]:
        o, d, _dia = GW.hole_rays(ob)[0]
        with ov():
            n, why = GW.pick_ray(bpy.context, o, d)
        check(f"point picked on {ob.name}", n > 0, why)
    s = state()
    undo()
    check("a picked point: one Ctrl+Z takes one back", len(state()["points"]) == 3, state())
    redo()
    check("Ctrl+Shift+Z: the point again", state() == s, state())
    return 0.3


@step
def s_put_on():
    around("Put on the load", lambda: op("fresing.gear_put_on"))
    return 0.3


@step
def s_take_off():
    around("Take off", lambda: op("fresing.gear_take_off"))
    return 0.3


@step
def s_remove_point():
    GP = mod("core.gear_points")
    GN = mod("blender.gear_nodes")
    nid = GP.numbered(GN.graph(the_load()))[0]
    around("Remove a lifting point", lambda: op("fresing.gear_point_remove", node=nid))
    return 0.3


@step
def s_own_gear():
    RG = mod("blender.lifting_rig")
    data = os.path.join(os.path.dirname(importlib.import_module(pkg()).__file__), "data")
    ld, c, h = RG.own_gear_example(bpy.context.scene, data)
    with ov():
        bpy.ops.ed.undo_push(message="Own gear example")
    S["own"] = [g.name for g in bpy.context.scene.fresing.lifting.own_gear]
    log("own gear", S["own"], "hung", getattr(h, "ok", h))
    return 0.5


@step
def s_own_remove():
    name = S["own"][0]
    # the load that hangs on it keeps its ref: after Remove + Ctrl+Z the copy must be back and the load still readable
    around("Remove own gear from the project", lambda: op("fresing.own_gear_remove", name=name))
    return 0.3


@step
def s_end():
    ok = all(r[1] for r in RES)
    log(f"RESULT {sum(r[1] for r in RES)}/{len(RES)} {'ALL OK' if ok else 'FAILURES'}")
    with open(os.path.join(OUT, "result.txt"), "w") as fh:
        for n, r in RES:
            fh.write(("PASS " if r else "FAIL ") + n + "\n")
    bpy.ops.wm.quit_blender()
    return None


def _run():
    if not STEPS:
        return None
    f = STEPS.pop(0)
    try:
        nxt = f()
    except Exception:  # noqa: BLE001
        check(f"{f.__name__} ran", False, traceback.format_exc()[-600:])
        nxt = 0.3
        if f is not s_end and STEPS and STEPS[-1] is s_end and f.__name__ in ("s_import", "s_load"):
            STEPS[:] = [s_end]
    return nxt if nxt is not None else None


bpy.app.timers.register(_run, first_interval=3.0)
