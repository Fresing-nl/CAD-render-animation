"""The rail crane (task 0907b): a heavy carriage on two bogies of four axles; on its ring a house with engine and weights behind, a cab beside the boom, a boom of three sections that lies
forward over the carriage. x = 0 the ring's middle, z from the rail.

What moves: ``turn`` (the whole upper part about the ring) · on it ``boom`` (rises), on that ``boom_2``, on that ``boom_3`` (come out), at its end ``hang`` (stays upright), on that ``hook``
(turns) · ``leg_fl`` … (four arms swing out), on each ``foot_fl`` (down). The ropes are drawn as long as the pose has them. How: ``core/track_work.py``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ... import track_work as W
from ..kit import FRONT, SIDE, TOP, rbox, rect, revolve, rounded, tube
from ..train_frame import Body, Field, Option
from ._kit import sized
from ._look import LIMITS, drawn
from ._works import Works, cabin, front_grille
from .work_tamper import hatch

RAM = {"dark": "blackpaint", "red": "tap_red", "grey": "bogiegrey"}
LEG = 2.35                                      # metres from a supporting arm's pin to its foot
UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


@drawn
def crane(v):
    s = Works(v, LIMITS["body"], 1, drop=("BOLT", "GREASE", "STICKER", "HOSE END", "PIN HEAD"))
    L, w, f, h = v.length / 2, v.wide / 2, v.floor, v.high
    now, G = W.CRANE.pose(v.pose), W.CRANE
    s.boxes += [((2 * L, 2 * w, .5), (0, 0, f - .25)), ((5.6, 2 * w - .1, 1.9), (-3.4, 0, f + 1.45)), ((2 * L, .9, 1.0), (0, 0, f + 1.6))]
    carriage(s, v, L, w, f)
    legs(s, v, w, f, now, G)
    with s.move("turn", (0, 0, f), "z", 360.0, now["turn"]):
        upper(s, v, L, w, f, h)
        boom(s, v, L, f, h, now, G)
    return s.ready()


def carriage(s, v, L, w, f):
    """The frame: two box beams and a deck, the ring, boxes and steps at the ends, the boom's rest."""
    r = v.pick(.006, 0, 0)
    z0 = f - .46
    a = v.front_x - 2.45                                               # between the bogies the beams are deeper
    line = [(-L, f - .30), (-a - .5, f - .24), (-a, z0 - .16), (a, z0 - .16), (a + .5, f - .24), (L, f - .30), (L, f - .02), (-L, f - .02)]
    s.slab("CARRIAGE BEAM", "chassis", line, SIDE, .78, 1.12, r, both=True)
    g0, g1, yi, yo = .72, LEG + 1.28, 1.13, w - .04                   # the folded legs lie beside a narrower deck
    half = [(-L, yo), (-g1, yo), (-g1, yi), (-g0, yi), (-g0, yo), (g0, yo), (g0, yi), (g1, yi), (g1, yo), (L, yo)]
    s.slab("CARRIAGE DECK", "chassis", [*half[::-1], *((x, -y) for x, y in half)], TOP, f - .03, f, 0)
    for p, q in ((-L + .02, -g1), (-g0, g0), (g1, L - .02)):
        s.slab("CARRIAGE EDGE", "body", rect(p, f - .17, q, f - .02, .02, 2), SIDE, w - .07, w - .045, r, both=True)
    s.slab("CARRIAGE EDGE", "body", rect(-L + .3, f - .17, L - .3, f - .03, 0), SIDE, yi - .012, yi - .002, 0, both=True)
    n = v.pick(48, 24, 10)
    s.put(revolve("RING", "chassis", [(0, f - .02), (1.22, f - .02), (1.22, f + .05), (1.05, f + .10), (1.05, f + .24), (0, f + .24)], n, "z"), revolve("RING RACE", "greased", [(1.06, f + .10), (1.15, f + .10), (1.15, f + .20), (1.06, f + .20)], n, "z"))
    if not v.near:
        return
    if v.close:
        s.put([M.bolt((1.185 * np.cos(q), 1.185 * np.sin(q), f + .05), (0, 0, 1), .024, washer=False) for q in np.arange(28) * 2 * np.pi / 28])
    for x in np.linspace(-L + .5, L - .5, 9):
        s.box("CROSS BEAM", "chassis", (x - .04, x + .04), (-.80, .80), (f - .26, f - .03), 0, 0)
    for k in (1, -1):
        for e in (1, -1):
            p, q = sorted((e * (L - .03), e * (L - .6)))
            s.striped(rect(p, f - .165, q, f - .025, 0), SIDE, k * (w - .0445), .08)
            s.ladder(e * (L - .85), w - .02, .45, f - .10, k=k, wide=.42, step=.27)
        s.put(words.strip("number", .085, 1.0, (0, k * (w - .0445), f - .095), (0, k, 0), name="SIDE NUMBER", lift=.002))
        s.rails([(-L + .06, k * (w - .10), f), (-L + .75, k * (w - .10), f)], posts=.7, high=.95, kick=0)
    # between the bogies: tanks and boxes; hand wheel of the parking brake
    s.both(rbox("CARRIAGE BOX", "body", (1.55, .30, .42), (0, 1.28, f - .52), .015, 2), M.slab("CARRIAGE DOOR", "body", rect(-.70, f - .69, .70, f - .35, .015, 2), SIDE, 1.428, 1.438, r))
    for x in (-.35, .35):
        s.both(M.slab("DOOR LOCK", "blackpaint", rect(x - .05, f - .54, x + .05, f - .49, .012, 3), SIDE, 1.437, 1.447, .003))
    s.sign("warn", .11, 0, f - .52, 1.4385)
    s.both(M.turned("BRAKE WHEEL", "tap_red", [(.135, -.012), (.150, -.012), (.156, 0), (.150, .012), (.135, .012), (.129, 0)], v.pick(28, 14, 8)).moved(t=(-1.35, w - .02, f - .42)), *[tube("BRAKE WHEEL", "tap_red", [(-1.35, w - .02, f - .42), (-1.35 + .14 * np.cos(q), w - .02, f - .42 + .14 * np.sin(q))], .009, 6) for q in (.5, 2.6, 4.7)],
           tube("BRAKE WHEEL", "blackpaint", [(-1.35, w - .30, f - .42), (-1.35, w - .01, f - .42)], .016, 8))
    if v.rest == "yes":                                                # the boom lies in a fork at the front
        x = L - 1.55
        s.both(M.slab("BOOM REST", "body", [(.62, f), (.76, f), (.44, f + 1.02), (.44, f + 1.30), (.36, f + 1.30), (.36, f + 1.0)], FRONT, x - .05, x + .05, r))
        s.box("BOOM REST", "body", (x - .06, x + .06), (-.40, .40), (f + .94, f + 1.02), .01, 1)
        s.box("BOOM REST PAD", "rubber", (x - .08, x + .08), (-.34, .34), (f + 1.02, f + 1.05), .005, 1)


