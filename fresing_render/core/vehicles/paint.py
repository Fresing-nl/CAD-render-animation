"""A vehicle's paint and number plate (task 0836b; no Blender): schemes, colours as seen on the road, an invented plate.

``numbers(sp)`` turns a spec's paint into the few numbers the one paint material reads from each vehicle, so vehicles of
every colour share their meshes and the material.
"""
from __future__ import annotations

import numpy as np

from .. import ral
from . import spec as SP

SCHEMES = {                 # id: (words, how often at random)
    "white": ("Plain white", 40), "one": ("One colour", 26), "line": ("Two colours with a line", 8), "cab": ("Cab in one colour, body in another", 14),
    "stripes": ("Stripes", 6), "company": ("Company colours and logo", 0), "contractor": ("Contractor yellow or orange, hatched rear", 6), "two": ("Two colours along its dividing line", 0)}

# How often a colour is seen, by group. White vans: 57 % in a British count of 2012, silver 11 %
# (https://www.fleetnews.co.uk/news/2012/11/29/white-still-most-popular-van-colour/45587, as quoted in a search result); the
# others are an estimate, not a count: no figures for all of Europe were found.
ROAD = {
    "van": {"RAL 9016": 30, "RAL 9010": 12, "RAL 9006": 14, "RAL 7016": 12, "RAL 9005": 8, "RAL 5010": 8, "RAL 5003": 5, "RAL 3020": 5, "RAL 1021": 2, "RAL 6005": 2, "RAL 7035": 2},
    "truck": {"RAL 9010": 22, "RAL 9016": 14, "RAL 5010": 13, "RAL 3020": 11, "RAL 9006": 7, "RAL 5002": 7, "RAL 6005": 6, "RAL 7016": 6, "RAL 3003": 5, "RAL 9005": 3, "RAL 1021": 3, "RAL 2004": 3},
    "car": {"RAL 9016": 22, "RAL 7016": 18, "RAL 9005": 18, "RAL 9006": 14, "RAL 7012": 8, "RAL 5003": 8, "RAL 5010": 4, "RAL 3003": 4, "RAL 3020": 2, "RAL 6005": 1, "RAL 8014": 1},
    "machine": {"RAL 1003": 30, "RAL 1007": 14, "RAL 2004": 14, "RAL 2011": 8, "RAL 3020": 8, "RAL 6018": 6, "RAL 7016": 8, "RAL 9010": 4},
}
ROAD["trailer"] = ROAD["truck"]
BODIES = {"RAL 9010": 60, "RAL 9016": 25, "RAL 9006": 6, "RAL 7035": 5, "RAL 5010": 3, "RAL 1021": 1}        # the body behind a coloured cab
CONTRACTOR = {"RAL 1007": 30, "RAL 1023": 25, "RAL 2004": 20, "RAL 2011": 15, "RAL 1003": 10}
SECOND = {"RAL 5010": 20, "RAL 3020": 18, "RAL 7016": 16, "RAL 6018": 9, "RAL 2004": 9, "RAL 5015": 9, "RAL 9006": 8, "RAL 9005": 6, "RAL 1021": 5}
UPPER = {"RAL 9010": 50, "RAL 9001": 30, "RAL 1015": 12, "RAL 7035": 6, "RAL 9005": 2}                       # above a classic van's dividing line
CLASSIC = {"RAL 5024": 18, "RAL 3013": 14, "RAL 6021": 12, "RAL 5009": 12, "RAL 2001": 9, "RAL 1014": 9, "RAL 6027": 8, "RAL 6011": 7, "RAL 3012": 6, "RAL 8024": 5}      # … and below it (an estimate from photos)
METALLIC = ("RAL 9006", "RAL 9007")

