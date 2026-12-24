"""Test tour set "groundcables": cables from the ground into the ground (task 0870b) – its build and its stop.

The invented machine with five lanes (tools/make_test_ground_cables.py) takes up five cables, carries them over its wheels and lays
them through one guide, over a bend with a change of depth (``ground_cable_example.set_up_test``, shared with the PC check's
motion.ground_cables)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("groundcables", "Cables from the ground into the ground", "test_ground_cables.step", added="next", order=268)
def build_groundcables(b: Build):
    from mathutils import Vector

    from .. import build, ground_cable_example as EX
    got = EX.set_up_test(b.scene, build.model_roots(b.scene)[0])
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=32.0)
    look, at = Vector((14.0, 2.0, 1.0)), Vector((22.0, -27.0, 11.0))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a = got["animation"]
    a.start_shot = _shot(b, "@ground_cables").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_ground_cables(scene):
    from .. import ground_cable_example as EX, paths_ground as PG
    its = [it for lay in PG.lays(scene) for it in PG.cables_of(scene, lay)]
    _check(len(its) == 5, f"{len(its)} cables go into the ground, expected 5")
    bad = [f"{it.name}: {it.problem}" for it in its if it.problem]
    _check(not bad, "; ".join(bad[:2]))
    got = EX.test_check(scene)
    _check(got["still"] < 0.02, f"a cable on the ground or in its slot moves {got['still'] * 1000:.0f} mm: it must lie still")
    _check(got["drawn"] < 0.002, f"a cable is drawn {got['drawn'] * 1000:.1f} mm beside its line")
    _check(0.7 < got["deep"] < 1.3, f"the deepest cable lies {got['deep']:.2f} m under the ground, expected 0.7 – 1.3 m")
    _check(got["went"] > 30.0, f"only {got['went']:.1f} m of cable were laid")
    return (f"5 cables, {got['went']:.1f} m laid, at most {got['deep']:.2f} m deep, a laid cable moves {got['still'] * 1000:.1f} mm")


stop("ground_cables", MOTION, "groundcables", "Five cables from the ground into the ground",
     "Press Build & play. Five cables of three thicknesses lie on the beach before the machine. The machine drives under them: they "
     "come up over its two wheels and three quadrants, run together into one orange guide and go into the ground behind it, first "
     "deep, later less deep. A cable that lies on or in the ground does not move; only the wheels turn. 4 Motion > Cables and paths "
     "> From / into the ground has the depth and the order in the guide.",
     where=places.where("FRESING_PT_cables"), animation="Five cables into the ground", play=True, since="next",
     check=_check_ground_cables, auto="clip", order=677)
