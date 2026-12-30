"""Real-app test, task 0546: the Lifting gear window.

The test loads' pump skid (test_loads.step) becomes the load; Lifting gear… opens the window (cards on top, the canvas
and its words on the left, the load's own 3D view on the right) and lays it out – timed. Then with simulated mouse and
keys: 0478 (b)'s set on the skid, a hole lit by hovering, a refused click with its words beside the mouse, four holes
picked by clicks (numbered markers), one Ctrl+Z per point, a click on a node lights its point and a click on a marker
selects its node, Remove, a card from the strip ("Spreader + 4") and a piece snapped in from the gear strip, Put on the
load (the gear drawn, the words), Rigging reads the set (Hang on the hook), Take off, Save to my library and Load a saved
set, a sling round a part (task 0604c: the section lit under the mouse, a click stores the spot, one Ctrl+Z takes it
back, Ctrl+Shift+Z, Put on the load, Take off), the Client view (look only), Close and open again at the same size. Pictures for the owner go to $UITEST_OUT/img
(0546_*: the whole screen, 2560 px, and the window at 100 %).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/gw xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_gear.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "gear",
    "checks": 53,
    "run": "app",
    "about": ('Real app: the Lifting gear window (task 0546) – opened and laid out (timed), a hole lit by hovering, a '
              'refused click with its words, four holes picked by clicks, one Ctrl+Z per point, a marker selects its '
              'node, a node lights its point, Remove, a card, a swivel from the gear strip, Put on the load (the gear '
              'drawn, the words), Take off, Save / Load a saved set, task 0604c: a sling round a part – the section lit '
              'under the mouse, a click stores its spot, Ctrl+Z / Ctrl+Shift+Z, Put on, Take off –, the Client view, '
              'Close and open again (ui_test_gear.py)'),
}

import importlib
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
import steady  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_gear"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_gear.log"), "w")
HERE = os.path.dirname(os.path.abspath(__file__))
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


def GN():
    return mod("blender.gear_nodes")


def GW():
    return mod("blender.gear_window")


def GP():
    return mod("core.gear_points")


def LS():
    return mod("core.lifting_set")


def sets():
    """The test sets (tests/gear_sets.py) on the installed package."""
    if "sets" not in S:
        import types
        src = open(os.path.join(HERE, "..", "tests", "gear_sets.py"), encoding="utf-8").read()
        src = src.replace("from fresing_render.core", f"from {pkg()}.core")
        m = types.ModuleType("gear_sets_app")
        exec(compile(src, "gear_sets.py", "exec"), m.__dict__)
        S["sets"] = m
    return S["sets"]


def win0():
    return bpy.context.window_manager.windows[0]


def gwin():
    return GW().window()


def part(which):
    return GW().parts(gwin())[which]


def main_panels():
    """Task 0690 (0664 row 16): the main window's 3D views' side panels – shown or not, and their widths."""
    out = []
    for a in win0().screen.areas:
        if a.type == "VIEW_3D":
            sp = a.spaces.active
            out.append({"toolbar": bool(sp.show_region_toolbar), "ui": bool(sp.show_region_ui),
                        "tools_w": next((r.width for r in a.regions if r.type == "TOOLS"), 0),
                        "ui_w": next((r.width for r in a.regions if r.type == "UI"), 0), "w": a.width})
    return out


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(a=None, kind="WINDOW", w=None):
    w = w or (gwin() if a is not None else win0())
    if a is None:
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def op(name, area="strip", **kw):
    """A button of the window, pressed as a button would be (its undo step, its poll)."""
    a = part(area) if gwin() is not None else None
    fn = getattr(bpy.ops.fresing, name)
    with ov(a, "TOOLS" if area in ("strip", "words") else "WINDOW"):
        return fn("EXEC_DEFAULT", True, **kw)


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or gwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, w=None, steps=1, frm=None):
    if frm is not None and steps > 1:
        for k in range(1, steps):
            ev("MOUSEMOVE", "NOTHING", frm[0] + (x - frm[0]) * k / steps, frm[1] + (y - frm[1]) * k / steps, w)
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


def key(t, x, y, w=None, **mods):
    move(x, y, w)
    held = [m for m in ("ctrl", "shift", "alt") if mods.get(m)]
    for i, m in enumerate(held):
        ev("LEFT_" + m.upper(), "PRESS", x, y, w, **{h: True for h in held[:i]})
    ev(t, "PRESS", x, y, w, **mods)
    ev(t, "RELEASE", x, y, w, **mods)
    for i, m in reversed(list(enumerate(held))):
        ev("LEFT_" + m.upper(), "RELEASE", x, y, w, **{h: True for h in held[:i]})


def the_load():
    return GW().the_load(bpy.context.scene)


def graph():
    return GN().graph(the_load())


def named(name):
    build = mod("blender.build")
    logic = mod("blender.logic")
    out = []
    for r in build.model_roots(bpy.context.scene):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def hole_xy(ob, k=0):
    """The window point of a round hole's middle in the load's view (where a person would click), or None."""
    from bpy_extras import view3d_utils
    v = part("view")
    r = region(v)
    rays = GW().hole_rays(ob)
    if len(rays) <= k:
        return None
    o, d, _dia = rays[k]
    xy = view3d_utils.location_3d_to_region_2d(r, r.data, o)
    if xy is None:
        return None
    return r.x + xy.x, r.y + xy.y


def holes_seen():
    """The padeyes' holes whose middle a click in the load's view reaches (not behind the motor): [(ob, k, xy)]."""
    from bpy_extras import view3d_utils
    v = part("view")
    r = region(v)
    out = []
    for ob in named("PADEYE"):
        for k in range(len(GW().hole_rays(ob))):
            xy = hole_xy(ob, k)
            if xy is None or not (r.x + 20 < xy[0] < r.x + r.width - 20 and r.y + 20 < xy[1] < r.y + r.height - 20):
                continue
            xy = (int(xy[0]), int(xy[1]))               # a click lands on a whole pixel
            lx, ly = xy[0] - r.x, xy[1] - r.y
            o = view3d_utils.region_2d_to_origin_3d(r, r.data, (lx, ly))
            d = view3d_utils.region_2d_to_vector_3d(r, r.data, (lx, ly))
            h, _why, _nid = GW().look(bpy.context, o, d, the_load())
            if h.part == ob.name and h.kind == "hole":
                out.append((ob, k, xy))
                break
    return out


def aim_view():
    """Turn the load's view (as a person would, with the middle mouse) until every padeye's hole can be clicked."""
    from mathutils import Euler
    v = part("view")
    rv = v.spaces.active.region_3d
    for z in (0.62, 0.30, 0.95, -0.40, 2.6, 3.6):
        for x in (1.18, 1.05, 1.30):
            rv.view_rotation = Euler((x, 0.0, z)).to_quaternion()
            rv.update()                                # the matrices now, not at the next redraw
            v.tag_redraw()
            seen = holes_seen()
            if len(seen) == 4:
                log("view turned to", x, z)
                return seen
    return holes_seen()


def wait_laid():
    return "again" if not GW().W.get("laid") else 0.6


def shot(name, crop="window", area=None, pad=0):
    """The whole screen (2560 px) and a crop at 100 %: the gear window, one of its areas, or a box (x0, y0, x1, y1)."""
    redraw()
    with ov():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    w = gwin() or win0()
    with bpy.context.temp_override(window=w, screen=w.screen):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    try:
        H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout)
    except ValueError:
        H = 1440
    if crop == "window":
        x0, y0, x1, y1 = 0, 0, w.width, w.height
    elif crop == "area":
        x0, y0, x1, y1 = area.x, area.y, area.x + area.width, area.y + area.height
    else:
        x0, y0, x1, y1 = crop
    x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(w.width, x1 + pad), min(w.height, y1 + pad)
    subprocess.run(["convert", path, "-crop", f"{int(x1 - x0)}x{int(y1 - y0)}+{int(w.x + x0)}+{int(H - (w.y + y1))}",
                    "+repage", os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


# --------------------------------------------------------------------------------------------------------------------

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
    S["tmp"] = tempfile.mkdtemp(prefix="gear_")
    bpy.context.scene.fresing.out_folder = S["tmp"]
    mod("blender.ops_make")._kept()["sizes"].pop("gear", None)    # the first open at the window's own size
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_loads.step"))
    w = win0()
    with ov():
        r = bpy.ops.fresing.import_step(filepath=data, quality="draft")
    log("import", data, os.path.isfile(data), r, [o.bl_idname for o in w.modal_operators])
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0 or not named("PADEYE"):
        return "again"
    BL = mod("blender.lifting")
    sc = bpy.context.scene
    ld = BL.new_load(sc, [named("PUMP SKID.ASM")[0]], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 6.0, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    ld2 = BL.new_load(sc, [named("IBC ON PALLET.ASM")[0]], "IBC")
    ld2.mass_mode, ld2.mass_t, ld2.source = "ENTERED", 1.1, "ESTIMATE"
    sc.fresing.lifting.load_index = 0
    bpy.context.view_layer.update()
    mod("blender.panels").open_to("FRESING_PT_lifting_rigging")
    redraw()
    return 0.8


@step
def s_open():
    S["t_open"] = time.perf_counter()
    S["main_before"] = main_panels()
    with ov():
        r = bpy.ops.fresing.gear_window("EXEC_DEFAULT", True)
    check("Lifting gear… opens the window", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_laid():
    if not GW().W.get("laid"):
        w = gwin()
        log("laying out", round(time.perf_counter() - S["t_open"], 2), GW().W.get("tries"),
            len(w.screen.areas) if w else None, mod("blender.editors").settled())
        return "again"
    w = gwin()
    p = GW().parts(w)
    secs = GW().W["layout_s"]
    R["times"]["open_and_layout_s"] = round(secs, 2)
    check("the window is laid out: cards on top, canvas + words on the left, the load's view on the right",
          all(p.values()) and p["canvas"].type == "NODE_EDITOR" and p["view"].x > p["canvas"].x
          and p["strip"].y > p["canvas"].y and p["words"].y < p["canvas"].y, {k: bool(v) for k, v in p.items()})
    y = steady.yard(5, time.perf_counter)                   # task 1022: by the wall, as secs is; a slow machine read 10.24 s
    check("open + layout within 10 s (software drawing under xvfb)", steady.scaled(secs, y) < 10.0,
          f"{steady.scaled(secs, y):.2f} s on the web machine, {secs:.2f} s here")
    S["size"] = (w.width, w.height)
    log("window", w.x, w.y, w.width, w.height, "areas", [(a.type, a.x, a.y, a.width, a.height) for a in w.screen.areas])
    tools = region(p["strip"], "TOOLS")
    check("the cards fill their strip", tools.width >= p["strip"].width - 12, f"{tools.width} of {p['strip'].width}")
    check("the load's view: no toolbar, no header, overlays on", not p["view"].spaces.active.show_region_header
          and p["view"].spaces.active.overlay.show_overlays)
    check("the canvas shows the load", GN().load_of(GN().canvas_tree(make=False)) == the_load())
    GN().set_graph(the_load(), sets().c_0478_b(), "card")
    GN().say("0478 (b): click the four holes on the load, on the right")
    with ov(p["canvas"]):
        bpy.ops.ed.undo_push(message="Set")
    bpy.app.timers.register(lambda: (GN().home(p["canvas"]), None)[1], first_interval=0.05)
    return 1.2


@step
def s_hover():
    c = part("canvas")
    reg = region(c)

    def zoom():
        x0, _ = reg.view2d.region_to_view(0, 0)
        x1, _ = reg.view2d.region_to_view(reg.width, 0)
        return reg.width / max(1e-6, x1 - x0)
    # task 1022: a slow machine was asked before our Home had come (zoom 0.694, one name cut; 0.961 and none 0.1 s later)
    if ui_wait.more("the set fills the canvas, drawn", lambda: zoom() >= 0.9 and GN().STATE.get("names_cut", -1) == 0):
        return "again"
    z = zoom()
    R["canvas_zoom"] = round(z, 3)
    # owner 7 Dec: node words at least as large as the panel's text. The words never shrink below it (zoom floored
    # at 1.0 in draw_pixel); the whole tree of 0478 (b) shows near full size in the window's first size (GitHub's
    # screen gave 0.96, the web machine 1.0)
    words = GN().TEXT * max(1.0, z)
    check("the node words are drawn at the panel's text size or larger, 0478 (b) shown whole at 90 % or more",
          words >= GN().TEXT and z >= 0.9, f"zoom {z:.3f}, words {words:.1f} px at UI scale 1, canvas "
          f"{reg.width} x {reg.height} px")
    check("no node name cut short", GN().STATE.get("names_cut", -1) == 0, GN().STATE.get("names_cut"))
    seen = aim_view()
    S["seen"] = seen
    check("the four padeyes' holes are seen in the load's view", len(seen) == 4, len(seen))
    if not seen:
        return 0.3
    x, y = seen[0][2]
    v = part("view")
    move(x, y, frm=(v.x + v.width // 2, v.y + v.height // 2), steps=4)
    return 0.6


@step
def s_hover2():
    hv = GW().W["hover"]
    ok = hv is not None and hv[0] != "marker" and not hv[1] and hv[0].kind == "hole"
    check("hovering a padeye's hole lights it", ok, str(hv and (getattr(hv[0], 'kind', hv[0]), hv[1])))
    words, bad = GW()._mouse_words()
    check("the words beside the mouse: its Ø and the point it becomes", words.startswith("Hole Ø36") and not bad, words)
    shot("0546_1_window")
    shot("0546_2_strip", "area", part("strip"))
    v = part("view")
    shot("0546_3a_hole_lit", "area", v)
    return 0.3


@step
def s_refuse():
    v = part("view")
    r = region(v)
    from bpy_extras import view3d_utils
    sk = named("PUMP SKID.ASM")[0]
    # the skid's deck plate: a point on its top, away from the padeyes
    pts = [sk.matrix_world @ c for c in [__import__("mathutils").Vector(c) for c in sk.bound_box]]
    import mathutils
    top = max(p.z for p in pts)
    mid = sum(pts, mathutils.Vector()) / len(pts)
    p3 = mathutils.Vector((mid.x + 0.25, mid.y + 0.1, top))
    xy = view3d_utils.location_3d_to_region_2d(r, r.data, p3)
    S["refuse_xy"] = (r.x + xy.x, r.y + xy.y)
    S["before"] = len(the_load().points)
    click(*S["refuse_xy"])
    return 0.5


@step
def s_refuse2():
    W = GW().W
    words, bad = GW()._mouse_words()
    check("a click on a flat face is refused in words beside the mouse", bad and words, words)
    check("… and nothing was picked", len([p for p in the_load().points if p.node]) == 0)
    x, y = S["refuse_xy"]
    v = part("view")
    shot("0546_4_refused", (max(v.x, x - 360), max(v.y, y - 200), min(v.x + v.width, x + 560), min(v.y + v.height,
                                                                                                   y + 160)))
    del W
    return 0.3


@step
def s_pick1():
    x, y = S["seen"][0][2]
    click(x, y)
    return 0.6


@step
def s_pick1b():
    ld = the_load()
    ids = GP().numbered(graph())
    have = GW().taken(ld)
    check("a click on a hole makes lifting point 1", ids and ids[0] in have, GW().W["msg"])
    S["t_undo"] = len(have)
    return 0.3


def fresh(k):
    """The k-th seen hole's window point now (the view may have moved)."""
    ob, j, _xy = S["seen"][k]
    xy = hole_xy(ob, j)
    log("hole", k, ob.name, j, "was", S["seen"][k][2], "now", xy, "msg", GW().W["msg"], "points",
        len(GW().taken(the_load())))
    hv = GW().W["hover"]
    if hv is not None and hv[0] != "marker":
        log("   last hover", hv[0].part, hv[0].kind, hv[0].text, hv[1])
    return (int(xy[0]), int(xy[1])) if xy else xy


