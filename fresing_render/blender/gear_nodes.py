"""The lifting-gear canvas, top-down (task 0545, Lifting G2a; study 0503's route 1 made real).

Blender's own node editor holds a "Lifting gear" tree whose nodes have **no sockets** (Blender's links are never used:
a hidden linked socket still draws its link – study 0503). **The set's text on the load is the truth** (``KEY`` on the
load object, G1's JSON, ``core/lifting_set``); the canvas tree is DERIVED: made from the text (``build``), laid out by
``core/gear_layout`` after every change, saved with the file but never read back as the truth (a load makes it again –
``fields.json``: ``fr_gid`` / ``fr_from`` / ``fr_gear_load`` derived, ``fr_gear_set`` a choice).

* **Our layer** (a ``POST_VIEW`` + ``POST_PIXEL`` draw handler, only in this tree): the elbow lines (down, across in
  the gap, down), the **calm node look** (owner's note b, 5 Dec: one look for every kind – Blender draws every Python
  node's title bar in its "Input" red, which a script cannot change: our layer lays the node body's own theme colour
  over it, so a node is one plain card), the gear picture (one batch per picture, from ``gear_pictures.texture`` of
  task 0544, a grey square until it is there), the status dot and the line "Bow 4.75 t · 30 %" with the use % in amber /
  red over its limits, the snap mark and the outcome beside the mouse while a piece is dragged (wrapped, inside the
  canvas).
* **The tidy-up** (``reconcile``): after a move, Shift+A, a paste or X, a timer that waits while a transform runs
  compares the canvas with the text and does to the text what Blender did to the canvas by the snap rules
  (``gear_layout.decide`` / ``apply`` / ``remove`` / ``paste_branch``), then makes the canvas again from the text and
  pushes ONE undo step. After Ctrl+Z / Ctrl+Shift+Z **the text wins**: Blender's own half-done step inside a drop is
  passed over at once. A drop that is refused or puts back takes Blender's own steps of it back at once
  (``_take_back``), so no Ctrl+Z ever shows the same set again (study 0503's "extra empty step": the Move step a
  put-back drop left behind).
* **The gear strip** (pick 2 + note a): the node editor's toolbar region beside the canvas, drawn by our layer – big
  pictures (``gear_pictures.texture(…, 256)``) in 2 columns with the name under each, grouped, the user's own items
  under "My items"; a click with a node selected = the piece snaps in below it (``ops_gear_nodes``); its width kept in
  ``<config>/fresing_gear_strip.json``.
* **The fold "× n"** (task 0548, 0503 pick 4): 3 or more alike branches under one node are drawn once, with a badge
  "× n" on the drawn branch's top node (``gear_layout.fold``); a click on the badge unfolds them, "Fold alike" in the
  header folds again. An edit of a folded branch – a piece added, pasted or removed – goes to every repeat at once (one
  write, one undo step) and the words say so. Which parents are unfolded lives in ``STATE["open"]`` while the window
  is open: a view only, **nothing of it is saved in the project**.
* **For 0546 (the window):** ``canvas(area, load)``, ``select_node(id)``, ``selected()``, ``add(kind, under=id)``,
  ``graph(load)`` / ``set_graph(load, g)``, ``home(area)``, ``ON_CLICK`` (a clicked node's id), ``ON_CHANGE`` (the load,
  the set, what happened), ``LOAD_INPUT`` (the load's mass and leg angles for the dots).
"""
from __future__ import annotations

import json
import math
import os
import re
import time

import bpy

from .areas import set_regions, window_of
from ..core import gear_layout as GL
from ..core import lifting_set as LS
from ..core import units_text as UT

TREE = "FRGearTree"
CANVAS = "FR gear canvas"
KEY = "fr_gear_set"              # on the load (an object or a scene): the set's text – the truth
GID = "fr_gid"                   # on a canvas node: its id in the set (derived)
FROM = "fr_from"                 # on a pasted / duplicated canvas node: the id it was copied from (derived)
LOAD_KEY = "fr_gear_load"        # on the canvas tree: which load it shows ("OB:<name>" / "SC:<name>"; derived)
WIDTH = 184                      # node width (node units = px at 100 %): picture + dot + the name over its use %
COL = 200                        # column step
ROW = 92                         # row step
PIC = 52                         # the picture on a node (px at 100 %; owner 7 Dec: "bigger node pictures", was 34)
TEXT = 11.0                      # the node words (px at 100 %): never smaller than the panel's text (owner, task 0546)
HEADER = 20                      # Blender's node title strip (px at 100 %, U.widget_unit)
BODY = 1.70                      # the body's empty row (× one row): the node ~NODE_H px high
NODE_H = 70                      # the node's height (px at 100 %) before Blender has drawn it
REACH = 120                      # how far (node units) from a node a drop still lands on it
STRIP_WIDTH = 216                # the gear strip's width at first (px at 100 %)
STRIP_FILE = "fresing_gear_strip.json"
STRIP_ENV = "FRESING_GEAR_STRIP_STORE"

ON_CLICK: list = []              # f(node id): a node was clicked (0476b: "show these parts")
ON_CHANGE: list = []             # f(load, graph, what): the set's text changed (what: "snap", "move", "remove" …)
# f(load) -> (load mass kg or None, leg angles: one number or {leg id: degrees}) – the window gives the real ones
LOAD_INPUT: list = []
POINT_LABEL: list = []           # task 0546: f(node dict) -> a lift point's line ("Point 2 · picked") or None
WRAP_PICKED = "pick the spot"    # task 0604b: a round-part end whose spot is not picked yet ("A · pick the spot")

STATE = {"building": 0, "res": {}, "msg": "", "msg_bad": False, "hot": None, "hot_msg": "", "hot_ok": True,
         "hot_pt": (0.0, 0.0), "active": None, "dirty": False, "pending": False, "last": None, "undos": 0,
         "pushes": 0, "skipped": 0, "auto": 0, "text_wins": False, "nodes": {}, "summary": "", "summary_state": "", "problems": [],
         "times": [], "g_text": None, "g": None, "was_moving": False, "selection": (), "draw_ms": 0.0,
         "pixel_ms": 0.0, "last_sel": None, "blender_step": False, "taking_back": 0, "took_back": 0, "strip": {}, "hover": None, "strip_set": None,
         "open": {}, "fold_on": True, "fold": (None, None), "badges": {}, "over": None}


def fac() -> float:
    """Blender's own size factor (UI scale x the screen's DPI): what it multiplies a node's place and width by.
    Never times ``pixel_size`` – that is the line width, already part of it (at 200 % it doubled everything)."""
    f = float(bpy.context.preferences.system.ui_scale)
    return f if f > 0 else 1.0                     # Blender as a module: no pixels


# --------------------------------------------------------------------------------------------------------------------
# the load and its text

def _ref(load) -> str:
    if isinstance(load, bpy.types.Scene):
        return "SC:" + load.name
    if isinstance(load, bpy.types.Object):
        return "OB:" + load.name
    if type(load).__name__ == "FRLiftLoad":           # task 0546: a load of the lifting plan (its scene + name)
        return "LD:" + load.id_data.name + "\t" + load.name
    return ""


def canvas_tree(make: bool = True):
    t = bpy.data.node_groups.get(CANVAS)
    if t is not None and t.bl_idname != TREE:
        t = None
    if t is None and make:
        STATE["building"] += 1
        try:
            t = bpy.data.node_groups.new(CANVAS, TREE)
            t.use_fake_user = True             # kept in the file with no user (no editor shows it yet)
        finally:
            STATE["building"] -= 1
    return t


def load_of(tree=None):
    """The load the canvas shows (an object or a scene), or the scene when it names none."""
    t = tree if tree is not None else canvas_tree(make=False)
    ref = t.get(LOAD_KEY, "") if t is not None else ""
    kind, _, name = ref.partition(":")
    if kind == "OB":
        ob = bpy.data.objects.get(name)
        if ob is not None:
            return ob
    elif kind == "SC":
        sc = bpy.data.scenes.get(name)
        if sc is not None:
            return sc
    elif kind == "LD":                                # task 0546: a load of the lifting plan
        sname, _, lname = name.partition("\t")
        sc = bpy.data.scenes.get(sname)
        ld = next((x for x in sc.fresing.lifting.loads if x.name == lname), None) if sc is not None else None
        if ld is not None:
            return ld
    return bpy.context.scene


def graph(load=None) -> LS.Graph:
    """The set on a load (an empty set when it has none). Parsed once per text."""
    load = load if load is not None else load_of()
    text = load.get(KEY, "") if load is not None else ""
    if STATE["g_text"] is not None and text == STATE["g_text"] and STATE["g"] is not None:
        return LS.Graph(STATE["g"].data())
    try:
        g = LS.Graph.from_json(text) if text else LS.Graph()
    except (ValueError, TypeError):
        g = LS.Graph()
    STATE["g_text"], STATE["g"] = text, g
    return LS.Graph(g.data())


def _graph_ro(load=None) -> LS.Graph:
    """The parsed set without a copy (drawing only – never changed)."""
    load = load if load is not None else load_of()
    text = load.get(KEY, "") if load is not None else ""
    if STATE["g_text"] == text and STATE["g"] is not None:
        return STATE["g"]
    graph(load)
    return STATE["g"]


def write(g, load=None, what: str = "") -> bool:
    """The set's text on the load (only when it changed); the ``ON_CHANGE`` hooks hear of it."""
    load = load if load is not None else load_of()
    t = g.to_json()
    if load.get(KEY) == t:
        return False
    load[KEY] = t
    _NTEX.clear()                   # a node's settings may have changed in place: its picture is asked again
    for f in list(ON_CHANGE):
        try:
            f(load, g, what)
        except Exception as exc:  # noqa: BLE001 – a hook never stops the canvas
            print("Fresing Render: a gear canvas hook failed:", exc)
    return True


def set_graph(load, g, what: str = "set") -> None:
    """Put a set on a load and show it when the canvas shows that load."""
    write(LS.as_graph(g), load, what)
    t = canvas_tree(make=False)
    if t is not None and load_of(t) == load:
        build(graph(load), t)


# --------------------------------------------------------------------------------------------------------------------
# the tree and its nodes

class FRGearTree(bpy.types.NodeTree):
    """The pieces of one lifting-gear set, top-down: the start at the top, every piece below the piece it hangs from"""
    bl_idname = TREE
    bl_label = "Lifting gear"
    bl_icon = "CON_CHILDOF"

    def update(self):
        if not STATE["building"]:
            STATE["blender_step"] = True             # one of Blender's node operators changed the canvas
            mark_dirty()


class GearNodeBase:
    """A piece of gear on the canvas: no sockets; our layer draws its picture, dot and line."""
    kind = ""
    bl_width_default = WIDTH
    bl_width_min = 60

    @classmethod
    def poll(cls, ntree):
        return ntree.bl_idname == TREE

    def init(self, context):
        self.width = WIDTH

    def copy(self, node):
        self[FROM] = node.get(GID, "")             # a pasted or duplicated copy: which piece it was copied from
        self[GID] = ""

    def draw_label(self):
        return " "                                 # our layer writes the node's line (a calm title strip)

    def draw_buttons(self, context, layout):
        row = layout.row()
        row.scale_y = BODY
        row.label(text="")


NODE_CLASSES: list = []
IDNAME: dict = {}
KIND_OF: dict = {}


def _make_classes():
    if NODE_CLASSES:
        return
    for k in LS.KINDS:
        title = LS.TITLES.get(k, k)
        c = type(f"FRGEAR_NODE_{k}", (GearNodeBase, bpy.types.Node),
                 {"bl_idname": f"FRGear_{k}", "bl_label": title, "kind": k, "bl_icon": "NONE",
                  "__doc__": f"{title} – a piece of the lifting-gear set"})
        NODE_CLASSES.append(c)
        IDNAME[k] = c.bl_idname
        KIND_OF[c.bl_idname] = k


def _load_ref() -> str:
    t = canvas_tree(make=False)
    return t.get(LOAD_KEY, "") if t is not None else ""


