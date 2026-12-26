"""Real-app test, task 0769: Use this set-up on… – one winch and one roller set up by hand, the same ones get it.

On the invented deck (``tests/data/test_same_parts.step``: 4 winches – WINCH 5 with another motor –, 6 deck rollers,
ROLLER 4 turned round), simulated events and the app's own window:
1. WINCH 1's drum and brake and ROLLER 1's joint on the deck cable made as the owner would (``same_setup.set_up_test_model``).
2. A right-click on WINCH 1 opens the Fresing menu with **Use this set-up on…**; its window lists WINCH 2–4 ticked and
   names WINCH 5 as not the same; Return: the drums and brakes are on WINCH 2–4.
3. Ctrl+Z takes them all away in one step; Ctrl+Shift+Z brings them back.
4. The same for the rollers by the button (the window's Make), then a model update to the same file keeps every joint.
Pictures in <out>/ (the window, the menu, the deck with the joints).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ss FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_same_setup.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "samesetup",
    "checks": 13,
    "run": "app",
    "about": ("Real app: Use this set-up on… – the right-click menu, its window with the same winches ticked and the "
              "odd one named, Return puts the drum and brake joints on each, one Ctrl+Z, redo, the rollers too and a "
              "model update that keeps them; task 0787: six support rollers all called SUPPORT.ASM under a carousel at two "
              "radii – the window names them by place, each gets its own ratio (ui_test_same_setup.py)"),
}

import importlib
import math
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_same_setup"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_same_parts.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_same_setup.log"), "w")
RESULTS, S, STEPS = [], {}, []
OP = "fresing.use_setup_on"


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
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
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def step(fn):
    STEPS.append(fn)
    return fn


def ev(t, v, x, y, **kw):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **kw)


def tap(t, xy, **kw):
    ev(t, "PRESS", *xy, **kw)
    ev(t, "RELEASE", *xy, **kw)


def wiggle():
    _win, _area, region = view()
    ev("MOUSEMOVE", "NOTHING", region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def shot_root(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def shot_view(name):
    whole = shot_root("whole_" + name)
    _win, area, _region = view()
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    top = screen_h - (win.y + area.y + area.height)
    subprocess.run(["convert", whole, "-crop", f"{area.width}x{area.height}+{win.x + area.x}+{top}", "+repage",
                    os.path.join(OUT, name)], check=False)


def shot_menu(name):
    whole = shot_root("whole_" + name)
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    x, y = win.x + S["xy"][0], screen_h - (win.y + S["xy"][1])
    subprocess.run(["convert", whole, "-crop", f"640x700+{max(0, x - 460)}+{max(0, y - 300)}", "+repage",
                    os.path.join(OUT, name)], check=False)


def one_window(op_id):
    wins = mod("blender.form_window").windows(op_id)
    return wins[0] if len(wins) == 1 and form_shots.ready(wins[0]) else None


def asm(name, instance):
    build = mod("blender.build")
    return next((o for o in scene().objects if o.get(build.PROP_NAME) == name
                 and o.get(build.PROP_INSTANCE) == instance), None)


def child(top, name):
    build, logic = mod("blender.build"), mod("blender.logic")
    return next(o for o in logic.cached_tree(scene()).descendants(top) if o.get(build.PROP_NAME) == name)


def spot_of(ob):
    """A pixel of the view that shows ``ob`` itself (a ray through it hits it first)."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _win, _area, region = view()
    box = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector([min(p[i] for p in box) for i in range(3)])
    hi = Vector([max(p[i] for p in box) for i in range(3)])
    dg = bpy.context.evaluated_depsgraph_get()
    for fx in (0.5, 0.3, 0.7, 0.15, 0.85):
        for fz in (0.9, 0.7, 0.5, 0.3):
            p = Vector((lo.x + (hi.x - lo.x) * fx, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * fz))
            co = view3d_utils.location_3d_to_region_2d(region, region.data, p)
            if co is None:
                continue
            org = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
            d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
            hit, _p, _n, _i, what, _m = scene().ray_cast(dg, org, d)
            if hit and what == ob:
                return int(region.x + co.x), int(region.y + co.y)
    raise RuntimeError(f"no pixel of the view shows {ob.name}")


