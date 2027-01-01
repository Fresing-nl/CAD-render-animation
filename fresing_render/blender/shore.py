"""The surf in the scene (task 0842b): the sea of ``surroundings`` drawn with the waves of ``core/shore.py`` where it meets
the user's own terrain. The formulas are ``core/surf.drawn``; this file writes them as nodes and looks after the maps.

**One sea.** The sea object keeps its rings, its waves and its material. While there are maps it gets one more modifier,
"Shore": the rings go where the terrain (and 64 m round it) lies, and a net of points that is fine in the surf and near the
camera takes their place, joined into the same object. Its points are moved by the sea's own waves at the outer edge and by
the shore's inside (``fade``), so there is no step. The material reads what the points carry (``ATTRS``); a point without them
is the open sea, so nothing changes there. No coast = no modifier, the material as it was.

**The maps** (``core/shore.steps``) and the ground lie as two pictures in the cache folder, never in the project;
``shore_maps.py`` makes them in the background. Nothing runs in Python while a film plays.

**Undo.** New maps come after the last undo step, so they may only write into datablocks that are there (task 0810):
``frame`` makes the modifier, the net's object, the node trees and the two images – empty, by a button or in a step of
their own –, ``put_on`` fills them.
"""

from __future__ import annotations

import hashlib
import json
import math
import os

import bpy
import numpy as np

from ..core import shore as Q
from ..core import surf as U
from ..core import wake as W

CACHE = "shore"
MOD = "Shore"
GROUP = "FR_env shore"
VERSION = 2                        # raise it when the nodes change
CELL = 4.0                         # m: the net's cells in deep water; the surf's are half that
NEAR = (240.0, 90.0, 36.0, 12.0)   # m from the camera (a normal lens): the surf's cells in the picture are halved once more
SURF = (0.26, 0.38, 0.44, 0.47)    # … and only this far into the surf (``ground_picture``)
SOFT = 20.0                        # m
LENS = 1.7                         # … the projection's x scale of that lens; a longer one sees as fine further out
FAR = 400.0                        # … at most this far
GROUND_MAX = 1400                  # points along the ground picture's longer side at most
ATTRS = ("fr_sh_a", "fr_sh_f", "fr_sh_p", "fr_sh_n")
SAND_WATER = (0.085, 0.095, 0.070)   # the water's colour over 1 m of sand (stirred up), linear


# ---------------------------------------------------------------------------------------- the formulas as nodes

class N:
    """A socket (or a number) with + - * /: ``core/surf.drawn`` writes its formulas with these."""
    __slots__ = ("b", "s")

    def __init__(self, b, s):
        self.b, self.s = b, s

    def _op(self, op, p, q):
        p, q = (v.s if isinstance(v, N) else float(v) for v in (p, q))
        return N(self.b, self.b.math(op, p, q))

    def __add__(self, o): return self._op("ADD", self, o)
    def __radd__(self, o): return self._op("ADD", o, self)
    def __sub__(self, o): return self._op("SUBTRACT", self, o)
    def __rsub__(self, o): return self._op("SUBTRACT", o, self)
    def __mul__(self, o): return self._op("MULTIPLY", self, o)
    def __rmul__(self, o): return self._op("MULTIPLY", o, self)
    def __truediv__(self, o): return self._op("DIVIDE", self, o)
    def __rtruediv__(self, o): return self._op("DIVIDE", o, self)


class Nodes:
    """``F`` of ``core/surf.drawn`` in a geometry node tree."""

    def __init__(self, b, atlas: U.Atlas, picture):
        self.b, self.atlas, self.picture = b, atlas, picture
        self._uv = None

    def n(self, v):
        return N(self.b, v)

    def _one(self, op, v): return N(self.b, self.b.math(op, v.s))
    def sin(self, v): return self._one("SINE", v)
    def cos(self, v): return self._one("COSINE", v)
    def sqrt(self, v): return self._one("SQRT", v)
    def exp(self, v): return self._one("EXPONENT", v)
    def tanh(self, v): return self._one("TANH", v)
    def log(self, v): return v._op("LOGARITHM", v, math.e)
    def atan2(self, p, q): return p._op("ARCTAN2", p, q)
    def least(self, p, q): return p._op("MINIMUM", p, q)
    def most(self, p, q): return p._op("MAXIMUM", p, q)
    def mod(self, p, q): return p._op("FLOORED_MODULO", p, q)

    def smooth(self, v, a, b):
        a, b = (q.s if isinstance(q, N) else q for q in (a, b))
        return N(self.b, self.b.ramp(v.s, a, b, 0.0, 1.0, smooth=True))

    def noise(self, x, y, z, w, scale, detail=2.0):
        n = self.b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", 0.55)):
            n.inputs[k].default_value = v
        self.b.put(n.inputs["Vector"], self.b.comb(x.s, y.s, z.s if isinstance(z, N) else z))
        self.b.put(n.inputs["W"], float(w))
        return N(self.b, self.b.ramp(n.outputs[0], 0.28, 0.72, -1.0, 1.0))

    def tile(self, i, x, y):
        """The four numbers of tile ``i``; the tiles stand on each other in the picture."""
        b, a = self.b, self.atlas
        ny, nx = a.shape
        if self._uv is None:
            u = b.ramp(x.s, a.x0, a.x0 + (nx - 1) * a.step, 0.5 / nx, (nx - 0.5) / nx)
            v = b.ramp(y.s, a.y0, a.y0 + (ny - 1) * a.step, 0.5, ny - 0.5)
            self._uv = u, v
        high = len(a.tiles) * ny
        t = b.new("GeometryNodeImageTexture", interpolation="Linear", extension="EXTEND")
        t.inputs["Image"].default_value = self.picture
        b.put(t.inputs["Vector"], b.comb(self._uv[0], b.math("DIVIDE", b.math("ADD", self._uv[1], float(i * ny)),
                                                              float(high)), 0.0))
        c = b.sep(t.outputs["Color"])
        return [N(b, c["X"]), N(b, c["Y"]), N(b, c["Z"]), N(b, t.outputs["Alpha"])]

    def rows(self, x, y, t, maps):
        b = self.b
        P = b.comb(x.s, y.s, t.s if isinstance(t, N) else t)
        half = math.pi / 2.0
        total = None
        for g, rows in self.atlas.long:
            if not rows:
                continue
            d, K, tau, turn = maps[g]
            M = b.comb(d.s, tau.s, turn.s)
            own = (0.0, 0.0, 0.0)                    # (E, C, 0) of the group
            for a, kx, ky, om, ph, dw, da in rows:
                own = _call(b, _row_group(), P, M, (kx, ky, -om), (1.0, dw, da), (ph, ph + half, 0.0), (a, a, 0.0), own)[0]
            own = b.vec("SCALE", own, scale=K.s)
            total = own if total is None else b.vec("ADD", total, own)
        if total is None:
            return N(b, b.math("ADD", 0.0, 0.0)), N(b, b.math("ADD", 0.0, 0.0))
        out = b.sep(total)
        return N(b, out["X"]), N(b, out["Y"])


