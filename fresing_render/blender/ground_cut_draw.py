"""The earth cut open, drawn (task 0869b): node trees and materials. The choices and the numbers: ``ground_cut.py``.

**One object knows where the cut is now**: "FR ground cut line", a few hidden points with the line's pieces, the ground's
height round it, how deep the slot is. Its own tree (``now_group``) works out the window at this moment from where the
machine stands – so a dragged part, a playing film, the queue and another PC all show the same, and no Python runs.

**Every surface of the ground closes itself.** The terrain, the live ground's tiles, the bed, the sea get one modifier
(``open_group``) that reads that object: faces inside the cut go, the corners of those on its edge are put onto the edge
(at the height the surface has there), and the edge is drawn down as the cut face (a live tile's skirt, its upright faces, goes where it is cut). So the face follows the ground to the
millimetre, also while it is being dug, and there is nothing to hide with a see-through material: the solid view, EEVEE and
Cycles show one and the same shape. Water is cut by the same tree a centimetre before the soil: its face ends where the
ground begins, whatever the waves do. Floors of a few big faces are cut by a solid first (``coarse``).

``body_group``: the bench under the slot (what lies in the slot lies on it) and the pit's floor. ``marks_group``: the scale
and the dimension line."""

from __future__ import annotations

import functools
import json

import bpy
import numpy as np

from ..core import ground_cut as G
from . import ground_looks as GL
from . import live_made

COLL = "FR ground cut"
TAG = "fr_ground_cut"              # on the collection: its scene's name; on objects: what they are
MOD = "FR ground cut"              # the modifier on what is cut
VERSION = 11
NUMS = ("s0", "s1", "back", "front", "bench", "stations", "step", "first", "columns", "u0", "du", "tool", "reach", "away")
# the opening's two ends when all the ground in front is taken away: which way is "inside", which way they run, where they start
ENDS = ("in0", "in1", "way0", "way1", "at0", "at1")
ROWS = 260                         # pieces along the bench and the floor
BEHIND = 0.01                          # m: how far the walls of a level sheet (a seabed) stand behind the opening's edge
OVER = 0.4                         # m: so far over the ground the cut goes
HALVES = 15                        # times a big face is divided at most along the opening's edge
LIP = 0.012                        # m: water is cut this far before the soil


# ---------------------------------------------------------------------------------------------------- node helpers

def _once(make):
    """The same step with the same inputs is one node, however often it is asked for: a field's node may feed any number of others.
    (Every new node costs Blender more the bigger the tree is: made anew each time, switching the look in on took 17 s instead of 6.)"""
    def key(v):
        return ("socket", v.as_pointer()) if isinstance(v, bpy.types.NodeSocket) else tuple(map(key, v)) if isinstance(v, (tuple, list)) else (type(v), v)

    @functools.wraps(make)
    def asked(self, *args, **more):
        what = (make.__name__, tuple(map(key, args)), tuple((k, key(v)) for k, v in sorted(more.items())))
        if what not in self.made:
            self.made[what] = make(self, *args, **more)
        return self.made[what]
    return asked


class B(GL.Nodes):
    """More of the small helpers: every call gives a node's output (what is only worked out from its inputs is made once)."""

    def __init__(self, tree):
        super().__init__(tree)
        self.made: dict = {}             # (lives as long as the tree is being written)

    math, vec = _once(GL.Nodes.math), _once(GL.Nodes.vec)

    def node(self, kind, out=0, _at=None, **values):
        """A node with inputs by name (spaces as ``_``); capital keys are its settings (``DOMAIN="EDGE"``)."""
        n = self.new(kind, _at if _at is not None else 0.0)
        for k, v in values.items():
            if k.isupper():
                setattr(n, k.lower(), v)
        for k, v in values.items():
            if not k.isupper() and v is not None:
                name = k.replace("_", " ")
                sock = next((i for i in n.inputs if i.name == name and i.enabled), None) or n.inputs[name]
                self.put(sock, v)
        return n if out is None else next((o for o in n.outputs if o.name == out), None) if isinstance(out, str) else n.outputs[out]

    @_once
    def xyz(self, x=0.0, y=0.0, z=0.0):
        n = self.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    @_once
    def parts(self, v) -> tuple:
        n = self.new("ShaderNodeSeparateXYZ")
        self.links.new(v, n.inputs[0])
        return tuple(n.outputs[:3])

    @_once
    def named(self, name, kind="FLOAT"):
        n = self.new("GeometryNodeInputNamedAttribute", 600)
        n.data_type = kind
        n.inputs["Name"].default_value = name
        return n.outputs["Attribute"]

    def store(self, geo, name, value, kind="FLOAT", domain="POINT", where=None):
        n = self.new("GeometryNodeStoreNamedAttribute")
        n.data_type, n.domain = kind, domain
        n.inputs["Name"].default_value = name
        self.links.new(geo, n.inputs["Geometry"])
        if where is not None:
            self.put(n.inputs["Selection"], where)
        self.put(n.inputs["Value"], value)
        return n.outputs[0]

    @_once
    def sample(self, geo, value, index, kind="FLOAT", domain="POINT"):
        n = self.new("GeometryNodeSampleIndex", -300)
        n.data_type, n.domain, n.clamp = kind, domain, True
        self.links.new(geo, n.inputs["Geometry"])
        self.put(n.inputs["Value"], value)
        self.put(n.inputs["Index"], index)
        return n.outputs[0]

    def pick(self, switch, no, yes, kind="FLOAT"):
        n = self.new("GeometryNodeSwitch")
        n.input_type = kind
        self.put(n.inputs["Switch"], switch)
        for name, v in (("False", no), ("True", yes)):
            if v is not None:
                self.put(n.inputs[name], v)
        return n.outputs[0]

    @_once
    def on(self, value, domain, kind="FLOAT"):
        n = self.new("GeometryNodeFieldOnDomain")
        n.data_type, n.domain = kind, domain
        self.put(n.inputs[0], value)
        return n.outputs[0]

    def more(self, a, b_):
        return self.math("GREATER_THAN", a, b_)

    def less(self, a, b_):
        return self.math("LESS_THAN", a, b_)

    def place(self, geo, position, where=None):
        n = self.new("GeometryNodeSetPosition")
        self.links.new(geo, n.inputs["Geometry"])
        if where is not None:
            self.put(n.inputs["Selection"], where)
        self.put(n.inputs["Position"], position)
        return n.outputs[0]

    def join(self, *geos):
        n = self.new("GeometryNodeJoinGeometry")
        for g in reversed(geos):
            self.links.new(g, n.inputs[0])
        return n.outputs[0]

    def info(self, ob):
        n = self.new("GeometryNodeObjectInfo", 500)
        self.put(n.inputs["Object"], ob)
        return n

    @_once
    def moved(self, v, matrix):
        n = self.new("FunctionNodeTransformPoint")
        self.put(n.inputs[0], v)
        self.links.new(matrix, n.inputs[1])
        return n.outputs[0]


