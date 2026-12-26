"""What the van designs share (task 0836e1, no Blender): the body from its measured lines, pressings, glass, doors, the back, the cab
inside, mirrors, wheels, underside. The face, the lamps and the proportions are each design's own (``designs/van_*.py``).

``Body`` holds a van's numbers: the side view as drawn (the top edge along the length), the half width along the length and over the
height, the front and the back as lines over the height. ``Body.skin()`` makes a surface that goes THROUGH those points, so a line read
from a real one's drawing comes out where it was read. Vehicle coordinates: x forward from the front axle, y left, z up, metres.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ..lamps import mirrored
from . import wheels
from .kit import *  # noqa: F401,F403
from .kit import LEVEL, Part, m3
from .parts import *  # noqa: F401,F403
from .parts import Lamp


def lerp(x, pts):
    """The value at ``x`` of a line of (x, value) points, in any order."""
    p = sorted(pts)
    return float(np.interp(x, [q[0] for q in p], [q[1] for q in p]))


@dataclass
class Body:
    wb: float                                                # wheelbase
    r: float                                                 # the tyre's radius
    tyre: tuple                                              # its width, the rim's radius
    track: float                                             # the middle of the left wheel
    xs: list                                                 # where the cage has a ring, back to front, without the two ends
    top: list                                                # (x, z) the upper edge of the side: roof edge, pillar, bonnet edge
    crown: list                                              # (x, how far the middle stands above it)
    bow: list                                                # (x, how far the middle stands ahead of it)
    plan: list                                               # (x, half width)
    section: list                                            # (z, share of the half width)
    front: list                                              # (z, x) the nose's middle
    sweep: tuple                                             # how far its corner lies back, the power
    rear: list                                               # (z, x) the back's middle
    rear_sweep: tuple = (.05, 4)
    bottom: list = field(default_factory=lambda: [(0, .28)])  # (x, z) the lower edge
    rows: tuple = (.12, .36, .68, 1.0)                       # shares from the lower edge up to ``belt``
    up: tuple = (.18, .5, .8, .95, 1.0)                      # shares from there to the upper edge
    across: tuple = (0, .42, .76, .94, 1.0)
    belt: float = 1.02
    arch: float = .42
    sill: float = .40                                        # the doors' lower edge
    pull: float = .85                                        # how near the surface comes to the points (1 = through them; a corner may swell)
    relief: "Relief" = None

    @property
    def rx(self):
        return -self.wb

    @property
    def az(self):
        return self.r * .97

    def half(self, x, z):
        return lerp(x, self.plan) * lerp(z, self.section)

    def cage(self):
        ends = [min(q[1] for q in self.rear) + .10, max(q[1] for q in self.front) - self.sweep[0] - .02]
        X = [ends[0]] + [x for x in self.xs if ends[0] + .03 < x < ends[1] - .03] + [ends[1]]
        J = [-f for f in self.across[::-1]][:-1] + list(self.across)
        n = len(self.rows) + 1

        def pos(i, j, k):
            x, f = X[i], J[j]
            a = abs(f)
            if 0 < i < len(X) - 1:                              # a ring near an end that leans keeps clear of it
                zz = lerp(x, self.bottom) + (lerp(x, self.top) - lerp(x, self.bottom)) * (.8 * (k / n) if k < n else .8 + .2 * self.up[k - n])
                x = max(x, lerp(zz, self.rear) + self.rear_sweep[0] * a ** self.rear_sweep[1] + .05 * i)
                x = min(x, lerp(zz, self.front) - self.sweep[0] * a ** self.sweep[1] - .05 * (len(X) - 1 - i))
            zt, zb = lerp(x, self.top), lerp(x, self.bottom)
            belt = min(self.belt, zb + (zt - zb) * .80)
            s = 0.0 if k == 0 else self.rows[k - 1] if k < n else 1.0
            z = zb + (belt - zb) * s
            if k >= n:
                z = belt + (zt - belt) * self.up[k - n]
            y = f * self.half(x, z)
            if i == len(X) - 1:
                x = lerp(z, self.front) - self.sweep[0] * a ** self.sweep[1]
            elif i == 0:
                x = lerp(z, self.rear) + self.rear_sweep[0] * a ** self.rear_sweep[1]
            if k == n + len(self.up) - 1:
                z += lerp(x, self.crown) * (1 - a ** 2.4)
                if 0 < i < len(X) - 1:
                    x += lerp(x, self.bow) * (1 - a ** 2.2)
            return x, y, z
        return box_cage(len(X), len(J), n + len(self.up), pos)

    def skin(self, near=True):
        """The smooth surface through the cage's points (nearly: ``pull`` of the way at each step, so that no corner swells)."""
        V, F, _ = self.cage()
        C = V.copy()
        for _i in range(5):
            C = C + self.pull * (V - smooth(C, F, 2)[0][:len(V)])
        rel = self.relief
        return Skin(C, F, solid=3 if near else 2, master=4, tol=.003 if near else .008, height=rel.height if near and rel else None,
                    scores=rel.scores() if near and rel else (), keep=.60 if near else .4, lips=near)


