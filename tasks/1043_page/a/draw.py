"""From root, venv python tasks/1043_page/a/draw.py OUT WIDTH SAMPLES VIEW...
Same invented valley, cameras, off-channel trees and surrounding slope as 1035h.
"""
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tasks/1035_page/h")]
import draw as old
import fresing_render
from fresing_render.blender import maker_falls as player, maker_water, river_look, world
from fresing_render.core import river_shape, water, water_kinds as kinds

old.SITES.update(dynjandi=(100, 54, "steps"), ulaan=(24, 12, "fork"),
                 detti=(44, 100, "curtain"), brandy=(70, 13, "veil"),
                 upper=(15, 60, "block"), shaki=(18, 19, "fan"),
                 fan=(12, 12, "fan"), plunge=(12, 10, "plunge"), slide=(7, 7, "slide"),
                 fork=(13, 11, "fork"), strands=(15, 14, "strands"), block=(8, 12, "block"))


def site(view, wind):
    if view in old.SITES:
        h, w, style = old.SITES[view]
        r = river_shape.build("head", [(-60, 0), (0, 0), (.1, 0), (120, 0)], [h+.4, h, 0, -.45],
                              tags={"width": w}, features=[dict(id="f", xy=(0, 0),
                              tags={"waterway": "waterfall", "height": h, "waterfall": style})],
                              detail="near", reach={"DIS_AV_CMS": w*1.35}, wind=wind, seed=7)
        dist = max(17, 1.63*h, 1.04*w)
        cameras = {
            "dynjandi": ((195, -26, 34), (45, 0, 42), 25),
            "ulaan": ((41, -6, 9), (2, 0, 11), 33),
            "detti": ((49, -42, 48), (2, -16, 29), 28),
            "brandy": ((119, -11, 42), (4, 0, 34), 33),
            "upper": ((32, -31, 18), (1, -6, 8), 29),
            "shaki": ((29, -7, 2.8), (2, 0, 8), 29),
        }
        kind = "PEAT" if view == "upper" else "SPRING"
        return r, cameras.get(view, ((dist, -.2*w, 1.65), (2, 0, h*.39), 28)), kind
    if view == "peat":
        x = np.arange(-55., 56.)
        r = river_shape.build("burn", np.column_stack([x, 1.65*np.sin(x/6)]), -.002*x, widths=3.5,
                              tags={"water_colour": "PEAT"}, reach={"DIS_AV_CMS": 1.45}, seed=8, detail="near")
        return r, ((11, .38, 1.58), (4, 1.5, .15), 31), "PEAT"
    r, camera = old.site(view)
    return r, camera, "SPRING" if view == "brook" else "RIVER"


def scene(name, width, samples):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    view = name.split("-")[0]
    s = sc.fresing
    s.background, s.lighting = "SKY", "SKY"
    s.floor = "NONE"
    s.env_look = "PLAIN"  # the river bed supplies its own ground
    s.light_rotation = 78.
    s.sky_weather = "OVERCAST" if "grey" in name else "SUN"
    s.sun_elevation = 17. if "morning" in name else 59.
    world.apply(sc, s)
    sc.render.engine = "CYCLES"
    sc.render.fps = 25
    sc.render.resolution_x, sc.render.resolution_y = width, round(width*.625)
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 36
    sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 89
    r, (eye, target, lens), kind = site(view, (1., -6. if "reverse" in name else 6.))
    if "lip" in name:
        h, w, style = old.SITES[view]
        eye, target, lens = (4., -.44*w, h+2.6), (0., -.44*w+5, h-.65), 33
    if "bank" in name:
        eye, target, lens = (12., -.55, 1.7), (8., .17, -.12), 34
    if "edge" in name:
        eye, target, lens = ((17., 3., 1.65), (2., 4.2, .22), 34) if view in old.SITES else (
            ((20., -16., 1.65), (-12., -14., .12), 29) if view == "gravel" else
            ((19., 3., 1.65), (-4., -13., .06), 29))
    if "behind" in name:
        eye, target, lens = (1.25, 2., 1.65), (6., -1., 1.9), 24
    if "down" in name:
        eye, target, lens = (10., 2.8, 1.55), (8., 2.4, -.35), 31
    bpy.ops.object.camera_add(location=eye)
    sc.camera = bpy.context.object
    sc.camera.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera.data.lens = lens
    sc.camera.data.clip_end = 2000.
    land = old.material("grass", (.009, .014, .004), (.17, .24, .056), .42, .14)
    old.banks(r, "brook" if view == "peat" else view, river_look.material("strata"), land)
    river_look.bed(player._object(sc.collection, "a", "bed"), r)

    def put(key, mesh):
        ob = bpy.data.objects.new(key, mesh)
        sc.collection.objects.link(ob)
        return ob

    river_look.pieces(r, put)
    pick = kinds.pick(kind)
    body = water.Body(r.id, "river", (), np.ones((1, 1), bool), np.zeros((1, 1)))
    stamp = water.River(width=float(r.widths[0]), look=pick.text())
    wet = maker_water._material(sc, body, *maker_water._rows(body, stamp, sc, 1.), wear=(pick, None))
    ob = old.show("water", r.meshes["water"], wet)
    effects = []
    for batch in r.points.values():
        for label, buf in batch.items():
            part = "mist" if label == "mist" else "drops"
            points = old.show(part, buf, None)
            player._look(points, part, None)
            effects.append(points)
    sc.frame_set(37)
    return sc, ob, wet, effects


def render(name, dest, width, samples):
    sc, ob, wet, effects = scene(name, width, samples)
    moving = effects or name.startswith("brook")
    if moving:
        mat = player.look.water(wet, "1043a", "moving", mapped=True)
        player._look(ob, "water", None)
        river_look.rings(ob)
    for active in ([False, True]*2 if "bench" in name else [True]):
        if moving:
            ob.data.materials[0] = mat if active else wet
            for mod in ob.modifiers:
                mod.show_render = active
        for p in effects:
            p.hide_render = not active
        sc.render.filepath = str(dest/(name+("" if active else "-plain")+".jpg"))
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("RESULT", name, active, round(time.perf_counter()-start, 3), flush=True)


if __name__ == "__main__":
    folder, size, count, *views = sys.argv[1:]
    fresing_render.register()
    for name in views:
        render(name, Path(folder).resolve(), int(size), int(count))
    fresing_render.unregister()
