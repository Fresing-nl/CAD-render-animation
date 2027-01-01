"""Real-app test, task 0873a: the beach of the Surroundings maker's Outdoor tab.

On a 1920 x 1080 screen: the test crane is imported, Fresing > Surroundings maker… opens on Outdoor. **Beach…** opens its
window with the choices; Make beach there makes the beach with the sea in it; Ctrl+Z takes it away whole, redo brings it
back. **In the water** puts the crane in the sea, Ctrl+Z puts it back on its place; **Water level…** opens with the level
that is there. The pictures go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mco xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_coast.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_coast",
    "checks": 10,
    "run": "app",
    "about": ("Real app: a beach (task 0873a) – Beach… in its window, Make beach, Ctrl+Z / redo of the whole, In the water and "
              "back with Ctrl+Z, Water level… in its window (ui_test_maker_coast.py)"),
}

import importlib
import json
import os
import subprocess
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_coast"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_coast.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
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


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = mwin()
    if w is None:
        w = win0()
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or mwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y, **mods)


def click(x, y, **mods):
    move(x, y, **mods)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(t, **mods):
    x, y = view_middle()
    ev(t, "PRESS", x, y, **mods)
    ev(t, "RELEASE", x, y, **mods)


def view_middle():
    a = MW().area_of(mwin())
    r = region(a)
    return r.x + r.width * 0.5, r.y + r.height * 0.5


def shot(name):
    redraw()
    for w in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", name)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


def crop_window(path):
    """The maker window's part of a whole-screen picture (as the guide shows it)."""
    w = mwin()
    if w is None or not os.path.isfile(path):
        return path
    H = win0().height
    out = path[:-4] + "_window.png"
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage", out],
                   check=False)
    return out


def MC():
    return mod("blender.maker_coast")


def MT():
    return mod("blender.maker_terrain")


def FW():
    return mod("blender.form_window")


def root():
    return mod("blender.build").model_roots(bpy.context.scene)[0]


def water():
    bpy.context.view_layer.update()
    return mod("blender.surroundings").waterline(bpy.context.scene)


# --------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(bpy.context.scene)
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    return "again" if bpy.context.scene.fresing.model_count == 0 else 0.8


@step
def s_open():
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.3


@step
def s_form():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    bpy.context.scene.fresing.maker.tab = "OUTDOOR"
    S["bg"] = bpy.context.scene.fresing.background
    S["at"] = tuple(root().matrix_world.translation)
    with ov():
        bpy.ops.fresing.coast_make("INVOKE_DEFAULT")
    return 1.5


@step
def s_form_seen():
    wins = FW().windows("fresing.coast_make")
    if not wins:
        return "again"
    check("Beach… opens a window of its own", len(wins) == 1)
    S["path"] = shot("0873a_form")
    w = wins[0]
    cls = FW().op_class("fresing.coast_make")
    got = set()

    class Lay:                                                # what the form's draw asks for, on the window's own values
        _layout_like = True
        active = True

        def prop(self, d, name, **kw):
            got.add(d.bl_rna.properties[name].identifier)

        def label(self, **kw):
            pass

        def row(self, **kw):
            return self
        column = row
    try:
        cls.draw(FW()._Self(cls, FW().data("fresing.coast_make"), Lay(), {}), bpy.context)
        said = ""
    except Exception as exc:
        said = str(exc)
    check("the window draws every choice, the lengths in metres", not said and len(got) == 14
          and {"width_u", "sea_u", "land_u", "along_u", "level_u"} <= got, said or str(sorted(got)))
    with bpy.context.temp_override(window=w, screen=w.screen):
        log("Make beach", FW().press_ok("fresing.coast_make", bpy.context))
    return 2.0


@step
def s_made():
    sc = bpy.context.scene
    c = MC().current(sc)
    if c is None:
        return "again"
    check("Make beach makes the beach of the window's choices", c.dunes == "LOW" and c.bars == 2 and MT().current(sc) is not None)
    check("the sea stands at the chosen level", abs(water() - c.world()) < 2e-3, f"{water():.3f}")
    check("the crane stayed where it was", max(abs(a - b) for a, b in zip(root().matrix_world.translation, S["at"])) < 1e-4)
    S["n"] = len(MT().tiles(sc))
    return 1.0


@step
def s_page():
    crop_window(shot("0873a_page"))
    key("Z", ctrl=True)
    return 2.0


@step
def s_undone():
    sc = bpy.context.scene
    if MT().current(sc) is not None:
        return "again"
    check("one Ctrl+Z takes the whole beach away", MC().beyond_object(sc) is None and sc.fresing.background == S["bg"])
    key("Z", ctrl=True, shift=True)
    return 2.0


@step
def s_redone():
    sc = bpy.context.scene
    if MT().current(sc) is None:
        return "again"
    ob = MC().beyond_object(sc)
    check("redo brings it back whole", len(MT().tiles(sc)) == S["n"] and ob is not None and len(ob.data.polygons) > 1000
          and MC().current(sc) is not None)
    with ov():
        bpy.ops.fresing.coast_machine("EXEC_DEFAULT", True, where="IN_WATER")
    return 1.5


@step
def s_in_water():
    sc = bpy.context.scene
    c = MC().current(sc)
    z = root().matrix_world.translation.z
    check("In the water: the crane stands in the sea and the sea stays", z < c.world() - 0.5 and abs(water() - c.world()) < 2e-3,
          f"crane {z:.2f}, sea {water():.2f}")
    crop_window(shot("0873a_in_water"))
    key("Z", ctrl=True)
    return 2.0


@step
def s_back():
    p = root().matrix_world.translation
    if max(abs(a - b) for a, b in zip(p, S["at"])) > 1e-3:
        return "again"
    c = MC().current(bpy.context.scene)
    check("Ctrl+Z puts the crane back, the sea where it was", abs(water() - c.world()) < 2e-3)
    with ov():
        bpy.ops.fresing.coast_water("INVOKE_DEFAULT")
    return 1.5


@step
def s_water_form():
    wins = FW().windows("fresing.coast_water")
    if not wins:
        return "again"
    check("Water level… opens a window of its own", len(wins) == 1)
    shot("0873a_water")
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_maker_coast.json"), "w"), indent=1, default=str)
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
        if S["again"] < 80:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
