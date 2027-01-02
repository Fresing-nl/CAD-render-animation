"""A whole interior on the single truck in the vehicle tour."""
from ..lesson import Lesson, Step, lesson


def _fit(scene):
    from ...core.vehicles import page, spec
    from .. import vehicle_sets
    p = page.Page(page.sample(spec.design("truck_town")))
    if not p.quality(spec.FULL) or not p.interior("pearl"):
        raise RuntimeError(" ".join(p.said))
    vehicle_sets.put(scene, {**p.sp, "state": "HAZARD"}, 4., 14., .4)


def _done(scene):
    from .. import vehicles
    from ...core.vehicles import spec
    return any(spec.is_full(sp) and sp.get("cab_interior") for sp in map(vehicles.spec, vehicles.vehicles(scene)))


lesson(Lesson("road_vehicles", "A whole truck interior", "Fit a cab in one go and keep your own colours.", [
    Step("scene.cab_interiors", "Fit an interior",
         "Press Add vehicle…, choose a truck and set Quality to Full detail. Under Inside the cab choose Pearl room, then place the truck.",
         more="Try a different accent and move the refit slider. Your colour stays. Open More to change the seat cover or the thread.",
         do=_fit, done=_done, point={"button": "fresing.veh_page"}),
]))
