"""What every boom lift stands on and ends with (task 0891d): the chassis with its axles, the wheels, the turntable with its two hoods, and at the other end the level head,
the jib and the basket. Numbers and where they come from: ``tasks/0891/REF-boom-lifts.md``.

``LOOKS`` = one row a size, all measured with the joints as the machine drives. ``Stood`` puts a row on the machine that is asked for (another wheelbase, width or height).
For other machines that lift people (a spider, a trailer lift): ``front_end`` = level head, jib, rotator and basket as one ``Rig`` with their cylinders and hoses,
``in_itself`` = does the basket stand in its own machine, ``sections`` = a boom of sections with its nose. How the sections slide in each other: ``lift_slides``; pipes, hoses and cable
tracks: ``lift_services``; the basket itself: ``lift_basket``."""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from ..machine_arm import Move, Node, Put, Ram, Rig
from ..machine_frame import Body, Run, Shape
from ._lift import (BOTH, FLAT, FRONT, K, SIDE, TOP, badge, bent, bolt, circle, drawn, light_wheel, few, grown, rbox, rect, revolve, rounded, shell, signs, slab, tube, turned, tyre_gives, vents)
from . import lift_basket, lift_services as V, lift_slides
from ._people import lower_controls
from ._tele import ears
from .steering import Link


def deg(a):
    return math.radians(a)


# --------------------------------------------------------------------------------------------- the sizes
def look(**k):
    return SimpleNamespace(**{"exhaust": (), "ribs": (), "press": (), "soft": .050, "loop": 0.0 if k.get("axles") == "track" else .34, "stripes": True, "square": False, "u": 0.0, "c": 0.0, "q": 1.0, "low": -10.0, "back": .17, "arms": {}, "mid": (), "out_most": 0.0, "jib": 0.0, "jib_rest": 0.0, "jib_up": 76.0, "jib_down": -62.0,
                              "off": -.03, "gap": .21, "name": "", "least": (.13, .10), "far": False, "axles": "box", "mast": (), "foot": (), "yaw": 80.0, **k})


# wb, wide, top: the size the numbers are for · zr: the ring's height · hood: its side view · plan: half its top view, from the front to the back · slot: the free stretch between the two hoods (right, left)
# skirt: from, to (the dark band under the hood) · seams: x where the hood is parted · pane: the ground controls' window · chassis: x from, to, half width, z from, to · weight: x from, to, z from, to
# pivot, stow, most: the boom's pin, its angle as it drives, its highest · r0, out: pin to level head, how far it slides · n: sections · h, w: the first one · u, c: the boom's middle and the head's pin over the boom's pin
LOOKS = {
    "bent_11": look(wb=1.90, wide=1.50, top=1.98, zr=.63, ring=-.95, hood=[(-1.42, .70), (-.06, .70), (-.07, .99), (-.13, 1.08), (-.72, 1.25), (-.98, 1.355), (-1.34, 1.37), (-1.42, 1.30)], plan=[(-.05, .30), (-.26, .60), (-.62, .70), (-1.10, .70), (-1.38, .62), (-1.50, .40)],
                    slot=(-.18, .31), skirt=(.66, .78), press=(-1.00, -.20, .84, 1.12), seams=(-1.04,), pane=(-.66, -.36, .84, 1.06), chassis=(-2.28, .28, .355, .165, .55), weight=(-1.80, -1.36, .70, 1.24), pivot=(-2.49, 1.96), stow=-24.5, most=74.0, low=-24.5, r0=3.62, out=1.95, n=2, h=.15, w=.12, least=(.112, .086), q=.85, off=.24, gap=-.17, back=.12, loop=.20,
                    basket=(1.16, .76), arms=dict(kind="one", y=.215, w=.07, h=.14, bar=.150, bar_w=.035, p0=.110, p1=.268, tb=.082, pins=(-.29, 1.95, -.36, 1.52), L=2.195, lo=-14.0, hi=52.0, piv=(-.07, .47), foot=(.04, -.45), s=1.25), axles="narrow", yaw=75.0, name="11 E", stripes=False),
    "bent_14": look(wb=2.03, wide=2.29, top=2.13, zr=.90, ring=-1.015, hood=[(-2.14, .96), (-.13, .96), (-.16, 1.78), (-.30, 1.86), (-.82, 2.01), (-2.02, 1.99), (-2.14, 1.88)], plan=[(-.14, .44), (-.34, .78), (-.76, .93), (-1.42, .93), (-1.88, .78), (-2.16, .44)],
                    slot=(-.24, .46), skirt=(.96, 1.14), press=(-1.74, -.34, 1.24, 1.80), seams=(-1.82,), pane=(-1.62, -1.24, 1.34, 1.72), chassis=(-2.36, .39, .34, .39, .82), weight=(-2.10, -1.84, .96, 1.62), pivot=(-1.50, 1.85), stow=-6.5, most=75.0, low=-12.0, r0=3.46, out=1.75, n=2, h=.21, w=.16, u=.10, c=.20, jib=1.42, jib_rest=-52.0,
                    basket=(1.83, .76), arms=dict(kind="two", y=.335, w=.10, h=.16, bar=.235, bar_w=.045, p0=.195, p1=.402, tb=.105, x0=-1.58, x1=1.48, low=(1.17, 1.34), high=(2.04, 1.86), hi=60.0, foot=(.27, -.45), inlet=(-.22, .14), s=1.40, d=(1.20, .20)), exhaust=(-1.62, -.55), name="14 J"),
    "bent_18": look(wb=2.49, wide=2.49, top=2.54, zr=1.00, ring=-1.245, hood=[(-2.46, 1.08), (-.07, 1.08), (-.11, 2.02), (-.28, 2.16), (-.95, 2.30), (-2.30, 2.36), (-2.46, 2.22)], plan=[(-.06, .42), (-.24, .82), (-.72, 1.10), (-1.30, 1.17), (-1.85, 1.07), (-2.26, .80), (-2.46, .42)],
                    slot=(-.27, .52), skirt=(1.08, 1.40), soft=.075, press=(-1.94, -.46, 1.48, 2.02), seams=(-2.02,), pane=(-1.77, -1.37, 1.55, 1.92), chassis=(-2.84, .35, .42, .41, .92), weight=(-2.42, -2.10, 1.08, 1.19), pivot=(-2.24, 2.18), stow=-5.7, most=66.5, low=-20.0, r0=6.20, out=4.00, n=2, h=.27, w=.20, u=.12, c=.25, jib=1.50, jib_rest=-56.0,
                    basket=(2.44, .91), arms=dict(kind="two", y=.375, w=.11, h=.18, bar=.268, bar_w=.05, p0=.222, p1=.448, tb=.128, x0=-2.30, x1=.70, low=(1.32, 1.51), high=(2.42, 2.22), hi=76.0, foot=(.02, -.50), inlet=(-.10, .07), s=1.50, d=(1.50, .20)), exhaust=(-1.90, -.62), name="18 J", yaw=90.0, gap=.235),
    "straight_14": look(wb=2.46, wide=2.49, top=2.51, zr=.98, ring=-1.23, hood=[(-3.33, 1.02), (-.66, 1.02), (-.70, 1.76), (-.86, 1.85), (-1.70, 2.05), (-3.18, 2.02), (-3.33, 1.90)], plan=[(-.66, .62), (-1.00, 1.05), (-1.80, 1.10), (-3.16, 1.10), (-3.34, .88)],
                        slot=(-.30, .30), skirt=(1.02, 1.22), press=(-2.88, -.90, 1.32, 1.86), seams=(-2.96,), pane=(-2.72, -2.30, 1.43, 1.82), chassis=(-2.80, .34, .36, .42, .92), weight=(-3.30, -2.98, 1.02, 1.66), pivot=(-2.85, 2.38), stow=-17.0, most=75.0, low=-17.0, r0=6.35, out=3.45, n=2, h=.26, w=.20, jib=1.42, jib_rest=2.0,
                        basket=(2.44, .91), mast=(-3.06, -2.00), foot=(-.86, 1.30, .86), exhaust=(-2.40, -.62), name="14 S"),
    "straight_20": look(wb=2.50, wide=2.49, top=2.81, zr=1.12, ring=-1.25, hood=[(-3.72, 1.21), (-.60, 1.21), (-.64, 1.90), (-.82, 1.99), (-1.90, 2.19), (-3.55, 2.24), (-3.72, 2.10)], plan=[(-.60, .64), (-.96, 1.07), (-1.90, 1.12), (-3.50, 1.12), (-3.73, .82)],
                        slot=(-.36, .36), skirt=(1.21, 1.45), press=(-3.12, -.86, 1.52, 2.00), seams=(-3.20,), pane=(-2.95, -2.50, 1.56, 1.98), chassis=(-2.90, .40, .42, .41, 1.04), weight=(-3.70, -3.40, 1.21, 1.88), pivot=(-3.34, 2.60), stow=-7.0, most=75.0, low=-15.0, r0=7.10, out=8.75, n=3, h=.40, w=.29, jib=1.50, jib_rest=-52.0,
                        basket=(2.44, .91), mast=(-3.60, -2.40), foot=(-.40, 1.36, 1.22), exhaust=(-2.70, -.66), name="20 S"),
    "straight_26": look(wb=2.85, wide=2.49, top=2.80, zr=1.12, ring=-1.425, hood=[(-4.20, 1.21), (-.80, 1.21), (-.84, 1.88), (-1.02, 1.97), (-2.20, 2.18), (-4.02, 2.24), (-4.20, 2.10)], plan=[(-.80, .66), (-1.16, 1.07), (-2.10, 1.12), (-3.98, 1.12), (-4.21, .82)],
                        slot=(-.38, .38), skirt=(1.21, 1.46), press=(-3.58, -1.06, 1.52, 2.00), seams=(-3.66, -1.80), pane=(-3.40, -2.92, 1.56, 1.98), chassis=(-3.26, .42, .42, .40, 1.04), weight=(-4.18, -3.84, 1.21, 1.90), pivot=(-3.78, 2.56), stow=-5.2, most=75.0, low=-12.0, r0=9.70, out=12.40, n=3, h=.46, w=.33, jib=1.50, jib_rest=-51.0,
                        basket=(2.44, .91), mast=(-4.06, -2.72), foot=(-.50, 1.36, 1.32), exhaust=(-3.10, -.68), name="26 S"),
    "straight_40": look(wb=4.11, wide=2.49, top=3.05, zr=1.17, ring=-2.055, hood=[(-5.00, 1.24), (-1.18, 1.24), (-1.22, 1.88), (-1.42, 1.99), (-2.60, 2.18), (-4.80, 2.26), (-5.00, 2.12)], plan=[(-1.18, .70), (-1.54, 1.08), (-2.50, 1.13), (-4.76, 1.13), (-5.01, .84)],
                        slot=(-.44, .44), skirt=(1.24, 1.49), press=(-4.27, -1.46, 1.55, 2.01), seams=(-4.35, -2.12), pane=(-4.16, -3.62, 1.58, 1.96), chassis=(-2.86, -1.25, .62, .47, 1.09), weight=(-4.98, -4.56, 1.24, 1.96), pivot=(-4.45, 2.65), stow=-5.0, most=76.0, low=-12.0, r0=11.35, out=23.40, n=4, h=.66, w=.42, q=1.1, jib=1.45, jib_rest=-52.0,
                        basket=(2.44, .91), mast=(-4.78, -3.10), foot=(-1.10, 1.44, 1.38), out_most=24.4, axles="slide", exhaust=(-3.40, -.72), name="40 S"),
    "old_12": look(wb=2.20, wide=2.30, top=2.49, zr=1.03, ring=-1.10, hood=[(-3.00, 1.10), (-.67, 1.10), (-.67, 1.80), (-1.36, 2.00), (-3.00, 2.00)], plan=[(-.67, .62), (-.96, .915), (-2.80, .915), (-3.00, .80)],
                   slot=(-.24, .24), skirt=(1.10, 1.14), seams=(-2.76,), pane=(-1.75, -1.34, 1.42, 1.86), chassis=(-2.46, .33, .36, .52, .92), weight=(-3.02, -2.80, 1.10, 1.70), pivot=(-2.84, 2.36), stow=-14.6, most=74.0, low=-14.6, r0=6.32, out=4.05, n=2, h=.25, w=.19, off=-.28,
                   basket=(1.83, .76), mast=(-3.00, -2.06), foot=(-.92, 1.30, .84), square=True, ribs=(1.24, 1.38), exhaust=(-2.20, -.60), name="12"),
}


class Stood:
    """A row of ``LOOKS`` on the machine that is asked for: ``x``, ``y``, ``z`` take the row's numbers to where they are on it."""
    def __init__(self, name, wheelbase, width, top, ring=None):
        self.s = s = LOOKS[name]
        self.name = name
        self.shift = (ring[0] if ring else s.ring * wheelbase / s.wb) - s.ring
        self.k = (top - s.zr) / (s.top - s.zr)
        self.ky = width / s.wide
        self.wb = wheelbase
        lean = math.degrees(math.asin(max(-.6, math.sin(math.radians(s.stow)) - (self.k - 1) * (s.pivot[1] - s.zr) / s.r0))) - s.stow     # the basket stays as near to the ground as it was
        lean *= .6 if lean < 0 else 1.0
        self.stow = round(s.stow + lean, 1) if abs(lean) > .05 else s.stow
        self.low = min(self.stow, s.low + (lean if s.low == s.stow else 0.0))

    def x(self, x):
        return x + self.shift

    def z(self, z):
        return self.s.zr + (z - self.s.zr) * self.k if z > self.s.zr else z

    def y(self, y):
        return y * self.ky

    def under(self, x):
        """An x of the chassis: what lies behind the front wheels moves with the wheelbase."""
        return x if x > -.6 else x - (self.wb - self.s.wb) if x < -1.5 or self.s.axles != "slide" else x + self.shift


def stood(v) -> Stood:
    return Stood(v.look, v.wheelbase, v.width, v.top, v.ring)


# --------------------------------------------------------------------------------------------- wheels
NUTS = 9


