"""Real-app test, task 0467: Render this view opens a small settings window first.

The crane, a camera, the Picture at Final 160 × 90 in a saved project. Make > Render this view opens the function window
"Render this view" with the Picture's settings (Final, As the Picture, Same shape as the view); Quality is changed to
Draft and a folder of its own picked; Return renders: the file is in that folder, Draft (half size) at the view's shape
with the Picture's pixel count; Make > Picture's settings, the scene's light and its cameras are as before. Opened again
the window shows Draft (the last choice is kept per project); Esc closes it without a render. The guide picture of the
window when GUIDE_OUT is set.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_render_view_window.py
Screenshots and ui_test_render_view_window.log go to $UITEST_OUT (default ~/fresing_ui_test_render_view_window).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "renderview",
    "checks": 17,
    "run": "app",
    "about": ("Real app: Render this view opens its settings window with the Picture's settings; Quality changed to "
              "Draft and a folder picked, Return renders: Draft at the view's shape in that folder, the Picture's "
              'settings, light and cameras unchanged; opened again it shows Draft; Esc renders nothing '
              '(ui_test_render_view_window.py)'),
}

import os
import subprocess
import sys
import tempfile
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_render_view_window"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_render_view_window.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_view é ")
OP = "fresing.render_view"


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


def fw():
    return mod("blender.form_window")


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


def invoke():
    with override():
        return bpy.ops.fresing.render_view("INVOKE_DEFAULT")


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def wins():
    return fw().windows(OP)


def picture_state():
    sc = bpy.context.scene
    s, r = sc.fresing, sc.render
    cams = sorted((o.name, tuple(round(v, 5) for row in o.matrix_world for v in row))
                  for o in sc.objects if o.type == "CAMERA")
    return (s.quality, s.out_format, s.out_custom_w, s.out_custom_h, s.out_file_type, s.lighting, s.out_folder,
            r.resolution_x, r.resolution_y, r.resolution_percentage, sc.camera.name if sc.camera else "", tuple(cams))


def image_size(path):
    img = bpy.data.images.load(path, check_existing=False)
    size = tuple(img.size)
    bpy.data.images.remove(img)
    return size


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
        redraw()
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
    # a step of its own: an Esc sent in the same step reaches the import's modal handler and cancels it
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_project():
    sc = bpy.context.scene
    s = sc.fresing
    s.use_gpu = False
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 160, 90
    s.quality = "final"
    with override():
        bpy.ops.fresing.camera_add()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "view project.blend"))
    S["before"] = picture_state()
    check("no choice kept yet", not s.view_render.used)
    r = invoke()
    check("Render this view opens its window", r == {"FINISHED"}, str(r))
    return 0.5


wait_until("the window opens", lambda: form_shots.ready_one(wins()))


@step
def s_window():
    d = fw().data(OP)
    sc = bpy.context.scene
    check("it starts from the Picture's settings", (d.quality, d.size, d.shape, d.file_type, d.folder) ==
          ("final", "PICTURE", "VIEW", sc.fresing.out_file_type, ""),
          str((d.quality, d.size, d.shape, d.file_type, d.folder)))
    d.quality = "draft"                               # the user picks Draft …
    S["folder"] = os.path.join(TMP, "views")
    d.folder = S["folder"]                            # … and a folder of its own
    redraw()
    return 1.0


@step
def s_shot():
    path = shot("01_window")
    out = os.environ.get("GUIDE_OUT")
    form_shots.crop(path, wins()[0], os.path.join(out, "render_view_window.png") if out
                    else os.path.join(OUT, "render_view_window.png"))
    rvs, ops_rv = mod("blender.render_view_settings"), mod("blender.ops_render_view")
    with override():
        _a, _r, rv3d = ops_rv.the_view(bpy.context)
    S["want"] = rvs.saved_size(bpy.context.scene, {k: getattr(fw().data(OP), k) for k in rvs.KEYS}, rv3d)
    S["t"] = time.time()
    form_shots.key(wins()[0], "RET")                  # Return = Render
    return 1.0


wait_until("Render closes the window", lambda: not wins(), 20)
wait_until("the picture is saved", lambda: not mod("blender.ops_main").running()
           and "_View_" in os.path.basename(bpy.context.scene.fresing.last_render)
           and os.path.isfile(bpy.context.scene.fresing.last_render), 240)


@step
def s_rendered():
    sc = bpy.context.scene
    path = sc.fresing.last_render
    log(f"the picture: {path} after {time.time() - S['t']:.1f} s")
    check("in the chosen folder", os.path.normcase(os.path.dirname(path)) == os.path.normcase(S["folder"]), path)
    size = image_size(path)
    check("Draft at the view's shape", size == tuple(S["want"]) and size[0] < 160, f"{size} want {S['want']}")
    check("the Picture's settings, light and cameras are as before", picture_state() == S["before"],
          f"{picture_state()} != {S['before']}")
    check("no view camera is left", not [o for o in bpy.data.objects
                                         if o.get(mod("blender.ops_render_view").VIEW_MARK)])
    check("the choice is kept in the project", sc.fresing.view_render.used and sc.fresing.view_render.quality == "draft")
    invoke()
    return 0.5


wait_until("opened again", lambda: form_shots.ready_one(wins()))


@step
def s_again():
    d = fw().data(OP)
    check("it shows the last choice", d.quality == "draft" and os.path.normcase(d.folder) ==
          os.path.normcase(S["folder"]), f"{d.quality} {d.folder}")
    S["files"] = sorted(os.listdir(S["folder"]))
    form_shots.key(wins()[0], "ESC")                  # Cancel
    return 1.0


wait_until("Esc closes it", lambda: not wins(), 8)


@step
def s_cancelled():
    time.sleep(1.0)
    check("Esc rendered nothing", sorted(os.listdir(S["folder"])) == S["files"] and not mod("blender.ops_main").running())
    return 0.3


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