def menu_texts():
    cm = mod("blender.context_menu")

    class Rec:
        def __init__(self):
            self.texts = []
            self.operator_context = "EXEC_REGION_WIN"

        def operator(self, _op, text="", **_k):
            self.texts.append(text)

            class P:
                pass
            return P()

        def separator(self, **_k):
            pass

        def label(self, text="", **_k):
            self.texts.append(text)

        def menu(self, *_a, text="", **_k):
            self.texts.append(text)

        def __getattr__(self, _n):
            return lambda *a, **k: self
    rec = Rec()
    try:
        with override():
            cm._draw(type("Menu", (), {"layout": rec})(), bpy.context)
    except Exception as exc:  # noqa: BLE001
        log("menu recorder:", repr(exc))
    return rec.texts


def names():
    return sorted(j.name for j in scene().fresing.joints)


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    folder = os.path.join(OUT, "deck é")
    os.makedirs(folder, exist_ok=True)
    S["file"] = os.path.join(folder, "deck.step")
    shutil.copy(MODEL, S["file"])
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, area, _region = view()
    tap("ESC", (area.x + 30, area.y + 30))           # the splash swallows keys
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["file"], quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    st = mod("blender.same_setup").set_up_test_model(scene())
    S["st"] = {k: (v.name if hasattr(v, "name") else v) for k, v in st.items()}
    with override():
        bpy.ops.ed.undo_push(message="Set up by hand")
    from mathutils import Euler, Vector
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(50), 0.0, math.radians(-8))).to_quaternion()
    rv3d.view_location = Vector((11.5, 4.5, 0.4))
    rv3d.view_distance = 55.0                        # the deck's 26 m across a side panel's width of view
    sp = area.spaces.active
    sp.shading.type = "SOLID"
    sp.shading.color_type = "MATERIAL"
    redraw()
    return 1.5


@step
def s_focus():
    _win, _area, region = view()                  # the first click into a region only focuses it (CLAUDE.md 8)
    xy = (region.x + region.width // 2, region.y + region.height - 6)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("LEFTMOUSE", xy)
    return 0.6


@step
def s_right_click():
    drum = child(bpy.data.objects[S["st"]["winch"]], "WINCH DRUM")
    xy = spot_of(drum)
    S["xy"] = xy
    log("right-click at", xy)
    S["drawn"] = mod("blender.context_menu").DRAWN[0]
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("RIGHTMOUSE", xy)
    return 0.6


@step
def s_menu():
    cm = mod("blender.context_menu")
    check("a right-click on WINCH 1 opens the Fresing menu", cm.DRAWN[0] > S["drawn"], f"{cm.DRAWN[0]} {S['drawn']}")
    shot_menu("menu_use_setup_on.png")
    texts = menu_texts()
    check("... with Use this set-up on…", "Use this set-up on…" in texts, str(texts))
    S["target"] = cm.HIT["target"]
    tap("ESC", S["xy"])
    return 0.8


@step
def s_open():
    with override():
        res = bpy.ops.fresing.use_setup_on("INVOKE_DEFAULT", True, source=S["target"])
    log("invoke:", res, "source", S["target"])
    S["t"] = time.time()
    return 1.5


@step
def s_window():
    win = one_window(OP)
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("Use this set-up on… opens its window", win is not None)
    rows = bpy.context.window_manager.fresing_same
    labels = [r.label for r in rows]
    check("... the same winches listed, all ticked", labels == ["WINCH 2", "WINCH 3", "WINCH 4"]
          and all(r.use for r in rows), str(labels))
    fw = mod("blender.form_window").data(OP)
    lines = getattr(fw, "lines", "") if fw is not None else ""
    check("... WINCH 5 named as not the same", "WINCH 5" in lines and "WINCH MOTOR" in lines, lines)
    if win is None:
        return 0.5
    S["before"] = names()
    form_shots.crop(shot_root("whole_window.png"), win, os.path.join(OUT, "window_use_setup_on.png"))
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 2.0


@step
def s_made():
    want = {f"Drum (WINCH {k})" for k in (2, 3, 4)} | {f"Brake (WINCH {k})" for k in (2, 3, 4)}
    if not want <= set(names()) and time.time() - S["t"] < 30:
        wiggle()
        return "again"
    check("Return: the drum and brake joints are on WINCH 2, 3 and 4", want <= set(names()), str(names()))
    S["made"] = names()
    shot_view("view_winches_set_up.png")
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 1.5


@step
def s_undone():
    check("one Ctrl+Z takes them all away", names() == S["before"], str(names()))
    tap("Z", S["xy"], ctrl=True, shift=True)
    return 1.5


@step
def s_redone():
    check("Ctrl+Shift+Z brings them back", names() == S["made"], str(names()))
    src = bpy.data.objects[S["st"]["roller"]]
    with override():
        mod("blender.ops_copy").fill_same(bpy.context, src)
        res = bpy.ops.fresing.use_setup_on("EXEC_DEFAULT", True, source=src.name)
    check("Make for ROLLER 1: the five other rollers turn with the deck cable",
          res == {"FINISHED"} and sum(1 for n in names() if n.startswith("Roller (ROLLER")) == 5, str(names()))
    S["joints"] = names()
    root = mod("blender.build").model_roots(scene())[0]
    with override():
        res = bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=S["file"], quality="draft",
                                          update_root=root.name)
    log("update:", res)
    S["t"] = time.time()
    return 3.0


