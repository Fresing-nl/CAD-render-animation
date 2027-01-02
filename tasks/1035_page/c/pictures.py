"""Rebuild the invented review views with the test venv, from the repository root."""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[2]))
from fresing_render.core import ways_small as ways, plant_shapes as plants

EXTRA = {"leaf": ("668437", .83, .3), "shade": ("38552b", .88, .22),
         "lawn": ("718841", .93, .12), "canal": ("477373", .19, .45),
         "glass": ("405569", .24, .12), "wall": ("dfd0bc", .86, .25)}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    col, rough, pitch = (ways.FINISH | EXTRA)[name]
    rgb = [(x/255)**2.2 for x in bytes.fromhex(col)]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, wire = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = .7 if name == 'steel' else 0
    coord = nodes.new('ShaderNodeTexCoord').outputs['Object']
    if name in ('wood', 'oak', 'root'):
        vec = nodes.new('ShaderNodeVectorMath')
        vec.operation = 'MULTIPLY'
        vec.inputs[1].default_value = (4, .45, 3)
        wire(coord, vec.inputs[0])
        coord = vec.outputs[0]
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1/pitch
    noise.inputs['Detail'].default_value = 4
    wire(coord, noise.inputs[0])
    ramp = nodes.new('ShaderNodeValToRGB')
    for el, fac, loc in zip(ramp.color_ramp.elements, (.66, 1.35), (.28, .72)):
        el.color = (*[x*fac for x in rgb], 1)
        el.position = loc
    wire(noise.outputs[0], ramp.inputs[0])
    wire(ramp.outputs[0], shader.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .43
    bump.inputs['Distance'].default_value = pitch*.085
    wire(noise.outputs[0], bump.inputs['Height'])
    wire(bump.outputs[0], shader.inputs['Normal'])
    return mat


def mesh(name, verts, faces, materials):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    ids = {key: i for i, key in enumerate(dict.fromkeys(materials))}
    for key in ids:
        data.materials.append(material(key))
    data.polygons.foreach_set('material_index', [ids[key] for key in materials])
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def box(x, y, z, l, w, h, mat):
    verts = [(x+i*l/2, y+j*w/2, z+k*h) for k in (-1, 0) for i, j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return mesh(mat, verts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], [mat]*6)


def plant(kind, x, y, z, size):
    key = kind+str(rng.randrange(3))
    if key not in bpy.data.meshes:
        buf = getattr(plants, kind)(seed=rng.randrange(1000), **({} if kind == "grass_clump" else {"lod": "LIGHT"}))
        def colour(s):
            if kind == "rock":
                return "stone"
            if "bark" in s or "wood" in s:
                return "root"
            return "shade" if kind in ("bush", "spruce") else "leaf"
        obj = mesh(key, buf.verts().tolist(), buf.f, [colour(s) for s in buf.m])
    else:
        obj = bpy.data.objects.new(key, bpy.data.meshes[key])
        bpy.context.collection.objects.link(obj)
    obj.location = x, y, z
    obj.scale = (size,)*3
    obj.rotation_euler.z = rng.random()*6.28


def way(name, hw, line, events=(), **tags):
    return dict(id=name, tags=dict(highway=hw, **tags), line=line,
                events=[dict(kind=k, at=a, width=w) for k, a, w in events])


def scene(key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 6
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1080, 675
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 86
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sky = sc.world.node_tree.nodes["Background"]
    sky.inputs["Color"].default_value = (.58, .77, 1., 1.)
    sky.inputs["Strength"].default_value = 1.15 if key == "wood" else .62
    bpy.ops.object.light_add(type='SUN', rotation=(.43, -.78, -.65))
    bpy.context.object.data.energy = 4.2
    bpy.context.object.data.angle = .07
    sc.view_settings.exposure = {"park": .85, "wood": 1.65}.get(key, 0.)
    sc.view_settings.look = "AgX - Medium High Contrast"
    eye, aim = (1, -.62, 1.62), (7, 0, .1)
    straight = [(0, 0, 0), (42, 0, 0)]
    if key == "street":
        rows = [way("A", "residential", straight, [("crossing", 11, 3), ("drive", 22, 3)],
                    width=6, sidewalk="both", **{"cycleway:right": "track", "cycleway:right:oneway": "no",
                    "sidewalk:right:width": 2.4})]
        box(21, 0, -.015, 42, 6, .3, "asphalt")
        box(21, -3.175, .012, 42, .35, .2, "pavers")
        box(11, -5.8, -.012, 3, 5.65, .25, "asphalt")
        for i in range(7):
            box(9.75+.42*i, 0, -.01, .22, 6, .01, "white")
        for i in range(10):
            x = i*5+1
            plant("tree", x, 5.85, -.15, .66)
            if i%2 == 1:
                plant("tree", x, -10.5, -.15, .75)
            for y in (-15, 11):
                h = rng.uniform(5.5, 9.)
                box(x, y, h, 5, 6, h+.2, rng.choice(("wall", "clinker", "burnt")))
                for floor in range(2):
                    for t in (-1., 1.):
                        box(x+t, y-math.copysign(3, y), 2.5+floor*2.7, 1.24, .09, 1.55, "glass")
        eye, aim = (.15, -6.45, 1.68), (6.4, -5.55, .07)
        for i in range(13):
            plant("tree", 43+rng.random()*4, i*3-18, -.12, .85)
        for i in range(10):
            box(i*4+1, 0, -.009, 1.8, .105, .01, "white")
    elif key == "park":
        rows = [way("P", "footway", [(i*.5, 2.45*(1-math.cos(i*.085)), 0) for i in range(82)], surface="fine_gravel", edge="board", width=2.3)]
    elif key == "wood":
        rows = [way("W", "path", [(0, 0, 0), (5, 0, 0), (9, -.8, 0), (12, -1, 0), (19, 1, 0), (35, 2, 0)],
                    [("root", 3.2, .5), ("wet", 6, 3), ("puddle", 6.4, .7), ("waymark", 9, 1),
                     ("stile", 14, 1)], width=1.5)]
        eye, aim = (.35, -.25, 1.6), (5, -.28, .12)
    elif key == "mountain":
        rows = [way("M", "path", [(-12,-2,0), (0,0,0), (4,0,0), (7,1,.4)], surface="trail", width=1.5),
                way("S", "steps", [(7,1,.4), (13,3,3.2)], step_count=17, material="stone", width=1.55),
                way("T", "path", [(13,3,3.2), (20,5,3.5), (28,5,5), (46,4,7)], surface="trail", width=1.55)]
        eye, aim = (2.6, -.51, 1.64), (9, 1.8, 1.75)
    else:
        rows = [way("Quay", "footway", [(0,0,0), (7,0,0)], surface="concrete:plates", width=3),
                way("Channel", "footway", [(7,0,0), (24,0,0)], bridge="yes", material="wood", width=3),
                way("Quay2", "footway", [(24,0,0), (49,0,0)], surface="concrete", width=3)]
        for i in range(60):
            plant("tree", 51+rng.random()*7, 2*i-60, -1.1, rng.uniform(.5, 1.))
        box(56, 0, -.92, 12, 150, 1, "lawn")
        box(20, 0, -1.1, 280, 280, 4, "canal")
        for x in (-5.5, 36.5):
            box(x, 6, -.09, 25, 16, 1.7, "joint")
            for j in range(10):
                for i in range(6):
                    box(x-11.25+2.5*j, -.64+i*2.66, -.05, 2.48, 2.64, .1, "concrete")
            for i in range(5):
                box(x-math.copysign(12.32, x), 2.86+i*2.42, .04, .36, 2.4, .23, "granite")
            box(x, -1.88, .04, 25, .26, .24, "granite")
            for i in range(6):
                plant("tree", x+i*3-8, 4, -.1, .74)
        eye, aim = (6.7, -.83, 1.65), (12, 0, .31)
    out = ways.build(rows, country="NL", detail="near")
    assert not out["left_out"]
    for p in out["pieces"]:
        mesh(p["id"], **p["mesh"])
    if key == "wood":
        for p in out["pieces"]:
            for asset in p["assets"]:
                if asset["model"] != "stile":
                    continue
                x, y, _ = asset["at"]
                for sign in (-1, 1):
                    for i in range(1, 6):
                        box(x, y+sign*(.72+1.6*i), 1.1, .1, .1, 1.25, "wood")
                    for z in (.28, .62, 1.05):
                        box(x, y+sign*4.64, z, .045, 8, .09, "oak")
    if key not in ("promenade", "mountain"):
        box(15, 0, -.105 if key == "street" else -.04, 130, 130, 1, "earth" if key == "wood" else "lawn")
    if key in ("park", "wood", "mountain"):
        line = [pt for r in rows for pt in r["line"]]
        for i in range(950):
            a, b = rng.choice([(a,b) for a,b in zip(line,line[1:]) if a != b])
            x = rng.uniform(a[0], b[0])
            r = (x-a[0])/(b[0]-a[0])
            if key == "mountain" and x > 6:
                continue
            y = a[1]+(b[1]-a[1])*r + rng.choice((-1,1))*rng.uniform(1.22 if key == "park" else .8, 2.4)
            plant("grass_clump", x, y, -.043, rng.uniform(.26,.9))
        for i in range(390):
            x = rng.uniform(-5, 42)
            y = rng.uniform(-15, 15)
            if any(min(a[0], b[0]) <= x <= b[0] and abs(y-a[1]-(b[1]-a[1])*(x-a[0])/(b[0]-a[0])) < 2
                   for a, b in zip(line, line[1:]) if b[0] > a[0]):
                continue
            if key == "mountain":
                z = max(0, min(4, (x-6)*.4))
                plant("rock", x, y, z-.7, rng.uniform(1, 3.2))
                if i%7 == 0:
                    plant("spruce", x, y, z-1.6, rng.uniform(.5, 1.2))
            elif i < (35 if key == "park" else 67):
                plant("tree", x, y, -.12, rng.uniform(.61, 1.36))
            elif i%3 == 0 or key == "wood":
                plant("bush", x, y, -.11, rng.uniform(.24, .99))
        if key == "mountain":
            verts, faces = [], []
            for i in range(-55, 171):
                x = i*.3
                for j in range(151):
                    y = -21+j*.3
                    a, b = next(((a,b) for a,b in zip(line,line[1:]) if a[0] <= x < b[0]), (line[-2],line[-1]))
                    f = (x-a[0])/(b[0]-a[0])
                    d = abs(y-(a[1]+f*(b[1]-a[1])))
                    z = a[2]+f*(b[2]-a[2])-(.21 if 6.7 <= x < 13.3 else .04)
                    z += min(1,max(0,d-.86))*(.45*math.sin(y*.97)+rng.uniform(-.13,.14)+.46)
                    verts.append((x,y,z))
                    if i > -55 and j:
                        n = (i+55)*151+j
                        faces.append((n-152,n-1,n,n-151))
            mesh("Bank",verts,faces,["earth"]*len(faces))
            for i in range(85):
                x = rng.uniform(5.5, 15)
                y = 1+(x-7)/3+rng.choice((-1,1))*rng.uniform(1.92, 3.42)
                z = verts[(round(x/.3)+55)*151+round((y+21)/.3)][2]
                plant("rock" if i%4 == 0 else "bush", x,y,z-.18,rng.uniform(.34,.86))
    bpy.ops.object.camera_add()
    cam = sc.camera = bpy.context.object
    cam.data.lens = 32
    for view, loc, target in [("eye", eye, aim), ("30m", (4,-18,30), (13,0,0)), ("above", (15,0,42), (15,0,0))]:
        if "quick" in sys.argv and view != "eye":
            continue
        cam.location = loc
        cam.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        if "quick" in sys.argv:
            sc.render.resolution_percentage = 62
            sc.cycles.samples = 3
        sc.render.filepath = str(OUT / f"{key}-{view}.jpg")
        bpy.ops.render.render(write_still=True)
        if key == "promenade" and view == "eye" and "quick" not in sys.argv:
            grey = bpy.data.materials.new("Grey")
            grey.use_nodes = True
            grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.26, .26, .26, 1)
            sc.view_layers[0].material_override = grey
            sc.render.filepath = str(OUT / "grey.jpg")
            bpy.ops.render.render(write_still=True)
            sc.view_layers[0].material_override = None


if __name__ == "__main__":
    for key in ("street", "park", "wood", "mountain", "promenade"):
        if len(sys.argv) > 1 and "quick" not in sys.argv and key not in sys.argv:
            continue
        rng = random.Random(key)
        scene(key)
