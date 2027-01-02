"""From the repository root with Blender 5.2.3 Python: pictures.py OUT field [first last]."""
from pathlib import Path
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd()))
import fresing_render
from fresing_render.blender import green_wind, maker_world_parts
from fresing_render.core import green_plan, weather
from tools import building_picture as photo


def plant(rows, rng, pid, x, y, h, role="herbs", level="normal"):
    p = dict(plant=pid, role=role, place=[x, y, 0.], size=[.05, .05, h], month=6,
             turn=rng.uniform(0, 6.28), variant=len(rows) % 3)
    rows.append(green_plan._appearance(p, level))


def patch(rows, rng, species, count, height, rect, role="herbs"):
    x0, x1, y0, y1 = rect
    for _ in range(count):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        plant(rows, rng, str(rng.choice(species.split())), x, y, rng.uniform(*height), role)


def view(sc, name):
    rng = np.random.default_rng(128)
    rows = []
    speed = 10
    if name == "field":
        patch(rows, rng, "meadow", 450, (.21, .36), (-4, 4, -.4, 5))
        patch(rows, rng, "hay_tuft straw_tuft hay_tuft", 245, (.45, .68), (-4, 4, -.45, 5))
        patch(rows, rng, "oxeye poppy", 22, (.55, .74), (-3, 3, -.2, 4))
        photo.camera(sc, (1.3, -2.35, 1.92), (0, 1.2, .36), 42)
    elif name == "wood":
        for i in range(25):
            plant(rows, rng, ("beech", "norway_spruce", "silver_birch")[i % 3],
                  rng.uniform(-12, 12), rng.uniform(15, 26), rng.uniform(5, 9), "trees", "far")
        for i, pid in enumerate(("norway_spruce", "silver_birch", "beech")):
            plant(rows, rng, pid, i*3.1-3, .3*i, (6.2, 7.6, 6.4)[i], "trees")
        patch(rows, rng, "hay_tuft", 95, (.4, .92), (-7, 7, -3, .8))
        photo.camera(sc, (1.3, -7, 1.65), (0, 0, 3.95), 21)
    elif name == "drone":
        for i in range(100):
            plant(rows, rng, str(rng.choice(["silver_birch", "beech", "norway_spruce", "old_oak"])),
                  (i%10-4.5)*5+rng.uniform(-1.5, 1.5), (i//10-4.5)*5+rng.uniform(-1.5, 1.5),
                  rng.uniform(7, 14), "trees", "far")
        speed = 19
        for f, x in [(1, -8), (240, 8)]:
            photo.camera(sc, (x, -37, 68), (x*.35, -5, 5), 25)
            for path in ("location", "rotation_euler"):
                sc.camera.keyframe_insert(data_path=path, frame=f)
    elif name == "reed":
        patch(rows, rng, "reed", 188, (1.05, 1.64), (-3., 3., -1.6, 2.4))
        photo.camera(sc, (3.7, -6.2, 4.8), (0, 0, 1.57), 35)
        speed = 5
        cargo = photo.plain("Cargo", (.93, .41, .06))
        cable = photo.plain("Cable", (.14, .14, .14))

        def box(x, y, z, size, material):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
            o = bpy.context.object
            o.dimensions = size
            o.data.materials.append(material)
            return o

        load = box(0, 0, 0, (1.86, 1.44, .85), cargo)
        load["fr_kind"] = "part"
        for x in (-.41, .41):
            for y in (-.39, .39):
                rope = box(x, y, 4, (.014, .018, 7.1), cable)
                rope.parent = load
            band = box(x, 0, 0, (.06, 1.02, 1.03), cable)
            band.parent = load
        for f, z in ((1, 3.35), (114, .425), (157, .425), (240, 2.2)):
            load.location.z = z
            load.keyframe_insert(data_path="location", frame=f)
    elif name == "digger":
        from fresing_render.blender import soil_example, joints
        from mathutils import Vector
        sc.fresing.out_folder = str(Path(sys.argv[0]).resolve().parent)
        assert bpy.ops.fresing.import_step(filepath=str(Path("tests/data/test_soil.step").resolve()),
                                           quality="draft") == {"FINISHED"}
        bpy.context.view_layer.update()
        for o in soil_example.named(sc, "TRENCHER.ASM").children_recursive:
            o.hide_render = True
        digger = soil_example.named(sc, "EXCAVATOR.ASM")
        joints.create(sc, "SLIDE", [digger], digger.matrix_world.translation, Vector((1, 0, 0)), name="Drive")
        a = sc.fresing.animations.add()
        a.name, a.tail, a.fps = "Along the hedge", 0., "24"
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", "Drive", 0., 10.
        b.easing, b.use_from, b.to_dist = "LINEAR", True, 6.
        patch(rows, rng, "hay_tuft meadow hay_tuft", 418, (.45, .8), (-2.2, 10., 4.6, 7.6))
        for i in range(13):
            plant(rows, rng, "box_hedge", -1.5+i*.86, 7.71, rng.uniform(1.33, 1.6), "shrubs")
        photo.camera(sc, (-2.2, -1.6, 9.4), (3.5, 6.5, .82), 35)
        speed = 4
    list(maker_world_parts._plants(sc.collection, rows))
    photo.slab("Soil", -90, 90, -90, 90, -.005, photo.plain("Soil", (.32, .36, .12), .96, .67, 9.))
    photo.sky(sc, "day")
    sc.view_settings.exposure = 1.1
    ob = sc.objects["FR place Seasonal plants"]
    sc.fresing.maker.plant_wind = 1.
    green_wind.bind(sc, ob)
    for k, v in (("wind", speed), ("wind_x", 1), ("wind_y", 0)):
        sc[weather.prop(k)] = float(v)
    if name == "wood":
        for f, speed in ((1, 2.), (65, 2.), (92, 10.), (144, 10.), (176, 25.), (240, 25.)):
            sc[weather.prop("wind")] = speed
            sc.keyframe_insert(data_path=f'["{weather.prop("wind")}"]', frame=f)
    if name == "digger":
        from fresing_render.blender import animation
        animation.bake(sc, a)
    elif name == "reed":
        from fresing_render.blender import plant_touch
        plant_touch.bake(sc, 240)
    sc.update_tag()
    return ob


def run(folder, name, first=1, last=1):
    out = Path(folder)/name
    out.mkdir(exist_ok=True, parents=True)
    sc = photo.scene(640, 360, 5)
    sc.render.fps = 24
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    view(sc, name)
    for f in range(first, last+1):
        start = time.perf_counter()
        sc.frame_set(f)
        sc.render.filepath = str(out/f"{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        print(name, f, round(time.perf_counter()-start, 3), flush=True)


if __name__ == "__main__":
    run(*sys.argv[1:3], *map(int, sys.argv[3:]))
    fresing_render.unregister()
