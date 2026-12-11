"""Test tour set "maker": Your floor plan under the mill – its build and its stops.

Task 0619 (one file per set, task 0585d3): the Surroundings maker's Plan step; ``order=`` puts the set and its stop at
their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("maker", "Your floor plan under the mill", "test_mill.step", added="0.2.458", changed="0.2.458", order=495)
def build_maker(b: Build):
    """Task 0619: the Surroundings maker's Plan step – a made-up hall of 40.3 x 22.3 m (a DXF) loaded under the test
    mill, scaled by two clicks on its long wall and a typed 40.3 m, put round the mill and shown in the picture
    (``maker_plan.set_up_test``, shared with the PC check's maker.plan)."""
    import numpy as np

    from .. import cameras, maker_plan
    folder = os.path.join(b.folder, "Floor plans")
    os.makedirs(folder, exist_ok=True)
    maker_plan.set_up_test(b.scene, folder, "DXF")
    pts = np.array([(x, y, 0.0) for x, y in maker_plan.corners(b.scene)])
    cameras.add_camera(b.scene, "HIGH", 50.0, "Tour floor plan", points=pts)
    _shot(b, "@maker_plan")


def _check_maker(scene):
    from .. import maker_plan
    return maker_plan.check_test(scene)


stop("maker_plan", LOOK, "maker", "Your floor plan under the floor",
     "The test mill stands in a made-up machine hall of 40.3 x 22.3 m: its thin double walls, a column grid, a roller "
     "door with its swing arc, drawn as a faded picture on the floor, straight and to scale. Open Fresing > "
     "Surroundings maker…: the window shows the plan from above, the Workshop tab's Plan step lists the DXF's layers "
     "(untick one and its lines go), Fade makes it lighter, Move and Turn drag it; Set the scale – two clicks on a "
     "wall's ends, type 40.3 m – keeps it to scale.", where="Fresing > Surroundings maker… (Workshop, Plan)",
     since="0.2.458", check=_check_maker, order=295)
