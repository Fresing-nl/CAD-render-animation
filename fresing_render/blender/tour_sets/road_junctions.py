"""Test tour set "road_junctions": a crossing and a roundabout – its build and its stop.

Task 0629d: on the test crane's terrain a street drawn over a street (the crossing makes itself) and a third one over
it, that crossing made a roundabout, both as in the Netherlands (``maker_roads.set_up_junctions``, shared with the PC check's
scene.road_junctions). ``order=`` puts the set after the ground round the crane."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("road_junctions", "A crossing and a roundabout", "test_crane_a.step", added="0.2.653", changed="0.2.685", order=497.5)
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
     "Seen from above, as in the Netherlands: a street with red cycle lanes runs past the crane. On the left a second "
     "street crosses it: red cycle paths go round it and across each road, with small green islands at the corners, zebras "
     "and white shark teeth. On the right a roundabout: a flower bed, a paved strip for lorries, the ring, four green "
     "islands and a red cycle path right round, with road signs and lamps. No step or line shows where a road meets them. "
     "Open the Surroundings maker, 6 Roads: under Country pick United Kingdom – everything changes, traffic keeps left, "
     "dashed lines – and back. Click the roundabout in the view, drag its middle: its roads come along.",
     where="Fresing > Surroundings maker… (Outdoor) > 6 Roads", since="0.2.653", check=_check, order=296.85)
