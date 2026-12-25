"""What stands on a wagon, as plain shapes (task 0905a). x = 0 its middle, z = 0 what it stands on. Containers: ISO 668 (outside sizes)."""
from __future__ import annotations

import math

from ..train_frame import Field, Load, Number, Option
from ..trains._kit import Bench

SIZES = {"20": (6.058, 2.438, 2.591), "30": (9.125, 2.438, 2.591), "40": (12.192, 2.438, 2.591), "45": (13.716, 2.438, 2.896)}


def container(long):
    def make(v):
        s, h = Bench(v, 1), float(v.tall)
        L, w = SIZES[long][0], SIZES[long][1] / 2
        s.box("CONTAINER SHELL", "body", (-L / 2 + .03, L / 2 - .03), (-w + .03, w - .03), (.15, h - .02), .01, 1)
        s.boxes.append(((L, 2 * w, h), (0, 0, h / 2)))
        for x in (-L / 2 + .08, L / 2 - .08):
            s.box("CORNER POST", "body", (x - .08, x + .08), (w - .16, w), (0, h), .01, 1, both=True)
        for z in (.08, h - .06):
            s.box("SIDE RAIL", "body", (-L / 2, L / 2), (w - .1, w), (z - .07, z + .06), .01, 1, both=True)
        if v.near:
            n = round(L / (.28 if v.close else .56))
            for k in range(n):
                x = -L / 2 + .2 + (L - .4) * (k + .5) / n
                s.box("CONTAINER RIB", "body", (x - .06, x + .06), (w - .035, w - .005), (.16, h - .13), .01, 0, both=True)
            for y in (.3, .75):
                s.rail("DOOR BAR", "steel", [(-L / 2 - .01, y, .15), (-L / 2 - .01, y, h - .12)], .018, 6)
                s.rail("DOOR BAR", "steel", [(-L / 2 - .01, -y, .15), (-L / 2 - .01, -y, h - .12)], .018, 6)
        return s.ready()
    return make


def ore(v):
    """An open-top box for ore, 20 ft."""
    s, (L, wide, _h) = Bench(v, 1), SIZES["20"]
    w, h = wide / 2, 1.9
    s.box("TUB SIDE", "body", (-L / 2, L / 2), (w - .06, w), (.05, h), .01, 1, both=True)
    for k in (1, -1):
        s.box("TUB END", "body", (k * L / 2 - k * .06, k * L / 2), (-w, w), (.05, h), .01, 1)
    s.heap(-L / 2 + .08, L / 2 - .08, w - .08, .3, h - .1)
    s.boxes.append(((L, wide, h), (0, 0, h / 2)))
    return s.ready()


def logs(v):
    s, L, r = Bench(v), v.long, .17
    n = 7 if v.near else 3
    r = r if v.near else .4
    for row in range(n):
        for k in range(n - row % 2):
            y = (k - (n - 1 - row % 2) / 2) * 2 * r
            s.drum("LOG", "wood", [(0, -L / 2), (r, -L / 2), (r, L / 2), (0, L / 2)], (0, y, r + row * r * 1.74), n=(14, 9, 6))
    s.boxes.append(((L, 2.3, 2.2), (0, 0, 1.1)))
    return s.ready()


def pipes(v):
    s, L, r = Bench(v), v.long, v.across / 2
    n = max(1, int(2.6 / (2 * r)))
    for row in range(min(n, 2)):
        for k in range(n - row):
            y = (k - (n - 1 - row) / 2) * 2 * r
            s.drum("PIPE", "grey", [(r - .03, -L / 2), (r, -L / 2), (r, L / 2), (r - .03, L / 2), (r - .03, -L / 2)], (0, y, .1 + r + row * r * 1.74), n=(48, 28, 10))
    for x in (-L / 3, L / 3):
        s.box("TIMBER", "wood", (x - .08, x + .08), (-1.3, 1.3), (0, .1), .005, 1)
    s.boxes.append(((L, 2 * r * n, pipe_high(v)), (0, 0, pipe_high(v) / 2)))
    return s.ready()


def pipe_high(v):
    r = v.across / 2
    return .1 + 2 * r + (r * 1.74 if int(2.6 / (2 * r)) > 1 else 0)


