"""The marks of a cut through the ground (task 0869b): a staff with metres down from the ground, one dimension line that shows how
deep the cable (or the slot's bottom) lies at that place – while it changes –, the layers as a strip beside the staff with their names
(as the drawing of a boring: behind a machine the face shows the soil it dug, not the layers) and the groundwater's sign.
They stand in front of the face, travel with the opening and read the same line object (``ground_cut_draw.Read``): no Python
while a film plays. How they look (size, colours, plates; the ready-made styles): ``core/ground_marks.py``.

Three colours only: LINES, BEHIND (the plates, the edge round letters and lines) and TEXT. A letter's edge is the same letter eight
times, a little shifted, behind it: the live number is made in the node tree, where no other edge can be had."""

from __future__ import annotations

import json
import math
import os

import bpy
import numpy as np

from ..core import ground_cut as G
from ..core import ground_marks as GM
from ..core import units
from . import ground_cut_draw as D, live_made, soil

LINES, BEHIND, TEXT, CORE = 0, 1, 2, 3 # the materials of the still shapes
STAFF, DEPTH, WATER = 0, 1, 2         # ``gm_k``: which mark a point belongs to
EDGE = 0.10                          # how wide the edge round a letter is, of the text's size
BOLD = 0.022                          # how much thicker a bold letter is drawn on every side
SHOWN = 0.8                           # the marks come when the opening is this far open: before, its near end covers them
BIT = 0.4                             # m: how wide a piece of a plate is, at most
OUT = 0.03                            # m: the marks stand this far in front of what they lie on


def _lies(b, r, gi, s, near) -> tuple:
    """(is it in the ground there, the ground's height over it, the height of its top) for the thing at metres ``s`` of the line: its mesh
    cut by the upright plane across the line. Every corner of that section is where an edge of the mesh goes through the plane, so
    the highest one is its top: no ray that can miss a thin cable or start inside a shallow one. What comes up through
    the ground has no top in it: a tool or a guide is read at its foot, a cable the app made not at all."""
    thing = b.info(gi["Thing"])
    move = thing.outputs["Transform"]
    real = b.new("GeometryNodeRealizeInstances")
    b.links.new(thing.outputs["Geometry"], real.inputs[0])
    ends = b.new("GeometryNodeInputMeshEdgeVertices")
    p, q = (b.moved(ends.outputs[f"Position {i}"], move) for i in (1, 2))
    middle, ahead, side = r.at(near, s, 0.0), near[1], near[2]         # (both ways are level: heights fall out)
    a, c = (b.vec("DOT_PRODUCT", b.vec("SUBTRACT", v, middle), ahead) for v in (p, q))
    cut = b.new("GeometryNodeMeshToPoints")
    cut.mode = "EDGES"
    b.links.new(real.outputs[0], cut.inputs["Mesh"])
    b.put(cut.inputs["Selection"], b.math("ABSOLUTE", b.math("SUBTRACT", b.less(a, 0.0), b.less(c, 0.0))))
    b.put(cut.inputs["Position"], b.vec("ADD", p, b.vec("SCALE", b.vec("SUBTRACT", q, p), scale=b.math("DIVIDE", a, b.math("SUBTRACT", a, c)))))
    at = b.new("GeometryNodeInputPosition").outputs[0]
    own, u, _near = r.su(at)
    ground = r.ground(s, u)
    _x, _y, z = b.parts(at)
    off = b.math("MAXIMUM", b.more(b.math("ABSOLUTE", b.math("SUBTRACT", own, s)), 0.5),    # (another leg of the way: not this place)
                 b.math("MAXIMUM", b.more(b.math("ABSOLUTE", u), G.BESIDE), b.more(z, ground)))
    few = b.new("GeometryNodeDeleteGeometry")
    b.links.new(cut.outputs[0], few.inputs["Geometry"])
    b.put(few.inputs["Selection"], off)
    size = b.new("GeometryNodeAttributeDomainSize")
    size.component = "POINTCLOUD"
    b.links.new(few.outputs[0], size.inputs[0])

    def read(value, out, where=None):
        n = b.new("GeometryNodeAttributeStatistic")
        b.links.new(few.outputs[0], n.inputs["Geometry"])
        if where is not None:
            b.put(n.inputs["Selection"], where)
        b.put(n.inputs["Attribute"], value)
        return n.outputs[out]
    down = b.math("SUBTRACT", ground, z)
    least, most = read(down, "Min"), read(down, "Max")
    u_top = read(u, "Mean", b.less(down, b.math("ADD", least, 1e-4)))
    u_foot = read(u, "Mean", b.more(down, b.math("SUBTRACT", most, 1e-4)))
    # does it come up through the ground there? A look across, just over the ground
    wide = 4.0
    left, right = (b.xyz(*b.parts(r.at(near, s, v))[:2], b.math("ADD", r.ground(s, v), 0.005))
                   for v in (b.math("SUBTRACT", u_top, wide), b.math("ADD", u_top, wide)))
    across = b.vec("SUBTRACT", right, left)
    ray = b.new("GeometryNodeRaycast")
    inv = b.new("FunctionNodeInvertMatrix")
    b.links.new(move, inv.inputs[0])
    b.links.new(real.outputs[0], ray.inputs["Target Geometry"])
    b.put(ray.inputs["Source Position"], b.moved(left, inv.outputs[0]))
    turn = b.new("FunctionNodeTransformDirection")
    b.links.new(across, turn.inputs[0])
    b.links.new(inv.outputs[0], turn.inputs[1])
    b.links.new(turn.outputs[0], ray.inputs["Ray Direction"])
    b.put(ray.inputs["Ray Length"], b.vec("LENGTH", turn.outputs[0]))
    through = ray.outputs["Is Hit"]
    over = r.ground(s, b.pick(through, u_top, u_foot))
    there = b.math("MULTIPLY", b.more(size.outputs["Point Count"], 0.5), b.math("SUBTRACT", 1.0, b.math("MULTIPLY", through, gi["Lies Loose"])))
    return there, over, b.math("SUBTRACT", over, b.pick(through, least, most))


