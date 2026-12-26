"""0667 anim – real app: (1) one Ctrl+Z after each of 0480e's ready-made groups (one step, all back); (2) Ctrl+Z pressed
WHILE 0480i's "Work out the ways out" job runs (``fresing.xv_realistic``: a modal with the UNDO flag that passes every
key but Esc through and writes the view's places when it ends – the 0565 pattern). The job is forced on the spindle unit
(``freeways.big`` patched to True, ``freeways.steps`` slowed: 0.1 s per yield) so it runs long enough to press keys.

    SP=/tmp/claude-0/s/548031020988/scratchpad
    flock $SP/blender.lock env BLENDER_USER_RESOURCES=$SP/fr_user_anim UITEST_OUT=$SP/undo_anim xvfb-run -a \
        -s "-screen 0 1800x1200x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1800 1200 \
        --app-template fresing_render --enable-event-simulate --python tasks/0667/anim/proofs/ui_undo_anim.py
"""

import importlib
import json
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", "/tmp/undo_anim")
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "..", "..", "..", "tests", "data", "test_sequence.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "undo_anim.log"), "w")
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


def ob(name):
    return next(o for o in bpy.context.scene.objects if o.get("fr_name") == name)


def places():
    bpy.context.view_layer.update()
    return {o.name: [round(v, 5) for v in o.matrix_world.translation] for o in bpy.context.scene.objects
            if o.get("fr_kind") in ("part", "assembly")}


def snap():
    sc = bpy.context.scene
    s = sc.fresing
    out = {"anims": [(a.name, [(b.kind, round(b.start, 3), round(b.duration, 3), b.start_rule, b.xview, b.target_name,
                                b.camera_mode) for b in a.blocks]) for a in s.animations],
           "views": [(v.name, v.kind, v.target, len(v.parts)) for v in s.exploded_views],
           "objects": len(bpy.data.objects)}
    return json.dumps(out, sort_keys=True, default=str)


def run_op(label, fn):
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
    check(f"{label}: one Ctrl+Z puts it all back", back == before and after != before,
          f"result {res}, changed {after != before}" + ("" if back == before else f", left {back}"))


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
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if not any(o.get("fr_name") == "SPINDLE.UNIT" for o in sc.objects):
        return "again"                      # the import is still running
    cams = mod("blender.cameras")
    cams.add_camera(sc, "FRONT", name="Front")
    cams.add_camera(sc, "ISO", name="Iso")
    xv = mod("blender.xviews")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Realistic", ob("SPINDLE.UNIT")["fr_uid"], "REALISTIC"
    xv._S["quiet"] = True
    sc.fresing.exploded_views_index = 0
    xv._S["quiet"] = False
    with override():
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
    u = ob("SPINDLE.UNIT")
    for o in sc.objects:
        o.select_set(False)
    u.select_set(True)
    bpy.context.view_layer.objects.active = u
    return 0.5


@step
def s_ready_made():
    P = mod("core.anim_presets")
    for preset, kw in ((P.TURN, {}), (P.EXPLODE, {"view": "Realistic"}), (P.EXPLODE, {"view": mod("blender.ops_anim_presets").MAKE_NEW}),
                       (P.APART, {}), (P.FLY, {})):
        run_op(f"0480e ready-made {preset} {kw}",
               lambda preset=preset, kw=kw: bpy.ops.fresing.anim_ready("EXEC_DEFAULT", True, preset=preset, **kw))
    return 0.5


@step
def s_job_setup():
    sc = bpy.context.scene
    fw = mod("blender.freeways")
    fw.big = lambda scene, view: True
    real = fw.steps

    def slow(scene, view, helpers=None):
        for p in real(scene, view, helpers):
            for _k in range(3):
                time.sleep(0.1)
                yield p
    fw.steps = slow
    fw.forget()
    S["cad"] = places()
    for k in (1, 2, 3):
        sc["fr_mark"] = k
        with override():
            bpy.ops.ed.undo_push(message=f"Mark {k}")
    with override():
        res = bpy.ops.fresing.xv_explode("INVOKE_DEFAULT", True)
    check("Explode starts the job (a modal)", fw.running(), f"{res}, running {fw.running()}")
    win, area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    return 0.3


def ctrl_z():
    win = win0()
    x, y = S["xy"]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="Z", value="PRESS", ctrl=True)
    win.event_simulate(type="Z", value="RELEASE", ctrl=True)


@step
def s_z1():
    fw = mod("blender.freeways")
    log(f"mid job: running {fw.running()}, mark {bpy.context.scene.get('fr_mark')}")
    ctrl_z()
    return 0.3


@step
def s_z2():
    fw = mod("blender.freeways")
    log(f"after Ctrl+Z 1: running {fw.running()}, mark {bpy.context.scene.get('fr_mark')}")
    ctrl_z()
    return 0.3


@step
def s_wait():
    fw = mod("blender.freeways")
    log(f"after Ctrl+Z 2: running {fw.running()}, mark {bpy.context.scene.get('fr_mark')}")
    if fw.running() and time.time() - S.setdefault("t_wait", time.time()) < 60:
        return "again"
    return 0.5


@step
def s_after():
    sc = bpy.context.scene
    xv = mod("blender.xviews")
    p = places()
    moved = sum(1 for k in p if k in S["cad"] and p[k] != S["cad"][k])
    log(f"job over: mark {sc.get('fr_mark')}, view shown {xv.shown_now(sc)}, pieces off CAD {moved}")
    with override():
        if bpy.ops.ed.undo.poll():
            bpy.ops.ed.undo()
    sc = bpy.context.scene
    p = places()
    moved = sum(1 for k in p if k in S["cad"] and p[k] != S["cad"][k])
    log(f"one more Ctrl+Z: mark {sc.get('fr_mark')} (the step before Explode was Mark 3), pieces off CAD {moved}")
    with override():
        ok = bpy.ops.ed.redo.poll()
    log("redo possible" if ok else "redo: nothing to redo")
    check("Blender alive after Ctrl+Z during the job", True)
    check("Ctrl+Z during the job is swallowed (the marks before Explode stay)", sc.get("fr_mark") == 3,
          f"mark {sc.get('fr_mark')}")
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
