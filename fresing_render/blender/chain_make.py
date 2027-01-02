"""Tracks and digging chains the app makes itself (task 0868b): 4 Motion > Tracks and belts > Make a track / Make a
digging chain. The maths and the shapes are ``core/chain_make.py``; this puts them into the scene.

A made chain is an item of ``scene.fresing.tracks`` like a CAD track (``FRTrack``, ``item.make.on``): its speed joint,
Follows, Runs the other way, the wheels' couplings and the panel's rows are ``blender/tracks.py``'s. Only what is drawn
differs: **one object per chain**, "FR track run <name>" (``item.run``), a child of the **carrier** – the first wheel's
joint arrow, or the plain block the track takes the place of – so it goes wherever that goes. Its Geometry Nodes ("FR
chain <pieces>") put the shapes of the hidden object "FR chain shapes <name>" on the loop:

* the loop's pieces are numbers on the hidden table ``item.loop`` (attributes ``fr_a`` / ``fr_b``; its points are the loop
  itself, as for every track, so grips, "Follow this cable" and task 0868a's track sets read it the same way);
* **Travel** (metres of chain) and **Boom** (metres longer than drawn) are two simple-expression drivers: no Python while
  playing or rendering. A longer boom takes more links out of the seam at the drive wheel; the pitch stays.

The object's own mesh is the same chain standing still: what shows when the modifier is off. A block is hidden by the
empty modifier of ``spool.py`` while its track is on. Everything here is worked out again from ``FRChainMake`` (what the
user picked) and the parts; nothing derived is ever upgraded.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

from ..core import chain_make as C, tracks as T, units_text as ut
from ..core.words import plural
from . import build, flex, joints

SHAPES = "FR chain shapes"
TREE = "FR chain"                   # + the pieces it can hold
SPLIT_TREE = "FR chain shapes"
MOD = "FR track run"                # as a CAD track's run object: ``tracks`` finds the same names
HIDE = "FR chain block"
VERSION = 1
GROUND_VERSION = 2              # … the one for uneven ground (2: a tensioner's idler slides, task 0922c)
BIAS = 2.0
SLIDES = "fr_static_slides"         # on the loop table: this wheel, fork … goes with a tensioner's idler (task 0922c)
OWN, LINK = "fr_own", "fr_link"     # on the drawn points: the place on the link itself, and which link it is


# ---------------------------------------------------------------------------
# the node trees
# ---------------------------------------------------------------------------

class _B(flex._Nodes):
    """Short hands: fields as sockets, numbers as they are."""

    def put(self, v, sock) -> None:
        if isinstance(v, (int, float)):
            sock.default_value = v
        else:
            self.link(v, sock)

    def f(self, op, *xs):
        n = self.new("ShaderNodeMath", operation=op)
        for x, s in zip(xs, n.inputs):
            self.put(x, s)
        return n.outputs[0]

    def i(self, op, *xs):
        n = self.new("FunctionNodeIntegerMath", operation=op)
        for x, s in zip(xs, n.inputs):
            self.put(x, s)
        return n.outputs[0]

    def floor(self, x):
        n = self.new("FunctionNodeFloatToInt", rounding_mode="FLOOR")
        self.put(x, n.inputs[0])
        return n.outputs[0]

    def less(self, a, b, kind="INT"):
        n = self.new("FunctionNodeCompare", data_type=kind, operation="LESS_THAN")
        self.put(a, flex._sock(n.inputs, "A"))
        self.put(b, flex._sock(n.inputs, "B"))
        return n.outputs[0]

    def pick(self, cond, no, yes, kind="FLOAT"):
        n = self.new("GeometryNodeSwitch", input_type=kind)
        self.put(cond, n.inputs[0])
        self.put(no, flex._sock(n.inputs, "False"))
        self.put(yes, flex._sock(n.inputs, "True"))
        return flex._sock(n.outputs, "Output")

    def v(self, op, a, x):
        """Two arrows; ``SCALE``: an arrow and a number."""
        n = self.new("ShaderNodeVectorMath", operation=op)
        self.link(a, n.inputs[0])
        self.put(x, n.inputs["Scale"] if op == "SCALE" else n.inputs[1])
        return n.outputs[0]

    def xyz(self, v):
        n = self.new("ShaderNodeSeparateXYZ")
        self.link(v, n.inputs[0])
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(self, x, y, z=0.0):
        n = self.new("ShaderNodeCombineXYZ")
        for v, s in zip((x, y, z), n.inputs):
            self.put(v, s)
        return n.outputs[0]

    def named(self, name, kind):
        n = self.new("GeometryNodeInputNamedAttribute", data_type=kind)
        n.inputs["Name"].default_value = name
        return flex._sock(n.outputs, "Attribute")

    def sample(self, geo, index, name, kind):
        n = self.new("GeometryNodeSampleIndex", data_type=kind, domain="POINT")
        self.link(geo, n.inputs["Geometry"])
        self.put(index, n.inputs["Index"])
        self.link(self.named(name, kind), flex._sock(n.inputs, "Value"))
        return flex._sock(n.outputs, "Value")

    def mix(self, t, a, b):
        n = self.new("ShaderNodeMix", data_type="VECTOR", clamp_factor=False)
        self.put(t, n.inputs["Factor"])
        self.link(a, flex._sock(n.inputs, "A"))
        self.link(b, flex._sock(n.inputs, "B"))
        return flex._sock(n.outputs, "Result")


INPUTS = (("Table", "NodeSocketObject"), ("Shapes", "NodeSocketObject"), ("Pitch", "NodeSocketFloat"),
          ("Pieces", "NodeSocketInt"), ("Stations", "NodeSocketInt"), ("Low", "NodeSocketFloat"),
          ("High", "NodeSocketFloat"), ("Most", "NodeSocketInt"), ("Statics", "NodeSocketInt"),
          ("Row", "NodeSocketInt"), ("Travel", "NodeSocketFloat"), ("Boom", "NodeSocketFloat"))


def _build_chain(ng, pieces: int, boom: bool, ground: bool = False) -> None:
    """The chain now: ``core.chain_make.frames`` as nodes, one point per link and per wheel / roller, a shape on each.
    ``boom``: the loop changes with the boom's length (else the tree leaves that sum out). ``ground`` (task 0922a): every pin
    stands where the ground under it puts it (``track_chain``)."""
    b = _B(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    G = gin.outputs
    info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(G["Table"], info.inputs["Object"])
    table = info.outputs["Geometry"]
    p, P = G["Pitch"], G["Pieces"]
    travel = b.f("SUBTRACT", G["Travel"], BIAS)
    if boom:                                              # between which two stations the boom is
        span = b.f("MAXIMUM", b.f("SUBTRACT", G["High"], G["Low"]), 1e-9)
        e = b.f("SUBTRACT", G["Boom"], BIAS)
        share = b.f("MINIMUM", b.f("MAXIMUM", b.f("DIVIDE", b.f("SUBTRACT", e, G["Low"]), span), 0.0), 1.0)
        last = b.i("SUBTRACT", G["Stations"], 1)
        at = b.f("MULTIPLY", share, last)
        k0 = b.i("MINIMUM", b.floor(at), b.i("MAXIMUM", b.i("SUBTRACT", G["Stations"], 2), 0))
        k1 = b.i("MINIMUM", b.i("ADD", k0, 1), last)
        t = b.f("SUBTRACT", at, k0)
        r0, r1 = b.i("MULTIPLY", k0, P), b.i("MULTIPLY", k1, P)
        total = b.f("ADD", b.f("MULTIPLY", b.sample(table, k0, "fr_len", "FLOAT"), b.f("SUBTRACT", 1.0, t)),
                    b.f("MULTIPLY", b.sample(table, k1, "fr_len", "FLOAT"), t))
    else:
        total = b.sample(table, 0, "fr_len", "FLOAT")

    def row(name, j):
        if not boom:
            return b.sample(table, j, name, "FLOAT_VECTOR")
        return b.mix(t, b.sample(table, b.i("ADD", r0, j), name, "FLOAT_VECTOR"),
                     b.sample(table, b.i("ADD", r1, j), name, "FLOAT_VECTOR"))

    starts = [b.xyz(row("fr_a", j))[2] for j in range(1, pieces)]       # (unused pieces: 1e9)
    count = b.floor(b.f("CEIL", b.f("SUBTRACT", b.f("DIVIDE", total, p), C.SEAM)))
    count = b.i("MINIMUM", count, G["Most"])
    cloud = b.new("GeometryNodePoints")
    b.link(b.i("ADD", count, G["Statics"]), cloud.inputs["Count"])
    index = b.new("GeometryNodeInputIndex").outputs[0]
    link = b.less(index, count)
    turns = b.f("FLOOR", b.f("DIVIDE", travel, p))
    whole = b.floor(b.f("ADD", turns, 0.5))
    k = b.i("FLOORED_MODULO", b.i("ADD", index, whole), count)       # a link keeps its place in the mesh (motion blur)
    over = b.f("SUBTRACT", travel, b.f("MULTIPLY", turns, p))

    def point(c):
        c = b.f("FLOORED_MODULO", c, total)
        j = 0
        for s in starts:
            j = b.i("ADD", j, b.pick(b.less(c, s, "FLOAT"), 1, 0, "INT"))
        ax, ay, s = b.xyz(row("fr_a", j))
        bx, by, bz = b.xyz(row("fr_b", j))
        u = b.f("SUBTRACT", c, s)
        ang = b.f("ADD", by, b.f("MULTIPLY", bz, u))
        f = b.f("MULTIPLY", bz, u)
        run = b.i("FLOORED_MODULO", j, 2)
        x = b.f("ADD", ax, b.pick(run, b.f("MULTIPLY", bx, b.f("COSINE", ang)), b.f("MULTIPLY", bx, f)))
        y = b.f("ADD", ay, b.pick(run, b.f("MULTIPLY", bx, b.f("SINE", ang)), b.f("MULTIPLY", by, f)))
        return x, y

    c = b.f("ADD", b.f("MULTIPLY", k, p), over)
    ax, ay = point(c)
    bx, by = point(b.f("ADD", c, p))
    if ground:
        from . import track_chain
        (ex, ey, _z), (gx, gy, _z) = (b.xyz(d) for d in track_chain.offsets(b, G, index))
        ax, ay, bx, by = b.f("ADD", ax, ex), b.f("ADD", ay, ey), b.f("ADD", bx, gx), b.f("ADD", by, gy)
    number = b.i("SUBTRACT", k, whole) if boom else index            # which shape a link has: its number in the row
    of_link = b.sample(table, b.i("FLOORED_MODULO", number, G["Row"]), "fr_seq", "INT")
    # the wheels, rollers, frame
    q = b.i("SUBTRACT", index, count)
    place = b.sample(table, q, "fr_static", "FLOAT_VECTOR")
    sx, sy, sw = b.xyz(place)
    wheel = b.floor(b.f("ADD", sw, 0.5))
    fixed = b.less(sw, -0.5, "FLOAT")
    wx, wy, ws = b.xyz(row("fr_a", b.i("MAXIMUM", b.i("MULTIPLY", wheel, 2), 0)))
    _r, wa, wg = b.xyz(row("fr_b", b.i("MAXIMUM", b.i("MULTIPLY", wheel, 2), 0)))
    turn = b.pick(fixed, b.f("ADD", wa, b.f("MULTIPLY", wg, b.f("SUBTRACT", travel, ws))), 0.0)
    stand_x, stand_y = b.pick(fixed, wx, sx), b.pick(fixed, wy, sy)
    if ground:                                                       # (a tensioner's idler and fork: task 0922c)
        sl = b.sample(table, q, SLIDES, "FLOAT")
        tx, ty, _z = b.xyz(track_chain.slide_now(b, G))
        stand_x = b.f("ADD", stand_x, b.f("MULTIPLY", sl, tx))
        stand_y = b.f("ADD", stand_y, b.f("MULTIPLY", sl, ty))
    x = b.pick(link, stand_x, ax)
    y = b.pick(link, stand_y, ay)
    dx = b.pick(link, b.f("COSINE", turn), b.f("SUBTRACT", bx, ax))
    dy = b.pick(link, b.f("SINE", turn), b.f("SUBTRACT", by, ay))
    which = b.pick(link, b.sample(table, q, "fr_static_shape", "INT"), of_link, "INT")
    b.link(b.vec(x, y), cloud.inputs["Position"])
    told = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    told.inputs["Name"].default_value = LINK
    b.link(cloud.outputs[0], told.inputs["Geometry"])
    b.link(index, flex._sock(told.inputs, "Value"))
    shp = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(G["Shapes"], shp.inputs["Object"])
    inst = b.new("GeometryNodeInstanceOnPoints")
    b.link(told.outputs[0], inst.inputs["Points"])
    b.link(shp.outputs["Geometry"], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    b.link(which, inst.inputs["Instance Index"])
    b.link(flex._rotation(b, b.vec(dx, dy), b.vec(dy, b.f("MULTIPLY", dx, -1.0))), inst.inputs["Rotation"])
    real = b.new("GeometryNodeRealizeInstances")
    b.link(inst.outputs[0], real.inputs[0])
    b.link(real.outputs[0], gout.inputs[0])


def _build_split(ng) -> None:
    """The shapes mesh -> one instance per shape, in the order of their numbers."""
    b = _B(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    s = b.new("GeometryNodeSplitToInstances", domain="POINT")
    b.link(gin.outputs["Geometry"], s.inputs[0])
    b.link(b.named("fr_shape", "INT"), s.inputs["Group ID"])
    b.link(s.outputs[0], gout.inputs[0])


def _tree(pieces: int = 0, boom: bool = False, ground: bool = False):
    """The tree for loops of up to ``pieces`` pieces, with a ``boom`` that gets longer or not (0: the shapes' tree);
    ``ground``: on uneven ground (task 0922a)."""
    size = next((n for n in (4, 8, C.MAX_PIECES) if n >= pieces), C.MAX_PIECES) if pieces else 0
    name = f"{TREE} {size}{' boom' if boom else ' on ground' if ground else ''}" if size else SPLIT_TREE
    ng, version = bpy.data.node_groups.get(name), GROUND_VERSION if ground and size else VERSION
    if ng is not None and ng.get("fr_track") == version:
        return ng
    if ng is not None:
        ng.name = name + " old"
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng["fr_track"] = version
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    if ground:
        from . import track_chain
    for label, kind in (*INPUTS, *(track_chain.INPUTS if ground else ())) if size else ():
        ng.interface.new_socket(label, in_out="INPUT", socket_type=kind)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    if size:
        _build_chain(ng, size, boom, ground)
    else:
        _build_split(ng)
    return ng


def ground_tree(ng):
    """The tree for uneven ground that belongs to the plain one ``ng`` (task 0922a); ``plain_tree``: the other way."""
    return _tree(int(ng.name[len(TREE):].split()[0]), ground=True)


def plain_tree(ng):
    return _tree(int(ng.name[len(TREE):].split()[0]))


def _inputs(ng) -> dict:
    return {s.name: s.identifier for s in ng.interface.items_tree
            if getattr(s, "item_type", "SOCKET") == "SOCKET" and s.in_out == "INPUT"}


def drop_unused_trees() -> None:
    for ng in list(bpy.data.node_groups):
        if ng.users == 0 and (ng.name.startswith(TREE + " ")) and ng.get("fr_track") is not None:
            bpy.data.node_groups.remove(ng)


# ---------------------------------------------------------------------------
# meshes
# ---------------------------------------------------------------------------

def _drawn_shapes(made) -> tuple:
    """(the shapes that have something to draw, {core's number: its place among them})."""
    out, place = [], {}
    for k, s in enumerate(C.shapes(made)):
        if s.v:
            place[k] = len(out)
            out.append(s)
    return out, place


def _finish(me, mats, materials) -> None:
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.asarray(mats, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.set_sharp_from_angle(angle=math.radians(32.0))
    me["fr_track"] = True


def shapes_mesh(name: str, made, materials: list):
    v, faces, mats, which = [], [], [], []
    for k, s in enumerate(_drawn_shapes(made)[0]):
        off = len(v)
        v += s.v
        faces += [[i + off for i in f] for f in s.faces]
        mats += s.mats
        which += [k] * len(s.v)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], faces)
    me.attributes.new("fr_shape", "INT", "POINT").data.foreach_set("value", which)
    me.attributes.new(OWN, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(v, dtype=np.float32).ravel())
    _finish(me, mats, materials)
    return me


def still_mesh(name: str, made, st, materials: list):
    """The chain standing still, as one mesh."""
    v, t, mats = C.solid(made, st)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(len(t) * 3)
    me.loops.foreach_set("vertex_index", t.astype(np.int32).ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(0, len(t) * 3, 3, dtype=np.int32))
    _finish(me, mats, materials)
    return me


def table_mesh(name: str, made, st, frame: np.ndarray):
    """The loop table: its points and ``fr_x`` / ``fr_z`` as ``tracks._loop_mesh`` has them (in the carrier's
    coordinates, ``frame`` = the chain's place there), and the numbers the tree reads by index."""
    from . import tracks
    A, X, Z, _m = made.loop.table()
    statics = C.statics(made)
    seq, _rows = C.sequence(made.spec, made.pitch)
    K, P = st.a.shape[:2]
    if len(A) < max(K * C.MAX_PIECES, len(statics), len(seq), K):
        A, X, Z, _m = made.loop.table(made.loop.length / (K * C.MAX_PIECES + len(statics) + len(seq)))
    R = frame[:3, :3] / np.linalg.norm(frame[:3, :3], axis=0, keepdims=True)
    me = tracks._loop_mesh(name, A @ frame[:3, :3].T + frame[:3, 3], X @ R.T, Z @ R.T)
    n = len(A)

    def put(attr, kind, rows, fill, key):
        rows = np.asarray(rows, dtype=np.float32 if kind != "INT" else np.int32)
        full = np.full((n,) + rows.shape[1:], fill, dtype=rows.dtype)
        full[:len(rows)] = rows
        me.attributes.new(attr, kind, "POINT").data.foreach_set(key, full.ravel())

    pad = _pieces(P)
    a = np.zeros((K, pad, 3))
    b = np.zeros((K, pad, 3))
    a[:, :, 2] = 1e9
    a[:, :P], b[:, :P] = st.a, st.b
    put("fr_a", "FLOAT_VECTOR", a.reshape(-1, 3), 0.0, "vector")
    put("fr_b", "FLOAT_VECTOR", b.reshape(-1, 3), 0.0, "vector")
    put("fr_len", "FLOAT", st.total, 0.0, "value")
    _s, place = _drawn_shapes(made)
    put("fr_seq", "INT", [place[k] for k in seq], 0, "value")
    put("fr_static", "FLOAT_VECTOR", [(x, y, w) for _k, w, x, y, _a in statics] or [(0.0, 0.0, -1.0)], 0.0, "vector")
    put("fr_static_shape", "INT", [place.get(k, 0) for k, *_r in statics] or [0], 0, "value")
    if made.tens > 0.0:
        put(SLIDES, "FLOAT", [float(v) for v in C.slides(made)], 0.0, "value")
    return me


def _pieces(P: int) -> int:
    return next(n for n in (4, 8, C.MAX_PIECES) if n >= P)


# ---------------------------------------------------------------------------
# reading the wheels, the block and the boom (CAD pose)
# ---------------------------------------------------------------------------


def _np(m) -> np.ndarray:
    return np.array(m, dtype=float)


def _said(text: str) -> Exception:
    from . import tracks
    return tracks.TrackError(text)


def is_made(item) -> bool:
    """This track is one the app makes itself."""
    return bool(item.make.on)


def _facing(n: np.ndarray) -> np.ndarray:
    """The axis turned so that its largest part points along + x, y or z: a machine's left and right track then run the
    same way with the same speed."""
    n = T._unit(np.asarray(n, dtype=float))
    return n if n[int(np.argmax(np.abs(n) + 1e-6 * np.array([2.0, 1.0, 0.0])))] > 0.0 else -n


def _rim_width(w: dict) -> float:
    """How wide the wheel is where the chain runs on it (not its shaft or hub)."""
    verts, _t = flex._mesh_arrays(w["part"].data)
    p = verts @ w["M"][:3, :3].T + w["M"][:3, 3] - w["centre"]
    along = p @ w["axis"]
    rim = np.linalg.norm(p - np.outer(along, w["axis"]), axis=1) > 0.9 * w["radius"]
    return float(np.ptp(along[rim])) if rim.any() else float(np.ptp(along))


def _frame(origin, x, y, z) -> np.ndarray:
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = x, y, z, origin
    return F


def _read_wheels(wl: list) -> dict:
    """The loop's plane from the clicked wheels (``tracks._wheel_list``'s rows): the chain's place in the world and the
    wheels in it."""
    n = _facing(wl[0]["axis"])
    c = np.array([w["centre"] for w in wl])
    widths = [_rim_width(w) for w in wl]
    for w in wl[1:]:
        if abs(float(w["axis"] @ n)) < math.cos(math.radians(2.0)):
            raise _said(f"'{w['name']}' turns about another direction than '{wl[0]['name']}': click wheels that stand in "
                        "one line.")
    z = c @ n
    for w, zz, ww in zip(wl[1:], z[1:], widths[1:]):
        if abs(zz - z[0]) > 0.5 * max(ww, widths[0]):
            raise _said(f"'{w['name']}' stands {ut.mm(abs(zz - z[0]), 0)} beside '{wl[0]['name']}': click wheels of one "
                        "track, in one line.")
    flat = c - np.outer(z - z.mean(), n)
    x = flat[int(np.argmax(np.linalg.norm(flat - flat[0], axis=1)))] - flat[0]
    if float(np.linalg.norm(x)) < 1e-6:
        raise _said(f"'{wl[1]['name']}' stands on the same axis as '{wl[0]['name']}': click the wheel at the other end.")
    x = T._unit(x)
    y = np.cross(n, x)
    o = flat.mean(axis=0)
    for w in wl:
        if w["radius"] <= 0.0:
            raise _said(f"'{w['name']}' has no round face to measure: click the wheel itself.")
    return {"frame": _frame(o, x, y, n), "centres": np.column_stack([(flat - o) @ x, (flat - o) @ y]).tolist(),
            "radii": [float(w["radius"]) for w in wl], "width": widths[0],
            "down": [float(-x[2]), float(-y[2])], "names": [w["name"] for w in wl]}


def _read_block(ob, M: np.ndarray) -> dict:
    """The box a plain block stands for: its longest side is the way it travels, the side nearest to upright its
    height."""
    R = M[:3, :3]
    scale = np.linalg.norm(R, axis=0)
    U = R / scale
    b = np.array([tuple(c) for c in ob.bound_box], dtype=float)
    size = np.ptp(b, axis=0) * scale
    i = int(np.argmax(size))
    up = max((k for k in range(3) if k != i), key=lambda k: abs(U[2, k]))
    side = 3 - i - up
    if size.min() <= 1e-6:
        raise _said("This part is flat: click a block as long, high and wide as the track.")
    y = U[:, up] * (1.0 if U[2, up] >= 0.0 else -1.0)
    n = _facing(U[:, side])
    mid = 0.5 * (b.min(axis=0) + b.max(axis=0)) @ R.T + M[:3, 3]
    return {"frame": _frame(mid, np.cross(y, n), y, n), "block": [float(size[i]), float(size[up]), float(size[side])]}


def _signature(scene, item) -> str:
    """What moves the wheels, as text: when it differs from the one read, the chain is read again."""
    rows = []
    for w in item.wheels:
        j = joints.find(scene, w.joint) if w.joint else None
        if j is None or j.frame is None:
            rows.append("-")
            continue
        row, p = [], build.above(j.frame)                    # (asked at every redraw: only the empties above are looked at)
        while p is not None:
            kind = p.get(build.PROP_KIND)
            if kind == "joint":
                k = joints.find(scene, str(p.get("fr_joint", "")))
                if k is not None:
                    row.append(f"{k.name}:{k.kind}:{k.follows}:{k.couple_ratio:.6g}:"
                               f"{(round(k.slide_min, 5), round(k.slide_max, 5)) if k.use_limits else ''}")
            elif kind in build.JOINT_KINDS and kind != "joint_frame":
                row.append(p.name)
            p = build.above(p)
        rows.append(",".join(row))
    return "|".join(rows)


def _read_boom(scene, item, F: np.ndarray, order_names: list) -> dict:
    """How the wheels move apart: {} (they do not), or the joint at the top of the boom's slides, metres of boom per unit
    of it (``k``, ``c``), and how far each wheel (in the clicked order) goes per metre of boom. Inside a CAD-pose batch."""
    frames = [joints.find(scene, w.joint).frame if w.joint and joints.find(scene, w.joint) is not None else None
              for w in item.wheels]
    if any(f is None for f in frames):
        return {}
    on = [flex._movers(f) for f in frames]
    by = {j.motion.name: j for j in scene.fresing.joints if j.motion is not None}
    arrows = {j.frame.name for j in scene.fresing.joints if j.frame is not None}
    R = F[:3, :3]
    vec, off, tops = np.zeros((len(on), 3)), np.zeros((len(on), 3)), {}
    for i, mine in enumerate(on[1:], 1):
        for name in sorted(mine ^ on[0]):
            if name in arrows:
                continue
            j = by.get(name)
            if j is None or j.kind != "SLIDE":
                what = f"on '{j.name}'" if j is not None else "on a cylinder or a mechanism"
                raise _said(f"'{order_names[i]}' moves against '{order_names[0]}' {what}: the wheels of one chain may only "
                            "move apart on a slide joint.")
            top, k, c = joints.chain_affine(scene, j)
            if top is None or top.motion is None:
                raise _said(f"'{j.name}' follows another joint by a table: the boom of a chain needs a slide joint of its "
                            "own, or one that follows in proportion.")
            d = T._unit(_np(joints.world_of(scene, j.frame))[:3, 2]) * (1.0 if name in mine else -1.0)
            vec[i] += k * d
            off[i] += c * d
            tops[top.name] = top
    if not tops:
        return {}
    if len(tops) > 1:
        a, b = sorted(tops)[:2]
        raise _said(f"The wheels move apart on two joints, '{a}' and '{b}': let one follow the other.")
    if np.abs(vec @ R[:, 2]).max() > 0.02 * max(np.abs(vec).max(), 1e-9):
        raise _said("The slide joint moves a wheel sideways, out of the chain's line: check its direction.")
    top = next(iter(tops.values()))
    most = int(np.argmax(np.linalg.norm(vec, axis=1)))
    k = float(np.linalg.norm(vec[most]))
    if k < 1e-9:
        return {}
    c = float(off[most] @ vec[most]) / k
    pts = np.array(item_centres(item))
    if float((vec[most] @ R[:, :2]) @ (pts[most] - pts[0])) < 0.0:      # + = longer
        k, c = -k, -c
    out = {"joint": top.name, "k": k, "c": c, "moves": (vec @ R[:, :2] / k).tolist()}
    if top.use_limits:
        lim = sorted((k * float(top.slide_min) + c, k * float(top.slide_max) + c)) if top.kind == "SLIDE" else \
            sorted((k * float(top.rot_min) + c, k * float(top.rot_max) + c))
        out["limits"] = lim
    return out


def item_centres(item) -> list:
    return json.loads(item.make.state)["centres"]


def _state(item) -> dict:
    try:
        return json.loads(item.make.state or "{}")
    except ValueError:
        return {}


def _keep_state(item, st: dict) -> None:
    st = {**st, "frame": np.asarray(st["frame"], dtype=float).ravel().tolist()}
    was = _state(item).get("tens")
    if was and "tens" not in st:                           # (the wheels read again: its tensioner stays)
        st["tens"] = was
    with flex._quiet(item.make):
        item.make.state = json.dumps(st)


def _read(scene, item) -> None:
    """The wheels (their joints made when they have none), the carrier and the boom, or the block, into ``make.state``."""
    from . import tracks
    mk = item.make
    memo: dict = {}
    if mk.block is not None:
        ob = mk.block
        with joints._batch(scene, objs=[ob]):
            M = _np(joints.world_of(scene, ob))
            st = _read_block(ob, M)
        st = {**st, "frame": np.linalg.inv(M) @ st["frame"]}
        with flex._quiet(item):
            item.carrier = ob
            item.normal = tuple(T._unit(st["frame"][:3, 2]))
        _keep_state(item, st)
        return
    parts = [w.part for w in item.wheels]
    wl = tracks._wheel_list(parts, None, memo)
    for w, row in zip(wl, item.wheels):
        w["M"], w["name"] = flex._cad_world(w["part"], memo), row.name
    st = _read_wheels(wl)
    _keep_state(item, st)
    key = item.key
    with joints._batch(scene, objs=parts):
        tracks._make_wheel_joints(scene, item, {"wheels": wl, "memo": memo})
        item = by_key(scene, key)
        carrier = tracks._carrier(scene, item)
        if carrier is None:
            raise _said("None of the wheels could get a joint to turn on, so the chain has nothing to run on."
                        + "".join(f" {w.name}: {w.note}." for w in item.wheels if w.note))
        boom = _read_boom(scene, item, st["frame"], st["names"])
        Cw = _np(joints.world_of(scene, carrier))
    st = {**st, "frame": np.linalg.inv(Cw) @ st["frame"], "boom": boom, "moved_by": _signature(scene, item)}
    with flex._quiet(item):
        item.carrier = carrier
        item.normal = tuple(T._unit(st["frame"][:3, 2]))
    with flex._quiet(item.make):
        item.make.boom = boom.get("joint", "")
    _keep_state(item, st)


def by_key(scene, key: str):
    from . import tracks
    return next((t for t in scene.fresing.tracks if tracks.key_of(t) == key), None)


# ---------------------------------------------------------------------------
# drawing it: from ``FRChainMake`` and the state alone, no pose
# ---------------------------------------------------------------------------

def spec_of(item) -> C.Spec:
    mk = item.make
    return C.Spec(what=mk.what, kind=mk.kind, width=float(mk.width), pitch=float(mk.shoe), height=float(mk.height),
                  pattern=mk.pattern, scraper=int(mk.scraper), rollers=bool(mk.rollers), sprocket=bool(mk.sprocket),
                  lean=-1 if item.reverse else 1)


def set_tension(scene, item, tens: dict | None) -> None:
    """A made track's hydraulic tensioner (task 0922c): {"stroke", "idler" (its place in the loop), "way" (2-D)} or None. Drawn
    anew when that changes something."""
    if not is_made(item) or (_state(item).get("tens") or None) == (tens or None):
        return
    _keep_state(item, {**_state(item), "tens": tens or {}})
    rebuild(scene, item)


def solved(item) -> tuple:
    """(``core.chain_make.Made``, ``Stations``) of the item as its settings are. ChainError when nothing fits."""
    m, st = _solved(item)
    t = _state(item).get("tens")
    if t and len(st.total) == 1 and 0 < t["idler"] < len(m.centres):
        m.tens, m.idler, m.way = float(t["stroke"]), int(t["idler"]), tuple(t["way"])
        m.broad = 0.0 if m.block else 0.5 * float(_state(item).get("width") or 0.0)
    return m, st


def _solved(item) -> tuple:
    st = _state(item)
    spec = spec_of(item)
    if st.get("block"):
        L, H, W = st["block"]
        m = C.solve_block(spec, L, H, W, swap=bool(item.make.swap))
        return m, C.stations(m)
    c, r, names = np.array(st["centres"]), np.array(st["radii"]), st["names"]
    m = C.solve(spec, c, r, st["width"], down=st["down"], names=names)
    boom = st.get("boom") or {}
    if not boom:
        return m, C.stations(m)
    moves = np.array(boom["moves"])[m.index]
    D = max(float(np.linalg.norm(a - b)) for a in c for b in c)
    low, high = -0.6 * D, 1.5 * D
    if boom.get("limits"):
        low, high = min(low, boom["limits"][0]), max(high, boom["limits"][1])
    for _try in range(24):                                # as short as the wheels let it
        try:
            return m, C.stations(m, moves, min(low, 0.0), high)
        except C.ChainError:
            low = low * 0.8 if _try < 23 else 0.0
    return m, C.stations(m)


def _materials(item) -> list:
    """STEEL, BRIGHT, DARK, RUBBER, FRAME – worn steel, bright where it rubs."""
    from . import materials

    def get(name, *a, **k):
        m = bpy.data.materials.get(materials.material_name(name))
        if m is not None and not m.get("fr_on_links"):     # (a group of the user's that is called the same)
            name += " (made)"
            m = bpy.data.materials.get(materials.material_name(name))
        fresh = m is None
        m = materials.ensure_material(name, *a, **k)
        if fresh:
            m["fr_on_links"] = True
            ride_along(m)
        return m
    block = item.make.block
    own = next((s.material for s in block.material_slots if s.material is not None), None) if block is not None else None
    return [get("Track steel", "steel_plate", wear=0.45, rust=0.25), get("Track bright steel", "steel_machined"),
            get("Track links", "cast_iron", wear=0.35, rust=0.15), get("Track rubber", "rubber_black"),
            own or get("Track frame", "cast_iron")]


def ride_along(mat) -> None:
    """The look's pattern (rust, wear, brushing) lies on each link, not in space: where the nodes read the object's
    coordinates they read the link's own, another stretch of the pattern for every link. Called by
    ``materials.build_nodes`` for a material marked ``fr_on_links``."""
    nt = mat.node_tree
    for n in [n for n in nt.nodes if n.type == "TEX_COORD"]:
        to = [x.to_socket for x in n.outputs["Object"].links]
        if not to:
            continue
        own, link, add = (nt.nodes.new(t) for t in ("ShaderNodeAttribute", "ShaderNodeAttribute", "ShaderNodeVectorMath"))
        own.attribute_name, link.attribute_name = OWN, LINK
        add.operation = "MULTIPLY_ADD"
        add.inputs[1].default_value = (0.731, 1.173, 0.537)
        nt.links.new(link.outputs["Fac"], add.inputs[0])
        nt.links.new(own.outputs["Vector"], add.inputs[2])
        for k, x in enumerate((own, link, add)):
            x.location = (n.location.x - 250 * (k == 2) - 450 * (k < 2), n.location.y - 200 * k)
        for sock in to:
            nt.links.new(add.outputs[0], sock)


def _tidy(v: float) -> float:
    """A worked-out size as somebody would type it: three figures."""
    return float(f"{v:.3g}")


def _object(scene, item, role: str, me, hidden: bool):
    """The chain's drawn object, table or shapes object with a new mesh."""
    from . import tracks
    old = {"run": item.run, "loop": item.loop, "shapes": item.make.shapes}[role]
    name = {"run": tracks.RUN, "loop": tracks.LOOP, "shapes": SHAPES}[role] + f" {tracks.label(item)}"
    me.name = name
    ob = old if tracks._alive(scene, old) else None
    if ob is None:
        ob = bpy.data.objects.new(name, me)
        ob[tracks.TAG] = tracks.key_of(item)
        ob[tracks.ROLE] = "drawn" if role == "run" else role
        ob[build.PROP_KIND] = "track"
        flex._collection(scene).objects.link(ob)
        ob.hide_select = True
        if hidden:
            ob.hide_viewport = ob.hide_render = True
    else:
        was = ob.data
        ob.data = me
        if was is not None and was.users == 0:
            bpy.data.meshes.remove(was)
    owner = item.make if role == "shapes" else item
    with flex._quiet(owner):
        setattr(owner, role, ob)
    return ob


def _modifier(ob, name: str, tree):
    mod = ob.modifiers.get(name)
    if mod is None or mod.type != "NODES":
        mod = ob.modifiers.new(name, "NODES")
    if mod.node_group != tree:
        ad = ob.animation_data                             # (another tree has other inputs: its drivers go)
        for fc in list(ad.drivers) if ad is not None else ():
            if fc.data_path.startswith(f'modifiers["{name}"]'):
                ad.drivers.remove(fc)
        mod.node_group = tree
    return mod


def draw(scene, item) -> None:
    """The chain as its settings say, drawn anew. TrackError in plain words when it cannot be made: what was drawn stays."""
    from . import decals, tracks
    mk = item.make
    try:
        m, st = solved(item)
        zero = [(k, v) for k, v in (("width", m.spec.width), ("shoe", m.spec.pitch), ("height", m.spec.height))
                if getattr(mk, k) <= 0.0]
        if zero:                                           # "what fits": the size it got, as somebody would type it
            with flex._quiet(mk):
                for k, v in zero:
                    setattr(mk, k, v if k == "width" and mk.block is not None else _tidy(v))
            m, st = solved(item)
    except C.ChainError as exc:
        raise _said(str(exc)) from exc
    F = np.array(_state(item)["frame"], dtype=float).reshape(4, 4)
    mats = _materials(item)
    boom = len(st.total) > 1
    table = _object(scene, item, "loop", table_mesh("t", m, st, F), True)
    shapes = _object(scene, item, "shapes", shapes_mesh("s", m, mats), True)
    _modifier(shapes, SPLIT_TREE, _tree(0))
    ob = _object(scene, item, "run", still_mesh("c", m, st, mats), False)
    if ob.parent != item.carrier:
        ob.parent = item.carrier
        ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix(F.tolist())
    tree = _tree(_pieces(st.a.shape[1]), boom)
    from . import track_chain
    track_chain.forget(scene, item)                        # (task 0922a: what a Build worked out for the chain as it was)
    mod, ins = _modifier(ob, MOD, tree), _inputs(tree)
    seq, _r = C.sequence(m.spec, m.pitch)
    for key, v in (("Table", table), ("Shapes", shapes), ("Pitch", float(m.pitch)),
                   ("Pieces", _pieces(st.a.shape[1])), ("Stations", len(st.total)), ("Low", float(st.low)),
                   ("High", float(st.high)), ("Most", int(st.most)), ("Statics", len(C.statics(m))), ("Row", len(seq)),
                   ("Boom", BIAS)):
        flex._put(mod, ins[key], v)
    part = mk.block or (item.wheels[0].part if len(item.wheels) else None)
    if part is not None and ob.get("fr_hide_with") != part:
        ob["fr_hide_with"] = part                         # (``logic`` tells it when that part is hidden)
        ob[decals.PROP_OFF] = 0 if item.enabled else 1
        decals.hide_with_part(ob, part)
    _switch(scene, item)
    drop_unused_trees()
    s = _state(item)
    s["fit"] = [float(st.low), float(st.high), float(st.pitch)] + [float(x) for x in st.total]
    s["lean"] = m.spec.lean
    _keep_state(item, s)
    with flex._quiet(item):
        item.pitch, item.links, item.parts = float(m.pitch), int(st.count(0.0)), int(st.count(0.0))
        item.length = float(m.loop.length)
        item.chain_length = float(m.loop.length)
        item.data = "[]"
    with flex._quiet(mk):
        mk.teeth, mk.reach = int(m.teeth), float(m.out)
        mk.problem = ""
    for k, wf in enumerate(m.loop.wheels):
        if m.block:
            break
        row = item.wheels[m.index[k]]
        with flex._quiet(row):
            row.radius, row.side, row.wrapped = float(wf.radius), int(wf.side), bool(wf.wrapped)
            row.wrap, row.rate = float(wf.wrap), float(m.loop.rate(k))


def _switch(scene, item) -> None:
    """On / off: the chain, and the block it stands in for."""
    from . import decals, spool, tracks
    ob = item.run if tracks._alive(scene, item.run) else None
    if ob is not None and int(ob.get(decals.PROP_OFF, 0)) != (0 if item.enabled else 1):
        ob[decals.PROP_OFF] = 0 if item.enabled else 1
        ob.update_tag()
    block = item.make.block
    if block is None or not tracks._alive(scene, block):
        return
    block[tracks.TAG], block[tracks.ROLE] = tracks.key_of(item), "link"      # (its part, as a CAD track has links)
    mod = block.modifiers.get(HIDE)
    if mod is None:
        mod = block.modifiers.new(HIDE, "NODES")
        mod.node_group = spool._hide_tree()
    if mod.show_viewport != bool(item.enabled) or mod.show_render != bool(item.enabled):
        mod.show_viewport = mod.show_render = bool(item.enabled)


def switched(scene, item) -> None:
    """Called by ``tracks.changed`` (on / off, speed, direction)."""
    if item.make.what == C.CHAIN and _state(item).get("lean", 1) != spec_of(item).lean:
        try:
            draw(scene, item)                              # the teeth lean the way it runs now
        except RuntimeError:
            pass                                           # (it says so at the next change of its sizes)
    _switch(scene, item)


def renamed(item, old: str, new: str) -> None:
    """The boom's slide joint has a new name."""
    st = _state(item)
    if (st.get("boom") or {}).get("joint") == old:
        st["boom"]["joint"] = new
        _keep_state(item, st)


def rebuild(scene, item) -> None:
    """A setting changed: drawn again at once, the wheels' turning with it. What cannot be made is said in the panel and
    the chain stays as it was."""
    from . import tracks
    if not item.make.on or not item.make.state:
        return
    try:
        draw(scene, item)
    except tracks.TrackError as exc:
        with flex._quiet(item.make):
            item.make.problem = str(exc)
        return
    tracks.changed(scene, item)


def write_drivers(scene, item) -> None:
    """Travel (metres of chain, from the speed joint) and Boom (metres longer than drawn)."""
    from . import tracks
    top, k, c, why = tracks.speed_map(scene, item)
    with flex._quiet(item):
        item.problem = why if item.enabled else ""
    ob = item.run if tracks._alive(scene, item.run) else None
    mod = ob.modifiers.get(MOD) if ob is not None else None
    if mod is None or mod.node_group is None:
        return
    ins = _inputs(mod.node_group)
    boom = _state(item).get("boom") or {}
    bj = joints.find(scene, item.make.boom) if item.make.boom else None
    wants = {"Travel": (top.motion, joints.expression(k, c + BIAS)) if top is not None else None,
             "Boom": (bj.motion, joints.expression(boom["k"], boom["c"] + BIAS))
             if boom and bj is not None and bj.motion is not None else None}
    for name, want in wants.items():
        path = f'modifiers["{MOD}"].properties.inputs.{ins[name]}.value'
        ad = ob.animation_data
        fc = ad.drivers.find(path) if ad is not None else None
        if want is None:
            if fc is not None:
                ob.driver_remove(path)
            flex._put(mod, ins[name], BIAS)
            continue
        if fc is not None and fc.driver.expression == want[1] and len(fc.driver.variables) == 1 and \
                fc.driver.variables[0].targets[0].id == want[0]:
            continue
        if fc is not None:
            ob.driver_remove(path)
        joints._scripted(ob.driver_add(path), *want)
        ob.update_tag()


# ---------------------------------------------------------------------------
# make, read again, remove, model update
# ---------------------------------------------------------------------------

FIELDS = ("what", "kind", "width", "shoe", "height", "pattern", "scraper", "rollers", "sprocket", "swap", "speed")
SPEEDS = {C.TRACK: 0.5, C.CHAIN: 1.5}                      # m/s


def make(scene, what: str, wheels=(), block=None, name: str = "", key: str = "", joint: str = "", settings=None):
    """A new track (``what`` = TRACK) or digging chain (CHAIN) round ``wheels`` (round parts, the drive first) or, a
    track, in place of ``block``. ``settings``: {field of ``FRChainMake``: value}, the rest is what fits. TrackError in
    plain words; nothing is left behind then."""
    from . import tracks
    s = scene.fresing
    wheels = [w for w in wheels if w is not None]
    if block is None and len(wheels) < 2:
        raise _said("Click the wheels at both ends" + (", or one plain block that stands for the track." if what == C.TRACK
                                                       else " of the boom."))
    if len({w.name for w in wheels}) < len(wheels):
        raise _said("A wheel was clicked twice: click each wheel once.")
    _free(scene, [block] if block is not None else wheels)
    key = key if key and key not in {tracks.key_of(x) for x in s.tracks} else tracks._new_key(scene)
    item = s.tracks.add()
    with flex._quiet(item):
        item.key = key
        item.name = tracks._unique(scene, name or ("Track" if what == C.TRACK else "Digging chain"))
        item.chain_uid = str(block.get(build.PROP_UID, "")) if block is not None else ""
    with flex._quiet(item.make):
        item.make.on, item.make.what, item.make.block = True, what, block
        item.make.speed = SPEEDS[what]
        for k, v in (settings or {}).items():
            setattr(item.make, k, v)
    index = len(s.tracks) - 1
    s.tracks_index = index
    seen: dict = {}
    for w in () if block is not None else wheels:
        row = item.wheels.add()
        base = tracks._name(w)
        seen[base] = seen.get(base, 0) + 1
        with flex._quiet(row):
            row.name = base if seen[base] == 1 else f"{base} {seen[base]}"
            row.part, row.part_uid = w, str(w.get(build.PROP_UID, ""))
    try:
        _read(scene, item)
        item = by_key(scene, key)
        draw(scene, item)
        mine = not joint
        if mine:
            joint = tracks._new_speed_joint(scene, item).name
            item = by_key(scene, key)
        with flex._quiet(item):
            item.joint, item.made_joint, item.flip = joint, mine, 1.0
        notes = tracks.couple(scene, item)
        write_drivers(scene, item)
    except Exception:
        tracks.remove(scene, index)
        raise
    with flex._quiet(item):
        item.notes = "\n".join(notes)
    return item


def _free(scene, parts) -> None:
    """Refuses a part that runs in a track or is a wheel of one already."""
    from . import tracks
    for ob in parts:
        for t in scene.fresing.tracks:
            if any(w.part == ob for w in t.wheels) or ob.get(tracks.TAG) == tracks.key_of(t):
                raise _said(f"'{tracks._name(ob)}' is part of '{tracks.label(t)}' already: remove that one first, or click "
                            "other wheels.")


def needs_reading(scene, item) -> bool:
    """The joints that carry the wheels are not those it was made with."""
    st = _state(item)
    return bool(len(item.wheels)) and st.get("moved_by", "") != _signature(scene, item)


def read_again(scene, item) -> None:
    """The wheels, their joints and the boom read again, then drawn. TrackError in plain words: it stays as it was."""
    from . import tracks
    key, was, carrier = tracks.key_of(item), item.make.state, item.carrier
    try:
        _read(scene, item)
        item = by_key(scene, key)
        draw(scene, item)
    except Exception:
        item = by_key(scene, key)
        with flex._quiet(item.make):
            item.make.state = was
            item.make.boom = (_state(item).get("boom") or {}).get("joint", "")
        with flex._quiet(item):
            item.carrier = carrier
        raise
    tracks.changed(scene, item)


def refresh(scene) -> list[str]:
    """Before a Build: every made chain whose wheels were put on other joints since is read again. Warnings."""
    from . import tracks
    out = []
    for key in [tracks.key_of(t) for t in scene.fresing.tracks if is_made(t) and t.enabled]:
        item = by_key(scene, key)
        if not needs_reading(scene, item):
            continue
        try:
            read_again(scene, item)
        except tracks.TrackError as exc:
            out.append(f"{tracks.label(by_key(scene, key))}: {exc}")
    return out


def travel_over(scene, item, frames) -> np.ndarray:
    """Metres of chain run at each of ``frames``, from the speed joint's keys (nothing is played)."""
    from . import paths, tracks
    top, k, c, _why = tracks.speed_map(scene, item)
    if top is None:
        return np.zeros(len(frames))
    fc = next((f for f in paths._fcurves(top.motion) if f.data_path == f'["{joints.VALUE}"]'), None)
    if fc is None:
        return np.full(len(frames), k * joints.get_value(top) + c)
    return k * np.array([fc.evaluate(float(f)) for f in frames]) + c


def after_build(scene, frames: int) -> list[str]:
    """The end of a Build (task 0920): a made digging chain that digs but does not run in the film, or runs so fast that it moves on by whole
    links from picture to picture. Warnings."""
    from . import soil, tracks
    out = []
    fps = scene.render.fps / scene.render.fps_base
    first = scene.frame_start
    for item in scene.fresing.tracks:
        if not is_made(item) or not item.enabled or not tracks._alive(scene, item.run):
            continue
        m, _st = solved(item)
        d = travel_over(scene, item, range(first, first + max(2, int(frames))))
        name = tracks.label(item)
        if np.ptp(d) < 1e-6:
            if item.make.what == C.CHAIN and soil.wanted(scene) and soil.row_of(scene, item.run) is not None:
                out.append(f"'{name}' digs but stands still in this film: pick it in 4 Motion > Tracks and belts and press "
                           "Add a Run motor step")
        elif C.strobes(d, m.pitch):
            now = float(np.median(np.abs(np.diff(d)[np.abs(np.diff(d)) > 1e-6]))) * fps
            now, good = (ut.old(v, "speed", "m_s", 2) for v in (now, C.clear_speed(now, m.pitch, fps)))
            out.append(f"'{name}' runs {now}, almost whole links from picture to picture: it seems to stand still in the "
                       f"film. At {good} it is seen running")
    return out


def undraw(scene, item) -> None:
    """What only a made chain has: its shapes, and the block shows again."""
    from . import tracks
    ob = item.make.shapes
    if tracks._alive(scene, ob):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    block = item.make.block
    if tracks._alive(scene, block):
        mod = block.modifiers.get(HIDE)
        if mod is not None:
            block.modifiers.remove(mod)
    drop_unused_trees()


def keep(item) -> dict:
    """What a model update keeps of a made chain."""
    return {**{k: getattr(item.make, k) for k in FIELDS}}


# ---------------------------------------------------------------------------
# what it shows now (the panel, tests, 0868a's machine, the soil)
# ---------------------------------------------------------------------------

def stations_now(item):
    """Its loop at every boom length, as kept: (low, high, pitch, metres of loop at each) or None."""
    f = _state(item).get("fit")
    return None if not f else C.Stations(f[0], f[1], f[2], np.zeros((0, 0, 3)), np.zeros((0, 0, 3)), np.array(f[3:]))


def boom_now(scene, item) -> float:
    """Metres the boom is longer than drawn, at the frame shown."""
    b = _state(item).get("boom") or {}
    j = joints.find(scene, item.make.boom) if item.make.boom else None
    return float(b["k"]) * joints.get_value(j) + float(b["c"]) if b and j is not None else 0.0


def travel_now(scene, item) -> float:
    """Metres of chain run since the start, not wound back to one loop."""
    from . import tracks
    top, k, c, _why = tracks.speed_map(scene, item)
    return 0.0 if top is None else k * joints.get_value(top) + c


def links_now(scene, item) -> int:
    """How many links are drawn at the boom's length now."""
    st = stations_now(item)
    if st is None or len(st.total) < 2:
        return int(item.links)
    at = np.linspace(st.low, st.high, len(st.total))
    return int(math.ceil(float(np.interp(boom_now(scene, item), at, st.total)) / st.pitch - C.SEAM))


def off_formula(scene, item) -> float:
    """How far (m, the worst of its points) what the view draws now is from ``core.chain_make.solid``: tests, the tour, the
    PC check."""
    m, st = solved(item)
    v, _t, _k = C.solid(m, st, travel_now(scene, item), boom_now(scene, item))
    F = place_now(item)
    want = v @ F[:3, :3].T + F[:3, 3]
    ev = item.run.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        got = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", got)
        M = _np(ev.matrix_world)
        got = got.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
    finally:
        ev.to_mesh_clear()
    if len(got) != len(want):
        return float("inf")
    kd = kdtree.KDTree(len(want))
    for i, p in enumerate(want):
        kd.insert(p, i)
    kd.balance()
    return max(kd.find(p)[2] for p in got[::11])


def boom_text(scene, item) -> tuple:
    """(the boom's line in the panel, True when the chain does not close exactly there)."""
    st = stations_now(item)
    if st is None or len(st.total) < 2:
        return "", False
    e = boom_now(scene, item)
    links = float(np.interp(e, np.linspace(st.low, st.high, len(st.total)), st.total)) / st.pitch
    n = int(math.ceil(links - C.SEAM))
    text = f"Boom {'+' if e >= 0.0 else '−'}{ut.mm(abs(e), 0)}: {plural(n, 'link')}"
    if abs(links - round(links)) < 0.02:
        return text + ", closes exactly", False
    a, b = C.fits(st, e)
    at = [f"{'+' if x >= 0.0 else '−'}{ut.mm(abs(x), 0)}" for x in (a, b) if x is not None]
    return text + (f", closes exactly at {' and '.join(at)}" if at else ""), True


def place_now(item) -> np.ndarray:
    """The chain's own place in the world now (4 x 4): x / y the loop's plane, z across it."""
    return _np(flex._world(item.run))


def hull_of(scene, item, teeth: bool = True):
    """For the soil (0861b, tasks/0861/CHAIN-HULLS.md): (points (n, 3), triangles (m, 3)) of one closed, convex body
    round the chain at the boom's length now, in metres in the coordinates of ``place_now`` without its scale. ``teeth``:
    out to the tooth tips; False: to the plates."""
    m, st = solved(item)
    v, t = C.hull(m, st, boom_now(scene, item), teeth)
    M = place_now(item)
    return v * np.linalg.norm(M[:3, :3], axis=0), t


def status(scene, item) -> tuple:
    """(a few words, level) as ``tracks.status``."""
    if item.make.problem:
        return "Not changed: " + item.make.problem, "ERROR"
    if needs_reading(scene, item):
        return "Its wheels move on other joints now: press Read the wheels again (Build does it too)", "WARN"
    if any(w.note for w in item.wheels):
        return f"{plural(item.links, 'link')} on '{tracks_lead(item)}'; see the notes", "WARN"
    return f"{plural(item.links, 'link')} run on '{tracks_lead(item)}'", "OK"


def tracks_lead(item) -> str:
    return item.drive or item.joint


def shown(scene) -> list:
    """The made chains shown in the view (their drawn objects): the exports take them as parts."""
    from . import tracks
    out = []
    for it in scene.fresing.tracks:
        ob = it.run if is_made(it) and it.enabled else None
        if not tracks._alive(scene, ob):
            continue
        try:
            if ob.visible_get():
                out.append(ob)
        except RuntimeError:
            pass
    return out


def web_left_out(scene) -> list:
    from . import tracks
    names = [f"'{tracks.label(t)}'" for t in scene.fresing.tracks if is_made(t) and t.enabled]
    if not names:
        return []
    return [f"the running of {', '.join(names[:3])}{' …' if len(names) > 3 else ''}: on the page "
            f"{'they stand' if len(names) > 1 else 'it stands'} still"]


WEB_PARTS = shown
WEB_LEFT = web_left_out


# ---------------------------------------------------------------------------
# the test model (tests, the PC check, the tour): tools/make_test_chains.py
# ---------------------------------------------------------------------------

TEST_HEAD = (2.9, 0.0, 1.5)                                # m (make_test_chains.NUMBERS)
TEST_TILT, TEST_LENGTH = "Boom tilt", "Boom length"
TEST_MADE = ("Track left", "Track right", "Spare track", "Boom chain", "Arm chain")
TEST_ANIMATION = "Drive and dig"


def set_up_test_model(scene) -> list:
    """``test_chains.step`` as the owner would set it up: the boom's tilt and length, two tracks in place of the blocks,
    a rubber one round the spare wheels, a chain round the boom and one round the arm."""
    def N(name):
        ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
        if ob is None:
            raise RuntimeError(f"the test model has no part '{name}'")
        return ob
    joints.create(scene, "ROTATE", [N("BOOM.ASM")], Vector(TEST_HEAD), Vector((0, 1, 0)), name=TEST_TILT)
    joints.create(scene, "SLIDE", [N("TIP.ASM")], Vector(TEST_HEAD), Vector((1, 0, 0)), name=TEST_LENGTH)
    j = joints.find(scene, TEST_LENGTH)
    j.slide_min, j.slide_max, j.use_limits = 0.0, 1.2, True
    left, right, spare, boom, arm = TEST_MADE
    make(scene, C.TRACK, block=N("TRACK BLOCK L"), name=left)
    make(scene, C.TRACK, block=N("TRACK BLOCK R"), name=right)
    make(scene, C.TRACK, [N("SPARE DRIVE"), N("SPARE IDLER")], name=spare, settings={"kind": "RUBBER"})
    make(scene, C.CHAIN, [N("HEAD WHEEL"), N("NOSE WHEEL")], name=boom)
    make(scene, C.CHAIN, [N("ARM HEAD WHEEL"), N("ARM NOSE WHEEL")], name=arm,
         settings={"pattern": "SPIRAL", "scraper": 9})
    return list(TEST_MADE)


def more_pairs(scene, item):
    """Unclaimed copies of both wheels at the same spacing. Do not mix neighbouring sets."""
    from . import tracks
    if item is None or not is_made(item) or len(item.wheels) != 2:
        return []
    source = [w.part for w in item.wheels]
    if None in source:
        return []
    root = build.model_root_of(source[0])
    if root is None or root != build.model_root_of(source[1]):
        return []
    busy = {w.part for t in scene.fresing.tracks for w in t.wheels}
    memo = {}
    a, b = tracks._wheel_list(source, None, memo)
    span = np.linalg.norm(a["centre"] - b["centre"])
    same_parent = build.logical_parent(source[0]) == build.logical_parent(source[1])
    by_kind = {}
    for ob in scene.objects:
        if ob.type != "MESH" or ob in busy or ob.get(tracks.TAG) or build.model_root_of(ob) != root:
            continue
        if ob.data not in (source[0].data, source[1].data):
            continue
        w = tracks._wheel_list([ob], None, memo)[0]
        by_kind.setdefault(ob.data, []).append(w)
    choices = {}
    for p in by_kind.get(source[0].data, []):
        for q in by_kind.get(source[1].data, []):
            left, right = p["part"], q["part"]
            if left == right or same_parent and build.logical_parent(left) != build.logical_parent(right):
                continue
            if abs(p["radius"] - a["radius"]) > 0.0001 or abs(q["radius"] - b["radius"]) > 0.0001:
                continue
            delta = q["centre"] - p["centre"]
            if abs(np.linalg.norm(delta) - span) > 0.0005 or abs(delta @ p["axis"]) > 0.0005 or abs(
                    p["axis"] @ q["axis"]) < 0.99999:
                continue
            choices.setdefault(left, set()).add(right)
            choices.setdefault(right, set()).add(left)
    pairs, used = [], set()
    for w in sorted(by_kind.get(source[0].data, []), key=lambda x: x["part"].name):
        left = w["part"]
        if left in used or len(choices.get(left, ())) != 1:
            continue
        right = next(iter(choices[left]))
        if len(choices[right]) == 1:
            pairs.append((left, right))
            used.update((left, right))
    return pairs