def _nodes(b, gi):
    """``gm_p`` of a point = (metres to the reader's right, how far down, metres up), ``gm_k`` STAFF: down in metres from the
    ground there; DEPTH: down as a share 0 … 1 of the dimension line; WATER: down from the water's level; ``gm_u``: which lies
    on which."""
    geo = gi["Geometry"]
    r = D.Read(b, b.info(gi["Line"]).outputs["Geometry"])
    long_ = b.math("SUBTRACT", r.num("s1"), r.num("s0"))
    u = b.math("ADD", b.math("ADD", r.num("back"), gi["Ledge"]), OUT)

    def place(share):
        s = b.math("ADD", r.num("s0"), b.math("MULTIPLY", long_, share))
        near = r.along(s)
        side = near[2]
        return s, r.at(near, s, u), b.vec("CROSS_PRODUCT", (0.0, 0.0, 1.0), side), side, near

    def bent(pos, over):
        """A place in the flat drawing, put onto the face, ``over`` in front of it: in a bend the face is no plane, and the ground
        stood before the names farther along ("Gravel" became "Gra", "5" and "6 m" were gone: 0920's clip under water)."""
        _s, u_is, near = r.su(pos)
        return b.vec("ADD", pos, b.vec("SCALE", near[2], scale=b.math("SUBTRACT", b.math("ADD", u, over), u_is)))
    s_a, at_a, right_a, _d, near_a = place(gi["Staff At"])
    # the dimension line makes way for the scale, its names and the water's sign ("Clay" lay over the line's number): it stays on
    # its own side of the scale, as far off as it must in the open ground – and while the opening is still too narrow for that
    # place it is not there (sliding along meanwhile, its number would go up and down with the place).
    # The way off is worked out in metres: a factor on the distance between the two left them where they were when both stood at 50 %.
    share_a, asked = gi["Staff At"], b.math("SUBTRACT", gi["Dimension At"], gi["Staff At"])
    ahead = b.pick(b.more(b.math("ABSOLUTE", asked), 1e-6), b.less(share_a, 0.5), b.more(asked, 0.0))      # (same place: to where there is more room)
    sign = b.pick(ahead, -1.0, 1.0)
    runs = b.math("MULTIPLY", b.pick(b.more(b.vec("DOT_PRODUCT", right_a, near_a[1]), 0.0), -1.0, 1.0), sign)
    after = b.more(runs, 0.0)                                          # (is it on the reader's right of the scale?)
    need = b.pick(after, b.math("ADD", gi["Scale Left"], gi["Number Right"]), b.math("ADD", gi["Scale Right"], gi["Number Left"]))

    def off_by(at):
        """How far beside the scale a place is, to the reader's eye."""
        return b.math("MULTIPLY", runs, b.vec("DOT_PRODUCT", b.vec("SUBTRACT", at, at_a), right_a))
    _s, at_t, _r, _d, _n = place(b.math("ADD", share_a, b.math("DIVIDE", b.math("MULTIPLY", sign, need), long_)))
    bend = b.math("MINIMUM", b.math("MAXIMUM", b.math("DIVIDE", need, b.math("MAXIMUM", off_by(at_t), 1e-3)), 0.5), 3.0)   # (metres of the line for a metre there)
    want, now = b.math("MULTIPLY", need, bend), b.math("MULTIPLY", b.math("ABSOLUTE", asked), gi["Length"])
    share_b = b.math("ADD", share_a, b.math("DIVIDE", b.math("MULTIPLY", sign, b.math("MAXIMUM", now, want)), gi["Length"]))
    s_b, at_b, right_b, _d, near_b = place(share_b)
    end = b.math("DIVIDE", b.pick(after, gi["Number Left"], gi["Number Right"]), long_)
    out_of = b.math("MAXIMUM", b.less(share_b, end), b.more(share_b, b.math("SUBTRACT", 1.0, end)))
    crowded = b.math("MAXIMUM", b.math("MULTIPLY", b.less(now, want), out_of), b.less(off_by(at_b), b.math("MULTIPLY", need, 0.98)))
    _s, at_d, right_d, _d, _n = place(b.math("ADD", share_a, b.math("DIVIDE", gi["Water Beside"], long_)))
    far = b.math("ADD", share_a, b.math("DIVIDE", gi["Water Reach"], long_))       # (the end of the water's word)
    no_water = b.math("MULTIPLY", b.less(long_, b.math("MULTIPLY", gi["Length"], 0.99)),
                      b.math("MAXIMUM", b.less(far, 0.0), b.more(far, 1.0)))
    ground_a = r.ground(s_a, u)
    # how deep the thing lies there, wherever it lies across the slot; the ground is the one right over it
    there, over_it, top_it = _lies(b, r, gi, s_b, near_b)
    ground_b = b.pick(gi["To Thing"], r.ground(s_b, 0.0), over_it)
    low = b.pick(gi["To Thing"], r.row("gc_dug", s_b), b.pick(there, 1e5, top_it))
    deep = b.math("SUBTRACT", ground_b, low)

    p, k, over = b.named("gm_p", "FLOAT_VECTOR"), b.named("gm_k"), b.named("gm_u")
    dx, v, dz = b.parts(p)
    k1, k2 = b.more(k, 0.5), b.more(k, 1.5)

    def which(staff, dim, water, kind="FLOAT"):
        return b.pick(k1, staff, b.pick(k2, dim, water, kind), kind)
    base = which(at_a, at_b, at_d, "VECTOR")
    right = which(right_a, right_b, right_d, "VECTOR")
    z = which(b.math("SUBTRACT", ground_a, v), b.math("SUBTRACT", ground_b, b.math("MULTIPLY", v, deep)),
              b.math("SUBTRACT", gi["Water"], v))
    on = b.math("MULTIPLY", k1, b.math("SUBTRACT", 1.0, k2))           # the dimension line
    pos = bent(b.vec("ADD", base, b.vec("SCALE", right, scale=dx)), over)
    out = b.place(geo, b.vec("ADD", pos, b.xyz(0.0, 0.0, b.math("ADD", z, dz))))
    # the strip of layers has the face's own material: it reads these (far from the slot: nothing was dug there)
    out = b.store(out, "gc_su", b.xyz(b.math("ADD", s_a, dx), 60.0, 0.0), "FLOAT_VECTOR")
    out = b.store(out, "gc_ref", ground_a)
    out = b.store(out, "gc_dug", 1e5)
    hide = b.new("GeometryNodeDeleteGeometry")                         # (no dimension where nothing lies in the ground)
    shallow = b.less(deep, b.math("MULTIPLY", gi["Size"], 1.2))
    none = b.math("MAXIMUM", b.math("MAXIMUM", shallow, crowded), b.math("SUBTRACT", 1.0, gi["Dimension"]))
    b.links.new(out, hide.inputs["Geometry"])
    b.put(hide.inputs["Selection"], b.math("MAXIMUM", b.math("MULTIPLY", on, none), b.math("MULTIPLY", k2, no_water)))
    out = hide.outputs[0]
    # the number
    value = b.new("FunctionNodeValueToString")
    b.put(value.inputs["Value"], b.math("DIVIDE", deep, gi["Unit"]))
    b.put(value.inputs["Decimals"], gi["Decimals"])
    join = b.new("GeometryNodeStringJoin")
    for text in (gi["Word"], value.outputs[0], gi["Before"]):          # (Blender puts the last link first)
        b.links.new(text, join.inputs["Strings"])
    text = b.new("GeometryNodeStringToCurves")
    b.links.new(join.outputs[0], text.inputs["String"])
    b.put(text.inputs["Size"], gi["Size"])
    font = next((i for i in text.inputs if i.name == "Font"), None)
    if font is not None:
        b.links.new(gi["Font"], font)
    elif hasattr(text, "font"):
        pass
    fill = b.new("GeometryNodeFillCurve")
    b.links.new(text.outputs[0], fill.inputs[0])
    flat = b.new("GeometryNodeRealizeInstances")
    b.links.new(fill.outputs[0], flat.inputs[0])
    box = b.new("GeometryNodeBoundBox")
    b.links.new(flat.outputs[0], box.inputs[0])
    wide, tall, _z = b.parts(b.vec("SUBTRACT", box.outputs["Max"], box.outputs["Min"]))
    lx, ly, _z = b.parts(box.outputs["Min"])
    pad = b.math("MULTIPLY", gi["Size"], 0.32)
    start = b.math("MULTIPLY", gi["Size"], 0.75)

    def lie(what, x0, y0, up):
        """A flat drawing (x, y) onto the face, its corner beside the middle of the dimension line."""
        px, py, _z = b.parts(b.new("GeometryNodeInputPosition").outputs[0])
        q = b.vec("ADD", at_b, b.vec("SCALE", right_b, scale=b.math("ADD", b.math("SUBTRACT", px, x0), b.math("ADD", start, pad))))
        q = bent(q, up)
        z = b.math("SUBTRACT", ground_b, b.math("MULTIPLY", deep, 0.5))
        z = b.math("ADD", z, b.math("SUBTRACT", b.math("SUBTRACT", py, y0), b.math("MULTIPLY", tall, 0.5)))
        return b.place(what, b.vec("ADD", q, b.xyz(0.0, 0.0, z)))

    def look(what, mat):
        n = b.new("GeometryNodeSetMaterial")
        b.links.new(what, n.inputs["Geometry"])
        b.links.new(gi[mat], n.inputs["Material"])
        return n.outputs[0]

    def round_(radius):
        """The words eight times, on a small circle: a thicker letter, or the edge behind one."""
        ring = b.new("GeometryNodeMeshCircle")
        ring.inputs["Vertices"].default_value = 8
        b.put(ring.inputs["Radius"], b.math("MULTIPLY", gi["Size"], radius))
        many = b.new("GeometryNodeInstanceOnPoints")
        b.links.new(ring.outputs[0], many.inputs["Points"])
        b.links.new(flat.outputs[0], many.inputs["Instance"])
        real = b.new("GeometryNodeRealizeInstances")
        b.links.new(many.outputs[0], real.inputs[0])
        return real.outputs[0]

    def only(what, when):
        return b.pick(when, None, what, "GEOMETRY")
    words = b.join(look(lie(flat.outputs[0], lx, ly, 0.012), "Text"),
                   look(lie(only(round_(BOLD), gi["Bold"]), lx, ly, 0.011), "Text"),
                   look(lie(only(round_(b.pick(gi["Bold"], EDGE, EDGE + BOLD)), gi["Edge"]), lx, ly, 0.008), "Behind"))
    grid = b.new("GeometryNodeMeshGrid")
    grid.inputs["Vertices X"].default_value, grid.inputs["Vertices Y"].default_value = 9, 2        # (it bends with the face)
    b.put(grid.inputs["Size X"], b.math("ADD", wide, b.math("MULTIPLY", pad, 2.0)))
    b.put(grid.inputs["Size Y"], b.math("ADD", tall, b.math("MULTIPLY", pad, 2.0)))
    plate = look(lie(grid.outputs[0], b.math("MULTIPLY", wide, -0.5), b.math("MULTIPLY", tall, -0.5), 0.006), "Behind")
    label = b.join(words, only(plate, gi["Plate"]))
    shut = b.new("GeometryNodeDeleteGeometry")
    b.links.new(label, shut.inputs["Geometry"])
    b.put(shut.inputs["Selection"], none)
    whole = b.join(out, shut.outputs[0])
    closed = b.new("GeometryNodeDeleteGeometry")
    b.links.new(whole, closed.inputs["Geometry"])
    b.put(closed.inputs["Selection"], b.less(long_, b.math("MULTIPLY", gi["Length"], SHOWN)))
    return closed.outputs[0]


