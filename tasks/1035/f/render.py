"""Reproduce the 1035f pictures with the test venv, from the repository root.

~/venv/bin/python tasks/1035/f/render.py eye detail hall wall grey thirty top {0..17}
The buildings, lighting, hedges and street outside the plot are context.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from plots import LOTS

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import itertools

from fresing_render.core import place_forecourt as fc

DEST = Path(__file__).resolve().parents[2] / "1035_page" / "f"
PALETTE = dict(
    fc.FINISH,
    brick=("9b5840", 0.77, 0.035),
    roof=("454349", 0.76, 0.04),
    stucco=("ddd5c1", 0.8, 0.03),
    wood=("765139", 0.63, 0.18),
    glass=("34495d", 0.16, 0.5),
    frame=("e1dbce", 0.48, 0.06),
    teal=("234849", 0.52, 0.08),
    hedge=("394d26", 0.9, 0.09),
    lawn=("77844c", 0.92, 0.025),
    clay=("724538", 0.91, 0.013),
    zinc=("545e64", 0.48, 0.03),
    wear=("483f37", 0.84, 0.025),
    shadow=("5e6543", 0.96, 0.1),
    grey=("bcbab6", 0.81, 0.06),
)


def rgb(s):
    return [((int(s[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]


def material(name):
    if grey:
        name = "grey"
    if name in mats:
        return mats[name]
    color, rough, grain = PALETTE[name]
    m = mats[name] = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = rough
    if name in {"steel", "glass", "zinc"}:
        bs.inputs["Metallic"].default_value = 0.65
    bs.inputs["Base Color"].default_value = rgb(color)
    if grey:
        return m
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    link(coord.outputs["Object"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 1 / (0.012 if name == "gravel" else grain)
    noise.inputs["Detail"].default_value = 4.0
    ramp = nodes.new("ShaderNodeValToRGB")
    link(noise.outputs["Fac"], ramp.inputs["Fac"])
    for el, k in zip(
        ramp.color_ramp.elements, [0.50, 1.42] if name in ("gravel", "hedge", "lawn") else [0.89, 1.09]
    ):
        el.position = 0.3 if k < 1 else 0.7
        el.color = [i * k for i in rgb(color)[:3]] + [1]
    link(ramp.outputs[0], bs.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.27 if name in ("lawn", "gravel", "concrete") else 0.06
    bump.inputs["Distance"].default_value = min(0.04, grain * 0.45)
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bs.inputs["Normal"])
    if name == "brick":
        brick = nodes.new("ShaderNodeTexBrick")
        brick.inputs["Color1"].default_value = rgb("83432e")
        brick.inputs["Color2"].default_value = rgb("af694e")
        brick.inputs["Mortar"].default_value = rgb("b19883")
        brick.inputs["Scale"].default_value = 2.2
        brick.inputs["Mortar Size"].default_value = 0.012
        brick.inputs["Row Height"].default_value = 0.166
        rotate = nodes.new("ShaderNodeVectorRotate")
        rotate.inputs["Axis"].default_value = (1, 0, 0)
        rotate.inputs["Angle"].default_value = -math.pi / 2
        link(coord.outputs["Object"], rotate.inputs[0])
        link(rotate.outputs[0], brick.inputs[0])
        link(brick.outputs[0], bs.inputs["Base Color"])
        link(brick.outputs[1], bump.inputs["Height"])
        bump.invert = True
    return m


def mesh(name, verts, faces, colors, bevel=0):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, m)
    scene.collection.objects.link(o)
    indices = {}
    for col in dict.fromkeys(colors):
        indices[col] = len(m.materials)
        m.materials.append(material(col))
    for poly, col in zip(m.polygons, colors):
        poly.material_index = indices[col]
    if bevel:
        mod = o.modifiers.new("Edge", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return o


def box(x, y, z, w, d, h, col, bevel=0):
    vs = [
        (x + i * w / 2, y + j * d / 2, z + k * h) for k in (0, 1) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    mesh(
        col,
        vs,
        [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)],
        [col] * 6,
        bevel,
    )


def context(row, out, site):
    w = row["street"][1][0]
    (a, y), _, (b, back), _ = row["building"]
    h = site.height(y)
    kind = row["kind"]
    knots = sorted(set([0] + site.cuts + [y, back + 45]))
    for j, k in itertools.pairwise(knots):
        mesh(
            "lawn",
            [(i, t, site.height(t) - 0.008) for i, t in [(-80, j), (w + 80, j), (w + 80, k), (-80, k)]],
            [(0, 1, 2, 3)],
            ["lawn"],
        )
    box(w / 2, -4, -0.14, w + 160, 8, 0.139, "asphalt")
    box(w / 2, -40, -0.12, w + 160, 64, 0.1, "lawn")
    for xx in range(-26, int(w) + 34, 6):
        box(xx, -4, 0, 2, 0.10, 0.003, "paint")
    # Fill the through kerb and gutter up to the exact ends supplied by the maker.
    for kinds, yy, height, mat in [
        (("wing", "kerb"), 0.30, 0.114, "concrete"),
        (("gutter",), 0.10, 0.002, "granite"),
    ]:
        intervals = []
        for p in out["pieces"]:
            if p["kind"] in kinds:
                for ring in p["rings"]:
                    xs = [q[0] for q in ring]
                    intervals.append((min(xs), max(xs)))
        left = -10
        for start, end in sorted(intervals) + [(w + 10, w + 10)]:
            if start > left:
                count = max(1, round(start - left))
                dx = (start - left) / count
                for j in range(count):
                    box(left + (j + 0.5) * dx, yy, -0.024, max(0.002, dx - 0.004), 0.2, height + 0.024, mat, 0.006)
            left = max(left, end)
    rng = random.Random(44)
    for x in (0.12, w - 0.12):
        for j in range(2, int(back) + 4):
            box(x, j, site.height(j) - 0.08, 0.44, 1.04, rng.uniform(0.80, 0.94), "hedge", 0.10)
    import bmesh

    leaves = bmesh.new()
    bmesh.ops.create_icosphere(leaves, subdivisions=2, radius=1)
    leaves.verts.index_update()
    points = [tuple(v.co) for v in leaves.verts]
    faces = [tuple(v.index for v in face.verts) for face in leaves.faces]
    leaves.free()
    for i in range(0 if kind == "shop" else 54):
        x = rng.uniform(-50, w + 50)
        t = back + 9 + rng.uniform(0, 5)
        height = rng.uniform(3, 9)
        box(x, t, h - 0.1, 0.22, 0.21, height - 0.5, "wood")
        for _ in range(7):
            size = rng.uniform(1, 2.36)
            centre = (x + rng.uniform(-1.3, 1.3), t + rng.uniform(-1, 1), h + height + rng.uniform(-1, 1))
            verts = [
                tuple(a + b * size * rng.uniform(0.86, 1.13) for a, b in zip(centre, point)) for point in points
            ]
            mesh("leaves", verts, faces, [rng.choice(["hedge", "leaf", "hedge"])] * len(faces))
    for ring in row.get("blocked", []):
        (i, j), _, (u, v), _ = ring
        box((i + u) / 2, (j + v) / 2, h, u - i, v - j, 2.4, "wood")
        box((i + u) / 2, (j + v) / 2, h + 2.4, u - i + 0.3, v - j + 0.2, 0.14, "roof")
        box((i + u) / 2, j - 0.03, h, 1, 0.06, 2, "teal")
    tall = kind in ("hall", "church", "school", "office", "hospital")
    height = 7 if tall else 3.25
    wall = "zinc" if kind == "hall" else "brick" if kind in ("house", "school", "church") else "stucco"
    box((a + b) / 2, (y + back) / 2, h, b - a, back - y, height, wall, 0.02)
    box((a + b) / 2, y - 0.016, h, b - a, 0.032, 0.22, "granite")
    if kind == "hall":
        for i in range(int((b - a) / 0.33)):
            box(a + i * 0.33, y - 0.02, h + 0.26, 0.045, 0.04, height - 0.26, "steel")
    if kind in ("house", "villa", "farm", "church"):
        for j in (y - 0.32, back + 0.32):
            box((a + b) / 2, j, h + height - 0.12, b - a + 0.56, 0.22, 0.21, "frame", 0.02)
        for start, end, z0, z1 in [
            (y - 0.4, (y + back) / 2, height, height + 2.6),
            ((y + back) / 2, back + 0.4, height + 2.6, height),
        ]:
            mesh(
                "roof",
                [
                    (a - 0.35, start, h + z0),
                    (b + 0.35, start, h + z0),
                    (b + 0.35, end, h + z1),
                    (a - 0.35, end, h + z1),
                ],
                [(0, 1, 2, 3)],
                ["roof"],
            )
        for x in (a, b):
            mesh(
                "gable",
                [(x, y, h + height), (x, (y + back) / 2, h + height + 2.6), (x, back, h + height)],
                [(0, 1, 2)],
                ["brick"],
            )
        if kind == "church":
            box((a + b) / 2, y + 2.03, h, 4, 4, 12, "brick")
            for k in (-1, 0, 1):
                box(13 + 0.65 * k, y, h + 9, 0.34, 0.18, 1.8, "glass")
            mesh(
                "spire",
                [(i, j, h + 12) for i, j in [(11, y), (15, y), (15, y + 4), (11, y + 4)]] + [(13, y + 2, h + 19)],
                [(i, (i + 1) % 4, 4) for i in range(4)],
                ["roof"] * 4,
            )
    else:
        box((a + b) / 2, (y + back) / 2, h + height, b - a + 0.4, back - y + 0.4, 0.22, "roof")
    if kind == "shop":
        box(b - 3, back + 0.08, h, 3.8, 0.16, 3.1, "channel")
        for j in range(12):
            box(b - 3, back + 0.18, h + 0.25 * j, 3.42, 0.09, 0.235, "zinc")
    door = row["door"][0]
    box(door, y - 0.06, h, 1.22, 0.13, 2.43, "frame", 0.014)
    box(door, y - 0.134, h + 0.04, 1.03, 0.04, 2.27, "teal", 0.01)
    box(door, y - 0.163, h + 1, 0.75, 0.03, 1.12, "glass")
    box(door + 0.4, y - 0.185, h + 0.93, 0.14, 0.08, 0.04, "steel")
    garage = ([row["garage"]] if "garage" in row else []) + row.get("docks", []) + row.get("shared", [])
    for x, _ in garage:
        ww = 3.45 if kind == "hall" else 5.2 if row["id"] == "Two cars" else 2.64
        hh = 4.2 if tall else 2.36
        box(x, y - 0.07, h, ww + 0.36, 0.15, hh + 0.14, "channel", 0.03)
        for j in range(12):
            box(x, y - 0.149, h + j * hh / 12, ww, 0.06, hh / 12 - 0.014, "zinc" if tall else "frame", 0.009)
        box(x, y - 0.195, h, ww, 0.12, 0.064, "rubber", 0.016)
        if tall:
            box(x, y - 0.27, h + hh - 0.16, ww + 0.64, 0.58, 0.41, "rubber", 0.06)
            for side in (-1, 1):
                box(x + side * (ww / 2 + 0.05), y - 0.28, h, 0.32, 0.5, hh - 0.16, "rubber", 0.036)
                box(x + side * (ww / 2 - 0.22), y - 0.34, h + 0.21, 0.38, 0.72, 0.84, "channel", 0.04)
        for i in (-1, 1):
            box(x + i * (ww / 2 + 0.05), y - 0.18, h, 0.12, 0.17, hh, "rubber", 0.03)
            if tall:
                box(x + i * (ww / 2 + 0.2), y - 0.56, h, 0.18, 0.18, 1, "yellow", 0.06)
    for j in range(2 if tall else 1):
        for i in range(int((b - a) / 2.75)):
            x = a + 1.6 + i * 2.75
            if abs(x - door) < 1.9 or any(
                abs(x - t) < (3.55 if row["id"] == "Two cars" else 2.75) for t, _ in garage
            ):
                continue
            if kind == "hall" and not j:
                continue
            z = h + 0.78 + j * 3.35
            box(x, y - 0.07, z, 1.65, 0.14, 1.53, "frame")
            box(x, y - 0.15, z + 0.06, 1.51, 0.02, 1.39, "glass")
            box(x, y - 0.165, z, 0.05, 0.04, 1.49, "frame")
            box(x, y - 0.13, z - 0.06, 1.77, 0.28, 0.08, "concrete")
    for p in out["pieces"]:
        if p["kind"] == "downpipe":
            xs, ys = zip(*p["rings"][0])
            x, yy = (max(xs) + min(xs)) / 2, max(ys) - 0.06
            for z, high, r, finish in [(0.70, height - 0.72, 0.05, "steel"), (0.69, 0.055, 0.057, "channel")]:
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=12, radius=r, depth=high, location=(x, yy, h + z + high / 2)
                )
                bpy.context.object.data.materials.append(material(finish))
    # Small irregular tufts just outside the fitted margins.
    blades = []
    for p in out["pieces"]:
        if p["kind"] not in ("walk", "drive") or row["kind"] not in ("house", "villa"):
            continue
        for ring in p["rings"]:
            for start, end in zip(ring, ring[1:] + ring[:1]):
                if abs(start[0] - end[0]) > 0.01 or abs(start[1] - end[1]) < 2:
                    continue
                for _ in range(480):
                    u = start[0] + rng.choice([-1, 1]) * rng.uniform(0.012, 0.115)
                    if min(t[0] for t in ring) < u < max(t[0] for t in ring):
                        continue
                    v = rng.uniform(start[1], end[1])
                    if v < 0.5:
                        continue
                    z = site.height(v) - 0.01
                    blades.extend(
                        [
                            (u - 0.006, v, z),
                            (u + 0.006, v, z),
                            (u + rng.uniform(-0.025, 0.025), v + 0.01, z + rng.uniform(0.035, 0.1)),
                        ]
                    )
    if blades:
        mesh(
            "grass",
            blades,
            [(i, i + 1, i + 2) for i in range(0, len(blades), 3)],
            [rng.choice(["hedge", "lawn", "grass"]) for _ in range(len(blades) // 3)],
        )
    for mark in out["marks"]:
        if mark["kind"] == "turn":
            line = mark["line"]
            for index, ((i, j, z), (u, v, t)) in enumerate(itertools.pairwise(line)):
                angle = math.atan2(v - j, u - i)

                def point(f, offset, i=i, j=j, z=z, u=u, v=v, t=t, angle=angle):
                    return (
                        i + f * (u - i) + offset * math.sin(angle),
                        j + f * (v - j) - offset * math.cos(angle),
                        z + f * (t - z) + 0.003,
                    )

                for k in range(4):
                    off = (k - 1.5) * 0.064
                    fade = math.sin(math.pi * (index + 0.5) / (len(line) - 1))
                    if rng.random() > 0.3 + 0.67 * fade:
                        continue
                    tint = int(7 * fade * rng.uniform(0.35, 1))
                    key = "wear" + str(tint)
                    PALETTE[key] = (
                        f"{167 - 5 * tint:02x}{164 - 5 * tint:02x}{153 - 5 * tint:02x}",
                        0.89,
                        0.025,
                    )
                    start = rng.uniform(0, 0.15)
                    width = rng.uniform(0.036, 0.065)
                    mesh(
                        "scuff",
                        [point(start, off), point(start, off + width), point(1, off + width), point(1, off)],
                        [(0, 1, 2, 3)],
                        [key],
                    )
            continue
        for p, q in zip(mark["line"], mark["line"][1:]):
            for _ in range(15):
                f = rng.random()
                x = p[0] + (q[0] - p[0]) * f
                yy = p[1] + (q[1] - p[1]) * f + rng.uniform(-0.05, 0.05)
                r = mark["width"] * rng.uniform(0.09, 0.32)
                vs = [
                    (
                        x + r * math.cos(j),
                        yy + r * 0.62 * math.sin(j),
                        site.height(yy) + 0.002 + rng.random() * 0.001,
                    )
                    for j in range(6)
                ]
                mesh("mark", vs, [range(6)], ["shadow" if mark["kind"] == "moss" else "wear"])


def render(name):
    global mats, grey, scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mats = {}
    grey = name == "grey"
    idx = (
        int(name)
        if name.isdigit()
        else {"hall": 10, "detail": 6, "wall": 9, "grey": 0, "top": 12, "thirty": 3}.get(name, 0)
    )
    country, row = LOTS[idx]
    out = fc.build(row, country=country, detail="near")
    assert not out["left_out"], out["left_out"]
    for p in out["pieces"]:
        m = p["mesh"]
        mesh(p["id"], m["verts"], m["faces"], m["materials"])
    site = fc._Site(row, country, 0, "near", {}, out)
    context(row, out, site)
    bpy.ops.object.light_add(type="SUN", location=(7, -4, 9))
    sun = bpy.context.object
    sun.data.energy = 3.4
    sun.data.angle = 0.085
    sun.rotation_euler = Vector((0.65, 0.64, -1)).to_track_quat("-Z", "Y").to_euler()
    world = scene.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.53, 0.68, 0.94, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.52
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    w = site.length
    views = {
        "eye": ((17.8, -4.8, 1.62), (12.3, 5.5, 0.79), 31),
        "detail": ((12.92, 7.44, 1.58), (13.85, 9.52, 0.11), 33),
        "hall": ((16, 12, 1.63), (24, 30, 1.45), 34),
        "grey": ((19, -1, 5), (12, 7, 0.6), 30),
        "thirty": ((w * 0.73, -14, 30), (w / 2, 12, 0), 31),
        "13": ((21, -22, 38), (13, 16, 5), 33),
        "wall": ((6.63, 7.83, 1.54), (5.97, 9.79, 0.37), 32),
        "16": ((29, 45, 34), (14, 17, 0), 31),
        "top": ((w / 2, 16, 65), (w / 2, 16, 0), 32),
    }
    eye, target, lens = views.get(name, ((w * 0.72, -w * 0.46, w * 0.96), (w * 0.5, site.back * 0.42, 0), 30))
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4 if name.isdigit() else 8
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = (760, 560) if name.isdigit() else (1100, 690)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 86
    scene.render.filepath = str(DEST / (name + ".jpg"))
    bpy.ops.render.render(write_still=True)


for name in sys.argv[1:]:
    render(name)
