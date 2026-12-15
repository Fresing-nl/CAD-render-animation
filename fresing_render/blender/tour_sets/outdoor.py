"""Test tour set "outdoor": the ground round the crane – its build and its stops.

Task 0627b (one file per set, task 0585d3): the Surroundings maker's Outdoor tab – a terrain made round the test crane,
hills kept flat round it, its concrete pad, gravel / grass / sand painted, one raise stroke
(``maker_terrain.set_up_test``, shared with the PC check's maker.terrain). Task 0629b: the roads on it – a street
with kerbs and pavements, a side street joined to it at a slant, a country road over the mound
(``maker_roads.set_up_test``, shared with the PC check's scene.roads). ``order=`` puts the set and its stops at their
place in the tour (after the floor plan's set)."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("outdoor", "The ground round the crane", "test_crane_a.step", added="0.2.474", changed="0.2.474", order=497)
def build_outdoor(b: Build):
    """Task 0627b: a 120 m terrain at 0.5 m round the test crane – hills, the crane level on its concrete pad, painted
    patches of gravel, grass and sand, one raised mound – seen from a camera high on one side."""
    import numpy as np

    from .. import cameras, maker_roads, maker_terrain
    t = maker_terrain.set_up_test(b.scene)
    maker_roads.set_up_test(b.scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    pts = np.array([(cx - 30.0, cy - 30.0, 0.0), (cx + 30.0, cy + 30.0, 0.0), (cx - 30.0, cy + 30.0, 6.0),
                    (cx + 30.0, cy - 30.0, 6.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour terrain", points=pts)
    _shot(b, "@outdoor_terrain")
    # task 0629b: the T-junction south of the crane, from above its corner
    p = maker_roads._rel(t, ((-22.0, -38.0), (22.0, -38.0), (-22.0, -14.0), (22.0, -14.0)))
    z = float(np.mean(t.height_fine(np.array([q[0] for q in p]), np.array([q[1] for q in p]))))
    pts = np.array([(x, y, z) for x, y in p] + [(p[0][0], p[0][1], z + 2.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour roads", points=pts)
    _shot(b, "@roads")


def _check_outdoor(scene):
    from .. import maker_terrain
    return maker_terrain.check_text(scene)


def _check_roads(scene):
    from .. import maker_roads
    return maker_roads.check_text(scene)


stop("outdoor_terrain", LOOK, "outdoor", "The ground round the crane",
     "The test crane stands level on a grey concrete pad in a green landscape of soft hills, about 120 m across. "
     "Patches of gravel, grass and sand are painted on it with ragged edges, and one mound is raised beside the crane; "
     "the roads of the next stop run past it. "
     "Open Fresing > Surroundings maker…, Outdoor: Ground area says 128 × 128 m · 0.5 m; Raise, Lower, Smooth and "
     "Flatten shape it where you drag in the window's view; Paint with Gravel paints it; View: Map shows the ground "
     "kinds in colour with height lines.", where="Fresing > Surroundings maker… (Outdoor)",
     since="0.2.474", changed="next", check=_check_outdoor, order=296)

stop("roads", LOOK, "outdoor", "Roads on the ground",
     "Seen from above a corner: a grey street with kerbs and light pavements on both sides runs past the crane, a white "
     "dashed line down its middle. A side street joins it from the south at a slant – its kerbs and pavements turn "
     "onto the street's edge, the street's own carriageway runs on unbroken, its kerb and centre line open only "
     "where the side street comes in. No green ground shows through either road or between them. Further off a "
     "country road with white edge lines crosses the raised mound.",
     where="Fresing > Surroundings maker… (Outdoor)", since="next", check=_check_roads, order=296.5)
