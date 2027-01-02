"""One independent Real place measurement. From root: python tasks/1050/a/run.py airport 1 defaults OUT"""
import json
import os
import resource
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(os.environ.get("PLACE_ROOT", ".")).resolve()
sys.path[:0] = [str(root), str(root / "tools")]
import fresing_render
import make_test_places as sample
from fresing_render.blender import make_place, maker_terrain
from fresing_render.core import mapdata, place_store, place_far, place_details, terrain

# Eye position in plan, aim, drone offset and height, aim above local ground.
VIEWS = {
    "town": ((-44, -3), (0, 7), (-78, -54, 46), 4),
    "suburb": ((-46, -3), (28, 10), (27, -65, 40), 2),
    "rail": ((-116, -18), (30, 12), (-130, -95, 73), 2),
    "mountain": ((-60, -6), (81, 6), (-165, -187, 120), 2),
    "wood": ((-41, -16), (4, 9), (57, -96, 42), 3),
    "bridge": ((-154, -2), (-72, 0), (-146, -241, 97), 5),
    "airport": ((-64, -48), (16, 5), (-135, -186, 93), 2),
    "polder": ((49, 273), (43, 330), (-89, -125, 53), 1),
    "village": ((1, 3), (30, 60), (-69, -91, 52), 3),
    "industrial": ((-170, 5), (-70, 0), (111, -140, 70), 4),
    "port": ((205, -71), (328, 23), (161, -238, 92), 2),
    "coast": ((-221, 0), (-134, 1), (-145, -245, 100), 2),
}


def fixture(name, side):
    m = sample._new(1050)
    if name == "airport":
        m.area(m.box(0, 144, 1100, 376), aeroway="aerodrome")
        for y, width, use in [(195, 45, "runway"), (99, 23, "taxiway"), (24, 95, "apron")]:
            m.area(m.box(0, y, 1080, width), aeroway=use, surface="asphalt")
        m.way([(-520, -42), (520, -42)], barrier="fence")
        m.street([(-540, -50), (100, -50), (540, -50)], "secondary")
        m.street([(100, -50), (100, -530)], "service")
        for x in range(-400, 490, 85):
            m.put(m.box(x, -100, 54, 60), building="hangar", height=13)
    elif name in ("town", "suburb"):
        town = name == "town"
        m.area(m.box(0, 0, 422, 260), landuse="retail" if town else "residential")
        for y in (0, 70, -70):
            m.street([(-530, y), (0, y), (530, y)], "residential", sidewalk="both")
        m.street([(0, -530), (0, -70), (0, 0), (0, 70), (0, 530)], "tertiary")
        for y in (0, 70, -70):
            for side_sign in (-1, 1):
                for i in range(-5, 6):
                    if i == 0:
                        continue
                    x = i*(12 if town else 21)
                    if town and abs(i) < 3 and y == 0 and side_sign == 1:
                        continue
                    m.put(m.box(x, y+side_sign*(12 if town else 17), 11 if town else 10, 11),
                          building="retail" if town and i%3 else "house", building__levels=3 if town else 2)
        if town:
            m.area(m.box(17, 15, 21, 17), highway="pedestrian", surface="paving_stones", area="yes")
            m.put(m.box(20, 38, 19, 22), building="church", height=19, religion="christian")
        else:
            m.way([(22, 7), (22, 0)], highway="service", service="driveway")
            m.way([(4, 9), (17, 9)], barrier="hedge")
            m.way([(29, 11), (29, 32)], barrier="fence")
    elif name == "rail":
        for y in range(0, 44, 6):
            m.way([(-430, 0), (-190, y), (0, y), (210, y), (440, 0)], railway="rail", service="yard")
        m.area(m.box(0, 24, 900, 76), landuse="railway")
        m.street([(-510, -24), (0, -24), (510, -24)], "service")
        m.street([(0, -24)]+[(0, y) for y in range(0, 44, 6)]+[(0, 170)], "unclassified")
        for i in range(5):
            m.put(m.box(i*100-200, 92, 63, 43), building="warehouse", height=11)
    elif name == "bridge":
        m.street([(-520, 0), (-125, 0)], "secondary")
        m.street([(-125, 0), (125, 0)], "secondary", bridge="yes", layer=1, bridge__structure="truss")
        m.street([(125, 0), (520, 0)], "secondary")
        m.way([(0, -540), (0, 0), (0, 540)], waterway="river", width=154)
        for i in (-1, 1):
            m.area(m.box(180*i, 110*i, 95, 170), natural="wood")
    elif name == "wood":
        m.area([(-220, 0), (-40, 4), (34, -3), (121, 21), (210, 6), (185, 210), (-210, 199)],
               natural="wood", leaf_type="broadleaved")
        m.area(m.box(0, -102, 422, 158), landuse="farmland", crop="wheat")
        m.street([(-510, -17), (0, -17), (510, -17)], "unclassified")
        m.way([(0, -17), (0, 10), (20, 77), (80, 119), (50, 233)], highway="path", surface="gravel")
    elif name == "mountain":
        m.street([(-520, -48), (-190, -20), (-60, -6), (81, 6), (158, 15), (172, 24),
                  (177, 36), (170, 47), (150, 51), (-161, 83), (-510, 111)], "tertiary", barrier="guard_rail")
        m.way([(-260, 231), (20, 252), (320, 259)], natural="ridge")
        m.area(m.box(0, -103, 312, 68), natural="wood")
        m.put(m.box(28, -11, 12, 9), building="house")
    else:
        m = sample.build("farmland" if name == "polder" else name)
    lat, lon = (52.1, 5.3) if name in ("village", "suburb", "town") else (sample.LAT, sample.LON)
    sq = place_store.Square.of(lat, lon, side)
    grid = terrain.Terrain.new(side, side, sq.step)
    x, y = grid.grid(grid.whole())
    z = sample.ground(name, x, y)
    if name == "mountain":
        z = 800 + .54*y + 11*np.sin(x/190)*np.cos(y/80)
    if name == "bridge":
        z = 10 + 7*np.clip((abs(x)-78)/45, 0, 1) + .001*y
    return place_store.Kept(sq, mapdata.read(json.dumps(m.data(lat, lon)).encode()), z, surface=False)


