"""Test tour set "vehicle_road": vehicles on the terrain and along its roads (task 0847d) – its build and its stops.

One site: a street with a side street, a speed bump on it and potholes in it; a gravel yard full of potholes; a muddy track with
ruts through a ford. The test car takes the street (round the corner at the crossing) and the yard, the test truck the track.
``site`` and ``set_up`` are shared with the PC check's motion.vehicle_road, the guide's pictures and ``tests``."""

from __future__ import annotations

import numpy as np

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, name_models, stop, tour_set

STREET_ANIM, YARD_ANIM, TRACK_ANIM = "Car along the street", "Car over the yard", "Truck on the muddy track"
STREET = ((-58.0, -30.0), (0.0, -32.0), (58.0, -30.0))
SIDE = ((16.0, -58.0), (17.0, -31.0), (13.0, 8.0))
BUMP = (-22.0, -31.5)
HOLES = ((-8.0, -32.6), (0.0, -33.6))
YARD = ((26.0, -8.0), (54.0, -8.0), (54.0, 14.0), (26.0, 14.0))
YARD_WAY = ((28.0, 3.0), (38.0, 1.0), (52.0, 5.0))
TRACK = ((-50.0, 26.0), (-32.0, 31.0), (-14.0, 27.0), (4.0, 31.0))
FORD = ((-29.5, 24.0), (-26.0, 21.5), (-21.5, 22.0), (-18.5, 25.0), (-17.5, 30.0), (-19.5, 34.5), (-23.5, 36.5), (-28.0, 35.0),
        (-30.5, 30.0))
RUT = 0.12                                   # m: the ruts' depth on the muddy track
HOLE = 0.09                                  # m: the yard's potholes


def site(scene):
    """The ground, its roads, the yard, the ford and every mark in it, made with the page's own functions."""
    from .. import drive_road, maker_site, maker_terrain, ops_maker_roads, ops_maker_water, vehicle_terrain
    t = maker_terrain.make(scene, 128.0, 96.0, 0.5)
    maker_terrain.take_the_floor(scene)
    if t.stamp(maker_terrain.PAD) is not None:
        t.remove_stamp(maker_terrain.PAD)
    t.hills(amp=0.7, scale=40.0, seed=4, keep_flat=0.0, centre=(0.0, 0.0))
    mud = next(i for i, s in enumerate(t.slots) if s.kind == "mud")
    way = _along(TRACK, 1.0)
    for x, y in way:
        t.paint_dab(mud, float(x), float(y), 5.0, amount=0.8)
    maker_terrain._put_meta(maker_terrain.collection(scene), t)
    maker_terrain.update(scene)
    ops_maker_roads.draw(scene, "street", STREET)
    ops_maker_roads.draw(scene, "street", SIDE)
    drive_road.put_bumps(scene, BUMP)
    vehicle_terrain.add_holes(scene, HOLES, 0.9, 0.7, 0.07, 0.5, seed=3)
    maker_site.draw_yard(scene, YARD, "gravel")
    vehicle_terrain.add_holes(scene, _along(YARD_WAY, 1.0), 4.0, 0.9, HOLE, 0.35, seed=5)
    ops_maker_water.draw_pond(scene, FORD)
    level = ops_maker_water.level_of(ops_maker_water.picked(scene))
    ops_maker_water.change(scene, ops_maker_water.picked(scene).id, depth=0.35, level=level)
    vehicle_terrain.add_ruts(scene, way[4:-4], 1.9, 0.42, RUT, seed=2)
    _update()


def _along(points, gap: float) -> np.ndarray:
    from ...core import drive as D
    cv = D.curve_of(D.drawn("glide", points).pieces[0])
    return np.asarray(cv.point(np.linspace(0.0, cv.length, max(int(cv.length / gap), 1) + 1)), float)


