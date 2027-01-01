"""A vehicle's paint and number plate (tasks 0836b, 0883k; no Blender): schemes, a colour for each part, finishes, wear, lettering, an
invented plate. ``tasks/0883/PAINT-API.md`` is the note for whoever draws or places vehicles.

``numbers(sp, places)`` turns a spec's paint into the few numbers the one paint material reads from each vehicle, so vehicles of every
colour share their meshes and the material. ``colours_at`` works the same numbers out without Blender (``blender/vehicle_paint.py`` = its twin:
change both). A scheme runs on from the cab over body and trailer: it counts from the front of the whole train (``on_trailer``).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .. import ral
from . import lettering, spec as SP

AGE = {"kept": .20, "restored": 0.0, "faded": .62, "rusty": 1.0}
UPPER = {"RAL 9010": 50, "RAL 9001": 30, "RAL 1015": 12, "RAL 7035": 6, "RAL 9005": 2}
SCHEMES = {                 # id: (words, how often at random when nothing is said about its use)
    "white": ("Plain white", 40), "one": ("One colour", 26), "line": ("Two colours with a line", 8), "cab": ("Cab in one colour, body in another", 14),
    "stripes": ("Stripes, slanting", 3), "company": ("Company colours and logo", 0), "contractor": ("Contractor yellow or orange, hatched rear", 4),
    "broad": ("Broad stripe with fine lines", 4), "fine": ("Fine stripes", 3), "swoosh": ("Swoosh to the rear", 4), "diagonal": ("Diagonal bands", 3),
    "two": ("Two colours along the waist", 6),
    "fade": ("One colour fades into another", 2), "letters": ("Large lettering and number", 5), "old": ("Old style: lines and shaded letters", 0),
    "municipal": ("Municipal orange, red and white", 1), "rescue": ("Rescue: yellow with squares", 0), "fire_line": ("Fire service: a bright line", 0),
    "fire_slant": ("Fire service: slanting stripes", 0), "utility": ("Utility: a band and warning strips", 1),
    "heavy": ("Heavy haulage", 1), "rental": ("Rental white, name and number", 5), "primer": ("New body, in primer", 0), "bare": ("New body, bare aluminium", 0),
    "halves": ("Two halves, slanting line", 0), "works": ("Works: one colour, warning strip, worn", 0)}       # (0905b, for trains; they suit a lorry too)
RAIL = ("one", "cab", "line", "broad", "halves", "swoosh", "diagonal", "fine", "fade", "works", "white", "company")      # what suits a train (0905b)
BUS = ("white", "one", "line", "broad", "fine", "swoosh", "diagonal", "fade", "halves", "letters", "old", "company")            # what suits a bus (0888g)

# How often each scheme is seen, by what the vehicle is for. Estimates, no counts: only white vans were counted (see ROAD). Most of every row is
# plain, so a street does not look like a paint box. 0883l's uses name one of these rows.
USES = {
    "motorway": {"white": 20, "one": 24, "cab": 26, "line": 6, "broad": 4, "fine": 3, "swoosh": 7, "diagonal": 3, "fade": 2, "stripes": 2, "letters": 6, "rental": 3},
    "town": {"white": 34, "one": 16, "cab": 22, "line": 3, "broad": 5, "fine": 2, "swoosh": 5, "diagonal": 2, "letters": 7, "rental": 6},
    "site": {"white": 14, "one": 34, "cab": 14, "contractor": 18, "line": 8, "broad": 5, "stripes": 3, "diagonal": 2, "letters": 4, "primer": 1},
    "municipal": {"municipal": 62, "white": 14, "one": 10, "contractor": 8, "utility": 6},
    "rescue": {"rescue": 70, "contractor": 14, "one": 10, "white": 6},
    "utility": {"utility": 34, "white": 34, "one": 18, "contractor": 8, "rental": 6},
    "heavy": {"heavy": 46, "one": 20, "line": 18, "broad": 8, "cab": 8},
    "rental": {"rental": 62, "white": 38},
    "old": {"old": 74, "line": 14, "one": 12},
    "rail": {"one": 30, "cab": 14, "line": 14, "broad": 8, "halves": 8, "swoosh": 5, "fine": 4, "diagonal": 3, "fade": 2, "works": 8, "white": 4},
    "old bus": {"one": 46, "line": 54},                                                               # 0888d: thirty years in one livery, no name of a real operator
    "city bus": {"one": 32, "line": 14, "broad": 16, "swoosh": 20, "halves": 10, "fade": 6, "white": 2},          # 0888g: a region's own livery
    "coach": {"letters": 22, "swoosh": 24, "one": 18, "white": 10, "broad": 10, "diagonal": 7, "fine": 4, "fade": 5},
    "new": {"primer": 50, "bare": 30, "white": 20},
    "van": {"white": 52, "one": 32, "letters": 3, "rental": 4, "broad": 2, "fine": 1, "swoosh": 2, "diagonal": 1, "line": 1, "utility": 1, "stripes": 1},
    "plain": {"white": 40, "one": 26, "line": 8, "cab": 14, "stripes": 6, "contractor": 6}}            # what is no lorry: machines (as before 0883k)
NAMED = {"motorway": .75, "town": .8, "site": .7, "municipal": .5, "rescue": .8, "utility": .8, "heavy": .9, "rental": 1.0, "old": .9, "old bus": 0.0, "city bus": .3, "coach": .8, "new": 0.0, "rail": 0.0, "van": .45, "plain": 0.0}      # share with a name on it

# How often a colour is seen, by group. White vans: 57 % in a British count of 2012, silver 11 %
# (https://www.fleetnews.co.uk/news/2012/11/29/white-still-most-popular-van-colour/45587, as quoted in a search result); the
# others are an estimate, not a count: no figures for all of Europe were found.
ROAD = {
    "van": {"RAL 9016": 30, "RAL 9010": 12, "RAL 9006": 14, "RAL 7016": 12, "RAL 9005": 8, "RAL 5010": 8, "RAL 5003": 5, "RAL 3020": 5, "RAL 1021": 2, "RAL 6005": 2, "RAL 7035": 2},
    "truck": {"RAL 9010": 22, "RAL 9016": 14, "RAL 5010": 13, "RAL 3020": 11, "RAL 9006": 7, "RAL 5002": 7, "RAL 6005": 6, "RAL 7016": 6, "RAL 3003": 5, "RAL 9005": 3, "RAL 1021": 3, "RAL 2004": 3},
    "bus": {"RAL 9016": 30, "RAL 9006": 14, "RAL 5010": 9, "RAL 3020": 9, "RAL 6018": 7, "RAL 7016": 7, "RAL 5015": 6, "RAL 1021": 5, "RAL 2004": 4, "RAL 9005": 4, "RAL 4006": 3, "RAL 6005": 2},
    "car": {"RAL 9016": 22, "RAL 7016": 18, "RAL 9005": 18, "RAL 9006": 14, "RAL 7012": 8, "RAL 5003": 8, "RAL 5010": 4, "RAL 3003": 4, "RAL 3020": 2, "RAL 6005": 1, "RAL 8014": 1},
    "machine": {"RAL 1003": 30, "RAL 1007": 14, "RAL 2004": 14, "RAL 2011": 8, "RAL 3020": 8, "RAL 6018": 6, "RAL 7016": 8, "RAL 9010": 4},
}
ROAD["trailer"] = ROAD["truck"]
ROAD["rail"] = {"RAL 3020": 22, "RAL 5010": 14, "RAL 6005": 9, "RAL 1021": 9, "RAL 7016": 9, "RAL 5002": 8, "RAL 3003": 7, "RAL 2004": 6, "RAL 6018": 5, "RAL 9006": 5, "RAL 9010": 6}       # an estimate, no count
BODIES = {"RAL 9010": 60, "RAL 9016": 25, "RAL 9006": 6, "RAL 7035": 5, "RAL 5010": 3, "RAL 1021": 1}        # the body behind a coloured cab
CONTRACTOR = {"RAL 1007": 30, "RAL 1023": 25, "RAL 2004": 20, "RAL 2011": 15, "RAL 1003": 10}
SECOND = {"RAL 5010": 20, "RAL 3020": 18, "RAL 7016": 16, "RAL 6018": 9, "RAL 2004": 9, "RAL 5015": 9, "RAL 9006": 8, "RAL 9005": 6, "RAL 1021": 5}
OLD = {"RAL 3004": 24, "RAL 6005": 24, "RAL 5011": 18, "RAL 3003": 12, "RAL 5001": 10, "RAL 8016": 6, "RAL 1014": 6}
OLD_BUS = {"RAL 2004": 5, "RAL 9001": 5, "RAL 1014": 4, "RAL 1018": 3, "RAL 3020": 3, "RAL 5012": 2, "RAL 6011": 2}        # one colour, and with lines: ground, low part, line
OLD_BUS_LINES = (("RAL 1014", "RAL 3004", "RAL 3003"), ("RAL 1014", "RAL 6005", "RAL 6011"), ("RAL 9001", "RAL 2004", "RAL 2002"), ("RAL 9001", "RAL 5010", "RAL 5015"), ("RAL 1018", "RAL 9001", "RAL 5010"),
                 ("RAL 9002", "RAL 8017", "RAL 2003"), ("RAL 7035", "RAL 3003", "RAL 7016"))
METALLIC = ("RAL 9006", "RAL 9007")
SETS = (                    # colours of a livery with a pattern, that look chosen together: ground, first, second
    ("RAL 9016", "RAL 5010", "RAL 5015"), ("RAL 9016", "RAL 3020", "RAL 7016"), ("RAL 9016", "RAL 6029", "RAL 6018"), ("RAL 9016", "RAL 7016", "RAL 2004"), ("RAL 9016", "RAL 5002", "RAL 1021"),
    ("RAL 5002", "RAL 9016", "RAL 5015"), ("RAL 5011", "RAL 9006", "RAL 2004"), ("RAL 3003", "RAL 9010", "RAL 7016"), ("RAL 7016", "RAL 6018", "RAL 9006"), ("RAL 6005", "RAL 1015", "RAL 9010"),
    ("RAL 1021", "RAL 5002", "RAL 9016"), ("RAL 9006", "RAL 5010", "RAL 7016"), ("RAL 2004", "RAL 9016", "RAL 7016"), ("RAL 9005", "RAL 3020", "RAL 9006"))

PARTS = {                   # what has a colour of its own: the paint's word -> what the user reads
    "low": "Lower cab and bumper", "frame": "Frame", "wheels": "Wheels", "edges": "Body's edges", "tarp": "Tarpaulin", "crane": "Crane",
    "vessel": "Drum or tank", "second": "Its second colour", "works": "Working part"}         # (what these three are on a body says its ``Body.painted``: zones 4, 5, 6)
FINISHES = {"gloss": "Gloss", "metallic": "Metallic", "pearl": "Pearl", "matt": "Matt"}                       # the cab's (``finish``) and, but pearl, the body's (``body_finish``)
BODY_ONLY = {"primer": "Primer", "bare": "Bare metal"}
WEAR = {                    # id: (words, dirt, mud, salt, age): what one word stands for
    "washed": ("Washed", .04, 0.0, 0.0, 0.0), "dusty": ("Dusty", .50, 0.0, 0.0, 0.0), "muddy": ("Muddy from the site", .85, 1.0, 0.0, 0.0),
    "salted": ("Salted in winter", .70, 0.0, 1.0, 0.0), "faded": ("Faded and rusty", .45, .25, 0.0, 1.0),
    "worn": ("Worn and chipped", .40, .15, 0.0, .30)}
HAZARD = {1: ((.80, .80, .78), (.52, .012, .012)), 2: ((.80, .52, .02), (.52, .012, .012)), 3: ((.80, .52, .02), (.012, .012, .013)), 4: ((.80, .80, .78), (.012, .065, .36))}        # red-white, red-yellow, black-yellow, blue-white

GLYPH = {  # strokes on a 0 … 1 (wide) x 0 … 1 (high) field
    "A": ["0,0 .5,1 1,0", ".2,.38 .8,.38"], "B": ["0,0 0,1 .7,1 .95,.78 .7,.53 0,.53", ".7,.53 1,.28 .7,0 0,0"], "C": ["1,.85 .75,1 .25,1 0,.75 0,.25 .25,0 .75,0 1,.15"],
    "D": ["0,0 0,1 .6,1 1,.7 1,.3 .6,0 0,0"], "E": ["1,1 0,1 0,0 1,0", "0,.52 .8,.52"], "F": ["1,1 0,1 0,0", "0,.52 .8,.52"], "G": ["1,.85 .75,1 .25,1 0,.75 0,.25 .25,0 .75,0 1,.25 1,.48 .6,.48"],
    "H": ["0,0 0,1", "1,0 1,1", "0,.5 1,.5"], "I": [".5,0 .5,1"], "K": ["0,0 0,1", "1,1 0,.45 1,0"], "L": ["0,1 0,0 1,0"], "M": ["0,0 0,1 .5,.4 1,1 1,0"], "N": ["0,0 0,1 1,0 1,1"],
    "O": [".25,0 0,.25 0,.75 .25,1 .75,1 1,.75 1,.25 .75,0 .25,0"], "P": ["0,0 0,1 .75,1 1,.77 .75,.5 0,.5"], "R": ["0,0 0,1 .75,1 1,.77 .75,.5 0,.5", ".5,.5 1,0"], "S": ["1,.85 .75,1 .25,1 0,.78 .2,.55 .8,.45 1,.22 .75,0 .25,0 0,.15"],
    "T": ["0,1 1,1", ".5,1 .5,0"], "U": ["0,1 0,.25 .25,0 .75,0 1,.25 1,1"], "V": ["0,1 .5,0 1,1"], "X": ["0,0 1,1", "0,1 1,0"], "Y": ["0,1 .5,.5 1,1", ".5,.5 .5,0"], "Z": ["0,1 1,1 0,0 1,0"],
    "0": [".25,0 0,.25 0,.75 .25,1 .75,1 1,.75 1,.25 .75,0 .25,0"], "1": [".2,.8 .55,1 .55,0"], "2": ["0,.8 .25,1 .75,1 1,.75 0,0 1,0"], "3": ["0,.85 .25,1 .75,1 1,.78 .7,.53 1,.25 .75,0 .25,0 0,.15"],
    "4": [".75,0 .75,1 0,.3 1,.3"], "5": ["1,1 .1,1 .05,.55 .7,.6 1,.35 .8,.05 .25,0 0,.12"], "6": [".9,1 .4,.95 0,.5 0,.25 .25,0 .75,0 1,.25 .75,.52 .1,.45"], "7": ["0,1 1,1 .35,0"],
    "8": [".25,.53 .02,.76 .25,1 .75,1 .98,.76 .75,.53 .25,.53 0,.27 .25,0 .75,0 1,.27 .75,.53"], "9": [".1,0 .6,.05 1,.5 1,.75 .75,1 .25,1 0,.75 .25,.48 .9,.55"], "-": [".1,.45 .9,.45"]}


@dataclass(frozen=True)
class Ready:
    """A ready paint of a body (``Body.ready``, task 0894b): cab, frame and body in colours that go together, by the schemes above. ``choose`` = choices of the body's own it
    comes with ({"drum_look": "wind"})."""
    id: str
    label: str
    paint: dict
    choose: dict = field(default_factory=dict)


LETTERS = "ABDEFGHKLMNPRSTUVXYZ"          # without I, O, Q (read as 1, 0), J, W, C
DIGITS = "0123456789"
GLYPHS = LETTERS + DIGITS + "-"
PLATE_FORM = "L9L-9L9-L"                   # letters and digits in turn (see ``plate_text``)
PLATE_LONG = len(PLATE_FORM)


def linear(colour: str) -> tuple:
    """"RAL 5010" or "#1A2B3C" as the linear numbers a material takes; an unknown one reads white."""
    got = ral.parse_colour(str(colour)) or ral.parse_colour("RAL 9010")
    return tuple(ral.srgb_to_linear(c) for c in got[1])


def light(rgb) -> float:
    """How light a colour looks, 0 … 1."""
    return float(.2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2])


def apart(p, q) -> float:
    """How well one colour shows on another: 1 = not at all."""
    p, q = light(p) + .05, light(q) + .05
    return max(p, q) / min(p, q)


def ink(ground, *wish) -> tuple:
    """A colour one can read on this ground: the first of ``wish`` that stands out, else white or near black."""
    for w in wish:
        if apart(ground, w) >= 3.5:
            return tuple(w)
    return max(((.80, .80, .79), (.010, .011, .013)), key=lambda c: apart(ground, c))


def schemes(sp: dict) -> list:
    """The schemes that fit this vehicle."""
    if SP.get(sp["kind"]).group == "rail":
        return [s for s in RAIL if s != "cab" or SP.trait(sp, "zones")]
    if SP.get(sp["kind"]).group == "bus":
        return list(BUS)
    behind = SP.trait(sp, "zones") or isinstance(sp.get("trailer"), dict)
    return [s for s in SCHEMES if (behind or s not in ("cab", "primer", "bare")) and (s != "two" or SP.design_of(sp).belt)]


def old_bus(sp: dict) -> bool:
    """An older bus: it wears the colours of its time, and thirty years of brushes and salt (0888d)."""
    return sp["kind"] == "bus" and str(sp.get("design", "")).startswith("bus_old")


def use_of(sp: dict) -> str:
    """The row of ``USES`` that fits when nobody says what the vehicle is for."""
    k = SP.get(sp["kind"])
    if k.group == "rail":
        return "rail"
    if k.group == "bus" and old_bus(sp):
        return "old bus"
    if k.group == "bus":
        return "coach" if "coach" in str(sp.get("design", "")) else "city bus"
    if k.group not in ("truck", "trailer", "van"):
        return "plain"
    if "old" in str(sp.get("design", "")):
        return "old"
    if k.group == "van":
        return "van"
    body = str(sp.get("body", ""))
    if any(w in body for w in ("tipper", "mixer", "crane", "skip")) or str(sp.get("design", "")).endswith("site"):
        return "site"
    return "heavy" if sp.get("permit") == "yes" else "town" if "town" in str(sp.get("design", "")) else "motorway"


def random_paint(seed, sp: dict, held=None, colours=None, kit=None, use: str = "") -> dict:
    """The paint of this number. ``held`` = schemes, ``colours`` = the only colours, ``kit`` = (name, colour 1, colour 2) of a brand kit,
    ``use`` = a row of ``USES`` ("" = worked out from the vehicle)."""
    k = SP.get(sp["kind"])
    ok = [s for s in schemes(sp) if held is None or s in held]
    if held is None and SP.design_of(sp).belt:                    # an old private one, a camper, one at an event: never a parcel or building van of today
        ok = [s for s in ok if s in ("white", "one", "two")]
    if colours and held is None:                                  # "these three colours": the schemes that show nothing else
        ok = [s for s in ok if s in ("one", "cab", "line", "stripes")]
    use = use if use in USES else use_of(sp)
    often = USES[use] if held is None and not colours else {s: SCHEMES[s][1] or 1 for s in ok}
    scheme = SP.pick(seed, "scheme", [(s, 90 if s == "two" else often.get(s, 0)) for s in ok]) or "one"
    road = ROAD.get(k.group, ROAD["van"])
    if k.group == "machine" and scheme == "white" and held is None:   # a machine wears its owner's one colour (0889a)
        scheme = "one"

    def one(what, table, without=()):
        t = {c: table.get(c, 1) for c in colours} if colours else table
        return SP.pick(seed, what, [(c, w) for c, w in t.items() if c not in without]) or next(iter(t))

    def roll(what):
        return SP.draw(seed, "paint", what)
    if scheme == "company":
        name, a, b = (tuple(kit) + ("", "", ""))[:3] if kit else ("", "RAL 9016", "RAL 5010")
        return {"scheme": scheme, "c1": a or "RAL 9016", "c2": b or "RAL 5010", "kit": name}
    out = {"scheme": scheme}
    if use == "old bus":
        out["wear"] = SP.pick(seed, "wear", [("worn", 8), ("faded", 1), ("dusty", 1)])
        if not colours and scheme in ("one", "line"):
            line = OLD_BUS_LINES[SP.pick(seed, "set", [(i, 1) for i in range(len(OLD_BUS_LINES))])]
            return {**out, "c1": one("colour", OLD_BUS)} if scheme == "one" else {**out, **dict(zip(("c1", "c2", "c3"), line))}
    whites = () if colours else ("RAL 9010", "RAL 9016")
    if scheme == "two":
        c1 = one("colour", road, whites)
        return {"scheme": scheme, "c1": c1, "c2": one("upper", UPPER, (c1,))}
    if scheme == "contractor":
        out["c1"] = one("contractor", CONTRACTOR)
    elif scheme == "cab":
        out["c1"] = one("colour", road, whites)
        out["c2"] = one("body", BODIES, (out["c1"],))
    elif scheme in ("one", "letters"):
        out["c1"] = one("colour", road, whites if scheme == "one" else ())
    elif scheme == "works":
        out["c1"], out["wear"] = one("works", {"RAL 1003": 5, "RAL 2004": 4, "RAL 1007": 2, "RAL 6011": 2, "RAL 5007": 1}), "worn"
    elif scheme in ("line", "stripes"):
        out["c1"] = one("colour", road)
        out["c2"] = one("second", SECOND, (out["c1"],))
        out["c3"] = one("third", SECOND if not colours else road, (out["c1"], out["c2"]))
    elif scheme in ("broad", "fine", "swoosh", "diagonal", "fade", "heavy", "utility", "halves") and colours:
        out.update(zip(("c1", "c2", "c3"), (list(colours) * 3)[:3]))
    elif scheme in ("broad", "fine", "swoosh", "diagonal", "fade", "heavy", "halves"):
        n = SP.pick(seed, "set", [(i, 1) for i in range(len(SETS)) if scheme != "heavy" or SETS[i][0] not in ("RAL 9016", "RAL 9006")])
        out.update(zip(("c1", "c2", "c3"), SETS[n]))
    elif scheme == "old":
        out["c1"] = one("old", OLD)
        out["c2"] = one("old low", {"RAL 9005": 5, "RAL 3004": 2, "RAL 6005": 2, "RAL 5011": 2, "RAL 1015": 3}, (out["c1"],))
    elif scheme == "rescue":
        out["c2"] = one("rescue", {"RAL 5010": 4, "RAL 3020": 4, "RAL 6024": 2})
    elif scheme == "utility":
        out["c2"] = one("utility", {"RAL 5010": 4, "RAL 6029": 3, "RAL 2004": 2})
    elif scheme in ("fire_line", "fire_slant"):
        out["c1"] = one("fire", {"RAL 3000": 6, "RAL 3024": 2})
        if scheme == "fire_line":
            out["c2"] = one("fire line", {"RAL 9010": 3, "RAL 1026": 3})
    elif scheme == "rental":
        out["c2"] = one("rental", {"RAL 2004": 3, "RAL 6018": 3, "RAL 5015": 3, "RAL 3020": 3, "RAL 4006": 1})
    elif scheme == "primer":
        out["c1"], out["c2"] = one("colour", road), one("primer", {"RAL 7035": 5, "RAL 3009": 3, "RAL 7032": 2})
    elif scheme == "bare":
        out["c1"] = one("colour", road)
    if colours or use in ("plain", "rail", "old bus"):
        return out
    if roll("named") < (1.0 if scheme in ("letters", "rental", "old") else NAMED[use]):
        out["name"] = lettering.pick_name(seed, use, scheme)
    if k.group != "bus" and (scheme in ("letters", "rental", "municipal", "rescue") or roll("number") < .12 and use not in ("van", "old")):                     # (a bus has its fleet number among its choices)
        out["number"] = str(1 + int(roll("which") * 98))
    if out.get("c1") in METALLIC or scheme in ("one", "cab", "swoosh", "fade") and roll("metal") < .16 and light(linear(out["c1"])) < .5:
        out["finish"] = "pearl" if roll("pearl") < .1 else "metallic"
    if scheme in ("one", "line", "cab", "broad") and k.group == "truck" and roll("frame") < .22 and use != "van":
        out["frame"] = SP.pick(seed, "frame colour", [("RAL 3000", 5), ("RAL 7037", 4), ("RAL 9006", 3), (out["c1"], 2)])
    return out


def on_trailer(truck: dict, trailer: dict) -> dict:
    """The trailer's text in the truck's paint: the scheme runs on, one line and one curve from the bumper to the trailer's rear."""
    how, pin = SP.trait(trailer, "hitch")
    eye = SP.trait(truck, "couplings")[how]
    pt = {k: v for k, v in (truck.get("paint") or {}).items() if k not in ("low", "crane", "on")}
    front, length = span(truck)
    pt["on"] = [round(eye[0] - pin[0], 4), round(front, 4), round(length, 4), round(float(SP.trait(truck, "waist")), 4)]
    return {**trailer, "paint": pt, "dirt": truck.get("dirt", .25)}


