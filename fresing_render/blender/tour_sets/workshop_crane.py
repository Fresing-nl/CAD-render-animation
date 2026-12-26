"""Test tour set "workshop_crane": Overhead crane – its build and its stop.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (ALL, Build, MOTION, _animation, _camera, _check, _joint_step, _shot, _studio, _update, stop,
                    tour_set)

OVERHEAD_ANIM = "Lift and move"          # task 0617: the overhead crane's lead motion as an animation
SWING_ANIM = "The load swings"           # task 0803c: the bridge runs and stops, the hook swings on


@tour_set("workshop_crane", "Overhead crane", "test_mill.step", added="0.2.465", changed="0.2.686", order=645)
def build_workshop_crane(b: Build):
    """Task 0617: an overhead crane made by the app (``workshop_crane.set_up_example``: 10 t, double girder, 8 m
    span, on its own columns) over the test mill, its lead motion "Lift and move", and an animation that plays it. Task 0803c: its load swings (Lively), and a second
    animation in which the bridge runs over the mill and stops."""
    from .. import lead_motions, workshop_crane
    root, lm, pick, place = workshop_crane.set_up_example(b.scene)
    _studio(b)
    _camera(b, "ISO", "Tour view", lens=35.0)
    shot = _shot(b, "@overhead_crane")
    a = _animation(b, OVERHEAD_ANIM, shot.name)
    lead_motions.add_step(b.scene, a, lm, 0.0, 100.0, start=0.0, seconds=8.0, label="Lift and move")
    swing_film(b.scene, root, pick, place, _animation(b, SWING_ANIM, shot.name))


def swing_film(scene, root, pick, place, a) -> None:
    """The hook, 2.2 m up from beside the machine, goes over it with the bridge and stops; it swings on for 5 s. For the
    tour and the PC check."""
    from .. import joints, workshop_crane
    hoist, bridge = (workshop_crane.joint(scene, root, k) for k in ("hoist", "bridge"))
    hoist.swing = "LIVELY"
    _joint_step(a, hoist.name, 0.0, 1.5, joints.get_value(hoist) - 2.2, slide=True, label="Hook up")
    _joint_step(a, bridge.name, 1.5, 3.0, joints.get_value(bridge) + place.x - pick.x, slide=True, label="Bridge over")
    a.tail = 5.0


def _check_overhead_crane(scene):
    from ...core import workshop_crane as core
    from .. import joints, workshop_crane
    cranes = workshop_crane.cranes(scene)
    _check(len(cranes) == 1, f"{len(cranes)} overhead cranes in the project, not 1")
    root = cranes[0]
    c = workshop_crane.crane_of(root)
    lim = core.sizes(c).limits
    for key in ("bridge", "trolley", "hoist"):
        j = workshop_crane.joint(scene, root, key)
        _check(j is not None and j.kind == "SLIDE" and j.use_limits, f"the crane's {key} joint is missing or has no limits")
        v = joints.get_value(j)
        _check(lim[key][0] - 1e-4 <= v <= lim[key][1] + 1e-4, f"the {key} joint is at {v:.2f} m, outside its limits")
    lm = scene.fresing.lead_motions.get(workshop_crane.LIFT_AND_MOVE)
    _check(lm is not None, f"no lead motion '{workshop_crane.LIFT_AND_MOVE}'")
    a = scene.fresing.animations.get(OVERHEAD_ANIM)
    _check(a is not None and any(blk.kind == "LEAD" for blk in a.blocks), f"no animation '{OVERHEAD_ANIM}' with a "
           "Lead motion step")
    track = []
    for f in (scene.frame_start, (scene.frame_start + scene.frame_end) // 2, scene.frame_end):
        scene.frame_set(f)
        _update()
        p = workshop_crane.hook_point(scene, root)
        low, axis = workshop_crane.rope_reach(root)
        _check(abs(low - axis) < 0.003, f"at frame {f} the rope ends {abs(low - axis) * 1000:.0f} mm from the hook "
               "block's sheaves")
        track.append(p)
    way = (track[-1] - track[0]).length
    _check(way > 3.0, f"the hook moved only {way:.2f} m from the first to the last frame")
    _check(track[1].z > max(track[0].z, track[-1].z) + 1.0, "the hook does not travel high between pick and place")
    n = core.triangles(c)
    return (f"{c.span:g} m span, {core.capacity_text(c.capacity_t)}, {c.girders} girders; the hook travels {way:.1f} m "
            f"and {track[1].z - track[0].z:.1f} m up on the way; rope on the block at 3 frames; {n} triangles")


stop("overhead_crane", MOTION, "workshop_crane", "Overhead crane",
     "A yellow 10 t overhead crane on its own columns stands over the mill: two box girders on end carriages with "
     "wheels on the runway rails, a trolley with its rope drum, motor and gearbox, four falls of rope down to the "
     "hook block, a pendant, red end stops, the plate '10 t'. Playing: the hook goes up beside the mill, the bridge "
     "and the trolley take it over the machine, it comes down on the other side – the rope always reaches the block. "
     "On the top bar, Lead motions > Lift and move is the same as one slider; the crane's three joints are in "
     "4 Motion > Joints (bridge, trolley, hoist – each stops at its end).",
     where="Top bar > Lead motions > Lift and move; 4 Motion > Joints", since="0.2.465", animation=OVERHEAD_ANIM,
     play=True, check=_check_overhead_crane, auto="clip", models=ALL, order=1045)


def _check_load_swings(scene):
    import math

    import numpy as np

    from .. import swing, workshop_crane
    _check(len(swing.LAST) == 1, f"{len(swing.LAST)} loads swing in this film, not 1")
    angle = np.degrees(swing.LAST[0]["angle"])
    _check(2.0 < angle.max() < 8.5, f"the load swings out by {angle.max():.1f} deg, not by 2 to 8")
    root = workshop_crane.cranes(scene)[0]
    hook = workshop_crane.objects(root)["hook"]
    f = int(np.argmax(angle)) + 1
    scene.frame_set(f)
    _update()
    lean = math.degrees(math.acos(min(1.0, abs(hook.matrix_world.to_3x3().col[2].normalized().z))))
    _check(abs(lean - angle[f - 1]) < 0.1, f"at frame {f} the hook block leans {lean:.1f} deg, not {angle[f - 1]:.1f}")
    low, axis = workshop_crane.rope_reach(root)
    _check(abs(low - axis) < 0.003, f"at frame {f} the leaning rope ends {abs(low - axis) * 1000:.0f} mm from the hook "
           "block's sheaves")
    return f"the hook swings out by {angle.max():.1f} deg, {angle[-1]:.1f} deg at the end; the rope leans with it"


stop("load_swings", MOTION, "workshop_crane", "Loads that swing",
     "Playing: the hook goes up, the bridge of the overhead crane runs over the mill and stops – and the hook with its "
     "four falls of rope swings on, less and less, the rope always on the block's sheaves. It is set to Lively: in 4 "
     "Motion > Joints pick the crane's hoist joint and unfold 'Set-up: what moves, axis, type' – Load swings has None, "
     "Calm and Lively. Pick another one, press Build & play and compare.",
     where="4 Motion > Joints > (hoist) > Set-up > Load swings", since="0.2.686", animation=SWING_ANIM, play=True,
     check=_check_load_swings, auto="clip", models=ALL, order=1046)
