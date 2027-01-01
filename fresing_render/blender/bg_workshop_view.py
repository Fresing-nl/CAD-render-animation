"""The doll's house of the background "Workshop with overhead crane" (task 0639b; DESIGN Q2 of ``tasks/0639_prep``).

A camera outside the hall sees a cut model: every wall whose **outside** faces the camera is left out of the picture, whole,
with its doors, windows, flashings and downpipes and the tall things that stand along it (racks, bottles, welding bays);
from above the roof goes too, with its steel, lamps and gutters. The crane, its columns, the floor, the yard and the low
benches always stay. Of the hall only the camera's own rays are cut: light, shadows and mirror images are those of the closed
hall (but for the first ``TOUCH`` metres of a ray: a column's back against the wall that is gone would be pitch black). A
thing that is cut goes with its shadow (``WHOLE``), or it leaves a stain on the floor.
Inside the hall nothing is cut.

**One rule, per pixel, in the shader** (so a moving camera needs no key, no driver and no Python): each thing carries its
wall's plane as ONE vector ``V`` – out of the hall, as long as the plane lies from the machine's middle ``C`` – and is
left out when the eye lies beyond that plane: ``(eye - C - V) · V > 0`` (:func:`hidden` is the same in Python). ``V`` = 0:
never. A camera that goes round outside crosses each plane once on the way out and once on the way in – and is then beside
the wall and sees it edge on, so nothing seems to jump.

``V`` is an object property where a whole object belongs to one wall, and a point attribute of the same name where one mesh
holds pieces of every side (``trim``: gutters and downpipes); the shader adds the two up. ``C`` is an object property. A
thing without them is never cut, so another workshop that wears the same looks stays whole.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import workshop as W

GROUP = "FR hall doll's house"
OLD_GROUP = "FR hall cut-away"                  # 0.2.651's round opening
C, V = "fr_hall_c", "fr_hall_v"
WHOLE = "fr_hall_all"                           # 1: cut for every ray – a thing that is gone leaves no shadow
TOUCH = 0.6                                     # m: what stands against a cut wall gets its light through it
OLD = ("fr_hall_r", "fr_cut_c", "fr_cut_r")
NEVER = ("floor", "slab", "yard", "apron", "marking", "columns", "mezzanine")
OF_ROOF = ("roof", "steel", "lamps", "solar")
OF_WALL = ("wall", "flashings", "rails")
AWAY = 0.4                                      # m: how far a wall's axis may lie inside the room's outline


def hidden(eye, centre, v) -> bool:
    """The rule of the shader's group: the camera at ``eye`` does not see what carries ``v``."""
    return sum((float(e) - float(c) - float(w)) * float(w) for e, c, w in zip(eye, centre, v)) > 0.0


# ------------------------------------------------------------------------------------------------- whose wall it is

def walls(ws: W.Workshop, room: str, centre) -> dict:
    """{wall id: V} of the walls that close ``room`` off from the camera. A wall whose line runs through the room (an
    inner corner, a partition) is never left out: a camera inside could lie beyond it."""
    rf = W.room_frames(ws).get(room)
    if rf is None:
        return {}
    mine = {w for i in W.layout(ws) if i.room.id == room for w in i.walls}
    out = {}
    for w in ws.walls:
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        length = math.hypot(bx - ax, by - ay)
        if length < 1e-6:
            continue
        nx, ny = (by - ay) / length, -(bx - ax) / length
        d = (ax - centre[0]) * nx + (ay - centre[1]) * ny
        if d < 0.0:
            nx, ny, d = -nx, -ny, -d
        far = max((x - centre[0]) * nx + (y - centre[1]) * ny for x, y in rf.outline)
        if far > d + AWAY:
            if not (w.bulge and w.id in mine and far <= d + abs(w.bulge) * length / 2.0 + AWAY):
                continue
            d = far
        if d > 0.05:
            out[w.id] = (nx * d, ny * d, 0.0)
    return out


