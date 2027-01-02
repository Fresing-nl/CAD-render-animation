"""Small repeatable probes for the joins hardest to read in a wide view."""
import json
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root), str(root / "tools")]
import make_test_places as sample
from fresing_render.core import green_plan, mapdata, place_details, place_fit, real_place, roads, terrain


def fit(m, grade=0):
    t = terrain.Terrain.new(120, 120, 1)
    x, y = t.grid(t.whole())
    raw = mapdata.read(json.dumps(m.data()).encode())
    return place_fit.work_out(lambda: real_place.make(raw, sample.LAT, sample.LON, 120, ground=grade*y),
                              details=place_details.Options(frozenset(place_details.PARTS)))


def road_and_path():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.way([(0, -90), (0, 0)], highway="footway")
    rd = fit(m)
    r, = roads.roads(rd.place.terrain)
    mesh, = rd.details.meshes
    co = np.asarray(mesh.vertices)
    line = co[np.abs(co[:, 1]) < r.half]
    print("Road half width, edge, northern end of path, vertices inside carriageway",
          r.half, r.edge, co[:, 1].max(), len(line))
    if len(line):
        print("Range of their heights, road centre", line[:, 2].min(), line[:, 2].max(), rd.ribbons[r.id]["co"][:, 2].max())


def boundaries():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.put(m.box(1, 16, 10, 9), building="house")
    m.way([(4, 0), (4, 11)], highway="service", service="driveway")
    m.way([(-18, 8), (18, 8)], barrier="hedge")
    m.way([(-7, 11), (-7, 42)], barrier="fence")
    rd = fit(m)
    t = rd.place.terrain
    for s in t.stamps:
        if hasattr(s, "gates"):
            print(s.id, "points and gates", s.points, s.gates)
    for garden in rd.extras.by_house.values():
        print("Garden path, door, edges", garden.path, garden.door, garden.edges)
    for mesh in rd.details.meshes:
        if mesh.kind == "drive" and mesh.name.count("/") <= 2:
            co = np.asarray(mesh.vertices)
            print(mesh.name, "bounds", co.min(0).round(3), co.max(0).round(3))
    print(rd.notes)


def field():
    m = sample._new(1)
    m.area(m.box(0, 27, 86, 54), natural="wood", leaf_type="broadleaved")
    m.area(m.box(0, -27, 86, 54), landuse="farmland", crop="wheat")
    rd = fit(m)
    for label, lo, hi in (("field", -10, -2), ("edge", -2, 2), ("wood", 2, 10)):
        band = [p for p in rd.details.green if abs(p["place"][0]) < 40 and lo <= p["place"][1] < hi]
        print(label, "trees/other", sum(p["role"] in green_plan.TREES for p in band),
              sum(p["role"] not in green_plan.TREES for p in band))


def slope():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.put(m.box(1, 16, 10, 9), building="house")
    for grade in (0, .3, .54):
        rd = fit(m, grade)
        for h in rd.place.raw.houses:
            print("Grade, floor minus terrain at corners", grade,
                  (h.level-rd.place.terrain.height(*h.ring.T)).round(3))
        print("Grade, fitted houses, notes", grade, len(rd.place.raw.houses), rd.notes)


if __name__ == "__main__":
    road_and_path()
    boundaries()
    field()
    slope()
