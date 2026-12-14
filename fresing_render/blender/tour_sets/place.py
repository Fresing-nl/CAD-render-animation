"""Test tour set "place": Place and remove – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _ob, _place_setup, _shot, _studio, _update, stop, tour_set


@tour_set("place", "Place and remove", "test_crane_a.step", added="0.2.219", changed="0.2.349", order=610)
def build_place(b: Build):
    """The crane with the crane lesson's joints, cylinder and animation, placed 1 m along X and turned a quarter turn
    with 2 Structure > Place; its trolley removed with Remove… (the trolley's joint went with it)."""
    import math

    from mathutils import Matrix

    from .. import lesson, ops_place, place, remove
    sc = b.scene
    lesson.run(sc, "crane")
    _studio(b)
    root = _ob(sc, "TEST.CRANE")
    ops_place.set_lock(root, False)
    place.move(sc, [root], Matrix.Translation((1.0, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Z"))
    remove.remove(sc, [_ob(sc, "TROLLEY.ASM")])
    _update()
    _camera(b, "ISO", "Tour view")
    _shot(b, "@place")


def _check_place(scene):
    from .. import place
    root = _ob(scene, "TEST.CRANE")
    x, y, z, rx, ry, rz = place.numbers(scene, root, "MODEL")
    _check(abs(x - 1000.0) < 0.5 and abs(y) < 0.5 and abs(z) < 0.5, f"the crane is {x:.0f}, {y:.0f}, {z:.0f} mm from "
           "where it was imported, not 1000, 0, 0")
    _check(abs(rz - 90.0) < 0.05, f"the crane is turned {rz:.1f}°, not 90°")
    _check(place.is_placed(root), "the crane does not count as placed")
    return f"moved {x:.0f} mm, turned {rz:.0f}°"


def _check_remove(scene):
    from .. import build, joints
    s = scene.fresing
    left = [o for o in scene.objects if o.get(build.PROP_NAME) in ("TROLLEY.ASM", "TROLLEY", "WHEEL")]
    _check(not left, f"the trolley is still there: {[o.name for o in left]}")
    _check([j.name for j in s.joints] == ["Boom"], f"the joints are {[j.name for j in s.joints]}, not only Boom")
    _check(all(joints.is_valid(j) for j in s.joints) and len(s.cylinders) == 1, "the boom's joint or the cylinder broke")
    n = sum(1 for o in build.iter_parts(scene))
    _check(n == 17, f"{n} parts left, not 17")
    return f"{n} parts left, joints {[j.name for j in s.joints]}"


stop("place", MOTION, "place", "Place: crane moved and turned",
     "The crane stands 1 m to the side of where it was imported and turned a quarter turn. 2 Structure > Place, with "
     "the crane selected, shows Model axes X 1000, Y 0, Z 0 and Turn Z 90 (World: where it stands). Its joints and "
     "cylinder moved with it: the boom still luffs about its pin.",
     where=places.where("FRESING_PT_place"), since="0.2.219", select=("TEST.CRANE",), check=_check_place,
     setup=_place_setup, order=980)

stop("remove", MOTION, "place", "Remove: the trolley is gone",
     "The crane has no trolley: it was removed with Remove… (the window listed 3 parts, 1 joint). The trolley's "
     "joint went with it; the boom's joint and the luffing cylinder still work. 2 Structure shows 17 parts.",
     where=places.where("FRESING_PT_structure") + " > Place > Remove…", since="0.2.219", shot="Place: crane moved and "
     "turned", select=("TEST.CRANE",), check=_check_remove, order=990)