def group():
    return D._group("FR ground cut marks", (
        ("Line", "Object"), ("Ledge", "Float"), ("Length", "Float"), ("Staff At", "Float"), ("Water Beside", "Float"), ("Water Reach", "Float"), ("Water", "Float"), ("Dimension", "Bool"), ("Dimension At", "Float"),
        ("Scale Left", "Float"), ("Scale Right", "Float"), ("Number Left", "Float"), ("Number Right", "Float"), ("Thing", "Object"), ("To Thing", "Bool"), ("Lies Loose", "Bool"),
        ("Size", "Float"), ("Unit", "Float"), ("Decimals", "Int"), ("Before", "String"), ("Word", "String"),
        ("Font", "Font"), ("Text", "Material"), ("Behind", "Material"), ("Plate", "Bool"), ("Edge", "Bool"), ("Bold", "Bool")), _nodes)


# ---------------------------------------------------------------------------------------------------- the still shapes

class Flat:
    """Flat pieces (x to the right, y up) with a colour and a layer."""

    def __init__(self):
        self.p, self.k, self.u, self.f, self.m, self.n = [], [], [], [], [], 0

    def add(self, x, v, dz, faces, mat: int, k: int, up: float) -> None:
        n = len(x)
        self.p.append(np.stack([np.asarray(x, float), np.broadcast_to(np.asarray(v, float), n),
                                np.broadcast_to(np.asarray(dz, float), n)], 1))
        self.k += [k] * n
        self.u += [up] * n
        self.f += [tuple(int(i) + self.n for i in q) for q in faces]
        self.m += [mat] * len(faces)
        self.n += n

    def bar(self, x0, x1, v0, v1, z0, z1, mat, k=0, up=0.0) -> None:
        """A rectangle: from (x0, v0, z0) to (x1, v1, z1), in pieces no wider than ``BIT``: it bends with the face."""
        n = max(1, int(math.ceil(abs(x1 - x0) / BIT)))
        x = np.linspace(x0, x1, n + 1)
        self.add([*x, *x], [v0] * (n + 1) + [v1] * (n + 1), [z0] * (n + 1) + [z1] * (n + 1),
                 [(i, i + 1, i + n + 2, i + n + 1) for i in range(n)], mat, k, up)

    def reach(self, k: int) -> tuple:
        """How far the pieces of mark ``k`` reach to the reader's left and right (both from 0 up)."""
        x = np.concatenate([q[:, 0] for q in self.p])[np.asarray(self.k) == k] if self.p else np.zeros(0)
        return (max(-float(x.min()), 0.0), max(float(x.max()), 0.0)) if len(x) else (0.0, 0.0)

    def write(self, me, mats) -> None:
        p = np.concatenate(self.p) if self.p else np.zeros((0, 3))
        me.clear_geometry()
        me.from_pydata([(float(i) * 1e-3, 0.0, 0.0) for i in range(len(p))], [], self.f)
        me.attributes.new("gm_p", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", p.astype(np.float32).ravel())
        for name, v in (("gm_k", self.k), ("gm_u", self.u)):
            me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
        while len(me.materials) > len(mats):
            me.materials.pop()
        for i, m in enumerate(mats):
            if i >= len(me.materials):
                me.materials.append(m)
            elif me.materials[i] != m:
                me.materials[i] = m
        me.polygons.foreach_set("material_index", np.asarray(self.m, np.int32))
        me.update()


def _font(scene):
    from . import ground_cut
    own = scene.fresing.brand_font if ground_cut.settings(scene).brand else ""
    path = bpy.path.abspath(own) if own else ""
    if path and os.path.isfile(path):
        try:
            return bpy.data.fonts.load(path, check_existing=True)
        except RuntimeError:
            pass
    font = bpy.data.fonts.get("Bfont Regular") or bpy.data.fonts.get("Bfont")
    if font is None:                                                  # (a project without any text has no font yet: the depth
        cu = bpy.data.curves.new("FR ground cut text", "FONT")        # line's number was an empty plate)
        font = cu.font
        bpy.data.curves.remove(cu)
    return font


def _letters(text: str, size: float, font) -> tuple:
    """A text as flat faces: (points (n, 2), faces), its left middle at (0, 0)."""
    cu = bpy.data.curves.new("FR ground cut text", "FONT")
    ob = bpy.data.objects.new("FR ground cut text", cu)
    try:
        cu.body, cu.size = text, size
        if font is not None:
            cu.font = font
        me = ob.to_mesh()
        v = np.array([q.co[:2] for q in me.vertices], float).reshape(-1, 2)
        f = [tuple(q.vertices) for q in me.polygons]
        ob.to_mesh_clear()
    finally:
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
    if len(v):
        lo, hi = v.min(0), v.max(0)
        v = v - (lo[0], 0.5 * (lo[1] + hi[1]))
    return v, f


def unit(scene) -> tuple:
    """(metres per unit, its word): the user's unit for distances."""
    try:
        ch = units.current()
        u = ch._units["distance"]
        if u.key == "ft_in" or u.key == "ft":
            return 0.3048, "ft"
        if u.key == "m" or not u.scale:
            return 1.0, "m"
        return 1.0 / float(u.scale), str(u.word)
    except Exception:  # noqa: BLE001 – a mark without a unit's own word is still a mark
        return 1.0, "m"


def unit_changed(scene) -> bool:
    """The user's unit for distances is another one: the marks are written in it. (Nothing is worked out again.)"""
    from . import ground_cut as C
    ob = C.part(scene, C.MARKS, new=False) if C.wanted(scene) else None
    m = ob.modifiers.get(D.MOD) if ob is not None else None
    if m is None or ob.data.get("fr_cut_unit") == unit(scene)[1]:
        return False
    C.changed(scene, solve_again=False)
    return True


def things(scene):
    """What the dimension line goes down to: the part picked, or None (the slot's bottom)."""
    from . import ground_cut
    s = ground_cut.settings(scene)
    return s.mark_part if soil.alive(scene, s.mark_part) and s.mark_part.type == "MESH" else None


def colours(scene) -> tuple:
    """(lines, behind, text) as they are drawn."""
    from . import ground_cut
    s, fs = ground_cut.settings(scene), scene.fresing
    if s.brand:
        return tuple(fs.brand_color2), tuple(fs.brand_color1), tuple(fs.brand_color2)
    return tuple(s.line_colour), tuple(s.plate_colour), tuple(s.text_colour)


def brand_changed(scene) -> None:
    """The project's brand kit was changed: marks that wear it follow."""
    from . import ground_cut
    if isinstance(scene, bpy.types.Scene) and ground_cut.wanted(scene) and ground_cut.settings(scene).brand:
        ground_cut.changed(scene, solve_again=False)


class Pen:
    """Draws on a ``Flat`` with the user's text size, line thickness and what stands behind the text."""

    def __init__(self, flat: Flat, s, size: float, font):
        self.f, self.size, self.font = flat, size, font
        self.plate, self.bold = s.plate, bool(s.bold)
        self.t = 0.045 * size * float(s.line_thick) / 100.0            # half a line's width
        self.halo = 0.0 if s.plate == "NONE" else 0.05 * size          # the edge round a line

    def measure(self, words: str) -> float:
        v, _f = _letters(words, self.size, self.font)
        return float(v[:, 0].max()) if len(v) else 0.0

    def text(self, words: str, x: float, v: float, dz: float, k: int, up: float = 0.0) -> float:
        """Its left middle at (x, dz) round the height ``v``; how wide it is."""
        p, faces = _letters(words, self.size, self.font)
        if not len(p):
            return 0.0
        wide = float(p[:, 0].max())
        if self.plate == "PLATE":
            pad = 0.22 * self.size
            half = 0.40 * self.size + pad                              # (every plate is as high as the next)
            self.f.bar(x - pad, x + wide + pad, v, v, dz - half, dz + half, BEHIND, k=k, up=up + 0.002)
        rings = [(0.0, TEXT, 0.012)]
        turn = [(math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)) for i in range(8)]
        if self.bold:
            rings += [((BOLD * c, BOLD * q), TEXT, 0.011) for c, q in turn]
        if self.plate == "OUTLINE":
            r = EDGE + (BOLD if self.bold else 0.0)
            rings += [((r * c, r * q), BEHIND, 0.008) for c, q in turn]
        for off, mat, over in rings:
            ox, oy = (0.0, 0.0) if off == 0.0 else (off[0] * self.size, off[1] * self.size)
            self.f.add(p[:, 0] + x + ox, v, p[:, 1] + dz + oy, faces, mat, k, up + over)
        return wide

    def line(self, a, c, k: int, up: float = 0.0) -> None:
        """A line from ``a`` to ``c``, each (x, v, dz); level, upright or slanting."""
        (x0, v0, z0), (x1, v1, z1) = a, c
        d = np.array([x1 - x0, (z1 - v1) - (z0 - v0)], float)          # (as it lies in the picture, for its direction)
        if k == DEPTH:
            d = np.array([x1 - x0, -(v1 - v0)], float)
        n = d / max(float(np.hypot(*d)), 1e-9)
        for t, mat, over in ((self.t, LINES, 0.004), (self.t + self.halo, BEHIND, 0.0)):
            if mat == BEHIND and self.halo <= 0.0:
                continue
            e = n * (t if mat == BEHIND else 0.0)
            q = np.array([-n[1], n[0]]) * t
            self.f.add([x0 - e[0] + q[0], x1 + e[0] + q[0], x1 + e[0] - q[0], x0 - e[0] - q[0]], [v0, v1, v1, v0],
                       [z0 - e[1] + q[1], z1 + e[1] + q[1], z1 + e[1] - q[1], z0 - e[1] - q[1]], [(0, 1, 2, 3)], mat, k, up + over)


