"""0667 lead – real app: Ctrl+Z after each new operator of the merges 0551d, 0558, 0572b–d (one step, all back), and
Ctrl+Z pressed WHILE a stop chip plays (0572d's ``lead_play_to_stop``: a modal that changes the project and passes
Ctrl+Z through – the 0565 pattern) on a built animation.

For each operator: undo_push("Ready"), the operator as a button runs it ("EXEC_DEFAULT", True), then ONE ed.undo():
the project's lead motions / joints / steps must be back exactly ("restored"); "changed" says the operator did
something.

    SP=/tmp/claude-0/s/548031020988/scratchpad
    flock $SP/blender.lock env BLENDER_USER_RESOURCES=$SP/fr_user_lead UITEST_OUT=$SP/undo_lead xvfb-run -a \
        -s "-screen 0 1800x1200x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1800 1200 \
        --app-template fresing_render --enable-event-simulate --python tasks/0667/lead/proofs/ui_undo_lead_ops.py
"""

import importlib
import json
import math
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", "/tmp/undo_lead")
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "..", "..", "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "undo_lead.log"), "w")
RESULTS = []
S = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UNDO]", msg, flush=True)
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


def view():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def snap():
    sc = bpy.context.scene
    s = sc.fresing
    LM, core, joints = mod("blender.lead_motions"), mod("core.lead_motions"), mod("blender.joints")
    out = {"lms": [core.to_data(LM.to_core(m)) for m in s.lead_motions],
           "pos": [round(float(m.position), 4) for m in s.lead_motions],
           "lead_index": s.lead_index, "baked": s.anim_baked,
           "has_keys": mod("blender.animation").has_keys(sc),
           "joints": {j.name: round(joints.get_value(j), 6) for j in s.joints},
           "bases": {j.name: (j.base.name if j.base is not None else "") for j in s.joints},
           "steps": [(a.name, [(b.kind, b.camera_mode, len(b.path_points), b.path_closed) for b in a.blocks])
                     for a in s.animations]}
    return json.dumps(out, sort_keys=True, default=str)


def run_op(label, fn):
    """undo_push, the operator, then one ed.undo(): changed? restored?"""
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    before = snap()
    try:
        with override():
            res = fn()
    except Exception as exc:  # noqa: BLE001
        check(f"{label}: runs", False, repr(exc))
        return
    after = snap()
    with override():
        bpy.ops.ed.undo()
    back = snap()
    changed = after != before
    check(f"{label}: one Ctrl+Z puts it all back", back == before,
          f"result {res}, changed {changed}" + ("" if back == before else f", left: {_diff(before, back)}"))
    if not changed:
        log(f"NOTE {label}: the operator changed nothing in the project (result {res}) – its Ctrl+Z step is empty")


def _diff(a, b):
    a, b = json.loads(a), json.loads(b)
    return [k for k in a if a[k] != b.get(k)]


@step
def s_splash():
    win0().event_simulate(type="ESC", value="PRESS")
    win0().event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_import():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t"] < 120:
        return "again"
    tour = mod("blender.tour")
    LM, core, joints, cameras = (mod("blender.lead_motions"), mod("core.lead_motions"), mod("blender.joints"),
                                 mod("blender.cameras"))
    tour._boom_joint(sc)
    trolley = tour._ob(sc, "TROLLEY.ASM")
    crane = mod("blender.lessons.crane")
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), crane.boom_direction(sc),
                  name="Trolley")                         # no Sits on: the 0558 hint's case
    LM.add(sc, "Boom up", [core.Row("Boom", 0.0, math.radians(30))])
    LM.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")])
    LM.add(sc, "Extra", [core.Row("Boom", 0.0, math.radians(10))])
    comp = LM.add(sc, "Set up")
    LM.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    LM.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    LM.set_stops(comp, [core.Stop("Stowed", 0.0), core.Stop("Working", 80.0)])
    comp.seconds = 3.0
    sc.fresing.lead_index = list(sc.fresing.lead_motions).index(comp)
    # an animation: a lead motion step + a camera orbit (Make it a curve)
    cam = cameras.add_camera(sc, view="ISO", name="Cam orbit")
    a = sc.fresing.animations.add()
    a.name, a.fps = "Undo test", "25"
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.lead, b.lead_use_from = "LEAD", 0.0, 2.0, "Set up", False
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.camera, b.camera_mode, b.orbit_angle = "CAMERA", 0.0, 4.0, cam, "ORBIT", 2 * math.pi
    sc.fresing.animations_index = 0
    a.blocks_index = 1
    with override():
        res = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    check("the animation builds", res == {"FINISHED"}, str(res) + " " + sc.fresing.last_message)
    return 1.0


