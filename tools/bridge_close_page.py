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
    "drain": ("box", "morning", (-22.45, 13.95, -1.03, -24, 12.27, -.52, 45)),
    "splice": ("truss", "morning", (48.52, 7.84, -1.52, 47.96, 6.25, -1.27, 38)),
    "cradle": ("stayed_one", "morning", (44, 9.9, -2.3, 40.55, 7.24, -1.9, 29)),
    "hinge": ("bascule", "noon", (-11, 10.65, .35, -13.6, 7.8, -.72, 39)),
    "plates": ("arch_over", "noon", (-1.28, 7.45, .76, .07, 5.64, .03, 43)),
    "weight": ("lift", "grey", (-20.25, 6.42, 20.25, -22.7, 5.45, 19.8, 29)),
    "drawpin": ("draw", "morning", (-.24, 8.67, 7.65, -1.42, 7.0, 7.0, 46)),
    "race": ("swing", "grey", (-18.0, 7.37, -2.27, -19.28, 5.44, -2.28, 38)),
    "flange": ("stayed_one", "morning", (-.24, 8.26, 1.87, 1.02, 6.98, 1.19, 57)),
    "lift": ("lift", "noon", "bank@74"),
    "draw": ("draw", "morning", "deck@60"),
    "bascule": ("bascule", "grey", "thirty@70"),
    "swing": ("swing", "noon", "above@83"),
}


AGE_CASES = ("box", "arch_over", "concrete_arch", "viaduct", "truss", "stayed_one",
             "suspension_old", "bascule", "lift", "swing", "draw", "causeway")


def picture(out, key, case, weather, view, ages=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        views.fresing_render.register()
    from fresing_render.blender import bridge_pieces, world
    sc = bpy.context.scene
    p = views.BC.plan(case)
    root = bridge_pieces.make(sc, p)
    if ages:
        # Keep construction, country, lens, light and paving identical. Only
        # condition changes. Face down the kerb from the edge of the road.
        y = .5 * p.deck.road
        view = (-3.0, y - 1.15, 1.6, 1.3, y + .42, .55, 30)
    f = None if ages else views.stage(p)
    s = sc.fresing
    s.background = "SKY"
    s.sky_weather = "OVERCAST" if weather == "grey" else "SUN"
    s.sun_elevation = 18 if weather == "morning" else 58
    s.light_rotation = 300 if weather == "morning" else 220
    world.apply(sc, s)
    # Expose for the mechanism in shade, keeping the application sky and sun.
    if key in {"race", "weight", "splice", "drain", "hinge", "hanger"}:
        sc.view_settings.exposure += {"race": 2.45, "weight": 1.65, "hinge": 1.1, "splice": 3.2,
                                      "hanger": .8}.get(key, 1.45)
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
    r.use_persistent_data = ages
    for age in ((0., .5, 1.) if ages else (None,)):
        suffix = ""
        if age is not None:
            suffix = f"-{int(age * 100)}"
            p.edits["age"] = age
            for ob in bridge_pieces.parts(root).values():
                bridge_pieces._dress(ob, p)
                ob.update_tag()
        r.filepath = str(out / (key + suffix + ".jpg"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    for name in sys.argv[2:] or SHOTS:
        if name == "ages":
            for case in AGE_CASES:
                picture(folder, case, case, "noon", None, ages=True)
        else:
            picture(folder, name, *SHOTS[name])
