"""Real-app test, task 0746: surroundings first, the machine later.

On a 1920 x 1080 screen, in an EMPTY project:

* Fresing > Surroundings maker… > Make the workshop: a hall round the world's middle; 1 Import says "no model yet",
  5 Scene & Render and 7 Render queue light up, 2 Structure stays grey; Make's Picture is allowed; What's next says
  "bring in the machine, or render the place as it is"; a picture of the workshop alone (looked at by the author);
* Import the test crane: it stands inside the hall, and the message says so;
* File > New, then the Outdoor tab: Make terrain with a hill in the middle, no pad yet ("the first machine you import
  gets one"); Import: the crane gets its level pad, and stands level on it.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/sf xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_surroundings_first.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "surroundings_first",
    "checks": 13,
    "run": "app",
    "about": ("Real app: surroundings first, the machine later (task 0746) – a workshop made in an empty project "
              "round the world's middle, the sections and Make's Picture without a model, a picture of the workshop "
              "alone, the crane imported inside it; File > New, a terrain with a hill, the crane imported gets its "
              "level pad (ui_test_surroundings_first.py)"),
}

import importlib
import json
import os
import subprocess
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_surroundings_first"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_surroundings_first.log"), "w")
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


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def MW():
    return mod("blender.maker_window")


def MT():
    return mod("blender.maker_terrain")


def SF():
    return mod("blender.surroundings_first")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
    w = mwin()
    if w is None:
        w = win0()
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def ev(t, v, x, y, w):
    w.event_simulate(type=t, value=v, x=int(x), y=int(y))


def shot(name):
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", path)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


def lit(scene):
    """The side panel's sections that would show (their polls), by short name."""
    names = {"import": "FRESING_PT_import", "structure": "FRESING_PT_structure", "looks": "FRESING_PT_looks",
             "scene": "FRESING_PT_scene", "queue": "FRESING_PT_queue"}
    out = set()
    for k, n in names.items():
        cls = getattr(bpy.types, n, None)
        if cls is not None and cls.poll(bpy.context):
            out.add(k)
    return out


def crane_path():
    return os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))


def start_clean():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(bpy.context.scene)


# ------------------------------------------------------------------------------------------------ the workshop first

@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    start_clean()
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    sc = bpy.context.scene
    check("an empty project: no model, the old words", sc.fresing.model_count == 0
          and SF().import_status(sc) == "" and lit(sc) == {"import"}, str(lit(sc)))
    return 1.0


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="WORKSHOP")
    log("maker", r)
    return 0.3


@step
def s_make():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    f = bpy.context.window_manager.fresing_maker_simple
    f.width, f.depth, f.eaves, f.doors = 24.0, 16.0, 7.0, 1
    with ov():
        r = bpy.ops.fresing.ws_make("EXEC_DEFAULT", True)
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    sc = bpy.context.scene
    ws = mod("blender.maker_workshop").get(sc)
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    mid = ((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0)
    check("Make the workshop without a model: a hall round the world's middle", r == {"FINISHED"}
          and abs(mid[0]) < 1e-6 and abs(mid[1]) < 1e-6, f"middle {mid}")
    check("1 Import says 'no model yet'; 5 Scene & Render and 7 Render queue light up, 2 Structure stays grey",
          SF().import_status(sc) == "no model yet" and lit(sc) == {"import", "scene", "queue"}, str(lit(sc)))
    check("Make's Picture and Video are allowed, the 3D page waits for a model",
          SF().output_ok(sc, "still") and SF().output_ok(sc, "anim") and not SF().output_ok(sc, "web")
          and not SF().output_ok(sc, "product"),
          str(SF().output_why(sc, "web")))
    nxt = mod("blender.ui_top").next_step(sc)
    nxt = nxt[0] if isinstance(nxt, tuple) else nxt
    check("What's next: bring in the machine, or render the place", "render the place as it is" in str(nxt), str(nxt))
    return 1.5


@step
def s_frame():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a)):
        bpy.ops.view3d.view_all()                    # the main view round the hall (task 0747 frames it by itself)
    return 1.0


