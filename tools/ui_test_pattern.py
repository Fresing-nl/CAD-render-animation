"""Real-app test, task 0798: Pattern… – copies of the test crane in a row, by the window, the arrows and clicks in the view.

1. A right-click on the crane opens the Fresing menu with **Pattern…**; its window opens, the view shows the outlines.
2. The number's and the distance's arrows dragged with the mouse change the window's values; a click on an outline with
   **Leave out by clicking** leaves that copy out.
3. Return makes light copies; one Ctrl+Z takes them away, Ctrl+Shift+Z brings them back.
4. A left click on a light copy picks that copy (not the original); its right-click menu makes it a working copy.
5. The original moved: the light copies move along, Ctrl+Z puts all back. Change… opens the window with the pattern's values.
6. Draw: a line by clicks on the floor, Enter – copies along it.
Pictures in <out>/.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/pt FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_pattern.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "pattern",
    "checks": 18,
    "run": "app",
    "about": ("Real app: Pattern… – the right-click menu, the window with its outlines, number and distance dragged by "
              "their arrows, a copy left out by a click, Return, one Ctrl+Z, redo, a click on a light copy, that one made "
              "a working copy, the original moved, Change…, a line drawn by clicks (ui_test_pattern.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_pattern"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_pattern.log"), "w")
RESULTS, S, STEPS = [], {}, []
OP = "fresing.pattern"
GAP = 14.0                                       # metres between the cranes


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


def px(p):
    """The pixel (window coordinates) of a world point in the main view."""
    from bpy_extras import view3d_utils
    _win, _area, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, p)
    return int(region.x + co.x), int(region.y + co.y)


def form():
    return mod("blender.ops_pattern").form()


def pat(i=-1):
    pats = scene().fresing.patterns
    return pats[i] if len(pats) else None


def tally(i=-1):
    p = pat(i)
    return mod("blender.pattern").tally(p) if p is not None else None


def root():
    return bpy.data.objects[S["root"]]


def arrow(name):
    """(pixel of the arrow's tip, a pixel ``GAP`` metres further on) of one of the view's arrows."""
    ui = mod("blender.ui_pattern")
    d = form()
    p, v = ui.handles(d)[name]
    a, b = px(p), px(p + v * GAP)
    far = math.dist(a, b)
    k = 0.8 * 75 * bpy.context.preferences.system.ui_scale * ui.ARROW_LENGTH / far        # on the arrow's shaft
    dx, dy = b[0] - a[0], b[1] - a[1]
    tip = int(a[0] + dx * k), int(a[1] + dy * k)
    return tip, (tip[0] + dx, tip[1] + dy)


def drag_from(a, b):
    """A press on ``a``, moves to ``b``, a release: one event per timer step (they are only queued)."""
    ev("MOUSEMOVE", "NOTHING", *a)
    ev("MOUSEMOVE", "NOTHING", a[0] + 1, a[1])
    ev("MOUSEMOVE", "NOTHING", *a)
    S["drag"] = [(a[0] + (b[0] - a[0]) * i // 6, a[1] + (b[1] - a[1]) * i // 6) for i in range(1, 7)]
    S["from"] = a


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    folder = os.path.join(OUT, "crane é")
    os.makedirs(folder, exist_ok=True)
    S["file"] = os.path.join(folder, "crane.step")
    shutil.copy(os.path.join(DATA, "test_crane_a.step"), S["file"])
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
    from mathutils import Euler, Vector
    S["root"] = mod("blender.build").model_roots(scene())[0].name
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((math.radians(62), 0.0, math.radians(12))).to_quaternion()
    rv3d.view_location = Vector((GAP * 1.6, 0.0, 2.0))
    rv3d.view_distance = 75.0
    sp = area.spaces.active
    sp.shading.type = "SOLID"
    sp.shading.color_type = "MATERIAL"
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    redraw()
    return 1.5


@step
def s_focus():
    _win, _area, region = view()                  # the first click into a region only focuses it (CLAUDE.md 8)
    xy = (region.x + region.width // 2, region.y + region.height - 6)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("LEFTMOUSE", xy)
    return 0.6


def a_spot(ob_root, move=(0.0, 0.0, 0.0)):
    """A pixel where the crane (or, ``move`` further, a copy of it) is met by the app's own ray."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    build, logic, hover = mod("blender.build"), mod("blender.logic"), mod("blender.hover")
    _win, _area, region = view()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = [o for o in logic.cached_tree(scene()).members(ob_root) if o.type == "MESH" and o.visible_get()]
    names = {o.name for o in parts}
    if any(move):
        names = {c.ob.name for p in scene().fresing.patterns for c in p.copies if c.ob is not None}
    for o in sorted(parts, key=lambda o: -max(o.dimensions)):
        box = [logic.world(o) @ Vector(c) for c in o.bound_box]
        mid = sum(box, Vector()) / 8 + Vector(move)
        for p in [mid] + [mid + (b + Vector(move) - mid) * 0.6 for b in box]:
            co = view3d_utils.location_3d_to_region_2d(region, region.data, p)
            if co is None:
                continue
            got = hover.ray(scene(), dg, view3d_utils.region_2d_to_origin_3d(region, region.data, co),
                            view3d_utils.region_2d_to_vector_3d(region, region.data, co))
            if got[0] and got[4].name in names and got[4].get(build.PROP_KIND, "x"):
                return int(region.x + co.x), int(region.y + co.y)
    raise RuntimeError("the crane is not in the view")


@step
def s_right_click():
    S["xy"] = a_spot(root())
    S["drawn"] = mod("blender.context_menu").DRAWN[0]
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("RIGHTMOUSE", S["xy"])
    return 0.6


@step
def s_menu():
    cm = mod("blender.context_menu")
    texts = menu_texts()
    check("a right-click on the crane: the menu has Pattern…", cm.DRAWN[0] > S["drawn"] and "Pattern…" in texts,
          str(texts))
    tap("ESC", S["xy"])
    return 0.8


@step
def s_open():
    with override():
        res = bpy.ops.fresing.pattern("INVOKE_DEFAULT", True, source=S["root"])
    log("invoke:", res)
    S["t"] = time.time()
    return 1.5


@step
def s_window():
    win = one_window(OP)
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("Pattern… opens its window", win is not None)
    d = form()
    d.layout, d.measure, d.kind, d.count, d.dist, d.axis = "ROW", "MIDDLES", "LIGHT", 3, GAP, "X"
    S["ui0"] = mod("blender.ui_pattern")._DRAW["drawn"]
    wiggle()
    redraw()
    return 1.5


@step
def s_outlines():
    ui = mod("blender.ui_pattern")
    check("the view draws the outlines while the window is open", ui._DRAW["drawn"] > S["ui0"]
          and len(ui._DRAW["lines"]["boxes"]) == 2 * 24, f"{ui._DRAW['drawn']} {S['ui0']}")
    form_shots.crop(shot_root("whole_window.png"), one_window(OP), os.path.join(OUT, "window_pattern.png"))
    drag_from(*arrow("count"))
    return 0.6


@step
def s_drag_press():
    ev("LEFTMOUSE", "PRESS", *S["from"])
    return 0.4


@step
def s_drag_move():
    if S["drag"]:
        ev("MOUSEMOVE", "NOTHING", *S["drag"].pop(0))
        return "again"
    ev("LEFTMOUSE", "RELEASE", *S.get("end", S["from"]))
    return 0.8


@step
def s_number_dragged():
    check("the number arrow one distance further: 4 cranes", form().count == 4, f"{form().count} at {form().dist}")
    form().count = 4
    S["dist"] = form().dist
    redraw()
    return 0.8


@step
def s_dist_drag():
    a, b = arrow("dist")
    drag_from(a, (a[0] + (b[0] - a[0]) // 7, a[1] + (b[1] - a[1]) // 7))      # about 2 m
    return 0.6


STEPS.append(s_drag_press)
STEPS.append(s_drag_move)


@step
def s_dist_dragged():
    got = form().dist - S["dist"]
    check("the distance's arrow dragged: about 2 m more", 1.0 < got < 3.0 and form().count == 4, f"{got:.3f}")
    form().dist = GAP
    with override():
        bpy.ops.fresing.pattern_leave_out("INVOKE_DEFAULT")
    return 0.8


@step
def s_out_click():
    from mathutils import Vector
    d = form()
    S["xy"] = px(Vector(d.foot) + Vector((2 * GAP, 0, d.size[2] * 0.5)))
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("LEFTMOUSE", S["xy"])
    return 0.8


@step
def s_out():
    from mathutils import Vector
    check("Leave out by clicking: a click on an outline", form().out.strip() == "2", form().out)
    shot_view("view_outlines.png")
    # docs/img/window_pattern.jpg: the window beside the row of outlines
    win, x0, y0 = win0(), *px(Vector(form().foot) + Vector((-0.6 * GAP, 0, 0)))
    x1, _y = px(Vector(form().foot) + Vector((3.45 * GAP, 0, 0)))
    form_shots.crop(os.path.join(OUT, "whole_view_outlines.png"), one_window(OP), os.path.join(OUT, "window_out.png"))
    h = int(subprocess.run(["identify", "-format", "%h", os.path.join(OUT, "whole_view_outlines.png")],
                           capture_output=True, text=True).stdout or 1300)
    subprocess.run(["convert", os.path.join(OUT, "window_out.png"), "(", os.path.join(OUT, "whole_view_outlines.png"),
                    "-crop", f"{x1 - x0}x470+{win.x + x0}+{h - win.y - y0 - 250}", "+repage", ")", "-background", "#303030",
                    "-gravity", "north", "+append", "-quality", "88", os.path.join(OUT, "guide_pattern.jpg")], check=False)
    tap("RET", S["xy"])                               # done with the clicks
    return 0.8


@step
def s_make():
    check("... Enter ends it, the window stays", not mod("blender.ops_pattern").PICKING[0] and one_window(OP) is not None)
    form_shots.key(one_window(OP), "RET")
    S["t"] = time.time()
    return 2.0


@step
def s_made():
    if pat() is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("Return makes two light copies, one left out", tally() == {"LIGHT": 2, "WORKING": 0, "OUT": 1}, str(tally()))
    shot_view("view_light_copies.png")
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + 40)
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 1.5


def empties():
    return [o for o in scene().objects if o.get(mod("blender.pattern").TAG)]


@step
def s_undone():
    check("one Ctrl+Z takes the pattern away", pat() is None and not empties(), f"{tally()} {len(empties())}")
    tap("Z", S["xy"], ctrl=True, shift=True)
    return 1.5


@step
def s_redone():
    check("Ctrl+Shift+Z brings it back", tally() == {"LIGHT": 2, "WORKING": 0, "OUT": 1} and len(empties()) == 2,
          f"{tally()} {len(empties())}")
    S["xy"] = a_spot(root(), (GAP, 0.0, 0.0))
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("LEFTMOUSE", S["xy"])
    return 1.0


@step
def s_clicked():
    ob = bpy.context.view_layer.objects.active
    first = pat().copies[0].ob
    check("a left click on a light copy picks that copy", ob == first and first.select_get()
          and len(bpy.context.selected_objects) == 1, f"{ob.name if ob else None} {len(bpy.context.selected_objects)}")
    tap("RIGHTMOUSE", S["xy"])
    return 0.8


@step
def s_copy_menu():
    cm = mod("blender.context_menu")
    texts = menu_texts()
    check("its right-click menu: Make this one a working copy, Change the pattern…",
          "Make this one a working copy" in texts and "Change the pattern…" in texts and "Hide" not in texts, str(texts))
    shot_menu("menu_light_copy.png")
    S["copy"] = cm.HIT["copy"]
    tap("ESC", S["xy"])
    return 0.8


@step
def s_working():
    n = len(scene().fresing.joints)
    S["model0"] = len(mod("blender.build").model_roots(scene()))
    with override():
        bpy.ops.fresing.pattern_working("EXEC_DEFAULT", True, name=S["copy"])
    check("... a working copy with its own parts", tally() == {"LIGHT": 1, "WORKING": 1, "OUT": 1}
          and len(mod("blender.build").model_roots(scene())) == S["model0"] + 1, f"{tally()} joints {n}")
    shot_view("view_one_working.png")
    from mathutils import Matrix
    S["x"] = pat().copies[2].ob.matrix_world.translation.y
    with override():
        place = mod("blender.place")
        place.move(scene(), [root()], Matrix.Translation((0.0, 3.0, 0.0)))
        bpy.ops.ed.undo_push(message="Moved")
    return 1.0


@step
def s_moved():
    y = pat().copies[2].ob.matrix_world.translation.y
    check("the original 3 m on: the light copy too", abs(y - S["x"] - 3.0) < 1e-3, f"{y - S['x']:.4f}")
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + 40)
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 1.5


@step
def s_moved_back():
    y = pat().copies[2].ob.matrix_world.translation.y
    check("Ctrl+Z: both back", abs(y - S["x"]) < 1e-3, f"{y - S['x']:.4f}")
    with override():
        bpy.ops.fresing.pattern("INVOKE_DEFAULT", True, key=pat().key)
    S["t"] = time.time()
    return 1.5


@step
def s_change():
    win = one_window(OP)
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    d = form()
    check("Change… opens with the pattern's values", win is not None and d.count == 4 and abs(d.dist - GAP) < 1e-4
          and d.out.strip() == "2", f"{d.count} {d.dist} {d.out}")
    d.layout, d.measure, d.count = "LINE", "TOTAL", 4
    with override():
        bpy.ops.fresing.pattern_line("INVOKE_DEFAULT", way="DRAW")
    from mathutils import Vector
    S["line"] = [px(Vector(p)) for p in ((0.0, 14.0, 0.0), (20.0, 14.0, 0.0), (34.0, 24.0, 0.0))]
    return 0.8


@step
def s_line_clicks():
    if S["line"]:
        S["xy"] = S["line"].pop(0)
        ev("MOUSEMOVE", "NOTHING", *S["xy"])
        tap("LEFTMOUSE", S["xy"])
        return "again"
    tap("RET", S["xy"])
    return 0.8


@step
def s_line():
    d = form()
    pts = mod("blender.pattern").line_points(d.line)
    check("Draw: three clicks on the floor, Enter", len(pts) == 3 and abs(pts[1][0] - 20.0) < 0.3, str(pts))
    d.out = ""
    redraw()
    return 0.8


@step
def s_line_make():
    shot_view("view_line_outlines.png")
    form_shots.crop(shot_root("whole_line.png"), one_window(OP), os.path.join(OUT, "window_line.png"))
    form_shots.key(one_window(OP), "RET")
    S["t"] = time.time()
    return 2.0


@step
def s_line_made():
    if one_window(OP) is not None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("Return: four copies along the line, the working one kept", tally() == {"LIGHT": 3, "WORKING": 1, "OUT": 0}
          and pat().layout == "LINE", str(tally()))
    shot_view("view_line.png")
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
