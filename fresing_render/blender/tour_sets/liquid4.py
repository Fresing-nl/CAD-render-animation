"""Test tour set "liquid4": Coolant liquid on a 4th axis – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, MACH, _check, _close_camera, _liquid_volumes, _look, _shot, stop, tour_set


@tour_set("liquid4", "Coolant liquid on a 4th axis", "test_4axis.step", added="0.2.276", changed="0.2.303", order=430)
def build_liquid4(b: Build):
    """Task 0347: the coolant on the turning bar – pools in the pocket, runs round the bar onto the table, drips off
    when the bar turns."""
    from mathutils import Vector

    from .. import liquid
    sc = b.scene
    _look("PRODUCT")
    a, r = liquid.set_up_test_rotary(sc, os.path.dirname(b.file("Tour liquid 4th axis.ngc")), five=False,
                                     name="Coolant liquid 4th axis")
    _check(not r["warnings"], "; ".join(r["warnings"][:2]))
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    _close_camera(b, Vector((-0.03, 0.0, 0.17)), 0.42, "Tour liquid 4th axis")
    a.start_shot = _shot(b, "Tour: coolant liquid on the 4th axis").name


def _check_liquid4(scene):
    """On the bar while the flood flows: the four charts round it hold liquid, the table under it gets the rest."""
    import bpy

    from .. import liquid
    f, vols, names = _liquid_volumes(scene)
    _check(names[:4] == ["bar 1", "bar 2", "bar 3", "bar 4"], f"the charts are {names}, not four round the bar")
    bar = sum(vols[:4])
    _check(bar > 1.0, f"only {bar:.2f} cm³ on the bar at frame {f}")
    _check(vols[4] > 1.0, f"only {vols[4]:.2f} cm³ on the table at frame {f}")
    faces = sum(len(o.data.polygons) for o in liquid.objects() if o.name.startswith("FR coolant liquid (bar"))
    _check(faces > 0 and bpy.data.objects.get(liquid.chart_object("bar 1")) is not None, "no liquid drawn on the bar")
    return f"{bar:.1f} cm³ on the bar, {vols[4] / 1000:.2f} l on the table at frame {f}; {faces:,} faces on the bar"


stop("liquid4", MACH, "liquid4", "Coolant liquid on the 4th axis",
     "Flood coolant on the turning bar: it fills the little pocket on the bar's top, runs round the bar and drips "
     "onto the table, which carries it to its ends and into the chip tray. After M9 the bar turns slowly: the "
     "pocket tips over and empties, and what is left on the bar drips off when it is upside down.",
     where="4 Motion > CNC machine > Coolant (Liquid on the machine)", animation="Coolant liquid 4th axis", at=0.45,
     play=True, check=_check_liquid4, auto="clip", since="0.2.276", order=1210)
