"""What a knuckle-boom truck carries (task 0807d, owner 22 Dec 2026: storage and accessories as real crane trucks have).

More, and larger, with the crane (``level`` 0 … 3 from its lifting moment):

Checked against makers' published lists of what they mount (Palfinger's mounting accessories and its body for a 135 t·m
crane, Hiab's bodies; read 22 Dec 2026): boxes, plate holders, chocks, lamps, steps, coolers and tanks – kinds and sizes,
no shape of theirs.

* every one: a toolbox under the bed, plates for under the stabilisers in a rack, a fire extinguisher, wheel chocks, lifting
  chains and round slings on the headboard, timber, a storage chest, traffic cones, a second toolbox when there is room, lashing rings, lashing winches, the radio
  remote control, reflective tape, folding steps, reversing lamps, flaps
* the oil tank grows from about 200 to 500 litres
* from 35 t·m: flashing lamps on the stabilisers, an oil cooler with its fan (a crane that works all day heats its oil), work lamps, a ladder
* from 80 t·m: more chains and thicker plates, a lifting beam
* from 150 t·m: longer cabinets, the most of everything

It is only drawn: charts, masses and centres of gravity do not count it (they stay as they were). The light crane has none
of it. mm, the truck's coordinates (``truck.T``); all of it lies under the bed's floor or below the bed's sides, where
nothing that slews comes. Invented shapes; sling colours as EN 1492-2 has them.
"""

from __future__ import annotations

import math

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K
from . import details as D

STEEL_BOX = (0.24, 0.25, 0.26)
ALU = (0.72, 0.73, 0.74)
MAT = (0.06, 0.06, 0.065)
WOOD = (0.50, 0.38, 0.25)
CONE = (0.85, 0.22, 0.04)
FIRE = (0.62, 0.03, 0.03)
STRAP = (0.75, 0.30, 0.05)
SLINGS = ((0.33, 0.14, 0.45), (0.10, 0.40, 0.18), (0.80, 0.62, 0.05), (0.42, 0.43, 0.44))      # 1, 2, 3, 4 t
GAP = 40.0


def level(moment: float) -> int:
    """How much a truck carries: 0 under 35 t·m, 1 from 35, 2 from 80, 3 from 150."""
    return sum(moment >= m for m in (35.0, 80.0, 150.0))


def _lo(side: int, a: float, b: float) -> tuple:
    return (a, b) if side > 0 else (-b, -a)


def _sbox(side: int, x0, ya, z0, dx, yb, dz):
    """A box from |y| = ya to yb on one side of the truck."""
    y0, y1 = _lo(side, ya, yb)
    return g.box(x0, y0, z0, dx, y1 - y0, dz)