def legs(s, v, w, f, now, G):
    """Four arms folded along the frame, each with a cylinder upright at its end and a foot; they swing out."""
    r, n = v.pick(.010, 0, 0), v.pick(24, 12, 6)
    long_, z0, z1 = LEG, f - .40, f - .18
    for ex, a in ((1, "f"), (-1, "r")):
        for k, b in ((1, "l"), (-1, "r")):
            px, py = ex * 1.02, k * (w - .155)
            s.put(M.slab("LEG BRACKET", "chassis", [(ex * .80, k * .98), (ex * 1.20, k * .98), (ex * 1.16, k * (w - .06)), (ex * .88, k * (w - .06))], TOP, z0 - .05, z0 - .01, 0), M.slab("LEG BRACKET", "chassis", [(ex * .80, k * .98), (ex * 1.20, k * .98), (ex * 1.16, k * (w - .06)), (ex * .88, k * (w - .06))], TOP, z1 + .01, z1 + .05, 0), tube("LEG PIN", "steel", [(px, py, z0 - .08), (px, py, z1 + .08)], .05, n))
            with s.move(f"leg_{a}{b}", (px, py, 0), "z", ex * k * G.leg, now["leg"]):
                e = px + ex * long_
                o = [(px - ex * .10, py - .10), (e, py - .085), (e, py + .085), (px - ex * .10, py + .10)]
                s.put(M.slab("LEG", "body", o, TOP, z0, z1, r))
                if v.near:
                    s.striped(np.asarray(rect(*sorted((e - ex * .75, e - ex * .12))[:1], z0 + .02, sorted((e - ex * .75, e - ex * .12))[1], z1 - .02, 0)), SIDE, py + k * .094, .07)
                s.put(tube("LEG CYLINDER", "body", [(e + ex * .06, py, .52), (e + ex * .06, py, f + .42)], .105, n), tube("LEG CYLINDER CAP", "blackpaint", [(e + ex * .06, py, f + .42), (e + ex * .06, py, f + .45)], .085, n))
                s.put([M.hose([(px + ex * .15, py - .03, z1 + .03), (px + ex * 1.2, py - .03, z1 + .02), (e - ex * .10, py - .03, z1 + .06), (e + ex * .02, py - .06, f + .36)], .014, ends=False)] if v.near else [])
                with s.move(f"foot_{a}{b}", (e, py, .5), "slide", (0, 0, -G.foot), now["foot"]):
                    x = e + ex * .06
                    s.put(tube("FOOT ROD", "chrome", [(x, py, .44), (x, py, 1.55)], .068, n), revolve("FOOT", "bogiegrey", [(0, .30), (.165, .30), (.165, .335), (.11, .37), (.085, .46), (0, .46)], n, "z").moved(t=(x, py, .0)))


