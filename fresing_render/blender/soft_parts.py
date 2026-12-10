"""Soft parts – PREP PROTOTYPE (prep P0648, branch ``prep/0648-soft-parts``, never merged).

Proves the design of tasks 0648 / 0649 / 0651 on today's app; the build task writes the real module from
``tasks/0648_prep/DESIGN.md`` and takes from here what it wants.

* ``axial_group()`` – the Geometry Nodes group "FR soft axial" (study 0300's, widened): a spring or bellows on the
  part's OWN object follows the two parts it sits between, read with Object Info – no driver, no Python at play or
  render, works with scripts off and in the render queue. New against the study: the coil body (``Body from`` /
  ``Body to``: hooks and loops ride rigid with their seat), the hand as its own input, the group made once and shared.
  The formula is ``core/soft_parts.axial`` – the tests compare the two point by point.
* ``add(part, seat_a, seat_b, spec)`` – the modifier on a part with the reader's numbers; the seats' points are the
  spring's two ends in each seat's own coordinates, taken at the moment of set-up (the CAD pose).
* Nothing here is saved data of the real design (``FRSoftPart``): the prototype keeps the reader's numbers on the
  modifier only.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

GROUP = "FR soft axial"
MOD = "FR soft"
KIND = "fr_soft"                  # on the part's object: "spring" | "bellows" (prototype)


class _G:
    """A tiny node builder: ``g.math("ADD", a, b)`` takes sockets or numbers and returns the output socket."""

    def __init__(self, name: str):
        self.t = bpy.data.node_groups.new(name, "GeometryNodeTree")
        self.t.is_modifier = True
        self.inp = self.t.nodes.new("NodeGroupInput")
        self.out = self.t.nodes.new("NodeGroupOutput")

    def socket(self, name, kind, default=None, out=False):
        s = self.t.interface.new_socket(name, in_out="OUTPUT" if out else "INPUT", socket_type="NodeSocket" + kind)
        if default is not None:
            s.default_value = default
        return None if out else self.inp.outputs[name]

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        if a is None:
            return
        if isinstance(a, (int, float, tuple)):
            b.default_value = a
        else:
            self.t.links.new(a, b)

    def math(self, op, a, b=None, c=None):
        n = self.node("ShaderNodeMath", operation=op)
        for i, x in enumerate((a, b, c)):
            if x is not None:
                self.link(x, n.inputs[i])
        return n.outputs[0]

    def vec(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.link(a, n.inputs[0])
        if b is not None:
            self.link(b, n.inputs[1])
        if scale is not None:
            self.link(scale, n.inputs["Scale"])
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def mapc(self, v, a, b, c, d):
        n = self.node("ShaderNodeMapRange", clamp=True)
        for i, x in enumerate((v, a, b, c, d)):
            self.link(x, n.inputs[i])
        return n.outputs["Result"]

    def _self_inv(self):
        if not hasattr(self, "_inv"):
            so = self.node("GeometryNodeSelfObject")
            info = self.node("GeometryNodeObjectInfo")
            self.link(so.outputs[0], info.inputs["Object"])
            inv = self.node("FunctionNodeInvertMatrix")
            self.link(info.outputs["Transform"], inv.inputs[0])
            self._inv = inv.outputs[0]
        return self._inv

    def point_in_self(self, obj_socket, local_point):
        """A point given in another object's coordinates, in this object's coordinates (evaluated places)."""
        info = self.node("GeometryNodeObjectInfo")
        self.link(obj_socket, info.inputs["Object"])
        tp = self.node("FunctionNodeTransformPoint")
        self.link(local_point, tp.inputs["Vector"])
        self.link(info.outputs["Transform"], tp.inputs["Transform"])
        tp2 = self.node("FunctionNodeTransformPoint")
        self.link(tp.outputs[0], tp2.inputs["Vector"])
        self.link(self._self_inv(), tp2.inputs["Transform"])
        return tp2.outputs[0]


def axial_group():
    """The shared node group (made once per file; the build task keys it by a version number in its name or a custom
    property, as ``flex._tree`` does)."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None:
        return ng
    g = _G(GROUP)
    geo = g.socket("Geometry", "Geometry")
    g.socket("Geometry", "Geometry", out=True)
    seat_a = g.socket("Seat A", "Object")
    pa_l = g.socket("Seat A point", "Vector")
    seat_b = g.socket("Seat B", "Object")
    pb_l = g.socket("Seat B point", "Vector")
    org = g.socket("Origin", "Vector")
    u = g.socket("Axis", "Vector", (0.0, 0.0, 1.0))
    ref = g.socket("Ref", "Vector", (1.0, 0.0, 0.0))
    side = g.socket("Side", "Vector", (0.0, 1.0, 0.0))      # cross(axis, ref) x hand (+1 right, -1 left)
    L0 = g.socket("Free length", "Float", 0.08)
    z1 = g.socket("Active from", "Float", 0.006)
    z2 = g.socket("Active to", "Float", 0.074)
    phi1 = g.socket("Phase", "Float", 0.0)
    pitch = g.socket("Pitch", "Float", 0.0085)
    wire = g.socket("Wire", "Float", 0.004)
    helix = g.socket("Helix", "Float", 1.0)
    solid = g.socket("Shortest", "Float", 0.0)
    b0 = g.socket("Body from", "Float", 0.0)
    b1 = g.socket("Body to", "Float", 1.0)
    pos = g.node("GeometryNodeInputPosition").outputs[0]

    pa = g.point_in_self(seat_a, pa_l)
    pb = g.point_in_self(seat_b, pb_l)
    d = g.vec("SUBTRACT", pb, pa)
    dl = g.vec("DOT_PRODUCT", d, u)
    L = g.math("MAXIMUM", dl, solid)
    lat = g.vec("SUBTRACT", d, g.vec("SCALE", u, scale=dl))
    q = g.vec("SUBTRACT", pos, org)
    h = g.vec("DOT_PRODUCT", q, u)
    rv = g.vec("SUBTRACT", q, g.vec("SCALE", u, scale=h))
    th = g.math("ARCTAN2", g.vec("DOT_PRODUCT", rv, side), g.vec("DOT_PRODUCT", rv, ref))
    two_pi = 2 * math.pi
    span = g.math("SUBTRACT", z2, z1)
    phi2 = g.math("ADD", phi1, g.math("MULTIPLY", g.math("DIVIDE", span, pitch), two_pi))
    k_dead = g.math("DIVIDE", two_pi, wire)
    below = g.math("MINIMUM", g.math("SUBTRACT", h, z1), 0.0)
    above = g.math("MAXIMUM", g.math("SUBTRACT", h, z2), 0.0)
    phi_est = g.math("ADD", g.math("ADD", phi1, g.mapc(h, z1, z2, 0.0, g.math("SUBTRACT", phi2, phi1))),
                     g.math("MULTIPLY", g.math("ADD", below, above), k_dead))
    kk = g.math("ROUND", g.math("DIVIDE", g.math("SUBTRACT", phi_est, th), two_pi))

    def zc_of(dk):
        phi = g.math("ADD", th, g.math("MULTIPLY", g.math("ADD", kk, dk), two_pi))
        b2 = g.math("MINIMUM", g.math("SUBTRACT", phi, phi1), 0.0)
        a2 = g.math("MAXIMUM", g.math("SUBTRACT", phi, phi2), 0.0)
        return g.math("ADD", g.math("ADD", z1, g.mapc(phi, phi1, phi2, 0.0, span)),
                      g.math("DIVIDE", g.math("ADD", b2, a2), k_dead))

    zc = zc_of(0.0)
    for dk in (-1.0, 1.0):
        other = zc_of(dk)
        nearer = g.math("LESS_THAN", g.math("ABSOLUTE", g.math("SUBTRACT", h, other)),
                        g.math("ABSOLUTE", g.math("SUBTRACT", h, zc)))
        zc = g.math("ADD", zc, g.math("MULTIPLY", nearer, g.math("SUBTRACT", other, zc)))
    # hooks and loops (outside the body) and bellows (Helix 0): the point itself
    in_body = g.math("MULTIPLY", g.math("GREATER_THAN", g.math("ADD", h, 1e-9), b0),
                     g.math("LESS_THAN", g.math("SUBTRACT", h, 1e-9), b1))
    w = g.math("MULTIPLY", helix, in_body)
    zc = g.math("ADD", h, g.math("MULTIPLY", w, g.math("SUBTRACT", zc, h)))
    dz = g.math("SUBTRACT", h, zc)
    grow = g.math("SUBTRACT", L, L0)
    m = g.math("ADD", zc, g.math("MULTIPLY", grow, g.mapc(zc, z1, z2, 0.0, 1.0)))
    h2 = g.math("ADD", m, dz)
    frac = g.mapc(h, 0.0, L0, 0.0, 1.0)
    p2 = g.vec("ADD", g.vec("ADD", pa, g.vec("SCALE", u, scale=h2)), rv)
    p2 = g.vec("ADD", p2, g.vec("SCALE", lat, scale=frac))
    sp = g.node("GeometryNodeSetPosition")
    g.link(geo, sp.inputs["Geometry"])
    g.link(p2, sp.inputs["Position"])
    g.link(sp.outputs[0], g.out.inputs[0])
    return g.t


