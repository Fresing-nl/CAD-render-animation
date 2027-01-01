"""Test tour set "crane_arrival" (task 0847f): the AT-40 drives in and sets itself up – made by its button's own function. ``set_up`` and
``check_arrival`` are shared with the PC check's motion.crane_arrival, the guide's picture and the clip."""

from __future__ import annotations

import math
import os

from ...core import places
from ..tour import Build, DATA, MOTION, _check, _look, _shot, _update, name_models, stop, tour_set

CRANE = "AT-40"


def set_up(scene, name: str = CRANE, far: float = 12.0):
    """The crane placed and its arrival made: (crane, what ``crane_arrival.make`` gives)."""
    import bpy

    from .. import crane_arrival, lifting
    crane = lifting.place(bpy.context, os.path.join(DATA, "lifting", name), location=(0.0, 0.0, 0.0), heading=0.0)
    _update()
    got = crane_arrival.make(scene, crane, side="LEFT", far=far, how="Working")
    return lifting.crane_named(scene, name), got


@tour_set("crane_arrival", "A crane drives onto site", added="0.2.753", order=269.5)
def build_crane_arrival(b: Build):
    from .vehicle_ride import side_camera
    sc = b.scene
    _look("PRODUCT")
    crane, got = set_up(sc)
    name_models(crane=crane.root)
    _update()
    side_camera(b, "Crane arrives view", (22.0, -34.0, 9.0), (-6.0, 6.0, 6.0), lens=24.0)
    got["anim"].start_shot = _shot(b, "@crane_arrival").name


def check_arrival(scene, name: str = CRANE) -> str:
    """The built animation: it comes on its wheels with its legs in, its hook tied, ends where it stood, and then its legs, jacks, hook and boom
    come in turn; no wheel stands off the ground while it drives."""
    import numpy as np

    from .. import animation, crane_arrival, drive, hook_tie, lifting, vehicle_rig as VR
    crane = lifting.crane_named(scene, name)
    a = crane_arrival.find(scene, crane)
    _check(a is not None and animation.has_keys(scene), "the arrival is not built")
    by = {b.name: b for b in a.blocks}
    item = drive.get(scene, by["Drives in"].drive)
    home = drive.home_place(scene, item, crane.root)
    keep, away, seen, tie = scene.frame_current, [], [], hook_tie.JOINT
    held = ("Hoist", tie)

    def still(now):
        return max(v for k, v in now.items() if k not in held)

    def at(seconds):
        scene.frame_set(animation.frame_of(a, seconds))
        W = np.array(crane.root.matrix_world, float) @ np.linalg.inv(drive.standing(item, np.array(crane.root.matrix_world, float)))
        away.append(math.dist(W[:2, 3], home[:2]))
        return {k: abs(v) for k, v in lifting.values(scene, crane).items()}
    try:
        first = at(0.0)
        _check(still(first) < 1e-3, "it does not start with its legs in and its boom down")
        _check(first.get(tie, 0.0) > 99.9, "its hook is not tied to the bumper while it drives")
        for word, joint in (("Drives in", ""), ("Legs out", "Outriggers"), ("Jacks down", "Jacks"), ("Hook let go", ""),
                            ("Boom up", "Luff"), ("Hook down", "Hoist")):
            b = by.get(word)
            _check(b is not None, f"the step '{word}' is missing")
            now = at(b.start + b.duration)
            if joint:
                _check(now[joint] > 1.0, f"'{word}' moves nothing")
                seen.append(word.lower())
            elif word == "Hook let go":
                _check(now[tie] < 1e-3 and now["Luff"] < 1e-3, "the boom goes up before its hook is let go")
                seen.append("its hook let go")
            else:
                _check(still(now) < 1e-3 and all(abs(now[k] - first[k]) < 1e-2 for k in held), "a leg, the boom or the hook moves while it drives")
                steer = VR.joints_of(scene, VR.of_top(scene, crane.root))["steer"]
    finally:
        scene.frame_set(keep)
    _check(away[0] > 15.0, f"it drives {away[0]:.1f} m only")
    _check(max(away[1:]) < 0.01, f"it ends {max(away[1:]) * 1000:.0f} mm from its place")
    turned = max((abs(math.degrees(q.co[1])) for fc in _curves(steer) for q in fc.keyframe_points), default=0.0)
    _check(turned > 8.0, f"its wheels steer {turned:.1f}° only")
    return (f"{away[0]:.0f} m away at the start, {max(away[1:]) * 1000:.0f} mm from its place at the end; its wheels steer {turned:.0f}°; then "
            + ", ".join(seen))


def _curves(joint):
    from .. import swing
    return [c for c in swing._curves(joint.motion) if not c.data_path.startswith("hide")]


stop("crane_arrival", MOTION, "crane_arrival", "A crane drives in and sets up",
     "Press Build & play. The AT-40 comes from its left, turns into its place – every axle steers – and stops where it stood. Then its "
     "legs come out, its jacks go down, its hook is let go from the bumper, the boom goes up and out and the hook comes down. One button made it: Drives in and sets "
     "up…. All of it is ordinary steps: make one longer in 6 Animation, or drag a dot of its path.",
     where=places.where("FRESING_PT_lifting_equipment"), animation="AT-40 drives in", play=True, since="0.2.753", models=("crane",),
     check=check_arrival, auto="clip", order=679.5)