# ---------------------------------------------------------------------------------------- the pictures

def cache_dir() -> str:
    from .ops_import import cache_root
    return os.path.join(cache_root(), CACHE)


def _wider(m: Q.Maps, t, beyond, h, x0: float, st: float) -> tuple:
    """(heights, x0) of a coast that goes on to the left and right of the terrain (``maker_coast``), as far as the maps."""
    ny, nx = h.shape
    left = max(0, int(math.ceil((x0 - m.x0) / st)))
    right = max(0, int(math.ceil((m.x0 + (m.fade.shape[1] - 1) * m.step - x0 - (nx - 1) * st) / st)))
    ys = t.origin[1] + np.arange(ny) * st

    def side(i):
        X, Y = np.meshgrid(x0 + i * st, ys)
        return beyond(X.ravel(), Y.ravel()).reshape(X.shape)
    return np.hstack([side(np.arange(-left, 0)), h, side(nx + np.arange(right))]), x0 - left * st


def ground_picture(t, level: float, m: Q.Maps, beyond=None) -> dict:
    """The ground as the net reads it: ``a`` [y, x, 4] = (metres above the still level, how far into the surf and the wet
    beach: 0.5 at their edge, 0 ``SOFT`` m outside and 1 as far inside, 0, 1). ``beyond``: heights (x, y) of a coast that
    goes on past the terrain's sides."""
    ny, nx = t.shape
    f = max(1, int(math.ceil(max(nx, ny) / GROUND_MAX)))
    h, st, x0 = np.asarray(t.h, float)[::f, ::f], t.step * f, float(t.origin[0])
    if beyond is not None:
        h, x0 = _wider(m, t, beyond, h, x0, st)
    h = h - level
    gy, gx = h.shape
    X, Y = np.meshgrid(x0 + np.arange(gx) * st, t.origin[1] + np.arange(gy) * st)
    top = float(np.max(m.r2)) + 0.8
    hs = m.read(m.hs, X, Y)
    surf = (h < top) & ((m.read(m.white, X, Y) > 0.04) | (hs > 0.35 * np.maximum(-h, 0.0))) & (h > -14.0)

    def wide(a, metres):
        r = max(1, int(round(metres / st)))
        return Q._box(a.astype(float), r) > 1e-6
    a = np.zeros((gy, gx, 4), np.float32)
    a[..., 0], a[..., 1], a[..., 3] = h, Q._box(wide(surf, 12.0).astype(float), max(1, int(round(SOFT / st)))), 1.0
    return {"a": a, "x0": x0, "y0": float(t.origin[1]), "step": st, "top": top}


def _picture(layer: str, path: str = "") -> bpy.types.Image:
    """The image of one picture: the same two datablocks for every map (its path says which)."""
    im = next((i for i in bpy.data.images if i.library is None and i.get("fr_shore_map") == layer), None)
    if im is None:
        im = bpy.data.images.new(f"FR shore {layer}", 4, 4, alpha=True, float_buffer=True)
        im["fr_shore_map"] = layer
    if path and (im.source != "FILE" or os.path.normcase(bpy.path.abspath(im.filepath)) != os.path.normcase(path)
                 or not im.has_data):
        im.source = "FILE"
        im.filepath = path
        im.reload()
    if im.colorspace_settings.name != "Non-Color":
        im.colorspace_settings.name = "Non-Color"
    if im.alpha_mode != "CHANNEL_PACKED":
        im.alpha_mode = "CHANNEL_PACKED"
    if im.use_half_precision:
        im.use_half_precision = False
    return im


def write(m: Q.Maps, t, level: float, folder: str, beyond=None) -> dict:
    """The two pictures in ``folder``; returns what the nodes need to know (``info``). No bpy: any thread."""
    at = U.pack(m)
    gr = ground_picture(t, level, m, beyond)
    os.makedirs(folder, exist_ok=True)
    own = hashlib.sha1(gr["a"].tobytes()).hexdigest()[:8]         # (the maps' key leaves out what the waves never feel)
    n, ny, nx, four = at.tiles.shape
    files, new = {}, False
    for name, a in (("waves", at.tiles.reshape(n * ny, nx, four)), ("ground", gr["a"])):
        path = files[name] = os.path.join(folder, f"{m.key}_{U.VERSION}{'_' + own if name == 'ground' else ''}_{name}.exr")
        if os.path.isfile(path):
            os.utime(path)
        else:
            W._swap_in(path, W.exr_bytes(a))
            new = True
    r = m.rows
    rows = [tuple(float(v[i]) for v in (r.amp, r.dx, r.dy, r.k, r.phase, r.omega)) for i in range(len(r))]
    return {"atlas": at, "ground": gr, "files": files, "rows": rows, "maps": m, "stamp": f"{m.key} {U.VERSION} {own}",
            "new": new}


