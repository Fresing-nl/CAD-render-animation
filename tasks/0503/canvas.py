"""Study 0503 – route 1: Blender's own node editor, laid out top-down by us.

* A Python node tree "Lifting gear"; one node class per G1 kind, **with no sockets at all** – so Blender draws no link
  and nobody can draw one. (Probe ``probe_sockets.py``: ``NodeSocket.hide`` is refused on a linked socket and a new
  link un-hides a hidden one; a disabled socket (``enabled = False``) does hide its link and keeps it so after an
  update, Ctrl+Z and save + reopen – the other way, not needed here.)
* The set's text on the scene (``PROP``, G1's JSON – stand-in for the load's field) is the truth; the canvas is drawn
  from it: ``build`` puts every node where ``topdown.layout`` says.
* Our connectors: a ``SpaceNodeEditor`` POST_VIEW draw handler, straight lines (down, across, down), only for this
  tree type, at every zoom / pan.
* **Reconcile**: after a move, an add (Shift+A, the palette), a paste or a delete, a timer compares the canvas with the
  text: a moved node is dropped where it was let go (snap / in between / put back with the reason), a new node snaps
  in under the node it was let go over, a deleted one is taken out by the Remove rule. It waits while a transform runs
  (``Window.modal_operators``) and draws the snap mark meanwhile. It pushes NO undo step of its own: Blender's own
  step of the move holds the state before it, so one Ctrl+Z takes the move and the snap back together.
* Pictures on the nodes (``pictures.icon`` → ``template_icon``), a dot + use % from G1's ``rate``.
"""
from __future__ import annotations

import json
import math
import time

import bpy
import blf
import gpu
from gpu_extras.batch import batch_for_shader

import pictures as PIC
import topdown as TD

TREE = "FRGearTopDownTree"
PROP = "fr_gear_set"
CANVAS = "FR gear canvas"
WIDTH = 150                      # node width (Blender's units, before the UI scale)
COL = 172                        # column step
ROW = 172                        # row step (node height ~ 120 + room for the connectors)
PIC_SCALE = [3.4]                # the picture on a node: template_icon scale (x 20 px x UI scale)
LOOK = ["wide"]                  # "wide": picture left, use % right (low node, more rows fit) · "tall": picture above
LOOKS = {"wide": dict(WIDTH=176, COL=196, ROW=112, PIC=2.6), "tall": dict(WIDTH=150, COL=172, ROW=172, PIC=3.4),
         "compact": dict(WIDTH=176, COL=196, ROW=84, PIC=1.7)}


def set_look(name):
    """The node look: its width, the column and row steps and the picture's size."""
    global WIDTH, COL, ROW
    v = LOOKS[name]
    LOOK[0] = name
    WIDTH, COL, ROW, PIC_SCALE[0] = v["WIDTH"], v["COL"], v["ROW"], v["PIC"]
REACH = 120                      # how far (view units) from a node a drop still lands on it
LOAD_KG = [3000.0]               # the invented load (pump skid) for the dots
ANGLE = [30.0]

STATE = {"building": 0, "res": {}, "msg": "", "msg_bad": False, "hot": None, "hot_msg": "", "hot_ok": True,
         "times": [], "reconciles": [], "events": [], "clicks": [], "active": None, "dirty": False, "pending": False,
         "lock": lambda: False, "last_drop": None, "undos": 0, "pushes": 0}
DOT = {"ok": "STRIP_COLOR_04", "warn": "STRIP_COLOR_03", "bad": "STRIP_COLOR_01", "idle": "STRIP_COLOR_09"}
FAMILY = {"start": (0.20, 0.38, 0.24), "connector": (0.30, 0.31, 0.34), "leg": (0.26, 0.29, 0.40),
          "frame": (0.38, 0.32, 0.22), "hoist": (0.42, 0.27, 0.20), "end": (0.22, 0.33, 0.35), "group": (0.32, 0.24, 0.40)}


def family(kind):
    L = TD._ls()
    if kind in L.STARTS:
        return "start"
    if kind in L.LEGS:
        return "leg"
    if kind in ("spreader",):
        return "frame"
    if kind == "hoist":
        return "hoist"
    if kind == "lift_point":
        return "end"
    if kind == "group":
        return "group"
    return "connector"


def fac():
    p = bpy.context.preferences.system
    return p.ui_scale * p.pixel_size


# --------------------------------------------------------------------------------------------------------------------
# the text

def graph(scene=None):
    scene = scene or bpy.context.scene
    L = TD._ls()
    t = scene.get(PROP, "")
    return L.Graph.from_json(t) if t else L.Graph()


def write(g, scene=None):
    scene = scene or bpy.context.scene
    t = g.to_json()
    if scene.get(PROP) != t:
        scene[PROP] = t


# --------------------------------------------------------------------------------------------------------------------
# tree and nodes

