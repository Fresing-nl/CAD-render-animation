"""What a pantograph shows at the level Full (task 0905h): sprung carbon strips in their holders, horns with bolts, copper straps past every joint, the rod in its eyes, bellows with their hose,
bolts on the frame, the cable down with its lug and clamps. The arms themselves and their joints: ``roof_loco`` (one arm), ``roof_city`` (four)."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import SIDE, TOP, circle, rbox, revolve, rounded, tube
from . import gear_parts as G

V3 = G.V3


def insulator(at, h, r, sheds, core, mat="porcelain"):
    """Ribs of two sizes in turn, rounded at the rim, between two iron caps with a bolt ring."""
    c = min(.030, h * .14)
    p, prof = (h - 2 * c) / sheds, [(core, c)]
    for i in range(sheds):
        z, R = c + i * p, r if i % 2 == 0 else r * .86
        prof += [(core, z + p * .12), (R - .004, z + p * .34), (R, z + p * .42), (R - .001, z + p * .52), (R - .005, z + p * .56), (core + .004, z + p * .74), (core, z + p * .90)]
    out = [revolve("INSULATOR", mat, [*prof, (core, h - c)], 36, "z", 34)]
    for a, b in ((0, c), (h - c, h)):
        out.append(revolve("INSULATOR CAP", "galv", [(0, a), (core * 1.40, a), (core * 1.45, a + .003), (core * 1.45, b - .003), (core * 1.40, b), (0, b)], 32, "z"))
    return [q.moved(t=at) for q in out]


def head(s, w, x, z):
    """x, z = the head's shaft line. Two strips, each on two spring boxes on the rocker, the horns bolted under their ends."""
    zs = z + .055
    for dx in (-.19, .19):
        flat, X, k_ = min(.62, w - .34), x + dx, 1 if dx > 0 else -1
        horn = [(X, flat - .04, zs - .010), (X, flat + .03, zs - .006), (x + dx * .97, flat + .13, zs - .014), (x + dx * .93, w - .105, zs - .085), (x + dx * .90, w - .020, zs - .190), (x + dx * .89, w - .0165, zs - .255)]
        for k in (1, -1):
            s.put(tube("PANTO HORN", "blackpaint", [(a, k * b, c - .012) for a, b, c in horn], .0150, 16, spline=6), rbox("HORN CLAMP", "alu", (.046, .050, .014), (X, k * (flat - .005), zs - .017), .003, 1),
                  *(p for d in (.016, -.016) for p in M.bolt((X + k_ * .0, k * (flat - .005 + d), zs - .024), (0, 0, -1), .008)),
                  *M.bolt((X, k * (flat + .018), zs - .001), (0, 0, 1), .007, washer=False))
        s.put(M.slab("CONTACT STRIP", "alu", [(X - .032, zs - .012), (X + .032, zs - .012), (X + .032, zs - .006), (X + .026, zs + .003), (X - .026, zs + .003), (X - .032, zs - .006)], SIDE, -flat - .03, flat + .03, .001, seg=1),
              M.slab("CONTACT CARBON", "dark", rounded([(X - .024, zs + .003), (X + .024, zs + .003), (X + .021, zs + .022), (X - .021, zs + .022)], [0, 0, .006, .006], 4), SIDE, -flat, flat, .003, seg=2),
              M.slab("CONTACT WEAR", "scuffed", M.rect(X - .013, -flat * .55, X + .013, flat * .55, .004, 2), TOP, zs + .0219, zs + .0223, 0))
        for y in (.37, -.37):                                                    # the spring box: a cup on the rocker, a coil, a plunger under the strip
            s.put(revolve("SPRING CUP", "alu", [(0, zs - .068), (.017, zs - .068), (.019, zs - .066), (.019, zs - .046), (.0165, zs - .046), (.0165, zs - .062), (0, zs - .062)], 20, "z").moved(t=(X, y, 0)),
                  *G.coil("HEAD SPRING", (X, y), .0125, .0022, zs - .060, zs - .016, 5.0, "zinc"), tube("SPRING PLUNGER", "zinc", [(X, y, zs - .064), (X, y, zs - .010)], .005, 10))
            s.put(*G.braid((X, y - .030, zs - .015), (x + dx * .45, y - .022, zs - .062), .012, .014, .003, across=(0, 1, 0)))
    for y in (.37, -.37):
        s.put(M.slab("HEAD ROCKER", "alu", rounded([(x - .215, zs - .076), (x - .165, zs - .076), (x - .05, zs - .090), (x, zs - .094), (x + .05, zs - .090), (x + .165, zs - .076), (x + .215, zs - .076), (x + .215, zs - .067), (x + .160, zs - .066), (x + .045, zs - .034), (x - .045, zs - .034), (x - .160, zs - .066), (x - .215, zs - .067)], .006, 3), SIDE, y - .011, y + .011, .002,
                     holes=[circle(x + k * .085, zs - .066, .011, 16) for k in (1, -1)], seg=1), M.turned("HEAD BEARING", "castiron", [(0, -.020), (.026, -.020), (.028, -.017), (.028, .017), (.026, .020), (0, .020)], 26).moved(t=(x, y, zs - .055)),
              *M.bolt((x, y + math.copysign(.020, y), zs - .055), (0, math.copysign(1, y), 0), .012))