# ---------------------------------------------------------------------------------------- the net and its nodes

def _sample(b, img, x, y, x0, y0, step, nx, ny):
    t = b.new("GeometryNodeImageTexture", interpolation="Linear", extension="EXTEND")
    t.inputs["Image"].default_value = img
    u = b.ramp(x, x0, x0 + (nx - 1) * step, 0.5 / nx, (nx - 0.5) / nx)
    v = b.ramp(y, y0, y0 + (ny - 1) * step, 0.5 / ny, (ny - 0.5) / ny)
    b.put(t.inputs["Vector"], b.comb(u, v, 0.0))
    return b.sep(t.outputs["Color"])


def _delete(b, geo, pick, domain="FACE"):
    n = b.new("GeometryNodeDeleteGeometry", domain=domain, mode="ALL")
    b.put(n.inputs["Geometry"], geo)
    b.put(n.inputs["Selection"], pick)
    return n.outputs[0]


def _store(b, geo, name, kind, value):
    st = b.new("GeometryNodeStoreNamedAttribute", data_type=kind, domain="POINT")
    b.put(st.inputs["Geometry"], geo)
    b.put(st.inputs["Name"], name)
    b.put(st.inputs["Value"], value)
    return st.outputs[0]


def _border(b, geo, cell: float, x0: float, y0: float):
    """Marks (``fr_odd``) the points on the border of ``geo`` that its coarser neighbour, with cells of ``cell`` m, does not
    have: ``_stitch`` puts them on the neighbour's straight edge, so there is no crack and no step."""
    en = b.new("GeometryNodeInputMeshEdgeNeighbors")
    edge = b.new("GeometryNodeFieldOnDomain", data_type="BOOLEAN", domain="EDGE")
    b.put(edge.inputs[0], b.math("COMPARE", en.outputs[0], 1.0, 0.1))
    p = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
    odd = None
    for v, o in ((p["X"], x0), (p["Y"], y0)):
        f = b.math("FLOORED_MODULO", b.math("DIVIDE", b.math("SUBTRACT", v, o), cell), 1.0)
        f = b.math("COMPARE", f, 0.5, 0.2)
        odd = f if odd is None else b.math("MAXIMUM", odd, f)
    return _store(b, geo, "fr_odd", "FLOAT", b.math("MULTIPLY", odd, edge.outputs[0]))


def _place(b, geo, position, pick=None):
    n = b.new("GeometryNodeSetPosition")
    b.put(n.inputs["Geometry"], geo)
    if pick is not None:
        b.put(n.inputs["Selection"], pick)
    b.put(n.inputs["Position"], position)
    return n.outputs[0]


def _stitch(b, geo):
    """The points ``_border`` marked, halfway between the two beside them on the border."""
    en = b.new("GeometryNodeInputMeshEdgeNeighbors")
    ends = b.new("GeometryNodeInputMeshEdgeVertices")
    both = b.vec("ADD", ends.outputs["Position 1"], ends.outputs["Position 2"])
    inner = b.math("GREATER_THAN", en.outputs[0], 1.5)                  # the border's own two edges come first
    total = None
    for i in (0, 1):
        ev = b.new("GeometryNodeEdgesOfVertex")
        b.put(ev.inputs["Weights"], inner)
        ev.inputs["Sort Index"].default_value = i
        at = b.new("GeometryNodeFieldAtIndex", data_type="FLOAT_VECTOR", domain="EDGE")
        b.put(at.inputs["Index"], ev.outputs["Edge Index"])
        b.put(at.inputs["Value"], both)
        total = at.outputs[0] if total is None else b.vec("ADD", total, at.outputs[0])
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    return _place(b, geo, b.vec("SUBTRACT", b.vec("SCALE", total, scale=0.5), pos),
                  b.math("GREATER_THAN", _named(b, "fr_odd"), 0.5))


def _capture(b, geo, values) -> tuple:
    """(geometry, the values kept on its points): vectors."""
    n = b.new("GeometryNodeCaptureAttribute")
    names = [f"v{i}" for i in range(len(values))]
    if [it.name for it in n.capture_items] != names:
        n.capture_items.clear()
        for name in names:
            n.capture_items.new("VECTOR", name)
    b.put(n.inputs["Geometry"], geo)
    for name, v in zip(names, values):
        b.put(n.inputs[name], v)
    return n.outputs["Geometry"], [n.outputs[name] for name in names]


def _halve(b, geo, times: int):
    n = b.new("GeometryNodeSubdivideMesh")
    b.put(n.inputs["Mesh"], geo)
    n.inputs["Level"].default_value = times
    return n.outputs[0]


def _join(b, *geos):
    j = b.new("GeometryNodeJoinGeometry")
    for g in geos:
        b.nt.links.new(g, j.inputs[0])
    return j.outputs[0]


def rect(info) -> tuple:
    a = info["atlas"]
    ny, nx = a.shape
    return a.x0, a.y0, a.x0 + (nx - 1) * a.step, a.y0 + (ny - 1) * a.step


def _inside(b, p, gr):
    """1 on the ground, 0 past its sides."""
    gy, gx = gr["a"].shape[:2]
    hx, hy = (gx - 1) * gr["step"] / 2, (gy - 1) * gr["step"] / 2
    return b.math("MULTIPLY", b.math("COMPARE", p["X"], gr["x0"] + hx, hx), b.math("COMPARE", p["Y"], gr["y0"] + hy, hy))


def _surf(b, p, c, gr):
    """How far into the surf (``ground_picture``), going out over 60 m past the ground's sides."""
    gy, gx = gr["a"].shape[:2]
    hx, hy = (gx - 1) * gr["step"] / 2, (gy - 1) * gr["step"] / 2
    out = b.math("MAXIMUM", b.math("SUBTRACT", b.math("ABSOLUTE", b.math("SUBTRACT", p["X"], gr["x0"] + hx)), hx),
                 b.math("SUBTRACT", b.math("ABSOLUTE", b.math("SUBTRACT", p["Y"], gr["y0"] + hy)), hy))
    return b.math("MULTIPLY", c["Y"], b.ramp(out, 0.0, 3.0 * SOFT, 1.0, 0.0))


