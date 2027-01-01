"""Rebuild the owner pictures. Run with bpy 5.2 from the project root.
Pass a picture set (drive, city, stone, ...) or leave blank for everything.
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.core import tunnel_ways as T, tunnel_kinds as K

PAINT = dict(asphalt="363438", white="ede7cf", yellow="ffc451", kerb="968f84", steel="71777b",
             tray="555861", cable="212328", lining="b5b4ac", soffit="545251", plinth="5e6466", band="da952a", shell="777673", rock="65594e",
             joint="4b4644", drain="202225", damp="918c84", tile="f4f4eb", grout="a6a8ad",
             ochre="ec9139", blue="206996", aqua="40b3ac", lamp="fff6df", housing="474946",
             wall="a8a398", concrete="b1afa9", hood="cecbc3", coping="cbc5ba", rim="d64929",
             mirror="e4ebec", fan="1d2022", symbol="ffffff", exit="008d56", frame="fbd74d",
             door="158673", water="335962", earth="6f5f46", grass="687244", masonry="776355",
             stone0="b0a290", stone1="9a8778", stone2="ad9781", reveal="928f84")


def material(name, grey):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    def node(k):
        return tree.nodes.new("ShaderNode"+k)
    def link(a, output, b, slot):
        tree.links.new(a.outputs[output], b.inputs[slot])
    shader = tree.nodes.get("Principled BSDF")
    rgb = np.array(list(bytes.fromhex(PAINT[name])))/255
    col = rgb**2.2
    if grey:
        col[:] = .42
    shader.inputs["Base Color"].default_value = (*col, 1)
    if name in ("lamp", "symbol", "exit"):
        shader.inputs["Emission Color"].default_value = (*col, 1)
        shader.inputs["Emission Strength"].default_value = 18 if name == "lamp" else 2
    if name in ("steel", "mirror", "housing"):
        shader.inputs["Metallic"].default_value = .86
    shader.inputs["Roughness"].default_value = {"mirror": .035, "water": .1, "tile": .25, "steel": .32}.get(name, .68)
    if name in ("lamp", "mirror", "symbol") or grey:
        return m
    tex = node("TexCoord")
    def noise(scale):
        n = node("TexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 5
        link(tex, "Object", n, "Vector")
        return n
    ramp = node("ValToRGB")
    ramp.color_ramp.elements[0].position = .27
    ramp.color_ramp.elements[0].color = (*((.42 if name in ("grass","rock") else .82)*col), 1)
    ramp.color_ramp.elements[1].position = .72
    ramp.color_ramp.elements[1].color = (*((1.45 if name in ("grass","rock") else 1.14)*col), 1)
    link(noise(.58 if name in ("rock", "grass") else 2.4), "Fac", ramp, "Fac")
    link(ramp, "Color", shader, "Base Color")
    bump = node("Bump")
    bump.inputs["Distance"].default_value = dict(grass=.06, rock=.16, water=.02, asphalt=.006).get(name, .003)
    link(noise(dict(grass=15, rock=3, water=4).get(name, 95)), "Fac", bump, "Height")
    link(bump, "Normal", shader, "Normal")
    if name == "masonry":
        # Lay courses on the vertical face in metre coordinates.
        sep = node("SeparateXYZ")
        combine = node("CombineXYZ")
        link(tex, "Object", sep, "Vector")
        link(sep, "Y", combine, "X")
        link(sep, "Z", combine, "Y")
        brick = node("TexBrick")
        link(combine, "Vector", brick, "Vector")
        for slot, value in (("Color1", (.29,.25,.19,1)), ("Color2", (.10,.082,.07,1)),
                            ("Mortar", (.39,.37,.31,1)), ("Scale", 1.), ("Mortar Size", .009),
                            ("Brick Width", .53), ("Row Height", .24)):
            brick.inputs[slot].default_value = value
        link(brick, "Color", shader, "Base Color")
        link(brick, "Fac", bump, "Height")
        bump.invert = True
        bump.inputs["Distance"].default_value = .024
    return m


def mesh(name, v, f, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(v.tolist(), [], f)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def light(kind, p, energy):
    data = bpy.data.lights.new(kind, kind)
    o = bpy.data.objects.new(kind, data)
    bpy.context.collection.objects.link(o)
    o.location = p
    data.energy = energy
    return o


def scene(kind, grey=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 840, 490
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.58, .72, .96, 1.)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = .65
    sun = light("SUN", (0, 0, 10), 3.)
    sun.rotation_euler = (.43, -.98, .16)
    sun.data.angle = .12
    path = kind == "city"
    drive = kind == "drive"
    L = 600 if drive else 32 if path else 68
    n = 120 if drive else 1
    ds = L/n
    angle = np.linspace(0, 1.28 if drive else 0, n)
    p = np.column_stack((ds*np.cos(angle), ds*np.sin(angle), np.full(n, .05*ds if drive else 0)))
    line = np.vstack((np.zeros(3), np.cumsum(p, axis=0)))
    route = T._Line(line)
    tags = {"tunnel": "yes", "tunnel:portal": "bell" if drive else kind}
    if path:
        tags["highway"] = "cycleway"
    if kind == "culvert":
        tags = {"tunnel": "culvert", "waterway": "stream"}
    def ground(x, y):
        if path or kind in ("animal", "culvert"):
            height = 3.9 if path else 4.7
            return np.full_like(x, height, dtype=float) if path else height*np.clip(1+np.minimum(x, L-x)/5.5, 0, 1)
        v = (x-line[-1, 0])*np.cos(angle[-1]) + (y-line[-1, 1])*np.sin(angle[-1])
        hill = 10.1 if drive else 8. if kind not in ("slab", "gallery", "canal") else 5.95
        grade = np.where(x < 50, np.maximum(x, 0)*line[-1, 2]/L,
                         np.where(v > -50, line[-1, 2]*(1+np.minimum(v, 0)/L),
                                  line[-1, 2]*np.clip((x+y)/(line[-1, 0]+line[-1, 1]), 0, 1)))
        return grade + (
            hill+.48*np.sin(.043*x)*np.cos(.081*y))*np.clip(1+np.minimum(x, -v)/5.5, 0, 1)
    out = T.build(kind, line, tags, ground, detail="near", country="NL", seed=17)
    assert not out.reason, out.reason
    mats = {k: material(k, grey) for k in PAINT}
    for b in out.parts:
        f = [b.loops[i:i+j].tolist() for i, j in zip(np.cumsum(b.counts)-b.counts, b.counts)]
        mesh(b.name, b.co, f, mats[b.material])
    for p in out.lights:
        ob = light("AREA", p, 42 if path else 195)
        ob.data.shape = "RECTANGLE"
        ob.data.spread = math.radians(128)
        ob.data.size, ob.data.size_y = .77, .19
        ob.data.color = (1., .86, .67) if not path else (.87, .94, 1.)
    # Same ground used for the cover test and the openings.
    xs = np.unique(np.r_[np.arange(-130, -8, 4), np.arange(-8, 1, .5), route.s,
                         L+np.arange(0, 8, .5), L+np.arange(8, 130, 4)])
    ys = np.unique(np.r_[np.arange(-100, 120, 4), np.arange(-14, 15, 1)])
    x, y = np.meshgrid(xs, ys)
    v = route.xyz(np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size))))
    v[:, 2] = ground(v[:, 0], v[:, 1])
    a = np.arange(x.size).reshape(x.shape)[:-1, :-1].ravel()
    b = a+x.shape[1]
    tri = v[np.vstack((np.column_stack((a, a+1, b)), np.column_stack((b, a+1, b+1))))]
    tri = T.cut_ground(tri, out.cuts)
    mesh("hill", tri.reshape(-1, 3), np.arange(tri.size//3).reshape(-1, 3).tolist(), mats["grass"])
    if path or kind in ("animal", "culvert"):
        h = ground(np.array([L/2]), np.array([0.]))[0]+.025
        for offset, width, colour in ((0, 4, "asphalt"), (-3.75, .08, "white"), (3.75, .08, "white")):
            road = np.array([[L/2+offset+sg*width, dy, h+(.005 if offset else 0)]
                             for dy in (-82, 82) for sg in (-1, 1)])
            mesh("over", road, [[0, 1, 3, 2]], mats[colour])
    if not path:
        for i, sign in ((0, -1), (-1, 1)):
            for cut, e in zip(out.cuts[abs(i)::2], out.ends[abs(i)::2]):
                pt = np.array(e.line)
                vec = np.r_[e.direction, 0.]
                a = np.column_stack((cut[[3, 2]], [e.level]*2))
                b = a + vec*100
                mesh("road", np.vstack((a, b))+[0, 0, .003], [[0, 1, 3, 2]], mats[e.surface])
                if e.surface == "asphalt":
                    side = (pt[1]-pt[0])/e.width
                    for sg in (-1, 1):
                        centre = pt.mean(0)+vec*6+sg*(e.width/2-.12)*side
                        a = centre + np.outer([-.06, .06], side)
                        mesh("edge", np.vstack((a, a+vec*100))+[0, 0, .006], [[0, 1, 3, 2]], mats["white"])
                    for k in range(6, 100, 9):
                        a = pt.mean(0)+vec*k+np.outer([-.065, .065], side)
                        mesh("stripe", np.vstack((a, a+vec*3))+[0, 0, .008], [[0, 1, 3, 2]], mats["white"])
    cam = bpy.data.cameras.new("Eye")
    sc.camera = bpy.data.objects.new("Camera", cam)
    bpy.context.collection.objects.link(sc.camera)
    def picture(file, pos, target, lens=26):
        sc.camera.location = pos
        sc.camera.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        cam.lens = lens
        sc.render.filepath = str(HERE/(file+".jpg"))
        bpy.ops.render.render(write_still=True)
    if drive:
        for i, s in enumerate((-21, 12, 111, 286, 555, 591)):
            pos, target = route.xyz([[s, -1.65, 1.55], [s+14, -1.65, 1.99]])
            if i == 0:
                target = (0, 0, 4.5)
            if i == 2:
                target = route.xyz([[120, 4.7, 1.7]])[0]
            picture(f"drive{i+1}", pos, target, 24)
        picture("thirty", (-24, -16, 10), (0, 0, 3), 34)
        picture("above", (25, -25, 82), (22, 0, 0), 30)
    elif path:
        picture("city", (-4, -1.1, 1.65), (8, .2, 1.45), 22)
        picture("crossing", (-27, -18, 19), (1, 1, 2), 32)
        picture("steps", (-.65, 1.25, 1.58), (-6, 3.8, 2.43), 18)
    else:
        span = 23 if kind == "twin" else 11 if kind in ("culvert", "animal") else 19
        picture("grey" if grey else kind, (-span, -span*.23, 1.6), (0, 0, 1.9 if span == 11 else 3.7), 25)


if __name__ == "__main__":
    for mode in sys.argv[1:] or ["drive", *K.KINDS, "culvert", "grey"]:
        scene("stone" if mode == "grey" else mode, mode == "grey")