def opened() -> set:
    """The parents whose alike branches the user unfolded on the set shown (task 0548; in memory only)."""
    return STATE["open"].setdefault(_load_ref(), set())


def folding(g) -> GL.Fold:
    """The fold of a set as the canvas shows it now (kept per text and unfolded parents)."""
    if not STATE["fold_on"]:
        return GL.fold(g, on=False)
    text = STATE["g_text"] if g is STATE["g"] and STATE["g_text"] is not None else g.to_json()
    key = (text, frozenset(opened()), STATE["fold_on"])
    if STATE["fold"][0] != key:
        STATE["fold"] = (key, GL.fold(g, opened(), STATE["fold_on"]))
    return STATE["fold"][1]


def unfold(gid: str) -> bool:
    """Open the folded group whose drawn top is ``gid``: its repeats are drawn again (a view: no undo step)."""
    t = canvas_tree(make=False)
    if t is None:
        return False
    g = graph(load_of(t))
    grp = folding(g).group_of(gid)
    if grp is None:
        return False
    opened().add(grp[0])
    build(g, t, select=gid)
    say(f"Unfolded: {plural_word(len(grp[1]), g.kind(gid))} – each one is changed on its own now.")
    return True


def fold_all() -> bool:
    """Fold every group of alike branches again (Fold alike)."""
    t = canvas_tree(make=False)
    if t is None or not opened():
        return False
    opened().clear()
    g = graph(load_of(t))
    build(g, t)
    n = len(folding(g).badge)
    say(f"Folded: alike branches drawn once ({plural_word(n, 'group')})." if n else "Nothing alike to fold.")
    return True


def can_fold() -> bool:
    """True when something is unfolded that would fold (the header's Fold alike)."""
    t = canvas_tree(make=False)
    if t is None or not opened():
        return False
    g = _graph_ro(load_of(t))
    return STATE["fold_on"] and any(p in opened() and len(tops) >= GL.FOLD_FROM for p, tops in GL.alike(g))


def plural_word(n: int, kind_or_word: str) -> str:
    from ..core.words import plural
    w = GL.word(kind_or_word) if kind_or_word in LS.TITLES else kind_or_word
    return plural(n, w)


def mirrors(gid: str, g=None) -> list:
    """The piece and its places in every folded repeat (the piece first): what an edit of it changes."""
    g = g if g is not None else _graph_ro(load_of())
    if not gid or g.node(gid) is None:
        return [gid] if gid else []
    return GL.mirrors(g, gid, folding(g))


def expected(g) -> dict:
    """{id: node location} as the layout puts it: the set centred on x = 0, y up (Blender's node units). Folded
    repeats are left out (task 0548)."""
    P = GL.layout(g, COL, ROW, hide=folding(g).hide)
    if not P:
        return {}
    xs = [p[0] for p in P.values()]
    mid = (min(xs) + max(xs)) / 2 + WIDTH / 2
    return {i: (x - mid, -y) for i, (x, y) in P.items()}


def build(g, t=None, select=None, load=None):
    """The canvas made like the text: nodes by id (kept, added, removed), every node at its place."""
    t = t if t is not None else canvas_tree()
    if load is not None:
        t[LOAD_KEY] = _ref(load)
    STATE["nodes"] = {n["id"]: n for n in g.nodes}
    want = expected(g)
    STATE["building"] += 1
    try:
        have = {}
        for n in list(t.nodes):
            gid = n.get(GID, "")
            if gid in want and gid not in have and KIND_OF.get(n.bl_idname) == g.kind(gid):
                have[gid] = n
            else:
                t.nodes.remove(n)
        for nd in g.nodes:
            gid = nd["id"]
            if gid not in want:
                continue                                # a folded repeat (task 0548): drawn once with "× n"
            n = have.get(gid)
            if n is None:
                idn = IDNAME.get(nd.get("kind"))
                if idn is None:
                    continue                            # a kind of a newer app: G1 says so in the summary
                n = t.nodes.new(idn)
                n[GID] = gid
                n.select = False
            x, y = want[gid]
            if abs(n.location.x - x) > 1e-3 or abs(n.location.y - y) > 1e-3:
                n.location = (x, y)
            if n.width != WIDTH:
                n.width = WIDTH
            if n.hide:
                n.hide = False
        if select is not None:
            STATE["quiet_sel"] = select                 # the app selected it after a change: its words stay (0548)
            for n in t.nodes:
                n.select = n.get(GID) == select
                if n.select:
                    t.nodes.active = n
    finally:
        STATE["building"] -= 1
    solve(g, load if load is not None else load_of(t))
    STATE["selection"] = _selection(t)


# --------------------------------------------------------------------------------------------------------------------
# dots and use %

def _load_input(load):
    for f in reversed(LOAD_INPUT):
        try:
            v = f(load)
        except Exception:  # noqa: BLE001
            v = None
        if v is not None:
            return v
    return None, 30.0                    # no load given (0546 gives it): ratings, no use %


def solve(g, load=None) -> None:
    """Every node's dot and use % from G1's ``rate`` at the load's mass (amber from 80 %, red from 100 %)."""
    t0 = time.perf_counter()
    res = {}
    from . import lifting_rig as RG
    look = RG.lookup()                                  # task 0607: project copies → library → built-ins
    probs = LS.problems(g, solving=True, lookup=look) if g.nodes else []
    probs = [p for p in probs if not p.endswith(LS_PICK_SPOT)]   # task 0604b: an unpicked spot is its end's own dot
    STATE["problems"] = probs
    STATE["summary_state"] = ""
    from . import gear_rating as GR                     # task 0833a: one input for the window, the list and Put on
    inp = GR.of(load, g, wait=True, sound=not probs) if GR.is_load(load) and g.nodes else None
    if inp is not None:
        kg = inp.kg
    else:
        kg, angles = _load_input(load)
        inp = GR.Input(graph=g, mass=kg or 0.0, angles=angles, multi=RG.multi_of(load), lookup=look)
    if g.nodes and GR.SEVERAL == inp.assumed:           # two or more hooks: never rated here, said (task 0833a)
        STATE["summary"] = " ".join([GR.SEVERAL] + probs)
    elif g.nodes and not probs:
        try:
            r = inp.rate()
        except Exception as exc:  # noqa: BLE001 – a set G1 cannot rate: said, never a crash
            r = None
            STATE["summary"] = f"Not rated: {exc}"
            STATE["summary_state"] = "warn"
        if r is not None:
            for row in r.rows:
                if row.use is None:
                    continue
                u = row.use if kg else None
                res[row.node] = (_state(u) if u is not None else "ok", u)
            STATE["summary"], STATE["summary_state"] = GR.verdict(inp, r)
            if r.rating:
                u = max([kg / r.rating] + [x.use for x in r.rows if x.use is not None]) if kg else None
                for s in g.starts():                 # a hook: its own use of its own WLL (the set's is in the header)
                    w = s.get("wll")
                    own = (kg + r.own) / (float(w) * 1000.0) if kg and isinstance(w, (int, float)) and w > 0 else None
                    if own is not None:
                        res[s["id"]] = (_state(own), own)
                    else:                            # a fixed point: the set's state as its dot, no %
                        res[s["id"]] = (_state(u) if u is not None else "ok", None)
            for e in g.ends():
                res[e["id"]] = ("ok", None)
            for nid, (st, _w) in wrap_states(load, g).items():
                mine = inp.ends.get(nid, "ok")           # (task 0833a: its sling's worst check as the load is now)
                res[nid] = (mine if _RANK[mine] > _RANK.get(st, 0) else st, None)
            for e in g.ends():                       # task 0656a: a lift point beside slings round a part
                if e.get("kind") != LS.ROUND_PART and e["id"] in inp.ends:
                    res[e["id"]] = (inp.ends[e["id"]], None)
            if kg and inp.assumed:                   # task 0833a: no green dot for angles nobody has worked out
                res = {nid: ("idle" if st == "ok" else st, x) for nid, (st, x) in res.items()}
    else:
        STATE["summary"] = probs[0] if probs else "Start from a card, or add a crane hook."
        STATE["summary_state"] = "bad" if probs else ""
    STATE["res"] = res
    GR.solved(load, g, inp)
    STATE["solve_ms"] = (time.perf_counter() - t0) * 1000
    tag_redraw()


def _state(u):
    return "bad" if u >= 1.0 - 1e-9 else "warn" if u >= 0.8 - 1e-9 else "ok"


# task 0604b: the dot of a "Round a part" end – its spot (``FRLiftWrap``) and the last Put on the load of its sling

LS_PICK_SPOT = ": pick the spot on the part."      # ``lifting_set._round_part_problems``' words for an unpicked end
_RANK = {"ok": 0, "warn": 1, "bad": 2}
RATED: dict = {}                 # {(load ref, end id): (state, words, set text, spot)} – the last Put on the load


def _ld_of(load):
    return load if type(load).__name__ == "FRLiftLoad" else None


def _wrap_of(load, nid: str):
    ld = _ld_of(load if load is not None else load_of())
    if ld is None or not hasattr(ld, "wraps"):
        return None
    return next((w for w in ld.wraps if w.node == nid), None)


def wrap_picked(load, nid: str) -> bool:
    """Has the end ``nid`` a spot (the window's click, task 0604c)? Its part may since have left the model – the dot
    says so."""
    return _wrap_of(load, nid) is not None


def _rated_for(load) -> tuple:
    """What a Put on the load's checks were made for: the set, the mass with its contingency, the 3 / 4 legs rule
    (task 0833a) – another one of these and they are old."""
    from . import gear_rating
    from . import lifting_rig as RG
    if not gear_rating.is_load(load):
        return (load.get(KEY, "") if load is not None else "",)
    return load.get(KEY, ""), round(gear_rating.design_kg(load), 3), RG.multi_of(load)


def rated(load, result) -> None:
    """The window calls this after ``lifting_wrap.put_on`` (task 0604c): each end's sling's checks become its node's
    dot until the set or the spot changes. ``result``: ``core/lifting_wrap.Result``."""
    from ..core import lifting_wrap as LW
    ref = _ref(load)
    text = _rated_for(load)
    for key in [k for k in RATED if k[0] == ref]:
        del RATED[key]
    probs = list(getattr(result, "problems", []) or [])
    for path in getattr(result, "paths", []) or []:
        st, words = "ok", ""
        for c, w in (path.rating.checks if path.rating else []):
            s = "bad" if c == LW.RED else "warn" if c == LW.AMBER else "ok"
            if _RANK[s] > _RANK[st]:
                st, words = s, w
        w = _wrap_of(load, path.end)
        RATED[(ref, path.end)] = (st, words, text, tuple(w.co) if w is not None else None)
    if probs:                                        # nothing worked out: every end says the first problem
        g = graph(load) if load is not None else LS.Graph()
        for n in g.nodes:
            if n.get("kind") == LS.ROUND_PART:
                w = _wrap_of(load, n["id"])
                RATED[(ref, n["id"])] = ("bad", probs[0], text, tuple(w.co) if w is not None else None)
    solve(graph(load), load)


def wrap_states(load, g) -> dict:
    """{end id: (state, words)} of the set's round-part ends: "warn" + "pick the spot" while it has none; the part
    gone (red) or changed under the spot (amber, ``core/lifting_wrap.spot_words``); else the last Put on the load's
    worst check of its sling (``rated``) while the set and the spot are as they were then; else green."""
    out = {}
    ends = [n for n in g.nodes if n.get("kind") == LS.ROUND_PART]
    if not ends:
        return out
    from ..core import lifting_wrap as LW
    ref = _ref(load)
    text = _rated_for(load)
    for n in ends:
        nid = n["id"]
        w = _wrap_of(load, nid)
        if w is None:
            out[nid] = ("warn", f"Round a part {n.get('name', '')}{LS_PICK_SPOT}")
            continue
        ob = w.obj                                   # None: its part left the model (``lifting_wrap.after_model_update``)
        if ob is None or ob.name not in bpy.data.objects or ob.type != "MESH":
            out[nid] = ("bad", LW.spot_words(n.get("name", ""), gone=True)[1])
            continue
        try:
            import numpy as np

            from . import lifting_wrap as BW
            V, T = BW.mesh_local(ob)
            moved = LW.spot_distance(V, T, np.asarray(w.co, float)) > LW.CHANGED
        except Exception:  # noqa: BLE001 – a mesh that cannot be read: the dot stays as rated
            moved = False
        if moved:
            out[nid] = ("warn", LW.spot_words(n.get("name", ""))[1])
            continue
        r = RATED.get((ref, nid))
        if r is not None and r[2] == text and r[3] == tuple(w.co):
            out[nid] = (r[0], r[1])
        else:
            out[nid] = ("ok", "")
    return out


