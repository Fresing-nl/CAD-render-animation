"""Mobile office, clinic and library (task 0893b): rooms one walks into, with windows, stairs, legs on the road, a side that slides out and an awning.
Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

from dataclasses import replace

import math

import numpy as np

from .. import interior_fittings as fittings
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
    things, holes, _ = R.shell(b, v, cut={"left": ((a, e, R.SILL, b.top - .30),)} if out else None, floor="ply_floor")
    if out:
        with b.only(1):
            R.slid_out(b, a, e, R.SILL, b.top - .30, v.slide_out / 100 if v.slide_out else .75, "slide_l", 1.0 if ready else 0.0)
    if S.shows(v):
        {"office": office, "clinic": clinic, "library": library}[v.use](b, v, holes, (a, e) if out else None, ready)
        if v.use == "clinic":
            q = b.L * .40
            R.lamps(b, 1, .55, (.35, q - .05))
            R.lamps(b, max(1, round(b.L / 2.6) - 1), .55, (q + .05, b.L - .35), first=2)
        else:
            R.lamps(b, max(2, round(b.L / 2.6)), .55)
        if b.near and v.use != "library":
            for s, name in ((1, "left"), (-1, "right")):
                with b.only(s):
                    for h in holes[name]:
                        if h[2] > FLOOR + .5:
                            R.blind(b, h[0] - .03, h[1] + .03, min(h[3] + .025, b.top - .19), .20 + .12 * (h[0] > b.L * .5), z0=h[2])
        with b.only(-1):
            q = None if v.use == "library" else next((d for d in np.arange(b.L - .30, 1.0, -.25) if not any(h[0] - .16 < d < h[1] + .16 for h in holes["right"])), None)
            R.extinguisher(b, q, FLOOR + 1.12) if q else None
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
    return "slide_l", b.h - .012 - .046


def office(b, v, holes, gone, ready):
    """Desks with drawers, screens and chairs, a meeting table between two benches, cupboards."""
    desks = _free(b, holes, "left", gone)
    seats = []
    with b.only(1):
        if gone:
            node, y = _on_slide(b, gone, ready)
            p, q = gone[0] + .10, gone[1] - .10
            n = 2 if q - p > 2.6 else 1
            for k in range(n):
                a, e = p + (q - p) * k / n + .01, p + (q - p) * (k + 1) / n - .01
                R.desk(b, a, e, y, FLOOR + R.SLID, node, (a + .58,))
                seats.append((a + .58, y - .62 + ((v.slide_out or 75) / 100 if ready else 0), FLOOR + (R.SLID if ready else R.SLID)))
        for p, q in desks:
            if q - p > 1.0:
                n = max(1, int((q - p) / 1.45))
                for k in range(n):
                    a, e = p + (q - p) * k / n + .01, p + (q - p) * (k + 1) / n - .01
                    R.desk(b, a, e, b.h - R.IN, FLOOR, "body", (a + min(.58, (e - a) / 2),))
                    seats.append((a + min(.58, (e - a) / 2), b.h - R.IN - .62, FLOOR))
            else:
                R.cupboards(b, p, q, FLOOR, FLOOR + 1.9, .45, rows=2)
    for d, y, f in seats:
        R.seat(b, d, y - .18 - (.03 if round(d * 7) % 2 else 0), f, turn=90)
    with b.only(-1):
        for n, (p, q) in enumerate(_free(b, holes, "right", z=FLOOR + 1.3)):
            if q - p > 1.9 and n == 0:
                R.sofa(b, p, p + .55, 1.05, back=False)
                R.sofa(b, q - .55, q, 1.05, back=False)
                R.table(b, p + .65, q - .65, -b.h + R.IN + .02, -b.h + R.IN + .85, foot=True)
            else:
                R.cupboards(b, p, q, FLOOR, FLOOR + 1.05, .42, rows=2)
                R.bench_top(b, p, q, FLOOR + 1.085, .44)
                if b.v.close and q - p > 1.0:                                 # folders, a plant
                    y = b.h - R.IN
                    for k in range(5):
                        b.box("FOLDER", ("case_blue", "case_grey", "case_red")[k % 3], (p + .06 + .062 * k, p + .118 + .062 * k), (y - .32, y - .04), (FLOOR + 1.084, FLOOR + 1.40), .002, both=True)
                    q = p + .74
                    b.rod("PLANT POT", "plate_white", [(q - .16, y - .20, FLOOR + 1.084), (q - .16, y - .20, FLOOR + 1.21)], (.055, .075), 16, both=True)
                    for k in range(9):
                        w = math.radians(40 * k)
                        b.rod("PLANT", "mark_green", [(q - .16, y - .20, FLOOR + 1.20), (q - .16 + .05 * math.cos(w), y - .20 + .05 * math.sin(w), FLOOR + 1.36), (q - .16 + .13 * math.cos(w), y - .20 + .13 * math.sin(w), FLOOR + 1.38 + .02 * (k % 3))], (.006, .017, .002), 5, both=True)


def _split(spans, m, least=.6):
    """Spans cut where the partition at ``m`` stands."""
    out = []
    for a, e in spans:
        out += [(a, e)] if e < m - .06 or a > m + .06 else [(a, m - .06), (m + .06, e)]
    return [q for q in out if q[1] - q[0] > least]


def clinic(b, v, holes, gone, ready):
    """A couch with its lamp, cupboards with a basin, a partition with a door, a place to wait."""
    m = b.L * .40
    R.wall_across(b, m, door=.10, window=True, open=.8 if ready else 0)
    with b.only(1):
        node, y = _on_slide(b, gone, ready) if gone else ("body", b.h - R.IN)
        p = gone[0] + .25 if gone else m + .5
        q, f_ = p + 1.95, FLOOR + (R.SLID if gone else 0)
        b.box("COUCH", "plate_white", (p + .15, q - .15), (y - .62, y - .10), (f_, f_ + .56), .010, both=True, node=node)
        b.box("COUCH CUSHION", "seat", (p, q), (y - .70, y - .03), (f_ + .555, f_ + .63), .030, both=True, node=node, seg=2)
        b.across("COUCH CUSHION", "seat", [(p, f_ + .62), (p + .55, f_ + .62), (p + .10, f_ + .91), (p + .01, f_ + .88)], y - .69, y - .04, both=True, node=node)
        if b.v.close:
            fittings.couch(b, p, q, y, f_, node)
        for p_, q_ in _split(_free(b, holes, "left", gone), m):
            if q_ < m:
                R.sofa(b, p_, q_, .50)
            elif q_ - p_ > .7:
                R.cupboards(b, p_, q_, FLOOR, FLOOR + 1.90, .42, mat="plate_white", rows=2)
    if b.near:                                                               # a roll of paper over it, a bin beside it, a step, a curtain on its track before it
        with b.only(1):
            f = FLOOR + (R.SLID if gone else 0)
            b.rod("COUCH ROLL", "plate_white", [(p - .085, y - .64, f + .60), (p - .085, y - .09, f + .60)], .055, b.v.pick(16, 8, 4), both=True, node=node)
            b.rod("COUCH ROLL", "alu", [(p - .085, y - .67, f + .60), (p - .085, y - .06, f + .60)], .010, 8, both=True, node=node)
            for w in (y - .665, y - .065):
                b.box("COUCH ROLL", "alu", (p - .095, p + .16), (w - .005, w + .005), (f + .585, f + .600), 0, both=True, node=node, seg=0)
            b.box("COUCH PAPER", "plate_white", (p + .60, q - .01), (y - .60, y - .13), (f + .625, f + .632), .003, both=True, node=node)
            if q + .30 < (gone[1] - .06 if gone else b.L - .2):
                b.rod("BIN", "stainless", [(q + .18, y - .20, f), (q + .18, y - .20, f + .40)], .13, b.v.pick(20, 10, 5), both=True, node=node)
                b.rod("BIN", "black", [(q + .18, y - .20, f + .399), (q + .18, y - .20, f + .43)], (.133, .12), b.v.pick(20, 10, 5), both=True, node=node)
        t = b.top - .14
        with b.only(1):
            a_, e_ = p - .20, min(q + .25, b.L - .40)
            w = b.h - R.IN - 1.02
            b.rod("CURTAIN TRACK", "alu", [(a_, w, t), (e_, w, t)], .012, 8, both=True)
            for d in np.linspace(a_ + .03, e_ - .03, 4):
                b.rod("CURTAIN TRACK", "alu", [(d, w, t), (d, w, b.top - .055)], .006, 6, both=True)
            k = 26 if b.v.close else 8                                       # drawn aside: a bundle of folds
            u = np.linspace(e_ - .42, e_ - .02, k)
            o = w + .035 * np.where(np.arange(k) % 2, 1, -1) if b.v.close else np.full(k, w)
            b.upright("CURTAIN", "case_blue", [*zip(u, o - .004), *zip(u[::-1], o[::-1] + .004)], FLOOR + .35, t - .008, both=True)
        d, y = p + 1.1, .35 + ((v.slide_out or 75) / 100 * .6 if gone and ready else 0)
        b.rod("SURGERY LAMP", "plate_white", [(d, .20, b.top - .08), (d, .20, b.top - .30), (d, y, b.top - .42), (d, y, b.top - .52)], .018, 10)
        b.rod("SURGERY LAMP", "plate_white", [(d, y, b.top - .51), (d, y, b.top - .58)], (.10, .24), 24)
        b.rod("SURGERY LAMP", "lens_white", [(d, y, b.top - .578), (d, y, b.top - .585)], .22, 24)
    with b.only(-1):
        first = True
        for p_, q_ in _split(_free(b, holes, "right"), m):
            if q_ < m:
                R.sofa(b, p_, q_, .50)
                continue
            if q_ - p_ > .6:
                R.counter(b, p_, q_, FLOOR + .06, FLOOR + .92, .56, "plate_white", "stainless", sinks=(p_ + .40,) if first and q_ - p_ > .8 else (), rows=2)
                if b.near:
                    b.box("PLINTH", "dark", (p_, q_), (b.h - R.IN - .46, b.h - R.IN), (FLOOR - .001, FLOOR + .061), 0, both=True, seg=0)
                if first and b.v.close:                                      # gloves and soap on the wall, towels
                    y = b.h - R.IN
                    for k, w in enumerate(("case_blue", "plate_white", "mark_green")):
                        if q_ - p_ > .95 + .16 * k:
                            b.box("GLOVE BOX", w, (p_ + .72 + .16 * k, p_ + .85 + .16 * k), (y - .11, y - .010), (FLOOR + .919, FLOOR + .99), .003, both=True)
                            b.box("GLOVE BOX", "dark", (p_ + .75 + .16 * k, p_ + .82 + .16 * k), (y - .1115, y - .1095), (FLOOR + .94, FLOOR + .97), 0, both=True, seg=0)
                first = False


def library(b, v, holes, gone, ready):
    """Shelves full of books along the walls, low bins one leafs through under the slid-out side, a counter, a bench to read on."""
    def shelves(p, q, y, node="body", top=2.0, f=FLOOR):
        if not b.near:
            return
        n = max(1, round((q - p) / .85))
        w = (q - p) / n
        rows = max(1, int((top - .14) / .345))
        low = node != "body"
        b.box("BOOKCASE", "wood", (p, q), (y - .022, y - .001), (f, f + top), 0, both=True, node=node, seg=0)
        b.box("BOOKCASE", "wood", (p, q), (y - .24, y - .02), (f, f + .085), 0, both=True, node=node, seg=0)
        for k in range(n + 1):
            d = min(max(p + w * k, p + .012), q - .012)
            b.box("BOOKCASE", "wood", (d - .012, d + .012), (y - .30, y - .021), (f, f + top), .002, both=True, node=node)
        lean = .10 if low else .0                                            # low ones lean back, so that one reads the covers from above
        for j, z in enumerate(f + .10 + (top - .11) * np.arange(rows + 1) / rows):
            if j == rows and low:
                break
            for k in range(n):
                a, e = p + w * k + .013, p + w * (k + 1) - .013
                b.run("BOOKCASE", "wood", [(y - .295, z - .011 + lean * .27), (y - .0225, z - .011), (y - .0225, z + .011), (y - .295, z + .011 + lean * .27)], a, e, both=True, node=node)
                if j == rows:
                    continue
                if b.v.close:
                    fittings.book_rail(b, a, e, y - .27, z + .08 + lean * .27, node)
                b.box("SHELF LABEL", "plate_white", (a + .04, a + .16), (y - .2985, y - .2945), (z - .009 + lean * .27, z + .009 + lean * .27), 0, both=True, node=node, seg=0) if b.v.close else None
                at, i = a + .006, j * 5 + k * 3 + (7 if low else 0)
                end = e - (.05 if (i % 3) else .20)                          # some are not full: a bookend, one leans
                while at < end - (.0 if b.v.close else .30):
                    t = (.022 + .013 * ((i * 7) % 4)) if b.v.close else end - at
                    h, g = .205 + .021 * ((i * 3) % 5 if b.v.close else 0), .150 + .016 * (i % 4)
                    if at + t > e - .012:
                        break
                    z_ = z + .011 + lean * .16
                    b.box("BOOKS", BOOKS[(i * 3 + j) % 7], (at, at + t - .0015), (y - .040 - g, y - .040), (z_, z_ + h), 0, both=True, node=node, seg=0)
                    if b.v.close and i % 3 == 0:
                        b.box("BOOK SPINE", "plate_white" if i % 2 else "yellow_hose", (at + .003, at + t - .0045), (y - .0406 - g, y - .0400 - g), (z_ + h * .62, z_ + h * .78), 0, both=True, node=node, seg=0)
                    at, i = at + t, i + 1
                if b.v.close and e - at > .10:
                    b.box("BOOKEND", "black", (at + .002, at + .005), (y - .19, y - .06), (z + .011 + lean * .16, z + .16), 0, both=True, node=node, seg=0)
    with b.only(1):
        if gone:
            node, y = _on_slide(b, gone, ready)
            shelves(gone[0] + .08, gone[1] - .08, y, node, .86, FLOOR + R.SLID)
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