@step
def s_pick2():
    x, y = fresh(1)
    click(x, y)                                        # quickly after the first: Blender calls it a double click
    return 0.15


@step
def s_pick3():
    x, y = fresh(2)
    click(x, y)
    return 0.3


@step
def s_pick3b():
    x, y = fresh(3)
    click(x, y)
    return 0.8


@step
def s_pick4():
    fresh(0)
    ld = the_load()
    ids = GP().numbered(graph())
    have = GW().taken(ld)
    check("four clicks: four lifting points, numbered 1 … 4", set(ids) == set(have) and len(ids) == 4, len(have))
    S["four"] = {n: tuple(ld.points[i].co) for n, i in have.items()}
    v = part("view")
    move(v.x + 30, v.y + 30)
    shot("0546_3b_four_points", "area", v)
    key("Z", v.x + 30, v.y + 30, ctrl=True)
    return 0.8


@step
def s_undo():
    have = GW().taken(the_load())
    check("one Ctrl+Z takes one point back", len(have) == 3, len(have))
    v = part("view")
    key("Z", v.x + 30, v.y + 30, ctrl=True, shift=True)
    return 0.8


@step
def s_redo():
    have = GW().taken(the_load())
    check("Ctrl+Shift+Z puts it back", len(have) == 4, len(have))
    # a click on a marker selects its node on the canvas
    v = part("view")
    r = region(v)
    m = sorted(GW().markers(bpy.context, r), key=lambda x: x[1])
    S["markers"] = m
    if m:
        nid, k, (x, y) = m[1]
        S["marker_node"] = nid
        click(r.x + x, r.y + y)
    return 0.5