def upper(s, v, L, w, f, h):
    """The turning part: base, engine house on both sides of the boom's root, weights behind, the cab, a railing."""
    r = v.pick(.008, 0, 0)
    b0, zb = f + .24, f + .46
    s.slab("TURNTABLE", "body", rounded([(-L + .62, -w + .10), (1.35, -w + .10), (1.95, -.50), (1.95, .50), (1.35, w - .10), (-L + .62, w - .10)], .10, v.pick(4, 2, 1)), TOP, b0, zb, r)
    x0, x1, top, hw = -L + 1.95, -1.35, min(h - .28, f + 2.32), w - .08
    s.shell("HOUSE", rounded([(-hw, zb), (hw, zb), (hw, top - .28), (hw - .28, top), (-hw + .28, top), (-hw, top - .28)], [0, 0, .06, .06, .06, .06], v.pick(4, 2, 1)), x0, x1, lining="", wall=.03)
    front_grille(s, x0, (-1.0, zb + .75, 1.0, top - .32), -1)
    n = max(2, round((x1 - x0) / 1.05))
    e = np.linspace(x0 + .05, x1 - .05, n + 1)
    for i, (a, b) in enumerate(zip(e[:-1], e[1:])):
        hatch(s, v, a + .03, b - .03, zb + .08, top - .36, hw)
        if i % 2 == 0:
            s.louvre(a + .13, b - .13, zb + .62, top - .48, hw + .007, pitch=.055)
        else:
            s.grille((a + .16, zb + .80, b - .16, top - .52), hw + .009)
    if v.band != "none":                                               # the slanting field on the engine house
        mat = {"dark": "ink", "white": "white", "red": "tap_red"}[v.band]
        s.slab("HOUSE BAND", mat, [(x0 + .02, zb + .10), (x0 + .02, zb + .44), (x1 - .60, zb + .44), (x1 - .25, zb + .10)], SIDE, hw + .0072 if v.near else hw, hw + .0085 if v.near else hw + .004, 0, both=True)
        s.logo += [(k, (x0 + x1) / 2, zb + .27, 1.2, .26, hw + .0095) for k in (1, -1)]
    # ---- the weights: cast blocks on top of each other
    m, zt = max(2, int(v.weights)), top - .12
    e = np.linspace(zb + .02, zt, m + 1)
    for a, b in zip(e[:-1], e[1:]):
        s.slab("WEIGHT", "body", rounded([(x0 - 1.02, -w + .12), (x0 - .06, -w + .12), (x0 - .06, w - .12), (x0 - 1.02, w - .12)], [.22, 0, 0, .22], v.pick(5, 2, 1)), TOP, a + .006, b - .006, v.pick(.02, 0, 0))
    if v.near:
        for k in (1, -1):
            s.striped(np.asarray(rect(*((k * (w - .62), zb + .10, k * (w - .36), zt - .10) if k > 0 else (-(w - .36), zb + .10, -(w - .62), zt - .10)), 0)), FRONT, x0 - 1.0205, .10)
            s.put(tube("LIFT EYE", "zinc", [(x0 - .55 - .06, k * .8, zt - .01), (x0 - .55 - .06, k * .8, zt + .09), (x0 - .55 + .06, k * .8, zt + .09), (x0 - .55 + .06, k * .8, zt - .01)], .018, 8, spline=2))
        s.sign_front("warn", .16, 0, (zb + zt) / 2, x0 - 1.021, -1)
        q = v.pick(26, 14, 6)
        s.put(M.turned("EXHAUST", "castiron", [(0, 0), (.12, 0), (.12, .16), (.06, .20), (.06, .36), (.052, .36), (.052, .15), (0, .15)][::-1], q).moved(UP, (x0 + .6, .75, top - .02)), M.turned("AIR FILTER", "blackpaint", [(0, 0), (.05, 0), (.05, .08), (.16, .10), (.16, .24), (.14, .27), (0, .28)][::-1], q).moved(UP, (x0 + 1.4, .8, top - .02)))
        s.box("HOUSE HATCH", "body", (x0 + .3, x0 + 1.7), (-.95, -.15), (top - .01, top + .03), .01, 1)
        s.beacon((x0 + .3, -.95, top - .01), "beacon")
        # the winch behind the boom's root, its drum full of rope
        for y in (-.36, .36):
            s.slab("WINCH SIDE", "body", rounded([(x1 - .62, top - .02), (x1 + .02, top - .02), (x1 - .02, top + .20), (x1 - .30, top + .30), (x1 - .58, top + .20)], .05, 3), SIDE, y - .015, y + .015, 0)
        s.put(tube("WINCH DRUM", "blackpaint", [(x1 - .30, -.34, top + .12), (x1 - .30, .34, top + .12)], .10, q))
        s.put([M.turned("WINCH ROPE", "steel", [(.10, -.010), (.132, -.007), (.138, 0), (.132, .007), (.10, .010)], q).moved(t=(x1 - .30, y, top + .12)) for y in np.arange(-.30, .31, .021 * v.pick(1, 2, 6))])
    # ---- the boom's root: two cheeks, and the cab beside it
    zp = f + 1.62
    s.slab("BOOM CHEEK", "body", rounded([(-1.45, zb - .02), (.75, zb - .02), (.55, zb + .30), (-.72, zp + .20), (-1.10, zp + .20), (-1.35, zp - .10)], .06, 3), SIDE, .40, .46, r, both=True)
    k = 1 if v.cab == "left" else -1
    y, half = k * (w - .54), .46
    c0, c1 = -1.18, .72
    if v.cab_up == "yes":
        c0, c1 = c0 + .25, c1 + .25
    cabin(s, c0, c1, .06, .42, half, zb + .04, h - .30, zb + .82, y=y, panes=(0, 1), sides=((c0 + .28, c0 + .86),), doors=((k, c0 + .98, c1 - .28),), low=zb + .34, over=.05, roof="body", seats=((c0 + .80, y, 1),))
    if v.near:
        s.grating(c0 + .1, c1 + .05, *sorted((k * (w - .10), k * (w - .02))), zb)
        s.work_lamp("ahead", (c1 - .42, y, h - .20), (1, 0, -.35), both=False)
        q = -k                                                          # on the other side a deck with a railing, valves, the oil tank
        s.rails([(-1.25, q * (w - .16), zb), (1.25, q * (w - .16), zb), (1.70, q * .60, zb)], posts=1.0, high=1.0)
        s.put(M.slab("OIL TANK", "bogiegrey", rect(-1.15, zb, -.10, zb + .72, .05, 3), SIDE, *sorted((q * .56, q * 1.02)), v.pick(.02, 0, 0)), rbox("VALVE BLOCK", "zinc", (.70, .24, .24), (.42, q * .78, zb + .42), .01, 1), rbox("VALVE FRAME", "blackpaint", (.64, .20, .30), (.42, q * .78, zb + .15), .01, 1))
        for i in range(v.pick(6, 3, 0)):
            x = .14 + i * .56 / v.pick(5, 2, 1)
            s.put(rbox("VALVE", "blackpaint", (.06, .10, .15), (x, q * .78, zb + .61), .008, 1), M.hose([(x, q * .66, zb + .45), (x, q * .56, zb + .36), (x - .1, q * .52, zb + .10), (x - .15, q * .50, zb - .02)], .014, ends=v.close))


