"""The flat wagon (task 0905c2): two deep beams that belly between the bogies, a floor of planks, steel stakes in pockets that turn away or stand up, low end walls that fold. Sizes:
``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, tube
from ..train_frame import Body, Field, Number, Option
from ..trains_plain.wagons import ASKS, OPEN, OVER, W, bed
from . import _wagon as G
from ._kit import sized
from ._look import LIMITS, Look, drawn
from .body_wagon import free_place
from .gear_goods import along

C = "body"


def places(L):
    """Where the stakes stand along the floor."""
    n = max(2, round((2 * L - 1.0) / 2.3))
    return np.linspace(-L + .50, L - .50, n + 1)


@drawn
def flat(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT", "PLANK NAIL"))
    L, z, w = v.length / 2, v.floor, v.wide / 2
    mid, free = (v.front_x + v.rear_x) / 2, v.low / 2
    top = z - .055                                                        # the steel's upper edge, under the planks
    r, n = v.pick(.003, 0, 0), v.pick(9, 5, 4)
    Y = w - .13
    deep = min(.34 + .055 * max(0.0, free - 1.5), .80, z - .42)
    low = [(-L, top - .30), (L, top - .30)]
    if free > 2.0:
        q = min(2.2, .45 * free)
        low[1:1] = [(mid - free - .25, top - .30), (mid - free + q, top - deep), (mid + free - q, top - deep), (mid + free + .25, top - .30)]
    under = lambda x: float(np.interp(x, *np.array(low).T))                                                              # noqa: E731
    G.frame(s, v, Y, top, .30, low=low, hang=.10)
    if not v.near:
        s.put(M.slab("WOOD FLOOR", "wood", rect(-L + .03, -w + .05, L - .03, w - .05, 0), TOP, top, z, 0))
        up(s, v, L, z, w, r, n)
        return s.ready()
    s.both(*along(low, Y - .02, .13, .014, "SOLE BAR FLANGE", C), along([(-L, top - .007), (L, top - .007)], Y - .02, .13, .014, "SOLE BAR FLANGE", C))
    # ---- the floor: planks across between two steel edges, their gaps dark
    s.put(M.slab("FLOOR GAPS", "black", rect(-L + .03, -w + .08, L - .03, w - .08, 0), TOP, top + .002, z - .012, 0))
    s.both(M.slab("FLOOR EDGE", C, [(w - .10, top - .10), (w - .045, top - .10), (w - .045, z + .004), (w - .10, z + .004)], FRONT, -L, L, r, seg=1))
    k = max(8, round((2 * L - .06) / v.pick(.22, .55, 3)))
    g = np.random.default_rng(6)
    e = (2 * L - .06) / k
    for i in range(k):
        x = -L + .03 + e * i
        a, b = g.uniform(-.003, .003, 2) if v.close else (0, 0)
        s.put(M.slab("PLANK", "wood" if g.random() < .78 else "plywood", [(-w + .10, z - .02), (w - .10, z - .02), (w - .10, z + b), (-w + .10, z + a)], FRONT, x + .004, x + e - .004, 0))
        if v.close and i % 2:
            s.put([M.slab("PLANK NAIL", "castiron", rect(x + e * .5 - .010, y - .010, x + e * .5 + .010, y + .010, 0), TOP, z, z + .0045, 0) for y in (-.62, .62)])
    got = plates(v, L, w, z, top, mid, free, under)
    for x in np.linspace(-L + .7, L - .7, max(4, round(2 * L / 1.35))):      # stiffeners on the beam, brackets out to the floor's edge; none where a plate is
        for k in (1, -1):
            if not any(side == k and abs(x - c) < long / 2 + .02 for (side, _n), (c, long, _a, _b) in got.items()):
                s.put(M.slab("SOLE BAR RIB", C, [(k * Y, under(x) + .012), (k * (Y + .042), under(x) + .012), (k * (Y + .042), top - .22), (k * (w - .05), top - .10), (k * (w - .05), top - .014), (k * Y, top - .014)], FRONT, x - .005, x + .005, 0))
    up(s, v, L, z, w, r, n)
    letter(s, v, Y, got)
    return s.ready()


def up(s, v, L, z, w, r, n):
    """The stakes in their pockets – up, or laid down along the edge – and the end walls."""
    h = v.stake_high if v.stakes != "none" else 0.0
    if h:  # Keep the outer pairs of stakes when the load is lower than they are.
        for x in (-L + .50, L - .50):
            for y in (w - .025, .025 - w):
                s.boxes.append(((.12, .07, h), (x, y, z + h / 2)))
    if v.near or h:
        for x in places(L)[::v.pick(1, 1, 2)]:
            if v.near:
                s.both(M.slab("STAKE POCKET", C, rect(x - .095, z - .30, x + .095, z - .045, .008, 1), SIDE, w - .050, w + .010, r, seg=1), M.slab("STAKE POCKET", C, rect(x - .110, z - .13, x + .110, z - .085, 0), SIDE, w - .045, w + .018, 0))
            if h:                                                          # a pressed U, narrower at its top
                o = lambda q: [(x - .060 * q, w - .062), (x + .060 * q, w - .062), (x + .060 * q, w + .010), (x + .045 * q, w + .010), (x + .038 * q, w - .040), (x - .038 * q, w - .040), (x - .045 * q, w + .010), (x - .060 * q, w + .010)]        # noqa: E731
                s.both(M.slab("STAKE", "castiron", o(1.0) if v.near else rect(x - .06, w - .06, x + .06, w + .01, 0), TOP, z - .10, z + h, r, seg=1))
                s.close(M.slab("STAKE CAP", "castiron", rect(x - .062, w - .064, x + .062, w + .012, 0), TOP, z + h, z + h + .008, 0), both=True)
            elif v.near:                                                  # turned down, it lies along the floor's edge
                a = 1 if x < L - 1.6 else -1
                q = min(.95, 2 * L / max(4, len(places(L))) * .42)
                s.both(M.slab("STAKE", "castiron", [(x + a * .02, z - .20), (x + a * q, z - .165), (x + a * q, z - .095), (x + a * .02, z - .075)], SIDE, w + .012, w + .052, r, seg=1), revolve("STAKE PIN", "castiron", [(0, 0), (.030, 0), (.030, .030), (0, .030)], v.pick(14, 8, 5), "z").moved(np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]), (x + a * .06, w + .050, z - .14)))
    for k in (1, -1):
        e = k * (L - .06)
        hw = .50 if v.ends == "yes" else 0.0
        if hw:
            s.put(M.slab("END WALL", C, rect(-w + .10, z + .02, w - .10, z + hw, 0), FRONT, *sorted((e, e - k * .010)), 0))
            if v.near:
                for y in np.linspace(-w + .16, w - .16, 6):
                    s.put(M.slab("END WALL RIB", C, [(e, y - .05), (e + k * .045, y - .03), (e + k * .045, y + .03), (e, y + .05)], TOP, z + .02, z + hw, r, seg=1))
                for q in (z + .03, z + hw - .05):
                    s.put(M.slab("END WALL EDGE", C, rect(-w + .09, q, w - .09, q + .055, 0), FRONT, *sorted((e - k * .012, e + k * .050)), r, seg=1))
                s.both(M.slab("END WALL HINGE", "castiron", rect(min(e, e + k * .05), z - .03, max(e, e + k * .05), z + .07, .01, 1), SIDE, .80, .92, r, seg=1), M.slab("END STAKE", C, rect(min(e, e - k * .09), z, max(e, e - k * .09), z + hw + .30, .01, 1), SIDE, w - .16, w - .10, r, seg=1))
        elif v.near:                                                      # folded down before the end, flat: its back is a tread plate
            s.put(M.slab("END WALL", "tread", rect(min(k * L, k * (L - .34)), -w + .14, max(k * L, k * (L - .34)), w - .14, .02, 2), TOP, z + .002, z + .018, r, seg=1))
            s.both(M.slab("END WALL HINGE", "castiron", rect(min(k * (L - .33), k * (L - .43)), .74, max(k * (L - .33), k * (L - .43)), .92, .01, 1), TOP, z, z + .045, r, seg=1))
    if v.near and not h:
        return
    if v.near:
        for x in places(L)[1:-1:2]:                                        # rings to lash to
            s.both(tube("LASH RING", "tap_yellow", [(x + .30 + .045 * np.cos(t), w + .012, z - .20 + .045 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, v.pick(17, 9, 7))], .009, v.pick(6, 4, 3)))


def plates(v, L, w, z, top, mid, free, under):
    """Where the plates with writing go on each side's beam: {(side, name): (middle, length, lower edge, upper edge)}. On a shallow beam between the stake pockets, under stakes that lie down."""
    e = max(1.25, v.low / 2 - .85) - .35
    pockets, got = [(x - .13, x + .13) for x in places(L)], {}
    for k in (1, -1):
        taken = [(mid + k * .9 - .22, mid + k * .9 + .56), (mid + k * e - .26, mid + k * e + .26)]
        for name, want, sizes in (("NUMBER PLATE", -.42 * free - .6, ((1.70, .30, .30, 0), (1.50, .20, .26, 0), (1.25, .125, .160, 1), (.95, .125, .160, 1))), ("MARK PLATE", 1.7, ((1.10, .34, .28, 0), (.80, .22, .26, 0), (.60, .125, .160, 1))),
                                  ("NAME", 3.0, ((1.30, .16, .22, 0), (1.0, .125, .160, 1), (.80, .125, .160, 1))),
                                  ("TABLE PLATE", .35, ((.92, .30, .30, 0), (.92, .28, .25, 0)))):
            for long, high, down, shallow in sizes:
                x = free_place(mid - k * want, long, top - down - high + .035 * shallow, taken + pockets * shallow, under, L)
                if x is not None:
                    taken.append((x - long / 2 - .06, x + long / 2 + .06))
                    got[k, name] = (x, long, top - down - high, top - down)
                    break
    return got