class FRGearTopDownTree(bpy.types.NodeTree):
    """The load path of one lifting-gear set, top-down: the start at the top, every piece below the piece it hangs from"""
    bl_idname = TREE
    bl_label = "Lifting gear"
    bl_icon = "CON_CHILDOF"

    def update(self):
        if not STATE["building"]:
            mark_dirty("tree update")


class GearNodeBase:
    kind = ""
    bl_width_default = WIDTH
    bl_width_min = 60

    @classmethod
    def poll(cls, ntree):
        return ntree.bl_idname == TREE

    def init(self, context):
        self.use_custom_color = True
        self.color = FAMILY[family(self.kind)]
        self.width = WIDTH

    def copy(self, node):
        self["fr_from"] = node.get("gid", "")      # a pasted copy: which node it was copied from
        self["gid"] = ""

    def _data(self):
        return STATE.get("nodes", {}).get(self.get("gid", ""), {"kind": self.kind})

    def draw_label(self):  # noqa: C901
        d = self._data()
        L = TD._ls()
        k = self.kind
        if k == "lift_point":
            return f"Lift point {d.get('name', '')}".strip()
        if k == "chain":
            return f"Chain leg {d.get('diameter', 10):g} mm"
        if k == "shackle":
            return f"Shackle {d.get('wll', 4.75):g} t" + (" D" if d.get("style") == "d" else "")
        if k == "round_sling":
            return f"Round sling {d.get('wll', 2):g} t"
        if k == "group":
            return d.get("name") or "Group"
        if k == "hoist":
            return "Lever hoist" if PIC._hoist_kind(d) == "lever_hoist" else "Chain hoist"
        return L.TITLES.get(k, k)

    def draw_buttons(self, context, layout):
        if PLAIN[0] == "none":
            return
        if PLAIN[0] == "nopic":
            layout.label(text=self.draw_label())
            return
        if LOOK[0] == "compact":
            return self._draw_compact(layout)
        if LOOK[0] == "wide":
            return self._draw_wide(layout)
        d = self._data()
        col = layout.column(align=True)
        ic = PIC.icon(self.kind, d)
        r = col.row()
        r.alignment = "CENTER"
        if ic:
            r.template_icon(icon_value=ic, scale=PIC_SCALE[0])
        else:
            r.label(text="", icon=PIC.FALLBACK.get(self.kind, "DOT"))
        res = STATE["res"].get(self.get("gid", ""))
        r = col.row()
        r.alignment = "CENTER"
        if res is None:
            r.label(text="", icon=DOT["idle"])
        else:
            state, text = res
            r.label(text=text, icon=DOT[state])


def _draw_wide(self, layout):
    d = self._data()
    row = layout.row(align=False)
    ic = 0 if PIC_DRAW[0] == "gpu" else PIC.icon(self.kind, d)
    if PIC_DRAW[0] == "gpu":
        sub = row.row()                                  # the room; the picture is drawn by draw_view in one pass
        sub.ui_units_x = PIC_SCALE[0]
        sub.label(text="")
    elif ic:
        row.template_icon(icon_value=ic, scale=PIC_SCALE[0])
    else:
        row.label(text="", icon=PIC.FALLBACK.get(self.kind, "DOT"))
    col = row.column(align=True)
    res = STATE["res"].get(self.get("gid", ""))
    col.label(text=_detail(self.kind, d))
    if res is None:
        col.label(text="", icon=DOT["idle"])
    else:
        col.label(text=res[1] or "", icon=DOT[res[0]])


GearNodeBase._draw_wide = _draw_wide


def _draw_compact(self, layout):
    """One row: the picture, the dot, the numbers and the use % on one line (the node ~1/4 lower than wide)."""
    d = self._data()
    row = layout.row(align=False)
    if PIC_DRAW[0] == "gpu":
        sub = row.row()
        sub.ui_units_x = PIC_SCALE[0]
        sub.label(text="")
    else:
        ic = PIC.icon(self.kind, d)
        if ic:
            row.template_icon(icon_value=ic, scale=PIC_SCALE[0])
    res = STATE["res"].get(self.get("gid", ""))
    txt = _detail(self.kind, d, short=True)
    if res is not None and res[1]:
        txt = (txt + " · " if txt else "") + res[1].replace("load ", "")
    row.label(text=txt, icon=DOT["idle"] if res is None else DOT[res[0]])


GearNodeBase._draw_compact = _draw_compact


