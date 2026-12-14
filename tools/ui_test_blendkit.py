"""Real-app test, Blendkit (task 0511): their OWN add-on, installed at test time from a pinned release of their GitHub
repository (GPL-2.0-or-later – downloaded into a temporary folder, never committed here), works beside the app:

* before it is installed the Source list's line says "Get…" and the operator opens blendkit.com/get-blendkit (the
  browser call is replaced by a recorder – nothing is opened);
* after it is installed the line says "Open", the source "Blendkit (on this PC)" shows and lists what lies in a made-up
  download folder (``XDG_DATA_HOME``), each with the licence its own metadata gives;
* Open shows all of Blender, the 3D view's sidebar and their tab "Blendkit"; their panel classes are registered; Back to
  the Fresing window returns;
* the company switch hides the line.

It needs github.com (their release archive) and nothing else. Install the extension and the app template first (see
ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1920x1080x24" blender --app-template fresing_render \\
        --enable-event-simulate -p 0 0 1920 1080 --python tools/ui_test_blendkit.py
Screenshots and ui_test_blendkit.log go to $UITEST_OUT (default ~/fresing_ui_test_blendkit).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "blendkit",
    "checks": 20,
    "run": "app",
    "about": ("Real app: Blendkit (task 0511) – before their add-on the Source list's line says Get… and opens "
              'blendkit.com/get-blendkit; their pinned release (installed at test time from GitHub, never kept here) is'
              ' on: the line says Open, "Blendkit (on this PC)" lists made-up downloads with the licence from their own'
              " metadata, the company switch hides the line, Open shows Blender's sidebar tab Blendkit and Back to the "
              'Fresing window returns (ui_test_blendkit.py)'),
}

import io
import os
import shutil
import subprocess
import tempfile
import time
import traceback
import urllib.request
import zipfile

import bpy

TAG = "v3.21.9.261203"                      # their release the test installs (a pinned tag, never "latest")
ARCHIVE = f"https://github.com/BlenderKit/BlenderKit/archive/refs/tags/{TAG}.zip"
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_blendkit"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_blendkit.log"), "w")
RESULTS = []
TMP = tempfile.mkdtemp(prefix="fr_blendkit é ")
DATA = os.path.join(TMP, "xdg")
os.environ["XDG_DATA_HOME"] = DATA          # where the app looks for their downloads (their default folder)
S = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail != "" else ""))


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


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


class Lay:
    """A layout that only records what the line draws."""

    def __init__(self):
        self.ops = []

    def row(self, **kw):
        return self

    def label(self, **kw):
        pass

    def operator(self, idname, **kw):
        self.ops.append((idname, kw.get("text", "")))


def line():
    lay = Lay()
    mod("blender.lib_blendkit").draw_line(lay, bpy.context)
    return lay.ops


def _asset(root, sub, folder, name, licence):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    ob.asset_mark()
    ob.asset_data.tags.new(f"license:{licence}")
    if hasattr(ob.asset_data, "license"):
        ob.asset_data.license = licence
    path = os.path.join(root, sub, folder, folder + ".blend")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.data.libraries.write(path, {ob}, path_remap="NONE")
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    if pkg() is None and S.setdefault("t_on", 0) < 30:
        S["t_on"] += 1
        return "again"
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_get():
    L = mod("blender.lib_blendkit")
    opened = []
    L.open_url = opened.append                                       # nothing is opened
    S["opened"] = opened
    check("before their add-on: the line says Get…", line() == [("fresing.blendkit_get", "Get…")], str(line()))
    with override():
        bpy.ops.fresing.blendkit_get()
    check("Get… opens blendkit.com/get-blendkit", opened == ["https://blendkit.com/get-blendkit"], str(opened))
    check("Open is not offered yet", not bpy.ops.fresing.blendkit_open.poll())
    check("the source is not listed yet", "blendkit" not in [k for k, _ in mod("blender.libraries").picker_sources()])
    return 0.5


@step
def s_download():
    try:
        data = urllib.request.urlopen(urllib.request.Request(ARCHIVE, headers={"User-Agent": "fresing-test"}),
                                      timeout=120).read()
        S["zip"] = data
        check("their pinned release was downloaded", len(data) > 100_000, f"{TAG}, {len(data) // 1024} kB")
    except Exception as exc:  # noqa: BLE001
        check("their pinned release was downloaded", False, f"{type(exc).__name__}: {exc}")
    return 0.2


@step
def s_install():
    data = S.get("zip")
    if not data:
        check("their add-on is installed", False, "no archive")
        return 0.2
    src = os.path.join(TMP, "src")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(src)
    root = os.path.join(src, os.listdir(src)[0])
    zpath = os.path.join(TMP, "blenderkit-" + TAG + ".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:          # their manifest at the zip's top, as Blender wants
        for d, _dirs, files in os.walk(root):
            for f in files:
                full = os.path.join(d, f)
                z.write(full, os.path.relpath(full, root))
    try:
        with override():
            bpy.ops.extensions.package_install_files(filepath=zpath, repo="user_default", enable_on_install=True,
                                                     overwrite=True)
    except Exception as exc:  # noqa: BLE001
        log("package_install_files:", exc)
    L = mod("blender.lib_blendkit")
    if not L.installed():                       # the repository was not there: put the add-on in its folder by hand
        try:
            import addon_utils
            repo = os.path.join(bpy.utils.user_resource("EXTENSIONS"), "user_default")
            os.makedirs(repo, exist_ok=True)
            shutil.copytree(root, os.path.join(repo, "blenderkit"), dirs_exist_ok=True)
            addon_utils.modules(refresh=True)
            addon_utils.enable("bl_ext.user_default.blenderkit", default_set=True, persistent=True)
        except Exception as exc:  # noqa: BLE001
            log("by hand:", exc)
    S["t_in"] = time.time()
    return 1.0


@step
def s_installed():
    L = mod("blender.lib_blendkit")
    if not L.enabled() and time.time() - S.get("t_in", 0) < 40:
        redraw()
        return "again"
    check("their add-on is installed and on", L.installed() and L.enabled(), L.module_name())
    check("their panel is registered", hasattr(bpy.types, "VIEW3D_PT_blenderkit_model_properties"))
    return 0.5


@step
def s_listed():
    L = mod("blender.lib_blendkit")
    root = os.path.join(DATA, "blenderkit_data")
    _asset(root, "models", "bench_abc", "Bench", "royalty_free")
    _asset(root, "models", "cone_def", "Cone", "cc_zero")
    check("after it: the line says Open", line() == [("fresing.blendkit_open", "Open")], str(line()))
    check("Open is offered", bpy.ops.fresing.blendkit_open.poll())
    check("the source is listed as Blendkit (on this PC)",
          ("blendkit", "Blendkit (on this PC)") in mod("blender.libraries").picker_sources())
    L.forget()
    L.refresh(force=True, wait=True)
    L.read_all_now()
    got = {i.name: i for i in L.entries("prop")}
    check("their two downloads are listed", set(got) == {"Bench", "Cone"}, str(sorted(got)))
    check("their licences are read: Royalty Free = RF (project only), CC0",
          got["Bench"].badge == "RF" and got["Bench"].may_travel == "no" and got["Cone"].badge == "CC0",
          f"{got['Bench'].licence} / {got['Cone'].licence}" if len(got) == 2 else "")
    return 0.3


@step
def s_company():
    LB = mod("blender.libraries")
    real = LB.policy
    LB.policy = lambda: mod("core.libraries").allowed({"assets": {"online": False}}) | {"rows": []}
    try:
        check("the company switch hides the line", mod("blender.lib_blendkit").allowed() is False)
        lay = Lay()
        LB.draw_extras(lay, bpy.context)
        check("nothing is drawn for it then", lay.ops == [], str(lay.ops))
    finally:
        LB.policy = real
    return 0.3


@step
def s_open():
    quiet = mod("blender.quiet")
    S["was_all"] = quiet.all_shown(bpy.context.scene)
    with override():
        r = bpy.ops.fresing.blendkit_open()
    check("Open runs", r == {"FINISHED"}, str(r))
    return 1.5


@step
def s_opened():
    quiet = mod("blender.quiet")
    check("Open shows all of Blender", quiet.all_shown(bpy.context.scene), f"was {S['was_all']}")
    _win, area, _r = view()
    ui = next((r for r in area.regions if r.type == "UI"), None)
    check("the 3D view's sidebar is open", bool(area.spaces.active.show_region_ui))
    check("their tab Blendkit is the sidebar's tab", ui is not None and ui.active_panel_category == "Blendkit",
          getattr(ui, "active_panel_category", "?"))
    redraw()
    return 1.0


@step
def s_shot():
    shot("blendkit_open")
    return 0.3


@step
def s_back():
    with override():
        bpy.ops.fresing.blender_all()
    return 1.0


@step
def s_backed():
    check("Back to the Fresing window returns", not mod("blender.quiet").all_shown(bpy.context.scene))
    return 0.3


@step
def s_finish():
    shutil.rmtree(TMP, ignore_errors=True)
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