@step
def s_marker():
    check("a click on marker 2 selects its node on the canvas", GN().selected() == S.get("marker_node"),
          (GN().selected(), S.get("marker_node")))
    check("… and the window says so", GW().W["msg"].startswith("Point 2"), GW().W["msg"])
    # a click on another node on the canvas lights its point
    nid = S["markers"][3][0] if len(S["markers"]) > 3 else None
    S["lit_want"] = nid
    if nid:
        GN().select_node(nid)
        for fn in GN().ON_CLICK:
            fn(nid)
    redraw()
    return 0.5


@step
def s_lit():
    check("a click on a lift-point node lights its point on the load", GW().W["lit"] == S["lit_want"],
          (GW().W["lit"], S["lit_want"]))
    shot("0546_1b_window_four_points")
    r = op("gear_point_remove", "words", node=S["lit_want"])
    check("Remove on a point", r == {"FINISHED"} and S["lit_want"] not in GW().taken(the_load()), str(r))
    return 0.4


@step
def s_mixed_put():
    r = op("gear_put_on")
    words = GW().W["msg"]
    check("0478 (b) – a spreader beside a straight leg: Put on the load says why not, in words",
          r == {"CANCELLED"} and words, words)
    return 0.3


# ----- a card, the gear strip, Put on the load -----------------------------------------------------------------------

