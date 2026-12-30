"""Mobile office, clinic and library (task 0893b): rooms one walks into, with windows, stairs, legs on the road, a side that slides out and an awning.
Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, SUB, W, Closed, bearing, height
from ._inside import MORE

LAMPS = {"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}
BOOKS = ("red_hose", "mark_green", "yellow_hose", "grey", "carton", "dark", "plate_white")


def high(v) -> float:
    return v.height or 2.60


def pushed(v, L) -> tuple:
    """The part of the left side that slides out: from, to."""
    return round(L * .42, 2), round(min(L * .42 + 3.4, L - .55), 2)


def make(v):
    b = Closed(v, high(v))
    out, ready = v.slide == "yes", v.open == "set"
    a, e = pushed(v, b.L)
    things, holes, _ = R.shell(b, v, cut={"left": ((a, e, FLOOR + .02, b.top - .30),)} if out else None, floor="ply_floor")
    if out:
        with b.only(1):
            R.slid_out(b, a, e, FLOOR + .02, b.top - .30, v.slide_out / 100 if v.slide_out else .75, "slide_l", 1.0 if ready else 0.0)
    if S.shows(v):
        {"office": office, "clinic": clinic, "library": library}[v.use](b, v, holes, (a, e) if out else None, ready)
        R.lamps(b, max(2, round(b.L / 2.6)), .55)
    if ready:
        R.stairs(b, v, things)
        if v.legs == "yes":
            R.legs(b, (.30, b.L - .40))
        if v.awning == "yes":
            with b.only(-1):
                R.tent(b, .35, b.L - .35, 3.0, b.top - .10, floor=False)
    return R.finish(b, v, things)


def _free(b, holes, side, gone=None, z=FLOOR + 1.0, least=.6):
    """The pieces of a side where furniture up to ``z`` can stand."""
    h = [q for q in holes[side] if q[2] < z]
    if gone and side == "left":
        h.append((gone[0] - .06, gone[1] + .06, FLOOR, z))
    return [(a + .02, e - .02) for a, e in S.spans(.14, b.L - .16, h, FLOOR, z) if e - a > least]


def _on_slide(b, gone, ready):
    """(node, y of its inner face) of what stands on the part that slides out."""
    return "slide_l", b.h - .012 - .050


def office(b, v, holes, gone, ready):
    """Desks with screens and chairs, a meeting table with benches, cupboards."""
    desks = [(p, q, None) for p, q in _free(b, holes, "left", gone)]
    with b.only(1):
        if gone:
            node, y = _on_slide(b, gone, ready)
            p, q = gone[0] + .10, gone[1] - .10
            b.box("DESK", "wood", (p, q), (y - .68, y + .002), (FLOOR + .72, FLOOR + .75), .006, both=True, node=node)
            for d in (p + .06, (p + q) / 2, q - .06):
                b.box("DESK", "alu", (d - .02, d + .02), (y - .64, y - .04), (FLOOR + .07, FLOOR + .725), .003, both=True, node=node)
            for d in np.arange(p + .55, q - .3, 1.25):
                _screen(b, d, y, node)
        for p, q, _ in desks:
            if q - p > 1.0:
                R.bench_top(b, p, q, FLOOR + .75, .68, legs=True, thick=.03)
                for d in np.arange(p + .55, q - .3, 1.25):
                    _screen(b, d, b.h - R.IN, "body")
            else:
                R.cupboards(b, p, q, FLOOR, FLOOR + 1.9, .45, rows=2)
    k = (v.slide_out or 75) / 100 if gone and ready else 0
    for d in [*(np.arange(gone[0] + .65, gone[1] - .4, 1.25) if gone else ()), *(d for p, q, _ in desks if q - p > 1.0 for d in np.arange(p + .55, q - .3, 1.25))]:
        R.seat(b, d, (.30 + (k if gone and gone[0] < d < gone[1] else 0)), turn=-90)
    with b.only(-1):
        for n, (p, q) in enumerate(_free(b, holes, "right", z=FLOOR + 1.3)):
            if q - p > 1.9 and n == 0:
                R.sofa(b, p, p + .55, 1.05, back=False)
                R.sofa(b, q - .55, q, 1.05, back=False)
                for s in (-1,):
                    R.table(b, p + .65, q - .65, -b.h + R.IN + .02, -b.h + R.IN + .85, foot=True)
            else:
                R.cupboards(b, p, q, FLOOR, FLOOR + 1.05, .42, rows=2)


def _screen(b, d, y, node):
    if b.near:
        b.box("SCREEN", "black", (d - .28, d + .28), (y - .24, y - .20), (FLOOR + .84, FLOOR + 1.17), .006, both=True, node=node)
        b.box("SCREEN", "black", (d - .05, d + .05), (y - .29, y - .15), (FLOOR + .748, FLOOR + .85), .004, both=True, node=node)
        b.box("KEYBOARD", "dark", (d - .20, d + .20), (y - .52, y - .39), (FLOOR + .748, FLOOR + .765), .003, both=True, node=node)


def clinic(b, v, holes, gone, ready):
    """A couch with its lamp, cupboards with a basin, a partition with a door, a place to wait."""
    m = b.L * .40
    R.wall_across(b, m, door=.10, window=True, open=.8 if ready else 0)
    with b.only(1):
        node, y = _on_slide(b, gone, ready) if gone else ("body", b.h - R.IN)
        p = gone[0] + .25 if gone else m + .5
        q = p + 1.95
        b.box("COUCH", "plate_white", (p + .15, q - .15), (y - .62, y - .10), (FLOOR + .07, FLOOR + .60), .010, both=True, node=node)
        b.box("COUCH CUSHION", "seat", (p, q), (y - .70, y - .03), (FLOOR + .595, FLOOR + .70), .030, both=True, node=node, seg=2)
        b.across("COUCH CUSHION", "seat", [(p, FLOOR + .69), (p + .55, FLOOR + .69), (p + .10, FLOOR + .98), (p + .01, FLOOR + .95)], y - .69, y - .04, both=True, node=node)
        for p_, q_ in _free(b, holes, "left", gone):
            if q_ < m:
                R.sofa(b, p_, q_, .50)
            elif q_ - p_ > .7:
                R.cupboards(b, p_, q_, FLOOR, FLOOR + 1.95, .42, mat="plate_white", rows=2)
    if b.near:                                                               # the lamp over the couch
        d, y = p + 1.1, .35 + ((v.slide_out or 75) / 100 * .6 if gone and ready else 0)
        b.rod("SURGERY LAMP", "plate_white", [(d, .20, b.top - .08), (d, .20, b.top - .30), (d, y, b.top - .42), (d, y, b.top - .52)], .018, 10)
        b.rod("SURGERY LAMP", "plate_white", [(d, y, b.top - .51), (d, y, b.top - .58)], (.10, .24), 24)
        b.rod("SURGERY LAMP", "lens_white", [(d, y, b.top - .578), (d, y, b.top - .585)], .22, 24)
    with b.only(-1):
        first = True
        for p_, q_ in _free(b, holes, "right"):
            if q_ < m + .3 and p_ < m - .5:
                R.sofa(b, p_, min(q_, m - .06), .50)
                continue
            p_ = max(p_, m + .06)
            if q_ - p_ > .6:
                R.cupboards(b, p_, q_, FLOOR + .06, FLOOR + .88, .52, mat="plate_white", rows=2)
                R.bench_top(b, p_, q_, FLOOR + .92, .56, "stainless")
                if first and q_ - p_ > .8:
                    R.sink(b, p_ + .40, FLOOR + .92, deep=.56)
                    first = False


def library(b, v, holes, gone, ready):
    """Shelves full of books along the walls, a counter, a bench to read on."""
    def shelves(p, q, y, node="body", top=2.0):
        if not b.near:
            return
        n = max(1, round((q - p) / .85))
        w = (q - p) / n
        b.box("BOOKCASE", "wood", (p, q), (y - .022, y + .002), (FLOOR + (.06 if node != "body" else 0), FLOOR + top), 0, both=True, node=node, seg=0)
        for k in range(n + 1):
            b.box("BOOKCASE", "wood", (p + w * k - .012, p + w * k + .012), (y - .27, y - .02), (FLOOR + (.06 if node != "body" else 0), FLOOR + top), .002, both=True, node=node)
        for j, z in enumerate(np.linspace(FLOOR + .10, FLOOR + top - .02, 6)):
            b.box("BOOKCASE", "wood", (p, q), (y - .27, y - .02), (z - .011, z + .011), .002, both=True, node=node)
            if j == 5 or not b.near:
                continue
            for k in range(n):
                at, i = p + w * k + .02, j * 3 + k
                while at < p + w * (k + 1) - (.05 if b.v.close else .30):    # books: single ones close by, else a row in one colour
                    t = (.026 + .017 * ((i * 7) % 4)) if b.v.close else w - .10
                    h = .23 + .022 * ((i * 5) % 4)
                    b.box("BOOKS", BOOKS[(i * 3 + j) % 7], (at, at + t - .002), (y - .235, y - .03), (z + .010, z + .010 + h), 0, both=True, node=node, seg=0)
                    at, i = at + t, i + 1
    with b.only(1):
        if gone:
            node, y = _on_slide(b, gone, ready)
            low = [q for q in (1.0,)]
            shelves(gone[0] + .08, gone[1] - .08, y, node, low[0] - .10)
        for p, q in _free(b, holes, "left", gone, z=FLOOR + 1.9):
            shelves(p, q, b.h - R.IN)
    with b.only(-1):
        got = _free(b, holes, "right", z=FLOOR + 1.9)
        for k, (p, q) in enumerate(got):
            if k == 0 and q - p < 1.4:
                R.cupboards(b, p, q, FLOOR, FLOOR + .95, .50, mat="wood")
                R.bench_top(b, p, q, FLOOR + .99, .60)
            else:
                shelves(p, q, b.h - R.IN)
        for p, q in _free(b, holes, "right", z=FLOOR + .5):                  # under the windows one sits
            if not [1 for a, e in got if a < q - .3 and e > p + .3]:
                R.sofa(b, p, q, .48, back=False)


def walls(v, lay):
    out = S.walls(v, lay, high(v), W)
    if v.slide == "yes":
        a, e = pushed(v, lay.bed)
        out["left"] = replace(out["left"], kept=(*out["left"].kept, R.P.Keep(a - .07, e + .07, -1, 9, "this part of the side slides out")))
    return out


def stands(v):
    L, room = v.bed, round(min(2.0, SUB + high(v) - .22 - S.BASE), 2)
    out = [["door", {"wall": "right", "at": .45, "wide": .90, "high": room}]]
    n = max(1, int((L - 2.0) / 1.9))
    w = round(min(1.30, (L - 1.9) / n - .35), 2)
    up = 1.05 if v.use != "library" else 1.30
    for k in range(n):
        out.append(["window", {"wall": "right", "at": round(1.65 + k * (L - 1.9) / n, 2), "up": up, "wide": w, "high": .60}])
    if v.slide == "no" and v.use != "library":
        out.append(["window", {"wall": "left", "at": round(L * .5, 2), "up": 1.05, "wide": 1.30, "high": .60}])
    if v.use != "library" and L * .42 > 1.9:
        out.append(["window", {"wall": "left", "at": .60, "up": 1.05, "wide": .90, "high": .60}])
    return out


FIELDS = (Field("use", "Used as", (Option("office", "Office", 3), Option("clinic", "Clinic", 2), Option("library", "Library", 2))), Field("open", "Stands", (Option("closed", "Closed for the road", 12), Option("set", "Set up, doors open", 0))),
          Field("slide", "Side slides out", (Option("yes", "Yes, on the left", 2), Option("no", "No", 2))), Field("awning", "Awning", (Option("yes", "Yes, on the right", 1), Option("no", "No", 1))), height(2.3, 2.9), S.PLACES,
          Number("slide_out", "Slides out by", 40, 90, 5, "cm", True, MORE), Field("legs", "Legs on the road", (Option("yes", "Yes", 1), Option("no", "No", 0)), group=MORE))
MODULE = Body("mobile_room", "Mobile office, clinic, library", make, version=1, weight=0, fields=FIELDS, length=(4.8, 9.6, .05, 7.6), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("closed",), mass=lambda v: 1.6 + .34 * v.bed, asks=("bed", "frame_z"), usual=LAMPS, standing=lambda v: v.open != "closed", walls=walls, stands=stands, fitted=True, says=lambda v: {"slide_out": 75})