def section(s, v, name, x0, x1, z, wide, high, wall=.02, mat="body", node="body"):
    """One section of the boom: a box whose lower corners are cut off, with a collar at its front."""
    a, b = wide / 2, high / 2
    out = rounded([(-a * .62, z - b), (a * .62, z - b), (a, z - b * .45), (a, z + b), (-a, z + b), (-a, z - b * .45)], .03, v.pick(3, 1, 1))
    s.put(M.slab(name, mat, out, FRONT, x0, x1, v.pick(.006, 0, 0), node=node))
    if v.near:
        g = np.asarray(out)
        c = np.array([0, z])
        s.put(M.slab(name + " COLLAR", mat, c + (g - c) * [1 + .05 / a, 1 + .05 / b], FRONT, x1 - .16, x1 + .005, v.pick(.006, 0, 0), node=node))
        s.put(M.slab(name + " PAD", "plastic", c + (g - c) * [1 + .02 / a, 1 + .02 / b], FRONT, x1 + .004, x1 + .02, 0, node=node))


def boom(s, v, L, f, h, now, G):
    zp, xp = f + 1.62, -.90                                           # its pin
    z = zp + .02
    xe = L - .75                                                       # its head when it is in
    n, r = v.pick(28, 14, 7), v.pick(.006, 0, 0)
    # ---- the big cylinder: from the base in front of the ring to the boom's belly, drawn where the pose has it
    a, b = np.array([1.35, 0, f + .56]), np.array([2.75, 0, z - .50])
    q = np.radians(G.up * now["boom"])
    d = b - [xp, 0, zp]
    b2 = np.array([xp + d[0] * np.cos(q) - d[2] * np.sin(q), 0, zp + d[0] * np.sin(q) + d[2] * np.cos(q)])
    s.put(M.ram("BOOM RAM", a, b2, .125, .95, mat=RAM[v.rams], width=2.2) if v.near else tube("BOOM RAM", RAM[v.rams], [a, b2], .12, 7))
    s.box("BOOM RAM FOOT", "body", (1.18, 1.52), (-.36, .36), (f + .44, f + .52), .01, 1)
    s.slab("BOOM RAM FOOT", "body", rounded([(1.15, f + .44), (1.60, f + .44), (1.46, f + .66), (1.24, f + .66)], .06, 3), SIDE, .24, .28, r, both=True)
    with s.move("boom", (xp, 0, zp), "y", G.up, now["boom"]):
        s.put(tube("BOOM PIN", "steel", [(xp, -.50, zp), (xp, .50, zp)], .085, n))
        section(s, v, "BOOM", xp - .32, xe - .95, z, .66, .84)
        s.slab("BOOM LUG", "body", rounded([(2.35, z - .36), (3.15, z - .36), (2.85, z - .58), (2.65, z - .58)], .05, 3), SIDE, .22, .26, r, both=True)
        if v.near:
            s.both(tube("BOOM PIPE", "zinc", [(xp + .4, .355, z + .10), (xe - 1.3, .355, z + .10)], .014, 7), tube("BOOM PIPE", "zinc", [(xp + .4, .355, z + .15), (xe - 1.3, .355, z + .15)], .014, 7))
            for k in (1, -1):
                s.striped(np.asarray(rect(xe - 1.75, z - .16, xe - 1.12, z + .30, 0)), SIDE, k * .3305, .10)
                s.put(words.strip("number", .15, 1.2, ((xp + xe) / 2 + .9, k * .331, z + .02), (0, k, 0), name="BOOM NUMBER", lift=.002))
            s.put(tube("HOIST ROPE", "steel", [(xp - .55, .06, z + .50), (xe - .4, .06, z + .47)], .013, 6))
            s.box("ROPE GUIDE", "body", (xe - 1.1, xe - .95), (-.12, .12), (z + .42, z + .50), .005, 1)
        with s.move("boom_2", (0, 0, 0), "slide", (G.section, 0, 0), now["boom_2"]):
            section(s, v, "BOOM 2", xp + .05, xe - .70, z, .54, .70)
            with s.move("boom_3", (0, 0, 0), "slide", (G.section, 0, 0), now["boom_3"]):
                section(s, v, "BOOM 3", xp + .20, xe - .30, z, .43, .57)
                # the head: two cheeks with the rope's wheels
                s.slab("BOOM HEAD", "body", rounded([(xe - .34, z - .30), (xe - .10, z - .44), (xe + .28, z - .44), (xe + .38, z - .20), (xe + .22, z + .34), (xe - .10, z + .44), (xe - .34, z + .30)], .07, v.pick(4, 2, 1)), SIDE, .16, .20, r, both=True)
                sheave = [(.0, -.03), (.05, -.03), (.055, -.012), (.17, -.012), (.185, -.028), (.20, -.026), (.172, 0), (.20, .026), (.185, .028), (.17, .012), (.055, .012), (.05, .03), (0, .03)]
                for y in (-.09, 0, .09) if v.near else (0,):
                    s.put(M.turned("SHEAVE", "castiron", sheave, n).moved(t=(xe + .14, y, z - .26)), M.turned("SHEAVE", "castiron", sheave, n).moved(t=(xe + .02, y, z + .26)))
                s.put(tube("HEAD PIN", "steel", [(xe + .14, -.22, z - .26), (xe + .14, .22, z - .26)], .035, n))
                if v.near:
                    for k in (1, -1):
                        s.striped(np.asarray(rect(xe - .25, z - .14, xe + .20, z + .14, 0)), SIDE, k * .2005, .07)
                    s.work_lamp("head", (xe - .45, .27, z - .22), (.3, 0, -1.0))
                top = z - .26
                rope, short = now["rope"], W.CRANE.pose("travel")["rope"]
                with s.move("hang", (xe + .14, 0, top), "y", -G.up, now["boom"]):
                    x = xe + .14
                    zz = top - rope                                   # the hook block's wheels
                    for y in (-.09, .09):
                        for e in (-.19, .19):
                            s.put(tube("HOIST ROPE", "steel", [(x + e, y, top), (x + e * .92, y, zz)], .011, v.pick(6, 4, 3)))
                    with s.move("hook", (x, 0, top - short), "slide", (0, 0, -1.0), rope - short):               # its share = the metres of rope let out
                        hook(s, v, x, top - short, n, r)


