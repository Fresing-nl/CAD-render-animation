"""Rebuild the invented gardens with Blender Python. Run from the checkout.
~/venv/bin/python tasks/1035_page/j/pictures.py --out tasks/1035_page/j
"""
import argparse
import json
import math
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.blender import maker_scatter as ms
from fresing_render.core import green_plan, mapdata, place_land, plant_sets, real_place, terrain
from tools import make_test_places as made

LAND = "beech plantation heath dune reed_bed hay_meadow olive_terrace savanna half_desert rainforest mangrove tundra"
PARKS = "english french japanese botanic"
VIEWS = "april august october january thirty above grey"
COLOURS = dict(grass=(.082, .132, .026), mud=(.089, .052, .023), sand=(.49, .346, .182),
               gravel=(.34, .27, .17), rock=(.145, .131, .12))


def garden(name, month):
    m = made.Map(1)
    m.area(m.box(0, 0, 84, 70), leisure="park" if name in PARKS.split() else "nature_reserve",
           green_kind=name, direction="90")
    if name in ("reed_bed", "mangrove"):
        m.area([(-43, -30), (43, -30), (43, -9), (19, -6), (-6, -13), (-43, 2)], natural="water")
    data = mapdata.read(json.dumps(m.data()).encode())
    pl = real_place.make(data, made.LAT, made.LON, 110, step=.5, grass=False)
    if name not in PARKS.split() and name not in ("reed_bed", "mangrove"):
        amp = dict(dune=4, heath=2.8, tundra=3.5, hay_meadow=1.8).get(name, .76)
        pl.terrain.hills(amp=amp, scale=18, seed=17, keep_flat=0)
    return pl.terrain, green_plan.plan(pl, data, month=month, seed=47)


def obj(name, data, at=(0, 0, 0)):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    return ob


def ground(t, patches, name, month, aerial):
    # A vertex for each terrain point. Fine texture and relief are in real metres.
    x, y = t.grid(t.whole())
    x, y = np.broadcast_arrays(x, y)
    z = t.h.astype(float).copy()
    colour = np.zeros((*x.shape, 3))
    colour[:] = COLOURS["sand" if name in ("dune", "half_desert") else "grass"]
    # A distant rolling skyline, outside the planted plot.
    radius = np.hypot(x, y)
    z += np.clip((radius-40)/40, 0, 1) * (9+14*terrain.fbm(x, y, 22, seed=11))
    colour *= (1 - .6*np.clip((radius-40)/24, 0, 1))[:, :, None]
    wet = np.zeros(x.shape, bool)
    for p in patches:
        if "runs" not in p:
            continue
        mask = place_land.mask(t, p)
        col = sum(np.array(COLOURS[k])*v for k, v in p["shares"].items())
        if month in (8, 1, 10):
            col *= [1.32, .91, .95]
        colour[mask] = col
        if p["role"] == "pond":
            wet |= mask
    if name in ("reed_bed", "mangrove"):
        wet |= y < np.interp(x, [-43, -6, 19, 43], [2, -13, -6, -9])
    colour *= (1+.78*terrain.fbm(x, y, 5))[:, :, None]
    z[wet] = -.28
    z -= .012
    if aerial:
        # Keep the whole high view on the ground, including beyond the plot.
        pad = 80
        def extend(axis):
            return np.r_[np.linspace(axis[0]-400, axis[0], pad, endpoint=False), axis,
                         np.linspace(axis[-1]+5, axis[-1]+400, pad)]
        x, y = np.meshgrid(extend(x[0]), extend(y[:, 0]))
        z = np.pad(z, pad, mode="edge")
        colour = np.pad(colour, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        out = np.clip((np.maximum(abs(x), abs(y))-64)/30, 0, 1)
        z += out*(10 + 35*terrain.fbm(x, y, 85, seed=3))
        colour += (out*.045*terrain.fbm(x, y, 39, seed=33))[:, :, None]
        colour = np.maximum(.006, colour)
    h, w = x.shape
    ids = np.arange(x.size).reshape(x.shape)[:-1, :-1].ravel()
    mesh = bpy.data.meshes.new("Earth")
    mesh.from_pydata(np.stack((x, y, z), axis=-1).reshape(-1, 3).tolist(), [],
                     np.stack([ids, ids+1, ids+w+1, ids+w], axis=1).tolist())
    obj("Earth", mesh)
    rgb = mesh.attributes.new("soil", "FLOAT_VECTOR", "POINT")
    rgb.data.foreach_set("vector", colour.astype("f").ravel())
    mat = bpy.data.materials.new("Turf")
    mesh.materials.append(mat)
    nt = mat.node_tree
    def noise(scale):
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 5
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], tex.inputs[0])
        return tex.outputs[0]
    bs = nt.nodes.get("Principled BSDF")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "soil"
    mult = nt.nodes.new("ShaderNodeVectorMath")
    mult.operation = "SCALE"
    nt.links.new(attr.outputs["Vector"], mult.inputs[0])
    contrast = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(noise(1.3), contrast.inputs[0])
    contrast.inputs[1].default_value = .24
    contrast.inputs[2].default_value = .76
    contrast.inputs[3].default_value = .4
    contrast.inputs[4].default_value = 1.55
    nt.links.new(contrast.outputs[0], mult.inputs["Scale"])
    nt.links.new(mult.outputs[0], bs.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = .035
    nt.links.new(noise(44), bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bs.inputs["Normal"])
    if wet.any():
        bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -.085))
        pond = bpy.data.materials.new("Pond")
        bpy.context.object.data.materials.append(pond)
        nt = pond.node_tree
        bs = nt.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (.014, .043, .033, 1)
        bs.inputs["Roughness"].default_value = .13
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = .012
        nt.links.new(noise(4), bump.inputs["Height"])
        nt.links.new(bump.outputs[0], bs.inputs["Normal"])


