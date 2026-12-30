"""Real-app test, task 0545: the lifting-gear canvas, top-down (study 0503's checks that need no gear window).

The main window's 3D view is made the gear canvas (``gear_nodes.canvas``) – the gear window itself comes with 0546.
Simulated mouse and keys: Home (fit up to 100 %), the calm node look (no red title bars), 0544's pictures made and
shown, 48–56 px on a node (owner 7 Dec) with no name or use % cut short, dots and use % (one node amber, one red), Shift+A + type + carry + click → the snap mark mid-drag and the snap, Ctrl+Z / Ctrl+Shift+Z (one press per
snap, no empty step), a refused drop with a long message wrapped inside the canvas, a node dragged onto another with
its branch, the gear strip (a click with a node selected, with nothing selected, hover, 100 % and 200 %), X in a chain /
with a branch / on the start, Ctrl+C / Ctrl+V, the Client view (read-only), a click → ON_CLICK, a frame hung by two legs,
a drop at 41 and 190 nodes timed (≤ 50 / ≤ 150 ms with the redraw). Task 0548, the fold "× n": a 4-leg set shows
one leg with "× 4", a click on the badge unfolds to four, Fold alike folds again, a swivel from the strip on the folded
leg goes to all four and one Ctrl+Z takes all four back, the 190-node set folded / unfolded (columns, redraw ms,
pictures). Pictures for the owner go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/gn xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_gear_nodes.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "gearnodes",
    "checks": 47,
    "run": "app",
    "about": ('Real app: the lifting-gear canvas, top-down (task 0545) – our Home at 100 %, one calm node look, dots '
              'and use % in amber / red, Shift+A + carry + click snaps with its mark mid-drag, one Ctrl+Z per snap and '
              "no empty step, a refused drop's long message wrapped in the canvas, a node moved with its branch, the "
              'gear strip (a click with and without a node selected, hover, 200 %), X by the rules, Ctrl+C / Ctrl+V, '
              'the Client view, a frame hung by two legs, a drop at 41 / 190 nodes timed; task 0548: the fold × 4 – a '
              'click unfolds, Fold alike, an edit on all four legs and one Ctrl+Z, the 190-node set folded / unfolded '
              '(ui_test_gear_nodes.py)'),
}

import importlib
import json
import os
import subprocess
import sys
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_gear_nodes"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_gear_nodes.log"), "w")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tests"))
import steady  # noqa: E402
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


def GL():
    return mod("core.gear_layout")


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


def area():
    return S["area"]


def region(a=None, kind="WINDOW"):
    return next(r for r in (a or area()).regions if r.type == kind)


def ov(kind="WINDOW"):
    w = win0()
    return bpy.context.temp_override(window=w, screen=w.screen, area=area(), region=region(kind=kind))


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, **mods):
    if x is None:
        a = area()
        x, y = a.x + a.width // 2, a.y + a.height // 2
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def key(t, x=None, y=None, **mods):
    if x is None:
        a = area()
        x, y = a.x + a.width - 80, a.y + 80
    ev("MOUSEMOVE", "NOTHING", x, y)
    held = [m for m in ("ctrl", "shift", "alt") if mods.get(m)]
    for i, m in enumerate(held):                       # the modifier keys themselves: else Blender keeps them held
        ev("LEFT_" + m.upper(), "PRESS", x, y, **{h: True for h in held[:i]})
    ev(t, "PRESS", x, y, **mods)
    mods.pop("unicode", None)
    ev(t, "RELEASE", x, y, **mods)
    for i, m in reversed(list(enumerate(held))):
        ev("LEFT_" + m.upper(), "RELEASE", x, y, **{h: True for h in held[:i]})


def click(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def tree():
    return GN().canvas_tree(make=False)


def graph():
    return GN().graph(bpy.context.scene)


def text():
    return bpy.context.scene.get(GN().KEY, "")


def gid_of(kind, nth=0, g=None):
    g = g or graph()
    ids = [n["id"] for n in g.nodes if n["kind"] == kind]
    return ids[nth] if len(ids) > nth else None


def node(gid):
    return next((n for n in tree().nodes if n.get(GN().GID) == gid), None)


def node_xy(n, dx=None, dy=-12):
    """A window point on a node: dx / dy from its top left (px at 100 %; y up). By default right of its name – its
    title strip's left end holds Blender's collapse arrow."""
    r = region()
    f = GN().fac()
    dx = (0.8 * n.dimensions.x / f if dx is None else dx) * f
    dy = dy * f
    x, y = r.view2d.view_to_region(n.location.x * f, n.location.y * f, clip=False)
    return r.x + x + dx, r.y + y + dy


def below_xy(n):
    """A window point under a node's bottom middle (where a piece dropped on it lands)."""
    r = region()
    f = GN().fac()
    x, y = r.view2d.view_to_region(n.location.x * f + n.dimensions.x / 2, n.location.y * f - n.dimensions.y - 20 * f,
                                   clip=False)
    return r.x + x, r.y + y


def carried():
    """The node being dropped (made by Shift+A: no id yet)."""
    return next((n for n in tree().nodes if not n.get(GN().GID)), None)


