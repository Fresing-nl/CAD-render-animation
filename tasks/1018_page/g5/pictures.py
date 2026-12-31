"""Rebuild the g5 page with Blender 5.2 as a module, from the project root.

~/venv/bin/python tasks/1018_page/g5/pictures.py [depot office tank] [12m 3m above road yard dusk grey]
"""

import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.blender import buildings as BL
from fresing_render.core import building_gen as G
from fresing_render.core.building_pieces import g5_port as port
from fresing_render.core.building_pieces.mesh import Mesh

OUT = Path(os.getenv("G5_OUT", Path(__file__).parent))
WIDTH = int(os.getenv("G5_WIDTH", 940))
STYLES = {"depot": ("industry", "sheet_depot", 0), "office": ("office", "quay_office", 11),
          "tank": ("silo", "liquid_store", 1)}
VIEWS = {
    "depot": {"12m": ((7, -12, 1.65), (23, 0, 4), 20),
              "3m": ((20, -3, 1.65), (21.5, 0, 2.4), 15),
              "above": ((67, -57, 42), (28, 10, 4), 40),
              "yard": ((-75, -153, 114), (104, 49, 1), 24)},
    "office": {"12m": ((14, 21, 1.65), (7.5, 5, 5.3), 23),
               "3m": ((4, -3, 1.65), (6.2, 0, 1.5), 22),
               "road": ((-1, -12, 1.65), (7.5, 4, 3.4), 28),
               "above": ((24, 23, 16), (7.5, 4, 3.7), 36),
               "yard": ((-35, 83, 52), (40, -30, 1), 19)},
    "tank": {"12m": ((18, -12, 1.65), (18, 8, 8.6), 15),
             "3m": ((8, -.59, 1.65), (12, .5, 2.9), 17),
             "above": ((49, -42, 42), (18, 18, 7), 41),
             "yard": ((-110, -128, 99), (77, 74, 3), 24)}
}


def add(name, mesh, location=(0, 0, 0), turn=0):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = location
    ob.rotation_euler.z = math.radians(turn)
    return ob


def building(style, x=0, y=0, number=None, turn=0, level="full", **fixed):
    kind, word, seed = STYLES[style]
    height = fixed.pop("h", None) if style == "tank" else None
    b = G.make(kind, seed if number is None else number, word, fixed=fixed)
    if height:
        b = G.change(b, "main/heights/0", height)
    d = port.draw(b, level)
    me = BL.mesh(word, d.whole(), d.number, BL.AGE[b.care])
    return add(word, me, (x, y, 0), turn)


def paint(rgb, rough=.85, scale=0):
    mat = bpy.data.materials.new(str(rgb))
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*rgb, 1)
    bs.inputs["Roughness"].default_value = rough
    if scale:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 5
        links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs[0])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .34
        bump.inputs["Distance"].default_value = .065
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs[0], bs.inputs["Normal"])
    return mat


def terrain(stage, materials):
    pack = stage.pack()
    mesh = bpy.data.meshes.new("Site")
    at, faces = 0, []
    for n in pack.N:
        faces.append(list(range(at, at+int(n))))
        at += int(n)
    mesh.from_pydata(pack.V.tolist(), [], faces)
    for name in pack.looks:
        mesh.materials.append(materials[name])
    mesh.polygons.foreach_set("material_index", pack.look.astype("int32"))
    add("Site", mesh)


def lamp(x, y, z, energy):
    data = bpy.data.lights.new("Work light", "POINT")
    data.energy, data.color, data.shadow_soft_size = energy, (1, .64, .29), .35
    add("Work light", data, (x, y, z))