def shape(p):
    buf = green_plan.shape(p)
    mesh = ms.mesh_from(p["plant"], buf)
    for material in mesh.materials:
        name = material.name.removeprefix("FR plant ")
        if ms._colours(name)[0] not in ("bark", "birch") or material.get("collar"):
            continue
        material["collar"] = True
        nt = material.node_tree
        bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        base = bs.inputs["Base Color"]
        if not base.links:
            continue
        xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], xyz.inputs[0])
        value = nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(xyz.outputs["Z"], value.inputs[0])
        value.inputs[2].default_value = 1.7
        value.inputs[3].default_value = .14
        value.inputs[4].default_value = .86
        mult = nt.nodes.new("ShaderNodeVectorMath")
        mult.operation = "SCALE"
        nt.links.new(base.links[0].from_socket, mult.inputs[0])
        nt.links.new(value.outputs[0], mult.inputs["Scale"])
        nt.links.new(mult.outputs[0], base)
    if p["colours"]:
        for i, material in enumerate(mesh.materials):
            name = material.name.removeprefix("FR plant ")
            if ms._colours(name)[0] in ("leaf", "silver", "needle", "grass"):
                key = name + p["season"]
                ms.MATS[key] = (ms._colours(name)[0], *map(tuple, p["colours"]))
                mesh.materials[i] = ms._material(key)
    return mesh


