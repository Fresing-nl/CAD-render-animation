"""The kinds of buildings (task 1018a): what each is and how it is laid out, as plain values – how it looks is the
style's (``building_styles/``). Every value is explained in ``tasks/1018/BUILDING-API.md``, section "A kind".

``spec(kind, style)`` gives a kind's values with everything the style says about it laid over them.

**Where the numbers come from:** ``tasks/0755/SOURCES.md`` (dated, most of them search results that were not opened at
the source) for the first ten kinds; the others are the usual sizes from memory, **not checked** (marked ``~`` here).
Task 1018p checks them: a better number is changed here before the first release that shows buildings, afterwards as a new
version of the rules (``building_gen.RULES``).
"""

from __future__ import annotations

import math

from . import building_kinds_worship as worship  # noqa: F401  (1035l, specialist drawings)
from . import building_styles as ST

USES = ("home", "shop", "work", "public", "farm", "store")

# what every kind has unless it says otherwise
BASE = {
    "use": "home", "h": [2.7, 3.0], "plinth": [0.1, 0.3], "knee": [0.0, 0.0], "wall": 0.3, "plan": {"rect": 1},
    "wing": [5.0, 7.0], "bay": [2.4, 3.2], "margin": 0.3, "roofs": {"gable": 1}, "pitch": [35, 45], "pitch2": [15, 25],
    "cut": [0.5, 0.65], "ridge": {"along": 1}, "overhang": [0.25, 0.45], "verge": [0.05, 0.2], "parapet": [0.3, 0.5],
    "roof_most": 9.0, "stair": "home", "light": 7.5, "party": 0, "group": 1, "alike": False, "mirror": False, "setback": [3, 6],
    "gap": [3, 6], "fence": {"none": 1}, "fronts": "one", "rows": [], "parts": [], "openings": {}, "details": {},
    "dormers": {"chance": 0.0, "count": [1, 1], "w": [1.2, 2.2], "h": [1.2, 1.5], "form": "flat", "letter": "W"},
    "chimneys": {"chance": 0.0, "count": [1, 1], "at": "ridge", "size": [0.5, 0.8], "above": [0.6, 1.0]},
}

HOME = [
    {"on": "main", "rows": "ground", "put": "D", "at": {"end": 3, "middle": 1}},
    {"on": "back", "rows": "ground", "put": "X", "at": "one"},
    {"on": "side", "put": "W", "over": "-", "at": "one", "chance": 0.5},
    {"on": ["main", "back", "side"], "rows": "gable", "put": "W", "over": "-", "at": "middle", "chance": 0.8},
]
PLANT = {"id": "plant", "side": "top", "spot": "middle", "wx": [0.3, 0.5], "dx": [0.35, 0.55], "h": [2.6, 3.2],
         "storeys": 1, "roofs": {"flat": 1}, "parapet": [0.1, 0.1], "chance": 0.6, "only": "flat",
         "rows": [{"on": ["front", "back", "side"], "put": "-", "at": "every"}, {"on": "back", "put": "L", "over": "-", "at": "one"}]}

# the colours of kinds that look the same everywhere, for a style that does not know them
_MORE = {"base": "concrete grey", "trim": "concrete grey", "frame": "aluminium grey", "door": "steel grey", "gutter": "zinc grey",
         "rail": "steel grey", "chimney": "concrete grey"}
CONCRETE = [{"share": 3, "wall": {"concrete grey": 2, "concrete cream": 1}, **_MORE},
            {"share": 2, "wall": {"brick yellow": 2, "brick brown": 1}, "trim": "concrete white", **{k: v for k, v in _MORE.items() if k != "trim"}},
            {"share": 1, "wall": "render_smooth white", **_MORE}]
SHEET = [{"share": 3, "wall": {"sheet grey": 3, "sheet white": 2, "sheet #5b6b4f": 1, "sandwich grey": 2}, "roof": "sheet grey", **_MORE},
         {"share": 1, "wall": {"brick red": 1, "brick brown": 1}, "roof": "fibre_cement grey", **_MORE}]

