"""Test tour set "liquid5": Coolant liquid on a trunnion – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, MACH, _check, _close_camera, _liquid_volumes, _look, _shot, stop, tour_set


@tour_set("liquid5", "Coolant liquid on a trunnion", "test_5axis.step", added="0.2.276", changed="0.2.303", order=440)
def build_liquid5(b: Build):
    """Task 0347: the coolant on the trunnion – the tilted pockets fill, the cradle tilts and the pools spill to its
    low side, over the C table onto the cradle and the table."""
    from mathutils import Vector

    from .. import liquid
    sc = b.scene
    _look("PRODUCT")
    a, r = liquid.set_up_test_rotary(sc, os.path.dirname(b.file("Tour liquid trunnion.ngc")), five=True,
                                     name="Coolant liquid trunnion")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    _close_camera(b, Vector((0.0, 0.0, 0.24)), 0.5, "Tour liquid trunnion")
    a.start_shot = _shot(b, "Tour: coolant liquid on the trunnion").name


def _check_liquid5(scene):
    """The cradle tilted after M9: the C table has spilled, the cradle under it caught it."""
    from .. import liquid
    f, vols, names = _liquid_volumes(scene)
    _check(names[:3] == ["table", "carrier 1", "carrier 2"], f"the charts are {names}, not C table, cradle, table")
    rd, beds = liquid._open(scene)
    peak = max(float(d.sum()) * beds.geom[0][0] ** 2 * 1e6 for d in (rd.read(int(k))[0][0] for k in rd.frames[::8]))
    _check(vols[0] < 0.5 * peak, f"the C table still holds {vols[0]:.1f} of its {peak:.1f} cm³ at frame {f}")
    _check(vols[1] > 1.0, f"only {vols[1]:.2f} cm³ on the cradle at frame {f}")
    return (f"C table {vols[0]:.1f} cm³ (it held up to {peak:.1f}), cradle {vols[1]:.1f} cm³, table "
            f"{vols[2] / 1000:.2f} l at frame {f}")


stop("liquid5", MACH, "liquid5", "Coolant liquid on the trunnion",
     "Flood coolant while two tilted pockets are cut on the block: the C table holds a pool round the block. After "
     "M9 the cradle tilts the other way: the pools run to the low side, spill off the C table onto the cradle and "
     "from there onto the table and into the tray.",
     where="4 Motion > CNC machine > Coolant (Liquid on the machine)", animation="Coolant liquid trunnion", at=0.88,
     play=True, check=_check_liquid5, auto="clip", since="0.2.276", order=1220)
