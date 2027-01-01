"""Test tour set "sea_edge": wet edges and foam (task 0864a) – its build and its stop: a davit on a pile in the sea lowers
a crate into the water and lifts it out again (``blender/water_edge_example.py``, shared with the PC check)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _check, _look, _shot, _update, stop, tour_set


@tour_set("sea_edge", "Wet edges and foam", "test_float.step", added="0.2.756", order=236)
def build_sea_edge(b: Build):
    from .. import float_example as X, water_edge_example as W
    sc = b.scene
    _look("PRODUCT")
    a = W.set_up(sc, film=True)["animation"]
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    X.camera(sc, "Tour: the wet edge", eye=(5.0, -3.0, 2.2), at=(0.2, 2.6, 1.0), lens=35.0)
    _update()
    a.start_shot = _shot(b, "@sea_edge").name


def _check_sea_edge(scene):
    from .. import water_edge_example as W
    bad = W.test_errors(scene)
    _check(not bad, "; ".join(bad))
    return "the pile and the crate are wet, the crate comes out dripping"


stop("sea_edge", MOTION, "sea_edge", "Wet edges and foam",
     "A crate is lowered into a rough sea and lifted out again. The pile is dark and wet just above the water, and the waves "
     "run up and down it. While the crate is in the water a torn lace of foam lies round it; when it comes out it shines and "
     "is dark, and it slowly dries. The slim pile has no ring of foam.",
     where=places.where("FRESING_PT_scene") + " > Background & surroundings > Wet edges and foam", since="0.2.756",
     animation="In and out of the sea", play=True, check=_check_sea_edge, auto="clip", order=695)
