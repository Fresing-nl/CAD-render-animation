"""1052e. Run with the test venv: python tools/steep_town.py dist/before [number of pictures].

Everything including the far shore is invented. Coordinates only select regional defaults.
"""
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_test_places as maps
from fresing_render.core import mapdata, place_far as far, place_store, real_place, terrain

SQUARE = place_store.Square.of(58.25, 8.15, 1000)
LAKES = ((-485, 284, 115, 64), (605, 195, 175, 88))


def coast(x):
    return -275 + 184*np.exp(-(x/216)**2) + 35*np.sin(x/47) + 8*np.cos(x/12)


class Hills(far.Invented):
    square = SQUARE

    def __init__(self):
        super().__init__(0)
        m = maps.Map(1052)
        m.way([(x, coast(x)) for x in range(-1300, 1301, 8)], natural="coastline")
        for x, y, a, b in LAKES:
            m.area([(x+a*np.cos(t), y+b*np.sin(t)) for t in np.arange(0, 6.28, .12)], natural="water", water="lake")
        m.area(m.box(15, 47, 648, 170), landuse="residential")
        m.area(m.box(-180, 218, 180, 96), natural="wood")
        m.area(m.box(58, 42, 42, 9), natural="scrub")
        m.street([(-690, -64), (-340, -20), (-208, 0), (-115, 0), (0, 0), (115, 0), (305, 0),
                  (365, -32), (650, -68)], "secondary", sidewalk="both", lanes=2, width=7)
        for x in (-115, 0, 115):
            m.street([(x, 0), (x, 72), (x+41, 118), (x+85, 144)], "residential", sidewalk="both")
        m.street([(-305, 60), (-115, 72), (0, 72), (115, 72), (280, 96)], "residential")
        for x in range(-180, 181, 23):
            if min(abs(x-k) for k in (-115, 0, 115)) < 14:
                continue
            for y in (-18, 17, 56, 90):
                if y == 90 and min(abs(x-k) for k in (-100, 15, 130)) < 14:
                    continue
                m.area(m.box(x, y+m.r.uniform(-1, 1), m.r.uniform(9, 12), 9, m.r.uniform(-.08, .08)),
                       building="house", building__material="wood", building__levels=m.r.choice([1, 2]),
                       building__colour=m.r.choice(["white","white","ivory","darkred"]), roof__shape="gabled")
        for x in (210, 254):
            m.area(m.box(x, 19, 34, 14), building="apartments", building__levels=4)
        m.area(m.box(-232, 10, 25, 14), building="retail", shop="convenience", building__levels=1)
        for x in (-150, -80, -39, 43, 82, 153):
            m.node((x, 8), natural="tree", leaf_type="broadleaved")
        self.map = mapdata.read(json.dumps(m.data(SQUARE.lat, SQUARE.lon)).encode())

    def height(self, x, y):
        x, y = np.asarray(x), np.asarray(y)
        d = y-coast(x)
        hill = 10 + 64/(1+np.exp(-np.clip((y-60)/47, -80, 80))) + 4*np.sin(x/78)
        h = np.clip(d/80, 0, 1)*hill + np.minimum(0, .15*d)
        for a,b,w,r in LAKES:
            h = np.where(((x-a)/w)**2+((y-b)/r)**2 <= 1, 58, h)
        return h.astype(np.float32)

    def kind(self, x, y):
        h = self.height(x, y)
        town = np.hypot(x-240, (y-840)*1.5) < 400
        cover = np.where(town, far.TOWN, np.where(y>350, far.TREES, far.GRASS))
        return np.where((h<=0) | (h==58), far.WATER, cover).astype(np.uint8)

    def make(self):
        t = terrain.Terrain.new(1000, 1000, 1)
        return real_place.make(self.map, SQUARE.lat, SQUARE.lon, 1000,
                               ground=self.height(*t.grid(t.whole())), country="NO")


# East, north, eye height above the road (or water for the drone), aim in world metres, lens.
VIEWS = [
    ((-105,-418,300), (0,35,16), 27),
    ((-32,0,1.7), (-5,13,4), 28),
    ((6,0,1.7), (26,17,5), 33),
    ((88,0,1.7), (108,7,2), 28),
    ((189,0,1.7), (227,18,6), 32),
    ((-205,0,1.7), (-231,9,3), 28),
    ((-12,72,1.7), (2,69,26), 26),
    ((0,33,1.7), (29,42,16), 30),
    ((-95,-194,57), (0,-52,-12), 30),
    ((345,-441,178), (522,-245,-16), 31),
    ((174,23,240), (537,190,40), 34),
    ((-285,-110,300), (-99,533,43), 31),
]


def shoot(folder, count):
    import bpy
    from mathutils import Vector
    import fresing_render
    from fresing_render.blender import make_place, maker_terrain, maker_scatter, place_far

    def mark(name, start):
        print(name, round(time.monotonic()-start, 3), "s, peak RSS",
              round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024), "MiB", flush=True)

    folder.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        sc = bpy.context.scene
        sc.camera = cam = bpy.data.objects.new("Observer", bpy.data.cameras.new("Observer"))
        sc.collection.objects.link(cam)
        cam.data.clip_end = 65000
        sc.render.engine = "CYCLES"
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 360, 100
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 90
        sc.render.use_persistent_data = True
        sc.cycles.samples, sc.cycles.max_bounces, sc.cycles.use_denoising = 4, 3, True
        land = Hills()
        start = time.monotonic()
        result = make_place.make_now(sc, land.make, SQUARE, "NO", far=(land, False))
        mark("Make", start)
        print(result["counts"], result.get("notes", [])[:5], flush=True)
        assert "land" in place_far.objects(sc)
        t = maker_terrain.current(sc)
        for i, ((x,y,h), aim, lens) in enumerate(VIEWS[:count], 1):
            start = time.monotonic()
            cam.location = (x,y,h + (float(t.height(x,y)) if h < 10 else 0))
            cam.rotation_euler = (Vector(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
            cam.data.lens = lens
            maker_scatter.update_picture(sc)
            print(i, list(cam.location), flush=True)
            sc.render.filepath = str((folder / f"{i:02}.jpg").resolve())
            bpy.ops.render.render(write_still=True)
            mark(f"Picture {i}", start)
    finally:
        fresing_render.unregister()


if __name__ == "__main__":
    shoot(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv)>2 else 12)
