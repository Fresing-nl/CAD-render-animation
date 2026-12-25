"""A line of axles without its wheels; one wheel, one mudguard, one flap (task 0884a). x = 0 the middle of the axle, z = 0 the road; a wheel: its own middle."""
from __future__ import annotations

import numpy as np

from .. import trailer_parts as TP
from ..kit import circle, manifold
from ..trailer_frame import Axle, Shape
from ._kit import Bench, bar, cross, prism, revolve, solid


def tyre_of(v):
    return TP.Tyre(v.tyre_r, v.tyre_w, v.rim_r, 0.0, 0.0)


# --------------------------------------------------------------------------------------------- the axles
def beam(v):
    """A tube on two trailing arms with air bags."""
    s = Bench(v)
    z, h = v.tyre_r - .012, max(.12, v.hang - v.tyre_r + .012)
    y0 = v.track - v.tyre_w / 2 - .36 if not v.twin else v.inner - v.tyre_w / 2 - .15
    s.tube("AXLE", "castiron", [(0, -v.track + .1, z), (0, v.track - .1, z)], .063, 12 if v.near else 6)
    if not v.near:
        return s.ready()
    s.add(bar("TRAILING ARM", s.frame, [(s.x(q), y0, z + dz) for q, dz in ((-.50, .55 * h), (-.25, .30 * h), (0, .10), (.22, .08), (.40, .12))], [(-.022, -.045), (.022, -.045), (.022, .045), (-.022, .045)], (0, 0, 1.0)), both=True)
    if v.many:
        return s.ready()
    s.side_plate("AXLE HANGER", s.frame, [(-.60, v.hang), (-.40, v.hang), (-.45, z + .42 * h), (-.55, z + .42 * h)], (y0 - .06, y0 + .06))
    k = max(.05, (h - .17) / .30)                                       # an air bag from the arm to the frame
    ys = y0                                                            # beside the beam's flange, not through it
    if abs(y0 - v.girder) < .235:
        ys = v.girder - .235 if v.girder - .235 >= .20 else v.girder + .235
    if abs(ys - y0) > .08:
        s.box("SPRING SEAT", s.frame, (.30, .46), (min(ys - .07, y0), max(ys + .07, y0)), (z + .125, z + .162), .004, both=True)
    s.add(revolve("AIR SPRING", "rubber", [(0, .30 * k), (.12, .30 * k), (.145, .24 * k), (.135, .16 * k), (.15, .09 * k), (.12, .02), (.08, 0), (0, 0)], 18, "z").moved(t=(s.x(.38), ys, z + .16)), both=True)
    s.tube("BRAKE CYLINDER", s.frame, [(.05, .30, z + .10), (.22, .30, z + .12)], .075, 12, both=True)
    s.tube("SHOCK", s.frame, [(.05, y0 - .10, z), (-.22, y0 - .10, v.hang)], .028, 8, both=True)
    return s.ready()


def swing(v):
    """Heavy modules: on each side a turntable under the deck, a bent arm, its ram, a short axle through two wheels."""
    s = Bench(v, "body")
    y, z, r = v.inner - v.tyre_w / 2 - .085, v.bogie_z, v.tyre_r - .012
    few = v.many > 1 and not v.close                                  # one of many
    if few and not v.near:
        s.box("SWING ARM", "body", (-.10, .24), (-y - .06, y + .06), (.36, z - .22), 0, 0)
        return s.ready()
    if v.near:
        s.tube("SWIVEL", "body", [(0, y, z - .05), (0, y, z - .24)], .20, 10 if few else v.pick(28, 20, 8), both=True)
    arm = [(-.16, z - .22), (.16, z - .22), (.34, .70), (.10, .38), (-.03, .30), (-.08, .40), (.10, .72)]
    s.side_plate("SWING ARM", "body", arm if v.level != "light" else [arm[0], arm[1], (.24, .50), (-.03, .30)], (y - .065, y + .065), bevel=0.0 if few else .006)
    if v.near:
        n = 6 if few else 10
        s.tube("AXLE", "castiron", [(0, v.inner - v.tyre_w / 2, r), (0, v.track - .1, r)], .055, n, both=True)
        s.tube("SWING RAM", "chrome", [(-.10, y, z - .26), (.04, y, .52)], .042, n, both=True)
        if few:
            return s.ready()
        s.tube("STEER ROD", "steel", [(-.02, .42, z - .29), (-.02, y - .19, z - .25)], .022, 6, both=True)
    return s.ready()


