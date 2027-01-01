"""Quick couplers (task 0891h), closed: the tool's hooks over the upper bar, the two lock pins through its lower ears. For a digger a head that grips both pins."""
from __future__ import annotations

from ._kit import BOTH, Bench, Coupler, FRONT, SIDE, back_of, bits, dig_scale, hook, math, np, nut, pinned, plate, rbox, revolve, rounded, tool_scale, tube      # noqa: F401


def quick(v):
    """x = 0 is where a tool's front face would be without it; the tool's own 0 is ``ahead`` further. Its bars stand where the tool's hooks reach."""
    b, s = Bench(v), tool_scale(v)
    w = min(.95 * s, v.width * .8)
    a = .085                                                          # its front, the back of what hangs on it
    zt, zl = .46 * s, .10 * s
    pin = min(.017 * s, .027)                                         # (it and its cylinder stay behind what hangs in front, also on a heavy one)
    b.add(rbox("COUPLER BAR", "black", (.045, w, .08 * s), (a - .030, 0, zt - .02 * s), .010, 2), tube("COUPLER TOP", "black", [(a - .030, -w / 2, zt + .030), (a - .030, w / 2, zt + .030)], .024, v.pick(18, 10, 5)))
    # The lock barrel forms the middle of the bottom rail. Leave its ports accessible.
    for q in BOTH:
        b.add(rbox("COUPLER BAR", "black", (.045, .38 * w, .09 * s), (a - .030, q * .31 * w, zl), .008, 1))
    for q in BOTH:
        b.add(plate("COUPLER SIDE", "black", rounded([(.004, zl - .06 * s), (a - .008, zl - .06 * s), (a - .008, zt + .05), (.030, zt + .05), (.004, zt - .06 * s)], .015, v.pick(4, 2, 1)), SIDE, *sorted((q * w * .30, q * (w * .30 + .030))), .003 if v.near else 0),
              plate("COUPLER SIDE", "black", rounded([(.012, zl - .05 * s), (a - .008, zl - .05 * s), (a - .008, zt + .03), (.040, zt + .03), (.012, zt - .08 * s)], .015, v.pick(4, 2, 1)), SIDE, *sorted((q * (w / 2 - .024), q * w / 2)), .003 if v.near else 0))
        b.add(tube("LOCK PIN", "chrome", [(a - .030, q * w * .12, zl), (a - .030, q * (w / 2 + .035), zl)], pin, v.pick(16, 10, 5)))
        if v.near:
            b.add(rbox("LOCK SHOW", "red_hose", (.02, .03, .012), (a - .02, q * (w / 2 + .030), zl + min(.030 * s, pin + .011)), .003, 1))
    b.add(tube("LOCK CYLINDER", "black", [(a - .030, -w * .13, zl), (a - .030, w * .13, zl)], min(.030 * s, .030), v.pick(18, 10, 5)))
    if v.near:
        b.add(*(revolve("QUICK PLUG", c, [(0, 0), (.014 * s, 0), (.014 * s, .05), (.009 * s, .055), (0, .055)], 14, "x").moved(t=(a - .055, w * .38 + e * .042 * s, zt - .10 * s)) for e, c in ((-.5, "red_hose"), (.5, "steel"))),
              rbox("PLUG PLATE", "black", (.012, w / 2 - .024 - w * .30 - .026, .050 * s), (a - .056, (w * .30 + .028 + w / 2 - .022) / 2, zt - .10 * s), .002, 1))                    # (what the two plugs sit in, between the sides)
    for q in BOTH:                                                    # what it hangs by itself
        hook(b, s, q * .28 * s)
        b.add(plate("COUPLER SIDE", "black", [(0, zl - .05 * s), (a - .02, zl - .05 * s), (a - .02, zt + .02), (0, zt + .02)], SIDE, *sorted((q * .27 * s, q * .29 * s)), 0))
    b.boxes.append(((.06, w, .5 * s), (a - .03, 0, .28 * s)))
    return b.done()


