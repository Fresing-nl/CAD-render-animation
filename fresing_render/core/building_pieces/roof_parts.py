"""Close roof fittings (1018k). Dimensions in metres, references in tasks/1018/close/REF-k.md."""
from __future__ import annotations

import math

from . import FULL
from .mesh import Mesh
from .shell import free

ZINC = ("gutter", "zinc grey")
STEEL = ("frame", "steel dark")
DARK = ("dark", "")
RUST = ("gutter", "iron #724832")
GUTTER = ("gutter", "{gutter}")
STONE = ("sill", "stone grey")
CAPS = (True, True)


def close(sh):
    return getattr(sh, "close", False) or getattr(sh.house, "close", False) or sh.level > FULL


def old(sh):
    return sh.b.care in ("old", "run down")


def outlet(sh, i):
    """Same location for the hole and the pipe. Keep the shoe and clamps clear of openings."""
    if sh.p.on or sh.p.body != "walls" or sh.det.get("downpipes") == "none" or sh.n[i] < 2.2:
        return None
    blocked = [(a - .13, b + .13) for a, b, _, _ in sh.blocked[i]]
    gaps = free(.18, sh.n[i] - .18, blocked)
    if not gaps:
        return None
    return gaps[0][0] if sh.house.number(f"{sh.p.id}/{i}/drain") < .65 else gaps[-1][1]


def supports(a, b, x):
    """Allow room for the drop outlet, itself clamped to the fascia."""
    for lo, hi in ([(a, b)] if x is None else [(a, x - .09), (x + .09, b)]):
        if hi <= lo:
            continue
        n = math.ceil((hi - lo) / .60)
        for k in range(n):
            yield lo + (hi - lo) * (k + .5) / n


def band(sh, i, a, b, profile, look):
    sh.sweep(i, [*profile, profile[0]], look, a, b)


def gutter(sh, i, E, o, z, left, right, look):
    """Rolled bead, open drop, stopped or mitred ends. Work outwards from the fascia."""
    x = outlet(sh, i)
    n = 12

    def arc(r):
        return [(o - r * math.cos(j * math.pi / n), z - r * math.sin(j * math.pi / n)) for j in range(n + 1)]

    outer, inner = arc(.062), arc(.059)
    for row in (outer, inner[::-1]):
        for j, (a, b) in enumerate(zip(row, row[1:])):
            spans = [(None, None)] if x is None or not 4 <= j < 8 else [(None, x - .033), (x + .033, None)]
            for lo, hi in spans:
                sh.sweep(i, [a, b], look, lo, hi, left, right, closed=False, smooth=True)
    for end, way in enumerate((left, right)):
        edge = outer[-1 if end else 0][0]
        bead = [(edge + .006 * math.cos(j * math.pi / 4), z + .006 * math.sin(j * math.pi / 4)) for j in range(9)]
        sh.sweep(i, bead, look, left=left, right=right, smooth=True)
        if way != "mitre":
            u = end * sh.n[i] + sh.past(i, end, o, way)
            band(sh, i, u - .005 * end, u + .005 * (1 - end), arc(.064), look)
    sh.tag("eaves")
    sh.sweep(i, [(E - .023, z - .084), (E, z - .084), (E, z + .036), (E - .023, z + .036), (E - .023, z - .084)],
             ("frame", "{trim}"), left=left, right=right)
    sh.tag("gutter")
    # Collars bridge the lengths, hooks return behind the fascia.
    a = max(.035, sh.past(i, False, o, o if left == "mitre" else left) + .04)
    b = sh.n[i] + min(-.035, sh.past(i, True, o, o if right == "mitre" else right) - .04)
    for j in range(1, math.ceil((b - a) / 3)):
        u = a + 3 * j
        if u < b and (x is None or abs(x - u) > .13):
            band(sh, i, u - .035, u + .035, arc(.067) + arc(.061)[::-1], look)
    for j, u in enumerate(supports(a, b, x)):
        colour = RUST if old(sh) and sh.house.number(f"{sh.p.id}/{i}/hook{j}") < .18 else look
        band(sh, i, u - .013, u + .013, arc(.069) + arc(.062)[::-1], colour)
        band(sh, i, u - .015, u + .015, [(E, z - .078), (E + .009, z - .078), (E + .009, z + .02), (E, z + .02)], colour)
        sh.m.tube([sh.on(i, u, -v, z - .065) for v in (E + .008, E + .015)], .006, STEEL, 6, CAPS)