# ------------------------------------------------------------------------------------------------- pressings
class Relief:
    """Shallow shapes on the skin. ``side`` fields and lines count for both sides."""

    def __init__(self):
        self.make = []
        self.cuts = []

    def field(self, x0, z0, x1, z1, r=.08, depth=.009, w=.03):
        """A field pressed into the side (a negative depth stands out)."""
        self.make.append(lambda P, side: np.where(side, -depth * smoothstep(-rect_sd(P[:, 0], P[:, 2], x0, z0, x1, z1, r) / w), 0))
        for off in (0, -w / 3, -2 * w / 3, -w):
            self.cuts += [(rect(x0, z0, x1, z1, r, 5), SIDE, .55, 1.3, off), (rect(x0, z0, x1, z1, r, 5), SIDE, -1.3, -.55, off)]
        return self

    def line(self, z, high=.007, w=.045, fade=.45, x=(-9, 9), slope=0.0, soft=.5, sharp=True):
        """An edge along the side at height ``z`` (at x = 0, rising by ``slope``): the metal below it stands out and fades down."""
        def h(P, side):
            d = z + slope * P[:, 0] - P[:, 2]
            ends = smoothstep((P[:, 0] - x[0]) / soft) * smoothstep((x[1] - P[:, 0]) / soft)
            return np.where(side, high * smoothstep(d / w) * smoothstep(1 - (d - w) / fade) * ends, 0)
        self.make.append(h)
        if sharp:
            a, b = max(x[0], -5.4), min(x[1], 1.0)
            for q in (0, w / 3, 2 * w / 3, w):
                o = np.array([(a, z + slope * a - q - 1.5), (b, z + slope * b - q - 1.5), (b, z + slope * b - q), (a, z + slope * a - q)])
                self.cuts.append((o, SIDE, -1.3, 1.3, 0))
        return self

    def flare(self, xs, az, r, wide=.10, high=.014):
        """The metal round a wheel stands out."""
        for x in xs:
            def h(P, side, x=x):
                d = np.hypot(P[:, 0] - x, P[:, 2] - az) - r
                return np.where(side & (P[:, 2] > az - .16), high * (1 - smoothstep((d - wide * .55) / (wide * .45))), 0)
            self.make.append(h)
            for q in (.55, .7, .85, 1.0):
                self.cuts.append((circle(x, az, r + wide * q, 40), SIDE, -1.3, 1.3, 0))
        return self

    def ribs(self, ys, x0, x1, z, w=.045, high=.010):
        """Long ribs on the roof."""
        for y in ys:
            self.make.append(lambda P, side, y=y: np.where(P[:, 2] > z, high * smoothstep(-rect_sd(P[:, 0], P[:, 1], x0, y - w, x1, y + w, w * .98) / (w / 2)), 0))
            for off in (0, -w / 4, -w / 2):
                self.cuts.append((rect(x0, y - w, x1, y + w, w * .98, 4), TOP, z, z + .6, off))
        return self

    def on_top(self, outline_fn):
        """Any other height: ``fn(P)`` -> metres (the bonnet's lines)."""
        self.make.append(lambda P, side: outline_fn(P))
        return self

    def height(self, P):
        side = np.abs(P[:, 1]) > .55
        h = np.zeros(len(P))
        for f in self.make:
            h = h + f(P, side)
        return h

    def scores(self):
        return [cutter(o, frame, a, b)(off) for o, frame, a, b, off in self.cuts]


# ------------------------------------------------------------------------------------------------- cutting
SIDES = (SIDE, .45, 1.3)


def arch_line(x, az, r, down=0.0):
    a = np.radians(np.linspace(0, 180, 40))
    return np.concatenate([np.stack([x + r * np.cos(a), az + r * np.sin(a)], 1), [(x - r, down), (x + r, down)]])


def both2(outline, w0, w1):
    one = cutter(outline, FRONT, w0, w1)
    return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])


def wrap(front, side, w0, w1):
    """A lamp round the front corner: what lies inside ``front`` (seen from ahead, y > 0) and inside ``side`` (seen from the side)."""
    a, b = both2(front, w0, w1), both(side, SIDE, .3, 1.3)
    return lambda off=0.0: a(off) ^ b(off)


def mirrored_cut(outline, frame, w0, w1):
    """The same outline once more at -u (two rear doors, two windows), as two cutters."""
    o = np.asarray(outline, float)
    return cutter(o, frame, w0, w1), cutter((o * [-1, 1])[::-1], frame, w0, w1)


def opening(S, outline, name, depth=.05, frame="gloss", mat="dark"):
    """The dark box behind a cut-out in the front, and the bead round it."""
    out = [lamp_well(S, name, outline, 1, depth, mat, inset=0, back=.98)]
    if frame:
        out.append(frame_of(S, outline, frame, name + " FRAME"))
    return out


def well(S, outline, depth=.10, name="HEAD LAMP", ymax=.92, **kw):
    """The inside of a lamp that wraps round the corner: its outline only as far out as the front reaches."""
    o = np.asarray(max((cross(outline) ^ cross(rect(-ymax, 0, ymax, 3, 0))).to_polygons(), key=len))
    return lamp_well(S, name, o, 1, depth, **kw)


def lamps_round(S, L, lamps, items):
    """Round lamps with a bowl: (name, kind, y, z, radius, how deep behind the skin, a lens?)."""
    for nm, kind, y, z, rr, back, lens in items:
        c, _n = on_front(S, y, z, back)
        turn = kind == "indicator"
        L += bowl("INDICATOR" if turn else "FOG LAMP" if kind == "front_fog" else "HEAD LAMP", nm, c, rr, .045 if lens else .035, 1, lens)
        lamps.append(round_lamp(nm, kind, c, rr, function="left" if turn else ""))


