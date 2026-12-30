"""Parcel body one walks through (task 0893b): a sliding door in the front corner, a way between shelves on both sides, a roller door at the rear, a roof that lets light in.
Sizes: ``tasks/0893/REF-closed-more.md``."""
from __future__ import annotations

import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _places as S, _rooms as R
from ._closed import FLOOR, OPEN, REAR, SUB, W, Closed, bearing, height
from ._inside import MORE

SIZES = ((.36, .26, .22), (.30, .24, .30), (.45, .30, .16), (.24, .20, .14), (.52, .32, .28), (.33, .28, .12))      # parcels: along, deep, high


def high(v) -> float:
    return v.height or 2.35


def make(v):
    b = Closed(v, high(v))
    things, holes, fr = R.shell(b, v, lit=v.skin == "light", behind=v.open in ("rear", "all"))
    if S.shows(v):
        deep, n = (v.shelf_deep or 50) / 100, int(v.shelves or 4)
        for s, name in ((1, "left"), (-1, "right")):
            with b.only(s):
                for a, e in S.spans(.12, b.L - .22, [h for h in holes[name] if h[2] < FLOOR + 1.6], FLOOR, b.top - .3):
                    if e - a > .6:
                        shelves(b, v, a + .02, e - .02, deep, n, s)
        R.lamps(b, max(2, round(b.L / 2.4)), .0) if len(b.sides) > 1 and v.skin != "light" else None
    return R.finish(b, v, things)


def shelves(b, v, a, e, deep, n, s):
    """A rack along the wall: posts, sheets with a raised edge that lean to the wall, folded up or down, parcels on them."""
    y, top = b.h - R.IN, b.top - (.30 if v.rear == "roller" else .22)
    m = max(1, round((e - a) / 1.05))
    w = (e - a) / m
    pitch = (top - FLOOR - .08) / n
    if not b.near:
        if v.cargo != "none":
            b.box("PARCELS", "carton", (a, e), (y - deep, y), (FLOOR + .1, top - .2), 0, both=True, seg=0)
        return
    for k in range(m + 1):
        for q in (y - deep + .02, y - .02):
            b.box("SHELF POST", "alu", (a + w * k - .016, a + w * k + .016), (q - .018, q + .018), (FLOOR, top), .003, both=True)
    for j in range(n):
        z = FLOOR + .08 + pitch * j
        b.box("SHELF", "galv", (a, e), (y - deep, y + .001), (z - .012, z), .002, both=True)
        b.box("SHELF EDGE", "yellow_hose" if v.edge == "yellow" else "alu", (a, e), (y - deep - .006, y - deep + .008), (z - .028, z + .030), .003, both=True)
        if v.cargo == "none":
            continue
        for k in range(m):
            at, end, i = a + w * k + .022, a + w * (k + 1) - .022, j * 5 + k * 4 + (0 if s > 0 else 3)
            while True:
                kind = (i * 5 + j * 2) % 8
                long, d, h = SIZES[(i * 5 + j) % 6]
                if kind == 6:                                                # a tote full of mailers
                    long, d, h = .38, .30, .20
                if not b.v.close:
                    long = end - at - .03
                if at + long > end or long < .05:
                    break
                d, h = min(d, deep - .07), min(h * (1.15 if i % 3 else .9), pitch - .075)
                y0 = y - deep + .030 + .010 * (i % 3)
                if kind == 6 and b.v.close:
                    b.box("TOTE", "case_blue", (at, at + long), (y0, y0 + d), (z, z + .18), .010, both=True)
                    b.box("TOTE", "case_blue", (at - .008, at + long + .008), (y0 - .008, y0 + d + .008), (z + .160, z + .185), .004, both=True)
                    b.box("TOTE", "dark", (at + .13, at + .25), (y0 - .0095, y0 - .007), (z + .115, z + .145), 0, both=True, seg=0)
                    for q in range(6):
                        b.box("MAILER", ("plate_white", "yellow_hose", "case_grey")[(q + i) % 3], (at + .03 + .055 * q, at + .070 + .055 * q), (y0 + .03, y0 + d - .03), (z + .10, z + .215 + .012 * (q % 3)), .004, both=True)
                    at, i = at + long + .025, i + 1
                    continue
                mat = "plate_white" if i % 4 == 1 else "carton" if i % 4 != 3 else "grey"
                b.box("PARCELS", mat, (at, at + long), (y0, y0 + d), (z, z + h), 0, both=True, seg=0)
                if b.v.close:
                    b.box("PARCEL LABEL", "plate_white" if mat != "plate_white" else "grey", (at + .03, at + min(.15, long - .03)), (y0 - .0015, y0 + .002), (z + h * .35, z + h * .80), 0, both=True, seg=0)
                    b.box("PARCEL TAPE", "carton" if mat != "carton" else "tape", (at + long / 2 - .024, at + long / 2 + .024), (y0 - .0008, y0 + d), (z + h - .05, z + h + .0008), 0, both=True, seg=0) if mat != "grey" else None
                    if h < pitch * .45 and long > .28:                       # a small one on it
                        b.box("PARCELS", "carton" if mat != "carton" else "plate_white", (at + .03, at + .03 + long * .6), (y0 + .03, y0 + d * .8), (z + h, z + h + .09), 0, both=True, seg=0)
                at, i = at + long + (.025 if b.v.close else .10), i + 1


def walls(v, lay):
    return S.walls(v, lay, high(v), W)


def stands(v):
    up = round(min(1.95, SUB + high(v) - .24 - S.BASE), 2)
    return [["sliding", {"wall": "right", "at": .24, "wide": .85, "high": up}]]


FIELDS = (Field("rear", "Rear", (Option("roller", "Roller door", 3), Option("double", "Two doors", 1), S.CLOSED)), Field("cargo", "On the shelves", (Option("parcels", "Parcels", 3), Option("none", "Nothing", 1))),
          height(2.0, 2.7), OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), S.PLACES,
          Number("shelves", "Shelves above each other", 2, 6, 1, "", True, MORE), Number("shelf_deep", "Shelves, depth", 30, 80, 5, "cm", True, MORE), Field("edge", "Shelves' edge", (Option("alu", "Aluminium", 1), Option("yellow", "Yellow", 0)), group=MORE),
          Field("skin", "Roof", (Option("light", "Lets light in", 1), Option("closed", "Closed", 0)), group=MORE))
MODULE = Body("parcel", "Parcel body to walk through", make, version=1, weight=0, fields=FIELDS, length=(3.8, 7.6, .05, 5.2), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .6 + .27 * v.bed, asks=("bed",), usual=REAR, check=lambda v, lay: S.nothing_opens(v, "rear"), walls=walls, stands=stands, fitted=True, says=lambda v: {"shelves": 4, "shelf_deep": 50})
