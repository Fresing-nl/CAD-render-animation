"""Test tour set "water": a lake, a pond and a river on the ground round the crane – its build and its stops.

Task 0631d (one file per set, task 0585d3): a set of its own beside "outdoor", so the water's banks and channel do not
move that set's roads and plants. The water is ``maker_water.set_up_test``'s, the same as the PC check's scene.water."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("water", "Water on the ground", "test_crane_a.step", added="0.2.619", changed="0.2.685", order=497.5)
def build_water(b: Build):
    """The 120 m test terrain round the test crane with a lake in a dug hollow, a pond and a river, seen from high on
    one side, then close to the pond's edge."""
    import numpy as np

    from .. import cameras, maker_terrain, maker_water
    maker_terrain.set_up_test(b.scene)
    t = maker_water.set_up_test(b.scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    pts = np.array([(cx - 45.0, cy - 40.0, 0.0), (cx + 45.0, cy + 30.0, 0.0), (cx - 45.0, cy + 30.0, 4.0),
                    (cx + 45.0, cy - 40.0, 4.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour water", points=pts)
    _shot(b, "@water_bodies")
    px, py = cx - 30.0, cy - 30.0
    z = float(t.height(px, py - 8.0))
    near = np.array([(px - 9.0, py - 9.0, z), (px + 9.0, py + 4.0, z), (px - 9.0, py + 4.0, z + 1.0),
                     (px + 9.0, py - 9.0, z + 1.0)])
    cam = cameras.add_camera(b.scene, "HIGH", 45.0, "Tour water edge", points=near)
    cam.data.dof.use_dof = False                        # the whole edge sharp
    _shot(b, "@water_edge")


def _check_water(scene):
    from .. import maker_water
    return maker_water.check_text(scene)


stop("water_bodies", LOOK, "water", "A lake, a pond and a river",
     "The test crane on its pad with water round it: a lake in a hollow to the front right, a pond to the front left "
     "with banks dug round its outline, and a river crossing behind the crane, its water following the ground. The "
     "water has small waves. Open Fresing > Surroundings maker…, Outdoor, step 7 Water: it lists lake 1, pond 1 and "
     "river 1; Pond, River and Lake draw new ones, a click on a name shows its level, depth and width, and Ctrl+Z "
     "takes a change back. The message row at the bottom of the step warns in red that river 1 climbs a hill: the "
     "test river is drawn over one on purpose, so the warning can be seen.", where="Fresing > Surroundings maker… (Outdoor > 7 Water)", since="0.2.619",
     check=_check_water, order=296.85)

stop("water_edge", LOOK, "water", "The water's edge",
     "Close to the pond: the water is dark blue-green in the middle and turns brown where it gets shallow towards the "
     "banks, which were dug along the clicked outline, so the edge is straight from corner to corner and not stepped. "
     "Just above the water the ground is wet – a narrow, slightly darker and glossier strip. With a sea background "
     "that strip runs up the beach as far as the waves wash.",
     where="Fresing > Surroundings maker… (Outdoor > 7 Water)", since="0.2.619", check=_check_water, order=296.9)