class Read:
    """The line object's numbers inside a tree."""

    def __init__(self, b: B, geo, evaluated: bool = True):
        self.b, self.geo = b, geo
        self.made: dict = {}
        self._n: dict = {}

    def num(self, name):
        if name not in self._n:
            self._n[name] = self.b.sample(self.geo, self.b.named("gc_num"), NUMS.index(name))
        return self._n[name]

    def vec(self, name):
        if name not in self._n:
            self._n[name] = self.b.sample(self.geo, self.b.named("gc_ends", "FLOAT_VECTOR"), ENDS.index(name), "FLOAT_VECTOR")
        return self._n[name]

    def side(self, s):
        """Which way the viewer is at metres ``s``, evened out (``core.ground_cut.fan``)."""
        return self.b.vec("NORMALIZE", self.b.xyz(self.row("gc_side_x", s), self.row("gc_side_y", s), 0.0))

    @_once
    def _near(self, pos):
        """(piece, start, direction, towards the viewer, metres at its start) of the nearest piece of the line."""
        b = self.b
        x, y, _z = b.parts(pos)
        n = b.new("GeometryNodeSampleNearest", -300)
        n.domain = "EDGE"
        b.links.new(self.geo, n.inputs[0])
        b.put(n.inputs["Sample Position"], b.xyz(x, y, 0.0))
        k = n.outputs[0]

        def edge(name, kind="FLOAT_VECTOR"):
            return b.sample(self.geo, b.named(name, kind), k, kind, "EDGE")
        return edge("gc_a"), edge("gc_d"), edge("gc_l"), edge("gc_s", "FLOAT")

    def su(self, pos):
        """(s, u, and what ``at`` needs) of places in the world."""
        b = self.b
        a, d, side, s = near = self._near(pos)
        x, y, _z = b.parts(pos)
        q = b.vec("SUBTRACT", b.xyz(x, y, 0.0), a)
        return b.math("ADD", s, b.vec("DOT_PRODUCT", q, d)), b.vec("DOT_PRODUCT", q, side), near

    def at(self, near, s, u, z=0.0):
        b = self.b
        a, d, side, s_a = near
        p = b.vec("ADD", a, b.vec("ADD", b.vec("SCALE", d, scale=b.math("SUBTRACT", s, s_a)), b.vec("SCALE", side, scale=u)))
        x, y, _z = b.parts(p)
        return b.xyz(x, y, z)

    def along(self, s):
        """What ``at`` needs at metres ``s`` (no place is known yet): the piece that holds them."""
        b = self.b
        n = b.new("GeometryNodeSampleNearest", -300)         # (the same line drawn stretched out: x = metres)
        n.domain = "POINT"
        b.links.new(self.geo, n.inputs[0])
        k = self._station(s)
        p = b.sample(self.geo, b.named("gc_mid", "FLOAT_VECTOR"), k[0], "FLOAT_VECTOR")
        return self._near(p)

    def _station(self, s):
        b = self.b
        f = b.math("DIVIDE", s, self.num("step"))
        f = b.math("MAXIMUM", 0.0, b.math("MINIMUM", f, b.math("SUBTRACT", self.num("stations"), 1.0001)))
        i = b.math("FLOOR", f)
        return b.math("ADD", self.num("first"), i), b.math("SUBTRACT", f, i)

    def row(self, name, s):
        """A row's number at metres ``s``, between two stations."""
        b = self.b
        i, f = self._station(s)
        v = b.named(name)
        a, c = b.sample(self.geo, v, i), b.sample(self.geo, v, b.math("ADD", i, 1.0))
        return b.math("ADD", a, b.math("MULTIPLY", f, b.math("SUBTRACT", c, a)))

    def ground(self, s, u):
        """The height of the undug ground (it is what the layers lie under)."""
        b = self.b
        i, f = self._station(s)
        i = b.math("SUBTRACT", i, self.num("first"))
        most = b.math("SUBTRACT", self.num("columns"), 1.0001)
        g = b.math("DIVIDE", b.math("SUBTRACT", u, self.num("u0")), self.num("du"))
        g = b.math("MAXIMUM", 0.0, b.math("MINIMUM", g, most))
        j = b.math("FLOOR", g)
        g = b.math("SUBTRACT", g, j)
        first = b.math("ADD", self.num("first"), b.math("ADD", b.math("MULTIPLY", i, self.num("columns")), j))
        v = b.named("gc_ref")

        def at(k):
            return b.sample(self.geo, v, b.math("ADD", first, k))

        def mix(p, q, t):
            return b.math("ADD", p, b.math("MULTIPLY", t, b.math("SUBTRACT", q, p)))
        c = self.num("columns")
        return mix(mix(at(0.0), at(1.0), g), mix(at(c), at(b.math("ADD", c, 1.0)), g), f)


def _group(name: str, sockets, build):
    want = f"{name} {VERSION}"
    g = next((g for g in bpy.data.node_groups if g.get(TAG) == want and g.library is None), None)
    if g is None:
        g = live_made.made("node_groups", bpy.data.node_groups.new(name, "GeometryNodeTree"))
        g[TAG] = want
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for label, kind in sockets:
            g.interface.new_socket(label, in_out="INPUT", socket_type="NodeSocket" + kind)
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        b = B(g)
        b.gi = b.new("NodeGroupInput", -900)
        b.links.new(build(b, b.gi.outputs), b.new("NodeGroupOutput").inputs[0])
    return g


# ---------------------------------------------------------------------------------------------------- where it is now

def _now(b: B, gi):
    """The window and the slot at this moment."""
    geo = gi["Geometry"]
    r = Read(b, geo)
    follow, tool, window = b.info(gi["Follow"]), b.info(gi["Tool"]), b.info(gi["Window"])
    share, reached, _ = b.parts(window.outputs["Location"])
    share = b.math("ADD", share, 0.0, clamp=True)
    s_f, _u, _n = r.su(b.moved(gi["Follow Point"], follow.outputs["Transform"]))
    # a boom that slides out: how much longer it is now, along its own way
    inv = b.new("FunctionNodeInvertMatrix")
    b.links.new(tool.outputs["Transform"], inv.inputs[0])
    end = b.moved(b.info(gi["Slide"]).outputs["Location"], inv.outputs[0])
    out = b.math("SUBTRACT", b.vec("DOT_PRODUCT", end, gi["Slide Way"]), gi["Slide Rest"])
    out = b.vec("SCALE", gi["Slide Way"], scale=b.math("MAXIMUM", 0.0, b.math("MINIMUM", out, gi["Slide Far"])))
    foot = b.moved(b.vec("ADD", gi["Tool Point"], b.vec("SCALE", out, scale=gi["Tool Share"])), tool.outputs["Transform"])
    s_t, u_t, _n = r.su(foot)
    mid = b.pick(gi["Travels"], gi["Middle"], b.math("ADD", s_f, gi["Ahead"]))
    half = b.math("MULTIPLY", b.math("MULTIPLY", gi["Length"], 0.5), share)
    wide = b.math("MULTIPLY", share, 3.0, clamp=True)
    s0, s1 = b.math("SUBTRACT", mid, half), b.math("ADD", mid, half)
    front = b.math("ADD", gi["Back"], b.math("MULTIPLY", b.math("SUBTRACT", gi["Front"], gi["Back"]), wide))
    # how far it is dug: as far as the film says, by hand to the part's lowest point; further on what the part itself takes up
    far = b.pick(gi["Film"], s_t, reached)
    shape = b.new("GeometryNodeTransform")
    shape.inputs["Mode"].default_value = "Matrix"
    long_ = b.vec("ADD", b.new("GeometryNodeInputPosition").outputs[0], b.vec("SCALE", out, scale=b.named("gc_share")))
    b.links.new(b.place(b.info(gi["Shape"]).outputs["Geometry"], long_), shape.inputs["Geometry"])
    b.links.new(tool.outputs["Transform"], shape.inputs["Transform"])
    s = b.named("gc_at")
    x, y, _z = b.parts(r.at(r.along(s), s, u_t))
    ray = b.new("GeometryNodeRaycast")
    b.links.new(shape.outputs[0], ray.inputs["Target Geometry"])
    b.put(ray.inputs["Source Position"], b.xyz(x, y, -5e3))
    b.put(ray.inputs["Ray Direction"], (0.0, 0.0, 1.0))
    b.put(ray.inputs["Ray Length"], 1e4)
    _x, _y, z = b.parts(ray.outputs["Hit Position"])
    top, low, ben = b.named("gc_top"), b.named("gc_low"), b.named("gc_bench")
    _x, _y, z_t = b.parts(foot)
    own = b.math("MINIMUM", top, b.math("ADD", top, b.math("SUBTRACT", z_t, r.row("gc_top", s_t))))
    low, ben = b.pick(gi["By Hand"], low, own), b.pick(gi["By Hand"], ben, own)
    now = b.pick(ray.outputs["Is Hit"], top, b.math("MINIMUM", top, z))
    now = b.pick(b.more(s, b.math("ADD", far, 1e-4)), low, now)
    now = b.pick(gi["Has Tool"], low, now)
    k = b.new("GeometryNodeInputIndex").outputs[0]
    num = b.named("gc_num")
    for name, value in (("s0", s0), ("s1", s1), ("front", front), ("tool", s_t), ("reach", far)):
        num = b.pick(b.math("COMPARE", k, float(NUMS.index(name)), 0.1), num, value)
    c = b.new("GeometryNodeCaptureAttribute")
    for label in ("a", "b", "c"):
        c.capture_items.new("FLOAT", label)
    b.links.new(geo, c.inputs["Geometry"])
    for label, value in (("a", now), ("b", ben), ("c", num)):
        b.put(c.inputs[label], value)
    out = b.store(c.outputs["Geometry"], "gc_dug", c.outputs["a"])
    out = b.store(out, "gc_bench", c.outputs["b"])
    # the opening's ends run straight on to the viewer. In a bend seen from its inside the ways there meet, a few metres out in a
    # tight one: there they run side by side instead, the way the middle looks
    look = r.side(mid)
    x, y, _z = b.parts(look)
    turned = b.xyz(y, b.math("MULTIPLY", x, -1.0), 0.0)
    ahead = b.vec("SUBTRACT", r.at(r.along(b.math("ADD", mid, 0.25)), b.math("ADD", mid, 0.25), 0.0),
                  r.at(r.along(b.math("SUBTRACT", mid, 0.25)), b.math("SUBTRACT", mid, 0.25), 0.0))
    turned = b.vec("SCALE", turned, scale=b.math("SIGN", b.vec("DOT_PRODUCT", turned, ahead)))      # (= along the line)
    ends = {}
    for k, at in enumerate((s0, s1)):
        way = r.side(at)
        off = b.math("MINIMUM" if k == 0 else "MAXIMUM", b.vec("DOT_PRODUCT", way, turned), 0.0)
        on = b.math("MAXIMUM", b.vec("DOT_PRODUCT", way, look), 0.05)
        way = b.vec("NORMALIZE", b.vec("ADD", b.vec("SCALE", look, scale=on), b.vec("SCALE", turned, scale=off)))
        ends[f"way{k}"], ends[f"at{k}"] = way, r.at(r.along(at), at, gi["Back"])
        inside = b.vec("SUBTRACT", b.vec("SCALE", turned, scale=b.vec("DOT_PRODUCT", way, look)),
                       b.vec("SCALE", look, scale=b.vec("DOT_PRODUCT", way, turned)))
        ends[f"in{k}"] = b.vec("SCALE", inside, scale=1.0 if k == 0 else -1.0)
    value = b.xyz(0.0, 0.0, 0.0)
    for name in ENDS:
        value = b.pick(b.math("COMPARE", b.new("GeometryNodeInputIndex").outputs[0], float(ENDS.index(name)), 0.1), value,
                       ends[name], "VECTOR")
    out = b.store(out, "gc_ends", value, "FLOAT_VECTOR")
    return b.store(out, "gc_num", c.outputs["c"])


