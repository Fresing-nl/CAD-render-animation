"""What a trailer is for (task 0884l; no Blender): random trailers, alone on their legs or behind a truck that fits. The sister of ``truck_uses.py``:
the same rows (``Use``), the same places, the same rule for numbers and versions; how to add one: ``tasks/0884/USES.md``.

    random_trailer(seed, hold)          one alone; ``spec.random_spec`` comes here when a trailer is asked for
    random_combination(seed, hold)      a truck with the trailer behind it: the use is thrown first, then the trailer, then a truck that fits
    truck_for(seed, trailer, hold)      another truck before this one (the page: the trailer is locked)
    trailer_for(seed, truck, hold)      another trailer behind this one (the truck is locked)
    several(n, seed, hold, …)           a row: parked, or combinations; no two alike within ten, or a fleet in one paint
    escorts(sp)                         how many escort cars go before and behind it
    uses(place, behind), PLACES, VERSION    for a page

**Same number, same trailer, later too:** a row, a way or an option may say since which version it is there; what is on ``main`` never changes.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Optional

from . import spec as SP, truck_uses as TU
from .spec import draw, entry, pick
from .truck_uses import table

VERSION = 1
PLACES = {**TU.PLACES, "marina": "Marina", "shipyard": "Shipyard"}
TRIES, APART = 40, 10
NOTHING = "No trailer fits what is held"


@dataclass(frozen=True)
class Way:
    """One way to build a trailer for a use. A table is {id or number: weight} or {…: (weight, since)}."""
    weight: float
    design: dict                        # the starts
    choose: dict = field(default_factory=dict)      # any choice, in this order: a table, a pair (from, to) for a number, one value, or a function of the trailer so far that gives one of these
    things: dict = field(default_factory=dict)      # {"under": {"spare_wheel": chance, "-pallet_box": chance that the usual one stays away}}
    second: Optional["Way"] = None      # what hangs behind it (a long combination)
    pulled: bool = True                 # False: it stands where it is and is never drawn behind a truck
    alone: bool = True
    trucks: tuple = ()                  # TU.Way: who pulls it; () = the use's, else those of the truck table's use of the same name
    since: int = 1


@dataclass(frozen=True)
class Use(TU.Use):
    trucks: tuple = ()
    long: bool = False                  # over 18.75 m, only where that is allowed: drawn when it is asked for ("long_sets", or by its name)


# --------------------------------------------------------------------------------------------- what comes back
def _out(t: dict) -> tuple:
    """How far it is pulled out for a long tube: its front stays behind the cab, its end reaches as far over the last axles. Empty: pushed in."""
    n = t.get("load_length") if t.get("load") == "pole" else None
    return (max(0.0, n - 13.2), min(15.0, max(0.0, n - 11.5))) if n else (0.0, 0.0)


PLAIN = {"white": 30, "one": 40, "line": 9, "stripes": 6}
WORN = {"one": 5, "white": 4}
MACHINE = {"one": 1}
YELLOWS = ("RAL 1003", "RAL 1028", "RAL 3020", "RAL 5010", "RAL 2004", "RAL 5012", "RAL 6029", "RAL 7016", "RAL 3003")
SILVER = ("RAL 9006", "RAL 9010", "RAL 9016", "RAL 7035")
STEEL_RIM = {"rim": {"steel": 7, "alu": 3}}
MORE = {"under": {"spare_wheel": .15}}
TIPPER = (7.2, 8.2, 9.6, 10.5)                       # the frame lengths they are sold in (tasks/0884/REF-trailers.md, f)
WIDE = {"permit": "yes"}
BEHIND_THREE = {"permit": "yes", "overhang": (.7, .7)}
NECK = {"neck": (3.2, 4.0), "legs_at": (2.25, 2.45)}
LOW_NECK, LEGS = {"neck": (3.2, 3.4), "legs_at": (2.22, 2.28)}, {"legs_at": (2.15, 2.4)}       # clear of the rear end of a tractor with three axles
HEAVY_NECK = {"neck": (3.8, 4.2)}
CRATE = {"load": {"none": 3, "block": 5}, "load_length": (2.0, 6.0), "load_width": (1.4, 2.4), "load_height": (1.0, 2.2)}
BIG_CRATE = {"load": {"none": 2, "block": 6}, "load_length": (4.0, 7.0), "load_width": (2.0, 2.9), "load_height": (2.0, 3.2)}
CENTRE = {"length": {7.3: 6, 7.7: 4}, "ahead": (1.35, 1.6)}     # (the eye hangs at the truck's rear here, not under its body: a shorter bar)

_LONG, _WORK = TU.LONG, TU.WORK
_ROAD = {"4x2": 9, "6x2": 1, "6x2_pusher": 1}
SHORT = {**TU.SMOOTH, "overhang": (.7, .7)}
_PLAIN_TRACTOR = TU._tractor(1, {}, _LONG, _ROAD)
_LOW_TRACTOR = TU._tractor(1, {}, {**_LONG, "truck_site": 1}, {"4x2": 6, "6x4": 2, "6x2": 2}, {"roof": {**TU.OPEN, "beacons": .4}, "behind": TU.LOW}, choose=SHORT)
_WIDE_TRACTOR = TU._tractor(1, {}, {"truck_long_round": 5, "truck_long_square": 2, "truck_site": 2}, {"6x4": 7, "6x2": 2}, TU.WARN, choose=BEHIND_THREE)
_HEAVY_TRACTOR = TU._tractor(1, {}, {"truck_long_round": 6, "truck_long_square": 1}, {"6x4": 1}, TU.WARN, choose=BEHIND_THREE)
_CLOSED_RIGID = TU.Way(1, {**_LONG, "truck_town": 1}, "box", {"6x2": 5, "6x2_steered": 3, "4x2": 3}, choose={**TU.SMOOTH, "body_length": (6.0, 6.9), "body_height": (2.4, 2.8), "body_look": {"smooth": 5, "posts": 2}})
_CURTAIN_RIGID = TU.Way(3, {**_LONG, "truck_town": 1}, "curtain", {"6x2": 5, "6x2_steered": 3, "4x2": 3}, choose={**TU.SMOOTH, "body_length": (6.0, 6.9), "body_height": (2.5, 2.9), "body_look": {"straps": 5, "boards": 2, "smooth": 1.5}})
_SWAP_RIGID = TU.Way(1, _LONG, "swap", {"6x2": 6, "4x2": 2}, choose={**TU.SMOOTH, "body_kind": {"box": 3, "curtain": 2}})
_OPEN_RIGID = TU.Way(3, {"truck_long_square": 4, "truck_site": 4, "truck_town": 1}, "drop_side", {"4x2": 3, "6x2_steered": 5, "6x4": 3}, choose={"height": {"normal": 1}, "crane": {"loader": 4, "none": 2}, "crane_at": {"behind_cab": 1},
                     "crane_size": {"s": 4, "m": 4}, "body_length": (5.0, 6.0), "body_side_height": (.4, .6), "body_look": {"alu": 4, "paint": 2}, "body_cargo": {"pallets": 5, "sand": 1}}, things={"roof": {**TU.OPEN, "beacons": .5}})
_FARM_RIGID = TU.Way(3, {"truck_long_square": 4, "truck_site": 3}, "flat", {"4x2": 3, "6x2_steered": 4, "6x4": 2}, choose={"height": {"normal": 1}, "body_length": (5.4, 6.2), "body_look": {"wood": 4, "steel": 1}, "body_head": {"boards": 2, "mesh": 2},
                     "body_cargo": "empty"}, things={"roof": {**TU.OPEN, "beacons": .7}})        # (bales on the truck itself: 0884k's loads)
_TIP_RIGID = TU.Way(2, {"truck_site": 6, "truck_long_square": 2}, "tipper_three", {"6x4": 5, "4x2": 2}, choose={**TU.STEEL, "body_length": (4.4, 5.4), "body_height": (.7, 1.0), "body_cargo": {"gravel": 3, "sand": 2, "soil": 2}}, things={"roof": {**TU.OPEN, "beacons": .7}})
_SHOW_RIGID = TU.Way(1, {"truck_long_square": 6, "truck_old_bonnet": .5}, "box", {"4x2": 3, "6x2": 3, "6x4": 1}, choose={"body_length": (5.2, 6.4), "body_height": (2.3, 2.7), "height": {"normal": 1}, "body_look": {"posts": 3, "smooth": 2}}, things={"roof": {"horns": .7, "light_bar": .5}})

USES = (
    # ---- goods on the road
    Use("curtain", "Goods across Europe, curtain side", {"motorway": 30, "industry": 16, "port": 5, "town": 1}, weight=20, schemes=PLAIN, dirt=(.05, .45), trucks=(_PLAIN_TRACTOR,), ways=(
        Way(7, {"semi_curtain_long": 1}, {"length": {13.6: 1}, "rim": {"steel": 3, "alu": 4}, "lift": {"none": 4, "first": 2}, "left": {"skirt": 3, "side_guard": 4}}, {"under": {"pallet_box": .45, "spare_wheel": .2}, "rear": {"tail_lift": .04}}),
        Way(3, {"semi_curtain_boards": 1}, {"length": {13.6: 1}, "lift": {"none": 6, "first": 1}}, {"under": {"pallet_box": .3, "-spare_wheel": .3}}))),
    Use("cold", "Refrigerated goods, long distance", {"motorway": 14, "industry": 6, "port": 4}, weight=8, schemes={"white": 12, "one": 3, "line": 3, "stripes": 2}, dirt=(.05, .4), trucks=(_PLAIN_TRACTOR,), ways=(
        Way(1, {"semi_reefer_long": 1}, {"lift": {"none": 5, "first": 2}, "rim": {"alu": 3, "steel": 2}}, {"under": {"-pallet_box": .35}, "rear": {"tail_lift": .08}}),)),
    Use("shops", "Supermarket, in town", {"town": 12, "motorway": 3, "industry": 5}, weight=6, schemes=TU.FIRM, dirt=(.03, .25), empty=.4, same=.9, ways=(
        Way(5, {"semi_reefer_town": 1}, {"length": (10.6, 12.2), "axles": 2, "steering": {"self": 5, "led": 1, "stiff": 1}, "body_side": {"door": 2, "none": 2}}),
        Way(1, {"semi_reefer_town": 1}, {"length": (9.0, 9.8), "axles": 1, "body_side": {"door": 2, "none": 2}}),
        Way(2, {"semi_box_long": 1}, {"length": (10.4, 12.2), "axles": 2, "steering": {"self": 5, "led": 1}, "body_walls": {"smooth": 4, "panels": 1}}, {"rear": {"tail_lift": 1.0}, "under": {"-pallet_box": 1.0}}))),
    Use("parcels", "Parcels", {"motorway": 9, "industry": 9, "town": 2}, weight=7, schemes=TU.FIRM, dirt=(.05, .3), same=.8, trucks=(_PLAIN_TRACTOR, _CLOSED_RIGID, _SWAP_RIGID), ways=(
        Way(5, {"semi_box_long": 1}, {"length": {13.6: 1}, "body_walls": {"smooth": 5, "panels": 3}, "lift": {"none": 5, "first": 1}}, {"under": {"-pallet_box": .6}}),
        Way(3, {"trailer_centre_box": 1}, {**CENTRE, "body_walls": {"smooth": 5, "panels": 2}}))),
    Use("groupage", "Mixed goods, a truck and a drawbar trailer", {"motorway": 10, "industry": 8, "town": 2}, weight=6, schemes=PLAIN, same=.9, trucks=(_CURTAIN_RIGID, _CLOSED_RIGID), ways=(
        Way(5, {"trailer_centre_box": 1}, {"body": "curtain", **CENTRE, "body_boards": {"no": 3, "yes": 1}}),
        Way(2, {"trailer_centre_box": 1}, {"body": "box", **CENTRE, "body_walls": {"smooth": 5, "panels": 2}}),
        Way(3, {"trailer_turning_flat": 1}, {"body": "curtain", "length": {7.1: 5, 7.6: 1}, "axles": {1: 4, 2: 2}, "body_boards": {"no": 2, "yes": 2}}))),
    Use("furniture", "Furniture and moving house", {"motorway": 4, "town": 3, "industry": 3}, weight=3, schemes=TU.FIRM, dirt=(.05, .3), same=.9, trucks=(_PLAIN_TRACTOR, _CLOSED_RIGID), ways=(
        Way(3, {"semi_box_long": 1}, {"length": (12.4, 13.6), "body_walls": {"smooth": 4, "panels": 1}}, {"under": {"pallet_box": .8}}),
        Way(3, {"trailer_centre_box": 1}, {**CENTRE, "body_walls": {"smooth": 1}}))),
    Use("long_sets", "Long combination, up to 25.25 m", {"motorway": 5, "industry": 3, "port": 3}, weight=2, schemes=TU.FIRM, dirt=(.05, .35), same=1.0, long=True, ways=(
        Way(3, {"trailer_dolly": 1}, second=Way(1, {"semi_curtain_long": 3, "semi_box_long": 3, "semi_reefer_long": 2}, {"length": (13.0, 13.6), "long_set": "yes"}), alone=False, trucks=(replace(_CLOSED_RIGID, weight=2), _CURTAIN_RIGID, _SWAP_RIGID)),
        Way(2, {"trailer_link_box": 1}, {"body": {"box": 2, "curtain": 2}}, second=Way(1, {"semi_curtain_long": 3, "semi_box_long": 3}, {"length": (12.0, 13.6), "long_set": "yes"}), alone=False, trucks=(_PLAIN_TRACTOR,)))),
    # ---- port and quay
    Use("container", "Containers to and from the port", {"port": 40, "quay": 18, "motorway": 9, "industry": 7}, weight=9, schemes=WORN, colours=("RAL 5010", "RAL 3020", "RAL 7016", "RAL 9005", "RAL 6005", "RAL 2004"), dirt=(.15, .6), empty=.2, same=0.0, trucks=(
        TU._tractor(1, {}, {"truck_long_square": 5, "truck_long_round": 4, "truck_electric": .5}, _ROAD, {"roof": {"horns": .1, "beacons": .15}}),), ways=(
        Way(7, {"semi_container_long": 1}, {"load": {"none": 2, "c20": 2, "c40": 5, "c45": 2}, "lift": {"none": 4, "first": 2}}),
        Way(2, {"semi_container_short": 1}, {"load": {"none": 1, "c20": 4}, "axles": {2: 5, 3: 2}}),
        Way(1.5, {"semi_container_short": 1}, {"frame": "container_straight", "length": (12.3, 12.6), "axles": 3, "load": {"none": 1, "c40": 3, "c20": 1}}))),
    Use("steel", "Steel, pipes and beams", {"motorway": 5, "industry": 7, "port": 5, "quay": 7, "site": 4, "shipyard": 12}, weight=5, schemes=WORN, dirt=(.15, .6), trucks=(_LOW_TRACTOR,), ways=(
        Way(6, {"semi_flat_long": 1}, {**STEEL_RIM, "length": {13.6: 6, 12.0: 1}, "load": {"none": 3, "block": 5}, "load_length": (6.0, 12.0), "load_width": (1.2, 2.3), "load_height": (.3, .9)}, {"under": {"pallet_box": .2}, "edge": {"-stakes": .3}}),
        Way(2, {"semi_long_flat": 1}, {"pull": 0.0, "load": {"none": 2, "block": 4}, "load_length": (9.0, 12.0), "load_width": (1.0, 2.2), "load_height": (.3, .9)}, {"edge": {"stakes": .6}}))),
    Use("long_goods", "Long beams, masts and tubes", {"site": 4, "wind": 6, "quay": 6, "shipyard": 7, "motorway": 1, "industry": 1}, weight=2, schemes=MACHINE, colours=YELLOWS, dirt=(.1, .5), lamps="WORKING", trucks=(_WIDE_TRACTOR,), ways=(     # (a flat one pulled out has a gap: a stiff load over both its beds comes with 0884k)
        Way(3, {"semi_long_pole": 1}, {**LOW_NECK, "load": "pole", "load_length": (17.0, 26.0), "load_thick": (.4, 1.2), "pull": _out}),)),
    Use("ship_parts", "Pieces of a ship, a shipyard's own", {"shipyard": 20, "quay": 5}, weight=1.5, schemes=WORN, colours=YELLOWS, dirt=(.3, .8), same=.2, trucks=(_WIDE_TRACTOR,), ways=(
        Way(4, {"semi_flat_long": 1}, {**WIDE, "width": (2.7, 3.0), "load": {"none": 2, "block": 5}, "load_length": (5.0, 10.0), "load_width": (2.6, 3.6), "load_height": (.8, 1.8)}, {"edge": {"-stakes": 1.0}}),
        Way(3, {"semi_heavy_flat": 1}, {**HEAVY_NECK, "axles": (4, 7), **BIG_CRATE, "load_width": (2.6, 4.0)}))),
    # ---- building
    Use("sand", "Sand, gravel and asphalt", {"site": 30, "motorway": 4, "industry": 4, "quay": 3, "farm": 3, "wind": 9}, weight=8, schemes={"one": 6, "white": 2, "contractor": 2}, dirt=(.25, .8), empty=.5, same=.6, trucks=(
        TU._tractor(1, {}, {"truck_site": 4, "truck_long_round": 3, "truck_long_square": 3}, {"4x2": 6, "6x4": 3}, {"roof": {**TU.OPEN, "beacons": .5}, "behind": TU.LOW}, choose=SHORT),), ways=(
        Way(6, {"semi_tipper_round": 1}, {**LEGS, "length": {x: w for x, w in zip(TIPPER, (3, 5, 3, 1))}, "body_height": (1.3, 1.6), "lift": {"none": 3, "first": 3}}),)),
    Use("tip_drawbar", "Sand and soil, a tipper with a flat drawbar trailer", {"site": 8, "farm": 2, "industry": 2, "motorway": 1}, weight=2, schemes=TU.BUILD, dirt=(.25, .8), same=.9, trucks=(_TIP_RIGID,), ways=(
        Way(1, {"trailer_turning_flat": 1}, {"length": (5.8, 7.1), "load": {"none": 3, "block": 2}, "load_length": (2.0, 4.0), "load_width": (1.4, 2.2), "load_height": (.8, 1.8)}, {"edge": {"rings": 1.0}}),)),
    Use("builder", "Builder's merchant, a drawbar trailer", {"site": 10, "town": 3, "industry": 6, "motorway": 2, "farm": 2, "marina": 2}, weight=4, schemes=TU.BUILD, dirt=(.12, .55), same=.95, trucks=(_OPEN_RIGID,), ways=(
        Way(3, {"trailer_turning_flat": 1}, {"length": {7.1: 5, 6.4: 2}, "axles": {1: 5, 2: 2}, **CRATE, "load_height": (.8, 1.6)}, {"front_things": {"headboard": .8}, "edge": {"stakes": .35, "rings": .6}}),
        Way(3, {"trailer_centre_box": 1}, {"body": "open", **CENTRE, **CRATE, "load_height": (.8, 1.6)}, {"front_things": {"headboard": .8}, "edge": {"stakes": .35, "rings": .6}}))),
    Use("machines", "Machines on a low loader", {"motorway": 3, "site": 14, "wind": 9, "quay": 5, "industry": 3, "farm": 3, "shipyard": 3, "marina": 1}, weight=5, schemes=MACHINE, colours=YELLOWS, dirt=(.15, .6), same=.35, trucks=(_WIDE_TRACTOR,), ways=(
        Way(6, {"semi_low_ramps": 1}, {**LOW_NECK, "axles": {2: 1, 3: 6, 4: 2}, "load": {"none": 4, "block": 4}, "load_length": (4.0, 7.5), "load_width": (2.0, 2.8), "load_height": (1.8, 3.0)}, {"neck_things": {"winch": .3}}),
        Way(3, {"semi_low_deep": 1}, {**LOW_NECK, "axles": {2: 1, 3: 5, 4: 2}, "bed": (6.0, 8.5), "load": {"none": 3, "block": 5}, "load_length": (4.0, 6.0), "load_width": (2.2, 2.9), "load_height": (2.4, 3.4)}),
        Way(2, {"semi_flat_step": 1}, {**LOW_NECK, "load": {"none": 4, "block": 4}, "load_length": (4.0, 8.0), "load_width": (1.8, 2.5), "load_height": (1.6, 2.6)}))),
    Use("storage", "An old one that stays: a store on site or in a yard", {"site": 5, "farm": 5, "industry": 3, "shipyard": 4, "marina": 5, "port": 1}, weight=2, schemes={"one": 5, "white": 5}, colours=(), dirt=(.5, 1.0), empty=1.0, ways=(
        Way(5, {"semi_box_ribbed": 1}, {"length": (9.6, 12.4)}, pulled=False),
        Way(2, {"semi_curtain_boards": 1}, {"length": {13.6: 1}}, pulled=False),
        Way(2, {"semi_reefer_town": 1}, {"body_cooler": "slim"}, {"rear": {"-tail_lift": 1.0}}, pulled=False))),
    # ---- liquids, powder, bulk, farm
    Use("fuel", "Fuel to filling stations", {"motorway": 5, "town": 2.5, "industry": 3, "port": 5, "marina": 2}, weight=4, schemes={"white": 4, "one": 4, "line": 3, "stripes": 2}, colours=("RAL 9010", "RAL 9006", "RAL 3020", "RAL 5010", "RAL 1021", "RAL 6018"), dirt=(.03, .25), same=.95, ways=(
        Way(1, {"semi_tank_fuel": 1}, {"length": (10.6, 12.2), "rim": {"alu": 3, "steel": 1}}),)),
    Use("powder", "Cement, lime and flour in a silo", {"motorway": 4, "industry": 5, "site": 5, "port": 1, "wind": 2}, weight=3, schemes={"one": 5, "white": 3}, colours=SILVER, dirt=(.15, .55), same=.3, ways=(
        Way(1, {"semi_tank_silo": 1}, {"length": (9.6, 11.0), "lift": {"none": 4, "first": 2}}),)),
    Use("grain", "Grain, feed and wood chips", {"farm": 12, "port": 4, "motorway": 3, "industry": 3, "quay": 3}, weight=4, schemes={"one": 6, "white": 2}, colours=SILVER, dirt=(.15, .6), empty=.5, same=.2, trucks=(_LOW_TRACTOR,), ways=(
        Way(1, {"semi_tipper_box": 1}, {"length": {9.6: 3, 10.5: 6, 11.5: 3}, "body_height": (1.7, 2.3), "lift": {"none": 3, "first": 3}}),)),
    Use("scrap", "Scrap metal", {"port": 5, "industry": 6, "quay": 5, "motorway": 1, "shipyard": 7}, weight=2, schemes=MACHINE, colours=("RAL 7016", "RAL 5010", "RAL 6005", "RAL 3003", "RAL 2004"), dirt=(.4, .95), empty=.5, same=.5, trucks=(_LOW_TRACTOR,), ways=(
        Way(1, {"semi_tipper_round": 1}, {**LEGS, "length": {9.6: 3, 10.5: 4}, "body_height": (1.8, 2.1), "axles": 3}),)),
    Use("bales", "Straw and hay in bales", {"farm": 10, "motorway": 1}, weight=2, schemes=MACHINE, colours=("RAL 6018", "RAL 3003", "RAL 5010", "RAL 6005", "RAL 7016"), dirt=(.25, .7), same=.3, trucks=(_LOW_TRACTOR, _FARM_RIGID), ways=(
        Way(3, {"semi_flat_long": 1}, {"length": {13.6: 1}, "load": {"none": 2, "block": 6}, "load_length": (9.6, 12.0), "load_width": (2.4, 2.4), "load_height": (2.4, 2.6), "weight": (9.0, 12.0)}, {"edge": {"-stakes": 1.0}}),
        Way(3, {"trailer_turning_flat": 1}, {"length": (6.8, 7.8), "axles": {1: 4, 2: 2}, "load": {"none": 2, "block": 6}, "load_length": (4.8, 6.0), "load_width": (2.4, 2.4), "load_height": (2.4, 2.6), "weight": (4.5, 6.0)}, {"front_things": {"headboard": .7}}))),
    # ---- heavy, wind, cable
    Use("wind_parts", "Wind turbine parts", {"wind": 24, "quay": 12, "port": 5, "motorway": 1}, weight=1.5, schemes=MACHINE, colours=YELLOWS, dirt=(.1, .45), lamps="WORKING", trucks=(_HEAVY_TRACTOR,), ways=(
        Way(5, {"semi_long_pole": 1}, {**LOW_NECK, "frame_tubes": {"2": 3, "3": 4}, "axles": {3: 3, 4: 3}, "load": "pole", "load_length": (22.0, 28.0), "load_thick": (1.2, 2.0), "pull": _out}),
        Way(3, {"semi_heavy_bridge": 1}, {**HEAVY_NECK, "axles": (5, 7), "load": "block", "load_length": (4.5, 6.4), "load_width": (3.2, 4.2), "load_height": (3.0, 3.6)}))),
    Use("heavy", "Heavy haulage", {"port": 5, "quay": 12, "wind": 7, "motorway": 1, "industry": 2, "shipyard": 8}, weight=1.5, schemes=MACHINE, colours=YELLOWS, dirt=(.05, .4), lamps="WORKING", same=.4, trucks=(_HEAVY_TRACTOR,), ways=(
        Way(5, {"semi_heavy_flat": 1}, {**HEAVY_NECK, "axles": (5, 12), **BIG_CRATE, "load_width": (2.6, 4.0)}),
        Way(3, {"semi_heavy_bridge": 1}, {**HEAVY_NECK, "axles": (4, 6), "bed": (8.0, 11.0), "load": {"none": 1, "block": 6}, "load_length": (4.5, 6.4), "load_width": (2.8, 4.0), "load_height": (2.6, 3.8)}),
        Way(2, {"semi_low_deep": 1}, {**LOW_NECK, "axles": (4, 6), "load": {"none": 1, "block": 5}, "load_length": (4.0, 6.0), "load_width": (2.6, 3.2), "load_height": (2.4, 3.4)}))),
    Use("cable", "Cable drums", {"quay": 9, "wind": 10, "industry": 3, "site": 3, "port": 3, "shipyard": 3}, weight=2, schemes=MACHINE, colours=YELLOWS, dirt=(.1, .5), trucks=(_WIDE_TRACTOR,), ways=(
        Way(3, {"semi_low_deep": 1}, {**LOW_NECK, "load": "block", "load_length": (2.6, 3.6), "load_width": (2.2, 2.6), "load_height": (2.8, 3.6)}),
        Way(3, {"semi_flat_step": 1}, {**LOW_NECK, "load": {"none": 1, "block": 5}, "load_length": (2.4, 7.5), "load_width": (1.6, 2.4), "load_height": (2.0, 2.8)}))),
    # ---- people with a trailer
    Use("school", "Driving school", {"town": 2, "motorway": 1, "industry": 2}, weight=1, schemes={"white": 5, "line": 3, "one": 2}, dirt=(.02, .15), empty=1.0, same=.9, trucks=(
        TU._tractor(1, {}, {"truck_long_round": 2, "truck_long_square": 1}, {"4x2": 1}, {}),), ways=(
        Way(1, {"semi_curtain_long": 1}, {"length": (10.0, 12.2), "axles": 2}, {"rear": {"tail_lift": .2}}),)),
    Use("showman", "Fairground and circus", {"motorway": 1, "town": 1.5, "farm": 1}, weight=1, schemes={"stripes": 6, "line": 4}, colours=("RAL 3020", "RAL 1021", "RAL 5010", "RAL 9010", "RAL 6029", "RAL 3003"), dirt=(.1, .4), same=.9, trucks=(_SHOW_RIGID,), ways=(
        Way(1, {"trailer_turning_flat": 1}, {"body": "box", "length": {7.1: 3, 7.6: 2}, "body_height": (2.3, 2.6), "body_walls": {"panels": 3, "smooth": 2}}),)),
    Use("small", "Behind a car or a van", {"town": 9, "site": 4, "farm": 4, "marina": 6, "industry": 1}, weight=3, schemes=WORN, colours=("RAL 9006", "RAL 7016", "RAL 9010"), dirt=(.1, .6), ways=(
        Way(1, {"trailer_car_flat": 1}, {"length": (3.0, 5.6), "axles": {1: 1, 2: 5}, "load": {"none": 4, "block": 3}, "load_length": (1.0, 2.6), "load_width": (.8, 1.6), "load_height": (.5, 1.3)}, pulled=False),)),   # (no car or van has a ball yet)
    # ---- their bodies come from 0884e – i and n: a row without ways is never drawn
    Use("timber", "Round timber", {"farm": 8, "motorway": 2, "port": 2}, weight=2),
    Use("animals", "Farm animals", {"farm": 6, "motorway": 2}, weight=2),
    Use("walking_floor", "Refuse, wood chips, peat on a walking floor", {"industry": 4, "motorway": 4, "farm": 2}, weight=2),
    Use("cars", "New cars", {"motorway": 4, "port": 6, "industry": 1}, weight=2),
    Use("boats", "Boats and yachts", {"marina": 14, "shipyard": 8, "motorway": .5, "quay": 1}, weight=1.5),
    Use("glass", "Glass and concrete walls, upright", {"site": 5, "motorway": 2, "industry": 2}, weight=1.5),
    Use("coils", "Steel in coils", {"motorway": 3, "industry": 4, "port": 4}, weight=2),
    Use("side_loader", "Containers set down by its own cranes", {"port": 3, "industry": 3, "farm": 1}, weight=1),
    Use("yard", "A quay's own trailers", {"quay": 12, "port": 8}, weight=1),
)


# --------------------------------------------------------------------------------------------- asking the table
def use(i: str) -> Optional[Use]:
    return next((u for u in USES if u.id == i), None)


def _there(w: Way, version: int, behind: bool) -> bool:
    return w.since <= version and (w.pulled if behind else w.alone)


def uses(place: str = "", behind: bool = False, version: int = VERSION, long_sets: bool = False) -> list:
    """The uses that can be drawn, at a place or anywhere, alone or ``behind`` a truck, the most common first."""
    got = [(u.places.get(place, 0) if place else u.weight, u) for u in USES if u.since <= version and (long_sets or not u.long) and any(_there(w, version, behind) for w in u.ways)]
    return [u for w, u in sorted(got, key=lambda e: (-e[0], e[1].id)) if w > 0]


def designs() -> set:
    """The starts the table builds from."""
    return {d for u in USES for w in u.ways for q in (w, w.second) if q for d in q.design}


# --------------------------------------------------------------------------------------------- what is held
class Hold(TU.Hold):
    """What the user holds: any choice of a trailer by its id (one value, several or how often each), its things as whole lists, and ``use`` · ``place`` ·
    ``design`` · ``kind`` · ``version`` · ``axle_count`` · ``long`` (metres over all, with the truck when there is one) · ``long_sets`` True · ``truck``: designs, or what is
    held of the truck ({"design": …, "crane": "any"}) · paint, dirt, state as for a truck. ``second``: the trailer behind it."""

    def __init__(self, hold: Optional[dict]):
        h = dict(hold or {})
        version = int(h.pop("version", None) or VERSION)
        self.long_sets = bool(h.pop("long_sets", False))
        truck = h.pop("truck", None)
        self.truck = dict(truck) if isinstance(truck, dict) else {} if truck in (None, "any") else {"design": truck}
        h.pop("group", None)
        super().__init__(h)
        self.version = version

    def misses(self, w: Way) -> int:
        n = 0
        held = self.of("design")
        n += held is not None and not set(held) & set(table(w.design, self.version))
        for name in self.h:
            t = w.choose.get(name)
            if name in ("body", "frame", "load") and t is None:
                from . import trailer_frame as F
                t = {F.STARTS.get(d, {}).get(name, "none" if name == "load" else ""): 1 for d in w.design}
            if isinstance(t, (dict, str)) and not set(self.of(name) if not isinstance(self.h[name], list) else ()) & set(t if isinstance(t, dict) else (t,)):
                n += 1
        return n


def _hold(h) -> Hold:
    return h if isinstance(h, Hold) else Hold(h)


# --------------------------------------------------------------------------------------------- one trailer
def random_trailer(seed: int, hold: Optional[dict] = None, only: Optional[tuple] = None) -> dict:
    """The trailer of this number, parked alone. ``only``: the only starts there are."""
    H = _hold(hold)
    for s, _k, u, t in _thrown(seed, H, False, only):
        if H.long[0] - 1e-6 <= length(t) <= H.long[1] + 1e-6:
            return _dress(seed, t, u, H)
    raise ValueError(NOTHING)


def _thrown(seed, H: Hold, behind: bool, only=None, tries: int = TRIES, fits=None):
    """(number, try, use, trailer), one after another: every one is sound by itself. ``fits(use, way)``: the ways that come into question."""
    if only is None and H.of("design") is None:                       # (what is on offer; a start held by its name is drawn all the same)
        only = tuple(d.id for i in sorted({SP.design(i).kind for i in designs()}) for d in SP.designs_of(i, offered=True))
    ways = _ways(H, behind, only, fits)
    for k in range(tries if ways else 0):
        s = f"{seed} t" if k == 0 else f"{seed} t~{k}"
        u = use(pick(s, "use", _weights(H, ways)))
        w = u.ways[pick(s, "way", [(n, w.weight) for n, w in enumerate(u.ways) if (u.id, n) in ways])]
        t = _throw(s, k, u, w, H, only, behind)
        if t is not None:
            yield s, k, (u, w), t


def _ways(H: Hold, behind: bool, only, fits=None) -> set:
    """{(use, number of its way)} that come nearest to what is held."""
    here, place, best = {}, H.h.get("place"), H.of("use")
    kinds = H.of("kind")
    for u in USES:
        if u.since > H.version or best is not None and u.id not in best or place and best is None and not u.places.get(place) or u.long and not (H.long_sets or best):
            continue
        for n, w in enumerate(u.ways):
            starts = [d for d in table(w.design, H.version) if (only is None or d in only) and (kinds is None or SP.design(d).kind in kinds)]
            if _there(w, H.version, behind) and starts and (fits is None or fits(u, w)):
                here[u.id, n] = H.misses(w)
    least = min(here.values(), default=0)
    return {k for k, m in here.items() if m == least}


def _weights(H: Hold, ways: set) -> list:
    h, place = H.h.get("use"), H.h.get("place")
    return [(u.id, h[u.id] if isinstance(h, dict) else (u.places.get(place, 0) if place else u.weight) or 1e-6) for u in USES if any(i == u.id for i, _n in ways)]


_NOT_CHOICES = ("design", "use", "place", "kind", "scheme", "colours", "kit", *SP._COMMON)


def _throw(s, k: int, u: Use, w: Way, H: Hold, only=None, behind: bool = False) -> Optional[dict]:
    """One trailer for this use and way, or None when something had to give way that makes it what it is."""
    v, kinds = H.version, H.of("kind")
    did = pick(s, "design", [(i, x) for i, x in H.among("design", table(w.design, v)).items() if SP.design(i) and (only is None or i in only) and (kinds is None or SP.design(i).kind in kinds)])
    if did is None:
        return None
    frame = SP.design(did).frame
    # (every choice stands in the text, so what follows from another one is never a first option by chance)
    t = {**SP.new(SP.design(did).kind, design=did), "use": u.id}
    keep, held_now = {"design"}, set()
    chosen = dict(w.choose)
    empty = draw(s, "load") < u.empty and "load" not in H.h
    for n in H.h:
        if n not in _NOT_CHOICES and n not in chosen:
            chosen[n] = None
    first = [n for n in ("coupling", "front", "frame", "body", "permit", "long_set") if n in chosen]
    for name in [*first, *(n for n in chosen if n not in first)]:
        f, want, held = frame.field(t, name), chosen[name], H.h.get(name)
        if name == "weight" and held is None and frame.value(t, "load") == "none":
            continue
        if f is None:
            if held is not None and not name.partition("_")[2]:
                return None
            continue
        if held is not None:
            if f.sort == "one":
                want = H.among(name, want if isinstance(want, dict) else {})
                got = pick(s, name, [(i, x) for i, x in want.items() if i in f.ids() and (t.get(name) == i or not frame.why_not(t, name, i))]) or pick(s, name, [(i, x) for i, x in want.items() if i in f.ids()])
            elif f.sort == "several":
                got = list(held)
            else:
                got = float(held if isinstance(held, (int, float)) else held[0])
            if got is None or not f.takes(got):
                return None
            t = frame._with(t, name, got)
            keep.add(name)
            held_now.add(name)
            continue
        if name == "load" and empty and "none" in f.ids():
            want = {"none": 1}
        if callable(want):
            want = want(t)
        if isinstance(want, tuple):
            lo, hi = want
            hi = max(lo, hi - (hi - f.lo) * k / TRIES) if H.long[1] < 900 else hi
            got = f.on_step(lo + (hi - lo) * draw(s, name)) if f.sort == "number" else None
        else:
            opts = table(want, v) if isinstance(want, dict) else {want: 1}
            if f.sort == "several":                                   # ("left": one of these, beside what else hangs there; the right one as it)
                got = pick(s, name, [(i, x) for i, x in opts.items() if f.option(i)])
                if got:
                    t = _side(t, frame, name, got)
                continue
            got = pick(s, name, [(i, x) for i, x in opts.items() if f.takes(i if f.sort == "one" else float(i))])
            got = got if f.sort == "one" else None if got is None else float(got)
        if got is None:
            return None
        t = frame._with(t, name, got)
        if name in ("load", "body", "frame", "permit", "long_set", "load_length", "pull"):
            keep.add(name)
    if frame.field(t, "legs") is not None and "legs" not in H.h:
        t = frame._with(t, "legs", "up" if behind else "down")
    n = _axles(t, frame)
    if not H.axle_count[0] <= n <= H.axle_count[1]:
        lo, hi = H.axle_count
        f = frame.field(t, "axles")
        front = n - int(frame.value(t, "axles") or n)
        want = max(lo, min(hi, n)) - front
        if "axles" in held_now or not f.takes(float(want)):
            return None
        t = frame._with(t, "axles", want)
        keep.add("axles")
    try:
        t = frame.give_way(t, {n for n in keep if t.get(n) is not None})[0]
    except ValueError:
        return None
    t = _things(s, t, frame, w, H)
    if w.second is not None:
        t = _second(s, k, t, u, w, H, behind)
    if t is None or not H.axle_count[0] <= _axles(t, frame) <= H.axle_count[1] or SP.problems(t) or SP.legal(t):
        return None
    return t


def _axles(t: dict, frame) -> int:
    lay = frame.layout(t)
    return lay.n + lay.nf


def _side(t: dict, frame, name: str, got: str) -> dict:
    """The guard or the skirt along the side: on both sides the same."""
    for side in (name, "right") if name == "left" else (name,):
        have = [e for e in frame.layout(t).listed(side) if entry(e)[0] not in ("skirt", "side_guard")]
        t = {**t, side: [*have, got]} if not frame.why_not({**t, side: have}, side, got) else t
    return t


def _things(s, t: dict, frame, w: Way, H: Hold) -> dict:
    """What hangs on it beside the usual things: each by its own chance, and only where it fits. ``"-ramps"``: the usual one stays away."""
    for name, chances in w.things.items():
        f = frame.field(t, name)
        if f is None or H.h.get(name) is not None:
            continue
        usual, chances = frame.layout(t).listed(name), table(chances, H.version)
        have = [e for e in usual if draw(s, name, "-" + entry(e)[0]) >= chances.get("-" + entry(e)[0], 0)]
        for i, chance in chances.items():
            if f.option(i) is None or i in [entry(e)[0] for e in usual]:
                continue
            if draw(s, name, i) < chance and not frame.why_not({**t, name: list(have)}, name, i):
                have.append(i)
        if have != usual:
            t = {**t, name: have}
    return t


def _second(s, k: int, t: dict, u: Use, w: Way, H: Hold, behind: bool) -> Optional[dict]:
    """With the trailer that hangs behind it."""
    held = H.h.get("second")
    b = held if isinstance(held, dict) else _throw(f"{s} 2", k, u, w.second, Hold({"version": H.version}), behind=True)
    if b is None:
        return None
    both = {**t, "trailer": b}
    return None if SP.problems(both) else both


def length(sp: dict) -> float:
    """Metres over all, of a trailer or a truck with everything behind it."""
    row = SP.train(sp)
    sizes = [(SP.design_of(v).size(v), x) for v, x in row]
    return max(z.front + x for z, x in sizes) - min(z.rear + x for z, x in sizes)


# --------------------------------------------------------------------------------------------- behind a truck that fits
def _pullers(u: Use, w: Way, how: str) -> list:
    """The ways of a truck that can pull it: [TU.Way]. A tractor before a king pin, a truck with a body before a drawbar."""
    rows = w.trucks or u.trucks or (TU.use(u.id).ways if TU.use(u.id) else ())
    return [q for q in rows if q.kind == "truck" and (q.body == "tractor") == (how == "fifth_wheel")]


def _types(H: Hold) -> tuple:
    """The trucks on offer, or those that are held by their names."""
    held = TU.Hold(H.truck).of("design")
    return tuple(d.id for d in SP.designs_of("truck", offered=held is None) if d.frame is not None and (held is None or d.id in held))


def _fits_length(sp, hold):
    """Include the cab and whatever projects past the rearmost deck."""
    t = sp["trailer"]
    special = SP.design_of(t).frame.layout(t).size().special
    limit = 99. if special else 25.25 if t.get("trailer") else 18.75
    return hold.long[0] - 1e-6 <= length(sp) <= min(hold.long[1], limit) + 1e-6


def _truck(s, k: int, u: Use, w: Way, trailer: dict, H: Hold, types: tuple) -> Optional[dict]:
    """One truck before this trailer; nothing of the trailer gives way."""
    how = SP.trait(trailer, "hitch")[0]
    hold = {**H.truck, "trailer": trailer}
    if how == "drawbar":
        hold["rear"] = ["drawbar"]
    elif how != "fifth_wheel":
        return None
    T = TU.Hold(hold)
    ways = [(n, q) for n, q in enumerate(_pullers(u, w, how)) if q.since <= T.version]
    least = min((_truck_misses(T, q, types) for _n, q in ways), default=0)
    n = pick(s, "truck way", [(n, q.weight) for n, q in ways if _truck_misses(T, q, types) == least])
    if n is None:
        return None
    q = dict(ways)[n]
    held = T.of("design")
    if held is not None and not set(q.design) & set(held):
        q = replace(q, design={i: 1 for i in held})
    # (a truck's own use names what it is dressed for: the trailer's when the truck table has it)
    got = TU._throw(f"{s} truck", k, replace(TU.use("curtain"), id=u.id, empty=u.empty), q, T, set(types))
    if got is None or _bare(got.get("trailer")) != _bare(trailer) or SP.problems(got) or SP.legal(got) or not _fits_length(got, H):
        return None
    return got


def _truck_misses(T, q, types) -> int:
    return T.misses(replace(q, trailer={"": 1})) + (not set(q.design) & set(types))


def _bare(t) -> Optional[str]:
    return t and str(sorted((k, v) for k, v in t.items() if k not in ("paint", "dirt", "state", "seed", "plate")))


def random_combination(seed: int, hold: Optional[dict] = None, only: Optional[tuple] = None) -> dict:
    """A truck with the trailer of this number behind it: ``sp["trailer"]``. ``hold["truck"]`` = what is held of the truck."""
    H = _hold(hold)
    types = _types(H)
    if types:
        for s, k, (u, w), t in _thrown(seed, H, True, only):
            for j in range(4):
                got = _truck(f"{s}.{j}" if j else s, k, u, w, t, H, types)
                if got is not None:
                    return _dress(seed, got, (u, w), H)
    raise ValueError("No truck with a trailer fits what is held")


def truck_for(seed: int, trailer: dict, hold: Optional[dict] = None) -> dict:
    """Another truck before this trailer, which stays as it is – but for its legs, which go up."""
    H = Hold({"truck": hold or {}})
    u = use(trailer.get("use")) or next((u for u in USES if any(trailer.get("design") in w.design and w.pulled for w in u.ways)), use("curtain"))
    ways = [w for w in u.ways if trailer.get("design") in w.design] or u.ways
    t = SP.change(trailer, legs="up") if SP.field_of(trailer, "legs") else trailer
    types = _types(H)
    for k in range(TRIES if types else 0):
        s = f"{seed} for" if k == 0 else f"{seed} for~{k}"
        got = _truck(s, k, u, ways[k % len(ways)], t, H, types)
        if got is not None:
            out = _dress(seed, got, (u, None), H)
            return {**out, "trailer": t, "paint": out["paint"]}
    raise ValueError("No truck fits this trailer")


def trailer_for(seed: int, truck: dict, hold: Optional[dict] = None) -> dict:
    """Another trailer behind this truck, which stays as it is."""
    H = _hold(hold)
    have = set(SP.trait(truck, "couplings"))
    bare = {k: v for k, v in truck.items() if k != "trailer"}

    def fits(u, w):
        return any(truck["design"] in q.design and truck.get("body") == q.body for how in have for q in _pullers(u, w, how))
    for _s, _k, (u, w), t in _thrown(seed, H, True, tries=5 * TRIES, fits=fits):
        if SP.trait(t, "hitch")[0] not in have:
            continue
        got = {**bare, "trailer": t}
        if not SP.problems(got) and not SP.legal(got) and not SP.design_of(truck).frame.faults(got) and _fits_length(got, H):
            return {**bare, "trailer": _dress(seed, got, (u, w), H)["trailer"]}
    raise ValueError("No trailer fits this truck")


# --------------------------------------------------------------------------------------------- paint, dirt, lamps
def _dress(seed, sp: dict, way: tuple, H: Hold) -> dict:
    """Paint, dirt, lamps and plates of all of them: the truck table's rules, every trailer behind another in the same paint."""
    u = way[0]
    h = {n: v for n, v in H.h.items() if n in ("scheme", "colours", "kit", "paint", "dirt", "state")}
    alone = SP.get(sp["kind"]).group == "trailer"
    second = sp.get("trailer") if alone else (sp.get("trailer") or {}).get("trailer")
    if alone:
        out = TU._dress(f"{seed} trailer", {k: v for k, v in sp.items() if k != "trailer"}, u, TU.Hold(h))
        out["seed"], out["state"] = seed, h.get("state") or "OFF"     # (nothing feeds its lamps)
        first = out
    else:
        out = TU._dress(seed, sp, u, TU.Hold({**{n: v for n, v in H.truck.items() if n in ("scheme", "colours", "kit", "paint", "dirt", "state")}, **h}))
        first = out["trailer"]
    if isinstance(second, dict):
        first["trailer"] = {**second, **{n: first[n] for n in ("paint", "dirt", "state")}, "seed": seed, "plate": _plate(f"{seed} second")}
    return out