GLYPH = {  # strokes on a 0 … 1 (wide) x 0 … 1 (high) field
    "A": ["0,0 .5,1 1,0", ".2,.38 .8,.38"], "B": ["0,0 0,1 .7,1 .95,.78 .7,.53 0,.53", ".7,.53 1,.28 .7,0 0,0"], "C": ["1,.85 .75,1 .25,1 0,.75 0,.25 .25,0 .75,0 1,.15"],
    "D": ["0,0 0,1 .6,1 1,.7 1,.3 .6,0 0,0"], "E": ["1,1 0,1 0,0 1,0", "0,.52 .8,.52"], "F": ["1,1 0,1 0,0", "0,.52 .8,.52"], "G": ["1,.85 .75,1 .25,1 0,.75 0,.25 .25,0 .75,0 1,.25 1,.48 .6,.48"],
    "H": ["0,0 0,1", "1,0 1,1", "0,.5 1,.5"], "I": [".5,0 .5,1"], "K": ["0,0 0,1", "1,1 0,.45 1,0"], "L": ["0,1 0,0 1,0"], "M": ["0,0 0,1 .5,.4 1,1 1,0"], "N": ["0,0 0,1 1,0 1,1"],
    "O": [".25,0 0,.25 0,.75 .25,1 .75,1 1,.75 1,.25 .75,0 .25,0"], "P": ["0,0 0,1 .75,1 1,.77 .75,.5 0,.5"], "R": ["0,0 0,1 .75,1 1,.77 .75,.5 0,.5", ".5,.5 1,0"], "S": ["1,.85 .75,1 .25,1 0,.78 .2,.55 .8,.45 1,.22 .75,0 .25,0 0,.15"],
    "T": ["0,1 1,1", ".5,1 .5,0"], "U": ["0,1 0,.25 .25,0 .75,0 1,.25 1,1"], "V": ["0,1 .5,0 1,1"], "X": ["0,0 1,1", "0,1 1,0"], "Y": ["0,1 .5,.5 1,1", ".5,.5 .5,0"], "Z": ["0,1 1,1 0,0 1,0"],
    "0": [".25,0 0,.25 0,.75 .25,1 .75,1 1,.75 1,.25 .75,0 .25,0"], "1": [".2,.8 .55,1 .55,0"], "2": ["0,.8 .25,1 .75,1 1,.75 0,0 1,0"], "3": ["0,.85 .25,1 .75,1 1,.78 .7,.53 1,.25 .75,0 .25,0 0,.15"],
    "4": [".75,0 .75,1 0,.3 1,.3"], "5": ["1,1 .1,1 .05,.55 .7,.6 1,.35 .8,.05 .25,0 0,.12"], "6": [".9,1 .4,.95 0,.5 0,.25 .25,0 .75,0 1,.25 .75,.52 .1,.45"], "7": ["0,1 1,1 .35,0"],
    "8": [".25,.53 .02,.76 .25,1 .75,1 .98,.76 .75,.53 .25,.53 0,.27 .25,0 .75,0 1,.27 .75,.53"], "9": [".1,0 .6,.05 1,.5 1,.75 .75,1 .25,1 0,.75 .25,.48 .9,.55"], "-": [".1,.45 .9,.45"]}

LETTERS = "ABDEFGHKLMNPRSTUVXYZ"          # without I, O, Q (read as 1, 0), J, W, C
DIGITS = "0123456789"
GLYPHS = LETTERS + DIGITS + "-"
PLATE_FORM = "L9L-9L9-L"                   # letters and digits in turn (see ``plate_text``)
PLATE_LONG = len(PLATE_FORM)


def linear(colour: str) -> tuple:
    """"RAL 5010" or "#1A2B3C" as the linear numbers a material takes; an unknown one reads white."""
    got = ral.parse_colour(str(colour)) or ral.parse_colour("RAL 9010")
    return tuple(ral.srgb_to_linear(c) for c in got[1])


def schemes(sp: dict) -> list:
    """The schemes that fit this vehicle."""
    belt = SP.design_of(sp).belt
    return [s for s in SCHEMES if (s != "cab" or SP.trait(sp, "zones")) and (s != "two" or belt)]


