"""Quick couplers (task 0891h), closed: the tool's hooks over the upper bar, the two lock pins through its lower ears. For a digger a head that grips both pins."""
from __future__ import annotations

from .. import excavator_bucket
from ._kit import BOTH, Bench, Coupler, FRONT, SIDE, back_of, bits, dig_scale, hook, math, np, nut, pinned, plate, rbox, revolve, rounded, tool_scale, tube      # noqa: F401


def quick(v):
    """x = 0 is where a tool's front face would be without it; the tool's own 0 is ``ahead`` further. Its bars stand where the tool's hooks reach."""
    b, s = Bench(v), tool_scale(v)
    w = min(.95 * s, v.width * .8)
    a = .085                                                          # its front, the back of what hangs on it
    zt, zl = .46 * s, .10 * s
    pin = min(.017 * s, .027)                                         # (it and its cylinder stay behind what hangs in front, also on a heavy one)
    b.add(rbox("COUPLER BAR", "black", (.045, w, .08 * s), (a - .030, 0, zt - .02 * s), .010, 2), tube("COUPLER TOP", "black", [(a - .030, -w / 2, zt + .030), (a - .030, w / 2, zt + .030)], .024, v.pick(18, 10, 5)), rbox("COUPLER BAR", "black", (.045, w, .09 * s), (a - .030, 0, zl), .008, 1))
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
    """A digger's: hung on the stick's and the link's pin; under it two jaws hold the tool's pins, ``ahead`` further on (``a`` metres: a lower one)."""
    s, k, a = dig_scale(v), bits(dig_scale(v))["ear"], hitch_ahead(v) if a is None else a
    m = excavator_bucket.hitch(v, s, k, a)
    m.boxes.append(((a, .41 * s, .55 * s), (a / 2, 0, .16 * s)))
    return m


def hitch_ahead(v) -> float:
    return round(.30 * dig_scale(v), 3)


MODULES = (Coupler("quick", "Quick coupler", quick, version=2, asks=("lifts", "width"), ahead=lambda v: .085 + back_of(v), heads=("coupler",), mass=lambda v: .04 * v.lifts),
           Coupler("hitch", "Quick coupler", hitch, version=2, asks=("n", "lifts"), ahead=hitch_ahead, heads=("pins",), mass=.2))