def aim(key, vx, vy):
    """Move the mouse so the carried node's hanging point (its top middle) lands on (vx, vy) in view units (y up):
    where Blender attaches a new node to the mouse differs with the screen, so the test reads it, not assumes it."""
    n = carried()
    r = region()
    if n is None:
        return
    hx, hy = GN()._drop_point(n)
    x0, y0 = r.view2d.view_to_region(hx, -hy, clip=False)
    x1, y1 = r.view2d.view_to_region(vx, vy, clip=False)
    mx, my = S[key]
    for k in range(1, 4):
        ev("MOUSEMOVE", "NOTHING", mx + (x1 - x0) * k / 3, my + (y1 - y0) * k / 3)
    S[key] = (mx + x1 - x0, my + y1 - y0)


def zoom():
    r = region()
    x0, _ = r.view2d.region_to_view(0, 0)
    x1, _ = r.view2d.region_to_view(r.width, 0)
    return r.width / max(1e-6, x1 - x0)


def settle():
    st = GN().STATE
    if st["pending"] or GN().transforming() or st.get("auto") or st.get("skipping") or st.get("taking_back"):
        return "again"
    return 0.4


def use_set(make, push=True):
    g = make() if callable(make) else make
    GN().set_graph(bpy.context.scene, g)
    GN().say("Drag a piece onto a node, or click a node and then a piece of gear: it snaps in below.")
    if push:
        with ov():
            bpy.ops.ed.undo_push(message="Set")          # as a card's button will (one undo step)
    return g


def home():
    with ov():
        bpy.ops.frgear.home()
    redraw()


def strip_pieces():
    """The gear strip's pieces: (kind, label, numbers)."""
    cells, _h = GN().strip_cells(400.0, 1.0)
    return [p for k, _x0, _y0, _x1, _y1, p in cells if k == "cell"]


def ready_pictures():
    """Every gear picture on the screen made now (0544 makes them in timer steps, a stand-in meanwhile): the canvas's
    nodes at 128 px, the strip's at 256 px. Returns how many were missing."""
    gp = GN().pictures()
    if gp is None:
        return 0
    missing = 0
    want = [(d.get("kind", ""), d, 128) for d in GN().STATE["nodes"].values()]
    want += [(k, {"kind": k, **numbers}, 256) for k, _label, numbers in strip_pieces()]
    for kind, d, size in want:
        if kind and not gp.ready(kind, d):
            missing += 1
            gp.image(kind, d, size, wait=True)
    return missing


def shot(name, crop="canvas"):
    """The whole screen and the canvas area at 100 %, every gear picture made first."""
    n = ready_pictures()
    redraw()
    with ov():
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    R.setdefault("pictures_made_for_shots", {})[name] = n
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    a = area()
    w = win0()
    try:
        H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout)
    except ValueError:
        H = 1440
    if crop:
        regs = [region(kind="TOOLS"), region()] if crop == "canvas" else [region(kind=crop)]
        x0 = min(r.x for r in regs)
        x1 = max(r.x + r.width for r in regs)
        y0 = min(r.y for r in regs)
        y1 = max(r.y + r.height for r in regs)
        subprocess.run(["convert", path, "-crop", f"{x1 - x0}x{y1 - y0}+{w.x + x0}+{H - (w.y + y1)}", "+repage",
                        os.path.join(IMG, name + "_100.png")], check=False)
    del a
    log("picture", name)
    return path


def pixels(path):
    """(width, height, flat RGBA list) of a PNG, read by Blender."""
    im = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = im.size
        px = list(im.pixels)
    finally:
        bpy.data.images.remove(im)
    return w, h, px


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
    w.event_simulate(type="ESC", value="PRESS", x=a.x + 30, y=a.y + 30)
    w.event_simulate(type="ESC", value="RELEASE", x=a.x + 30, y=a.y + 30)
    S["area"] = a
    S["clicks"] = []
    GN().ON_CLICK.append(lambda gid: S["clicks"].append(gid))
    GN().canvas(a, bpy.context.scene)
    GN().STATE["fold_on"] = False                     # the checks of 0545 reach every node; the fold's own at the end
    use_set(sets().c_0478_b)
    return 1.5


@step
def s_home():
    a = area()
    check("the area is the gear canvas", a.type == "NODE_EDITOR" and a.spaces.active.tree_type == GN().TREE
          and a.spaces.active.node_tree == tree(), a.type)
    home()
    return 0.8