def lamp_block(S, L, lamps, nm, kind, y, z, size, back=.03, mat="lens_white", r=.004):
    """A small square lamp behind the cover."""
    c, _n = on_front(S, y, z, back)
    p, q = lamp_box("INDICATOR" if kind == "indicator" else "POSITION LAMP", nm, kind, size, c, (1, 0, 0), r, mat, function="left" if kind == "indicator" else "")
    L.append(p), lamps.append(q)


def back_things(S, m, reflect, fog, stop, long=.17):
    """Red reflectors on both sides, one rear fog lamp, the high stop lamp: each (y, z)."""
    out = m.parts
    for s in (1, -1):
        P, N = back_line(S, [(s * reflect[0], reflect[1])])
        p, q = lamp_box("REAR REFLECTOR", "reflex.L" if s > 0 else "reflex.R", "reflector_red", (.014, long, .035), P[0] + N[0] * .010, (-1, 0, 0))
        out.append(p), m.lamps.append(q)
    P, N = back_line(S, [fog])
    p, q = lamp_box("REAR FOG LAMP", "rear_fog", "rear_fog", (.014, .12, .04), P[0] + N[0] * .010, (-1, 0, 0))
    out.append(p), m.lamps.append(q)
    if stop:
        P, N = back_line(S, [stop])
        p, q = lamp_box("STOP LAMP", "stop_high", "stop", (.03, .26, .02), P[0], (-1, 0, 0), .006)
        out.append(p), m.lamps.append(q)


def back_handle(S, y, z, size=(.05, .16, .03), mat="black"):
    P, N = back_line(S, [(y, z)])
    return dress(S, "DOOR HANDLE", mat, P[0] + N[0] * .010, N[0], size, .012)


def sensors(S, at, mat="body"):
    out = []
    for y, z in at:
        P, N = front_line(S, [(y, z)])
        out.append(dress(S, "PARK SENSOR", mat, P[0] + N[0] * .002, N[0], (.020, .020, .004), .002))
    return out


def bonnet_cowl(S, x0, ye, z_bonnet, z_cowl, wide=.085, back=(.035, .24), nose=.70, r=.0022, cowl="black"):
    """The bonnet's edge from above and the black strip between it and the screen: ``x0`` = the screen's foot in the middle, ``ye`` = the
    bonnet's half width there, ``back`` = how far the lines run back at y = .45 and at the end."""
    f = x0 + wide + .012
    S.cut("BONNET", cutter(rounded([(f - back[1] * .48, -ye), (f - back[0], -.45), (f, 0), (f - back[0], .45), (f - back[1] * .48, ye), (1.4, nose), (1.4, -nose)],
                                   [.04, 0, 0, 0, .04, 0, 0], 6), TOP, z_bonnet, 2.0), "body", gap=.005, r=r, depth=.016)
    e = ye + .07
    S.cut("COWL", cutter(rounded([(x0 - back[1], -e), (x0 - back[0], -.45), (x0, 0), (x0 - back[0], .45), (x0 - back[1], e), (x0 + wide - back[1] * .5, e - .04),
                                  (x0 + wide - back[0], .45), (x0 + wide, 0), (x0 + wide - back[0], -.45), (x0 + wide - back[1] * .5, -(e - .04))],
                                 [.02, 0, 0, 0, .02, .02, 0, 0, 0, .02], 4), TOP, z_cowl, 2.0), cowl, gap=.004, r=.002, depth=.012, lift=-.004)


def side_doors(S, door, slide, rail, flap=None, r=.0022):
    """Both front doors, the sliding door on the right with its rail, the fuel flap on the left. ``slide`` = its outline."""
    S.cut("FRONT DOOR", both(door, *SIDES), "body", gap=.005, r=r, depth=.016)
    S.cut("SLIDING DOOR", cutter(slide, SIDE, -1.3, -.45), "body", gap=.005, r=r, depth=.016)
    S.cut("DOOR RAIL", cutter(rail, SIDE, -1.3, -.45), "dark", gap=.003, r=.002, depth=.012, lift=-.010)
    if flap is not None:
        S.cut("FUEL FLAP", cutter(flap, *SIDES), "body", gap=.004, r=.002, depth=.012)


def door_with_arch(b, pts, radii, a0, a1, away=.075):
    """A front door's outline: ``pts`` from its front edge up, back and down to the sill, then round the wheel arch from angle a1 to a0."""
    ra = b.arch + away
    a = np.radians(np.linspace(a1, a0, max(4, int(abs(a1 - a0) / 5))))
    return np.concatenate([rounded(pts, radii, 6), np.stack([ra * np.cos(a), b.az + ra * np.sin(a)], 1)])


def cut_by_arch(b, outline, away=.06):
    """An outline less the rear wheel arch."""
    return np.asarray(max((cross(outline) - cross(arch_line(b.rx, b.az, b.arch + away))).to_polygons(), key=len))


def rear_pair(S, half, back, glass=None, edge=.03, r=.0022):
    """Two rear doors from the left one's outline (y > 0), a pane in each."""
    if glass is not None:
        for s in (1, -1):
            g = np.asarray(glass) * [s, 1]
            pane(S, "REAR GLASS", g if s > 0 else g[::-1], FRONT, *back, edge=edge, two=False, lift=-.002)
    for c in mirrored_cut(half, FRONT, *back):
        S.cut("REAR DOOR", c, "body", gap=.005, r=r, depth=.016)


