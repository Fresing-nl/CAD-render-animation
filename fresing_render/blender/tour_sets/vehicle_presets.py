"""Test tour set "vehicle_presets" (task 0847b): the test truck set up by the app's own preset, and an all-terrain crane ready for the
road, then on site with crab steering.

The crane is a still picture; the same crane driving: ``crane_arrival.py``."""

from __future__ import annotations

import math
import os

from ...core import places
from ..tour import Build, DATA, MOTION, _camera, _check, _look, _points_of, _shot, _update, \
    name_models, stop, tour_set
from .vehicles import BESIDE, animate_scene, check_vehicle

CRANE = "AT-40"
TRUCK_ANIM = "Truck from a preset"
CRAB = 15.0                       # degrees


@tour_set("vehicle_presets", "Vehicle presets, a crane on the road", "test_truck.step", added="0.2.682", changed="0.2.753", order=269)
def build_vehicle_presets(b: Build):
    import bpy

    from .. import build, lifting, vehicle_presets as VP, vehicle_rig as VR
    sc = b.scene
    _look("PRODUCT")
    truck = build.model_roots(sc)[0]
    name_models(truck=truck)
    rig = use_brought(sc, truck, "Test truck")
    rig.name = "Preset truck"
    _camera(b, "ISO", "Preset truck view", points=_points_of(truck))
    animate_scene(sc, rig, TRUCK_ANIM, _shot(b, "@vehicle_preset").name)
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", CRANE), location=(-4.0, -BESIDE - 4.0, 0.0), heading=0.0)
    name_models(crane=crane.root)
    _update()
    rig = VP.ready(sc, crane)
    VP.set_mode(sc, rig, VP.SITE)
    rig = VR.of_top(sc, lifting.active_crane(sc).root)
    _camera(b, "ISO", "Crane on the road view", points=_points_of(rig.top))
    pose_crane(sc, rig)
    _shot(b, "@crane_road")


def use_brought(scene, root, name: str):
    """One of the app's own presets on a model, as the menu does (also the PC check's)."""
    from .. import vehicle_presets as VP
    path = next(p for n, p, w in VP.presets() if n == name and w == "Fresing Render")
    lk = VP.look(root, VP.load(path))
    _check(lk.match.sure and not lk.match.gone, f"the preset '{name}' does not know its own model")
    rig, notes = VP.use(scene, lk)
    _check(not notes, "; ".join(notes))
    return rig


def pose_crane(scene, rig) -> None:
    """All wheels ``CRAB`` degrees the same way."""
    from .. import joints, vehicle_rig as VR
    joints.set_value(VR.joint(scene, rig, "crab"), math.radians(CRAB))
    _update()


def check_crane(scene) -> str:
    """The crane lies ready for the road, and all its wheels point the same way, by the crab angle."""
    import numpy as np

    from .. import hook_tie, joints, lifting, vehicle_presets as VP, vehicle_rig as VR
    rig = next((r for r in VR.rigs(scene) if VP.crane_of(scene, r.top) is not None), None)
    _check(rig is not None and VR.is_made(rig), "the crane is not on its wheels")
    crane = VP.crane_of(scene, rig.top)
    vals, tied = lifting.values(scene, crane), hook_tie.values(scene, crane)
    away = max(abs(v - tied.get(k, 0.0)) for k, v in vals.items())
    _check(away < 1e-3 and hook_tie.is_tied(scene, crane), "the crane is not in its travel pose: legs in, boom down, hook tied")
    F = np.array(rig.top.matrix_world, float)[:3, :3] @ np.array(VR.frame(rig), float)[:3, :3]
    js = VR.joints_of(scene, rig)
    v, off = joints.get_value(js["crab"]), 0.0
    for key, j in js.items():
        if key.endswith(".roll"):
            ax = F.T @ np.array(j.motion.matrix_world.to_3x3(), float)[:, 2]
            off = max(off, abs(math.remainder(math.atan2(-ax[0], ax[1]) - v, math.pi)))
    _check(abs(v - math.radians(CRAB)) < 1e-4, f"the wheels stand {math.degrees(v):.1f}° to the side")
    _check(off < 1e-3, f"a wheel stands {math.degrees(off):.2f}° off the crab angle")
    return f"{VR.look_like(rig)}, all wheels {math.degrees(v):.0f}° the same way, to {math.degrees(off):.2f}°"


stop("vehicle_preset", MOTION, "vehicle_presets", "A truck set up by a preset",
     "The test truck on its wheels with one click: Use a preset in 4 Motion > Vehicles on their wheels, then 'Test truck'. The app "
     "found its parts by their names and sizes. It rolls, steers and goes over its springs' travel as one set up by hand; Save as "
     "preset… keeps a set-up of your own.",
     where=places.where("FRESING_PT_vehicles"), animation=TRUCK_ANIM, play=True, since="0.2.682", models=("truck",),
     check=lambda scene: check_vehicle(scene, "Preset truck"), auto="clip", order=677)

stop("crane_road", MOTION, "vehicle_presets", "A crane ready for the road",
     "Ready for the road put the AT-40's legs in, its boom down on the rest and its hook on a sling at the bumper, and its six wheels roll. Here it is set to On site: "
     "every axle steers, and it crabs – all wheels stand 15° the same way. Move Forward in 4 Motion > Vehicles on their wheels: the crane "
     "goes slantwise without turning. Back to start puts it back.",
     where=places.where("FRESING_PT_lifting_equipment"), since="0.2.682", changed="0.2.753", shot="@crane_road", models=("crane",),
     check=check_crane, order=679)