def _flat_net(b, info, img):
    """The still net over the maps, on the water's level: (cells of ``CELL`` m, half of that in the surf); none where the
    ground is dry for good."""
    x0, y0, x1, y1 = rect(info)
    nx, ny = max(2, int(round((x1 - x0) / CELL)) + 1), max(2, int(round((y1 - y0) / CELL)) + 1)
    g = b.new("GeometryNodeMeshGrid")
    for k, v in (("Size X", x1 - x0), ("Size Y", y1 - y0)):
        g.inputs[k].default_value = v
    g.inputs["Vertices X"].default_value, g.inputs["Vertices Y"].default_value = nx, ny
    mv = b.new("GeometryNodeTransform")
    b.put(mv.inputs["Geometry"], g.outputs[0])
    mv.inputs["Translation"].default_value = ((x0 + x1) / 2, (y0 + y1) / 2, 0.0)
    gr = info["ground"]
    gy, gx = gr["a"].shape[:2]

    p = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
    c = _sample(b, img, p["X"], p["Y"], gr["x0"], gr["y0"], gr["step"], gx, gy)
    wet = _delete(b, mv.outputs[0], b.math("GREATER_THAN", b.math("MULTIPLY", c["X"], _inside(b, p, gr)), gr["top"] + 0.8))
    surf = b.math("GREATER_THAN", _surf(b, p, c, gr), 0.02)
    fine = _halve(b, _delete(b, wet, b.math("SUBTRACT", 1.0, surf)), 1)
    return _delete(b, wet, surf), _border(b, fine, CELL, x0, y0)


def net_group(info) -> bpy.types.NodeTree:
    """The still net's own tree (on an object of its own: worked out once, not at every frame). ``fr_fine`` = 1 on the
    surf's part."""
    from . import surroundings as S
    ng = _group("net")
    img = _picture("ground", info["files"]["ground"])

    def build(nt):
        b = S._NB(nt)
        b.new("NodeGroupInput")
        gout = b.new("NodeGroupOutput")
        coarse, fine = _flat_net(b, info, img)
        geo = _join(b, coarse, _store(b, fine, "fr_fine", "FLOAT", 1.0))
        gr = info["ground"]
        gy, gx = gr["a"].shape[:2]
        p = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
        c = _sample(b, img, p["X"], p["Y"], gr["x0"], gr["y0"], gr["step"], gx, gy)
        # past the ground's sides there is water, whatever the ground was
        bed = b.math("MINIMUM", c["X"], b.math("MULTIPLY_ADD", _inside(b, p, gr), 1e4, -1.5))
        geo = _store(b, geo, "fr_bed", "FLOAT", bed)
        geo = _store(b, geo, "fr_surf", "FLOAT", _surf(b, p, c, gr))
        at = info["atlas"]
        x0, y0, _x1, _y1 = rect(info)
        n, ny, nx = at.tiles.shape[:3]
        f = _sample(b, _picture("waves", info["files"]["waves"]), p["X"], p["Y"], x0, y0 - at.groups * ny * at.step, at.step,
                    nx, n * ny)
        b.put(gout.inputs[0], _store(b, geo, "fr_fade", "FLOAT", f["X"]))
    S._build_tree(ng, ng, build)
    return ng


def _group(kind: str, ins=(("Geometry", "Geometry"),), outs=(("Geometry", "Geometry"),)) -> bpy.types.NodeTree:
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_shore_tree") == kind), None)
    if ng is None:
        ng = bpy.data.node_groups.new(f"{GROUP} {kind}", "GeometryNodeTree")
        ng["fr_shore_tree"] = kind
        for way, socks in (("INPUT", ins), ("OUTPUT", outs)):
            for name, sort in socks:
                ng.interface.new_socket(name, in_out=way, socket_type=f"NodeSocket{sort}")
    return ng


def _call(b, group, *values):
    """The outputs of ``group`` called with ``values``. (Small trees called many times: Blender takes the longer over a
    new node the more its tree has – one tree with everything took 40 s.)"""
    g = b.new("GeometryNodeGroup")
    g.node_tree = group
    for i, v in enumerate(values):
        b.put(g.inputs[i], v)
    return list(g.outputs)


def _tree(kind: str, ins, outs, body) -> bpy.types.NodeTree:
    """The group ``kind`` whose ``body(b, inputs)`` gives its outputs."""
    from . import surroundings as S
    ng = _group(kind, ins, outs)

    def build(nt):
        b = S._NB(nt)
        gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
        for i, v in enumerate(body(b, gin.outputs)):
            b.put(gout.inputs[i], v)
    S._build_tree(ng, ng, build)
    return ng


SUM = ([(n, "Float") for n in "XYT"], [(n, "Float") for n in ("Height", "Push X", "Push Y")])
WAVE = ([(n, "Float") for n in ("X", "Y", "T", "Bed")], [("Offset", "Vector"), ("Short", "Float")] + [
    (n, "Vector") for n in "ABC"])


def _row_group() -> bpy.types.NodeTree:
    """One of the sea's rows added to a sum: + A sin(P . K + M . D + Phase)."""
    names = ("P", "M", "K", "D", "Phase", "A", "Sum")
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_shore_tree") == "row"), None)
    if ng is not None and len(ng.nodes):
        return ng
    return _tree("row", [(n, "Vector") for n in names], [("Sum", "Vector")], lambda b, i: [b.vec(
        "MULTIPLY_ADD", b.vec("SINE", b.vec("ADD", b.math("ADD", b.vec("DOT_PRODUCT", i[0], i[2]), b.vec(
            "DOT_PRODUCT", i[1], i[3])), i[4])), i[5], i[6])])


def _named(b, name, kind="FLOAT"):
    n = b.new("GeometryNodeInputNamedAttribute", data_type=kind)
    n.inputs[0].default_value = name
    return n.outputs[0]