def random_paint(seed, sp: dict, held=None, colours=None, kit=None) -> dict:
    """The paint of this number. ``held`` = schemes, ``colours`` = the only colours, ``kit`` = (name, colour 1, colour 2) of a brand kit."""
    k = SP.get(sp["kind"])
    ok = [s for s in schemes(sp) if held is None or s in held]
    if held is None and SP.design_of(sp).belt:                    # an old private one, a camper, one at an event: never a parcel or building van of today
        ok = [s for s in ok if s in ("white", "one", "two")]
    if colours and held is None:                                  # "these three colours": the schemes that show nothing else
        ok = [s for s in ok if s in ("one", "cab", "line", "stripes", "two")]
    scheme = SP.pick(seed, "scheme", [(s, 90 if s == "two" else SCHEMES[s][1] or (1 if held else 0)) for s in ok]) or "one"
    road = ROAD.get(k.group, ROAD["van"])

    def one(what, table, without=()):
        t = {c: table.get(c, 1) for c in colours} if colours else table
        return SP.pick(seed, what, [(c, w) for c, w in t.items() if c not in without]) or next(iter(t))
    if scheme == "white":
        return {"scheme": "white"}
    if scheme == "contractor":
        return {"scheme": scheme, "c1": one("contractor", CONTRACTOR)}
    if scheme == "company":
        name, a, b = (tuple(kit) + ("", "", ""))[:3] if kit else ("", "RAL 9016", "RAL 5010")
        return {"scheme": scheme, "c1": a or "RAL 9016", "c2": b or "RAL 5010", "kit": name}
    whites = () if colours else ("RAL 9010", "RAL 9016")
    if scheme == "cab":
        c1 = one("colour", road, whites)
        return {"scheme": scheme, "c1": c1, "c2": one("body", BODIES, (c1,))}
    if scheme == "two":
        c1 = one("colour", CLASSIC, ("RAL 9010", "RAL 9001"))
        return {"scheme": scheme, "c1": c1, "c2": one("upper", UPPER, (c1,))}
    c1 = one("colour", road, whites if scheme == "one" else ())
    if scheme == "one":
        return {"scheme": scheme, "c1": c1}
    c2 = one("second", SECOND, (c1,))
    return {"scheme": scheme, "c1": c1, "c2": c2, "c3": one("third", SECOND if not colours else road, (c1, c2))}


AGE = {"kept": .20, "restored": 0.0, "faded": .62, "rusty": 1.0}             # a van that has a choice "age": 0 = as new … .6 = chalky and dull … 1 = rusting through


def numbers(sp: dict) -> dict:
    """What the paint material reads from the vehicle: colours ``a`` (cab), ``b`` (body), ``c``, ``d``; ``p`` = height of the two-colour
    line, its half width, hatched rear 0 / 1; ``q`` = stripes: height at the front axle, slope, width; ``r`` = dirt, metallic, age (``AGE``)."""
    pt = sp.get("paint") or {}
    s = pt.get("scheme", "white")
    c1, c2 = pt.get("c1") or "RAL 9010", pt.get("c2") or pt.get("c1") or "RAL 5010"
    c3 = pt.get("c3") or "RAL 9010"
    a, b, c, d, p, q = c1, c1, c2, c3, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    w = float(SP.trait(sp, "waist"))
    if s == "white":
        a = b = "RAL 9010"
    elif s in ("cab", "two"):
        b = c2
    elif s == "line":
        p = [w, .018, 0.0]
    elif s == "stripes":
        q = [w + .55, .42, .20]
    elif s == "company":
        p, d = [w * .72, .0, 0.0], c2
    elif s == "contractor":
        a = b = c1
        p[2] = 1.0
    return {"a": linear(a), "b": linear(b), "c": linear(c), "d": linear(d), "p": tuple(p), "q": tuple(q),
            "r": (float(sp.get("dirt", .25)), .55 if a in METALLIC else 0.0, AGE.get(sp.get("van_age"), 0.0))}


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
