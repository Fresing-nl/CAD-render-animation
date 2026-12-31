"""The doors from inside (task 0905h): the frame round the way out, the leaves' inner sides with pane, rubber and grip, the button, the red handle that lets one out, lamp and buzzer over them."""
from __future__ import annotations

import numpy as np

from ... import machine_kit as M
from ...kit import plate, rbox, rounded, tube
from .._side import box, grown
from . import _room as R
from .walls import heads


def doors(room):
    for x, h in room.P.doors:
        frame(room, x, h)
        leaves(room, x, h)
        controls(room, x, h)


def frame(room, x, h):
    """An extruded frame round the opening, a rubber lip in it."""
    P, W = room.P, room.wall
    o = grown(P.door(x, h), .004)
    cut = box(-99, W.at_z(P.bed + .003) if P.bed - P.entry < .12 else W.at_z(P.entry + .02), 99, W.at_z(min(room.top + .02, P.door_z[1] + .3)))
    W.ring("ROOM DOOR FRAME", "room_alu", _open(o, cut), [(.050, .0), (.048, .0085), (.044, .0105), (.010, .0125), (.002, .010), (.000, .004), (.000, -.022)], aim=True)
    W.ring("ROOM DOOR LIP", "room_rubber", _open(grown(o, -.001), cut), [(.001, .004), (-.010, .001), (-.0135, -.006), (-.010, -.014), (.001, -.020)], aim=True)


def _open(o, cut):
    return o ^ cut


def leaves(room, x, h):
    """Each leaf's inner side: a pressed sheet, the pane in its rubber, a bowl to pull, the finger guard where they meet, a sign."""
    P, W, st = room.P, room.wall, room.st
    lf, ps = P.leaf(x, h)
    d = -.026 + (0 if not P.proud else 0)
    n = len(lf)
    for i, leaf in enumerate(lf):
        mine = [p for p in ps if (leaf ^ p).area() > .5 * p.area()]
        c = grown(leaf, -.002)
        for p in mine:
            c = c - grown(p, .004)
        W.panel("ROOM LEAF", st["leaf"], c, d=d, r=.003, deep=.014)
        for p in mine:
            W.ring("ROOM LEAF RUBBER", "room_rubber", p, [(.016, d + .0005), (.014, d + .0045), (.004, d + .006), (-.006, d + .002), (-.010, d - .010), (-.012, d - .022)], aim=True)
            W.sheet("ROOM LEAF GLASS", "room_pane", grown(p, .002), d=d - .016)
        b = leaf.bounds()
        if n == 2:                                                                       # what one pulls it by when the drive is off
            q = b[2] - .062 if i == 0 else b[0] + .062
            s = W.at_z(P.door_z[0] + 1.02)
            if room.style != "bench":
                W.panel("ROOM LEAF BOWL", "room_dark", box(q - .024, s - .075, q + .024, s + .075, .022), d=d + .0035, r=.003, deep=.004)
        for p in mine:                                                                   # a sign: do not lean on it
            pb = p.bounds()
            if pb[2] - pb[0] > .20 and i % 2 == 0:
                q, s = (pb[0] + pb[2]) / 2, W.at_z(P.door_z[0] + 1.30)
                dot = lambda r: M_circle(q, s, r)                                        # noqa: E731
                W.sheet("ROOM LEAF SIGN", "room_lit_red" if False else "room_red", dot(.042) - dot(.034) + (box(q - .038, s - .0035, q + .038, s + .0035) ^ dot(.036)), d=d - .0150)
                W.sheet("ROOM LEAF SIGN", "room_ink", box(q - .010, s - .021, q + .003, s + .012, .004) + M_circle(q - .002, s + .020, .0065), d=d - .0153)
    if n > 1:
        s0, s1 = lf[0].bounds()[1], lf[0].bounds()[3]
        for k in range(1, n):
            q = lf[k].bounds()[0]
            W.panel("ROOM LEAF EDGE", "room_rubber", box(q - .0145, s0 + .006, q - .001, s1 - .02, .004, 2), d=d + .006, r=.005, deep=.014)
            W.panel("ROOM LEAF EDGE", "room_rubber", box(q + .001, s0 + .006, q + .0145, s1 - .02, .004, 2), d=d + .006, r=.005, deep=.014)


def M_circle(x, s, r, n=28):
    import manifold3d as m3
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return m3.CrossSection([np.stack([x + r * np.cos(a), s + r * np.sin(a)], 1)])