@step
def s_card():
    r = op("gear_card", card="hoist")
    check("the card 'Hoist + 2 legs' starts the set (the earlier points go)", r == {"FINISHED"}
          and not GW().taken(the_load()) and any(n["kind"] == "hoist" for n in graph().nodes), str(r))
    return 0.8


def strip_cell(label):
    cv = part("canvas")
    tools = region(cv, "TOOLS")
    f = GN().fac()
    ox, oy = tools.view2d.view_to_region(0.0, 0.0, clip=False)
    cells, _h = GN().strip_cells(tools.width, f)
    for k, x0, y0, x1, y1, p in cells:
        if k == "cell" and p[1] == label:
            return tools.x + (x0 + x1) / 2, tools.y + oy - (y0 + y1) / 2
    return None


@step
def s_strip():
    g = graph()
    hook = next(n["id"] for n in g.nodes if n["kind"] == "hoist")
    S["hook"] = hook
    S["strip_before"] = len(g.nodes)
    cv = part("canvas")
    tools = region(cv, "TOOLS")
    click(tools.x + tools.width // 2, tools.y + tools.height - 4)     # the first click into a region only focuses it
    S["scrolls"] = 0
    return 0.6


@step
def s_strip_scroll():
    cv = part("canvas")
    tools = region(cv, "TOOLS")
    xy = strip_cell("Swivel")
    if xy is not None and xy[1] < tools.y + 60 and S["scrolls"] < 20:
        S["scrolls"] += 1
        x, y = tools.x + tools.width // 2, tools.y + tools.height // 2
        move(x, y)
        ev("WHEELDOWNMOUSE", "PRESS", x, y)
        return "again"
    check("the gear strip shows a swivel", xy is not None, (xy, tools.y, S["scrolls"]))
    GN().select_node(S["hook"])
    S["swivel_xy"] = xy
    return 0.8


@step
def s_strip2():
    if S.get("swivel_xy"):
        click(*S["swivel_xy"])
    return 0.8


@step
def s_strip3():
    g = graph()
    sw = [n["id"] for n in g.nodes if n["kind"] == "swivel"]
    GLm = mod("core.gear_layout")
    check("a click on the strip's swivel snaps it in under the hoist, in between", sw
          and len(g.nodes) == S["strip_before"] + 1 and GLm.kids(g, S["hook"]) == sw and GLm.kids(g, sw[0]),
          GN().STATE["msg"])
    r = op("gear_card", card="spreader")
    check("the card 'Spreader + 4'", r == {"FINISHED"} and any(n["kind"] == "spreader" for n in graph().nodes))
    S["k"] = 0
    return 0.6


@step
def s_strip4():
    if S["k"] < 4:
        x, y = fresh(S["k"])
        click(x, y)
        S["k"] += 1
        return "again"
    return 0.8


@step
def s_put():
    have = GW().taken(the_load())
    check("the spreader's four points picked on the skid", len(have) == 4, len(have))
    # task 0833a: the skid's CoG lies beside the middle, so one 3.15 t drop carries 65 % of it: the set lifts 4.87 t, as the
    # plan says – at 6 t it is red, at 4.5 t amber (before, the window said amber at 6 t)
    op("gear_put_on")
    check("6 t is more than the set carries: red, in words", GW().state_of(the_load()) == "bad"
          and "less than the load's 6.00 t" in GW().put_words(the_load())[0][0], GW().put_words(the_load())[:1])
    the_load().mass_t = 4.5
    check("another mass: the words of the last Put on are old", GW().put_words(the_load()) == [GW().OLD_PUT],
          GW().put_words(the_load())[:1])
    t = time.perf_counter()
    r = op("gear_put_on")
    R["times"]["put_on_s"] = round(time.perf_counter() - t, 2)
    ld = the_load()
    check("Put on the load", r == {"FINISHED"} and GW().state_of(ld) in ("ok", "warn"), (str(r), GW().W["msg"]))
    check("the gear is drawn on the load", len(ld.rig_objects) >= 9, len(ld.rig_objects))
    words = GW().put_words(ld)
    check("the words: the rating first", words and ("t" in words[0][0]), words[:2])
    log("put words", words)
    return 0.6


@step
def s_put_shot():
    v = part("view")
    shot("0546_5_put_on_view", "area", v)
    shot("0546_5b_put_on_window")
    rv = v.spaces.active.region_3d
    S["view_was"] = (rv.view_location.copy(), rv.view_distance)
    ld = the_load()
    # close up on the padeye nearest the eye: its shackle and the leg's end
    eye = rv.view_matrix.inverted().translation
    pts = [GW().world_point(p) for p in ld.points if p.node]
    near = min(pts, key=lambda q: (__import__("mathutils").Vector(tuple(q)) - eye).length)
    rv.view_location = tuple(near)
    rv.view_distance = 0.55
    rv.update()
    v.tag_redraw()
    return 0.6


@step
def s_put_close():
    v = part("view")
    shot("0546_5c_put_on_close", "area", v)
    rv = v.spaces.active.region_3d
    rv.view_location, rv.view_distance = S["view_was"]
    sc = bpy.context.scene
    RG = mod("blender.lifting_rig")
    check("Rigging reads the set", RG.set_of(the_load()) is not None)
    try:
        with ov(w=win0()):
            r = bpy.ops.fresing.lifting_hang("EXEC_DEFAULT", True)
    except (AttributeError, RuntimeError) as exc:
        r = str(exc)
    log("hang", r, the_load().rig_state)
    del sc
    return 0.6


@step
def s_take_off():
    r = op("gear_take_off")
    ld = the_load()
    check("Take off: the drawn gear goes", r == {"FINISHED"} and not len(ld.rig_objects)
          and GW().state_of(ld) == "", str(r))
    return 0.3


@step
def s_save():
    loc = mod("blender.locations")
    lib = loc.save_folder("lifting")
    if lib:
        os.makedirs(lib, exist_ok=True)
        loc.made(lib)
    gear = mod("blender.ops_gear")
    with ov(part("strip"), "TOOLS"):
        r = bpy.ops.fresing.gear_save("EXEC_DEFAULT", True, name="Skid spreader (test)")
    check("Save to my library", r == {"FINISHED"}, str(r))
    mine = [it for it in gear.own_sets(force=True) if it.data.get("name") == "Skid spreader (test)"]
    check("… the set is in the library", bool(mine))
    S["saved"] = mine[0].path if mine else ""
    op("gear_card", card="1 leg")
    return 0.4


@step
def s_load_set():
    r = op("gear_load_set", item=S["saved"]) if S["saved"] else "nothing saved"
    g = graph()
    check("Load a saved set: the spreader set is back", r == {"FINISHED"}
          and any(n["kind"] == "spreader" for n in g.nodes) and len(GP().numbered(g)) == 4, str(r))
    try:
        os.remove(S["saved"])
    except OSError:
        pass
    return 0.4


# ----- task 0604c: a sling round a part ------------------------------------------------------------------------------

def wrap_spot():
    """A window point in the load's view where a click would put sling A's spot (the section under it closed)."""
    from bpy_extras import view3d_utils
    v = part("view")
    r = region(v)
    for fy in (0.5, 0.42, 0.58, 0.35, 0.65, 0.28, 0.72):
        for fx in (0.5, 0.42, 0.58, 0.35, 0.65, 0.28, 0.72, 0.2, 0.8):
            lx, ly = int(r.width * fx), int(r.height * fy)
            o = view3d_utils.region_2d_to_origin_3d(r, r.data, (lx, ly))
            d = view3d_utils.region_2d_to_vector_3d(r, r.data, (lx, ly))
            h, why, nid = GW().look(bpy.context, o, d, the_load())
            if getattr(h, "kind", "") == "wrap" and not why and nid:
                return r.x + lx, r.y + ly, h.part
    return None


@step
def s_wrap_set():
    ld = the_load()
    S["wrap_was"] = ld.get(GN().KEY, "")
    GN().set_graph(ld, LS().round_part_set(1, "round_sling", wll=10.0, length=4.0), "card")
    GW().clear_points(ld)
    GN()._push("Sling round a part (test)")
    redraw()
    return 0.6


@step
def s_wrap_hover():
    got = wrap_spot()
    S["wrap_xy"] = got
    if got is None:
        check("a sling round a part: the section under the mouse is lit", False, "no part of the skid to click")
        return 0.1
    x, y, name = got
    v = part("view")
    move(x, y, frm=(v.x + 30, v.y + 30), steps=4)
    return 0.5


@step
def s_wrap_hover2():
    if S.get("wrap_xy") is None:
        return 0.1
    hv = GW().W["hover"]
    lit = hv is not None and hv[0] != "marker" and getattr(hv[0], "kind", "") == "wrap" and not hv[1] \
        and hv[0].outline is not None
    check("a sling round a part: the section under the mouse is lit", lit,
          (hv[0].part if hv and hv[0] != "marker" else hv, hv[1] if hv else None, round(GW().W["preview_ms"], 1)))
    R["times"]["wrap_preview_ms"] = round(GW().W["preview_ms"], 2)
    shot("0604c_1_section_lit", "area", part("view"))
    x, y, _name = S["wrap_xy"]
    click(x, y)
    return 0.6


@step
def s_wrap_pick():
    if S.get("wrap_xy") is None:
        return 0.1
    ld = the_load()
    check("… a click stores sling A's spot (the load's wraps, not its points)",
          len(GW().wraps_taken(ld)) == 1 and len(ld.points) == 0 and GW().W["msg"].startswith("Sling A: round "),
          (len(GW().wraps_taken(ld)), GW().W["msg"]))
    shot("0604c_2_spot_marker", "area", part("view"))
    v = part("view")
    key("Z", v.x + 30, v.y + 30, ctrl=True)
    return 0.8


@step
def s_wrap_undo():
    if S.get("wrap_xy") is None:
        return 0.1
    check("… one Ctrl+Z takes the spot back", len(GW().wraps_taken(the_load())) == 0, len(the_load().wraps))
    v = part("view")
    key("Z", v.x + 30, v.y + 30, ctrl=True, shift=True)
    return 0.8


@step
def s_wrap_redo():
    if S.get("wrap_xy") is None:
        return 0.1
    ld = the_load()
    check("… Ctrl+Shift+Z puts it back", len(GW().wraps_taken(ld)) == 1, len(ld.wraps))
    t = time.perf_counter()
    r = op("gear_put_on")
    R["times"]["wrap_put_on_s"] = round(time.perf_counter() - t, 2)
    drawn = mod("blender.lifting_wrap").drawn(ld)
    st = GW().state_of(ld)
    check("Put on the load: the sling is drawn round the part (or a red line says why not)",
          r == {"FINISHED"} and (len(drawn) == 1 or st == "bad"), (str(r), len(drawn), st, GW().put_words(ld)[:2]))
    log("wrap put words", GW().put_words(ld))
    return 0.6


@step
def s_wrap_end():
    if S.get("wrap_xy") is not None:
        shot("0604c_3_put_on", "area", part("view"))
        r = op("gear_take_off")
        ld = the_load()
        check("Take off: the sling round the part goes", r == {"FINISHED"}
              and not mod("blender.lifting_wrap").drawn(ld), str(r))
    ld = the_load()
    GN().set_graph(ld, LS().Graph.from_json(S["wrap_was"]), "card")     # the spreader set again, for the steps below
    ld.wraps.clear()
    GN()._push("Spreader set again (test)")
    return 0.4


# ----- the Client view -----------------------------------------------------------------------------------------------

@step
def s_client():
    S["c_before"] = the_load().get(GN().KEY, "")
    S["c_points"] = len(GW().taken(the_load()))
    with ov(w=win0()):
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 1.5


@step
def s_client1():
    lock = mod("blender.lock")
    check("the Client view is on", lock.ON[0])
    redraw()
    ob, k, _xy = S["seen"][0]
    x, y = hole_xy(ob, k)
    click(x, y)
    return 0.8


@step
def s_client2():
    lock = mod("blender.lock")
    check("the Client view: a click on a hole picks nothing", len(GW().taken(the_load())) == S["c_points"]
          and the_load().get(GN().KEY, "") == S["c_before"])
    with ov(part("strip"), "TOOLS"):
        polls = (bpy.ops.fresing.gear_card.poll(), bpy.ops.fresing.gear_put_on.poll(),
                 bpy.ops.fresing.gear_window_close.poll())
    check("… the cards and Put on the load are off, Close works", polls == (False, False, True), polls)
    check("… Lifting gear… and Close are in the lock's list", "fresing.gear_window" in lock.ALLOWED
          and "fresing.gear_window_close" in lock.ALLOWED)
    v = part("view")
    move(v.x + 40, v.y + 40)
    shot("0546_6_client_view")
    with ov(w=win0()):
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Full access")
    return 1.5


@step
def s_client3():
    check("back in Full access", not mod("blender.lock").ON[0])
    return 0.3


# ----- close and open again --------------------------------------------------------------------------------------------

@step
def s_resize():
    w = gwin()
    with bpy.context.temp_override(window=w, screen=w.screen):
        bpy.ops.fresing.gear_window_close("EXEC_DEFAULT", True)
    return 1.0


@step
def s_reopen():
    if ui_wait.more("the window is closed", lambda: gwin() is None):
        return "again"
    check("Close closes the window", gwin() is None)
    return 0.6


@step
def s_reopen0():
    before, after = S["main_before"], main_panels()
    S["side_looks"] = S.get("side_looks", 0) + 1
    if S["side_looks"] < 12 and any(abs(b["ui_w"] - a["ui_w"]) > 4 for b, a in zip(before, after)):
        redraw()
        return "again"                    # the watch puts the width back within a few seconds
    log("main panels before / after Close:", before, after)
    check("Close leaves the main window's side panel as it was (0664 row 16)",
          len(before) == len(after) and all(
              b["toolbar"] == a["toolbar"] and b["ui"] == a["ui"] and abs(b["tools_w"] - a["tools_w"]) <= 4
              and abs(b["ui_w"] - a["ui_w"]) <= 4 for b, a in zip(before, after)), (before, after))
    GW().W["laid"] = False
    with ov():
        bpy.ops.fresing.gear_window("EXEC_DEFAULT", True)
    return 0.5


@step
def s_reopen2():
    if not GW().W.get("laid"):
        return "again"
    w = gwin()
    check("it opens again at the size it had (within the window frame's few px)",
          abs(w.width - S["size"][0]) <= 10 and abs(w.height - S["size"][1]) <= 10, ((w.width, w.height), S["size"]))
    check("the set is still on the load", len(GP().numbered(graph())) == 4)
    return 0.3


@step
def s_finish():
    w = gwin()
    if w is not None:
        GW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_gear.json"), "w"), indent=1, default=str)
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