def now_group():
    return _group("FR ground cut now", (
        ("Follow", "Object"), ("Follow Point", "Vector"), ("Tool", "Object"), ("Tool Point", "Vector"), ("Has Tool", "Bool"),
        ("Tool Share", "Float"), ("Slide", "Object"), ("Slide Way", "Vector"), ("Slide Rest", "Float"), ("Slide Far", "Float"),
        ("Shape", "Object"), ("Film", "Bool"), ("By Hand", "Bool"), ("Window", "Object"), ("Travels", "Bool"), ("Middle", "Float"),
        ("Ahead", "Float"), ("Length", "Float"), ("Back", "Float"), ("Front", "Float")), _now)


# ---------------------------------------------------------------------------------------------------- what is cut

def _inside(b: B, r: Read, s, u, lip, at=None):
    """How far inside the cut a place is, from each of its four sides. ``at``: the place itself; with all the ground in front taken
    away its two ends run straight on to the viewer (``ENDS``) – by metres along the line they jump inside a bend."""
    ends = []
    for k in (0, 1):
        by_line = b.math("SUBTRACT", s, r.num("s0")) if k == 0 else b.math("SUBTRACT", r.num("s1"), s)
        if at is not None:
            straight = b.vec("DOT_PRODUCT", b.vec("SUBTRACT", at, r.vec(f"at{k}")), r.vec(f"in{k}"))
            by_line = b.pick(b.more(r.num("away"), 0.5), by_line, straight)
        ends.append(b.math("SUBTRACT", by_line, lip) if lip else by_line)
    return (b.math("SUBTRACT", u, b.math("ADD", r.num("back"), lip)), b.math("SUBTRACT", b.math("SUBTRACT", r.num("front"), lip), u),
            *ends)


def _least(b: B, sides):
    return b.math("MINIMUM", b.math("MINIMUM", sides[0], sides[1]), b.math("MINIMUM", sides[2], sides[3]))


def _out(b: B, r: Read, t, s, u):
    """From the face ``u`` metres towards the viewer, with all the ground in front taken away: at the opening's ends (``t`` = 0, 1)
    along them, between them a mixture. ``u`` counts straight off the line."""
    way = b.vec("ADD", b.vec("SCALE", r.vec("way0"), scale=b.math("SUBTRACT", 1.0, t)), b.vec("SCALE", r.vec("way1"), scale=t))
    return b.vec("SCALE", way, scale=b.math("DIVIDE", u, b.math("MAXIMUM", b.vec("DOT_PRODUCT", way, r.side(s)), 0.2)))


def _solid(b: B, r: Read, geo_line, gi):
    """The cut as a solid, for floors of a few big faces: a strip along the line, from deep down to just over the ground (a
    hall's walls stay whole above it)."""
    grid = b.new("GeometryNodeMeshGrid")
    grid.inputs["Size X"].default_value = grid.inputs["Size Y"].default_value = 1.0
    grid.inputs["Vertices X"].default_value, grid.inputs["Vertices Y"].default_value = 81, 2
    x, y, _z = b.parts(b.new("GeometryNodeInputPosition").outputs[0])
    s = b.math("ADD", r.num("s0"), b.math("MULTIPLY", b.math("ADD", x, 0.5), b.math("SUBTRACT", r.num("s1"), r.num("s0"))))
    # (its far edge along evened-out directions, and no farther than they stay apart inside a bend: ``core.ground_cut.fan``)
    wide = b.math("SUBTRACT", b.math("MINIMUM", r.num("front"), r.row("gc_most", s)), r.num("back"))
    wide = b.pick(b.more(y, 0.0), 0.0, b.math("MAXIMUM", wide, 0.01))
    u = b.math("ADD", r.num("back"), wide)
    way = b.xyz(r.row("gc_side_x", s), r.row("gc_side_y", s), 0.0)
    start = r.at(r.along(s), s, r.num("back"), -100.0)
    on = b.pick(b.more(y, 0.0), 0.0, b.math("SUBTRACT", r.num("front"), r.num("back")))
    straight = _out(b, r, b.math("ADD", x, 0.5), s, on)
    way = b.pick(b.more(r.num("away"), 0.5), b.vec("SCALE", way, scale=wide), straight, "VECTOR")
    flat = b.place(grid.outputs[0], b.vec("ADD", start, way))
    ext = b.new("GeometryNodeExtrudeMesh")
    b.links.new(flat, ext.inputs["Mesh"])
    over = b.math("ADD", r.ground(s, u), b.math("ADD", OVER, b.math("MULTIPLY", b.math("ABSOLUTE", u), 0.05)))
    b.put(ext.inputs["Offset"], b.xyz(0.0, 0.0, b.math("ADD", over, 100.0)))    # (a typed one is not used: unlinked it
    #                                                                              is the normal)
    ext.inputs["Individual"].default_value = False
    flip = b.new("GeometryNodeFlipFaces")
    b.links.new(flat, flip.inputs[0])
    whole = b.new("GeometryNodeMergeByDistance")
    b.links.new(b.join(ext.outputs[0], flip.outputs[0]), whole.inputs[0])
    return whole.outputs[0]