class _Eye:
    """The scene camera in a geometry node tree: what is in its picture, how far, how strong its lens is."""

    def __init__(self, b):
        self.b = b
        cam = b.new("GeometryNodeInputActiveCamera").outputs[0]
        info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
        b.put(info.inputs["Object"], cam)
        ci = b.new("GeometryNodeCameraInfo")
        b.put(ci.inputs[0], cam)
        inv = b.new("FunctionNodeInvertMatrix")
        b.put(inv.inputs[0], info.outputs["Transform"])
        self.at, self.inv, self.proj = info.outputs["Location"], inv.outputs[0], ci.outputs["Projection Matrix"]
        self.has = b.math("GREATER_THAN", ci.outputs["Clip End"], 0.0)
        pm = b.new("FunctionNodeSeparateMatrix")
        b.put(pm.inputs[0], self.proj)
        self.m = pm.outputs                                   # column after column
        self.px, self.py = (b.math("ABSOLUTE", pm.outputs[i]) for i in (0, 5))
        self.zoom = b.math("MINIMUM", b.math("MAXIMUM", b.math("DIVIDE", self.px, LENS), 0.7), 4.0)

    def near(self, metres: float, reach: float):
        """1 where a point lies nearer than ``metres`` (more with a long lens) and within ``reach`` m of the picture."""
        b = self.b
        pos = b.new("GeometryNodeInputPosition").outputs[0]
        tp = b.new("FunctionNodeTransformPoint")
        b.put(tp.inputs["Vector"], pos)
        b.put(tp.inputs["Transform"], self.inv)
        pc = tp.outputs[0]
        pc = b.sep(pc)
        z = pc["Z"]

        def row(i):                                    # one row of the projection (perspective, ortho, shifted)
            v = b.math("MULTIPLY_ADD", z, self.m[8 + i], self.m[12 + i])
            return b.math("MULTIPLY_ADD", pc["XY"[i]], self.m[5 * i], v) if i < 2 else v
        w = b.math("MAXIMUM", row(3), 0.0)
        out = b.math("MULTIPLY", self.has, b.math("LESS_THAN", z, reach))
        for i, p in ((0, self.px), (1, self.py)):
            out = b.math("MULTIPLY", out, b.math("LESS_THAN", b.math("ABSOLUTE", row(i)), b.math("MULTIPLY_ADD", p, reach, w)))
        far = b.math("ADD", b.math("MINIMUM", b.math("MULTIPLY", self.zoom, metres), FAR), reach)
        return b.math("MULTIPLY", out, b.math("LESS_THAN", b.vec("DISTANCE", pos, self.at), far))


def _wave_group(at, img) -> bpy.types.NodeTree:
    """``core/surf.drawn`` as a group: what the points of the net carry."""
    def body(b, i):
        F = Nodes(b, at, img)
        d = U.drawn(F, at, N(b, i[0]), N(b, i[1]), N(b, i[2]), N(b, i[3]))
        less = F.smooth(d["deep"], 0.05, 1.2) * d["short"]
        return [b.comb(d["dx"].s, d["dy"].s, d["z"].s), less.s, b.comb(d["fade"].s, (1.0 - less).s, d["deep"].s),
                b.comb(d["roller"].s, d["trail"].s, d["on"].s), b.comb(d["ahead"].s, d["along"].s, d["brk"].s)]
    return _tree("wave", *WAVE, body)


def _sum_group(kind: str, rows, sea: dict) -> bpy.types.NodeTree:
    """``surroundings._surface_sum`` of ``rows`` as a group: "open" = the sea as the rings draw it, "short" = the maps'
    short rows alone. (Not the sea's own group: these are filled after the last undo step, that one is the sea's.)"""
    from . import surroundings as S

    def body(b, i):
        h, px, py = S._surface_sum(b, i[0], i[1], i[2], rows, sea["near"], sea["chop"])
        return [h, px if px is not None else 0.0, py if py is not None else 0.0]
    return _tree(kind, *SUM, body)


def _moved(b, geo, trees, t, sea: dict):
    """The net ``geo`` as the water at time ``t``, with what the material reads (``ATTRS``)."""
    from . import surroundings as S
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    xyz = b.sep(pos)
    x, y = xyz["X"], xyz["Y"]

    def surface(group):
        h, px, py = _call(b, group, x, y, t)
        if sea["fine"]:                                     # the detail tiles
            h, px, py = S._fine_geometry(b, x, y, h, px, py, sea["fine"], sea["moving"])
        return b.comb(px, py, h)
    wave, short_rows, open_rows = trees
    long, less, a, f, q = _call(b, wave, x, y, t, _named(b, "fr_bed"))
    # (all in ONE node: Blender works the waves out once for all of them, not once for each)
    values = [long, b.vec("SCALE", surface(short_rows), scale=less), a, f, q, pos]
    geo, (long, short, a, f, q, rest_at) = _capture(b, geo, values)
    # the long waves' own surface first: its normals are the material's (the short ones it works out itself)
    geo, (normal,) = _capture(b, _place(b, geo, b.vec("ADD", rest_at, long)), (
        b.new("GeometryNodeInputNormal").outputs[0],))
    whole = b.vec("ADD", rest_at, b.vec("ADD", long, short))
    # at the net's rim the open sea takes over, as the rings beside it draw it (worked out there only)
    fade = b.sep(a)["X"]
    rim = b.math("LESS_THAN", fade, 0.9999)
    geo = _place(b, geo, whole, b.math("SUBTRACT", 1.0, rim))
    pos = rest_at
    xyz = b.sep(pos)
    x, y = xyz["X"], xyz["Y"]
    geo = _place(b, geo, b.vec("ADD", b.vec("SCALE", b.vec("ADD", rest_at, surface(open_rows)), scale=b.math(
        "SUBTRACT", 1.0, fade)), b.vec("SCALE", whole, scale=fade)), rim)
    geo = _stitch(b, geo)
    for name, v in zip(ATTRS, (a, f, q, normal)):
        geo = _store(b, geo, name, "FLOAT_VECTOR", v)
    geo = _store(b, geo, "fr_rest", "FLOAT_VECTOR", rest_at)
    geo = _store(b, geo, "fr_pushed", "FLOAT", 1.0)
    return _store(b, geo, "fr_shore", "FLOAT", 1.0)