def torsion(v):
    """Behind a car: a square tube with a rubber-sprung arm at each end."""
    s = Bench(v, "galv")
    z = v.tyre_r - .012
    up = z + .10 if not v.beside else max(z, v.floor - .16)
    e = v.track - v.tyre_w / 2 - .05
    s.box("AXLE", "galv", (.10, .18), (-e + .04, e - .04), (up - .04, up + .04), .006)
    s.side_plate("SWING ARM", "galv", [(.18, up + .04), (.06, up + .04), (-.05, z + .04), (-.05, z - .04), (.03, z - .04), (.18, up - .04)], (e - .03, e))
    if v.near:
        s.tube("AXLE STUB", "steel", [(0, e, z), (0, v.track - .03, z)], .022, 8, both=True)
    return s.ready()


# --------------------------------------------------------------------------------------------- the wheel and what is round it
def wheel(v):
    """The left one, its middle at 0, outside +y; a twin with its inner tyre, both one part."""
    s, t, n = Bench(v), tyre_of(v), v.pick(48, 28, 12) if v.many else v.pick(56, 40, 12)
    if v.tyre_w < .2:
        return _small(s, v, n)
    if v.many > 1 and v.level in ("near", "light"):                           # one of many: a tyre, a rim with its dish, a hub
        return _crowd(s, v, t)
    s.add(TP._wheel(t, v.near, "alu" if v.rim == "alu" else "deep" if v.twin else "steel", n))
    if v.twin:
        w, r = t.w, t.r
        k = 24 if v.near else 8
        s.add(revolve("TYRE", "rubber", [(t.rim, -w * .45), (r * .97, -w * .45), (r, -w * .3), (r, w * .3), (r * .97, w * .45), (t.rim, w * .45)], k, angle=40).moved(t=(0, -v.twin_gap, 0)))
    return s.ready()


