"""Test tour set "carried": Carries material (task 0898b) – its build and its stops.

An invented excavator digs and loads a dumper, which drives off and tips; beside them a mixer pours concrete into a formwork
(test_earthworks.step, tools/make_test_earthworks.py; ``carried_example.set_up_test``, shared with the PC check's motion.carried)."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("carried", "Carries material", "test_earthworks.step", added="next", order=618.5)
def build_carried(b: Build):
    """The machines' joints, five parts that carry material, wet sand under them, the film."""
    from .. import carried_example, joints
    sc = b.scene
    carried_example.set_up_test(sc)
    _update()
    cam = _camera(b, "ISO", "Tour view")
    carried_example.camera_at(cam)
    shot = _shot(b, "Tour: carries material")
    a = sc.fresing.animations[carried_example.ANIMATION]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    joints.set_value(sc.fresing.joints["Tip"], math.radians(30.0))
    _update()
    _shot(b, "@carried_hand")
    joints.set_value(sc.fresing.joints["Tip"], 0.0)
    _update()


def _check_film(scene):
    from .. import carried_example
    got = carried_example.result(scene)
    said = carried_example.wrong(got)
    _check(not said, said)
    return carried_example.words(got)


def _check_hand(scene):
    from .. import carried, soil
    soil.refresh(scene)
    got = carried.state(scene)
    _check(got["in"]["BED"] > 0.3, f"only {got['in']['BED']:.2f} m³ lies in the bed")
    _check(got["lost"] < 1e-4, f"{got['lost']:.4f} m³ of material was lost")
    return f"{got['in']['BED']:.2f} m³ in the tipped bed behind its shut tailgate"


stop("carried", MOTION, "carried", "Carries material: dig, load, tip and pour",
     "Press Build & play. The excavator's bucket comes up full and lets go over the dumper's bed; the dumper drives off, tips, its "
     "tailgate opens and the sand runs out into a heap. Beside it the mixer's drum turns and concrete runs down the chute into the "
     "formwork. A bar in the panel counts the pictures that are worked out; then the film jumps to any moment at once.",
     where=places.where("FRESING_PT_carried"), animation="Dig, load, tip and pour", play=True, since="next", check=_check_film,
     order=989.6)

stop("carried_hand", MOTION, "carried", "Carries material: tip it by hand",
     "Nothing is built here. The bed stands tipped with its tailgate shut: the sand slid down against it. Open 4 Motion > Joints, "
     "pick Tailgate and drag its slider: it opens and the sand runs out. Ctrl+Z puts it back; Fill again fills every part anew.",
     where=places.where("FRESING_PT_carried"), since="next", check=_check_hand, order=989.7)