def frame_bolts(s, places, z, base):
    for x, y in places:
        s.put(*M.bolt((x, y, z), (0, 0, 1), .016), *(p for a in (.7854, 2.356, 3.927, 5.498) for p in M.bolt((x + .066 * math.cos(a), y + .066 * math.sin(a), .013), (0, 0, 1), .009)))


def shaft_bearing(s, x, y, z, foot):
    """A split block round the shaft, its cap bolted on, a grease nipple."""
    s.put(M.slab("SHAFT BEARING", "castiron", rounded([(x - .062, foot), (x + .062, foot), (x + .062, foot + .012), (x + .050, foot + .018), (x + .050, z + .030), (x + .030, z + .050), (x - .030, z + .050), (x - .050, z + .030), (x - .050, foot + .018), (x - .062, foot + .012)], [.002, .002, .002, .008, .02, .02, .02, .02, .008, .002], 3), SIDE, y - .017, y + .017, .003, seg=1),
          M.slab("BEARING SPLIT", "dark", [(x - .0505, z - .001), (x + .0505, z - .001), (x + .0505, z + .001), (x - .0505, z + .001)], SIDE, y - .0172, y + .0172, 0),
          *(p for k in (1, -1) for p in M.bolt((x + k * .043, y, z + .034), (0, 0, 1), .009)), tube("GREASE NIPPLE", "brass", [(x, y, z + .048), (x, y, z + .062)], .005, 8))


def cable_down(s, x0, base, y=.22):
    """From a lug on the frame in a bow to the gland in the roof, an arrester beside it with its strap."""
    P = [(x0 + .020, y, base + .066), (x0 - .055, y, base + .068), (x0 - .135, y - .010, base + .010), (x0 - .165, y - .030, base - .080), (x0 - .152, y - .040, .150), (x0 - .150, y - .040, .070)]
    s.put(*G.cable(P, .0185, ("lug", None), n=16), *M.bolt((x0 + .012, y, base + .068), (0, 0, 1), .014),
          revolve("CABLE GLAND", "chassis", [(0, .0), (.095, 0), (.095, .010), (.092, .013), (.070, .014), (.066, .050), (.060, .055), (.040, .058), (.036, .062), (.034, .092), (.030, .096), (.0, .096)], 36, "z").moved(t=(x0 - .150, y - .040, 0)),
          *(p for a in np.linspace(.4, 6.683, 7)[:-1] for p in M.bolt((x0 - .150 + .082 * math.cos(a), y - .040 + .082 * math.sin(a), .013), (0, 0, 1), .008, washer=False)))
    s.put(*insulator((x0 - .10, -.24, 0), .30, .052, 7, .030, "greypaint"), *G.braid((x0 - .10, -.24, .303), (x0 + .02, -.30, base + .066), -.05, .020, .003, across=(0, 1, 0)), *M.bolt((x0 - .10, -.24, .300), (0, 0, 1), .014))