def span(sp: dict) -> tuple:
    """(x of the front, length) of the whole train, in the vehicle's own coordinates."""
    on = (sp.get("paint") or {}).get("on")
    if on:
        return on[1] - on[0], on[2]
    s = SP.design_of(sp).size(sp)
    rear, t = s.rear, sp.get("trailer")
    if isinstance(t, dict) and SP.design_of(t) is not None and SP.trait(t, "hitch") is not None:
        how, pin = SP.trait(t, "hitch")
        eye = SP.trait(sp, "couplings").get(how)
        if eye is not None:
            rear = min(rear, SP.design_of(t).size(t).rear - pin[0] + eye[0])
    return s.front, s.front - rear


NONE = (0.0, 0.0, 0.0)
NAMES = ("a", "b", "c", "d", "p", "q", "r", "cl", "cf", "cw", "ce", "ct", "cr", "g", "x", "s", "w", "n", "f", "k", "h", "e1", "e2",
         "l0", "l1", "l2", "l3", "l4", "l5", "n0", "n1", "n2", "i1", "i2", "i3", "i4", "cv", "cs", "ck")


def said(colour) -> tuple:
    """A colour that may be left out, as numbers: 1 + each, so that three zeros (a vehicle from before, too) = not said."""
    return tuple(1.0 + c for c in (linear(colour) if isinstance(colour, str) else colour)) if colour else NONE