def draw(view, out, width, samples):
    started = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    name = "mixed" if view in VIEWS.split() else view
    month = dict(january=1, april=4, august=8, october=10).get(view, 6)
    t, patches = garden(name, month)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = width, int(width*.56)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 87
    sc.render.filepath = str((out / (view+".jpg")).resolve())
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.world = bpy.data.worlds.new("Afternoon")
    nt = sc.world.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation = math.radians(31)
    sky.sun_rotation = math.radians(215)
    sky.sun_size = math.radians(2)
    nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = .23
    sc.view_settings.exposure = -.25 if name in ("beech", "plantation", "mixed", "rainforest") else -1.17
    if name in ("beech", "rainforest", "mixed", "plantation"):
        # Diffuse skylight scattered back under the canopy.
        skyfill = bpy.data.lights.new("Soft sky", "AREA")
        skyfill.energy, skyfill.size = 620, 12
        obj("Soft sky", skyfill, (-3, -18, 5))
    sc.view_settings.look = "AgX - Medium High Contrast"
    cam = sc.camera = obj("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 31
    pos, target = (0, -17, 1.65), (2, 0, 1.36)
    if name in ("reed_bed", "mangrove"):
        pos, target = (0, -21, 1.65), (1, -8, .97)
    if name in ("tundra", "heath", "hay_meadow", "dune"):
        target = (0, -8, -.5)
    if name in PARKS.split():
        pos, target = (-25, -13, 1.65), (1, -1, .7)
    if name == "english":
        pos, target = (31, -27, 1.65), (3, -9, 2.45)
    if name == "beech":
        pos, target = (-4, -26, 1.65), (4, 0, 2.4)
    if name == "french":
        pos, target = (-16, 0, 1.65), (0, 0, -.37)
    if name == "mangrove":
        pos, target = (0, -21, 1.65), (1, -8, 3.5)
    if name == "plantation":
        pos, target = (2.24, -23, 1.65), (2.24, 0, 2.5)
    if name == "savanna":
        pos, target = (7, -27, 1.65), (1, 0, 2.6)
    if name == "japanese":
        pos, target = (-21, -11, 1.65), (-3, -4, 1.07)
    if name == "rainforest":
        pos, target = (3, -38, 1.65), (0, -18, 5)
    if name == "mixed":
        pos, target = (6, -39, 1.65), (0, -9, 7.5)
    if view not in ("above", "thirty") and name not in ("reed_bed", "mangrove"):
        pos = (*pos[:2], pos[2]+float(t.height(*pos[:2])))
    if view == "thirty":
        pos, target = (24, -77, 30), (0, -4, 9)
    if view == "above":
        pos, target = (0, 0, 144), (0, 0, 0)
    cam.location = pos
    cam.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    ground(t, patches, name, month, view in ("above", "thirty"))
    meshes = {}
    plants = green_plan.expand(t, patches, bounds=(-42, -35, 42, 35), level="normal")
    for p in plants:
        x, y, z = p["place"]
        d = math.dist(pos, (x, y, z))
        h = p["size"][2]
        if h < 1.5 and d > 24 and view not in ("thirty", "above"):
            if d > 47 or (p["variant"] != 1 and name not in ("japanese", "french")):
                continue
        if view not in ("thirty", "above") and d < .98 and h > 1:
            continue
        if d < 4 or h > 3 and d < 14 or d < 13 and p["plant"] in ("hay_tuft", "straw_tuft", "reed"):
            p["lod"] = "DETAILED"
        if d > max(45, 6*h) and h > 1.5 and p["plant"] != "japanese_maple":
            p["lod"] = "FAR"
        if p["plant"] == "japanese_maple" or (p["plant"] == "litter" and d < 11):
            p["lod"] = "DETAILED"
        if view in ("above", "thirty") and h > 5:
            p["lod"] = "LIGHT"
        key = p["plant"], p["variant"], p["lod"]
        if key not in meshes:
            meshes[key] = shape(p)
        ob = obj(p["id"], meshes[key], (x, y, z))
        ob.scale = (h / plant_sets.plants()[p["plant"]].height,)*3
        ob.rotation_euler.z = p["turn"]
    if view == "grey":
        sc.view_layers[0].material_override = bpy.data.materials.new("Clay")
    bpy.ops.render.render(write_still=True)
    print(view, len(plants), len(meshes), round(time.monotonic()-started, 1), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("views", nargs="*", default=(LAND+" "+PARKS+" "+VIEWS).split())
    ap.add_argument("--out", type=Path, default=Path(__file__).parent)
    ap.add_argument("--width", type=int, default=880)
    ap.add_argument("--samples", type=int, default=6)
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for view in args.views:
        draw(view, args.out, args.width, args.samples)
