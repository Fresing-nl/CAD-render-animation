"""1037i. ~/venv/bin/python tools/wear_area_pictures.py <folder> [--bench] [--quick]

A generic welded paint sample. Guessed dimensions in metres except the 120 x 6 section (tasks/1037/i/REF.md).
The working sea is flat with ripple normals. The deck is a patch of plate, no model of a ship.
"""

import argparse
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fresing_render
from fresing_render.blender import build, condition, materials, surroundings, wear_areas as areas
from fresing_render.core import wear_areas as WA
from crane_pictures import camera

POST, WALL, HEIGHT, SPAN, DEPTH = .12, .006, 1.65, 1.88, .78
PLATE, FOOT, BEAD = .022, .26, .006
DECK = .56


def link(sc, name, data):
    ob = bpy.data.objects.new(name, data)
    sc.collection.objects.link(ob)
    return ob


def piece(sc, root, name, at, size, mat, radius=.003):
    from fresing_render.core.lifting_shapes import box
    shape = box((0., 0., 0.), size)
    me = bpy.data.meshes.new(name)
    me.from_pydata(shape.verts.tolist(), [], shape.tris.tolist())
    ob = link(sc, name, me)
    me.materials.append(mat)
    if root:
        ob.parent = root
        ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", name
    ob.location = at
    if radius:
        bevel = ob.modifiers.new("Rolled edge", "BEVEL")
        bevel.width, bevel.segments, bevel.harden_normals = radius, 4, True
        ob.modifiers.new("Flat faces", "WEIGHTED_NORMAL")
    return ob


def frame(sc):
    root = link(sc, "Paint sample", None)
    root[build.PROP_ROOT], root[build.PROP_KIND] = True, "assembly"
    paint = materials.ensure_material("Sea blue", "paint_satin", "RAL 5015")

    def steel(at, size, name="Frame", radius=WALL * 1.6):
        return piece(sc, root, name, at, size, paint, radius)

    for x in (-SPAN/2, SPAN/2):
        for y in (-DEPTH/2, DEPTH/2):
            steel((x, y, PLATE/2), (FOOT, FOOT, PLATE), "Foot plate", .002)
            steel((x, y, (HEIGHT+PLATE)/2), (POST, POST, HEIGHT-PLATE))
            steel((x, y, HEIGHT+WALL/2), (POST, POST, WALL), "Cap", .002)
            steel((x, y, PLATE+.003), (POST+BEAD, POST+BEAD, .01), "Weld", .004)
            for z in (.19, HEIGHT-.09):
                if y < 0:
                    steel((x, 0, z), (POST, DEPTH-POST, POST))
                if x < 0:
                    steel((0, y, z), (SPAN-POST, POST, POST))
                for axis, sign in ((0, np.sign(x)), (1, np.sign(y))):
                    seam, size = [x, y, z], [POST+BEAD, POST+BEAD, POST+BEAD]
                    seam[axis] -= sign * (POST + BEAD)/2
                    size[axis] = BEAD*1.6
                    steel(seam, size, "Weld", .004)
    for x in (-.32, .32):
        for y in (-DEPTH/2, DEPTH/2):
            steel((x, y, HEIGHT/2+.05), (.08, .08, HEIGHT-.40), "Upright", .006)
    for f, y, z in ((1, 0, DECK), (4, 0, 1.15), (10, 3.2, 1.15), (16, 3.2, -HEIGHT/2),
                    (22, 3.2, 1.15), (28, 0, 1.15), (31, 0, DECK)):
        root.location = (0., y, z)
        root.keyframe_insert("location", frame=f)
    sc.frame_start, sc.frame_end = 1, 31
    sc.frame_set(1)
    return root


def stage(sc):
    floor = materials.ensure_material("Deck", "paint_matte", "RAL 7012", .28)
    for i in range(-4, 2):
        piece(sc, None, "Deck", (0, i-.5, DECK-.04), (12., .998, .08), floor)
    yellow = materials.ensure_material("Edge", "paint_satin", "RAL 1023", .45)
    piece(sc, None, "Edge", (0, .87, DECK), (12., .09, .001), yellow, 0)
    sea = bpy.data.materials.new("Sea")
    sea.use_nodes = True
    b = materials._Nodes(sea.node_tree)
    bsdf = sea.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (.012, .073, .095, 1.)
    bsdf.inputs["Roughness"].default_value = .18
    a = b.noise(b.vmath("MULTIPLY", b.coord(), (1., 3., 1.)), 2., 4.)
    bump = b.node("ShaderNodeBump", Strength=.7, Distance=.055)
    b.put(bump.inputs["Height"], a)
    b.put(bsdf.inputs["Normal"], bump.outputs[0])
    water = piece(sc, None, "Sea", (0., 0., 0.), (200., 200., .0001), sea, 0)
    water[surroundings.TAG] = "sea"
    sky = bpy.data.worlds.new("Sky")
    sc.world = sky
    sky.use_nodes = True
    sky.node_tree.nodes["Background"].inputs[0].default_value = (.56, .71, .91, 1.)
    sun = link(sc, "Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, .15
    sun.rotation_euler = Vector((.45, .68, -1)).to_track_quat("-Z", "Y").to_euler()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--after-only", action="store_true")
    args = parser.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4 if args.quick else 24
    if args.bench and not args.quick:
        sc.cycles.samples = 16
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = 640 if args.quick or args.bench else 1280
    sc.render.resolution_y = sc.render.resolution_x * 3 // 4
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 91
    root = frame(sc)
    stage(sc)
    sc.frame_set(1)
    condition.set_choice(sc, root, "NEARLY")

    def shoot(name, f=31, detail=False):
        sc.frame_set(f)
        t = Vector((0., 3.2, .16) if f == 16 else (-.56, -.38, 1.18) if detail else (0., 0., 1.35))
        camera(sc, t + Vector((.55, -2.45, .44) if detail else (2.65, -5.9, 2.45)), t, 80 if detail else 74)
        sc.render.filepath = os.path.abspath(os.path.join(args.folder, name + ".jpg"))
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        elapsed = time.perf_counter() - start
        print(name, round(elapsed, 3), flush=True)
        return elapsed

    def add(kind, preset):
        areas.add(sc, root, kind)
        rows, i = areas.read(root)
        WA.preset(rows[i], preset)
        areas.save(sc, root, rows, i)

    if args.bench:
        condition.set_choice(sc, root, "SLIGHT")
        shoot("warm")
        times = [[], []]
        for n in (0, 1, 1, 0, 0, 1, 1, 0):
            if n and not areas.active(root):
                add("LEVEL", "UNDER")
                add("BOX", "CABLE")
                add("BALL", "WALK")
            if not n:
                while areas.active(root):
                    areas.remove(sc, root)
            times[n].append(shoot("three" if n else "none"))
        print("seconds", times, "change %", 100*(np.median(times[1])/np.median(times[0])-1))
    else:
        if not args.after_only:
            shoot("before", 1)
            shoot("lowered", 16)
        add("SEA", "UNDER")
        add("SEA", "SPLASH")
        shoot("after")
        shoot("detail", detail=True)
    fresing_render.unregister()


if __name__ == "__main__":
    main()