def _detail(kind, d, short=False):
    """One short line of the node's numbers (the rest in the side panel); ``short`` for the compact look."""
    if short and kind == "spreader":
        b = d.get("bottom")
        return f"{len(b) if isinstance(b, list) else 4} eyes"
    if short and kind in ("crane_hook", "hoist_hook", "fixed_point"):
        return f"{d.get('wll', 10):g} t"
    if short and kind == "lift_point":
        return "load"
    if kind == "chain":
        return f"G{d.get('grade', 8)} · {d.get('length', 2.5):g} m"
    if kind == "shackle":
        return ("D" if d.get("style") == "d" else "Bow") + (" · screw" if d.get("pin") == "screw" else "")
    if kind in ("quad_set", "master_link"):
        return str(d.get("ref", "")).replace("builtin:", "") or "Grade 8"
    if kind == "hoist":
        return str(d.get("ref", "")).replace("builtin:", "")
    if kind == "round_sling":
        return f"{d.get('length', 2):g} m"
    if kind == "spreader":
        b = d.get("bottom")
        return f"{len(b) if isinstance(b, list) else 4} padeyes"
    if kind in ("crane_hook", "hoist_hook", "fixed_point"):
        return f"SWL {d.get('wll', 10):g} t"
    if kind == "group":
        return "saved set"
    if kind == "lift_point":
        return "on the load"
    return ""


def _node_class(kind):
    L = TD._ls()
    return type(f"FRGEARTD_NODE_{kind}", (GearNodeBase, bpy.types.Node),
                {"bl_idname": f"FRGearTD_{kind}", "bl_label": L.TITLES.get(kind, kind), "kind": kind,
                 "bl_icon": PIC.FALLBACK.get(kind, "DOT"), "__doc__": L.TITLES.get(kind, kind)})


NODE_CLASSES = []
IDNAME, KIND_OF = {}, {}
PIC_DRAW = ["icon"]                                 # "icon" = template_icon per node; "gpu" = drawn by draw_view
SKIP_HALF = [True]                                  # pass over Blender's half-done steps on undo / redo
PLAIN = [""]                                       # timing breakdowns only: "none" / "nopic"


def make_classes():
    if NODE_CLASSES:
        return
    for k in TD._ls().KINDS:
        c = _node_class(k)
        NODE_CLASSES.append(c)
        IDNAME[k] = c.bl_idname
        KIND_OF[c.bl_idname] = k


def tree(make=True):
    t = bpy.data.node_groups.get(CANVAS)
    if t is None and make:
        STATE["building"] += 1
        try:
            t = bpy.data.node_groups.new(CANVAS, TREE)
        finally:
            STATE["building"] -= 1
    return t


def expected(g) -> dict:
    """{id: Blender location} of every node as the layout puts it (the set centred on x = 0)."""
    P = TD.layout(g, COL, ROW)
    if not P:
        return {}
    xs = [p[0] for p in P.values()]
    mid = (min(xs) + max(xs)) / 2 + WIDTH / 2
    return {i: (x - mid, -y) for i, (x, y) in P.items()}


def build(g, t=None, select=None):
    """The canvas made like the text: nodes by id (kept where they are, added, removed), every node at its place."""
    t = t or tree()
    STATE["nodes"] = {n["id"]: n for n in g.nodes}
    want = expected(g)
    STATE["building"] += 1
    try:
        have = {}
        for n in list(t.nodes):
            gid = n.get("gid", "")
            if gid in want and gid not in have and KIND_OF.get(n.bl_idname) == g.kind(gid):
                have[gid] = n
            else:
                t.nodes.remove(n)
        for nd in g.nodes:
            gid = nd["id"]
            n = have.get(gid)
            if n is None:
                n = t.nodes.new(IDNAME[nd["kind"]])
                n["gid"] = gid
                n.select = False
            x, y = want[gid]
            if abs(n.location.x - x) > 1e-3 or abs(n.location.y - y) > 1e-3:
                n.location = (x, y)
            if n.width != WIDTH:
                n.width = WIDTH
        if select is not None:
            for n in t.nodes:
                n.select = n.get("gid") == select
                if n.select:
                    t.nodes.active = n
    finally:
        STATE["building"] -= 1
    solve(g)


# --------------------------------------------------------------------------------------------------------------------
# dots and use %

def solve(g):
    t0 = time.perf_counter()
    L = TD._ls()
    res = {}
    probs = L.problems(g, solving=True)
    STATE["problems"] = probs
    if not probs:
        r = L.rate(g, angles=ANGLE[0], load=LOAD_KG[0])
        for row in r.rows:
            if row.use is None:
                continue
            u = row.use
            res[row.node] = ("bad" if u >= 1.0 else "warn" if u >= 0.8 else "ok", f"{u * 100:.0f} %")
        if r.rating:
            u = LOAD_KG[0] / r.rating
            for s in g.starts():
                res[s["id"]] = ("bad" if u >= 1.0 else "warn" if u >= 0.8 else "ok", f"load {u * 100:.0f} %")
        for e in g.ends():
            res[e["id"]] = ("ok", "")
        STATE["summary"] = (f"Rating {r.rating / 1000:.2f} t · load {LOAD_KG[0] / 1000:g} t" if r.rating else r.words)
    else:
        STATE["summary"] = probs[0]
    STATE["res"] = res
    STATE["solve_ms"] = (time.perf_counter() - t0) * 1000
    tag_redraw()


