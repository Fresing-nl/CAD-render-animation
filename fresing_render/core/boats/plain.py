"""Shapes that are drawn plainly at Normal (task 0890b; no Blender): same names and sizes as in ``vehicles/kit.py``, ``fit.py`` and ``ship_kit.py``, at Close-up and Light the same shapes.

At Normal a ship is seen whole: a rounding of 2 cm on a block costs nine times its triangles and shows nothing, a pipe of 10 cm is round with six sides. Drawn so from the start
nothing has to be thinned afterwards, and what is large (plates, walls) keeps its surface.
"""
from __future__ import annotations

from ..vehicles import kit
from . import fit as F, ship_kit as K


def plain() -> bool:
    """Is this Normal?"""
    return F.LEVEL[0] == "near"


def few(n: int, r: float) -> int:
    """The sides of something round with radius r, m."""
    if not plain():
        return n
    return min(n, 3 if r < .04 else 4 if r < .075 else 5 if r < .11 else 6 if r < .16 else 8 if r < .35 else 12 if r < .8 else 18)


def _small(r):
    return 0 if plain() and r < .09 else r


def slab(name, mat, x0, x1, y0, y1, z0, z1, r=.02, node="body", seg=1):
    return K.slab(name, mat, x0, x1, y0, y1, z0, z1, _small(r), node, 1 if plain() else seg)


def rbox(name, mat, size, at, r=0.0, seg=1, node="body"):
    return kit.rbox(name, mat, size, at, _small(r), 0 if plain() and not _small(r) else min(seg, 1) if plain() else seg, node)


def cyl(name, mat, a, b, r, n=16, node="body", r2=None, bevel=0.0):
    return F.cyl(name, mat, a, b, r, few(n, r), node, r2, 0.0 if plain() else bevel)


def tube(name, mat, pts, r, n=10, node="body", closed=False, spline=0, flat=1.0, caps=True):
    try:
        big = float(r)
    except TypeError:
        big = max(float(q) for q in r)
    if plain() and closed and len(pts) > 16:
        pts = pts[::2]
    if plain() and big < .5 and name.rpartition(" ")[2] in OPEN:
        caps = False
    return kit.tube(name, mat, pts, r, few(n, big), node, closed, min(spline, 2) if plain() else spline, flat, caps)


OPEN = ('BRACE', 'GUARD', 'WIRE', 'RAIL', 'NET', 'STAIR', 'SIDE', 'LEG')  # thin tubes that end in something else: no lid at Normal
# what nobody sees from where Normal is used, and what may be coarse there: small things only. Plates, walls and decks are never touched.
GONE = ("RAFT STRAP", "LIFEBUOY BAND", "DOOR RIM", "DOOR HANDLE", "DOOR HINGE", "CABINET LATCH", "ANCHOR PIPE LIP", "CHOCK ROLLER", "SIDE PLATFORM HINGE", "SCUPPER", "SCUPPER INSIDE", "GUTTER BAR", "BUFFER STAY",
        "WIPER", "LIFEBOAT LINE", "LADDER CAGE", "WINCH FOOT", "LIFEBOAT PATCH", "VALVE LEVER", "PIPE CLAMP", "HOSE REEL FOOT", "SENSOR POST", "LIFEBOAT HOOK", "EXHAUST RIM", "MAST RAIL", "BELL", "TREAD", "TURNBUCKLE", "LASHING EYE", "PILLAR FOOT",
        "STAGE EYE", "FALL RING", "FALL SHEAVE", "LIFEBOAT LEDGE", "LIFEBOAT HOOK", "RAFT CRADLE", "CURTAIN", "WALL LAMP", "GRILLE FRAME", "LOUVRE FRAME", "GALLERY BRACKET", "LADDER RUNG", "WIRE GUIDE", "RAIL CLIP", "SIDE ROLLER", "LADDER RAIL", "GRILLE SLAT", "COMPASS", "BOOM REST RIB", "CRANE PEDESTAL RIB", "CRANE RING BOLT", "SCREEN CASE", "WIRE PORT FRAME", "BOAT STAGE BEAM", "BOAT STAGE STRUT", "GANGWAY STAY", "LANDING STAY", "HELIDECK NET", "HOSE COAMING", "PLATFORM EDGE", "RAIN STRIP")
COARSE = {"VENT": .35, "LAMP ROUND_GREEN": .05, "LAMP ROUND": .10, "LAMP SHELF": .3, "LAMP DECK": .15, "LAMP SEARCH": .15, "LAMP": .30, "RAFT": .35, "LIFEBUOY": .10, "LIFEBOAT HATCH": .12, "LIFEBOAT WINDOW": .13, "LIFEBOAT TAPE": .3, "LIFEBOAT FENDER": .28, "LIFEBOAT": .32, "ANCHOR CROWN": .25, "ANCHOR RACK": .25, "ANCHOR SHEAVE": .3, "DRAUGHT MARKS": .5, "CRANE PLATE": .7, "SIGN": .7, "ANCHOR WIRE": .4, "DOWN PIPE": .5, "LIFEBOAT RING": .3, "ANCHOR SHACKLE": .3, "WIRE WHEEL": .4, "WINCH GEAR": .3, "CRANE PIN": .35, "CRANE AXLE": .35, "CRANE ROLLER": .4, "CRANE SWIVEL": .35, "CRANE BRAKE": .35, "WIRE SOCKET": .4, "UNDER PIPE": .3, "SIDE PIPE": .35, "PUMP PIPE": .5, "ANCHOR": .6, "HORN": .3, "ROPE COIL": .5, "CHAIN": .6, "RADAR": .5, "ANTENNA": .5, "DISH": .4, "DOME": .4, "WINCH": .35, "PROPELLER": .11, "HELIDECK LEG": .5, "NOZZLE": .15, "GALLERY LAMP": .5, "NAME": .75, "GAS BOTTLE": .3, "PUMP": .35, "POD": .3, "LEG": .4, "CRANE SHEAVE": .2, "CRANE BLOCK SHEAVE": .2, "CRANE HOOK": .15, "CRANE ROPE DRUM": .4, "CRANE DRUM": .3, "CRANE FAN": .28, "MAN BASKET": .4, "SLING": .4, "CRANE RING BOLT": .4, "DAVIT": .4, "FALL": .4, "SHACKLE": .3, "EXHAUST": .5, "SEAT": .4, "CEILING LAMP": .3, "STORE TANK": .6, "SHAFT FIN": .5, "AERIAL FOOT": .5}


def trimmed(m):
    """A finished model as Normal wants it; any other level as it is."""
    if not plain():
        return m
    out = []
    for p in m.parts:
        if p.name in GONE and not p.lamp or p.name == "WINDOW RIM" and p.mat == "frit":
            continue
        f = next((q for n, q in COARSE.items() if p.name.startswith(n)), 1.0)
        out.append(kit.thinned(p, f) if f < 1 and len(p.T) >= (24 if p.lamp else 41) else p)
    m.parts = out
    return m


def finer(parts, ratios) -> list:
    """The parts at Close with the small gear named in ``ratios`` a little coarser: for what stands there dozens of times."""
    if plain() or K.light():
        return parts
    return [kit.thinned(p, ratios[p.name]) if p.name in ratios and len(p.T) >= (24 if p.lamp else 41) else p for p in parts]