def _top(ob) -> float:
    return max(float((ob.matrix_world @ v.co).z) for v in ob.data.vertices) if len(ob.data.vertices) else 0.0


def planes(scene, ws, room: str, centre) -> dict:
    """{object: V} for the hall's own objects and its doors, ``None`` for a mesh with pieces of every side."""
    from . import maker_doors as MD
    from . import maker_looks
    from . import maker_workshop as MW
    from ..core import bg_workshop
    side = walls(ws, room, centre)
    if (bg_workshop.record(ws) or {}).get("size") == "SMALL":
        # The open door fills almost all of the end wall. Look through it.
        side.pop(bg_workshop.END_WALL, None)
    wall_of = {o.id: o.wall for o in ws.openings}
    obs = {n: ob for n, ob in MW.objects(scene).items() if ob.type == "MESH" and ob.data is not None}
    none, out = (0.0, 0.0, 0.0), {}
    for name, ob in obs.items():
        head, _s, rest = name.partition(" ")
        if name.startswith(NEVER):
            continue
        if head in OF_WALL:
            out[ob] = side.get(rest, none)
        elif head == "opening":
            out[ob] = side.get(wall_of.get(rest.split(" ")[0], ""), none)
        elif head in OF_ROOF or head == "trim":
            roof = obs.get(f"roof {rest}")
            up = (0.0, 0.0, max(0.0, _top(roof) - centre[2])) if roof is not None else none
            out[ob] = up
            if head == "trim":
                _pieces(ob, side, up, centre)
                out[ob] = None
    for ob in maker_looks.door_pieces(scene):
        out[ob] = side.get(wall_of.get(str(ob[MD.KEY_TAG]).split("/")[0], ""), none)
    return out


def _pieces(ob, side: dict, up, centre) -> None:
    """Write ``V`` on the points of a mesh that runs round the hall, a piece at a time: what comes down a wall (a
    downpipe) goes with that wall, the rest with the roof."""
    me = ob.data
    n = len(me.vertices)
    if n == 0:
        return
    co, ed = np.empty(n * 3, np.float32), np.empty(len(me.edges) * 2, np.int32)
    me.vertices.foreach_get("co", co)
    me.edges.foreach_get("vertices", ed)
    M = np.array(ob.matrix_world)
    co, ed = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], ed.reshape(-1, 2)
    piece = np.arange(n)
    while len(ed):                                          # the smallest point number of each piece runs through it
        was = piece.copy()
        low = np.minimum(piece[ed[:, 0]], piece[ed[:, 1]])
        np.minimum.at(piece, ed[:, 0], low)
        np.minimum.at(piece, ed[:, 1], low)
        piece = piece[piece]
        if np.array_equal(was, piece):
            break
    ids, inv = np.unique(piece, return_inverse=True)
    lo, hi = np.full((len(ids), 3), np.inf), np.full((len(ids), 3), -np.inf)
    np.minimum.at(lo, inv, co)
    np.maximum.at(hi, inv, co)
    vs = np.tile(np.array(up, float), (len(ids), 1))
    eaves = float(lo[:, 2].max())
    sides = [np.array(v) for v in side.values()]
    for k in range(len(ids)):
        size, mid = hi[k] - lo[k], (lo[k] + hi[k]) / 2.0
        if not sides or max(size[0], size[1]) > 1.5 or lo[k, 2] > eaves - 0.05:
            continue                                        # (a gutter, a verge, a ridge cap)
        # a pipe at a corner is near two walls: it hangs on the one it stands in front of
        out = [float((mid - centre)[:2] @ v[:2]) / math.hypot(*v[:2]) - math.hypot(*v[:2]) for v in sides]
        if -1.0 < max(out) < 1.0:
            vs[k] = sides[int(np.argmax(out))]
    a = me.attributes.get(V)
    if a is None or a.data_type != "FLOAT_VECTOR" or a.domain != "POINT":
        if a is not None:
            me.attributes.remove(a)
        a = me.attributes.new(V, "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", vs[inv].astype(np.float32).ravel())
    me.update()


