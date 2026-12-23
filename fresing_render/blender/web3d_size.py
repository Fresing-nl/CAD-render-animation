"""Looks baked at their own size for the web 3D page (task 0737; the sizes: ``core/web3d_size.py``).

``find`` tells which looks of an export have a size of their own: a picture material (``texture_material``: its picture
covers ``size_m`` metres) and the workshop's looks (``maker_looks``: drawn on the faces' UVs in metres). ``bake`` bakes
one such look: all its fed inputs beside each other on an object of its own, laid as the look lies in the project – a
wall's look upright with its foot at the floor, a floor's flat at its place with its wear map. ``corner_uv`` gives the
triangles of such a look the coordinates it is drawn in; every other look keeps the 20 cm tiles, bit for bit.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import web3d as core
from ..core import web3d_size as ws

METRES = "metres"              # the UV layer of the workshop's meshes (maker_workshop.write_mesh, maker_doors)


class Sized:
    """A look with a size of its own: its ``tile``; ``coords``: "uv" (the mesh's UVs in metres), "xy" (the object's
    x, y) or "box" (a picture on every side); ``rule`` / ``box``: a workshop look's; ``ob``: a part that wears it."""

    def __init__(self, tile, coords, rule=None, box=None, ob=None):
        self.tile, self.coords, self.rule, self.box, self.ob = tile, coords, rule, box, ob


def picture_size(mat) -> tuple[float, bool] | None:
    """(metres per picture, turned) of a picture material, None for any other. The Mapping node says it (the user may
    have changed it there), else the size the material was made with."""
    from . import texture_material
    data = mat.get(texture_material.KEY) if mat is not None else None
    if not data:
        return None
    try:
        size = float(dict(data).get("size_m") or 0.0)
    except (TypeError, ValueError):
        return None
    turned = False
    for nd in (mat.node_tree.nodes if mat.node_tree is not None else ()):
        if nd.type == "MAPPING" and any(l.to_node.type == "TEX_IMAGE" for o in nd.outputs for l in o.links):
            s = tuple(float(v) for v in nd.inputs["Scale"].default_value)
            if s[0] > 1e-6 and max(abs(v - s[0]) for v in s) < 1e-5 * s[0]:
                size = 1.0 / s[0]
            turned = max(abs(float(v)) for v in nd.inputs["Rotation"].default_value) > 1e-6
            break
    return (size, turned) if size > 0.0 else None


def workshop_rule(mat):
    """The rule of a workshop look's material (its key: ``core/workshop_looks.Resolved.key``), or None."""
    from ..core import workshop_looks as WL
    key = str(mat.get("fr_ws_key", "")) if mat is not None else ""
    if not key or key.startswith("plain "):
        return None
    head, _, tail = key.partition("/")
    lid = head.partition(":")[0]
    lk = WL.LOOK.get(lid) or WL.FIXED.get(lid) or next((y for y in WL.YARD.values() if y.id == lid), None)
    if lk is None:
        return None
    recipe = WL.ROOF_RECIPES.get(lk.recipe, lk.recipe) if tail == "roof" else lk.recipe
    return ws.workshop_rule(recipe, lk.id, lk.numbers)


def _face_uv(me, coords: str):
    """(coordinates per triangle corner (m, 3, 2) in metres, material index per triangle) or None."""
    lt = me.loop_triangles
    m = len(lt)
    if not m:
        return None
    mi = np.empty(m, np.int32)
    lt.foreach_get("material_index", mi)
    if coords == "xy":
        tv = np.empty(m * 3, np.int32)
        lt.foreach_get("vertices", tv)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        return co.reshape(-1, 3)[tv, :2].reshape(m, 3, 2), mi
    layer = me.uv_layers.get(METRES)
    if layer is None:
        return None
    loops = np.empty(m * 3, np.int32)
    lt.foreach_get("loops", loops)
    uv = np.empty(len(me.loops) * 2, np.float32)
    layer.data.foreach_get("uv", uv)
    return uv.reshape(-1, 2)[loops].reshape(m, 3, 2), mi


def find(looks: dict, parts: list, mesh_of, size_of) -> dict:
    """{look name: Sized} of ``looks`` ({material name: web3d.Look}). ``mesh_of(ob)``: the mesh the export writes;
    ``size_of(material)``: the texture size it gets (px)."""
    from . import web3d
    out: dict = {}
    rules: dict = {}
    for name, lk in looks.items():
        if not lk.src or lk.file_image is not None or lk.finish:
            continue
        got = picture_size(lk.mat)
        if got is not None:
            size = size_of(lk.mat)
            most = size if web3d.is_pack_material(lk.mat) else ws.MAX_SIDE       # a pack look: never above its cap
            out[name] = Sized(ws.picture_tile(got[0], size, got[1], most), "box")
            continue
        rule = workshop_rule(lk.mat)
        if rule is not None:
            rules[name] = rule
    if not rules:
        return out
    boxes: dict = {}
    read: dict = {}
    for ob in parts:
        names = [sl.material.name if sl.material is not None else "" for sl in ob.material_slots]
        if not any(n in rules for n in names):
            continue
        me = mesh_of(ob)
        for coords in {rules[n].coords for n in names if n in rules}:
            k = (me.name_full, coords)
            if k not in read:
                read[k] = _face_uv(me, coords)
            if read[k] is None:
                continue
            uv, mi = read[k]
            for slot in np.unique(mi):
                n = names[slot] if 0 <= slot < len(names) else ""
                if n not in rules or rules[n].coords != coords:
                    continue
                p = uv[mi == slot].reshape(-1, 2)
                lo, hi = p.min(0), p.max(0)
                if n in boxes:
                    a, b, _ob = boxes[n]
                    lo, hi, ob_ = np.minimum(a, lo), np.maximum(b, hi), _ob
                else:
                    ob_ = ob
                boxes[n] = (lo, hi, ob_)
    for n, (lo, hi, ob) in boxes.items():
        box = tuple(float(v) for v in (*lo, *hi))
        out[n] = Sized(ws.plan(rules[n], box, size_of(looks[n].mat)), rules[n].coords, rules[n], box, ob)
    return out


