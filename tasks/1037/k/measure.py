"""From the repository root, run with the project's Python. No files fetched."""
import hashlib
from pathlib import Path
import sys
import time

import bpy
from PIL import Image
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tasks/1035/z"))
import views  # noqa: E402

from fresing_render.blender import make_place, maker_terrain, place_far as far, place_seasons  # noqa: E402
from fresing_render.core import place_store, place_far  # noqa: E402


def measure():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    views.fresing_render.register()
    sc = bpy.context.scene
    sq = place_store.Square.of(views.sample.LAT, views.sample.LON, 1000)
    start = time.perf_counter()
    made = make_place.make_now(sc, lambda: views.square("cost", 1000), sq, far=(place_far.Invented(), False))
    print("Make", time.perf_counter()-start, made["counts"], made["warnings"])
    terrain = maker_terrain.current(sc)
    print("Area", terrain.rect, terrain.step, "Edge (m)", far.gap(sc))
    assert far.stands(sc) and place_seasons.SITE in maker_terrain.collection(sc)
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sky = sc.world.node_tree.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = .52
    sky.sun_rotation = 2.28
    sc.world.node_tree.links.new(sky.outputs[0], sc.world.node_tree.nodes['Background'].inputs[0])
    sc.view_settings.exposure = -4.6
    cam = sc.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    cam.location = (-590, -930, 1220)
    cam.rotation_euler = (Vector((0,0,10))-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens = 35
    cam.data.clip_end = 20000
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 3
    sc.cycles.use_denoising = False
    sc.cycles.seed = 11
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 360, 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.use_persistent_data = True
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    bpy.context.view_layer.update()
    saved = {}
    elapsed = []
    for i, month in enumerate((1,5,7,10,1,7)):
        start = time.perf_counter()
        sc.fresing.weather.real_month = str(month)
        bpy.context.view_layer.update()
        elapsed.append(time.perf_counter() - start)
        print("Month", month, elapsed[-1], tuple(sc[place_seasons.CROWN]))
        if month in (1,7):
            path = folder / f"{i}-{month}.jpg"
            sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            # Blender records wall time and memory use in the JPEG header.
            with Image.open(path) as picture:
                data = picture.convert("RGB").tobytes()
            assert sum(data) / len(data) > 25, "Image too dark to compare"
            print("Picture", month, hashlib.sha256(data).hexdigest())
            assert saved.setdefault(month, data) == data
    assert saved[1] != saved[7]
    assert max(elapsed) < 10
    assert far.gap(sc) < .0001
    views.fresing_render.unregister()


if __name__ == "__main__":
    measure()