@step
def s_picture():
    path = shot("workshop_alone")
    w = mwin()
    if w is not None:
        out = os.path.join(IMG, "workshop_alone_window.png")
        subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, 1080 - w.y - w.height)}",
                        "+repage", out], check=False)
    check("a picture of the workshop alone", os.path.exists(path) and os.path.getsize(path) > 10000)
    return 0.5


@step
def s_import():
    with ov():
        r = bpy.ops.fresing.import_step(filepath=crane_path(), quality="draft")
    log("import", r)
    return 1.0


@step
def s_imported():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 or SF().machine_count(sc) == 0:
        return "again"
    msg = sc.fresing.last_message
    check("the crane imported into the workshop stands inside it, and the message says so",
          "inside" in msg and "Place the machine" not in msg, msg)
    check("with a machine: every section lights up as before", {"structure", "looks", "scene"} <= lit(sc),
          str(lit(sc)))
    shot("workshop_with_crane")
    if mwin() is not None:
        MW().close()
    return 1.0


# ------------------------------------------------------------------------------------------------- the terrain first

@step
def s_closed():
    if mwin() is not None:
        return "again"
    return 1.0


@step
def s_new():
    with bpy.context.temp_override(window=win0()):
        bpy.ops.wm.read_homefile("EXEC_DEFAULT")                # File > New
    return 2.0


@step
def s_new2():
    if mwin() is not None:
        return "again"
    start_clean()
    sc = bpy.context.scene
    check("File > New: an empty project again", sc.fresing.model_count == 0 and lit(sc) == {"import"}, str(lit(sc)))
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    log("maker", r)
    return 0.3


@step
def s_terrain():
    if mwin() is None or not MW().W.get("laid"):
        if mwin() is None and S.get("again", 0) % 12 == 11:     # File > New's old window was still closing:
            with ov():                                           # press Surroundings maker… again
                log("maker again", bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR"))
        return "again"
    sc = bpy.context.scene
    sc.fresing.maker.outdoor.size = "SMALL"
    with ov():
        r = bpy.ops.fresing.terrain_make("EXEC_DEFAULT", True)
    t = MT().current(sc)
    t.dab("raise", 0.0, 0.0, 12.0, 3.0)                          # a hill in the middle, where the crane will stand
    MT().update(sc)
    import numpy as np
    h = float(MT().current(sc).height(np.array([0.0]), np.array([0.0]))[0])
    line = SF().pad_line(sc)[0]
    check("Make terrain without a model, a hill in the middle, no pad yet", r == {"FINISHED"} and h > 0.5
          and MT().pad_settings(sc) == {} and line.startswith("No level pad yet – the first machine"),
          f"{h:.2f} m; {line}")
    shot("terrain_hill")
    return 0.5


@step
def s_import2():
    with ov():
        r = bpy.ops.fresing.import_step(filepath=crane_path(), quality="draft")
    log("import", r)
    return 1.0


@step
def s_padded():
    sc = bpy.context.scene
    if SF().machine_count(sc) == 0:
        return "again"
    import numpy as np
    pad = MT().pad_settings(sc)
    t = MT().current(sc)
    level = pad and float(np.abs(t.height(np.array([0.0, 1.0, -1.0]), np.array([0.0, 0.5, -0.5]))).max()) < 1e-6
    check("the crane imported onto the terrain gets its level pad by itself", bool(pad) and level
          and "level pad" in sc.fresing.last_message, sc.fresing.last_message)
    check("the pad line says the machine stands on its pad",
          SF().pad_line(sc) == ("The machine stands on its level pad", False), str(SF().pad_line(sc)))
    shot("terrain_with_crane")
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_surroundings_first.json"), "w"), indent=1,
              default=str)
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
        S["again"] = S.get("again", 0) + 1
        if S["again"] < 120:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
