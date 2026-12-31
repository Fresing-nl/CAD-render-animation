"""Blender 5.2.3 workshop. One coordinate unit = 1 mm. No scene dependencies."""

from math import cos, pi, sin, tau

import bpy
import numpy as np
from mathutils import Matrix
from mathutils import Vector as V

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
level = 0
parts = []


def reset(lod=0):
    global level
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length = 0.001
    parts.clear()
    level = lod


def n(a, b, c):
    return (a, b, c)[level]


# sRGB, gloss roughness, metallic, grain wavelength, relief, colour variation
finishes = {
    "ink": ("13161a", 0.43, 0, 0.4, 0.045, 0.18),
    "rubber": ("242324", 0.68, 0, 0.6, 0.06, 0.29),
    "coal": ("08090b", 0.85, 0, 0, 0, 0),
    "key": ("393d41", 0.32, 0, 0.28, 0.022, 0.21),
    "iron": ("253233", 0.34, 0.42, 0.55, 0.033, 0.25),
    "coat": ("124444", 0.23, 0.38, 0.28, 0.012, 0.16),
    "steel": ("c2c3bd", 0.28, 0.86, 0.27, 0.012, 0.17),
    "bright": ("e0e0df", 0.15, 0.96, 0.15, 0.007, 0.08),
    "brass": ("bd8a52", 0.34, 0.77, 0.45, 0.03, 0.35),
    "enamel": ("0e292e", 0.18, 0.5, 0.5, 0.012, 0.14),
    "wood": ("925128", 0.41, 0.03, 4, 0.09, 0.69),
    "leather": ("95522d", 0.43, 0, 1.3, 0.14, 0.53),
    "hide": ("b28041", 0.61, 0, 1.1, 0.21, 0.41),
    "worn": ("ac7940", 0.53, 0, 1.25, 0.17, 0.73),
    "linen": ("f2ce90", 0.56, 0, 0.45, 0.07, 0.29),
    "canvas": ("70633e", 0.72, 0, 0.92, 0.15, 0.23),
    "web": ("38372c", 0.7, 0, 0.82, 0.16, 0.36),
    "thread": ("cda76d", 0.61, 0, 0, 0, 0),
    "milk": ("eee6cd", 0.46, 0, 0.38, 0.045, 0.12),
    "red": ("cb4022", 0.22, 0.25, 0, 0, 0),
    "led": ("ff9529", 0.2, 0.1, 0, 0, 0),
    "lens": ("231613", 0.19, 0.4, 0, 0, 0),
    "grey": ("b2b1ad", 0.6, 0, 0, 0, 0),
    "floor": ("aaa397", 0.75, 0, 3, 0.18, 0.15),
    "stone": ("877d70", 0.77, 0, 6, 0.45, 0.5),
    "wall": ("c8beaa", 0.84, 0, 5, 0.3, 0.28),
    "dash": ("343839", 0.64, 0, 1.7, 0.25, 0.34),
}


def baked_grain(nodes, link, coord, woven, pitch):
    # Tile a 32-period patch of interlaced yarn or a field of hide cells.
    # Only the middle distance uses this bake. It is generated entirely in memory.
    key = "Woven sample" if woven else "Pebbled sample"
    image = bpy.data.images.get(key)
    if image is None:
        image = bpy.data.images.new(key, 256, 256, alpha=False)
        image.colorspace_settings.name = "Non-Color"
        y, x = np.mgrid[0:256, 0:256] / 8
        if woven:
            field = 0.5 + 0.24 * (np.cos(tau * x) + np.cos(tau * y)) * np.cos(pi * (x + y))
        else:
            rng = np.random.default_rng(1034)
            centres = rng.random((32, 32, 2))
            field = np.ones_like(x)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    u = x.astype(int) + i
                    v = y.astype(int) + j
                    a, b = centres[u % 32, v % 32].transpose(2, 0, 1)
                    field = np.minimum(field, (u + a - x) ** 2 + (v + b - y) ** 2)
            field = np.exp(-field * 3.2)
        image.pixels.foreach_set(
            np.stack((field, field, field, np.ones_like(field)), axis=-1).astype("f").ravel()
        )
        image.update()
        image.pack()
    vector = nodes.new("ShaderNodeVectorMath")
    vector.operation = "SCALE"
    vector.inputs["Scale"].default_value = 1 / (32 * pitch)
    link(coord, vector.inputs[0])
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.projection = "BOX"
    tex.projection_blend = 0.5
    link(vector.outputs[0], tex.inputs[0])
    return tex.outputs[0]


def mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    col, rough, metal, grain, depth, var = finishes[name]
    m = bpy.data.materials.new(name)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    p = nodes.get("Principled BSDF").inputs
    rgb = [(int(col[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    m.diffuse_color = (*rgb, 1)
    p["Base Color"].default_value = m.diffuse_color
    p["Roughness"].default_value = rough
    p["Metallic"].default_value = metal
    if name in ("web", "canvas", "hide", "worn", "thread"):
        p["Sheen Weight"].default_value = 0.10
    if name in ("coat", "enamel", "wood", "lens"):
        p["Coat Weight"].default_value = 0.36
    if name == "led":
        p["Emission Color"].default_value = m.diffuse_color
        p["Emission Strength"].default_value = 2.3
    if not grain or level == 2:
        return m

    def node(kind):
        return nodes.new("ShaderNode" + kind)

    coord = node("NewGeometry").outputs["Position"]
    if name == "wood":
        vec = node("VectorMath")
        vec.operation = "MULTIPLY"
        vec.inputs[1].default_value = (0.087, 0.83, 0.98)
        link(coord, vec.inputs[0])
        coord = vec.outputs[0]

    def noise(size):
        a = node("TexNoise")
        a.inputs["Scale"].default_value = 1 / size
        a.inputs["Detail"].default_value = 4
        if name == "wood":
            a.noise_dimensions = "4D"
            link(node("ObjectInfo").outputs["Random"], a.inputs["W"])
            a.inputs["Distortion"].default_value = 0.48
        link(coord, a.inputs[0])
        return a.outputs[0]

    ramp = node("ValToRGB")
    for i, e in enumerate(ramp.color_ramp.elements):
        e.position = (0.29, 0.71)[i]
        e.color = (*(min(1, x * (1 + (i * 1.72 - 1) * var)) for x in rgb), 1)
    link(noise(grain * (1 if name == "wood" else 21)), ramp.inputs[0])
    link(ramp.outputs[0], p["Base Color"])
    bump = node("Bump")
    bump.inputs["Distance"].default_value = depth
    bump.inputs["Strength"].default_value = 0.63
    height = noise(grain)
    if name == "enamel":
        height = noise(36)
        bump.inputs["Distance"].default_value = 1.28
    if name in ("web", "canvas"):
        mix = node("MixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.92
        for i, axis in enumerate(("X", "Z")):
            wave = node("TexWave")
            wave.bands_direction = axis
            wave.inputs["Scale"].default_value = 1.15 / grain
            wave.inputs["Distortion"].default_value = 1.2
            link(coord, wave.inputs[0])
            link(wave.outputs[0], mix.inputs[i + 1])
        height = mix.outputs[0]
    if level == 1 and name in ("hide", "leather", "worn", "web", "canvas"):
        height = baked_grain(nodes, link, coord, name in ("web", "canvas"), grain)
    link(height, bump.inputs["Height"])
    link(bump.outputs[0], p["Normal"])
    return m


def obj(name, data, m):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    data.materials.append(mat(m))
    parts.append(o)
    return o


def mesh(name, verts, faces, m, smooth=True, sub=0, crease=()):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if smooth:
        data.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    o = obj(name, data, m)
    if sub:
        if crease:
            a = data.attributes.new("crease_edge", "FLOAT", "EDGE")
            for e in data.edges:
                if all(v in crease for v in e.vertices):
                    a.data[e.index].value = 0.74
        mod = o.modifiers.new("Fair", "SUBSURF")
        mod.levels = mod.render_levels = sub
    return o


def block(name, c, d, m, r=0, rot=None):
    v = [
        (a * d[0] / 2, b * d[1] / 2, h * d[2] / 2)
        for h in (-1, 1)
        for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    o = mesh(
        name,
        v,
        [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)],
        m,
        False,
    )
    o.location = c
    if rot is not None:
        o.rotation_euler = rot
    if r and (level < 2 or r > 3):
        b = o.modifiers.new("Edge break", "BEVEL")
        b.width = r
        b.segments = n(4, 2, 1)
        b.harden_normals = True
        b.limit_method = "WEIGHT"
        a = o.data.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
        for e in o.data.edges:
            a.data[e.index].value = 1 if e.vertices[0] // 4 != e.vertices[1] // 4 else 0.82
        o.modifiers.new("Flat lands", "WEIGHTED_NORMAL")
    return o


def grid(name, rows, m, wrap=True, cap=True, sub=0, crease=()):
    k = len(rows[0])
    end = (len(rows) - 1) * k
    f = [
        (j + i, j + (i + 1) % k, j + (i + 1) % k + k, j + i + k)
        for j in range(0, end, k)
        for i in range(k if wrap else k - 1)
    ]
    if cap:
        f.extend([tuple(reversed(range(k))), tuple(range(end, end + k))])
    return mesh(name, [p for row in rows for p in row], f, m, True, sub, crease)


def turn(name, c, axis, profile, m, count=None, cap=True):
    axis = V(axis).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    ring = [cos(a) * u + sin(a) * v for a in angles(count or n(32, 16, 8))]
    return grid(name, [[V(c) + axis * z + r * d for d in ring] for z, r in profile], m, cap=cap)


def angles(k):
    return [tau * i / k for i in range(k)]


def rod(a, b, r, m, name="Pin", k=None):
    a, b = V(a), V(b)
    h = (b - a).length
    w = min(h * 0.11, r * 0.12)
    pf = [(0, r - w), (w, r), (h - w, r), (h, r - w)] if level == 0 and r > 3 else [(0, r), (h, r)]
    o = turn(name, a, b - a, pf, m, k or n(18, 10, 6))
    o.data.polygons[-1].use_smooth = False
    o.data.polygons[-2].use_smooth = False
    return o


def tube(points, r, m, name="Bend", loop=False, bezier=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = n(7, 4, 2)
    cu.bevel_depth = r
    cu.bevel_resolution = n(1, 0, 0)
    cu.use_fill_caps = True
    s = cu.splines.new("BEZIER" if bezier else "POLY")
    s.use_cyclic_u = loop
    if bezier:
        s.bezier_points.add(len(points) - 1)
        for b, p in zip(s.bezier_points, points):
            b.co = p
            b.handle_left_type = b.handle_right_type = "AUTO"
    else:
        s.points.add(len(points) - 1)
        for b, p in zip(s.points, points):
            b.co = (*p, 1)
    return obj(name, cu, m)


def loop(c, axis, r, w, m, k=None, name="Ring"):
    axis = V(axis).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    return tube(
        [V(c) + r * (u * cos(a) + v * sin(a)) for a in angles(k or n(48, 24, 12))], w, m, name, True
    )


def mark(c, txt, size, m="milk", rot=(pi / 2, 0, 0)):
    if level:
        return
    d = bpy.data.curves.new(txt, "FONT")
    d.body = txt
    d.size = size
    d.align_x = d.align_y = "CENTER"
    d.resolution_u = 4
    d.extrude = 0.032
    o = obj("Print", d, m)
    o.location = c
    o.rotation_euler = rot


def move(first, offset, axis="Z", angle=0, pivot=(0, 0, 0)):
    t = Matrix.Translation
    transform = t(offset) @ t(pivot) @ Matrix.Rotation(angle, 4, axis) @ t(-V(pivot))
    for o in parts[first:]:
        o.matrix_world = transform @ o.matrix_basis


def screw(p, axis, r=3):
    if level == 2:
        return
    p = V(p)
    axis = V(axis)
    rod(p - axis * r * 0.45, p, r, "steel", "Screw", n(32, 12, 8))
    if not level:
        v = axis.orthogonal().normalized()
        for w in (v, axis.cross(v)):
            rod(p - w * r * 0.68, p + w * r * 0.68, r * 0.11, "coal", "Drive", 5)


def stitches(paths, step=4, w=0.35, m="thread"):
    if level:
        return
    verts = []
    f = []
    for path in paths:
        for a, b in zip(path, path[1:]):
            a, b = V(a), V(b)
            delta = b - a
            k = max(1, round(delta.length / step))
            v = delta.orthogonal().normalized() * w
            u = delta.normalized().cross(v)
            for i in range(k):
                j = len(verts)
                p = a + delta * ((i + 0.5) / k)
                for end in (-1, 1):
                    c = p + delta * (end * 0.396 / k)
                    verts.extend((c + v, c - 0.5 * v + 0.866 * u, c - 0.5 * v - 0.866 * u))
                f.extend([(j + 2, j + 1, j), (j + 3, j + 4, j + 5)])
                for h in range(3):
                    f.append((j + h, j + (h + 1) % 3, j + (h + 1) % 3 + 3, j + h + 3))
    return mesh("Lockstitch", verts, f, m)