def hook(s, v, x, z, n, r):
    """The block with two wheels in yellow and black cheeks, below it the hook."""
    for y in (-.09, .09) if v.near else ():
        s.put(M.turned("SHEAVE", "castiron", [(.0, -.03), (.05, -.03), (.16, -.012), (.175, -.028), (.19, -.026), (.162, 0), (.19, .026), (.175, .028), (.16, .012), (.05, .03), (0, .03)], n).moved(t=(x, y, z)))
    o = rounded([(x - .23, z - .02), (x - .13, z + .17), (x + .13, z + .17), (x + .23, z - .02), (x + .15, z - .30), (x - .15, z - .30)], .05, v.pick(5, 2, 1))
    s.slab("HOOK BLOCK", "signal", o, SIDE, .135, .165, r, both=True)
    if v.near:
        for k in (1, -1):
            s.striped(np.asarray(rect(x - .125, z - .27, x + .125, z + .15, 0)), SIDE, k * .1655, .06)
    s.box("HOOK HEAD", "blackpaint", (x - .10, x + .10), (-.13, .13), (z - .36, z - .24), .015, 1)
    s.put(tube("HOOK", "castiron", [(x, 0, z - .30), (x, 0, z - .50), (x + .06, 0, z - .58), (x + .10, 0, z - .68), (x + .05, 0, z - .79), (x - .06, 0, z - .80), (x - .13, 0, z - .72), (x - .14, 0, z - .64)], np.array([.042, .042, .048, .058, .062, .052, .036, .018]) if v.near else .045, v.pick(16, 9, 5), spline=0))


