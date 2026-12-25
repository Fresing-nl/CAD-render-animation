"""Test tour set "platforms": a gangway on six cylinders kept still at sea, a table on three (task 0857e)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

ANIM = "Still at sea"


@tour_set("platforms", "Platforms on cylinders", "test_platforms_a.step", added="0.2.671", order=117)
def build_platforms(b: Build):
    from mathutils import Vector

    from .. import platforms as PL
    a = PL.set_up_test(b.scene)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=40.0)
    look, at = Vector((0.6, 0.0, 1.5)), Vector((12.5, -20.0, 7.5))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a.start_shot = _shot(b, "@platform").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_platform(scene):
    from .. import platforms as PL
    its = list(PL.platforms(scene))
    _check(len(its) == 2 and not any(PL.problem(scene, i) for i in its), "the two platforms are not set up")
    said = [t for i in its for t in PL.film_words(i)[0]]
    _check(not said, "; ".join(said[:2]))
    got = PL.test_check(scene)
    _check(got["ball"] < 0.01, f"a ball is {got['ball']:.3f} mm out of its socket")
    _check(got["still"] < 0.05, f"the platform moves {got['still']:.3f} mm up and down")
    _check(got["ship"] > 100, f"the ship moved only {got['ship']:.0f} mm")
    return f"ship moves {got['ship']:.0f} mm, platform {got['still']:.3f} mm, balls in their sockets to {got['ball']:.4f} mm"


stop("platform", MOTION, "platforms", "A gangway kept still at sea",
     "Press Build & play. The boat rolls in a rough sea. The gangway platform stays level at its height, and its six cylinders work "
     "all the time to keep it there. The table beside it stands on three cylinders: it goes up and tilts all round, and moves "
     "with the boat. 4 Motion > Platforms on cylinders has their sliders and says how much stroke is left.",
     where=places.where("FRESING_PT_platforms"), animation=ANIM, play=True, since="0.2.671", check=_check_platform,
     auto="clip", order=497)