def arches(S, b: Body, trim=0.0, mat="black", lift=.009, xs=None):
    """The openings, and round them a flared trim ``trim`` wide."""
    for x in xs or (0, b.rx):
        S.cut("ARCH", both(arch_line(x, b.az, b.arch), *SIDES), "body", gap=0, keep=False, lip=False)
    if trim:
        for x in xs or (0, b.rx):
            S.cut("ARCH TRIM", both(arch_line(x, b.az, b.arch + trim), *SIDES), mat, gap=.002, r=.004, depth=.02, lift=lift)


def pane(S, name, outline, frame, w0, w1, edge=.035, two=True, lift=-.003, mat="pane"):
    """Glass with a black printed rim ``edge`` wide. ``two``: the same on the other side."""
    mk = (both2(outline, w0, w1) if frame is FRONT else both(outline, frame, w0, w1)) if two else cutter(outline, frame, w0, w1)
    inner = inset_loop(outline, edge)
    mi = (both2(inner, w0, w1) if frame is FRONT else both(inner, frame, w0, w1)) if two else cutter(inner, frame, w0, w1)
    S.cut(name, mi, mat, gap=0, lip=False, lift=lift)
    S.cut(name + " EDGE", mk, "frit", gap=.005, r=.0012, depth=.004, lift=lift)
    S.windows.append(mk(.004) if edge < .02 else mi(.012))


def door_round_arch(b: Body, front, rest, angles=(116, 172), away=.075):
    """A front door whose lower front corner follows the wheel arch: ``front`` = points down the front edge, ``rest`` = the others back
    and round, up to the sill's front end."""
    ra = b.arch + away
    a = np.radians(np.linspace(angles[0], angles[1], 12))
    ring = [(ra * math.cos(t), b.az + ra * math.sin(t)) for t in a[::-1]]
    return front, rest, ring


def tail_lamps(S, m, outline, segs, w0, w1, rim="gloss", rim_gap=.004):
    """Rear lamps round the corner: ``outline`` = the left one seen from behind (y > 0), ``segs`` = [(name, lamp kind, stem, material,
    z0, z1)] from below."""
    tcut = both2(outline, w0, w1)
    lo, hi = np.asarray(outline).min(0), np.asarray(outline).max(0)
    for nm, kind, stem, mat, z0, z1 in segs:
        o = np.array([(lo[0] - .02, z0), (hi[0] + .1, z0), (hi[0] + .1, z1), (lo[0] - .02, z1)])
        cs = cross(o) ^ cross(outline).offset(-.012, m3.JoinType.Round, 2.0, 24)
        S.cut(nm, both2(np.asarray(max(cs.to_polygons(), key=len)), w0, w1), mat, gap=.0015, r=.0015, depth=.01, lift=.003)
    S.cut("TAIL LAMP RIM", tcut, rim, gap=rim_gap, r=.002, depth=.01)
    return segs


def tail_lamps_on(parts, m, segs):
    """Say which lamp each cut piece is (after ``S.rest``)."""
    for nm, kind, stem, _mat, _a, _b in segs:
        fn = ("left", "right") if kind == "indicator" else ("", "")
        parts[:], more = lamp_pair(parts, (nm,), kind, stem, "face", (-1, 0, 0), fn)
        m.lamps += more


# ------------------------------------------------------------------------------------------------- the front's pieces
def slats(S, outline, zs, mat="gloss", back=.012, section=None, n=15, name="GRILLE SLAT", edge=.012):
    """Bars across an opening that follow the front."""
    near = LEVEL[0] == "near"
    sec = section or [(-.018, -.0065), (.002, -.0085), (.006, -.003), (.006, .003), (.002, .0085), (-.018, .0065)]
    ins, out = cross(inset_loop(outline, edge)), []
    for z in zs:
        hit = (ins ^ cross(rect(-1.2, z - .001, 1.2, z + .001, 0))).to_polygons()
        for poly in hit:
            y0, y1 = np.asarray(poly)[:, 0].min(), np.asarray(poly)[:, 0].max()
            if y1 - y0 < .03:
                continue
            P, N = front_line(S, [(y, z) for y in np.linspace(y0, y1, n if near else 3)])
            if len(P) > 1:
                out.append(bar(name, mat, P - N * back, sec, N))
    return out


def fins(S, outline, ys, mat="gloss", back=.014, wide=.007, deep=.022, name="GRILLE SLAT", edge=.010):
    """Upright bars across an opening."""
    near = LEVEL[0] == "near"
    ins, out = cross(inset_loop(outline, edge)), []
    for y in ys if near else list(ys)[::3]:
        for poly in (ins ^ cross(rect(y - .001, 0, y + .001, 2, 0))).to_polygons():
            z0, z1 = np.asarray(poly)[:, 1].min(), np.asarray(poly)[:, 1].max()
            if z1 - z0 < .02:
                continue
            P, N = front_line(S, [(y, z) for z in np.linspace(z0, z1, 4 if near else 2)])
            if len(P) > 1:
                out.append(bar(name, mat, P - N * back, [(-deep, -wide / 2), (0, -wide / 2), (.002, 0), (0, wide / 2), (-deep, wide / 2)], N))
    return out


def frame_of(S, outline, mat="gloss", name="GRILLE FRAME", inset=-.001, section=None, n=72, look=1):
    """A bead round an opening."""
    near = LEVEL[0] == "near"
    P, N = (front_line if look > 0 else back_line)(S, resample(inset_loop(outline, inset), n if near else 20))
    return bar(name, mat, P, section or [(-.012, -.006), (.004, -.006), (.006, 0), (.002, .010), (-.012, .012)], N, closed=True)


