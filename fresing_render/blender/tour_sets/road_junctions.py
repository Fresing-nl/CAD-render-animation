"""Test tour set "road_junctions": a crossing and a roundabout – its build and its stop.

Task 0629d: on the test crane's terrain a country road drawn over a street (the crossing makes itself) and a second one
over it, that crossing made a roundabout (``maker_roads.set_up_junctions``, shared with the PC check's
scene.road_junctions). ``order=`` puts the set after the ground round the crane."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("road_junctions", "A crossing and a roundabout", "test_crane_a.step", added="next", order=497.5)
def build_road_junctions(b: Build):
    """Task 0629d: a street with a crossing and a roundabout south of the test crane, seen from above."""
    from .. import cameras, maker_roads, maker_terrain
    maker_terrain.set_up_test(b.scene)
    maker_roads.set_up_junctions(b.scene)
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour junctions", points=maker_roads.junction_view(b.scene))
    _shot(b, "@road_junctions")


def _check(scene):
    from .. import maker_roads
    return maker_roads.check_junctions(scene)


stop("road_junctions", LOOK, "road_junctions", "A crossing and a roundabout",
     "Seen from above: a grey street with kerbs and light pavements runs past the crane. On the left a country road crosses "
     "it: the kerbs go round all four corners and a white stop line lies before the crossing on each road, on the right-hand "
     "side. On the right the street and a second country road meet in a roundabout: a ring round a green island with a light "
     "rim, a small pointed island on each road and white blocks where traffic comes in. No step or line shows where a road "
     "meets them, and no grass shows through. Open the Surroundings maker, 6 Roads: click the roundabout in the view, drag "
     "its middle – both roads come along – or its edge for its size; Crossing on the page makes it a crossing again.",
     where="Fresing > Surroundings maker… (Outdoor) > 6 Roads", since="next", check=_check, order=296.85)
