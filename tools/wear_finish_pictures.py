"""1037i2. Generic metre-scale parts with no UVs, made like imported CAD parts.

~/venv/bin/python tools/wear_finish_pictures.py FOLDER [--quick] [--only frame,panel] [--bench]
Dimensions and service histories illustrative. See tasks/1037/i2/REF.md.
"""

import argparse
import math
import statistics
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from wear_area_pictures import camera, fresing_render, link, materials, piece, build, areas, WA
from fresing_render.core import lifting_shapes as S, gear_hardware as HW

# Part, settings a user can set under More, target on the face, close target, view direction.
CASES = {
    "frame": ("chips .92 oxide .67 drips .91 blisters .65 pits .46 sun .34",
              (-.105, -.05, .02), (-.172, -.056, .04), (.42, -1, .32)),
    "rod": ("oil .85 rub .94 scores .81 chips .71 sun .36",
            (.03, -.047, 0), (.027, -.055, .025), (.37, -1, .33)),
    "track": ("earth .92 rub .84 scores .6 oxide .53 oil .36",
              (.01, -.04, 0), (.044, -.05, .055), (.36, -1, .56)),
    "wheel": ("oxide .83 pits .44 oil .82 rub .97 scores .77",
              (0, -.024, 0), (.095, -.025, .082), (.35, -1, .45)),
    "hook": ("chips .95 scores .77 rub .92 oil .36 oxide .63 pits .35",
             (0, -.03, .17), (.002, -.027, .077), (.55, -1, .23)),
    "pipe": ("oxide .93 pits .92 drips .89 blisters .71 chips .82",
             (0, -.05, 0), (.06, -.06, .105), (.68, -1, .44)),
    "bucket": ("earth .97 scores 1 rub .79 chips 1 oxide .66 pits .42",
               (0, -.05, -.018), (.106, -.12, -.103), (.45, -1, .45)),
    "panel": ("sun .97 chips .7 blisters .94 drips 1 oxide .78 pits .37",
              (0, -.012, 0), (.07, -.012, .04), (.33, -1, .17)),
    "tide": ("saltline 1 slime .94 oxide .8 chips .52 pits .68",
             (-.05, -.05, 0), (-.178, -.055, -.015), (.24, -1, .22)),
}


SINGLE = {
    "frame": ("chips",), "bucket": ("scores",), "wheel": ("rub",), "hook": ("oxide",),
    "pipe": ("pits",), "panel": ("blisters", "drips", "sun"), "tide": ("saltline", "slime"),
    "track": ("earth",), "rod": ("oil",),
}


