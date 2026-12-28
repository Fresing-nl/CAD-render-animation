"""Test tour set "workshop_garage": a light crane under the roof of a garage – its build and its stop.

Task 0831b (one file per set, task 0585d3): a small room round the test mill, *Add crane* by its size and its *Lift and
move* (``maker_cranes.set_up_garage``, shared with the PC check's maker.small_cranes)."""

from __future__ import annotations

from ..tour import ALL, Build, MOTION, _animation, _check, _shot, stop, tour_set

GARAGE_ANIM = "Light crane at work"


@tour_set("workshop_garage", "Garage with a light crane", "test_mill.step", added="0.2.703", order=647)
def build_workshop_garage(b: Build):
    from .. import lead_motions, maker_cranes
    got = maker_cranes.set_up_garage(b.scene)
    b.scene.camera = maker_cranes.garage_camera(b.scene, "Tour garage crane")
    shot = _shot(b, "@maker_garage")
    a = _animation(b, GARAGE_ANIM, shot.name)
    lead_motions.add_step(b.scene, a, got["lead_motion"], 0.0, 100.0, start=0.0, seconds=8.0, label="Light crane")


def _check_garage(scene):
    from .. import maker_cranes
    a = scene.fresing.animations.get(GARAGE_ANIM)
    _check(a is not None and any(blk.kind == "LEAD" for blk in a.blocks),
           f"no animation '{GARAGE_ANIM}' with a Lead motion step")
    return maker_cranes.check_garage(scene)


stop("maker_garage", MOTION, "workshop_garage", "A light crane in a garage",
     "The test mill in a garage far too low for an overhead crane. A light crane hangs under the roof instead: two thin "
     "tracks along the walls, a slim bridge across them and a small chain hoist. Playing: the hook goes up and across, "
     "over the machine's table, its push-button pendant clear of the column. Open Fresing > Surroundings maker…, tab Workshop, More, step 6 Cranes and press Add crane: the app picks the "
     "crane by the room's size. The list beside it has a single track, both on their own frame, and a gantry on castors "
     "too. The line under the buttons says that the app does not check whether the roof can carry it.",
     where="Fresing > Surroundings maker… (Workshop, More, 6 Cranes)", since="0.2.703", animation=GARAGE_ANIM, at=0.5,
     play=True, check=_check_garage, auto="clip", models=ALL, order=1045.8)
