"""The truck under a knuckle-boom crane (task 0807d): ladder frame, wheels, axles, cab, tanks, bed – every shape follows
from the crane's own numbers, so a truck of "Make a crane" (2.2 – 2.6 m wide, 0.4 – 0.7 m wheels, 2 – 4 axles) is right too.

mm, the crane's own coordinates: the truck drives towards -x, the slew axis is x = y = 0, z = 0 the ground. ``T`` holds the
places every piece shares; each function adds its parts to ``TRUCK.ASM``. Invented: no maker's shape, colour or sign.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K
from . import details as D
from . import truck_gear as GEAR

DARK = (0.09, 0.095, 0.10)
FRAME = (0.16, 0.17, 0.18)
ALU = (0.72, 0.73, 0.74)
PLANK = (0.36, 0.27, 0.19)
RED = (0.60, 0.05, 0.04)
RIM = (0.78, 0.79, 0.80)


@dataclass
class T:
    """The truck's places. ``boxes`` = the stabiliser boxes (their x's, beam width, height, middle z)."""
    front: float
    cab_len: float
    deck: float
    rear: float
    width: float
    wheel_r: float
    axles: list
    steered: int                   # front axles
    boxes: tuple
    base_half: float               # the crane base's half length along the truck
    bed_x0: float
    pad_top: float                 # the top of a stabiliser pad while driving
    pad_r: float
    light: bool = False
    moment: float = 50.0           # t·m: how much the truck carries (``truck_gear``)
    x0: float = 0.0                # the frame's front end
    half: float = 0.0              # the frame's half width (outside of its rails)
    dual: bool = True
    tyre_w: float = 0.0
    z_rail: float = 0.0            # the rails' lower edge
    pitch: float = field(default=0.0)          # from tyre to tyre of a twin wheel
    free: tuple | None = None      # (x, y): a free place on the bed's floor (``truck_gear.on_bed``)

    def __post_init__(self):
        r = self.wheel_r
        xs, bw, _bh, _bz = self.boxes
        self.x0 = min(self.front + 300.0, xs[0] - K.box_half(bw) - 60.0)       # under the front stabiliser box (0349)
        self.tyre_w, self.pitch = 0.56 * r, 0.62 * r
        self.half = min(430.0, self.width / 2 - self.tyre_w - self.pitch - 75.0)
        self.dual = self.half >= 330.0
        if not self.dual:                      # a narrow truck on big wheels: single wheels behind
            self.half = min(430.0, self.width / 2 - self.tyre_w - 75.0)
        self.z_rail = self.deck - 330.0

    def wheel_y(self, k: int) -> float:
        """The middle of axle k's outer tyre."""
        return self.width / 2 - self.tyre_w / 2 - 6.0

    def inner(self, k: int) -> float:
        """The inner side of axle k's (inner) tyre."""
        return self.wheel_y(k) - self.tyre_w / 2 - (self.pitch if self.twin(k) else 0.0)

    def twin(self, k: int) -> bool:
        return self.dual and k >= self.steered


# ---------------------------------------------------------------------------------------------------------------------
# frame

def _clear_of(xs, half: float, x: float) -> bool:
    return all(abs(x - b) > half for b in xs)


def frame(tr: Asm, t: T) -> None:
    """Two C-shaped rails with a box section on top (the crane's subframe), cross members, and the stabiliser boxes."""
    xs, bw, bh, bz = t.boxes
    h, zb, zt = t.half, t.z_rail, t.deck
    L = t.rear - 20.0 - t.x0
    pieces = []
    for s in (-1, 1):
        y0 = h - 85.0 if s > 0 else -h
        rail = g.box(t.x0, y0, zb, L, 85.0, zt - zb)
        if not t.light:                        # the C opens inwards; the subframe on top is a little narrower
            yi = h - 86.0 if s > 0 else -h + 12.0
            yo = h - 4.0 if s > 0 else -h - 1.0
            rail = g.cut(rail, g.box(t.x0 - 1, yi, zb + 12.0, L + 2, 74.0, zt - zb - 112.0),
                         g.box(t.x0 - 1, yo, zt - 92.0, L + 2, 5.0, 93.0))
        pieces.append(rail)
    cross = [t.x0 + 45.0, t.rear - 75.0]
    n = max(2, int(round((t.rear - t.base_half) / 1100.0)))
    cross += [t.base_half + (k + 0.5) * (t.rear - t.base_half - 200.0) / n for k in range(n)]
    cross += [-0.8 * t.base_half, 0.8 * t.base_half]
    for x in cross:
        if x < t.x0 + 60 or _clear_of(xs, K.box_half(bw) + 50.0, x):
            pieces.append(g.box(x - 35.0, -h + 6.0, zb + 40.0, 70.0, 2 * h - 12.0, 170.0))
    outers, holes = K.box_shapes(xs, bw, bh, bz, t.width)
    s = K.one(g.cut(g.fuse(*pieces, *outers), *holes))
    K.put(tr, Part("TRUCK CHASSIS", s, FRAME))


# ---------------------------------------------------------------------------------------------------------------------
# wheels and axles

def tyre(r: float, w: float, light: bool = False) -> Part:
    """A truck tyre about y, centred: round shoulders, grooves in the tread."""
    ri = 0.60 * r
    side = [(ri, 0.40 * w), (ri + 0.05 * r, 0.44 * w), (0.74 * r, 0.495 * w), (0.84 * r, 0.495 * w), (0.945 * r, 0.455 * w)]
    lower = [(q[0], -q[1]) for q in side]
    tread = []
    if not light:
        d, b = 0.022 * r, 0.026 * w
        for y in (-0.17 * w, 0.0, 0.17 * w):
            tread += [(r, y - b), (r - d, y - b), (r - d, y + b), (r, y + b)]
    e = 0.44 * w                               # the shoulder is a step, so the blocks' gaps are cut by flat faces only
    prof = lower + [(0.945 * r, -e), (r, -e)] + tread + [(r, e), (0.945 * r, e)] + side[::-1]
    s = g.revolve(prof, (0, 0, 0), (0, 1, 0))
    if not light:
        cuts = []
        n = 26
        for k in range(n):
            for side in (-1, 1):
                b = g.box(-0.020 * r, side * 0.36 * w - 0.10 * w, 0.960 * r, 0.040 * r, 0.20 * w, 0.1 * r)
                cuts.append(g.xform(b, g.Rot((0, 1, 0), 360.0 * (k + (0.25 if side > 0 else -0.25)) / n)))
        s = g.cut(s, *cuts)
    return Part("TYRE", s, K.RUBBER)