def _split(b: B, r: Read, geo, world, back):
    """Faces split along the four sides of the opening, one after the other: a face that a side runs through is divided, and
    the new points in the middle of a crossed edge and in the middle of the face go onto the side itself, so every piece lies
    on one side of it. The new point: of its two (or all) corners, each
    weighs 1 / its distance from the side, shared by the number of corners on its own hand – that sum lies on the side, and
    all of it comes from means, which is what dividing a mesh gives."""
    for k in range(4):
        s, u, _n = r.su(world())
        d = _inside(b, r, s, u, 0.0, world())[k]
        place = b.new("GeometryNodeInputPosition").outputs[0]
        c = b.new("GeometryNodeCaptureAttribute")
        for label, kind in (("on", "FLOAT"), ("qa", "FLOAT"), ("qb", "FLOAT"), ("pa", "VECTOR"), ("pb", "VECTOR")):
            c.capture_items.new(kind, label)
        b.links.new(geo, c.inputs["Geometry"])
        on = b.more(d, 0.0)
        weight = b.math("DIVIDE", 1.0, b.math("MAXIMUM", b.math("ABSOLUTE", d), 1e-6))
        qa, qb = b.math("MULTIPLY", weight, on), b.math("MULTIPLY", weight, b.math("SUBTRACT", 1.0, on))
        for label, value in (("on", on), ("qa", qa), ("qb", qb), ("pa", b.vec("SCALE", place, scale=qa)),
                             ("pb", b.vec("SCALE", place, scale=qb))):
            b.put(c.inputs[label], value)
        o = c.outputs

        def crossed(share):
            return b.math("MULTIPLY", b.more(share, 1e-3), b.less(share, 0.999))
        part = b.new("GeometryNodeSeparateGeometry")
        part.domain = "FACE"
        b.links.new(o["Geometry"], part.inputs["Geometry"])
        b.put(part.inputs["Selection"], crossed(b.on(o["on"], "FACE")))
        four = b.new("GeometryNodeSubdivideMesh")
        four.inputs["Level"].default_value = 1
        three = b.new("GeometryNodeTriangulate")                       # (a hollow face can be crossed four times)
        b.links.new(part.outputs["Selection"], three.inputs["Mesh"])
        b.links.new(three.outputs[0], four.inputs["Mesh"])
        off = b.math("SUBTRACT", 1.0, o["on"])                         # (x on x off: no division by nothing)
        top = b.vec("ADD", b.vec("SCALE", o["pa"], scale=off), b.vec("SCALE", o["pb"], scale=o["on"]))
        low = b.math("ADD", b.math("MULTIPLY", o["qa"], off), b.math("MULTIPLY", o["qb"], o["on"]))
        moved = b.place(four.outputs[0], b.vec("SCALE", top, scale=b.math("DIVIDE", 1.0, low)), crossed(o["on"]))
        # (in a bend the sides are bent too: a point between two corners 0.4 m apart lay 2 cm beside it, and got no wall)
        s, u, near = r.su(world())
        d = _inside(b, r, s, u, 0.0, world())[k]
        way = near[2] if k < 2 else near[1]
        if k > 1:
            way = b.pick(b.more(r.num("away"), 0.5), b.vec("SCALE", way, scale=1.0 if k == 2 else -1.0), r.vec(f"in{k - 2}"), "VECTOR")
        d = b.math("MULTIPLY", d, -1.0 if k != 1 else 1.0)
        moved = b.place(moved, b.moved(b.vec("ADD", world(), b.vec("SCALE", way, scale=d)), back), crossed(o["on"]))
        size = b.new("GeometryNodeAttributeDomainSize")
        b.links.new(part.outputs["Selection"], size.inputs[0])
        geo = b.pick(b.more(size.outputs["Face Count"], 0.0), o["Geometry"], b.join(moved, part.outputs["Inverted"]), "GEOMETRY")
    return geo


def _refined(b: B, r: Read, geo, world):
    """A level sheet of a few big faces (a seabed is one, kilometres wide) with small ones along the opening's edge, so that it is
    split there as fine ground is: a face the edge may run through is divided, again and again, until it is small. (A solid taken
    off such a sheet left the whole sheet, or a corner of it, in every other picture of a film.) Where a small face
    meets a big one no point is shared; the sheet is level there: nothing shows."""
    into, out = b.new("GeometryNodeRepeatInput"), b.new("GeometryNodeRepeatOutput")
    into.pair_with_output(out)
    into.inputs["Iterations"].default_value = HALVES
    b.links.new(geo, into.inputs["Geometry"])
    here = into.outputs["Geometry"]
    mid = b.on(world(), "FACE", "FLOAT_VECTOR")
    size = b.math("MULTIPLY", b.on(b.vec("LENGTH", b.vec("SUBTRACT", world(), mid)), "CORNER"), 1.3)   # (to its own corners)
    s, u, _n = r.su(mid)
    side = b.math("ABSOLUTE", _least(b, _inside(b, r, s, u, 0.0, mid)))
    small = b.math("MAXIMUM", 0.35, b.math("MULTIPLY", b.math("ABSOLUTE", u), 0.04))
    part = b.new("GeometryNodeSeparateGeometry")
    part.domain = "FACE"
    b.links.new(here, part.inputs["Geometry"])
    b.put(part.inputs["Selection"], b.math("MULTIPLY", b.less(side, b.math("MULTIPLY", size, 1.15)), b.more(size, small)))
    four = b.new("GeometryNodeSubdivideMesh")
    four.inputs["Level"].default_value = 1
    b.links.new(part.outputs["Selection"], four.inputs["Mesh"])
    b.links.new(b.join(four.outputs[0], part.outputs["Inverted"]), out.inputs["Geometry"])
    return out.outputs["Geometry"]