def summary_look() -> tuple:
    """(icon, alert) of the set's summary line, as the node lines look: the tick only for a set that carries its load
    below 80 % of its rating, the warning sign from 80 %, red from 100 % (a rating below the load), a plain line when
    the set is not rated against a load yet."""
    st = STATE.get("summary_state", "")
    return {"ok": ("CHECKMARK", False), "warn": ("ERROR", False), "bad": ("ERROR", True)}.get(st, ("INFO", False))


def shown_now() -> bool:
    """Task 0833a: are the numbers on the canvas those of the load as it is now? Every drawing asks; when the mass, the
    set, the pose … changed since, it draws no number and no green, and they are worked out again a moment later."""
    from . import gear_rating
    try:
        return gear_rating.check_shown()
    except Exception:  # noqa: BLE001 – a drawing never stops
        return True


def summary_now() -> tuple:
    """(text, icon, alert) of the set's summary line for a drawing – never an old number (``shown_now``)."""
    if not shown_now():
        from . import gear_rating
        return "Not checked: the load has changed – " + gear_rating.WORKING, "INFO", False
    return (STATE.get("summary", ""), *summary_look())


def short_name(kind: str, d: dict) -> str:
    """The node's one line before the use %: 'Bow 4.75 t', 'Chain 10 mm', 'Point A'."""
    def t(v):
        return UT.t(float(v)) if isinstance(v, (int, float)) else ""
    ref = str(d.get("ref") or "")
    cls = ref.split(":", 1)[-1].split("/")[-1] if ref else ""
    if kind == "lift_point":
        for f in POINT_LABEL:                          # task 0546: the window numbers the points it picked
            try:
                got = f(d)
            except Exception:  # noqa: BLE001
                got = None
            if got:
                return got
        return f"Point {d.get('name', '')}".strip()
    if kind == "shackle":
        return (("D " if d.get("style") == "d" else "Bow ") + t(d.get("wll"))).strip()
    if kind == "chain":
        return f"Chain {UT.size(float(d['diameter']) / 1000.0, 'g')}" if d.get("diameter") else "Chain leg"
    if kind == "wire":
        return f"Wire {UT.size(float(d['diameter']) / 1000.0, 'g')}" if d.get("diameter") else "Wire rope"
    if kind == "round_sling":
        return ("Sling " + t(d.get("wll"))).strip()
    if kind == "web_sling":
        return ("Web " + t(d.get("wll"))).strip()
    if kind == LS.ROUND_PART:                          # task 0604b: "A · choke · picked" / "A · pick the spot"
        name = str(d.get("name", "")).strip()
        if not wrap_picked(None, d.get("id", "")):
            return f"{name} · {WRAP_PICKED}" if name else WRAP_PICKED.capitalize()
        hitch = "basket" if d.get("hitch") == "basket" else "choke"
        if d.get("wraps") == 2:
            hitch += " twice"
        return f"{name} · {hitch} · picked" if name else f"{hitch.capitalize()} · picked"
    if kind == "hoist":
        return "Lever hoist" if cls.startswith("LH") else "Chain hoist"
    if kind == LS.HEAVE_UNIT:                          # task 0858g
        from ..core import gear_swell
        return gear_swell.label_of(d)
    if kind == "spreader":
        b = d.get("bottom")
        return f"Spreader {len(b)} eyes" if isinstance(b, list) and b else "Spreader"
    if kind == "group":
        return d.get("name") or "Group"
    if kind in ("crane_hook", "hoist_hook", "fixed_point", "hook", "swivel"):
        return (LS.TITLES[kind] + " " + t(d.get("wll"))).strip()
    return LS.TITLES.get(kind, kind)


def tag_redraw():
    wm = bpy.context.window_manager
    for win in getattr(wm, "windows", []):
        for a in win.screen.areas:
            if a.type == "NODE_EDITOR":
                a.tag_redraw()


def say(text: str, bad: bool = False) -> None:
    """The canvas's message (the header line; red when refused)."""
    STATE["msg"], STATE["msg_bad"] = text, bad
    tag_redraw()


# --------------------------------------------------------------------------------------------------------------------
# the tidy-up: the canvas against the text, after Blender changed the canvas

def transforming() -> bool:
    wm = bpy.context.window_manager
    for win in getattr(wm, "windows", []):
        try:
            for op in win.modal_operators:
                if op.bl_idname.startswith(("TRANSFORM_OT", "NODE_OT_translate", "NODE_OT_select_box",
                                            "NODE_OT_add_", "NODE_OT_link", "NODE_OT_attach", "NODE_OT_move_detach")):
                    return True
        except (AttributeError, ReferenceError):
            pass
    return False


def mark_dirty() -> None:
    STATE["dirty"] = True
    if bpy.app.background:
        return
    if not STATE["pending"]:
        STATE["pending"] = True
        bpy.app.timers.register(_reconcile_timer, first_interval=0.0)


def _reconcile_timer():
    if transforming():
        return 0.05
    STATE["pending"] = False
    if STATE.get("skipping"):                       # an undo is passing over a half-done step: nothing snaps meanwhile
        STATE["dirty"] = False
        return None
    if STATE["dirty"]:
        STATE["dirty"] = False
        try:
            reconcile()
        except Exception as exc:  # noqa: BLE001 – said, never a crash of the app
            import traceback
            traceback.print_exc()
            say(f"The gear canvas could not do that: {exc}", True)
    return None


def _boxes(t, skip=(), ids=None) -> dict:
    """{gid: (x0, y0, x1, y1)} of the drawn nodes in view units with y DOWN."""
    f = fac()
    out = {}
    for n in t.nodes:
        gid = n.get(GID, "")
        if not gid or gid in skip or (ids is not None and gid not in ids):
            continue
        x0, y0 = n.location.x * f, -n.location.y * f
        w, h = (n.dimensions.x or WIDTH * f), (n.dimensions.y or NODE_H * f)
        out[gid] = (x0, y0, x0 + w, y0 + h)
    return out


def _drop_point(n) -> tuple:
    f = fac()
    return (n.location.x * f + (n.dimensions.x or WIDTH * f) / 2, -n.location.y * f)


def _selection(t) -> tuple:
    return tuple(sorted(n.get(GID, "") or n.name for n in t.nodes if n.select)) if t is not None else ()


def lock_on() -> bool:
    try:
        from . import lock
        return bool(lock.ON[0])
    except Exception:  # noqa: BLE001
        return False


CLIENT = "Client view: the set is shown, not changed."


def _open_collapsed(t) -> bool:
    """Blender's arrow in a node's title strip collapses it: a piece is always shown whole (the layout counts on it)."""
    hid = [n for n in t.nodes if n.hide]
    if not hid:
        return False
    STATE["building"] += 1
    try:
        for n in hid:
            n.hide = False
    finally:
        STATE["building"] -= 1
    return True


def reconcile(t=None) -> tuple | None:
    """What Blender changed on the canvas, done to the text, and the canvas laid out again. Returns what it did."""
    t0 = time.perf_counter()
    t = t if t is not None else canvas_tree(make=False)
    if t is None:
        return None
    load = load_of(t)
    g = graph(load)
    text_before = load.get(KEY)
    want = expected(g)
    ids = set(want)
    seen, new, moved, stale = {}, [], [], []
    _open_collapsed(t)
    for n in t.nodes:
        gid = n.get(GID, "")
        if gid and gid in ids and gid not in seen:
            seen[gid] = n
            x, y = want[gid]
            if abs(n.location.x - x) > 2 or abs(n.location.y - y) > 2:
                moved.append(n)
        elif gid:
            stale.append(n)
        else:
            new.append(n)
    gone = [i for i in ids if i not in seen]
    what = None
    if STATE["text_wins"]:
        STATE["text_wins"] = False
        build(g, t)
        STATE["hot"] = None
        return ("text",)
    if lock_on():
        if gone or new or moved or stale:
            build(g, t)
            say(CLIENT, True)
            _take_back()
            return ("client",)
        STATE["blender_step"] = False
        return None
    if gone:
        order = sorted(gone, key=lambda i: GL.depths(g).get(i, 0))
        msgs, refused = [], False
        fo = folding(g)
        every = {i: GL.mirrors(g, i, fo) for i in order}      # a folded piece stands for all its repeats (0548)
        for i in order:
            if g.node(i) is None:
                continue
            ki = g.kind(i)
            ok, m = GL.remove(g, i)
            for x in every[i][1:]:
                if ok and g.node(x) is not None:
                    GL.remove(g, x)
            if ok and len(every[i]) > 1:
                m = m.rstrip(".") + f" – on all {plural_word(len(every[i]), ki)}."
            msgs.append(m)
            refused |= not ok
        for x in new:
            _remove_node(t, x)
        what = ("remove", msgs)
        write(g, load, "remove")
        build(g, t)
        say(" ".join(m for m in msgs if m) or "Removed.", refused)
    elif new:
        what = _reconcile_new(t, g, load, new, ids)
    elif moved:
        what = _reconcile_move(t, g, load, moved, ids)
    elif stale:
        build(g, t)
    else:
        STATE["nodes"] = {x["id"]: x for x in g.nodes}
    changed = what is not None and text_before != load.get(KEY)
    if changed:
        STATE["blender_step"] = False
        _push("Gear: " + what[0])
    elif what is not None:
        _take_back()                      # a refused / put-back drop: Blender's own steps of it go back at once
    else:
        STATE["blender_step"] = False
    if what is not None:
        STATE["times"].append((what[0], round((time.perf_counter() - t0) * 1000, 2)))
        STATE["last"] = what
    STATE["hot"] = None
    return what


def _remove_node(t, n):
    STATE["building"] += 1
    try:
        t.nodes.remove(n)
    finally:
        STATE["building"] -= 1


def _reconcile_new(t, g, load, new, ids):
    """New nodes on the canvas: Shift+A (a kind), a paste or a duplicate (a copy of a piece)."""
    f = fac()
    copies = [n for n in new if n.get(FROM)]
    n = min(new, key=lambda x: -x.location.y) if not copies else min(copies, key=lambda x: -x.location.y)
    kind = KIND_OF.get(n.bl_idname)
    tgt = GL.nearest(_boxes(t, ids=ids), _drop_point(n), REACH * f)
    if tgt is None and copies and STATE.get("last_sel") in ids:
        tgt = STATE["last_sel"]                    # Ctrl+V away from the set: under the piece selected before
    sources = {x.get(FROM) for x in copies if x.get(FROM) and g.node(x.get(FROM)) is not None}
    for x in new:
        _remove_node(t, x)
    if tgt is None:
        if kind in LS.STARTS and not copies:
            nid = GL.add_root(g, kind, sling_numbers(kind, None))
            write(g, load, "tandem")
            build(g, t, select=nid)
            say(f"A second {GL.word(kind)} beside the first: a tandem lift (shown). For a lift with two or three cranes press Multi-crane lift… at the top.")
            return ("new", kind, None)
        build(g, t)
        say("Drop it on a node: it snaps in below that node.", True)
        return ("new", kind, None, False)
    targets = GL.mirrors(g, tgt, folding(g))           # a folded node: the piece goes under every repeat (0548)
    if sources:
        dmin = GL.depths(g)
        top = min(sources, key=lambda s: dmin.get(s, 0))
        data = GL.copy_branch(g, top)
        keep = sources | {top}
        data["nodes"] = [x for x in data["nodes"] if x["id"] in keep]
        data["links"] = [k for k in data["links"] if k["from"] in keep and k["to"] in keep]
        d, nid = GL.paste_branch(g, data, tgt, _look())
        if nid is None:
            build(g, t)
            say(d.message, True)
            return ("paste", kind, tgt, False)
        for x in targets[1:]:
            GL.paste_branch(g, data, x, _look())
        write(g, load, "paste")
        build(g, t, select=nid)
        say(GL.snap_words(g, d, g.kind(nid)) + _on_all(g, targets))
        return ("paste", kind, tgt, True)
    d = GL.decide(g, tgt, kind, lookup=_look())
    if not d.ok:
        build(g, t)
        say(d.message, True)
        return ("new", kind, tgt, False)
    numbers = sling_numbers(kind, None)                # task 0657b: a new sling from the company's table
    nid = GL.apply(g, d, kind, numbers=numbers)
    _same_on(g, targets, kind, numbers)
    write(g, load, "snap")
    build(g, t, select=nid)
    say(GL.snap_words(g, d, kind) + _on_all(g, targets))
    return ("new", kind, tgt, True)


