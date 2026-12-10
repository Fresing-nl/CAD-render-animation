"""Study 0590 – a picture of what the finder proposes: every rigid body in its own colour, the base grey, each proposed
joint as an arrow (slide: a double arrow; turn: the axis and a ring) with a label. Cycles on the processor (bpy as a
Python module, the venv's).

    ~/venv/bin/python tasks/0590/proto/picture.py <cache root> <model> <out.png> [--names] [--w 2560] [--h 1440]
        [--view x,y,z] [--samples 24]
"""

from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finder  # noqa: E402
import model as model_mod  # noqa: E402

PALETTE = [(0.85, 0.37, 0.05), (0.10, 0.45, 0.80), (0.15, 0.62, 0.30), (0.62, 0.25, 0.70), (0.90, 0.70, 0.05),
           (0.05, 0.65, 0.65), (0.80, 0.15, 0.30), (0.45, 0.30, 0.15), (0.35, 0.55, 0.95), (0.55, 0.75, 0.20),
           (0.95, 0.45, 0.55), (0.30, 0.30, 0.65)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("model")
    ap.add_argument("out")
    ap.add_argument("--names", action="store_true")
    ap.add_argument("--w", type=int, default=2560)
    ap.add_argument("--h", type=int, default=1440)
    ap.add_argument("--view", default="1,-1.3,0.8")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--lens", type=float, default=50.0)
    ap.add_argument("--fill", type=float, default=1.05)
    ap.add_argument("--label", type=float, default=1.0, help="label size factor")
    ap.add_argument("--truth", action="store_true", help="colour wrong proposals red (needs truth.py's model)")
    a = ap.parse_args(argv)
    import bpy
    from mathutils import Matrix, Vector

    m = model_mod.load(os.path.join(a.root, a.model), a.model)
    res = finder.find(m, names=a.names)
    status = ["found"] * len(res.joints)
    if a.truth:
        import score as score_mod
        import truth as truth_mod
        _, rows = score_mod.score(m, res, truth_mod.get(a.model, ""))
        status = [r["status"] for r in rows]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    body_of = {}
    for k, b in enumerate(res.bodies):
        for i in b:
            body_of[i] = k

    def mat(name, rgb, emit=0.0, rough=0.45):
        mt = bpy.data.materials.new(name)
        mt.use_nodes = True
        bs = mt.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (*rgb, 1.0)
        bs.inputs["Roughness"].default_value = rough
        if emit:
            bs.inputs["Emission Color"].default_value = (*rgb, 1.0)
            bs.inputs["Emission Strength"].default_value = emit
        return mt

    # colour by body; joints in a tree colour their moving body, the base stays grey
    mats = {}
    order = sorted(range(len(res.bodies)), key=lambda k: -len(res.bodies[k]))
    ci = 0
    for k in order:
        if k == res.base:
            mats[k] = mat("base", (0.55, 0.56, 0.58))
        else:
            mats[k] = mat(f"b{k}", PALETTE[ci % len(PALETTE)])
            ci += 1
    meshes = {}
    allpts = []
    model_obs = []
    for p in m.parts:
        me = m.meshes[p.mesh]
        key = p.mesh
        if key not in meshes:
            bm = bpy.data.meshes.new(f"m{key}")
            bm.from_pydata((me.pos * 0.001).tolist(), [], me.tri.tolist())
            bm.update()
            for poly in bm.polygons:
                poly.use_smooth = False
            meshes[key] = bm
        ob = bpy.data.objects.new(p.name, meshes[key])
        M = p.M.copy()
        M[:3, 3] *= 0.001
        ob.matrix_world = Matrix(M.tolist())
        ob.material_slots.data.materials.clear() if False else None
        ob.data.materials.clear() if False else None
        sc.collection.objects.link(ob)
        model_obs.append(ob)
        ob.active_material_index = 0
        if not ob.material_slots:
            ob.data.materials.append(None)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mats[body_of[p.i]]
        allpts.append((me.pos @ p.M[:3, :3].T + p.M[:3, 3]) * 0.001)
    P = np.concatenate(allpts)
    lo, hi = P.min(0), P.max(0)
    centre = (lo + hi) / 2
    size = float(np.linalg.norm(hi - lo))
    # joint arrows
    before = set(bpy.data.objects)
    arrow_mat = mat("arrow", (1.0, 0.82, 0.0), emit=2.0)
    loop_mat = mat("loop", (1.0, 0.25, 0.85), emit=2.0)
    wrong_mat = mat("wrong", (0.95, 0.05, 0.05), emit=2.0)
    font_mat = mat("font", (0.02, 0.02, 0.02))
    labels = []
    for j, st in zip(res.joints, status):
        pts = np.concatenate([(m.meshes[m.parts[i].mesh].pos @ m.parts[i].M[:3, :3].T + m.parts[i].M[:3, 3])
                              for i in res.bodies[j.b]]) * 0.001
        bc = (pts.min(0) + pts.max(0)) / 2
        bsize = float(np.linalg.norm(pts.max(0) - pts.min(0)))
        d = j.d / np.linalg.norm(j.d)
        r = max(size * 0.0035, 0.004)
        bad = st in ("wrong", "axis off", "duplicate", "wrong kind")
        mt = wrong_mat if bad else (loop_mat if j.loop else arrow_mat)
        if j.kind == "slide":
            L = max(min(bsize * 0.8, size * 0.35), size * 0.12)
            c = bc
            _arrow(bpy, sc, Vector(c - d * L / 2), Vector(d), L, r, mt, double=True)
            at = c + d * L * 0.55
        else:
            o = j.o * 0.001
            c = o + d * float((bc - o) @ d)
            L = max(min(bsize * 1.1, size * 0.3), size * 0.1)
            _arrow(bpy, sc, Vector(c - d * L / 2), Vector(d), L, r, mt, double=False)
            ring = max(min(bsize * 0.25, size * 0.06), size * 0.03)
            bpy.ops.mesh.primitive_torus_add(major_radius=ring, minor_radius=r * 0.8, location=Vector(c + d * L * 0.3))
            tor = bpy.context.active_object
            tor.rotation_mode = "QUATERNION"
            tor.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d))
            tor.data.materials.append(mt)
            at = c + d * L * 0.5
        labels.append((at, ("WRONG " if bad else "") + ("loop: " if j.loop else "")
                       + ("slide" if j.kind == "slide" else "turn")))
    arrow_obs = [o for o in bpy.data.objects if o not in before]
    # camera
    view = np.array([float(x) for x in a.view.split(",")])
    view /= np.linalg.norm(view)
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = a.lens
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = a.w, a.h
    fov = 2 * math.atan(36.0 / 2 / a.lens)
    dist = size / 2 / math.tan(fov / 2) * a.fill * (a.h / a.w) ** -0.2
    eye = centre + view * dist
    cam.location = Vector(eye)
    cam.rotation_mode = "QUATERNION"
    look = Vector(centre - eye).normalized()
    cam.rotation_quaternion = look.to_track_quat("-Z", "Y")
    cam_d.clip_end = dist * 4
    R3 = np.array(cam.matrix_world.to_3x3())
    right, up = R3[:, 0], R3[:, 1]
    fs = size * 0.03 * a.label
    pos = [np.array(at, float) for at, _ in labels]
    wid = [fs * 0.62 * len(t) + size * 0.02 * a.label for _, t in labels]
    for _ in range(200):                             # push overlapping labels apart in the picture's plane
        moved = False
        for i in range(len(pos)):
            for k in range(i + 1, len(pos)):
                w = pos[k] - pos[i]
                dx, dy = float(w @ right), float(w @ up)
                ox = (wid[i] + wid[k]) / 2 + fs * 0.4 - abs(dx)
                oy = fs * 2.0 - abs(dy)
                if ox > 0 and oy > 0:
                    sy = 1.0 if dy >= 0 else -1.0
                    pos[k] = pos[k] + up * sy * oy * 0.55
                    pos[i] = pos[i] - up * sy * oy * 0.55
                    moved = True
        if not moved:
            break
    labels = [(p, t) for p, (_, t) in zip(pos, labels)]
    label_obs = []
    for at, text in labels:
        cu = bpy.data.curves.new("t", "FONT")
        cu.body = text
        cu.size = size * 0.03 * a.label
        cu.align_x = "CENTER"
        cu.extrude = 0.0
        to = bpy.data.objects.new("t", cu)
        sc.collection.objects.link(to)
        label_obs.append(to)
        to.location = Vector(at)
        to.rotation_mode = "QUATERNION"
        to.rotation_quaternion = cam.rotation_quaternion
        cu.materials.append(font_mat)
        # a white plate behind the text
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        pl = bpy.context.active_object
        label_obs.append(pl)
        pl.scale = ((size * 0.03 * 0.62 * len(text) + size * 0.02) * a.label, size * 0.045 * a.label, 1)
        pl.rotation_mode = "QUATERNION"
        pl.rotation_quaternion = cam.rotation_quaternion
        back = Vector(cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))
        pl.location = Vector(at) + Vector((cam.matrix_world.to_3x3() @ Vector((0, size * 0.01 * a.label, 0)))) + back * 0.002
        pl.data.materials.append(mat("plate", (1, 1, 1), emit=0.6))
    # light: sun + world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(30))
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.87, 0.9, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = a.samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    out = os.path.abspath(a.out)
    sc.render.filepath = out
    for o in arrow_obs + label_obs:
        o.hide_render = True
    bpy.ops.render.render(write_still=True)
    base = _read(bpy, out)
    # second pass: the arrows and labels alone, laid over the picture (they show through the machine at 70 %)
    for o in model_obs:
        o.hide_render = True
    for o in arrow_obs + label_obs:
        o.hide_render = False
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    over_path = out[:-4] + "_over.png"
    sc.render.filepath = over_path
    bpy.ops.render.render(write_still=True)
    over = _read(bpy, over_path)
    os.remove(over_path)
    al = over[..., 3:4]
    # where an arrow lies in front of the machine it is drawn fully; behind it 70 % – not known here, so 85 % always
    mix = base[..., :3] * (1 - al * 0.85) + over[..., :3] * al * 0.85
    img = bpy.data.images.new("out", a.w, a.h, alpha=False)
    rgba = np.concatenate([mix, np.ones_like(al)], axis=2)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    print("written", a.out, len(res.bodies), "bodies", len(res.joints), "joints")


def _read(bpy, path):
    im = bpy.data.images.load(path)
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    return px.reshape(h, w, 4)


def _arrow(bpy, sc, start, d, L, r, mt, double=False):
    from mathutils import Vector
    q = Vector((0, 0, 1)).rotation_difference(d)
    shaft_l = L - (2 if double else 1) * r * 6
    mid = start + d * (L / 2)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=max(shaft_l, r), location=mid)
    ob = bpy.context.active_object
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    ob.data.materials.append(mt)
    tips = [(start + d * L, d)]
    if double:
        tips.append((start, -d))
    for tip, dd in tips:
        bpy.ops.mesh.primitive_cone_add(radius1=r * 3, radius2=0, depth=r * 6, location=tip - dd * r * 3)
        cone = bpy.context.active_object
        cone.rotation_mode = "QUATERNION"
        cone.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dd)
        cone.data.materials.append(mt)


if __name__ == "__main__":
    main()
