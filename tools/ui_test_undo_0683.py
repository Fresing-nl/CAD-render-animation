"""Real-app test, task 0683 (crash hunt 0670 rows C2, C4, C6, E3): Quick look, the crane set-up's Save and Check, each
followed by Ctrl+Z and Ctrl+Shift+Z as keys over the 3D view, three times – no crash, and no pointer that names no
datablock after each key (the hunt's "diag": an action, mesh, material, parent or camera freed by the undo). Check runs
as a job: the panel shows how far it is, Cancel stops it and leaves the project as it was (no check animation, no
keys), and Ctrl+Z while it runs is kept from Blender.

The crane is the KB-20's bare STEP rigged by names (``blender/crane_example.py``, as the test tour's crane set-up set);
the Quick look runs on the test crane with a camera orbit that is not built yet (Quick look builds it first: C2).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_undo_0683.py
ui_test_undo_0683.log goes to $UITEST_OUT (default ~/fresing_ui_test_undo_0683).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "undo0683",
    "checks": 19,
    "run": "app",
    "about": ('Real app: Quick look and crane Save (3 times) and crane Check (once; UNDO0683_CHECK_ROUNDS) each followed '
              'by Ctrl+Z / Ctrl+Shift+Z – no crash, no dangling pointer; Check runs as a job with progress and Cancel, Ctrl+Z kept from it while it '
              'runs (ui_test_undo_0683.py)'),
}

import importlib
import math
import os
import shutil
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_undo_0683"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_undo_0683.log"), "w")
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
TMP = tempfile.mkdtemp(prefix="fr_undo é ")
RESULTS = []
STEPS = []
S = {}
ROUNDS = 3
# a crane Check with the clash check takes ~100 s on a 4-core machine: one round on GitHub (the 10-minute box of a real-app
# test), three for the task's proof (UNDO0683_CHECK_ROUNDS=3 – 7.4 min, measured 14 Dec 2026)
CHECK_ROUNDS = int(os.environ.get("UNDO0683_CHECK_ROUNDS", "1"))


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()
    os.fsync(LOG.fileno())                    # a crash a moment later must not lose the line before it


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def main_window():
    setup = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not setup.is_setup_window(w))


def view():
    win = main_window()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def key(type_, ctrl=False, shift=False):
    """A key over the middle of the 3D view, as the user presses it."""
    win, _area, region = view()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=type_, value="PRESS", ctrl=ctrl, shift=shift, x=x, y=y)
    win.event_simulate(type=type_, value="RELEASE", ctrl=ctrl, shift=shift, x=x, y=y)


def push(message="Ready"):
    with override():
        bpy.ops.ed.undo_push(message=message)


def dangling() -> list:
    """Pointers that name no datablock of the file (read as numbers only) – what a crash after undo would follow
    (task 0670's ``diag``)."""
    valid = set()
    for attr in dir(bpy.data):
        coll = getattr(bpy.data, attr, None)
        if isinstance(coll, bpy.types.bpy_prop_collection) and attr != "window_managers":
            try:
                valid.update(i.as_pointer() for i in coll)
            except Exception:  # noqa: BLE001
                pass
    bad = []

    def chk(owner, what, idb):
        if idb is not None and idb.as_pointer() not in valid:
            bad.append(f"{owner}.{what}")

    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad:
            chk(ob.name, "action", ad.action)
        chk(ob.name, "data", ob.data)
        chk(ob.name, "parent", ob.parent)
        for i, sl in enumerate(ob.material_slots):
            chk(ob.name, f"slot{i}", sl.material)
    for sc in bpy.data.scenes:
        chk(sc.name, "camera", sc.camera)
    return bad


def step(fn):
    STEPS.append(fn)
    return fn


def wait(seconds):
    def fn():
        return seconds
    fn.__name__ = f"wait_{seconds}"
    STEPS.append(fn)


def keys_then_look(label, sequence):
    """Steps: each key of ``sequence`` ("undo" / "redo"), a short wait, then the pointers looked at."""
    for k in sequence:
        def press(k=k):
            log(f"{label}: {k}")
            key("Z", ctrl=True, shift=(k == "redo"))
            return 1.0
        press.__name__ = f"key_{k}"
        STEPS.append(press)

        def look(k=k):
            bad = dangling()
            S.setdefault("bad_" + label, []).extend(f"after {k}: {b}" for b in bad)
            log(f"{label}: after {k} – {len(bpy.data.actions)} actions, {len(bpy.data.meshes)} meshes, "
                f"{len(bad)} dangling")
            return 0.3
        look.__name__ = f"look_{k}"
        STEPS.append(look)


# ---------------------------------------------------------------------------------------------------------------------
# Quick look (C2)

@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    L = mod("blender.lifting")
    S["understood"] = L.understood(background=False)
    L.set_understood(True)
    if os.environ.get("UNDO0683_ONLY") == "crane":     # (the proof on an app without the fix: past the Quick look crash)
        _i[0] = STEPS.index(s_crane_project) - 1
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0 and time.time() - S["t"] < 180:
        return "again"
    check("the test crane is imported", bpy.context.scene.fresing.model_count > 0, f"{time.time() - S['t']:.0f} s")
    sc = bpy.context.scene
    s = sc.fresing
    s.use_gpu = False
    s.out_folder = os.path.join(TMP, "Renders")
    with override():
        bpy.ops.fresing.camera_add("EXEC_DEFAULT", True)
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
    a = s.animations[s.animations_index]
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.camera_mode, b.orbit_angle = "CAMERA", 0.0, 1.0, "ORBIT", math.radians(40)
    a.fps, a.video = "24", "MP4"
    S["anim"] = a.name
    S["ql"] = 0
    return 0.5


@step
def s_quick_look():
    sc = bpy.context.scene
    from_anim = mod("blender.animation")
    if sc.fresing.anim_baked:
        from_anim.clear_keys(sc)                   # Quick look builds it first: the case of C2
    push()
    S["actions"] = len(bpy.data.actions)
    with override():
        r = bpy.ops.fresing.make_quick_look("EXEC_DEFAULT", True, name=S["anim"])
    log(f"quick look {S['ql'] + 1}: {r} – {sc.fresing.last_message}")
    S.setdefault("ql_ok", []).append(r == {"FINISHED"} and "built first" in sc.fresing.last_message)
    return 1.0


keys_then_look("quick look", ["undo", "redo"])


@step
def s_quick_look_round():
    S["ql"] += 1
    if S["ql"] < ROUNDS:
        _i[0] = STEPS.index(s_quick_look) - 1
        return 0.3
    check("Quick look (building the film first) runs 3 times", all(S["ql_ok"]) and len(S["ql_ok"]) == ROUNDS,
          str(S["ql_ok"]))
    check("Quick look → Ctrl+Z → Ctrl+Shift+Z three times: no crash", True)
    bad = S.get("bad_quick look", [])
    check("Quick look: nothing dangles after Ctrl+Z or Ctrl+Shift+Z", not bad, "; ".join(bad[:4]))
    return 0.5


# ---------------------------------------------------------------------------------------------------------------------
# Crane set-up: Save (C4) and Check (C6, E3)

@step
def s_crane_project():
    with override():
        bpy.ops.wm.read_homefile(use_empty=True)
    sc = main_window().scene
    mod("blender.workspaces").use_all(sc)
    sc.fresing.out_folder = os.path.join(TMP, "work")
    mod("blender.lifting").forget()
    mod("blender.setup_crane").forget()
    LL = mod("core.lifting_library")
    with override():
        S["imp"] = bpy.ops.fresing.import_step("EXEC_DEFAULT", True,
                                               filepath=os.path.join(LL.BUILTIN_DIR, "KB-20", "KB-20.step"),
                                               quality="normal")
    S["t"] = time.time()
    return 1.0


@step
def s_crane_imported():
    roots = mod("blender.build").model_roots(bpy.context.scene)
    if not roots and time.time() - S["t"] < 300:
        return "again"
    check("the KB-20 is imported", len(roots) == 1, f"{S['imp']}, {time.time() - S['t']:.0f} s")
    sc = bpy.context.scene
    ex = mod("blender.crane_example")
    t0 = time.time()
    with override():
        ex.rig(sc, "KB-20", check=False)
    check("the KB-20 is rigged by names", len(mod("blender.setup_crane").crane_joints(sc)) > 0,
          f"{time.time() - t0:.1f} s")
    s = sc.fresing
    with override():
        bpy.ops.fresing.camera_add("EXEC_DEFAULT", True)
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
    a = s.animations[s.animations_index]
    for k, p in enumerate(list(s.poses)[:2]):        # the crane moves between two of its poses
        b = a.blocks.add()
        b.kind, b.start, b.duration = "POSE", float(k), 1.0
        b.name = b.pose = p.name
    S["crane_anim"] = a.name
    S["lib"] = os.path.join(TMP, "library")
    os.makedirs(S["lib"], exist_ok=True)
    S["sv"] = 0
    return 1.0


@step
def s_save():
    sc = bpy.context.scene
    s = sc.fresing
    if not s.anim_baked:                           # Save takes a built animation's keys off: the case of C4
        s.animations_index = s.animations.find(S["crane_anim"])
        with override():
            r = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
        log(f"built '{S['crane_anim']}' first: {r}, {len(bpy.data.actions)} actions")
    push()
    with override():
        r = bpy.ops.fresing.crane_save("EXEC_DEFAULT", True, library=S["lib"])
    path = mod("blender.setup_crane").settings(sc).saved_path
    log(f"save {S['sv'] + 1}: {r} {path}")
    S.setdefault("sv_ok", []).append(r == {"FINISHED"} and os.path.isfile(path))
    return 1.0


keys_then_look("save", ["undo", "redo", "undo", "undo", "redo", "redo"])


@step
def s_save_round():
    S["sv"] += 1
    if S["sv"] < ROUNDS:
        _i[0] = STEPS.index(s_save) - 1
        return 0.3
    check("Crane set-up › Save to library runs 3 times", all(S["sv_ok"]) and len(S["sv_ok"]) == ROUNDS, str(S["sv_ok"]))
    check("Save → Ctrl+Z / Ctrl+Shift+Z three times: no crash", True)
    bad = S.get("bad_save", [])
    check("Save: nothing dangles after Ctrl+Z or Ctrl+Shift+Z", not bad, "; ".join(bad[:4]))
    S["ck"] = 0
    return 0.5


def job():
    """The crane Check's job state (running, progress, cancel); {} on an app without it."""
    SC = mod("blender.setup_crane")
    f = getattr(SC, "check_job", None)
    return f(bpy.context.scene) if f else {}


@step
def s_cancel_start():
    """The Check pressed as a button (INVOKE, as a click does), then Cancel while it runs."""
    sc = bpy.context.scene
    S["anims"] = len(sc.fresing.animations)
    S["poses"] = len(sc.fresing.poses)
    push()
    S["t"] = time.time()
    with override():
        S["r"] = bpy.ops.fresing.crane_check("INVOKE_DEFAULT", True)
    S["took_call"] = time.time() - S["t"]
    log(f"Check pressed: {S['r']} in {S['took_call']:.1f} s, job {job()}")
    check("Check starts as a job: the button returns at once and the panel says it runs",
          S["r"] == {"RUNNING_MODAL"} and job().get("running") and S["took_call"] < 10,
          f"{S['r']} {S['took_call']:.1f} s")
    S["seen"] = []
    return 0.2


@step
def s_cancel_progress():
    j = job()
    S["seen"].append(round(j.get("progress", 0.0), 3))
    if j.get("running") and j.get("progress", 0.0) < 0.05 and time.time() - S["t"] < 120:
        return "again"
    check("Check shows how far it is (progress above 0 while it runs)", j.get("running") and j.get("progress", 0) > 0,
          f"{S['seen'][-5:]}")
    log("Ctrl+Z while the Check runs")
    S["undo_while"] = (len(bpy.data.actions), sc_anims())
    key("Z", ctrl=True)
    return 1.0


def sc_anims():
    return len(bpy.context.scene.fresing.animations)


@step
def s_cancel_undo_kept():
    j = job()
    check("Ctrl+Z while the Check runs is kept from Blender (the job goes on, says Cancel first)",
          j.get("running") and "Cancel" in bpy.context.scene.fresing.last_message,
          f"{j} – {bpy.context.scene.fresing.last_message}")
    with override():
        r = bpy.ops.fresing.crane_check_cancel("EXEC_DEFAULT", True) if hasattr(bpy.ops.fresing,
                                                                                "crane_check_cancel") else None
    log(f"Cancel: {r}")
    S["t"] = time.time()
    return 0.5


@step
def s_cancel_done():
    j = job()
    if j.get("running") and time.time() - S["t"] < 30:
        return "again"
    sc = bpy.context.scene
    s = sc.fresing
    check("Cancel stops the Check within seconds", not j.get("running"), f"{time.time() - S['t']:.1f} s")
    check("after Cancel: no check animation, no pose of its own, no keys left",
          len(s.animations) == S["anims"] and len(s.poses) == S["poses"] and not s.anim_baked
          and s.animations.find("FR crane check") < 0, f"{len(s.animations)} animations, {len(s.poses)} poses, "
                                                        f"built '{s.anim_baked}'")
    return 0.5


@step
def s_check():
    sc = bpy.context.scene
    push()
    S["t"] = time.time()
    with override():
        S["r"] = bpy.ops.fresing.crane_check("INVOKE_DEFAULT", True)
    log(f"check {S['ck'] + 1} pressed: {S['r']}")
    return 0.5


@step
def s_check_wait():
    if job().get("running") and time.time() - S["t"] < 400:
        return "again"
    SC = mod("blender.setup_crane")
    cs = SC.settings(bpy.context.scene)
    s = bpy.context.scene.fresing
    took = time.time() - S["t"]
    log(f"check {S['ck'] + 1}: {took:.1f} s, checked {cs.checked}, {len(cs.problems)} problems – {s.last_message}")
    S.setdefault("ck_ok", []).append(cs.checked and not job().get("running")
                                     and s.animations.find("FR crane check") < 0)
    S.setdefault("ck_t", []).append(round(took, 1))
    return 1.0


keys_then_look("check", ["undo", "redo", "undo", "undo", "redo", "redo"])


@step
def s_check_round():
    S["ck"] += 1
    if S["ck"] < CHECK_ROUNDS:
        _i[0] = STEPS.index(s_check) - 1
        return 0.3
    check(f"Crane set-up › Check (with the clash check) finishes {CHECK_ROUNDS} time(s) and takes its animation away again",
          all(S["ck_ok"]) and len(S["ck_ok"]) == CHECK_ROUNDS, f"{S['ck_ok']} {S['ck_t']} s")
    check(f"Check → Ctrl+Z / Ctrl+Shift+Z {CHECK_ROUNDS} time(s): no crash", True)
    bad = S.get("bad_check", [])
    check("Check: nothing dangles after Ctrl+Z or Ctrl+Shift+Z", not bad, "; ".join(bad[:4]))
    cs = mod("blender.setup_crane").settings(bpy.context.scene)
    check("after the last redo the Check's result is back", cs.checked, f"{len(cs.problems)} problems")
    return 0.5


@step
def s_finish():
    mod("blender.lifting").set_understood(S.get("understood", False))    # preferences as they were (CLAUDE.md 8)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    shutil.rmtree(TMP, ignore_errors=True)
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
sys.stdout.flush()
