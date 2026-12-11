"""Test tour set "outdoor": the ground round the crane – its build and its stops.

Task 0627b (one file per set, task 0585d3): the Surroundings maker's Outdoor tab – a terrain made round the test crane,
hills kept flat round it, its concrete pad, gravel / grass / sand painted, one raise stroke
(``maker_terrain.set_up_test``, shared with the PC check's maker.terrain). ``order=`` puts the set and its stop at
their place in the tour (after the floor plan's set)."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("outdoor", "The ground round the crane", "test_crane_a.step", added="0.2.467", changed="0.2.467", order=497)
def build_outdoor(b: Build):
    """Task 0627b: a 120 m terrain at 0.5 m round the test crane – hills, the crane level on its concrete pad, painted
    patches of gravel, grass and sand, one raised mound – seen from a camera high on one side."""
    import numpy as np

    from .. import cameras, maker_terrain
    t = maker_terrain.set_up_test(b.scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    pts = np.array([(cx - 30.0, cy - 30.0, 0.0), (cx + 30.0, cy + 30.0, 0.0), (cx - 30.0, cy + 30.0, 6.0),
                    (cx + 30.0, cy - 30.0, 6.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour terrain", points=pts)
    _shot(b, "@outdoor_terrain")


def _check_outdoor(scene):
    from .. import maker_terrain
    got = maker_terrain.check_test(scene)
    return " · ".join(str(v) for v in got) if isinstance(got, (tuple, list)) else str(got)


stop("outdoor_terrain", LOOK, "outdoor", "The ground round the crane",
     "The test crane stands level on a grey concrete pad in a green landscape of soft hills, about 120 m across. "
     "Patches of gravel, grass and sand are painted on it with ragged edges, and one mound is raised beside the crane. "
     "Open Fresing > Surroundings maker…, Outdoor: Ground area says 128 x 128 m · 0.5 m; Raise, Lower, Smooth and "
     "Flatten shape it where you drag in the window's view; Paint with Gravel paints it; View: Map shows the ground "
     "kinds in colour with height lines.", where="Fresing > Surroundings maker… (Outdoor)",
     since="0.2.467", check=_check_outdoor, order=296)
