"""1043g. Run with the project Python, output folder and shot names. Use from either checkout."""
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.abspath("tools"))
import make_bridge_pictures as views  # noqa: E402

# Eye and aim in bridge metres relative to mid-span and road level, then lens in mm.
SHOTS = {
    "arch": ("arch_over", "morning", (-2.2, 6.45, 1.55, .4, 5.22, .50, 36)),
    "stay": ("stayed_one", "noon", (-2, 9.6, 1.22, -.6, 7, .55, 33)),
    "hanger": ("suspension_old", "noon", (-1.9, 9, 1.15, .12, 7.18, -.03, 43)),
    "tower": ("stayed_one", "grey", (-150, 5.55, 1.65, -155, 7.8, 1.2, 35)),
    "rail": ("arch_over", "grey", (-5, 7.55, 1.55, 0, 8.2, .92, 40)),
    "joint": ("suspension_old", "morning", (-300, 3.28, 1.62, -297.6, 2.4, 0, 33)),
    "below": ("box", "noon", (-24, 14.7, -1.7, -28, 12.35, -.96, 29)),
    "cradle": ("stayed_one", "morning", (44, 9.9, -2.3, 40.55, 7.24, -1.9, 29)),
    "hinge": ("bascule", "noon", (-11, 10.65, .35, -13.6, 7.8, -.72, 39)),
    "plates": ("arch_over", "noon", (-1.28, 7.45, .76, .07, 5.64, .03, 43)),
    "weight": ("lift", "grey", (-21.3, 6.42, 19.55, -22.7, 5.45, 19.55, 33)),
    "drawpin": ("draw", "morning", (-.24, 8.67, 7.65, -1.42, 7.0, 7.0, 46)),
    "race": ("swing", "grey", (-18.0, 7.37, -2.27, -19.28, 5.44, -2.28, 38)),
    "flange": ("stayed_one", "morning", (-4.2, 9.10, 1.35, -2.8, 7.1, 1.93, 34)),
    "lift": ("lift", "noon", "bank@74"),
    "draw": ("draw", "morning", "deck@60"),
    "bascule": ("bascule", "grey", "thirty@70"),
    "swing": ("swing", "noon", "above@83"),
}


def picture(out, key, case, weather, view, age=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        views.fresing_render.register()
    from fresing_render.blender import bridge_pieces, world
    sc = bpy.context.scene
    p = views.BC.plan(case)
    if age is not None:
        p.edits["age"] = age
    root = bridge_pieces.make(sc, p)
    f = views.stage(p)
    s = sc.fresing
    s.background = "SKY"
    s.sky_weather = "OVERCAST" if weather == "grey" else "SUN"
    s.sun_elevation = 18 if weather == "morning" else 58
    s.light_rotation = 300 if weather == "morning" else 220
    world.apply(sc, s)
    if isinstance(view, tuple):
        dy = float(p.road(p.mid + view[0]) - p.road(p.mid))
        view = (*view[:2], view[2] + dy, *view[3:5], view[5] + dy, view[6])
        view = "near:" + ",".join(map(str, view))
    view, _, opening = view.partition("@")
    if opening:
        bridge_pieces.set_open(sc, root, float(opening))
    eye, aim, lens = views.eye(p, view, f)
    cam = sc.camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    sc.collection.objects.link(cam)
    cam.location, cam.data.lens, cam.data.clip_start, cam.data.clip_end = eye, lens, .035, 30000
    cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = int(os.getenv("SAMPLES", "8"))
    sc.cycles.use_denoising = True
    width = int(os.getenv("WIDTH", "960"))
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, width * 9 // 16, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 91
    r.filepath = str(out / (key + ".jpg"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    for name in sys.argv[2:] or SHOTS:
        picture(folder, name, *SHOTS[name])