def model(sc, kind):
    root = link(sc, kind, None)
    root[build.PROP_ROOT], root[build.PROP_KIND] = True, "assembly"

    def mat(key, colour=""):
        return materials.ensure_material(key + colour, key, colour)

    blue, yellow, red = [mat("paint_satin", "RAL " + ral) for ral in ("5015", "1007", "3002")]
    steel, inox, rubber, alu = map(mat, ("steel_raw", "stainless_brushed", "rubber_black", "aluminium_machined"))

    def put(name, shape, look=steel, at=(0, 0, 0), bevel=0.):
        me = bpy.data.meshes.new(name)
        me.from_pydata(shape.verts.tolist(), [], shape.tris.tolist())
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(33.))
        ob = link(sc, name, me)
        ob.parent, ob.location = root, at
        ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", name
        me.materials.append(look)
        if "corner" in shape.attrs:
            me.normals_split_custom_set(shape.attrs["corner"].tolist())
        if bevel:
            edge = ob.modifiers.new("Edge", "BEVEL")
            edge.width, edge.segments, edge.harden_normals = bevel, 3, True
            ob.modifiers.new("Flat faces", "WEIGHTED_NORMAL")
        return ob

    def box(name, at, size, look, radius=.002):
        return piece(sc, root, name, at, size, look, radius)

    def pin(at, radius=.012, look=steel):
        put("Washer", S.cyl((0, -.003, 0), (0, 0, 0), radius*1.22, 32), look, at, .0005)
        put("Bolt", S.cyl((0, -.014, 0), (0, -.003, 0), radius, 6), look, at, .001)

    if kind in ("frame", "tide"):
        for x in (-.22, .22):
            box("Frame", (x, 0, .027), (.1, .11, .38), blue, .007)
            box("Foot", (x, 0, -.175), (.186, .19, .024), blue)
            box("Weld", (x, 0, -.163), (.109, .119, .009), blue, .004)
            for s in (-1, 1):
                put("Bolt", S.cyl((0, 0, 0), (0, 0, .015), .015, 6), steel, (x+s*.067, -.067, -.163), .001)
            for z in (-.042, .163):
                box("Weld", (x*.76, 0, z), (.012, .112, .094), blue, .004)
        for z in (-.042, .163):
            box("Cross beam", (0, 0, z), (.34, .106, .086), blue, .004)
    elif kind == "rod":
        for name, x, end, r, look in (
                ("Barrel", -.47, -.026, .073, red), ("Weld", -.061, -.055, .077, red),
                ("Head", -.055, -.01, .085, red), ("Gland", -.01, .013, .063, steel),
                ("Wiper", .013, .019, .049, rubber), ("Rod", .019, .42, .043, mat("chrome_rod"))):
            put(name, S.cyl((x, 0, 0), (end, 0, 0), r, 80), look, bevel=.0015)
        for j in range(10):
            angle = j * math.tau / 10
            put("Bolt", S.cyl((0, 0, 0), (.014, 0, 0), .008, 6), inox,
                (-.01, .074*math.cos(angle), .074*math.sin(angle)), .0007)
        put("Port", S.cyl((-.126, 0, .064), (-.126, 0, .105), .026, 32), red, bevel=.002)
        put("Union", S.cyl((-.126, 0, .105), (-.126, 0, .136), .019, 6), inox, bevel=.001)
        put("Hose", S.cyl((-.126, 0, .135), (-.126, 0, .52), .012, 24), rubber)
    elif kind == "track":
        for j in range(-4, 5):
            x = j*.113
            box("Track shoe", (x, 0, 0), (.109, .03, .32), steel)
            for dx in (-.036, 0., .036):
                box("Track pad", (x+dx, -.031, 0), (.014, .038, .32), steel, .003)
            for z in (-.068, .068):
                box("Track link", (x, .044, z), (.094, .066, .035), steel, .006)
                for dx in (-.018, .018):
                    pin((x+dx, -.015, z), .008)
                put("Track pin", S.cyl((x+.056, .05, z-.026), (x+.056, .05, z+.026), .025, 32), steel, bevel=.002)
    elif kind == "wheel":
        outline = []
        for j in range(27):
            for f, r in ((0., .144), (.13, .144), (.22, .149), (.27, .16), (.38, .167),
                         (.62, .167), (.73, .16), (.78, .149), (.87, .144)):
                t = (j+f)*math.tau/27
                outline.append((r*math.cos(t), r*math.sin(t)))
        put("Gear wheel", HW.plate(outline, .054, .115, .0013))
        put("Wheel web", S.plate_ring((0, 0, 0), .049, .115, .024, n=96))
        put("Wheel boss", S.plate_ring((0, 0, 0), .027, .049, .087, n=80), bevel=.002)
        put("Axle", S.cyl((0, -.05, 0), (0, .3, 0), .027, 64), inox, bevel=.001)
        for j in range(6):
            t = j*math.tau/6
            pin((.084*math.cos(t), -.012, .084*math.sin(t)), .012)
    elif kind == "hook":
        shape = S.crane_hook_block(4, lv=HW.NEAR)
        ob = put("Hook block", shape, yellow)
        ob.data.materials.append(steel)
        ob.data.polygons.foreach_set("material_index", (shape.look != 0).astype(np.int32))
        for y in (-.011, .011):
            for x in (-.046, .046):
                put("Wire rope", S.cyl((x, y, .282), (x, y, .65), .0055, 24), mat("wire_rope"))
    elif kind == "pipe":
        for s in (-1, 1):
            put("Pipe", S.cyl((0, s*.036, 0), (0, s*.58, 0), .087, 96), red, bevel=.001)
            put("Flange", S.cyl((0, s*.003, 0), (0, s*.036, 0), .148, 96), steel, bevel=.002)
            put("Weld", S.cyl((0, s*.036, 0), (0, s*.044, 0), .094, 96), red, bevel=.003)
        put("Seal", S.cyl((0, -.003, 0), (0, .003, 0), .138, 96), rubber)
        for j in range(12):
            t = (.5+j)*math.tau/12
            at = (.121*math.cos(t), -.036, .121*math.sin(t))
            pin(at, .015)
            put("Stud", S.cyl((0, -.023, 0), (0, .09, 0), .008, 36), steel, at, .0007)
            put("Nut", S.cyl((0, .072, 0), (0, .087, 0), .015, 6), steel, at, .001)
    elif kind == "bucket":
        cheek = [(-.139, -.119), (.009, -.119), (.067, -.098), (.113, -.051),
                 (.13, .024), (.122, .138), (.031, .138), (-.047, .013)]
        for x in (-.16, .16):
            put("Bucket cheek", HW.plate(cheek, .018, edge=.002).moved(S.rot((0, 0, 1), math.pi/2)), yellow, (x, 0, 0))
            put("Lug", S.plate_ring((0, 0, 0), .019, .044, .026, n=48).moved(S.rot((0, 0, 1), math.pi/2)),
                yellow, (x*.64, .094, .153))
        for a, end in zip(cheek[:5], cheek[1:6]):
            dy, dz = np.subtract(end, a)
            o = box("Bucket", (0, (a[0]+end[0])/2, (a[1]+end[1])/2), (.304, math.hypot(dy, dz)+.004, .014), yellow)
            o.rotation_euler.x = math.atan2(dz, dy)
        box("Lip", (0, -.126, -.112), (.34, .047, .019), steel)
        for x in np.linspace(-.14, .14, 5):
            box("Bucket tooth", (x, -.156, -.113), (.036, .103, .027), steel, .006).rotation_euler.x = .055
            put("Bolt", S.cyl((x, -.13, -.099), (x, -.13, -.09), .009, 6), steel, bevel=.001)
    else:
        box("Panel", (0, 0, 0), (.65, .018, .53), blue)
        box("Seam", (0, -.013, .106), (.65, .008, .053), blue)
        for j in range(-3, 4):
            x = j*.073
            put("Rivet", S.cyl((0, -.008, 0), (0, 0, 0), .012, 48), blue, (x, -.017, .102), .0038)
        box("Trim", (-.197, -.019, 0), (.032, .018, .53), alu)
        for z in (-.14, 0., .14):
            pin((-.197, -.028, z), .009, inox)
    # Store the rounded samples as plain meshes as in CAD import. A live bevel
    # discards the original mesh properties read by the brushed-metal tangent.
    deps = bpy.context.evaluated_depsgraph_get()
    for part in root.children:
        if part.modifiers:
            mesh = bpy.data.meshes.new_from_object(part.evaluated_get(deps))
            part.modifiers.clear()
            part.data = mesh
        materials.ensure_axes(part.data)
    bpy.context.view_layer.update()
    return root


