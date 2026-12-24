"""The marks of a cut through the ground (task 0869b): a staff with metres down from the ground, and one dimension line
that shows how deep the cable (or the slot's bottom) lies at that place – while it changes. They stand in front of the
face, travel with the opening and read the same line object (``ground_cut_draw.Read``): no Python while a film plays. The
colours and the font are those of the app's labels (the brand kit)."""

from __future__ import annotations

import json
import os

import bpy
import numpy as np

from ..core import ground_cut as G
from ..core import units
from . import ground_cut_draw as D, live_made, soil

WHITE = (0.94, 0.94, 0.92)
OUT = 0.03                            # m: the marks stand this far in front of what they lie on


def _nodes(b, gi):
    """``gm_p`` of a point = (metres to the reader's right, how far down, metres up), ``gm_k`` 0: on the staff (down in
    metres from the ground there); 1: on the dimension line (down as a share 0 … 1 of its length); ``gm_u``: which lies on
    which."""
    geo = gi["Geometry"]
    r = D.Read(b, b.info(gi["Line"]).outputs["Geometry"])
    long_ = b.math("SUBTRACT", r.num("s1"), r.num("s0"))
    u = b.math("ADD", b.math("ADD", r.num("back"), gi["Ledge"]), OUT)

    def place(share):
        s = b.math("ADD", r.num("s0"), b.math("MULTIPLY", long_, share))
        near = r.along(s)
        side = near[2]
        return s, r.at(near, s, u), b.vec("CROSS_PRODUCT", (0.0, 0.0, 1.0), side), side, near
    s_a, at_a, right_a, side_a, _n = place(gi["Staff At"])
    s_b, at_b, right_b, side_b, near_b = place(gi["Dimension At"])
    ground_a, ground_b = r.ground(s_a, u), r.ground(s_b, u)
    # how deep the thing lies there: a look straight down onto it
    thing = b.info(gi["Thing"])
    inv = b.new("FunctionNodeInvertMatrix")
    b.links.new(thing.outputs["Transform"], inv.inputs[0])
    x, y, _z = b.parts(r.at(near_b, s_b, gi["Thing Beside"]))
    ray = b.new("GeometryNodeRaycast")
    b.links.new(thing.outputs["Geometry"], ray.inputs["Target Geometry"])
    b.put(ray.inputs["Source Position"], b.moved(b.xyz(x, y, b.math("SUBTRACT", ground_b, 0.05)), inv.outputs[0]))
    down = b.new("FunctionNodeTransformDirection")
    b.put(down.inputs[0], (0.0, 0.0, -1.0))
    b.links.new(inv.outputs[0], down.inputs[1])
    b.links.new(down.outputs[0], ray.inputs["Ray Direction"])
    b.put(ray.inputs["Ray Length"], 200.0)
    _x, _y, hit = b.parts(b.moved(ray.outputs["Hit Position"], thing.outputs["Transform"]))
    low = b.pick(gi["To Thing"], r.row("gc_dug", s_b), b.pick(ray.outputs["Is Hit"], 1e5, hit))
    deep = b.math("SUBTRACT", ground_b, low)

    p, k, over = b.named("gm_p", "FLOAT_VECTOR"), b.named("gm_k"), b.named("gm_u")
    dx, v, dz = b.parts(p)
    on = b.more(k, 0.5)
    base = b.pick(on, at_a, at_b, "VECTOR")
    right, side = b.pick(on, right_a, right_b, "VECTOR"), b.pick(on, side_a, side_b, "VECTOR")
    z = b.pick(on, b.math("SUBTRACT", ground_a, v), b.math("SUBTRACT", ground_b, b.math("MULTIPLY", v, deep)))
    pos = b.vec("ADD", base, b.vec("ADD", b.vec("SCALE", right, scale=dx), b.vec("SCALE", side, scale=over)))
    out = b.place(geo, b.vec("ADD", pos, b.xyz(0.0, 0.0, b.math("ADD", z, dz))))
    hide = b.new("GeometryNodeDeleteGeometry")                         # (no dimension where nothing lies in the ground)
    shallow = b.less(deep, b.math("MULTIPLY", gi["Size"], 1.2))
    none = b.math("MAXIMUM", shallow, b.math("SUBTRACT", 1.0, gi["Dimension"]))
    b.links.new(out, hide.inputs["Geometry"])
    b.put(hide.inputs["Selection"], b.math("MULTIPLY", on, none))
    out = hide.outputs[0]
    gone = b.new("GeometryNodeDeleteGeometry")
    b.links.new(out, gone.inputs["Geometry"])
    b.put(gone.inputs["Selection"], b.math("MULTIPLY", b.less(k, 0.5), b.math("SUBTRACT", 1.0, gi["Staff"])))
    out = gone.outputs[0]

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
        q = b.vec("ADD", q, b.vec("SCALE", side_b, scale=up))
        z = b.math("SUBTRACT", ground_b, b.math("MULTIPLY", deep, 0.5))
        z = b.math("ADD", z, b.math("SUBTRACT", b.math("SUBTRACT", py, y0), b.math("MULTIPLY", tall, 0.5)))
        return b.place(what, b.vec("ADD", q, b.xyz(0.0, 0.0, z)))

    def look(what, mat):
        n = b.new("GeometryNodeSetMaterial")
        b.links.new(what, n.inputs["Geometry"])
        b.links.new(gi[mat], n.inputs["Material"])
        return n.outputs[0]
    words = look(lie(flat.outputs[0], lx, ly, 0.012), "White")
    grid = b.new("GeometryNodeMeshGrid")
    grid.inputs["Vertices X"].default_value = grid.inputs["Vertices Y"].default_value = 2
    b.put(grid.inputs["Size X"], b.math("ADD", wide, b.math("MULTIPLY", pad, 2.0)))
    b.put(grid.inputs["Size Y"], b.math("ADD", tall, b.math("MULTIPLY", pad, 2.0)))
    plate = look(lie(grid.outputs[0], b.math("MULTIPLY", wide, -0.5), b.math("MULTIPLY", tall, -0.5), 0.006), "Card")
    label = b.join(words, plate)
    shut = b.new("GeometryNodeDeleteGeometry")
    b.links.new(label, shut.inputs["Geometry"])
    b.put(shut.inputs["Selection"], none)
    whole = b.join(out, shut.outputs[0])
    closed = b.new("GeometryNodeDeleteGeometry")
    b.links.new(whole, closed.inputs["Geometry"])
    b.put(closed.inputs["Selection"], b.less(long_, b.math("MULTIPLY", gi["Length"], 0.6)))
    return closed.outputs[0]