def given(c) -> bool:
    """Whether a colour that may be left out (``said``) is there."""
    return c[0] > .5


def body_of(sp: dict):
    """The module of a truck's body, or None: it says what of it has a colour of its own (``painted``) and its ready paints."""
    d = SP.design_of(sp)
    return getattr(d.frame.layout(sp), "body", None) if d is not None and d.frame is not None and sp.get("body") else None


def name_colour(sp: dict) -> str:
    """The colour of the user's own name when it has no picture: the company's second one; in another paint one that can be read on its sides."""
    pt = sp.get("paint") or {}
    if pt.get("scheme", "white") == "company":
        return pt.get("c2") or "RAL 5010"
    n = numbers({**sp, "dirt": 0.0})
    ground = [c - 1 for c in n["cv"]] if given(n["cv"]) else n["b"]
    if sp.get("body_drum_look") == "steel":
        ground = (.45, .45, .45)
    got = ink(ground, n["c"], n["a"])
    return "#" + "".join(f"{round(255 * min(1, 12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055)):02X}" for c in got)


def numbers(sp: dict, places=()) -> dict:
    """What the paint material reads from the vehicle, three numbers each (a word left out = 0 = as if there were none):

    ``a`` cab · ``b`` body · ``c`` ``d`` the scheme's other two · ``p`` height of the two-colour line, its half width, hatched rear (1 – 4 of ``HAZARD``)
    · ``q`` slanting stripes: height at the front axle, slope, width · ``r`` dirt, metallic, fine lines' half width · ``cl cf cw ce ct cr`` lower cab,
    frame, wheels, edges, tarpaulin, crane (``said``) · ``g`` height of the lower cab, finish of cab and of body (0 gloss, 1 matt, 2 primer, 3 bare,
    4 metallic) · ``x`` front, 1 / length, pearl · ``s`` a curve over the train: z = s0 + s1 T + s2 T² with T = 0 at the front, 1 at the rear · ``w`` a band on it:
    width at the front, how much wider at the rear, 0 = a band, 1 = all below the curve · ``n`` fine lines: lowest, distance, how many · ``f`` fading from T to T, how much wider than a lorry it is (metres a side)
    · ``k`` squares: lowest, size, rows · ``h`` warning strip: lowest, height, which (+ 10: on the bumper too) · ``e1`` mud, salt, age · ``e2`` 1 + how
    much of the wear cab, body, frame get · ``cv cs ck`` a drum, its second colour, the working part (``said``; left out: the body's, the cab's, the body's) · lettering (``lettering.py``): ``l0`` … ``n2``, ``i1`` … ``i4`` inks.
    ``places`` = the free places for letters its shape found (``meta["places"]``); without them there are none."""
    pt = sp.get("paint") or {}
    s = pt.get("scheme", "white")
    c1, c2 = pt.get("c1") or "RAL 9010", pt.get("c2") or pt.get("c1") or "RAL 5010"
    c3 = pt.get("c3") or "RAL 9010"
    out = {k: NONE for k in NAMES}
    a, b, c, d, p, q = c1, c1, c2, c3, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    on = pt.get("on")
    w = float(on[3] if on else SP.trait(sp, "waist"))
    front, length = span(sp)
    part = {n: pt.get(n) for n in PARTS}
    finish, body_finish = pt.get("finish", ""), pt.get("body_finish") or ("" if pt.get("finish") == "pearl" else pt.get("finish", ""))
    half = .011
    if s == "white":
        a = b = "RAL 9010"
    elif s in ("cab", "two"):
        b = c2
    elif s == "line":
        p = [w, .018, 0.0]
    elif s == "stripes" and length < 7.5:
        q = [w + .55, .42, .20]
    elif s == "stripes":                                                # (on a long one they climb from the cab to the rear's upper edge)
        out["s"], out["w"] = (.45, 1.0, 1.5), (.26, .10, 0.0)
    elif s == "company":
        p, d = [w * .72, .0, 0.0], c2
    elif s == "contractor":
        p[2] = 1.0
    elif s in ("broad", "fine") and SP.get(sp["kind"]).group == "bus":  # (its waist is the lower edge of the glass: the stripes run below it)
        if s == "broad":
            out["s"], out["w"], out["n"] = (w - .31, 0.0, 0.0), (.24, 0.0, 0.0), (w - .13, .055, 2.0)
        else:
            out["n"], half = (w - .42, .085, 5.0), .018
        d = c2 if s == "fine" else pt.get("c3") or c2
    elif s == "broad":
        out["s"], out["w"], out["n"] = (w + .10, 0.0, 0.0), (.42, 0.0, 0.0), (w + .62, .075, 3.0)
        d = pt.get("c3") or c2
    elif s == "fine":
        out["n"], half, d = (w + .12, .12, 5.0), .022, c2
    elif s == "swoosh":
        out["s"], out["w"] = (.35, .25, 3.6), (.10, .32, 1.0)
    elif s == "diagonal":
        slope = 1.6
        out["s"], out["w"] = (1.6 - slope * .52 * length, slope * length, 0.0), (1.9, 0.0, 0.0)
    elif s == "fade":
        out["f"] = (.12, .80, 0.0)
    elif s == "old":
        p, d = [w, 0.0, 0.0], pt.get("c3") or "RAL 1015"
        out["n"], half = (w + .035, .05, 2.0), .007
        part = {**part, "frame": part["frame"] or c2, "wheels": part["wheels"] or d, "low": part["low"] or c2}
        a = b = c1
    elif s == "municipal":
        a = b = pt.get("c1") or "RAL 2011"
        p[2], out["h"] = 1.0, (w + .02, .141, 11.0)
        c, d = "RAL 9016", "RAL 9016"
        part["frame"] = part["frame"] or "RAL 7043"
    elif s == "rescue":
        a = b = pt.get("c1") or "RAL 1026"
        p[2], out["k"], d = 2.0, (w + .06, .30, 2.0), a
        out["h"] = (0.0, 0.0, 10.0 + 2)
    elif s == "fire_line":
        out["n"], half, d = (w + .04, 1.0, 1.0), .035, c2
    elif s == "fire_slant":
        out["h"] = (w - .06, .28, 4.0)
    elif s == "utility":
        a = b = pt.get("c1") or "RAL 9016"
        out["s"], out["w"], out["h"], p[2] = (w + .28, 0.0, 0.0), (.34, 0.0, 0.0), (w + .08, .141, 2.0), 2.0
        d = c2
    elif s == "heavy":
        p, d = [w, .03, 0.0], c3
        out["s"], out["w"] = (w + .30, .10 * length / 10, 0.0), (.20, .25, 0.0)
        part["frame"], out["h"] = part["frame"] or c2, (0.0, 0.0, 11.0)
    elif s == "rental":
        a = b = pt.get("c1") or "RAL 9016"
        out["s"], out["w"], d = (w - .10, 0.0, 0.0), (.11, 0.0, 0.0), c2
    elif s == "halves":                                                  # the rear half in the second colour, an accent beside the slanting line
        out["s"], out["w"] = (2.35 - (.5 * length - 2.6) * 1.7, 1.7 * length, 0.0), (.95, 0.0, 1.0)
    elif s == "works":
        a = b = c1
        out["h"] = (w - .66, .15, 3.0)
    elif s in BODY_ONLY:
        b, body_finish = pt.get("c2") or "RAL 7035" if s == "primer" else "#C9CCCF", s
    if SP.get(sp["kind"]).group == "rail":                          # wider than anything on a road; silver from end to end
        out["f"] = (*out["f"][:2], .22)
        body_finish = body_finish or ("metallic" if linear(b) in [linear(m) for m in METALLIC] else "")
    if on:                                                          # behind a truck: everything is its body
        a = b
        q[0] += q[1] * on[0]
    code = {"matt": 1.0, "primer": 2.0, "bare": 3.0, "metallic": 4.0}
    grade = (code.get(finish, 0.0) if finish != "metallic" else 0.0, code.get(body_finish, 0.0))
    if on:
        grade = (grade[1], grade[1])
    shiny = .55 if (linear(a) in [linear(m) for m in METALLIC] and finish in ("", "metallic") and not on) or finish == "metallic" and not on else 0.0
    wear = WEAR.get(pt.get("wear"))
    out.update(a=linear(a), b=linear(b), c=linear(c), d=linear(d), p=tuple(p), q=tuple(q), r=(float(sp.get("dirt", .25)), shiny, half),
               cl=said(part["low"]), cf=said(part["frame"]), cw=said(part["wheels"]), ce=said(part["edges"]), ct=said(part["tarp"]), cr=said(part["crane"]),
               g=(w * .98 if part["low"] and s == "old" else w * .80 if part["low"] else 0.0, *grade), x=(front, 1 / max(length, 1.0), 1.0 if finish == "pearl" else 0.0),
               e1=tuple(wear[2:]) if wear else (0., 0., AGE.get(sp.get("van_age"), getattr(SP.design_of(sp), "tired", 0.0))), e2=tuple(1.0 + float(pt[f"wear_{n}"]) if f"wear_{n}" in pt else 0.0 for n in ("cab", "body", "frame")))
    out.update(cv=said(part["vessel"]), ck=said(part["works"]), cs=said(part["second"]))
    if not part["second"] and "second" in (getattr(body_of(sp), "painted", None) or ()):                              # stripes on a drum: the cab's colour, or one that shows
        ground = linear(part["vessel"]) if part["vessel"] else out["b"]
        out["cs"] = said(next((q for q in (out["a"], out["c"], out["d"]) if apart(q, ground) > 1.6), ink(ground)))
    lettering.lay(out, pt, places, s == "letters", s == "old", s in ("rental", "municipal"))
    return out


