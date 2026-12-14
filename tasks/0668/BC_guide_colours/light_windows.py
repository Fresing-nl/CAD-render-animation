"""0668 area B+C: Fresing Light on every app window (real app under xvfb).

    SP=/tmp/claude-0/s/457734046528/scratchpad
    BLENDER_USER_RESOURCES=$SP/fr_user_BC UITEST_OUT=$SP/lw xvfb-run -a -s "-screen 0 1920x1200x24" \
      ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --app-template fresing_render --enable-event-simulate \
      -p 0 0 1920 1200 --python tasks/0668/BC_guide_colours/light_windows.py

Imports test_loads.step, puts Fresing Light on, opens each app window one at a time, crops a picture of it and of
the main window, writes per picture: the commonest colour and the share of dark pixels (luminance < 0.25).
"""
import importlib
import json
import os
import subprocess
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", "/tmp/lw")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "light_windows.log"), "w")
S = {}
STATS = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[LW]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + ("." + name if name else ""))


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view3d():
    win = main_win()
    return win, max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)


def ov():
    win, area = view3d()
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def stats(path):
    import numpy as np
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True).stdout
    w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True, text=True).stdout.split())
    px = np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.int32)
    keys = (px[..., 0] * 65536 + px[..., 1] * 256 + px[..., 2]).ravel()
    vals, counts = np.unique(keys, return_counts=True)
    v = int(vals[counts.argmax()])
    lum = (0.2126 * px[..., 0] + 0.7152 * px[..., 1] + 0.0722 * px[..., 2]) / 255
    return {"size": f"{w}x{h}", "commonest": f"#{v >> 16:02X}{(v >> 8) & 255:02X}{v & 255:02X}",
            "dark_share": round(float((lum < 0.25).mean()), 3), "mid_dark_share": round(float((lum < 0.45).mean()), 3)}


def shot(name, crop=None):
    path = os.path.join(OUT, name + ".png")
    cmd = ["import", "-window", "root"]
    if crop:
        x, y, w, h = (int(v) for v in crop)
        cmd += ["-crop", f"{w}x{h}+{x}+{y}", "+repage"]
    subprocess.run(cmd + [path], check=False)
    try:
        STATS[name] = stats(path)
    except Exception as exc:  # noqa: BLE001
        STATS[name] = {"error": repr(exc)}
    log("shot", name, STATS[name])
    return path


def win_crop(w):
    root_h = main_win().height
    return (w.x, root_h - (w.y + w.height), w.width, w.height)


def others():
    m = main_win()
    return [w for w in bpy.context.window_manager.windows if w != m]


def step(fn):
    STEPS.append(fn)
    return fn


def esc():
    w = main_win()
    w.event_simulate(type="ESC", value="PRESS")
    w.event_simulate(type="ESC", value="RELEASE")


@step
def s_splash():
    esc()
    return 1.0


@step
def s_start():
    p = bpy.context.preferences
    p.use_preferences_save = False
    p.system.use_region_overlap = False
    mod("blender.workspaces").use_all(bpy.context.scene)
    data = os.path.abspath(os.path.join(os.path.dirname(mod("").__file__), "data", "test_loads.step"))
    with ov():
        r = bpy.ops.fresing.import_step(filepath=data, quality="draft")
    log("import", r)
    return 1.0


def named(prefix):
    return [o for o in bpy.context.scene.objects if o.name.upper().startswith(prefix)]


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0 or not named("PADEYE"):
        return "again"
    BL = mod("blender.lifting")
    sc = bpy.context.scene
    ld = BL.new_load(sc, [named("PUMP SKID.ASM")[0]], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    sc.fresing.lifting.load_index = 0
    bpy.context.view_layer.update()
    _w, area = view3d()
    area.spaces[0].show_region_ui = True
    mod("blender.panels").show_only(["FRESING_PT_joints"])
    shot("00_dark_main")
    with ov():
        r = bpy.ops.fresing.look_use("EXEC_DEFAULT", key="FRESING_LIGHT")
    log("look", r, mod("blender.modes").shown())
    redraw()
    return 2.0


@step
def s_main():
    shot("01_light_main")
    win, area = view3d()
    for r in area.regions:
        if r.type in ("UI", "TOOLS"):
            shot("02_light_" + r.type.lower(), (r.x, win.height - (r.y + r.height), r.width, r.height))
    shot("03_light_topbar", (0, 0, min(1920, win.width), 40))
    # several sections open: side_look's bars, rows, the open function's line
    mod("blender.panels").show_only(["FRESING_PT_lifting_rigging"])
    redraw()
    return 1.5


@step
def s_main2():
    win, area = view3d()
    r = next(r for r in area.regions if r.type == "UI")
    shot("04_light_ui_lifting", (r.x, win.height - (r.y + r.height), r.width, r.height))
    return 0.2


WINDOWS = [
    ("settings_general", lambda: bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="general")),
    ("settings_look", lambda: bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="colours")),
    ("make_still", lambda: bpy.ops.fresing.make_window("EXEC_DEFAULT", key="still")),
    ("setup_mech", lambda: bpy.ops.fresing.setup_window("EXEC_DEFAULT", kind="MECH")),
    ("gear", lambda: bpy.ops.fresing.gear_window("EXEC_DEFAULT")),
    ("assets", lambda: bpy.ops.fresing.materials("EXEC_DEFAULT")),
    ("learn", lambda: bpy.ops.fresing.learn_lessons("INVOKE_DEFAULT")),
    ("learning_list", lambda: bpy.ops.fresing.learn_window("INVOKE_DEFAULT")),
    ("maker", lambda: bpy.ops.fresing.maker("EXEC_DEFAULT")),
    ("first_setup", lambda: (mod("blender.first_setup").open_window(bpy.context), {"FINISHED"})[1]),
]


def make_open(key, fn):
    def s_open():
        try:
            with ov():
                r = fn()
        except Exception as exc:  # noqa: BLE001
            r = repr(exc)
        log("open", key, r)
        return 3.0
    s_open.__name__ = "open_" + key
    return s_open


def make_shot(key):
    def s_shot():
        ws = others()
        log("windows", key, [(w.x, w.y, w.width, w.height, mod("blender.ops_setup").tab_of(w)) for w in ws])
        redraw()
        if ws:
            shot("w_" + key, win_crop(ws[-1]))
        else:
            shot("w_" + key + "_NONE")
        return 1.0
    s_shot.__name__ = "shot_" + key
    return s_shot


def make_shot2(key):
    def s_shot2():
        ws = others()
        if ws:
            shot("w_" + key + "_b", win_crop(ws[-1]))
        return 0.5
    return s_shot2


def make_close(key):
    def s_close():
        for w in others():
            try:
                with bpy.context.temp_override(window=w, screen=w.screen):
                    bpy.ops.wm.window_close()
            except Exception as exc:  # noqa: BLE001
                log("close", key, repr(exc))
        return 2.0
    s_close.__name__ = "close_" + key
    return s_close


for _k, _f in WINDOWS:
    step(make_open(_k, _f))
    step(make_shot(_k))
    step(make_shot2(_k))
    step(make_close(_k))


@step
def s_back():
    with ov():
        bpy.ops.fresing.look_use("EXEC_DEFAULT", key="DARK")
    mod("blender.settings_store").sync()
    return 1.0


@step
def s_finish():
    json.dump(STATS, open(os.path.join(OUT, "stats.json"), "w"), indent=1)
    log("done")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_t = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        r = 0.5
    if r == "again":
        if not _t[0]:
            _t[0] = time.time()
        if time.time() - _t[0] < 150:
            return 1.0
    _t[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