def _open(b: B, gi):
    geo = gi["Geometry"]
    line = b.info(gi["Line"]).outputs["Geometry"]
    r = Read(b, line)
    own = b.info(b.new("GeometryNodeSelfObject").outputs[0])
    me = own.outputs["Transform"]
    inv = b.new("FunctionNodeInvertMatrix")
    b.links.new(me, inv.inputs[0])
    back = inv.outputs[0]
    # (a studio floor is one metre, drawn hundreds of times as big: what is "tiny" is told in the world's metres)
    kx, ky, _z = b.parts(own.outputs["Scale"])
    big_ = b.math("SQRT", b.math("ABSOLUTE", b.math("MULTIPLY", kx, ky)))
    area = b.math("MULTIPLY", b.new("GeometryNodeInputMeshFaceArea").outputs[0], b.math("MULTIPLY", big_, big_))

    position = b.new("GeometryNodeInputPosition").outputs[0]

    def world():
        return b.moved(position, me)
    # is it anywhere near? (one sum for the whole object)
    box = b.new("GeometryNodeBoundBox")
    b.links.new(geo, box.inputs[0])
    lo, hi = b.moved(box.outputs["Min"], me), b.moved(box.outputs["Max"], me)
    ms, mu, there = r.su(b.vec("SCALE", b.vec("ADD", lo, hi), scale=0.5))
    size = b.vec("SCALE", b.vec("ABSOLUTE", b.vec("SUBTRACT", hi, lo)), scale=0.5)
    half = b.math("MULTIPLY", b.vec("LENGTH", size), 0.05)             # (and a little for a bend)
    along, beside = (b.math("ADD", half, b.vec("DOT_PRODUCT", b.vec("ABSOLUTE", b.vec("MULTIPLY", there[k], (1.0, 1.0, 0.0))), size))
                     for k in (1, 2))
    q = _inside(b, r, ms, mu, 0.0, b.vec("SCALE", b.vec("ADD", lo, hi), scale=0.5))
    near = b.more(b.math("ADD", b.math("MINIMUM", q[0], q[1]), beside), 0.0)
    for k in (0, 1):
        by = b.math("ADD", half, b.vec("DOT_PRODUCT", b.vec("ABSOLUTE", r.vec(f"in{k}")), b.vec("MULTIPLY", size, (1.0, 1.0, 0.0))))
        near = b.math("MULTIPLY", near, b.more(b.math("ADD", q[2 + k], b.pick(b.more(r.num("away"), 0.5), along, by)), 0.0))
    near = b.math("MULTIPLY", near, b.more(b.math("SUBTRACT", r.num("s1"), r.num("s0")), 1e-4))

    # floors of big faces: cut by the solid; what is left has its edge where it belongs
    cutter = b.new("GeometryNodeTransform")
    cutter.inputs["Mode"].default_value = "Matrix"
    b.links.new(_solid(b, r, line, gi), cutter.inputs["Geometry"])
    b.links.new(back, cutter.inputs["Transform"])
    marked = b.store(cutter.outputs[0], "gc_box", True, "BOOLEAN", "FACE")
    boolean = b.new("GeometryNodeMeshBoolean")
    boolean.operation, boolean.solver = "DIFFERENCE", "FLOAT"
    b.links.new(geo, boolean.inputs[0])
    b.links.new(marked, boolean.inputs[1])
    big = b.new("GeometryNodeDeleteGeometry")
    big.domain = "FACE"
    b.links.new(boolean.outputs[0], big.inputs["Geometry"])
    b.links.new(b.named("gc_box", "BOOLEAN"), big.inputs["Selection"])
    s, u, _n = r.su(world())
    # (the solid's ends stand along evened-out directions: a hair beside the pieces' own ones, the farther out the more)
    at_edge = b.less(b.math("ABSOLUTE", _least(b, _inside(b, r, s, u, 0.0, world()))), b.math("MULTIPLY_ADD", b.math("ABSOLUTE", u), 0.012, 0.02))
    coarse = b.store(big.outputs[0], "gc_gone", at_edge)
    coarse = b.store(coarse, "gc_su", b.xyz(s, u, 0.0), "FLOAT_VECTOR")

    whole = geo
    geo = b.pick(gi["Level"], geo, _refined(b, r, geo, world), "GEOMETRY")
    # fine ground and water: the faces inside go, those the edge runs through are split on it. (Points pulled onto the
    # edge left a corner open where two pieces of ground with other cells meet, and a shard of the sea before the face.)
    s, u, _n = r.su(world())
    least = b.new("GeometryNodeCaptureAttribute")
    for label in ("in", "wide", "gone"):
        least.capture_items.new("FLOAT", label)
    b.links.new(geo, least.inputs["Geometry"])
    ends = b.new("GeometryNodeInputMeshEdgeVertices")
    b.put(least.inputs["in"], _least(b, _inside(b, r, s, u, 0.0, world())))
    b.put(least.inputs["gone"], b.more(_least(b, _inside(b, r, s, u, 0.0, world())), 1e-6))
    b.put(least.inputs["wide"], b.math("MULTIPLY", big_, b.on(b.vec("LENGTH", b.vec("SUBTRACT", ends.outputs["Position 1"], ends.outputs["Position 2"])), "EDGE")))
    deep, wide = b.on(least.outputs["in"], "FACE"), b.on(least.outputs["wide"], "FACE")
    much = b.on(least.outputs["gone"], "FACE")                         # (a share of its corners: only a kept field gives that)
    skirt = b.less(b.math("ABSOLUTE", b.parts(b.on(b.new("GeometryNodeInputNormal").outputs["True Normal"], "FACE", "FLOAT_VECTOR"))[2]), 1e-4)
    left = b.new("GeometryNodeDeleteGeometry")
    left.domain = "FACE"
    b.links.new(least.outputs["Geometry"], left.inputs["Geometry"])
    b.put(left.inputs["Selection"], b.math("MAXIMUM", b.more(much, 0.999), b.math("MULTIPLY", skirt, b.more(much, 0.001))))
    crossed = b.new("GeometryNodeSeparateGeometry")
    crossed.domain = "FACE"
    seam = b.new("GeometryNodeCaptureAttribute")
    seam.capture_items.new("FLOAT", "share")
    chosen = b.math("MULTIPLY", b.math("SUBTRACT", 1.0, skirt), b.more(deep, b.math("MULTIPLY", wide, -1.0)))
    b.links.new(left.outputs[0], seam.inputs["Geometry"])
    b.put(seam.inputs["share"], b.on(b.on(chosen, "FACE"), "POINT"))
    b.links.new(seam.outputs["Geometry"], crossed.inputs["Geometry"])
    b.put(crossed.inputs["Selection"], chosen)
    size = b.new("GeometryNodeAttributeDomainSize")
    b.links.new(crossed.outputs["Selection"], size.inputs[0])
    some = b.more(size.outputs["Face Count"], 0.0)                     # (most tiles have none: they are left at once)
    cut = _split(b, r, crossed.outputs["Selection"], world, back)
    bare = b.new("GeometryNodeDeleteGeometry")
    bare.domain = "FACE"
    b.links.new(cut, bare.inputs["Geometry"])
    s, u, _n = r.su(world())
    side = _least(b, _inside(b, r, s, u, 0.0, world()))
    # (its middle; and a sliver that lies on the edge itself – each of its three sides would draw a wall of its own)
    sliver = b.math("MAXIMUM", b.less(b.on(b.math("ABSOLUTE", side), "FACE"), 2e-5), b.less(area, 1e-6))
    b.put(bare.inputs["Selection"], b.math("MAXIMUM", b.more(b.on(side, "FACE"), 0.0), sliver))
    # (water stands a hair before the ground's face; where it is under the ground – up the beach – a hair behind it)
    s, u, hold = r.su(world())
    _x, _y, high = b.parts(world())
    lip = b.math("MULTIPLY", gi["Lip"], b.pick(b.less(high, b.math("SUBTRACT", r.ground(s, u), 0.01)), 1.0, -2.0))
    on = [b.math("MULTIPLY", lip, b.less(b.math("ABSOLUTE", d), 6e-3)) for d in _inside(b, r, s, u, 0.0, world())]
    ns, nu = b.math("ADD", s, b.math("SUBTRACT", on[2], on[3])), b.math("ADD", u, b.math("SUBTRACT", on[0], on[1]))
    hair = b.new("GeometryNodeCaptureAttribute")
    hair.capture_items.new("FLOAT", "edge")
    b.links.new(bare.outputs[0], hair.inputs["Geometry"])
    b.put(hair.inputs["edge"], b.less(b.math("ABSOLUTE", _least(b, _inside(b, r, s, u, 0.0, world()))), 6e-3))          # (a bend's edge: 3 mm)
    at_edge = hair.outputs["edge"]
    gx, gy, _z = b.parts(b.moved(r.at(hold, ns, nu), back))
    _x, _y, own = b.parts(b.new("GeometryNodeInputPosition").outputs[0])
    fine = b.pick(gi["Water"], hair.outputs["Geometry"], b.place(hair.outputs["Geometry"], b.xyz(gx, gy, own), at_edge), "GEOMETRY")
    s, u, _n = r.su(world())
    fine = b.store(fine, "gc_gone", at_edge)
    fine = b.store(fine, "gc_su", b.xyz(s, u, 0.0), "FLOAT_VECTOR")
    sewn = b.new("GeometryNodeMergeByDistance")                        # (one surface again: no line in its shading)
    b.links.new(b.join(crossed.outputs["Inverted"], fine), sewn.inputs[0])
    b.put(sewn.inputs["Distance"], b.math("DIVIDE", 1e-5, big_))
    b.put(sewn.inputs["Selection"], b.math("MULTIPLY", b.more(seam.outputs["share"], 1e-3), b.less(seam.outputs["share"], 0.999)))
    fine = b.pick(some, None, fine, "GEOMETRY")
    has_edge = b.pick(gi["Coarse"], fine, coarse, "GEOMETRY")      # (little: quick)
    fine = b.pick(some, left.outputs[0], sewn.outputs[0], "GEOMETRY")

    out = b.pick(gi["Coarse"], fine, coarse, "GEOMETRY")
    su = b.named("gc_su", "FLOAT_VECTOR")
    s, u, _z = b.parts(su)
    _x, _y, wz = b.parts(world())

    # the cut face: the edge drawn down
    count = b.new("GeometryNodeInputMeshEdgeNeighbors").outputs[0]
    rim = b.new("GeometryNodeSeparateGeometry")
    rim.domain = "EDGE"
    b.links.new(has_edge, rim.inputs["Geometry"])
    b.put(rim.inputs["Selection"], b.math("MULTIPLY", b.math("COMPARE", count, 1.0, 0.1), b.more(b.on(b.named("gc_gone"), "EDGE"), 0.999)))
    ext = b.new("GeometryNodeExtrudeMesh")
    ext.mode = "EDGES"
    b.links.new(b.store(rim.outputs["Selection"], "gc_top", wz), ext.inputs["Mesh"])
    b.put(ext.inputs["Offset"], b.xyz(0.0, 0.0, -0.001))
    floor = r.row("gc_bot", s)
    ground = b.math("SUBTRACT", r.ground(s, u), 0.03)
    floor = b.pick(gi["Water"], floor, b.math("MINIMUM", wz, ground))
    x, y, _z = b.parts(world())
    down = b.moved(b.xyz(x, y, floor), back)
    wall = b.place(ext.outputs[0], down, ext.outputs["Top"])
    # (a seabed lies under the whole beach: its own side walls would stand in the very same place as the beach's, and the two
    # shade each other in black stripes. They stand a hair farther out: behind the beach's, or alone where there is none)
    here = world()
    s_w, u_w, side_w = r.su(here)
    q = _inside(b, r, s_w, u_w, 0.0, here)
    off = [b.math("MULTIPLY", b.less(b.math("ABSOLUTE", d), 0.02), -BEHIND) for d in q]
    ends = [b.pick(b.more(r.num("away"), 0.5), b.vec("SCALE", side_w[1], scale=1.0 if k == 0 else -1.0), r.vec(f"in{k}"), "VECTOR") for k in (0, 1)]
    push = b.vec("ADD", b.vec("SCALE", side_w[2], scale=b.math("SUBTRACT", off[0], off[1])),
                 b.vec("ADD", b.vec("SCALE", ends[0], scale=off[2]), b.vec("SCALE", ends[1], scale=off[3])))
    wall = b.pick(gi["Level"], wall, b.place(wall, b.moved(b.vec("ADD", here, push), back)), "GEOMETRY")
    gone_faces = b.new("GeometryNodeDeleteGeometry")                   # (the bare edges themselves)
    gone_faces.domain = "FACE"
    b.links.new(wall, gone_faces.inputs["Geometry"])
    b.put(gone_faces.inputs["Selection"], b.less(area, 1e-9))
    wall = gone_faces.outputs[0]
    wall = b.store(wall, "gc_ref", r.ground(s, u))
    wall = b.store(wall, "gc_dug", r.row("gc_dug", s))
    wall = b.store(wall, "gc_down", b.math("SUBTRACT", b.named("gc_top"), wz))
    way = b.new("GeometryNodeSetMeshNormal")
    way.mode, way.domain = "FREE", "FACE"                     # (a point between two faces drawn either way round would get none)
    b.links.new(wall, way.inputs["Mesh"])
    b.put(way.inputs["Custom Normal"], b.new("GeometryNodeInputNormal").outputs["True Normal"])
    mat = b.new("GeometryNodeSetMaterial")
    b.links.new(way.outputs[0], mat.inputs["Geometry"])
    b.links.new(gi["Face"], mat.inputs["Material"])
    out = b.pick(gi["Walls"], out, b.join(out, mat.outputs[0]), "GEOMETRY")
    return b.pick(near, whole, out, "GEOMETRY")