def worn(wear: str, sp: dict) -> dict:
    """The vehicle with this wear: "washed", "dusty", "muddy", "salted", "faded" (``WEAR``)."""
    return {**sp, "dirt": WEAR[wear][1], "paint": {**(sp.get("paint") or {}), "wear": wear}}


def colours_at(n: dict, P, zone=0, cloth=False, face=(0.0, 1.0, 0.0)) -> np.ndarray:
    """The paint's colours at places of the vehicle (m x 3), without letters, dirt and age: what the material's nodes draw. ``zone``, ``cloth``: one for
    all or one each; ``face`` = which way the surface looks."""
    P = np.asarray(P, float).reshape(-1, 3)
    x, y, z = P.T
    zone, cloth = np.broadcast_to(zone, x.shape), np.broadcast_to(cloth, x.shape).astype(bool)
    N = np.broadcast_to(np.asarray(face, float), P.shape)

    def put(on, colour):
        nonlocal col
        col = np.where(np.broadcast_to(on, x.shape)[:, None], colour, col)
    own = lambda c: tuple(v - 1 for v in c)                                                          # noqa: E731
    cab = zone < .4
    col = np.where(cab[:, None], n["a"], n["b"])
    if given(n["ct"]):
        put(cloth, own(n["ct"]))
    t = (n["x"][0] - x) * n["x"][1]
    if n["f"][1] > 0:
        f = np.clip((t - n["f"][0]) / (n["f"][1] - n["f"][0]), 0, 1)
        f = (f * f * (3 - 2 * f))[:, None]
        col = col + (np.asarray(n["c"]) - col) * f
    low = cab & given(n["cl"]) & (z < n["g"][0])
    if given(n["cl"]):
        put(low, own(n["cl"]))
    line, half, hatch = n["p"]
    flat = np.abs(y) < np.where(cab, 1.29, 1.40) + n["f"][2]
    put((z < line) & ~low, n["c"])
    if half > 0:
        put(np.abs(z - line) < half, n["d"])
    wide = n["q"][2]
    if wide > 0:
        up = z - (n["q"][0] + n["q"][1] * x)
        put(flat & (np.abs(up) < wide * .5), n["c"])
        put(flat & (np.abs(up - wide * .85) < wide * .15), n["d"])
    if n["w"][0] > 0:
        up, band = z - (n["s"][0] + t * (n["s"][1] + t * n["s"][2])), n["w"][0] + n["w"][1] * t
        if n["w"][2] > .5:
            put(flat & (up < 0), n["c"])
            put(flat & (band * .35 < up) & (up < band), n["d"])
        else:
            put(flat & (0 < up) & (up < band), n["c"])
            put(flat & (band * 1.15 < up) & (up < band * 1.42), n["d"])
    if n["n"][2] > 0:
        i = np.round((z - n["n"][0]) / n["n"][1])
        put(flat & (0 <= i) & (i < n["n"][2]) & (np.abs(z - n["n"][0] - i * n["n"][1]) < n["r"][2]), n["d"])
    z0, size, rows = n["k"]
    if rows > 0:
        on = flat & (z0 <= z) & (z < z0 + size * rows)
        odd = (np.floor((z - z0) / size) + np.floor(x / size)) % 2 < .5
        put(on & odd, n["c"])
        put(on & ~odd, n["d"])
    z0, high, which = n["h"]
    two = HAZARD.get(int(which) % 10, HAZARD[1])
    side, ahead = np.abs(N[:, 1]) > .7, N[:, 0] > .7
    on = side & (z0 <= z) & (z < z0 + high) | ahead & (which > 9.5) & cab & (.48 < z) & (z < .92)
    dark = np.where(side, z - x, z + np.abs(y)) / .28 % 1 < .5
    put(on & dark, two[1])
    put(on & ~dark, two[0])
    if hatch > .5:
        two = HAZARD[int(round(hatch))]
        on, dark = (zone > 1.5) & (z < 1.95), ((np.abs(y) + z) / .40) % 1 < .5
        put(on & dark, two[1])
        put(on & ~dark, two[0])
    put((2.5 < zone) & (zone < 3.5), own(n["cr"]) if given(n["cr"]) else n["a"])
    for i, k, plain in ((4, "cv", "b"), (5, "cs", "a"), (6, "ck", "b")):   # a drum turns: no pattern counts from the ground on it
        put(np.round(zone) == i, own(n[k]) if given(n[k]) else n[plain])
    return col


