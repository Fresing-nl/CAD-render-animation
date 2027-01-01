"""Test tour set "vehicle_tyres": tyres that squash and motion blur (task 0847e) – its build and its stop.

The invented test truck on soft tyres drives past the camera and brakes; its Drive step has the motion blur tick. ``set_up`` and
``check_tyres`` are the PC check's too (motion.vehicle_tyres)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, name_models, stop, tour_set
from .vehicle_ride import BESIDE, ROAD, ground, side_camera

ANIM = "Truck on soft tyres"


def set_up(scene, truck):
    """The truck on its wheels, soft tyres, its path, its animation with the tick."""
    from ...core import vehicle_tyres as T
    from .. import drive, ops_vehicle_rig as OPS, vehicle_tyres
    from .vehicle_ride import _drive
    rig = OPS.example(scene, truck)
    rig.name = "Test truck"
    vehicle_tyres.put(rig, T.SOFT)
    item = drive.add(scene, truck, [(-6.0, BESIDE), (10.0, BESIDE), (24.0, BESIDE)], 0.0, kind="truck")
    item.speed = 7.0
    a = _drive(scene, item, ANIM)
    a.blocks[-1].drive_blur = True
    return a


@tour_set("vehicle_tyres", "Tyres that squash", "test_truck.step", added="0.2.691", order=267)
def build_vehicle_tyres(b: Build):
    from .. import build
    sc = b.scene
    _look("PRODUCT")
    truck = build.model_roots(sc)[0]
    name_models(truck=truck)
    truck.location = (-6.0, BESIDE, 0.0)
    ground(sc)
    _update()
    a = set_up(sc, truck)
    side_camera(b, "Test tyres view", (15.5, -13.0, 1.0), (17.5, BESIDE, 0.75), 32.0)
    a.start_shot = _shot(b, "@vehicle_tyres").name


def check_tyres(scene) -> str:
    """The built animation, read from Blender: every tyre stands flat on the road, none in it, and the blur is on for the drive only."""
    import bpy
    import numpy as np

    from .. import vehicle_blur, vehicle_ride as RD, vehicle_rig as VR, vehicle_tyres as VT
    rig = VR.rigs(scene)[0]
    obs = VT.dressed(scene)
    _check(len(obs) == 6, f"{len(obs)} of the truck's 6 tyres squash")
    f0, ride = RD.LAST[rig.uid]
    low, flat, keep = [], [], scene.frame_current
    n = len(ride.place) - ride.tail
    try:
        for f in range(f0, f0 + n, max(n // 8, 1)):
            scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            for ob in obs:
                ev = ob.evaluated_get(dg)
                co = np.empty(3 * len(ev.data.vertices), np.float32)
                ev.data.vertices.foreach_get("co", co)
                W = np.array(ev.matrix_world, float)
                P = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
                low.append(1000.0 * (P[:, 2].min() - ROAD))
                flat.append(1000.0 * np.ptp(P[P[:, 2] < P[:, 2].min() + 0.004][:, 0]))
    finally:
        scene.frame_set(keep)
    _check(-4.0 < min(low) and max(low) < 6.0, f"the tyres stand {min(low):.1f} to {max(low):.1f} mm off the road")
    _check(min(flat) > 200.0, f"a tyre stands on {min(flat):.0f} mm only")
    ticked = vehicle_blur.frames(scene)
    _check(ticked == [[f0, f0 + n - 1]], f"motion blur is noted for the pictures {ticked}")
    return (f"6 tyres stand on flats of {min(flat):.0f} to {max(flat):.0f} mm, {min(low):.1f} to {max(low):.1f} mm from the road; motion "
            f"blur for the pictures {ticked[0][0]} to {ticked[0][1]}")


stop("vehicle_tyres", MOTION, "vehicle_tyres", "Soft tyres",
     "Press Build & play. The test truck drives past and brakes: each tyre stands on a flat, its walls bulge beside the ground, and the front "
     "tyres get flatter while it brakes. Press Round, Hard, Normal or Soft beside Tyres under 4 Motion > Vehicles on their wheels, "
     "then Build & play again. Its Drive step has Motion blur for this drive: Render image shows it, the 3D view does not.",
     where=places.where("FRESING_PT_vehicles"), animation=ANIM, play=True, since="0.2.691", models=("truck",),
     check=check_tyres, auto="clip", order=679)
