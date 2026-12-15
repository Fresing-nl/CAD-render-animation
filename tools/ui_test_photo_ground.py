"""Real-app test, task 0632: a ground swatch takes a photo ground from the Assets window.

On a 1920 x 1080 screen: the test crane is imported; Fresing > Surroundings maker… opens on the Outdoor tab; Make terrain
(Small); a made-up texture of Mine (colour, roughness, height pictures – no download) is written in a test folder; then:

* the swatch Gravel's **Pick…** opens the Assets window on Materials with the swatch as its target;
* **Use for Gravel (ground)** gives the swatch the texture: its name and colour follow, its kind stays Gravel, the
  terrain's material draws the photo;
* **Ctrl+Z** brings the gravel look back, **Ctrl+Shift+Z** the photo again;
* **App look** gives Gravel back, Ctrl+Z the photo again;
* closing the Assets window forgets the target;
* saved and opened again with the texture's folder deleted: the photo still draws (its pictures are in the project).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/pg xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_photo_ground.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "photo_ground",
    "checks": 12,
    "run": "app",
    "about": ("Real app: a ground swatch takes a photo ground (task 0632) – Pick… opens the Assets window on Materials "
              "for the swatch, Use for Gravel (ground) with a made-up texture of Mine, Ctrl+Z / Ctrl+Shift+Z, App look, "
              "the window's target forgotten when it closes, save and reopen with the texture's folder gone "
              "(ui_test_photo_ground.py)"),
}

import importlib
import json
import math
import os
import subprocess
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_photo_ground"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_photo_ground.log"), "w")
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


def MP():
    return mod("blender.maker_plan")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS", w=None):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = w or mwin()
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


def move(x, y, w=None):
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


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


def MT():
    return mod("blender.maker_terrain")


def MM():
    return mod("blender.maker_map")


def crop_window(path, name):
    """The maker window cut out of the whole screen, for the guide (docs/img/<name>.png, 256 colours)."""
    w = mwin()
    if w is None:
        return
    out = os.path.join(IMG, name + "_window.png")
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, 1080 - w.y - w.height)}",
                    "+repage", "-colors", "256", out], check=False)
    log("window picture", out)


def view_xy(p, z=None):
    """A ground point (x, y) – on the terrain – in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    t = MT().current(bpy.context.scene)
    zz = float(t.height(p[0], p[1])) if z is None else z
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], zz)))
    return r.x + q.x, r.y + q.y


def drag(points):
    """Press at the first point, move through the others, release at the last (each its own event)."""
    xy = [view_xy(p) for p in points]
    move(*xy[0])
    ev("LEFTMOUSE", "PRESS", *xy[0])
    for q in xy[1:]:
        move(*q)
    ev("LEFTMOUSE", "RELEASE", *xy[-1])


def esc(at):
    ev("ESC", "PRESS", *at)
    ev("ESC", "RELEASE", *at)


def main_undo():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        bpy.ops.ed.undo()


# --------------------------------------------------------------------------------------------------------------------

def slot1():
    t = MT().current(bpy.context.scene)
    return t.slots[1] if t is not None else None


def drawn1():
    tiles = MT().tiles(bpy.context.scene)
    if not tiles:
        return ""
    return mod("blender.ground_looks").slot_groups(tiles[0].data.materials[0])[1]


def main_redo():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        bpy.ops.ed.redo()


def mat_windows():
    return mod("blender.ops_material_picker").materials_windows()


@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(bpy.context.scene)
    S["tmp"] = tempfile.mkdtemp(prefix="photo ground é ")
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))
    with ov():
        r = bpy.ops.fresing.import_step(filepath=data, quality="draft")
    log("import", data, r)
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    return 0.5


@step
def s_terrain():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    sc.fresing.maker.outdoor.size = "SMALL"
    sc.fresing.maker.mode = "MORE"
    with ov():
        r = bpy.ops.fresing.terrain_make("EXEC_DEFAULT", True)
    sc.fresing.maker.outdoor.slot = 1
    S["entry"] = mod("blender.ground_photo").make_test_texture(os.path.join(S["tmp"], "work"))
    S["gravel_colour"] = tuple(MT().slot_colour(sc, 1))
    check("Make terrain, a made-up texture of Mine", r == {"FINISHED"} and MT().current(sc) is not None
          and S["entry"].ok and S["entry"].is_blend, str(S["entry"].problems))
    bpy.ops.ed.undo_push(message="Ready")
    return 0.8