def colour_at(n: dict, x, y, z, zone=0, cloth=False, face=(0.0, 1.0, 0.0)) -> np.ndarray:
    """``colours_at`` at one place."""
    return colours_at(n, ((x, y, z),), zone, cloth, face)[0]


def plate_text(seed) -> str:
    """An invented number, letters and digits strictly in turn (K4R-7T2-X). None of the ordinary number
    series of European countries looked up does that (``tasks/0836/VEHICLE-API.md``); only a plate somebody chose freely, as Belgium
    allows, could read the same. It names no country."""
    out = []
    for i, f in enumerate(PLATE_FORM):
        s = LETTERS if f == "L" else DIGITS
        out.append(f if f == "-" else s[int(SP.draw(seed, "plate", i) * len(s))])
    return "".join(out)


CELL = (35, 64)                            # pixels of one sign in the picture of signs


def glyph_picture() -> np.ndarray:
    """All signs side by side (the first is empty) as h x w numbers 0 … 1, rows from the bottom up: above 0.5 = ink. A soft edge
    (the distance to the stroke), so the material draws a sharp letter at any size."""
    w, h = CELL
    out = np.zeros((h, w * (len(GLYPHS) + 1)))
    yy, xx = np.mgrid[0:h, 0:w] + .5
    for k, c in enumerate(GLYPHS):
        d = np.full((h, w), 99.0)
        for stroke in GLYPH[c]:
            q = [np.array([6.5 + (w - 13) * float(a), 7 + (h - 14) * float(b)]) for a, b in (t.split(",") for t in stroke.split())]
            for a, b in zip(q, q[1:]):
                ab = b - a
                t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (ab @ ab), 0, 1)
                d = np.minimum(d, np.hypot(xx - a[0] - t * ab[0], yy - a[1] - t * ab[1]))
        out[:, w * (k + 1):w * (k + 2)] = np.clip(.5 - (d - 3.3) / 6, 0, 1)
    return out


def plate_codes(text: str) -> list:
    """The plate's signs as numbers for the material: 1 … = its place in ``GLYPHS``, 0 = empty; always nine."""
    t = str(text or "").upper()[:PLATE_LONG]
    t = t.center(PLATE_LONG)
    return [float(GLYPHS.find(c) + 1) for c in t]