def tag_redraw():
    wm = bpy.context.window_manager
    for win in getattr(wm, "windows", []):
        for a in win.screen.areas:
            if a.type == "NODE_EDITOR":
                a.tag_redraw()


def say(text, bad=False):
    STATE["msg"], STATE["msg_bad"] = text, bad
    STATE["events"].append((round(time.perf_counter(), 3), text, bad))
    tag_redraw()


# --------------------------------------------------------------------------------------------------------------------
# reconcile: the canvas against the text, after Blender changed the canvas

def transforming() -> bool:
    for win in bpy.context.window_manager.windows:
        try:
            for op in win.modal_operators:
                if op.bl_idname.startswith(("TRANSFORM_OT", "NODE_OT_translate", "NODE_OT_select_box",
                                            "NODE_OT_add_", "NODE_OT_link", "NODE_OT_attach")):
                    return True
        except (AttributeError, ReferenceError):
            pass
    return False


def mark_dirty(why=""):
    STATE["dirty"] = True
    if not STATE["pending"] and not bpy.app.background:
        STATE["pending"] = True
        bpy.app.timers.register(_reconcile_timer, first_interval=0.0)


def _reconcile_timer():
    if transforming():
        return 0.05
    STATE["pending"] = False
    if STATE["dirty"]:
        STATE["dirty"] = False
        try:
            reconcile()
        except Exception as exc:  # noqa: BLE001 – a prototype: say it, never crash the app
            import traceback
            traceback.print_exc()
            say(f"(prototype) {exc}", True)
    return None


def _boxes(t, skip=(), ids=None):
    """{gid: (x0, y0, x1, y1)} of the drawn nodes in view units with y DOWN (from node.location and dimensions)."""
    f = fac()
    out = {}
    for n in t.nodes:
        gid = n.get("gid", "")
        if not gid or gid in skip or (ids is not None and gid not in ids):
            continue
        x0, y0 = n.location.x * f, -n.location.y * f
        w, h = (n.dimensions.x or WIDTH * f), (n.dimensions.y or 120 * f)
        out[gid] = (x0, y0, x0 + w, y0 + h)
    return out


def _drop_point(n):
    f = fac()
    return (n.location.x * f + (n.dimensions.x or WIDTH * f) / 2, -n.location.y * f)


def reconcile(t=None):
    """What Blender changed on the canvas, done to the text, and the canvas laid out again."""
    t0 = time.perf_counter()
    t = t or tree(make=False)
    scene = bpy.context.scene
    if t is None or scene is None:
        return
    g = graph(scene)
    text_before = scene.get(PROP)
    want = expected(g)
    ids = set(want)
    nodes = list(t.nodes)
    seen = {}
    new, moved, stale = [], [], []
    for n in nodes:
        gid = n.get("gid", "")
        if gid and gid in ids and gid not in seen:
            seen[gid] = n
            x, y = want[gid]
            if abs(n.location.x - x) > 2 or abs(n.location.y - y) > 2:
                moved.append(n)
        elif gid:
            stale.append(n)                           # a gid the text no longer has (after an undo): made again
        else:
            new.append(n)
    gone = [i for i in ids if i not in seen]
    what = None
    if STATE.get("text_wins"):
        STATE["text_wins"] = False
        build(g, t)
        STATE["hot"] = None
        return
    if STATE["lock"]():
        build(g, t)
        say("Client view: the set is shown, not changed.", True)
        return
    if gone:
        order = sorted(gone, key=lambda i: TD.depths(g).get(i, 0))
        msgs = []
        refused = False
        for i in order:
            if g.node(i) is None:
                continue
            ok, m = TD.remove(g, i)
            msgs.append(m)
            refused |= not ok
        what = ("remove", msgs)
        write(g, scene)
        build(g, t)
        say(" ".join(m for m in msgs if m) or "Removed.", refused)
    elif new:
        n = new[0]                                    # one new piece at a time (a paste of several: the first)
        kind = KIND_OF.get(n.bl_idname)
        pt = _drop_point(n)
        boxes = _boxes(t, ids=ids)
        tgt = TD.nearest(boxes, pt, REACH * fac())
        STATE["building"] += 1
        try:
            for x in new:
                t.nodes.remove(x)                    # the canvas is made again from the text below
        finally:
            STATE["building"] -= 1
        if tgt is None:
            if kind in TD._ls().STARTS:
                nid = TD.add_root(g, kind)
                write(g, scene)
                build(g, t, select=nid)
                say(f"A second {TD._t(kind)} beside the first: a tandem lift (shown – solved in a later version).")
            else:
                build(g, t)
                say("Drop it on a node: it snaps in below that node.", True)
            what = ("new", kind, tgt)
        else:
            d = TD.decide(g, tgt, kind)
            if d.ok:
                nid = TD.apply(g, d, kind)
                write(g, scene)
                build(g, t, select=nid)
                say(f"{TD._ls().TITLES[kind]} snapped in under the {TD._t(g.kind(tgt))}"
                    + (" (put in between)." if d.how == "between" else "."))
            else:
                build(g, t)
                say(d.message, True)
            what = ("new", kind, tgt, d.ok)
    elif moved:
        depth = TD.depths(g)
        n = min(moved, key=lambda x: depth.get(x.get("gid"), 0))
        gid = n.get("gid")
        branch = TD.below(g, gid) | {gid}
        tgt = TD.nearest(_boxes(t, skip=branch, ids=ids), _drop_point(n), REACH * fac())
        if tgt is None:
            build(g, t)
            say("Put back: drop it on a node to hang it there.", True)
        else:
            d = TD.decide(g, tgt, moving=gid)
            if d.ok and d.how != "same":
                TD.apply(g, d, moving=gid)
                write(g, scene)
                build(g, t, select=gid)
                say(f"{TD._ls().TITLES[g.kind(gid)]} now hangs from the {TD._t(g.kind(tgt))}"
                    + (" (put in between)." if d.how == "between" else "."))
            else:
                build(g, t)
                say(d.message if not d.ok else "Put back in its place.", not d.ok)
        what = ("move", gid, tgt)
    elif stale:
        build(g, t)
    else:
        STATE["nodes"] = {x["id"]: x for x in g.nodes}
    if what and text_before != scene.get(PROP):
        _push("Gear: " + what[0])
    if what:
        STATE["reconciles"].append((what, round((time.perf_counter() - t0) * 1000, 2)))
        STATE["last_drop"] = what
    STATE["hot"] = None