def rim(r: float, w: float, light: bool = False) -> Part:
    """A steel wheel about y: the outside is +y with its disc 0.25 w out; turned round (a twin's outer wheel) it is the
    deep one."""
    ro, ri, lip = 0.598 * r, 0.555 * r, 0.640 * r
    y1, y2, t = 0.445 * w, 0.485 * w, 0.045 * w
    yd = 0.25 * w
    prof = [(0.205 * r, yd), (0.36 * r, yd), (0.395 * r, yd - 1.2 * t), (0.515 * r, yd - 1.2 * t), (ri, yd - 0.4 * t),
            (ri, -y2), (lip, -y2), (lip, -y1 - 0.004 * w), (ro, -y1 + 0.02 * w),
            (ro, y1 - 0.02 * w), (lip, y1 + 0.004 * w), (lip, y2), (ri, y2), (ri, yd + 0.9 * t),
            (0.515 * r, yd), (0.395 * r, yd), (0.36 * r, yd + 1.2 * t), (0.205 * r, yd + 1.2 * t)]
    s = g.revolve(prof, (0, 0, 0), (0, 1, 0))
    if not light:
        nuts, holes = [], []
        for k in range(10):
            a = 2 * math.pi * k / 10
            x, z = 0.29 * r * math.cos(a), 0.29 * r * math.sin(a)
            nuts.append(g.polygon_prism(D.hex_profile(0.056 * r), 3.4 * t, g.Frame((x, yd - t, z), (1, 0, 0), (0, 1, 0))))
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            x, z = 0.455 * r * math.cos(a), 0.455 * r * math.sin(a)
            holes.append(g.cyl(0.050 * r, 6 * t, (x, yd - 3 * t, z), (0, 1, 0)))
        s = g.fuse(g.cut(s, *holes), *nuts)
    return Part("WHEEL RIM", s, RIM)


def wheels(tr: Asm, t: T) -> None:
    """Tyres, rims, hubs, axles, bellows and the drive shaft."""
    r, w = t.wheel_r, t.tyre_w
    ty, ri = tyre(r, w, t.light), rim(r, w, t.light)
    turn = g.Rot((0, 0, 1), 180.0)
    hub_f = Part("WHEEL HUB", g.revolve([(0, 0.181 * w), (0.195 * r, 0.181 * w), (0.195 * r, 0.38 * w), (0.14 * r, 0.42 * w),
                                         (0.13 * r, 0.50 * w), (0, 0.50 * w)], (0, 0, 0), (0, 1, 0)), DARK)
    ye = t.pitch - 0.25 * w + 0.36 * w
    hub_r = Part("WHEEL HUB", g.revolve([(0, 0.181 * w), (0.195 * r, 0.181 * w), (0.195 * r, ye - 0.08 * w), (0.15 * r, ye),
                                         (0, ye)], (0, 0, 0), (0, 1, 0)), DARK)
    bellow = 0.5 * min(190.0, 2 * (t.inner(len(t.axles) - 1) - t.half + 40.0) if t.dual else 190.0)
    noses = []
    for k, x in enumerate(t.axles):
        twin = t.twin(k)
        for s in (-1, 1):
            m = g.T(x, s * t.wheel_y(k), r) @ (np.eye(4) if s > 0 else turn)
            K.put(tr, ty, m)
            if twin:
                mi = g.T(x, s * (t.wheel_y(k) - t.pitch), r) @ (np.eye(4) if s > 0 else turn)
                K.put(tr, ty, mi)
                K.put(tr, ri, mi)
                K.put(tr, ri, m @ turn)
                K.put(tr, hub_r, mi)
            else:
                K.put(tr, ri, m)
                K.put(tr, hub_f, m)
        # the axle: a beam (front) or a round housing with its differential, a brake drum in each wheel
        yc = t.wheel_y(k) - (t.pitch if twin else 0.0)
        yd = yc + 0.18 * w
        drums = [g.cyl(0.43 * r, 0.62 * w, (x, yd - 0.62 * w if s > 0 else -yd, r), (0, 1, 0)) for s in (-1, 1)]
        drive = k >= t.steered
        if drive:
            body = [g.cyl(0.125 * r, 2 * yd - 20.0, (x, -yd + 10.0, r), (0, 1, 0)),
                    g.sphere(0.36 * r, (x, 0, r)),
                    g.cone(0.26 * r, 0.12 * r, 0.62 * r, (x, 0, r), (-1, 0, 0))]
            noses.append(x)
        else:
            body = [g.box(x - 0.11 * r, -yd + 20.0, r - 0.10 * r, 0.22 * r, 2 * yd - 40.0, 0.20 * r)]
        yb = t.half - 45.0
        seat_z = r + 0.10 * r
        for s in (-1, 1):
            body.append(g.box(x - 85.0, s * yb - 60.0, r, 170.0, 120.0, seat_z + 25.0 - r))
        K.put(tr, Part("AXLE", K.one(*body, *drums), DARK))
        z0, z1 = seat_z + 25.0, t.z_rail
        if z1 - z0 > 120.0:
            h = z1 - z0
            br = min(bellow, 0.45 * h)
            if t.light:
                prof = [(0, 0), (br, 0), (br, h), (0, h)]
            else:
                prof = [(0, 0), (0.62 * br, 0), (0.62 * br, 0.30 * h), (0.80 * br, 0.30 * h), (br, 0.40 * h), (br, 0.52 * h),
                        (0.80 * br, 0.62 * h), (br, 0.72 * h), (br, 0.84 * h), (0.80 * br, 0.94 * h), (0.80 * br, h), (0, h)]
            b = Part("AIR SPRING", g.revolve(prof), K.RUBBER)
            for s in (-1, 1):
                K.put(tr, b, g.T(x, s * yb, z0))
    if not noses:
        return
    # the drive shaft from the gearbox to the first driven axle, and on to the next
    rs = 0.085 * r
    a = np.array([t.front + t.cab_len - 60.0, 0.0, t.deck - 420.0])
    legs = []
    for i, x in enumerate(noses):
        b = np.array([x - 0.62 * r - 14.0, 0.0, r])
        b[0] -= 1.45 * rs * abs(a[2] - r) / max(200.0, float(np.linalg.norm(b - a)))         # a steep shaft's joint leans back
        if b[0] - a[0] > 200.0:
            legs.append((a, b))
        a = np.array([x + 0.36 * r + 14.0, 0.0, r])
    for a, b in legs:
        u = K.unit(b - a)
        ln = float(np.linalg.norm(b - a))
        s = g.cyl(rs, ln, a, u)
        if not t.light:
            s = g.fuse(s, g.cyl(1.45 * rs, 45.0, a, u), g.cyl(1.45 * rs, 45.0, b - 45.0 * u, u))
        K.put(tr, Part("DRIVE SHAFT", s, K.STEEL))