def _staff(pen: Pen, s, at, deep: float, per: float, word: str, n: int, left: bool) -> None:
    """The scale: its numbers stand on the outer side, towards the end of the opening."""
    f, size = pen.f, pen.size
    way = 1.0 if left else -1.0
    edge = 0.0
    if s.staff_look == "BLOCKS":
        w, rim = 0.42 * size, 0.10 * size
        f.bar(*sorted((-(w + rim) * way, rim * way)), -rim, deep + rim, 0.0, 0.0, BEHIND, k=STAFF, up=-0.004)
        places = [*at, deep]
        for i, (a, b) in enumerate(zip(places, places[1:])):
            if b - a > 1e-6:
                f.bar(*sorted((-w * way, 0.0)), a, b, 0.0, 0.0, LINES if i % 2 == 0 else BEHIND, k=STAFF)
        edge = w + rim
    else:
        pen.line((0.0, 0.0, 0.0), (0.0, deep, 0.0), STAFF)
        for a, b in zip(at, at[1:]):
            pen.line((0.0, 0.5 * (a + b), 0.0), (-0.22 * size * way, 0.5 * (a + b), 0.0), STAFF)
    for a in at:
        pen.line((-edge * way, a, 0.0), (-(edge + 0.40 * size) * way, a, 0.0), STAFF)
        words = f"{a / per:.{n}f}" + (f" {word}" if a == at[-1] or a == 0 else "")
        x = edge + 0.70 * size
        pen.text(words, -x - pen.measure(words) if left else x, a, 0.0, STAFF)