def sling_numbers(kind: str, numbers: dict | None) -> dict | None:
    """Task 0657b: a new sling – since 0657e a chain or a wire rope too – takes the Default row of the company's sling table
    in use (its colour and size stamped into the node, ``sling_tables.new_numbers``); every other piece keeps ``numbers``."""
    if kind not in LS.LEGS:
        return numbers
    from . import sling_tables
    return sling_tables.new_numbers(kind, numbers)


def _look():
    """The project's lookup (its own copies first): a drop below a spreader kept in the project (task 0926)."""
    from . import lifting_rig
    return lifting_rig.lookup()


def _same_on(g, targets, kind, numbers=None) -> None:
    """The drop done on the first target done again on every repeat (task 0548: alike, so the same rule holds)."""
    for x in targets[1:]:
        if g.node(x) is None:
            continue
        d = GL.decide(g, x, kind, lookup=_look())
        if d.ok:
            GL.apply(g, d, kind, numbers=numbers)


def _on_all(g, targets) -> str:
    """' On all 4 chain legs.' when a drop went under every repeat of a folded node."""
    return f" On all {plural_word(len(targets), g.kind(targets[0]))}." if len(targets) > 1 else ""


def _reconcile_move(t, g, load, moved, ids):
    f = fac()
    depth = GL.depths(g)
    n = min(moved, key=lambda x: depth.get(x.get(GID), 0))
    gid = n.get(GID)
    branch = GL.below(g, gid) | {gid}
    tgt = GL.nearest(_boxes(t, skip=branch, ids=ids), _drop_point(n), REACH * f)
    if tgt is None:
        build(g, t)
        say("Put back: drop it on a node to hang it there.", True)
        return ("move", gid, None, False)
    d = GL.decide(g, tgt, moving=gid, lookup=_look())
    if d.ok and d.how != "same":
        GL.apply(g, d, moving=gid)
        write(g, load, "move")
        build(g, t, select=gid)
        say(f"{LS.TITLES[g.kind(gid)]} now hangs from the {GL.word(g.kind(tgt))}"
            + (" (put in between)." if d.how == "between" else "."))
        return ("move", gid, tgt, True)
    build(g, t)
    say(d.message if not d.ok else "Put back in its place.", not d.ok)
    return ("move", gid, tgt, False)


# --------------------------------------------------------------------------------------------------------------------
# undo: one step per snap, the text wins

def _push(message: str) -> None:
    """One undo step for what the canvas changed in the text."""
    STATE["pushes"] += 1
    if bpy.app.background:
        return
    wm = bpy.context.window_manager
    win = next(iter(wm.windows), None)
    if win is None:
        return
    with bpy.context.temp_override(window=win, screen=win.screen):
        bpy.ops.ed.undo_push(message=message)


def _take_back() -> None:
    """A drop that changed nothing of the set: Blender's own steps of it (Add node, Move, Delete – pushed by its
    operators before the canvas put things back) are undone at once, so the next Ctrl+Z goes to the step before the
    drop instead of showing the same set again. Only when one of Blender's node operators made the change
    (``blender_step``) – never a step of the user's own."""
    if not STATE.get("blender_step"):
        return
    STATE["blender_step"] = False
    STATE["taking_back"] = 1
    STATE["took_back"] = STATE.get("took_back", 0) + 1
    if not bpy.app.background:
        bpy.app.timers.register(_step_again(False), first_interval=0.0)


def _names_a_load(t) -> bool:
    """Task 0722: whether the load the canvas names is there. A canvas whose load is gone (the tour's lifting project:
    its set's load was taken out after the canvas was made) can never match a text: it is not 'half done', and an undo
    must not step on past it."""
    kind, _, name = t.get(LOAD_KEY, "").partition(":")
    if kind == "OB":
        return bpy.data.objects.get(name) is not None
    if kind == "SC":
        return bpy.data.scenes.get(name) is not None
    if kind == "LD":
        sname, _, lname = name.partition("\t")
        sc = bpy.data.scenes.get(sname)
        return sc is not None and any(x.name == lname for x in sc.fresing.lifting.loads)
    return True


def _half_done(t) -> bool:
    """True when the canvas does not match the text: one of Blender's own steps inside a drop (Add node, Move,
    Delete) that our snap step follows. Such a step shows nothing the user made."""
    if t is None or not _names_a_load(t):
        return False
    try:
        want = expected(graph(load_of(t)))
    except Exception:  # noqa: BLE001
        return False
    seen = set()
    for n in t.nodes:
        gid = n.get(GID, "")
        if gid not in want or gid in seen:
            return True
        seen.add(gid)
        x, y = want[gid]
        if abs(n.location.x - x) > 2 or abs(n.location.y - y) > 2:
            return True
    return len(seen) != len(want)


def _step_again(redo: bool):
    def f():
        wm = bpy.context.window_manager
        win = next(iter(wm.windows), None)
        try:
            with bpy.context.temp_override(window=win, screen=win.screen):
                (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()
        except (RuntimeError, AttributeError):          # the end of the history: stay, and the text wins
            STATE["auto"] = 0
            STATE["skipping"] = False
            STATE["taking_back"] = 0
            STATE["text_wins"] = True
            mark_dirty()
        return None
    return f


def _after_undo(redo: bool) -> None:
    """After Ctrl+Z / Ctrl+Shift+Z the TEXT wins: the canvas is made again from it, a half-done drop is dropped,
    nothing is snapped again. A half-done step is passed over at once, so one Ctrl+Z undoes one snap."""
    STATE["undos"] += 1
    STATE["g_text"] = None
    STATE["blender_step"] = False
    t = canvas_tree(make=False)
    if t is None:
        return
    if STATE.get("taking_back"):                    # our own take-back of a refused drop (``_take_back``)
        if _half_done(t) and STATE["taking_back"] < 4 and not redo:
            STATE["taking_back"] += 1
            STATE["skipping"] = True
            STATE["dirty"] = False
            if not bpy.app.background:
                bpy.app.timers.register(_step_again(False), first_interval=0.0)
            return
        STATE["taking_back"] = 0
        STATE["skipping"] = False
        STATE["text_wins"] = True
        mark_dirty()
        return
    if STATE["auto"] < 6 and _half_done(t):
        STATE["auto"] += 1
        STATE["skipped"] += 1
        STATE["skipping"] = True
        STATE["dirty"] = False
        if not bpy.app.background:
            bpy.app.timers.register(_step_again(redo), first_interval=0.0)
        return
    STATE["auto"] = 0
    STATE["skipping"] = False
    STATE["text_wins"] = True
    mark_dirty()


@bpy.app.handlers.persistent
def _on_undo(_d=None):
    _after_undo(False)


@bpy.app.handlers.persistent
def _on_redo(_d=None):
    _after_undo(True)


@bpy.app.handlers.persistent
def _on_load(_d=None):
    """A project opened: the canvas (derived) is made again from its load's text, or taken away without one."""
    STATE.update({"blender_step": False, "taking_back": 0, "auto": 0, "skipping": False, "g_text": None, "g": None, "msg": "", "msg_bad": False, "hot": None, "active": None})
    _NTEX.clear()
    RATED.clear()                                    # task 0604b: the last Put on the load was another project's
    from . import gear_rating
    gear_rating.forget()
    t = canvas_tree(make=False)
    if t is None:
        return
    load = load_of(t)
    if load is not None and load.get(KEY):
        build(graph(load), t)


# --------------------------------------------------------------------------------------------------------------------
# drawing: the calm node, the lines, the pictures, the snap mark – our own layer

_SH: dict = {}
_TEX: dict = {}


def _shader(name: str):
    import gpu
    if name not in _SH:
        _SH[name] = gpu.shader.from_builtin(name)
    return _SH[name]


def _theme():
    """(node body colour, text colour, line colour) of the user's theme – never changed, only read."""
    th = bpy.context.preferences.themes[0].node_editor
    body = tuple(th.node_backdrop)[:3]
    lum = 0.2126 * body[0] + 0.7152 * body[1] + 0.0722 * body[2]
    text = (0.92, 0.92, 0.92, 1.0) if lum < 0.45 else (0.08, 0.08, 0.08, 1.0)
    line = (0.78, 0.78, 0.76, 1.0) if lum < 0.45 else (0.25, 0.25, 0.27, 1.0)
    return body, text, line


def strip_text():
    """Text colour of the gear strip (task 0709): the strip is drawn on the toolbar region's ground (the side panel's
    ``ui_colours`` ground), not on the node canvas – so light text only on a dark ground, black on a light one."""
    try:
        from . import ui_colours
        light = ui_colours.ground().light
    except Exception:  # noqa: BLE001 - no theme: today's
        return _theme()[1]
    return (0.05, 0.05, 0.05, 1.0) if light else (0.92, 0.92, 0.92, 1.0)


DOT = {"ok": (0.30, 0.72, 0.35, 1.0), "warn": (0.96, 0.66, 0.15, 1.0), "bad": (0.92, 0.25, 0.22, 1.0),
       "idle": (0.55, 0.55, 0.55, 1.0)}
AMBER, RED = (0.98, 0.70, 0.20, 1.0), (1.0, 0.38, 0.33, 1.0)


def warn_inks(body) -> tuple:
    """(AMBER, RED) as TEXT on the node body ``body`` (RGB 0 … 1, as ``_theme`` reads it): today's on a dark body,
    darkened (same hue) until 3 : 1 on a light one. Asked once per draw call."""
    from ..core import colours as C
    from ..core import ui_colours as U
    lum = 0.2126 * body[0] + 0.7152 * body[1] + 0.0722 * body[2]
    if lum < 0.45:                                           # the same rule as ``_theme``: a dark body
        return AMBER, RED
    out = []
    for c in (AMBER, RED):
        h = U.darker_until(C.hexc(C.rgb(c[:3])), C.hexc(C.rgb(tuple(body)[:3])), 3.0)
        out.append((*C.floats(h), c[3]))
    return tuple(out)


TIP_BG, MSG_BG = (0.08, 0.08, 0.09, 0.95), (0.10, 0.10, 0.11, 0.94)
TIP_TEXT = (0.95, 0.95, 0.95, 1.0)
MSG_OK = (0.55, 0.80, 1.0, 1.0)


def dark_box(bg: tuple, text: tuple):
    from ..core import ui_colours as U
    return U.Box(bg=bg, edge=bg, text=text, grey=text, btn=bg, btn_hover=bg)


def tip_box(bg: tuple, text: tuple, g=None, alpha: float = 0.95):
    """The dark boxes (tooltip, outcome message) through the palette: itself on Dark, the theme's menu look on a light
    ground. Asked once per draw call; no theme -> today's."""
    box = dark_box(bg, text)
    try:
        if g is None:
            from . import ui_colours
            return ui_colours.palette().box(box, alpha)
        from ..core import ui_colours as U
        return U.box(g, box, alpha)
    except Exception:  # noqa: BLE001 - no theme
        return box


def pictures():
    """0544's picture module, or None until it has merged (a grey square stands in)."""
    try:
        from . import gear_pictures
    except ImportError:
        return None
    return gear_pictures


_NTEX: dict = {}                   # (id(node dict), size) -> (node dict, texture): a made picture, asked once


def texture(kind: str, node: dict, size: int = 128):
    """A node's picture as a GPU texture (0544), else the grey stand-in. A made picture is kept per node dict (the
    dicts are made again when the set changes), so a redraw does not work its key out again for every node."""
    ck = (id(node), size)
    hit = _NTEX.get(ck)
    if hit is not None and hit[0] is node:
        return hit[1]
    gp = pictures()
    if gp is not None:
        try:
            tex = gp.texture(kind, node, size)
            if tex is not None:
                if gp.ready(kind, node):
                    if len(_NTEX) > 4000:
                        _NTEX.clear()
                    _NTEX[ck] = (node, tex)
                return tex
        except Exception:  # noqa: BLE001 – a picture that cannot be made: the stand-in
            pass
    return _grey(size)


def _grey(size: int):
    if size not in _TEX:
        import gpu
        n = 8
        px = [0.55, 0.55, 0.57, 0.85] * (n * n)
        buf = gpu.types.Buffer("FLOAT", n * n * 4, px)
        _TEX[size] = gpu.types.GPUTexture((n, n), format="RGBA8", data=buf)
    return _TEX[size]


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]