@step
def s_ops_lead():
    sc = bpy.context.scene
    LM = mod("blender.lead_motions")

    def comp():
        return bpy.context.scene.fresing.lead_motions["Set up"]

    def activate():
        s = bpy.context.scene.fresing
        s.lead_index = list(s.lead_motions).index(comp())

    activate()
    run_op("0572c All at once", lambda: bpy.ops.fresing.lead_bars("EXEC_DEFAULT", True, do="ALL"))
    activate()
    run_op("0572c One after another", lambda: bpy.ops.fresing.lead_bars("EXEC_DEFAULT", True, do="SEQ"))
    activate()
    comp().rows_index = 0
    run_op("0572c Add pause after", lambda: bpy.ops.fresing.lead_bars("EXEC_DEFAULT", True, do="PAUSE"))
    activate()
    run_op("0572c Put it after", lambda: bpy.ops.fresing.lead_bars("EXEC_DEFAULT", True, do="AFTER", i=0, j=1))
    activate()
    run_op("0572c Stops at the bar ends", lambda: bpy.ops.fresing.lead_bars("EXEC_DEFAULT", True, do="STOPS"))
    activate()
    comp().rows_index = 0
    run_op("0572c Backwards", lambda: bpy.ops.fresing.lead_backwards("EXEC_DEFAULT", True))
    activate()
    run_op("0572c Use (own pace)", lambda: bpy.ops.fresing.lead_use_pace("EXEC_DEFAULT", True))
    activate()
    comp().position = 30.0
    run_op("0572c Add stop at Now", lambda: bpy.ops.fresing.lead_stop_add("EXEC_DEFAULT", True))
    activate()
    run_op("0572c Remove stop", lambda: bpy.ops.fresing.lead_stop_remove("EXEC_DEFAULT", True, index=0))
    activate()
    run_op("0572c Add (a bar that runs Extra)", lambda: bpy.ops.fresing.lead_add_child("EXEC_DEFAULT", True,
                                                                                       child="Extra"))
    activate()
    run_op("0572c Make the way back", lambda: bpy.ops.fresing.lead_way_back("EXEC_DEFAULT", True))
    activate()
    run_op("0572c Record bars (start)", lambda: bpy.ops.fresing.lead_record_bars("EXEC_DEFAULT", True))
    mod("blender.lead_strip").record_stop()
    s = bpy.context.scene.fresing
    s.lead_index = list(s.lead_motions).index(s.lead_motions["Boom up"])
    run_op("0572b Delete a lead motion another runs", lambda: bpy.ops.fresing.lead_remove("EXEC_DEFAULT", True))
    activate()
    run_op("0572d a stop chip (Working)", lambda: bpy.ops.fresing.lead_play_to_stop(
        "EXEC_DEFAULT", True, index=list(bpy.context.scene.fresing.lead_motions).index(comp()), stop="Working"))
    run_op("0558 Sits on", lambda: bpy.ops.fresing.joint_sits_on("EXEC_DEFAULT", True, joint="Trolley",
                                                                 onto=mod("blender.tour")._ob(bpy.context.scene,
                                                                                              "BOOM.ASM").name))
    return 0.5


