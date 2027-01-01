"""Reproduce the 1020p cameras. Run with the test venv, one place per process.

python tasks/1020/e/repeat.py /path/to/output village
Use a checkout on the revision to measure. Pass its root last to compare two from one script.
"""

import json
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else HERE.parents[2]
sys.path[:0] = [str(ROOT), str(HERE.parents[2] / "tools")]
import fresing_render

assert Path(fresing_render.__file__).resolve().is_relative_to(ROOT)
import make_test_places as maps
from fresing_render.blender import make_place, maker_terrain
from fresing_render.core import mapdata, real_place, terrain

ORDER = "village terrace centre port industrial farmland river coast junction station hills site".split()


def make(name):
    if name in maps.NAMES:
        return maps.make_place(name, maps.build(name).data())
    m = extra(name)
    t = terrain.Terrain.new(500, 500, 1.0)
    x, y = t.grid(t.whole())
    z = 60 + 0.1 * y + 14 * np.sin(x / 65) * np.cos(y / 80) if name == "hills" else np.full(x.shape, 5.0)
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), maps.LAT, maps.LON, 500, step=1.0, ground=z)


def render(out, name):
    assert bpy.app.background and not bpy.data.filepath
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    s = bpy.context.scene
    p = make(name)
    make_place.make_now(s, lambda: p, country="NL", region="")
    t = maker_terrain.current(s)
    if p.sea is None:
        w = s.world = bpy.data.worlds.new("Day")
        w.use_nodes = True
        w.node_tree.nodes.get("Background").inputs[0].default_value = (0.48, 0.65, 0.87, 1.0)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3
    ob = bpy.data.objects.new("Sun", sun)
    s.collection.objects.link(ob)
    ob.rotation_euler = (0.6, -0.45, 0.3)
    c = bpy.data.cameras.new("Camera")
    c.lens, c.sensor_width, c.clip_end = 25, 36, 5000
    cam = s.camera = bpy.data.objects.new("Camera", c)
    s.collection.objects.link(cam)
    s.render.engine = "CYCLES"
    s.cycles.samples = 3
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 352, 198, 100
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = "PNG"
    views = (HERE.parent / "REF-judged.md").read_text().split("### ")[ORDER.index(name) + 1]
    at = re.findall(r"\| (-?\d+),(-?\d+) → (-?\d+),(-?\d+) \|", views)
    assert len(at) == 10
    out.mkdir(exist_ok=True, parents=True)
    for i, row in enumerate(at, 1):
        x, y, a, b = map(int, row)
        h = 1.65 if i <= 6 else 30 if i <= 8 else 150
        cam.location = (x, y, float(t.height(x, y)) + h)
        v = Vector((a - x, b - y, 0))
        v.z = -0.06 * v.length if i <= 6 else -h
        cam.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = str(out / f"{name}{i:02}.png")
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print("TIME", name, i, round(time.perf_counter() - start, 4), len(bpy.data.images), flush=True)
    fresing_render.unregister()


def extra(name):
    m = maps.Map(1020)

    def box(x, y, w, h, **tags):
        m.area(m.box(x, y, w, h), **tags)

    if name == "junction":
        box(0, 0, 510, 510, landuse="meadow")
        for side in (-1, 1):
            m.street([(side * x, -side * 10) for x in (-270, -180, 180, 270)], "motorway", oneway="yes", lanes=2)
            m.street([(0, side * y) for y in (48, 110, 270)], "secondary")
            for link in (
                [(0, -110), (35, -104), (70, -76), (125, -22), (180, -10)],
                [(180, 10), (125, 22), (70, 76), (35, 104), (0, 110)],
            ):
                m.street([(side * x, side * y) for x, y in link], "motorway_link", oneway="yes")
        m.street([(0, -48), (0, 48)], "secondary", bridge="yes", layer=1)
    elif name == "terrace":
        box(0, 0, 510, 510, landuse="residential")
        for y in (-64, 0, 64):
            m.street([(x, y) for x in (-260, -104, 0, 104, 260)], "residential")
            for x in (-85, 19):
                for i in range(12):
                    for dy in (-12, 12):
                        box(x + 6 * i, y + dy, 6, 10, building="terrace", building__levels=2)
        for x in (-104, 0, 104):
            m.street([(x, y) for y in (-260, -64, 0, 64, 260)], "residential" if x else "tertiary")
        box(148, 35, 60, 44, leisure="park")
    elif name == "centre":
        box(0, 0, 510, 510, landuse="retail")
        for sign in (-1, 1):
            m.street([(x, 42 * sign) for x in (-260, -52, 18, 52, 260)], "living_street", surface="paving_stones")
            m.street([(52 * sign, y) for y in (-260, -42, 42, 260)], "tertiary")
            for i in range(-18, 19):
                if not 42 < abs(i * 8) < 63:
                    box(
                        i * 8,
                        56 * sign,
                        7.9,
                        14,
                        building="house" if i % 3 else "retail",
                        building__levels=2 + i % 3,
                        roof__shape="gabled",
                    )
            for i in range(-4, 5):
                box(66 * sign, 7 * i, 14, 6.9, building="house", building__levels=3)
        box(-18, 0, 21, 45, building="church", height=25)
        box(19, 0, 54, 74, amenity="marketplace", surface="paved")
        m.street([(18, -42), (18, 42)], "footway")
    elif name == "station":
        box(0, -120, 510, 250, landuse="residential")
        for y in (18, 30):
            m.way([(-270, y), (0, y), (270, y)], railway="rail")
        box(0, 24, 198, 6, railway="platform")
        m.node((0, 18), railway="station")
        box(0, 0, 55, 18, building="train_station")
        m.street([(x, -38) for x in (-260, -85, 0, 85, 260)], "secondary")
        m.street([(0, y) for y in (-260, -38, -12)], "residential")
        for x in (-85, 85):
            m.street([(x, -38), (x, -8)], "service")
            box(x, -10, 86, 40, amenity="parking")
            for i in range(-2, 3):
                box(x + 14 * i, -59, 12, 16, building="apartments")
        box(0, 64, 150, 42, amenity="bicycle_parking")
    elif name == "hills":
        box(0, 125, 510, 250, landuse="forest", leaf_type="broadleaved")
        box(0, -125, 510, 250, landuse="meadow")
        m.street([(-265, -70), (-140, -40), (-70, -15), (0, -16), (70, -35), (180, -25), (265, -20)], "unclassified")
        m.street([(0, -16), (-20, 60), (-70, 120), (-20, 210), (10, 265)], "track")
        m.street([(-140, -40), (-170, 50), (-170, 265)], "service")
    elif name == "site":
        box(-125, 0, 250, 510, landuse="residential")
        box(102, 88, 176, 148, landuse="construction")
        box(122, -110, 230, 190, landuse="meadow")
        m.street([(x, 0) for x in (-260, -75, 0, 90, 260)], "secondary")
        for x in (-75, 0):
            m.street([(x, y) for y in (-260, 0, 260)], "residential")
        for x in (-90, -60, -15):
            for i in range(-6, 7):
                if i:
                    box(x, 21 * i, 10, 14, building="house")
        m.street([(90, 0), (90, 105)], "service", surface="gravel")
        box(102, 88, 176, 148, barrier="fence")
        box(40, 38, 12, 6, building="shed")
        m.node((120, 100), man_made="crane")
    else:
        raise ValueError(name)
    return m


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve(), sys.argv[2])