# --------------------------------------------------------------------------------------------------------------------
# drawing: connectors, the snap mark, the message by the mouse

_SH = {}


def _shader():
    if "line" not in _SH:
        _SH["line"] = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    return _SH["line"]


def _hot_during_move(t):
    """While a node is dragged: the node it would land on, and what would happen."""
    if not transforming():
        STATE["hot"] = None
        return
    g = graph()
    want = expected(g)
    sel = [n for n in t.nodes if n.select]
    if not sel:
        return
    depth = TD.depths(g)
    known = [n for n in sel if n.get("gid") in want]
    n = min(known, key=lambda x: depth.get(x.get("gid"), 0)) if known else sel[0]
    gid = n.get("gid", "")
    skip = (TD.below(g, gid) | {gid}) if gid in want else {gid}
    bx = _boxes(t, skip=skip)
    tgt = TD.nearest(bx, _drop_point(n), REACH * fac())
    STATE["hot"] = tgt
    STATE["hot_dbg"] = {"node": gid, "pt": [round(v, 1) for v in _drop_point(n)], "sel": [x.get("gid") for x in sel],
                        "boxes": {k: [round(v, 1) for v in b] for k, b in list(bx.items())[:3]}}
    if tgt is None:
        STATE["hot_msg"], STATE["hot_ok"] = "Drop it on a node: it snaps in below that node.", False
        return
    d = TD.decide(g, tgt, moving=gid) if gid in want else TD.decide(g, tgt, KIND_OF.get(n.bl_idname))
    if d.ok:
        STATE["hot_msg"] = f"Snaps in under the {TD._t(g.kind(tgt))}" + (" (in between)" if d.how == "between" else "")
    else:
        STATE["hot_msg"] = d.message
    STATE["hot_ok"] = d.ok
    STATE["hot_pt"] = _drop_point(n)


