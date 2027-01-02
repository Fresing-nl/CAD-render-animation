"""What a truck is for (task 0883l; no Blender): the randomizer starts here, not from single choices.

A **use** (``Use``) is a row: how often it is seen, at which places, its paint, dirt and lamps, and one or more **ways** (``Way``) to be built:
types, axles, body or trailer, lengths, things on it. Only what the table names is ever drawn, with the table's own weights.

    random_truck(seed, hold)        one vehicle; ``spec.random_spec`` comes here for every kind that has ways
    several(n, seed, hold, …)       a row of them: no two alike within ten, or a fleet in one paint
    uses(place), PLACES, VERSION    for a page

**Same number, same truck, later too.** Every row and every option may say since which version of the table it is there: ``(5, 2)`` = weight 5
from version 2 on. ``hold["version"]`` = the table as it was then. Once a version is on ``main`` nothing in it changes: something new
gets ``VERSION + 1`` (``tests/test_truck_uses.py`` holds the old ones). How to add a use: ``tasks/0883/USES.md``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from . import spec as SP
from .spec import draw, entry, pick

VERSION = 7                             # 7: fittings by use · 6: one finish throughout a Full cab
                                        # 2: ready-mixed concrete (0894b) · 3: tanks, cleaning, waste, feed (0894e) · 4: recovery, road works, work at height (0894f)
PLACES = {"motorway": "Motorway", "town": "Town", "industry": "Industrial estate", "port": "Port road", "quay": "Quay", "site": "Building site",
          "wind": "Wind farm site", "farm": "Farm road"}
TRIES = 80                              # so many trucks are thrown before "No vehicle fits what is held"
APART = 10                              # neighbours: none of the last nine is the same


@dataclass(frozen=True)
class Way:
    """One way to build a vehicle for a use. A table is {id: weight} or {id: (weight, since)}."""
    weight: float
    design: dict                        # the types
    body: str = "tractor"
    axles: dict = field(default_factory=dict)
    trailer: dict = field(default_factory=dict)     # designs of trailers; {} = none
    choose: dict = field(default_factory=dict)      # any other choice: a table, a pair (from, to) for a number, or one value
    things: dict = field(default_factory=dict)      # {"roof": {"beacons": chance}}: beside the usual ones; "-spoiler": a usual one that stays away with this chance
    load: dict = field(default_factory=dict)        # the trailer's own choices, as ``choose``
    kind: str = "truck"
    since: int = 1


@dataclass(frozen=True)
class Use:
    id: str
    label: str
    places: dict                        # {place: how often it is seen there}
    ways: tuple = ()                    # () = its body is not made yet: never drawn
    weight: float = 1.0                 # how often it is seen when no place is said
    schemes: dict = field(default_factory=lambda: PLAIN)
    colours: tuple = ()                 # () = as on the road
    dirt: tuple = (.05, .45)
    empty: float = .3                   # how many run without a load
    lamps: str = "AUTO"
    same: float = .5                    # how many trailers wear the truck's own colours
    since: int = 1


# --------------------------------------------------------------------------------------------- paint and types that come back
PLAIN = {"white": 34, "one": 36, "line": 8, "cab": 14, "stripes": 8}
FIRM = {"white": 20, "one": 40, "line": 14, "stripes": 14, "cab": 12}
BUILD = {"contractor": 34, "one": 40, "white": 16, "cab": 10}
LONG = {"truck_long_round": 6, "truck_long_square": 2, "truck_electric": .5}
TOWN = {"truck_town": 6, "truck_electric": 1.5, "truck_long_square": .7}
WORK = {"truck_site": 6, "truck_long_square": 2}
SMALL_TOWN = {"4x2": 8, "6x2_steered": 2}
ROAD_TRACTOR = {"4x2": 9, "6x2": 1, "6x2_pusher": 1}
AIR = {"roof": {"spoiler": .75, "light_bar": .15, "horns": .15}}
OPEN = {"-spoiler": 1.0}                # behind this cab stands nothing tall
SITE = {"roof": {**OPEN, "beacons": .8, "light_bar": .2}, "front": {"bull_bar": .03}, "behind": {"intake": .3}}
LOW = {"-deflectors": 1.0}              # … and its trailer is low
BEACON = {"roof": {**OPEN, "beacons": 1.0}}
WARN = {"roof": {**OPEN, "beacons": 1.0, "light_bar": .35}, "front": {"bull_bar": .03}, "behind": {**LOW, "rack": .4}}
STEEL = {"springs": {"steel": 7, "air": 3}, "tread": {"site": 8, "road": 2}, "rim": {"site": 5, "steel": 4}, "height": {"normal": 5, "high": 3}}
DRUM = {**STEEL, "body_drum_look": {"plain": 6, "wind": 4, "bands": 3, "halves": 2, "ring": 2, "fields": 1}, "body_style": {"modern": 6, "side": 3}, "body_tank": {"large": 5, "small": 4},
        "body_tank_look": {"paint": 5, "alu": 3, "white": 2}, "body_ladder_look": {"body": 5, "galv": 3, "alu": 2}, "body_stand": {"body": 6, "grey": 2, "chassis": 2}, "body_loose": {"two": 6, "one": 3},
        "body_chute_look": {"plastic": 5, "steel": 4}, "body_rack": {"left": 5, "right": 4}, "body_lights": {"both": 5, "beacon": 2, "work": 2}, "body_camera": {"no": 5, "yes": 3}, "body_used": {"worked": 6, "caked": 2, "new": 1}}
# the bodies' own choices as they are seen (0894e); what is not named stays at its first one
FUEL = {"body_style": {"flat": 6, "oval": 4}, "body_finish": {"paint": 7, "bright": 3}, "body_livery": {"slash": 5, "plain": 5, "band": 4}, "body_works": {"rear": 7, "side": 4},
    "body_reels": {"two": 6, "one": 4}, "body_goods": {"diesel": 7, "petrol": 3, "none": 1}, "body_apron": {"panel": 7, "rail": 3}, "body_tubes": {"yes": 5, "no": 4},
    "body_boxes": {"yes": 7, "no": 3}, "body_ladder": {"front": 6, "rear": 4}, "body_used": {"worked": 6, "new": 3, "dirty": 1}}
MILK = {"body_style": {"oval": 6, "round": 4}, "body_finish": {"bright": 8, "paint": 2}, "body_livery": {"band": 6, "plain": 4}, "body_side": {"lockers": 6, "rail": 3, "hose": 3},
    "body_works": {"shutter": 6, "flap": 4}}
WATER = {"body_style": {"round": 6, "oval": 5}, "body_livery": {"plain": 6, "band": 4, "slash": 2}, "body_hoops": {"tank": 7, "second": 3}, "body_gun": {"front": 5, "rear": 3, "none": 4},
    "body_spray": {"fans": 6, "bar": 5, "none": 1}, "body_reel": {"yes": 6, "no": 4}, "body_racks": {"yes": 6, "no": 4}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
SILO = {"body_style": {"cones": 6, "tipping": 3}, "body_finish": {"paint": 6, "bright": 4}, "body_livery": {"plain": 6, "band": 3, "roof": 3}, "body_apron": {"rail": 5, "panel": 5, "hoses": 4},
    "body_ladder": {"front": 6, "rear": 4}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
SEWER = {"body_style": {"sewer": 6, "suction": 4}, "body_sides": {"open": 6, "panel": 5}, "body_boom": {"yes": 8, "no": 3}, "body_livery": {"plain": 6, "band": 4, "low": 3},
    "body_used": {"worked": 6, "new": 3, "dirty": 2}}
SWEEP = {"body_style": {"sloping": 6, "upright": 4}, "body_hose": {"yes": 6, "no": 4}, "body_livery": {"plain": 6, "low": 4, "front": 2}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
GRIT = {"body_carries": {"salt": 6, "empty": 3}, "body_top": {"grid": 6, "cover": 4}, "body_finish": {"paint": 6, "stainless": 5}, "body_brine": {"yes": 7, "no": 3},
    "body_style": {"bright": 5, "grey": 4}, "body_legs": {"yes": 5, "no": 5}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
DIG = {"body_sides": {"ribs": 6, "smooth": 5}, "body_livery": {"plain": 6, "band": 3, "low": 3, "house": 2}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
GLASS = {"body_chambers": {"three": 6, "two": 4}, "body_carries": {"glass": 7, "empty": 3}, "body_sides": {"ribs": 6, "smooth": 4}, "body_livery": {"plain": 6, "frame": 4, "gate": 3},
    "body_top": {"open": 6, "net": 5}, "body_bank": {"bell": 6, "pit": 5}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
FOOD = {"body_style": {"open": 6, "closed": 5}, "body_cover": {"sheet": 6, "none": 4}, "body_livery": {"plain": 6, "band": 3, "hoops": 3, "lid": 2}, "body_bins": {"two": 6, "one": 3},
    "body_bin_look": {"brown": 6, "green": 4, "grey": 3}, "body_carries": {"waste": 6, "empty": 4}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
FEED = {"body_unload": {"auger": 6, "blower": 5}, "body_chambers": {"five": 6, "three": 3, "four": 4, "six": 3}, "body_finish": {"bare": 7, "paint": 4},
    "body_livery": {"plain": 5, "band": 4, "top": 3}, "body_carries": {"feed": 7, "empty": 2}, "body_used": {"worked": 6, "new": 3, "dirty": 2}}
GAS = {"body_style": {"propane": 7, "cold": 4}, "body_livery": {"plain": 5, "band": 4, "ring": 3, "tail": 3}, "body_finish": {"bare": 6, "paint": 4}, "body_signs": {"yes": 9, "none": 1},
    "body_used": {"worked": 5, "new": 5, "dirty": 1}}
R_SIDE = {"body_kerb": {"right": 7, "left": 3}, "body_style": {"round": 7, "ribs": 4}, "body_livery": {"plain": 6, "band": 4, "hopper": 3},
    "body_bin_look": {"green": 6, "grey": 5, "blue": 4, "brown": 3}, "body_carries": {"waste": 6, "empty": 4}, "body_used": {"worked": 6, "new": 2, "dirty": 2}}
R_FRONT = {"body_style": {"round": 6, "ribs": 4}, "body_livery": {"plain": 6, "band": 4, "arms": 4}, "body_carries": {"waste": 6, "empty": 4}, "body_used": {"worked": 6, "new": 2, "dirty": 2}}
R_CRANE = {"body_lifter": {"arms": 5, "comb": 4, "none": 4}, "body_livery": {"plain": 6, "frames": 4}, "body_used": {"worked": 6, "new": 2, "dirty": 2}}
R_DRUM = {"body_livery": {"plain": 6, "ring": 4, "frames": 3}, "body_bin_look": {"grey": 5, "green": 4, "blue": 3, "black": 2}, "body_used": {"worked": 6, "new": 2, "dirty": 2}}
# … (0894f)
BED = {"body_carries": {"none": 5, "car": 6, "crate": 1}, "body_car": {"hatch": 5, "small": 3, "saloon": 3, "estate": 3, "suv": 3}, "body_car_paint": {"red": 3, "silver": 4, "white": 4, "blue": 3, "dark": 4},
    "body_style": {"alu": 7, "steel": 3}, "body_fork": {"yes": 5, "no": 5}, "body_rails": {"no": 6, "up": 4}, "body_stripes": {"yes": 8, "no": 2}, "body_used": {"worked": 6, "new": 2, "dirty": 2}}
TOW = {"body_shutters": {"flap": 6, "roller": 4}, "body_dollies": {"yes": 6, "no": 4}, "body_stripes": {"yes": 8, "no": 2}}
HEAVY = {"body_boom": {"fixed": 6, "turning": 4}, "body_grip": {"forks": 6, "frames": 4}, "body_shutters": {"flap": 6, "roller": 4}, "body_spare": {"yes": 4, "no": 6}, "body_trim": {"no": 6, "yes": 4}}
CONES = {"body_style": {"lockers": 6, "board": 4}, "body_carries": {"cones": 5, "mixed": 5, "signs": 3, "empty": 1}, "body_board": {"folded": 8, "none": 2}, "body_back": {"yellow": 6, "white": 3, "grey": 2},
    "body_well": {"none": 6, "right": 2, "left": 2}, "body_shutters": {"flap": 5, "roller": 5}}
MEND = {"body_kind": {"chute": 6, "arm": 4}, "body_stripes": {"yes": 9, "no": 1}}
TAR = {"body_skin": {"alu": 7, "body": 4}, "body_seat": {"yes": 6, "no": 4}, "body_stripes": {"yes": 9, "no": 1}}
LINES = {"body_kind": {"kettles": 6, "tanks": 5}, "body_paint": {"white": 8, "yellow": 2}, "body_seat": {"left": 5, "right": 5}, "body_roof": {"yes": 6, "no": 4}, "body_arrow": {"yes": 7, "no": 3}}
REACH = {"body_basket": {"fixed": 6, "wide": 4, "glass": 1}, "body_deck": {"sides": 5, "chests": 4, "plain": 3}, "body_inner": {"paint": 5, "grey": 3, "white": 2, "black": 1}, "body_hoses": {"chain": 6, "pipes": 4}}
CLOSED = {"body_look": {"smooth": 5, "posts": 2, "ribbed": 1}, "body_side_door": {"none": 6, "right": 2, "left": .5}}
STEERED = {"4x2": 5, "6x2": 2, "6x2_steered": 4}
HEAP = {"gravel": 4, "sand": 3}
SMOOTH = {"springs": "air", "tread": "road", "height": {"normal": 1}}


def _tractor(weight, trailer, design=LONG, axles=ROAD_TRACTOR, things=AIR, **more) -> Way:
    return Way(weight, design, "tractor", axles, trailer, things=things, **{"choose": SMOOTH, **more})


USES = (
    # ---- goods on the road
    Use("curtain", "Goods across Europe, curtain side", {"motorway": 30, "industry": 14, "port": 5, "town": 1}, weight=20, ways=(
        _tractor(9, {"semi_curtain_long": 6, "semi_curtain_boards": 2}),
        Way(3, {**LONG, "truck_town": 3}, "curtain", STEERED, choose={**SMOOTH, "body_length": (6.6, 9.0), "body_height": (2.5, 2.9), "body_look": {"straps": 5, "boards": 2, "smooth": 1.5}}, things={"rear": {"drawbar": .4, "tail_lift": .25}}),
        Way(1.5, LONG, "swap", {"6x2": 6, "4x2": 2}, choose={**SMOOTH, "body_kind": {"box": 3, "curtain": 2}}, things={"rear": {"drawbar": .7}}))),
    Use("cold", "Refrigerated goods", {"motorway": 14, "industry": 6, "port": 4, "town": 1}, weight=9, schemes=FIRM, ways=(
        _tractor(9, {"semi_reefer_long": 1}),
        Way(4, {"truck_long_square": 3, "truck_long_round": 2, "truck_town": 4}, "reefer", STEERED, choose={**SMOOTH, "body_length": (6.2, 8.6), "body_height": (2.3, 2.7), "body_unit": {"front": 5, "under": 1}, "body_look": {"smooth": 3, "steel": 2},
            "body_side_door": {"none": 4, "right": 2}}, things={"rear": {"tail_lift": .5, "drawbar": .1}}))),
    Use("parcels", "Parcels", {"motorway": 9, "industry": 9, "town": 9}, weight=9, schemes=FIRM, dirt=(.05, .3), same=.8, ways=(
        _tractor(4, {"semi_box_long": 1}),
        Way(6, TOWN, "box", SMALL_TOWN, choose={"body_length": (5.2, 7.2), "body_height": (2.3, 2.6), **CLOSED, "body_rear": {"roller": 3, "double": 1}}, things={"rear": {"tail_lift": .6}}),
        Way(2, LONG, "swap", {"6x2": 6, "4x2": 2}, choose={**SMOOTH, "body_kind": "box"}, things={"rear": {"drawbar": .8}}))),
    Use("shops", "Supermarket, in town", {"town": 12, "motorway": 4, "industry": 5}, weight=7, schemes=FIRM, dirt=(.03, .25), empty=.4, same=.9, ways=(
        _tractor(4, {"semi_reefer_town": 1}, {"truck_electric": 4, "truck_long_round": 1, "truck_long_square": 3}, {"4x2": 1}),
        Way(5, {"truck_town": 5, "truck_electric": 2}, "reefer", {"4x2": 6, "6x2_steered": 5}, choose={**SMOOTH, "height": {"normal": 1, "low": 2}, "body_length": (6.2, 8.4), "body_height": (2.3, 2.5), "body_unit": {"front": 3, "under": 2},
            "body_look": {"smooth": 3, "steel": 1}, "body_side_door": {"none": 3, "right": 1}}, things={"rear": {"tail_lift": 1.0}}),
        Way(2, {"truck_town": 5, "truck_electric": 2}, "box", {"4x2": 6, "6x2_steered": 5}, choose={**SMOOTH, "height": {"normal": 1, "low": 2}, "body_length": (6.2, 8.4), "body_height": (2.3, 2.5), **CLOSED}, things={"rear": {"tail_lift": 1.0}}))),
    Use("drinks", "Drinks to shops and pubs", {"town": 5, "industry": 3, "motorway": 2}, weight=3, schemes=FIRM, dirt=(.05, .3), same=.9, ways=(
        Way(5, {"truck_town": 6, "truck_long_square": 1, "truck_electric": 1}, "beverage", {"4x2": 5, "6x2_steered": 4}, choose={**SMOOTH, "body_length": (6.0, 8.0), "body_height": (2.2, 2.4), "body_look": {"swing": 3, "shutters": 2, "alu": 1}},
            things={"rear": {"drawbar": .3}}),)),
    Use("furniture", "Furniture and moving house", {"town": 5, "motorway": 4, "industry": 3}, weight=4, schemes=FIRM, dirt=(.05, .3), ways=(
        Way(7, {"truck_town": 5, "truck_long_square": 1, "truck_long_round": 2}, "furniture", {"4x2": 8, "6x2_steered": 1},
            choose={**SMOOTH, "height": {"low": 3, "normal": 1}, "body_length": (7.0, 9.2), "body_height": (2.6, 3.0), "body_over": {"yes": 3, "no": 3}, "body_look": {"smooth": 3, "band": 2}, "body_side_doors": {"one": 3, "two": 1.5, "none": 1}},
            things={"rear": {"tail_lift": .5, "drawbar": .25}}),)),
    Use("container", "Containers to and from the port", {"port": 36, "quay": 16, "motorway": 9, "industry": 7}, weight=8, dirt=(.1, .5), empty=.25, same=0.0, ways=(
        _tractor(9, {"semi_container_long": 6, "semi_container_short": 1}, {"truck_long_square": 5, "truck_long_round": 4, "truck_electric": .5}, things={"roof": {"horns": .1, "beacons": .15}},
                 load={"load": {"none": 2, "c20": 2, "c40": 5, "c45": 2}}),
        Way(1.5, {"truck_long_square": 4, "truck_long_round": 2, "truck_town": 1}, "container", {"6x2": 4, "6x2_steered": 3, "4x2": 1}, choose={**SMOOTH, "body_kind": {"c20": 5, "high": 1, "none": 1}}, things={"rear": {"drawbar": .6}}))),
    Use("steel", "Steel, pipes and beams", {"motorway": 5, "industry": 6, "port": 5, "quay": 6, "site": 4}, weight=4, dirt=(.1, .5), ways=(
        _tractor(6, {"semi_flat_long": 5, "semi_flat_step": .6, "semi_long_flat": 1.5}, {"truck_long_round": 4, "truck_long_square": 4}, {"4x2": 5, "6x2": 3, "6x4": 1}, {"behind": {**LOW, "rack": .4}, "roof": {**OPEN, "beacons": .3, "horns": .15}}),
        Way(3, {"truck_long_square": 5, "truck_long_round": 2, "truck_site": 1}, "long_goods", {"6x2_steered": 5, "6x2": 3, "6x4": 1}, choose={"height": {"normal": 1}, "crane": {"loader": 3, "none": 2}, "crane_at": {"behind_cab": 1}, "crane_size": {"m": 3, "l": 2},
            "body_length": (6.2, 8.4), "body_look": {"wood": 3, "steel": 1, "paint": 1}, "body_post_height": (.9, 1.4), "body_cargo": {"pipes": 3, "beams": 3, "bars": 3}}, things={"roof": {**OPEN, "beacons": .3}, "rear": {"drawbar": .3}}))),
    # ---- building
    Use("builder", "Builder's merchant, with a crane", {"site": 11, "town": 4, "industry": 5, "motorway": 2, "farm": 2}, weight=6, schemes=BUILD, dirt=(.12, .55), ways=(
        Way(5, {"truck_long_square": 4, "truck_site": 4}, "drop_side", {"4x2": 3, "6x2_steered": 7, "6x2": 2, "6x4": 2, "8x4": 1}, choose={"height": {"normal": 1}, "crane": "loader", "crane_at": {"behind_cab": 6, "rear": 3},
            "crane_size": {"s": 4, "m": 5, "l": 1}, "body_length": (6.0, 7.4), "body_side_height": (.4, .6), "body_look": {"alu": 4, "paint": 2}, "body_stakes": {"low": 4, "tall": 1}, "body_cargo": {"pallets": 6, "sand": 1, "gravel": 1}},
            things={"roof": {**OPEN, "beacons": .5}, "rear": {"drawbar": .4}}),
        Way(3, {"truck_long_square": 4, "truck_site": 4}, "flat", {"4x2": 3, "6x2_steered": 7, "6x2": 2, "6x4": 2, "8x4": 1}, choose={"height": {"normal": 1}, "crane": "loader", "crane_at": {"behind_cab": 3, "rear": 5}, "crane_size": {"s": 4, "m": 5, "l": 1},
            "body_length": (6.0, 7.4), "body_look": {"wood": 3, "alu": 2, "steel": 2}, "body_head": {"boards": 3, "mesh": 2}, "body_cargo": {"pallets": 1}}, things={"roof": {**OPEN, "beacons": .5}, "rear": {"drawbar": .4}}))),
    Use("sand", "Sand, gravel and asphalt", {"site": 34, "motorway": 4, "industry": 4, "quay": 3, "farm": 4, "wind": 9}, weight=9, schemes=BUILD, dirt=(.3, .9), empty=.5, same=.6, ways=(
        Way(7, {"truck_site": 8, "truck_long_square": 1}, "tipper", {"6x4": 5, "8x4": 12, "8x4_three": 2, "4x4": .5, "6x6": .7, "10x4": .7}, choose={**STEEL, "body_length": (4.4, 6.0), "body_height": (.8, 1.4), "body_shape": {"square": 3, "half_round": 4}, "body_look": {"ribs": 2, "smooth": 1}, "body_cover": {"none": 2, "tarp": 1}, "body_cargo": HEAP}, things=SITE),
        Way(2, {"truck_site": 6, "truck_long_square": 2}, "tipper_three", {"6x4": 5, "4x2": 2, "4x4": 1, "8x4": 2}, choose={**STEEL, "body_length": (4.4, 5.6), "body_height": (.7, 1.0), "body_look": {"steel": 3, "alu": 2}, "crane": {"none": 3, "loader": 1},
            "crane_at": {"behind_cab": 1}, "crane_size": {"s": 2, "m": 3}, "body_cargo": {**HEAP, "soil": 3}}, things={**SITE, "rear": {"drawbar": .4}}),
        Way(1.5, {"truck_site": 8, "truck_long_square": 1}, "tipper", {"8x4": 5, "6x4": 3}, choose={**STEEL, "body_length": (4.8, 5.8), "body_height": (1.0, 1.4), "body_shape": "insulated", "body_cover": "tarp", "body_cargo": {"asphalt": 1}}, things=SITE),
        _tractor(4, {"semi_tipper_round": 6, "semi_tipper_box": 1}, {"truck_site": 3, "truck_long_round": 3, "truck_long_square": 3}, {"4x2": 6, "6x4": 2}, {"roof": {**OPEN, "beacons": .5}, "behind": LOW}))),
    Use("skips", "Skips and roll-off containers", {"site": 9, "town": 4, "industry": 7, "motorway": 1.5, "farm": 1}, weight=4, schemes=BUILD, dirt=(.25, .8), ways=(
        Way(5, {"truck_site": 3, "truck_town": 3, "truck_long_square": 2}, "skip_loader", {"4x2": 8, "6x2_steered": 1}, choose={"body_kind": {"open": 5, "lid": 1, "stack": 1.5}, "body_cargo": {"rubble": 4, "soil": 3, "sand": 1}}, things={"roof": {**OPEN, "beacons": .8}}),
        Way(5, {"truck_site": 4, "truck_long_square": 4, "truck_long_round": 1}, "hook_lift", {"6x2_steered": 5, "6x4": 4, "8x4": 2}, choose={"body_length": (5.6, 6.6), "body_kind": {"open": 5, "closed": 1}, "body_height": (.9, 2.0),
            "body_cargo": {"rubble": 4, "soil": 3, "gravel": 1}}, things={"roof": {**OPEN, "beacons": .8}, "rear": {"drawbar": .35}}))),
    Use("concrete", "Ready-mixed concrete", {"site": 14, "town": 2, "industry": 2, "wind": 8}, weight=4, schemes=BUILD, dirt=(.3, .8), ways=(
        Way(7, {"truck_site": 8, "truck_long_square": 1}, "mixer", {"8x4": 1}, choose={**DRUM, "body_length": (6.4, 7.05)}, things=SITE, since=2),
        Way(3, {"truck_site": 6, "truck_town": 1}, "mixer", {"6x4": 1}, choose={**DRUM, "body_length": (5.75, 6.05)}, things=SITE, since=2)), since=2),
    Use("powder", "Cement, lime and flour in a silo", {"motorway": 4, "industry": 4, "site": 5, "port": 1, "wind": 2}, weight=3, dirt=(.15, .55), same=.3, ways=(
        _tractor(6, {"semi_tank_silo": 1}, {"truck_long_round": 4, "truck_long_square": 3, "truck_site": 1}, things={"roof": {**OPEN, "horns": .1}}),
        Way(3, {"truck_site": 4, "truck_long_square": 3}, "silo", {"6x4": 4, "6x2": 1, "8x4": 5}, choose={**SILO, "body_length": (6.0, 7.8)}, things={"roof": {**OPEN, "beacons": .3}, "rear": {"drawbar": .4}}, since=3))),
    # ---- the town's own work
    # (the usual rear loader, ``refuse``, waits for the owner's OK: 0894b)
    Use("refuse", "Refuse collection", {"town": 9, "industry": 3}, weight=4, dirt=(.2, .6), lamps="WORKING", ways=(
        Way(3, {"truck_town": 6, "truck_electric": 1}, "refuse_side", {"6x2_steered": 6, "6x2": 1}, choose={**SMOOTH, **R_SIDE, "body_length": (6.0, 7.2)}, things=BEACON, since=3),
        Way(2, {"truck_town": 2, "truck_site": 3}, "refuse_front", {"6x4": 4, "8x4": 1}, choose={**R_FRONT, "body_length": (6.2, 7.0)}, things=BEACON, since=3),
        Way(3, {"truck_town": 6, "truck_site": 1}, "refuse_crane", {"6x2_steered": 6, "6x2": 1}, choose={**R_CRANE, "crane": {"loader": 1}, "crane_at": {"behind_cab": 1}, "crane_size": {"m": 2, "l": 2}, "body_length": (5.2, 6.2)}, things=BEACON, since=3),
        Way(2, {"truck_town": 6, "truck_site": 1}, "refuse_drum", {"4x2": 2, "6x2_steered": 4, "6x2": 1}, choose={**R_DRUM, "body_length": (5.0, 7.0)}, things=BEACON, since=3))),
    Use("food_waste", "Food waste from kitchens", {"town": 3, "industry": 2}, weight=1.5, dirt=(.1, .5), ways=(
        Way(1, {"truck_town": 1}, "food_waste", {"4x2": 1}, choose={**SMOOTH, **FOOD, "body_length": (3.0, 3.9)}, things=BEACON),), since=3),
    Use("glass", "Glass and bottle banks", {"town": 4, "industry": 2, "farm": 1}, weight=2, schemes=BUILD, dirt=(.15, .5), ways=(
        Way(1, {"truck_town": 4, "truck_site": 3}, "glass_bank", {"4x2": 2, "6x2_steered": 5, "6x2": 1}, choose={**GLASS, "crane": {"loader": 1}, "crane_at": {"behind_cab": 1}, "crane_size": {"m": 3, "l": 2}, "body_length": (4.4, 6.2)}, things=BEACON),), since=3),
    Use("sweeping", "Road sweeping", {"town": 6, "motorway": 1, "industry": 4, "site": 1, "port": 1}, weight=2, schemes={"one": 6, "white": 4, "contractor": 3}, dirt=(.2, .65), lamps="WORKING", ways=(
        Way(1, {"truck_town": 6, "truck_site": 2, "truck_electric": 1}, "sweeper", {"4x2": 9, "6x2_steered": 1}, choose={**SWEEP, "body_length": (4.4, 5.2)}, things=BEACON),), since=3),
    Use("sewer", "Sewer cleaning", {"town": 4, "industry": 4, "site": 1, "port": 1}, weight=2.5, schemes=FIRM, dirt=(.15, .55), lamps="WORKING", ways=(
        Way(1, {"truck_town": 3, "truck_site": 4, "truck_long_square": 1}, "vacuum", {"6x2_steered": 5, "6x2": 1, "6x4": 3, "8x4": 1}, choose={**SEWER, "body_length": (5.8, 7.2)}, things=BEACON),), since=3),
    Use("suction_dig", "Digging by suction beside cables and pipes", {"town": 4, "site": 3, "industry": 2}, weight=1.5, schemes=BUILD, dirt=(.2, .65), lamps="WORKING", ways=(
        Way(1, {"truck_site": 6, "truck_town": 1}, "suction_dig", {"6x4": 3, "8x4": 5}, choose={**DIG, "body_length": (5.8, 7.0)}, things=BEACON),), since=3),
    Use("watering", "Water for roads, trees and building sites", {"town": 2, "site": 3, "industry": 1, "wind": 3, "farm": 1}, weight=1.5, schemes=BUILD, dirt=(.2, .75), ways=(
        Way(1, {"truck_site": 6, "truck_town": 2}, "tank_water", {"4x2": 4, "6x4": 5}, choose={**WATER, "body_length": (4.0, 6.6)}, things=BEACON),), since=3),
    Use("council", "Council, parks and streets", {"town": 5, "industry": 1, "farm": 3}, weight=3, schemes={"one": 6, "contractor": 5}, colours=("RAL 2011", "RAL 2004", "RAL 6018"), dirt=(.15, .6), ways=(
        Way(5, {"truck_town": 4, "truck_site": 2, "truck_electric": 1}, "tipper_three", {"4x2": 1}, choose={"body_length": (3.6, 4.6), "body_height": (.6, .8), "body_look": {"alu": 2, "steel": 2}, "body_cargo": {"soil": 3, "sand": 1}}, things={"roof": {"beacons": 1.0}}),
        Way(1.5, {"truck_town": 3, "truck_site": 2}, "hook_lift", {"4x2": 1}, choose={"body_length": (4.8, 5.4), "body_kind": "open", "body_height": (.8, 1.4), "body_cargo": {"soil": 1}}, things={"roof": {"beacons": 1.0}}),
        Way(3, {"truck_town": 3, "truck_site": 2}, "drop_side", {"4x2": 1}, choose={"crane": {"loader": 1, "none": 1}, "crane_at": {"behind_cab": 1}, "crane_size": {"xs": 3, "s": 2}, "body_length": (4.0, 5.4), "body_side_height": (.4, .6), "body_look": {"alu": 4, "paint": 1}, "body_cargo": {"pallets": 1, "sand": 1}}, things={"roof": {"beacons": 1.0}}))),
    Use("roadworks", "Road works", {"motorway": 2, "town": 2, "site": 5, "industry": 1}, weight=3, schemes={"contractor": 8, "one": 2}, colours=("RAL 2011", "RAL 1023", "RAL 1007"), dirt=(.25, .7), lamps="WORKING", ways=(
        Way(5, {"truck_town": 2, "truck_site": 5}, "drop_side", {"4x2": 5, "6x4": 2}, choose={"body_length": (4.8, 6.4), "body_side_height": (.4, .4), "body_look": {"alu": 3, "paint": 1}, "body_cargo": {"pallets": 2, "gravel": 1}, "crane": {"none": 3, "loader": 1}, "crane_at": {"behind_cab": 1}, "crane_size": {"s": 1, "m": 1}},
            things={**WARN, "rear": {"drawbar": .6}}),
        Way(1.5, {"truck_site": 5, "truck_town": 1}, "tipper_three", {"4x2": 4, "6x4": 3}, choose={"body_length": (4.4, 5.4), "body_height": (.6, .9), "body_cargo": {"gravel": 2, "sand": 1}}, things={**WARN, "rear": {"drawbar": .5}}),
        Way(3, {"truck_site": 5, "truck_town": 4}, "road_works", {"4x2": 7, "6x2": 1, "6x4": 1}, choose={**CONES, "body_length": (4.4, 6.2)}, things=BEACON, since=4),
        Way(2.5, {"truck_site": 5, "truck_town": 4}, "road_works", {"4x2": 5, "6x2": 3, "6x4": 1}, choose={**CONES, "body_length": (4.4, 6.2)}, things={**BEACON, "rear": {"-underrun": 1.0, "crash_cushion": 1.0}}, since=4),
        Way(2, {"truck_site": 5, "truck_town": 4}, "hot_box", {"4x2": 7, "6x4": 2}, choose={**MEND, "body_length": (4.2, 5.2)}, things=BEACON, since=4),
        Way(1.5, {"truck_site": 6, "truck_town": 2}, "tar_sprayer", {"4x2": 5, "6x4": 3, "6x2": 1}, choose={**TAR, "body_length": (4.8, 6.6)}, things=BEACON, since=4),
        Way(1.5, {"truck_site": 5, "truck_town": 4}, "road_marking", {"4x2": 3, "6x2": 6}, choose={**LINES, "body_length": (5.6, 7.2)}, things={**BEACON, "front": {"sight_arm": .7}}, since=4))),
    Use("reach", "Work at height, from a basket", {"town": 2, "industry": 1.5, "wind": 2, "site": 1, "port": .5, "motorway": .3}, weight=1.5, schemes=FIRM, dirt=(.05, .4), lamps="WORKING", ways=(
        Way(1, {"truck_site": 5, "truck_town": 4}, "cherry_picker", {"4x2": 6, "6x4": 3, "8x4": 1}, choose={**REACH, "body_length": (4.4, 7.6)}, things={"roof": {**OPEN, "beacons": 1.0}}),), since=4),
    Use("gritting", "Gritting and snow", {"motorway": 1, "town": 1.5, "farm": 1}, weight=1, schemes={"contractor": 1}, colours=("RAL 2011",), dirt=(.3, .7), lamps="WORKING", ways=(
        Way(1, {"truck_site": 6, "truck_town": 2}, "gritter", {"4x2": 6, "6x4": 3, "4x4": 2}, choose={**GRIT, "body_length": (4.0, 5.2)}, things={"roof": {**OPEN, "beacons": 1.0}, "front": {"plough": .7}}, since=3),)),
    Use("recovery", "Recovery of broken-down vehicles", {"motorway": 2, "town": 2, "industry": 1}, weight=1.5, schemes=FIRM, lamps="WORKING", ways=(
        Way(6, {"truck_town": 7, "truck_long_square": 1}, "slide_bed", {"4x2": 7, "6x2": 2, "6x2_steered": 1}, choose={**BED, "body_length": (5.8, 7.4)}, things=BEACON, since=4),
        Way(2.5, {"truck_town": 7, "truck_site": 1}, "tow_truck", {"4x2": 1}, choose={**TOW, "body_length": (4.2, 5.0)}, things=BEACON, since=4),
        Way(2.5, {"truck_site": 5, "truck_long_square": 5}, "heavy_recovery", {"8x4": 6, "6x4": 4}, choose={**HEAVY, "body_length": (6.2, 7.6)}, things=BEACON, since=4))),
    # ---- liquids, farm, forest
    Use("fuel", "Fuel to filling stations", {"motorway": 5, "town": 2.5, "industry": 3, "port": 5}, weight=4, schemes={"white": 4, "one": 4, "line": 3, "stripes": 2}, colours=("RAL 9010", "RAL 9006", "RAL 3020", "RAL 5010", "RAL 1021", "RAL 6018"), dirt=(.03, .25), same=.95, ways=(
        _tractor(6, {"semi_tank_fuel": 1}, {"truck_long_round": 4, "truck_electric": .2, "truck_long_square": 4}, {"4x2": 1}, {"roof": {**OPEN, "beacons": .2}}),
        Way(4, {"truck_town": 4, "truck_long_square": 4, "truck_long_round": 2}, "tank_fuel", {"6x2_steered": 6, "6x2": 2, "4x2": 2}, choose={**SMOOTH, **FUEL, "body_length": (4.8, 7.4)}, things={"roof": {**OPEN, "beacons": .3}}, since=3))),
    Use("gas", "Heating gas to houses and farms", {"farm": 4, "town": 3, "industry": 2, "motorway": 1}, weight=1.5, schemes=FIRM, dirt=(.03, .3), ways=(
        Way(1, {"truck_town": 5, "truck_long_square": 3}, "tank_gas", {"4x2": 7, "6x2_steered": 3}, choose={**SMOOTH, **GAS, "body_length": (4.8, 6.4)}, things={"roof": {**OPEN, "beacons": .3}}),), since=3),
    Use("feed", "Animal feed in bulk", {"farm": 9, "motorway": 2, "port": 1}, weight=2, schemes=FIRM, dirt=(.1, .55), ways=(
        Way(1, {"truck_long_square": 5, "truck_long_round": 3, "truck_town": 1}, "feed", {"6x2_steered": 6, "6x2": 3, "8x4": 1}, choose={**SMOOTH, **FEED, "body_length": (6.2, 8.2)}, things={"roof": {**OPEN, "beacons": .2}}),), since=3),
    Use("milk", "Milk from the farm", {"farm": 12, "motorway": 2, "industry": 1}, weight=2, schemes={"white": 5, "one": 4, "line": 3}, dirt=(.1, .5), ways=(
        Way(1, {"truck_long_square": 5, "truck_long_round": 5}, "tank_milk", {"6x2_steered": 5, "6x2": 4, "6x4": 1}, choose={**SMOOTH, **MILK, "body_length": (6.4, 8.0)}, things={"roof": {**OPEN, "beacons": .2}, "rear": {"drawbar": .8}}, since=3),)),
    Use("timber", "Round timber", {"farm": 8, "motorway": 2, "port": 2}, weight=2, schemes={"one": 6, "contractor": 2, "line": 2, "white": 1}, dirt=(.3, .85), empty=.4, ways=(
        Way(6, {"truck_long_square": 5, "truck_long_round": 3, "truck_site": 2}, "timber", {"6x4": 7, "6x2": 2, "6x6": .5}, choose={"height": {"normal": 1}, "tread": {"site": 1}, "crane": {"loader": 6, "none": 1}, "crane_at": {"rear": 5, "behind_cab": 1}, "crane_size": {"m": 5, "l": 1},
            "body_length": (5.4, 7.2), "body_look": {"steel": 2, "alu": 3}, "body_stake_height": (1.8, 2.3), "body_logs": {"short": 2, "long": 1}, "body_cargo": {"logs": 1}}, things={"roof": {**OPEN, "beacons": .5, "light_bar": .5}, "rear": {"drawbar": .7}}),)),
    Use("animals", "Farm animals", {"farm": 6, "motorway": 2, "town": .3}, weight=2, schemes={"white": 3, "one": 5, "line": 3}, dirt=(.15, .6), empty=.5, ways=(
        Way(6, {"truck_long_square": 4, "truck_long_round": 3, "truck_town": 2}, "livestock", {"4x2": 4, "6x2": 3, "6x2_steered": 2}, choose={**SMOOTH, "body_length": (6.0, 8.4), "body_height": (2.2, 2.8), "body_decks": (1, 3), "body_look": {"planks": 3, "windows": 2}},
            things={"rear": {"drawbar": .4}, "roof": {"horns": .2}}),)),
    Use("cars", "New cars", {"motorway": 4, "port": 5, "industry": 1}, weight=2, schemes=FIRM),
    # ---- heavy and special
    Use("machines", "Machines on a low loader", {"motorway": 3, "site": 9, "wind": 9, "quay": 5, "industry": 2, "farm": 2}, weight=4, schemes=BUILD, dirt=(.15, .6), same=.4, ways=(
        _tractor(6, {"semi_low_ramps": 5, "semi_low_deep": 2}, {"truck_long_round": 4, "truck_site": 3, "truck_long_square": 2}, {"6x4": 6, "6x2": 3}, WARN, choose={"permit": "yes"}),
        Way(4, {"truck_site": 4, "truck_long_square": 3, "truck_town": 1}, "beavertail", {"4x2": 2, "6x2_steered": 5, "6x4": 3, "8x4": 2}, choose={"height": {"normal": 1}, "body_length": (6.6, 8.8), "body_look": {"wood": 3, "steel": 1}}, things={"roof": {**OPEN, "beacons": 1.0, "light_bar": .2}}))),
    Use("wind_parts", "Wind turbine parts", {"wind": 22, "quay": 12, "port": 5, "motorway": 1}, weight=1.5, schemes=FIRM, dirt=(.1, .45), lamps="WORKING", same=.5, ways=(
        _tractor(6, {"semi_long_pole": 5, "semi_heavy_bridge": 1}, {"truck_long_round": 6, "truck_long_square": 1}, {"6x4": 1}, WARN, choose={"permit": "yes"}, load={"length": {"out": 1}}),)),
    # (real ones have four axles: 8 x 4 with a fifth wheel. ``chassis/axle_sets.py`` has none yet)
    Use("heavy", "Heavy haulage", {"port": 5, "quay": 11, "wind": 7, "motorway": 1, "industry": 2}, weight=1.5, schemes=FIRM, dirt=(.05, .4), lamps="WORKING", same=.4, ways=(
        _tractor(6, {"semi_heavy_flat": 4, "semi_heavy_bridge": 2}, {"truck_long_round": 6, "truck_long_square": 1}, {"6x4": 1}, WARN, choose={"permit": "yes"}),)),
    Use("cable", "Cable drums", {"quay": 9, "wind": 10, "industry": 3, "site": 3, "port": 3}, weight=2, schemes=FIRM, dirt=(.1, .5), ways=(
        Way(4, {"truck_site": 4, "truck_long_square": 3, "truck_long_round": 2}, "flat", {"6x2_steered": 3, "6x4": 4, "8x4": 4}, choose={"height": {"normal": 1}, "crane": "loader", "crane_at": {"behind_cab": 6, "rear": 1}, "crane_size": {"m": 4, "l": 4, "xl": 1},
            "body_length": (5.6, 7.4), "body_look": {"wood": 3, "steel": 2}, "body_head": {"boards": 2, "mesh": 1, "low": 1}, "body_cargo": {"drums": 1}}, things={"roof": {**OPEN, "beacons": .8}}),
        _tractor(3, {"semi_low_deep": 2, "semi_flat_step": 3}, {"truck_long_round": 4, "truck_long_square": 2}, {"6x4": 3, "6x2": 3}, WARN, choose={"permit": "yes"}))),
    # ---- people with a truck
    Use("school", "Driving school", {"town": 2, "motorway": 1, "industry": 2}, weight=1, schemes={"white": 5, "line": 3, "one": 2}, dirt=(.02, .15), empty=1.0, ways=(
        Way(6, {"truck_town": 1}, "curtain", {"4x2": 1}, choose={"body_length": (5.6, 7.0), "body_height": (2.2, 2.4), "body_look": {"smooth": 2, "straps": 1}}, things={"rear": {"drawbar": .7}}),
        _tractor(3, {"semi_curtain_long": 1}, {"truck_long_round": 1}, {"4x2": 1}, {}))),
    Use("showman", "Fairground and circus", {"motorway": 1, "town": 1.5, "farm": 1}, weight=1, schemes={"stripes": 6, "line": 4, "cab": 2}, colours=("RAL 3020", "RAL 1021", "RAL 5010", "RAL 9010", "RAL 6029", "RAL 3003"), dirt=(.1, .4), ways=(
        Way(6, {"truck_long_square": 6, "truck_old_bonnet": .7}, "box", {"4x2": 3, "6x2": 3, "6x4": 1}, choose={"body_length": (6.2, 8.8), "body_height": (2.3, 2.7), "height": {"normal": 1}, "body_look": {"posts": 3, "smooth": 2}, "body_side_door": {"none": 2, "right": 2}}, things={"rear": {"drawbar": .9}, "roof": {"horns": .7, "light_bar": .5}}),)),
    Use("veteran", "A restored old one", {"motorway": .3, "town": .7, "farm": 1.5}, weight=.7, schemes={"one": 5, "line": 6}, colours=("RAL 3003", "RAL 5010", "RAL 6005", "RAL 5024", "RAL 1015", "RAL 3020"), dirt=(0.0, .08), empty=1.0, ways=(
        Way(5, {"truck_old_bonnet": 1}, "drop_side", {"4x2": 5, "6x4": 1}, choose={"springs": "steel", "body_length": (4.6, 6.0), "body_side_height": (.4, .6), "body_look": {"wood": 1}}, things={"roof": {"horns": .8}, "left": {"-side_guard": 1.0}, "right": {"-side_guard": 1.0}}),
        Way(3, {"truck_old_bonnet": 1}, "tractor", {"4x2": 1}, choose={"springs": "steel"}, things={"roof": {"horns": .8}}),
        Way(1, {"truck_old_bonnet": 1}, "tipper", {"4x2": 1}, choose={"springs": "steel", "body_length": (3.8, 4.6), "body_height": (.6, .8), "body_shape": "square"}))),
)


# Which second colour goes with a first one (by its RAL hundred or thousand); an estimate from what one sees on the road, no count
GOES = {"RAL 1": ("RAL 7016", "RAL 9005", "RAL 5010", "RAL 9010"), "RAL 2": ("RAL 9010", "RAL 7016", "RAL 9005", "RAL 9006"), "RAL 3": ("RAL 9010", "RAL 9006", "RAL 7016", "RAL 9005", "RAL 1021"),
        "RAL 5": ("RAL 9010", "RAL 9006", "RAL 5015", "RAL 1021", "RAL 2004"), "RAL 6": ("RAL 9010", "RAL 1021", "RAL 9006", "RAL 6018"), "RAL 7": ("RAL 2004", "RAL 3020", "RAL 5015", "RAL 1021", "RAL 9006"),
        "RAL 900": ("RAL 5010", "RAL 3020", "RAL 9006", "RAL 1021"), "RAL 90": ("RAL 5010", "RAL 3020", "RAL 7016", "RAL 6018", "RAL 2004", "RAL 5015", "RAL 9005", "RAL 1021")}


# --------------------------------------------------------------------------------------------- asking the table
def use(i: str) -> Optional[Use]:
    return next((u for u in USES if u.id == i), None)


def uses(place: str = "", version: int = VERSION) -> list:
    """The uses that can be drawn, at a place or anywhere, the most common first."""
    got = [(u.places.get(place, 0) if place else u.weight, u) for u in USES if u.since <= version and any(w.since <= version for w in u.ways)]
    return [u for w, u in sorted(got, key=lambda e: (-e[0], e[1].id)) if w > 0]


def table(t: dict, version: int) -> dict:
    """{id: weight} of what there was in that version."""
    return {i: w[0] if isinstance(w, tuple) else w for i, w in t.items() if not isinstance(w, tuple) or w[1] <= version}


def has(kind: str) -> bool:
    return kind in kinds_built()


def kinds_built() -> set:
    """The kinds of vehicles the ways build."""
    return {w.kind for u in USES for w in u.ways}


# --------------------------------------------------------------------------------------------- what is held
class Hold:
    """What the user holds: everything ``random_spec`` knows, any choice by its id (one value, several or how often each), and
    ``use`` · ``place`` · ``version`` · ``crane`` "any" · ``axle_count`` 3 or (3, 4) = at least, at most · ``long`` 9.0 or (7.0, 9.0) = metres over all, a
    single number = at most · ``trailer`` "none", "any", designs, or one whole trailer."""

    def __init__(self, hold: Optional[dict]):
        self.h = dict(hold or {})
        self.fleet = self.h.pop("plain_fleet", False)
        self.version = int(self.h.pop("version", None) or VERSION)
        n, m = self.h.pop("axle_count", None), self.h.pop("long", None)
        self.axle_count = (0, 99) if n is None else (n, 99) if isinstance(n, int) else tuple(n)
        self.long = (0.0, 999.0) if m is None else (0.0, float(m)) if isinstance(m, (int, float)) else tuple(m)
        t = self.h.pop("trailer", None)
        self.trailer_spec = t if isinstance(t, dict) and "kind" in t else None
        self.trailer = {self.trailer_spec["design"]: 1} if self.trailer_spec else self.weights(t)
        if self.h.get("crane") == "any":
            from . import truck_frame as F
            self.h["crane"] = tuple(m.id for m in F.modules("crane"))

    @staticmethod
    def weights(v) -> Optional[dict]:
        return None if v is None else {i: w for i, w in v.items() if w > 0} if isinstance(v, dict) else {i: 1 for i in (v if isinstance(v, (list, tuple, set)) else (v,))}

    def of(self, name: str) -> Optional[dict]:
        return self.weights(self.h.get(name))

    def among(self, name: str, t: dict) -> dict:
        """The table as far as it is held; held by the user and not in the table: that all the same."""
        h = self.of(name)
        if h is None:
            return t
        both = {i: h[i] if isinstance(self.h[name], dict) else t[i] for i in h if i in t}
        return both or h

    def has_trailer(self, t: dict) -> dict:
        h = self.trailer
        if h is None or "any" in h and t:
            return t
        return {} if set(h) & {"none", "any"} else {i: t[i] for i in h if i in t} or h

    def misses(self, w: Way) -> int:
        """How many held choices this way does not have in its tables."""
        n = 0
        for name, t in (("design", w.design), ("axles", w.axles), ("body", {w.body: 1})):
            h = self.of(name)
            n += h is not None and not set(h) & set(table(t, self.version))
        for name, t in w.choose.items():
            h = self.of(name)
            n += h is not None and isinstance(t, (dict, str)) and not set(h) & set(t if isinstance(t, dict) else (t,))
        c = self.of("crane")
        n += c is not None and "crane" not in w.choose and "none" not in c
        if self.trailer is not None:
            have = set(table(w.trailer, self.version))
            n += bool(have) if "none" in self.trailer else not have if "any" in self.trailer else not have & set(self.trailer)
        return n


# --------------------------------------------------------------------------------------------- one truck
def random_truck(seed: int, hold: Optional[dict] = None, designs: Optional[tuple] = None) -> dict:
    """The truck of this number. ``designs``: the only types there are (``random_spec`` says which are on offer)."""
    H = hold if isinstance(hold, Hold) else Hold(hold)
    if designs is None:
        designs = tuple(d.id for k in sorted(kinds_built()) for d in SP.designs_of(k, offered=H.of("design") is None) if d.frame is not None)
    held_types = H.of("design")
    ok = {i for i in designs if held_types is None or i in held_types}
    ways = _ways(H, ok)
    if not ways:
        raise ValueError("No vehicle fits what is held")
    for k in range(TRIES):
        s = seed if k == 0 else f"{seed}~{k}"
        i = pick(s, "use", [(u, w) for u, w in _weights(H, ways).items()])
        u = use(i)
        n = pick(s, "way", [(n, w.weight) for n, w in enumerate(u.ways) if (i, n) in ways])
        # One independent draw. Use the same finish on retries and when
        # fittings are chosen for a show truck. Paint remains independent.
        finish = None
        if H.version >= 6 and u.ways[n].kind == "truck":
            choices = {"work": 6, "comfort": 3}
            if H.version == 6 or not H.fleet:
                choices["show"] = 1
            finishes = H.among("cab_set", choices)
            finish = pick(seed, "cab set", list(finishes.items()))
        got = _throw(s, k, u, u.ways[n], H, ok, finish)
        if got is not None:
            if finish:
                got["cab_set"] = finish
            return _dress(seed, got, u, H)
    raise ValueError("No vehicle fits what is held")


def _ways(H: Hold, ok: set) -> set:
    """{(use, number of its way)} that come nearest to what is held: all of it, or as much as there is."""
    here, place, best = {}, H.h.get("place"), H.of("use")
    for u in USES:
        if u.since > H.version or best is not None and u.id not in best or place and best is None and not u.places.get(place):
            continue
        for n, w in enumerate(u.ways):
            if w.since <= H.version and (set(table(w.design, H.version)) & ok or H.of("design") is not None and ok):
                here[u.id, n] = H.misses(w)
    least = min(here.values(), default=0)
    return {k for k, m in here.items() if m == least}


def _weights(H: Hold, ways: set) -> dict:
    h, place = H.h.get("use"), H.h.get("place")
    return {u.id: h[u.id] if isinstance(h, dict) else (u.places.get(place, 0) if place else u.weight) or 1e-6 for u in USES if any(i == u.id for i, _n in ways)}


def _throw(s, k: int, u: Use, w: Way, H: Hold, ok: set, finish=None) -> Optional[dict]:
    """One truck for this use and way, or None when something had to give way that makes it what it is."""
    v = H.version
    types = {i: x for i, x in H.among("design", table(w.design, v)).items() if i in ok}
    did = pick(s, "design", list(types.items()))
    if did is None:
        return None
    frame = SP.design(did).frame
    t = SP.read(f'{{"kind":"{w.kind}","design":"{did}","body":"{next(iter(H.among("body", {w.body: 1})))}"}}')
    keep = {"design", "body"}
    t["use"] = u.id
    chosen = dict(w.choose)
    for name in H.h:                                                  # what is held and not in the table is chosen all the same
        if name not in ("design", "body", "axles", "use", "place", "kind", "group") and name not in chosen and name not in SP._COMMON:
            chosen[name] = {}
    if w.trailer or H.trailer:
        t = _hitch(s, t, w, H, u)
        if t is None:
            return None
    before = ("permit", "crane", "crane_at", "crane_size", "cab")
    names = [*(n for n in before if n in chosen), "axles", *(n for n in chosen if n not in before)]
    for name in names:
        f = frame.field(t, name)
        if f is None:
            if H.h.get(name) is not None and not name.startswith(("body_", "crane_", "cab_")) and name not in ("scheme", "colours", "kit"):
                return None
            continue
        want, held = chosen.get(name, w.axles if name == "axles" else {}), H.h.get(name)
        if f.sort == "one":
            want = table(want, v) if isinstance(want, dict) else {want: 1}
            if name == "axles":
                from . import truck_frame as F
                want = want or {o.id: o.weight for o in f.options}
                want = {i: x for i, x in H.among(name, want).items() if F.module("axles", i) and H.axle_count[0] <= F.module("axles", i).count <= H.axle_count[1]} \
                    or {m.id: m.weight for m in F.modules("axles") if H.of(name) is None and H.axle_count[0] <= m.count <= H.axle_count[1]}
            else:
                want = H.among(name, want)
            can = lambda i: t.get(name) == i or not frame.why_not(t, name, i) or name == "axles" and _legs_back(q := frame._with(t, name, i)) is not q      # noqa: E731, B023
            fits = [(i, x) for i, x in want.items() if i in f.ids() and can(i)]
            got = pick(s, name, fits)
            if got is None and (held is not None or name == "axles"):
                got = pick(s, name, [(i, x) for i, x in want.items() if i in f.ids()])      # (the rest gives way)
            if got is None:
                if held is not None or name in ("crane", "axles"):
                    return None
                continue
            t = frame._with(t, name, got)
        elif held is not None:
            t = {**t, name: list(held) if f.sort == "several" else float(held if isinstance(held, (int, float)) else held[0])}
            if not f.takes(t[name]):
                raise ValueError("No vehicle fits what is held")
        elif f.sort == "number":
            lo, hi = want
            hi = max(lo, hi - (hi - f.lo) * min(1.0, k / 40)) if H.long[1] < 900 else hi            # too long: the next ones are shorter
            t = {**t, name: f.on_step(lo + (hi - lo) * draw(s, name))}
        if held is not None:
            keep.add(name)
    keep |= {n for n in ("crane", "permit") if n in t}
    # A number stored before the drive choices were added must use the
    # earlier frame when deciding whether the drawn body length fits.
    previous = w.kind == "truck" and v < 5 and not keep.intersection(
        ("engine", "gearbox", "final_drive", "springs_front", "front_drive", "locks", "take_off"))
    if previous:
        t["engine"] = None
    try:
        t = frame.give_way(_legs_back(t), keep)[0]
    except ValueError:
        return None
    if previous:                         # settling another field can restore the new default
        t["engine"] = None
    if w.trailer and "trailer" not in t or not _within(t, frame, H):
        return None
    if w.axles and H.of("axles") is None and H.axle_count == (0, 99) and t["axles"] not in w.axles:
        return None
    t = _things(s, t, frame, w, H, finish)
    if t.get("load") is None and draw(s, "load") < u.empty and "load" not in H.h:
        t = {**t, "load": 0.0} if "trailer" not in t or not SP.problems({**t, "load": 0.0}) else t     # (what a trailer rests on it with is a load)
        if "body_cargo" not in H.h and (f := frame.field(t, "body_cargo")) is not None:            # … and nothing lies on it
            t["body_cargo"] = next((i for i in ("none", "empty") if i in f.ids()), t["body_cargo"])
    return t if _within(t, frame, H) and not SP.problems(t) and not SP.legal(t) else None


def _legs_back(t: dict) -> dict:
    """The truck with its trailer's legs further back, and a longer neck where they need one, when its own rear end would reach them in a bend: a tractor
    with three axles does (0884a's rule; the trailer's usual legs are set for one with two)."""
    from . import truck_frame as F
    tr = t.get("trailer")
    if not isinstance(tr, dict) or F.module("axles", t["axles"]).count < 3:
        return t
    for want in ({"legs_at": 2.4}, {"neck": 3.4, "legs_at": 2.4}, {"neck": 3.9}):
        fields = {n: SP.field_of(tr, n) for n in want}
        if all(f is not None and f.takes(x) for f, x in zip(fields.values(), want.values())):
            new = {**tr, **want}
            if not SP.problems(new) and len(SP.problems({**t, "trailer": new})) < len(SP.problems(t)):
                return {**t, "trailer": new}
    return t


def _within(t: dict, frame, H: Hold) -> bool:
    n = frame.layout(t).axles.count
    return H.axle_count[0] <= n <= H.axle_count[1] and H.long[0] - 1e-6 <= length(t) <= H.long[1] + 1e-6


def length(sp: dict) -> float:
    """Metres over all, with its trailer."""
    s, tr = SP.design_of(sp).size(sp), sp.get("trailer")
    if not isinstance(tr, dict):
        return s.length
    how, at = SP.trait(tr, "hitch")
    return s.front - min(s.rear, SP.trait(sp, "couplings")[how][0] - at[0] + SP.design_of(tr).size(tr).rear)


def _hitch(s, t: dict, w: Way, H: Hold, u: Use) -> Optional[dict]:
    """The truck with its trailer, legs up."""
    if H.trailer_spec is not None:
        return {**t, "trailer": dict(H.trailer_spec)}
    want = H.has_trailer(table(w.trailer, H.version))
    if not want:
        return t
    did = pick(s, "trailer", [(i, x) for i, x in want.items() if SP.design(i) is not None])
    if did is None:
        return None
    kind = SP.get(SP.design(did).kind)
    tr = SP.new(kind.id, design=did)
    for name, x in {"legs": {"up": 1}, **w.load}.items():
        f = SP.field_of(tr, name)
        fits = lambda i: i in f.ids() and not SP.why_not(tr, name, i) if f.sort == "one" else not SP.problems(SP.change(tr, **{name: i}))      # noqa: E731, B023 – ("out": a word the trailer's frame puts into metres)
        got = f and pick(s, "trailer " + name, [(i, q) for i, q in table(x, H.version).items() if fits(i)])
        if got:
            tr = SP.change(tr, **{name: got})
    return {**t, "trailer": tr}


def _things(s, t: dict, frame, w: Way, H: Hold, finish=None) -> dict:
    """What hangs on it beside the usual things: each by its own chance, and only where it fits. ``"-spoiler"``: the usual one stays away."""
    tables = w.things
    if H.version >= 7 and t["kind"] == "truck":
        from .accessory_sets import WARNING, chances as fittings, warning
        tables = dict(tables)
        for name, extra in fittings({**t, "cab_set": finish}, t["use"], H.fleet).items():
            original = tables.get(name, {})
            if H.fleet:
                original = {k: v for k, v in original.items() if k not in ("light_bar", "horns", "bull_bar")}
            tables[name] = {**extra, **{k: v for k, v in original.items() if k not in extra}}
        if H.fleet:
            # The old bonnet brings its own horns even without a random draw.
            tables["roof"].update({"-horns": 1., "-light_bar": 1.})
            tables["front"]["-bull_bar"] = 1.
        if not warning(t):
            tables["roof"] = {k: v for k, v in tables["roof"].items() if k not in WARNING}
            tables["roof"]["-beacons"] = 1.
    for name, table_ in tables.items():
        f = frame.field(t, name)
        if f is None or H.h.get(name) is not None:
            continue
        lay = frame.layout(t)
        there = {p.number for p in lay.puts if p.field == name}
        usual = [[i, own] if own else i for k, (i, own) in enumerate(lay.many(name)[0]) if k in there]
        chances = table(table_, H.version)
        have = [e for e in usual if draw(s, name, "-" + entry(e)[0]) >= chances.get("-" + entry(e)[0], 0)]
        for i, chance in chances.items():
            if f.option(i) is None or i in [entry(e)[0] for e in usual]:
                continue
            if draw(s, name, i) < chance and not frame.why_not({**t, name: list(have)}, name, i):
                have.append(i)
        if have != usual:
            t = {**t, name: have}
    return t


def dress_again(seed: int, sp: dict, hold: Optional[dict] = None) -> dict:
    """The same truck, painted, dirty and with plates as number ``seed`` of its use has them (task 0836g: one shape among many trucks)."""
    return _dress(seed, sp, use(sp["use"]), hold if isinstance(hold, Hold) else Hold(hold))


def _dress(seed, t: dict, u: Use, H: Hold) -> dict:
    """Paint, dirt, lamps and plates; the trailer's too."""
    from . import paint
    h = H.h

    def painted(s, sp, only=None):
        fit = paint.schemes(sp)
        schemes = H.among("scheme", table(u.schemes, H.version)) if only is None else only
        got = pick(s, "use scheme", [(i, x) for i, x in schemes.items() if i in fit]) or ("one" if "one" in fit else fit[0])
        colours = tuple(H.of("colours") or ()) or (u.colours if got != "contractor" or u.colours else ())
        if H.of("colours") and H.of("scheme") is None and got not in ("one", "cab", "line", "stripes"):
            got = "one"
        kit = h.get("kit")
        if kit and H.of("scheme") is None:
            got = "company"
        p = paint.random_paint(s, sp, (got,), colours or None, tuple(kit) if kit else None)
        if got == "contractor" and u.colours and not H.of("colours"):
            p["c1"] = pick(s, "contractor", [(c, 1) for c in u.colours])
        if got in ("line", "stripes") and not H.of("colours"):
            c1 = p["c1"]
            ok = GOES["RAL 900" if c1 == "RAL 9005" else "RAL 90" if c1.startswith("RAL 90") else c1[:5]]
            p["c2"] = pick(s, "goes", [(c, 1) for c in ok if c != c1])
            p["c3"] = "RAL 9010" if c1 not in ("RAL 9010", "RAL 9016") and p["c2"] != "RAL 9010" else "RAL 9006"
        return p
    out = dict(t)
    if isinstance(h.get("paint"), dict):
        out["paint"] = dict(h["paint"])
    else:
        out["paint"] = painted(seed, t)
    lo, hi = u.dirt
    out["dirt"] = float(h["dirt"]) if "dirt" in h else round(lo + (hi - lo) * draw(seed, "dirt") ** 1.5, 2)
    out["state"], out["seed"], out["plate"] = h.get("state") or u.lamps, seed, paint.plate_text(seed)
    tr = out.get("trailer")
    if isinstance(tr, dict) and H.trailer_spec is None:
        p, own = out["paint"], f"{seed} trailer"
        if p["scheme"] == "company" or draw(seed, "same") < u.same or isinstance(h.get("paint"), dict):
            look = dict(p) if p["scheme"] != "cab" else {"scheme": "one", "c1": p.get("c2") or "RAL 9010"}
        else:
            look = painted(own, tr, {"white": 5, "one": 5})
        out["trailer"] = {**tr, "paint": look, "dirt": round(min(1.0, out["dirt"] * (1 + .4 * draw(seed, "trailer dirt"))), 2), "state": out["state"],
                          "seed": seed, "plate": paint.plate_text(own)}
    return out


