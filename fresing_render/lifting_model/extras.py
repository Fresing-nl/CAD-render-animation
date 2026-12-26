"""What a crawler crane carries besides its steel (task 0807c, owner 22 Dec 2026): storage, safety gear, access, cameras –
and what changes with its size. OpenCascade through ``details.py``; every part one solid, every function a list of ``Part``
in its own frame (mm), ``light`` = few triangles.

What a size gets (``tier``): the sources are in ``tasks/0807-crane-models-upgrade.md``, everything drawn is invented.

====================================  =========  ===========  ===========  ==========
\\                                      < 200 t    200–499 t    500–999 t    ≥ 1,000 t
====================================  =========  ===========  ===========  ==========
tool lockers under the walkways       1          2            3            4
storage platform across from the cab  –          rack         locker+rack  2 lockers+rack
walkway on the boom with a lifeline   –          yes          yes          yes
rails round the house's roof          –          –            yes          yes
coolers on the roof, exhausts         0, 1       1, 1         1, 1         2, 2
portable power pack                   –          –            –            1
====================================  =========  ===========  ===========  ==========

All sizes: self-assembly jacks and ballast on the carbody, steps on the track frames, fuel tank, access ladder, fire extinguishers, load-status lamp, winch and rear camera, mirror, shovel and broom
(for the tracks), stripes on the counterweight's tail, wind meter and aircraft light on the boom's head, hook camera.
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K
from . import details as D

RED, GREEN, SIGNAL = (0.72, 0.06, 0.05), (0.05, 0.45, 0.14), (0.85, 0.10, 0.04)
SLING_GREEN, SLING_YELLOW, SLING_ORANGE = (0.10, 0.42, 0.20), (0.92, 0.72, 0.10), (0.90, 0.36, 0.05)
WOOD = (0.55, 0.38, 0.20)
DARK = (0.24, 0.25, 0.26)
TURN = g.Rot((0, 0, 1), 180.0)

#: names of everything here that a made crane's centres of gravity leave out (its masses are the crane's own numbers)
NAMES: set = set()


def _part(name: str, shape, color) -> Part:
    NAMES.add(name)
    return Part(name, shape, color)


def tier(rated: float) -> int:
    """1 … 4: the size class of a crawler crane by its rated load, t."""
    return 1 + sum(rated >= t for t in (200.0, 500.0, 1000.0))


# ---------------------------------------------------------------------------------------------------------------------
# storage

def locker(w: float, d: float, h: float, doors: int = 2, color=K.CARRIER_GREY, hang: float = 0.0, light: bool = False,
           name: str = "LOCKER") -> list:
    """A steel locker. Frame: its back's middle on y = 0, z = 0 its floor, the doors look along +y. ``hang``: straps on
    its back that reach this far above it (a locker hung under a walkway)."""
    body = g.prism(D.round_rect(w, d, min(25.0, 0.1 * d), (0.0, d / 2)), h)
    if light:
        return [_part(name, g.box(-w / 2, 0, 0, w, d, h), color)]
    dw = (w - 60.0) / doors
    cuts = []
    for k in range(doors):                                # a seam round every door
        x0 = -w / 2 + 30.0 + k * dw + 6.0
        x1, z0, z1 = x0 + dw - 12.0, 0.07 * h, 0.90 * h
        cuts.append(g.cut(g.box(x0, d - 6.0, z0, x1 - x0, 12.0, z1 - z0), g.box(x0 + 6, d - 7.0, z0 + 6, x1 - x0 - 12, 14.0, z1 - z0 - 12)))
    s = g.cut(body, *cuts)
    s = g.fuse(s, g.box(-w / 2 - 12, 4.0, h - 1.0, w + 24, d + 14.0, 14.0))                          # the rain lid
    if hang:
        s = g.fuse(s, *[g.box(q * 0.32 * w - 30, 5.0, 0.6 * h, 60, 12.0, 0.4 * h + 13.0 + hang) for q in (-1, 1)])
    out = [_part(name, s, color)]
    hs = []
    for k in range(doors):                                # a sunk plate with its swing handle on every door
        x = -w / 2 + 30.0 + (k + (0.82 if k % 2 == 0 else 0.18)) * dw
        hs.append(g.fuse(g.box(x - 22, d + 0.5, 0.44 * h, 44, 5.0, 130), g.box(x - 9, d + 4.5, 0.44 * h + 15, 18, 16.0, 100)))
    out += [_part("LOCKER LATCH", q, D.BLACK) for q in hs]
    return out


def _loop(w: float, h: float, r: float, light: bool):
    """An endless loop hanging from the origin: a bar of radius r round two half circles ``w`` apart, ``h`` long."""
    a = w / 2
    n = (0.0, 1.0, 0.0)
    if light:
        return g.fuse(*[g.box(sx * a - r, -r, -h + a, 2 * r, 2 * r, h - 2 * a) for sx in (-1, 1)],
                      *[g.box(-a - r, -r, z - r, 2 * a + 2 * r, 2 * r, 2 * r) for z in (-a, -h + a)])
    top = g.torus_piece((0, 0, -a), n, (a, 0, -a), -math.pi, r)
    low = g.torus_piece((0, 0, -h + a), n, (a, 0, -h + a), math.pi, r)
    return g.fuse(top, low, *[g.cyl(r, h - 2 * a, (sx * a, 0, -h + a)) for sx in (-1, 1)])


def shackle(s: float, light: bool = False) -> Part:
    """A bow shackle ``s`` between its pin and its crown, hanging by its bow from the origin (the bar under the bow)."""
    r, a = 0.13 * s, 0.36 * s
    n = (0.0, 1.0, 0.0)
    bow = g.torus_piece((0, 0, -a), n, (a, 0, -a), -math.pi, r)
    legs = [g.cyl(r, s - a, (sx * a, 0, -s)) for sx in (-1, 1)]
    ears = [g.cyl(0.24 * s, 2.0 * r, (sx * a - r, 0, -s), (1, 0, 0)) for sx in (-1, 1)]
    pin = g.cyl(0.13 * s, 2 * a + 5.0 * r, (-a - 2.5 * r, 0, -s), (1, 0, 0))
    return _part("SHACKLE", g.fuse(bow, *legs, *ears, pin), K.STEEL if s < 160 else RED)


def sling_rack(w: float, h: float = 1050.0, light: bool = False) -> list:
    """A rack for lifting gear: a frame with arms, round slings and wire rope slings over them, shackles on the lower bar.
    Frame: its feet on z = 0, its back on y = 0, the arms along +y, ``w`` wide (along x) round the origin, 300 deep."""
    q = 50.0
    fr = [g.box(sx * (w / 2 - q / 2) - q / 2, 0, 0, q, q, h) for sx in (-1, 1)]
    fr += [g.box(sx * (w / 2 - q / 2) - q / 2, 0, 0, q, 300.0, 12.0) for sx in (-1, 1)]
    fr += [g.box(-w / 2 + 1, 0, h - q, w - 2, q, q), g.box(-w / 2 + 1, 0, 0.34 * h, w - 2, q, q)]
    n = max(3, int((w - 160.0) // 230.0))
    xs = [-(w - 160.0) / 2 + (k + 0.5) * (w - 160.0) / n for k in range(n)]
    ra = 14.0
    for x in xs:                                          # an arm with an upstand at its end
        fr += [g.cyl(ra, 220.0, (x, 40.0, h - q / 2), (0, 1, 0)), g.cyl(ra, 60.0, (x, 246.0, h - q / 2 - 5.0))]
        fr += [g.cyl(9.0, 110.0, (x, 40.0, 0.34 * h + q / 2), (0, 1, 0))]
    out = [_part("SLING RACK", K.one(fr[4], *fr[:4], *fr[5:]), K.CARRIER_GREY)]
    zt = h - q / 2 + ra                                   # what hangs rests on the arm's top
    colours = [SLING_GREEN, SLING_YELLOW, None, SLING_ORANGE, None]
    for k, x in enumerate(xs):
        col = colours[k % len(colours)]
        long = (0.52 + 0.06 * (k % 3)) * h
        if col is not None:                               # two round slings on one arm
            r = 17.0
            s = _part("SOFT LOOP", g.xform(_loop(120.0, long, r, light), g.T(0, 0, r + 1.0)), col)
            out += [Part(s.name, g.xform(s.shape, g.T(x, y, zt)), col) for y in (95.0, 150.0)]
        else:
            r = 9.0
            s = _part("WIRE ROPE SLING", g.xform(_loop(150.0, long, r, light), g.T(0, 0, r + 1.0)), K.ROPE)
            out += [Part(s.name, g.xform(s.shape, g.T(x, y, zt)), K.ROPE) for y in (85.0, 120.0, 155.0)]
        size = (120.0, 150.0, 180.0)[k % 3]
        sh = shackle(size, light)
        out.append(Part(sh.name, g.xform(sh.shape, g.T(x, 100.0, 0.34 * h + q / 2 + 9.0 + 0.13 * size + 1.0)), sh.color))
    return out


def fuel_tank(length: float, d: float, h: float, light: bool = False) -> list:
    """A fuel tank with straps, a filler with its cap and a sight glass. Frame as ``locker``: back on y = 0, z = 0 its foot."""
    r = 0.24 * min(d, h)
    M = g.Frame((-length / 2, d / 2, h / 2), (0, 1, 0), (1, 0, 0))
    s = g.prism(D.round_rect(d, h, r), length, M)
    if light:
        return [_part("FUEL TANK", s, K.CARRIER_GREY)]
    straps = [g.prism(D.round_rect(d + 10, h + 10, r + 5), 50.0, M @ g.T(0, 0, q * length - 25.0)) for q in (0.25, 0.75)]
    lugs = [g.box(-length / 2 + q * length - 25.0, 2.0, 0.7 * h, 50.0, 10.0, 0.3 * h + 40.0) for q in (0.25, 0.75)]
    neck = g.cyl(42.0, 60.0, (0.30 * length, d - 40.0, 0.78 * h), (0, 0.8, 0.6))
    tank = g.fuse(s, *straps, *lugs, neck)
    end = np.array([0.30 * length, d - 40.0, 0.78 * h]) + 60.5 * np.array([0, 0.8, 0.6])
    cap = g.fuse(g.cyl(50.0, 26.0, tuple(end), (0, 0.8, 0.6)), g.cyl(14.0, 40.0, tuple(end), (0, 0.8, 0.6)))
    return [_part("FUEL TANK", tank, K.CARRIER_GREY), _part("FUEL CAP", cap, D.BLACK)]


# ---------------------------------------------------------------------------------------------------------------------
# safety, access

def extinguisher(light: bool = False) -> list:
    """A 6 kg fire extinguisher in its stand. Frame: the stand on z = 0, its back on x = 0, it looks along +x."""
    r, z0 = 75.0, 160.0
    stand = g.fuse(g.box(0, -60, 0, 210, 120, 8), g.box(0, -45, 0, 8, 90, 640), g.box(4, -45, z0 - 14, 180, 90, 10))
    b = g.revolve([(0, z0), (r, z0), (r, z0 + 380), ("arc", (0.72 * r, z0 + 435), (22, z0 + 460)), (22, z0 + 490), (0, z0 + 490)], (100, 0, 0))
    out = [_part("EXTINGUISHER STAND", stand, D.BLACK), _part("FIRE EXTINGUISHER", b, RED)]
    if not light:
        z1 = z0 + 491.0
        head = g.fuse(g.cyl(17, 34, (100, 0, z1)), g.box(88, -9, z1 + 20, 125, 18, 9), g.box(88, -9, z1 + 33, 105, 18, 8), g.box(88, -9, z1 + 15, 24, 18, 25))
        out.append(_part("EXTINGUISHER VALVE", head, D.BLACK))
    return out


def status_lamp(light: bool = False) -> list:
    """The load-status lamp the people round the crane read: green, amber, red on a post. Stands on z = 0."""
    r = 38.0
    out = [_part("STATUS LAMP POST", g.fuse(g.cyl(55, 10), g.cyl(12, 210), g.cyl(r + 3, 14, (0, 0, 200))), D.BLACK)]
    for k, (n, col) in enumerate((("GREEN", GREEN), ("AMBER", D.AMBER), ("RED", SIGNAL))):
        z = 215.0 + 72.0 * k
        out.append(_part(f"STATUS LAMP {n}", g.cyl(r, 68, (0, 0, z)) if light else
                         g.revolve([(0, z), (r, z), (r, z + 60), (r - 8, z + 68), (0, z + 68)]), col))
    out.append(_part("STATUS LAMP CAP", g.revolve([(0, 431), (r + 3, 431), (r + 3, 443), (0, 452)]), D.BLACK))
    return out


def camera(light: bool = False) -> list:
    """A small camera on its foot: stands on z = 0, looks along +x and a little down."""
    M = g.T(0, 0, 105) @ g.Rot((0, 1, 0), 18.0)
    body = g.xform(g.fuse(g.box(-60, -32, -30, 115, 64, 60), g.box(-60, -40, 29, 145, 80, 6)), M)
    foot = g.fuse(g.cyl(38, 8), g.cyl(11, 85))
    return [_part("CAMERA", g.fuse(body, foot), D.WHITE), _part("CAMERA LENS", g.xform(g.cyl(23, 12, (55.5, 0, 0), (1, 0, 0)), M), D.BLACK)]


def wind_meter(light: bool = False) -> list:
    """The wind meter: a post, three cups on arms, a vane. Stands on z = 0, 700 mm high."""
    post = g.fuse(g.cyl(30, 8), g.cyl(13, 640), g.box(-6, -5, 470, 230, 10, 14), g.box(150, -3, 440, 90, 6, 90))
    hub = [g.cyl(17, 40, (0, 0, 641))]
    for k in range(3):
        a = 2 * math.pi * k / 3
        u, v = np.array([math.cos(a), math.sin(a), 0.0]), np.array([-math.sin(a), math.cos(a), 0.0])
        c = 118.0 * u + np.array([0, 0, 660.0])
        hub.append(g.cyl(5, 100, (10.0 * u[0], 10.0 * u[1], 660.0), tuple(u)))
        hub.append(g.cone(36.0, 14.0, 38.0, tuple(c + 0.0 * v), tuple(v)) if light else
                   g.cut(g.sphere(38.0, tuple(c)), g.sphere(33.0, tuple(c)), g.box_c(tuple(c - 50.0 * v), (100, 100, 100)) if k == 0 else
                         g.xform(g.box(-60, -60, -100, 120, 120, 100), g.on_axis(tuple(c), tuple(v)))))
    return [_part("WIND METER POST", post, D.BLACK), _part("WIND METER", g.fuse(*hub), D.BLACK)]


def tools_on_rail() -> list:
    """A shovel and a broom for the tracks, standing beside each other. Frame: on z = 0, 260 along x, 60 deep along y."""
    sh = g.fuse(g.cyl(16, 1000, (0, 0, 280)), g.box(-65, -14, 1255, 130, 28, 26), g.box(-105, -4, 5, 210, 8, 290), g.cyl(22, 70, (0, 0, 250)))
    br = g.cyl(14, 1220, (260, 0, 140))
    head = g.box(110, -28, 90, 300, 56, 50)
    hair = g.box(116, -24, 5, 288, 48, 84)
    return [_part("SHOVEL", sh, K.STEEL), _part("BROOM", g.fuse(br, head), WOOD), _part("BROOM HAIR", hair, SIGNAL)]


# ---------------------------------------------------------------------------------------------------------------------
# machinery

def cooler(s: float, light: bool = False) -> list:
    """An oil cooler with its fan, ``s`` square. Stands on z = 0, blows up."""
    h, r = 0.26 * s, 0.42 * s
    box = g.box(-s / 2, -s / 2, 0, s, s, h)
    if light:
        return [_part("COOLER HOUSING", box, D.WHITE)]
    ring = g.tube(r + 0.03 * s, r, 0.07 * s, (0, 0, h - 0.5))
    shell = g.fuse(g.cut(box, g.cyl(r, h, (0, 0, 0.35 * h))), ring)
    bars = [g.box(-r - 0.012 * s, y - 0.008 * s, h + 0.05 * s, 2 * r + 0.024 * s, 0.016 * s, 0.012 * s) for y in np.linspace(-0.09, 0.09, 3) * s]
    bars += [g.box(-0.012 * s, -r - 0.012 * s, h + 0.05 * s, 0.024 * s, 2 * r + 0.024 * s, 0.012 * s)]
    fan = [g.cyl(0.10 * s, 0.35 * h, (0, 0, 0.40 * h))]
    for k in range(6):
        fan.append(g.xform(g.box(0.05 * s, -0.09 * s, -0.012 * s, r - 0.07 * s, 0.18 * s, 0.024 * s), g.T(0, 0, 0.58 * h) @ g.Rot((0, 0, 1), 60.0 * k) @ g.Rot((1, 0, 0), 24.0)))
    return [_part("COOLER HOUSING", g.fuse(shell, *bars), D.WHITE), _part("COOLER FAN", g.fuse(*fan), D.BLACK)]


def jack(z_low: float, z_top: float, d: float, light: bool = False) -> list:
    """A self-assembly jack, pulled up for work: its bracket on x = 0 (the carbody's face), the barrel upright in front of
    it, the foot ``z_low`` above the ground. Frame: z = the ground's."""
    r = d / 2
    x = r + 70.0
    zb = z_low + 0.30 * (z_top - z_low)
    barrel = g.fuse(g.cyl(r, z_top - zb, (x, 0, zb)), g.cyl(1.18 * r, 0.10 * (z_top - zb), (x, 0, zb)), g.cyl(0.6 * r, 14.0, (x, 0, z_top - 1.0)))
    hgt = z_top - zb
    for z in (zb + 0.18 * hgt, zb + 0.66 * hgt):
        barrel = g.fuse(barrel, g.box(1.0, -1.25 * r, z, x - 1.0, 2.5 * r, 0.16 * hgt))
    rod = g.fuse(g.cyl(0.62 * r, zb - z_low - 40.5, (x, 0, z_low + 40)), g.sphere(0.72 * r, (x, 0, z_low + 40)) if not light else g.cyl(0.7 * r, 40, (x, 0, z_low + 10)))
    foot = g.fuse(g.box(x - 1.5 * r, -1.5 * r, z_low - 30, 3 * r, 3 * r, 24), g.cyl(1.05 * r, 34, (x, 0, z_low - 20)))
    foot = g.cut(foot, g.sphere(0.72 * r + 1.0, (x, 0, z_low + 40)) if not light else g.cyl(0.7 * r + 1.0, 60, (x, 0, z_low + 9)))
    return [_part("ASSEMBLY JACK CYLINDER BARREL", barrel, K.BOOM_YELLOW), _part("ASSEMBLY JACK CYLINDER ROD", rod, K.CHROME),
            _part("ASSEMBLY JACK PAD", foot, K.CARRIER_GREY)]


def power_pack(light: bool = False) -> list:
    """A portable power pack for rigging: engine, tank and hose reel in a tube frame, 1,300 x 700 x 1,050. Stands on z = 0,
    its middle at the origin, its front along +y."""
    w, d, h, r = 1300.0, 700.0, 1050.0, 22.0
    if light:
        return [_part("POWER PACK", g.box(-w / 2, -d / 2, 0, w, d, h), K.CARRIER_GREY)]
    fr = [g.box(sx * (w / 2 - r) - r, sy * (d / 2 - r) - r, 0, 2 * r, 2 * r, h) for sx in (-1, 1) for sy in (-1, 1)]
    fr += [g.box(-w / 2 + 1, sy * (d / 2 - r) - r, z, w - 2, 2 * r, 2 * r) for sy in (-1, 1) for z in (60.0, h - 2 * r)]
    fr += [g.box(sx * (w / 2 - r) - r, -d / 2 + 1, z, 2 * r, d - 2, 2 * r) for sx in (-1, 1) for z in (60.0, h - 2 * r)]
    floor = g.box(-w / 2 + 2, -d / 2 + 2, 62.0, w - 4, d - 4, 40.0)
    engine = g.cut(g.box(-w / 2 + 70, -d / 2 + 70, 103.0, 640, d - 140, 620), *[g.box(-w / 2 + 120, d / 2 - 82.0, 200.0 + 70 * k, 540, 30, 28) for k in range(6)])
    tank = g.box(w / 2 - 480, -d / 2 + 70, 103.0, 400, d - 140, 420)
    return [_part("POWER PACK FRAME", K.one(floor, *fr), K.BOOM_YELLOW), _part("POWER PACK ENGINE", engine, D.WHITE),
            _part("POWER PACK TANK", tank, K.CARRIER_GREY)]


def catwalk(length: float, w: float, light: bool = False, post: float = 950.0) -> list:
    """A walkway on a boom section and its lifeline. Frame: x along it from 0, y across (0 … w), z = 0 its underside; the
    lifeline's posts stand on its outer edge."""
    t = 34.0
    if light:
        return [_part("BOOM WALKWAY", g.box(0, 0, 0, length, w, t), DARK)]
    n = max(4, int(length // 420.0))
    p = length / n
    deck = [g.box(0, y, 0, length, 26.0, t) for y in (0.0, w - 26.0)]
    deck += [g.box(max(0.0, k * p - 0.36 * p), 1.0, t - 9.0, min(0.72 * p, length - max(0.0, k * p - 0.36 * p)), w - 2.0, 8.0) for k in range(n + 1)]
    out = [_part("BOOM WALKWAY", K.one(deck[0], *deck[1:], *[g.box(k * p - 14 if 0 < k < n else (0 if k == 0 else length - 28), 1.0, 2.0, 28, w - 2.0, t - 10.0) for k in range(n + 1)]), DARK)]
    ends = (0.06 * length, 0.94 * length)
    posts = [g.cyl(17.0, post, (x, w - 45.0, t + 0.5)) for x in ends]
    wire = g.cyl(6.0, 0.88 * length, (ends[0], w - 45.0, t + post - 40.0), (1, 0, 0))
    out.append(_part("BOOM LIFELINE", g.fuse(wire, *posts, *[g.box(x - 40, w - 85.0, t + 0.5, 80, 80, 10) for x in ends]), K.BOOM_YELLOW))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# where they go on a crawler crane

def _rows(asm: Asm, rows) -> None:
    for part, M in D.upright(rows):
        K.put(asm, part, M)


def on_carbody(low: Asm, c, x0: float, flat: float, z0: float, top: float, light: bool) -> None:
    """Jacks and ballast on the carbody's front and rear faces (``x0`` = the faces' x, ``flat`` = half their flat width)."""
    rows = []
    d = min(190.0, 0.045 * c.gauge)
    if top - 160.0 > 5.0 * d and flat > 3.0 * d:
        kit = jack(150.0, top - 25.0, d, light)
        for sg in (-1, 1):
            for sy in (-1, 1):
                M = g.T(x0, sy * (flat - 0.9 * d), 0) if sg > 0 else g.T(-x0, sy * (flat - 0.9 * d), 0) @ TURN
                rows += [(q, M) for q in kit]
    w, t = 2 * (flat - 2.4 * d - 60.0), 0.075 * c.gauge
    k_n = min(4, max(2, int((top - z0 - 60.0) // 230.0)))
    h = (top - 30.0 - z0 - 30.0) / k_n
    if w > 600.0:
        e = min(20.0, 0.08 * h)
        s = g.box(1.0, -w / 2, 0, t, w, h - 4.0)
        if not light:
            s = g.fuse(g.box(1.0, -w / 2, e, t, w, h - 4.0 - 2 * e), g.box(1.0, -w / 2 + e, 0, t - e, w - 2 * e, h - 4.0))
            s = g.cut(s, *[g.box(0.45 * t, q * 0.30 * w - 90, h - 4.0 - 40.0, 0.35 * t, 180, 60) for q in (-1, 1)])
        slab = _part("CARBODY BALLAST", s, K.COUNTERWEIGHT)
        for sg in (-1, 1):
            for k in range(k_n):
                rows.append((slab, g.T(x0, 0, z0 + 30.0 + k * h) if sg > 0 else g.T(-x0, 0, z0 + 30.0 + k * h) @ TURN))
    _rows(low, rows)


def on_tracks(low: Asm, c, y_plate: float, zs: float, x: float, light: bool) -> None:
    """Steps on both track frames' outer plates (``y_plate``: from the crane's middle), the way up to the walkways."""
    s = _part("TRACK FRAME STEP", g.box(-190, 0, 0, 380, 170, 30) if light else g.fuse(
        g.cut(g.box(-190, 0, 0, 380, 170, 30), *[g.box(-160 + 55 * k, 30, -1, 30, 110, 32) for k in range(6)]),
        g.box(-190, 0, 1, 380, 10, 90), g.box(-190, 158, 1, 380, 12, 50)), DARK)
    xs = (-x, x) if x > 200.0 else (0.0,)
    rows = [(s, g.T(q, y_plate + 0.5, zs)) for q in xs] + [(s, g.T(q, -y_plate - 0.5, zs) @ TURN) for q in xs]
    _rows(low, rows)


def on_upper(up: Asm, c, q: dict, light: bool) -> None:
    """Everything on and under the deck. ``q``: the deck's places from ``crawler._upper``."""
    n = tier(c.rated)
    ft, fy, way = q["ft"], q["fy"], q["way"]
    rows = []

    def put(parts, M):
        rows.extend((p, M) for p in parts)
    # ---- under the walkways: lockers on the right, the tank on the left ------------------------------------------------
    roof = ft - 91.0                                      # the walkways' underside
    floor = max(q["track_top"] + 150.0, q["ring_top"] + 60.0)
    h = min(620.0, roof - floor - 45.0)
    if h > 260.0:
        z = roof - h - 41.0
        depth = min(500.0, way - 90.0)
        x0, x1 = q["house_x0"] + 60.0, q["fx1"] - 80.0
        # a wide turntable reaches out under the walkway: nothing there
        bulge = max(0.0, (q["turn_r"] + 15.0) ** 2 - (fy + 30.0) ** 2) ** 0.5
        free = lambda x, half: bulge == 0.0 or abs(x) - half > bulge                                   # noqa: E731
        w = min(1150.0 if n < 3 else 1450.0, (x1 - x0) / max(1, n) - 60.0)
        if w > 450.0:
            kit = locker(w, depth, h, 2 if w > 800.0 else 1, hang=26.0, light=light)
            for k in range(n):
                x = x1 - (k + 0.5) * (x1 - x0) / n if n > 1 else 0.5 * (x0 + x1)
                if n == 1 and not free(x, w / 2 + 15.0):
                    x = x0 + w / 2 + 15.0
                if free(x, w / 2 + 15.0):
                    put(kit, g.T(x, -fy - 30.0, z) @ TURN)
        long = min(900.0 + 350.0 * n, q["cx0"] - x0 - 100.0)
        if bulge and x0 + 40.0 < bulge:
            long = min(long, -bulge - x0 - 60.0)
        if long > 500.0:
            put(fuel_tank(long, depth, h, light), g.T(x0 + long / 2 + 40.0, fy + 30.0, z))
    # ---- the way up: a short ladder from the cab's platform down to the track ------------------------------------------
    down = roof - (q["track_top"] + 90.0)
    if down > 300.0 and not light:
        put(D.ladder(down, 380.0, 270.0, light=True), g.T(q["dx0"] + 330.0, q["cab_end"] - 60.0, roof - down) @ g.Rot((0, 0, 1), 90.0))
    # ---- by the cab ----------------------------------------------------------------------------------------------------
    if q["cx0"] - 260.0 > q["dx0"] + 70.0:
        put(extinguisher(light), g.T(q["cx0"] - 40.0, q["cab_y"] + 0.30 * q["cwd"], ft + 0.5) @ TURN)
    put(status_lamp(light), g.T(q["cx0"] + 0.20 * q["cl"], q["cab_y"] + 0.80 * q["cwd"], ft + 1.0 + q["ch"] + (12.0 if light else 0.5)))
    put(D.mirror(220.0, 420.0, 420.0, light), g.T(q["cx0"] + q["cl"] + 110.0, q["cab_end"] - 35.0 + 23.0, ft + 820.0))
    if not light and q["side_l"]:
        put(tools_on_rail(), g.T(0.5 * (q["house_x0"] + q["dx0"]) - 130.0, fy + 1.0 + way - 120.0, ft + 0.5))
    if q["store"]:                                        # the storage platform: a rack, lockers beside it
        x0, x1, y = q["store"]
        rack = min(1500.0, x1 - x0 - 260.0 if n == 2 else 1300.0)
        put(sling_rack(rack, light=light), g.T(x1 - 130.0 - rack / 2, y, ft + 0.5))
        room = x1 - 130.0 - rack - 120.0 - (x0 + 130.0)
        if n >= 3 and room > 500.0:
            m = n - 2
            if n == 4 and room > 3000.0:                  # its rigging crew's own power pack beside them
                room -= 1420.0
                put(power_pack(light), g.T(x0 + 130.0 + room + 40.0 + 650.0, y + 350.0, ft + 0.5))
            lw = room / m - 40.0 * (m - 1)
            kit = locker(lw, 620.0, 1150.0 if n == 3 else 1500.0, 2, light=light, name="STORAGE LOCKER")
            for k in range(m):
                put(kit, g.T(x0 + 130.0 + (k + 0.5) * room / m, y, ft + 0.5))
    # ---- the house's roof ----------------------------------------------------------------------------------------------
    hx0, hx1, hy, hh, dy = q["house_x0"], q["house_x1"], q["hw"], q["house_h"], q["house_y"]
    L, zr = hx1 - hx0, ft + hh + (0.0 if light else 25.5)
    cam = camera(light)
    put(cam, g.T(hx1 - 130.0, dy + 0.25 * hy, zr))
    put(cam, g.T(hx0 + min(130.0, 0.09 * L), dy + (0.0 if L > 1500.0 else 0.7 * hy), zr) @ TURN)
    if n >= 2 and not light:
        many = 2 if n == 4 else 1
        s = min(0.36 * L, (0.84 if many == 1 else 0.41) * hy)
        for k in range(many):
            put(cooler(s, light), g.T(hx0 + 0.35 * L, dy + ((k - 0.5) * 0.45 * hy if many == 2 else 0.0), ft + hh + 110.5))
    _rows(up, rows)


def stripes_on_tail(cwa: Asm, x: float, w: float, z: float, h: float) -> None:
    """Hazard stripes on the counterweight base's rear edge (the tail that swings), at both ends."""
    b = min(0.22 * w, 1400.0)
    s = _part("WARNING STRIPE", D.stripe_box(b, h - 24.0, 3.0), D.BLACK)
    for y in (0.44 * w, -0.44 * w + b):
        K.put(cwa, Part(s.name, g.xform(s.shape, g.Frame((0, 0, 0), (0, -1, 0), (-1, 0, 0))), s.color), g.T(x - 0.5, y, z + 12.0))


def on_head(asm: Asm, F, xa: float, y_top: float, z_top: float, y_low: float, z_low: float, light: bool) -> None:
    """Wind meter and aircraft light upright beside the head's top beam, the hook camera under its lower one. ``F``: the
    boom's frame, ``xa`` the beams' middle along it, ``y_*`` half their lengths, ``z_*`` a height on each."""
    p = (F @ np.array([xa, y_top + 1.0, z_top, 1.0]))[:3]
    arm = _part("HEAD LAMP BRACKET", g.fuse(g.box(-45, 0, -20, 90, 330, 16), g.box(-45, 0, -110, 90, 14, 100)), K.BOOM_YELLOW)
    rows = [(arm, g.T(*p))]
    top = p + [0.0, 0.0, -3.5]
    rows += [(q, g.T(*(top + [0.0, 270.0, 0.0]))) for q in wind_meter(light)]
    rows += [(_part("AIRCRAFT LAMP" if "BASE" not in q.name else "AIRCRAFT LAMP BASE", q.shape, q.color), g.T(*(top + [0.0, 110.0, 0.0])))
             for q in D.beacon(130.0, RED, light=True)]
    p = (F @ np.array([xa, -y_low - 1.0, z_low, 1.0]))[:3]
    if not light:
        body = g.fuse(g.box(-60, -130, -60, 120, 130, 90), g.box(-45, -1, -40, 90, 1, 60))
        rows += [(_part("HOOK CAMERA", body, D.WHITE), g.T(*p)), (_part("HOOK CAMERA LENS", g.cyl(34, 26, (0, -70, -86.5)), D.BLACK), g.T(*p))]
    _rows(asm, rows)