FIELDS = (
    Field("pose", "It stands", (Option("travel", "Boom down, for travelling", 5), Option("work", "On its legs, boom out", 1)), True), Field("cab", "Its cab", (Option("left", "On the left", 5), Option("right", "On the right", 3)), True),
    Field("weights", "Weights behind", (Option("4", "Four blocks", 5), Option("3", "Three", 2), Option("2", "Two", 2)), True), Field("band", "Band on the engine house", (Option("none", "None", 3), Option("dark", "Dark", 4), Option("white", "White", 2), Option("red", "Red", 1)), True),
    Field("rams", "Colour of the boom's ram", (Option("dark", "Black"), Option("red", "Red"), Option("grey", "Grey")), False), Field("rest", "Fork the boom lies in", (Option("yes", "Yes", 5), Option("no", "On the next wagon", 2)), True),
    Field("cab_up", "Cab further ahead", (Option("no", "No", 4), Option("yes", "Yes", 2)), True))
MOVING = {"turn": "Upper part", "boom": "Boom", "boom_2": "Boom, second section", "boom_3": "Boom, third section", "hang": "Hook, upright", "hook": "Hook, down (metres of rope)",
          **{f"{p}_{a}{b}": f"{q}, {c} {d}" for p, q in (("leg", "Supporting leg"), ("foot", "Its foot")) for a, c in (("f", "front"), ("r", "rear")) for b, d in (("l", "left"), ("r", "right"))}}
ASKS = ("length", "wide", "floor", "high", "front_x", "rear_x")
MODULES = (
    Body("rail_crane", "Rail crane", crane, version=1, weight=2, kinds=("rail_work",), length=(14.0, 18.0, .1, 15.0), over=3.3, says=("number", "mark"), mass=lambda v: 5.2 * v.length, moving=MOVING, zone=1,
         above=lambda v: 7.45 if v.pose == "work" else 0.05, usual={"gear": "works_four", "head": "rail_end", "tail": "rail_end", "head_rails": "no", "tail_rails": "no", "body_across": 2.95, "body_bed": 1.34, "body_top": 3.98}, waist=lambda v: v.bed + .9,
         **{**sized(ASKS, across=(2.7, 3.1), bed=(1.25, 1.5), top=(3.8, 4.28), fields=FIELDS), "close": True}),
)