@step
def s_pick():
    with ov():
        r = bpy.ops.fresing.materials("INVOKE_DEFAULT", tab="MATERIALS", target="terrain:1")
    log("Pick…", r)
    return 1.0


@step
def s_window():
    if not mat_windows():
        return "again"
    st = mod("blender.ui_material_picker").state(bpy.context)
    check("Pick… opens the Assets window on Materials for the swatch", st.tab == "MATERIALS"
          and mod("blender.ui_material_picker").ground_target(bpy.context) == 1, f"{st.tab} {st.target!r}")
    st.picked = S["entry"].key
    redraw()
    return 1.0


@step
def s_use():
    w = mat_windows()[0]
    path = shot("assets_for_ground")
    S["shot"] = path
    a = w.screen.areas[0]
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        r = bpy.ops.fresing.mat_use("EXEC_DEFAULT", True, key=S["entry"].key)
    s = slot1()
    gp = mod("blender.ground_photo")
    check("Use for Gravel (ground): the swatch takes the texture's name, its kind stays Gravel",
          r == {"FINISHED"} and s.look == S["entry"].key and s.name == gp.TEST_NAME and s.kind == "gravel",
          f"{r} {s}")
    check("the terrain draws the photo on the swatch; its colour follows", drawn1() == S["entry"].key
          and tuple(MT().slot_colour(bpy.context.scene, 1)) != S["gravel_colour"], drawn1())
    return 1.0


@step
def s_undo():
    main_undo()
    return 1.0


@step
def s_undo2():
    s = slot1()
    check("Ctrl+Z: the gravel look and name back", s is not None and s.look == "ground:gravel" and s.name == "Gravel"
          and drawn1() == "ground:gravel", f"{s}")
    main_redo()
    return 1.0


@step
def s_redo():
    s = slot1()
    check("Ctrl+Shift+Z: the photo again", s is not None and s.look == S["entry"].key and drawn1() == s.look, f"{s}")
    with ov():
        r = bpy.ops.fresing.terrain_app_look("EXEC_DEFAULT", True, index=1)
    s = slot1()
    check("App look: Gravel's own look and name back", r == {"FINISHED"} and s.look == "ground:gravel"
          and s.name == "Gravel", f"{s}")
    return 0.8


@step
def s_undo_app():
    main_undo()
    return 1.0


@step
def s_undo_app2():
    s = slot1()
    check("Ctrl+Z after App look: the photo again", s is not None and s.look == S["entry"].key
          and drawn1() == s.look, f"{s}")
    with ov():
        bpy.ops.fresing.materials_close("EXEC_DEFAULT")
    return 1.0


@step
def s_closed():
    if mat_windows():
        return "again"
    st = mod("blender.ui_material_picker").state(bpy.context)
    check("closing the Assets window forgets the swatch", st.target == "", repr(st.target))
    S["blend"] = os.path.join(S["tmp"], "photo ground project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=S["blend"])
    import shutil
    shutil.rmtree(os.path.join(S["tmp"], "work"), ignore_errors=True)
    bpy.ops.wm.open_mainfile(filepath=S["blend"])
    return 2.0


@step
def s_reopened():
    sc = bpy.context.scene
    s = slot1()
    ng = mod("blender.ground_photo").group(sc, S["entry"].key)
    check("saved and opened with the texture's folder gone: the swatch still draws its photo", s is not None
          and s.look == S["entry"].key and drawn1() == s.look and ng is not None
          and all(n.image is not None and n.image.packed_file is not None
                  for n in ng.nodes if n.bl_idname == "ShaderNodeTexImage"), f"{s}")
    check("the travel check lists the photo ground once", sum(
        1 for attr, _k, idb, _st in mod("blender.travel_check").stamped(sc) if attr == "node_groups"
        and idb == ng) == 1)
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_photo_ground.json"), "w"), indent=1,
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
        if S["again"] < 80:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