def side_frame(S, outline, mat="black", name="WINDOW SEAL", inset=0.0, section=None, n=60):
    """A bead round an opening in the side, on both sides."""
    near = LEVEL[0] == "near"
    P, N = side_line(S, resample(inset_loop(outline, inset), n if near else 16))
    p = bar(name, mat, P, section or [(-.008, -.005), (.003, -.005), (.005, 0), (.003, .005), (-.008, .005)], N, closed=True)
    return [p, p.mirrored()]


def led(name, lamp, c, w, h, depth=.05, look=1, r=.008):
    """A square projector: a bright frame, a thick lens, its light behind. ``c`` = the middle of its front."""
    c = np.asarray(c, float)
    if LEVEL[0] == "light":
        return [tagged(rbox(name + " REFLECTOR", "reflector", (.006, w, h), c, 0, 0), lamp, "face")]
    out = [plate(name + " RING", "chrome", rect(-w / 2 - .006, -h / 2 - .006, w / 2 + .006, h / 2 + .006, r + .004, 3), FRONT, -depth, 0, .002,
                 holes=[rect(-w / 2, -h / 2, w / 2, h / 2, r, 3)]).moved(t=c),
           tagged(rbox(name + " LENS", "lens_glass", (.022, w * .98, h * .98), c - [look * .012, 0, 0], .008, 2), lamp, "lens"),
           tagged(rbox(name + " SOURCE", "white_lamp", (.004, w * .8, h * .8), c - [look * .034, 0, 0], .001, 1), lamp, "source"),
           tagged(rbox(name + " REFLECTOR", "bezel", (.01, w * 1.05, h * 1.05), c - [look * (depth - .004), 0, 0], .002, 1), lamp, "reflector")]
    return out


def on_front(S, y, z, back=0.0):
    P, N = front_line(S, [(y, z)])
    return P[0] - np.array([back, 0, 0]), N[0]


def guide(S, name, lamp, yz, r=.007, back=.016, look=1, kind="daytime", **kw):
    """A light guide just under the cover along points -> (part, lamp)."""
    near = LEVEL[0] == "near"
    g = tagged(light_bar(S, name, yz if near else yz[::2] if len(yz) > 3 else yz, r if near else r * 1.4, back if near else .006, look=look), lamp, "source" if near else "face")
    return g, lamp_over(lamp, kind, [g], (look, 0, 0), **kw)


def plate_front(S, z, out=.012):
    P, N = front_line(S, [(0, z)])
    return number_plate(P[0] + N[0] * out, N[0])


def plate_rear(S, m, y, z, out=.004, lamp_z=.085):
    P, N = back_line(S, [(y, z)])
    got = number_plate(P[0] + N[0] * out, N[0])
    P, N = back_line(S, [(y, z + lamp_z)])
    got.append(rbox("PLATE LAMP", "black", (.03, .56, .035), P[0] + N[0] * .012, .01, 2))
    if LEVEL[0] == "near":
        p, q = lamp_box("PLATE LAMP", "plate", "plate", (.014, .10, .006), P[0] + N[0] * .016 + [0, 0, -.018], (0, 0, -1), .002, "white_lamp")
        got.append(p), m.lamps.append(q)
    return got


# ------------------------------------------------------------------------------------------------- hardware
def handle(S, x, z, side, mat="black", long=.17):
    """A door handle with a hand's room behind it, in its pocket."""
    d = long * .41
    P, N = side_line(S, [(x, z), (x - d, z), (x + d, z)], 3 * side)
    h = [bar("DOOR HANDLE", mat, [P[1] + N[1] * .004, P[1] * .7 + P[0] * .3 + N[0] * .030, P[0] * .5 + P[1] * .5 + N[0] * .036, P[0] + N[0] * .038,
                                  P[0] * .5 + P[2] * .5 + N[0] * .036, P[2] * .7 + P[0] * .3 + N[0] * .030, P[2] + N[2] * .004],
             [(-.007, -.014), (.005, -.014), (.008, -.006), (.008, .006), (.005, .014), (-.007, .014)], N[0])]
    if LEVEL[0] == "near":
        h.append(dress(S, "HANDLE POCKET", "gloss" if mat == "black" else mat, P[0] - N[0] * .002, N[0], (long * .8, .046, .006), .003))
    return h


def mirrors(m, at, size, arm, mat="black", near=True, turn=True, paint=None):
    """A mirror on each side: ``at`` = the head's inner middle, ``size`` = height, width, depth, ``arm`` = points from the door to it."""
    h, w, d = size
    M = [p.moved(t=at) for p in mirror_head(h, w, d, mat, near, paint if near else None)]
    M.append(bar("MIRROR ARM", "black", arm, rounded([(-.045, -.022), (.045, -.022), (.045, .022), (-.045, .022)], .018, 3), [0, 0, 1.0]))
    out = list(M)
    if turn:
        p, q = lamp_box("MIRROR INDICATOR", "turn_mirror.L", "indicator", (.006, w * .5, .018), (at[0] + d * .60, at[1] + w * .52, at[2] + h * (.12 if h < .3 else -.15)), (1, 0, 0), .003, "reflex_amber", function="left")
        out.append(p)
        m.lamps += [q, mirrored(q)]
    return out + [p.mirrored() for p in out]