def hitch(v, a=None):
    """A digger's: hung on the stick's and the link's pin; under it two jaws hold the tool's pins, ``ahead`` further on (``a`` metres: a lower one).
    Its open claw takes the lower pin, a wedge pushed out by a cylinder shuts under the other; a red finger shows that it is shut (its look: task 0908e)."""
    b, s = Bench(v), dig_scale(v)
    k, a = bits(s)["ear"], hitch_ahead(v) if a is None else a
    y, t = .205 * s, .034 * s
    o = rounded([(-.075 * s, -.06 * s), (.06 * s, -.085 * s), (a - .11 * s, -.10 * s), (a + .02 * s, -.12 * s), (a + .045 * s, -.075 * s), (a - .050 * s, -.062 * s), (a - .062 * s, 0), (a - .050 * s, .062 * s), (a + .06 * s, .08 * s),
                 (a + .06 * s, .20 * s), (a - .02 * s, .30 * s), (a - .045 * s, k[1] - .05 * s), (a - .045 * s, k[1] + .05 * s), (a + .05 * s, k[1] + .062 * s), (a + .03 * s, k[1] + .11 * s), (k[0] + .02 * s, k[1] + .08 * s), (k[0] - .075 * s, k[1] + .04 * s), (k[0] - .02 * s, .22 * s), (-.07 * s, .06 * s)], .024 * s, v.pick(5, 2, 1))
    b.add(*(plate("HITCH SIDE", "black", o, SIDE, *sorted((q * (y - t), q * y)), .005 * s if v.near else 0) for q in BOTH))
    if v.near:                                                        # eyes round the pins, a strip of hard steel in each claw, a rib down each side
        eye = lambda q, x, z, r: revolve("PIN EYE", "castiron", [(0, 0), (r * .94, 0), (r, r * .07), (r, .012 * s), (r * .94, .016 * s), (0, .016 * s)], v.pick(26, 14, 6), "y", 35).moved(np.diag([1.0, q, 1.0])).moved(t=(x, q * (y - .001), z))      # noqa: E731
        b.add(*(eye(q, *p) for q in BOTH for p in ((0, 0, .070 * s), (k[0], k[1], .062 * s))))
        c = np.radians(np.linspace(-62, -298, v.pick(12, 7, 4)))
        o1 = [(a + .062 * s * math.cos(q) - .012 * s, .062 * s * math.sin(q)) for q in c]
        o2 = [(a + .048 * s * math.cos(q) - .002 * s, .049 * s * math.sin(q)) for q in c]
        b.add(*(plate("CLAW LINING", "steel", [*o1, *o2[::-1]][::-1], SIDE, *sorted((q * (y - t - .004 * s), q * (y + .004 * s))), 0) for q in BOTH))
    xb = a - .145 * s
    b.add(rbox("HITCH BODY", "black", (.12 * s, 2 * y - .02 * s, .13 * s), (xb, 0, .22 * s), .020 * s, v.pick(3, 2, 1)), pinned(v, "TOOL PIN", (0, 0, 0), y + .045 * s, .045 * s), pinned(v, "TOOL PIN", (k[0], 0, k[1]), y + .045 * s, .04 * s))
    if v.near:                                                        # its cylinder, the wedge under the link pin: closed
        b.add(revolve("LOCK CYLINDER", "black", [(0, .10 * s), (.040 * s, .10 * s), (.045 * s, .105 * s), (.045 * s, .275 * s), (.050 * s, .280 * s), (.050 * s, .297 * s), (.046 * s, .302 * s), (0, .302 * s)], v.pick(24, 14, 6), "z", 35).moved(t=(a - .10 * s, 0, 0)))
        b.add(rbox("LOCK WEDGE", "chrome", (.09 * s, .26 * s, .05 * s), (a, 0, k[1] - .075 * s), .010 * s, 2), *(rbox("WEDGE GUIDE", "castiron", (.11 * s, .030 * s, .075 * s), (a - .015 * s, q * .145 * s, k[1] - .080 * s), .006 * s, 1) for q in BOTH),
              tube("LOCK ROD", "chrome", [(a - .10 * s, 0, .28 * s), (a - .03 * s, 0, k[1] - .08 * s)], .022 * s, 12), rbox("LOCK SHOW", "red_hose", (.03 * s, .06 * s, .03 * s), (a - .13 * s, y - .10 * s, .30 * s), .004, 1))
        b.add(rbox("LOCK VALVE", "castiron", (.060 * s, .085 * s, .055 * s), (xb - .020 * s, -.095 * s, .305 * s), .005 * s, 1),
              *(tube("HOSE", "black", [(xb - .02 * s + d * s, -.075 * s, .325 * s), (xb - .02 * s + d * s, -.065 * s, .365 * s), (xb + (.01 + d) * s, -.03 * s, .372 * s - d * s), (a - (.115 - d) * s, -.02 * s, .30 * s)], .0085 * s, v.pick(10, 6, 3), spline=v.pick(5, 3, 0)) for d in (-.014, .014)))
        b.add(*(nut((xb + e * .040 * s, q * (y + .001) - (.0112 * s if q < 0 else 0), (.22 + f * .040) * s), .014 * s, "y") for q in BOTH for e in BOTH for f in BOTH))
    b.boxes.append(((a, 2 * y, .55 * s), (a / 2, 0, .16 * s)))
    return b.done()


def hitch_ahead(v) -> float:
    return round(.30 * dig_scale(v), 3)


MODULES = (Coupler("quick", "Quick coupler", quick, version=2, asks=("lifts", "width"), ahead=lambda v: .085 + back_of(v), heads=("coupler",), mass=lambda v: .04 * v.lifts),
           Coupler("hitch", "Quick coupler", hitch, version=2, asks=("n", "lifts"), ahead=hitch_ahead, heads=("pins",), mass=.2))
