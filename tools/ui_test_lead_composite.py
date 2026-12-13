"""Real-app test, task 0572b: a lead motion whose rows run other lead motions, in the real app.

On the test crane (Boom + Trolley joints): two children ("Boom up" 0 → 30°, "Trolley out" 0 → the trolley's run) and a
composite "Set up" (Boom up over 0–60 %, Trolley out over 40–100 %). The composite's slider dragged 0 → 100 % (the
property the drop-down's slider sets) moves the children's joints as the core says and sets the children's sliders;
Delete of a child that the composite runs takes its bar, one Undo brings both back; a Lead motion step "to stop" builds
(Build & play's operator) and keys the stop's values; save + reopen keeps kind / child / range / stops / Show in the
menu / the step's stop.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lc xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lead_composite.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "leadcomposite",
    "checks": 17,
    "run": "app",
    "about": ('Real app: a lead motion whose rows run other lead motions – its slider dragged 0 → 100 % moves the '
              "children's joints as the core says and sets their sliders, Delete of a child takes its bar and one Undo "
              "brings both back, a step to a named stop builds the stop's values, save + reopen keeps it all "
              '(ui_test_lead_composite.py)'),
}

import importlib
import math
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lead_composite"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lead_composite.log"), "w")
RESULTS = []
S = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def win0():
    return bpy.context.window_manager.windows[0]


def override():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def val(sc, name):
    joints = mod("blender.joints")
    return joints.get_value(joints.find(sc, name))


def lib(sc):
    lm = mod("blender.lead_motions")
    return {m.name: lm.to_core(m) for m in sc.fresing.lead_motions}


@step
def s_splash():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")            # the splash (its own step, CLAUDE.md 8)
    win.event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t_import"] = time.time()
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t_import"] < 120:
        return "again"
    check("the test crane is imported", sc.fresing.model_count > 0)
    tour = mod("blender.tour")
    tour._boom_joint(sc)
    mod("blender.lessons.crane")._trolley(sc)
    lm = mod("blender.lead_motions")
    core = mod("core.lead_motions")
    S["run"] = tour.TROLLEY_RUN
    lm.add(sc, "Boom up", [core.Row("Boom", 0.0, math.radians(30))])
    lm.add(sc, "Trolley out", [core.Row("Trolley", 0.0, S["run"], easing="LINEAR")])
    comp = lm.add(sc, "Set up")
    lm.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lm.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    lm.set_stops(comp, [core.Stop("Boom done", 60.0)])
    comp.in_menu = False
    check("a composite of two children", [r.kind for r in comp.rows] == ["LEAD", "LEAD"]
          and lm.leaf_joints(sc, comp) == ["Boom", "Trolley"], str(lm.leaf_joints(sc, comp)))
    return 0.5


@step
def s_drag():
    sc = bpy.context.scene
    lm = mod("blender.lead_motions")
    core = mod("core.lead_motions")
    s = sc.fresing
    comp = s.lead_motions["Set up"]
    c = lm.to_core(comp)
    L = lib(sc)
    worst_j, worst_p, ms = 0.0, 0.0, []
    for i in range(41):                                     # a drag: the slider's own setter, step by step
        p = 2.5 * i
        t0 = time.perf_counter()
        comp.position = p
        ms.append((time.perf_counter() - t0) * 1000.0)
        want = core.values(c, p, L)
        pos = core.child_positions(c, p, L)
        worst_j = max(worst_j, abs(val(sc, "Boom") - want["Boom"]), abs(val(sc, "Trolley") - want["Trolley"]))
        worst_p = max(worst_p, abs(s.lead_motions["Boom up"].position - pos["Boom up"]),
                      abs(s.lead_motions["Trolley out"].position - pos["Trolley out"]))
    check("dragged 0 → 100 %: the children's joints move as the core says", worst_j < 1e-6, f"{worst_j:.2e}")
    check("… and the children's sliders follow", worst_p < 1e-4, f"{worst_p:.2e}")
    check("the children stand at 100 % at the end", s.lead_motions["Boom up"].position == 100.0
          and s.lead_motions["Trolley out"].position == 100.0)
    check("no 'moved by' on the composite or its children",
          not any(lm.status(sc, m) for m in s.lead_motions), str([lm.status(sc, m) for m in s.lead_motions]))
    ms.sort()
    log(f"composite drag in the real app (the setter, Blender's own redraw excluded): median {ms[len(ms) // 2]:.2f} "
        f"ms, slowest {ms[-1]:.2f} ms")
    s.lead_motions["Boom up"].position = 20.0               # a child moved by hand afterwards
    check("a child moved afterwards: the composite says 'moved by' it", lm.status(sc, comp) == "moved by Boom up",
          lm.status(sc, comp))
    comp.position = 0.0
    with override():
        bpy.ops.ed.undo_push(message="before delete")
    return 0.5


@step
def s_delete():
    sc = bpy.context.scene
    lm = mod("blender.lead_motions")
    s = sc.fresing
    check("Delete would ask", lm.delete_question(sc, "Boom up")
          == "“Boom up” is used in Set up – remove its bars there too?", lm.delete_question(sc, "Boom up"))
    s.lead_index = [m.name for m in s.lead_motions].index("Boom up")
    with override():
        r = bpy.ops.fresing.lead_remove("EXEC_DEFAULT", True)
    comp = s.lead_motions["Set up"]
    check("Delete takes the child and its bar", r == {"FINISHED"} and "Boom up" not in s.lead_motions
          and [x.child for x in comp.rows] == ["Trolley out"], str([x.child for x in comp.rows]))
    return 0.5


@step
def s_undo():
    with override():
        bpy.ops.ed.undo()
    return 0.5


@step
def s_after_undo():
    sc = bpy.context.scene
    s = sc.fresing
    comp = s.lead_motions.get("Set up")
    check("one Undo brings both back", "Boom up" in s.lead_motions and comp is not None
          and [x.child for x in comp.rows] == ["Boom up", "Trolley out"],
          str([x.child for x in comp.rows]) if comp else "no composite")
    lm = mod("blender.lead_motions")
    with override():
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
    a = s.animations[s.animations_index]
    a.fps = "25"
    b = lm.add_step(sc, a, comp, 0.0, 100.0, start=0.0, seconds=2.0, use_from=False)
    b.lead_stop = "Boom done"
    S["anim"] = a.name
    with override():
        r = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    check("Build of a step to a stop", r == {"FINISHED"} and mod("blender.animation").has_keys(sc), str(r))
    return 1.0


@step
def s_keys():
    sc = bpy.context.scene
    s = sc.fresing
    anim = mod("blender.animation")
    lm = mod("blender.lead_motions")
    core = mod("core.lead_motions")
    a = s.animations[S["anim"]]
    b = a.blocks[0]
    f0, f1 = anim.frame_of(a, b.start), anim.frame_of(a, b.start + b.duration)
    comp = s.lead_motions["Set up"]
    c, L = lm.to_core(comp), lib(sc)
    worst = 0.0
    for f in (f0 + (f1 - f0) // 4, (f0 + f1) // 2, f1):
        sc.frame_set(f)
        want = core.step_values(c, 0.0, 60.0, b.easing, (f - f0) / (f1 - f0), L)
        worst = max(worst, abs(val(sc, "Boom") - want["Boom"]), abs(val(sc, "Trolley") - want["Trolley"]))
    check("the step to the stop keys the stop's values", worst < 1e-5, f"{worst:.2e}")
    sc.frame_set(f1)
    check("at its end the boom is up and the trolley a third out",
          abs(val(sc, "Boom") - math.radians(30)) < 1e-5 and abs(val(sc, "Trolley") - S["run"] / 3) < 1e-5,
          f"{math.degrees(val(sc, 'Boom')):.3f}° {val(sc, 'Trolley'):.4f}")
    check("the step's label names the stop", anim.block_label(b) == "Set up: 0 % → Boom done", anim.block_label(b))
    S["path"] = os.path.join(OUT, "composite.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=S["path"])
    return 0.5


@step
def s_reopen():
    bpy.ops.wm.open_mainfile(filepath=S["path"])
    return 2.0


@step
def s_reopened():
    s = bpy.context.scene.fresing
    comp = s.lead_motions.get("Set up")
    rows = [(r.kind, r.child, r.child_from, r.child_to, r.start, r.end) for r in comp.rows] if comp else []
    check("reopened: kind, child and range kept", rows == [("LEAD", "Boom up", 0.0, 100.0, 0.0, 60.0),
                                                          ("LEAD", "Trolley out", 0.0, 100.0, 40.0, 100.0)], str(rows))
    check("reopened: stops and Show in the menu kept", comp is not None
          and [(x.name, x.at) for x in comp.stops] == [("Boom done", 60.0)] and comp.in_menu is False)
    a = s.animations.get(S["anim"])
    check("reopened: the step's stop kept", a is not None and a.blocks[0].lead_stop == "Boom done")
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 1.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
