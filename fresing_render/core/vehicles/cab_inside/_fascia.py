"""Reuse the actual mounting feet, vent pitch, passenger box and switch mechanisms."""
from dataclasses import replace
from functools import partial

from ..cab_room import loft
from . import plain_dashboard
from ._front import finish, fitting
from .driver_controls import box, disc, mm


def dashboard(key, title, build, standard="pebble", projection=0):
    return fitting("dashboard", key, title, partial(make, build=build),
                   (finish("metal plastic wood carbon lacquer", standard, "fascia", "Fascia"),),
                   plain_dashboard.MODULES[0].asks, projection=projection/1000)


def make(v, build):
    v = v.at(v.level, v.split)
    v.finish = v.fascia
    model = plain_dashboard.make(v, "work")
    build(v, model)
    return model


def brow(v, m, width, height):
    y = v.driver_y*1000
    m.parts[:] = [p for p in m.parts if p.name != "CLUSTER SHOULDER"]
    for s in (-1, 1):
        m.parts.append(box("BROW RETURN", v.finish, (32, y+s*(width+400)/4, height/2-5),
                           (68, (width-400)/2, height+16), 7, 3))
    m.parts.append(box("BROW VISOR", "black", (24, y, height), (94, width, 14), 6, 3))


def wing(v, m, projection, span):
    # The media bracket is its own slot. Bring the heater, vents and all their
    # pivots along to the new plane, leaving the passenger box on the rail.
    shift = mm((-projection, 0, 0))
    def central(p):
        return (abs(p.V[:, 1].mean() - v.hand*.1) < .157 and p.V[:, 0].mean() < .08
                and p.name not in ("DASH TOP PAD", "DASH PIPING", "DASH RETURN", "LOWER FASCIA",
                                   "DASH CROSS RAIL", "KNEE BOLSTER"))
    m.parts[:] = [p.moved(t=shift) if central(p) else p for p in m.parts]
    for k in ("heat", "fan", "air", "hazard"):
        m.doors[k] = replace(m.doors[k], pivot=tuple(m.doors[k].pivot+shift))
    # A bent return, relieved around the switches at the passenger end.
    rows = []
    for y, scale in ((-span+264, 0), (-121, .81), (-57, 1), (257, 1), (264, .98)):
        x = -projection*scale
        rows.append(mm([(x, y*v.hand, -6), (x+9, y*v.hand, 4), (14, y*v.hand, 4),
                        (14, y*v.hand, -246), (x+10, y*v.hand, -246), (x, y*v.hand, -232)]))
    m.parts.append(loft("RADIO RETURN", v.finish, rows if v.hand > 0 else rows[::-1]))
    for z in (-9, -235):
        m.parts.append(box("RETURN BEAD", "rim", (-projection-2, v.hand*100, z), (6, 306, 5), 2))
    for k in range(4):
        m.parts.append(disc("RADIO FIXING", "steel", (-projection-11, v.hand*(245-295*(k%2)),
                                                        -14 if k < 2 else -229), 3, 4, n=10))
