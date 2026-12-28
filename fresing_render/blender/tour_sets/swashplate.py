"""Test tour set "swashplate": a helicopter's rotor head set up from five clicks (task 0857g)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("swashplate", "A swashplate", "test_swashplate.step", added="0.2.699", order=118, quality="normal")
def build_swashplate(b: Build):
    from mathutils import Vector

    from .. import swashplate as SW
    _look("PRODUCT")
    a = SW.set_up_test(b.scene)
    _update()
    _surround(b, "FACTORY")
    cam = _camera(b, "ISO", "Tour view", lens=50.0)
    look, at = Vector((0.0, 0.0, 0.55)), Vector((1.6, -2.3, 1.15))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    a.start_shot = _shot(b, "@swashplate").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_swashplate(scene):
    from .. import loops_examples, swashplate as SW
    item = SW.active(scene)
    _check(item is not None and not SW.problem(scene, item), "the swashplate is not set up")
    worst, blades = 0.0, []
    last = max(2, scene.frame_end)
    for k in range(13):
        scene.frame_set(1 + round(k * (last - 1) / 12))
        _update()
        got = loops_examples.test_swash_errors(scene)
        worst = max(worst, got["worst"])
        blades += got["blades"]
    _check(max(blades) - min(blades) > 15, "the blades hardly turn")
    _check(worst < 0.05, f"a link is {worst:.3f} mm off")
    return f"four blades turn {min(blades):.0f}° to {max(blades):.0f}°, every link to {worst:.4f} mm"


stop("swashplate", MOTION, "swashplate", "A swashplate from five clicks",
     "Press Build & play. The rotor turns, the two rings under it go up and tilt, and the pitch links turn every blade up and down "
     "as it goes round. Housing, mast, both rings and one blade were clicked; the links, cylinders and other blades were found. "
     "4 Motion > Swashplates has its four sliders: a slider stops where the first link or cylinder reaches no further.",
     where=places.where("FRESING_PT_swashplates"), animation="Collective and cyclic", play=True, since="0.2.699",
     check=_check_swashplate, auto="clip", order=506)