def _round_rect(x0, y0, x1, y1, r, top_only=False):
    """Triangles of a rectangle with rounded corners (top corners only when ``top_only``)."""
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    if r <= 0:
        return _rect(x0, y0, x1, y1)
    pts = []
    steps = 4
    corners = [(x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, math.pi / 2)]
    if top_only:
        pts += [(x0, y0), (x1, y0)]
    else:
        corners = [(x1 - r, y0 + r, -math.pi / 2)] + corners + [(x0 + r, y0 + r, math.pi)]
    out = []
    ring = []
    if top_only:
        ring = [(x1, y0)]
        for cx, cy, a0 in corners:
            ring += [(cx + r * math.cos(a0 + math.pi / 2 * i / steps), cy + r * math.sin(a0 + math.pi / 2 * i / steps))
                     for i in range(steps + 1)]
        ring += [(x0, y0)]
    else:
        for cx, cy, a0 in corners:
            ring += [(cx + r * math.cos(a0 + math.pi / 2 * i / steps), cy + r * math.sin(a0 + math.pi / 2 * i / steps))
                     for i in range(steps + 1)]
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        out += [c, a, b]
    del pts
    return out


def _outline(x0, y0, x1, y1, r, steps=4):
    """Line segments round a rectangle with rounded corners."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi),
                       (x1 - r, y0 + r, 1.5 * math.pi)):
        pts += [(cx + r * math.cos(a0 + math.pi / 2 * i / steps), cy + r * math.sin(a0 + math.pi / 2 * i / steps))
                for i in range(steps + 1)]
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        out += [a, b]
    return out


def _circle(cx, cy, r, steps=12):
    out = []
    for i in range(steps):
        a0, a1 = 2 * math.pi * i / steps, 2 * math.pi * (i + 1) / steps
        out += [(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))]
    return out


def _tris(points, colour):
    import gpu
    from gpu_extras.batch import batch_for_shader
    if not points:
        return
    sh = _shader("UNIFORM_COLOR")
    b = batch_for_shader(sh, "TRIS", {"pos": points})
    sh.bind()
    sh.uniform_float("color", colour)
    b.draw(sh)
    del gpu


def _lines(points, colour, width):
    import gpu
    from gpu_extras.batch import batch_for_shader
    if not points:
        return
    sh = _shader("POLYLINE_UNIFORM_COLOR")
    vp = gpu.state.viewport_get()
    b = batch_for_shader(sh, "LINES", {"pos": [(x, y, 0.0) for x, y in points]})
    sh.bind()
    sh.uniform_float("viewportSize", (vp[2], vp[3]))
    sh.uniform_float("lineWidth", width)
    sh.uniform_float("color", colour)
    b.draw(sh)


def _ours(context) -> bool:
    t = getattr(context.space_data, "edit_tree", None)
    return t is not None and t.bl_idname == TREE


def node_box(n, f):
    """(x0, y_top, x1, y_bottom) of a drawn node in view units (y up)."""
    x0, y1 = n.location.x * f, n.location.y * f
    w = n.dimensions.x or WIDTH * f
    h = n.dimensions.y or NODE_H * f
    return x0, y1, x0 + w, y1 - h


def _data_of(n) -> dict | None:
    """What a node shows: its piece of the set; a node not in the set yet (being dropped, pasted) its kind – the
    copied piece's numbers for a copy."""
    gid = n.get(GID, "")
    d = STATE["nodes"].get(gid) if gid else None
    if d is not None:
        return d
    kind = KIND_OF.get(n.bl_idname)
    if not kind:
        return None
    src = STATE["nodes"].get(n.get(FROM, ""))
    return src if src is not None and src.get("kind") == kind else {"kind": kind}


def draw_view():
    """POST_VIEW: the lines, the calm title strips, the pictures, the dots, the snap mark."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    ctx = bpy.context
    if not _ours(ctx):
        return
    t0 = time.perf_counter()
    t = ctx.space_data.edit_tree
    f = fac()
    body, _text, line = _theme()
    g = _graph_ro(load_of(t))
    by, shown = {}, {}
    for n in t.nodes:
        gid = n.get(GID, "")
        if gid:
            by[gid] = n
        d = _data_of(n)
        if d is not None:
            shown[gid or "~" + n.name] = (n, d)       # a node being dropped too: the calm look from the first moment
        if n.hide and not STATE["pending"]:
            mark_dirty()                              # collapsed by Blender's arrow: opened again by the tidy-up
    gpu.state.blend_set("ALPHA")
    # the lines: down from the parent's bottom middle, across in the gap, down to the child's top (a frame hung by
    # several: each to its own top padeye's place along the frame)
    segs = []
    gap = ROW * f * 0.5
    for k in g.links:
        a, b = by.get(k.get("from")), by.get(k.get("to"))
        if a is None or b is None:
            continue
        ax0, _ay1, ax1, ay = node_box(a, f)
        bx0, by_, bx1, _ = node_box(b, f)
        ax = (ax0 + ax1) / 2
        nin = len(g.ins(k["to"]))
        if nin > 1:
            i = k.get("in") if isinstance(k.get("in"), int) else 0
            bx = bx0 + (bx1 - bx0) * (i + 1) / (nin + 1)
        else:
            bx = (bx0 + bx1) / 2
        mid = by_ + min(gap * 0.45, (ay - by_) * 0.5)
        segs += [(ax, ay), (ax, mid), (ax, mid), (bx, mid), (bx, mid), (bx, by_)]
    # one calm look: Blender's red title strip laid over with the node body's own colour
    head, halo, rims = [], [], {}
    hh = HEADER * f
    th = ctx.preferences.themes[0].node_editor
    sel_col = (*tuple(th.node_selected)[:3], 1.0)
    act_col = (*tuple(th.node_active)[:3], 1.0)
    edge = tuple(th.node_outline)
    active = t.nodes.active
    for n, _d in shown.values():
        x0, y1, x1, y0 = node_box(n, f)
        halo += _round_rect(x0 - 2.0, y1 - hh - 1.0 * f, x1 + 2.0, y1 + 2.0, 5.0 * f, top_only=True)
        head += _round_rect(x0, y1 - hh - 1.0 * f, x1, y1, 4.0 * f, top_only=True)
        col = (act_col if n == active else sel_col) if n.select else edge
        rims.setdefault(col, []).extend(_outline(x0, y0, x1, y1, 4.0 * f))
    try:                                             # Blender's soft red edge just outside the node: the canvas's colour
        back = (*tuple(th.space.back)[:3], 1.0)
    except AttributeError:
        back = (0.11, 0.11, 0.11, 1.0)
    _tris(halo, back)
    _tris(head, (*body, 1.0))
    for col, rim in rims.items():                    # the node's rim again (the selection outline too) over the cover
        _lines(rim, col, 1.5 if col is not edge else 1.0)
    _lines(segs, line, 2.0)                          # the lines last: the band above does not cut their ends
    # the pictures: one batch per picture
    side = PIC * f
    groups = {}
    dots = {}
    now = shown_now()                                # task 0833a: never the dots of another mass or pose
    for gid, (n, d) in shown.items():
        x0, y1, x1, y0 = node_box(n, f)
        py0 = (y1 + y0) / 2 - side / 2
        px0 = x0 + 6 * f
        tex = texture(d.get("kind", ""), d, 128)
        groups.setdefault(id(tex), [tex, []])[1].append((px0, py0, px0 + side, py0 + side))
        res = STATE["res"].get(gid)
        st = res[0] if res is not None and now else "idle"
        dots.setdefault(st, []).extend(_circle(px0 + side + 9 * f, (y1 + y0) / 2, 4.0 * f))
    sh = _shader("IMAGE")
    for tex, quads in groups.values():
        pos, uv = [], []
        for x0, y0, x1, y1 in quads:
            pos += _rect(x0, y0, x1, y1)
            uv += [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]
        b = batch_for_shader(sh, "TRIS", {"pos": pos, "texCoord": uv})
        sh.bind()
        sh.uniform_sampler("image", tex)
        b.draw(sh)
    for st, pts in dots.items():
        _tris(pts, DOT[st])
    _draw_badges(by, f)
    # while a piece is dragged: the node it would land on, outlined, and an arrow down where it snaps
    _hot_during_move(t)
    hot = by.get(STATE["hot"]) if STATE["hot"] else None
    if hot is not None:
        x0, y1, x1, y0 = node_box(hot, f)
        x0, y1, x1, y0 = x0 - 6 * f, y1 + 6 * f, x1 + 6 * f, y0 - 6 * f
        col = (0.30, 0.65, 1.0, 1.0) if STATE["hot_ok"] else RED
        dash = []
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            L = math.dist(p, q)
            k = max(1, int(L / (14 * f)))
            for i in range(0, k, 2):
                dash += [(p[0] + (q[0] - p[0]) * i / k, p[1] + (q[1] - p[1]) * i / k),
                         (p[0] + (q[0] - p[0]) * (i + 1) / k, p[1] + (q[1] - p[1]) * (i + 1) / k)]
        if STATE["hot_ok"]:
            cx = (x0 + x1) / 2
            dash += [(cx, y0), (cx, y0 - 18 * f), (cx - 7 * f, y0 - 10 * f), (cx, y0 - 18 * f),
                     (cx + 7 * f, y0 - 10 * f), (cx, y0 - 18 * f)]
        _lines(dash, col, 2.5)
    gpu.state.blend_set("NONE")
    STATE["draw_ms"] = (time.perf_counter() - t0) * 1000


BADGE_W, BADGE_H = 48, 22          # the "× n" badge (px at 100 %), on the drawn top node's top right (task 0548)
BADGE_FILL = (0.20, 0.50, 0.95, 1.0)


def badge_box(n, f) -> tuple:
    """(x0, y0, x1, y1) of a node's "× n" badge in view units (y up): over the right end of its title strip."""
    x0, y1, x1, _y0 = node_box(n, f)
    return (x1 - (BADGE_W + 6) * f, y1 - (BADGE_H - 3) * f, x1 - 6 * f, y1 + 3 * f)


def _draw_badges(by: dict, f: float) -> None:
    """The blue "× n" badges (their text: ``draw_pixel``); kept in ``STATE["badges"]`` for a click."""
    g = _graph_ro(load_of())
    fo = folding(g)
    boxes = {}
    tris = []
    for gid, k in fo.badge.items():
        n = by.get(gid)
        if n is None:
            continue
        b = badge_box(n, f)
        boxes[gid] = (b, k)
        tris += _round_rect(*b, BADGE_H * 0.5 * f)
    STATE["badges"] = boxes
    if tris:
        _tris(tris, BADGE_FILL)


