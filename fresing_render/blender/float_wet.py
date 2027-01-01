"""The ring of foam and the wet band of a thing that floats (task 0840b), cheap: two small meshes under its empty.

* The **ring** is a flat strip round its waterline (still water). Geometry nodes put each of its points straight up or down
  onto the sea's own drawn surface – the way of the hull foam (task 0401) –, so it lies on the wave wherever the thing goes.
* The **band** is a copy of its skin up to a little over the waterline, 2 mm out: dark and glossy, gone at the top.

Both are made from how the thing lies in still water, hide with it, throw no shadow and cannot be clicked. ``fr_k`` 0 … 1 is
how strong they are: 0 for what still hangs in a crane, switched by a driver at Build."""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix

from ..core import sea as sea_core

ROLE = "fr_float"                 # "ring" / "band"
SIG = "fr_float_sig"
K = "fr_k"
GROUP = "FR Float on the water"
MATS = {"ring": "FR Float foam", "band": "FR Float wet"}
VERSION = 1
MAX_TRIS = 80_000                 # a band with more is left out
ROWS = np.array([-0.35, 0.0, 0.14, 0.32, 0.55, 0.85, 1.25, 1.8])


def _remove_mesh_object(ob) -> None:
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def remove(ob) -> None:
    if ob.get(ROLE) in MATS:
        _remove_mesh_object(ob)


def of(cog) -> dict:
    return {c.get(ROLE): c for c in cog.children if c.get(ROLE) in MATS}


def wanted(scene) -> bool:
    from . import floaters
    return bool(floaters.settings(scene).wet) and len(floaters.items(scene)) <= floaters.WET_MAX \
        and floaters.sea_object() is not None


def sync(scene) -> None:
    """The rings and bands as they should be now."""
    from . import floaters
    on = wanted(scene)
    sea_ob = floaters.sea_object()
    for it in floaters.items(scene):
        cog = floaters.body_empty(it)
        if cog is None:
            continue
        b = floaters.body(scene, it) if on else ""
        lie = floaters.lies(scene, it) if not isinstance(b, str) else None
        if lie is None or lie.sinks[0]:
            for c in of(cog).values():
                remove(c)
            continue
        _make(scene, it, cog, b, lie)
        if not scene.fresing.anim_baked:
            for c in of(cog).values():
                c.driver_remove(f'["{K}"]')
                c[K] = 1.0 if it.start == "WATER" else 0.0
    if on:
        g = _group(sea_ob)
        for it in floaters.items(scene):
            cog = floaters.body_empty(it)
            ring = of(cog).get("ring") if cog is not None else None
            if ring is not None:
                m = ring.modifiers.get("On the water") or ring.modifiers.new("On the water", "NODES")
                if m.node_group != g:
                    m.node_group = g
        from . import surroundings
        mat = bpy.data.materials.get(MATS["ring"])
        if mat is not None:
            surroundings._drive_time(mat, scene, bool(scene.fresing.sea_moving))


def build(scene) -> None:
    """Build: what is let go in the film gets its foam and its wet band from that moment."""
    from . import floaters
    for it in floaters.items(scene):
        cog = floaters.body_empty(it)
        if cog is None or it.start != "RELEASE":
            continue
        for c in of(cog).values():
            floaters.step_driver(c, f'["{K}"]', floaters.release_frame(scene, it))


# ---- the shapes ------------------------------------------------------------------------------------------------------

def _wet_height(scene, lie) -> float:
    from . import surroundings
    bft = surroundings.sea_wind(scene.fresing)[0]
    calm = scene.fresing.env_detail != "DETAILED"
    return float(min(0.05 + (0.0 if calm else 0.012 * bft * bft), 0.35 * max(float(lie.freeboard[0]), 0.05) + 0.02))


def _strength(scene) -> float:
    from . import surroundings
    if scene.fresing.env_detail != "DETAILED":
        return 0.25
    return float(np.clip(0.3 + 0.12 * surroundings.sea_wind(scene.fresing)[0], 0.3, 1.0))


