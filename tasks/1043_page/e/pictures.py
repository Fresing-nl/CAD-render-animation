"""Run from either checkout via the Blender 5.2.3 Python environment.
python /path/to/tasks/1043_page/e/pictures.py OUT square
"""
import json
from pathlib import Path
import resource
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd()))
import fresing_render
from fresing_render.blender import make_place, maker_world_parts
from fresing_render.core import green_plan, mapdata, place_store, real_place
from tools import building_picture as photo, make_test_places as sample

OUT = Path(sys.argv[1]).absolute()
OUT.mkdir(exist_ok=True, parents=True)
photo.WEATHER.update(morning=dict(hour=8., clouds=.18), noon=dict(hour=12., clouds=.22),
                     grey=dict(hour=12., clouds=.92, low_clouds=.26))


def square(side):
    m = sample.Map(17)
    m.area(m.box(0, 95, 250, 180), natural="wood", green_kind="mixed")
    m.area(m.box(0, -48, 250, 104), landuse="meadow", green_kind="hay_meadow")
    m.area(m.box(215, -120, 166, 290), landuse="forest", green_kind="plantation")
    m.area(m.box(-246, 30, 180, 424), natural="wood", green_kind="beech")
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON,
                           side, step=1, grass=False)


def snap(sc, name, at, target, lens=42):
    photo.camera(sc, at, target, lens)
    sc.render.filepath = str(OUT / (name+".jpg"))
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    stats(name, start)


def stats(name, start):
    print("GREEN", name, round(time.perf_counter()-start, 3),
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024, flush=True)