@step
def s_updated():
    joints, build = mod("blender.joints"), mod("blender.build")
    s = scene().fresing
    j = s.joints.get("Drum (WINCH 4)")
    ok = j is not None and joints.is_valid(j) and [o.get(build.PROP_NAME) for o in joints.members(j)] == ["WINCH DRUM"]
    if not ok and time.time() - S["t"] < 60:
        wiggle()
        return "again"
    check("a model update keeps every joint put on, on its own parts", ok and names() == S["joints"], str(names()))
    shot_view("view_after_update.png")
    S["support"], S["carousel"], S["support_joint"] = S["st"]["support"], S["st"]["carousel"], S["st"]["support_joint"]
    with override():
        res = bpy.ops.fresing.use_setup_on("INVOKE_DEFAULT", True, source=S["support"])
    log("invoke supports:", res)
    S["t"] = time.time()
    return 1.5


@step
def s_support_window():
    """Task 0787: the copies all called SUPPORT.ASM – the window names each by its place."""
    win = one_window(OP)
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    labels = [r.label for r in bpy.context.window_manager.fresing_same]
    check("SUPPORT.ASM ×6: the window names the five others by place", win is not None and len(labels) == 5
          and len(set(labels)) == 5 and all(x.startswith("SUPPORT.ASM – ") for x in labels), str(labels))
    if win is None:
        return 0.5
    form_shots.crop(shot_root("whole_window_supports.png"), win, os.path.join(OUT, "window_supports_by_place.png"))
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 2.0


@step
def s_support_made():
    joints = mod("blender.joints")
    made = [j for j in scene().fresing.joints if j.follows == S["carousel"] and j.name != S["support_joint"]]
    if len(made) < 5 and time.time() - S["t"] < 30:
        wiggle()
        return "again"
    check("Return: five support joints named by place ('Support – row …, no. …')",
          len(made) == 5 and all(j.name.startswith("Support – ") for j in made), str([j.name for j in made]))
    ratios = sorted(round(abs(joints.find(scene(), j.name).couple_ratio), 2) for j in made)
    check("... the two at 2 m keep 16.67, the three at 3.5 m get 29.17", ratios == [16.67, 16.67, 29.17, 29.17, 29.17],
          str(ratios))
    log("support joints:", [(j.name, round(j.couple_ratio, 3)) for j in made])
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