def group():
    return D._group("FR ground cut marks", (
        ("Line", "Object"), ("Ledge", "Float"), ("Length", "Float"), ("Staff", "Bool"), ("Staff At", "Float"),
        ("Dimension", "Bool"), ("Dimension At", "Float"), ("Thing", "Object"), ("To Thing", "Bool"), ("Thing Beside", "Float"),
        ("Size", "Float"), ("Unit", "Float"), ("Decimals", "Int"), ("Before", "String"), ("Word", "String"),
        ("Font", "Font"), ("White", "Material"), ("Card", "Material")), _nodes)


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
        """A rectangle: from (x0, v0, z0) to (x1, v1, z1)."""
        self.add([x0, x1, x1, x0], [v0, v0, v1, v1], [z0, z0, z1, z1], [(0, 1, 2, 3)], mat, k, up)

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
    path = bpy.path.abspath(scene.fresing.brand_font) if scene.fresing.brand_font else ""
    if path and os.path.isfile(path):
        try:
            return bpy.data.fonts.load(path, check_existing=True)
        except RuntimeError:
            pass
    return bpy.data.fonts.get("Bfont Regular") or bpy.data.fonts.get("Bfont")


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


def things(scene):
    """What the dimension line goes down to: the part picked, or None (the slot's bottom)."""
    from . import ground_cut
    s = ground_cut.settings(scene)
    return s.mark_part if soil.alive(scene, s.mark_part) and s.mark_part.type == "MESH" else None