def draw_view():
    space = bpy.context.space_data
    t = getattr(space, "edit_tree", None)
    if t is None or t.bl_idname != TREE:
        return
    t0 = time.perf_counter()
    f = fac()
    by = {n.get("gid", ""): n for n in t.nodes}
    g = graph()
    segs = []
    gap = (ROW * f) * 0.5
    for k in g.links:
        a, b = by.get(k.get("from")), by.get(k.get("to"))
        if a is None or b is None:
            continue
        ax = a.location.x * f + a.dimensions.x / 2
        ay = a.location.y * f - a.dimensions.y
        bx = b.location.x * f + b.dimensions.x / 2
        by_ = b.location.y * f
        mid = by_ + min(gap * 0.45, (ay - by_) * 0.5)
        segs += [(ax, ay), (ax, mid), (ax, mid), (bx, mid), (bx, mid), (bx, by_)]
    sh = _shader()
    vp = gpu.state.viewport_get()
    if segs:
        batch = batch_for_shader(sh, "LINES", {"pos": [(x, y, 0.0) for x, y in segs]})
        sh.bind()
        sh.uniform_float("viewportSize", (vp[2], vp[3]))
        sh.uniform_float("lineWidth", 2.0)
        sh.uniform_float("color", (0.80, 0.80, 0.78, 1.0))
        batch.draw(sh)
    if PIC_DRAW[0] == "gpu":
        _draw_pictures(t, f)
    _hot_during_move(t)
    hot = by.get(STATE["hot"]) if STATE["hot"] else None
    if hot is not None:
        x0, y1 = hot.location.x * f - 6, hot.location.y * f + 6
        x1, y0 = x0 + hot.dimensions.x + 12, y1 - hot.dimensions.y - 12
        col = (0.30, 0.65, 1.0, 1.0) if STATE["hot_ok"] else (0.95, 0.30, 0.25, 1.0)
        dash = []
        for (p, q) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            L = math.dist(p, q)
            k = max(1, int(L / 14))
            for i in range(0, k, 2):
                dash += [(p[0] + (q[0] - p[0]) * i / k, p[1] + (q[1] - p[1]) * i / k, 0),
                         (p[0] + (q[0] - p[0]) * (i + 1) / k, p[1] + (q[1] - p[1]) * (i + 1) / k, 0)]
        if STATE["hot_ok"]:                           # the snap mark: a short line + arrow down from the node
            cx = (x0 + x1) / 2
            dash += [(cx, y0, 0), (cx, y0 - 18 * f, 0), (cx - 7 * f, y0 - 10 * f, 0), (cx, y0 - 18 * f, 0),
                     (cx + 7 * f, y0 - 10 * f, 0), (cx, y0 - 18 * f, 0)]
        batch = batch_for_shader(sh, "LINES", {"pos": dash})
        sh.bind()
        sh.uniform_float("viewportSize", (vp[2], vp[3]))
        sh.uniform_float("lineWidth", 2.5)
        sh.uniform_float("color", col)
        batch.draw(sh)
    STATE["draw_ms"] = (time.perf_counter() - t0) * 1000


def _draw_pictures(t, f):
    """Every node's picture as a textured square, one batch per picture (instead of a template_icon per node)."""
    if "img" not in _SH:
        _SH["img"] = gpu.shader.from_builtin("IMAGE")
    sh = _SH["img"]
    side = PIC_SCALE[0] * 20 * f
    groups = {}
    for n in t.nodes:
        gid = n.get("gid", "")
        d = STATE["nodes"].get(gid)
        if d is None or n.hide:
            continue
        tex = PIC.texture(n.kind, d)
        if tex is None:
            continue
        at = PIC_AT.get(LOOK[0], (7.0, 25.0))
        x0 = n.location.x * f + at[0] * f
        y1 = n.location.y * f - at[1] * f
        groups.setdefault(id(tex), [tex, []])[1].append((x0, y1 - side, x0 + side, y1))
    gpu.state.blend_set("ALPHA")
    for tex, quads in groups.values():
        pos, uv = [], []
        for x0, y0, x1, y1 in quads:
            pos += [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]
            uv += [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]
        b = batch_for_shader(sh, "TRIS", {"pos": pos, "texCoord": uv})
        sh.bind()
        sh.uniform_sampler("image", tex)
        b.draw(sh)
    gpu.state.blend_set("NONE")


PIC_AT = {"wide": (7.0, 25.0), "compact": (7.0, 24.0), "tall": (40.0, 25.0)}   # picture's top left (view units)


def draw_pixel():
    """The message while a piece is dragged (beside the mouse), and the click → 0476 hook."""
    ctx = bpy.context
    space = ctx.space_data
    t = getattr(space, "edit_tree", None)
    if t is None or t.bl_idname != TREE:
        return
    if transforming():
        STATE["was_moving"] = True
    elif STATE.get("was_moving"):
        STATE["was_moving"] = False             # a drag ended: Blender calls no tree update for a move
        mark_dirty("move ended")
    n = t.nodes.active
    gid = n.get("gid") if n is not None else None
    if gid and gid != STATE["active"]:
        STATE["active"] = gid
        STATE["clicks"].append(gid)              # G2: ON_CLICK → 0476's "show these parts"
    if STATE["hot"] is None and not (transforming() and STATE.get("hot_msg")):
        return
    if not transforming():
        return
    reg = ctx.region
    f = fac()
    x, y = STATE.get("hot_pt", (0, 0))
    px, py = reg.view2d.view_to_region(x, -y, clip=False)
    font = 0
    blf.size(font, 13 * f)
    text = STATE["hot_msg"]
    w, h = blf.dimensions(font, text)
    bx, byy = px + 14, py - 30
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    bb = batch_for_shader(sh, "TRIS", {"pos": [(bx - 6, byy - 6), (bx + w + 6, byy - 6), (bx + w + 6, byy + h + 6),
                                               (bx - 6, byy - 6), (bx + w + 6, byy + h + 6), (bx - 6, byy + h + 6)]})
    gpu.state.blend_set("ALPHA")
    sh.bind()
    sh.uniform_float("color", (0.10, 0.10, 0.11, 0.92))
    bb.draw(sh)
    blf.position(font, bx, byy, 0)
    blf.color(font, *((0.55, 0.80, 1.0, 1.0) if STATE["hot_ok"] else (1.0, 0.45, 0.40, 1.0)))
    blf.draw(font, text)
    gpu.state.blend_set("NONE")


