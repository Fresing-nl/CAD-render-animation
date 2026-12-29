"""What one sees through a passenger car's windows (task 0905d1): seats, tables, racks, partitions, beds, people. x along the car, y to the left, on a floor at z = 0; metres."""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, Part, join, plate, rbox, revolve, rounded, tube


def many(parts, places, limit=0):
    """The same pieces at every (x, y, z, way), way -1 = turned round; one part for each. ``limit`` = triangles for all of them together: one is made plainer
    before it is repeated, not eighty of them afterwards (three times as fast)."""
    from ._look import within
    out = []
    if limit and places:
        parts = within(list(parts), max(120, limit // len(places)))
    for p in parts:
        if not places:
            continue
        V, N, T = [], [], []
        for k, (x, y, z, way) in enumerate(places):
            m = np.array([way, way, 1.0])
            V.append(p.V * m + [x, y, z]), N.append(p.N * m), T.append(p.T + k * len(p.V))
        out.append(Part(p.name, p.mat, np.concatenate(V), np.concatenate(T), np.concatenate(N)))
    return out


def seat(v, wide=.46, cloth="rail_seat", high=1.20, soft=False, fine=False):
    """One seat looking to +x: its back's foot at x = 0. A shell, two cushions, a head rest, an arm rest. ``fine``: the one in the cab; eighty in a car are drawn plainer."""
    w = wide / 2 - .012
    if not v.close:
        return [plate("SEAT", cloth, [(.02, .40), (.50, .42), (.50, .48), (.12, .47), (-.04, high), (-.11, high), (.0, .42)], SIDE, -w, w)]
    n = 3 if fine else 1
    back = rounded([(.10, .44), (.15, .62), (.045, high - .30), (.03, high - .24), (.015, high - .02), (-.055, high), (-.06, high - .3), (.03, .44)], [.02, .06, .1, .04, .03, .03, .2, .02], n)
    shell = rounded([(.0, .30), (.05, .30), (.045, .46), (-.055, high - .25), (-.07, high - .01), (-.095, high - .02), (-.085, high - .30), (-.0, .45)], [0, .02, .1, .1, 0, 0, .1, .05], n)
    cush = rounded([(.06, .36), (.49, .38), (.52, .43), (.49, .475), (.30, .465), (.10, .45)], [.02, .03, .04, .04, .1, .02], n)
    out = [plate("SEAT", cloth, back, SIDE, -w, w, .018), plate("SEAT", cloth, cush, SIDE, -w, w, .018), plate("SEAT SHELL", "rail_shell", shell, SIDE, -w - .006, w + .006, .006 if fine else 0),
           rbox("SEAT ARM", "rail_shell", (.34, .045, .035), (.24, w + .014, .665), .012, 1), rbox("SEAT POST", "rail_shell", (.05, .03, .26), (.10, w + .014, .53), .008, 0),
           plate("SEAT LINEN", "rail_linen" if soft else cloth, [(p + .012, q) for p, q in [(.028, high - .24), (.016, high - .06), (-.01, high - .05), (.0, high - .24)]], SIDE, -w * .72, w * .72, .008)]
    return out


def foot(v):
    """What a pair of seats stands on: a bent foot at the aisle."""
    if not v.close:
        return []
    return [plate("SEAT FOOT", "rail_shell", rounded([(.10, 0), (.38, 0), (.36, .03), (.27, .05), (.27, .36), (.20, .36), (.20, .05), (.12, .03)], .015, 2), SIDE, -.03, .03, .006)]


def ball(name, mat, line, n, flat, at):
    """A turned shape, a little longer than wide: a head is no ball."""
    p = revolve(name, mat, line, n, "z")
    p.V = p.V * [flat[0], flat[1], 1.0]
    return p.moved(t=at)


def person(k, close):
    """Somebody on a seat, looking to +x; ``k`` chooses clothes, hair, build."""
    top = ("wear_dark", "wear_red", "wear_light", "wear_blue")[k % 4]
    low = ("wear_blue", "wear_dark")[(k // 2) % 2]
    hair = ("wear_dark", "rail_wood", "wear_light")[(k // 3) % 3]
    h = .97 + .05 * ((k * 7) % 5) / 4
    n = 16 if close else 6
    s = 1 if close else 0
    body = rounded([(.10, .47), (.33, .47), (.34, .60), (.30, .86), (.24, h - .02), (.12, h), (.07, .86), (.06, .60)], .05, 3 if close else 1)
    out = [plate("PERSON", top, body, SIDE, -.185, .185, .05 if close else 0), rbox("PERSON", low, (.42, .34, .14), (.40, 0, .55), .05, s), rbox("PERSON", low, (.13, .32, .44), (.60, 0, .27), .04, s),
           ball("PERSON HEAD", "skin", [(0, -.122), (.040, -.112), (.064, -.075), (.076, -.020), (.080, .030), (.066, .085), (0, .118)], n, (1.14, .94), (.205, 0, h + .140)),
           ball("PERSON HAIR", hair, [(.070, -.045), (.084, -.005), (.087, .045), (.074, .088), (.046, .116), (0, .127)], n, (1.10, 1.0), (.188, 0, h + .142))]
    if close:
        out += [ball("PERSON", "skin", [(.056, -.07), (.050, .07)], 10, (1.0, 1.0), (.19, 0, h + .02)), rbox("PERSON", "skin", (.028, .022, .040), (.296, 0, h + .137), .008, 1),
                *[rbox("PERSON", "skin", (.07, .06, .045), (.24 + .30 + .1 * (k % 3), y * .52, .715), .018, 1) for y in (.20, -.20)]]
        hand = .30 + .1 * (k % 3)
        for y in (.20, -.20):
            out.append(tube("PERSON", top, [(.18, y, h - .08), (.22, y * 1.12, .74), (.22 + hand, y * .55, .72)], .043, 7, spline=3))
        if k % 3 == 0:
            out.append(rbox("PERSON BOOK", ("rail_linen", "gloss")[k % 2], (.012, .20, .14), (.62, 0, .80), .003, 0))
    return out


def table(v, wide):
    """A table on the wall, y = 0 at the wall."""
    return [rbox("TABLE", "rail_wall", (.56, wide, .03), (0, -wide / 2, .72), .012, 2 if v.close else 0), *([plate("TABLE FOOT", "rail_shell", [(-.02, .1), (.02, .1), (.02, .71), (-.02, .71)], SIDE, -wide * .5, -wide * .5 + .05)] if v.close else [])]


def rack(v, x0, x1, y, z):
    """A luggage rack along the wall at y (its outer side), z = its height: bars on brackets, a glass front."""
    out = [tube("RACK", "stainless", [(x0, y - .36, z + .02), (x1, y - .36, z + .02)], .013, 6)]
    if v.close:
        out += [tube("RACK", "stainless", [(x0, y - q, z), (x1, y - q, z)], .007, 5) for q in (.08, .15, .22, .29)]
        out += [plate("RACK BRACKET", "rail_wall", [(y, z - .03), (y - .37, z), (y - .37, z + .03), (y, z + .08)][::-1], np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]]), x - .012, x + .012) for x in np.arange(x0 + .1, x1, 1.0)]
    else:
        out += [rbox("RACK", "rail_wall", (x1 - x0, .34, .02), ((x0 + x1) / 2, y - .18, z), 0, 0)]
    return out


def merged(parts):
    """One part for each material: a car's inside has a hundred pieces."""
    by = {}
    for p in parts:
        by.setdefault((p.mat, p.zone, getattr(p, "lamp", "")), []).append(p)
    return [join(ps, name=ps[0].name) if len(ps) > 1 else ps[0] for ps in by.values()]


def steps(z0, z1, x, way, half, v):
    """Two or three steps from the floor z0 up to z1; x = where the upper floor begins, ``way`` = the side the lower floor is on."""
    n = max(1, int(math.ceil((z1 - z0) / .19)))
    return [rbox("INNER STEP", "rail_floor", (.27 * (n - k), 2 * half, (z1 - z0) / n), (x + way * .27 * (n - k) / 2, 0, z0 + (z1 - z0) * (k + .5) / n), 0, 0) for k in range(n - 1)]