@step
def s_home2():
    z = zoom()
    r = region()
    f = GN().fac()
    boxes = [GN().node_box(n, f) for n in tree().nodes]
    inside = all(0 <= r.view2d.view_to_region(b[0], b[1], clip=False)[0] and
                 r.view2d.view_to_region(b[2], b[3], clip=False)[0] <= r.width and
                 0 <= r.view2d.view_to_region(b[2], b[3], clip=False)[1] and
                 r.view2d.view_to_region(b[0], b[1], clip=False)[1] <= r.height for b in boxes)
    check("our Home: the 0478 (b) set whole, centred, at 100 %", abs(z - 1.0) < 0.03 and inside, f"zoom {z:.3f}")
    R["node_px"] = [round(max(n.dimensions.x for n in tree().nodes)), round(max(n.dimensions.y for n in tree().nodes))]
    pic = GN().PIC * f
    low = min(n.dimensions.y for n in tree().nodes)
    check("the node pictures are 48-56 px at 100 % and fit in their nodes (owner 7 Dec: bigger)",
          48 <= pic <= 56 and low >= pic + 8, f"picture {pic:.0f} px, nodes {low:.0f}-{R['node_px'][1]} px high")
    R["strip_px"] = region(kind="TOOLS").width
    want = GN().strip_width() * f
    check("the gear strip beside the canvas at its width", abs(region(kind="TOOLS").width - want) <= 12,
          f"{region(kind='TOOLS').width} px, want {want:.0f}")
    return 0.5


@step
def s_calm_mouse():
    r = region()
    ev("MOUSEMOVE", "NOTHING", r.x + r.width - 60, r.y + 60)    # an empty corner of the canvas: no hover in the picture
    return 0.4


@step
def s_calm():
    path = shot("0545_1_set_calm")
    S["cut_calm"] = GN().STATE.get("names_cut", -1)
    gp = GN().pictures()
    check("the nodes and the strip show 0544's gear pictures (made, not the stand-in)",
          gp is not None and all(gp.ready(d.get("kind", ""), d) for d in GN().STATE["nodes"].values())
          and all(gp.ready(k, {"kind": k, **nb}) for k, _l, nb in strip_pieces()))
    w, h, px = pixels(path)
    r = region()
    f = GN().fac()
    win = win0()
    reds, seen = 0, 0
    for n in tree().nodes:
        x0, y1, x1, _y0 = GN().node_box(n, f)
        # the title strip's middle, its top edge and its left edge (Blender's soft red edge showed there)
        for vx, vy in ((x0 + 60 * f, y1 - 8 * f), (x0 + 60 * f, y1), (x0 + 60 * f, y1 + 1), (x0, y1 - 8 * f),
                       (x0 - 1, y1 - 8 * f)):
            rx, ry = r.view2d.view_to_region(vx, vy, clip=False)
            X, Y = int(win.x + r.x + rx), int(win.y + r.y + ry)      # Blender's image: y up from the bottom
            if not (0 <= X < w and 0 <= Y < h):
                continue
            i = (Y * w + X) * 4
            cr, cg, cb = px[i], px[i + 1], px[i + 2]
            seen += 1
            if cr - max(cg, cb) > 0.03:
                reds += 1
    check("one calm look: no red title bar on any node, nor at its edges", seen >= 50 and reds == 0,
          f"{reds} of {seen} reddish")
    return 0.3


@step
def s_amber_red():
    LSm = LS()
    g = graph()
    r = LSm.rate(g, angles=30.0, load=1000.0)
    rows = sorted((row for row in r.rows if row.use), key=lambda row: -row.use)
    ties = [row.node for row in rows[1:] if row.use >= rows[0].use * 0.97]
    if ties:                                         # one red only: pieces as weak as the weakest get a stronger rating
        g2 = LSm.Graph(g.data())
        for nid in ties:
            nd = g2.node(nid)
            if "wll" in nd:
                nd["wll"] = round(nd["wll"] * 1.5, 2)
            elif g2.node(rows[0].node).get("wll"):
                g2.node(rows[0].node)["wll"] = round(g2.node(rows[0].node)["wll"] * 0.6, 2)
        use_set(g2, push=False)
        g = graph()
        r = LSm.rate(g, angles=30.0, load=1000.0)
    uses = sorted((row.use for row in r.rows if row.use), reverse=True)
    # a load that puts the weakest piece over its limit; the next one into amber when it can
    m = 1000.0 * 1.04 / uses[0]
    if len(uses) > 1 and not (0.8 <= uses[1] / uses[0] * 1.04 < 1.0):
        g2 = LSm.Graph(g.data())
        sh = gid_of("shackle", 1, g2) or gid_of("shackle", 0, g2)
        g2.node(sh)["wll"] = 2.0
        use_set(g2, push=False)
        g = graph()
        r = LSm.rate(g, angles=30.0, load=1000.0)
        uses = sorted((row.use for row in r.rows if row.use), reverse=True)
        m = 1000.0 * 1.04 / uses[0]
    # task 0833a: a hoist's own mass counts too, so a use does not grow in step with the load: the weakest piece at 104 %,
    # a shackle at 90 % worked out at that load itself
    m = r.rating * 1.04
    rows = LSm.rate(g, angles=30.0, load=m).rows
    if not any(row.use and 0.8 <= row.use < 0.99 for row in rows):
        worst = max(rows, key=lambda row: row.use or 0.0).node
        g2 = LSm.Graph(g.data())
        sh = next(row for row in rows if row.use and row.node != worst and g2.kind(row.node) == "shackle")
        g2.node(sh.node)["wll"] = round(g2.node(sh.node)["wll"] * sh.use / 0.9, 4)
        use_set(g2, push=False)
    S["mass"] = m
    GN().LOAD_INPUT.append(lambda load: (S["mass"], 30.0))
    GN().solve(graph(), bpy.context.scene)
    states = [v[0] for v in GN().STATE["res"].values()]
    check("dots and use %: one red, one amber, the rest green", states.count("bad") == 1 and "warn" in states,
          {s: states.count(s) for s in set(states)})
    redraw()
    return 0.6