def set_up(scene, car, truck) -> dict:
    """Both vehicles on their wheels and the three drives. Returns {name: animation}."""
    from .. import drive, drive_road, ops_drive_road, ops_vehicle_rig as OPS
    out = {}
    t = drive_road.terrain(scene)

    def ground(p):
        return float(t.height(np.array([p[0]]), np.array([p[1]]))[0])
    if car is not None:
        OPS.example(scene, car).name = "Test car"
        tool = ops_drive_road.Tool(scene, car, at=(-34.0, -31.5, 0.0))
        tool.take(next(i for i, e in enumerate(tool.way.exits) if e.words.startswith("left")))
        tool.stop_at(*tool.way.xy[-40])
        item = tool.done()
        item.speed = 6.0
        out["street"] = _step(scene, item, STREET_ANIM)
        item = drive.add(scene, car, YARD_WAY, ground(YARD_WAY[0]), "car", "Car")
        item.speed = 4.0
        out["yard"] = _step(scene, item, YARD_ANIM)
    if truck is not None:
        OPS.example(scene, truck).name = "Test truck"
        way = _along(TRACK, 6.0)[1:-1]
        item = drive.add(scene, truck, way, ground(way[0]), "truck", "Truck, three axles")
        item.speed = 3.0
        out["track"] = _step(scene, item, TRACK_ANIM)
    return out


def _step(scene, item, name: str):
    from .vehicle_ride import _drive
    return _drive(scene, item, name)


VIEWS = {"street": ((-13.0, -42.0, 3.4), (-23.0, -31.5, 0.2)), "yard": ((44.0, -9.0, 3.0), (39.0, 2.0, 0.2)),
         "track": ((-15.0, 15.0, 4.2), (-24.0, 29.0, 0.2))}


@tour_set("vehicle_road", "On the terrain and along a road", "test_car.step", "test_truck.step", added="0.2.753", order=267)
def build_vehicle_road(b: Build):
    from .. import build, logic
    from .vehicle_ride import side_camera
    sc = b.scene
    _look("PRODUCT")
    roots = build.model_roots(sc)
    car = next(r for r in roots if any(o.get(build.PROP_NAME) == "Body" for o in logic.descendants(r)))
    truck = next(r for r in roots if r != car)
    name_models(car=car, truck=truck)
    site(sc)
    from .. import drive_road
    t = drive_road.terrain(sc)
    for root, (x, y) in ((car, (30.0, 10.0)), (truck, (-44.0, 34.0))):
        root.location = (x, y, float(t.height(np.array([x]), np.array([y]))[0]) + 0.1)
    _update()
    made = set_up(sc, car, truck)
    for key, (eye, at) in VIEWS.items():
        side_camera(b, f"Test {key}", eye, at)
        made[key].start_shot = _shot(b, f"@vehicle_road_{key}").name