def one(s, v, foot, knee, h, rod0, rod1, d, ax, base, x0, x1, red):
    """What the arm with one knee carries besides its tubes."""
    P = lambda q, y: V3(float(q[0]), y, float(q[1]))                                                                      # noqa: E731
    for y in (.26, -.26):
        shaft_bearing(s, foot[0], y, foot[1], base + .064)
    s.put(*G.link("COUPLING ROD", P(rod0, .085), P(rod1, .085), .0145, .027, .030, mat=red, reach=.062))
    a = P(rod1 - rod0, 0) / np.linalg.norm(rod1 - rod0)                                                                       # the nut that sets its length
    s.put(tube("ROD NUT", "zinc", [P(rod0, .085) + a * .10, P(rod0, .085) + a * .13], .021, 6), tube("ROD NUT", "zinc", [P(rod1, .085) - a * .13, P(rod1, .085) - a * .10], .021, 6))
    s.put(*G.clevis(P(rod0, .085), (rod0[0] - .040, .085, base + .010), (rod0[0] + .040, .085, base + .010), .026, (0, 1, 0), .040, .009, "ROD LUG", red), rbox("ROD LUG", red, (.11, .10, .010), (rod0[0], .085, base + .008), .002, 1))
    # collars on the tubes, the welded plates at the knee
    for t, r in ((.030, .071), (.285, .069), (.90, .057)):
        L = np.linalg.norm(knee - foot)
        s.put(tube("ARM CLAMP", red, [P(foot + d * L * t, 0), P(foot + d * L * t + d * .022, 0)], r, 28))
    for y in (.0635, -.0635):
        k = math.copysign(1, y)
        s.put(M.turned("KNEE CAP", "castiron", [(0, 0), (.036, 0), (.038, .003), (.038, .010), (.030, .014), (0, .014)], 28).moved(np.diag([1, k, 1.0]), P(knee, y)), *M.bolt(P(knee, y + k * .013), (0, k, 0), .012, washer=False))
    # copper past every joint: frame – arm – arm – head
    n = V3(-d[1], 0, d[0])
    for y in (.052, -.052):
        k = math.copysign(1, y)
        s.put(*G.braid((foot[0] - .100, k * .150, base + .066), P(foot + d * .20, k * .060) + n * .030, .070, .024, .005, across=(0, 1, 0), bow=(-.7, k * .4, .6)))
        m = P(ax, 0)
        u = V3(-m[2], 0, m[0]) * (-1 if m[0] < 0 else 1)                                                                      # square to the upper arm, upwards
        u = u if u[2] > 0 else -u
        s.put(*G.braid(P(knee - d * .19, y) + n * .036, P(knee + ax * .19, y) + u * .030, .085, .024, .005, across=(0, 1, 0), bow=(.8, k * .5, .5)))
        s.put(*G.braid(P(h - ax * .17, k * .030), (h[0] - .02, k * .345, h[1] - .034), .050, .020, .004, across=(0, 1, 0), bow=(0, 0, -1)))
    s.put(M.turned("GUIDE ROD EYE", "castiron", [(0, -.010), (.016, -.010), (.016, .010), (0, .010)], 20).moved(t=P(knee + [0, .06], .066)), M.turned("GUIDE ROD EYE", "castiron", [(0, -.010), (.016, -.010), (.016, .010), (0, .010)], 20).moved(t=P(h + [0, .06], .066)))
    # the bellows' air: a white hose in a coil, so that no current runs along it, down to a cock in the roof
    y = -.30
    t = np.linspace(0, 2 * math.pi * 6, 97)
    ring = [(x1 - .20 + .032 * math.cos(q), y + .032 * math.sin(q), .060 + (base - .110) * q / t[-1]) for q in t]
    s.put(tube("AIR HOSE", "white", [(foot[0] + .200, -.215, foot[1] - .030), (foot[0] + .26, -.235, base + .040), (x1 - .30, -.27, base - .030), *ring[::-1], (x1 - .165, y, .035), (x1 - .165, y, .010)], .0065, 9),
          revolve("AIR FITTING", "brass", [(0, 0), (.022, 0), (.022, .014), (.012, .016), (.012, .032), (0, .032)], 6, "z").moved(t=(x1 - .165, y, 0)))
    s.put(*M.bolt((x1 - .07, 0, base + .062), (0, 0, 1), .012))


def four(s, v, x0, x1, wy, base, z0, places, H, red):
    """The old one's: bearings on the shafts, copper past the knees and pins. ``places`` = for both pairs (shaft, knee, pin): (x, z)."""
    for f, q, e in places:
        for y in (.40, -.40):
            k = math.copysign(1, y)
            shaft_bearing(s, f[0], y * 1.075, f[1], base + .058)
            a, b = V3(q[0], y * .96, q[1]), V3(f[0], y, f[1])
            t, u = (b - a) / np.linalg.norm(b - a), V3(e[0] - q[0], -y * .16, e[1] - q[1])
            u = u / np.linalg.norm(u)
            out = V3(math.copysign(1, q[0] - f[0]), k * .3, 0)
            s.put(*G.braid(a + t * .16 + V3(0, k * .024, 0), a + u * .16 + V3(0, k * .018, 0), .060, .018, .004, across=(0, 1, 0), bow=out), *M.bolt((q[0], y * .96 + k * .030, q[1]), (0, k, 0), .012))
            s.put(*G.braid((f[0] - math.copysign(.085, q[0] - f[0]), y * 1.02, base + .066), b - t * .16 + V3(0, 0, .030), .050, .018, .004, across=(0, 1, 0), bow=(0, 0, 1)))
            s.put(M.turned("PIN EYE", "castiron", [(0, -.016), (.024, -.016), (.026, -.013), (.026, .013), (.024, .016), (0, .016)], 22).moved(t=(e[0], y * .80, e[1])))
