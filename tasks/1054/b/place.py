"""Public 1 km² test with the app's car, light copies and a Full truck. Run from repo root."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "tools")]
import fresing_render
import make_test_places as sample
from fresing_render.blender import build, make_place, maker_terrain, pattern, vehicles
from fresing_render.core import mapdata, place_far, place_store, real_place, terrain


def coast():
    m = sample._new(54)
    for y in (-40, 45, 130):
        road = [(-475, y), (475, y)]
        m.street(road, "residential")
        m.houses(road, every=23, back=16)
    m.area(m.box(0, 340, 820, 240), natural="wood")
    m.area(m.box(0, -350, 1100, 400), natural="water", water="sea")
    m.area(m.box(0, -97, 940, 76), amenity="parking")
    grid = terrain.Terrain.new(1000, 1000, 1)
    x, y = grid.grid(grid.whole())
    z = 5 + np.clip((y+145)*.65, -12, 0) + np.maximum(y-160, 0)*(.52 + .15*np.cos(x/87))
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON,
                           1000, ground=z, step=1, grass=True)


def make(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    s = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=str(Path("tests/data/test_car.step").resolve()),
                                       quality="normal") == {"FINISHED"}
    root, = build.model_roots(s)
    print("parts", len(list(build.iter_parts(s))))
    make_place.make_now(s, coast, place_store.Square.of(sample.LAT, sample.LON, 1000),
                        far=(place_far.Invented(), False))
    h = float(maker_terrain.current(s).height(0, -95))
    foot, size = pattern.box(s, root)
    print("parking", h, foot, size)
    root.location += Vector((-337, -95, h)) - Vector(foot)
    bpy.context.view_layer.update()
    p = pattern.make(s, root, {"layout": "ROW", "count": 109, "dist": 6.25}, "LIGHT")
    print("copies", len(p.copies), p.copies[-1].ob.location[:])
    vehicles.FOLDER[0] = ""
    truck = vehicles.add(s, vehicles.SP.new("truck", design="truck_long_round", quality="full"),
                         (4, -111, h))
    vehicles.set_level(truck, "NEAR")
    bpy.ops.object.select_all(action="DESELECT")
    s.camera = cam = bpy.data.objects.new("Coast", bpy.data.cameras.new("Coast"))
    s.collection.objects.link(cam)
    cam.data.lens = 35
    cam.data.clip_end = 20000
    for frame, at in enumerate(((0,-700,380), (7,-123,h+4), (7,-122,h+4)), 1):
        cam.location = at
        target = (0,30,30) if frame == 1 else (1,-111,h+1.6)
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
        for prop in ("location", "rotation_euler"):
            cam.keyframe_insert(prop, frame=frame)
    s.frame_set(1)
    s.world = bpy.data.worlds.new("Sky")
    s.world.color = (.8,.85,1.)
    s.render.engine = "CYCLES"
    s.cycles.samples = 2
    s.cycles.use_denoising = False
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 480, 270, 100
    s.render.image_settings.file_format = "PNG"
    s.render.use_persistent_data = True
    s.frame_start, s.frame_end = 2, 3
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "coast.blend"))
    print("saved", len(s.objects))
    fresing_render.unregister()


if __name__ == "__main__":
    make(Path(sys.argv[1]).resolve())