def _names(pen: Pen, s, thick, names, deep: float, per: float, word: str, left: bool,
           beside: float) -> float:
    """The layers as a strip beside the scale, as the drawing of a boring, and their names beside it.
    How far they reach at the depth ``beside``, where the groundwater's sign stands."""
    size, f = pen.size, pen.f
    way = 1.0 if left else -1.0
    x0, x1 = 0.14 * size, 1.05 * size
    rim = max(pen.t, 0.02 * size)
    f.bar(*sorted(((x0 - rim) * way, (x1 + rim) * way)), -rim, deep + rim, 0.0, 0.0, LINES, k=STAFF, up=0.001)
    f.bar(*sorted((x0 * way, x1 * way)), 0.0, deep, 0.0, 0.0, CORE, k=STAFF, up=0.004)      # (in the face's own look)
    lines = []
    for i, n in enumerate(names):
        words = [n] if s.names else []
        if s.thicks and i < len(thick) - 1:
            words.append(f"{GM.number(thick[i] / per)} {word}")
        lines.append("  ".join(words))
    rows = [(i, mid, v) for i, mid, v in GM.rows(thick, deep, 1.45 * size) if lines[i]]
    if not rows:
        return x1
    start, reach = 1.80 * size, x1
    for i, mid, v in rows:
        pen.line((x1 * way, mid, 0.0), ((start - 0.22 * size) * way, v, 0.0), STAFF, up=0.003)
        wide = pen.measure(lines[i])
        x = start if left else -start - wide
        if beside - 2.4 * size < v < beside + 1.6 * size:
            reach = max(reach, start + wide)
        pen.text(lines[i], x, v, 0.0, STAFF)
    return reach