@step
def s_amber_red2():
    shot("0545_2_set_amber_red")
    cut = (S.get("cut_calm", -1), GN().STATE.get("names_cut", -1))
    check("every node's name and use % readable beside its picture at 100 % (none cut short)", cut == (0, 0), cut)
    GN().LOAD_INPUT.clear()
    use_set(sets().c_0478_b)
    return 0.5


# ----- a drop that snaps (Shift+A, type, carry, click) + Ctrl+Z / Ctrl+Shift+Z -----------------------------------------

def _set_d():
    g = LS().template("4 legs")
    g.remove(gid_of("lift_point", 3, g))
    return g


@step
def s_d_set():
    S["text_set_c"] = text()
    use_set(_set_d)
    home()
    return 0.6


@step
def s_d_shift_a():
    S["d_before"] = text()
    a = area()
    S["at"] = (a.x + a.width // 2 + 300, a.y + 140)
    key("A", *S["at"], shift=True)
    return 0.6


@step
def s_d_type():
    for ch in "LIFT":
        key(ch, *S["at"], unicode=ch.lower())
    return 0.6


@step
def s_d_enter():
    key("RET", *S["at"])
    return 0.5


@step
def s_d_carry():
    x, y = below_xy(node(gid_of("shackle", 3)))
    S["d_xy"] = (x, y)
    x0, y0 = S["at"]
    for k in range(1, 11):
        ev("MOUSEMOVE", "NOTHING", x0 + (x - x0) * k / 10, y0 + (y - y0) * k / 10)
    return 0.6


@step
def s_d_aim():
    n = node(gid_of("shackle", 3))
    f = GN().fac()
    aim("d_xy", n.location.x * f + n.dimensions.x / 2, n.location.y * f - n.dimensions.y - 20 * f)
    return 0.6


@step
def s_d_mid():
    st = GN().STATE
    check("Shift+A: the new node hangs on the mouse and the snap mark shows its place",
          GN().transforming() and st["hot"] == gid_of("shackle", 3) and st["hot_ok"], [st["hot"], st["hot_msg"]])
    shot("0545_4a_drop_in_progress")
    click(*S["d_xy"])
    return 0.3


@step
def s_d_after():
    return settle()


@step
def s_d_after2():
    g = graph()
    sh = gid_of("shackle", 3, g)
    check("the dropped lift point snapped in below shackle D",
          [g.kind(k) for k in GL().kids(g, sh)] == ["lift_point"] and len(tree().nodes) == len(g.nodes),
          GN().STATE["msg"])
    S["d_after"] = text()
    S["undos0"] = GN().STATE["undos"]
    shot("0545_4b_after_drop")
    key("Z", ctrl=True)
    return 0.8


@step
def s_d_undo():
    if settle() == "again":
        return "again"
    check("Ctrl+Z after a snap: the drop and the snap go back together",
          text() == S["d_before"] and len(tree().nodes) == len(graph().nodes))
    key("Z", ctrl=True)
    return 0.8


@step
def s_d_undo2():
    if settle() == "again":
        return "again"
    log("after the 2nd Ctrl+Z:", GN().STATE["undos"], GN().STATE["skipped"], "text is set d:", text() == S["d_before"])
    check("no empty step: the next Ctrl+Z goes back past the set itself", text() != S["d_before"],
          "the same set again" if text() == S["d_before"] else "")
    key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_d_redo():
    if settle() == "again":
        return "again"
    key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_d_redo2():
    if settle() == "again":
        return "again"
    check("Ctrl+Shift+Z twice: the set, then the snap again", text() == S["d_after"]
          and len(tree().nodes) == len(graph().nodes), GN().STATE["msg"])
    return 0.3


# ----- a refused drop with a long message, wrapped inside the canvas ---------------------------------------------------

@step
def s_f_set():
    use_set(sets().b_hoist_two_legs)
    home()
    return 0.6


@step
def s_f_shift_a():
    S["f_before"] = text()
    a = area()
    S["at"] = (a.x + a.width // 2 + 300, a.y + 140)
    key("A", *S["at"], shift=True)
    return 0.5


@step
def s_f_type():
    for ch in "CHAIN":
        key(ch, *S["at"], unicode=ch.lower())
    return 0.5


@step
def s_f_enter():
    key("RET", *S["at"])
    return 0.5


@step
def s_f_carry():
    n = node(gid_of("master_link"))
    f = GN().fac()
    x, y = node_xy(n, dx=n.dimensions.x / 2 / f, dy=-n.dimensions.y / 2 / f)      # on the master link itself
    S["f_xy"] = (x, y)
    x0, y0 = S["at"]
    for k in range(1, 11):
        ev("MOUSEMOVE", "NOTHING", x0 + (x - x0) * k / 10, y0 + (y - y0) * k / 10)
    return 0.6


@step
def s_f_aim():
    n = node(gid_of("master_link"))
    f = GN().fac()
    aim("f_xy", n.location.x * f + n.dimensions.x / 2, n.location.y * f - n.dimensions.y / 2)
    return 0.6


@step
def s_f_mid():
    st = GN().STATE
    box = st.get("msg_box")
    r = region()
    inside = box is not None and box[0] >= 0 and box[1] >= 0 and box[2] <= r.width and box[3] <= r.height
    check("mid-drag a refusal shows in red beside the mouse, wrapped inside the canvas",
          st["hot_ok"] is False and "quad set" in st["hot_msg"] and inside and box[4] >= 2,
          [st["hot_msg"], box])
    shot("0545_5_refused_long_message")
    click(*S["f_xy"])
    return 0.3


@step
def s_f_after():
    if settle() == "again":
        return "again"
    st = GN().STATE
    check("refused drop: nothing changes and the reason is said", text() == S["f_before"] and st["msg_bad"]
          and len(tree().nodes) == len(graph().nodes), st["msg"])
    key("Z", ctrl=True)
    return 0.8


@step
def s_f_undo():
    if settle() == "again":
        return "again"
    check("Ctrl+Z after a refused drop: back past the set (the refusal left no step)", text() != S["f_before"],
          GN().STATE.get("skipped"))
    key("Z", ctrl=True, shift=True)
    return 0.8


# ----- a node dragged onto another node, with its branch --------------------------------------------------------------

@step
def s_m_set():
    if settle() == "again":
        return "again"
    use_set(sets().a_four_legs)
    home()
    return 0.6


@step
def s_m_drag():
    S["m_before"] = text()
    n = node(gid_of("shackle", 3))
    x, y = node_xy(n)
    tx, ty = below_xy(node(gid_of("crane_hook")))
    ty += 20
    ev("MOUSEMOVE", "NOTHING", x, y)
    S["m_from"] = (x, y)
    S["m_end"] = (tx - 40, ty)
    return 0.3


@step
def s_m_press():
    x, y = S["m_from"]
    ev("LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 3):
        ev("MOUSEMOVE", "NOTHING", x + 6 * k, y - 4 * k)
    return 0.3


@step
def s_m_move():
    x, y = S["m_from"]
    tx, ty = S["m_end"]
    for k in range(1, 13):
        ev("MOUSEMOVE", "NOTHING", x + (tx - x) * k / 12, y + (ty - y) * k / 12)
    return 0.6


@step
def s_m_mid():
    st = GN().STATE
    log("mid-drag modal operators", [o.bl_idname for o in win0().modal_operators],
        "selected", [n.get("fr_gid") for n in tree().nodes if n.select])
    check("dragging a node: the snap mark on the crane hook", st["hot"] == gid_of("crane_hook") and st["hot_ok"],
          [st["hot"], st["hot_msg"]])
    ev("LEFTMOUSE", "RELEASE", *S["m_end"])
    return 0.3


@step
def s_m_after():
    if settle() == "again":
        return "again"
    g = graph()
    sh, hook = gid_of("shackle", 3, g), gid_of("crane_hook", 0, g)
    check("a node moved onto a node with room hangs there with what hangs below it",
          GL().parents(g, sh) == [hook] and [g.kind(x) for x in GL().kids(g, sh)] == ["lift_point"],
          GN().STATE["msg"])
    key("Z", ctrl=True)
    return 0.8


@step
def s_m_undo():
    if settle() == "again":
        return "again"
    check("Ctrl+Z after a move: back where it was", text() == S["m_before"])
    return 0.3


# ----- the gear strip ---------------------------------------------------------------------------------------------------

def strip_cell(label):
    tools = region(kind="TOOLS")
    f = GN().fac()
    ox, oy = tools.view2d.view_to_region(0.0, 0.0, clip=False)
    cells, _h = GN().strip_cells(tools.width, f)
    for k, x0, y0, x1, y1, p in cells:
        if k == "cell" and p[1] == label:
            return tools.x + (x0 + x1) / 2, tools.y + oy - (y0 + y1) / 2
    return None


@step
def s_strip_set():
    use_set(sets().b_hoist_two_legs)
    home()
    GN().select_node(None)
    return 0.6


@step
def s_strip_nothing():
    S["strip_before"] = text()
    xy = strip_cell("Swivel")
    S["swivel_xy"] = xy
    tools = region(kind="TOOLS")
    click(tools.x + tools.width // 2, tools.y + tools.height - 4)        # the first click into a region only focuses it
    click(*xy)
    return 0.5


@step
def s_strip_nothing2():
    st = GN().STATE
    check("gear strip with nothing selected: nothing added, said how", text() == S["strip_before"]
          and st["msg"] == GN().NOTHING_SELECTED, st["msg"])
    x, y = node_xy(node(gid_of("hoist")))
    click(x, y)
    return 0.5


@step
def s_strip_click():
    check("a click on a node reaches the ON_CLICK hook", S["clicks"] and S["clicks"][-1] == gid_of("hoist"),
          S["clicks"][-3:])
    ev("MOUSEMOVE", "NOTHING", *S["swivel_xy"])
    return 0.5


@step
def s_strip_hover():
    check("hovering a picture shows its name and WLL", GN().STATE.get("hover") is not None, GN().STATE.get("hover"))
    check("a node selected after the strip's hint: the hint goes", GN().STATE["msg"] != GN().NOTHING_SELECTED
          and not GN().STATE["msg_bad"], GN().STATE["msg"])
    shot("0545_3a_strip_100")
    click(*S["swivel_xy"])
    return 0.5


@step
def s_strip_after():
    g = graph()
    hs, sw = gid_of("hoist", 0, g), gid_of("swivel", 0, g)
    check("gear strip: the piece went in below the clicked node (in between)",
          sw is not None and GL().kids(g, hs) == [sw], GN().STATE["msg"])
    S["strip_after"] = text()
    key("Z", ctrl=True)
    return 0.8


@step
def s_strip_undo():
    if settle() == "again":
        return "again"
    check("one Ctrl+Z after the gear strip: the piece is gone", text() == S["strip_before"])
    key("Z", ctrl=True, shift=True)
    return 0.8


@step
def s_strip_200():
    if settle() == "again":
        return "again"
    bpy.context.preferences.view.ui_scale = 2.0
    GN().set_strip_width(area(), GN().strip_width())
    redraw()
    return 1.0


@step
def s_strip_200b():
    home()
    x, y = node_xy(node(gid_of("hoist")))
    click(x, y)
    return 0.8


@step
def s_strip_200c():
    tools = region(kind="TOOLS")
    want = GN().strip_width() * GN().fac()
    check("the strip at 200 %: twice as wide, the same pictures", abs(tools.width - want) <= 24
          and not any(n.hide for n in tree().nodes), f"{tools.width} px, want {want:.0f}")
    shot("0545_3b_strip_200")
    bpy.context.preferences.view.ui_scale = 1.0
    GN().set_strip_width(area(), GN().strip_width())
    redraw()
    return 1.0


# ----- X ---------------------------------------------------------------------------------------------------------------

def delete(kind, prefix):
    def a():
        S[prefix + "_before"] = text()
        S[prefix + "_n"] = len(graph().nodes)
        click(*node_xy(node(gid_of(kind))))
        return 0.4

    def b():
        key("X", *node_xy(node(gid_of(kind))))
        return 0.4

    def c():
        return settle()

    def d():
        S[prefix] = {"before": S[prefix + "_n"], "after": len(graph().nodes), "msg": GN().STATE["msg"],
                     "bad": GN().STATE["msg_bad"], "canvas": len(tree().nodes)}
        return 0.2
    for i, fn in enumerate((a, b, c, d)):
        fn.__name__ = f"{prefix}_{i}"
    STEPS.extend([a, b, c, d])


@step
def s_x_set():
    use_set(sets().b_hoist_two_legs)
    home()
    return 0.5


delete("hoist", "x_chain")


@step
def s_x_chain():
    g = graph()
    r = S["x_chain"]
    check("X on a piece in a chain: the rest moves up", r["after"] == r["before"] - 1 and r["canvas"] == r["after"]
          and GL().kids(g, gid_of("shackle", 0, g)) == [gid_of("master_link", 0, g)], r)
    key("Z", ctrl=True)
    return 0.8


@step
def s_x_chain_undo():
    if settle() == "again":
        return "again"
    check("Ctrl+Z after X: the piece is back, text and canvas", text() == S["x_chain_before"]
          and len(tree().nodes) == len(graph().nodes))
    return 0.3


delete("master_link", "x_branch")


@step
def s_x_branch():
    r = S["x_branch"]
    check("X on a piece with several below: it and everything below it go", r["after"] == r["before"] - 7, r)
    key("Z", ctrl=True)
    return 0.8


@step
def s_x_branch_undo():
    return settle()


delete("crane_hook", "x_start")


@step
def s_x_start():
    r = S["x_start"]
    check("X on the start: it stays, with the reason", r["after"] == r["before"] and r["bad"]
          and r["canvas"] == r["after"], r)
    return 0.3


# ----- Ctrl+C / Ctrl+V ---------------------------------------------------------------------------------------------------

@step
def s_paste():
    use_set(sets().b_hoist_two_legs)
    home()
    S["paste_n"] = len(graph().nodes)
    return 0.5


@step
def s_paste1():
    click(*node_xy(node(gid_of("shackle", 0))))
    return 0.4


@step
def s_paste2():
    key("C", *node_xy(node(gid_of("shackle", 0))), ctrl=True)
    return 0.3


@step
def s_paste3():
    key("V", *below_xy(node(gid_of("crane_hook"))), ctrl=True)
    return 0.5


@step
def s_paste4():
    if settle() == "again":
        return "again"
    g = graph()
    ok = len(g.nodes) == S["paste_n"] + 1 and len(tree().nodes) == len(g.nodes)
    check("Ctrl+V: the pasted shackle snapped in (under the crane hook, in between)", ok and
          g.kind(GL().kids(g, gid_of("crane_hook", 0, g))[0]) == "shackle", GN().STATE["msg"])
    return 0.3


# ----- the Client view ---------------------------------------------------------------------------------------------------

@step
def s_client():
    lock = mod("blender.lock")
    S["lock_was"] = lock.ON[0]
    lock.ON[0] = True
    S["c_before"] = text()
    n = node(gid_of("lift_point", 0))
    x, y = node_xy(n)
    tx, ty = below_xy(node(gid_of("crane_hook")))
    ev("MOUSEMOVE", "NOTHING", x, y)
    S["c_from"], S["c_to"] = (x, y), (tx, ty)
    return 0.3


@step
def s_client_press():
    x, y = S["c_from"]
    ev("LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 3):
        ev("MOUSEMOVE", "NOTHING", x + 6 * k, y - 4 * k)
    return 0.3


@step
def s_client_move():
    x, y = S["c_from"]
    tx, ty = S["c_to"]
    for k in range(1, 9):
        ev("MOUSEMOVE", "NOTHING", x + (tx - x) * k / 8, y + (ty - y) * k / 8)
    return 0.4


@step
def s_client_release():
    log("client drag: modal", [o.bl_idname for o in win0().modal_operators])
    ev("LEFTMOUSE", "RELEASE", *S["c_to"])
    return 0.5


@step
def s_client1():
    log("client drag: modal", [o.bl_idname for o in win0().modal_operators], "msg", GN().STATE["msg"])
    return 0.3


@step
def s_client2():
    if settle() == "again":
        return "again"
    want = GN().expected(graph())
    off = [n.get("fr_gid") for n in tree().nodes if abs(n.location.x - want[n["fr_gid"]][0]) > 1
           or abs(n.location.y - want[n["fr_gid"]][1]) > 1]
    check("the Client view: a drag is put back, the set unchanged", text() == S["c_before"] and not off
          and GN().STATE["msg"] == GN().CLIENT, GN().STATE["msg"])
    mod("blender.lock").ON[0] = S["lock_was"]
    return 0.3


# ----- a frame hung by two legs ------------------------------------------------------------------------------------------

@step
def s_frame():
    use_set(sets().s_spreader_two_legs)
    home()
    return 0.8


@step
def s_frame2():
    g = graph()
    sp = gid_of("spreader", 0, g)
    check("a frame hung by two legs: one spreader under both legs, no problems",
          len(GL().parents(g, sp)) == 2 and not GN().STATE["problems"], GN().STATE["summary"])
    shot("0545_6_frame_hung_by_two")
    return 0.3


# ----- speed: a drop at 41 and 190 nodes, with the redraw ----------------------------------------------------------------

def timing(n, limit, most):
    def a():
        use_set(lambda: sets().big(n), push=False)
        home()
        return 0.6

    def b():
        g = graph()
        lp = gid_of("lift_point", 0, g)
        parent = GL().parents(g, lp)[0]
        ms = []
        for _ in range(3):
            nn = tree().nodes.new(GN().IDNAME["lift_point"])
            p = node(parent)
            nn.location = (p.location.x, p.location.y)
            GN().STATE["dirty"] = False
            t0 = time.perf_counter()
            GN().reconcile()
            with ov():
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            ms.append((time.perf_counter() - t0) * 1000)
            with ov():
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
        # task 1022: the work counted. The clock read 51 - 161 ms at 190 nodes for the same work: drawn by software, by
        # chance three times as slow (red on 4 branches with everything as before)
        works = []
        for _ in range(3):
            nn = tree().nodes.new(GN().IDNAME["lift_point"])
            nn.location = tuple(node(parent).location)
            GN().STATE["dirty"] = False

            def drop():
                GN().reconcile()
                with ov():
                    bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            works.append(steady.steps(drop)[0])
        v = region().view2d
        z = v.view_to_region(100, 0, clip=False)[0] - v.view_to_region(0, 0, clip=False)[0]
        R["times"][f"drop_work_{n}"] = works
        work = min(works)
        best = min(ms)
        R["times"][f"drop_{n}"] = [round(x, 1) for x in ms]
        R["times"][f"draw_{n}"] = round(GN().STATE["draw_ms"] + GN().STATE["pixel_ms"], 1)
        check(f"a drop at {n} nodes is little work", 1000 < work <= most, f"{works} loop turns and calls, at most {most}; zoom {z:.0f} %")
        check(f"a drop at {n} nodes drawn in ≤ {limit:.0f} ms", best <= limit, f"{best:.1f} ms ({ms})")
        return 0.3
    a.__name__, b.__name__ = f"time_{n}_a", f"time_{n}_b"
    STEPS.extend([a, b])


timing(41, 150.0, 42_600)                # 28,415 on 30 Dec 2026
timing(190, 500.0, 12_600)               # 8,365: zoomed out to 15 % the nodes are drawn without words


# ----- task 0548: the fold "× n" ------------------------------------------------------------------------------------------

def badge_xy(gid):
    """The window point in the middle of a node's "× n" badge."""
    r = region()
    x0, y0, x1, y1 = GN().badge_box(node(gid), GN().fac())
    x, y = r.view2d.view_to_region((x0 + x1) / 2, (y0 + y1) / 2, clip=False)
    return r.x + x, r.y + y


def legs():
    g = graph()
    return GL().kids(g, gid_of("quad_set", 0, g))


@step
def s_fold_set():
    if settle() == "again":                           # the timings' refused drops take Blender's steps back first
        return "again"
    GN().STATE["fold_on"] = True
    GN().STATE["open"].clear()
    use_set(LS().template("4 legs"))
    home()
    log("fold set:", len(graph().nodes), "nodes,", len(tree().nodes), "drawn")
    return 0.8


@step
def s_fold_shown():
    if settle() == "again":
        return "again"
    log("fold shown:", len(graph().nodes), "nodes,", len(tree().nodes), "drawn,", GN().STATE["undos"], "undos")
    redraw()
    with ov():
        bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
    lg = legs()
    b = GN().STATE["badges"].get(lg[0])
    check("a 4-leg set: one leg drawn, with a badge × 4", len(tree().nodes) == 5 and b is not None and b[1] == 4,
          f"{len(tree().nodes)} nodes, badge {b}")
    shot("0548_1_four_legs_folded")
    S["fold_text"] = text()
    x, y = badge_xy(lg[0])
    click(x, y)
    return 0.6


@step
def s_fold_unfolded():
    check("a click on × 4 unfolds to four legs (the set unchanged)", len(tree().nodes) == 14
          and text() == S["fold_text"], f"{len(tree().nodes)} nodes · {GN().STATE['msg']}")
    shot("0548_2_four_legs_unfolded")
    check("Fold alike is offered while unfolded", GN().can_fold())
    with ov():
        bpy.ops.frgear.fold()
    return 0.6


@step
def s_fold_again():
    check("Fold alike: one leg again", len(tree().nodes) == 5 and not GN().can_fold(), len(tree().nodes))
    sh = GL().kids(graph(), legs()[0])[0]
    click(*node_xy(node(sh)))
    return 0.5


@step
def s_fold_selected():
    check("a folded node clicked: the words say a change goes to all four",
          GN().STATE["msg"] == "Changes go to all 4 shackles – unfold to change one.", GN().STATE["msg"])
    tools = region(kind="TOOLS")
    click(tools.x + tools.width // 2, tools.y + tools.height - 4)        # the first click into a region only focuses it
    return 0.4


@step
def s_fold_strip():
    click(*strip_cell("Swivel"))
    return 0.6


@step
def s_fold_edited():
    if settle() == "again":
        return "again"
    g = graph()
    n = sum(1 for x in g.nodes if x["kind"] == "swivel")
    check("a swivel on the folded leg goes to all four legs (still folded), and the words say so",
          n == 4 and len(tree().nodes) == 6 and GN().STATE["msg"].endswith("On all 4 shackles."),
          f"{n} swivels · {GN().STATE['msg']}")
    shot("0548_3_four_legs_edited")
    key("Z", ctrl=True)
    return 0.8


@step
def s_fold_undo():
    if settle() == "again":
        return "again"
    n = sum(1 for x in graph().nodes if x["kind"] == "swivel")
    check("one Ctrl+Z after an edit of a folded leg brings all four back as they were",
          text() == S["fold_text"] and n == 0 and len(tree().nodes) == 5, f"{n} swivels")
    return 0.3


def wide(folded):
    def a():
        if settle() == "again":
            return "again"
        GN().STATE["fold_on"] = folded
        GN().STATE["open"].clear()
        use_set(lambda: sets().big(200), push=False)
        home()
        return 0.8

    def b():
        ms = []
        for _ in range(5):
            redraw()
            with ov():
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            ms.append(GN().STATE["draw_ms"] + GN().STATE["pixel_ms"])
        g = graph()
        cols, rows = GL().size(g, GN().folding(g).hide)
        tag = "folded" if folded else "unfolded"
        R["times"][f"redraw_190_{tag}"] = [round(x, 1) for x in ms]
        R[f"columns_190_{tag}"] = [cols, rows, len(tree().nodes), round(zoom(), 3)]
        log(f"190 nodes {tag}: {cols} columns x {rows} rows, {len(tree().nodes)} nodes drawn, "
            f"redraw {min(ms):.1f} ms, zoom {zoom():.2f}")
        shot(f"0548_{4 if folded else 5}_190_nodes_{tag}")
        if folded:
            check("the 190-node set folded: 2 columns, drawn at 100 %", cols == 2 and abs(zoom() - 1.0) < 0.03,
                  R[f"columns_190_{tag}"])
        else:
            check("the 190-node set unfolded: 52 columns, the redraw slower than folded",
                  cols == 52 and min(ms) > min(R["times"]["redraw_190_folded"]), R[f"columns_190_{tag}"])
        return 0.3
    a.__name__, b.__name__ = f"wide_{folded}_a", f"wide_{folded}_b"
    STEPS.extend([a, b])


wide(True)
wide(False)


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)   # Blender saves preferences
    bpy.context.preferences.view.ui_scale = 1.0
    GN().ON_CLICK.clear()
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_gear_nodes.json"), "w"), indent=1,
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
        if S["again"] < 60:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