def setup(sc, px, samples):
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.max_bounces = samples, 3
    sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = True, False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = px, px*3//4, 100
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 91
    sc.world = bpy.data.worlds.new("Overcast")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.39, .46, .54, 1)
    for pos, power, size, colour in [((-.8, -.62, 1.15), 49, .76, (1., .88, .75)),
                                    ((.85, .45, .71), 32, .55, (.85, .94, 1.)),
                                    ((.35, -1.2, .17), 18, .45, (.9, .92, 1.))]:
        lamp = link(sc, "Sky", bpy.data.lights.new("Softbox", "AREA"))
        lamp.location = pos
        lamp.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        lamp.data.energy, lamp.data.size, lamp.data.color = power, size, colour
    deck = materials.ensure_material("Floor", "paint_matte", "RAL 7012")
    for j in range(-4, 9):
        piece(sc, None, "Deck", (0, j*.52, -.54), (12., .518, .08), deck)
    piece(sc, None, "Wall", (0, 2., .48), (12., .1, 2.), deck)


def apply(sc, root, kind, settings):
    a = WA.area("LEVEL" if kind == "tide" else "PARTS")
    a.update(centre=[0., 0., .012], soft=.026, ragged=.012)
    if kind != "tide":
        parts = list(root.children)
        areas._mark(parts, a["id"], dict.fromkeys(parts, True))
    WA.set_age(a, 0.)
    pairs = settings.split()
    for k, amount in zip(pairs[::2], pairs[1::2]):
        WA.set_finish(a, k, float(amount))
    areas.save(sc, root, [a], 0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--only", default=",".join(CASES))
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--single", action="store_true")
    parser.add_argument("--px", type=int)
    parser.add_argument("--samples", type=int)
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    for kind in args.only.split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        setup(sc, args.px or (384 if args.quick else 800), args.samples or (3 if args.quick else 8))
        root = model(sc, kind)
        settings, target, close, direction = CASES[kind]

        def shot(name, at, distance):
            t = Vector(at)
            cam = camera(sc, t + Vector(direction).normalized()*distance, t, 46 if kind == "hook" else 61)
            assert abs((cam.location-t).length - distance) < 1e-5
            sc.render.filepath = str((args.folder / (name + ".jpg")).resolve())
            start = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            seconds = time.perf_counter() - start
            print(name, round(seconds, 3), flush=True)
            return seconds

        if args.single:
            for channel in SINGLE[kind]:
                if areas.active(root):
                    areas.remove(sc, root)
                apply(sc, root, kind, channel + " 1")
                shot(channel, target, 1.)
                shot(channel+"-near", close, .30)
        elif args.bench:
            times = [[], []]
            shot("warm", target, 1.)
            for on in (0, 1, 1, 0, 0, 1, 1, 0):
                if on and not areas.active(root):
                    apply(sc, root, kind, settings)
                elif not on and areas.active(root):
                    areas.remove(sc, root)
                times[on].append(shot(kind + ("-on" if on else "-off"), target, 1.))
            print(kind, times, statistics.median(times[1])/statistics.median(times[0]), flush=True)
        else:
            apply(sc, root, kind, settings)
            shot(kind, target, 1.)
            shot(kind+"-near", close, .30)
    fresing_render.unregister()


if __name__ == "__main__":
    main()