def mudguards(tr: Asm, t: T) -> None:
    """A round guard over every wheel the cab does not cover, on a tube from the frame."""
    r = t.wheel_r
    ri, ro = r + 62.0, r + 68.0
    xs, bw, _bh, _bz = t.boxes
    for k, x in enumerate(t.axles):
        if k == 0:
            continue
        w = t.width / 2 - 8.0 - t.inner(k) + 10.0
        a0 = 24.0
        room = min([abs(x - b) - K.box_half(bw) for b in xs] + [1e9]) - 15.0
        near = [abs(x - o) / 2 - 8.0 for o in t.axles if o != x]
        reach = min([room, ro * math.cos(math.radians(a0))] + near)
        if reach < 0.55 * ro:
            continue
        a0 = math.degrees(math.acos(min(1.0, reach / ro)))
        c0, s0 = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        prof = [(ro * c0, ro * s0), ("arc", (0.0, ro), (-ro * c0, ro * s0)), (-ri * c0, ri * s0), ("arc", (0.0, ri), (ri * c0, ri * s0))]
        for s in (-1, 1):
            y0 = t.inner(k) - 10.0
            ys = (y0, y0 + w) if s > 0 else (-y0 - w, -y0)
            guard = D.across(prof, ys[0], ys[1], (x, 0.0, r))
            yb = (t.half + 0.5, y0 + 0.75 * w) if s > 0 else (-y0 - 0.75 * w, -t.half - 0.5)
            zt = r + ro + 18.0
            if zt + 20.0 < t.deck:
                bar = g.box(x - 25.0, yb[0], r + ri + 1.0, 50.0, yb[1] - yb[0], 34.0)
                guard = g.fuse(guard, bar)
                if g.solids(guard) != 1:
                    guard = K.largest(guard)
            K.put(tr, Part("MUDGUARD", guard, DARK))


# ---------------------------------------------------------------------------------------------------------------------
# what hangs on the frame

def _tank(x0, x1, y0, y1, z0, z1, straps: int, light: bool):
    """A tank along x with round corners and strap bands."""
    w, h = y1 - y0, z1 - z0
    c = (0.0, 0.5 * (y0 + y1), 0.5 * (z0 + z1))
    m = np.array([[0, 0, 1.0, x0], [1.0, 0, 0, c[1]], [0, 1.0, 0, c[2]], [0, 0, 0, 1.0]])
    s = g.prism(D.round_rect(w - 12.0, h - 12.0, 0.16 * min(w, h)), x1 - x0, m)
    if light:
        return s
    bands = []
    for k in range(straps):
        mb = m.copy()
        mb[0, 3] = x0 + (k + 0.5) * (x1 - x0) / straps - 25.0
        bands.append(g.prism(D.round_rect(w, h, 0.16 * min(w, h) + 6.0), 50.0, mb))
    return g.fuse(s, *bands)


def _to_frame(t: T, x0: float, x1: float, side: int, z: float):
    """Two brackets from the frame's rail to a tank."""
    y0, y1 = (t.half + 0.5, t.half + 60.0) if side > 0 else (-t.half - 60.0, -t.half - 0.5)
    return [g.box(x - 30.0, y0, z, 60.0, y1 - y0, 90.0) for x in (x0 + 0.2 * (x1 - x0), x1 - 0.2 * (x1 - x0))]