def sea_group(info, net_ob, mat, sea: dict) -> bpy.types.NodeTree:
    """The sea object's modifier "Shore". ``sea``: rows, near, chop, moving, fine (as the sea was built with)."""
    from . import surroundings as S
    ng = _group("sea")
    img = _picture("waves", info["files"]["waves"])
    x0, y0, x1, y1 = rect(info)
    trees = (_wave_group(info["atlas"], img), _sum_group("short", [info["rows"][i] for i in info["atlas"].short], sea),
             _sum_group("open", sea["rows"], sea))

    def build(nt):
        b = S._NB(nt)
        gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
        # the rings: not where the net lies (a face that reaches over its edge stays: the material cuts it)
        p = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
        inside = b.math("MULTIPLY", b.math("COMPARE", p["X"], (x0 + x1) / 2, (x1 - x0) / 2 - 1.0),
                        b.math("COMPARE", p["Y"], (y0 + y1) / 2, (y1 - y0) / 2 - 1.0))
        every = b.new("GeometryNodeFieldOnDomain", data_type="BOOLEAN", domain="POINT")      # (all corners of a face)
        b.put(every.inputs[0], b.math("GREATER_THAN", inside, 0.999))
        rings = _delete(b, gin.outputs[0], every.outputs[0])
        ob = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
        ob.inputs["Object"].default_value = net_ob
        geo = ob.outputs["Geometry"]
        eye = _Eye(b)
        fine = b.math("GREATER_THAN", _named(b, "fr_fine"), 0.5)
        parts = [_delete(b, geo, fine)]
        rest = _delete(b, geo, b.math("SUBTRACT", 1.0, fine))
        cell = CELL / 2.0                     # each fineness reaches a little further than the next, so no two that
        reach = [0.0] * (len(NEAR) + 1)       # touch are more than one step apart
        for i in range(len(NEAR) - 1, -1, -1):
            reach[i] = reach[i + 1] + (3.0 * cell / 2 ** (i + 1) if i + 1 < len(NEAR) else 0.0)
        for i, near in enumerate(NEAR):
            pick = b.math("MULTIPLY", eye.near(near, 2.0 * reach[i]), b.math("GREATER_THAN", _named(b, "fr_surf"), SURF[i]))
            parts.append(_delete(b, rest, pick))
            rest = _border(b, _halve(b, _delete(b, rest, b.math("SUBTRACT", 1.0, pick)), 1), cell, x0, y0)
            cell /= 2.0
        weld = b.new("GeometryNodeMergeByDistance")
        b.put(weld.inputs["Geometry"], _join(b, *parts, rest))
        en = b.new("GeometryNodeInputMeshEdgeNeighbors")
        edge = b.new("GeometryNodeFieldOnDomain", data_type="BOOLEAN", domain="EDGE")
        b.put(edge.inputs[0], b.math("COMPARE", en.outputs[0], 1.0, 0.1))
        b.put(weld.inputs["Selection"], edge.outputs[0])
        weld.inputs["Distance"].default_value = 0.002
        net = _moved(b, weld.outputs[0], trees, S._scene_seconds(b, sea["moving"]), sea)
        sm = b.new("GeometryNodeSetShadeSmooth")
        b.put(sm.inputs[0], net)
        look = b.new("GeometryNodeSetMaterial")
        b.put(look.inputs["Geometry"], sm.outputs[0])
        look.inputs["Material"].default_value = mat
        b.put(gout.inputs[0], _join(b, rings, look.outputs[0]))
    S._build_tree(ng, ng, build)
    return ng


# ---------------------------------------------------------------------------------------- the material