def _crowd(s, v, t):
    r, q, b, n = t.r, t.rim, t.w / 2, 16 if v.many > 3 else 28
    if not v.near or v.many == 3:                                     # (a twin from afar, or between two rows of modules: one wide tyre)
        s.add(revolve("TYRE", "rubber", [(r * .6, -b - v.twin_gap), (r, -b * .85 - v.twin_gap), (r, b * .85), (q, b * .9)] if v.twin else [(r * .6, -b), (r, -b * .85), (r, b * .85), (q, b * .9)], 14 if v.near else 5 if v.many == 3 else 7, angle=50), revolve("RIM", "alu" if v.rim == "alu" else "rim", [(q, b * .8), (0, b * .3)], 9 if v.near else 5, angle=50))
        return s.ready()
    s.add(revolve("TYRE", "rubber", [(q, b * .80), (q + .02, b * .95), ((q + r) / 2, b), (r - .012, b * .86), (r, b * .70), (r, -b * .85), (q, -b * .85)], n, angle=40))
    deep = -b * .30 if v.twin else b * .55
    s.add(revolve("RIM", "alu" if v.rim == "alu" else "rim", [(q + .004, b * .82), (q - .012, b * .80), (q - .030, deep), (q * .50, deep + .05), (q * .42, deep + .03)], n * 3 // 4, angle=40))
    s.add(revolve("HUB", "castiron", [(q * .45, deep), (q * .40, deep + .10), (q * .28, deep + .14), (0, deep + .14)], 9, angle=40))
    if v.twin:
        s.add(revolve("TYRE", "rubber", [(q, -b * .9), (r, -b * .8), (r, b * .8), (q, b * .9)], n, angle=40).moved(t=(0, -v.twin_gap, 0)))
    return s.ready()


def _small(s, v, n):
    """Of a trailer behind a car: a tyre with a rounded shoulder, a dish with four holes, a hub with its dust cap."""
    b, r, q = v.tyre_w / 2, v.tyre_r, v.rim_r
    s.add(revolve("TYRE", "rubber", [(q, -b * .80), (q + .02, -b * .95), ((q + r) / 2, -b), (r - .020, -b * .86), (r, -b * .62), (r, b * .62), (r - .020, b * .86), ((q + r) / 2, b), (q + .02, b * .95), (q, b * .80)], n, angle=40))
    look = "alu" if v.rim == "alu" else "rim"
    s.add(revolve("RIM", look, [(q + .006, b * .84), (q - .006, b * .84), (q - .018, b * .5), (q - .020, -b * .8)], max(12, n * 2 // 3), angle=45))
    if not v.near:
        s.add(revolve("RIM", look, [(q, b * .45), (q * .5, b * .55), (0, b * .60)], 10, angle=50))
        return s.ready()
    f = revolve("RIM", look, [(q - .016, b * .10), (q * .78, b * .30), (q * .52, b * .52), (.055, b * .52), (.055, b * .40), (q * .50, b * .40), (q * .76, b * .18), (q - .016, b * -.02)], 32, closed=True, angle=50)
    M = manifold(f)
    for k in range(8):
        a = np.pi * (k + .5) / 4
        M = M - prism(cross(circle(q * .74 * np.cos(a), q * .74 * np.sin(a), q * .10, 10)), TP.SIDE, -.3, .3)
    s.add(solid("RIM", look, M, 40))
    s.add(revolve("HUB", "castiron", [(0, b * .95), (.026, b * .92), (.032, b * .52), (.075, b * .50), (.075, -b * .6), (0, -b * .6)], 16))
    s.add(TP.wheels.ring_of(TP.wheels.nut(.019, .015).moved(t=(0, b * .52, 0)), 4, .049, name="WHEEL NUTS"))
    return s.ready()


def _across(v):
    """(width, middle) of a mudguard over the tyres of one side."""
    return (v.tyre_w, v.track) if not v.twin else (v.track - v.inner + v.tyre_w, (v.track + v.inner) / 2)


def _arc(s, v, d, a0, a1, n):
    w, y = _across(v)
    z, r = v.tyre_r - .012, v.tyre_r + v.gap
    sec = [(0, -w / 2), (.006, -w / 2), (.006, w / 2), (.0, w / 2 + .012), (-.030, w / 2 + .012), (-.030, w / 2 + .004), (0, w / 2 - .002)]
    a = np.radians(np.linspace(a0, a1, n if s.near else 5))
    P = np.stack([s.x(d) + r * np.cos(a), np.full(len(a), y), np.minimum(z + r * np.sin(a), v.top)], 1)
    s.add(bar("MUDGUARD", "black", P, sec, np.stack([np.cos(a), 0 * a, np.sin(a)], 1), angle=30), both=True)


def guard(v):
    s = Bench(v)
    _arc(s, v, 0, 28, 152, 13)
    return s.ready()


def guard_wide(v):
    """Flat over a group of wheels, rounded in front of the first and behind the last."""
    s, (w, y) = Bench(v), _across(v)
    top = min(2 * v.tyre_r - .012 + v.gap, v.top)
    _arc(s, v, 0, 12, 88, 8)
    _arc(s, v, v.group, 92, 168, 8)
    if v.group:
        s.box("MUDGUARD", "black", (0, v.group), (y - w / 2, y + w / 2 + .01), (top - .004, top + .004), .002, both=True)
    return s.ready()


def flap(v):
    s, (w, y) = Bench(v), _across(v)
    k = min(1.0, v.tyre_r / .5)
    s.box("MUD FLAP", "black", (0, .01), (y - w / 2, y + w / 2), (.16 * k, .72 * k), .003, both=True)
    return s.ready()


def _track(t, w):
    y = min(t.y, w / 2 - t.w / 2 - .002) + (max(0.0, (w - 2.57) / 2) if t.r < .45 else 0)
    return round(y, 4), round(y - t.twin, 4) if t.twin else 0.0


_TYRE = ("tyre_r", "tyre_w", "twin")
MODULES = (
    Axle("beam", "Air-sprung axles", beam, weight=9, asks=(*_TYRE, "track", "inner", "hang", "many", "paint", "girder"), track=_track, close=False),
    Axle("swing", "Swinging axles of heavy modules", swing, weight=.3, asks=(*_TYRE, "track", "inner", "bogie_z", "many"), track=lambda t, w: (round(w / 2 - .25, 4), round(w / 2 - .50, 4)), guards=False, close=False),
    Axle("torsion", "Rubber-sprung axle under the bed", torsion, weight=.5, asks=(*_TYRE, "track", "floor", "beside"), track=lambda t, w: (round(w / 2 - t.w / 2 - .03, 4), 0.0), close=False),
    Axle("beside", "Rubber-sprung axle, wheels beside the bed", torsion, weight=.5, asks=(*_TYRE, "track", "floor", "beside"), track=lambda t, w: (round(w / 2 + t.w / 2 + .05, 4), 0.0), close=False),
    Shape("wheel", "Wheel", wheel, asks=(*_TYRE, "rim_r", "rim", "twin_gap", "many"), close=False),
    Shape("guard", "Mudguard", guard, asks=(*_TYRE, "track", "inner", "gap", "top"), close=False),
    Shape("guard_wide", "Mudguard over the group", guard_wide, asks=(*_TYRE, "track", "inner", "gap", "top", "group"), close=False),
    Shape("flap", "Mud flap", flap, asks=(*_TYRE, "track", "inner"), close=False),
)