def hung_on(tr: Asm, t: T) -> None:
    """Fuel tank, battery box, oil tank for the crane, air tanks and side guards, in the room between the axles."""
    r = t.wheel_r
    a = t.axles
    x0 = a[t.steered - 1] + r + 130.0
    x1 = a[t.steered] - r - 130.0
    if x1 - x0 < 500.0:
        return
    y0, y1 = t.half + 45.0, t.width / 2 - 25.0
    z1 = t.deck - 130.0                                 # under the cab's floor, caps and all
    z0 = max(0.72 * r, z1 - 620.0)
    room = x1 - x0
    # left: the fuel tank and the batteries; right: the crane's oil tank and the air tanks
    fuel = min(1250.0, 0.62 * room)
    s = _tank(x0, x0 + fuel, y0, y1, z0, z1, 3, t.light)
    if not t.light:
        s = g.fuse(s, *_to_frame(t, x0, x0 + fuel, 1, z1 - 200.0),
                   g.cyl(45.0, 40.0, (x0 + 0.5 * fuel - 60.0, y1 - 90.0, z1 - 15.0)))
    K.put(tr, Part("FUEL TANK", s, ALU))
    left = x0 + fuel + 40.0
    if x1 - left > 420.0:
        box = g.box(left, y0, z1 - 420.0, 400.0, y1 - y0, 420.0)
        if not t.light:
            box = g.fuse(g.cut(box, g.box(left + 30.0, y1 - 6.0, z1 - 390.0, 340.0, 7.0, 330.0)),
                         g.box(left + 160.0, y1 - 8.0, z1 - 130.0, 80.0, 8.0 + 6.0, 25.0), *_to_frame(t, left, left + 400.0, 1, z1 - 200.0))
        K.put(tr, Part("BATTERY BOX", box, DARK))
        left += 440.0
    oil = min((420.0, 600.0, 820.0, 1100.0)[GEAR.level(t.moment)], 0.40 * room)       # a larger crane needs more oil
    s = _tank(x0, x0 + oil, -y1, -y0, z0, z1, 2, t.light)
    if not t.light:
        s = g.fuse(s, *_to_frame(t, x0, x0 + oil, -1, z1 - 200.0), g.cyl(38.0, 45.0, (x0 + 0.3 * oil, -y1 + 100.0, z1 - 15.0)),
                   g.cyl(60.0, 30.0, (x0 + 0.7 * oil, -y1 + 130.0, z1 - 10.0)))
    K.put(tr, Part("CRANE OIL TANK", s, K.BOOM_YELLOW))
    right = x0 + oil + 40.0
    ra = 0.5 * min(230.0, 0.45 * (y1 - y0))
    al = min(760.0, x1 - right)
    if al > 400.0:
        prof = [(0, 0), (0.55 * ra, 0), (0.86 * ra, 0.10 * ra), (ra, 0.35 * ra), (ra, al - 0.35 * ra),
                (0.86 * ra, al - 0.10 * ra), (0.55 * ra, al), (0, al)]
        tank = Part("AIR TANK", g.revolve(prof, (0, 0, 0), (1, 0, 0)), DARK)
        for j, (dy, z) in enumerate(((-y0 - ra - 4.0, z1 - ra), (-y0 - 3 * ra - 14.0, z1 - ra), (-y0 - ra - 4.0, z1 - 3 * ra - 10.0))):
            if y0 + 3 * ra + 14.0 + ra < t.width / 2 or j != 1:
                K.put(tr, tank, g.T(right, dy, z))
        if not t.light:
            yb0 = -y0 - 2 * ra - 5.0
            for x in (right + 0.25 * al, right + 0.75 * al):
                K.put(tr, Part("TANK BRACKET", g.box(x - 20.0, yb0, z1 - 2 * ra - 9.0, 40.0, t.half * -1 - yb0 - 1.0, 8.0), DARK))
        right += al + 40.0
    if not t.light:
        left, right = GEAR.under_bed(tr, t, (left, x1 - 20.0, y0, y1, z0, z1), (right, x1 - 20.0, y0, y1, z0, z1))
    for side, x in ((1, left), (-1, right)):
        side_guard(tr, t, side, x, x1 - 20.0)


def side_guard(tr: Asm, t: T, side: int, x0: float, x1: float) -> None:
    """Two rails along the truck's side (nobody falls under it), on posts from the frame."""
    if x1 - x0 < 450.0:
        return
    y1 = t.width / 2 - 30.0
    z0, z1 = max(380.0, 0.75 * t.wheel_r), t.z_rail + 140.0
    s = []
    lo = lambda a, b: (a, b) if side > 0 else (-b, -a)                                        # noqa: E731
    for z in (z0, 0.5 * (z0 + z1) - 20.0):
        ya, yb = lo(y1 - 25.0, y1)
        s.append(g.box(x0, ya, z, x1 - x0, yb - ya, 110.0))
    n = 2 if x1 - x0 < 1600.0 else 3
    for k in range(n):
        x = x0 + 60.0 + k * (x1 - x0 - 120.0 - 50.0) / (n - 1)
        ya, yb = lo(y1 - 65.0, y1 - 24.0)
        s.append(g.box(x, ya, z0 + 10.0, 50.0, yb - ya, z1 - z0 - 10.0))
        ya, yb = lo(t.half + 0.5, y1 - 24.0)
        s.append(g.box(x, ya, z1 - 50.0, 50.0, yb - ya, 50.0))
    K.put(tr, Part("SIDE GUARD", K.one(*s), ALU))


def engine(tr: Asm, t: T) -> None:
    """The engine and gearbox between the rails under the cab: a dark mass with ribs, seen between the wheels."""
    x0 = t.front + 130.0
    x1 = t.front + t.cab_len - 120.0
    w = 2 * (t.half - 155.0)
    zt, zb = t.deck - 30.0, t.deck - 560.0
    zb = max(zb, t.wheel_r + 0.12 * t.wheel_r + 40.0)
    xm = x0 + 0.62 * (x1 - x0)
    zc = t.deck - 420.0 if zb < t.deck - 480.0 else zb + 190.0
    rg = min(0.42 * min(w, zt - zb), zc - 1.12 * t.wheel_r - 30.0)           # the gearbox stays above the front axle
    s = [g.box(x0, -w / 2, zb + 60.0, xm - x0, w, zt - zb - 60.0), g.box(x0 + 80.0, -0.35 * w, zb, 0.7 * (xm - x0), 0.7 * w, 80.0),
         g.cyl(rg, x1 - xm + 30.0, (xm - 30.0, 0.0, zc), (1, 0, 0))]
    K.put(tr, Part("ENGINE", K.one(*s), DARK))


# ---------------------------------------------------------------------------------------------------------------------
# cab