def _make(scene, it, cog, b, lie) -> None:
    from . import floaters
    R = lie.R[0] @ b.turn.T                                         # the thing's own axes -> the world, lying
    up, z = R[2], float(lie.z[0])
    top, k = _wet_height(scene, lie), _strength(scene)
    sig = repr((np.round(b.cog, 5).tolist(), np.round(up, 4).tolist(), round(z, 4), round(top, 3), round(k, 2),
                floaters._print(scene, it.obj), VERSION))
    have = of(cog)
    if len(have) == 2 and all(c.get(SIG) == sig for c in have.values()):
        return
    if len(have) == 1 and have.get("ring") is not None and have["ring"].get(SIG) == sig:     # (too many triangles: no band)
        return
    tris = [((P - b.cog)[T]) for P, T, _m in floaters.shapes(scene, it.obj)]       # (m, 3, 3) from the centre of gravity
    q = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
    h = q @ up + z                                                  # height over the still water
    ring, w = _ring(q, h, R, z)
    part = _hide_like(scene, it.obj)
    for role, data in (("ring", ring), ("band", _band(q, h, top))):
        ob = have.get(role)
        if data is None:
            if ob is not None:
                remove(ob)
            continue
        ob = _object(scene, ob, cog, role, floaters.name_of(it.obj), part)
        _fill(ob.data, *data)
        ob[SIG] = sig
        ob["fr_amount"] = k if role == "ring" else top


def _hide_like(scene, ob):
    from . import floaters
    parts = [ob] if ob.type == "MESH" else floaters._parts(scene, ob)
    return max(parts, key=lambda o: float(np.prod(o.dimensions)) if len(parts) < 200 else 0.0)


def _object(scene, ob, cog, role: str, name: str, part):
    from . import decals
    if ob is None:
        me = bpy.data.meshes.new(f"FR float {role} {name}")
        ob = bpy.data.objects.new(me.name, me)
        ob[ROLE] = role
        ob[K] = 1.0
        cog.users_collection[0].objects.link(ob)
        ob.parent = cog
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.hide_select = True
        for a in ("visible_shadow", "visible_diffuse", "visible_transmission"):
            if hasattr(ob, a):
                setattr(ob, a, False)
        me.materials.append(material(role))
        ob[decals.PROP_OFF] = 0
        decals.hide_with_part(ob, part)
    return ob


def _fill(me, points, faces, attrs) -> None:
    n, m, k = len(points), len(faces), faces.shape[1]
    me.clear_geometry()
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.asarray(points, np.float32).ravel())
    me.loops.add(m * k)
    me.loops.foreach_set("vertex_index", np.asarray(faces, np.int32).ravel())
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, m * k, k, dtype=np.int32))
    for name, v in attrs.items():
        v = np.asarray(v, np.float32)
        a = me.attributes.new(name, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "POINT")
        a.data.foreach_set("vector" if v.ndim == 2 else "value", v.ravel())
    me.update(calc_edges=True)


def _ring(q, h, R, z):
    """(points, quads, attributes) of the strip round the waterline, from the centre of gravity, and its width."""
    from . import surroundings
    w = q @ R.T                                                     # as it lies: x, y level
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        cross = h[:, a] * h[:, b] < 0.0
        f = (h[cross, a] / (h[cross, a] - h[cross, b]))[:, None]
        pts.append((w[cross, a] + (w[cross, b] - w[cross, a]) * f)[:, :2])
    pts = np.concatenate(pts)
    if len(pts) < 3 or np.ptp(pts, axis=0).min() < 0.02:
        return None, 0.0
    hull = surroundings._convex_hull(pts)
    if len(hull) < 3:
        return None, 0.0
    x, y = hull[:, 0], hull[:, 1]
    area = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    width = float(np.clip(0.13 * np.sqrt(area), 0.04, 1.5))
    line = np.linalg.norm(np.roll(hull, -1, axis=0) - hull, axis=1).sum()
    ring = surroundings._resample(hull, max(line / 120.0, 0.6 * width))
    n = len(ring)
    along = np.roll(ring, -1, axis=0) - np.roll(ring, 1, axis=0)
    out = np.stack([along[:, 1], -along[:, 0]], axis=1)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    p = np.concatenate([np.column_stack([ring + out * (r * width), np.full(n, -z)]) for r in ROWS])
    i = np.arange(n)
    quads = np.concatenate([np.stack([j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n], 1)
                            for j in range(len(ROWS) - 1)])
    return (p @ R, quads, {"fr_d": np.repeat(ROWS, n), "fr_p": p / max(width, 0.1)}), width