def mirror_head(h, w, d, mat="black", near=True, paint=None):
    """A rounder head than ``parts.mirror``: domed ahead, its glass set into a rim behind (looks along -x; the arm side is y = 0).
    ``paint``: the cap in that material over a black foot."""
    ys = zs = [0, .10, .32, .68, .90, 1]
    xs = [0, .12, .55, .88, 1]

    def pos(i, j, k):
        x, y, z = xs[i], ys[j] - .5, zs[k] - .5
        b = 1 - .42 * x ** 3
        return d * (x - .35) * (1 - .9 * (y * y + z * z) * x), w * (.5 + y * b), h * z * b
    V, F, _ = box_cage(5, 6, 6, pos)
    V, F = smooth(V, F, 2 if near else 1)
    T = tris(F)
    whole = Part("MIRROR", mat, V, T, vertex_normals(V, T))
    out = [whole]
    if paint:                                                 # cut along a level line, so that the edge is straight
        M = manifold(whole)
        foot = prism(cross(rect(-1, -1, 1, -h * .27, 0)), SIDE, -1, 1)
        rim = prism(cross(rect(-1, -1, -d * .16, 1, 0)), SIDE, -1, 1)
        out = [solid("MIRROR", paint, M - foot - rim, 50), solid("MIRROR", mat, M ^ (foot + rim), 50)]
    out = [thinned(p, .32 if near else .30) for p in out]
    x0 = V[:, 0].min()
    for z0, z1 in ((-.27, .41), (-.41, -.31)) if h > .26 else ((-.40, .40),):
        o = rounded([(w * .09, h * z0), (w * .91, h * z0), (w * .91, h * z1), (w * .09, h * z1)], .025 if z1 - z0 > .3 else .010, 4)
        out.append(plate("MIRROR GLASS", "mirror", o, FRONT, x0 - .001, x0 + .004))
    return out


def replace_mat(p, mat):
    from dataclasses import replace
    return replace(p, mat=mat)


def hinge(S, ps, mat="body", size=(.05, .06, .075), look=-1):
    out = []
    for y, z in ps:
        P, N = back_line(S, [(y, z)])
        if len(P):
            out.append(rbox("HINGE", mat, size, P[0] + [-.006, 0, 0], .012, 1))
    return out


# ------------------------------------------------------------------------------------------------- inside
def inside(S, b: Body, cab_back, floor, dash, seats, wheel, roof, liner=1.62):
    """What shows through the glass: a lighter roof lining, door linings, floor, dash, seats, steering wheel, the wall behind them.

    ``cab_back`` = x of that wall, ``dash`` = (x, z) of its upper rear edge, ``seats`` = (x, [y, …]), ``wheel`` = (x, y, z, lean),
    ``roof`` = the height the wall reaches."""
    C = S.coarse(.012 if S.lips else .05)
    M = C.solid
    for w in S.windows:
        M = M - w
    for x in (0, b.rx):
        M = M - both(arch_line(x, b.az, b.arch - .002), *SIDES)()
    for w in S.open:
        M = M - w
    out = []
    cut = cutter(rect(-9, liner, 9, 9, 0), SIDE, -2, 2)(0)
    for piece_, mat in ((M ^ cut, "headliner"), (M - cut, "van_trim")):
        V, T = C.surface(piece_)
        if len(T):
            N = S.normals(V)
            out.append(Part("INNER SHELL", mat, V - N * .028, T, N))
    y = b.half(cab_back, 1.0) - .05
    zs = np.linspace(floor, roof, 7)
    o = np.array([(b.half(cab_back, z) - .05, z) for z in zs] + [(-(b.half(cab_back, z) - .05), z) for z in zs[::-1]])
    out.append(plate("BULKHEAD", "headliner", o, FRONT, cab_back - .015, cab_back + .015))
    front = lerp(floor + .2, b.front) - .35
    out.append(rbox("FLOOR", "interior", (front - cab_back, 2 * y, .03), ((front + cab_back) / 2, 0, floor), .005, 1))
    f = max(q[1] for q in b.front)
    out.append(rbox("ENGINE BAY", "dark", (.30, 2 * y - .55, .55), (f - .52, 0, b.az + .32), .03, 1))
    out += dashboard(b, dash, wheel)
    for k, yy in enumerate(seats[1]):
        out += [replace_mat(p, "cloth") if p.mat == "seat" else p for p in (q.moved(t=(seats[0], yy, floor + .02)) for q in seat(w=.50 if k == 0 else .42))]
    x, yy, z, lean = wheel
    c, s = math.cos(-lean), math.sin(-lean)
    out += [p.moved([[c, 0, s], [0, 1, 0], [-s, 0, c]], (x, yy, z)) for p in steering(.19)]
    out.append(tube("STEERING COLUMN", "dark", [(x + .03, yy, z - .03), (x + .28, yy, z - .24)], .035, 8))
    return out


def dashboard(b, dash, wheel):
    x, z, *more = dash                                       # a third number: how deep it is
    d = more[0] if more else .62
    y = b.half(x, z) - .045
    out = []

    def bend(V):
        V = V.copy()
        V[:, 0] += .10 * (1 - (V[:, 1] / y) ** 2) * (V[:, 0] > 0)
        return V
    out.append(rbox("DASHBOARD", "van_trim", (d, 2 * y, .16), (x + d / 2 - .07, 0, z - .08), .05, 3, taper=bend))
    out.append(rbox("DASHBOARD", "van_trim", (d * .55, 2 * y * .98, .26), (x + d / 2 - .07, 0, z - .27), .05, 3))
    out.append(rbox("INSTRUMENTS", "dark", (.20, .40, .11), (x + .10, wheel[1], z + .035), .04, 2))
    out.append(rbox("INSTRUMENTS", "gloss", (.03, .27, .16), (x + .02, 0, z + .01), .012, 2))
    out.append(rbox("CONSOLE", "dark", (.16, .30, .30), (x + .06, 0, z - .26), .04, 2))
    return out