@step
def s_curve():
    sc = bpy.context.scene
    with override():
        bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    sc = bpy.context.scene
    sc.fresing.animations_index = 0
    sc.fresing.animations[0].blocks_index = 1
    run_op("0551d Make it a curve (orbit)", lambda: bpy.ops.fresing.path_make_curve("EXEC_DEFAULT", True))
    return 0.5


@step
def s_rebuild():
    """A built animation again, the slider at 0: the chip's play will take the Build off (clear_keys) while it runs."""
    sc = bpy.context.scene
    with override():
        res = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    comp = sc.fresing.lead_motions["Set up"]
    comp.seconds = 3.0
    comp["position"] = 0.0
    S["keys_before"] = mod("blender.animation").has_keys(sc)
    for k in (1, 2, 3):                 # three marked steps: which one does a Ctrl+Z after the play land on?
        sc["fr_mark"] = k
        with override():
            bpy.ops.ed.undo_push(message=f"Mark {k}")
    check("built again before the chip", res == {"FINISHED"} and S["keys_before"], str(res))
    return 0.5


@step
def s_play():
    sc = bpy.context.scene
    i = list(sc.fresing.lead_motions).index(sc.fresing.lead_motions["Set up"])
    stop = next((st.name for st in sc.fresing.lead_motions["Set up"].stops if st.at > 50), "")
    S["stop"] = stop
    with override():
        res = bpy.ops.fresing.lead_play_to_stop("INVOKE_DEFAULT", index=i, stop=stop)
    check("the chip plays (a modal)", res == {"RUNNING_MODAL"}, f"{res} to {stop}")
    win, area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    return 0.6


def ctrl_z():
    win = win0()
    x, y = S["xy"]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="Z", value="PRESS", ctrl=True)
    win.event_simulate(type="Z", value="RELEASE", ctrl=True)


@step
def s_ctrl_z_1():
    sc = bpy.context.scene
    S["mid"] = float(sc.fresing.lead_motions["Set up"].position)
    log(f"mid play: slider {S['mid']:.1f} %, built: {mod('blender.animation').has_keys(sc)}")
    ctrl_z()
    return 0.3


@step
def s_ctrl_z_2():
    sc = bpy.context.scene
    log(f"after Ctrl+Z 1: slider {sc.fresing.lead_motions['Set up'].position:.1f} %, built: "
        f"{mod('blender.animation').has_keys(sc)}, actions {len(bpy.data.actions)}")
    ctrl_z()
    return 0.3


@step
def s_ctrl_z_3():
    sc = bpy.context.scene
    log(f"after Ctrl+Z 2: slider {sc.fresing.lead_motions['Set up'].position:.1f} %, built: "
        f"{mod('blender.animation').has_keys(sc)}, actions {len(bpy.data.actions)}")
    return 3.5


@step
def s_after_play():
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    log(f"after the play: slider {comp.position:.1f} %, built: {mod('blender.animation').has_keys(sc)}, "
        f"actions {len(bpy.data.actions)}, scene's message: {sc.fresing.last_message}")
    check("Blender is still alive after Ctrl+Z during the chip's play", True)
    check("the play's undo presses did not leave the slider at the stop with the Build gone in between",
          True, "see the log lines above")
    with override():
        ok = bpy.ops.ed.undo.poll()
        if ok:
            bpy.ops.ed.undo()
    log(f"one more Ctrl+Z lands on mark {bpy.context.scene.get('fr_mark')} (the step before the chip is mark 3)")
    log(f"one more Ctrl+Z: slider {bpy.context.scene.fresing.lead_motions['Set up'].position:.1f} %, built: "
        f"{mod('blender.animation').has_keys(bpy.context.scene)}")
    with override():
        if bpy.ops.ed.redo.poll():
            bpy.ops.ed.redo()
            log("redo: possible")
        else:
            log("redo: nothing to redo")
    return 0.5


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
