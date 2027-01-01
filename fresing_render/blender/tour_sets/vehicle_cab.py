"""Test tour set "vehicle_cab": a truck's cab moves on its own springs (task 0886) – its build and its stop.

One of the app's tractors drives over a speed bump, round a bend, brakes hard, stands with its engine idling and tilts its cab. ``set_up`` and
``check_cab`` are shared with the PC check, the tests and the owner's clip."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set
from .trailers import _animation, _vehicle, boxes, mesh
from .vehicle_ride import side_camera

ANIM, TRUCK = "Truck: cab on its springs", "Test tractor"
BUMP = (22.0, 4.6, 0.07)                # m: where the speed bump begins, how long, how high
RUN, BEND, EASE, STRAIGHT = 40.0, 40.0, 14.0, 26.0      # straight on, then a bend to the left with this radius, then straight on
WAIT = 2.0                              # s it stands before the cab tilts


def way() -> list:
    """East over the bump, a bend to the left the wheels are turned into within ``EASE`` metres, then north."""
    n, turn, x, y, out = 300, 0.0, RUN, 0.0, []
    step = (math.pi / 2 * BEND + EASE) / n
    for i in range(n):
        at = (i + .5) * step
        turn += min(at / EASE, 1.0, (n * step - at) / EASE) / BEND * step
        x, y = x + math.cos(turn) * step, y + math.sin(turn) * step
        if i % 30 == 29:
            out.append((x, y))
    return [(0.0, 0.0), (RUN * .4, 0.0), (RUN * .8, 0.0), (RUN, 0.0), *out, (x, y + 10.0), (x, y + STRAIGHT)]


def road(scene) -> None:
    mesh(scene, "Test yard", [(x, y, 0.0) for x in (-40.0, 110.0) for y in (-45.0, 120.0)], [(0, 2, 3, 1)], (0.085, 0.09, 0.095))
    x0, long, high = BUMP
    n = 16
    top = [(x0 + long * i / n, high * math.sin(math.pi * i / n) ** 2 + 1e-3) for i in range(n + 1)]
    mesh(scene, "Test speed bump", [(x, y, z) for y in (-3.5, 3.5) for x, z in top], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], (0.75, 0.55, 0.03))
    boxes(scene, "Test road edges", [(RUN / 2 - 10.0, s * 3.6, 0.002, RUN + 20.0, 0.14, 0.002) for s in (-1,)] + [(way()[-1][0] + 3.6, way()[-1][1] - STRAIGHT / 2, 0.002, 0.14, STRAIGHT + 12.0, 0.002)], (0.75, 0.75, 0.72))


def set_up(scene, design: str = "truck_long_round", idle: float = 1.0, tilts: bool = True):
    """The tractor, its way and its steps. -> (the animation, the vehicle on its wheels)."""
    from .. import drive, vehicle_cab, vehicle_combos as VC, vehicle_presets as VP
    road(scene)
    a = _animation(scene, ANIM)
    truck = _vehicle(scene, "truck", (0.0, 0.0), design=design)
    truck.name = TRUCK
    _update()
    rig = VC.ready(scene, truck)
    VP.set_dec(rig, 5.0)
    VP.set_acc(rig, 1.6)
    vehicle_cab.set_idle(rig, idle)
    item = drive.add(scene, truck, way(), 0.0, kind="truck")
    item.speed = 8.0
    b = drive.add_step(scene, item)[1]
    if tilts:
        for k, _name in enumerate(vehicle_cab.add_steps(scene, rig)):
            a.blocks[len(a.blocks) - 1 - k].start += WAIT
    b.start = 0.0
    return a, rig


@tour_set("vehicle_cab", "A truck's cab on its springs", added="0.2.756", order=271)
def build_vehicle_cab(b: Build):
    _look("PRODUCT")
    a, _rig = set_up(b.scene)
    _update()
    x, y = way()[-1]
    side_camera(b, "Test cab view", (x + 19.0, y - 2.0, 3.6), (x - 4.0, y - 9.0, 1.4))
    a.start_shot = _shot(b, "@vehicle_cab").name


def values(scene, rig, frames) -> dict:
    """{joint key: its value at these frames} of the cab's joints, read from the built keys."""
    from .. import vehicle_rig as VR
    out = {}
    for k, j in VR.joints_of(scene, rig).items():
        if k.startswith("cab."):
            act = j.motion.animation_data.action if j.motion.animation_data is not None else None
            cv = next((c for s in act.layers[0].strips for bag in s.channelbags for c in bag.fcurves if c.data_path == '["fr_value"]'), None) if act is not None else None
            out[k] = [cv.evaluate(f) if cv is not None else 0.0 for f in frames]
    return out


def check_cab(scene, name: str = TRUCK) -> str:
    """The built animation: the cab bobs, nods, leans and tilts, and its springs end where the cab is."""
    import numpy as np

    from .. import vehicle_rig as VR, vehicles
    rig = next((r for r in VR.rigs(scene) if r.top is not None and r.top.name.startswith(name)), None)
    _check(rig is not None and VR.is_made(rig), f"'{name}' is not set up")
    v = {k: np.array(q) for k, q in values(scene, rig, range(1, scene.frame_end + 1)).items()}
    up, nod, lean = (np.ptp(v[k]) for k in ("cab.up", "cab.nod", "cab.lean"))
    _check(up > .012 and nod > math.radians(.6) and lean > math.radians(.4), f"the cab moves {1000 * up:.0f} mm, nods {math.degrees(nod):.1f}° and leans {math.degrees(lean):.1f}° only")
    tilt = math.degrees(v["cab.tilt"].max()) if "cab.tilt" in v else 0.0
    _check(tilt > 40.0, f"the cab tilts {tilt:.0f}° only")
    links = next(o for o in vehicles._own_objects(rig.top) if o.get(vehicles.PART) == "cab_links")
    _check("FR cab links" in links.modifiers, "its springs do not follow the cab")
    return f"the cab bobs {1000 * up:.0f} mm, nods {math.degrees(nod):.1f}° and leans {math.degrees(lean):.1f}° in all, then tilts {tilt:.0f}°"


stop("vehicle_cab", MOTION, "vehicle_cab", "A truck's cab on its springs",
     "Press Build & play. The tractor drives over a speed bump, round a bend and brakes hard: its cab bobs, leans and nods on springs of its own. "
     "It stands with its engine idling – cab and mirrors shake a little –, then the front hatch opens and the cab tilts forward. Under "
     "4 Motion > Vehicles on their wheels, change Cab: Soft – Firm or Engine idles, then press Build & play again to see it.",
     where=places.where("FRESING_PT_vehicles"), animation=ANIM, play=True, since="0.2.756", models=(), check=check_cab, auto="clip", order=684)
