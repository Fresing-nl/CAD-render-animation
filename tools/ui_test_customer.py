"""Real-app test, task 0516 (user tests S1, S2, S3): for the customer.

The crane saved as a project (a folder with an accent) on the standard place, its camera animation built
(``web3d_film.set_up_test``): Animation in 5 Scene & Render > Web 3D model is ticked by itself; the Export runs as the
button runs it (the operator's modal path with a progress bar) into the file window's starting place – the
"<project> – for the customer" folder – and leaves ONE file there, the page with the model inside (the .glb in
Renders); the message says "Saved to … – for the customer". Render image (Preview, 540p, on the processor) saves its
picture there too and says so. Unticked by the user, Animation stays off after another Build.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_customer.py
ui_test_customer.log goes to $UITEST_OUT (default ~/fresing_ui_test_customer).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "customer",
    "checks": 18,
    "run": "app",
    "about": ('Real app: for the customer – the crane saved as a project, its camera animation built: Animation in Web '
              '3D model ticks itself; Export (the modal path) leaves ONE file in "<project> – for the customer" – the '
              'page with the model inside, the .glb in Renders –, says "Saved to … – for the customer"; Render image '
              'saves there too and says so; an untick stays after another Build (ui_test_customer.py)'),
}

import os
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_customer"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_customer.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_customer é ")
FIN = os.path.join(TMP, "Crane é – for the customer")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + ("." + name if name else ""))


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_project():
    sc = bpy.context.scene
    s = sc.fresing
    s.use_gpu = False
    s.out_folder, s.out_place = "", "project"
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "Crane é.blend"))
    sc = bpy.context.scene
    render, web3d = mod("blender.render"), mod("blender.web3d")
    check("finished outputs go to the customer folder", render.finished_dir(sc) == FIN, render.finished_dir(sc))
    w = web3d.settings(sc)
    check("Animation is off before a Build", not w.animation_shown)
    mod("blender.web3d_film").set_up_test(sc, extras=False)
    check("Animation ticked itself (the built animation's camera moves)", w.animation_shown and not w.animation)
    w.texture_size = "512"
    w.light = "LIVE"    # task 0742: not about light – as before
    S["page"] = web3d.start_path(sc)
    check("the file window starts in the customer folder", os.path.dirname(S["page"]) == FIN, S["page"])
    with override():                                  # as the file window's Export: the operator's modal path
        r = bpy.ops.fresing.web3d_export("EXEC_DEFAULT", filepath=S["page"], modal_run=True)
    check("the export starts with its progress", r == {"RUNNING_MODAL"}, str(r))
    S["t"] = time.time()
    return 0.5


wait_until("the export ends", lambda: not mod("blender.web3d").runtime(bpy.context.scene).get("running")
           and os.path.isfile(S["page"]), 180)


@step
def s_page():
    sc = bpy.context.scene
    web3d = mod("blender.web3d")
    env = mod("core.web3d_env")
    w = web3d.settings(sc)
    log(f"export: {time.time() - S['t']:.1f} s – {sc.fresing.last_message}")
    check("one file in the customer folder: the page", sorted(os.listdir(FIN)) == [os.path.basename(S["page"])],
          str(sorted(os.listdir(FIN))))
    check("the .glb is a working file in Renders", os.path.dirname(w.last_path) == os.path.join(TMP, "Renders")
          and os.path.isfile(w.last_path), w.last_path)
    text = open(S["page"], encoding="utf-8").read()
    check("the page holds the model", env.page_glb(text) == open(w.last_path, "rb").read())
    check("the page has its Film", len(env.page_settings(text).get("films") or []) == 1)
    check("the message says where", "saved to Crane é – for the customer: " in sc.fresing.last_message,
          sc.fresing.last_message)
    s = sc.fresing
    s.quality, s.out_resolution = "preview", "preview"
    S["t"] = time.time()
    with override():
        r = bpy.ops.fresing.render("INVOKE_DEFAULT")
    check("Render image starts", r in ({"RUNNING_MODAL"}, {"FINISHED"}), str(r))
    return 1.0


wait_until("the picture is saved", lambda: str(bpy.context.scene.get("fr_render_note", "")).startswith("Saved"), 300)


@step
def s_picture():
    sc = bpy.context.scene
    note = str(sc.get("fr_render_note", ""))
    log(f"picture: {time.time() - S['t']:.1f} s – {note}")
    pic = sc.fresing.last_render
    check("the picture is in the customer folder", os.path.dirname(pic) == FIN and os.path.isfile(pic), pic)
    check("its line says where", note.startswith("Saved to Crane é – for the customer: "), note)
    w = mod("blender.web3d").settings(sc)
    w.animation_shown = False                         # the user unticks Animation
    with override():
        bpy.ops.fresing.anim_build(play=False)
    check("an untick stays after another Build", not w.animation_shown and w.animation_unticked)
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
