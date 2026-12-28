"""Test tour set "road_vehicles": vehicles of the app (task 0836g) - its build and its stops."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, _check, _shot, stop, tour_set


@tour_set("road_vehicles", "Vehicles of the app", added="0.2.705", order=490.5)
def build_road_vehicles(b: Build):
    """Task 0836g: a queue made in one go, one of it changed by hand, and one that was put down alone."""
    from .. import ops_vehicles
    ops_vehicles.set_up_test(b.scene)
    ops_vehicles.test_camera(b.scene, "Tour vehicles")
    _shot(b, "@road_vehicles")


def _check_vehicles(scene):
    from .. import ops_vehicles
    bad = ops_vehicles.faults(scene)
    _check(not bad, "; ".join(bad))
    return ops_vehicles.told(scene)


stop("road_vehicles", LOOK, "road_vehicles", "Vehicles: pick, change, many",
     "A queue of vehicles and one that stands alone with its hazard lamps on. Try it: click the one that stands alone and press Change…: a page "
     "with a picture of every design opens; pick another one, or press Random, then Change. It keeps its place and its lamps (a design that is new on this PC takes up to a minute first: the bar at the bottom shows it). Shuffle makes other "
     "vehicles of the whole queue.",
     where=places.where("FRESING_PT_road_vehicles") + " > Add vehicle…", since="0.2.705", check=_check_vehicles, order=291)