# --------------------------------------------------------------------------------------------------------------------
# adding without a drag: click a node, then a piece of gear

PALETTE = ("shackle", "master_link", "quad_set", "hook", "swivel", "chain", "wire", "round_sling", "hoist",
           "spreader", "lift_point", "crane_hook")


class FRGEARTD_OT_add(bpy.types.Operator):
    """Hangs this piece of gear below the node you clicked (or in between, when that node's place below is taken)"""
    bl_idname = "frgeartd.add"
    bl_label = "Add below"
    bl_options = {"REGISTER", "UNDO"}

    kind: bpy.props.StringProperty()

    def execute(self, context):
        t = tree(make=False)
        g = graph(context.scene)
        if STATE["lock"]():
            self.report({"WARNING"}, "Client view: the set is shown, not changed.")
            return {"CANCELLED"}
        act = t.nodes.active if t is not None else None
        gid = act.get("gid") if act is not None and act.select else None
        if not gid or g.node(gid) is None:
            if self.kind in TD._ls().STARTS:
                nid = TD.add_root(g, self.kind)
                write(g, context.scene)
                build(g, t, select=nid)
                say("A second start beside the first: a tandem lift (shown – solved in a later version).")
                return {"FINISHED"}
            say("Click a node first, then the piece of gear: it hangs below that node.", True)
            return {"CANCELLED"}
        d = TD.decide(g, gid, self.kind)
        if not d.ok:
            say(d.message, True)
            return {"CANCELLED"}
        nid = TD.apply(g, d, self.kind)
        write(g, context.scene)
        build(g, t, select=nid)
        say(f"{TD._ls().TITLES[self.kind]} snapped in under the {TD._t(g.kind(gid))}"
            + (" (put in between)." if d.how == "between" else "."))
        return {"FINISHED"}


class FRGEARTD_OT_card(bpy.types.Operator):
    """Starts the set from a card"""
    bl_idname = "frgeartd.card"
    bl_label = "Use this card"
    bl_options = {"REGISTER", "UNDO"}

    card: bpy.props.StringProperty()

    def execute(self, context):
        import sets as S
        g = S.SETS[self.card]() if self.card in S.SETS else TD._ls().template(self.card)
        write(g, context.scene)
        build(g, tree())
        say("Drag a piece onto a node, or click a node and then a piece of gear: it snaps in below.")
        return {"FINISHED"}


class FRGEARTD_PT_gear(bpy.types.Panel):
    """The gear strip at the canvas's left: a picture per piece – click a node, then a piece"""
    bl_space_type = "NODE_EDITOR"
    bl_region_type = "TOOLS"
    bl_label = "Add gear"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return getattr(context.space_data, "tree_type", "") == TREE

    def draw(self, context):
        layout = self.layout
        layout.label(text="Add below the clicked node")
        grid = layout.grid_flow(columns=2, even_columns=True, align=False)
        for k in PALETTE:
            col = grid.column(align=True)
            ic = PIC.icon(k, TD.DEFAULTS.get(k, {}))
            r = col.row()
            r.alignment = "CENTER"
            if ic:
                r.template_icon(icon_value=ic, scale=2.0)
            col.operator("frgeartd.add", text=TD._ls().TITLES[k]).kind = k


# --------------------------------------------------------------------------------------------------------------------
# header: our line for our tree (Blender's for every other tree)

_ORIG = {}


def _header(self, context):
    space = context.space_data
    if getattr(space, "tree_type", "") != TREE:
        return _ORIG["draw"](self, context)
    layout = self.layout
    layout.template_header()
    row = layout.row(align=True)
    row.menu("NODE_MT_view")
    row.menu("NODE_MT_add")
    layout.separator_spacer()
    sub = layout.row()
    msg = STATE["msg"] or STATE.get("summary", "")
    sub.alert = STATE["msg_bad"]
    sub.label(text=msg, icon="ERROR" if STATE["msg_bad"] else "INFO")
    layout.separator_spacer()
    layout.label(text=STATE.get("summary", "") if STATE["msg"] else "")


def _swap_header():
    cls = bpy.types.NODE_HT_header
    if not hasattr(cls.draw, "_draw_funcs"):
        cls._dyn_ui_initialize()
    funcs = cls.draw._draw_funcs
    for i, fn in enumerate(funcs):
        if getattr(fn, "__qualname__", "").startswith("NODE_HT_header.draw"):
            _ORIG["draw"] = fn
            funcs[i] = _header
            return True
    return False


def _unswap_header():
    funcs = getattr(bpy.types.NODE_HT_header.draw, "_draw_funcs", [])
    for i, fn in enumerate(funcs):
        if fn is _header:
            funcs[i] = _ORIG["draw"]


# --------------------------------------------------------------------------------------------------------------------
# Shift+A: our kinds only, in our tree only

