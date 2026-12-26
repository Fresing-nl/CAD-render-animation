"""What the web 3D page shows at a spot of a part, worked out from the .glb as the page's renderer does it (task 0737):
the triangle under the spot, its UV, the picture's texture transform and wrap, the colour there. The tests compare it
with what Blender shows at the same spot."""

from __future__ import annotations

import os
import tempfile

import numpy as np

from fresing_render.core import web3d as core


def _trs(node):
    m = np.eye(4)
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    r = core.quat_to_matrix(node.get("rotation", [0, 0, 0, 1]))
    m[:3, :3] = np.asarray(r)[:3, :3] * np.array(node.get("scale", [1, 1, 1]), float)
    m[:3, 3] = node.get("translation", [0, 0, 0])
    return m


def picture(doc, binary, tex) -> np.ndarray:
    """(h, w, 4) in 0 … 1 as stored, row 0 at the top."""
    import bpy
    raw = core.view_bytes(doc, binary, doc["images"][core.texture_image(doc, tex)]["bufferView"])
    fd, path = tempfile.mkstemp(suffix=".webp" if core.is_webp(raw) else ".png")
    with os.fdopen(fd, "wb") as f:
        f.write(raw)
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    os.unlink(path)
    return a.reshape(h, w, 4)[::-1]


def triangles(doc, binary, name):
    """[(corners (m, 3, 3) in Blender's world, uv (m, 3, 2) or None, material)] of the part called ``name``."""
    out = []

    def walk(k, m, inside):
        nd = doc["nodes"][k]
        m = m @ _trs(nd)
        inside = inside or nd.get("name") == name
        if inside and "mesh" in nd:
            for p in doc["meshes"][nd["mesh"]]["primitives"]:
                pos = core.accessor_array(doc, binary, p["attributes"]["POSITION"]).astype(float)
                pos = pos @ m[:3, :3].T + m[:3, 3]
                idx = core.accessor_array(doc, binary, p["indices"]).reshape(-1, 3).astype(int)
                uv = p["attributes"].get("TEXCOORD_0")
                uv = None if uv is None else core.accessor_array(doc, binary, uv).astype(float)[idx]
                world = np.stack([pos[:, 0], -pos[:, 2], pos[:, 1]], 1)          # glTF's Y up -> Blender's Z up
                out.append((world[idx], uv, doc["materials"][p["material"]]))
        for c in nd.get("children", ()):
            walk(c, m, inside)

    for k in doc["scenes"][0]["nodes"]:
        walk(k, np.eye(4), False)
    return out


def info(mat, what="base"):
    return (mat["pbrMetallicRoughness"].get("baseColorTexture") if what == "base" else mat.get("normalTexture"))


def uv_on_picture(tex_info, uv):
    t = (tex_info.get("extensions") or {}).get("KHR_texture_transform", {})
    return uv * np.array(t.get("scale", [1, 1])) + np.array(t.get("offset", [0, 0]))


def shown(doc, binary, name, spots: np.ndarray, normal, what="base") -> np.ndarray:
    """Colours (n, 3) as stored at world ``spots`` (n, 3) of the part's faces that look along ``normal``."""
    out = np.full((len(spots), 3), np.nan)
    cache = {}
    normal = np.asarray(normal, float)
    for tri, uv, mat in triangles(doc, binary, name):
        ti = info(mat, what)
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
        for t in np.flatnonzero(n @ normal > 0.99):
            a, b, c = tri[t]
            e1, e2 = b - a, c - a
            d = spots - a
            g = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
            st = np.linalg.solve(g, np.stack([d @ e1, d @ e2]))
            on = (np.abs(d @ n[t]) < 2e-3) & (st.min(0) > -1e-4) & (st.sum(0) < 1 + 1e-4)
            if not on.any():
                continue
            if ti is None:
                f = mat["pbrMetallicRoughness"].get("baseColorFactor", [1, 1, 1, 1])[:3]
                out[on] = core.linear_to_srgb(np.array(f))
                continue
            s, q = st[0][on], st[1][on]
            p = uv_on_picture(ti, uv[t, 0] + s[:, None] * (uv[t, 1] - uv[t, 0]) + q[:, None] * (uv[t, 2] - uv[t, 0]))
            k = ti["index"]
            if k not in cache:
                cache[k] = picture(doc, binary, k)
            im = cache[k]
            h, w = im.shape[:2]
            smp = doc["samplers"][doc["textures"][k]["sampler"]]
            wrap = [lambda x: x - np.floor(x), lambda x: np.clip(x, 0, 1 - 1e-9)]
            x = wrap[smp.get("wrapS") == core.CLAMP](p[:, 0]) * w
            y = wrap[smp.get("wrapT") == core.CLAMP](p[:, 1]) * h
            out[on] = im[y.astype(int) % h, x.astype(int) % w, :3]
    return out