@drawn("wheel")
def wheel(m, v):
    """The left wheel, its middle at 0: a rough-terrain tyre with heavy slanted lugs on a painted dish rim, or a smooth non-marking one."""
    r, w = v.tyre_r, v.tyre_w
    smooth, big = v.look == "bent_11", r > .5
    q = r * (.62 if smooth else .60 if not big else .615)
    if m.light:
        light_wheel(m, r, w, q, "concrete" if smooth else "solid_rubber", "rim")
        return
    if smooth:
        m.add(turned("TYRE", "concrete", [(q, -w * .46), (r * .93, -w * .5), (r * .985, -w * .44), (r, -w * .30), (r, w * .30), (r * .985, w * .44), (r * .93, w * .5), (q + .02, w * .48), (q, w * .44)], 64))
        m.add(*few(tube("TYRE LINE", "concrete", [((r * .82) * math.cos(a), w * .497, (r * .82) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)[:-1]], .004, 5, closed=True)))
    else:
        n = {.428: 17}.get(r, max(14, round(2 * math.pi * r / .17)))
        lug = [(.62, 1.01), (.46, .74), (.20, .36), (-.16, -.05), (.20, -.05), (.72, .42), (1.00, 1.01)]
        other = [(u + .5, -y) for u, y in lug[::-1]]
        if m.close:
            m.add(K.tyre(r, w, q, [(lug, 0), (other, 0)], n, .034 * r / .47, crown=.10, n=44))
        else:
            simple = [(.62, 1.0), (-.14, -.04), (.22, -.04), (1.00, 1.0)]
            m.add(K.tyre(r, w, q, [(simple, 0), ([(u + .5, -y) for u, y in simple[::-1]], 0)], max(10, n * 3 // 4), .034 * r / .47, crown=.10, n=30))
    d, u = root_of(r, w) + .015, .5                                     # the disc, so far out that the axle's yoke has room behind it; how deep its dish is pressed
    e = w * .44
    dish = [(q + .008, e + .010), (q - .004, e + .014), (q - .030, d + .050 * u), (q - .055, d + .018 * u), (q * .62, d + .004 * u), (q * .52, d + .030 * u), (q * .46, d + .034 * u), (q * .30, d + .034 * u), (q * .30, d - .014), (q - .03, d - .014), (q - .018, -w * .40), (q + .006, -w * .42)]
    rs = [0, .004, .010, .012, .03, .02, .006, 0, 0, .004, .004, 0]
    m.add(turned("RIM", "rim", rounded(dish, rs, 10) if m.close else [dish[k] for k in (0, 2, 3, 4, 6, *range(7, len(dish)))], 64 if m.close else 32))
    hub = q * .30
    long = .5 * w - d - .012
    if not m.close:
        m.add(turned("WHEEL HUB", "blackpaint" if not smooth else "chassis", [(0, d + long), (hub * .57, d + long), (hub * .78, d + .024), (hub * 1.2, d + .010), (hub * 1.2, d - .014), (0, d - .014)], 32))
    else:
        m.add(turned("WHEEL HUB", "blackpaint" if not smooth else "chassis", [(0, d + long + .004), (hub * .32, d + long + .004), (hub * .34, d + long), (hub * .57, d + long), (hub * .72, d + long - .012), (hub * .78, d + .024), (hub * 1.02, d + .020), (hub * 1.02, d - .014), (0, d - .014)], 32))
    m.add(K.around(bolt((q * .41, d + .034 * u, 0), (0, 1, 0), .016, washer=False) if m.close else [rbox("BOLT", "zinc", (.024, .016, .024), (q * .41, d + .023, 0), 0, 0)], NUTS))
    if m.close:
        m.add(K.around([rbox("HUB BOLT", "zinc", (.013, .008, .013), (hub * .50, d + long + .003, 0), .001, 0)], 6), rbox("VALVE", "zinc" if not smooth else "rim", (.010, .040, .010), (q * .74, d + .012, 0), .002, 0) if not smooth else None)
    elif m.near:
        m.parts = tyre_gives(m.parts, 1480)


def root_of(r, w) -> float:
    """How far outside a wheel's middle its hub begins to roll: behind the disc, clear of the axle's yoke."""
    return max(.25 * w - .016, .155 * r * .72 + .008)


def link_of(look):
    """``Plan.link`` of a boom lift: a cylinder lies on each steered axle, on the side away from the machine's middle, a tie rod to each hub. The narrow one's is out of sight in its box."""
    def link(ahead, y, R, w):
        r = R * .155
        beam, c = r * .82, .058 * R
        if LOOKS[look].axles == "narrow":
            return Link(0.0, 0.0, 0.0, round(root_of(R, w), 4), round(r * .74, 4), round(beam, 4), 0.0, 0.0)
        high, rim = max(beam + c + .003, r * 1.02 + c * .84 + .005), R * (.60 if R <= .5 else .615) - .032
        return Link(round(.10 * R, 4), round(high, 4), round(c, 4), round(root_of(R, w) - .001, 4), round(r * .74, 4), round(beam, 4), round(rim, 4), round(math.sqrt((.89 * rim) ** 2 - high ** 2) - .004, 4))
    return link


def axle_ends(m, v, x, y1, steer):
    """What an axle's beam ends in at both wheels, from ``y1`` out: a tube with a yoke and its two upright pins, in the wheel's middle and inside its rim, which the hub turns about; or the hub's fixed end."""
    R, w = v.tyre_r, v.tyre_w
    r, y, z, n = R * .155, half_track(v) + (OUT if v.run == "lift_wide" else 0), R * .985, 36 if m.close else 16 if m.near else 6
    c = root_of(R, w)
    for s in BOTH:
        if not steer:
            m.add(revolve("AXLE", "castiron", [(0, y1 - .03), (r * .82, y1 - .03), (r * .82, y - r * 1.3), (r * 1.10, y - r * 1.1), (r * 1.10, y - .01), (r * .90, y + .01), (r * .90, y + c), (0, y + c)], n, "z").moved(np.array([[1, 0, 0], [0, 0, s], [0, -s, 0]], float), (x, 0, z)))
            continue
        i = y - r * 1.20
        m.add(tube("AXLE", "castiron", [(x, s * (y1 - .03), z), (x, s * (i - .004), z)], r * .82, n))
        if m.light:
            continue
        t, o, e = r * .74, r * 1.02, i - r * .55
        q = [(e, -r * .72), (i, -o), (y, -o), (y, -t), (y - r * 1.05, -t), (i, -t * .72), (i, t * .72), (y - r * 1.05, t), (y, t), (y, o), (i, o), (e, r * .72)]
        m.add(slab("AXLE YOKE", "castiron", [(s * a, b + z) for a, b in q][::s], FRONT, x - r * .66, x + r * .66, .006 if m.close else 0))
        for a, b in ((-o, -t), (t, o)):                                      # the ears' ends are round: the wheel's disc turns past them
            m.add(revolve("AXLE YOKE", "castiron", [(0, a), (r * .70, a), (r * .72, a + .004), (r * .72, b - .004), (r * .70, b), (0, b)], n, "z").moved(t=(x, s * y, z)))
        m.add(*(tube("AXLE PIN", "castiron", [(x, s * y, z + g * (t * .985 - .0015)), (x, s * y, z + g * (o + r * .06))], r * .45, 24 if m.close else 8) for g in BOTH))


@drawn("axle")
def steer_plate(m, v):
    """What turns beside a wheel of the narrow one, the upright pin at 0: the housing between the yoke's ears, the hub out to the wheel's disc, and over them a round plate, ``long`` from the pin: whichever way that
    is turned, its edge is in the chassis, where the cylinder is."""
    r, c = v.tyre_r * .155, root_of(v.tyre_r, v.tyre_w) - .001
    t, o, n = r * .74, r * 1.02, 30 if m.close else 16 if m.near else 6
    m.add(revolve("STEERING KNUCKLE", "castiron", [(0, -t * .985), (t * .64, -t * .985), (t * .74, -t * .8), (t * .74, t * .8), (t * .64, t * .985), (0, t * .985)], n, "z"),
          tube("STEERING KNUCKLE HUB", "castiron", [(0, 0, 0), (0, c, 0)], t * .86, n), tube("STEERING KNUCKLE HUB", "castiron", [(0, r * .72 + .002, 0), (0, c, 0)], o + .010, n))
    z = o + r * .06 + .003
    a, e = np.radians(np.linspace(-138, -42, 15 if m.close else 7)), r * 1.25
    m.add(slab("STEERING ARM", "chassis", [(e, c), (-e, c), (-e, -v.tyre_w / 2 - .006), *zip(v.long * np.cos(a), v.long * np.sin(a)), (e, -v.tyre_w / 2 - .006)], TOP, z, z + .010, .002),
          rbox("STEERING ARM", "chassis", (2 * e, c - r * .72 - .002, o * .7), (0, (c + r * .72 + .002) / 2, z - o * .3), .001, 0))


OUT = .725                                                             # how far each wheel of the big one goes out with its axles


def narrow_half(v):
    """Half the narrow one's box: no wider than its turned wheels leave free."""
    turned = deg(TURNS["rear"] + 2)
    return round(min(LOOKS[v.look].chassis[2] * v.width / LOOKS[v.look].wide, half_track(v) - v.tyre_r * math.sin(turned) - v.tyre_w / 2 * math.cos(turned) - .006), 4)


def half_track(v):
    return round((v.width - v.tyre_w) / 2, 4)


def rows(v, grow=0.0):
    """Two axles: the front one under the basket's end, the rear one – which steers – under the counterweight."""
    y = round(half_track(v) + grow, 4)
    return [(0.0, y, True, v.steer in ("front", "all", "crab"), v.width > 1.8, False), (-v.wheelbase, y, False, v.steer in ("rear", "all", "crab"), True, False)]


# --------------------------------------------------------------------------------------------- the chassis
def ring_of(m, z0, z1, r, x):
    """The slewing ring with its bolts and its teeth, from z0 to z1."""
    P = [(r * .70, z0), (r, z0), (r, (z0 + z1) / 2 - .006), (r * .95, (z0 + z1) / 2 - .004), (r * .95, (z0 + z1) / 2 + .004), (r, (z0 + z1) / 2 + .006), (r, z1), (r * .70, z1)]
    m.add(revolve("SLEW RING", "castiron", P, 48 if m.close else 26 if m.near else 10, "z", closed=True).moved(t=(x, 0, 0)))


@drawn("body", limits=(26000, 7000, 420))
def chassis(m, v):
    """The lower half: the welded box with its slots, the axles across it – the front one hung on a pin so that it rocks –, their covers and rocking cylinders, tie-down eyes."""
    P = stood(v)
    s, r, wb = P.s, v.tyre_r, v.wheelbase
    x0, x1, half, z0, z1 = P.under(s.chassis[0]), s.chassis[1], P.y(s.chassis[2]), s.chassis[3], s.chassis[4]
    if s.axles == "slide":
        x0, x1 = P.x(s.chassis[0]), P.x(s.chassis[1])
    if s.axles == "narrow":
        half = narrow_half(v)
    zw, rx, free = r * .985, v.ring[0], v.clear
    mat = "chassis"
    m.box(x0, x1, half, z0, z1)
    m.box(rx - .45, rx + .45, .40, z1, v.ring[2])
    if s.axles == "slide":
        slide_out(m, v, x0, x1, half, z0, z1, zw, free)
    else:
        d = z1 - z0
        if s.axles == "narrow":
            o = rounded([(x0, z0 + .13), (x0 + .16, z0), (x1 - .16, z0), (x1, z0 + .13), (x1, z1 - .06), (x1 - .07, z1), (x0 + .07, z1), (x0, z1 - .06)], .05, 6)
        else:
            mid, low = (x0 + x1) / 2, []
            for end, x, g, on in ((x0, -wb, -1, steered(v)[1]), (x1, 0.0, 1, steered(v)[0])):       # over a steering cylinder the box ends higher up
                if on:
                    a, _b, top = bay(v, half_track(v))
                    low.append([(end, max(top + .012, z0 + .30 * d)), (x + g * a, max(top, z0 + .02)), (x + g * (a - .012), z0)])
                else:
                    low.append([(end, z0 + .30 * d), (end - g * .20, z0 + .08 * d), (end - g * .62, z0)])
            fillet = [[.03, .02, .006] if on else [.04, .08, .2] for on in steered(v)[::-1]]
            o = rounded([*low[0], *low[1][::-1], (x1, z1 - .34 * d), (x1 - .16, z1 - .20 * d), (mid + .62, z1), (mid - .62, z1), (x0 + .16, z1 - .20 * d), (x0, z1 - .34 * d)], [*fillet[0], *fillet[1][::-1], .04, .15, .15, .15, .15, .04], 6)
        holes = []
        if s.axles != "narrow" and m.near:                                   # slots in the side plates, as they are cut; dark inside
            holes = [rect(a, z0 + .34 * d, b, z0 + .56 * d, .04, 5) for a, b in ((x0 + .40, x0 + .62), (-wb / 2 - .17, -wb / 2 + .17), (x1 - .62, x1 - .40)) if a > (-wb + .10 if steered(v)[1] else -99) and b < (-.10 if steered(v)[0] else 99)]
            m.add(rbox("CHASSIS HOLLOW", "dark", (wb - .5, 2 * half - .08, .30 * d), (-wb / 2, 0, z0 + .45 * d), 0, 0))
        m.add(slab("CHASSIS", mat, o, SIDE, -half, half, .012, holes=holes))
        narrow_chassis(m, v, x0, x1, half, z0, z1) if s.axles == "narrow" else beams(m, v, half, z0, z1, zw, free, mat)
    ring_of(m, z1 - .02, v.ring[2] - .0005, min(half * .98, .46) if s.axles != "slide" else .56, rx)
    m.add(revolve("RING SEAT", mat, [(0, z1 - .06), (min(half, .50), z1 - .06), (min(half, .50) - .02, z1 + .002), (0, z1 + .002)], 36 if m.near else 10, "z").moved(t=(rx, 0, 0)) if s.axles != "slide" else None)
    if m.close:
        for x, e, on in ((x0 + .02, -1, steered(v)[1]), (x1 - .02, 1, steered(v)[0])):                       # tie-down eyes at both ends
            zt = z0 + .17 if not on or s.axles != "box" else max(bay(v, half_track(v))[2] + .012, z0 + .30 * (z1 - z0)) - .02
            for q in BOTH:
                m.add(slab("TIE DOWN EAR", mat, rounded([(x - e * .02, zt), (x + e * .07, zt + .02), (x + e * .07, zt + .12), (x - e * .02, zt + .14)][::e], .03, 5), SIDE, q * half * .60 - .008, q * half * .60 + .008, .003, holes=[circle(x + e * .034, zt + .07, .021, 16)]))
    if not s.square and s.axles != "narrow":
        signs(m, [("hook", .07, (x1 - .28, half + .001, z0 + .30), (0, 1, 0)), ("hook", .07, (x1 - .28, -half - .001, z0 + .30), (0, -1, 0))])


def steered(v) -> tuple:
    """Whether the front wheels steer, and the rear ones."""
    return v.steer in ("front", "all", "crab"), v.steer in ("rear", "all", "crab")


def bay(v, y) -> tuple:
    """What the steering cylinder with its hoses needs over an axle: (from, to) ahead of the axle's middle, up to z."""
    k = link_of(v.look)(1, y, v.tyre_r, v.tyre_w)
    return round(k.rod - k.r * 1.3 - .006, 4), round(k.rod + k.r * 1.3 + .01, 4), round(v.tyre_r * .985 + k.high + 1.95 * k.r + .012, 4)


def beams(m, v, half, z0, z1, zw, free, mat):
    """Two axles: a box beam each – a flat top for the steering cylinder where it steers –, the front one rocks about a pin along the machine and is held by two short cylinders; hub motors' hoses."""
    wb, r = v.wheelbase, v.tyre_r
    a, h, k = .13 * r / .43, .105 * r / .43, .155 * r * .82
    y1 = max(free - .02, half + .06)
    for x, rocks in ((0.0, True), (-wb, False)):
        g, steer = 1 if rocks else -1, steered(v)[0 if rocks else 1]
        up = [(y1, zw + k), (-y1, zw + k)] if steer else [(y1, zw + h * .62), (half + .02, zw + h), (-half - .02, zw + h), (-y1, zw + h * .62)]
        o = rounded([(-y1, zw - h * .62), (-half - .02, zw - h), (half + .02, zw - h), (y1, zw - h * .62), *up], [.02, .06, .06, .02, *([.02, .02] if steer else [.02, .06, .06, .02])], 4)
        m.add(slab("AXLE BEAM", mat, o, FRONT, x - a, x + a, .010) if m.near else rbox("AXLE BEAM", mat, (2 * a, 2 * y1, h + k), (x, 0, zw + (k - h) / 2), 0, 0))
        axle_ends(m, v, x, y1, steer)
        if m.light:
            continue
        top = zw + (k if steer else h)
        if steer:                                                            # what the box stands on the beam with, behind the cylinder
            e = sorted((x - g * a * .9, x + g * (bay(v, half_track(v))[0] - .012)))
            m.add(rbox("AXLE SEAT", mat, (e[1] - e[0], 2 * half - .04, max(z0 - top, 0) + .05), ((e[0] + e[1]) / 2, 0, top - .01 + (max(z0 - top, 0) + .05) / 2), .004, 1))
        if rocks:
            m.add(tube("ROCKING PIN", "castiron", [(x - a - .06, 0, zw), (x + a + .07, 0, zw)], .055 if not steer else .7 * k, 24 if m.close else 12), tube("ROCKING PIN HEAD", "zinc", [(x + a + .07, 0, zw), (x + a + .085, 0, zw)], .070, 6))
            p, xr = z1 - .30 * (z1 - z0), x - (.070 if steer else 0)
            for q in BOTH:                                                 # the rocking cylinders beside the box
                y = q * (half + .075)
                m.add(*(slab("ROCKING EAR", mat, rounded([(q * (half - .01), p - .05), (q * (half + .13), p - .035), (q * (half + .13), p + .05), (q * (half - .01), p + .10)][::q], .02, 4), FRONT, xr + u, xr + u + .015, .003) for u in (-.055, .040)))
                m.add(K.ram("ROCKING CYLINDER", (xr, y, top + .012), (xr, y, p), .032, .10, across=(1, 0, 0), way=(q, 0, 0)))
        elif not steer:
            m.add(slab("AXLE GUSSET", mat, rounded([(-half - .16, zw + h - .01), (half + .16, zw + h - .01), (half * .9, zw + h + .10), (-half * .9, zw + h + .10)], .03, 3), FRONT, x - .012, x + .012, .003))
        if m.close:                                                        # the hub motors' hoses, on the side away from the steering
            b = x - g * a
            for q in BOTH:
                m.add(K.hose([(b - g * .008, q * (half + .03), zw - h * .1), (b - g * .045, q * (half + .10), zw + h * .2), (b - g * .008, q * (y1 - .05), zw)], .011))


def narrow_chassis(m, v, x0, x1, half, z0, z1):
    """The narrow electric one: a low box between the wheels, a battery case on each side of its waist, steps, forklift pockets, a charger's plug."""
    wb, r = v.wheelbase, v.tyre_r
    a, b = -wb + r + .15, -r - .15                                         # the free stretch between the wheels
    w = v.width / 2 - .045
    o = rounded([(a, half - .05), (b, half - .05), (b, w - .03), (b - .03, w), (a + .03, w), (a, w - .03)], .03, 4)
    for q in BOTH:
        p = o * [1, q]
        m.add(slab("BATTERY CASE", "chassis", p if q > 0 else p[::-1], TOP, z0 + .05, z1 + .03, .016))
        if m.near:
            for x in (a + .22, b - .22):
                m.add(rbox("BATTERY LATCH", "blackpaint", (.09, .012, .035), (x, q * (w + .004), z1 - .05), .004, 1))
            m.add(rbox("FORK POCKET", "dark", (.24, .008, .075), ((a + b) / 2, q * (w + .001), z0 + .11), .004, 1))
    m.box(a, b, w, z0 + .05, z1 + .03)
    for x, on in zip((0.0, -wb), steered(v)):
        axle_ends(m, v, x, half, on)
        m.add(rbox("AXLE COVER", "chassis", (.20, 2 * half - .01, .11), (x, 0, r * .985 + .06), .02, 2))


def slide_out(m, v, x0, x1, half, z0, z1, zw, free):
    """The big one: a deep box in the middle, a cross member at each axle whose inner beams slide out to both sides, the cylinders that push them."""
    wb, mat, k = v.wheelbase, "chassis", .155 * v.tyre_r * .82
    m.add(slab("CHASSIS", mat, rounded([(x0, -half * .6), (x0 + .3, -half), (x1 - .3, -half), (x1, -half * .6), (x1, half * .6), (x1 - .3, half), (x0 + .3, half), (x0, half * .6)], .06, 6), TOP, z0, z1, .020))
    for x, e in ((0.0, x1), (-wb, x0)):
        g = 1 if x > -1 else -1
        b, a = sorted((e - g * .10, x - g * .01))
        c, s_ = math.cos(deg(TURNS["rear"])), math.sin(deg(TURNS["rear"]))
        most = (v.width - v.tyre_w) / 2 - v.tyre_w / 2 * c - v.tyre_r * 1.02 * s_ - .025      # so far in come the tyres as they turn
        n0, n1, n2, n3 = (max(.03, u - max(0.0, .46 - most)) for u in (.18, .30, .42, .46))
        for q in BOTH:                                                     # two long beams from the box to the cross member
            t = [(b, q * n0), (a, q * n1), (a, q * n3), (b, q * n2)] if g > 0 else [(b, q * n1), (a, q * n0), (a, q * n2), (b, q * n3)]
            m.add(slab("LONG BEAM", mat, rounded(t[::q], .01, 2), TOP, zw - .13, zw + .15, .008))
        y = min(free - .16, .74)
        steer = steered(v)[0 if x > -1 else 1]
        up, axle = zw + (k if steer else .16), max(free - y + .06, .05) / 2 + (free + y) / 2 - .02      # flat and low under the steering cylinder
        axle_ends(m, v, x, axle, steer)
        m.add(rbox("CROSS MEMBER", mat, (.36, 2 * y, up - zw + .16), (x, 0, (up + zw - .16) / 2), .018, 3))
        m.box(min(x, e), max(x, e), .44, zw - .13, zw + .15)
        for q in BOTH:
            m.add(rbox("SLIDE-OUT BEAM", "galv", (.27, max(free - y + .06, .05), up - zw + .12 - (.045 if not steer else .015)), (x, q * ((free + y) / 2 - .02), (up - (.045 if not steer else .015) + zw - .12) / 2), .010, 1))
            if m.near:
                m.add(rbox("BEAM COLLAR", mat, (.40, .05, up - zw + (.18 if steer else .20)), (x, q * (y - .025), (up + (0 if steer else .02) + zw - .18) / 2), .010, 1))
                m.add(K.ram("AXLE CYLINDER", (x - g * .235, q * .18, zw + .02), (x - g * .235, q * (free - .05), zw + .02), .034, .40, across=(0, 0, 1), way=(-g, 0, 0)))
                m.add(rbox("AXLE CYLINDER EAR", mat, (.12, .012, .10), (x - g * .19, q * (free - .05), zw + .02), .003, 1), rbox("AXLE CYLINDER EAR", mat, (.12, .012, .10), (x - g * .19, q * .18, zw + .02), .003, 1))


# --------------------------------------------------------------------------------------------- the turntable
def whole(half):
    """The top view from its left half, front to back."""
    return [*half, *[(x, -y) for x, y in half[::-1]]]


def eased(pts, r, long, seg):
    """An outline with its corners round: with ``r``, and a corner that hardly bends over ``long`` metres on each side – with a small radius it would be a crease in the light."""
    P, R = np.asarray(pts, float), []
    for a, b, c in zip(np.roll(P, 1, 0), P, np.roll(P, -1, 0)):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        half = (math.pi - math.acos(float(np.clip(u @ v / lu / lv, -1, 1)))) / 2          # half of how much it turns
        t = min(max(long, r * math.tan(half)) if half < .45 else r * math.tan(half), .47 * lu, .47 * lv)
        R.append(t / max(math.tan(half), 1e-4))
    return rounded(P, R, seg)


def _edge(a, ga, b, gb, r):
    """Inside two bodies given their distances and ways out, the edge between them round with ``r`` at whatever angle they meet, and its own way out."""
    w = (a > b)[:, None]
    out, g = np.maximum(a, b), np.where(w, ga, gb)
    if r <= 0:
        return out, g
    k = np.flatnonzero((np.minimum(a, b) > -1.6 * r) & (out > -1.6 * r))
    if not len(k):
        return out, g
    A, B = ga[k], gb[k]
    c = np.clip(np.einsum("ij,ij->i", A, B), -.55, .985)
    u, v = a[k] + r, b[k] + r
    i = (u - c * v > 0) & (v - c * u > 0) & (np.maximum(u, v) > 0)
    k, u, v, c, A, B = k[i], u[i], v[i], c[i], A[i], B[i]
    turn = np.arccos(c)

    def far(u, v):
        n = np.sqrt(np.maximum((u * u + v * v - 2 * c * u * v) / (1 - c * c), 1e-12))
        t = np.arccos(np.clip(v / n, -1, 1)) / turn
        return n * (1 - (turn / (2 * math.pi)) ** 2 * np.sin(math.pi * np.clip(t, 0, 1)) ** 2)
    o, e = far(u, v), 1e-5
    out[k] = o - r
    g[k] = ((far(u + e, v) - o) / e)[:, None] * A + ((far(u, v + e) - o) / e)[:, None] * B
    g[k] /= np.maximum(np.linalg.norm(g[k], axis=1, keepdims=True), 1e-9)
    return out, g


class Flat:
    """The distance to an outline and the way out of it, looked up between points worked out once: on a round of radius R off by about (step / R)² - many times quicker than asking the outline."""
    def __init__(self, o, step, pad=.12):
        f, P = K._Outline(np.asarray(o, float)), np.asarray(o, float)[:, :2]
        step = max(step, np.ptp(P, 0).max() / 900)
        self.box, self.lo, self.h = (P.min(0), P.max(0)), P.min(0) - pad, step
        self.n = np.ceil((P.max(0) + pad - self.lo) / step).astype(int) + 1
        at = self.lo + np.stack(np.meshgrid(*(np.arange(n) for n in self.n), indexing="ij"), 2).reshape(-1, 2) * step
        d = f(at)
        g = np.stack(np.gradient(d.reshape(self.n), step), 2).reshape(-1, 2)
        k, f.few = np.flatnonzero(np.abs(d) < .20), None                     # where a skin or its roundings can be: exactly (an outline reads the rest from a coarse field, with a step of half a millimetre where that begins)
        true = lambda P: np.concatenate([f(P[i:i + 4000]) for i in range(0, len(P), 4000)]) if len(P) else np.zeros(0)            # noqa: E731
        d[k] = true(at[k])
        for j in (0, 1):
            e = np.eye(2)[j] * 1e-4
            g[k, j] = (true(at[k] + e) - true(at[k] - e)) / 2e-4
        self.T = np.concatenate([d[:, None], g], 1)

    def __call__(self, q, ways=False):
        p = (q - self.lo) / self.h
        i = np.clip(np.floor(p).astype(int), 0, self.n - 2)
        p = p - i
        over = np.maximum(np.abs(p - .5) - .5, 0)
        p = np.clip(p, 0, 1)
        at, d, g = i[:, 0] * self.n[1] + i[:, 1], 0.0, 0.0
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
            u, v = p[:, 0] - a, p[:, 1] - b
            w, c = (1 - np.abs(u)) * (1 - np.abs(v)), self.T[at + a * self.n[1] + b]
            d = d + w * (c[:, 0] + .5 * self.h * (u * c[:, 1] + v * c[:, 2]))
            if ways:
                g = g + w[:, None] * c[:, 1:]
        d = d + self.h * np.hypot(over[:, 0], over[:, 1])
        return (d, g) if ways else d


def three_views(side, plan, front, r, last, ends, press=(), deep=.010, soft=.030, drop=None, cut=None):
    """What lies inside a side view (x, z), a top view (x, y) and an end view (y, z) at once and between the ``ends`` = (y from, y to), every edge round with ``r``, the end view's with ``last``; ``press`` = outlines in the side view
    the skin is pressed in by ``deep``, over ``soft`` metres; ``drop`` = (x, how much lower the end view lies there, its slope), so that a shoulder runs along with a roof that slopes; ``cut`` = (x from, x to, z from, r): only what lies between two seams and over ``z``, those edges round with ``r``. The same as three ``meet``, worked out in one go: many times quicker."""
    from .truck_big_cab import Sd
    V = [(o if isinstance(o, Flat) else Flat(o, .004), ax) for o, ax in ((plan, (0, 1)), (side, (0, 2)), (front, (1, 2)))]            # the sharp upright edge at the slot first: rounded last it keeps a crease
    marks = [o if isinstance(o, Flat) else Flat(o, .004) for o in press]
    y0, y1 = ends
    wide = min(abs(y0), abs(y1)) + 1.2 * r

    def way(o, ax, P, d):
        """Which way out of a view it is at these places."""
        g = np.zeros((len(P), 3))
        k = np.flatnonzero(d > -2.0 * last)
        g[np.ix_(k, ax)] = o(P[np.ix_(k, ax)], True)[1]
        if drop is not None and ax == (1, 2) and len(k):
            g[k, 0] = g[k, 2] * np.interp(P[k, 0], drop[0], drop[2])
        g[k] /= np.maximum(np.linalg.norm(g[k], axis=1, keepdims=True), 1e-9)
        g[(g == 0).all(1), ax[0]] = 1.0
        return g

    def lies(P):
        """The places as the end view sees them."""
        return P if drop is None else P + np.stack([0 * P[:, 0], 0 * P[:, 0], np.interp(P[:, 0], drop[0], drop[1])], 1)

    def f(P):
        y = P[:, 1]
        D = [np.maximum(y - y1, y0 - y), *(o((lies(P) if ax == (1, 2) else P)[:, ax]) for o, ax in V)]
        d = np.maximum.reduce(D)
        k = np.flatnonzero((d > -.8 * last) & (d < .5 * r + .03))                # where a rounding can be
        if len(k):
            Q = P[k]
            g = np.zeros((len(k), 3))
            g[:, 1] = np.where(y[k] - y1 > y0 - y[k], 1.0, -1.0)
            e = D[0][k]
            for (o, ax), c in zip(V, D[1:]):
                e, g = _edge(e, g, c[k], way(o, ax, lies(Q) if ax == (1, 2) else Q, c[k]), last if ax == (1, 2) else r)
            d[k] = e
        near, lean = k, g if len(k) else None
        for o in marks:
            k = np.flatnonzero(np.abs(d) < .05)
            t = np.clip(-o(P[k][:, (0, 2)]) / soft, 0, 1)
            w = np.clip((np.abs(P[k, 1]) - wide) / .16, 0, 1)       # only on the outer side
            d[k] += deep * t * t * t * (t * (6 * t - 15) + 10) * w * w * (3 - 2 * w)
        if cut is None:
            return d
        a, b, z, rc = cut
        E = np.stack([a - P[:, 0], P[:, 0] - b, z - P[:, 2]], 1)
        flat = E.max(1)
        k = near[np.abs(flat[near]) < 2 * rc]
        out = np.maximum(d, flat)
        if len(k):
            at = np.zeros(len(P), int)
            at[near] = np.arange(len(near))
            g, e = lean[at[k]], d[k]
            for o in marks:                                                  # where it is pressed in the skin leans another way
                q, n = o(P[k][:, (0, 2)], True)
                t = np.clip(-q / soft, 0, 1)
                g = g - (np.where(np.abs(P[k, 1]) > wide, deep / soft, 0) * 30 * t * t * (1 - t) ** 2)[:, None] * np.stack([n[:, 0], 0 * q, n[:, 1]], 1)
            x = E[k, 0] > E[k, 1]
            c, n = _edge(np.maximum(E[k, 0], E[k, 1]), np.where(x, -1.0, 1.0)[:, None] * np.array([1.0, 0, 0]), E[k, 2], np.tile([0, 0, -1.0], (len(k), 1)), rc)
            size = np.linalg.norm(g, axis=1, keepdims=True)
            out[k] = _edge(e, g / np.maximum(size, 1e-9), c, n, rc)[0]
        return out
    (x0, z0), (x1, z1) = V[1][0].box
    if cut is not None:
        x0, x1, z0 = max(x0, cut[0]), min(x1, cut[1]), max(z0, cut[2])
    return Sd(f, np.array([x0, y0, z0]), np.array([x1, y1, z1]))


def roof_line(side, top):
    """(x, how far the roof lies under ``top`` there, its slope), evened: the parts of a side view that slope less than 25°, run on at both ends."""
    P = np.asarray(side, float)
    low = P[:, 1].min() + .5 * np.ptp(P[:, 1])
    seg = [(a, b) for a, b in zip(P, np.roll(P, -1, 0)) if min(a[1], b[1]) > low and abs(b[1] - a[1]) < .46 * abs(b[0] - a[0])]
    pts = sorted({tuple(q) for s in seg for q in s})
    X, Z = np.array(pts).T
    x = np.arange(X[0] - 1.2, X[-1] + 1.2, .01)
    z = np.interp(x, X, Z)
    z = np.where(x < X[0], Z[0] + (x - X[0]) * (Z[1] - Z[0]) / (X[1] - X[0]), np.where(x > X[-1], Z[-1] + (x - X[-1]) * (Z[-1] - Z[-2]) / (X[-1] - X[-2]), z))
    w = np.hanning(41)[1:-1]
    z = np.convolve(z, w / w.sum(), "same")[25:-25]
    x = x[25:-25]
    return x, top - z, -np.gradient(z, x)


def hoods(m, v, P):
    """The two covers with the arms between them, each parted at its seams: cut from their side, top and end views; under them the dark skirt."""
    s = P.s
    side = [(P.x(x), P.z(z)) for x, z in s.hood]
    plan = np.array([(P.x(x), P.y(y)) for x, y in s.plan])
    xs = [q[0] for q in side]
    a, b, top, z0 = min(xs), max(xs), max(q[1] for q in side), P.z(s.skirt[1])
    W = plan[:, 1].max()
    sr = .03 if s.square else .16
    side = [(x, max(z, z0 - .12)) for x, z in side]                           # it is cut off over the skirt
    keep = []
    for q in side:
        if not keep or math.dist(q, keep[-1]) > .02:
            keep.append(q)
    side = keep if math.dist(keep[0], keep[-1]) > .02 else keep[:-1]
    cuts = [b + .1, *(P.x(x) for x in sorted(s.seams, reverse=True)), a - .1]
    a1, a2 = (.05, .05) if s.square else (.15, .23)                          # the shoulder: how far down the side it begins, how far in it meets the roof
    a1, k = a1 * P.k, a1 * P.k / a2
    half = [(W + .15, z0 - .2), (W + .15, top - a1 - .15 * k), (W - a2 - .10 / k, top + .10)]
    front = [*half, *[(-y, z) for y, z in half[::-1]]]
    seg = 24 if m.close else 14
    long = 0.0 if s.square else .20
    side_o, plan_o, front_o = eased(side, sr, long, seg), eased(whole(plan), .05 if s.square else .34, long, seg), front
    lo, hi = P.y(s.slot[0]), P.y(s.slot[1])
    if s.mast:                                                               # on a narrow one still room for the bundles beside the boom
        hi = max(hi, V.side_of(s) + .045)
        lo = min(lo, -hi)
    n0 = len(m.parts)
    r = .012 if s.square else .060
    big = max(zip(cuts, cuts[1:]), key=lambda q: q[0] - q[1])
    if s.square:                                                             # two long ribs pressed out of it
        press, deep, soft = [rounded(rect(big[1] + .05, P.z(z) - .040, big[0] + .1, P.z(z) + .040, .01, 2), .035, 4) for z in s.ribs], -.012, .022
    else:                                                                    # a field pressed in, as such covers have it
        x1_, x0_ = P.x(s.press[1]), P.x(s.press[0])
        press, deep, soft = [rounded([(x0_, P.z(s.press[2])), (x1_, P.z(s.press[2])), (x1_ - .02, P.z(s.press[3]) - .14), (x1_ - .24, P.z(s.press[3]) - .03), (x0_, P.z(s.press[3]))], .13, 8)], .014, s.soft
    skins, line = {}, roof_line(side, top)
    if not m.light:
        S3, press = [Flat(o, .003 if s.square else .004) for o in (side_o, plan_o, front_o)], [Flat(o, .003) for o in press]
    twins = not m.light and abs(lo + hi) < 1e-6 and np.allclose(plan_o[:, 1].max(), -plan_o[:, 1].min())
    for e in BOTH:
        y0, y1 = sorted((e * (W + .05), hi if e > 0 else lo))
        cut = [([(max(x, a), max(z, z0)) for x, z in side_o], SIDE, y0, y1), (plan_o, TOP, z0, top + .2), (front_o, FRONT, a - .5, b + .5)]
        body = None if m.light else lambda cut: three_views(*S3, r, r if s.square else .11, (y0, y1), press, deep, soft, line, cut)            # noqa: E731, B023
        skins[e] = None if m.light else body(None)
        for x1, x0 in zip(cuts, cuts[1:]):
            if m.light:
                m.add(shell("HOOD", "body", [*cut, (rect(x0, 0, x1, 9, 0, 1), SIDE, -9, 9)]))
                continue
            if twins and e != BOTH[0]:                                       # the other one is its mirror image
                continue
            q = body((x0 + .003, x1 - .003, z0, .010))
            if m.close:
                from .truck_small_hidden import skin
                m.add(skin("HOOD", "body", q, .0095, rounds=5, most=.0002))
            else:
                m.add(K.cast("HOOD", "body", q, .011, tol=1.2, even=2))
        if twins and e != BOTH[0]:
            m.add([p.mirrored() for p in m.parts[n0:] if p.name == "HOOD"])
        if m.near:                                                           # dark behind the seams
            for x in cuts[1:-1]:
                m.add(rbox("SEAM", "dark", (.05, .10, top - z0 - .30 * P.k), (x, e * (side_at(skins[e], (x, (top + z0) / 2), W, e) - .075), (top + z0) / 2 - .05 * P.k), 0, 0))
        k0, k1 = P.z(s.skirt[0]), z0 - .006
        if k1 - k0 > .06:
            from ._lift import cross
            y0, y1 = sorted((e * W * 1.1, hi if e > 0 else lo))
            for in_, name, mat, c0, c1, edge in ((.014, "SKIRT", "blackpaint", k0, k1, .012), (.045, "SKIRT", "rubber", k1 - .010, z0 + .0005, 0))[:2 if m.close else 1]:       # on its edge a rubber strip that the hoods lie on
                for o in (cross(rounded(whole(plan - [0, in_ + .004]), .32, seg + 4)) ^ cross([(a + in_, y0), (b - in_, y0), (b - in_, y1), (a + in_, y1)])).to_polygons():
                    m.add(slab(name, mat, o, TOP, c0, c1, edge))
    for p in m.parts[n0:]:
        if p.name == "HOOD":
            p.zone = 1
    m.box(a, b, W, P.z(s.skirt[0]), top - .06)
    return SimpleNamespace(a=a, b=b, W=W, top=top, z0=z0, lo=lo, hi=hi, cuts=cuts, side=side, skins=skins)


def dressed(m, v, P, g):
    """What is on the hoods: the ground controls behind their window, latches, air slots, names, warning signs, the exhaust."""
    s = P.s
    x0, x1, z0, z1 = P.x(s.pane[0]), P.x(s.pane[1]), P.z(s.pane[2]), P.z(s.pane[3])
    if m.light:
        return
    at = lambda x, z, q=1: side_at(g.skins[q], (x, z), g.W, q)                                                          # noqa: E731
    def flat(x, z, w, h, q=1):
        """Where a flat thing lies on a hood that bends: (its middle, how it is turned)."""
        a = math.atan2(at(x + w / 2, z, q) - at(x - w / 2, z, q), w) * q
        y = max(at(x + dx, z + dz, q) - math.tan(a) * q * dx for dx in (-w / 2, 0, w / 2) for dz in (-h / 2, 0, h / 2))
        return np.array([x, q * y, z]), np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    xm, zm, w, h = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    mid, R = flat(xm, zm, w, h)
    o = rect(-w / 2, -h / 2, w / 2, h / 2, .03, 5)
    m.add(slab("CONTROL WINDOW", "black", o, SIDE, -.05, .004, .003).moved(R, mid), slab("CONTROL WINDOW FRAME", "plastic", grown(o, .014), SIDE, -.05, .009, .003, holes=[o]).moved(R, mid))
    n = R @ np.array([0, 1.0, 0])
    lower_controls(m, tuple(mid + n * .006), tuple(n), min(.34, w * .82), min(.26, h * .72))
    xm = (g.cuts[1] + g.cuts[0] - .1) / 2 if len(g.cuts) < 4 else (g.cuts[1] + g.cuts[2]) / 2
    for q in BOTH:                                                          # latches near the lower edge, air slots at the engine
        for x in {"narrow": (P.x(-.24),), "box": (g.b - .52, g.cuts[1] + .22), "slide": (g.b - .60, g.cuts[1] + .2, g.cuts[2] + .3)}[s.axles]:
            yy = at(x, g.z0 + .065, q)
            m.add(slab("HOOD LATCH", "blackpaint", rect(x - .055, g.z0 + .045, x + .055, g.z0 + .085, .012, 4), SIDE, *sorted((q * (yy - .02), q * (yy + .006))), .003))
            m.add(*few(rbox("HOOD LATCH", "zinc", (.05, .008, .016), (x, q * (yy + .007), g.z0 + .065), .003, 1)))
    if s.axles != "narrow":
        x, z = (x0 - .30 if s.mast else x1 + .32), (g.z0 + g.top) / 2 - .02
        if s.mast:
            x = (g.b + x1) / 2 - .05
        if s.square:
            x = x0 - .42
        high = min(.30, (g.top - g.z0) * .42)
        for q in BOTH:
            xx = x if q < 0 else x + (.0 if s.mast else .04)
            o, R = flat(xx, z, .44, high, q)
            m.add(vents(tuple(o + R @ [0, q * .001, 0]), tuple(R @ [0, q * 1.0, 0]), tuple(R @ [1.0, 0, 0]), .44, high, 7 if m.close else 5))
    elif m.near:
        for q in BOTH:
            o, R = flat(P.x(-1.19), P.z(1.02), .20, .12, q)
            m.add(vents(tuple(o + R @ [0, q * .001, 0]), tuple(R @ [0, q * 1.0, 0]), tuple(R @ [1.0, 0, 0]), .20, .12, 4))
    if s.exhaust:
        ex, ey = P.x(s.exhaust[0]), P.y(s.exhaust[1])
        zt = roof_at(g.skins[1 if ey > 0 else -1], ex, ey, g.top)
        m.add(revolve("EXHAUST FLANGE", "blackpaint", [(0, zt - .02), (.060, zt - .02), (.060, zt + .012), (0, zt + .012)], 44 if m.close else 12, "z").moved(t=(ex, ey, 0)))
        m.add(tube("EXHAUST", "castiron", bent([(ex, ey, zt), (ex, ey, zt + .10), (ex - .09, ey, zt + .13)], .05, 5), .026, 16 if m.close else 8))
    if m.near:
        name = f"FR {s.name}"
        z = P.z(s.press[2]) + .098 if s.press else 0.0
        x = P.x(-.62) if s.axles == "narrow" else (x0 + x1) / 2 + .02 if not s.mast else x1 + .38
        if s.axles != "narrow":
            rows = []
            for q, xx in (() if s.mast else ((1, x + .42), (-1, x + .1))):
                o, R = flat(xx, z, .32, .085, q)
                rows.append((name, .085, tuple(o), tuple(R @ [0, q * 1.0, 0]), (0, 0, 1), "ink"))
            signs(m, [*rows,
                      ("warn", .07, (x1 + .10, g.W, z1 - .05), (0, 1, 0)), ("warn", .07, (x1 + .10, -g.W, z1 - .05), (0, -1, 0))])
        else:
            signs(m, [(name, .042, (P.x(-1.53), P.y(.70), P.z(1.02)), (0, 1, 0), (0, 0, 1), "white"), (name, .042, (P.x(-1.53), -P.y(.70), P.z(1.02)), (0, -1, 0), (0, 0, 1), "white"), ("warn", .055, (P.x(-.82), g.W, P.z(.95)), (0, 1, 0))])


def side_at(f, at, W, g=1):
    """How far out a hood's side is at (x, z): what is laid on it follows its bend."""
    y = np.linspace(W + .03, W * .3, 700)
    d = f(np.stack([np.full(700, at[0]), g * y, np.full(700, at[1])], 1))
    i = np.flatnonzero(d < 0)
    return float(y[i[0]]) if len(i) else W


def roof_at(f, x, y, most):
    """How high a hood is at (x, y)."""
    z = np.linspace(most + .03, most - .8, 800)
    d = f(np.stack([np.full(800, x), np.full(800, y), z], 1))
    i = np.flatnonzero(d < 0)
    return float(z[i[0]]) if len(i) else most


def stripes(m, x, y0, y1, z0, z1, n=7):
    """Yellow and black slanting stripes on the tail, which looks back."""
    if m.light:
        return
    F = K.against((x, (y0 + y1) / 2, (z0 + z1) / 2), (-1, 0, 0))
    w, h = abs(y1 - y0), z1 - z0
    from ._lift import cross, laid, m3, prism, solid
    M = prism(cross(rect(-w / 2, -h / 2, w / 2, h / 2, .006, 2)), FLAT, -.002, .0010)
    m.add(laid(solid("TAIL STRIPES", "signal", M, 30), F))
    p = w / n
    B = m3.Manifold.batch_boolean([prism(cross([(k * p, -h), (k * p + p / 2, -h), (k * p + p / 2 + 2 * h, h), (k * p + 2 * h, h)]), FLAT, -.002, .0016) for k in np.arange(-n, n + 1) * 1.0], m3.OpType.Add)
    m.add(laid(solid("TAIL STRIPES", "ink", B ^ prism(cross(rect(-w / 2, -h / 2, w / 2, h / 2, .006, 2)), FLAT, -.002, .0016), 30), F))


@drawn("body", limits=(90000, 20000, 1000))
def house(m, v):
    """All that turns with the arms: the plate on the ring, the hoods, the counterweight, what lies in the slot between them, and what holds the first arm."""
    P = stood(v)
    s, zr = P.s, v.ring[2]
    g = hoods(m, v, P)
    dressed(m, v, P, g)
    k0 = P.z(s.skirt[0])
    plate = rounded(whole(np.array([(P.x(x), P.y(y)) for x, y in s.plan]) - [0, .10 if s.axles != "narrow" else .05]), .30 if not s.square else .05, 8)
    m.add(slab("TURNTABLE", "body", plate, TOP, zr, max(k0 + .004, zr + .04), .006))
    wx0, wx1, wz0, wz1 = P.x(s.weight[0]), P.x(s.weight[1]), P.z(s.weight[2]) + .002, P.z(s.weight[3])
    if s.axles == "narrow":                                                  # its counterweight is a block of its own behind the hoods
        W, lo, hi, zs = P.y(.70), P.y(s.slot[0]), P.y(s.slot[1]), wz0 + .30 * P.k
        side = [(wx0, wz0), (wx1, wz0), (wx1, wz1), (wx0 + .16, wz1), (wx0, wz1 - .18)]
        plan = [(wx0, -W * .62), (wx0 + .16, -W), (wx1 + .2, -W), (wx1 + .2, W), (wx0 + .16, W), (wx0, W * .62)]
        if m.light:
            m.add(*(slab("COUNTERWEIGHT", "greypaint", side, SIDE, y0, y1, 0) for y0, y1 in ((-W, lo), (hi, W))))
        else:                                                                # two halves, the arms between them, joined below
            from .truck_small_hidden import skin
            so, po, far_ = rounded(side, [.03, .01, .02, .08, .08], 16), rounded(plan, [.20, .12, 0, 0, .12, .20], 20), [(-9, -9), (9, -9), (9, 9), (-9, 9)]
            m.add(*(skin("COUNTERWEIGHT", "greypaint", three_views(so, po, far_, .022, .022, e), .009) for e in ((-W - .05, lo), (hi, W + .05))))
            m.add(slab("COUNTERWEIGHT", "greypaint", rounded([(wx0 + .004, wz0), (wx1, wz0), (wx1, zs), (wx0 + .004, zs)], .014, 4), SIDE, lo - .03, hi + .03, 0))
        m.box(wx0, wx1, W, wz0, wz1)
    else:
        lo, hi = g.lo + .006, g.hi - .006
        z = rounded([(wx0, wz0), (wx1, wz0), (wx1, wz1), (wx0 + .12, wz1), (wx0, wz1 - .16)], [.02, .01, .02, .06, .06], 5)
        m.add(slab("COUNTERWEIGHT", "greypaint", z, SIDE, lo, hi, .010))
        if s.stripes and m.near:
            stripes(m, wx0, lo + .03, hi - .03, *((wz0 + .10, wz0 + .24) if wz1 - wz0 > .4 else (k0 - .0 + .015, k0 + .095)))
    in_slot(m, v, P, g, k0)
    if s.mast:
        mast(m, v, P)
    if s.arms:
        from .lift_bent import base
        base(m, v, P)
    if m.near and s.axles != "narrow":
        badge(m, (P.x(s.pane[1]) + .10, -g.W, P.z(s.pane[2]) + .04), (0, -1, 0), .075)


def in_slot(m, v, P, g, k0):
    """Between the hoods, under the arms: the valve block with its hoses, the slewing motor, a battery box."""
    s = P.s
    if m.light:
        return
    y = 0.0 if s.mast else P.y(s.slot[0]) + .16 if s.axles != "narrow" else P.y(s.slot[0]) + .06
    x = P.x(s.ring)
    zt = max(k0, v.ring[2] + .04)
    room = .10 if s.arms else .20
    n = 5 if m.close else 3
    w = .16 if s.axles != "narrow" else .08
    m.add(rbox("VALVE BLOCK", "zinc", (.34, w, room), (x - .30, y, zt + room / 2), .006, 1), *(revolve("VALVE COIL", "blackpaint", [(0, 0), (.022, 0), (.022, .05), (0, .05)], 16, "z").moved(t=(x - .42 + .06 * k, y, zt + room)) for k in range(n)))
    if not s.arms:
        ym = -(ram_r(s) + .115)                                              # beside the lifting cylinder
        m.add(revolve("SLEW MOTOR", "castiron", [(0, 0), (.09, 0), (.09, .12), (.065, .14), (.065, .30), (.05, .32), (0, .32)], 24 if m.close else 12, "z").moved(t=(x + .30, ym, zt)))
    if m.close:
        for k in range(4):
            m.add(K.hose([(x - .14, y - .05 + .03 * k, zt + .04), (x + .02, y - .05 + .035 * k, zt + .055), (x + .16 + .05 * k, y + .02, zt + .02)], .010))


def mast(m, v, P):
    """The two plates that hold a straight boom's pin high over the counterweight, braced by a web behind, and the ears of its lifting cylinder in front."""
    s = P.s
    px, pz = v.arm[0], v.arm[2]
    x0, x1 = P.x(s.mast[0]), P.x(s.mast[1])
    z0 = v.ring[2] + .02
    y = s.w / 2 + .034
    r = .15 * (s.h / .40) ** .5
    o = rounded([(x0 + .02, z0), (x1 + .30, z0), (x1 - .10, z0 + .30 * (pz - z0)), (px + r * 1.05, pz + r * .15), (px + r * .55, pz + r * .95), (px - r * .75, pz + r * .95), (min(px - r * 1.15, x0 + .05), pz - .15), (x0 + .02, z0 + .3)], [.02, .05, .25, .10, .08, .08, .10, .10], 7)
    for q in BOTH:
        m.add(slab("BOOM MAST", "body", o, SIDE, q * y - .014, q * y + .014, .004))
        m.add(tube("BOOM MAST BOSS", "body", [(px, q * (y + .010), pz), (px, q * (y + .040), pz)], r * .52, 28 if m.close else 14))
        if m.near:                                                              # a welded flange along its front edge
            m.add(rbox("BOOM MAST RIB", "body", (.03, .05, (pz - z0) * .62), (x0 + .05, q * (y + .035), z0 + (pz - z0) * .36), .006, 1))
    m.add(K.pin((px, -y - .05, pz), (px, y + .05, pz), boom_pin(s)))
    m.add(rbox("BOOM MAST WEB", "body", (.022, 2 * y, (pz - z0) * .50), (x0 + .05, 0, z0 + (pz - z0) * .27), .004, 1))
    m.box(x0, x1, y + .02, z0, pz)
    root, back = mast_ports(P, (px, 0.0, pz), v.ring[2])
    if m.near:                                                               # the lines come from the valve block along the plate and go on by hose
        V.port(m, root, (0, 0, 1), y + .014)
        zv, xv = max(P.z(s.skirt[0]), v.ring[2] + .04) + .06, P.x(s.ring) - .47
        V.pair(m, [(xv, .03, zv), (xv - .12, .03, zv), (xv - .22, root[1], zv), (root[0], root[1], zv), (root[0], root[1], root[2] - .012)], bend=.07)
        m.add(*(rbox("PIPE CLIP", "plastic", (.052, .030, .030), (root[0], root[1] - .012, z), .003, 1) for z in np.linspace(zv + .16, root[2] - .14, 2)))
        V.port(m, back, (0, 0, 1), -(y + .014), .007, pitch=2.25 * .007)
        for e in BOTH:                                                       # the same on the right, for the cylinder in the boom
            m.add(V.run([(xv, e * .008 - .03, zv - .012), (xv - .12, e * .008 - .03, zv - .012), (xv - .22, back[1] + e * .008, zv - .012), (back[0], back[1] + e * .008, zv - .012), (back[0], back[1] + e * .008, back[2] - .012)], .006, bend=.06))
        m.add(*(rbox("PIPE CLIP", "plastic", (.046, .030, .030), (back[0], back[1] + .012, z), .003, 1) for z in np.linspace(zv + .16, back[2] - .14, 2)))
    fx, fz = P.x(s.foot[0]), P.z(s.foot[1])
    rr = ram_r(s)
    for q in BOTH:
        m.add(slab("CYLINDER EAR", "body", rounded([(fx - .20, z0), (fx + .16, z0), (fx + .075, fz + .06), (fx - .075, fz + .06)], [.01, .01, .06, .06], 6), SIDE, q * (rr * 1.12 + .018) - .012, q * (rr * 1.12 + .018) + .012, .004))
    m.add(K.pin((fx, -rr * 1.12 - .034, fz), (fx, rr * 1.12 + .034, fz), .030))


def mast_ports(P, pin, zr) -> tuple:
    """Where hoses leave the plates that hold a straight boom: on their left for the boom's own lines, on their right for the cylinder in it."""
    H = pin[2] - zr - .02
    return (round(pin[0] + .10, 4), V.side_of(P.s), round(pin[2] - .38 * H, 4)), (round(pin[0] + .10, 4), -V.side_of(P.s), round(pin[2] - .38 * H, 4))


def ram_r(s):
    return round(.13 * (s.h * s.w) ** .5 + .030, 3)


# --------------------------------------------------------------------------------------------- the boom of sections
def ends(s) -> list:
    """[(x from, x to), …] of each section along the boom, from its pin, with everything in."""
    q = s.q
    last = s.r0 - .38 * q
    first = s.r0 - (.70 if s.n > 1 else .38) * q - .17 * (s.n - 2)
    return [(-s.back, first)] + [(.16 + .07 * k, last if k == s.n - 1 else first + .17 * k) for k in range(1, s.n)]


def of_section(s, k) -> tuple:
    """High and wide."""
    hi, wi = s.least
    d = min(.055 * (s.h / .30) ** .5, (s.h - hi) / max(s.n - 1, 1) * .75, (s.w - wi) / max(s.n - 1, 1))
    return round(s.h - k * d, 4), round(s.w - k * d * .86, 4)


def sections(s, look_, at, base, value, out) -> tuple:
    """A boom of ``s.n`` sections, its pin at ``at`` on the node ``base``: ``value(p, at)`` = its angle, ``out(p)`` = metres it is slid out. -> (nodes, puts, lines, the last node, the place of the level head's pin)."""
    x, y, z = at
    q = s.q
    nodes, puts = [Node("boom", "Boom", base, (x, y, z), "y", value)], []
    E = ends(s)
    for k in range(s.n):
        name = "boom" if k == 0 else f"boom_{k + 1}"
        if k:
            nodes.append(Node(name, f"Boom, section {k + 1}", "boom" if k == 1 else f"boom_{k}", (x + E[k][0], y, z + s.u), "slide", lambda p, at: out(p) / (s.n - 1), (1.0, 0.0, 0.0)))
        h, w = of_section(s, k)
        inner = of_section(s, k + 1) if k < s.n - 1 else (0.0, 0.0)
        a, b = E[k]
        puts.append(Put("lift_boom", {"long": round(b - a, 4), "high": h, "wide": w, "thick": round(max(.006, h * .035), 4), "part": 0 if k == 0 else 2 if k == s.n - 1 else 1, "count": k, "back": round(-a, 4) if k == 0 else 0.0, "drop": round(s.u, 4) if k == 0 else 0.0,
                                      "sizes": inner, "ahead": round(s.r0 - b, 4) if k == s.n - 1 else 0.0, "up": round(s.c - s.u, 4), "scale": q, "look": look_}, name, (round(x + a, 5), y, round(z + s.u, 5)), "arm"))
    return nodes, puts, ("boom" if s.n == 1 else f"boom_{s.n}"), (x + s.r0, y, z + s.c)


def level_at(s, K_) -> tuple:
    """Where the level cylinder's foot sits under the last section, from the head's pin ``K_``: its own pin."""
    h, _w = of_section(s, s.n - 1)
    return (K_[0] - .46 * s.q, K_[1], K_[2] - (s.c - s.u) - h / 2 - .046 * s.q)


def boom_pin(s) -> float:
    """The boom's pin (its radius): where the rod of the cylinder in it hangs on the same pin, no thicker than leaves a stout eye round it."""
    r = max(.15 * (s.h / .40) ** .5 * .62, .055) * .40
    return round(r if s.u > .02 else min(r, .9 * lift_slides.push_r(*of_section(s, s.n - 1)) / 1.75), 4)


def push(s, at) -> Ram:
    """The cylinder inside the boom that slides its second section out (the others are pulled along by ropes nobody sees): its rod's eye at the boom's pin, its barrel held by a yoke at the rear end
    of the second section and lying inside all the others. ``at`` = the boom's pin."""
    x, y, z = at
    h, w = of_section(s, s.n - 1)
    way = s.out / (s.n - 1)
    r = lift_slides.push_r(h, w)
    L = lift_slides.push_long(way, r)
    return Ram("extend", "Cylinder in the boom", ("boom_2", (round(x + L, 4), y, round(z + s.u, 4))), ("boom", (x, y, round(z + s.u, 4))), r)


def push_port(s) -> tuple:
    """Where the oil for the cylinder in the boom goes in: fittings on the boom's right side, from its pin along it and across. Before the cable track's tray, and far enough out for the plates that hold the pin."""
    G = V.layout(s)
    return round(min(G["root"][0], G["tracks"][0]["tray"][0] - .072), 4), -G["root"][1]


def push_hose(s, base, at, behind) -> list:
    """The two hoses to that cylinder: from the fittings ``behind`` on the node ``base``, on the right of the boom's pin, round it to those on the boom's side."""
    (x, y, z), (gx, gy) = at, push_port(s)
    return [V.tied("push_hose", "Hoses to the cylinder in the boom", base, (base, behind), (-.2, 0, 1), ("boom", (round(x + gx, 4), gy, round(z + s.u, 4))), (-1, 0, 0), .007, 1.08)]


# Thinning can pull a pipe bend or a hollow wall across the extension cylinder.
@drawn("arm", limits=(16000, 2600, 420), keep=("BOOM", "BOOM PIPE"))
def boom(m, v):
    """One section of a boom, along x from 0, its middle line at y = z = 0. ``part`` 0 = the first, with its pin ``back`` from its end and ``drop`` below its middle and the lifting cylinder's
    ears; 2 = the last, whose two nose plates hold the level head's pin ``ahead`` of its end, ``up`` over its middle; ``count`` = which one it is, from 0."""
    s = LOOKS[v.look]
    L, h, w, t, q, k = v.long, v.high, v.wide, v.thick, v.scale, v.count
    mat = "body"
    form = form_of(s)
    grow = .012 if h > .16 else .009
    E = ends(s)
    lift_slides.box(m, "BOOM", 0, L, h, w, t, form, *((.05, L - .10) if v.part == 2 else (L / 2, L / 2 + .01)))
    if k:
        o = of_section(s, k - 1)
        lift_slides.rubbed(m, .10, L - (.012 if v.part == 2 else .11), h, w, form)
        lift_slides.heel(m, 0, o, lift_slides.wall(o[0]), h, w, form)
        lift_slides.stops(m, E[k - 1][1] - E[k][0], h, w)
        if k == 1:
            lift_slides.yoke(m, .004, h, w, t, lift_slides.push_r(*of_section(s, s.n - 1)))
    if v.part == 2:
        nose(m, L, h, w, v.ahead, v.up, q)
    else:
        lift_slides.mouth(m, L, h, w, t, v.sizes, form, None, grow, mat, .10 if h > .2 else .07)
        V.guides(m, s, k, L, w)
    m.box(0, L, w / 2, -h / 2, h / 2)
    if v.part:
        return
    b, d = v.back, v.drop
    r = max(.15 * (s.h / .40) ** .5 * .62, .055)
    if d > .02:                                                              # its pin sits in two cheeks below it
        o = rounded([(b - .16, -h / 2 + .03), (b - r * 1.2, -d - r * .4), (b, -d - r), (b + r * 1.2, -d - r * .4), (b + .30, -h / 2 + .03)], [0, .04, r, .04, .05], 6)
        for e in BOTH:
            m.add(slab("BOOM EAR", mat, o, SIDE, e * (w / 2 - .012) - .008, e * (w / 2 - .012) + .008, .003))
    for e in BOTH:
        m.add(tube("BOOM BOSS", mat, [(b, e * (w / 2 - .02), -d), (b, e * (w / 2 + .010), -d)], r * .95, 26 if m.close else 14))
    # The mast or riser head already carries the through pin for these two bosses.
    if m.near:                                                               # open behind: a frame round it, the cylinder's ports in it
        a, c = w / 2 - t - .004, h / 2 - t - .004
        m.add(slab("BOOM END", mat, rounded([(-w / 2 - .006, -h / 2 - .006), (w / 2 + .006, -h / 2 - .006), (w / 2 + .006, h / 2 + .006), (-w / 2 - .006, h / 2 + .006)], .16 * w, 4), FRONT, .002, .020, .002, holes=[rounded([(-a, -c), (a, -c), (a, c), (-a, c)], .12 * w, 4)]))
        r = lift_slides.push_r(*of_section(s, s.n - 1))
        gx, gy = push_port(s)
        m.add(rbox("PUSH PORT PLATE", "zinc", (.050, -gy - w / 2 + .012, .030), (b + gx + .036, (gy - w / 2 - .008) / 2, 0), .003, 1))                      # on its flank: a block, their fittings in its rear face
        V.union(m, (b + gx + .006, gy, 0), (1, 0, 0), .007, pitch=2.25 * .007)
        if d > .02:
            m.add(tube("PUSH PIN", "castiron", [(b, -w / 2 - .008, 0), (b, w / 2 + .008, 0)], min(.016, r * .4), 14 if m.close else 7))
    s_, down = lift_pin(s)
    x, rr = b + s_, ram_r(s)
    ears(m, x, -d - down, rr * 1.12 + .018, .018, max(.055, rr * .85), rr * .42, -h / 2 + .01, mat, wide=.16 * (s.h / .3) ** .5)
    V.on_first(m, s, b, w, h)
    if m.near:                                                               # the name, warning signs
        name = f"FR {s.name}"
        size, x1 = min(.13, h * .42), L * (.76 if s.arms and L > 4 else .58)
        G = V.layout(s)["tracks"][0]
        free = G["tray"][0] - .10                                            # on the right: before its cable track, as large as it goes there
        big = min(size, free / (.62 * len(name) + .3))
        signs(m, [(name, size, (x1, w / 2, h * .16), (0, 1, 0), (0, 0, 1), "ink" if s.square else "white"), *([(name, big, (b + free * .5 + .05, -w / 2, h * .10), (0, -1, 0), (0, 0, 1), "ink" if s.square else "white")] if big > .05 else []),
                  ("warn", min(.07, h * .3), (L * .86, w / 2, h * .16), (0, 1, 0))])


def form_of(s) -> str:
    """The cross section of a boom's boxes: the same for all of them, or one's corners would stand in the next one's."""
    return "eight" if s.h > .34 and not s.square else "box"


def lift_pin(s) -> tuple:
    """The lifting cylinder's upper pin: along the boom from its pin, and below it."""
    rr = ram_r(s)
    if s.arms:
        return s.arms["s"], round(s.h / 2 - s.u + max(.05, rr * .9 + .004), 3)
    return s.foot[2], round(s.h / 2 + rr * .85 + .02, 3)


def nose(m, L, h, w, ahead, up, q):
    """The boom's end: two plates beside each other that hold the level head's pin, and under the section the ears of the level cylinder."""
    x = L + ahead
    y, r = .105 * q, .062 * q
    o = rounded([(L - .16 * q, -h / 2 + .012), (L + .05 * q, -h / 2 + .012), (x + r * .3, up - r), (x + r, up - r * .2), (x + r * .8, up + r * .8), (x - r * .3, up + r), (L + .04 * q, h / 2 - .012), (L - .16 * q, h / 2 - .012)], [.0, .06 * q, .03 * q, .03 * q, .03 * q, .03 * q, .06 * q, .0], 5)
    for e in BOTH:
        m.add(slab("BOOM NOSE", "body", o, SIDE, e * y - .010, e * y + .010, .003))
        if abs(y - (w / 2)) > .012:                                          # the plates are welded on where the section is narrower or wider
            a, b = sorted((w / 2 - .012, y - .008)) if y > w / 2 - .02 else (y - .010, w / 2 - .002)
            if m.near and b - a > .015:
                m.add(rbox("BOOM NOSE WEB", "body", (.13 * q, b - a, h * .70), (L - .085 * q, e * (a + b) / 2, 0), .004, 1))
    m.add(tube("BOOM NOSE BOSS", "body", [(x, -y - .010, up), (x, -y + .03, up)], r * .8, 18 if m.close else 9), tube("BOOM NOSE BOSS", "body", [(x, y - .03, up), (x, y + .010, up)], r * .8, 18 if m.close else 9))
    ears(m, x - .46 * q, -h / 2 - .046 * q, .043 * q, .012, .034 * q, .013 * q, -h / 2 + .008, "body", wide=.055 * q, name="LEVEL EAR")


# --------------------------------------------------------------------------------------------- level head, jib, basket
def crank(s, lo, hi) -> tuple:
    """The level head's little arm, from its pin: it stands square to the cylinder half way of the boom's travel."""
    r, a = .16 * s.q, deg(-90 + (lo + hi) / 2)
    return r * math.cos(a), r * math.sin(a)


JIB = Move("jib", "Jib at", -75.0, 80.0, "°", 1.0)
TURN = Move("turn", "Basket turned", -90.0, 90.0, "°", 1.0)


def front_end(s, look_, on, pin, angle, foot, lo, hi) -> Rig:
    """Everything beyond the boom's end, for a boom whose last part is the node ``on``: the head that stays level (``angle(p)`` = the boom's angle now, which it takes back; ``foot`` = its cylinder's pin
    on ``on``; ``lo`` … ``hi`` = the boom's travel), the jib of ``s.jib`` metres (0 = none) with its link bars and cylinder, the head they hold level, the rotator and the basket ``s.basket`` = (wide, deep).
    Moves "jib" and "turn"; marks and feels = the basket's corners."""
    q, (x, y, z) = s.q, pin
    cx, cz = crank(s, lo, hi)
    nodes = [Node("lift_level", "Level head", on, pin, "y", lambda p, at: -angle(p))]
    puts = [Put("lift_level", {"long": round(.22 * q, 4) if s.jib else 0.0, "high": round(.12 * q, 4), "drop": round(.22 * q, 4), "scale": q, "back": round(cx, 4), "up": round(cz, 4)}, "lift_level", pin, "arm")]
    rams = [Ram("level", "Level cylinder of the basket", (on, foot), ("lift_level", (x + cx, y, z + cz)), round(.029 * q, 4), (0.0, -1.0, 0.0))]            # (its ports look away from the boom)
    moves, lines, head, h = [], [], "lift_level", pin
    yc = side_y(q)                                                           # the lines' middle on the right cheeks: block, bundle, pipes
    block = (block_x(q, s.jib), .05)                                                  # the fittings on the level head's cheek, from its pin
    if s.jib:
        j = (x + .22 * q, y, z)
        J = s.jib
        nodes += [Node("jib", "Jib", "lift_level", j, "y", lambda p, at: p["jib"]), Node("jib_link", "Link bars of the jib", "lift_level", (j[0], y, z + .12 * q), "y", lambda p, at: p["jib"])]
        h = (j[0] + J, y, z)
        nodes.append(Node("lift_head", "Head of the basket", "jib", h, "y", lambda p, at: -p["jib"]))
        head = "lift_head"
        puts += [Put("lift_jib", {"long": J, "scale": q}, "jib", j, "arm"), Put("lift_jib_links", {"long": J, "scale": q}, "jib_link", (j[0], y, z + .12 * q), "arm")]
        rams.append(Ram("jib", "Jib's cylinder", ("lift_level", (j[0], y, z - .22 * q)), ("jib", (j[0] + .5 * J, y, z - .035 * q)), round(.033 * q, 4)))
        moves.append(Move("jib", "Jib at", s.jib_down, s.jib_up, "°", 1.0, s.jib_rest))
        lines += [V.tied("jib_hose", "Hoses to the jib", "lift_level", ("lift_level", (x + block[0] + .024, yc, z + block[1])), (1, 0, 0), ("jib", (j[0] + RUN[0], yc, z + .02)), (-1, 0, 0), .010, 1.05),
                  V.tied("head_hose", "Hoses to the basket's head", "jib", ("jib", (h[0] - RUN[1], yc, z + .02)), (1, 0, 0), ("lift_head", (h[0] - .048 * q - .024, yc, z + block[1])), (-1, 0, 0), .010, 1.05)]
    puts.append(Put("lift_head", {"scale": q, "count": 1 if s.jib else 0, "up": loom_at(s)[0][2]}, head, h, "arm"))
    L = V.layout(s)["last"]
    lines += [V.tied("level_hose", "Hoses to the level head", on, (on, (x - s.r0 + L[0] + .024, y + L[1], z - (s.c - s.u) + L[2])), (1, 0, 0), ("lift_level", (x + block[0] - .024, yc, z + block[1])), (-1, 0, -.3), .010, 1.02)]
    a = rotator(s, h)
    W, D = s.basket
    nodes.append(Node("platform", "Basket", head, a, "z", lambda p, at: p["turn"]))
    puts.append(Put("lift_basket", {"wide": W, "long": D, "ahead": s.gap, "up": s.off, "scale": q, "count": 1 if s.square else 0, "high": s.loop, "look": look_}, "platform", (a[0], y, h[2]), "arm"))
    moves.append(Move("turn", "Basket turned", -s.yaw, s.yaw, "°", 1.0))
    zf = h[2] + s.off
    p0, p1 = loom_at(s)
    lines += [V.tied("turn_loom", "Loom to the basket", head, (head, (h[0] + p0[0], y + p0[1], h[2] + p0[2])), (0, 0, 1) if s.gap > 0 else (0, 1, 0), ("platform", (a[0] + p1[0], y + p1[1], h[2] + p1[2])), (0, 0, 1) if s.gap > 0 else (-.3, 1, -.2), .008, 1.12 if s.gap > 0 else 1.2)]
    C = [("platform", (a[0] + s.gap + e, y + f * W / 2, zf)) for e in (0.0, D) for f in BOTH]
    top = zf + 1.14 + (max(.02, s.loop + .016) if not s.square else .13)       # the rail, or what stands over it: the loop, the old one's levers
    marks = [*C, *(("platform", (a[0] + s.gap + e, y + f * W / 2, zf + 1.16)) for e in (0.0, D) for f in BOTH), ("platform", (a[0] + s.gap + .15, y, top)), ("lift_level", (x, y, z + .16 * q))]
    return Rig(moves, nodes, puts, rams, lines, None, [*marks, *under(s, on, pin, (cx, cz), h, a)], C)


def under(s, on, pin, arm, h, a) -> list:
    """What hangs lowest at the boom's end, as marks that may not come into the ground: the ends of the sections and the nose, the level head with its jib's cylinder, the rotator and the basket's mount.
    ``pin`` = the level head's pin, ``arm`` = its little arm, ``h`` = the basket head's pin, ``a`` = the rotator's."""
    q, (x, y, z), out = s.q, pin, []
    mid, E = z - (s.c - s.u), ends(s)
    for k in range(s.n):
        deep = of_section(s, k)[0] / 2 + (.02 if k < s.n - 1 else -.012)
        out.append(("boom" if k == 0 else f"boom_{k + 1}", (x - s.r0 + E[k][1], y, mid - deep)))
    nose_h = of_section(s, s.n - 1)[0] / 2
    out += [(on, (x + .05 * q, y, z - .060 * q)), (on, (x - .46 * q, y, mid - nose_h - .080 * q)), ("lift_level", (x + arm[0], y, z + arm[1] - .047 * q))]
    if s.jib:
        out += [("lift_level", (x + .22 * q, y, z - .262 * q)), ("jib", (x + .22 * q + s.jib * .5, y, z - .055 * q)), ("lift_head", (a[0], y, h[2] - .13 * q))]
    zf, (W, D) = h[2] + s.off, s.basket
    if s.gap > 0:
        low = min(h[2] - .154 * q, zf - .05)
        out += [("platform", (a[0], y, h[2] - .168 * q)), *(("platform", (a[0] + d, y + f * .175, e)) for d, e in ((s.gap - .04, low), (s.gap + .8 * D, zf - .05)) for f in BOTH)]
    else:
        out += [("platform", (a[0], y, h[2] - .09 * q)), *(("platform", (a[0] + s.gap + d * D, y + f * W * .33, zf - .032)) for d in (.14, .86) for f in BOTH)]
    return out


RUN = .36, .48                                                               # the pipes along the jib begin and end so far from its pins: what the hoses need to go round them


def block_x(q, jib) -> float:
    """Where the fittings on the level head's cheek are, from its pin: with the basket right on it so far back that the basket's mount swings past them."""
    return round((.055 if jib else -.045) * q, 4)


def side_y(q) -> float:
    """How far to the right the hoses run past the level head, the jib and the basket's head."""
    return round(-(.150 * q + .050), 4)


def loom_at(s) -> tuple:
    """The two clamps of the loom to the basket: on the head beside the rotator, from the head's pin; on the basket's mount, from the rotator's middle and the pin's height."""
    q = s.q
    if s.gap > 0:
        return (0.0 if s.jib else .06 * q, .150 * q + .034, max(.27 * q, s.off + .080)), (s.gap - .030, -.10, max(.184 * q, s.off + .045) + .012)
    return (.06 * q, .150 * q + .034, .05 * q), (-.05, .19, s.off - .045)         # both on the left: it swings round the rotator as far one way as the other


def rotator(s, h) -> tuple:
    """The upright pin the basket turns on, from the head's pin ``h``."""
    return (h[0] + (.17 if s.jib else .27) * s.q, h[1], h[2])


def cheek_block(m, x, yc, z, skin):
    """The block of fittings on a head's right cheek (its outer face at y = ``skin``): hoses end behind it, others begin in front of it."""
    if m.light:
        return
    m.add(rbox("UNION BRACKET", "zinc", (.012, skin - yc + .036, .046), (x, (skin + yc - .034) / 2, z), .002, 1), rbox("UNION BRACKET", "zinc", (.05, .008, .06), (x, skin - .003, z), .002, 1))
    V.union(m, (x - .015, yc, z), (1, 0, 0), .010, pitch=.0225)
    V.union(m, (x + .015, yc, z), (1, 0, 0), .010, pitch=.0225)


@drawn("arm")
def level(m, v):
    """The level head from the boom's pin at 0: two plates that hold the jib's pin ``long`` ahead of it, the link bars' pin ``high`` over that, the jib's cylinder ``drop`` below it, and behind the level cylinder at (``back``, ``up``)."""
    q, J, y = v.scale, v.long, .150 * v.scale
    r = .052 * q
    if J:
        P = [(-r, r * .9), (-r, -r * .5), (v.back - r * .3, v.up - r * .8), (v.back + r, v.up - r * .9), (J - r * .6, -v.drop - r * .8), (J + r * .8, -v.drop - r * .6), (J + r, 0), (J + r * .9, v.high + r * .6), (J - r * .6, v.high + r * .9), (0, r * 1.2)]
    else:
        J2 = .17 * q
        P = [(-r, r * .9), (-r, -r * .5), (v.back - r * .3, v.up - r * .8), (v.back + r * 1.1, v.up - r * .8), (J2, -.07 * q), (J2, r * 1.2), (0, r * 1.2)]
    o = rounded(P, r * .55, 4)
    for e in BOTH:
        m.add(slab("LEVEL EAR", "body", o, SIDE, e * y - .008, e * y + .008, .003))
    rows_ = [(0.0, 0.0, .024 * q), (v.back, v.up, .015 * q)]
    if J:
        rows_ += [(J, 0.0, .022 * q), (J, v.high, .015 * q), (J, -v.drop, .017 * q)]
    for x, z, rr in rows_:
        m.add(tube("LEVEL PIN", "castiron", [(x, -y - .016, z), (x, y + .016, z)], rr, 16 if m.close else 8))
        for e in BOTH if m.close else ():
            m.add(K.pin((x, e * (y + .008) - .001, z), (x, e * (y + .008) + .001, z), rr, cap=1.5))
    cheek_block(m, block_x(q, J), side_y(q), .05, -y - .008)
    m.add(rbox("LEVEL EAR WEB", "body", (.012, 2 * y, .09 * q), (J * .5 if J else .10 * q, 0, .02 * q if J else .02 * q), .003, 1) if not J else tube("LEVEL EAR WEB", "body", [(J * .62, -y, v.high * .62), (J * .62, y, v.high * .62)], .018 * q, 12 if m.close else 7))


@drawn("arm")
def jib(m, v):
    """The jib from its pin at 0 to the one at ``long``: two bars side by side, tubes across between them, the ears of its cylinder half way."""
    q, L, y = v.scale, v.long, .072 * v.scale
    h, t = .100 * q, .034 * q
    o = rounded([(-.045 * q, -h * .42), (.10 * q, -h / 2), (L - .10 * q, -h / 2), (L + .045 * q, -h * .42), (L + .045 * q, h * .42), (L - .10 * q, h / 2), (.10 * q, h / 2), (-.045 * q, h * .42)], [.03 * q, .05, .05, .03 * q, .03 * q, .05, .05, .03 * q], 4)
    for e in BOTH:
        m.add(slab("JIB BOOM", "body", o, SIDE, e * y - t / 2, e * y + t / 2, .006))
    m.add(*(tube("JIB BOOM CROSS", "body", [(x, -y + t * .4, 0), (x, y - t * .4, 0)], .024 * q, 14 if m.close else 7) for x in (L * .68, L * .88)))
    m.add(tube("JIB PIN", "castiron", [(L * .5, -y - t / 2 - .008, -.035 * q), (L * .5, y + t / 2 + .008, -.035 * q)], .016 * q, 14 if m.close else 7))
    if m.near:                                                               # two pipes along its right side between the bundles over its pins
        yc = side_y(q)
        for x, g in ((RUN[0], 1), (L - RUN[1], -1)):
            V.union(m, (x + g * .008, yc, .02), (1, 0, 0), .010, pitch=.0225)
        for x in (RUN[0] + .05, L - RUN[1] - .05):
            V.saddle(m, x, yc, .02, .056, (-yc - y - t / 2, -.02 - .037 * q), .026)            # its foot goes in under the link bars
        m.add(*(tube("JIB PIPE", "zinc", [(RUN[0], yc + e * .01125, .02), (L - RUN[1], yc + e * .01125, .02)], V.PIPE, 8 if m.close else 5) for e in BOTH))
    m.box(0, L, y + t / 2, -h / 2, h / 2)


@drawn("arm", limits=(4000, 700, 90))
def jib_links(m, v):
    """The two link bars beside the jib that keep its far head level, from their pin at 0."""
    q, L = v.scale, v.long
    for e in BOTH:
        m.add(slab("JIB LINK", "body", rounded([(-.032 * q, -.022 * q), (L + .032 * q, -.022 * q), (L + .032 * q, .022 * q), (-.032 * q, .022 * q)], .021 * q, 5), SIDE, e * .118 * q - .009, e * .118 * q + .009, .003))


@drawn("arm")
def head(m, v):
    """The head at the jib's end – or, ``count`` 0, on the level head itself – with the upright housing of the rotator."""
    q, y = v.scale, .150 * v.scale
    n = 28 if m.close else 14
    a = (.17 if v.count else .27) * q
    r = .072 * q
    if v.count:
        o = rounded([(-.045 * q, -.05 * q), (a - .04 * q, -.13 * q), (a + .01 * q, -.13 * q), (a + .01 * q, .16 * q), (-.045 * q, .165 * q)], [.03 * q, .02 * q, 0, .01, .03 * q], 5)
        for e in BOTH:
            m.add(slab("HEAD EAR", "body", o, SIDE, e * y - .008, e * y + .008, .003))
        for z, rr in ((0.0, .022 * q), (.12 * q, .015 * q)):
            m.add(tube("HEAD PIN", "castiron", [(0, -y - .016, z), (0, y + .016, z)], rr, 16 if m.close else 8))
        z0, z1 = -.13 * q, .16 * q
        m.add(rbox("HEAD EAR WEB", "body", (.05 * q, 2 * y, z1 - z0 - .02), (a, 0, (z0 + z1) / 2), .004, 1))
    else:
        z0, z1 = -.075 * q, .110 * q
        m.add(rbox("HEAD EAR WEB", "body", (a - .15 * q, .20 * q, .10 * q), ((a + .15 * q) / 2, 0, 0), .008, 1), rbox("HEAD EAR WEB", "body", (.016, 2 * y, .11 * q), (.158 * q, 0, .005 * q), .003, 1))
    if m.near:
        yc, zc = side_y(q), .05
        x = -.048 * q if v.count else block_x(q, 0)                                # (clear of the basket's mount as that swings past)
        if v.count:
            cheek_block(m, x, yc, zc, -y - .008)
        zm = (z0 + z1) / 2                                                   # its motor's ports, two short hoses to them from the block
        xh, xb, x1 = (.036, .036, a - r + .010) if v.count else (.020, .062, .150 * q)       # they go in over the ends of what turns on the head's pin: between it and the link bars, or before the boom's nose
        m.add(rbox("ROTATOR PORTS", "zinc", (x1 - xb + .016, .060, .040), ((x1 + xb - .016) / 2, 0, zm), .003, 1))
        if m.close:
            zh = .083                                                        # through a rubber ring in the cheek, and down to the motor behind
            if v.count:
                m.add(rbox("HOSE GROMMET", "rubber", (.040, .022, .026), (xh, -y, zh), .006, 1))
            m.add(*(V.run([(x + .024, yc + e * .01125, zc), (x + .034, yc + e * .01125, zc), (xh - e * .008, yc + e * .01125, zh), *([(xh - e * .008, 0, zh), (xh - e * .008, 0, zm + .020)] if v.count else [(xh - e * .008, e * .010, zh), (xb, e * .010, zh), (xb, e * .010, zm + .020)])], .0065, bend=.014) for e in BOTH))
        px, pz = (0.0 if v.count else .06 * q), v.up                         # the post the loom to the basket is clamped to
        if v.count or pz > .1 * q:
            m.add(rbox("LOOM POST", "zinc", (.040, .006, pz - .03 * q + .02), (px, y + .011, (pz + .03 * q) / 2), .001, 0), rbox("LOOM POST", "zinc", (.040, .048, .006), (px, y + .032, pz - .010), .001, 0))
            V.union(m, (px, y + .034, pz - .002), (0, 0, 1), .008, along=(0, 1, 0), pitch=.018)
        else:                                                                # under a floor: straight out to the side
            m.add(rbox("LOOM POST", "zinc", (.052, .008, .046), (px, y + .011, pz), .001, 0))
            V.union(m, (px, y + .024, pz), (0, 1, 0), .008, along=(1, 0, 0), pitch=.018)
        m.add(*few([rbox("ROTATOR STOP", "chassis", (.020, .014, .050), (a - r * 1.10, e * r * .62, z1 - .020), .002, 1) for e in BOTH] + [rbox("STOP BUFFER", "rubber", (.012, .010, .026), (a - r * 1.10, e * (r * .62 + .012), z1 - .016), .002, 1) for e in BOTH]))
    m.add(revolve("ROTATOR", "blackpaint", [(0, z0), (r, z0), (r * 1.12, z0 + .012), (r * 1.12, z0 + .04), (r, z0 + .05), (r, z1 - .05), (r * 1.12, z1 - .04), (r * 1.12, z1 - .012), (r, z1), (0, z1)], n, "z").moved(t=(a, 0, 0)))


@drawn("arm", limits=(26000, 5200, 900))
def platform(m, v):
    """The basket on its mount, x = 0 the rotator's middle, z = 0 the head's pin: its rear edge ``ahead`` of it, its floor's underside ``up`` over it. The control box stands on the rail at the boom's side, a loop ``high`` metres over the rail guards who works it; 0 = none, the box under the rail (a low machine: it goes through doors)."""
    W, D, x0, z0, q = v.wide, v.long, v.ahead, v.up, v.scale
    rail = z0 + .04 + 1.10
    ym, cw = -W * .08, min(.46, W * .42)
    dip = 0.0 if v.high or v.count else .19
    lift_basket.cage(m, W, D, x0, z0, "gate" if W > 1.5 and not v.count else "bar")
    m.box(x0, x0 + D, W / 2, z0, z0 + .10)
    if x0 > 0:                                                              # brackets over and under the rotator, a frame under the floor
        t, b = .168 * q, -.138 * q
        for z in (t, b - .016):
            m.add(slab("ROTATOR FOOT", "body", rounded([(-.075 * q, -.05 * q), (0, -.085 * q), (x0 + .02, -.15), (x0 + .02, .15), (0, .085 * q), (-.075 * q, .05 * q)], [.04, .04, 0, 0, .04, .04], 4), TOP, z, z + .016, .003))
        m.add(tube("ROTATOR PIN", "castiron", [(0, 0, b - .03), (0, 0, t + .03)], .028 * q, 16 if m.close else 8))
        lo, hi = min(b - .016, z0), max(t + .016, z0 + .045)
        m.add(rbox("BASKET MOUNT", "body", (.014, .32, hi - lo), (x0 - .008, 0, (hi + lo) / 2), .003, 1))
        for e in BOTH:                                                       # two arms down along the plate and under the floor
            m.add(rbox("BASKET MOUNT", "body", (.040, .05, hi - min(lo, z0 - .05)), (x0 - .024, e * .150, (hi + min(lo, z0 - .05)) / 2), .006, 1), rbox("BASKET MOUNT", "body", (D * .80 + .044, .05, .05), (x0 + D * .40 - .022, e * .150, z0 - .025), .006, 1))
    else:                                                                    # the narrow one's stands on the rotator, under its floor
        m.add(revolve("ROTATOR FOOT", "body", [(0, .110 * q), (.085 * q, .110 * q), (.085 * q, z0 - .02), (0, z0 - .02)], 24 if m.close else 12, "z"), rbox("BASKET MOUNT", "body", (.30, .42, .024), (.08, 0, z0 - .010), .004, 1), tube("ROTATOR PIN", "castiron", [(0, 0, -.09 * q), (0, 0, .12 * q)], .026, 12))
        m.add(*(rbox("BASKET MOUNT", "body", (D * .72, .05, .035), (x0 + D * .5, e * W * .30, z0 - .015), .004, 1) for e in BOTH), rbox("BASKET MOUNT", "body", (.05, W * .66, .035), (x0 + D * .5, 0, z0 - .015), .004, 1))
    lift_basket.console(m, (x0 + .125, ym, rail - .10 - dip), cw, 3 if v.count else 2, guard=not (v.count or dip))
    m.add(*(rbox("BOX BRACKET", "blackpaint", (.10, .030, .008), (x0 + .05, ym + e, rail + .012 - dip), .002, 1) for e in (-.13, .13)))
    if dip:
        m.add(*(rbox("BOX BRACKET", "blackpaint", (.008, .030, dip + .016), (x0 + .044, ym + e, rail + .004 - dip / 2), .002, 1) for e in (-.13, .13)))
    if not v.count and v.high:                                          # the loop over the controls
        g = [(x0 + .022, ym - cw * .62, rail - .02), (x0 + .022, ym - cw * .62, rail + v.high), (x0 + .26, ym - cw * .62, rail + v.high), (x0 + .26, ym + cw * .62, rail + v.high), (x0 + .022, ym + cw * .62, rail + v.high), (x0 + .022, ym + cw * .62, rail - .02)]
        m.add(tube("GUARD LOOP", "body", bent(g, min(.08, v.high * .4), 5) if m.near else g, .014, 12 if m.close else 7 if m.near else 3))
    lift_basket.foot_switch(m, x0 + .20, ym + .26, z0)
    if W > 1.5:
        lift_basket.papers(m, x0, W / 2 - .24, rail)
    if m.near:                                                               # the loom goes on from the mount up to the box
        p = loom_at(LOOKS[v.look])[1]
        m.add(rbox("LOOM CLAMP", "zinc", (.034, .056, .006), (p[0] + (.008 if x0 > 0 else 0), p[1], p[2] - .010 if x0 > 0 else p[2] + .018), .001, 0))
        V.union(m, p, (0, 0, 1) if x0 > 0 else (0, 1, 0), .008, along=(0, 1, 0) if x0 > 0 else (1, 0, 0), pitch=.018)
        up = [(p[0], p[1], p[2] - .012), (p[0] + .002, p[1], p[2] - .05), (x0 - .026, p[1] - .115, p[2] - .06), (x0 - .026, p[1] - .115, z0 + .30)] if x0 > 0 else [(p[0], p[1] - .012, p[2]), (p[0], p[1] - .06, p[2]), (x0 - .030, p[1] - .06, p[2]), (x0 - .030, p[1] - .06, z0 + .30)]
        m.add(V.run([*up, (x0 - .030, ym - .05, rail - .34 - dip), (x0 - .018, ym - .05, rail - .16 - dip), (x0 + .085, ym - .05, rail - .15 - dip), (x0 + .085, ym - .05, rail - .102 - dip)], .010, bend=.05))
    if m.close:
        signs(m, [("load", .06, (x0 + D * .5, -W / 2, z0 + .13), (0, -1, 0))])


# --------------------------------------------------------------------------------------------- does it stand in itself?
def in_itself(rig, pose, boxes, wide=.10) -> bool:
    """Does the basket, or what is under it, stand in the machine's own upper part? ``rig`` hung on "body", ``boxes`` = [(x from, x to, half width, z to), …] there."""
    s = rig.solve(pose)
    C = np.array([s.at(n, a) for n, a in rig.feels])
    if len(C) < 4:
        return False
    t = np.stack(np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 9)), -1).reshape(-1, 2)
    Q = C[0] + t[:, :1] * (C[2] - C[0]) + t[:, 1:] * (C[1] - C[0])
    Q = np.vstack([Q, Q + [0, 0, .5], Q + [0, 0, 1.1]])
    return any(((Q[:, 0] > x0 - .02) & (Q[:, 0] < x1 + .02) & (np.abs(Q[:, 1]) < h + .02) & (Q[:, 2] < z + .02)).any() for x0, x1, h, z in boxes)


def on_its_chassis(rig, v, pose) -> bool:
    """Does the lowered boom's end stand in the narrow one's box or a wheel, on its way round? ``rig`` hung on "body": the turn is done here."""
    P, st, r = stood(v), rig.solve(pose), v.tyre_r
    if P.s.axles != "narrow":
        return False
    Q = np.array([st.at(n, (x, y + f * .055, z)) for n, (x, y, z) in rig.marks if n in ("boom", "boom_2", "lift_level") for f in (-1, 0, 1)])
    a = math.radians(pose.get("slew", 0.0))
    x, y = Q[:, 0] - v.ring[0], Q[:, 1] - v.ring[1]
    x, y, z = v.ring[0] + x * math.cos(a) - y * math.sin(a), v.ring[1] + x * math.sin(a) + y * math.cos(a), Q[:, 2]
    blocks = [(P.x(P.s.chassis[0]), P.x(P.s.chassis[1]), 0.0, narrow_half(v), P.z(P.s.chassis[4]))]
    blocks += [(c - r, c + r, half_track(v) - v.tyre_w / 2, half_track(v) + v.tyre_w / 2, 2 * r) for c in (0.0, -v.wheelbase)]
    return any(((x > x0) & (x < x1) & (np.abs(y) > y0) & (np.abs(y) < y1) & (z < z1 - .005)).any() for x0, x1, y0, y1, z1 in blocks)


def boxes(P) -> list:
    """The turntable as blocks: the hoods, and what stands over them."""
    s = P.s
    xs, W = [P.x(q[0]) for q in s.hood], P.y(max(q[1] for q in s.plan))
    out = [(min(xs), max(xs), W, max(P.z(q[1]) for q in s.hood))]
    if s.mast:
        out.append((P.x(s.mast[0]), P.x(s.mast[1]), s.w / 2 + .06, P.z(s.pivot[1]) + .1))
    return out


def steering(v) -> list:
    """What turns beside the narrow one's steered wheels; the others' cylinder, rods and hubs come from the frame (``link_of``)."""
    if LOOKS[v.look].axles != "narrow":
        return []
    d = round(half_track(v) - narrow_half(v) + .015, 3)
    return [Put("lift_steer_plate", {"long": d, "tyre_r": v.tyre_r, "tyre_w": v.tyre_w}, f"knuckle_{mark}{e}", (x, s * half_track(v), round(v.tyre_r * .985, 4)), "axle", (1, s))
            for x, mark, on in ((0.0, "f", steered(v)[0]), (-v.wheelbase, "r", steered(v)[1])) if on for s, e in ((1, "l"), (-1, "r"))]


RUN_ASKS = ("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "steer")
TURNS = {"rear": 34.0, "front": 34.0, "all": 32.0, "crab": 28.0}
MODULES = (
    Body("lift_house", "Turntable with its hoods", house, asks=("look", "ring", "arm", "wheelbase", "width", "top"), base="lift_chassis", budget=(90000, 20000, 1000)),
    Shape("lift_chassis", "Chassis", chassis, asks=("look", "ring", "wheelbase", "width", "top", "tyre_r", "tyre_w", "clear", "steer", "run"), budget=(26000, 7000, 420)),
    Run("lift_four", "Four wheels", None, asks=RUN_ASKS, wheels=rows, wheel="lift_wheel", steers=("rear", "front", "all", "crab"), angle=TURNS, beam=False),
    Run("lift_wide", "Four wheels, axles slid out", None, asks=RUN_ASKS, wheels=lambda v: rows(v, OUT), wheel="lift_wheel", steers=("rear", "front", "all", "crab"), angle=TURNS, beam=False),
    Shape("lift_wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "tyre", "driven", "look")),
    Shape("lift_steer_plate", "Steering plate", steer_plate, asks=("long", "tyre_r", "tyre_w")),
    Shape("lift_boom", "Boom section", boom, version=2, asks=("long", "high", "wide", "thick", "part", "back", "drop", "sizes", "ahead", "up", "scale", "look", "count"), budget=(16000, 2600, 420)),
    Shape("lift_level", "Level head", level, asks=("long", "high", "drop", "scale", "back", "up")), Shape("lift_jib", "Jib", jib, asks=("long", "scale")), Shape("lift_jib_links", "Jib's link bars", jib_links, asks=("long", "scale"), budget=(4000, 700, 90)),
    Shape("lift_head", "Basket's head", head, asks=("scale", "count", "up")), Shape("lift_basket", "Basket", platform, asks=("wide", "long", "ahead", "up", "scale", "count", "high", "look"), budget=(26000, 5200, 900)))