def _plate(seed) -> str:
    from . import paint
    return paint.plate_text(seed)


# --------------------------------------------------------------------------------------------- a row of them; who goes along
def set_up(sp: dict) -> tuple:
    """What a trailer is built like, without its paint: equal = the same one."""
    if SP.get(sp["kind"]).group != "trailer":
        return (*TU.set_up(sp), set_up(sp["trailer"]) if sp.get("trailer") else ())
    s = SP.design_of(sp).size(sp)
    return (sp["design"], sp.get("body"), round(s.length, 1), round(s.height, 1), _axles(sp, SP.design_of(sp).frame), sp.get("load"), *(str(sp.get(n)) for n in ("left", "under", "rear", "edge", "neck_things")),
            set_up(sp["trailer"]) if sp.get("trailer") else ())


def several(n: int, seed: int, hold: Optional[dict] = None, fleet: bool = False, behind: bool = False) -> list:
    """``n`` trailers in a row (``behind``: each with its truck): none is the same as one of the nine before it. ``fleet``: one owner's – one paint, one start –, each built
    differently as far as there are different ones."""
    out, seen, hold, make = [], [], dict(hold or {}), random_combination if behind else random_trailer
    for k in range(n):
        best = None
        for q in range(40):
            sp = make(int(draw(seed, "trailers", k, q) * 2 ** 31), hold)
            key = set_up(sp) if fleet else (*set_up(sp), sp["paint"].get("scheme"), sp["paint"].get("c1"))
            last = max((i for i, e in enumerate(seen) if e == key), default=-1)
            if best is None or last < best[0]:
                best = (last, sp, key)
            if last < 0 or not fleet and last <= k - APART:
                break
        if fleet and k == 0:
            t = best[1]["trailer"] if behind else best[1]
            hold = {**hold, "paint": best[1]["paint"], "design": t["design"], "use": t["use"]}
        out.append(best[1])
        seen.append(best[2])
    return out


def escorts(sp: dict) -> dict:
    """{"front": cars before it, "rear": cars behind it}: for the picture. An estimate – every country and road has rules of its own."""
    row = SP.train(sp)
    if not any(SP.design_of(v).size(v).special for v, _x in row):
        return {"front": 0, "rear": 0}
    wide, long = max(SP.design_of(v).size(v).width for v, _x in row), length(sp)
    return {"front": int(wide > 3.5 or long > 45.0), "rear": int(wide > 3.0 or long > 27.0)}