def bed(sc, name):
    """Fixed planting for the one metre comparisons, including the old stand-ins."""
    from fresing_render.core import plant_sets
    rng = np.random.default_rng(42)
    rows = []
    wood = name in ("floor", "olive", "bark")
    month = dict(winter=1, heath=8, autumn=10).get(name, 6)
    mat = photo.plain("Soil", (.35, .26, .18) if wood else (.35, .39, .18), .93, .57, 14.)
    photo.slab("Soil", -90, 90, -90, 90, -.002, mat)
    old = dict(fern="sedge", moss_mat="cushion", holly="box_hedge", ivy="bramble",
               mown="meadow", trodden="meadow", laurel="hazel", fallen_limb="litter")

    def add(pid, x, y, h, role="herbs", level="near", yaw=None):
        if pid not in plant_sets.plants():
            pid = old[pid]
        p = dict(plant=pid, role=role, place=[x, y, 0.], size=[.05, .05, h], month=month,
                 turn=rng.uniform(0, 6.28) if yaw is None else yaw, variant=len(rows) % 4)
        rows.append(green_plan._appearance(p, level))

    def patch(species, count, height, rect):
        x0, x1, y0, y1 = rect
        for i in range(count):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            pid = rng.choice(species.split())
            add(str(pid), x, y, rng.uniform(*height), level="normal" if y > 1.65 else "near")

    patch("litter" if wood else "meadow", 164, (.045, .088) if wood else (.11, .26), (-1.6, 1.6, -.8, 2.4))
    at, target, lens = (0, -1.02, .72), (0, 0, .45), 53
    sky = "morning" if name in ("meadow", "autumn") else "noon"
    if name in ("meadow", "autumn"):
        patch("hay_tuft feather_grass", 104, (.32, .61), (-1.4, 1.4, -.31, 2.7))
        patch("oxeye poppy oxeye", 27, (.46, .74), (-1., 1., .11, 2.3))
        add("oxeye", -.13, -.09, .59)
        add("poppy", .15, -.01, .54)
        target, lens = (0, 0, .53), 63
    elif name == "ditch":
        patch("hay_tuft sedge", 72, (.32, .63), (-1., 1., -.24, 1.9))
        patch("nettle", 9, (.64, 1.07), (-1., 1., -.04, 1.4))
        patch("reed", 24, (1.3, 2.1), (-1., 1., 1., 2.))
        at, target = (0, -1, 1.18), (0, 0, .69)
    elif name == "floor":
        patch("moss_mat", 39, (.052, .123), (-1.1, 1.1, -.4, 1.3))
        add("fallen_limb", .13, -.05, .21, yaw=-.3)
        add("fern", -.31, .12, .53)
        add("fern", .39, .29, .41)
        add("bramble", .35, .76, .68)
        at, target, lens = (0, -1.03, .76), (0, .01, .18), 42
        sky = "grey" if name == "floor" else "noon"
    elif name in ("olive", "bark"):
        add("olive" if name == "olive" else "old_oak", 0., 0., 7 if name == "olive" else 15, "trees")
        patch("moss_mat", 19, (.042, .103), (-1., 1., -.5, .31))
        at, target, lens = (1.3, -1.89, 1.55), (0, 0, .49), 37
        sky = "noon"
    elif name in ("winter", "hedge"):
        for i, pid in enumerate(("ivy", "holly", "laurel", "box_hedge", "yew", "norway_spruce")):
            add(pid, -.83+(i % 3)*.84, .1+(i//3)*1.25, 1.65 if i<3 else 2.4, "shrubs")
        at, target, lens = (.09, -1.33, 1.55), (0, 0, 1.17), 49
        sky = "grey" if name == "floor" else "noon"
    elif name == "heath":
        patch("heather", 27, (.24, .52), (-1.6, 1.6, 0., 1.86))
        patch("hay_tuft", 75, (.15, .41), (-1.6, 1.6, -.6, 1.7))
        at, target, lens = (0, -1.33, .85), (0, .28, .23), 44
    elif name == "turf":
        for i, pid in enumerate(("trodden", "mown", "hay_tuft")):
            patch(pid, 162, ((.032, .046), (.062, .09), (.29, .5))[i], (i-1.6, i-.6, -.8, 2.1))
        at, target, lens = (-.27, -1.2, .67), (-.18, 0, .03), 32
    list(maker_world_parts._plants(sc.collection, rows))
    photo.sky(sc, sky)
    sc.view_settings.exposure = .9 if sky == "grey" else .45
    if hasattr(green_plan, "near_window"):
        from fresing_render.blender import green_wind
        green_wind.bind(sc, sc.objects["FR place Seasonal plants"])
    snap(sc, name, at, target, lens)


def edge_site(name):
    m = sample.Map(37)
    if name == "lawn":
        m.area(m.box(1, 0, 38, 46), leisure="park", green_kind="pocket", direction="90")
    else:
        m.area([(1.45, -19), (22, -19), (22, 23), (2, 23), (2.9, 14), (1.3, 5)],
               natural="wood", green_kind="beech")
        m.area([(-22, -19), (1.45, -19), (1.3, 5), (2.9, 14), (2, 23), (-22, 23)],
               landuse="meadow", green_kind="hay_meadow")
        if name == "bank":
            m.way([(-2.2, -20), (-1.6, 5), (-1.9, 20)], waterway="ditch", width=1.6)
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON,
                           60, step=.5, grass=False)


def eye(name):
    return (-3.75, -.4, 1.65) if name == "bank" else (0., 0., 1.62)


def edges(name):
    from fresing_render.core import green_edge, place_land
    pl = edge_site(name)
    plots = green_plan.plan(pl, pl.raw.map, region="temperate", country="NL")
    for p in plots:
        if p["kind"] != "scatter":
            continue
        lengths, turns = [], []
        mask = place_land.mask(pl.terrain, p)
        for strip in green_edge.strips(pl.terrain, mask, eye(name)[:2]):
            delta = np.diff(strip, axis=0)
            lengths.extend(np.linalg.norm(delta, axis=1))
            turns.extend(abs(np.diff(np.unwrap(np.arctan2(delta[:, 1], delta[:, 0])))))
        if lengths:
            print("EDGE", name, p["recipe"], len(lengths), round(100*max(lengths), 2),
                  round(180-np.degrees(max(turns)), 2), flush=True)


def street(sc, name):
    at = eye(name)
    target = {"bank": (-1.5, 3., .32), "wood": (2., 3.8, .63), "lawn": (.62, 4., .38)}[name]
    photo.camera(sc, at, target, 32)
    if name == "bank":
        # Keep the ordinary ditch. The optional detailed bed crosses the camera on 1035z.
        sc.fresing.maker.place_detail_rivers = False
    sc.view_layers[0].update()
    make_place.make_now(sc, lambda: edge_site(name), place_store.Square.of(sample.LAT, sample.LON, 60))
    photo.sky(sc, "grey" if name == "bank" else "noon")
    sc.view_settings.exposure = .56 if name == "lawn" else 1.15
    snap(sc, name, at, target, 32)
    if name == "wood":
        snap(sc, "thirty", (0, -23, 19.3), (0, 0, 0), 35)
        snap(sc, "above", (0, -.01, 48.), (0, 0, 0), 48)


def run(name):
    sc = photo.scene(640, 360, 4)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 91
    if name in ("wood", "lawn", "bank"):
        edges(name)
        street(sc, name)
    elif name not in ("square", "build"):
        bed(sc, name)
    else:
        at, target = (0, 0, 1.65), (1, 7, .8)
        photo.camera(sc, at, target)
        start = time.perf_counter()
        make_place.make_now(sc, lambda: square(1000), place_store.Square.of(sample.LAT, sample.LON, 1000))
        stats("build", start)
        if name == "build":
            return
        photo.sky(sc, "noon")
        for i in range(3):
            snap(sc, "square", at, target)


if __name__ == "__main__":
    for case in sys.argv[2:]:
        run(case)
    fresing_render.unregister()