class Shade:
    """What the shore adds to the water's shader (``surroundings._water_shader``). ``about``: {"rect", "short"}."""

    def __init__(self, b, about: dict, rows):
        self.b, self.about = b, about
        self.short = set(about["short"])
        if len(rows) != about["n"]:                      # (the sea was changed: the maps on show are the old sea's)
            self.short = {i for i, r in enumerate(rows) if 2.0 * math.pi / r[3] < Q.L_MIN}

        def attr(name, out="Vector"):
            return b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name).outputs[out]
        a, f, p = (b.sep(attr(n)) for n in ATTRS[:3])
        self.here = attr("fr_shore", "Fac")
        self.fade, self.deep = a["X"], a["Z"]
        self.rim = b.math("MULTIPLY", self.here, a["X"])          # goes out where the open sea takes over
        self.keep = b.math("SUBTRACT", 1.0, b.math("MULTIPLY", a["X"], a["Y"]))        # of the short waves
        self.open = b.math("SUBTRACT", 1.0, a["X"])
        self.roller, self.trail, self.on = f["X"], f["Y"], f["Z"]
        self.ahead, self.along, self.brk = p["X"], p["Y"], p["Z"]
        self.normal_at = attr(ATTRS[3])

    def slope(self, i: int, fade):
        """Row ``i``'s share of the slopes worked out per pixel: the long waves' are the net's own on the shore."""
        return self.b.math("MULTIPLY", fade, self.keep if i in self.short else self.open)

    def normal(self, normal):
        """``normal`` (of the rows' slopes) leaned as the net leans."""
        b = self.b
        n = b.sep(self.normal_at)
        up = b.math("MAXIMUM", n["Z"], 0.12)
        lean = b.comb(b.math("DIVIDE", n["X"], up), b.math("DIVIDE", n["Y"], up), 0.0)
        flat = b.vec("DIVIDE", normal, b.comb(*[b.math("MAXIMUM", b.sep(normal)["Z"], 0.05)] * 3))
        return b.vec("NORMALIZE", b.vec("ADD", flat, b.vec("SCALE", lean, scale=self.fade)))

    def _noise(self, vec, scale, detail, w, rough=0.6):
        n = self.b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            n.inputs[k].default_value = v
        self.b.put(n.inputs["Vector"], vec)
        self.b.put(n.inputs["W"], w)
        return n.outputs[0]

    def foam(self, co, time):
        """White water 0 … 1 in the picture: the boiling front, the net of foam it leaves, the rim on the sand."""
        b = self.b
        if self.about.get("calm"):
            self.thick = self.lumps = none = b.math("MULTIPLY", self.rim, 0.0)
            return none
        roll = self._noise(b.comb(b.math("MULTIPLY", self.ahead, 0.7), self.along, 0.0), 1.1, 5.0,
                           b.math("MULTIPLY", time, 0.9))
        front = b.ramp(b.math("MULTIPLY_ADD", b.math("SUBTRACT", roll, 0.5), 1.5, self.roller), 0.22, 0.55, smooth=True)
        # only where a wave rolls: ``ahead`` jumps in the trough between two waves, and there the grain alone drew thin lines
        front = b.math("MULTIPLY", front, b.ramp(self.roller, 0.0, 0.12))
        cells = self._noise(co, 0.55, 3.0, b.math("MULTIPLY", time, 0.05))
        web = b.math("SUBTRACT", 1.0, b.math("MULTIPLY", b.math("ABSOLUTE", b.math("SUBTRACT", self._noise(
            co, 1.5, 4.0, b.math("MULTIPLY", time, 0.12)), 0.5)), 6.0))          # 1 on the threads of the net
        holes = self._noise(co, 7.0, 3.0, b.math("MULTIPLY", time, 0.2))             # small bubbles and holes
        lace = b.acc(b.math("MULTIPLY_ADD", web, 0.45, b.math("MULTIPLY", cells, 0.6)), b.math("SUBTRACT", holes, 0.3), 0.6)
        need = b.ramp(self.trail, 0.0, 1.0, 1.10, 0.30)
        left = b.math("MULTIPLY", b.ramp(lace, need, b.math("ADD", need, 0.28), smooth=True),
                      b.ramp(self.trail, 0.02, 0.6, 0.0, 0.85))
        self.thick = b.math("MAXIMUM", front, b.ramp(lace, 0.3, 0.95, 0.0, 0.8))      # 1 = thick white foam
        self.lumps = b.math("MULTIPLY_ADD", front, roll, b.math("MULTIPLY", left, b.math("MULTIPLY", lace, 0.35)))
        rim = b.math("MULTIPLY", b.ramp(self.deep, 0.008, 0.035, 0.9, 0.0), b.ramp(self.on, 0.5, 0.95))
        rim = b.math("MULTIPLY", rim, b.ramp(lace, 0.45, 0.75, 0.05, 1.0))
        # not where the ground is dry: nobody saw it under the sand, until a slot was dug there deeper than the sea's level
        rim = b.math("MULTIPLY", rim, b.ramp(self.deep, -0.12, -0.05))
        return b.math("MULTIPLY", b.math("MAXIMUM", b.math("MAXIMUM", front, left), rim), self.rim)

    def _mix(self, fac, a, c):
        n = self.b.new("ShaderNodeMix", data_type="RGBA")
        for i, v in ((0, fac), (6, a), (7, c)):                 # 0 factor, 6 and 7 the colours
            self.b.put(n.inputs[i], (*v[:3], 1.0) if isinstance(v, tuple) else v)
        return n.outputs[2]

    def white(self, foam):
        """Foam's colour: a thin film lets the water through, thick foam is white."""
        return self._mix(self.b.math("MULTIPLY", self.here, self.b.math("SUBTRACT", 1.0, self.thick)), foam,
                         tuple(c * f for c, f in zip(foam, (0.52, 0.56, 0.56))))

    def lumpy(self, normal):
        """The foam stands up a little: it has a light and a dark side."""
        b = self.b
        n = b.new("ShaderNodeBump")
        n.inputs["Distance"].default_value = 0.16
        b.put(n.inputs["Strength"], b.math("MULTIPLY", self.here, 0.8))
        b.put(n.inputs["Height"], self.lumps)
        b.put(n.inputs["Normal"], normal)
        return n.outputs["Normal"]

    def colour(self, col, glow):
        """The water's colour: stirred-up sand where it is shallow, light through a wave that stands up."""
        b = self.b
        n = b.sep(self.normal_at)
        steep = b.math("MULTIPLY", b.ramp(n["Z"], 0.96, 0.6, 0.0, 0.55, smooth=True), self.fade)
        col = self._mix(b.math("MULTIPLY", self.rim, b.math("EXPONENT", b.math("DIVIDE", self.deep, -1.6))), col, SAND_WATER)
        return self._mix(steep, col, glow)

    def clear(self, shader, foam):
        """See-through: the thin sheet on the sand, and the open sea's far rings where the net lies."""
        b = self.b
        x0, y0, x1, y1 = self.about["rect"]
        p = b.sep(b.new("ShaderNodeTexCoord").outputs["Object"])
        inside = b.math("MULTIPLY", b.math("COMPARE", p["X"], (x0 + x1) / 2, (x1 - x0) / 2 - 1.0),
                        b.math("COMPARE", p["Y"], (y0 + y1) / 2, (y1 - y0) / 2 - 1.0))
        rings = b.math("MULTIPLY", inside, b.math("LESS_THAN", self.here, 0.5))
        thin = b.math("MULTIPLY", self.here, b.math("EXPONENT", b.math("DIVIDE", b.math("MAXIMUM", self.deep, 0.0), -0.09)))
        thin = b.math("MULTIPLY", thin, b.math("SUBTRACT", 1.0, foam))
        mix = b.new("ShaderNodeMixShader")
        b.put(mix.inputs["Fac"], b.math("MAXIMUM", rings, thin))
        b.put(mix.inputs[1], shader)
        b.put(mix.inputs[2], b.new("ShaderNodeBsdfTransparent").outputs[0])
        return mix.outputs[0]