def check(scene, name: str, moved: float, along: tuple | None = None) -> str:
    """The built drive: every wheel stands on what is drawn under it (rays from above against Blender's own meshes) and the springs
    work at least ``moved`` metres. The tour's check, the PC check's and the tests'."""
    from ...core import vehicle_rig as V
    from .. import maker_roads, maker_terrain, surroundings, vehicle_ride as RD, vehicle_rig as VR, vehicle_terrain
    import bpy
    rig = next((r for r in VR.rigs(scene) if r.name == name), None)
    _check(rig is not None and rig.uid in RD.LAST, f"'{name}' drives without its springs")
    f0, ride = RD.LAST[rig.uid]
    sp, n = VR.spec(rig), len(ride.pitch) - ride.tail
    dg = bpy.context.evaluated_depsgraph_get()

    def drawn(x, y, top):
        z = top
        for _ in range(60):
            ok, p, _n, _i, ob, _m = scene.ray_cast(dg, (x, y, z), (0.0, 0.0, -1.0), distance=50.0)
            if not ok:
                return None
            if ob.get(maker_terrain.TAG) is not None or ob.get(vehicle_terrain.TAG) is not None or \
                    ob.get(maker_roads.TAG) is not None or ob.get(surroundings.PROP_TAG):
                return p.z
            z = p.z - 1e-4
        return None
    gaps, up = [], 0.0
    for i in range(0, n, max(n // 40, 1)):
        W = ride.place[i]
        for ax, s, d in V.stations(sp):
            k = V.key(ax, s)
            tr = float(ride.travel[k][i])
            up = max(up, abs(tr))
            if ride.load[k][i] <= 0.0:
                continue
            at, r = V.centre(d), V.radius(d)
            c = W @ np.array([at[0], at[1], at[2] + tr, 1.0])
            ahead, left = W[:2, 0], W[:2, 1]
            low = []
            for a in np.linspace(-0.5, 0.5, 9) * r:
                for q in (-0.4 * d["wheel"]["w"], 0.0, 0.4 * d["wheel"]["w"]):
                    z = drawn(*(c[:2] + ahead * a + left * q), float(c[2]))
                    if z is not None:
                        low.append(z + float(np.sqrt(r * r - a * a)))
            if low:
                gaps.append(1000.0 * (c[2] - max(low)))
    _check(len(gaps) > 60, "the wheels were not measured")
    lo, hi = np.percentile(gaps, [5, 95])
    _check(-25.0 < lo and hi < 25.0, f"the wheels stand {lo:.0f} to {hi:.0f} mm off the ground as it is drawn")
    _check(up > moved, f"the springs move {up * 1000:.0f} mm only")
    return f"wheels {lo:.0f} to {hi:.0f} mm from the drawn ground, springs up to {up * 1000:.0f} mm"


def check_ford(scene) -> str:
    """How deep the truck goes through the ford, as Build says it."""
    from .. import drive_road, vehicle_ride as RD, vehicle_rig as VR, vehicle_terrain
    from ...core import vehicle_rig as V
    rig = next(r for r in VR.rigs(scene) if r.name == "Test truck")
    _f0, r = RD.LAST[rig.uid]
    d = next(d for _i, _s, d in V.stations(VR.spec(rig)))
    c = V.centre(d)
    q = r.place @ np.array([c[0], c[1], 0.0, 1.0])
    t = drive_road.terrain(scene)
    from ...core import terrain_marks as G
    got = vehicle_terrain.ford(t, q[:, :2], G.height(t, q[:, 0], q[:, 1]))
    _check(got is not None and 0.15 < got[0] < 0.7, f"the ford is {got and got[0]} deep")
    return f"through {got[0] * 1000:.0f} mm of water"


stop("vehicle_road_street", MOTION, "vehicle_road", "Along a road, over a speed bump",
     "Press Build & play. The test car drives along the street in its own lane, climbs over the black and yellow bump, drops into "
     "the potholes and turns left at the crossing. Right click on the street: Drive along this road… makes such a path; at the "
     "crossing click the way it goes. Move the street in the Surroundings maker and the path moves along.",
     where=places.where("FRESING_PT_drive"), animation=STREET_ANIM, play=True, since="0.2.753", models=("car",),
     check=lambda scene: check(scene, "Test car", 0.03), auto="clip", order=679)

stop("vehicle_road_yard", MOTION, "vehicle_road", "Over a yard full of potholes",
     "The test car crosses a gravel yard with potholes up to 90 mm deep: each wheel goes down into its own holes, none floats and "
     "none sinks into the ground. In Fresing > Surroundings maker…, Outdoor, step 11 Bumps and ruts, brush more of them.",
     where="Fresing > Surroundings maker… (Outdoor > 11 Bumps and ruts)", animation=YARD_ANIM, play=True, since="0.2.753", models=("car",),
     check=lambda scene: check(scene, "Test car", 0.03), auto="clip", order=679.3)

stop("vehicle_road_track", MOTION, "vehicle_road", "Ruts in the mud, through water",
     "The test truck follows two deep ruts through the mud and drives through a shallow pond: its wheels stand on the bottom. "
     "Build says how deep the water is.",
     where="Fresing > Surroundings maker… (Outdoor > 11 Bumps and ruts)", animation=TRACK_ANIM, play=True, since="0.2.753",
     models=("truck",), check=lambda scene: check(scene, "Test truck", 0.02) + ", " + check_ford(scene), auto="clip", order=679.6)