def cab(tr: Asm, t: T) -> None:
    """The driver's cab over the engine: a shell with round corners, a leaning windscreen, doors with windows, steps,
    seats, a steering wheel, grille, visor, wipers, mirrors and beacons."""
    x0, L, W, zd, r = t.front, t.cab_len, t.width, t.deck, t.wheel_r
    light = t.light
    top = zd + 1760.0                                   # the roof
    low = max(0.5 * zd - 60.0, 560.0)                   # the lower edge of the doors' steps, ahead of the wheel
    xw = t.axles[0] - r - 75.0 - x0                     # the wheel arch starts
    floor = zd + 30.0
    lean = 230.0
    zw = zd + 640.0                                     # the windscreen's lower edge
    side = [(25.0, zd - 90.0), (0.0, zw), (lean, top - 60.0), (lean + 260.0, top), (L, top - 25.0), (L, zd - 90.0)]
    plan = [(0.0, -W / 2), (L, -W / 2), (L, W / 2), (0.0, W / 2)]

    def shell(d: float, bottom: float | None = None, plain: bool = light):
        """The cab's outside, ``d`` inwards (``plain``: with sharp corners)."""
        pts = D.inset(side, d) if d else side
        if bottom is not None:
            pts = [(x, bottom if i in (0, len(pts) - 1) else z) for i, (x, z) in enumerate(pts)]
        rs = [2.0, 40.0, 60.0, 260.0, 90.0, 2.0] if not plain else [0.0] * 6
        s = D.across(D.rounded(pts, rs), -W / 2 + d, W / 2 - d, (x0, 0.0, 0.0))
        rr = [170.0, 45.0, 45.0, 170.0]
        pl = D.rounded(D.inset(plan, d) if d else plan, [max(2.0, q - d) for q in rr] if not plain else 0.0)
        s = g.common(s, g.prism(pl, top - low + 200.0, g.T(x0, 0.0, low - 100.0)))
        if plain:                              # (the roof's long edges cut off, well inside the round ones)
            fr = [(-W / 2 + d, low - 50.0), (W / 2 - d, low - 50.0), (W / 2 - d, zw), (W / 2 - 75.0 - d, top - d - 55.0),
                  (W / 2 - 150.0 - d, top - d), (-W / 2 + 150.0 + d, top - d), (-W / 2 + 75.0 + d, top - d - 55.0), (-W / 2 + d, zw)]
            return g.common(s, g.prism(fr, L + 10.0, np.array([[0, 0, 1.0, x0 - 5.0], [1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])))
        # the roof's long edges, seen from the front
        fr = [(-W / 2 + d, low - 50.0), (W / 2 - d, low - 50.0), (W / 2 - d, zw), (W / 2 - 75.0 - d, top - d), (-W / 2 + 75.0 + d, top - d), (-W / 2 + d, zw)]
        m = np.array([[0, 0, 1.0, x0 - 5.0], [1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
        return g.common(s, g.prism(D.rounded(fr, [0.0, 0.0, 30.0, 110.0, 110.0, 30.0]), L + 10.0, m))

    body = shell(0.0)
    # the skirts with the steps, ahead of the front wheels
    ys = max(t.half + 60.0, W / 2 - 460.0)
    if xw > 220.0:
        for s in (-1, 1):
            y0 = ys if s > 0 else -W / 2
            sk = D.across(D.rounded([(40.0, low), (xw - 25.0, low), (xw, low + 40.0), (xw, zd - 80.0), (25.0, zd - 80.0)],
                                    [70.0, 10.0, 10.0, 0.0, 0.0]) if not light else
                          [(40.0, low), (xw, low), (xw, zd - 80.0), (25.0, zd - 80.0)], y0, y0 + W / 2 - ys, (x0, 0.0, 0.0))
            pl = D.rounded(plan, [170.0, 45.0, 45.0, 170.0]) if not light else plan
            body = g.fuse(body, g.common(sk, g.prism(pl, zd, g.T(x0, 0.0, 0.0))))
    # room for the frame and the engine below the floor, and inside
    body = g.cut(body, g.box(x0 - 50.0, -t.half - 14.0, low - 200.0, L + 100.0, 2 * t.half + 28.0, zd + 4.0 - low + 200.0))
    inner = shell(64.0, floor, plain=True)
    body = g.cut(body, inner)
    # windows: cutters square to the wall they are in
    m_side = lambda pts, rr: D.rounded(pts, rr) if not light else pts                         # noqa: E731
    fx = lambda z: lean * (z - zw) / (top - 60.0 - zw)       # the windscreen's lean                # noqa: E731
    dx0, dx1 = 0.10 * L + 60.0, 0.10 * L + min(1000.0, 0.52 * L)           # the door
    zs0, zs1 = zd + 690.0, top - 235.0
    door_win = [(dx0 + 75.0, zs0), (dx1 - 65.0, zs0), (dx1 - 65.0, zs1), (max(dx0 + 75.0, fx(zs1) + 150.0), zs1)]
    cutters = {"side": D.across(m_side(door_win, 45.0), -W / 2 - 60.0, W / 2 + 60.0, (x0, 0, 0))}
    rear_win = [(dx1 + 90.0, zs0 + 40.0), (L - 170.0, zs0 + 40.0), (L - 170.0, zs1), (dx1 + 90.0, zs1)]
    if L - 170.0 - dx1 - 90.0 > 230.0:
        cutters["rear"] = D.across(m_side(rear_win, 45.0), -W / 2 - 60.0, W / 2 + 60.0, (x0, 0, 0))
    m_front = np.array([[0, 0, 1.0, x0 - 60.0], [1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
    screen = [(-W / 2 + 120.0, zw + 60.0), (W / 2 - 120.0, zw + 60.0), (W / 2 - 170.0, top - 150.0), (-W / 2 + 170.0, top - 150.0)]
    cutters["screen"] = g.prism(m_side(screen, 70.0), 0.32 * L, m_front)
    pane = g.cut(shell(12.0, floor - 5.0), shell(20.0, floor - 20.0))
    shapes = {}
    for key, cu in cutters.items():
        body = g.cut(body, cu)
        shapes[key] = cu
    if not light:
        # the door's seam, handle recess, the side's crease
        seam_o = [(dx0, low + 330.0 if xw > dx0 + 250.0 else zd - 60.0), (min(dx1, max(xw - 40.0, dx0 + 200.0)), low + 330.0 if xw > dx0 + 250.0 else zd - 60.0),
                  (dx1, zd + 60.0), (dx1, top - 170.0), (max(dx0, fx(top - 170.0) + 90.0), top - 170.0), (dx0, zw + 20.0)]
        if xw <= dx0 + 250.0:
            seam_o = [(dx0, zd - 60.0), (dx1, zd - 60.0), (dx1, top - 170.0), (max(dx0, fx(top - 170.0) + 90.0), top - 170.0), (dx0, zw + 20.0)]
        ring = g.cut(D.across(D.rounded(seam_o, 40.0), 0.0, 9.0), D.across(D.rounded(D.inset(seam_o, 9.0), 34.0), -1.0, 10.0))
        grooves = [g.xform(ring, g.T(x0, W / 2 - 8.0, 0.0)), g.xform(ring, g.T(x0, -W / 2 - 1.0, 0.0))]
        for s in (-1, 1):
            y = W / 2 - 14.0 if s > 0 else -W / 2 - 1.0
            grooves.append(g.box(x0 + dx1 - 230.0, y, zs0 - 160.0, 170.0, 15.0, 60.0))
        grooves.append(g.box(x0 - 50.0, -0.31 * W, zd + 6.0, 80.0, 0.62 * W, 430.0))          # the grille's place
        body = g.cut(body, *grooves)
        if xw > 300.0:                         # two steps let into each skirt
            for s in (-1, 1):
                for z in (low + 60.0, low + 60.0 + 0.5 * (zd - 130.0 - low)):
                    h = 0.5 * (zd - 130.0 - low) - 70.0
                    if z + h > zd - 110.0 or h < 90.0:
                        continue
                    y = W / 2 - 190.0 if s > 0 else -W / 2 - 1.0
                    body = g.cut(body, g.box(x0 + 110.0, y, z, xw - 110.0 - 70.0, 191.0, h))
    if g.solids(body) != 1:
        body = K.largest(body)
    K.put(tr, Part("TRUCK CAB", body, K.TRUCK_BLUE))
    halves = [g.box(x0 - 100.0, 0.0, low, L + 200.0, W, top - low + 100.0), g.box(x0 - 100.0, -W, low, L + 200.0, W, top - low + 100.0)]
    for key, cu in shapes.items():
        gl = g.common(pane, cu)
        if key == "screen":
            K.put(tr, Part("TRUCK CAB WINDOW", K.largest(gl), K.GLASS))
        else:
            for h in halves:
                K.put(tr, Part("TRUCK CAB WINDOW", K.largest(g.common(gl, h)), K.GLASS))
    if light:
        return
    _cab_inside(tr, t, x0, L, W, floor, zw, lean)
    _cab_outside(tr, t, x0, L, W, zd, zw, top, lean, fx, zs0, dx1)


def _cab_inside(tr: Asm, t: T, x0, L, W, floor, zw, lean) -> None:
    yo = W / 2 - 68.0
    dash = [(80.0, floor + 330.0), (330.0, floor + 300.0), (430.0, zw - 60.0), (330.0, zw + 5.0), (80.0, zw + 5.0)]
    K.put(tr, Part("DASHBOARD", D.across(D.rounded(dash, 30.0), -yo, yo, (x0, 0, 0)), D.SEAT))
    # seats: a cushion on its foot and a leaning back
    sx = min(880.0, L - 780.0)
    seat = [(0, 330.0), (500.0, 300.0), (560.0, 330.0), (700.0, 1060.0), (610.0, 1080.0), (450.0, 440.0), (0, 450.0)]
    s = g.fuse(D.across(D.rounded(seat, 35.0), -250.0, 250.0), D.across([(120.0, 0.0), (430.0, 0.0), (400.0, 330.0), (150.0, 340.0)], -150.0, 150.0))
    p = Part("DRIVER SEAT", s, D.SEAT)
    ysea = 0.29 * W
    for y in (ysea, -ysea):
        K.put(tr, p, g.T(x0 + sx - 80.0, y, floor + 1.0))
    # the steering wheel on its column
    c = np.array([x0 + 560.0, ysea, floor + 760.0])
    ax = K.unit([0.75, 0.0, 1.0])
    foot = c - ax * 330.0
    ring = g.revolve([(195.0, -6.0), (195.0, 6.0), (204.0, 14.0), (216.0, 14.0), (225.0, 6.0), (225.0, -6.0), (216.0, -14.0), (204.0, -14.0)], c, ax)
    m = g.Frame(c, (0, 1, 0), ax)
    wheel = K.one(ring, g.xform(g.box(-205.0, -16.0, -7.0, 410.0, 32.0, 14.0), m), g.cyl(50.0, 40.0, c - ax * 30.0, ax),
                  g.cyl(26.0, 300.0, foot, ax))
    d = Part("STEERING WHEEL", g.cut(wheel, D.across(D.rounded(dash, 30.0), -yo, yo, (x0, 0, 0))), D.BLACK)
    if g.solids(d.shape) != 1:
        d = Part("STEERING WHEEL", K.largest(d.shape), D.BLACK)
    K.put(tr, d)


def _cab_outside(tr: Asm, t: T, x0, L, W, zd, zw, top, lean, fx, zs0, dx1) -> None:
    # the grille: a dark panel with slots, let into the front
    m = np.array([[0, 0, 1.0, x0 - 12.0], [1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
    gp = g.prism(D.round_rect(0.62 * W - 6.0, 424.0, 30.0, (0.0, zd + 221.0)), 38.0, m)
    gp = g.cut(gp, *[g.box(x0 - 13.0, sy * 0.015 * W - (0.27 * W if sy < 0 else 0.0), zd + 38.0 + 74.0 * k, 26.0, 0.27 * W, 42.0) for k in range(5) for sy in (-1, 1)])
    K.put(tr, Part("GRILLE", gp, DARK))
    # the sun visor over the windscreen
    zv = top - 130.0
    xv = x0 + fx(zv)
    vis = [(0.0, 0.0), (-190.0, -95.0), (-196.0, -80.0), (10.0, 40.0)]
    K.put(tr, Part("SUN SHADE", D.across(vis, -W / 2 + 170.0, W / 2 - 170.0, (xv - 6.0, 0.0, zv)), D.BLACK))
    # wipers: an arm and a blade lying on the glass's plane, 6 mm off it
    u = K.unit([lean, 0.0, top - 60.0 - zw])
    n = np.array([-u[2], 0.0, u[0]])
    for y in (0.24 * W, -0.10 * W):
        base = np.array([x0 + fx(zw + 25.0), y, zw + 25.0]) + 8.0 * n
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.array([0.0, 1.0, 0.0]), u, np.cross([0.0, 1.0, 0.0], u), base
        if m[:3, 2] @ n < 0:
            m[:3, 0], m[:3, 2] = -m[:3, 0], -m[:3, 2]
        s = g.fuse(g.cyl(16.0, 26.0, (0, 0, 0)), g.xform(g.box(-7.0, 0.0, 12.0, 14.0, 480.0, 9.0), g.Rot((0, 0, 1), 38.0)),
                   g.xform(g.box(-7.0, 130.0, 2.0, 14.0, 640.0, 19.0), g.T(-290.0, 60.0, 0.0) @ g.Rot((0, 0, 1), 0.0)))
        K.put(tr, Part("WIPER", g.xform(K.largest(s), m), D.BLACK))
    # door handles
    for s in (-1, 1):
        y = W / 2 - 13.0 if s > 0 else -W / 2 - 1.0
        K.put(tr, Part("DOOR HANDLE", g.box(x0 + dx1 - 222.0, y, zs0 - 143.0, 154.0, 14.0, 26.0), D.BLACK))
    # mirrors looking back, a beacon at each side of the roof
    mir = D.mirror(230.0, 430.0, 270.0)
    zm = zd + 1080.0
    xm = x0 + fx(zm) + 60.0
    for ax, y in (((0, 1, 0), W / 2 - 1.0), ((0, 0, 1), -W / 2 + 1.0)):
        rows = D.upright([(p, g.T(xm, y, zm) @ g.Rot(ax, 180.0)) for p in mir])
        for p, m in rows:
            K.put(tr, p, m)
    for y in (W / 2 - 330.0, -W / 2 + 330.0):
        D.add(tr, D.beacon(150.0, light=True), g.T(x0 + lean + 480.0, y, _roof(x0, L, top, lean, lean + 480.0) + 1.5))


def _roof(x0, L, top, lean, x) -> float:
    """The roof's height ``x`` from the cab's front (it falls 25 mm to the rear)."""
    a, b = lean + 260.0, L
    return top - 25.0 * max(0.0, min(1.0, (x - a) / (b - a)))


# ---------------------------------------------------------------------------------------------------------------------
# nose, tail, bed

def nose(tr: Asm, t: T) -> None:
    """The bumper ahead of the front stabilisers, with headlamps, a towing eye and a blank number plate, and a tread
    plate over the stabiliser box."""
    W, x1 = t.width, t.x0 - 2.0
    z0 = max(430.0, t.pad_top + 35.0)
    z1 = min(t.deck - 90.0, z0 + 540.0)
    dep = 170.0
    plan = [(0.0, -W / 2 + 10.0), (dep, -W / 2 + 10.0), (dep, W / 2 - 10.0), (0.0, W / 2 - 10.0)]
    body = g.prism(D.rounded(plan, [120.0, 2.0, 2.0, 120.0]) if not t.light else plan, z1 - z0, g.T(x1 - dep, 0.0, z0))
    lamps = []
    zl = z0 + 0.52 * (z1 - z0)
    hl = min(150.0, 0.30 * (z1 - z0))
    if not t.light:
        mf = np.array([[0, 0, 1.0, x1 - dep - 1.0], [-1.0, 0, 0, 0], [0, -1.0, 0, 0], [0, 0, 0, 1.0]])
        cuts = [g.box(x1 - dep - 1.0, -0.26 * W, z0 + 60.0, 60.0, 0.52 * W, 0.26 * (z1 - z0)),
                g.box(x1 - dep - 1.0, -W, z1 - 95.0, 8.0, 2 * W, 14.0)]
        for s in (-1, 1):
            c = g.prism(D.round_rect(330.0, hl + 24.0, 40.0), 62.0, mf @ g.T(-s * 0.36 * W, -zl, 0))
            cuts.append(c)
            mm = mf.copy()
            mm[0, 3] = x1 - dep + 6.0
            lamps.append(Part("HEADLAMP", g.prism(D.round_rect(318.0, hl + 12.0, 36.0), 40.0, mm @ g.T(-s * 0.36 * W, -zl, 0)), D.LENS))
        body = K.largest(g.cut(body, *cuts))
        lamps.append(Part("NUMBER PLATE", g.box(x1 - dep - 3.0, -260.0, zl + 0.05 * (z1 - z0), 2.9, 520.0, 110.0), D.WHITE))
    K.put(tr, Part("TRUCK FRONT", body, K.TRUCK_BLUE))
    for p in lamps:
        K.put(tr, p)
    xa, xb = t.x0 - 60.0, t.front - 25.0
    top = g.box(xa, -W / 2 + 30.0, t.deck + 1.0, xb - xa, W - 60.0, 32.0)
    if not t.light:
        zs = t.boxes[3] + 0.5 * t.boxes[2] + 45.0           # legs down to the stabiliser box
        top = g.cut(top, g.box(xa + 8.0, -W / 2 + 38.0, t.deck, xb - xa - 16.0, W - 76.0, 27.0))
        legs = [g.box(x - 4.0, sy * (W / 2 - 200.0) - 60.0, zs, 8.0, 120.0, t.deck + 30.0 - zs) for x in (t.boxes[0][0] - 150.0, t.boxes[0][0] + 150.0) for sy in (-1, 1)]
        top = K.one(top, *legs)
    K.put(tr, Part("TREAD PLATFORM", top, ALU))


def tail(tr: Asm, t: T) -> None:
    """The bar under the tail and the rear lamps."""
    W = t.width
    x1 = t.rear
    z0 = max(430.0, t.pad_top + 60.0)
    zb = t.z_rail
    s = [g.box(x1 - 95.0, -W / 2 + 60.0, z0, 70.0, W - 120.0, 120.0)]
    for sy in (-1, 1):
        s.append(g.box(x1 - 90.0, sy * (t.half - 45.0) - 35.0, z0 + 100.0, 60.0, 70.0, zb - z0 - 100.0 + 0.0))
        lamp_y = sy * (W / 2 - 230.0)
        K.put(tr, Part("REAR LAMP", g.box(x1 - 60.0, lamp_y - 170.0, t.deck - 190.0, 55.0, 340.0, 130.0), RED))
        K.put(tr, Part("LAMP BRACKET", g.box(x1 - 130.0, min(sy * (t.half + 1.0), lamp_y + sy * 100.0),
                                             t.deck - 140.0, 68.0, abs(lamp_y + sy * 100.0 - sy * (t.half + 1.0)), 40.0), DARK))
    K.put(tr, Part("REAR BUMPER", K.one(*s), DARK))


def bed(tr: Asm, t: T) -> None:
    """The load bed: bearers across the frame, a plank floor, drop sides on stakes, a headboard."""
    W, x0, x1, zd = t.width, t.bed_x0, t.rear, t.deck
    L = x1 - x0
    top = zd + 500.0
    zf = zd + 70.0                                      # the floor's underside
    if t.light:
        s = g.cut(g.box(x0, -W / 2, zd + 1.0, L, W, 499.0), g.box(x0 + 60, -W / 2 + 40, zd + 110, L - 100, W - 80, 500.0))
        K.put(tr, Part("LOAD BED", s, K.CARRIER_GREY))
        return
    n = max(3, int(round(L / 620.0)))
    pieces = [g.box(x0 + 30.0 + k * (L - 60.0 - 60.0) / (n - 1), -W / 2 + 25.0, zd + 1.0, 60.0, W - 50.0, zf - zd) for k in range(n)]
    pieces += [g.box(x0, -W / 2 + 8.0, zf - 60.0, L, 30.0, 95.0), g.box(x0, W / 2 - 38.0, zf - 60.0, L, 30.0, 95.0),
               g.box(x0, -W / 2 + 8.0, zf - 60.0, 30.0, W - 16.0, 95.0), g.box(x1 - 30.0, -W / 2 + 8.0, zf - 60.0, 30.0, W - 16.0, 95.0)]
    # the headboard and the stakes stand on the rim
    pieces.append(g.box(x0, -W / 2 + 8.0, zf, 40.0, W - 16.0, top - zf))
    m = 2 if L < 4200.0 else 3
    xs = [x0 + 40.0 + k * (L - 40.0) / m for k in range(m + 1)]
    for k, x in enumerate(xs[1:], 1):
        for s in (-1, 1):
            pieces.append(g.box(x - (60.0 if k == m else 30.0), s * (W / 2 - 23.0) - 15.0, zf, 60.0, 30.0, top - zf))
    fr = K.one(*pieces)
    fr = g.cut(fr, *[g.box(x0 - 1.0, -W / 2 + 90.0 + k * (W - 180.0) / 4 + 20.0, zf + 90.0, 14.0, (W - 180.0) / 4 - 40.0, top - zf - 150.0)
                     for k in range(4)])
    K.put(tr, Part("LOAD BED", fr, DARK))
    wp = (W - 80.0) / 11
    floor = g.box(x0 + 41.0, -W / 2 + 39.0, zf + 1.0, L - 41.0 - 31.0, W - 78.0, 33.0)
    floor = g.cut(floor, *[g.box(x0, -W / 2 + 40.0 + k * wp - 3.0, zf + 28.0, L, 6.0, 20.0) for k in range(1, 11)])
    K.put(tr, Part("LOAD BED FLOOR", floor, PLANK))

    def panel(ln: float, h: float):
        """A drop side: a hollow-looking alu board with grooves on both faces, along x, centred across."""
        a = 11.0
        prof = [(-a, 0.0)]
        bands = 3
        side = []
        for k in range(1, bands):
            z = k * h / bands
            side += [(a, z - 9.0), (a - 6.0, z), (a, z + 9.0)]
        prof = [(-a, 0.0), (a, 0.0), *side, (a, h), (-a, h), *[(-y, z) for y, z in side[::-1]]]
        m4 = np.array([[0, 0, 1.0, 0], [1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 0, 1.0]])
        s = g.prism(prof, ln, m4)
        hooks = [g.box(f * ln - 25.0, -a - 7.0, h - 95.0, 50.0, 2 * a + 14.0, 60.0) for f in (0.08, 0.92)]
        return g.fuse(s, *hooks)
    ln = xs[1] - xs[0]
    first = Part("BED SIDE", panel(ln - 34.0, top - zf - 42.0), ALU)
    last = Part("BED SIDE", panel(ln - 94.0, top - zf - 42.0), ALU)
    mid = Part("BED SIDE", panel(ln - 64.0, top - zf - 42.0), ALU) if m > 2 else None
    for k in range(m):
        p, x = (first, xs[0] + 2.0) if k == 0 else (last, xs[k] + 32.0) if k == m - 1 else (mid, xs[k] + 32.0)
        for s in (-1, 1):
            K.put(tr, p, g.T(x, s * (W / 2 - 23.0), zf + 37.0))
    gate = Part("BED SIDE", g.xform(panel(W - 82.0, top - zf - 42.0), g.Rot((0, 0, 1), 90.0)), ALU)
    K.put(tr, gate, g.T(x1 - 15.0, -W / 2 + 41.0, zf + 37.0))
    GEAR.on_bed(tr, t, zf + 34.0, top)
    GEAR.lamps(tr, t, top)
    GEAR.outside(tr, t, zf, top, xs)


def truck(tr: Asm, t: T) -> None:
    """Every part of the truck into ``TRUCK.ASM``."""
    frame(tr, t)
    engine(tr, t)
    wheels(tr, t)
    if not t.light:
        mudguards(tr, t)
    hung_on(tr, t)
    cab(tr, t)
    nose(tr, t)
    if not t.light:
        tail(tr, t)
    bed(tr, t)