def camera(s):
    s.world = bpy.data.worlds.new("Sky")
    s.world.use_nodes = True
    s.world.node_tree.nodes.get("Background").inputs[0].default_value = (.58, .76, 1, 1)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.8
    sun.rotation_euler = (.74, -.5, .18)
    cam = s.camera = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    for ob in (sun, cam):
        s.collection.objects.link(ob)
    cam.data.lens = 32
    cam.data.clip_end = 33000
    s.render.engine = "CYCLES"
    s.cycles.samples = 3
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 640, 360, 100
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 89
    return cam


def run(name, km, mode, out):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run separately in a fresh bpy process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    s = bpy.context.scene
    mk = s.fresing.maker
    if mode == "all":
        for key in place_details.PARTS:
            setattr(mk, "place_detail_" + key, True)
        mk.place_street, mk.place_land = "MANY", True
    side = int(km) * 1000
    k = fixture(name, side)
    stem = out / f"{name}-{km}-{mode}"
    far = (place_far.Invented(float(np.median(k.heights))), False)
    start = time.perf_counter()
    job = make_place.start(s, k.make, k.square, far=far)
    job._thread.join()
    while job.running:
        make_place.step(job)
    if job.state != "done":
        raise RuntimeError(job.error)
    row = dict(name=name, side=side, mode=mode, make=time.perf_counter()-start,
               mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, times=make_place.TIMES,
               counts=job.result["counts"], objects=len(s.objects))
    print("MAKE", row, flush=True)
    t = maker_terrain.current(s)
    cam = camera(s)
    (x, y), (a, b), (u, v, h), aim = VIEWS[name]
    z = float(t.height(float(a), float(b)))
    views = {"drone": ((a+u, b+v, z+h), (a, b, z+aim)),
             "eye": ((x, y, float(t.height(float(x), float(y)))+1.65), (a, b, z+aim)),
             "far": ((-440, -680, 635), (0, 0, 0))}
    for frame, dx in [(1, 0), (101, 30)]:
        cam.location = Vector(views["drone"][0]) + Vector((dx, 0, 0))
        cam.keyframe_insert(data_path="location", frame=frame)
    s.frame_set(1)
    start = time.perf_counter()
    frames = int(os.environ.get("PLACE_FRAMES", 12))
    row["frames"] = frames
    for i in range(2, frames + 2):
        s.frame_set(i)
    row["fps"] = frames/(time.perf_counter()-start)
    cam.animation_data_clear()
    for label, (eye, target) in views.items():
        cam.location = eye
        cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        if label == "drone":
            blend = stem.with_suffix(".blend")
            bpy.ops.wm.save_as_mainfile(filepath=str(blend), copy=True)
            row["bytes"] = blend.stat().st_size
        s.render.filepath = f"{stem}-{label}.jpg"
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        row[label] = time.perf_counter()-start
        print(label, row[label], flush=True)
    stem.with_suffix(".json").write_text(json.dumps(row, indent=2))
    from audit import inspect
    inspect(job.ready, stem)
    fresing_render.unregister()


if __name__ == "__main__":
    run(*sys.argv[1:4], Path(sys.argv[4]).resolve())