def box_details(sh, c, i, E, o, z, zb):
    """Dutch timber tray with metal lining, seams and supporting blocks."""
    x = outlet(sh, i)
    c.gutter[i] = ((E + o - .05) / 2, zb)
    sh.tag("gutter")
    for j, u in enumerate(supports(.035, sh.n[i] - .035, x)):
        band(sh, i, u - .03, u + .03, [(0, zb - .14), (.055, zb - .14), (.11, zb - .055),
             (o - .05, zb - .028), (o - .05, zb), (0, zb)], ("frame", "{trim}"))
        if j % 4 == 2:
            band(sh, i, u - .009, u + .009, [(E, z - .091), (o - .05, z - .091), (o - .035, z),
                 (o - .04, z), (o - .056, z - .082), (E, z - .082)], ZINC)


def pipe(sh, i, x, o, z, look, square):
    """A local frame lets the square pipe turn with its wall. The shoe opens above the grate."""
    m = Mesh(sh.m.tag)
    r, n = (.054, 4) if square else (.04, 14)
    y = .095 if sh.det.get("corners") == "pilasters" else .075
    high = z - .16
    low = high - max(.115, abs(o - y))
    if low < .42:
        return
    m.tube([(0, -o, z + .019), (0, -o, z - .025), (0, -o, z - .096)], [r * 1.53, r * 1.42, r * 1.08], look, n)
    # The inside of the neck is visible through the slot.
    m.lathe([(.034, z + .018), (.032, z - .08), (0, z - .08)], DARK, (0, -o), 12, caps=(False, False))
    path = [(0, -o, z - .09), (0, -o, high), (0, -y, low), (0, -y, .183), (0, -y - .11, .093)]
    m.tube(path, r, look, n)
    m.tube([path[-1], (0, -y - .088, .111)], r * .88, DARK, n, caps=(False, True))
    m.tube([(0, -y - .085, .113), path[-1]], [r * 1.12, r * 1.10], look, n)
    m.tube([path[-1], (0, -y - .109, .09382)], [r * 1.10, r * .87], look, n)
    for v, h in [(o, high + .052), (y, low - .06), (y, .25)] + [(y, .25 + 3 * k) for k in range(1, math.ceil((low - .45) / 3))]:
        m.tube([(0, -v, h + dz) for dz in (-.04, -.03, .025, .032, .04)],
               [r, r + .005, r + .005, r + .009, r], look, n)
    count = max(1, math.ceil((low - .25) / 1.8))
    for j in range(count):
        h = .32 + (low - .46) * (j + .25) / count
        metal = RUST if old(sh) and j == 0 else STEEL
        m.box(-.034, .034, -.009, 0, h - .043, h + .043, metal)
        m.tube([(0, -.009, h), (0, -y + .04, h)], .011, metal, 8)
        m.tube([(0, -y, h + dz) for dz in (-.014, -.012, .012, .014)], [r, r + .005, r + .005, r], metal, n)
        for sign in (-1, 1):
            u = .054 * sign
            m.box(u - .016, u + .016, -y - .005, -y + .005, h - .012, h + .012, metal)
            m.tube([(u, -y + .009, h), (u, -y - .012, h)], .007, ZINC, 6, CAPS)
    m.box(-.115, .115, -y - .23, -y, 0, .027, STONE)
    m.box(-.098, .098, -y - .213, -y - .017, .027, .031, DARK)
    for j in range(-4, 5):
        u = .021 * j
        m.box(u - .006, u + .006, -y - .214, -y - .016, .031, .039, STEEL)
    sh.m.add(m, sh.on(i, x, 0, 0), sh.d[i])