class Slot:
    """Room under the bed on one side: x0 … x1, |y| y0 … y1, z0 … z1; what is put in takes its width off."""
    def __init__(self, tr: Asm, t, side: int, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
        self.tr, self.t, self.side = tr, t, side
        self.x0, self.x1, self.y0, self.y1, self.z0, self.z1 = x0, x1, y0, y1, z0, z1

    def take(self, w: float):
        """The x where a thing ``w`` wide may start, or None."""
        if self.x1 - self.x0 < w:
            return None
        x = self.x0
        self.x0 += w + GAP
        return x

    def arms(self, x: float, w: float, z: float, reach: float = 0.0) -> list:
        """Two brackets from the frame's rail to |y| = y0 + 15 (or ``reach``)."""
        yb = reach or self.y0 + 15.0
        return [_sbox(self.side, x + f * w - 25.0, self.t.half + 0.5, z, 50.0, yb, 80.0) for f in (0.2, 0.8)]


def toolbox(s: Slot, w: float) -> bool:
    x = s.take(w)
    if x is None:
        return False
    side, y1 = s.side, s.y1
    h = min(500.0, s.z1 - s.z0)
    z0, ya = s.z1 - h, max(s.y0, y1 - 520.0)
    body = g.fuse(_sbox(side, x, ya, z0, w, y1 - 14.0, h), *s.arms(x, w, s.z1 - 150.0, ya + 10.0))
    n = 1 if w < 950.0 else 2
    dw = (w - 30.0) / n
    for k in range(n):                                         # the door: a pressed panel, hinges, a T handle in its dish
        xd = x + 15.0 + k * dw + 3.0
        ww = dw - 6.0
        door = _sbox(side, xd, y1 - 13.5, z0 + 14.0, ww, y1 - 5.0, h - 28.0)
        xm = xd + ww / 2
        extra = [_sbox(side, xd + 40.0, y1 - 6.0, z0 + 50.0, ww - 80.0, y1 - 1.0, 22.0),
                 _sbox(side, xd + 40.0, y1 - 6.0, z0 + 0.36 * h, ww - 80.0, y1 - 1.0, 22.0),
                 _sbox(side, xm - 60.0, y1 - 6.0, z0 + h - 96.0, 120.0, y1 + 8.0, 22.0),
                 _sbox(side, xm - 12.0, y1 - 6.0, z0 + h - 120.0, 24.0, y1 + 2.0, 70.0)]
        extra += [_sbox(side, xd + f * ww - 30.0, y1 - 8.0, z0 + 6.0, 60.0, y1 + 3.0, 20.0) for f in (0.2, 0.8)]
        if k == 0:
            first, x_first = Part("TOOLBOX DOOR", K.one(door, *extra), ALU), xd
        K.put(s.tr, first, g.T(xd - x_first, 0.0, 0.0))
    K.put(s.tr, Part("TOOLBOX", K.one(body), ALU))
    return True


def mats(s: Slot, count: int, size: float, thick: float) -> bool:
    """Plates for under the stabilisers, on edge in a rack."""
    q = min(size, s.z1 - s.z0 - 30.0, s.x1 - s.x0 - 50.0)
    x = s.take(q + 50.0) if q >= 320.0 else None
    if x is None:
        return False
    side = s.side
    deep = count * (thick + 3.0) + 6.0
    ya = s.y1 - 16.0 - deep
    z0 = s.z1 - q - 20.0
    rack = [_sbox(side, x, ya - 10.0, z0 - 12.0, q + 50.0, s.y1, 12.0), _sbox(side, x, ya - 10.0, z0 - 12.0, q + 50.0, ya, q + 20.0),
            _sbox(side, x, s.y1 - 10.0, z0 - 12.0, q + 50.0, s.y1, 110.0),
            _sbox(side, x, ya - 10.0, z0 - 12.0, 10.0, s.y1, 0.45 * q), _sbox(side, x + q + 40.0, ya - 10.0, z0 - 12.0, 10.0, s.y1, 0.45 * q)]
    rack += s.arms(x, q + 50.0, s.z1 - 150.0, ya - 1.0)
    K.put(s.tr, Part("MAT RACK", K.one(*rack), STEEL_BOX))
    prof = D.round_rect(q, q, 0.10 * q)
    y0 = -thick / 2
    plate = D.across(prof, y0, y0 + thick, (0.0, 0.0, 0.0))
    plate = g.cut(plate, D.across(D.round_rect(0.24 * q, 38.0, 18.0, (0.0, 0.5 * q - 62.0)), y0 - 1, y0 + thick + 1, (0.0, 0.0, 0.0)))
    p = Part("SPREADER PLATE", plate, MAT)
    for k in range(count):
        K.put(s.tr, p, g.T(x + 25.0 + q / 2, side * (ya + 4.0 + (k + 0.5) * (thick + 3.0)), z0 + 1.0 + q / 2))
    return True


def oil_cooler(s: Slot, w: float) -> bool:
    """A radiator with its fan behind a guard, looking out from under the bed."""
    w = min(w, s.z1 - s.z0)
    x = s.take(w)
    if x is None:
        return False
    side, ya, yb = s.side, s.y1 - 230.0, s.y1 - 10.0
    xm, zm, r = x + w / 2, s.z1 - w / 2, 0.41 * w
    u = (0.0, float(side), 0.0)
    y = lambda v: side * v                                                                           # noqa: E731
    body = g.cut(_sbox(side, x, ya, s.z1 - w, w, yb, w), g.cyl(r, 150.0, (xm, y(yb - 140.0), zm), u))
    fins = [_sbox(side, x + 14.0, ya - 12.0, s.z1 - w + 14.0 + k * (w - 48.0) / 6, w - 28.0, ya + 5.0, 20.0) for k in range(7)]
    K.put(s.tr, Part("OIL COOLER", K.one(g.fuse(body, *fins, *s.arms(x, w, s.z1 - 150.0, ya + 2.0))), STEEL_BOX))
    blades = [g.cyl(0.24 * r, 60.0, (xm, y(yb - 130.0), zm), u)]
    for k in range(7):
        b = g.xform(g.box(0.10 * r, -5.0, -0.17 * r, 0.80 * r, 10.0, 0.34 * r), g.Rot((1, 0, 0), 32.0 * side))
        blades.append(g.xform(b, g.T(xm, y(yb - 95.0), zm) @ g.Rot((0, 1, 0), 360.0 * k / 7)))
    K.put(s.tr, Part("COOLER FAN", K.one(*blades), K.STEEL))
    rings = [g.revolve([(q - 3.0, 0.0), (q + 3.0, 0.0), (q + 3.0, 7.0), (q - 3.0, 7.0)], (xm, y(yb + 0.5), zm), u) for q in
             (1.03 * r, 0.80 * r, 0.57 * r, 0.34 * r)]
    bars = [g.box(xm - 1.03 * r, min(y(yb + 0.5), y(yb + 7.5)), zm - 4.0, 2.06 * r, 7.0, 8.0),
            g.box(xm - 4.0, min(y(yb + 0.5), y(yb + 7.5)), zm - 1.03 * r, 8.0, 7.0, 2.06 * r)]
    K.put(s.tr, Part("COOLER GRILLE", K.one(*rings, *bars), D.BLACK))
    return True


def extinguisher(s: Slot) -> bool:
    x = s.take(210.0)
    if x is None:
        return False
    side, r = s.side, 78.0
    h = min(520.0, s.z1 - s.z0 - 40.0)
    xm, ym, z0 = x + 105.0, side * (s.y1 - 110.0), s.z1 - h - 20.0
    hold = [_sbox(side, x + 5.0, s.y1 - 205.0, z0 - 12.0, 200.0, s.y1 - 15.0, 11.0),
            _sbox(side, x + 5.0, s.y1 - 215.0, z0 - 12.0, 200.0, s.y1 - 204.0, h),
            _sbox(side, x + 5.0, s.y1 - 26.0, z0 - 12.0, 200.0, s.y1 - 15.0, 60.0)]
    K.put(s.tr, Part("EXTINGUISHER BRACKET", K.one(*hold, *s.arms(x, 210.0, s.z1 - 150.0, s.y1 - 206.0)), STEEL_BOX))
    b = 0.72 * h
    body = g.revolve([(0, 0), (0.9 * r, 0), (r, 12.0), (r, b), ("arc", (0.75 * r, b + 0.55 * r), (0.30 * r, b + 0.72 * r)),
                      (0.30 * r, b + 0.90 * r), (0, b + 0.90 * r)], (xm, ym, z0))
    K.put(s.tr, Part("FIRE EXTINGUISHER", body, FIRE))
    zt = z0 + b + 0.90 * r
    K.put(s.tr, Part("EXTINGUISHER VALVE", g.fuse(g.cyl(0.24 * r, 34.0, (xm, ym, zt + 0.5)), g.box(xm - 85.0, ym - 9.0, zt + 24.0, 110.0, 18.0, 9.0)),
                     D.BLACK))
    return True


def chocks(s: Slot) -> bool:
    """Two wheel chocks in their holder."""
    x = s.take(270.0)
    if x is None:
        return False
    side = s.side
    z0 = s.z1 - 400.0
    shelf = [_sbox(side, x, s.y1 - 200.0, z0 + dz - 10.0, 270.0, s.y1 - 20.0, 10.0) for dz in (0.0, 205.0)]
    lips = [_sbox(side, x, s.y1 - 30.0, z0 + dz - 10.0, 270.0, s.y1 - 20.0, 45.0) for dz in (0.0, 205.0)]
    back = _sbox(side, x, s.y1 - 210.0, z0 - 10.0, 270.0, s.y1 - 199.0, 395.0)
    K.put(s.tr, Part("CHOCK HOLDER", K.one(*shelf, *lips, back, *s.arms(x, 270.0, s.z1 - 150.0, s.y1 - 201.0)), STEEL_BOX))
    prof = [(-125.0, 0.0), (125.0, 0.0), (125.0, 40.0), (105.0, 170.0), (70.0, 170.0), ("arc", (0.0, 70.0), (-125.0, 30.0))]
    p = Part("WHEEL CHOCK", D.across(prof, -75.0, 75.0), D.YELLOW)
    for dz in (0.0, 205.0):
        K.put(s.tr, p, g.T(x + 135.0, side * (s.y1 - 112.0), z0 + dz + 1.0))
    return True


def under_bed(tr: Asm, t, left: tuple, right: tuple) -> tuple:
    """Fills what the tanks leave free between the axles; ``left`` / ``right`` = (x0, x1, y0, y1, z0, z1). Returns the x
    where each side is empty from (the side guard's)."""
    n = level(t.moment)
    a, b = Slot(tr, t, 1, *left), Slot(tr, t, -1, *right)
    size = max(380.0, 2.1 * t.pad_r)
    room = a.x1 - a.x0 - size - 50.0 - GAP                     # (a short truck: a smaller box, so that the rack fits too)
    toolbox(a, max(440.0, min((560.0, 640.0, 760.0, 1080.0)[n], room)))
    mats(a, (2, 4, 4, 4)[n], size, (40.0, 45.0, 55.0, 60.0)[n])
    if n:
        oil_cooler(b, (0.0, 420.0, 480.0, 540.0)[n])
    if b.x1 - b.x0 > 480.0 + 4 * GAP + 440.0:                  # room for a second box beside the two small things
        toolbox(b, min(760.0, b.x1 - b.x0 - 480.0 - 3 * GAP))
    extinguisher(b)
    chocks(b) or chocks(a)
    return a.x0, b.x0


# ---------------------------------------------------------------------------------------------------------------------
# on the bed

def _chain(strands: int, drop: float, d: float):
    """A chain sling on a peg: a ring over it (its top inside at 0, 0, 0), ``strands`` chains down, a hook at each end.
    Links are flat rings that hold on to each other: one solid."""
    def link(L, B, t, x, y, z, turn):
        s = g.cut(D.across(D.round_rect(B, L, 0.5 * B - 0.1), -t / 2, t / 2), D.across(D.round_rect(B - 2 * t, L - 2 * t, 0.5 * B - t - 0.1), -t, t))
        return g.xform(s, g.T(x, y, z - L / 2) @ g.Rot((0, 0, 1), 90.0 * turn))
    pieces = [link(120.0, 74.0, 13.0, 0.0, 0.0, 15.0, 1)]             # (round over a flat peg: 2 mm up)
    L, B = 4.6 * d, 3.3 * d
    n = max(3, int((drop - 200.0) / (L - 2 * d + 2.0)))
    for k in range(strands):
        y = (k - (strands - 1) / 2.0) * 1.05 * B
        z = -105.0 + d + 2.0
        for j in range(n):
            pieces.append(link(L, B, d, 0.0, y, z, j % 2))
            z -= L - 2 * d + 2.0
        hook = g.revolve([(17.0, -8.0), (33.0, -8.0), (33.0, 8.0), (17.0, 8.0)], (0.0, y, z - 26.0), (1, 0, 0))
        pieces.append(g.cut(hook, g.box(-20.0, y + 14.0, z - 26.0, 40.0, 40.0, 14.0)))
    return K.one(*pieces)


def _sling(drop: float, w: float):
    """A round sling hung double over a peg (its top inside at 0, 0, 0)."""
    B, t = 118.0, 13.0
    out = D.across(D.round_rect(B, drop, 0.42 * B), -w / 2, w / 2)
    ins = D.across(D.round_rect(B - 2 * t, drop - 2 * t, 0.42 * B - t), -w, w)
    return g.xform(g.cut(out, ins), g.T(0.0, 0.0, t - drop / 2) @ g.Rot((0, 0, 1), 90.0))


def on_headboard(tr: Asm, t, x: float, zf: float, top: float) -> None:
    """A rail with pegs behind the headboard: chains and round slings."""
    n = level(t.moment)
    W = t.width
    z = top - 75.0
    drop = z - zf - 25.0
    if drop < 230.0:
        return
    hang = [("C", 2), ("S", 0), ("S", 1), ("C", 2)] + ([("S", 2), ("C", 2)] if n else []) + ([("S", 3), ("C", 2), ("S", 1)] if n > 1 else [])
    span = min(W - 260.0, 215.0 * len(hang))
    hang = hang[:max(1, int(span // 180.0))]
    step = span / len(hang)
    ys = [-span / 2 + (k + 0.5) * step for k in range(len(hang))]
    pegs = [g.box(x + 0.5, -span / 2, z - 35.0, 9.0, span, 60.0)]
    for y in ys:
        pegs += [g.box(x + 5.0, y - 9.0, z - 10.0, 100.0, 18.0, 10.0), g.box(x + 95.0, y - 9.0, z - 10.0, 10.0, 18.0, 32.0)]
    K.put(tr, Part("HANGING PLATE", K.one(*pegs), STEEL_BOX))
    d = (14.0, 14.0, 16.0, 16.0)[n]
    chain = Part("LIFTING CHAIN", _chain(2, drop, d), K.STEEL)
    slings: dict = {}
    for y, (kind, k) in zip(ys, hang):
        if kind == "C":
            p = chain
        else:
            p = slings.setdefault(k, Part(f"WEBBING LOOP {k + 1} T", _sling(drop - 10.0, 46.0 + 8.0 * k), SLINGS[k]))
        K.put(tr, p, g.T(x + 52.0, y, z + 0.5))


def on_bed(tr: Asm, t, zf: float, top: float) -> None:
    """What lies on the bed behind the headboard: ``zf`` = the floor's upper side, ``top`` = the sides' upper edge."""
    n = level(t.moment)
    W, x0, L = t.width, t.bed_x0 + 41.0, t.rear - t.bed_x0
    on_headboard(tr, t, x0, zf, top)
    x = x0 + 150.0
    yo = W / 2 - 55.0
    ln = min(900.0, yo - 170.0)
    if L > 2400.0:
        # the tool chest on the right, timber along the left side (the chains and slings between them stay in reach)
        h, dep = 0.86 * (top - zf), 460.0
        chest = [g.box(x, -yo, zf + 30.0, dep, ln, h - 30.0), g.box(x - 8.0, -yo - 8.0, zf + 0.72 * h, dep + 16.0, ln + 16.0, 0.28 * h)]
        chest += [g.box(x + 30.0, -yo + f * ln - 40.0, zf + 1.0, dep - 60.0, 80.0, 40.0) for f in (0.15, 0.85)]
        chest += [g.box(x + dep, -yo + f * ln - 25.0, zf + 0.58 * h, 15.0, 50.0, 0.26 * h) for f in (0.25, 0.75)]
        K.put(tr, Part("STORAGE CHEST", K.one(*chest), K.CARRIER_GREY))
        a = 95.0
        lt = min(1100.0 + 250.0 * n, L - 1200.0)
        beam = Part("TIMBER", g.box(0.0, -a, 0.0, lt, a, a), WOOD)
        for i in range(3):
            for j in range(min(3, 1 + n) if i < 2 else 1):
                K.put(tr, beam, g.T(x + 7.0 * ((i + 2 * j) % 3), yo - i * (a + 4.0), zf + 1.0 + j * (a + 1.0)))
        if yo - 300.0 > 160.0:                                 # traffic cones, one over the other
            c = [g.box(-150.0, -150.0, 0.0, 300.0, 300.0, 28.0)]
            prof = [(0.0, 20.0)]
            for k in range(3):
                prof += [(118.0, 20.0 + 62.0 * k), (100.0, 80.0 + 62.0 * k)]
            prof += [(28.0, 440.0), (0.0, 440.0)]
            K.put(tr, Part("TRAFFIC CONE", g.fuse(*c, g.revolve(prof)), CONE), g.T(x + 200.0, 0.0, zf + 1.0))
        remote_control(tr, (x + 200.0, -yo + 0.5 * ln, zf + h + 0.5))
        x += max(dep, lt) + 60.0
    # lashing rings in the floor along both sides
    ring = K.one(g.box(-45.0, -30.0, 0.0, 90.0, 60.0, 5.0), g.box(-30.0, -12.0, 0.0, 60.0, 24.0, 14.0),
                 g.xform(g.cut(g.cyl(38.0, 9.0), g.cyl(27.0, 11.0, (0, 0, -1.0))), g.T(0.0, 32.0, 4.0)))
    ring = Part("LASHING RING", ring, K.STEEL)
    m = max(2, int((t.rear - x - 200.0) // 1100.0))
    for k in range(m):
        xr = x + 150.0 + k * (t.rear - x - 450.0) / max(1, m - 1)
        K.put(tr, ring, g.T(xr, -(W / 2 - 190.0), zf + 0.5))
        K.put(tr, ring, g.T(xr, W / 2 - 190.0, zf + 0.5) @ g.Rot((0, 0, 1), 180.0))
    room = t.rear - 90.0 - x
    if n and room > 1700.0:
        ladder(tr, x + 40.0, min(3600.0, room - 80.0), -(W / 2 - 52.0), zf)
    if n > 1 and room > 1700.0:
        spreader(tr, x + 150.0, min(2400.0 + 600.0 * (n - 2), room - 400.0), zf)
    winches(tr, t, n)


def remote_control(tr: Asm, at) -> None:
    """The radio remote control: a box with sticks and a bow round it."""
    body = g.fuse(g.box(-85.0, -160.0, 0.0, 170.0, 320.0, 95.0), g.box(-105.0, -150.0, 40.0, 210.0, 300.0, 24.0),
                  *[g.cyl(9.0, 45.0, (20.0, y, 90.0)) for y in (-105.0, -50.0, 50.0, 105.0)],
                  *[g.sphere(15.0, (20.0, y, 140.0)) for y in (-105.0, -50.0, 50.0, 105.0)], g.cyl(16.0, 22.0, (-45.0, 0.0, 90.0)))
    K.put(tr, Part("RADIO CONTROL BOX", K.one(body), D.YELLOW), g.T(*at))


def ladder(tr: Asm, x: float, length: float, y: float, zf: float) -> None:
    """A ladder on its edge along the bed's right side."""
    h = 340.0
    rungs = max(4, int(length // 330.0))
    s = [g.box(0.0, 0.0, 0.0, length, 25.0, 60.0), g.box(0.0, 0.0, h - 60.0, length, 25.0, 60.0)]
    s += [g.box((k + 0.5) * length / rungs - 14.0, 2.0, 55.0, 28.0, 21.0, h - 110.0) for k in range(rungs)]
    K.put(tr, Part("LADDER", K.one(*s), K.STEEL), g.T(x, y, zf + 1.0))


def spreader(tr: Asm, x: float, length: float, zf: float) -> None:
    """A spreader beam on two timbers, with an eye at each end above and below."""
    h, b = 150.0, 130.0
    s = [g.box(0.0, -b / 2, 0.0, length, b, 14.0), g.box(0.0, -b / 2, h - 14.0, length, b, 14.0), g.box(0.0, -5.0, 0.0, length, 10.0, h)]
    eye = lambda px, up: g.cut(D.across(D.hull((px, h / 2), 40.0, (px, h / 2 + up * 120.0), 40.0), -9.0, 9.0),    # noqa: E731
                               g.cyl(20.0, 40.0, (px, -20.0, h / 2 + up * 125.0), (0, 1, 0)))
    s += [eye(px, 1.0) for px in (120.0, length / 2, length - 120.0)]
    K.put(tr, Part("LIFTING BEAM", K.one(*s), K.BOOM_YELLOW), g.T(x, 0.0, zf + 97.0))
    block = Part("TIMBER BLOCK", g.box(-47.5, -200.0, 0.0, 95.0, 400.0, 95.0), WOOD)
    for f in (0.18, 0.82):
        K.put(tr, block, g.T(x + f * length, 0.0, zf + 1.0))


def winches(tr: Asm, t, n: int) -> None:
    """Lashing winches with their rolled strap under the bed's left edge."""
    y = t.width / 2 - 95.0
    zt = t.deck - 1.0
    frame = Part("LASHING WINCH", K.one(g.box(-70.0, -45.0, -8.0, 140.0, 90.0, 8.0), g.box(-70.0, -45.0, -92.0, 8.0, 90.0, 90.0),
                                        g.box(62.0, -45.0, -92.0, 8.0, 90.0, 90.0), g.cyl(26.0, 30.0, (62.0, 0.0, -52.0), (1, 0, 0))), K.STEEL)
    roll = Part("LASHING STRAP", g.cyl(36.0, 120.0, (-60.0, 0.0, -50.0), (1, 0, 0)), STRAP)
    m = 2 + n
    a = t.bed_x0 + 500.0
    for k in range(m):
        x = a + k * (t.rear - a - 400.0) / (m - 1)
        if any(abs(x - b) < K.box_half(t.boxes[1]) + 90.0 for b in t.boxes[0]):
            continue
        for p in (frame, roll):
            K.put(tr, p, g.T(x, y, zt))


def outside(tr: Asm, t, zf: float, top: float, stakes: list) -> None:
    """What the bed shows to the road: reflective tape (yellow along the sides, red across the tail), folding steps in the
    drop sides, reversing lamps, a flap behind each last wheel. ``stakes`` = the x's of the bed's stakes."""
    W, x0, x1, zd = t.width, t.bed_x0, t.rear, t.deck
    side = Part("REFLECTIVE TAPE", g.box(0.0, -0.5, 0.0, x1 - x0 - 60.0, 1.0, 50.0), D.YELLOW)
    tail = Part("REFLECTIVE TAPE REAR", g.box(0.0, -W / 2 + 60.0, 0.0, 1.0, W - 120.0, 50.0), FIRE)
    for s in (-1, 1):
        K.put(tr, side, g.T(x0 + 30.0, s * (W / 2 - 7.0), zd + 32.0))
    K.put(tr, tail, g.T(x1 + 0.5, 0.0, zd + 32.0))
    h = top - zf - 150.0
    if h > 180.0:
        frame = D.across(D.round_rect(300.0, h, 24.0), -4.0, 4.0)
        frame = g.cut(frame, D.across(D.round_rect(236.0, h - 74.0, 12.0, (0.0, 10.0)), -5.0, 5.0))
        frame = g.fuse(frame, g.box(-125.0, -2.0, -0.12 * h, 250.0, 4.0, 26.0))
        step = Part("FOLDING STEP", frame, K.STEEL)
        for k in {0, len(stakes) - 2}:
            for s in (-1, 1):
                K.put(tr, step, g.T(0.5 * (stakes[k] + stakes[k + 1]), s * (W / 2 - 7.5), zf + 55.0 + h / 2))
    y = W / 2 - 480.0
    if y - 60.0 > t.half + 20.0:
        lamp = Part("REVERSING LAMP", g.box(0.0, -60.0, 0.0, 40.0, 120.0, 90.0), D.LENS)
        for s in (-1, 1):
            K.put(tr, lamp, g.T(x1 - 61.5, s * y, zd - 165.0))
    last = len(t.axles) - 1
    x = t.axles[last] + t.wheel_r + 72.0
    if min([b - K.box_half(t.boxes[1]) for b in t.boxes[0] if b > x] + [x1]) > x + 20.0:
        ya, yb = t.inner(last), W / 2 - 14.0
        flap = Part("MUD FLAP", g.box(0.0, -0.5 * (yb - ya), 0.0, 8.0, yb - ya, t.z_rail - 240.0), K.RUBBER)
        for s in (-1, 1):
            K.put(tr, flap, g.T(x, s * 0.5 * (ya + yb), 230.0))


def lamps(tr: Asm, t, top: float) -> None:
    """Work lamps on the headboard's corners: they light the bed (from 35 t·m)."""
    if level(t.moment) < 1:
        return
    parts = D.work_lamp(120.0)
    for s in (-1, 1):
        for p in parts:
            K.put(tr, p, g.T(t.bed_x0 + 20.0, s * (t.width / 2 - 140.0), top + 0.5))
