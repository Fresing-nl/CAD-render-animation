"""Test tour set "vehicle_ride": wheels on any surface (task 0847c) – its build and its stops.

The invented test car drives up a ramp, over a rough deck of planks and down again; the invented test truck drives along the
flat beside it and brakes. Ramp, deck and floor are plain meshes: the wheels feel whatever lies under them. ``ground`` and
``set_up`` are shared with the PC check's motion.vehicle_ride and the guide's picture."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _look, _shot, _update, name_models, stop, tour_set

CAR_ANIM, TRUCK_ANIM = "Car over a rough deck", "Truck brakes"
DECK = (7.0, 11.0, 19.0, 23.0, 0.5)      # the ramp begins, the deck begins, ends, the floor again; its height (m)
WIDE = 1.7                               # half the deck's width
ROAD = 0.005                             # the road lies a little over the studio's own floor
BESIDE = -5.0                            # y of the truck's lane


def deck_height(x: float, y: float) -> float:
    """The deck's planks: every 0.4 m another height, not the same left and right, and one plank stands up."""
    a, b, c, d, high = DECK
    if not a < x < d or abs(y) > WIDE:
        return ROAD
    if x < b or x > c:
        return max(high * ((x - a) / (b - a) if x < b else (d - x) / (d - c)), ROAD)
    k = int((x - b) / 0.4)
    side = 1 if y > 0 else 0
    return high + 0.012 * math.sin(2.4 * k + 1.9 * side) + 0.008 * math.sin(5.1 * k + 0.7 * side) + (0.03 if k == 11 else 0.0)


def ground(scene) -> list:
    """The road with its markings, and the deck with its two ramps, as meshes of their own."""
    import bpy
    out = []

    def mesh(name, verts, faces, colour):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color = (*colour, 1.0)
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree is not None else None
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.85
        me.materials.append(m)
        out.append(ob)
    mesh("Test road", [(x, y, ROAD) for x in (-20.0, 60.0) for y in (-8.0, 3.0)], [(0, 2, 3, 1)], (0.10, 0.105, 0.11))
    dashes = [(x, y, ROAD + 1e-3) for k in range(20) for x in (-19.0 + 4 * k, -17.0 + 4 * k) for y in (-2.6, -2.45)]
    mesh("Test road lines", dashes, [(i, i + 2, i + 3, i + 1) for i in range(0, len(dashes), 4)], (0.8, 0.8, 0.78))
    a, b, c, d, _h = DECK
    cuts = [a, b] + [b + 0.4 * k + e for k in range(1, round((c - b) / 0.4)) for e in (-0.006, 0.006)] + [c, d]
    verts, faces = [], []
    for y0, y1 in ((-WIDE, 0.0), (0.0, WIDE)):
        n = len(verts)
        mid = (y0 + y1) / 2
        for i, x in enumerate(cuts):
            inner = x + (1e-4 if i == 1 else -1e-4 if i == len(cuts) - 2 else 0.0)
            z = max(deck_height(inner, mid), 0.0) if 0 < i < len(cuts) - 1 else 0.0
            verts += [(x, y0, z), (x, y1, z), (x, y0, 0.0), (x, y1, 0.0)]
        for i in range(len(cuts) - 1):
            p, q = n + 4 * i, n + 4 * i + 4
            faces += [(p, q, q + 1, p + 1), (p + 2, q + 2, q, p), (p + 1, q + 1, q + 3, p + 3)]
    mesh("Test deck", verts, faces, (0.45, 0.30, 0.17))
    return out


def set_up(scene, car, truck):
    """Both vehicles on their wheels, each with its path and its animation. Returns {name: animation}."""
    from .. import drive, ops_vehicle_rig as OPS
    out = {}
    if car is not None:
        rig = OPS.example(scene, car)
        rig.name = "Test car"
        item = drive.add(scene, car, [(0.0, 0.0), (9.0, 0.0), (21.0, 0.0), (28.0, 0.0)], 0.0, kind="car")
        item.speed = 4.0
        out["car"] = _drive(scene, item, CAR_ANIM)
    if truck is not None:
        rig = OPS.example(scene, truck)
        rig.name = "Test truck"
        item = drive.add(scene, truck, [(-6.0, BESIDE), (10.0, BESIDE), (28.0, BESIDE)], 0.0, kind="truck")
        item.speed = 7.0
        out["truck"] = _drive(scene, item, TRUCK_ANIM)
    return out


def _drive(scene, item, name: str):
    from .. import drive
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = name, 1.5, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return drive.add_step(scene, item)[0]


@tour_set("vehicle_ride", "Wheels on any surface", "test_car.step", "test_truck.step", added="0.2.664", changed="0.2.691", order=266)
def build_vehicle_ride(b: Build):
    from .. import build, logic
    sc = b.scene
    _look("PRODUCT")
    roots = build.model_roots(sc)
    car = next(r for r in roots if any(o.get(build.PROP_NAME) == "Body" for o in logic.descendants(r)))
    truck = next(r for r in roots if r != car)
    name_models(car=car, truck=truck)
    car.location, truck.location = (0.0, 0.0, 0.0), (-6.0, BESIDE, 0.0)
    ground(sc)
    _update()
    made = set_up(sc, car, truck)
    for key, eye, at in (("car", (17.0, -25.0, 4.0), (17.0, 0.0, 0.7)), ("truck", (19.0, -31.0, 3.5), (19.0, BESIDE, 1.2))):
        side_camera(b, f"Test {key} view", eye, at)
        made[key].start_shot = _shot(b, f"@vehicle_ride_{key}").name