def _inputs(ng) -> dict:
    return {it.name: it.identifier for it in ng.interface.items_tree
            if getattr(it, "item_type", "") == "SOCKET" and it.in_out == "INPUT" and it.socket_type != "NodeSocketGeometry"}


def _put(mod, identifier, value) -> None:
    try:
        getattr(mod.properties.inputs, identifier).value = value
    except AttributeError:                      # (older builds: the modifier's ID property)
        mod[identifier] = value


def add(part, seat_a, seat_b, spec: dict):
    """The deformer on ``part`` (its own object; the CAD mesh and its looks stay) with the reader's ``spec`` (in the
    part's own coordinates). The two seats' points are the spring's ends where they are now."""
    ng = axial_group()
    mod = part.modifiers.get(MOD) or part.modifiers.new(MOD, "NODES")
    mod.node_group = ng
    ids = _inputs(ng)
    u = Vector(spec["axis"]).normalized()
    org = Vector(spec["origin"])
    ref = Vector(spec["ref"]).normalized()
    hand = 1.0 if spec.get("hand", "right") == "right" else -1.0
    side = u.cross(ref) * hand
    top = org + u * float(spec["free"])
    mw = part.matrix_world
    pa = seat_a.matrix_world.inverted() @ (mw @ org)
    pb = seat_b.matrix_world.inverted() @ (mw @ top)
    spring = spec.get("kind") in ("compression", "extension")
    vals = {"Seat A": seat_a, "Seat A point": pa, "Seat B": seat_b, "Seat B point": pb, "Origin": org, "Axis": u,
            "Ref": ref, "Side": side, "Free length": float(spec["free"]), "Active from": float(spec["z1"]),
            "Active to": float(spec["z2"]), "Phase": float(spec.get("phi1", 0.0)),
            "Pitch": float(spec.get("pitch", 1.0)), "Wire": float(spec.get("wire", 1.0)),
            "Helix": 1.0 if spring else 0.0,
            "Shortest": float(spec.get("solid", spec.get("shortest", 0.0))),
            "Body from": float(spec.get("body0", 0.0)) if spring else -1.0,
            "Body to": float(spec.get("body1", spec["free"])) if spring else 1e9}
    for name, val in vals.items():
        _put(mod, ids[name], val)
    part[KIND] = "spring" if spring else "bellows"
    return mod


def evaluated_points(ob) -> np.ndarray:
    """The part's points as Blender draws them (its own coordinates)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
    finally:
        ev.to_mesh_clear()
    return co.reshape(-1, 3).astype(float)


def mesh_object(name, v, f, coll=None, normals=None):
    """A part-like object from arrays (prototype tests; the import's ``custom_normal`` POINT attribute when given)."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, np.float32).reshape(-1))
    me.loops.add(len(f) * 3)
    me.loops.foreach_set("vertex_index", np.asarray(f, np.int32).reshape(-1))
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, len(f) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if normals is not None:
        a = me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.asarray(normals, np.float32).reshape(-1))
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def matrix(m) -> Matrix:
    return Matrix([list(map(float, row)) for row in np.asarray(m)])