# ------------------------------------------------------------------------------------------------- below, and wheels
def underside(b: Body, near, width, tank=True):
    """The dark floor, axles, exhaust: seen below the sill and in the wheel arches."""
    f, r = max(q[1] for q in b.front), min(q[1] for q in b.rear)
    z = lerp(-b.wb / 2, b.bottom) + .05
    a = b.arch
    out = [rbox("UNDERSIDE", "dark", (f - r - .45, width * 1.10, .02), ((f + r) / 2, 0, z + .02), .004, 1),
           rbox("UNDERSIDE", "dark", (b.wb - 2 * a, 2 * width - .16, .02), (-b.wb / 2, 0, z), .004, 1),
           rbox("UNDERSIDE", "dark", (max(.05, f - a - .28), 2 * width - .34, .02), ((f + a - .24) / 2, 0, z), .004, 1),
           rbox("UNDERSIDE", "dark", (max(.05, b.rx - a - r - .10), 2 * width - .16, .02), ((b.rx - a + r + .08) / 2, 0, z), .004, 1),
           tube("REAR AXLE", "chassis", [(b.rx, -b.track + .12, b.az), (b.rx, b.track - .12, b.az)], .042, 10),
           tube("FRONT AXLE", "chassis", [(0, -b.track + .12, b.az - .06), (0, b.track - .12, b.az - .06)], .035, 8)]
    if near and tank:
        out.append(tube("EXHAUST", "steel", [(-.6, -.35, z - .06), (b.rx * .6, -.38, z - .06), (b.rx * .82, -.42, z - .02), (b.rx, -.45, z + .12),
                                             (b.rx - .4, -.50, z + .02), (r + .06, -.58, z - .04)], .028, 10, spline=4))
        out.append(rbox("SILENCER", "steel", (.55, .26, .14), (b.rx * .55, -.38, z - .05), .06, 3))
    for x in (0, b.rx):
        for s in (1, -1):
            q = wheels.fender_liner(x, b.az, b.arch + .004, width * .56, width - .045, n=28 if near else 10)
            out.append(q if s > 0 else q.mirrored())
        t = np.radians(np.linspace(-8, 188, 24 if near else 9))              # closed towards the middle: nobody looks through under the van
        o = np.stack([x + (b.arch + .02) * np.cos(t), b.az + (b.arch + .02) * np.sin(t)], 1)
        out += [plate("UNDERSIDE", "dark", o, SIDE, s * width * .56 - .004, s * width * .56 + .004) for s in (1, -1)]
    return out