# ---------------------------------------------------------------------------------------- putting it on the sea

INFO: dict = {}                    # scene name -> what ``write`` gave for the maps shown
SEA: dict = {}                     # scene name -> what the sea was last built with (``put_on``)
STAMP = "fr_shore"                 # on the sea: which maps its trees were filled with
_LIVE = [False]                    # new maps are being put on after the last undo step: no new datablock


def net_of(scene):
    from . import surroundings as S
    return next((o for o in S._objects(scene) if o.get(S.TAG) == "shore_net"), None)


def sea_of(scene):
    from . import surroundings as S
    return next((o for o in S._objects(scene) if o.get(S.TAG) == "sea"), None)


def place(scene) -> tuple:
    """Where the sea's own (0, 0) lies in the world (x, y): under the machine's middle. The shore's maps, their pictures and
    the drawn waves all count from there (``shore_maps.Job``); the ground counts from the world's. From the parent chain:
    a sea made a moment ago has no world matrix yet."""
    from . import surroundings as S
    ob, root = sea_of(scene), S.root_object()
    if ob is None:
        return 0.0, 0.0
    m = ob.matrix_basis
    if ob.parent is not None and ob.parent == root:
        m = root.matrix_basis @ ob.matrix_parent_inverse @ m
    return round(float(m.translation.x), 4), round(float(m.translation.y), 4)


def framed(scene) -> bool:
    """Is everything there that ``put_on`` writes into?"""
    ob = sea_of(scene)
    return ob is not None and ob.modifiers.get(MOD) is not None and net_of(scene) is not None and {
        g.get("fr_shore_tree") for g in bpy.data.node_groups if g.library is None} >= set(TREES) and {
        i.get("fr_shore_map") for i in bpy.data.images if i.library is None} >= {"waves", "ground"}


TREES = ("net", "sea", "wave", "row", "short", "open")


def frame(scene, sea_ob, col, root) -> None:
    """The datablocks the shore is drawn with, still empty and switched off."""
    from . import surroundings as S
    for kind in ("net", "sea"):
        _group(kind)
    _group("wave", *WAVE)
    _row_group()
    for kind in ("short", "open"):
        _group(kind, *SUM)
    for layer in ("waves", "ground"):
        _picture(layer)
    if net_of(scene) is None:
        net = S._new_object("FR Sea: shore", bpy.data.meshes.new("FR Sea: shore"), "shore_net", col, root)
        net.hide_render = net.hide_viewport = True
        net.modifiers.new("Net", "NODES").node_group = _group("net")
    if sea_ob.modifiers.get(MOD) is None:
        mod = sea_ob.modifiers.new(MOD, "NODES")
        mod.node_group = _group("sea")
        mod.show_viewport = mod.show_render = False


def fill(scene):
    """The still empty trees of a new shore filled one after the other, a generator: ``put_on`` in one go took 3 s of the
    user's time. The modifier is off meanwhile."""
    info, sea = INFO.get(scene.name), SEA.get(scene.name)
    if info is None or sea is None or not framed(scene) or len(_group("sea").nodes):
        return
    img = _picture("waves", info["files"]["waves"])
    for make in (lambda: net_group(info), lambda: _wave_group(info["atlas"], img),
                 lambda: _sum_group("short", [info["rows"][i] for i in info["atlas"].short], sea),
                 lambda: _sum_group("open", sea["rows"], sea)):
        make()
        yield


def about(scene) -> str:
    """What the water's material needs to know, as text; "" = no shore drawn."""
    from . import shore_maps
    info = INFO.get(scene.name)
    if not shore_maps.coast(scene):
        return ""
    if info is None:                       # (a project just opened: what its material has)
        ob = sea_of(scene)
        mat = ob.data.materials[0] if ob is not None and ob.data.materials else None
        return str(mat.get("fr_shore", "")) if mat is not None else ""
    return json.dumps({"v": VERSION, "rect": [round(v, 3) for v in rect(info)], "short": info["atlas"].short,
                       "n": len(info["rows"]), **({"calm": 1} if _calm(scene) else {})})


def _calm(scene) -> bool:
    """A quay's water with the sea's Foam off: no white patches before the wall and on the bank beside it (task 0860h)."""
    from . import maker_coast
    return not scene.fresing.sea_foam and "shore" in maker_coast._data(scene)


def put_on(scene, sea_ob, col, root, sea: dict) -> None:
    """After the sea was built or got new numbers: the modifier "Shore" with the maps shown; without a coast none."""
    from . import shore_maps
    mod = sea_ob.modifiers.get(MOD)
    if not sea["detailed"] or not shore_maps.coast(scene):
        if mod is not None and not _LIVE[0]:
            sea_ob.modifiers.remove(mod)
        return
    SEA[scene.name] = sea
    if not _LIVE[0]:
        frame(scene, sea_ob, col, root)
        shore_maps.later(scene, changed=True)
    info, mod = INFO.get(scene.name), sea_ob.modifiers.get(MOD)
    if info is None or mod is None:
        return
    net = net_of(scene)
    trees = {m: m.node_group for m in (mod, net.modifiers["Net"]) if not len(m.node_group.nodes)}
    for m in trees:                                  # (a tree in use: Blender looks at the scene again at every node)
        m.node_group = None
    try:
        net_group(info)
        sea_group(info, net, sea_ob.data.materials[0], sea)
    finally:
        for m, ng in trees.items():
            m.node_group = ng
    if sea_ob.get(STAMP) != info["stamp"]:
        sea_ob[STAMP] = info["stamp"]
    if not mod.show_viewport or not mod.show_render:
        mod.show_viewport = mod.show_render = True
    from . import shore_sand
    shore_sand.write(scene)                                       # task 0842c: the beach follows