def _menu():
    import nodeitems_utils
    from nodeitems_utils import NodeCategory, NodeItem

    class Cat(NodeCategory):
        @classmethod
        def poll(cls, context):
            return getattr(context.space_data, "tree_type", "") == TREE
    L = TD._ls()
    fams = (("FRGTD_START", "Start", L.STARTS), ("FRGTD_CONN", "Fittings", L.CONNECTORS), ("FRGTD_LEGS", "Legs", L.LEGS),
            ("FRGTD_OTHER", "Beams, hoists, ends", ("spreader", "hoist", "lift_point")))
    return nodeitems_utils, [Cat(i, lab, items=[NodeItem(IDNAME[k]) for k in ks]) for i, lab, ks in fams]


_H = []


def _half_done(t):
    """True when the canvas does not match the text: one of Blender's own steps inside a drop (Add node, Move,
    Delete) that our snap step follows. Such a step shows nothing the user made."""
    if t is None:
        return False
    try:
        want = expected(graph())
    except Exception:  # noqa: BLE001
        return False
    seen = set()
    for n in t.nodes:
        gid = n.get("gid", "")
        if gid not in want or gid in seen:
            return True
        seen.add(gid)
        x, y = want[gid]
        if abs(n.location.x - x) > 2 or abs(n.location.y - y) > 2:
            return True
    return len(seen) != len(want)


def _step_again(redo):
    def f():
        wm = bpy.context.window_manager
        win = next(iter(wm.windows), None)
        try:
            with bpy.context.temp_override(window=win, screen=win.screen):
                (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()
        except (RuntimeError, AttributeError):          # the end of the history: stay, and the text wins
            STATE["auto"] = 0
            STATE["text_wins"] = True
            mark_dirty("undo end")
        return None
    return f


def _after_undo(redo):
    """After Ctrl+Z / Ctrl+Shift+Z the TEXT wins: the canvas is made again from it, a half-done drop (a raw node still
    lying where Shift+A or a drag left it) is dropped, nothing is snapped again. A half-done step is passed over at
    once (Ctrl+Z goes on to the step before it), so one Ctrl+Z undoes one snap."""
    STATE["undos"] += 1
    t = tree(make=False)
    if SKIP_HALF[0] and _half_done(t) and STATE.get("auto", 0) < 4:
        STATE["auto"] = STATE.get("auto", 0) + 1
        STATE["skipped"] = STATE.get("skipped", 0) + 1
        bpy.app.timers.register(_step_again(redo), first_interval=0.0)
        return
    STATE["auto"] = 0
    STATE["text_wins"] = True
    mark_dirty("undo")


@bpy.app.handlers.persistent
def _on_undo(_d=None):
    _after_undo(False)


@bpy.app.handlers.persistent
def _on_redo(_d=None):
    _after_undo(True)


def _push(message):
    """One undo step for what the canvas changed in the text (a snap, a removal, a move)."""
    if bpy.app.background:
        return
    wm = bpy.context.window_manager
    win = next(iter(wm.windows), None)
    if win is None:
        return
    with bpy.context.temp_override(window=win, screen=win.screen):
        bpy.ops.ed.undo_push(message=message)
    STATE["pushes"] += 1


@bpy.app.handlers.persistent
def _on_load(_d=None):
    t = tree(make=False)
    if t is not None and bpy.context.scene.get(PROP):
        build(graph(), t)


def register():
    make_classes()
    for c in (FRGearTopDownTree, *NODE_CLASSES, FRGEARTD_OT_add, FRGEARTD_OT_card, FRGEARTD_PT_gear):
        bpy.utils.register_class(c)
    nu, cats = _menu()
    try:
        nu.unregister_node_categories("FR_GEAR_TD")
    except KeyError:
        pass
    nu.register_node_categories("FR_GEAR_TD", cats)
    if not bpy.app.background:
        _H.append(bpy.types.SpaceNodeEditor.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
        _H.append(bpy.types.SpaceNodeEditor.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
        _swap_header()
    bpy.app.handlers.load_post.append(_on_load)
    bpy.app.handlers.undo_post.append(_on_undo)
    bpy.app.handlers.redo_post.append(_on_redo)


def unregister():
    import nodeitems_utils
    try:
        nodeitems_utils.unregister_node_categories("FR_GEAR_TD")
    except KeyError:
        pass
    while _H:
        bpy.types.SpaceNodeEditor.draw_handler_remove(_H.pop(), "WINDOW")
    if _ORIG:
        _unswap_header()
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    for h, f in ((bpy.app.handlers.undo_post, _on_undo), (bpy.app.handlers.redo_post, _on_redo)):
        if f in h:
            h.remove(f)
    for c in reversed((FRGearTopDownTree, *NODE_CLASSES, FRGEARTD_OT_add, FRGEARTD_OT_card, FRGEARTD_PT_gear)):
        bpy.utils.unregister_class(c)