def badge_at(area, mx: int, my: int) -> str | None:
    """The drawn top whose "× n" badge is under the mouse (window px), or None."""
    reg = next((r for r in area.regions if r.type == "WINDOW"), None) if area is not None else None
    if reg is None or not STATE["badges"]:
        return None
    x, y = mx - reg.x, my - reg.y
    if not (0 <= x < reg.width and 0 <= y < reg.height):
        return None
    vx, vy = reg.view2d.region_to_view(x, y)
    for gid, ((x0, y0, x1, y1), _k) in STATE["badges"].items():
        pad = 3 * fac()
        if x0 - pad <= vx <= x1 + pad and y0 - pad <= vy <= y1 + pad:
            return gid
    return None


def node_at(area, mx: int, my: int) -> str | None:
    """The piece under the mouse on the canvas (window px), or None – a hovered node lights its legs' points (0548)."""
    t = canvas_tree(make=False)
    reg = next((r for r in area.regions if r.type == "WINDOW"), None) if area is not None else None
    if t is None or reg is None:
        return None
    x, y = mx - reg.x, my - reg.y
    if not (0 <= x < reg.width and 0 <= y < reg.height):
        return None
    vx, vy = reg.view2d.region_to_view(x, y)
    f = fac()
    for n in t.nodes:
        x0, y1, x1, y0 = node_box(n, f)
        if x0 <= vx <= x1 and y0 <= vy <= y1 and n.get(GID):
            return n.get(GID)
    return None


def lit_points(gid: str | None) -> set:
    """The lift points a node of a folded group stands for: the points at or below the node and all its repeats
    (the load's view lights all of them – task 0548). Empty for a node that is not folded."""
    if not gid:
        return set()
    g = _graph_ro(load_of())
    if g.node(gid) is None:
        return set()
    m = GL.mirrors(g, gid, folding(g))
    if len(m) < 2:
        return set()
    out = set()
    for x in m:
        for y in GL.below(g, x) | {x}:
            if g.kind(y) == "lift_point":
                out.add(y)
    return out


def _hot_during_move(t) -> None:
    """While a node is dragged: the node it would land on, and what would happen."""
    if not transforming():
        STATE["hot"] = None
        return
    g = _graph_ro(load_of(t))
    want = expected(g)
    sel = [n for n in t.nodes if n.select]
    if not sel:
        return
    depth = GL.depths(g)
    known = [n for n in sel if n.get(GID) in want]
    n = min(known, key=lambda x: depth.get(x.get(GID), 0)) if known else sel[0]
    gid = n.get(GID, "")
    skip = (GL.below(g, gid) | {gid}) if gid in want else set()
    tgt = GL.nearest(_boxes(t, skip=skip), _drop_point(n), REACH * fac())
    STATE["hot"] = tgt
    STATE["hot_pt"] = _drop_point(n)
    STATE["hot_size"] = (n.dimensions.x or WIDTH * fac(), n.dimensions.y or NODE_H * fac())
    if tgt is None:
        STATE["hot_msg"], STATE["hot_ok"] = "Drop it on a node: it snaps in below that node.", False
        return
    if lock_on():
        STATE["hot_msg"], STATE["hot_ok"] = CLIENT, False
        return
    if gid in want:
        d = GL.decide(g, tgt, moving=gid, lookup=_look())
    else:
        d = GL.decide(g, tgt, KIND_OF.get(n.bl_idname), lookup=_look())
    STATE["hot_msg"], STATE["hot_ok"] = GL.hover_words(g, d), d.ok


def wrap(text: str, width: float, font: int = 0) -> list:
    """The text in lines no wider than ``width`` px (blf's size already set)."""
    import blf
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and blf.dimensions(font, t)[0] > width:
            out.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    return out


def _fit(text: str, width: float, font: int = 0) -> str:
    import blf
    if blf.dimensions(font, text)[0] <= width:
        return text
    while len(text) > 1 and blf.dimensions(font, text + "…")[0] > width:
        text = text[:-1]
    return text + "…"


_NUMBER_END = re.compile(r"\s+[0-9][0-9.,]*\s*(t|mm|kg)$")


def node_lines(name: str, u, room: float, font: int = 0) -> tuple:
    """A node's words beside its picture (blf's size already set): ([(text, '' | 'warn' | 'bad')], names cut). The name
    on the first line and the use % on the second ('Bow 4.75 t' / '93 %'); a name without a % that is too long takes
    both lines, split at its ' · ' ('Point 1' / 'pick its hole') or between words. A line still too long loses its
    closing number first ('Crane hook 10 t' → 'Crane hook'), then ends in '…'."""
    import blf
    cut = 0

    def fit(text):
        nonlocal cut
        if blf.dimensions(font, text)[0] > room:
            text = _NUMBER_END.sub("", text) or text
        out = _fit(text, room, font)
        if out != text:
            cut += 1
        return out

    if u is not None:
        return [(fit(name), ""), (f"{u * 100:.0f} %", _state(u) if u >= 0.8 - 1e-9 else "")], cut
    if blf.dimensions(font, name)[0] <= room:
        return [(name, "")], 0
    if " · " in name:
        a, b = name.split(" · ", 1)
    else:
        words = wrap(name, room, font)
        a, b = (words[0], " ".join(words[1:])) if len(words) > 1 else (name, "")
    return [(fit(a), "")] + ([(fit(b), "")] if b else []), cut


def draw_pixel():
    """POST_PIXEL: each node's line ('Bow 4.75 t · 30 %', the % amber / red over its limits), the message beside the
    mouse while dragging, the end of a move (Blender calls no tree update for a mouse move), a click → ``ON_CLICK``."""
    import blf
    import gpu
    ctx = bpy.context
    if not _ours(ctx):
        return
    t0 = time.perf_counter()
    t = ctx.space_data.edit_tree
    moving = transforming()
    if moving:
        STATE["was_moving"] = True
    elif STATE["was_moving"]:
        STATE["was_moving"] = False
        STATE["blender_step"] = True                 # Blender's Move pushed its step
        mark_dirty()
    _clicks(t, moving)
    reg = ctx.region
    v2d = reg.view2d
    f = fac()
    _body, text_col, _line = _theme()
    amber, red = warn_inks(_body)
    ox, oy = v2d.view_to_region(0.0, 0.0, clip=False)
    zx, _zy = v2d.view_to_region(100.0, 0.0, clip=False)
    zoom = (zx - ox) / 100.0
    size = TEXT * f * max(1.0, zoom)                 # zoomed out: the words keep the panel's size (owner, task 0546)
    font = 0
    cut = 0                                          # names cut short this draw (the real-app test reads it)
    if size >= 5.0:
        blf.size(font, size)
        line = size * 1.25
        now = shown_now()
        for n in t.nodes:
            gid = n.get(GID, "")
            d = _data_of(n)
            if d is None:
                continue
            x0, y1, x1, y0 = node_box(n, f)
            tx = x0 + (6 + PIC + 18) * f
            rx, ry = v2d.view_to_region(tx, (y1 + y0) / 2, clip=False)
            if rx > reg.width or ry < -20 or ry > reg.height + 20:
                continue
            rx1, _ = v2d.view_to_region(x1 - 4 * f, 0.0, clip=False)
            if rx1 < 0:
                continue
            room = rx1 - rx
            name = short_name(d.get("kind", ""), d)
            res = STATE["res"].get(gid)
            u = res[1] if res is not None and now else None
            lines, n_cut = node_lines(name, u, room, font)
            cut += n_cut
            ty = ry + (len(lines) - 1) * line / 2 - size * 0.35
            for k, (text, colour) in enumerate(lines):
                blf.position(font, rx, ty - k * line, 0)
                blf.color(font, *(amber if colour == "warn" else red if colour == "bad" else text_col))
                blf.draw(font, text)
    STATE["names_cut"] = cut
    if STATE["badges"]:
        bs = max(10.0, 13.0 * f * min(1.6, max(0.6, zoom)))
        blf.size(font, bs)
        blf.color(font, 1.0, 1.0, 1.0, 1.0)
        for (x0, y0, x1, y1), k in STATE["badges"].values():
            rx0, ry0 = v2d.view_to_region(x0, y0, clip=False)
            rx1, ry1 = v2d.view_to_region(x1, y1, clip=False)
            text = f"× {k}"
            w, h = blf.dimensions(font, text)
            blf.position(font, (rx0 + rx1) / 2 - w / 2, (ry0 + ry1) / 2 - bs * 0.35, 0)
            blf.draw(font, text)
    if moving and STATE.get("hot_msg"):
        _draw_message(reg, v2d, f)
    STATE["pixel_ms"] = (time.perf_counter() - t0) * 1000
    del gpu


def _draw_message(reg, v2d, f):
    """The outcome beside the dragged piece: wrapped, kept inside the canvas."""
    import blf
    x, y = STATE.get("hot_pt", (0.0, 0.0))          # the carried node's top middle (view units, y down)
    w, hgt = STATE.get("hot_size", (WIDTH * f, NODE_H * f))
    rx, ry = v2d.view_to_region(x + w / 2, -y, clip=False)        # its right edge, at its top
    lx, _ = v2d.view_to_region(x - w / 2, -y, clip=False)         # its left edge
    _, by_node = v2d.view_to_region(x, -y - hgt, clip=False)      # its bottom
    font = 0
    blf.size(font, 13 * f)
    pad = 6 * f
    width = max(120 * f, min(360 * f, reg.width - 4 * pad - 20 * f))
    lines = wrap(STATE["hot_msg"], width, font)
    lh = 17 * f
    w = max(blf.dimensions(font, ln)[0] for ln in lines) if lines else 0
    h = lh * len(lines)
    bx, by = rx + 10 * f + pad, ry - h          # beside the carried node, never over its own name
    if bx + w + pad > reg.width and lx - 10 * f - pad - w >= pad:
        bx = lx - 10 * f - pad - w                   # no room on the right: on its left
    elif bx + w + pad > reg.width:
        bx, by = lx, by_node - 8 * f - h - pad       # nor on its left: under it
    bx = max(pad, min(bx, reg.width - w - 2 * pad))
    by = max(pad, min(by, reg.height - h - 2 * pad))
    import gpu
    gpu.state.blend_set("ALPHA")
    mb = tip_box(MSG_BG, MSG_OK, alpha=0.94)
    _tris(_rect(bx - pad, by - pad, bx + w + pad, by + h + pad), mb.bg)
    gpu.state.blend_set("NONE")
    if mb is not None and mb.bg == MSG_BG:                       # Dark: today's colours
        blf.color(font, *(MSG_OK if STATE["hot_ok"] else RED))
    elif STATE["hot_ok"]:
        blf.color(font, *mb.text)
    else:
        from ..core import colours as C
        from ..core import ui_colours as U
        blf.color(font, *C.floats(U.darker_until(C.hexc(C.rgb(RED[:3])), C.hexc(C.rgb(mb.bg[:3])), 4.5)), 1.0)
    for i, ln in enumerate(lines):
        blf.position(font, bx, by + h - lh * (i + 1) + 4 * f, 0)
        blf.draw(font, ln)
    STATE["msg_box"] = (bx - pad, by - pad, bx + w + pad, by + h + pad, len(lines))


def _kind_and(gid: str) -> tuple:
    d = STATE["nodes"].get(gid) or {}
    return d.get("kind", ""), d