def letter(s, v, Y, got):
    """Number, name, tables on their plates."""
    y = Y + .048
    for (k, name), (x, long, z0, z1) in got.items():
        if name == "NAME":
            G.owner(s, k, x, (z0 + z1) / 2, Y, high=min(.09, long / 9), wide=long)
            continue
        s.put(M.slab(name, C, rect(x - long / 2, z0, x + long / 2, z1, .01, 1), SIDE, *sorted((k * (Y + .03), k * y)), 0))
        left, high = x + k * (long / 2 - .06), z1 - z0
        if name == "MARK PLATE":
            s.logo.append((k, x, z0 + high / 2, long - .1, high - .03, y + .002))
        elif name == "TABLE PLATE":
            G.load_table(s, k, left, z0 + .010, y, (39, 48, 57, 64))
        else:
            G.number(s, k, x, z1 - (.09 if high > .15 else high / 2), y, high=min(.105 if high > .15 else .085, (long - .12) / 8.6), wide=long - .12)
            if high > .25:
                G.write(s, k, left, z0 + .045, y, (0, 0, "RS" if v.stakes != "none" else "RNS", .065), (.42, .008, f"{v.length + 1.24:.2f} M", .046), (.96, .008, "24.0 T", .046))


MODULES = (
    Body("flat", "Flat", flat, version=2, says=("number", "name", "mark"), zone=0, weight=4, length=(5.0, 27.0, .01, 22.35), over=2.7, belly=lambda v: v.bed - .8, bays=lambda v: bed(v, takes=(*OPEN, "coil")), gives=("bays",), mass=lambda v: .7 * v.length,
         usual={**W, "body_across": 2.8, "body_bed": 1.25, "body_top": 1.25, "body_stake_high": 1.3}, **OVER,
         **{**sized(ASKS, top=(.3, 1.8), bed=(.4, 1.6), fields=(Field("stakes", "Stakes", (Option("none", "Down"), Option("up", "Up"))), Number("stake_high", "Stakes' height", .4, 3.0, .05), Field("ends", "End walls", (Option("no", "Down"), Option("yes", "Up"))))),
            "close": True, "high": lambda v: max(v.top, v.bed + (v.stake_high if v.stakes != "none" else 0), v.bed + (.8 if v.ends == "yes" else 0))}),
)