def open_group():
    return _group("FR ground cut", (("Line", "Object"), ("Face", "Material"), ("Walls", "Bool"), ("Water", "Bool"),
                                    ("Coarse", "Bool"), ("Level", "Bool"), ("Lip", "Float")), _open)


def _points(b: B, gi):
    """Plants and stones (points, instances): what stands in the cut is gone."""
    geo = gi["Geometry"]
    r = Read(b, b.info(gi["Line"]).outputs["Geometry"])
    me = b.info(b.new("GeometryNodeSelfObject").outputs[0]).outputs["Transform"]
    here = b.moved(b.new("GeometryNodeInputPosition").outputs[0], me)
    s, u, _n = r.su(here)
    inside = b.more(_least(b, _inside(b, r, s, u, 0.0, here)), -0.15)
    # what lies there apart: taken off "by point", the shape inside every instance is asked too, where it lies in ITSELF – with
    # the opening over the object's origin all crumbs were gone
    parts, join = b.new("GeometryNodeSeparateComponents"), b.new("GeometryNodeJoinGeometry")
    b.links.new(geo, parts.inputs[0])
    for kind, domain in (("Mesh", "POINT"), ("Point Cloud", "POINT"), ("Instances", "INSTANCE")):
        n = b.new("GeometryNodeDeleteGeometry")
        n.domain = domain
        b.links.new(parts.outputs[kind], n.inputs["Geometry"])
        b.put(n.inputs["Selection"], b.math("MULTIPLY", inside, b.more(b.math("SUBTRACT", r.num("s1"), r.num("s0")), 0.31)))
        b.links.new(n.outputs[0], join.inputs[0])
    return join.outputs[0]


def points_group():
    return _group("FR ground cut points", (("Line", "Object"),), _points)


# ---------------------------------------------------------------------------------------------------- bench and floor

def _body(b: B, gi):
    """``gc_t`` of the mesh = (0 … 1 along the window, which edge): 0 / 1 the bench's top, 2 its foot, 3 / 4 the floor."""
    geo = gi["Geometry"]
    r = Read(b, b.info(gi["Line"]).outputs["Geometry"])
    t, row, _z = b.parts(b.named("gc_t", "FLOAT_VECTOR"))
    s = b.math("ADD", r.num("s0"), b.math("MULTIPLY", t, b.math("SUBTRACT", r.num("s1"), r.num("s0"))))
    bot = r.row("gc_bot", s)
    ben = b.math("MAXIMUM", r.row("gc_bench", s), bot)
    edge = b.math("MINIMUM", b.math("ADD", r.num("back"), r.num("bench")), r.num("front"))
    u = b.pick(b.more(row, 0.5), r.num("back"), b.pick(b.more(row, 3.5), edge, r.num("front")))
    z = b.pick(b.more(row, 1.5), ben, bot)
    near = r.along(s)
    straight = b.vec("ADD", r.at(near, s, r.num("back"), z), _out(b, r, t, s, b.math("SUBTRACT", u, r.num("back"))))
    out = b.place(geo, b.pick(b.more(r.num("away"), 0.5), r.at(near, s, u, z), straight, "VECTOR"))
    out = b.store(out, "gc_su", b.xyz(s, u, 0.0), "FLOAT_VECTOR")
    out = b.store(out, "gc_ref", r.ground(s, u))
    out = b.store(out, "gc_dug", 1e4)
    mat = b.new("GeometryNodeSetMaterial")
    b.links.new(out, mat.inputs["Geometry"])
    b.links.new(gi["Face"], mat.inputs["Material"])
    shut = b.new("GeometryNodeDeleteGeometry")
    b.links.new(mat.outputs[0], shut.inputs["Geometry"])
    b.put(shut.inputs["Selection"], b.less(b.math("SUBTRACT", r.num("s1"), r.num("s0")), 1e-3))
    return shut.outputs[0]


