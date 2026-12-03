"""Study 0478 – a custom node tree "Lifting gear" in Blender 5.2.3: the tree type, one socket type for the load path,
one node class per kind of ``graph.KINDS``, the Add menu, refused links, status dots + use %, the canvas built from
the graph text and written back on every change, a group node, a click on a node → a hook for 0476.

Loaded beside the installed app (not part of it): ``register()`` / ``unregister()``. Everything here is a prototype.

Where the truth lives (both tried, ``MODE``):
  "text"  – the scene keeps the graph as text (``scene[PROP]``, the stand-in for ``FRLiftLoad.gear_set``); the canvas
            tree is app-made, rebuilt from the text when missing or different, and every change is written back;
  "tree"  – the tree datablock is the truth, saved in the .blend.
"""
from __future__ import annotations

import json
import os
import sys
import time

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, StringProperty

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import graph as G  # noqa: E402

TREE = "FRLiftingGearTree"
SOCKET = "FRGearLoadSocket"
PROP = "fr_gear_graph"             # on the scene: the graph as text (stand-in for FRLiftLoad.gear_set)
CANVAS = "FR gear canvas"          # the app-made tree's name
MODE = ["text"]
COMPACT = [False]                  # the node look: False = every value on the node, True = name + dot + use %
DEBOUNCE = [0.12]                  # s of quiet before a re-solve while a value is dragged (0 = at once)

STATE = {"building": 0, "results": {}, "refused": {}, "last_change": 0.0, "pending": False, "solves": [],
         "writes": 0, "active": None, "clicks": [], "message": ""}

FAMILY_COLOUR = {          # node body tint per family (Blender tints the whole node with use_custom_color)
    "start": (0.18, 0.36, 0.20), "connector": (0.30, 0.30, 0.34), "leg": (0.25, 0.28, 0.40),
    "frame": (0.36, 0.30, 0.22), "hoist": (0.40, 0.25, 0.20), "end": (0.22, 0.32, 0.34), "group": (0.30, 0.22, 0.38),
}
APP_COLOUR = [(0.18, 0.36, 0.20)]   # 0477's app colour (Fresing Green, darkened for a node body): start nodes follow it
DOT = {"ok": "STRIP_COLOR_04", "warn": "STRIP_COLOR_03", "bad": "STRIP_COLOR_01", "refused": "STRIP_COLOR_01",
       "idle": "STRIP_COLOR_09"}


