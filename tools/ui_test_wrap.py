"""Real-app test, task 0604f: two slings round a pipe in the Lifting gear window, by mouse.

The invented pipe of test_wrap.step (``tools/make_test_wrap.py``: Ø610 × 6 m, 1.15 t) becomes the load; Lifting gear…
opens the window; the card '2 slings round a part' starts the set (its slings made 5 m long, as the tour's set); the mouse over
the pipe in the load's view lights the section under it; two real clicks put sling A's and sling B's spots on the pipe
(a click on the saddle under it is refused); one Ctrl+Z takes B's spot back, Ctrl+Shift+Z puts it back; Put on the load
draws both slings round the pipe (nothing red); one Ctrl+Z takes Put on back (no sling drawn), Ctrl+Shift+Z draws them
again; Take off. Pictures (``0604f_*``: the screen at 2560 px and the window at 100 %) go to $UITEST_OUT/img – the
guide's picture of the window with the slings put on is made from ``0604f_2_put_on``.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wr xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_wrap.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "wrap",
    "checks": 28,
    "run": "app",
    "about": ("Real app: two slings round a pipe in the Lifting gear window (task 0604f) – the card, the section lit "
              "under the mouse, two real clicks on the pipe (the saddle refused), Ctrl+Z / Ctrl+Shift+Z of a spot, Put on "
              "the load drawing both slings, Ctrl+Z of Put on, Take off; task 0655d: the card Beam + 2 slings round a part, "
              "two clicks on the beam, Put on drawing the slings and the spreader, Take off; task 0655e: one sling on "
              "the spreader's two padeyes, its undo, Put on level with both ends alike (ui_test_wrap.py)"),
}

import importlib
import json
import os
import subprocess
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_wrap"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_wrap.log"), "w")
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


def LW():
    return mod("blender.lifting_wrap")


def LS():
    return mod("core.lifting_set")


def win0():
    return bpy.context.window_manager.windows[0]


def gwin():
    return GW().window()


def part(which):
    return GW().parts(gwin())[which]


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
    (w or gwin() or win0()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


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


def view_key(t, **mods):
    v = part("view")
    key(t, v.x + 30, v.y + 30, **mods)


def the_load():
    return GW().the_load(bpy.context.scene)


def named(name):
    build = mod("blender.build")
    logic = mod("blender.logic")
    out = []
    for r in build.model_roots(bpy.context.scene):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def spots(want_part):
    """Window points in the load's view whose click lands on ``want_part`` with a closed section (a wrap), each with the
    world x of the spot: [(x, y, world_x)], from left to right on the screen."""
    from bpy_extras import view3d_utils
    v = part("view")
    r = region(v)
    out = []
    for fy in (0.5, 0.45, 0.55, 0.4, 0.6, 0.35, 0.65):
        for k in range(5, 96, 3):
            lx, ly = int(r.width * k / 100.0), int(r.height * fy)
            o = view3d_utils.region_2d_to_origin_3d(r, r.data, (lx, ly))
            d = view3d_utils.region_2d_to_vector_3d(r, r.data, (lx, ly))
            h, why, nid = GW().look(bpy.context, o, d, the_load())
            if getattr(h, "kind", "") == "wrap" and not why and nid and h.part == want_part:
                out.append((r.x + lx, r.y + ly, float(h.loc[0]) if h.loc is not None else 0.0))
        if len(out) >= 4:
            break
    return out


def saddle_xy():
    """A window point in the load's view on a saddle (not the load): its click is refused."""
    from bpy_extras import view3d_utils
    v = part("view")
    r = region(v)
    saddles = {o.name for o in named("SADDLE")}
    for fy in (0.2, 0.25, 0.3, 0.15, 0.35, 0.4):
        for k in range(5, 96, 3):
            lx, ly = int(r.width * k / 100.0), int(r.height * fy)
            o = view3d_utils.region_2d_to_origin_3d(r, r.data, (lx, ly))
            d = view3d_utils.region_2d_to_vector_3d(r, r.data, (lx, ly))
            ok, loc, _n, _i, ob, _m = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), o, d)
            if ok and ob is not None and ob.name in saddles:
                return r.x + lx, r.y + ly
    return None