def coil(v):
    s, r = Bench(v), v.across / 2
    w = 1.25 / 2
    s.box("CRADLE", "wood", (-r, r), (-w, w), (0, .12), .01, 1)
    s.drum("STEEL COIL", "steel", [(.3, -w), (r, -w), (r, w), (.3, w), (.3, -w)], (0, 0, .1 + r), "y", (64, 32, 12))
    s.boxes.append(((1.7 * r, 2 * w, 1.7 * r), (0, 0, .1 + r)))
    return s.ready()


def plates(v):
    s, L = Bench(v), v.long
    for k in range(4 if v.near else 1):
        s.box("STEEL PLATE", "steel", (-L / 2 + .1 * (k % 2), L / 2 - .1 * (k % 2)), (-1.25, 1.25), (.1 + .06 * k, .15 + .06 * k) if v.near else (.1, .33), .004, 0)
    for x in (-L / 3, 0, L / 3):
        s.box("TIMBER", "wood", (x - .08, x + .08), (-1.25, 1.25), (0, .1), .005, 1)
    s.boxes.append(((L, 2.5, .3), (0, 0, .18)))
    return s.ready()


def machine(v):
    """Something heavy in one piece, on timber."""
    s = Bench(v)
    L, w, h = v.long, v.across / 2, v.tall
    s.box("HEAVY LOAD", "grey", (-L / 2, L / 2), (-w, w), (.12, h), .06, 2, far=True)
    for x in (-L * .35, L * .35):
        s.box("TIMBER", "wood", (x - .12, x + .12), (-w, w), (0, .12), .005, 1)
    return s.ready()


TALL = Field("tall", "Height", (Option("2.591", "2.59 m", 3), Option("2.896", "2.90 m, high", 4)))
HIGH = Field("tall", "Height", (Option("2.896", "2.90 m, high"), Option("2.591", "2.59 m")))


def box(i, label, weight, full, most, tall=TALL):
    return Load(f"c{i}", label, container(i), weight=weight, size=lambda v: (*SIZES[i][:2], float(v.tall)), on="container", full=full, most=most, fields=(tall,), gap=.076)


def long(lo, hi):
    return Number("long", "Length", lo, hi, .1)


MODULES = (
    box("20", "Container, 20 ft", 6, 14.0, 30.5), box("30", "Container, 30 ft", 1, 18.0, 36.0), box("40", "Container, 40 ft", 9, 22.0, 30.5), box("45", "Container, 45 ft", 3, 22.0, 34.0, HIGH),
    Load("ore", "Open box for ore, 20 ft", ore, weight=1, size=lambda v: (6.058, 2.438, 1.95), on="container", full=30.0, most=36.0, gap=.076, close=False),
    Load("logs", "Logs", logs, weight=2, usual={"long": 4.0}, fields=(long(2.0, 12.0),), size=lambda v: (v.long, 2.4, 2.2), on="flat", full=16.0, most=60.0, gap=.3, close=False),
    Load("pipes", "Pipes", pipes, weight=2, usual={"long": 12.0, "across": .6}, fields=(long(3.0, 24.0), Number("across", "Pipe across", .2, 2.6, .05)), size=lambda v: (v.long, 2.6, pipe_high(v)), on="flat", full=20.0, most=90.0, gap=.4, close=False),
    Load("plates", "Steel plates", plates, weight=2, usual={"long": 8.0}, fields=(long(3.0, 18.0),), size=lambda v: (v.long, 2.5, .33), on="flat", full=30.0, most=90.0, gap=.3, close=False),
    Load("coil", "Steel coil", coil, weight=2, usual={"across": 1.6}, fields=(Number("across", "Coil across", .9, 2.1, .05),), size=lambda v: (v.across, 1.25, .1 + v.across), on="coil", full=20.0, most=45.0, gap=.5, close=False),
    Load("machine", "Heavy piece", machine, weight=1, usual={"long": 6.0, "across": 2.8, "tall": 2.6}, fields=(long(1.0, 16.0), Number("across", "Width", .5, 4.5, .05), Number("tall", "Height", .5, 4.2, .05)), size=lambda v: (v.long, v.across, v.tall), on="flat",
         full=40.0, most=400.0, gap=.4, close=False),
)