def _clicks(t, moving: bool) -> None:
    """A node clicked → ``ON_CLICK``; a selection made in the canvas is a step Ctrl+Z passes over."""
    n = t.nodes.active
    gid = n.get(GID) if n is not None and n.select else None
    if gid:
        STATE["last_sel"] = gid
    if gid and gid != STATE["active"]:
        STATE["active"] = gid
        if STATE["msg"] == NOTHING_SELECTED:         # done what it asked: the next click on a piece hangs it here
            say(f"Now click a piece of gear: it hangs under the {short_name(*_kind_and(gid)).lower()}.")
        elif STATE.get("quiet_sel") != gid:
            g = _graph_ro(load_of(t))
            if g.node(gid) is not None:
                w = GL.repeats_words(g, gid, folding(g))   # a folded node: say that a change goes to all (0548)
                if w:
                    say(w)
        for fn in list(ON_CLICK):
            try:
                fn(gid)
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render: a gear click hook failed:", exc)
    elif not gid:
        STATE["active"] = None
    if gid != STATE.get("quiet_sel"):
        STATE["quiet_sel"] = None


# --------------------------------------------------------------------------------------------------------------------
# the gear strip: big pictures beside the canvas (the node editor's toolbar region), drawn by our layer

def strip_path() -> str:
    return os.environ.get(STRIP_ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), STRIP_FILE)


def strip_width() -> int:
    """The strip's width the user left it at (px at 100 %), else ``STRIP_WIDTH``."""
    try:
        with open(strip_path(), encoding="utf-8") as fh:
            w = int(json.load(fh).get("width", STRIP_WIDTH))
        return max(120, min(600, w))
    except (OSError, ValueError, TypeError, AttributeError):
        return STRIP_WIDTH


def _store_width(w: int) -> None:
    try:
        os.makedirs(os.path.dirname(strip_path()), exist_ok=True)
        with open(strip_path(), "w", encoding="utf-8") as fh:
            json.dump({"width": int(w)}, fh)
    except OSError as exc:
        print("Fresing Render: the gear strip's width was not kept:", exc)


def user_items() -> list:
    """The user's own gear (the library folders "Lifting equipment"), for "My items"."""
    try:
        from ..core import lifting_gear as LG
        from ..core import lifting_library as LL
        from ..core import locations
        items = []
        for folder in locations.folders("lifting"):
            items += LL.read_folder(folder)
        return [it for it in LG.list_catalogue(items) if not getattr(it, "builtin", False)]
    except Exception:  # noqa: BLE001 – no library: no own items
        return []


_ITEMS: dict = {}


def project_items() -> list:
    """Task 0607: (name, "project:<name>") of the own lifting gear kept in the project – first in the strip."""
    from ..core import lifting_own as LO
    from . import lifting_rig as RG
    return [(n, r) for r, n in RG.gear_choices("spreader") if LO.is_project_ref(r)]


def strip_items() -> list:
    mine = project_items()
    if _ITEMS.get("project") != mine:
        _ITEMS.clear()
    if "items" not in _ITEMS:
        _ITEMS["items"] = GL.strip_items(user_items(), mine)
        _ITEMS["project"] = mine
    return _ITEMS["items"]