# ------------------------------------------------------------------------------------------------------- in the scene

def _same(ob, key, v) -> bool:
    have = ob.get(key)
    return have is not None and len(have) == 3 and all(abs(a - b) < 1e-9 for a, b in zip(have, v))


def carry(ob, centre, v, whole: bool = False) -> None:
    """``ob`` goes with the plane ``v`` (None: its points say it), and every look it wears knows how. ``whole``: with its
    shadow."""
    for k in OLD:
        if k in ob:
            del ob[k]
    if not _same(ob, C, centre):
        ob[C] = [float(x) for x in centre]
    if whole and WHOLE not in ob:
        ob[WHOLE] = 1.0
    if v is None:
        if V in ob:
            del ob[V]
    elif not _same(ob, V, v):
        ob[V] = [float(x) for x in v]
    if v is None or any(v):
        for mat in ob.data.materials:
            if mat is not None and ("fr_ws_key" in mat or "fr_env" in mat):
                see_through(mat)


def let_go(ob) -> None:
    """``ob`` is never cut any more."""
    for k in (C, V, WHOLE) + OLD:
        if k in ob:
            del ob[k]
    a = ob.data.attributes.get(V) if ob.type == "MESH" else None
    if a is not None:
        ob.data.attributes.remove(a)


def see_through(mat) -> None:
    """The group at the end of a look, once."""
    nt = mat.node_tree
    if nt is None or mat.library is not None or nt.nodes.get(GROUP) is not None:
        return
    old = nt.nodes.get(OLD_GROUP)
    if old is not None:                                     # a hall made with 0.2.651
        old.node_tree, old.name, old.label = group(), GROUP, GROUP
        return
    out = nt.get_output_node("ALL")
    if out is None or not out.inputs["Surface"].is_linked:
        return
    came = out.inputs["Surface"].links[0].from_socket
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree, g.name, g.label = group(), GROUP, GROUP
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g.outputs["Cut"], mix.inputs[0])
    nt.links.new(came, mix.inputs[1])
    nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def group():
    """1 where the camera must not see the surface (:func:`hidden`), for camera rays – and for the light of
    what touches it (``TOUCH``), or every ray (``WHOLE``)."""
    g = bpy.data.node_groups.get(GROUP)
    if g is not None and g.library is None:
        return g
    g = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    g.interface.new_socket("Cut", in_out="OUTPUT", socket_type="NodeSocketFloat")

    def node(kind, *args, **kw):
        n = g.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        for i, v in enumerate(args):
            if isinstance(v, bpy.types.NodeSocket):
                g.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n

    def vec(op, *args):
        return node("ShaderNodeVectorMath", *args, operation=op).outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def read(kind, name):
        return node("ShaderNodeAttribute", attribute_type=kind, attribute_name=name).outputs["Vector"]

    # the camera's place, the same for every kind of ray: the camera's own origin in the world
    eye = node("ShaderNodeVectorTransform", (0.0, 0.0, 0.0), vector_type="POINT", convert_from="CAMERA",
               convert_to="WORLD").outputs[0]
    v = vec("ADD", read("OBJECT", V), read("GEOMETRY", V))
    beyond = vec("DOT_PRODUCT", vec("SUBTRACT", vec("SUBTRACT", eye, read("OBJECT", C)), v), v)
    def m(op, *args):
        return node("ShaderNodeMath", *args, operation=op).outputs[0]

    path = node("ShaderNodeLightPath").outputs
    whole = node("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=WHOLE).outputs["Fac"]
    rays = m("MAXIMUM", m("MAXIMUM", path["Is Camera Ray"], whole), m("LESS_THAN", path["Ray Length"], TOUCH))
    out = node("NodeGroupOutput")
    g.links.new(m("MULTIPLY", m("GREATER_THAN", beyond, 0.0), rays), out.inputs[0])
    return g