def rim_of(kind, rim, w, near=True):
    """The wheel inside the tyre: ``steel`` (round holes), ``steel_old`` (small, a flat dark cap), ``steel_ovals`` (large oval holes, a wide dark cap), ``cover`` (a full plastic trim with
    seven openings), ``slots`` (long holes, a silver cap), ``aero`` (nearly closed, five dark wedges)."""
    b = w / 2 * .80
    n = 48 if near else 12
    out = [revolve("RIM", "grey" if kind == "steel_old" else "rim", [(rim + .010, b), (rim + .004, b + .003), (rim - .012, b - .012), (rim - .020, b - .034), (rim - .045, b - .055), (rim - .045, -b)], n, angle=45)]

    def disc(face, mat, holes, angle=50):
        f = revolve("RIM", mat, face, n, closed=True, angle=angle)
        if near and holes:
            M = manifold(f)
            for h in holes:
                M = M - prism(cross(h), SIDE, b - .16, b + .06)
            f = solid("RIM", mat, M, 40)
        return f

    def turned(o, k, count):
        c, s = math.cos(2 * math.pi * k / count), math.sin(2 * math.pi * k / count)
        return np.asarray(o) @ np.array([[c, s], [-s, c]])
    steel = [(rim - .036, b - .052), (rim - .052, b - .040), (rim - .078, b - .028), (rim - .098, b - .036), (.074, b - .062), (.056, b - .062),
             (.056, b - .068), (.074, b - .068), (rim - .098, b - .043), (rim - .078, b - .035), (rim - .056, b - .047), (rim - .042, b - .060)]
    cap = lambda r, z, mat: revolve("HUB CAP", mat, [(0, z + .012), (r * .55, z + .010), (r * .85, z + .002), (r, z - .016), (r + .002, z - .045)], 24 if near else 10)     # noqa: E731
    if kind == "steel":
        out.append(disc(steel, "rim", [circle(*(np.array([math.cos(a), math.sin(a)]) * (rim - .064)), .0135, 14) for a in np.arange(16) * 2 * math.pi / 16]))
        out.append(cap(.066, b - .036, "black"))
    elif kind == "slots":
        o = rounded([(rim - .078, -.032), (rim - .054, -.038), (rim - .054, .038), (rim - .078, .032)], .010, 3)
        out.append(disc(steel, "rim", [turned(o, k, 8) for k in range(8)]))
        out.append(cap(.085, b - .030, "alu"))
    elif kind == "steel_ovals":                                          # sixteen large oval holes, a wide flat cap
        dish = [(rim - .034, b - .046), (rim - .044, b - .034), (rim - .054, b - .031), (rim - .060, b - .041), (rim - .100, b - .033), (.086, b - .040), (.060, b - .042),
                (.060, b - .049), (.086, b - .047), (rim - .100, b - .040), (rim - .062, b - .048), (rim - .050, b - .039), (rim - .040, b - .054)]
        a = np.arange(16) * 2 * math.pi / 16
        o = np.stack([rim - .080 + .0155 * np.cos(a), .0125 * np.sin(a)], 1)
        out.append(disc(dish, "rim", [turned(o, k, 16) for k in range(16)]))
        out.append(revolve("HUB CAP", "black", [(0, b - .026), (.026, b - .026), (.030, b - .029), (.062, b - .029), (.074, b - .032), (.082, b - .046)], 32 if near else 10, angle=35))
    elif kind == "steel_old":
        dish = [(rim - .034, b - .042), (rim - .046, b - .030), (rim - .066, b - .024), (rim - .080, b - .028), (rim - .088, b - .038), (.06, b - .038), (.06, b - .045),
                (rim - .090, b - .045), (rim - .082, b - .035), (rim - .066, b - .031), (rim - .048, b - .037), (rim - .040, b - .050)]
        o = rounded([(rim - .066, -.016), (rim - .052, -.018), (rim - .052, .018), (rim - .066, .016)], .006, 3)
        out.append(disc(dish, "grey", [turned(o, k, 8) for k in range(8)]))
        out.append(revolve("HUB CAP", "black", [(0, b - .016), (.030, b - .016), (.034, b - .019), (.066, b - .019), (.078, b - .024), (.084, b - .040)], 28 if near else 10))
    elif kind == "cover":
        face = [(rim - .008, b - .004), (rim - .022, b + .004), (rim - .050, b + .001), (.07, b - .010), (.02, b - .010), (.02, b - .016), (.07, b - .016), (rim - .050, b - .006), (rim - .022, b - .004), (rim - .012, b - .012)]
        o = rounded([(.088, -.012), (rim - .034, -.046), (rim - .030, .0), (rim - .034, .046), (.088, .012)], [.008, .014, .02, .014, .008], 3)
        out.append(disc(face, "alu_paint", [turned(o, k, 7) for k in range(7)]))
        out.append(revolve("WHEEL BACK", "dark", [(0, b - .055), (rim - .04, b - .055)], n))
        out.append(cap(.036, b - .012, "alu_paint"))
    elif kind == "aero":
        face = [(rim - .004, b + .002), (rim - .020, b + .010), (rim - .060, b + .008), (.05, b - .004), (.02, b - .004), (.02, b - .012), (.05, b - .012), (rim - .060, b), (rim - .022, b + .002), (rim - .010, b - .008)]
        o = rounded([(.070, -.010), (rim - .036, -.070), (rim - .024, -.030), (rim - .040, -.006), (.085, .010)], [.006, .012, .010, .010, .006], 3)
        out.append(disc(face, "alu_paint", [turned(o, k, 5) for k in range(5)]))
        out.append(revolve("WHEEL BACK", "gloss", [(0, b - .014), (rim - .02, b - .014)], n))
        out.append(cap(.034, b - .006, "gloss"))
    if near and kind in ("steel", "slots", "steel_old", "steel_ovals"):
        if kind in ("steel", "slots"):                                             # (its cap covers them)
            out.append(wheels.ring_of(wheels.nut(.019, .016).moved(t=(0, b - .060, 0)), 5, .087, name="WHEEL BOLTS"))
        out.append(revolve("BRAKE DISC", "disc", [(.06, b - .085), (rim - .062, b - .085), (rim - .060, b - .087), (rim - .060, b - .108), (rim - .062, b - .110), (.06, b - .110)], 28, closed=True))
    elif not near:
        out.append(revolve("WHEEL BACK", "dark", [(0, b - .1), (rim - .04, b - .1)], n))
    return out


def wheels_on(b: Body, kind, near=True):
    w, rim = b.tyre
    got = [wheels.tyre(b.r, w, rim + .012, 32 if near else 12, near)] + rim_of(kind, rim, w, near)
    out = []
    for nm, x, s in (("wheel_fl", 0, 1), ("wheel_fr", 0, -1), ("wheel_rl", b.rx, 1), ("wheel_rr", b.rx, -1)):
        for p in got:
            q = p.moved(t=(x, b.track, b.az), node=nm)
            out.append(q if s > 0 else q.mirrored(node=nm))
    return out


def axles(b: Body, driven="rear"):
    return [Axle(0, b.track, b.r, b.tyre[0], {"L": "wheel_fl", "R": "wheel_fr"}, steered=True, driven=driven == "front"),
            Axle(b.rx, b.track, b.r, b.tyre[0], {"L": "wheel_rl", "R": "wheel_rr"}, driven=driven == "rear")]


def start(b: Body, level):
    """-> (skin, model): the skin with the lists its cutters fill."""
    near = level == "near"
    S = b.skin(near)
    S.windows, S.open = [], []
    return S, Model(S.parts, S)


def finish(S, m, b: Body, kind, driven="rear"):
    """The wheels on, the paint's zones, where a logo goes."""
    m.parts = S.parts + wheels_on(b, kind, LEVEL[0] == "near")
    m.axles = axles(b, driven)
    for p in m.parts:
        if p.name == "REAR DOOR":
            p.zone = 2
    return m