def write(scene, p, line, back: float, ledge: float, deep: float) -> None:
    from . import ground_cut as C
    s = C.settings(scene)
    ob = C.part(scene, C.MARKS)
    ob.visible_shadow = False
    size = min(max(0.075 * deep, 0.08), 0.8) * float(s.mark_size) / 100.0
    per, word = unit(scene)
    step, at = G.ticks(deep, per)
    white = D.plain_material("FR ground cut white", WHITE)
    card = D.plain_material(f"FR ground cut card – {scene.name}", tuple(scene.fresing.brand_color1))
    font = _font(scene)
    n = G.decimals(step, per)
    key = json.dumps([D.VERSION, round(deep, 4), round(size, 5), per, word, font.name if font is not None else ""])
    if ob.data.get("fr_cut_key") != key or not len(ob.data.vertices):
        f = Flat()
        w = 0.42 * size
        edge = 0.10 * size
        f.bar(-w - edge, edge, -edge, deep + edge, 0.0, 0.0, 1, up=-0.004)              # the staff: light and dark metres
        places = [*at, deep]
        for i, (a, b) in enumerate(zip(places, places[1:])):
            if b - a > 1e-6:
                f.bar(-w, 0.0, a, b, 0.0, 0.0, 0 if i % 2 == 0 else 1)
        for a in at:
            f.bar(edge, edge + 0.45 * size, a, a, -0.035 * size, 0.035 * size, 0)
            v, faces = _letters(f"{a / per:.{n}f}" + (f" {word}" if a == at[-1] or a == 0 else ""), size, font)
            if len(v):
                x = v[:, 0] + 0.75 * size + edge
                pad = 0.22 * size
                f.bar(x.min() - pad, x.max() + pad, a, a, v[:, 1].min() - pad, v[:, 1].max() + pad, 1, up=0.002)
                f.add(x, a, v[:, 1], faces, 0, 0, 0.006)
        t, a = 0.045 * size, 0.42 * size                                                # the dimension line, two arrowheads
        f.bar(-t, t, 0.0, 1.0, -a, a, 0, k=1)
        f.add([0.0, -0.32 * a, 0.32 * a], 0.0, [0.0, -a, -a], [(0, 1, 2)], 0, 1, 0.002)
        f.add([0.0, 0.32 * a, -0.32 * a], 1.0, [0.0, a, a], [(0, 1, 2)], 0, 1, 0.002)
        for v in (0.0, 1.0):
            f.bar(-0.75 * size, 0.75 * size, v, v, -t, t, 0, k=1)
        f.write(ob.data, [white, card])
        ob.data["fr_cut_key"] = key
    thing = things(scene)
    beside = back + 0.5 * ledge
    if thing is not None:
        mine = [q for q in getattr(p, "found", ()) if q[3] == soil.shown_name(thing)]
        if mine:
            beside = 0.5 * (mine[0][0] + mine[0][1])
    before = s.mark_text.strip()
    C._mod(ob, group(), {
        "Line": line, "Ledge": float(ledge), "Length": float(p.whole + s.length if s.window == "WHOLE" else s.length),
        "Staff": bool(s.staff), "Staff At": float(s.staff_at) / 100.0, "Dimension": bool(s.mark),
        "Dimension At": float(s.mark_at) / 100.0, "Thing": thing, "To Thing": thing is not None, "Thing Beside": float(beside),
        "Size": float(size), "Unit": per, "Decimals": 2, "Before": before + " " if before else "", "Word": f" {word}",
        "Font": font, "White": white, "Card": card})