KINDS = {
    # ---- homes
    "detached": {
        "w": [8, 12], "d": [8, 11], "storeys": [1, 2], "plan": {"rect": 6, "L": 2, "T": 1},
        "roofs": {"gable": 5, "hip": 3, "halfhip": 1, "flat": 1}, "ridge": {"along": 6, "across": 4},
        "setback": [4, 10], "gap": [3, 8], "rows": HOME, "fence": {"hedge": 3, "low wall": 1, "none": 2},
        "dormers": {"chance": 0.35}, "chimneys": {"chance": 0.5},
        "parts": [{"id": "garage", "side": "right", "at": "back", "w": [3.3, 3.9], "margin": 0.15, "d": [5.5, 7.0], "storeys": 1,
                   "h": [2.5, 2.7], "roofs": {"flat": 3, "gable": 1}, "chance": 0.4,
                   "rows": [{"on": "front", "rows": "ground", "put": "G", "over": "*", "at": "middle"},
                            {"on": ["side", "back"], "put": "-", "at": "every"}]}]},
    "semi": {
        "w": [6, 8], "d": [8, 11], "storeys": 2, "party": 1, "group": 2, "alike": True, "mirror": True, "gap": [3, 6],
        "roofs": {"gable": 6, "hip": 3}, "ridge": {"along": 8, "across": 2}, "rows": HOME,
        "fence": {"hedge": 3, "low wall": 2, "none": 1}, "dormers": {"chance": 0.3},
        "chimneys": {"chance": 0.6, "at": "party"}},
    "row": {
        "w": [5.0, 6.2], "d": [8.5, 10.5], "storeys": [2, 3], "party": 2, "group": [4, 8], "alike": True, "gap": [2, 4],
        "setback": [2, 5], "roofs": {"gable": 8, "flat": 1}, "ridge": {"along": 1}, "rows": HOME,
        "fence": {"low wall": 2, "hedge": 2, "none": 2}, "dormers": {"chance": 0.35},
        "chimneys": {"chance": 0.5, "at": "party"},
        "parts": [{"id": "annex", "side": "back", "at": "end", "wx": [0.5, 1.0], "d": [2.4, 3.6], "storeys": 1,
                   "h": [2.6, 2.8], "roofs": {"flat": 1}, "parapet": [0.1, 0.2], "chance": 0.35,
                   "rows": [{"on": "side", "put": "-", "at": "every"}]}]},
    "flats": {                                                              # a stair for every two homes on a floor
        "w": [20, 56], "d": [10, 13], "storeys": [3, 5], "roofs": {"flat": 7, "gable": 2, "hip": 1}, "bay": [2.7, 3.6],
        "setback": [4, 12], "gap": [8, 20], "stair": "common", "fence": {"none": 3, "hedge": 1},
        "rows": [{"on": "main", "rows": "ground", "put": "D", "at": "middle", "step": 15},
                 {"on": "front", "rows": "upper", "put": "C", "at": "door"},
                 {"on": ["front", "back"], "rows": "upper", "put": "B", "at": {"even": 1, "odd": 1}, "chance": 0.7},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"}],
        "parts": [PLANT]},
    "gallery": {                                                            # ~ every home's door on an open gallery
        "w": [40, 90], "d": [10, 12.5], "storeys": [4, 11], "roofs": {"flat": 1}, "bay": [2.8, 3.4], "h": [2.75, 2.85],
        "setback": [8, 20], "gap": [20, 40], "stair": "common", "colours": CONCRETE,
        "rows": [{"on": "front", "rows": "upper", "put": "AW", "at": "every"},
                 {"on": "main", "rows": "ground", "put": "D", "at": "middle", "step": 40},
                 {"on": "main", "rows": "ground", "put": "G", "at": "odd", "chance": 0.5},
                 {"on": "back", "rows": "upper", "put": "B", "at": "even"},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"}],
        "parts": [{"id": "stairs", "side": "left", "at": "front", "w": [4.5, 6], "d": [5.5, 7.5], "more": 1,
                   "roofs": {"flat": 1}, "rows": [{"on": ["front", "side", "back"], "put": "C", "over": "*",
                                                   "at": "middle"},
                                                  {"on": "front", "rows": "ground", "put": "D", "over": "*",
                                                   "at": "middle"}]}]},
    "tower": {                                                              # ~
        "w": [18, 30], "d": [16, 24], "storeys": [9, 25], "roofs": {"flat": 1}, "bay": [2.7, 3.6], "h": [2.85, 3.1],
        "ground_h": [3.6, 4.5], "setback": [6, 20], "gap": [20, 40], "stair": "common", "light": 13, "parapet": [0.8, 1.2],
        "colours": CONCRETE,
        "rows": [{"on": "main", "rows": "ground", "put": "D", "at": "middle"},
                 {"on": "main", "rows": "ground", "put": "S", "at": "every", "chance": 0.6},
                 {"on": ["front", "side", "back"], "rows": "upper", "put": "B", "at": {"ends": 2, "even": 1, "odd": 1}},
                 {"on": "side", "put": "W", "over": "-", "at": "every"},
                 {"on": "back", "rows": "ground", "put": "X", "at": "middle"}],
        "parts": [{**PLANT, "chance": 0.9}]},
    "block": {                                                              # ~ a whole city block round its yard
        "w": [38, 80], "d": [38, 70], "wing": [10, 14], "plan": {"ring": 1}, "storeys": [4, 6], "h": [3.0, 3.4],
        "ground_h": [3.6, 4.4], "roofs": {"gable": 3, "flat": 2, "mansard": 2}, "pitch": [30, 45], "bay": [2.8, 3.6],
        "fronts": "all", "setback": [0, 0], "gap": [12, 16], "stair": "common", "cut": [2.6, 3.0],
        "rows": [{"on": "front", "rows": "ground", "put": "D", "at": "middle", "step": 18},
                 {"on": "front", "rows": "ground", "put": "S", "at": "every", "chance": 0.5},
                 {"on": "main", "rows": "ground", "put": "G", "over": "*", "at": "one"},
                 {"on": "front", "rows": "upper", "put": "B", "at": {"odd": 1, "even": 1}, "chance": 0.4},
                 {"on": "yard", "rows": "ground", "put": "X", "at": "middle"}]},
    # ---- shops and guests
    "shop": {                                                               # a shop with homes above it
        "use": "shop", "w": [5, 9], "d": [10, 14], "storeys": [2, 4], "ground_h": [3.4, 4.0], "party": 2,
        "group": [3, 8], "gap": [0, 0], "setback": [0, 0], "roofs": {"gable": 5, "flat": 4},
        "ridge": {"along": 5, "across": 4}, "ground_bay": [2.6, 4.2],
        "rows": [{"on": "front", "rows": "ground", "put": "S", "at": "every"},
                 {"on": "main", "rows": "ground", "put": "D", "over": "S", "at": "end", "min": 2},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"},
                 {"on": ["main", "back"], "rows": "gable", "put": "W", "over": "-", "at": "middle"}],
        "chimneys": {"chance": 0.4, "at": "party"}},
    "hotel": {                                                              # ~
        "use": "shop", "w": [18, 42], "d": [13, 17], "storeys": [3, 8], "h": [2.95, 3.3], "ground_h": [3.8, 4.6],
        "roofs": {"flat": 5, "mansard": 2, "hip": 2}, "bay": [3.2, 3.9], "stair": "common", "light": 8.5,
        "setback": [0, 8], "gap": [4, 15], "cut": [2.8, 3.2],
        "rows": [{"on": "front", "rows": "ground", "put": "S", "at": "every"},
                 {"on": "main", "rows": "ground", "put": "D", "over": "S", "at": "middle"},
                 {"on": "front", "rows": "upper", "put": "B", "at": "every", "chance": 0.35},
                 {"on": "side", "put": "W", "over": "-", "at": "one", "chance": 0.7},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"}],
        "parts": [PLANT]},
    "petrol": {                                                             # ~ a shop and a roof over the pumps
        "use": "shop", "w": [9, 16], "d": [6, 9], "storeys": 1, "h": [3.2, 3.8], "roofs": {"flat": 1}, "stair": "none",
        "bay": [2.6, 3.4], "setback": [4, 10], "gap": [10, 30], "colours": SHEET[:1],
        "rows": [{"on": "main", "rows": "ground", "put": "S", "at": "every"},
                 {"on": "main", "rows": "ground", "put": "D", "over": "S", "at": "middle"},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"}, {"on": ["back"], "put": "-", "at": "every"}],
        "parts": [{"id": "canopy", "side": "front", "at": "middle", "gap_to": [4, 7], "w": [12, 24], "d": [7, 11],
                   "storeys": 1, "h": [4.8, 5.6], "body": "posts", "roofs": {"flat": 1}, "parapet": [0.6, 0.9]}]},
    # ---- work
    "office": {
        "use": "work", "w": [16, 45], "d": [12, 16], "storeys": [2, 7], "h": [3.3, 3.7], "ground_h": [3.6, 4.4],
        "plan": {"rect": 5, "L": 2, "U": 1}, "wing": [11, 14], "roofs": {"flat": 1}, "bay": [2.4, 3.6],
        "parapet": [0.4, 0.9], "stair": "common", "light": 8.5, "setback": [4, 12], "gap": [8, 20],
        "rows": [{"on": "main", "rows": "ground", "put": "D", "at": "middle"},
                 {"on": "side", "put": "W", "over": "-", "at": "every"},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"}],
        "parts": [PLANT],
        "openings": {"W": {"w": [1.6, 2.6], "h": [1.7, 2.1], "sill": [0.7, 0.9]}, "D": {"w": [1.8, 2.4], "h": [2.4, 2.7]}}},
    "industry": {                                                           # small; larger ones are the workshop's
        "use": "work", "w": [10, 28], "d": [15, 38], "storeys": 1, "h": [5.0, 7.0], "roofs": {"flat": 6, "gable": 4},
        "pitch": [6, 12], "ridge": {"across": 1}, "bay": [4.5, 6.0], "stair": "none", "light": 0, "setback": [6, 15],
        "gap": [6, 20], "overhang": [0.1, 0.2], "colours": SHEET,
        "rows": [{"on": "front", "put": {"W": 1, "-": 1}, "at": "every"},
                 {"on": "main", "rows": "ground", "put": "D", "over": "*", "at": "last"},
                 {"on": "main", "rows": "ground", "put": "G", "over": "W-", "at": {"first": 2, "middle": 1}},
                 {"on": "back", "put": "-", "at": "every"}, {"on": "back", "put": "X", "over": "*", "at": "one"}],
        "openings": {"W": {"w": [1.8, 3.0], "h": [1.0, 1.4], "sill": [1.0, 2.4]}, "G": {"w": [3.2, 4.0], "h": [3.4, 4.2]}}},
    "carpark": {                                                            # ~ 16 m for two rows of cars and the lane
        "use": "store", "w": [32, 66], "d": [32, 34], "storeys": [3, 6], "h": [2.8, 3.2], "roofs": {"flat": 1},
        "parapet": [1.1, 1.2], "bay": [4.8, 5.4], "stair": "none", "light": 0, "setback": [3, 10], "gap": [10, 20],
        "colours": CONCRETE[:1],
        "rows": [{"on": ["front", "side", "back"], "put": "O", "over": "*", "at": "every"},
                 {"on": "main", "rows": "ground", "put": "G", "over": "O", "at": "one"},
                 {"on": "main", "rows": "ground", "put": "D", "over": "O", "at": "first"}],
        "parts": [{"id": "stairs", "side": "right", "at": "front", "w": [4, 5.5], "d": [6, 7.5], "more": 1,
                   "roofs": {"flat": 1}, "rows": [{"on": ["front", "side", "back"], "put": "C", "over": "*",
                                                   "at": "middle"},
                                                  {"on": "front", "rows": "ground", "put": "D", "over": "*",
                                                   "at": "middle"}]}]},
    # ---- public
    "church": {                                                             # ~
        "use": "public", "w": [8, 13], "d": [16, 34], "storeys": 1, "h": [6.0, 10.0], "roofs": {"gable": 1},
        "pitch": [45, 58], "ridge": {"across": 1}, "bay": [3.4, 4.6], "stair": "none", "light": 0, "roof_most": 12,
        "setback": [6, 20], "gap": [15, 40], "margin": 0.6, "wall": 0.6,
        "rows": [{"on": "main", "put": "-", "at": "every"}, {"on": "back", "put": "-", "at": "every"},
                 {"on": "main", "rows": "ground", "put": "D", "over": "*", "at": "middle"},
                 {"on": "side", "put": "H", "over": "*", "at": "every"},
                 {"on": "main", "rows": "gable", "put": "N", "over": "-", "at": "middle"}],
        "openings": {"D": {"w": [1.6, 2.2], "h": [2.6, 3.4]}},
        "parts": [{"id": "tower", "side": "front", "at": "middle", "w": [4, 6], "d": [4, 6], "storeys": [3, 5],
                   "h": [4.0, 5.2], "roofs": {"spire": 3, "hip": 1, "flat": 1}, "pitch": [68, 76], "roof_most": 30,
                   "parapet": [0.8, 1.2], "chance": 0.75, "given": {"side": "top", "spot": "front", "storeys": 1,
                                                                    "h": [3.4, 4.4], "w": [2.2, 3.2], "d": [2.2, 3.2],
                                                                    "rows": [{"on": ["front", "side", "back"], "put": "-", "over": "*", "at": "every"},
                                                                             {"on": ["front", "side", "back"], "rows": "top", "put": "L",
                                                                              "over": "*", "at": "middle"}]},
                   "rows": [{"on": ["front", "side", "back"], "put": "-", "over": "*", "at": "every"},
                            {"on": ["front", "side", "back"], "rows": "top", "put": "L", "over": "*", "at": "middle"},
                            {"on": "front", "rows": "ground", "put": "D", "over": "*", "at": "middle"}]},
                  {"id": "choir", "side": "back", "at": "middle", "wx": [0.6, 0.8], "d": [5, 9], "storeys": 1,
                   "h": [5.0, 5.8], "roofs": {"gable": 1, "hip": 1}, "pitch": [45, 55], "ridge": {"across": 1},
                   "chance": 0.8, "rows": [{"on": ["side", "back"], "put": "H", "over": "*", "at": "middle"}]}]},
    "school": {
        "use": "public", "w": [28, 56], "d": [9, 15], "storeys": [1, 3], "h": [3.4, 3.9], "bay": [3.0, 3.8],
        "plan": {"rect": 3, "L": 3, "U": 2}, "wing": [9, 12], "roofs": {"flat": 5, "gable": 3, "hip": 2},
        "pitch": [25, 40], "stair": "common", "light": 8.5, "setback": [8, 20], "gap": [15, 30],
        "fence": {"mesh": 1, "iron": 1},
        "rows": [{"on": "main", "rows": "ground", "put": "D", "at": "middle"},
                 {"on": "main", "rows": "upper", "put": "C", "at": "door"},
                 {"on": "back", "rows": "ground", "put": "X", "at": "one"}],
        "openings": {"W": {"w": [2.0, 2.8], "h": [1.8, 2.2], "sill": [0.8, 0.95]},
                     "D": {"w": [1.6, 2.2], "h": [2.3, 2.6]}}},
    "station": {                                                            # ~ a middle, two wings, a roof on the platform
        "use": "public", "w": [11, 18], "d": [9, 13], "storeys": 2, "h": [3.4, 4.0], "ground_h": [4.0, 4.8],
        "roofs": {"gable": 2, "hip": 2, "flat": 1}, "pitch": [30, 42], "bay": [2.8, 3.6], "setback": [8, 20],
        "gap": [20, 40], "stair": "common", "light": 14,
        "rows": [{"on": "main", "rows": "ground", "put": "D", "at": "odd"},
                 {"on": "main", "rows": "ground", "put": "D", "at": "middle"},
                 {"on": "back", "rows": "ground", "put": "X", "at": "every"},
                 {"on": ["main", "back"], "rows": "gable", "put": "W", "over": "-", "at": "middle"}],
        "openings": {"D": {"w": [1.4, 1.8], "h": [2.4, 2.8]}, "X": {"w": [1.2, 1.6], "h": [2.3, 2.6]}},
        "parts": [{"id": "wing", "side": "both", "at": "middle", "w": [9, 18], "dx": [0.75, 0.9], "storeys": 1,
                   "h": [3.8, 4.4], "roofs": {"gable": 3, "hip": 2, "flat": 1}, "pitch": [25, 38],
                   "rows": [{"on": "back", "rows": "ground", "put": "X", "at": "one"}]},
                  {"id": "platform", "side": "back", "at": "middle", "w": [30, 60], "d": [4.5, 7], "storeys": 1,
                   "h": [3.6, 3.9], "body": "posts", "roofs": {"flat": 2, "mono": 1}, "pitch": [5, 9],
                   "parapet": [0.2, 0.3], "chance": 0.8}]},
    # ---- the country
    "farm": {                                                               # the house, and the barn behind it
        "use": "farm", "w": [8, 12], "d": [7, 10], "storeys": [1, 2], "h": [2.6, 2.9], "roofs": {"gable": 6, "hip": 2, "halfhip": 2},
        "pitch": [40, 52], "ridge": {"along": 6, "across": 4}, "setback": [8, 25], "gap": [15, 40], "rows": HOME,
        "chimneys": {"chance": 0.8}, "fence": {"hedge": 2, "none": 2, "timber": 1},
        "parts": [{"id": "barn", "side": "back", "at": "middle", "wx": [1.1, 1.5], "d": [12, 24], "storeys": 1,
                   "h": [2.6, 3.6], "roofs": {"gable": 5, "halfhip": 2, "hip": 1}, "pitch": [38, 50],
                   "ridge": {"across": 1}, "chance": 0.6, "roof_most": 11,
                   "rows": [{"on": ["side", "back"], "put": {"N": 1, "-": 2, "W": 1}, "over": "*", "at": "every", "each": "bay"},
                            {"on": "back", "put": "G", "over": "*", "at": "middle"}]}]},
    "barn": {
        "use": "farm", "w": [10, 22], "d": [18, 48], "storeys": 1, "h": [3.4, 5.0], "roofs": {"gable": 8, "mono": 1, "gambrel": 1, "barrel": 1},
        "pitch": [18, 32], "pitch2": [15, 20], "cut": [1.6, 2.4], "ridge": {"across": 1}, "bay": [4.5, 6.0], "stair": "none", "light": 0, "roof_most": 11,
        "setback": [10, 30], "gap": [6, 20],
        "colours": [*SHEET, {"share": 2, "wall": {"boards_upright dark": 2, "boards_upright brown": 1}, "roof": {"fibre_cement grey": 1, "sheet dark": 1}, **_MORE}],
        "rows": [{"on": ["main", "back"], "put": "-", "at": "every"},
                 {"on": ["main", "back"], "put": "G", "over": "*", "at": "middle"},
                 {"on": "side", "put": {"N": 2, "-": 3}, "over": "*", "at": "every", "each": "bay"},
                 {"on": "side", "put": "X", "over": "*", "at": "one", "chance": 0.7}],
        "openings": {"G": {"w": [3.0, 3.9], "h": [2.9, 3.6]}}},
    "silo": {                                                               # ~ round, one or a few beside each other
        "use": "farm", "shape": "round", "w": [3.2, 9.0], "storeys": 1, "h": [9.0, 22.0], "body": "round",
        "roofs": {"spire": 1}, "pitch": [26, 32], "stair": "none", "light": 0, "setback": [10, 30], "gap": [4, 12],
        "margin": 0.05, "bay": [0.9, 9.0], "plinth": [0.1, 0.4], "wall": 0.2, "overhang": [0.05, 0.1],
        "colours": [{"share": 2, "wall": {"sheet white": 1, "sheet grey": 2, "sheet #55705a": 1}, "roof": "sheet grey", **_MORE},
                    {"share": 1, "wall": "concrete grey", "roof": "sheet grey", **_MORE}],
        "rows": [{"on": ["front", "side", "back"], "put": "-", "at": "every"},
                 {"on": "main", "put": "X", "over": "*", "at": "middle"}],
        "openings": {"X": {"w": [0.55, 0.6], "h": [1.2, 1.7], "sill": [0.0, 0.1]}},
        "parts": [{"id": "next", "side": "right", "at": "middle", "gap_to": [0.4, 0.8], "count": [1, 3], "like": "main",
                   "chance": 0.6}]},
}

# the least width of a wing and the least ground, for a building that stands on a given outline
LEAST = {"detached": (4.0, 25), "semi": (4.0, 25), "row": (3.5, 20), "flats": (6.0, 80), "gallery": (7.0, 250),
         "tower": (10.0, 150), "block": (7.0, 500), "shop": (3.5, 25), "hotel": (8.0, 150), "petrol": (4.0, 25),
         "office": (6.0, 80), "industry": (5.0, 40), "carpark": (15.0, 400), "church": (4.0, 40), "school": (6.0, 100),
         "station": (5.0, 50), "farm": (4.5, 35), "barn": (4.0, 20), "silo": (2.0, 4)}

_got: dict = {}


def stair(h: float, common: bool) -> tuple:
    """(width, length, length of a straight one) in metres that a stair for this storey height takes: flights up and down the
    same well with a landing at both ends, or one flight along a wall."""
    step, flight = (0.175, 1.2) if common else (0.19, 0.85)
    tread = 0.27 if common else 0.22
    n = max(2, math.ceil(h / step - 1e-9))
    turns = max(1, int(h / 2.2))                                # a high storey: it goes round more than once
    return 2 * flight + 0.1, math.ceil(n / 2 / turns) * tread + 2 * flight, (n - 1) * tread + 2 * flight


def kinds(style: str = "") -> list:
    """The kinds there are; with a style also the ones it brings itself."""
    own = (ST.raw(style) or {}).get("kinds", {}) if style else {}
    return list(KINDS) + [k for k in own if k not in KINDS]


def like(kind: str, style: str = "", version: int = 0) -> str:
    """The kind of this table a kind stands on (itself, or what a style's own kind is ``like``)."""
    if kind in KINDS:
        return kind
    own = (ST.raw(style, version) or {}).get("kinds", {}).get(kind, {})
    if own.get("like") in KINDS:
        return own["like"]
    raise KeyError(f"There is no kind {kind!r} (there are {', '.join(kinds(style))}).")


def least(kind: str, style: str = "") -> tuple:
    try:
        return LEAST[like(kind, style)]
    except KeyError:
        return 3.5, 12


def spec(kind: str, style: str = ST.BASE, version: int = 0) -> dict:
    """Every value of a kind in a style. Never change what comes back: it is kept."""
    key = (kind, style, version)
    if key not in _got:
        k = like(kind, style, version)
        s = ST.merge({**BASE, "openings": ST.get(ST.BASE)["openings"], "details": ST.get(ST.BASE)["details"]}, KINDS[k])
        d = ST.get(style, version)
        s = ST.merge(s, {"openings": d["openings"] if style != ST.BASE else {}, "details": d["details"]})
        if k in ("office", "school", "industry", "station", "church", "silo", "barn") and "openings" in KINDS[k]:
            # the sizes that make the kind what it is stay; the style's own kinds and uses may still change them
            s = ST.merge(s, {"openings": KINDS[k]["openings"]})
        own = s.get("colours")
        if not ST.knows(style, kind, version):
            s = ST.merge(s, {"openings": {a: {"shutters": "none", "surround": "none"} for a in s["openings"]}})
        for x in ST.layers(style, kind, s["use"], version):
            s = ST.merge(s, x)
        if own and not ST.knows(style, kind, version):
            s["colours"] = own
        if "colours" not in s:
            s["colours"] = ST.get(ST.BASE)["colours"]
        _got[key] = s
    return _got[key]


def needs_entry(b) -> bool:
    """An open frame or sealed vessel needs no walking entrance. A staffed wing still does."""
    layouts = b.details.get("layout", {})
    return any(not p.on and p.body != "posts" and not (
        p.body == "round" and layouts.get(p.id, {}).get("sealed")) for p in b.parts)
