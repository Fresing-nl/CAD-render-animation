"""Articulation and arm cylinders in the rear frame. All pin centres in metres."""
import math

import numpy as np

from ..kit import Door
from ._diesel import line
from ._steel import GREY, STEEL, tube


def pins(side, pivot, arm, y, rh, bend, raised):
    """Fixed foot, eye at zero, eye as drawn, turn axis, gland station, rod length, bore radius."""
    a, t = map(math.radians, (bend, raised))
    s = side
    z = rh*1.08
    # Express the fixed tractor pin in the moving frame.
    yield ("steer", (-.92, s*.58, z), (.62, s*.46, z),
           (.62*math.cos(a)+s*.46*math.sin(a), s*.46*math.cos(a)-.62*math.sin(a), z),
           "z", .98, .89, .089)
    x, z = pivot
    u, h = .46*arm, .19*arm
    yield ("lift", (x+.30, s*y, z-1.), (x-u, s*y, z+h),
           (x-u*math.cos(t)+h*math.sin(t), s*y, z+u*math.sin(t)+h*math.cos(t)),
           "y", .48*arm, .45*arm, .112)


def motion(side, *args, bench=None):
    """The same pins drive the complete drawing and the two nested joints of a split drawing."""
    shares = {}
    for kind, foot, rest, eye, axis, barrel, rod, r in pins(side, *args):
        key = kind + ("_l" if side > 0 else "_r")
        slide = key + "_rod"
        p, q = np.array(foot), np.array(eye)
        start, end = np.array(rest)-p, q-p
        length = np.linalg.norm(end)
        u = end/length
        normal = np.eye(3)[2 if axis == "z" else 1]
        angle = math.atan2(normal @ np.cross(start, end), start @ end)
        shares["rear."+key] = math.degrees(angle)/90
        shares["rear."+slide] = float(length-np.linalg.norm(start))
        if bench is None:
            continue
        b = bench
        b.doors[key] = Door(foot, (0., 1., 0.) if axis == "y" else axis, 90.)
        b.doors[slide] = Door(eye, "slide", tuple(u), key)
        b.add(tube("RAM BARREL", GREY, [p+.05*u, p+barrel*u], r, 24, key))
        b.add(tube("GLAND", STEEL, [p+(barrel-.07)*u, p+barrel*u], r+.014, 24, key))
        b.add(tube("PISTON ROD", "chrome", [q-rod*u, q-.04*u], r*.59, 24, slide))
        for at, node in ((p, key), (q, slide)):
            b.add(tube("RAM EYE", GREY, [at+f*normal for f in (-.08, .08)], r*1.06, 24, node))
            b.add(tube("CLEVIS PIN", STEEL, [at+f*normal for f in (-.14, .14)], r*.48, 20, node))
            for f in (-1, 1):
                b.add(tube("PIN KEEPER", "galv", [at+f*h*normal for h in (.122, .138)], r*.64, 16, node))
    return shares


def hydraulics(b, d):
    x, z = d.pivot
    for s in (-1, 1):
        y = d.y + d.thick/2 + .14
        motion(s, d.pivot, d.long, y, d.rh, d.bend, d.raised, bench=b)
        b.block("RAM SUPPORT", GREY, (.39, .31, .26), (x+.30, s*(y-.21), z-1.0))
        b.block("STEER LUG", GREY, (.29, .33, .17), (-.92, s*.47, d.rh*1.08))
        # Supply and return use the centre swivel before following each leg.
        for f in (-1, 1):
            h = d.rh*1.59 + .07*f
            line(b, "LIFT HOSE", "black", [(0, .13*s, h), (-.40, s*.38, h+.16),
                 (-1.35, s*.54, h+.19), (-1.43, s*(y-.12), z-.53),
                 (x+.46, s*(y-.04), z-.56), (x+.30, s*y, z-.94+f*.045)], .019)
            line(b, "STEER HOSE", "black", [(-.40, s*.38, h+.16), (-.69, s*.72, h+.07),
                 (-.90, s*.72, h-.19), (-.92, s*.58, d.rh*1.08+f*.07)], .016)
    b.add(tube("OIL SWIVEL", GREY, [(0, 0, d.rh*k) for k in (1.45, 1.71)], .145, 22))
