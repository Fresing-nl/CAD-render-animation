"""Test tour set "road_vehicles": vehicles of the app (task 0836g) - its build and its stops."""

from __future__ import annotations

from ...core import places
from ..tour import Build, LOOK, _check, _shot, stop, tour_set


@tour_set("road_vehicles", "Vehicles of the app", added="0.2.705", changed="0.2.759", order=490.5)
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


def _check_row(_scene):
    from ...core.vehicles import combination as C, own as OW, page as PG, spec as SP
    ready = [sp for i, _n, sp in OW.ready("truck") if len(C.row(sp)) > 1]
    _check(len(ready) == 10 and not any(SP.problems(sp) for sp in ready), "the ready combinations are not all there")
    p = PG.Page(PG.sample(SP.design("truck_town")))
    t = PG.sample(SP.design("semi_curtain_long"))
    _check("fifth wheel" in p.does_not_hang(1, t), "a trailer behind a truck with a box is not grey")
    _check(p.hang(1, t) and p.whole["body"] == "tractor" and bool(p.said), "the truck did not give way for its trailer")
    p.random(3, all_=True)
    _check(len(p.row) == 2 and not SP.problems(p.whole), "Random made two that do not fit")
    b = C.bend(p.whole)
    return f"truck and trailer, {C.size_words(p.whole)}; tightest circle {2 * b.outer:.1f} m across"


stop("vehicle_row", LOOK, "road_vehicles", "Vehicles: truck and trailer",
     "Try it: press Add vehicle…, then Trucks, then Add a trailer… and pick a picture. The box at the top shows truck and trailer, a row each, and the bend they need "
     "from above. Click a name to change that one; try Random: truck and trailer, and Truck's paint on both. Then Place it: one click puts both down, coupled. "
     "The check puts a pair together on the page's rules, without the scene.",
     where=places.where("FRESING_PT_road_vehicles") + " > Add vehicle… > Trucks > Add a trailer…", since="0.2.728", shot="Vehicles: pick, change, many", check=_check_row, order=291.7)


def _check_full(_scene):
    from ...core.vehicles import page as PG, spec as SP, truck_frame as F
    p = PG.Page(PG.sample(SP.design("truck_town")))
    _check(p.quality(SP.FULL) and SP.is_full(p.sp), "the page does not take Full detail")
    p.random(3)
    _check(SP.is_full(p.sp), "Random took Full detail away")
    _check(p.quality("") and not SP.is_full(p.sp), "the page does not go back to Automatic")
    lay = F.FRAME.layout(PG.sample(SP.design("truck_town")))
    inside = [q for q in lay.full_pieces() if q.kind == "inside"]
    _check(len(inside) >= 3 and len(lay.full_pieces()) > len(lay.pieces()), "nothing stands in the cab in full detail")
    return f"{len(inside)} parts stand in this cab in full detail"


stop("vehicle_full", LOOK, "road_vehicles", "Vehicles: a truck in full detail",
     "Try it: click a truck of the queue, press Change…, open Condition and pick Driver's door open, then press Full detail beside Quality, near the end of the page, and Change. The bar at the "
     "bottom shows how far it is; the first time takes up to a minute. Go close and look in at the door: the floor, the seats and the dashboard are there, and the door has an inside. "
     "For the one truck the film is about: the others stay as they are. Automatic brings back the light one.",
     where=places.where("FRESING_PT_road_vehicles") + " > Change… > Quality", since="0.2.752", shot="Vehicles: pick, change, many", check=_check_full, order=291.75)


def _check_train(_scene):
    from ...core.vehicles import page as PG, spec as SP, train_row as R, train_uses as U
    got = U.ready()
    _check(bool(got) and not any(SP.problems(sp) for _i, _n, sp in got), "a ready train does not hold together")
    p = PG.Page(R.made(R.item("rail_electric")))
    _check(p.couple("rail_container_60", 12) and p.couple("unit:container_90"), "wagons do not couple behind a locomotive")
    _check(not p.couple("unit:regional") and bool(p.said), "a train in one piece couples to a goods wagon")
    for k, u in enumerate(U.uses()):
        _check(not SP.problems(U.random_train(k, u.id)), f"{u.label} at random does not hold together")
    return f"{R.said(p.whole)}; {len(U.uses())} sorts at random, {len(got)} ready trains"


stop("vehicle_train", LOOK, "road_vehicles", "Vehicles: put a train together",
     "Try it: press Add vehicle…, then Trains. The box at the top is the train, front first: click a line to change it, How many makes it longer, Add behind it… shows what "
     "couples there. Choose under What is it for? a mixed goods train and press Random a few times. Then Place it: one click puts the whole train down. The check puts "
     "one together on the page's rules, without the scene.",
     where=places.where("FRESING_PT_road_vehicles") + " > Add vehicle… > Trains > Add behind it…", since="0.2.742", shot="Vehicles: pick, change, many", check=_check_train, order=291.8)


def _check_bus(_scene):
    from ...core.vehicles import bus_uses as U, own as OW, page as PG, spec as SP
    got = OW.ready("bus")
    _check(len(got) == 12 and not any(SP.problems(sp) for _i, _n, sp in got), "the twelve ready buses are not all there")
    p = PG.Page(PG.first("bus"))
    _check(p.choose("sign", "12 Station") and p.sp.get("sign") == "12 Station", "the destination sign does not take a text")
    for k, u in enumerate(U.uses()):
        sp = PG.another(p.sp, k, (), u.id)
        _check(sp.get("use") == u.id and not SP.problems(sp), f"{u.label} at random does not hold together")
    return f"{len(U.uses())} sorts of work at random, {len(got)} ready buses"


stop("vehicle_bus", LOOK, "road_vehicles", "Vehicles: buses and coaches",
     "Try it: press Add vehicle…, then Buses. Choose under What is it for? a holiday coach, or under Where? the airport, and press Random a few times. Under Signs type what the "
     "destination sign shows – a line and a place, in amber or white; the paints that suit a bus are under Scheme. Ready-made has twelve to start from. The check makes one "
     "for every sort of work on the page's rules, without the scene.",
     where=places.where("FRESING_PT_road_vehicles") + " > Add vehicle… > Buses > What is it for?", since="0.2.757", shot="Vehicles: pick, change, many", check=_check_bus, order=291.85)


def _check_inside(_scene):
    from ...core.vehicles import page as PG, spec as SP
    from ...core.vehicles.trains.saloon.eyes import eyes
    n = 0
    for d in ("rail_metro_mid", "rail_metro_tube", "rail_tram_short", "rail_tram_old"):
        sp = PG.sample(SP.design(d))
        got = eyes(sp)
        _check(SP.can_be_full(sp) and "end" in [e.id for e in got], "a car has no place for a camera inside")
        n += len(got)
    _check(not SP.can_be_full(PG.sample(SP.design("rail_regional_mid"))), "a car without an inside says it has one")
    return f"{n} places for a camera in four cars"


stop("vehicle_inside", LOOK, "road_vehicles", "Vehicles: camera inside a tram",
     "Try it: press Add vehicle…, then Trains, pick a tram and Place it. Click the tram, then choose Camera inside > From a seat; the first time takes 10 seconds to 3 minutes. Press 0 on the number "
     "pad: you sit in it, with seats, posts, doors and lamps round you and the street outside. For people in it press Change… and choose them under Inside. Only this tram has its inside; "
     "Automatic beside Quality takes it away. The check asks four cars for their places, without the scene.",
     where=places.where("FRESING_PT_road_vehicles") + " > Camera inside", since="0.2.759", shot="Vehicles: pick, change, many", check=_check_inside, order=291.86)