# --------------------------------------------------------------------------------------------- a row of them
def set_up(sp: dict) -> tuple:
    """What a truck is built like, without its paint: equal = the same truck."""
    t = sp.get("trailer") if isinstance(sp.get("trailer"), dict) else {}
    lay = SP.design_of(sp).frame
    size = lay.layout(sp).bed if lay is not None else 0
    return (sp["design"], sp.get("cab"), sp.get("axles"), sp.get("body"), size, sp.get("crane"), sp.get("crane_size") or "", sp.get("crane_at") or "",
            t.get("design", ""), t.get("load") or "", str(sp.get("roof")), str(sp.get("behind")), str(sp.get("rear")))


def several(n: int, seed: int, hold: Optional[dict] = None, fleet: bool = False) -> list:
    """``n`` trucks side by side: none is the same as one of the nine before it. ``fleet``: all of one owner – one paint, one type –, each built
    differently, as far as the choices held leave enough different ones (then the same comes back as far apart as can be)."""
    out, seen, hold = [], [], dict(hold or {})
    if fleet:
        hold["plain_fleet"] = True
    for k in range(n):
        best = None
        for q in range(60):
            sp = SP.random_spec(int(draw(seed, "row", k, q) * 2 ** 31), {**({"kind": "truck"} if not {"kind", "group", "use", "place"} & set(hold) else {}), **hold})
            key = (*set_up(sp),) if fleet else (*set_up(sp), sp["paint"].get("scheme"), sp["paint"].get("c1"))
            last = max((i for i, e in enumerate(seen) if e == key), default=-1)
            if best is None or last < best[0]:
                best = (last, sp, key)
            if last < 0 or not fleet and last <= k - APART:
                break
        if fleet and k == 0:
            hold = {**hold, "paint": best[1]["paint"], "design": best[1]["design"]}
        out.append(best[1])
        seen.append(best[2])
    return out