def shot(name, crop="window", area=None):
    """The whole screen (2560 px) and a crop at 100 %: the gear window or one of its areas."""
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
    else:
        x0, y0, x1, y1 = area.x, area.y, area.x + area.width, area.y + area.height
    subprocess.run(["convert", path, "-crop", f"{int(x1 - x0)}x{int(y1 - y0)}+{int(w.x + x0)}+{int(H - (w.y + y1))}",
                    "+repage", os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)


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
    S["tmp"] = tempfile.mkdtemp(prefix="wrap_")
    bpy.context.scene.fresing.out_folder = S["tmp"]
    mod("blender.ops_make")._kept()["sizes"].pop("gear", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_wrap.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0 or not named("PIPE"):
        return "again"
    BL = mod("blender.lifting")
    sc = bpy.context.scene
    ld = BL.new_load(sc, [named("PIPE")[0]], "Pipe")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 1.15, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    bpy.context.view_layer.update()
    mod("blender.panels").open_to("FRESING_PT_lifting_rigging")
    redraw()
    return 0.8


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.gear_window("EXEC_DEFAULT", True)
    check("Lifting gear… opens the window", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_laid():
    if not GW().W.get("laid"):
        return "again"
    check("the window is laid out", all(GW().parts(gwin()).values()))
    return 1.0


@step
def s_card():
    r = op("gear_card", card="2 round part")
    ld = the_load()
    g = GN().graph(ld)
    ends = [n for n in g.nodes if n["kind"] == LS().ROUND_PART]
    check("the card '2 slings round a part' starts the set: two 'Round a part' ends",
          r == {"FINISHED"} and len(ends) == 2, (str(r), len(ends)))
    for n in g.nodes:                          # 5 m slings, as the tour's set (the window has no length field yet)
        if n["kind"] == "round_sling":
            n["length"] = 5.0
    GN().set_graph(ld, g, "numbers")
    GN()._push("Sling length 5 m (test)")
    GN().select_node(None)
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    redraw()
    return 0.6


@step
def s_hover():
    pipe = named("PIPE")[0].name
    got = spots(pipe)
    S["spots"] = got
    if len(got) < 2:
        check("the mouse over the pipe lights its section", False, f"{len(got)} spots on the pipe in the view")
        return 0.1
    # two spots about 1.6 m apart along the pipe (the tour's ±0.8 m): the nearest to world x = -0.8 and +0.8
    a = min(got, key=lambda s: abs(s[2] + 0.8))
    b = min(got, key=lambda s: abs(s[2] - 0.8))
    S["a"], S["b"] = a, b
    v = part("view")
    move(a[0], a[1], frm=(v.x + 30, v.y + 30), steps=4)
    return 0.5


@step
def s_hover2():
    if "a" not in S:
        return 0.1
    hv = GW().W["hover"]
    lit = hv is not None and hv[0] != "marker" and getattr(hv[0], "kind", "") == "wrap" and not hv[1] \
        and hv[0].outline is not None
    check("the mouse over the pipe lights its section", lit, round(GW().W["preview_ms"], 1))
    R["times"]["preview_ms"] = round(GW().W["preview_ms"], 2)
    xy = saddle_xy()
    S["saddle"] = xy
    if xy is not None:
        click(*xy)
    return 0.6


@step
def s_saddle():
    if "a" not in S:
        return 0.1
    if S["saddle"] is None:
        check("a click on a saddle is refused in words", False, "no saddle in the view")
    else:
        check("a click on a saddle is refused in words",
              len(GW().wraps_taken(the_load())) == 0 and "Not the load" in GW().W["msg"], GW().W["msg"])
    click(S["a"][0], S["a"][1])
    return 0.6


@step
def s_pick_a():
    if "a" not in S:
        return 0.1
    ld = the_load()
    check("a click on the pipe stores sling A's spot",
          len(GW().wraps_taken(ld)) == 1 and GW().W["msg"].startswith("Sling A: round PIPE"), GW().W["msg"])
    click(S["b"][0], S["b"][1])
    return 0.6


@step
def s_pick_b():
    if "a" not in S:
        return 0.1
    ld = the_load()
    have = GW().wraps_taken(ld)
    check("the next click stores sling B's spot", len(have) == 2 and GW().W["msg"].startswith("Sling B: round PIPE"),
          GW().W["msg"])
    S["xs"] = sorted(round(float(GW().wrap_world(w)[0]), 2) for w in ld.wraps)
    log("spots at world x", S["xs"])
    shot("0604f_1_spots", "area", part("view"))
    view_key("Z", ctrl=True)
    return 0.8


@step
def s_undo_b():
    if "a" not in S:
        return 0.1
    check("one Ctrl+Z takes sling B's spot back (A's stays)", len(GW().wraps_taken(the_load())) == 1,
          len(the_load().wraps))
    view_key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_redo_b():
    if "a" not in S:
        return 0.1
    check("Ctrl+Shift+Z puts it back", len(GW().wraps_taken(the_load())) == 2, len(the_load().wraps))
    t = time.perf_counter()
    r = op("gear_put_on")
    R["times"]["put_on_s"] = round(time.perf_counter() - t, 2)
    ld = the_load()
    drawn = LW().drawn(ld)
    st = GW().state_of(ld)
    check("Put on the load draws both slings round the pipe, nothing red",
          r == {"FINISHED"} and len(drawn) == 2 and st in ("ok", "warn"), (str(r), len(drawn), st))
    pipe = named("PIPE")[0]
    check("… each sling a child of the pipe (it rides with it)", all(o.parent == pipe for o in drawn),
          [o.parent.name if o.parent else None for o in drawn])
    log("put words", GW().put_words(ld))
    return 0.8


@step
def s_put_shot():
    if "a" not in S:
        return 0.1
    shot("0604f_2_put_on", "window")
    view_key("Z", ctrl=True)
    return 0.8


@step
def s_undo_put():
    if "a" not in S:
        return 0.1
    ld = the_load()
    check("one Ctrl+Z takes Put on back: no sling drawn, both spots kept",
          not LW().drawn(ld) and len(GW().wraps_taken(ld)) == 2, (len(LW().drawn(ld)), len(ld.wraps)))
    view_key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_redo_put():
    if "a" not in S:
        return 0.1
    ld = the_load()
    check("Ctrl+Shift+Z draws the two slings again", len(LW().drawn(ld)) == 2, len(LW().drawn(ld)))
    r = op("gear_take_off")
    check("Take off: the slings go, the spots stay",
          r == {"FINISHED"} and not LW().drawn(the_load()) and len(GW().wraps_taken(the_load())) == 2, str(r))
    return 0.4


@step
def s_beam_load():
    """Task 0655d: the box beam as a second load, on the card 'Beam + 2 slings round a part'."""
    BL = mod("blender.lifting")
    sc = bpy.context.scene
    ld = BL.new_load(sc, [named("BOX BEAM")[0]], "Beam")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 0.85, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    GW().set_load(ld)
    bpy.context.view_layer.update()
    redraw()
    return 0.8


@step
def s_beam_card():
    r = op("gear_card", card=LS().BEAM_ROUND)
    ld = the_load()
    g = GN().graph(ld)
    kinds = [n["kind"] for n in g.nodes]
    check("the card 'Beam + 2 slings round a part' starts the set: a spreader, two 'Round a part' ends",
          r == {"FINISHED"} and "spreader" in kinds and kinds.count(LS().ROUND_PART) == 2, (str(r), kinds))
    GN().select_node(None)
    with ov():
        bpy.ops.ed.undo_push(message="Ready")
    redraw()
    return 0.6


def beam_xy(x):
    """The window point in the load's view of the beam's top face at world x (the spots 2 m either side of its middle)."""
    from bpy_extras import view3d_utils
    import numpy as np
    from mathutils import Vector
    v = part("view")
    r = region(v)
    beam = named("BOX BEAM")[0]
    bb = np.array([beam.matrix_world @ Vector(c) for c in beam.bound_box])
    p = view3d_utils.location_3d_to_region_2d(r, r.data, Vector((x, float(bb[:, 1].mean()), float(bb[:, 2].max()))))
    return None if p is None else (r.x + int(p[0]), r.y + int(p[1]))


@step
def s_beam_hover():
    S["ba"], S["bb"] = beam_xy(-2.0), beam_xy(2.0)
    if None in (S["ba"], S["bb"]):
        check("the beam's spots are in the view", False, str((S["ba"], S["bb"])))
        S.pop("ba")
        return 0.1
    v = part("view")
    move(S["ba"][0], S["ba"][1], frm=(v.x + 30, v.y + 30), steps=4)
    return 0.5


@step
def s_beam_pick():
    if "ba" not in S:
        return 0.1
    click(S["ba"][0], S["ba"][1])
    return 0.6


@step
def s_beam_pick2():
    if "ba" not in S:
        return 0.1
    click(S["bb"][0], S["bb"][1])
    return 0.6


@step
def s_beam_put_on():
    if "ba" not in S:
        return 0.1
    ld = the_load()
    check("two clicks on the beam store both slings' spots", len(GW().wraps_taken(ld)) == 2, len(ld.wraps))
    t = time.perf_counter()
    r = op("gear_put_on")
    R["times"]["put_on_spreader_s"] = round(time.perf_counter() - t, 2)
    ld = the_load()
    drawn, sp = LW().drawn(ld), LW().drawn_spreader(ld)
    st = GW().state_of(ld)
    check("Put on the load draws both slings round the beam, nothing red",
          r == {"FINISHED"} and len(drawn) == 2 and st in ("ok", "warn"), (str(r), len(drawn), st))
    check("… and the spreader, its two top legs and the link above them", len(sp) == 4, [o.name for o in sp])
    log("put words", GW().put_words(ld))
    return 0.8


@step
def s_beam_shot():
    if "ba" not in S:
        return 0.1
    shot("0655d_1_put_on", "window")
    return 0.4


@step
def s_beam_take_off():
    if "ba" not in S:
        return 0.1
    r = op("gear_take_off")
    ld = the_load()
    check("Take off: the slings and the spreader go, the spots stay",
          r == {"FINISHED"} and not LW().drawn(ld) and not LW().drawn_spreader(ld) and len(GW().wraps_taken(ld)) == 2,
          str(r))
    return 0.4


# task 0655e: the same beam in ONE sling whose two ends hang from the spreader's two padeyes

def _legs_up():
    """How many lines the canvas has from sling A's node up to nodes it draws (it draws one per link of the set)."""
    drawn = {n.get(GN().GID) for n in GN().canvas_tree(make=False).nodes}
    g = GN().graph(the_load())
    leg = g.parent(LW().end_ids(g)[0])
    return sum(1 for k in g.ins(leg) if k["from"] in drawn and leg in drawn)


@step
def s_across_set():
    if "ba" not in S:
        return 0.1
    ld = the_load()
    g = GN().graph(ld)
    a, b = LW().end_ids(g)
    for nid in (b, g.parent(b)):                          # sling B with its end: selected on the canvas, X
        mod("core.gear_layout").remove(g, nid)
    GN().set_graph(ld, g, "remove")
    r = op("gear_leg_length", node=g.parent(a), length=6.0)
    S["one"] = the_load()[GN().KEY]
    r2 = op("gear_end_set", node=a, key="hitch", value="across")
    g = GN().graph(the_load())
    check("Hitch > 2 padeyes hangs sling A's other end from the spreader's second padeye",
          r == r2 == {"FINISHED"} and LS().across(g, a) and "two padeyes" in GW().W["msg"], (str(r2), GW().W["msg"]))
    S["across"] = the_load()[GN().KEY]
    GN().select_node(a)
    redraw()
    return 0.6


@step
def s_across_canvas():
    if "across" not in S:
        return 0.1
    n = _legs_up()
    check("the canvas draws two lines up from the sling", n == 2, n)
    view_key("Z", ctrl=True)
    return 0.8


@step
def s_across_undone():
    if "across" not in S:
        return 0.1
    check("one Ctrl+Z takes 2 padeyes back: the set as it was", the_load()[GN().KEY] == S["one"])
    view_key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_across_pick():
    if "across" not in S:
        return 0.1
    check("Ctrl+Shift+Z hangs it from both padeyes again", the_load()[GN().KEY] == S["across"])
    a = LW().end_ids(GN().graph(the_load()))[0]
    op("gear_end_repick", node=a)
    S["bm"] = beam_xy(0.0)
    move(S["bm"][0], S["bm"][1], frm=(S["bm"][0] - 60, S["bm"][1]), steps=3)
    return 0.6


@step
def s_across_click():
    if "across" not in S:
        return 0.1
    click(S["bm"][0], S["bm"][1])
    return 0.6


@step
def s_across_put_on():
    if "across" not in S:
        return 0.1
    ld = the_load()
    p = next((w for w in ld.wraps), None)
    check("a click on the beam's middle stores the sling's spot", p is not None and len(GW().wraps_taken(ld)) == 1
          and "basket across two padeyes" in GW().W["msg"], GW().W["msg"])
    r = op("gear_put_on")
    ld = the_load()
    drawn, sp = LW().drawn(ld), LW().drawn_spreader(ld)
    check("Put on the load draws one sling under the beam and the spreader above it, nothing red",
          r == {"FINISHED"} and len(drawn) == 1 and len(sp) == 4 and GW().state_of(ld) in ("ok", "warn"),
          (str(r), len(drawn), len(sp), GW().put_words(ld)))
    res = LW().solve(bpy.context.scene, ld)
    f = [lg.force for lg in res.hang.legs if lg.name not in res.spreader.top_legs]
    check("the beam hangs level (< 0.5°) and the sling's two ends pull within 2 % of each other",
          res.hang.tilts[0] < 0.5 and len(f) == 2 and max(f) - min(f) <= 0.02 * max(f),
          (round(res.hang.tilts[0], 2), [round(x) for x in f]))
    log("put words", GW().put_words(ld))
    GN().select_node(LW().end_ids(GN().graph(ld))[0])
    redraw()
    return 0.8


@step
def s_across_shot():
    if "across" not in S:
        return 0.1
    shot("0655e_1_put_on", "window")
    shot("0655e_2_words", "area", part("words"))
    r = op("gear_take_off")
    ld = the_load()
    check("Take off: the sling and the spreader go, the spot stays",
          r == {"FINISHED"} and not LW().drawn(ld) and not LW().drawn_spreader(ld) and len(GW().wraps_taken(ld)) == 1,
          str(r))
    return 0.4


@step
def s_finish():
    if gwin() is not None:
        GW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_wrap.json"), "w"), indent=1, default=str)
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