def bake(baker, lk, sized: Sized, jobs: list) -> dict:
    """The fed inputs of one look as pictures of its own size. ``jobs``: (key, Principled input, kind). Returns
    {key: (h, w, 4) floats, row 0 at the bottom}, its edges joined."""
    from . import web3d
    t = sized.tile
    w, h = t.w + t.eu, t.h + t.ev
    pu, pv = t.pu * w / t.w, t.pv * h / t.h
    wall = sized.rule is not None and sized.rule.plane == "wall"
    n = len(jobs)
    img = baker._image(w * n, h)
    me = bpy.data.meshes.new(web3d.BAKE_NAME)
    baker.ids.append(me)
    corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    flat = [(t.u0 + a * pu, t.v0 + b * pv) for a, b in corners]
    place = (lambda u, v: (u, 0.0, v)) if wall else (lambda u, v: (u, v, 0.0))
    verts = [place(u, v) for _ in range(n) for u, v in flat]
    if wall:          # the box of the whole wall (the look reads how near its top and its ends a spot is)
        top = sized.box[3] if t.clamp_v else t.v0 + 20.0 * pv
        verts += [(t.u0 - 20.0 * pu, -1.0, 0.0), (t.u0 + 21.0 * pu, 1.0, top)]
    me.from_pydata(verts, [], [tuple(range(4 * k, 4 * k + 4)) for k in range(n)])
    metres = me.uv_layers.new(name=METRES)
    atlas = me.uv_layers.new(name="atlas")
    for k, poly in enumerate(me.polygons):
        for li, (a, b), uv in zip(poly.loop_indices, corners, flat):
            metres.data[li].uv = uv
            atlas.data[li].uv = ((k + a) / n, b)
        poly.material_index = k
    metres.active_render = True                    # what the look reads …
    me.uv_layers.active = atlas                    # … and where it is baked to
    for _key, sock, kind in jobs:
        m = web3d._bake_material(lk.mat, sock, kind, img)
        baker.ids.append(m)
        me.materials.append(m)
    ob = baker._object(me)
    if wall:                                       # lying flat: the relief comes out as the page reads it
        ob.rotation_euler = (-np.pi / 2, 0.0, 0.0)
    if t.whole and sized.ob is not None:           # a floor's own numbers: where its wear map lies
        for name in web3d._object_attrs(lk.mat.node_tree):
            if name in sized.ob:
                ob[name] = sized.ob[name]
    try:
        baker._run(ob)
        px = np.empty(w * n * h * 4, np.float32)
        img.pixels.foreach_get(px)
    finally:
        baker.scene.collection.objects.unlink(ob)
    px = px.reshape(h, w * n, 4)
    return {key: ws.join_edges(px[:, k * w:(k + 1) * w], t) for k, (key, _s, _k) in enumerate(jobs)}


def finish(a: np.ndarray, kind: str):
    """A baked picture -> its values, or None when it is one number (``web3d.finish_tile`` without the 20 cm fade)."""
    from . import web3d
    return web3d.finish_tile(a, kind, decal=True)


def corner_uv(me, co: np.ndarray, vert: np.ndarray, mi: np.ndarray, uv: np.ndarray, coords: list,
              shut: np.ndarray | None = None) -> tuple[np.ndarray, bool]:
    """``uv`` (corners, 2; 20 cm tiles) with the triangles of sized looks in their own coordinates. ``coords``: per
    material slot "box" / "uv" / "xy" / "". ``shut``: the points of a bent door when it is shut (a picture lies on it
    as then). Returns (uv, changed?)."""
    want = np.array([coords[s] if 0 <= s < len(coords) else (coords[0] if coords else "") for s in mi], dtype="U3")
    changed = False
    out = uv.reshape(-1, 3, 2)
    for c in ("box", "uv", "xy"):
        sel = want == c
        if not sel.any():
            continue
        if c == "box":
            tri = vert.reshape(-1, 3)[sel]
            new = ws.picture_uv(co if shut is None else shut, tri)
        else:
            got = _face_uv(me, c)
            if got is None:
                continue
            new = (got[0][sel] / core.TILE_M).astype(np.float32)
        if not changed:
            out = out.copy()
        out[sel] = new
        changed = True
    return out.reshape(-1, 2), changed
