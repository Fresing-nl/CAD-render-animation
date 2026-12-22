"""The far model: at most 300 triangles and one small picture (800 x 440) painted by looking at the near model from four sides.
Paint stays a mask in the picture, so every far vehicle can have its own colour."""
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
import kit, looks
from kit import *

PX = 60.0
W, H = 800, 440


def tone(key):
    if key.startswith("body"):
        return (1, 1, 1), 1.0, 0.0
    if key in ("glass", "frit", "clear", "smoke", "mirror"):
        return (.02, .024, .028), 0.0, 1.0
    if key == "rubber":
        return (.02, .02, .02), 0, 0
    c = {"lens_red": (.45, .01, .01), "lens_amber": (.8, .25, .02), "lens_white": (.7, .7, .7), "lens_glass": (.7, .72, .75)}.get(key)
    c = c or looks.PLAIN[key][0]
    return c, 0.0, .3 if key in ("gloss", "chrome") else 0.0


def picture(parts, name):
    V = np.concatenate([p.V for p in parts])
    mats = sorted({p.mat for p in parts})
    T, M, n = [], [], 0
    for p in parts:
        T.append(p.T + n), M.append(np.full(len(p.T), mats.index(p.mat)))
        n += len(p.V)
    T, M = np.concatenate(T), np.concatenate(M)
    tab = np.array([(*tone(m)[0], tone(m)[1], tone(m)[2]) for m in mats])
    bvh = BVHTree.FromPolygons(V.tolist(), T.tolist())
    lo, hi = V.min(0) - .02, V.max(0) + .02
    col, msk = np.zeros((H, W, 4), np.float32), np.zeros((H, W, 4), np.float32)
    col[..., 3] = msk[..., 3] = 1
    L, B, Z = (int(np.ceil((hi - lo)[c] * PX)) for c in range(3))
    views = {"side": (0, 0, L, Z, 0, 2, (0, -1, 0)), "front": (L, 0, B, Z, 1, 2, (-1, 0, 0)), "back": (L + B, 0, B, Z, 1, 2, (1, 0, 0)), "top": (0, Z, L, B, 0, 1, (0, 0, -1))}
    assert L + 2 * B <= W and Z + B <= H, (L, B, Z)
    for u0, v0, w, h, a, b, d in views.values():
        o = np.where(np.array(d) < 0, hi + 1, lo - 1).astype(float)
        for j in range(h):
            for i in range(w):
                p = o.copy()
                p[a], p[b] = lo[a] + (i + .5) / PX, lo[b] + (j + .5) / PX
                r = bvh.ray_cast(p, d)
                if r[0] is not None:
                    c = tab[M[r[2]]]
                    sh = 1.0
                    col[v0 + j, u0 + i, :3] = c[:3] * sh
                    msk[v0 + j, u0 + i, 0], msk[v0 + j, u0 + i, 1] = c[3], c[4]
                else:
                    col[v0 + j, u0 + i, :3] = .015
    ims = []
    for nm, A in ((name + " colour", col), (name + " mask", msk)):
        im = bpy.data.images.new(nm, W, H, float_buffer=False, is_data=True)
        im.pixels.foreach_set(A.ravel())
        im.pack()
        ims.append(im)
    return ims, lo, hi, views


def shell(S, boxes, axles, limit=300):
    """The skin with very few triangles + boxes + eight-sided wheels -> corner lists (points, normals)."""
    tris_ = []
    nw = 28
    room = limit - 12 * len(boxes) - nw * len(axles)
    tol = .02
    while True:
        M = S.solid.simplify(tol)
        if M.num_tri() <= room:
            break
        tol *= 1.12
        if tol > .3:
            break
    me = M.to_mesh64()
    V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
    N = S.normals(V)
    tris_.append((V[T], N[T]))
    for size, at in boxes:
        p = rbox("b", "body", size, at, 0, 0)
        tris_.append((p.V[p.T], p.N[p.T]))
    for x, y, r, w in axles:
        s = 1 if y > 0 else -1
        a = np.radians(np.arange(8) * 45 + 22.5)
        c = np.stack([x + r * np.cos(a), 0 * a, r * .98 + r * np.sin(a)], 1)
        V = np.concatenate([c + [0, y + s * w / 2, 0], c + [0, y - s * w / 2, 0]])
        i = np.arange(8)
        j = (i + 1) % 8
        T = np.concatenate([np.stack([0 * i[1:-1], i[1:-1], i[2:]], 1), np.stack([i, 8 + i, 8 + j], 1), np.stack([i, 8 + j, j], 1), np.stack([0 * i[1:-1] + 8, i[2:] + 8, i[1:-1] + 8], 1)])
        q = part("w", "rubber", V, T if s < 0 else T[:, ::-1], 50)
        tris_.append((q.V[q.T], q.N[q.T]))
    return np.concatenate([a for a, _ in tris_]), np.concatenate([b for _, b in tris_])


def mesh(name, parts, S, boxes, axles, paint=None):
    ims, lo, hi, views = picture(parts, name)
    P, N = shell(S, boxes, axles)
    n = len(P)
    f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ax = np.abs(f) * [1.0, 1.0, .8]
    k = ax.argmax(1)
    UV = np.empty((n, 3, 2))
    for q in range(n):
        v = views["top"] if k[q] == 2 else views["side"] if k[q] == 1 else views["front"] if f[q, 0] > 0 else views["back"]
        u0, v0, w, h, a, b, _d = v
        UV[q] = np.stack([(u0 + np.clip((P[q][:, a] - lo[a]) * PX, 1, w - 1)) / W, (v0 + np.clip((P[q][:, b] - lo[b]) * PX, 1, h - 1)) / H], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(3 * n), me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(3 * n), me.loops.foreach_set("vertex_index", np.arange(3 * n, dtype=np.int32))
    me.polygons.add(n), me.polygons.foreach_set("loop_start", np.arange(0, 3 * n, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", N.astype(np.float32).ravel())
    me.uv_layers.new(name="UVMap").uv.foreach_set("vector", UV.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    me.materials.append(material(name, ims))
    return me


def material(name, ims):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tx = [nt.nodes.new("ShaderNodeTexImage") for _ in ims]
    for t, im in zip(tx, ims):
        t.image = im
        t.extension = "EXTEND"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tx[1].outputs[0], sep.inputs[0])
    oc = nt.nodes.new("ShaderNodeObjectInfo")                          # the object's own colour = its paint
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(sep.outputs[0], mx.inputs[0])
    nt.links.new(tx[0].outputs[0], mx.inputs[6])
    nt.links.new(oc.outputs["Color"], mx.inputs[7])
    nt.links.new(mx.outputs[2], p.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs[3].default_value, mr.inputs[4].default_value = .42, .05
    nt.links.new(sep.outputs[1], mr.inputs[0])
    nt.links.new(mr.outputs[0], p.inputs["Roughness"])
    nt.links.new(sep.outputs[0], p.inputs["Coat Weight"])
    return m
