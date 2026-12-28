"""Test tour set "vehicles": Set up a vehicle (task 0847a) – its build and its stops.

The invented test car (double wishbones in front, trailing arms behind) and test truck (rigid axles on leaf springs), both
set up from their shapes alone as the Set-up window's buttons do. Their animations show each on the spot, as on a test
stand: the wheels roll, steer and go up and down."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _animation, _camera, _check, _joint_step, _look, _points_of, _shot, _update, \
    name_models, stop, tour_set

CAR_ANIM, TRUCK_ANIM = "Car on its wheels", "Truck on its wheels"
BESIDE = 6.0                      # m from the car to the truck
RPM = 20.0                        # about 0.75 m/s at the car's tyres
SECONDS = 2.0                     # (short: the clash check looks at every wheel between every two frames)


@tour_set("vehicles", "Vehicles on their wheels", "test_car.step", "test_truck.step", added="0.2.649", changed="0.2.682", order=265)
def build_vehicles(b: Build):
    from mathutils import Vector

    from .. import build, logic, ops_vehicle_rig as OPS
    sc = b.scene
    _look("PRODUCT")
    roots = build.model_roots(sc)
    car = next(r for r in roots if any(o.get(build.PROP_NAME) == "Body" for o in logic.descendants(r)))
    truck = next(r for r in roots if r != car)
    name_models(car=car, truck=truck)
    car.location, truck.location = (0.0, 0.0, 0.0), Vector((0.0, -BESIDE, 0.0))
    _update()
    for root, name, anim in ((car, "Test car", CAR_ANIM), (truck, "Test truck", TRUCK_ANIM)):
        rig = OPS.example(sc, root)
        rig.name = name
        _camera(b, "ISO", f"{name} view", points=_points_of(root))
        animate_scene(sc, rig, anim, _shot(b, "@vehicle_car" if root == car else "@vehicle_truck").name)


def animate_scene(scene, rig, name: str, shot: str = ""):
    """All wheels roll; steer left, right, straight; the front left and the rear right wheel go up, then down."""
    from .. import vehicle_rig as VR
    a = _animation(Build(scene, "", ""), name, shot)
    js = VR.joints_of(scene, rig)
    steer = js["steer"].name
    for at, long, to in ((0.0, 0.6, 25.0), (0.6, 1.0, -25.0), (1.6, 0.4, 0.0)):
        _joint_step(a, steer, at, long, math.radians(to))
    for key, sign in (("1L.travel", 1.0), ("2R.travel", 1.0), ("1R.travel", -1.0), ("2L.travel", -1.0)):
        for at, long, to in ((0.2, 0.4, 0.05), (0.6, 1.0, -0.05), (1.6, 0.4, 0.0)):
            _joint_step(a, js[key].name, at, long, sign * to, slide=True)
    for key, j in js.items():
        if key.endswith(".roll"):
            blk = a.blocks.add()
            blk.kind, blk.joint, blk.start, blk.duration, blk.easing = "MOTOR", j.name, 0.0, SECONDS, "LINEAR"
            blk.speed_rpm = RPM
    return a


def check_vehicle(scene, name: str) -> str:
    """Along the built animation every wheel stands where the sums say (``core.vehicle_rig.place``): the tour's check and the
    PC check's."""
    import numpy as np

    from ...core import vehicle_rig as V
    from .. import joints, vehicle_rig as VR
    rig = next((r for r in VR.rigs(scene) if r.name == name), None)
    _check(rig is not None and VR.is_made(rig) and not VR.is_stale(rig), f"'{name}' is not set up")
    sp = VR.spec(rig)
    _check(VR.look_like(rig) == "4 wheels on 2 axles", f"'{name}' has {VR.look_like(rig)}")
    plan = V.tidy(V.plan(sp))
    keys = [j.key for j in plan if not j.leader]
    T = np.array(rig.top.matrix_world, float) @ np.array(VR.frame(rig), float)
    off = most = high = roll = 0.0
    for f in sorted({*range(scene.frame_start, scene.frame_end + 1, 5), scene.frame_end}):
        scene.frame_set(f)
        _update()
        js = VR.joints_of(scene, rig)
        values = {k: joints.get_value(js[k]) for k in keys}
        want = V.place(plan, values)
        for i, s, d in V.stations(sp):
            k = V.key(i, s, "roll")
            at = T @ want[k] @ np.append(V.centre(d), 1.0)
            off = max(off, float(np.linalg.norm(np.array(js[k].motion.matrix_world.translation) - at[:3])))
            roll = max(roll, abs(joints.get_value(js[k])))
            high = max(high, abs(values[V.key(i, s, "travel")]))
        most = max(most, abs(values["steer"]))
    _check(most > math.radians(24) and high > 0.045 and roll > 3.9, "the wheels hardly moved")
    _check(off < 3e-4, f"a wheel stands {off * 1000:.2f} mm off its place")
    return (f"steered {math.degrees(most):.0f}°, wheels {high * 1000:.0f} mm up and down, rolled {roll:.0f} rad, every wheel "
            f"in its place to {off * 1000:.2f} mm")


stop("vehicle_car", MOTION, "vehicles", "A car on its wheels",
     "The test car as on a test stand: all four wheels roll, the front wheels steer left and right (each with its own angle) "
     "and the steering wheel turns with them. The front left and the rear right wheel go up while the other two go down: in "
     "front the two arms per wheel swing, behind one arm per wheel. 4 Motion > Vehicles on their wheels has Forward, Steer "
     "and a slider per wheel; Forward drives it a real distance along its curve.",
     where=places.where("FRESING_PT_vehicles"), animation=CAR_ANIM, play=True, since="0.2.649", models=("car",),
     check=lambda scene: check_vehicle(scene, "Test car"), auto="clip", order=672)

stop("vehicle_truck", MOTION, "vehicles", "A truck on rigid axles",
     "The test truck the same way: each axle goes from wheel to wheel in one piece, so it tilts when one wheel goes up and the "
     "other down. The front wheels steer at their kingpins, the track rod between them; at the back two tyres on each side "
     "roll as one wheel.",
     where=places.where("FRESING_PT_vehicles"), animation=TRUCK_ANIM, play=True, since="0.2.649", models=("truck",),
     check=lambda scene: check_vehicle(scene, "Test truck"), auto="clip", order=674)
