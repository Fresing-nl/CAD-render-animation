"""Real-app test, task 0549b: the look – Dark · Fresing Light · Follow Windows.

On the test crane: the app starts Dark (Blender's theme, the side panel #303030); Fresing > Look ▸ draws its three
choices; Fresing Light from the menu sets the theme (side panel #C4C4C4, black text – also read back from the side
panel's pixels), Make's icons get dark ink, the Fr mark its colour version, the app colour stays on the buttons;
Ctrl+Z after the switch keeps the look; Settings > Look opens on its tab and Dark from there puts every theme field back;
Follow Windows on Linux is Dark and has its 10 s timer only while picked; the app started again in the same settings
folder with the app template (this script with FR_LOOK_CHILD set) starts in Fresing Light; Dark again at the end (the
next test in this folder starts Dark). Pictures of every step in Fresing Light (2560 px wide) for the report, and the
guide's one Light picture when GUIDE_OUT is set.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 2560 1440 --python tools/ui_test_look.py
Screenshots and ui_test_look.log go to $UITEST_OUT (default ~/fresing_ui_test_look).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "look",
    "checks": 22,
    "run": "app",
    "about": ("Real app: the look (task 0549b) – starts Dark, Fresing > Look ▸ Fresing Light sets the theme (side panel "
              "#C4C4C4 read back from pixels, black text, Make's dark ink, the Fr mark's colour version, the app colour "
              "kept), Ctrl+Z keeps the look, Settings > Look's Dark puts every field back, Follow Windows' timer only "
              "while picked, kept over a restart with the app template (ui_test_look.py)"),
}

import json
import os
import subprocess
import tempfile
import time
import traceback

import bpy

CHILD = os.environ.get("FR_LOOK_CHILD", "")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_look"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
RESULTS = []
S = {}
LOG = None if CHILD else open(os.path.join(OUT, "ui_test_look.log"), "w", encoding="utf-8")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    if LOG:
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


def view3d():
    win = main_win()
    return win, max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)


def override():
    win, area = view3d()
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name, crop=None):
    path = os.path.join(OUT, name + ".png")
    cmd = ["import", "-window", "root"]
    if crop:
        x, y, w, h = (int(v) for v in crop)
        cmd += ["-crop", f"{w}x{h}+{x}+{y}", "+repage"]
    subprocess.run(cmd + [path], check=False)
    return path


def pixels(path):
    import numpy as np
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True).stdout
    w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                   text=True).stdout.split())
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def commonest(path) -> str:
    """The most frequent colour of a picture, "#RRGGBB"."""
    import numpy as np
    px = pixels(path).reshape(-1, 3).astype(np.int32)
    keys = px[:, 0] * 65536 + px[:, 1] * 256 + px[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    v = int(vals[counts.argmax()])
    return f"#{v >> 16:02X}{(v >> 8) & 255:02X}{v & 255:02X}"


def side_crop():
    win, area = view3d()
    sb = next(r for r in area.regions if r.type == "UI")
    return (sb.x, win.height - (sb.y + sb.height), sb.width, sb.height)


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def esc():
    win = main_win()
    win.event_simulate(type="ESC", value="PRESS")
    win.event_simulate(type="ESC", value="RELEASE")


def theme_hex(path):
    obj = bpy.context.preferences.themes[0]
    for part in path.split("."):
        obj = getattr(obj, part)
    return mod("core.colours").hexc(mod("core.colours").rgb(tuple(obj)[:3]))


def look(key):
    with override():
        return bpy.ops.fresing.look_use("EXEC_DEFAULT", key=key)


# ---------------------------------------------------------------------------
# the restarted app (FR_LOOK_CHILD = the file to write what it started with)
# ---------------------------------------------------------------------------

def child_look():
    S["n"] = S.get("n", 0) + 1
    if pkg() is None and S["n"] < 40:
        return 0.5
    data = {"template": bpy.context.preferences.app_template}
    try:
        data.update(choice=mod("blender.modes").choice(), shown=mod("blender.modes").shown(),
                    panel=theme_hex("regions.sidebars.back"), text=theme_hex("user_interface.wcol_regular.text"))
    except Exception as exc:  # noqa: BLE001
        data["error"] = repr(exc)
    with open(CHILD, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    bpy.ops.wm.quit_blender()
    return None


# ---------------------------------------------------------------------------
# the steps
# ---------------------------------------------------------------------------

STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_splash():
    esc()                                               # the splash (its own step: an Esc next to the import ends it)
    return 1.0


@step
def s_start():
    check("the extension is on", pkg() is not None)
    sysp = bpy.context.preferences.system
    S["overlap"] = sysp.use_region_overlap
    sysp.use_region_overlap = False
    md = mod("blender.modes")
    check("a new user starts Dark", md.choice() == "DARK" and md.shown() == "DARK"
          and theme_hex("regions.sidebars.back") == "#303030", f"{md.choice()} {theme_hex('regions.sidebars.back')}")
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    _win, area = view3d()
    area.spaces[0].show_region_ui = True
    mod("blender.panels").show_only(["FRESING_PT_joints"])
    redraw()
    return 1.5


@step
def s_dark_shot():
    shot("01_dark_window")
    with override():
        bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing_look")
    return 1.0


@step
def s_menu_shot():
    shot("02_look_menu_dark")
    md = mod("blender.modes")
    check("the menu line says Look: Dark", md.menu_text() == "Look: Dark", md.menu_text())
    esc()
    with override():
        bpy.ops.ed.undo_push(message="before the look")
    return 0.5


@step
def s_light():
    md = mod("blender.modes")
    ac = mod("blender.app_colour")
    S["ink_dark"] = mod("blender.ui_colours").palette().ink
    r = look("FRESING_LIGHT")
    check("Fresing > Look ▸ Fresing Light runs", r == {"FINISHED"}, str(r))
    check("Fresing Light is picked and shown", md.choice() == "FRESING_LIGHT" and md.shown() == "FRESING_LIGHT")
    check("the theme's side panel is #C4C4C4 with black text",
          theme_hex("regions.sidebars.back") == "#C4C4C4" and theme_hex("user_interface.wcol_regular.text") == "#000000",
          f"{theme_hex('regions.sidebars.back')} / {theme_hex('user_interface.wcol_regular.text')}")
    check("the app colour stays on the buttons", ac.theme_colour() == ac.shades().fill,
          f"{ac.theme_colour()} vs {ac.shades().fill}")
    ink = mod("blender.ui_colours").palette().ink
    check("Make's icons get the light ground's ink", ink != S["ink_dark"], f"{S['ink_dark']} -> {ink}")
    check("the Fr mark takes its colour version on the light top bar", mod("blender.ui_topbar")._mark_kind() == "colour",
          mod("blender.ui_topbar")._mark_kind())
    log(f"switch: {md._S['ms']:.2f} ms, {md._S['set']} fields set")
    redraw()
    return 1.5


@step
def s_light_shots():
    shot("03_light_window")
    p = shot("04_light_side_panel", side_crop())
    c = commonest(p)
    check("the side panel's pixels are #C4C4C4", c == "#C4C4C4", c)
    win = main_win()
    shot("05_light_top_bar", (0, 0, min(1400, win.width), 60))
    with override():
        bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing_look")
    return 1.0


@step
def s_light_menu():
    shot("06_look_menu_light")
    esc()
    return 0.5


@step
def s_undo():
    with override():
        bpy.ops.ed.undo()
    md = mod("blender.modes")
    check("Ctrl+Z after the switch keeps Fresing Light",
          md.choice() == "FRESING_LIGHT" and theme_hex("regions.sidebars.back") == "#C4C4C4",
          f"{md.choice()} {theme_hex('regions.sidebars.back')}")
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="colours")
    return 2.0


@step
def s_settings():
    wins = mod("blender.ops_settings").settings_windows()
    p = mod("blender.prefs").get()
    check("Settings opens on the tab Look", bool(wins) and p.settings_tab == "colours",
          getattr(p, "settings_tab", None))
    check("the tab is titled Look", mod("blender.ui_settings").tab("colours")[1] == "Look")
    redraw()
    return 1.5


@step
def s_settings_shot():
    wins = mod("blender.ops_settings").settings_windows()
    if wins:
        w = wins[0]
        root_h = main_win().height
        crop = (w.x, root_h - (w.y + w.height), w.width, w.height)
        path = shot("07_settings_look_light", crop)
        out = os.environ.get("GUIDE_OUT")
        if out:
            dst = os.path.join(out, "look_fresing_light.png")
            subprocess.run(["convert", path, "-gravity", "North", "-crop", f"{w.width}x{min(w.height, 520)}+0+0",
                            "+repage", "-resize", "760x>", dst], check=False)
            log("guide picture", dst)
    else:
        shot("07_settings_look_light")
    return 0.3


@step
def s_dark_from_tab():
    md = mod("blender.modes")
    M = mod("core.modes")
    r = look("DARK")
    check("Dark from Settings > Look runs", r == {"FINISHED"}, str(r))
    check("Dark puts every theme field of the look back", M.changes(md.read_now(), "DARK") == {},
          str(list(M.changes(md.read_now(), "DARK"))[:3]))
    ac = mod("blender.app_colour")
    check("Dark: the app colour still on the buttons", ac.theme_colour() == ac.shades().fill)
    redraw()
    return 1.0


@step
def s_dark_again_shot():
    shot("08_dark_again_window")
    return 0.3


@step
def s_follow():
    md = mod("blender.modes")
    look("FOLLOW")
    check("Follow Windows off Windows is Dark, and its timer runs",
          md.shown() == "DARK" and md.timer_on() and md.menu_text() == "Look: Follow Windows (now: Dark)",
          f"{md.shown()} {md.timer_on()} {md.menu_text()}")
    look("FRESING_LIGHT")
    check("another look ends the Follow Windows timer", not md.timer_on())
    mod("blender.settings_store").sync()
    path = mod("blender.settings_store").path()
    try:
        kept = json.load(open(path, encoding="utf-8"))["settings"].get("look_mode")
    except (OSError, ValueError, KeyError):
        kept = None
    check("the choice is in the user's settings file", kept == "FRESING_LIGHT", f"{path}: {kept}")
    return 0.5


@step
def s_restart():
    out = os.path.join(tempfile.mkdtemp(prefix="fr look "), "child.json")
    env = dict(os.environ, FR_LOOK_CHILD=out, UITEST_OUT=os.path.join(OUT, "restart"))
    t = time.time()
    try:
        subprocess.run([bpy.app.binary_path, "--app-template", "fresing_render", "--enable-event-simulate",
                        "-p", "0", "0", "1280", "900", "--python", os.path.abspath(__file__)], env=env, timeout=240,
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        log("the restarted app did not finish in 240 s")
    try:
        got = json.load(open(out, encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    log(f"restarted app ({time.time() - t:.0f} s):", got)
    check("the restarted app runs with the app template", got.get("template") == "fresing_render", got.get("template"))
    check("after a restart: Fresing Light is picked and on screen",
          got.get("choice") == "FRESING_LIGHT" and got.get("shown") == "FRESING_LIGHT"
          and got.get("panel") == "#C4C4C4" and got.get("text") == "#000000", str(got))
    return 0.3


@step
def s_back():
    """Dark again: the next test in this settings folder starts as a new user would."""
    md = mod("blender.modes")
    look("DARK")
    mod("blender.settings_store").sync()
    check("Dark at the end", md.choice() == "DARK" and theme_hex("regions.sidebars.back") == "#303030")
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    return 1.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 120:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


if CHILD:
    bpy.app.timers.register(child_look, first_interval=4.0, persistent=True)
else:
    bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