def controls(room, x, h):
    """At the frame's right a button with its ring of light, over the door a red handle behind a pane, a lamp, a buzzer."""
    P, W, st = room.P, room.wall, room.st
    f = P.entry if P.bed - P.entry > .12 else P.bed
    for k in (1, -1):
        q = x - k * (h + .085)                                                           # to the right of whoever looks at the door
        if abs(q) > room.x1 - .05:
            q = x + k * (h + .085)
        if room.style != "bench":
            Rm, t = W.frame(k, q, f + .92, f + 1.02, .0005)
            room.put(*R.laid(button(), Rm, t))
        Rm, t = W.frame(k, q, f + 1.42, f + 1.58, .0005)
        room.put(*R.laid(release(), Rm, t))
    lo, z = heads(room)
    flush = P.door_z[1] > z + .01
    if not flush or room.style in ("back", "old"):
        zd = z if not flush else P.door_z[1] - .035
        w = W.half(zd) - (.050 if not flush else .085)
        if room.style == "back":                                                          # no case there: a small one of their own, up into the ceiling's edge
            room.both(rbox("ROOM DOOR LAMP BOX", room.st["panel"], (.46, .056, .060), (x + .06, w, zd + .030), .006, 2))
        room.both(M.slab("ROOM DOOR LAMP", "room_lit_amber", rounded([(x - .10, w - .012), (x + .10, w - .012), (x + .10, w + .012), (x - .10, w + .012)], .011, 4), R.TOP, zd - .0035, zd + .006, .002, seg=2),
                  R.turned("ROOM DOOR BUZZER", "room_dark", [(0, .001), (.012, .001), (.014, .003), (.020, .0025), (.021, 0)], "z", n=20).moved(np.diag([1., -1, -1]), (x + .20, w, zd + .002)))


def button():
    """In the plane (u to the right, v up, w out): a plate, a ring that is lit, the cap with two arrows."""
    o = rounded([(-.048, -.082), (.048, -.082), (.048, .082), (-.048, .082)], .020, 5)
    ring = lambda r0, r1, w0, w1, m, n: R.turned(n, m, [(r0, w0), (r0, w1), (r0 + .0015, w1 + .0012), (r1 - .0015, w1 + .0012), (r1, w1), (r1, w0)], "z", n=36)          # noqa: E731
    out = [M.slab("ROOM BUTTON PLATE", "room_yellow", o, TOP_, 0, .011, .004, seg=2), ring(.0285, .0385, .010, .0150, "room_lit_green", "ROOM BUTTON RING"),
           R.turned("ROOM BUTTON", "room_steel", [(0, .0168), (.020, .0172), (.0255, .0165), (.0275, .0140), (.0275, .010)], "z", n=32)]
    for k in (1, -1):
        out.append(plate("ROOM BUTTON MARK", "room_ink", [(k * .003, .008), (k * .014, 0), (k * .003, -.008)][::k], TOP_, .0168, .0178))
    out += [R.screw((0, k * .066, .011), (0, 0, 1), .0042) for k in (1, -1)]
    return [p.moved(t=(0, 0, 0)) for p in out]


def release():
    """The red handle in its box behind a small pane, a line of words under it."""
    o = rounded([(-.048, -.080), (.048, -.080), (.048, .080), (-.048, .080)], .010, 3)
    i = rounded([(-.037, -.040), (.037, -.040), (.037, .070), (-.037, .070)], .006, 3)
    out = [M.slab("ROOM RELEASE", "room_red", o, TOP_, 0, .026, .004, seg=2, holes=(i,)), plate("ROOM RELEASE GROUND", "room_ink", i, TOP_, .002, .004), plate("ROOM RELEASE PANE", "room_pane", i, TOP_, .0215, .0235),
           tube("ROOM RELEASE PULL", "room_red", [(-.026, 0, .013), (-.026, .030, .014), (-.018, .040, .014), (.018, .040, .014), (.026, .030, .014), (.026, 0, .013)], .0055, 10)]
    out += [p.moved(t=(-.036, -.062, .026)) for p in M.letters("EMERGENCY", .0078, "room_paper", out=.0006)] + [p.moved(t=(-.0215, -.074, .026)) for p in M.letters("PULL OUT", .0055, "room_paper", out=.0006)]
    return out


TOP_ = np.eye(3)
__all__ = ["doors"]