def blender_shows(ob, mat, spots: np.ndarray, normal, socket="Base Color") -> np.ndarray:
    """The same spots in Blender: a Cycles bake of the look on a copy of ``ob`` whose own UVs are kept and whose bake
    UVs lie flat along ``normal`` (a colour as stored in a picture; "Normal": the leaned normal in the world)."""
    import bpy
    from fresing_render.blender import web3d
    normal = np.asarray(normal, float)
    a = int(np.argmax(np.abs(normal)))
    keep = [k for k in range(3) if k != a]
    me = ob.data.copy()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(ob.matrix_world)
    world = co @ m[:3, :3].T + m[:3, 3]
    lo, hi = world.min(0), world.max(0)
    span = np.maximum((hi - lo)[keep], 1e-6)
    bake = me.uv_layers.new(name="look_test")
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    uv = ((world - lo)[:, keep] / span)[lv]
    face = np.repeat([np.dot(np.array(m[:3, :3]) @ np.array(p.normal), normal) > 0.99 for p in me.polygons],
                     [p.loop_total for p in me.polygons])
    uv[~face] = -5.0
    bake.data.foreach_set("uv", uv.astype(np.float32).ravel())
    N = 1024
    img = bpy.data.images.new("look_test", N, N, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    sc = bpy.context.scene
    bm = web3d._bake_material(mat, socket, "normal" if socket == "Normal" else "color", img)
    cp = ob.copy()
    cp.data = me
    for i in range(len(me.materials)):
        me.materials[i] = bm
    for sl in cp.material_slots:
        sl.link = "DATA"
    sc.collection.objects.link(cp)
    was = sc.render.engine
    if was != "CYCLES":
        sc.render.engine = "CYCLES"
    me.uv_layers.active = bake
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    cp.select_set(True)
    bpy.context.view_layer.objects.active = cp
    sc.cycles.samples = 1
    bpy.context.view_layer.update()
    bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
    px = np.empty(N * N * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(N, N, 4)
    q = (spots - lo)[:, keep] / span
    out = px[np.clip((q[:, 1] * N).astype(int), 0, N - 1), np.clip((q[:, 0] * N).astype(int), 0, N - 1), :3]
    bpy.data.objects.remove(cp)
    bpy.data.meshes.remove(me)
    bpy.data.images.remove(img)
    bpy.data.materials.remove(bm)
    if was != "CYCLES":
        sc.render.engine = was
    return out * 2.0 - 1.0 if socket == "Normal" else core.linear_to_srgb(out)


def u_way(doc, binary, name, normal, axis: int, what="base") -> float:
    """+1 / -1: the picture's u runs along the world's ``axis`` or against it on the faces that look along ``normal``."""
    for tri, uv, mat in triangles(doc, binary, name):
        if info(mat, what) is None:
            continue
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
        for t in np.flatnonzero(n @ np.asarray(normal, float) > 0.99):
            dx, du = tri[t][:, axis] - tri[t][0, axis], uv[t][:, 0] - uv[t][0, 0]
            if abs(dx @ du) > 1e-9:
                return float(np.sign(dx @ du))
    raise AssertionError(f"no face of {name} looks along {normal}")