def body_group():
    return _group("FR ground cut body", (("Line", "Object"), ("Face", "Material")), _body)


def body_mesh(me) -> None:
    t = np.linspace(0.0, 1.0, ROWS + 1)
    rows = [(0, 1), (1, 2), (3, 4)]                                    # bench top, bench front, floor
    pts = np.array([(a, r, 0.0) for r in range(5) for a in t], np.float32)
    n = ROWS + 1
    faces = []
    for a, c in rows:
        i = np.arange(ROWS)
        faces.append(np.stack([a * n + i, a * n + i + 1, c * n + i + 1, c * n + i], 1))
    # (the bench's top and front share an edge: each has its own points, so the edge is sharp)
    f = np.concatenate(faces)
    own = pts[f.ravel()]
    me.clear_geometry()
    me.from_pydata([(float(x), float(y) * 0.01, 0.0) for x, y, _z in own], [], np.arange(len(own)).reshape(-1, 4).tolist())
    me.attributes.new("gc_t", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", own.ravel())
    me.update()


# ---------------------------------------------------------------------------------------------------- the cut face's look

def face_material(scene, layers, slot: float, back: float, wet: float | None, borders: str = "WAVY"):
    """The layers, the disturbed soil of the slot, wet below the groundwater. ``layers`` = (kind, thickness, colour)."""
    name = f"FR ground cut – {scene.name}"
    m = next((m for m in bpy.data.materials if m.get(TAG) == scene.name and m.library is None), None)
    if m is None:
        m = live_made.made("materials", bpy.data.materials.new(name))
        m[TAG] = scene.name
    key = json.dumps([VERSION, [(k, round(t, 4), [round(v, 4) for v in c]) for k, t, c in layers], round(slot, 3), round(back, 3),
                      None if wet is None else round(wet, 3), borders])
    if m.get("fr_cut_key") == key:
        return m
    m["fr_cut_key"] = key
    kinds = [G.BY_ID.get(k, G.KINDS[1]) for k, _t, _c in layers]
    colours = [tuple(c) for _k, _t, c in layers]
    thick = [t for _k, t, _c in layers]
    w = np.array([max(min(t, 3.0), 0.05) for t in thick])
    mean = tuple(float(v) for v in (np.array(colours) * w[:, None]).sum(0) / w.sum())
    m.diffuse_color = (*(min(1.0, 1.25 * v) for v in mean), 1.0)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = B(m.node_tree)
    geo = b.new("ShaderNodeNewGeometry")
    _x, _y, z = b.parts(geo.outputs["Position"])
    su = b.attribute("gc_su").outputs["Vector"]
    s, u, _q = b.parts(su)
    depth = b.math("SUBTRACT", b.attribute("gc_ref").outputs["Fac"], z)
    here = b.xyz(s, u, depth)                                          # (metres along, beside, down: nothing swims)

    def noise(scale, detail=3.0, rough=0.55, vector=None, stretch=None):
        n = b.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        v = here if vector is None else vector
        b.links.new(b.vec("MULTIPLY", v, stretch) if stretch else v, n.inputs["Vector"])
        return n.outputs[0]

    def step(v, at, soft):
        n = b.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        b.put(n.inputs[0], v)
        b.put(n.inputs[1], b.math("SUBTRACT", at, soft))
        b.put(n.inputs[2], b.math("ADD", at, soft))
        return n.outputs[0]

    def swing(k):                                                      # -1 … 1, how the k-th border wanders
        n = noise(0.45, 3.0, 0.5, b.xyz(s, u, 7.3 * (k + 1)))
        return b.math("MULTIPLY", b.math("SUBTRACT", n, 0.5), 3.2)
    ragged = b.math("MULTIPLY", b.math("SUBTRACT", noise(9.0, 3.0), 0.5), G.BORDERS[borders][2])
    values = [("speck", [k.speck for k in kinds]), ("bands", [k.bands for k in kinds]), ("stones", [k.stones for k in kinds]),
              ("lumps", [1.0 if k.id in ("CLAY", "ROCK", "TOP") else 0.0 for k in kinds])]
    now = {name: v[0] for name, v in values}
    colour = (*colours[0], 1.0)
    for k, (at, w) in enumerate(zip(G.borders(thick), G.wander(thick, borders))):
        t = step(b.math("ADD", depth, ragged), b.math("ADD", b.math("MULTIPLY", swing(k), w), at) if w > 0.0 else at, 0.02 if w > 0.0 else 0.006)
        colour = b.mix("RGBA", t, colour, (*colours[k + 1], 1.0))
        for name, v in values:
            if v[k] != v[k + 1] or isinstance(now[name], bpy.types.NodeSocket):
                now[name] = b.mix("FLOAT", t, now[name], v[k + 1])
    fine, mid = noise(70.0, 4.0, 0.65), noise(5.0, 4.0, 0.6)
    band = noise(1.0, 4.0, 0.65, None, (0.35, 0.35, 11.0))
    cells = b.new("ShaderNodeTexVoronoi")
    cells.inputs["Scale"].default_value = 11.0
    cells.inputs["Randomness"].default_value = 1.0
    b.links.new(b.vec("ADD", here, b.vec("SCALE", b.xyz(mid, fine, mid), scale=0.03)), cells.inputs["Vector"])
    lump = b.new("ShaderNodeTexVoronoi")
    lump.feature = "DISTANCE_TO_EDGE"
    lump.inputs["Scale"].default_value = 2.6
    b.links.new(b.vec("ADD", here, b.vec("SCALE", b.xyz(mid, band, fine), scale=0.9)), lump.inputs["Vector"])

    # the slot: soil that was dug and fell back
    dugz = b.attribute("gc_dug").outputs["Fac"]
    edge = b.math("MULTIPLY", b.math("SUBTRACT", noise(3.5, 4.0, 0.6), 0.5), 0.10)
    in_slot = b.less(u, back + slot + 0.001)
    mixed = b.math("MULTIPLY", step(b.math("SUBTRACT", z, dugz), edge, 0.018), in_slot)
    heap = step(depth, -0.03, 0.02)                                    # over the old surface: what came up lies there
    mixed = b.math("MAXIMUM", mixed, b.math("SUBTRACT", 1.0, heap))
    pale = tuple(0.5 * (a + c) for a, c in zip(colours[0], mean))
    dark = tuple(0.60 * a for a in mean)
    # clods of every layer, thrown together: a large mix, broken up by a small one
    blot = b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", noise(1.6, 5.0, 0.72), 0.5), 2.6),
                  b.math("MULTIPLY", b.math("SUBTRACT", noise(7.0, 4.0, 0.7), 0.5), 2.2))
    stirred = b.mix("RGBA", b.math("ADD", blot, 0.42, clamp=True), (*dark, 1.0), (*(0.74 * v for v in pale), 1.0))
    colour = b.mix("RGBA", mixed, colour, stirred)

    def soft(v, much, no=1.0):
        return b.mix("FLOAT", mixed, v, much) if isinstance(v, bpy.types.NodeSocket) else b.mix("FLOAT", mixed, float(v), much)
    speck, bands, stones, lumps = soft(now["speck"], 0.6), soft(now["bands"], 0.0), soft(now["stones"], 0.12), soft(now["lumps"], 0.0)

    # each kind's grain: specks, fine bands, stones, lumps
    tone = b.math("ADD", 1.0, b.math("MULTIPLY", speck, b.math("MULTIPLY", b.math("SUBTRACT", fine, 0.5), 2.2)))
    tone = b.math("MULTIPLY", tone, b.math("ADD", 1.0, b.math("MULTIPLY", bands, b.math("MULTIPLY", b.math("SUBTRACT", band, 0.5), 1.9))))
    tone = b.math("MULTIPLY", tone, b.math("MULTIPLY_ADD", b.math("SUBTRACT", mid, 0.5), 0.5, 1.0))
    crack = b.math("MULTIPLY", lumps, b.math("SUBTRACT", 1.0, step(lump.outputs["Distance"], 0.025, 0.03)))
    tone = b.math("MULTIPLY", tone, b.math("MULTIPLY_ADD", crack, -0.17, 1.0))
    r1, g1, _b1 = b.split(cells.outputs["Color"])
    is_stone = b.math("MULTIPLY", b.less(r1, b.math("MULTIPLY", stones, 0.8)), b.math("SUBTRACT", 1.0, step(cells.outputs["Distance"], b.math("MULTIPLY_ADD", g1, 0.25, 0.22), 0.03)))
    colour = b.vec("SCALE", colour, scale=b.math("MAXIMUM", tone, 0.15))
    grey = b.vec("SCALE", (0.34, 0.31, 0.27), scale=b.math("MULTIPLY_ADD", g1, 1.1, 0.45))
    colour = b.mix("RGBA", is_stone, colour, grey)
    rough = 0.93
    if wet is not None:
        below = step(b.math("SUBTRACT", wet, z), b.math("MULTIPLY", b.math("SUBTRACT", noise(1.3), 0.5), 0.12), 0.06)
        colour = b.vec("SCALE", colour, scale=b.math("MULTIPLY_ADD", below, -0.42, 1.0))
        rough = b.math("MULTIPLY_ADD", below, -0.38, rough)
        dash = b.less(b.math("FRACT", b.math("MULTIPLY", s, 2.5)), 0.6)                # the water's level: a thin broken line
        line = b.math("MULTIPLY", b.less(b.math("ABSOLUTE", b.math("SUBTRACT", z, wet)), 0.012), dash)
        colour = b.mix("RGBA", line, colour, (0.30, 0.62, 0.80, 1.0))
    high = b.math("ADD", b.math("ADD", b.math("MULTIPLY", fine, 0.35), b.math("MULTIPLY", mid, 0.6)),
                  b.math("SUBTRACT", b.math("MULTIPLY", is_stone, 0.7), b.math("MULTIPLY", crack, 0.6)))
    bump = b.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.035
    b.put(bump.inputs["Height"], high)
    b.links.new(geo.outputs["True Normal"], bump.inputs["Normal"])
    sh = b.new("ShaderNodeBsdfPrincipled")
    b.links.new(colour, sh.inputs["Base Color"])
    b.put(sh.inputs["Roughness"], rough)
    sh.inputs["Specular IOR Level"].default_value = 0.25
    b.links.new(bump.outputs[0], sh.inputs["Normal"])
    b.links.new(sh.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def water_material(clarity: float):
    """The water where it is cut: clear at the top, darker and fuller with depth, a thin bright line where the surface was."""
    from ..core import sea
    name = f"FR ground cut water {clarity:.1f}"
    m = bpy.data.materials.get(name)
    if m is not None and m.library is None and m.get("fr_cut_key") == VERSION:
        return m
    if m is None or m.library is not None:
        m = live_made.made("materials", bpy.data.materials.new(name))
    m["fr_cut_key"] = VERSION
    m[TAG] = "water"
    tint = np.array(sea.UNDERWATER, float)
    m.diffuse_color = (*(min(1.0, 1.6 * v) for v in tint), 1.0)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = B(m.node_tree)
    geo = b.new("ShaderNodeNewGeometry")
    light = b.new("ShaderNodeValue")
    light.name = "fr_light"
    light.outputs[0].default_value = 1.0
    down = b.attribute("gc_down").outputs["Fac"]
    deep = b.math("SUBTRACT", 1.0, b.math("EXPONENT", b.math("DIVIDE", down, -max(0.9 * clarity, 1.0))))
    colour = b.mix("RGBA", deep, (*(1.55 * tint), 1.0), (*(0.62 * tint), 1.0))
    line = b.math("MULTIPLY", b.math("EXPONENT", b.math("MULTIPLY", down, -28.0)), 0.8)
    colour = b.mix("RGBA", line, colour, (0.42, 0.66, 0.66, 1.0))
    glow = b.new("ShaderNodeEmission")
    b.links.new(colour, glow.inputs["Color"])
    b.links.new(light.outputs[0], glow.inputs["Strength"])
    skin = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(colour, skin.inputs["Color"])
    b.links.new(geo.outputs["True Normal"], skin.inputs["Normal"])
    body = b.new("ShaderNodeMixShader")
    body.inputs[0].default_value = 0.45
    b.links.new(glow.outputs[0], body.inputs[1])
    b.links.new(skin.outputs[0], body.inputs[2])
    clear = b.new("ShaderNodeBsdfTransparent")
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], b.math("MULTIPLY_ADD", b.math("MAXIMUM", deep, line), 0.28, 0.70, clamp=True))
    b.links.new(clear.outputs[0], mix.inputs[1])
    b.links.new(body.outputs[0], mix.inputs[2])
    b.links.new(mix.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def plain_material(name: str, colour, glow: float = 1.0):
    """A colour that is the same in every light: the marks."""
    m = bpy.data.materials.get(name)
    if m is None or m.library is not None:
        m = live_made.made("materials", bpy.data.materials.new(name))
        m[TAG] = "mark"
        m.use_nodes = True
        m.node_tree.nodes.clear()
        b = B(m.node_tree)
        e = b.new("ShaderNodeEmission")
        e.name = "fr_mark"
        b.links.new(e.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    e = m.node_tree.nodes.get("fr_mark")
    want = (*colour, 1.0)
    if e is not None and any(abs(a - c) > 1e-5 for a, c in zip(e.inputs["Color"].default_value, want)):
        e.inputs["Color"].default_value = want
    m.diffuse_color = want
    return m


# ---------------------------------------------------------------------------------------------------- the line object

def line_mesh(me, line, at, rows: dict, us, ref, nums: dict) -> None:
    """The numbers of the cut as a mesh of points (``Read`` reads them): the line's pieces are its edges, then one point per
    station (``rows``: gc_top, gc_low, gc_bot, gc_bench, gc_side_x / _y, gc_most), the ground's grid ``ref`` (stations x ``us``) and the few single
    numbers ``nums`` by name."""
    n_line, n_at, n_u = len(line.points), len(at), len(us)
    first = max(n_line, len(NUMS))
    n = first + n_at * n_u
    co = np.zeros((n, 3), np.float32)
    co[:n_line, :2] = line.points
    me.clear_geometry()
    me.vertices.add(n)
    me.vertices.foreach_set("co", co.ravel())
    me.edges.add(n_line - 1)
    me.edges.foreach_set("vertices", np.stack([np.arange(n_line - 1), np.arange(1, n_line)], 1).astype(np.int32).ravel())

    def points(name, values, start=0):
        v = np.zeros(n, np.float32)
        v[start:start + len(values)] = values
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", v)

    def edges(name, values, kind="FLOAT_VECTOR"):
        a = me.attributes.new(name, kind, "EDGE")
        a.data.foreach_set("value" if kind == "FLOAT" else "vector", np.asarray(values, np.float32).ravel())
    flat = np.zeros((n_line - 1, 1))
    edges("gc_a", np.concatenate([line.points[:-1], flat], 1))
    edges("gc_d", np.concatenate([line.dir, flat], 1))
    edges("gc_l", np.concatenate([line.left, flat], 1))
    edges("gc_s", line.s[:-1], "FLOAT")
    step = float(at[1] - at[0])
    single = dict(nums, stations=n_at, step=step, first=first, columns=n_u, u0=float(us[0]), du=float(us[1] - us[0]))
    points("gc_num", [single.get(k, 0.0) for k in NUMS])
    points("gc_at", at, first)
    for name, v in rows.items():
        points(name, v, first)
    points("gc_ref", np.asarray(ref, np.float32).ravel(), first)
    mid = np.zeros((n, 3), np.float32)
    mid[first:first + n_at, :2] = line.at(np.minimum(at + 0.5 * step, line.length))
    me.attributes.new("gc_mid", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", mid.ravel())
    me.update()