def strip_cells(width: float, f: float) -> tuple[list, float]:
    """([(kind: "title" | "cell", x0, y0, x1, y1 – y DOWN from the content's top, px –, payload)], height)."""
    gap = 6 * f
    cols = 2
    cw = max(40 * f, (width - gap * (cols + 1)) / cols)
    side = max(40 * f, min(cw - 8 * f, 96 * f))
    name_h = 16 * f
    ch = side + name_h + 10 * f
    y = 8 * f
    out = []
    for title, items in strip_items():
        out.append(("title", gap, y, width - gap, y + 18 * f, title))
        y += 22 * f
        for i, it in enumerate(items):
            c, r = i % cols, i // cols
            x0 = gap + c * (cw + gap)
            out.append(("cell", x0, y + r * (ch + gap), x0 + cw, y + r * (ch + gap) + ch, it))
        y += ((len(items) + cols - 1) // cols) * (ch + gap) + 6 * f
    return out, y + 8 * f


def _strip_region(context):
    reg = context.region
    return reg if reg is not None and reg.type == "TOOLS" else None


def draw_strip():
    """The gear strip (POST_PIXEL in the node editor's toolbar region of our tree)."""
    import blf
    import gpu
    from gpu_extras.batch import batch_for_shader
    ctx = bpy.context
    if not _ours(ctx):
        return
    reg = _strip_region(ctx)
    if reg is None or reg.width < 20:
        return
    f = fac()
    _strip_dragged(reg, f)
    text_col = strip_text()
    ox, oy = reg.view2d.view_to_region(0.0, 0.0, clip=False)
    cells, _h = strip_cells(reg.width, f)
    gpu.state.blend_set("ALPHA")
    hov = STATE.get("hover")
    font = 0
    sh = _shader("IMAGE")
    for i, (k, x0, y0, x1, y1, p) in enumerate(cells):
        ry1, ry0 = oy - y0, oy - y1
        if ry1 < -10 or ry0 > reg.height + 10:
            continue
        if k == "title":
            blf.size(font, 11.5 * f)
            blf.color(font, *text_col[:3], 0.75)
            blf.position(font, x0, ry0 + 4 * f, 0)
            blf.draw(font, p)
            continue
        kind, label, numbers = p
        if hov == (reg.as_pointer(), i):
            _tris(_round_rect(x0, ry0, x1, ry1, 5 * f), (1.0, 1.0, 1.0, 0.10))
        side = min(x1 - x0 - 8 * f, 96 * f, (ry1 - ry0) - 26 * f)
        px0 = (x0 + x1) / 2 - side / 2
        py0 = ry1 - 4 * f - side
        tex = texture(kind, {"kind": kind, **numbers}, 256)
        b = batch_for_shader(sh, "TRIS", {"pos": _rect(px0, py0, px0 + side, py0 + side),
                                           "texCoord": [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]})
        sh.bind()
        sh.uniform_sampler("image", tex)
        b.draw(sh)
        blf.size(font, 11 * f)
        name = _fit(label, x1 - x0 - 4 * f)
        nw = blf.dimensions(font, name)[0]
        blf.color(font, *text_col)
        blf.position(font, (x0 + x1) / 2 - nw / 2, ry0 + 5 * f, 0)
        blf.draw(font, name)
    if hov is not None and hov[0] == reg.as_pointer() and hov[1] < len(cells) and cells[hov[1]][0] == "cell":
        k, x0, y0, x1, y1, p = cells[hov[1]]
        from . import lifting_rig as RG
        tip = GL.tooltip(*p, lookup=RG.lookup())
        blf.size(font, 11 * f)
        lines = wrap(tip, reg.width - 16 * f, font)
        lh = 15 * f
        ty = oy - y1 - 6 * f
        h = lh * len(lines)
        if ty - h < 4 * f:
            ty = oy - y0 + h + 6 * f
        tw = max(blf.dimensions(font, ln)[0] for ln in lines)
        tx = max(4 * f, min((x0 + x1) / 2 - tw / 2, reg.width - tw - 4 * f))
        tb = tip_box(TIP_BG, TIP_TEXT)
        _tris(_rect(tx - 5 * f, ty - h - 3 * f, tx + tw + 5 * f, ty + 3 * f), tb.bg)
        blf.color(font, *tb.text)
        for j, ln in enumerate(lines):
            blf.position(font, tx, ty - lh * (j + 1) + 4 * f, 0)
            blf.draw(font, ln)
    gpu.state.blend_set("NONE")


def _strip_dragged(reg, f) -> None:
    """The strip drawn at another width than the one we set, at the same UI scale: the user dragged its edge – kept for
    the next time (never while we have not set it, never after a change of the UI scale)."""
    st = STATE["strip_set"]
    if not st or abs(st[1] - f) > 1e-6:
        return
    w100 = round(reg.width / f)
    if abs(w100 - st[0]) > 6 and 120 <= w100 <= 600:
        STATE["strip_set"] = (w100, f)
        _store_width(w100)


def strip_hit(area, mx: int, my: int):
    """(region, cell index, (kind, label, numbers)) of the strip cell under the window point (mx, my), or None."""
    reg = next((r for r in area.regions if r.type == "TOOLS"), None)
    if reg is None or not (reg.x <= mx < reg.x + reg.width and reg.y <= my < reg.y + reg.height):
        return None
    f = fac()
    x, y = mx - reg.x, my - reg.y
    ox, oy = reg.view2d.view_to_region(0.0, 0.0, clip=False)
    cells, _h = strip_cells(reg.width, f)
    for i, (k, x0, y0, x1, y1, p) in enumerate(cells):
        if k == "cell" and x0 <= x <= x1 and oy - y1 <= y <= oy - y0:
            return reg, i, p
    return reg, None, None


class FRGEAR_PT_strip(bpy.types.Panel):
    """The gear strip: click a piece of the set, then a picture – the new piece hangs below it"""
    bl_space_type = "NODE_EDITOR"
    bl_region_type = "TOOLS"
    bl_label = "Gear"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        return getattr(context.space_data, "tree_type", "") == TREE

    def draw(self, context):
        reg = context.region
        _cells, h = strip_cells(reg.width if reg is not None else STRIP_WIDTH, fac())
        col = self.layout.column()
        col.scale_y = max(1.0, h / (20 * fac()))   # room for the drawn strip, so Blender scrolls it
        col.label(text="")


# --------------------------------------------------------------------------------------------------------------------
# Blender's tool buttons and header in our tree only

_TOOLS: dict = {}


def _hide_tools():
    """Blender's tool buttons (Select, Annotate …) hide in this tree's toolbar region – the strip is there; every
    other node editor keeps them. A ``poll`` is taken only at registration (CLAUDE.md section 8)."""
    cls = getattr(bpy.types, "NODE_PT_tools_active", None)
    if cls is None or "cls" in _TOOLS:
        return
    own = cls.__dict__.get("poll")
    inherited = getattr(cls, "poll", None)

    def poll(c, context):
        if getattr(context.space_data, "tree_type", "") == TREE:
            return False
        return inherited(context) if inherited is not None else True
    try:
        bpy.utils.unregister_class(cls)
        cls.poll = classmethod(poll)
        bpy.utils.register_class(cls)
        _TOOLS.update({"cls": cls, "own": own})
    except Exception as exc:  # noqa: BLE001 – the strip then shares the region with Blender's buttons
        print("Fresing Render: Blender's node tools not hidden in the gear canvas:", exc)


def _show_tools():
    cls = _TOOLS.pop("cls", None)
    if cls is None:
        return
    own = _TOOLS.pop("own", None)
    try:
        bpy.utils.unregister_class(cls)
        if own is None:
            del cls.poll
        else:
            cls.poll = own
        bpy.utils.register_class(cls)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: Blender's node tools not put back:", exc)


_HEAD: dict = {}


def _header(self, context):
    if getattr(context.space_data, "tree_type", "") != TREE:
        return _HEAD["draw"](self, context)
    layout = self.layout
    layout.template_header()
    row = layout.row(align=True)
    row.operator("frgear.home", text="", icon="HOME")
    layout.separator_spacer()
    sub = layout.row()
    text, icon, alert = summary_now()
    if STATE["msg"]:
        sub.alert = bool(STATE["msg_bad"])
        sub.label(text=STATE["msg"], icon="ERROR" if STATE["msg_bad"] else "INFO")
    else:
        sub.alert = alert
        sub.label(text=text, icon=icon)
    layout.separator_spacer()
    if can_fold():
        layout.operator("frgear.fold", text="Fold alike", icon="TRIA_UP")
    from . import gear_window                          # task 0611: this load's multi-crane lift
    ld = gear_window.the_load(context.scene)
    op = layout.operator("fresing.multi_window", text="Multi-crane lift…", icon="CON_TRACKTO")
    op.load = getattr(ld, "name", "") or ""
    if STATE["msg"]:
        right = layout.row()
        right.alert = alert
        right.label(text=text, icon=icon)


def _swap_header() -> bool:
    cls = bpy.types.NODE_HT_header
    if not hasattr(cls.draw, "_draw_funcs"):
        cls._dyn_ui_initialize()
    funcs = cls.draw._draw_funcs
    for i, fn in enumerate(funcs):
        if getattr(fn, "__qualname__", "").startswith("NODE_HT_header.draw"):
            _HEAD["draw"] = fn
            funcs[i] = _header
            return True
    return False


def _unswap_header():
    funcs = getattr(bpy.types.NODE_HT_header.draw, "_draw_funcs", [])
    for i, fn in enumerate(funcs):
        if fn is _header:
            funcs[i] = _HEAD["draw"]


# --------------------------------------------------------------------------------------------------------------------
# Shift+A: our kinds only, in our tree only

CATEGORY = "FR_GEAR"


def _categories():
    import nodeitems_utils
    from nodeitems_utils import NodeCategory, NodeItem

    class Cat(NodeCategory):
        @classmethod
        def poll(cls, context):
            return getattr(context.space_data, "tree_type", "") == TREE
    fams = (("FRGEAR_START", "Hooks and fixed points", LS.STARTS),
            ("FRGEAR_CONN", "Links and shackles", ("master_link", "quad_set", "shackle", "hook")),
            ("FRGEAR_LEGS", "Legs and slings", LS.LEGS), ("FRGEAR_HOIST", "Hoists and swivels", ("hoist", "swivel")),
            ("FRGEAR_HEAVE", "Heave units", (LS.HEAVE_UNIT,)),
            ("FRGEAR_OTHER", "Spreaders and ends", ("spreader", "lift_point", LS.ROUND_PART)))
    return nodeitems_utils, [Cat(i, lab, items=[NodeItem(IDNAME[k]) for k in ks]) for i, lab, ks in fams]


# --------------------------------------------------------------------------------------------------------------------
# for 0546: the interface

def canvas(area, load=None):
    """Make ``area`` the gear canvas of ``load`` (an object or a scene; default the scene): a node editor on the
    "Lifting gear" tree, built from the load's text, the strip at its width, laid out by our Home. Returns the tree."""
    load = load if load is not None else bpy.context.scene
    t = canvas_tree()
    STATE["g_text"] = None
    build(graph(load), t, load=load)
    if area is not None:
        if area.type != "NODE_EDITOR":
            area.type = "NODE_EDITOR"
        space = area.spaces.active
        space.tree_type = TREE
        space.node_tree = t
        if hasattr(space, "show_region_toolbar"):
            set_regions(area, show_region_toolbar=True)
        if hasattr(space, "show_region_ui"):
            set_regions(area, show_region_ui=False)             # Blender's node sidebar (Group, Node …) means nothing here
        tries = [0]
        bpy.app.timers.register(lambda: _settle(area, tries), first_interval=0.05)
    return t


def _settle(area, tries):
    """After the area became the canvas: the strip shown at its width, then our Home (each once Blender drew it)."""
    tries[0] += 1
    try:
        if window_of(area) is None:                      # (the window was closed meanwhile)
            return None
        space = area.spaces.active
        if space.type != "NODE_EDITOR":
            return None
        if not space.show_region_toolbar:
            set_regions(area, show_region_toolbar=True)
            return 0.1 if tries[0] < 30 else None
        reg = next((r for r in area.regions if r.type == "TOOLS"), None)
        if reg is None or reg.width <= 1:
            return 0.1 if tries[0] < 30 else None
        if not set_strip_width(area, strip_width()) and tries[0] < 30:
            return 0.1
        home(area)
    except (ReferenceError, AttributeError, RuntimeError):
        pass
    return None


def set_strip_width(area, px100: int) -> bool:
    """The strip ``px100`` px wide at 100 % (times the UI scale). Remembers what it set: a later other width is the
    user's drag (kept for the next time)."""
    from . import ui_left
    ok = ui_left.fit_width(area, int(px100 * fac()))
    if ok:
        STATE["strip_set"] = (px100, fac())
    return ok


def select_node(nid: str | None) -> bool:
    """Select one piece of the set on the canvas (None: none). False when it is not on the canvas."""
    t = canvas_tree(make=False)
    if t is None:
        return False
    if nid is not None:
        _show(t, nid)
    hit = False
    STATE["building"] += 1
    try:
        for n in t.nodes:
            n.select = nid is not None and n.get(GID) == nid
            if n.select:
                t.nodes.active = n
                hit = True
    finally:
        STATE["building"] -= 1
    STATE["selection"] = _selection(t)
    STATE["active"] = nid if hit else None
    tag_redraw()
    return hit


def _show(t, nid: str) -> bool:
    """A piece folded away (task 0548: a marker on the load clicked, a point chosen by number): its groups are
    unfolded so it is drawn. True when something was unfolded."""
    g = graph(load_of(t))
    did = False
    for _ in range(8):                               # nested folds: the outer group first, then the one inside
        fo = folding(g)
        if nid not in fo.hidden:
            break
        for p, tops in fo.groups:
            if any(nid in (GL.branch(g, x) or {x}) for x in tops[1:]):
                opened().add(p)
                did = True
                break
        else:
            break
    if did:
        build(g, t)
    return did


def selected() -> str | None:
    """The id of the selected (active) piece, or None."""
    t = canvas_tree(make=False)
    if t is None:
        return None
    n = t.nodes.active
    if n is not None and n.select and n.get(GID):
        return n.get(GID)
    sel = [n for n in t.nodes if n.select and n.get(GID)]
    return sel[0].get(GID) if len(sel) == 1 else None


class Added:
    """What ``add`` did: ``ok``, the new piece's ``id``, the ``message`` (plain words)."""

    def __init__(self, ok: bool, nid: str | None, message: str):
        self.ok, self.id, self.message = ok, nid, message

    def __repr__(self):
        return f"Added({self.ok}, {self.id!r}, {self.message!r})"


NOTHING_SELECTED = "Click a piece of the set first – the new piece hangs under it."


def add(kind: str, under: str | None = None, numbers: dict | None = None, push: bool = False) -> Added:
    """Hang a new piece of ``kind`` under the piece ``under`` (default: the selected one) by the snap rules – below,
    in between, or refused in words. A start with nothing selected: a second start (tandem). ``push``: one undo step
    (an operator pushes its own)."""
    t = canvas_tree()
    load = load_of(t)
    g = graph(load)
    if lock_on():
        say(CLIENT, True)
        return Added(False, None, CLIENT)
    numbers = sling_numbers(kind, numbers)              # task 0657b
    under = under if under is not None else selected()
    if not g.nodes and kind in LS.STARTS:
        nid = GL.add_root(g, kind, numbers)
        write(g, load, "start")
        build(g, t, select=nid)
        say(f"{LS.TITLES[kind]} at the top: now add the gear below it.")
        if push:
            _push("Gear: start")
        return Added(True, nid, STATE["msg"])
    if not under or g.node(under) is None:
        if kind in LS.STARTS:
            nid = GL.add_root(g, kind, numbers)
            write(g, load, "tandem")
            build(g, t, select=nid)
            say(f"A second {GL.word(kind)} beside the first: a tandem lift (shown). For a lift with two or three cranes press Multi-crane lift… at the top.")
            if push:
                _push("Gear: tandem")
            return Added(True, nid, STATE["msg"])
        say(NOTHING_SELECTED, True)
        return Added(False, None, NOTHING_SELECTED)
    d = GL.decide(g, under, kind, lookup=_look())
    if not d.ok:
        say(d.message, True)
        return Added(False, None, d.message)
    targets = GL.mirrors(g, under, folding(g))          # a folded node: under every repeat (task 0548)
    nid = GL.apply(g, d, kind, numbers=numbers)
    _same_on(g, targets, kind, numbers)
    write(g, load, "snap")
    build(g, t, select=nid)
    say(GL.snap_words(g, d, kind) + _on_all(g, targets))
    if push:
        _push("Gear: snap")
    return Added(True, nid, STATE["msg"])


MARGIN = 14                      # px at 100 %: Home's room round the set (task 0546: 0478 (b) at 100 % in the window)


def home(area) -> float:
    """Our own Home: the whole set in view, centred, at 100 % when it fits (smaller when it does not). Returns the
    zoom (1.0 = 100 %)."""
    t = canvas_tree(make=False)
    reg = next((r for r in area.regions if r.type == "WINDOW"), None) if area is not None else None
    if t is None or reg is None or not t.nodes or reg.width < 10:
        return 1.0
    f = fac()
    boxes = [node_box(n, f) for n in t.nodes]
    x0 = min(b[0] for b in boxes) - MARGIN * f
    x1 = max(b[2] for b in boxes) + MARGIN * f
    y1 = max(b[1] for b in boxes) + MARGIN * f
    y0 = min(b[3] for b in boxes) - MARGIN * f
    want = min(1.0, reg.width / max(1.0, x1 - x0), reg.height / max(1.0, y1 - y0))
    v2d = reg.view2d
    win = next((w for w in bpy.context.window_manager.windows if area in w.screen.areas[:]), None)
    if win is None:
        return want
    for _ in range(3):
        ax, _ay = v2d.region_to_view(0, 0)
        bx, _by = v2d.region_to_view(reg.width, reg.height)
        cur_w = bx - ax
        need_w = reg.width / want
        d = (cur_w - need_w) / 2
        if abs(d) < 0.5:
            break
        with bpy.context.temp_override(window=win, area=area, region=reg):
            bpy.ops.view2d.zoom(deltax=d, deltay=d * reg.height / max(1, reg.width))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if (y1 - y0) * want > reg.height * 0.98:
        cy = y1 - reg.height / want / 2               # a tall set: its top in view
    for _ in range(2):
        px, py = v2d.view_to_region(cx, cy, clip=False)
        dx, dy = reg.width / 2 - px, reg.height / 2 - py
        if abs(dx) < 1 and abs(dy) < 1:
            break
        with bpy.context.temp_override(window=win, area=area, region=reg):
            bpy.ops.view2d.pan(deltax=int(round(-dx)), deltay=int(round(-dy)))
    area.tag_redraw()
    ax, _ = v2d.region_to_view(0, 0)
    bx, _ = v2d.region_to_view(reg.width, 0)
    return reg.width / max(1e-6, (bx - ax))


# --------------------------------------------------------------------------------------------------------------------
# registration

_H: list = []
_CLASSES: list = []


def classes() -> list:
    _make_classes()
    return [FRGearTree, *NODE_CLASSES, FRGEAR_PT_strip]


def register():
    from . import ops_gear_nodes
    for c in classes() + list(ops_gear_nodes.CLASSES):
        if c.__doc__:
            c.__doc__ = " ".join(c.__doc__.split())
        bpy.utils.register_class(c)
        _CLASSES.append(c)
    nu, cats = _categories()
    try:
        nu.unregister_node_categories(CATEGORY)
    except KeyError:
        pass
    nu.register_node_categories(CATEGORY, cats)
    if not bpy.app.background:
        S = bpy.types.SpaceNodeEditor
        _H.append(("WINDOW", S.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW")))
        _H.append(("WINDOW", S.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL")))
        _H.append(("TOOLS", S.draw_handler_add(draw_strip, (), "TOOLS", "POST_PIXEL")))
        _swap_header()
        _hide_tools()
        ops_gear_nodes.add_keys()
    for h, fn in ((bpy.app.handlers.load_post, _on_load), (bpy.app.handlers.undo_post, _on_undo),
                  (bpy.app.handlers.redo_post, _on_redo)):
        if fn not in h:
            h.append(fn)


def unregister():
    from . import ops_gear_nodes
    import nodeitems_utils
    ops_gear_nodes.remove_keys()
    try:
        nodeitems_utils.unregister_node_categories(CATEGORY)
    except KeyError:
        pass
    while _H:
        region, h = _H.pop()
        bpy.types.SpaceNodeEditor.draw_handler_remove(h, region)
    if _HEAD:
        _unswap_header()
    _show_tools()
    for h, fn in ((bpy.app.handlers.load_post, _on_load), (bpy.app.handlers.undo_post, _on_undo),
                  (bpy.app.handlers.redo_post, _on_redo)):
        if fn in h:
            h.remove(fn)
    while _CLASSES:
        c = _CLASSES.pop()
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
    _TEX.clear()
    _NTEX.clear()
    _SH.clear()
    _ITEMS.clear()
