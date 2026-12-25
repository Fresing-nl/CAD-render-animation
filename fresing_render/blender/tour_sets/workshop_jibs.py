"""Test tour set "workshop_jibs": jib and gantry cranes in a workshop – its build and its stop.

Task 0626b (one file per set, task 0585d3): a made-up hall round the test mill with a pillar jib, a wall jib, a gantry and
a semi-gantry (``maker_cranes.set_up_kinds``, shared with the PC check's maker.jibs), all four at work at once."""

from __future__ import annotations

from ..tour import ALL, Build, MOTION, _animation, _check, _shot, _update, stop, tour_set

JIBS_ANIM = "Four cranes at work"


@tour_set("workshop_jibs", "Jib and gantry cranes", "test_mill.step", added="next", order=646)
def build_workshop_jibs(b: Build):
    from .. import lead_motions, maker_cranes
    got = maker_cranes.set_up_kinds(b.scene)
    b.scene.camera = maker_cranes.kinds_camera(b.scene, "Tour jibs and gantries")
    shot = _shot(b, "@maker_jibs")
    a = _animation(b, JIBS_ANIM, shot.name)
    for kind, name in maker_cranes.KIND_NAMES.items():
        lead_motions.add_step(b.scene, a, got[kind][1], 0.0, 100.0, start=0.0, seconds=8.0, label=name)


def _check_jibs(scene):
    from .. import maker_cranes, workshop_crane
    a = scene.fresing.animations.get(JIBS_ANIM)
    _check(a is not None and sum(blk.kind == "LEAD" for blk in a.blocks) == 4,
           f"no animation '{JIBS_ANIM}' with four Lead motion steps")
    was, track = scene.frame_current, {}
    for f in (scene.frame_start, scene.frame_end):
        scene.frame_set(f)
        _update()
        for cid, root in maker_cranes.roots(scene).items():
            track.setdefault(cid, []).append(workshop_crane.hook_point(scene, root).copy())
    scene.frame_set(was)
    _update()
    still = [k for k, (p, q) in track.items() if (q.xy - p.xy).length < 1.5]
    _check(not still, f"{len(still)} of the cranes do not move in the animation")
    return maker_cranes.check_kinds(scene)


stop("maker_jibs", MOTION, "workshop_jibs", "Jib and gantry cranes in your workshop",
     "A hall seen from under its roof, with four small cranes: an arm on a pillar beside the test mill, an arm on brackets "
     "on the wall to the right, a gantry crane on two floor rails farther on, and a semi-gantry along the back wall – one end on a "
     "beam on the wall, the other on a leg. Playing: all four lift at once, their hooks go up, across and down. Open "
     "Fresing > Surroundings maker…, tab Workshop, More, step 6 Cranes: pick a kind beside Add crane, press Add crane "
     "and click where it goes. With Pick you drag one over the floor or along its wall; the line under the buttons says "
     "what is in its way.",
     where="Fresing > Surroundings maker… (Workshop, More, 6 Cranes)", since="next", animation=JIBS_ANIM, at=0.5,
     play=True, check=_check_jibs, auto="clip", models=ALL, order=1045.7)
