"""Test tour set "people": People walk and meet – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _look, _shot, _surround, _update, stop, tour_set

PEOPLE_ANIM = "Two people meet"


@tour_set("people", "People walk and meet", "test_crane_a.step", added="0.2.128", changed="0.2.203", order=510)
def build_people(b: Build):
    import numpy as np

    from .. import cameras, people, props_scale
    from .. import surroundings as sur
    _look("PRODUCT")
    _surround(b, "QUAY")                       # task 0233: people on the quay round a real-size container, not beside
    anna, ben, box = people.set_up_example(b.scene)         # beside the crane (task 0259: at real size)
    pts = people.example_corners(b.scene)
    mn, mx = pts.min(0), pts.max(0)
    cont = sur.add_prop(b.scene, "CONTAINER")
    cont.rotation_euler.z = math.radians(90.0)
    _update()
    cb = props_scale.corners([cont])
    cont.location = (cont.location.x + (mx[0] + 3.0 - cb[:, 0].min()),
                     cont.location.y + ((mn[1] + mx[1]) / 2 - (cb[:, 1].min() + cb[:, 1].max()) / 2), cont.location.z)
    _update()
    pts = np.vstack([pts, props_scale.corners([cont])])
    cameras.add_camera(b.scene, "ISO", 50.0, "Tour people", points=pts)
    a = _animation(b, PEOPLE_ANIM)
    a.start_shot = _shot(b, "@people").name


def _check_people(scene):
    from .. import people
    return people.check_example(scene)


stop("people", MOTION, "people", "People walk, carry and meet",
     "On the quay beside a 20 ft container (the crane stands out of the picture at the left) Anna (orange coverall) walks in carrying a red toolbox, her feet stepping without sliding. "
     "She stops by Ben, bends and puts the box on the floor; they turn to each other, shake hands and talk – "
     "nodding, taking turns, gesturing with their hands.",
     where="6 Animation > People (Example: two people meet, then Build)", since="0.2.128", animation=PEOPLE_ANIM,
     at=0.55, play=True, check=_check_people, auto="clip", changed="0.2.203", order=970)