def site(style, yard, dusk):
    m = Mesh()
    mats = {"ground": paint((.13, .14, .145), scale=2), "road": paint((.075, .085, .095), scale=3),
            "edge": paint((.35, .36, .35)), "mark": paint((.76, .58, .2)),
            "water": paint((.025, .09, .12), .19, 1.2), "iron": paint((.045, .055, .065), .48),
            "pipe": paint((.54, .56, .56), .38), "grass": paint((.12, .16, .08), scale=2)}
    m.box(-1500, 1500, -1500, 14 if style == "office" else 1500, -2, -.012, "ground")
    if style == "office":
        m.box(-1500, 1500, 13, 1500, -3, -1.1, "water")
        m.box(-400, 400, 13.45, 14.15, -.5, .08, "edge")
        for x in range(-150, 210, 8):
            m.lathe([(.28, 0), (.22, .12), (.17, .42), (.28, .46), (.26, .52)], "iron", (x, 13.1))
            m.box(x-.28, x+.28, 14.05, 14.4, -1.3, .04, "iron")
        m.box(-300, 400, -14, -5, -.11, .008, "road")
    if style == "depot":
        for i in range(4 if yard else 1):
            for x in (12.3, 18.3, 24.3, 30.3, 36.3):
                m.box(x+75*i-.055, x+75*i+.055, -16, -.75, -.03, .002, "mark")
        for y in (-37, 42, 121):
            m.box(-400, 500, y-5, y+5, -.06, 0, "road")
        for a, b in ((-7, 5), (46, 67)):
            for x in (a, b):
                m.box(x-.1, x+.1, -31, -30.8, 0, 2.15, "iron")
            for j in range((b-a)*6):
                x = a+j/6
                m.box(x, x+.025, -31, -30.97, 0, 1.9, "iron")
            for z in (.22, 1.6):
                m.box(a, b, -31.04, -30.97, z, z+.04, "iron")
    if yard:
        # Keep the working surface grey only where a yard actually stands.
        x0, x1, y0, y1 = {"depot": (-20, 302, -84, 279), "office": (-77, 172, -127, 14),
                          "tank": (-34, 271, -59, 255)}[style]
        m.box(-1500, 1500, -1500, y0, -.2, -.002, "grass")
        m.box(-1500, x0, y0, y1, -.2, -.002, "grass")
        m.box(x1, 1500, y0, y1, -.2, -.002, "grass")
        if style != "office":
            m.box(-1500, 1500, y1, 1500, -.2, -.002, "grass")
    if not yard:
        building(style)
    elif style == "tank":
        # Three batches of four. The north pair faces back into its service aisle.
        for group, (x, y, w, h) in enumerate(((0, 0, 36, 13), (124, 0, 30, 11), (0, 124, 32, 17))):
            for i in range(4):
                u, v = x+55*(i % 2), y+55*(i//2)
                back = i >= 2
                building("tank", u+w*back, v+w*back, 11+group*11+i, 180 if back else 0,
                         level="light", w=w, h=h)
            for a in (-9, 99):
                m.box(x-9, x+99, y+a, y+a+.6, -.05, 1.8, "edge")
                m.box(x+a, x+a+.6, y-9, y+99, -.05, 1.8, "edge")
            for a in (0, 1, 2):
                m.tube([(x-3, y+43+a, 1.15), (x+95, y+43+a, 1.15)], .24, "pipe", caps=(True, True))
            for a in range(0, 95, 6):
                m.box(x+a, x+a+.4, y+42, y+46, 0, .95, "edge")
        for a in (-25, 105, 230):
            m.box(-90, 350, a, a+8, -.07, .006, "road")
            m.box(a, a+8, -75, 350, -.07, .003, "road")
        for i in range(4):
            building("depot", 123+i%2*72, 144+i//2*59, 90+i, level="light")
        for i in range(3):
            x = 25*i
            m.box(x, x+17, -48, -32, -.1, .18, "edge")
            for j in range(4):
                a = x+2+j*4
                m.box(a-1, a+1, -41, -38, .17, 1.6, "iron")
                m.tube([(a, -41, .85), (a, -44, .85), (a, -44, 2.7), (a, -35, 2.7), (a, -35, 0)], .23, "pipe")
        building("office", 86, -44, level="light")
    elif style == "depot":
        for i in range(16):
            building("depot", 75*(i%4), 80*(i//4), 20+i, level="light",
                     **({"w": 26, "d": 16, "plinth": 0} if i >= 13 else {}))
        for i in range(3):
            building("office", 45*i, -66, 10+i, level="light")
        # Small utility building on the transformer plot.
        b = G.make("industry", 31, "plain", fixed={"w": 8, "d": 6, "h": 4, "plinth": 0, "roof": "flat"})
        d = port.draw(b, "light")
        add("Utility", BL.mesh("Utility", d.whole(), d.number), (165, -66, 0))
        for x in (165.6, 170.5):
            for i in range(13):
                m.box(x, x+1.9, -66.12, -65.96, .55+.17*i, .68+.17*i, "iron")
    else:
        for i in range(2):
            building("office", i*105, 0, 11+i, level="light")
        for i in range(10):
            building("depot", (i%5)*44-58, -62-(i//5)*60, 30+i, level="light",
                     w=23, d=17, h=5, plinth=0)
        for i in range(5):
            building("depot", i*17+18, 1, 7+i, level="light", w=7, d=8, h=4, plinth=0)
        for i in range(3):
            b = G.make("shop", 75+i, "plain", fixed={"w": 8, "d": 9, "storeys": 2})
            d = port.draw(b, "light")
            add("Shops", BL.mesh("Shop", d.whole(), d.number), (-24+8*i, 0, 0))
    if yard:
        for i in range(12):
            x = 16+(i%6)*36
            y = {"depot": (-20, 66), "office": (-4, -72), "tank": (-20, 102)}[style][i//6]
            if style == "office":
                x -= 48
            m.lathe([(.11, 0), (.065, 8)], "iron", (x, y))
            m.box(x-.28, x+.28, y-.3, y+.3, 7.94, 8.15, "edge")
            if dusk:
                lamp(x, y, 7.7, 1700)
    terrain(m, mats)


def picture(style, view):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    dusk = view == "dusk"
    site(style, view in ("yard", "dusk"), dusk)
    world = sc.world = bpy.data.worlds.new("Sea sky")
    world.use_nodes = True
    nodes = world.node_tree.nodes
    sky = nodes.new("ShaderNodeTexSky")
    sky.sun_elevation = math.radians(3 if dusk else 29)
    sky.sun_rotation = math.radians(42 if style == "office" and view not in ("road", "3m") else 135)
    sky.sun_size = math.radians(2)
    world.node_tree.links.new(sky.outputs[0], nodes["Background"].inputs[0])
    nodes["Background"].inputs[1].default_value = .12 if dusk else .078
    if view == "grey":
        # A low side light picks out the ribs and the depth of the window band.
        background = nodes["Background"]
        world.node_tree.links.remove(background.inputs[0].links[0])
        background.inputs[0].default_value = (.95, .95, .95, 1)
        background.inputs[1].default_value = .38
        side = add("Side light", bpy.data.lights.new("Side light", "SUN"))
        side.rotation_euler = (math.radians(65), 0, math.radians(66 if style != "office" else 115))
        side.data.energy, side.data.angle = 4, math.radians(4)
        bpy.context.view_layer.material_override = paint((.32, .32, .32))
    if dusk:
        for mat in bpy.data.materials:
            if "glass_office" in mat.name:
                tree = mat.node_tree
                light = tree.nodes.new("ShaderNodeEmission")
                light.inputs[0].default_value = (1, .65, .31, 1)
                light.inputs[1].default_value = 1.6
                tree.links.new(light.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    at, target, lens = VIEWS[style][{"grey": "above", "dusk": "yard"}.get(view, view)]
    sc.camera = cam = add("Camera", bpy.data.cameras.new("Camera"), at)
    cam.data.lens, cam.data.clip_end = lens, 3000
    cam.rotation_euler = (Vector(target)-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.max_bounces = (12 if WIDTH > 720 else 3), 4
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = WIDTH, round(WIDTH*.59), 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 89
    sc.render.filepath = str(OUT / f"{style}-{view}.jpg")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    for view in ("12m", "3m", "above", "yard", "dusk", "grey", "road"):
        for style in STYLES:
            if (not set(args).intersection(STYLES) or style in args) and (view != "road" or style == "office"):
                if not set(args).difference(STYLES) or view in args:
                    picture(style, view)
