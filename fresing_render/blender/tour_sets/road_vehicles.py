"""Test tour set "road_vehicles": vehicles of the app (task 0836g) - its build and its stops."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, _check, _shot, stop, tour_set


@tour_set("road_vehicles", "Vehicles of the app", added="0.2.705", changed="0.2.713", order=490.5)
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
     "opens; press the button beside Body and pick one of the pictures, or press Random, then Change. It keeps its place and its lamps (a design that is new on this PC takes up to a minute first: the bar at the bottom shows it). Shuffle makes other "
     "vehicles of the whole queue.",
     where=places.where("FRESING_PT_road_vehicles") + " > Add vehicle…", since="0.2.705", check=_check_vehicles, order=291)


def _check_own(scene):
    from .. import ops_vehicles
    return ops_vehicles.own_test()


stop("vehicle_own", LOOK, "road_vehicles", "Vehicles: save your own",
     "Try it: click the vehicle that stands alone and press Change…. Under Paint press the button beside Scheme and pick a picture, then Save as mine…: give it a "
     "name. It stands under Mine on the page, and first in the Assets window's tab Vehicles, in every project. The arrow beside its name renames, "
     "copies or deletes it. The check saves one vehicle of every type in a temporary folder and reads it back.",
     where=places.where("FRESING_PT_road_vehicles") + " > Change… > Save as mine…", since="0.2.713", shot="Vehicles: pick, change, many", check=_check_own, order=291.5)