def side_camera(b, name: str, eye, at, lens: float = 28.0):
    from mathutils import Matrix, Vector
    cam = _camera(b, "FRONT", name, lens=lens)
    cam.matrix_world = Matrix.LocRotScale(Vector(eye), (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y"), None)
    _update()
    return cam


def check_ride(scene, name: str) -> str:
    """The built animation: every wheel stands on the ground (read from Blender), the body dips and its springs work, and it
    stands still at the end: the tour's check and the PC check's."""
    import numpy as np

    from ...core import vehicle_ride as R, vehicle_rig as V
    from .. import drive, vehicle_ride as RD, vehicle_rig as VR
    rig = next((r for r in VR.rigs(scene) if r.name == name), None)
    _check(rig is not None and VR.is_made(rig), f"'{name}' is not set up")
    _check(rig.uid in RD.LAST, f"'{name}' drives without its springs")
    f0, ride = RD.LAST[rig.uid]
    js, sp = VR.joints_of(scene, rig), VR.spec(rig)
    far, up, dip, n = [], 0.0, [], len(ride.pitch) - ride.tail
    truck = name == "Test truck"
    keep = scene.frame_current
    try:
        for i in range(0, n, 3):
            scene.frame_set(f0 + i)
            W = np.array(rig.top.matrix_world @ VR.frame(rig), float)
            dip.append(math.degrees(math.asin(max(-1.0, min(1.0, W[2, 0])))))
            for ax, s, d in V.stations(sp):
                k = V.key(ax, s)
                t = float(js[k + ".travel"].motion["fr_value"])
                up = max(up, abs(t))
                if ride.load[k][i] > 0.0:
                    at, r = V.centre(d), V.radius(d)
                    c = W @ np.array([at[0], at[1], at[2] + t, 1.0])
                    u = np.linspace(-0.95, 0.95, 39) * r
                    ahead, left = W[:2, 0], W[:2, 1]
                    under = max((ROAD if truck else deck_height(*(c[:2] + ahead * a + left * q))) + math.sqrt(r * r - a * a)
                                for a in u for q in (-0.4 * d["wheel"]["w"], 0.4 * d["wheel"]["w"]))
                    far.append(1000.0 * (c[2] - under))
        ends = []
        for f in (scene.frame_end - 5, scene.frame_end):
            scene.frame_set(f)
            ends.append(np.array(rig.top.matrix_world, float))
    finally:
        scene.frame_set(keep)
    lo, hi = np.percentile(far, [5, 95])
    _check(-15.0 < lo and hi < 15.0 and max(map(abs, far)) < 70.0,
           f"the wheels stand {lo:.0f} to {hi:.0f} mm off the ground, at most {max(map(abs, far)):.0f}")
    _check(up > (0.01 if truck else 0.03), f"the springs move {up * 1000:.0f} mm only")
    _check(min(dip) < (-0.3 if truck else -4.0) and max(dip) > (0.1 if truck else 4.0),
           f"the body leans from {min(dip):.1f}° to {max(dip):.1f}° only")
    _check(np.abs(ends[1] - ends[0]).max() < 1e-3, "it still moves at the end")
    got = drive.active(scene)
    _check(got is not None, "the drive is gone")
    feel = R.CLASSES[R.class_of(sp)].title.lower()
    return (f"rides as a {feel}: wheels {lo:.0f} to {hi:.0f} mm from the ground, springs up to {up * 1000:.0f} mm, body "
            f"{min(dip):.1f}° to {max(dip):.1f}°")


stop("vehicle_ride_car", MOTION, "vehicle_ride", "A car over a rough deck",
     "Press Build & play. The test car drives up a ramp, over planks that do not lie level, and down again: every wheel stays "
     "on the wood, the arms swing, the body follows softly. It stops with its nose down and comes up again. Under 4 Motion > "
     "Vehicles on their wheels, change Load, Soft – Firm or Lean, then press Build & play again to see it.",
     where=places.where("FRESING_PT_vehicles"), animation=CAR_ANIM, play=True, since="0.2.664", models=("car",),
     check=lambda scene: check_ride(scene, "Test car"), auto="clip", order=675)

stop("vehicle_ride_truck", MOTION, "vehicle_ride", "A truck brakes",
     "The test truck speeds up and brakes: its nose lifts a little, then dips, and it swings back when it stands.",
     where=places.where("FRESING_PT_vehicles"), animation=TRUCK_ANIM, play=True, since="0.2.664", models=("truck",),
     check=lambda scene: check_ride(scene, "Test truck"), auto="clip", order=678)
