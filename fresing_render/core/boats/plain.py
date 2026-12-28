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
    return min(n, 5 if r < .06 else 6 if r < .16 else 8 if r < .35 else 12 if r < .8 else 18)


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
    return kit.tube(name, mat, pts, r, few(n, big), node, closed, min(spline, 2) if plain() else spline, flat, caps)


# what nobody sees from where Normal is used, and what may be coarse there: small things only. Plates, walls and decks are never touched.
GONE = ("RAFT STRAP", "LIFEBUOY BAND", "DOOR RIM", "DOOR HANDLE", "DOOR HINGE", "CABINET LATCH", "ANCHOR PIPE LIP", "CHOCK ROLLER", "SIDE PLATFORM HINGE", "SCUPPER", "SCUPPER INSIDE", "GUTTER BAR", "BUFFER STAY",
        "WIPER", "LIFEBOAT LINE", "LADDER CAGE", "WINCH FOOT", "LIFEBOAT PATCH", "VALVE LEVER", "PIPE CLAMP", "HOSE REEL FOOT", "SENSOR POST", "LIFEBOAT HOOK", "EXHAUST RIM", "MAST RAIL", "BELL", "TREAD", "TURNBUCKLE", "LASHING EYE", "PILLAR FOOT",
        "STAGE EYE", "FALL RING", "FALL SHEAVE", "LIFEBOAT LEDGE", "LIFEBOAT HOOK", "RAFT CRADLE", "CURTAIN", "WALL LAMP", "RAIL CLIP", "SIDE ROLLER", "LADDER RAIL", "GRILLE SLAT", "COMPASS")
COARSE = {"VENT": .35, "LAMP": .30, "RAFT": .35, "LIFEBUOY": .30, "LIFEBOAT": .55, "ANCHOR": .6, "HORN": .3, "ROPE COIL": .5, "CHAIN": .6, "RADAR": .5, "ANTENNA": .5, "DISH": .4, "DOME": .4, "WINCH": .5, "PROPELLER BLADE": .5, "SHAFT FIN": .5, "AERIAL FOOT": .5}


def trimmed(m):
    """A finished model as Normal wants it; any other level as it is."""
    if not plain():
        return m
    out = []
    for p in m.parts:
        if p.name in GONE and not p.lamp or p.name == "WINDOW RIM" and p.mat == "frit":
            continue
        f = next((q for n, q in COARSE.items() if p.name.startswith(n)), 1.0)
        out.append(kit.thinned(p, f) if f < 1 and len(p.T) > 40 else p)
    m.parts = out
    return m