def show_parts_hook(node_id: str, names: list) -> None:
    """0476's shared "show these parts" piece will go here; the prototype prints and records."""
    STATE["clicks"].append((node_id, list(names)))
    print("[0478] show parts of", node_id, names, flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# tree, socket
# ---------------------------------------------------------------------------------------------------------------------

def in_gear_window(context) -> bool:
    win = getattr(context, "window", None)
    try:
        return bool(win is not None and win.screen.get("fr_gear"))
    except (AttributeError, ReferenceError):
        return False


class FRLiftingGearTree(bpy.types.NodeTree):
    """The load path of one lifting-gear set: from the hook down to the lift points"""
    bl_idname = TREE
    bl_label = "Lifting gear"
    bl_icon = "CON_CHILDOF"

    @classmethod
    def poll(cls, context):
        # shown in the editor-type menu only where POLL_ANYWHERE says (study: does hiding it work?)
        return POLL_ANYWHERE[0] or in_gear_window(context)

    def update(self):
        tree_changed(self, "update")


POLL_ANYWHERE = [True]


class FRGearLoadSocket(bpy.types.NodeSocket):
    """The load path: a link carries the load from the fitting above to the one below"""
    bl_idname = SOCKET
    bl_label = "Load path"

    def draw(self, context, layout, node, text):
        layout.label(text=text)

    @classmethod
    def draw_color_simple(cls):
        return (0.85, 0.75, 0.25, 1.0)


# ---------------------------------------------------------------------------------------------------------------------
# nodes
# ---------------------------------------------------------------------------------------------------------------------

def _prop_update(self, context):
    tree = self.id_data
    if STATE["building"]:
        return
    if self.bl_idname.endswith("master_link") or self.bl_idname.endswith("spreader") or self.bl_idname.endswith("group"):
        sync_outputs(self)
    tree_changed(tree, "value")


def _make_prop(name, spec):
    typ, default, extra = spec
    label = {"wll": "WLL t", "size": "mm", "grade": "Grade", "length": "Length m", "legs": "Legs", "outs": "Lugs",
             "shape": "Shape", "name": "Name", "chain_out": "Chain out m", "group": "Group"}.get(name, name)
    if typ == "f":
        return FloatProperty(name=label, default=default, min=0.0, soft_max=500.0, precision=2, update=_prop_update)
    if typ == "i":
        return IntProperty(name=label, default=default, min=extra[0], max=extra[1], update=_prop_update)
    if typ == "e":
        return EnumProperty(name=label, items=[(v, v, "") for v in extra], default=default, update=_prop_update)
    return StringProperty(name=label, default=default, update=_prop_update)


class FRGearNodeBase:
    bl_width_default = 190
    kind = ""

    @classmethod
    def poll(cls, ntree):
        return ntree.bl_idname == TREE

    def init(self, context):
        k = G.KINDS[self.kind]
        for i in range(k.n_in):
            self.inputs.new(SOCKET, "Hangs from" if i == 0 else "Hangs from (2)")
        sync_outputs(self)
        fam = k.family
        self.use_custom_color = True
        self.color = APP_COLOUR[0] if fam == "start" else FAMILY_COLOUR[fam]
        if not self.get("gid"):
            self["gid"] = new_id(self.id_data)

    def copy(self, node):
        # Ctrl+C / Ctrl+V and Shift+D: a copy gets its own id
        self["gid"] = new_id(self.id_data)

    def draw_label(self):
        k = G.KINDS[self.kind]
        p = {n: getattr(self, n) for n in k.params}
        if self.kind == "chain_leg":
            return f"Chain leg {p['size']} mm G{p['grade']}"
        if self.kind == "shackle":
            return f"Shackle {p['wll']} t"
        if self.kind == "lift_point":
            return f"Lift point {p['name']}"
        if self.kind == "group":
            return f"{p['group'] or 'Group'}"
        if self.kind == "master_link":
            return f"Master link · {p['legs']} legs"
        return k.label

    def draw_buttons(self, context, layout):
        res = STATE["results"].get((self.id_data.name, self.get("gid", "")))
        row = layout.row(align=True)
        if res is None:
            row.label(text="–", icon=DOT["idle"])
        else:
            _f, use, state, words = res
            if state == "refused":
                col = layout.column(align=True)
                col.alert = True
                col.label(text="Refused", icon="ERROR")
                for line in _wrap(words, 30):
                    col.label(text=line)
                return
            row.label(text=(f"{use:.0f} %" if use is not None else words), icon=DOT.get(state, DOT["idle"]))
        if COMPACT[0]:
            return                       # the compact look: the values are in the canvas's side panel
        k = G.KINDS[self.kind]
        for name in k.params:
            if name in ("name",) and self.kind == "lift_point":
                continue
            layout.prop(self, name)

    def draw_buttons_ext(self, context, layout):
        self.draw_buttons(context, layout)


def _wrap(text, n):
    out, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > n:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        out.append(line)
    return out


def _node_class(kind):
    k = G.KINDS[kind]
    ann = {name: _make_prop(name, spec) for name, spec in k.params.items()}
    return type(f"FRGEAR_NODE_{kind}", (FRGearNodeBase, bpy.types.Node),
                {"bl_idname": f"FRGearNode_{kind}", "bl_label": k.label, "bl_icon": k.icon, "kind": kind,
                 "__annotations__": ann, "__doc__": f"{k.label} ({k.family})"})


NODE_CLASSES = [_node_class(k) for k in G.KINDS]
IDNAME = {c.kind: c.bl_idname for c in NODE_CLASSES}
KIND_OF = {c.bl_idname: c.kind for c in NODE_CLASSES}


def sync_outputs(node) -> None:
    groups = groups_of(node.id_data)
    want = G.n_outputs({"kind": node.kind, "p": {n: getattr(node, n) for n in G.KINDS[node.kind].params}}, groups)
    names = ["To " + "ABCDEFGHIJKLMNOP"[i] if want > 1 else "Carries" for i in range(want)]
    while len(node.outputs) > want:
        node.outputs.remove(node.outputs[-1])
    while len(node.outputs) < want:
        node.outputs.new(SOCKET, names[len(node.outputs)])
    for s, n in zip(node.outputs, names):
        s.name = n


def new_id(tree) -> str:
    used = {n.get("gid", "") for n in tree.nodes}
    k = tree.get("fr_next_id", 1)
    while f"n{k}" in used:
        k += 1
    tree["fr_next_id"] = k + 1
    return f"n{k}"


# ---------------------------------------------------------------------------------------------------------------------
# graph <-> canvas
# ---------------------------------------------------------------------------------------------------------------------

def groups_of(tree) -> dict:
    try:
        return json.loads(tree.get("fr_groups", "{}"))
    except (TypeError, ValueError):
        return {}


def to_graph(tree) -> dict:
    g = {"format": G.FORMAT, "version": G.VERSION, "nodes": [], "links": [], "groups": groups_of(tree)}
    for n in tree.nodes:
        kind = KIND_OF.get(n.bl_idname)
        if kind is None:
            continue
        g["nodes"].append({"id": n.get("gid", n.name), "kind": kind,
                           "p": {p: getattr(n, p) for p in G.KINDS[kind].params if hasattr(n, p)},
                           "at": [round(n.location.x), round(n.location.y)]})
    for l in tree.links:
        a, b = l.from_node, l.to_node
        if KIND_OF.get(a.bl_idname) is None or KIND_OF.get(b.bl_idname) is None:
            continue
        o = list(a.outputs).index(l.from_socket)
        i = list(b.inputs).index(l.to_socket)
        g["links"].append({"a": a.get("gid", a.name), "o": o, "b": b.get("gid", b.name), "i": i})
    return g


def build(tree, g) -> None:
    """The canvas made from the graph (every node and link again)."""
    STATE["building"] += 1
    try:
        tree.nodes.clear()
        tree["fr_groups"] = json.dumps(g.get("groups") or {})
        by_id = {}
        top = 0
        for nd in g["nodes"]:
            n = tree.nodes.new(IDNAME[nd["kind"]])
            n["gid"] = nd["id"]
            for p, v in (nd.get("p") or {}).items():
                try:
                    setattr(n, p, type(getattr(n, p))(v) if not isinstance(getattr(n, p), str) else str(v))
                except (TypeError, ValueError, AttributeError):
                    pass
            sync_outputs(n)
            if COMPACT[0]:
                n.width = 150
            at = nd.get("at") or [0, 0]
            n.location = (at[0], at[1])
            by_id[nd["id"]] = n
            if nd["id"].startswith("n") and nd["id"][1:].isdigit():
                top = max(top, int(nd["id"][1:]))
        tree["fr_next_id"] = top + 1
        for l in g["links"]:
            a, b = by_id.get(l["a"]), by_id.get(l["b"])
            if a is None or b is None or l["o"] >= len(a.outputs) or l["i"] >= len(b.inputs):
                continue
            tree.links.new(a.outputs[l["o"]], b.inputs[l["i"]])
        for n in tree.nodes:
            n.select = False             # (nodes.new leaves every new node selected)
    finally:
        STATE["building"] -= 1
    solve_now(tree)


def canvas(scene, make: bool = True):
    """The canvas tree for the scene's graph: found by name, rebuilt when missing or different from the text."""
    tree = bpy.data.node_groups.get(CANVAS)
    text = scene.get(PROP, "")
    if MODE[0] == "tree":
        if tree is None and make:
            tree = bpy.data.node_groups.new(CANVAS, TREE)
            tree.use_fake_user = True
        return tree
    if tree is None:
        if not make:
            return None
        STATE["building"] += 1           # (measured: a new tree runs update() at once – it wrote "no nodes" over
        try:                             #  the scene's text before this guard)
            tree = bpy.data.node_groups.new(CANVAS, TREE)
        finally:
            STATE["building"] -= 1
    if text:
        g = json.loads(text)
        if not G.same(g, to_graph(tree)):
            build(tree, g)
    return tree


def tree_changed(tree, why: str) -> None:
    if STATE["building"] or STATE.get("loading") or tree is None or tree.bl_idname != TREE:
        return
    if LOCKED[0]() and MODE[0] == "text" and tree.name == CANVAS:
        _revert_later(tree.name)     # Client view: the canvas shows the set; a change is put back from the text
        return
    STATE["last_change"] = time.perf_counter()
    if MODE[0] == "text" and tree.name == CANVAS:
        write_back(tree)
    schedule_solve(tree)


LOCKED = [lambda: False]           # the app's Client view lock (set by the driver: lock.ON[0])
READ_ONLY = "Client view: the set is shown, not changed"


def _revert_later(name) -> None:
    if STATE.get("reverting"):
        return
    STATE["reverting"] = True

    def later():
        STATE["reverting"] = False
        t = bpy.data.node_groups.get(name)
        scene = bpy.context.scene
        if t is not None and scene.get(PROP):
            build(t, json.loads(scene[PROP]))
            STATE["reverts"] = STATE.get("reverts", 0) + 1
        STATE["message"] = READ_ONLY
        return None

    bpy.app.timers.register(later, first_interval=0.0)


def write_back(tree) -> None:
    scene = bpy.context.scene if bpy.context.scene is not None else bpy.data.scenes[0]
    text = G.dumps(to_graph(tree))
    if scene.get(PROP) != text:
        scene[PROP] = text
        STATE["writes"] += 1


def schedule_solve(tree) -> None:
    if DEBOUNCE[0] <= 0 or bpy.app.background:
        solve_now(tree)
        return
    if STATE["pending"]:
        return
    STATE["pending"] = True
    name = tree.name

    def later():
        quiet = time.perf_counter() - STATE["last_change"]
        if quiet < DEBOUNCE[0]:
            return DEBOUNCE[0] - quiet
        STATE["pending"] = False
        t = bpy.data.node_groups.get(name)
        if t is not None:
            solve_now(t)
        return None

    bpy.app.timers.register(later, first_interval=DEBOUNCE[0])


def solve_now(tree) -> float:
    t0 = time.perf_counter()
    g = to_graph(tree)
    res = G.solve(g)
    refused = G.refusals(g)
    links = list(tree.links)
    bad = {k for k, _nid, _t in refused}
    # the links in to_graph's order are the tree's own links minus foreign ones (all ours here)
    for k, l in enumerate(links):
        want = k not in bad
        if l.is_valid != want:
            try:
                l.is_valid = want
            except (AttributeError, TypeError):
                pass
    for key in [k for k in STATE["results"] if k[0] == tree.name]:
        del STATE["results"][key]
    for nid, r in res.items():
        STATE["results"][(tree.name, nid)] = r
    STATE["refused"][tree.name] = refused
    STATE["message"] = refused[0][2] if refused else ""
    dt = time.perf_counter() - t0
    STATE["solves"].append(dt)
    for win in getattr(bpy.context.window_manager, "windows", []):
        for area in win.screen.areas:
            if area.type == "NODE_EDITOR":
                area.tag_redraw()
    return dt


def summary(tree) -> str:
    res = [(k[1], v) for k, v in STATE["results"].items() if k[0] == tree.name and v[1] is not None]
    if not res:
        return "No load yet"
    nid, worst = max(res, key=lambda kv: kv[1][1])
    node = next((n for n in tree.nodes if n.get("gid") == nid.split("/")[0]), None)
    label = node.draw_label() if node is not None else nid
    if "/" in nid and node is not None:
        label += " (inside)"
    return f"Weakest: {label} – {worst[1]:.0f} %"


# ---------------------------------------------------------------------------------------------------------------------
# Add menu (nodeitems_utils still works for Python trees in 5.2) – our kinds only, only in our tree
# ---------------------------------------------------------------------------------------------------------------------

def _menu_items():
    import nodeitems_utils
    from nodeitems_utils import NodeCategory, NodeItem

    class GearCategory(NodeCategory):
        @classmethod
        def poll(cls, context):
            return getattr(context.space_data, "tree_type", "") == TREE

    fams = (("FRGEAR_START", "Start", ("crane_hook", "hoist_hook", "fixed_point")),
            ("FRGEAR_CONN", "Fittings", ("master_link", "quad_set", "shackle", "hook", "equaliser")),
            ("FRGEAR_LEGS", "Legs", ("chain_leg", "round_sling")),
            ("FRGEAR_FRAME", "Beams and hoists", ("spreader", "hoist")),
            ("FRGEAR_END", "Lift points", ("lift_point",)),
            ("FRGEAR_GROUP", "Saved sets", ("group",)))
    return nodeitems_utils, [GearCategory(ident, label, items=[NodeItem(IDNAME[k]) for k in kinds])
                             for ident, label, kinds in fams]


# ---------------------------------------------------------------------------------------------------------------------
# operators
# ---------------------------------------------------------------------------------------------------------------------

class FRGEAR_OT_template(bpy.types.Operator):
    """Starts the set from a ready-made card: the canvas shows its nodes, ready to change"""
    bl_idname = "frgear.template"
    bl_label = "Use this card"
    bl_options = {"REGISTER", "UNDO"}

    card: StringProperty(default="2 legs")

    def execute(self, context):
        scene = context.scene
        g = G.template(self.card) if self.card in G.CARDS else getattr(G, "picture_" + self.card)()
        scene[PROP] = G.dumps(g)
        tree = canvas(scene)
        if MODE[0] == "tree":
            build(tree, g)
        view_all(context)
        return {"FINISHED"}


class FRGEAR_OT_put_on_load(bpy.types.Operator):
    """Puts this set on the load: its ends snap to the lift points (prototype: draws the stand-in preview)"""
    bl_idname = "frgear.put_on_load"
    bl_label = "Put on the load"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        tree = canvas(context.scene)
        if STATE["refused"].get(tree.name):
            self.report({"ERROR"}, STATE["refused"][tree.name][0][2])
            return {"CANCELLED"}
        import preview
        preview.draw(context.scene, to_graph(tree))
        self.report({"INFO"}, "Put on the load (stand-in preview)")
        return {"FINISHED"}


class FRGEAR_OT_save_group(bpy.types.Operator):
    """Saves the selected nodes as a set and puts one group node in their place (Blender's own Ctrl+G does not work in
    a Python node tree)"""
    bl_idname = "frgear.save_group"
    bl_label = "Save as a group node"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(default="4-leg 10 mm")

    def execute(self, context):
        tree = context.space_data.edit_tree if getattr(context, "space_data", None) else canvas(context.scene)
        sel = [n for n in tree.nodes if n.select and KIND_OF.get(n.bl_idname)]
        ok, text = save_group(tree, sel, self.name)
        self.report({"INFO"} if ok else {"ERROR"}, text)
        return {"FINISHED"} if ok else {"CANCELLED"}


def save_group(tree, sel, name):
    g = to_graph(tree)
    ids = {n.get("gid") for n in sel}
    inside = [l for l in g["links"] if l["a"] in ids and l["b"] in ids]
    ins = [l for l in g["links"] if l["a"] not in ids and l["b"] in ids]
    outs = [l for l in g["links"] if l["a"] in ids and l["b"] not in ids]
    if len(ins) != 1:
        return False, "A group node hangs from one link: pick nodes with exactly one link coming in from above"
    sub = {"nodes": [dict(n) for n in g["nodes"] if n["id"] in ids], "links": inside, "in": [ins[0]["b"], ins[0]["i"]],
           "out": [[l["a"], l["o"]] for l in outs]}
    groups = groups_of(tree)
    groups[name] = sub
    g["groups"] = groups
    xs = [n["at"] for n in sub["nodes"]]
    gid = new_id(tree)
    g["nodes"] = [n for n in g["nodes"] if n["id"] not in ids] + [
        {"id": gid, "kind": "group", "p": {"group": name},
         "at": [sum(a[0] for a in xs) / len(xs), sum(a[1] for a in xs) / len(xs)]}]
    g["links"] = [l for l in g["links"] if not (l["a"] in ids or l["b"] in ids)]
    g["links"].append({"a": ins[0]["a"], "o": ins[0]["o"], "b": gid, "i": 0})
    for k, l in enumerate(outs):
        g["links"].append({"a": gid, "o": k, "b": l["b"], "i": l["i"]})
    build(tree, g)
    if MODE[0] == "text":
        write_back(tree)
    return True, f"Saved as '{name}': one group node with {len(outs)} ends"


def view_all(context) -> None:
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "NODE_EDITOR" and area.spaces.active.tree_type == TREE:
                region = next(r for r in area.regions if r.type == "WINDOW")
                try:
                    with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                        bpy.ops.node.view_all()
                except RuntimeError:
                    pass


# ---------------------------------------------------------------------------------------------------------------------
# a click on a node: the active node changes (msgbus) → the hook
# ---------------------------------------------------------------------------------------------------------------------

OWNER = object()


def _active_changed(*_args):
    tree = bpy.data.node_groups.get(CANVAS)
    if tree is None:
        return
    n = tree.nodes.active
    gid = n.get("gid") if n is not None else None
    if gid and gid != STATE["active"]:
        STATE["active"] = gid
        show_parts_hook(gid, [f"{n.draw_label()} (stand-in part)"])


def _draw_watch():
    """Fallback for the click hook: the node editor's draw asks for the active node (runs at every redraw)."""
    space = bpy.context.space_data
    tree = getattr(space, "edit_tree", None)
    if tree is None or tree.bl_idname != TREE:
        return
    n = tree.nodes.active
    gid = n.get("gid") if n is not None else None
    if gid and gid != STATE["active"]:
        STATE["active"] = gid
        STATE.setdefault("draw_hits", 0)
        STATE["draw_hits"] += 1
        show_parts_hook(gid, [f"{n.draw_label()} (stand-in part)"])


_HANDLES = []


def subscribe():
    bpy.msgbus.clear_by_owner(OWNER)
    bpy.msgbus.subscribe_rna(key=(bpy.types.Nodes, "active"), owner=OWNER, args=(), notify=_active_changed)


# ---------------------------------------------------------------------------------------------------------------------
# header of the canvas: our own line for our tree (Blender's header for every other tree type)
# ---------------------------------------------------------------------------------------------------------------------

_ORIG = {}


def _header(self, context):
    space = context.space_data
    if getattr(space, "tree_type", "") != TREE:
        return _ORIG["draw"](self, context)
    layout = self.layout
    layout.template_header()
    row = layout.row(align=True)
    row.menu("NODE_MT_view")
    row.menu("NODE_MT_select")
    row.menu("NODE_MT_add")
    layout.separator_spacer()
    tree = space.edit_tree
    if tree is not None:
        msg = STATE["message"] if STATE["refused"].get(tree.name) else summary(tree)
        if LOCKED[0]():
            msg = READ_ONLY + " · " + summary(tree)
        sub = layout.row()
        sub.alert = bool(STATE["refused"].get(tree.name))
        sub.label(text=msg, icon="ERROR" if sub.alert else "INFO")
    layout.separator_spacer()
    layout.operator("frgear.save_group", text="Save as a group node", icon="NODETREE")


def _swap_header():
    cls = bpy.types.NODE_HT_header
    funcs = cls.draw._draw_funcs if hasattr(cls.draw, "_draw_funcs") else None
    if funcs is None:
        cls._dyn_ui_initialize()
        funcs = cls.draw._draw_funcs
    for i, f in enumerate(funcs):
        if getattr(f, "__qualname__", "").startswith("NODE_HT_header.draw"):
            _ORIG["draw"] = f
            _ORIG["i"] = i
            funcs[i] = _header
            return True
    return False


def _unswap_header():
    cls = bpy.types.NODE_HT_header
    funcs = getattr(cls.draw, "_draw_funcs", [])
    for i, f in enumerate(funcs):
        if f is _header:
            funcs[i] = _ORIG["draw"]
    _ORIG.clear()


# ---------------------------------------------------------------------------------------------------------------------

class FRGEAR_PT_selected(bpy.types.Panel):
    """The compact look's settings: the selected node's values in the canvas's side panel"""
    bl_space_type = "NODE_EDITOR"
    bl_region_type = "UI"
    bl_category = "Gear"
    bl_label = "Selected"

    @classmethod
    def poll(cls, context):
        return getattr(context.space_data, "tree_type", "") == TREE

    def draw(self, context):
        layout = self.layout
        n = context.active_node
        if n is None or KIND_OF.get(n.bl_idname) is None:
            layout.label(text="Click a node to see its values")
            return
        layout.label(text=n.draw_label(), icon=G.KINDS[n.kind].icon)
        res = STATE["results"].get((n.id_data.name, n.get("gid", "")))
        if res is not None:
            layout.label(text=res[3], icon=DOT.get(res[2], DOT["idle"]))
        col = layout.column()
        for name in G.KINDS[n.kind].params:
            col.prop(n, name)
        layout.separator()
        layout.label(text="Shows its parts in 3D (0476)", icon="HIDE_OFF")


CLASSES = (FRLiftingGearTree, FRGearLoadSocket, *NODE_CLASSES, FRGEAR_OT_template, FRGEAR_OT_put_on_load,
           FRGEAR_OT_save_group, FRGEAR_PT_selected)


@bpy.app.handlers.persistent
def _on_load_pre(_dummy=None):
    STATE["loading"] = True          # (measured: update() runs while a file is read, before load_post)


@bpy.app.handlers.persistent
def _on_load(_dummy=None):
    STATE["loading"] = False
    scene = bpy.context.scene
    if scene is not None and scene.get(PROP) and MODE[0] == "text":
        canvas(scene)


@bpy.app.handlers.persistent
def _on_save(_dummy=None):
    tree = bpy.data.node_groups.get(CANVAS)
    if tree is not None and MODE[0] == "text":
        write_back(tree)            # node positions: a drag fires no update – taken at save


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    nu, cats = _menu_items()
    try:
        nu.unregister_node_categories("FR_GEAR")
    except KeyError:
        pass
    nu.register_node_categories("FR_GEAR", cats)
    if not bpy.app.background:
        subscribe()
        _HANDLES.append(bpy.types.SpaceNodeEditor.draw_handler_add(_draw_watch, (), "WINDOW", "POST_PIXEL"))
        _swap_header()
    bpy.app.handlers.load_pre.append(_on_load_pre)
    bpy.app.handlers.load_post.append(_on_load)
    bpy.app.handlers.save_pre.append(_on_save)


def unregister():
    import nodeitems_utils
    try:
        nodeitems_utils.unregister_node_categories("FR_GEAR")
    except KeyError:
        pass
    bpy.msgbus.clear_by_owner(OWNER)
    while _HANDLES:
        bpy.types.SpaceNodeEditor.draw_handler_remove(_HANDLES.pop(), "WINDOW")
    if _ORIG:
        _unswap_header()
    for lst, f in ((bpy.app.handlers.load_post, _on_load), (bpy.app.handlers.save_pre, _on_save),
                   (bpy.app.handlers.load_pre, _on_load_pre)):
        while f in lst:
            lst.remove(f)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