def _water(pen: Pen, left: bool) -> None:
    """The sign for a water level: a triangle on its point, two short lines under it, and the word."""
    size, f = pen.size, pen.f
    a = 0.34 * size
    if pen.halo:
        h = pen.halo
        f.add([0.0, a + 2.2 * h, -a - 2.2 * h], 0.0, [-1.6 * h, 1.6 * a + h, 1.6 * a + h], [(0, 1, 2)], BEHIND, WATER, 0.001)
    f.add([0.0, a, -a], 0.0, [0.0, 1.6 * a, 1.6 * a], [(0, 1, 2)], LINES, WATER, 0.005)
    for i, w in enumerate((0.62, 0.30)):
        z = -(0.16 + 0.17 * i) * size
        pen.line((-w * size * 0.6, 0.0, z), (w * size * 0.6, 0.0, z), WATER)
    words = "Groundwater"
    pen.text(words, 0.85 * size if left else -0.85 * size - pen.measure(words), 0.0, 0.62 * size, WATER)


def write(scene, p, line, back: float, ledge: float, deep: float, face, wet: float | None = None) -> None:
    from . import ground_cut as C
    s = C.settings(scene)
    ob = C.part(scene, C.MARKS)
    ob.visible_shadow = False
    size = min(max(0.075 * deep, 0.08), 0.8) * float(s.mark_size) / 100.0
    per, word = unit(scene)
    step, at = G.ticks(deep, per)
    font = _font(scene)
    mats = [D.plain_material(f"FR ground cut {n} – {scene.name}", c) for n, c in zip(("lines", "behind", "text"), colours(scene))]
    n = G.decimals(step, per)
    left = s.mark_side == "LEFT"
    names, thick = C.layer_names(scene), [t for _k, t, _c in C.layers(scene)]
    mats.append(face)
    water = wet is not None and s.water_mark and 0.0 < float(s.water) < deep
    thing = things(scene)
    before = s.mark_text.strip()
    if thing is not None and before in ("", "Cable") and (
            any(it.part == thing for it in scene.fresing.cables) or "CABLE" in soil.shown_name(thing).upper()):
        before = "Cable top\nbelow old ground\n"
    before = before + " " if before else ""
    key = json.dumps([D.VERSION, before, round(deep, 4), round(size, 5), per, word, font.name if font is not None else "", left, water,
                      bool(s.staff), s.staff_look, bool(s.names), bool(s.thicks), names, [round(t, 4) for t in thick], s.plate, round(float(s.water), 4),
                      bool(s.bold), round(float(s.line_thick), 2)])
    if ob.data.get("fr_cut_key") != key or not len(ob.data.vertices):
        ob.data["fr_cut_wide"] = 0.0
        f = Flat()
        pen = Pen(f, s, size, font)
        if s.staff:
            _staff(pen, s, at, deep, per, word, n, left)
        if s.names or s.thicks:
            ob.data["fr_cut_wide"] = _names(pen, s, thick, names, deep, per, word, left, float(s.water))
        if water:
            _water(pen, left)
        a = 0.42 * size * max(1.0, 0.6 + 0.4 * float(s.line_thick) / 100.0)             # the dimension line, two arrowheads
        w = max(0.32 * a, 2.2 * pen.t)
        pen.line((0.0, 0.0, -a), (0.0, 1.0, a), DEPTH)
        for v, up in ((0.0, -1.0), (1.0, 1.0)):
            f.add([0.0, w * up, -w * up], v, [0.0, a * up, a * up], [(0, 1, 2)], LINES, DEPTH, 0.006)
            pen.line((-0.75 * size, v, 0.0), (0.75 * size, v, 0.0), DEPTH)
        ob.data["fr_cut_reach"] = [*f.reach(STAFF), *f.reach(WATER)]
        # the number at its widest (every figure an 8), its plate, and the line's own end
        widest = pen.measure(before + "".join("8" if c.isdigit() else c for c in f"{deep / per:.2f}") + f" {word}")
        ob.data["fr_cut_number"] = (0.75 + 2 * 0.32) * size + widest
        f.write(ob.data, mats)
        ob.data["fr_cut_unit"] = word
        ob.data["fr_cut_key"] = key
    # the scale's end of the opening: the left or the right of the picture, whichever way the machine goes
    q = p.line.at(np.array([p.about, p.about + 1.0, p.about]), np.array([0.0, 0.0, 1.0]))
    along, near = q[1] - q[0], q[2] - q[0]
    right = np.array([-near[1], near[0]])                              # (the reader looks against ``near``: up × near)
    grows = (float(np.dot(right, along)) > 0.0) == left                # (towards the middle of the picture)

    long_ = float(p.whole + s.length if s.window == "WHOLE" else s.length)

    def share(v: float) -> float:
        return v / 100.0 if grows else 1.0 - v / 100.0
    ends = 1.0 if (float(np.dot(right, along)) > 0.0) else -1.0        # (does the line run to the reader's right?)
    beside_w = (share(min(float(s.staff_at) + 100.0 * (float(ob.data["fr_cut_wide"]) + 0.9 * size) / max(long_, 0.1), 92.0))
                - share(float(s.staff_at))) * long_
    a_left, a_right, w_left, w_right = (float(v) for v in ob.data["fr_cut_reach"])
    if water:
        a_left, a_right = max(a_left, w_left - ends * beside_w), max(a_right, w_right + ends * beside_w)
    C._mod(ob, group(), {
        "Line": line, "Ledge": float(ledge), "Length": long_,
        "Staff At": share(float(s.staff_at)), "Water Beside": beside_w,
        "Water Reach": beside_w + (w_right if ends * beside_w > 0.0 else w_left) * (1.0 if beside_w > 0.0 else -1.0),
        "Water": float(wet) if water else 0.0, "Dimension": bool(s.mark),
        "Dimension At": share(float(s.mark_at)),
        "Scale Left": a_left + 0.3 * size, "Scale Right": a_right + 0.3 * size, "Number Left": 0.85 * size,
        "Number Right": float(ob.data["fr_cut_number"]), "Thing": thing, "To Thing": thing is not None, "Lies Loose": thing is not None and C.build.model_root_of(thing) is None,
        "Size": float(size), "Unit": per, "Decimals": 2, "Before": before, "Word": f" {word}",
        "Font": font, "Text": mats[TEXT], "Behind": mats[BEHIND], "Plate": s.plate == "PLATE", "Edge": s.plate == "OUTLINE",
        "Bold": bool(s.bold)})