def _band(q, h, top: float):
    """(points, triangles, attributes) of the skin up to ``top`` over the still water, 2 mm out."""
    pick = h.min(axis=1) < top
    if not pick.any() or pick.sum() > MAX_TRIS:
        return None
    q, h = q[pick], h[pick]
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    p = (q + 0.002 * n[:, None, :]).reshape(-1, 3)
    return p, np.arange(len(p)).reshape(-1, 3), {"fr_h": h.ravel()}


# ---- nodes -----------------------------------------------------------------------------------------------------------

def _group(sea_ob):
    from . import surroundings
    g = bpy.data.node_groups.get(GROUP)
    if g is None or g.library is not None or g.get("fr_version") != VERSION:
        if g is None or g.library is not None:
            g = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
            g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
            g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        g.nodes.clear()
        surroundings._hull_foam_nodes(g, sea_ob, [], True, 0.0, 1.0)      # (read from the drawn sea: no waves needed)
        g["fr_version"] = VERSION
    for n in g.nodes:                                               # (the sea may have been made anew)
        if n.bl_idname == "GeometryNodeObjectInfo" and not n.inputs["Object"].is_linked \
                and n.inputs["Object"].default_value != sea_ob:
            n.inputs["Object"].default_value = sea_ob
    return g


def material(role: str):
    from . import surroundings as sur
    mat = bpy.data.materials.get(MATS[role])
    if mat is not None and mat.get("fr_version") == VERSION and mat.library is None:
        return mat
    if mat is None or mat.library is not None:
        mat = bpy.data.materials.new(MATS[role])
    mat.use_nodes = True
    t = sur._NT(mat)
    b = sur._NB(t.nt)

    def attr(name, kind="GEOMETRY", out="Fac"):
        return b.new("ShaderNodeAttribute", attribute_type=kind, attribute_name=name).outputs[out]
    on, amount = attr(K, "OBJECT"), attr("fr_amount", "OBJECT")
    if role == "ring":
        tv = b.new("ShaderNodeValue")
        tv.name = "fr_time"
        p, d = attr("fr_p", out="Vector"), attr("fr_d")

        def noise(scale, detail, speed):
            n = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
            n.inputs["Scale"].default_value = scale
            n.inputs["Detail"].default_value = detail
            n.inputs["Roughness"].default_value = 0.65
            b.put(n.inputs["Vector"], p)
            b.put(n.inputs["W"], b.math("MULTIPLY", tv.outputs[0], speed))
            return n.outputs["Fac"]
        edge = b.math("MULTIPLY_ADD", b.math("SUBTRACT", noise(0.45, 3.0, 0.35), 0.5), 2.2, d)
        lace = b.ramp(noise(2.4, 6.0, 0.5), 0.40, 0.62, 0.0, 1.0, smooth=True)
        near = b.ramp(d, 0.0, 0.35, 0.55, 0.0)                      # (right at the skin it is whole)
        a = b.math("MULTIPLY", b.ramp(edge, 0.1, 1.2, 1.0, 0.0, smooth=True), b.math("MAXIMUM", lace, near))
        alpha = b.math("MULTIPLY", b.math("MULTIPLY", a, amount), on)
        face = sur._principled(t, sea_core.FOAM, 0.6)
    else:
        h = attr("fr_h")
        geo = b.new("ShaderNodeNewGeometry")
        n = b.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 5.0
        n.inputs["Detail"].default_value = 3.0
        co = b.new("ShaderNodeTexCoord").outputs["Object"]
        b.put(n.inputs["Vector"], co)
        ragged = b.math("MULTIPLY_ADD", b.math("SUBTRACT", n.outputs["Fac"], 0.5), b.math("MULTIPLY", amount, 0.8), h)
        a = b.ramp(ragged, b.math("MULTIPLY", amount, 0.55), amount, 0.42, 0.0, smooth=True)
        front = b.math("SUBTRACT", 1.0, geo.outputs["Backfacing"])
        alpha = b.math("MULTIPLY", b.math("MULTIPLY", a, front), on)
        face = sur._principled(t, (0.012, 0.016, 0.018), 0.12)
    clear = t.node("ShaderNodeBsdfTransparent")
    mix = t.node("ShaderNodeMixShader", Fac=alpha)
    t.link(clear.outputs[0], mix.inputs[1])
    t.link(face, mix.inputs[2])
    out = t.node("ShaderNodeOutputMaterial")
    t.link(mix.outputs[0], out.inputs["Surface"])
    mat["fr_version"] = VERSION
    return mat
