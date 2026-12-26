"""The hammer of a piling rig (task 0891g): it slides on the mast's rails, its drop weight inside it, a cap under it that holds the pile's head, a gate low on the mast
that leads the pile.

On the mast of ``rig_mast.py``; measured on the 93 t rig. The pile goes down with the hammer: what of it is longer than the hammer's height goes into the ground.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, prism, rbox, revolve, solid
from ._kit import Arm, Field, Move, Node, Number, Option, Put, Rig, Shape
from .rig_house import Bench, Spot, few
from .rig_mast import FACE, HALF, LEAN, UP, long_hose, mast_rig
from .rig_drill import claws, sections

AXIS = 1.66                                                           # the pile's line, before the mast
LOW = 2.10                                                            # the cap's lower edge with the hammer all the way down: over the gate
TALL = 5.30                                                           # from there to the hammer's top
GATE = 1.62                                                           # the gate's middle
SADDLE = 9.6
STEEL = "bark"                                                        # the browns of rolled steel that stood outside, dull (the frame has no look "rust")
WIDE = {"sheet": (.28, .66), "tube": (.36, .36), "concrete": (.27, .27), "none": (.36, .36)}          # half the room in the gate, fore and aft and across
MOVES = (*LEAN, Move("hammer", "Hammer up", 0.0, 16.0, "m", .1, 8.0), Move("blow", "Drop weight up", 0.0, 1.2, "m", .1, 0.0))


def reach(v):
    n = dict(v.n)
    return round((n["mast"] - LOW - TALL - .15) * n["big"], 1)


def work(v):
    most = math.floor((reach(v) + LOW * dict(v.n)["big"] - .15) * 2) / 2
    long = v.pile_long if v.pile_long is not None else min(8.0, most)
    return {"pile_long": long}, [(f"The hammer goes up {reach(v):g} m: a pile of at most {most:g} m stands under it, not {long:g}", ("pile_long",))] if long > most + 1e-6 and v.pile != "none" else []


def rig(look):
    def make(v, base) -> Rig:
        g = Spot(v)
        n, s, p = g.n, g.s, g.p
        top, long = n["mast"], v.pile_long if v.pile_long is not None else 8.0
        far = reach(v)
        rest = round(max(.3 * far, min(far, long - LOW * s + .30)), 1) if v.pile != "none" else round(.3 * far, 1)
        at = p(AXIS, 0, LOW)
        eye = p(AXIS, 0, LOW + TALL + .10)
        R = mast_rig(v, base, (-18.0, 18.0), (-18.0, 18.0), sections(top), look, ((lambda at_: at_("hammer", eye, "mast")), AXIS), wind=lambda c: -c["hammer"], lie=72.0, reach=8.0)
        nodes = [Node("hammer", "Hammer", "mast", at, "slide", lambda c, a: c["hammer"], (0.0, 0.0, 1.0)), Node("drop_weight", "Drop weight", "hammer", at, "slide", lambda c, a: c["blow"], (0.0, 0.0, 1.0))]
        half = WIDE[v.pile]
        out = .26 if half[1] > .5 else 0.0                            # so much farther out the hoses leave the mast beside the wide cap of the sheet piles
        puts = [Put("hammer_frame", {"r": s}, "hammer", at, "tool"), Put("hammer_head", {"r": s, "wide": .62 * out}, "hammer", at, "tool"), Put("hammer_weight", {"r": s}, "drop_weight", at, "arm"), Put("pile_cap", {"r": s, "sizes": half}, "hammer", at, "arm"),
                Put("pile_gate", {"r": s, "sizes": half}, "mast", p(FACE, 0, GATE), "arm"), Put("hose_saddle", {"r": s, "wide": out}, "mast", p(.45, -HALF, n.get("saddle", SADDLE)), "arm")]
        if v.pile != "none":
            puts.append(Put("pile_" + v.pile, {"long": round(long, 3)}, "hammer", (at[0], at[1], at[2] + .25 * s), "arm"))
        lines = []
        for k in range(5):
            y, z = -.66 - .055 * (k % 2), n.get("saddle", SADDLE)
            lines.append(long_hose(f"hammer_hose_{k + 1}", "Hose to the hammer", "mast", ("mast", tuple(np.subtract(p(.62 + .05 * k, y, z + .20 - .035 * k), (0, out, 0)))), (.35, -.35, .85), ("hammer", tuple(np.subtract(p(AXIS - .22 + .075 * k, -.62, LOW + 3.93), (0, .62 * out, 0)))), (.05, -.80, -.60),
                                   round((.026 if k < 3 else .016) * s, 4), 1.05, tied=True))
        bottom = p(AXIS, 0, LOW)[2] + (.25 * s - long if v.pile != "none" else 0)
        marks = [("hammer", p(AXIS + .44, y, LOW + z)) for y in (-.66, .45) for z in (.6, TALL)] + [("mast", p(AXIS + half[0] + .14, y * (half[1] + .16), GATE)) for y in BOTH] + ([("hammer", (at[0], 0.0, bottom))] if v.pile != "none" else [])
        feels = [("mast", p(AXIS + half[0], y * half[1], GATE - .2)) for y in BOTH]
        return R.add(Rig([Move("hammer", MOVES[4].label, 0.0, far, "m", .1, rest), Move("blow", MOVES[5].label, 0.0, round(1.2 * s, 2), "m", .1, 0.0)], nodes, puts, [], lines, ("hammer", (at[0], 0.0, bottom)), marks, feels))
    return make


# --------------------------------------------------------------------------------------------- the hammer
@drawn
def frame(v):
    """The hammer's frame: two side plates with ribs that stand open in front, so that one sees the weight run; 0 = the cap's lower edge on the pile's line."""
    s = v.r
    x = (FACE - AXIS) * s
    b = Bench(v)
    near = X.near()
    for z in (.62, 2.30, 4.30) if near else ():
        b.add(*claws(z * s, (z + .34) * s, s, "HAMMER GUIDE", AXIS))
    z0, z1 = .55 * s, 3.78 * s
    b.add(X.slab("HAMMER BACK", "body", rounded([(-.40 * s, z0), (.40 * s, z0), (.40 * s, 4.72 * s), (-.40 * s, 4.72 * s)], .05 * s, pick(4, 1, 1)), FRONT, x + .131 * s, x + .165 * s, pick(.004, 0, 0), seg=1))
    for e in BOTH:
        o = [(x + .166 * s, z0), (.40 * s, z0), (.40 * s, z1), (x + .166 * s, z1)]
        if near:
            holes = [rounded([(-.24 * s, z), (.22 * s, z), (.22 * s, z + .62 * s), (-.24 * s, z + .62 * s)], .10 * s, pick(5, 1, 1)) for z in (np.array([.86, 1.80, 2.74]) * s)]
            M = prism(cross(rounded(o, [0, .06 * s, .06 * s, 0], pick(4, 1, 1))), SIDE, *sorted((e * .345 * s, e * .385 * s)))
            for h in holes:
                M = M - prism(cross(h), SIDE, -1, 1)
            b.add(solid("HAMMER FRAME", "body", M, 32))
            for z in (.62, 1.62, 2.56, 3.50):                         # ribs between the openings
                b.add(rbox("HAMMER RIB", "body", (.60 * s, .040 * s, .05 * s), (.045 * s, e * .404 * s, (z + .04) * s), 0, 0))
            b.add(*few(X.bead(np.array([(x + .168 * s, .6 * s), (x + .168 * s, 3.7 * s)]), e * .386 * s, -1, e, .009 * s)))
        else:
            b.add(X.slab("HAMMER FRAME", "body", o, SIDE, *sorted((e * .345 * s, e * .385 * s)), 0))
        b.add(rbox("HAMMER POST", "body", (.075 * s, .13 * s, z1 - z0), (.405 * s, e * .320 * s, (z0 + z1) / 2), .012 * s, 1))
    for z in (.62, 2.13, 3.70):                                       # cross pieces in front, bolted on
        b.add(rbox("HAMMER BRIDGE", "body", (.040 * s, .76 * s, .16 * s), (.464 * s, 0, z * s), .008, 1))
        b.add(*few(X.screw((.484 * s, e * .320 * s, (z + d) * s), (1, 0, 0), .026 * s, "castiron") for e in BOTH for d in (-.045, .045)))
    # ---- the ring the pile's cap hangs in, with the block that takes the blow
    b.add(X.slab("ANVIL HOUSING", "castiron", rounded([(-.37 * s, -.40 * s), (.43 * s, -.40 * s), (.43 * s, .40 * s), (-.37 * s, .40 * s)], .10 * s, pick(6, 2, 1)), TOP, .46 * s, .62 * s, pick(.010 * s, 0, 0), seg=1))
    if near:
        b.add(tube("ANVIL", "forged", [(.02 * s, 0, .60 * s), (.02 * s, 0, .80 * s)], .27 * s, pick(32, 14, 6)))
    b.boxes = [((.9 * s, .8 * s, 3.4 * s), (-.05 * s, 0, 2.2 * s))]
    return b.done()


@drawn
def head(v):
    """What stands on the hammer's frame: the lifting cylinder's housing, gas bottles beside it, the block the hoses end in, the eye of the rope."""
    s, w = v.r, v.wide                                                # (``wide``: the hoses' plate so much farther out)
    b = Bench(v)
    near = X.near()
    n = pick(28, 14, 6)
    b.add(X.slab("HAMMER DECK", "body", rounded([(-.40 * s, -.40 * s), (.47 * s, -.40 * s), (.47 * s, .40 * s), (-.40 * s, .40 * s)], .06 * s, pick(4, 1, 1)), TOP, 3.785 * s, 3.845 * s, pick(.006 * s, 0, 0), seg=1, holes=[[(.062 * s * math.cos(t), .062 * s * math.sin(t)) for t in np.arange(n) * 2 * math.pi / n]] if near else ()))
    if near:                                                          # the cylinder that lifts the weight, between two cheeks and a plate on top
        for e in BOTH:
            o = [(-.30 * s, 3.846 * s), (.27 * s, 3.846 * s), (.27 * s, 4.05 * s), (.19 * s, 4.45 * s), (.24 * s, 4.86 * s), (-.24 * s, 4.86 * s), (-.19 * s, 4.45 * s), (-.30 * s, 4.05 * s)]
            b.add(X.slab("HAMMER HEAD", "body", rounded(o, [0, 0, .1 * s, .3 * s, .04 * s, .04 * s, .3 * s, .1 * s], pick(5, 1, 1)), SIDE, *sorted((e * .155 * s, e * .185 * s)), pick(.004, 0, 0), seg=1))
        b.add(X.slab("HAMMER HEAD", "body", rounded([(-.25 * s, -.215 * s), (.25 * s, -.215 * s), (.25 * s, .215 * s), (-.25 * s, .215 * s)], .03 * s, pick(3, 1, 1)), TOP, 4.862 * s, 4.90 * s, 0, holes=[[(.060 * s * math.cos(t), .060 * s * math.sin(t)) for t in np.arange(n) * 2 * math.pi / n]]))
        q = [(.056, 3.847), (.150, 3.847), (.150, 3.90), (.115, 3.91), (.115, 4.74), (.140, 4.75), (.140, 4.86), (.056, 4.86)]
        b.add(revolve("HAMMER CYLINDER", "blackpaint", [(a * s, c * s) for a, c in q], n, "z", closed=True))
    else:
        b.add(rbox("HAMMER HEAD", "body", (.50 * s, .36 * s, 1.0 * s), (0, 0, 4.36 * s), 0, 0))
    if near:
        b.add(revolve("HAMMER CYLINDER", "blackpaint", [(.0, 5.27 * s), (.0, 5.22 * s), (.056 * s, 5.22 * s), (.056 * s, 4.90 * s), (.10 * s, 4.90 * s), (.10 * s, 4.96 * s), (.080 * s, 4.98 * s), (.080 * s, 5.25 * s), (.06 * s, 5.27 * s)], n, "z"))
        b.add(*few(X.screw((.17 * s * math.cos(t), .17 * s * math.sin(t), 4.90 * s), (0, 0, 1), .020 * s, "castiron", washer=False) for t in np.arange(8) * math.pi / 4))
        for xx, e in ((.36, 1), (.36, -1), (-.20, 1)):               # the gas bottles that push the weight down
            r, y = .085 * s, e * .30 * s
            b.add(revolve("GAS BOTTLE", "greypaint", [tuple(c) for c in rounded([(0, 3.844 * s), (r, 3.844 * s), (r, 4.61 * s), (r * .35, 4.61 * s), (r * .35, 4.68 * s), (0, 4.68 * s)], [0, .05 * s, .055 * s, 0, 0, 0], pick(9, 7, 1))], n, "z").moved(t=(xx * s, y, 0)))
            for z in (4.02, 4.40):
                b.add(revolve("BOTTLE STRAP", "zinc", [(r, z * s), (r + .006, z * s), (r + .006, (z + .035) * s), (r, (z + .035) * s)], n, "z").moved(t=(xx * s, y, 0)))
        b.add(rbox("VALVE BLOCK", "zinc", (.44 * s, .16 * s, .20 * s), (-.06 * s, -.264 * s, 4.06 * s), .008, 1), rbox("VALVE", "blackpaint", (.12 * s, .11 * s, .18 * s), (-.18 * s, -.262 * s, 4.25 * s), .008, 1))
        b.add(rbox("HOSE PLATE", "body", (.46 * s, .024 * s, .14 * s), (-.07 * s, -.52 * s - w, 3.93 * s), 0, 0), rbox("HOSE PLATE", "body", (.46 * s, .15 * s + w, .024 * s), (-.07 * s, -.45 * s - w / 2, 3.845 * s), 0, 0))
        for k in range(5):
            c = (-.22 + .075 * k) * s
            b.add(tube("HOSE COUPLING", "zinc", [(c, -.50 * s - w, 3.93 * s), (c, -.625 * s - w, 3.93 * s)], .030 * s, 6))
            b.add(*few(tube("HOSE COUPLING", "zinc", [(c, -.51 * s - w, 3.93 * s), (c, -.42 * s, 3.93 * s), (c, -.37 * s, 4.00 * s)], .018 * s, 8)))
    zt = 5.40 * s                                                     # the eye the rope is pinned in
    for e in BOTH:
        b.add(X.slab("HAMMER EYE", "forged", rounded([(-.20 * s, 4.80 * s), (.20 * s, 4.80 * s), (.07 * s, zt + .07 * s), (-.07 * s, zt + .07 * s)], [0, 0, .06 * s, .06 * s], pick(6, 2, 1)), SIDE, *sorted((e * .155 * s, e * .185 * s)), 0))
    b.add(tube("ROPE PIN", "steel", [(0, -.21 * s, zt), (0, .21 * s, zt)], .032 * s, pick(14, 7, 4)), tube("ROPE SOCKET", "forged", [(0, 0, zt - .04 * s), (0, 0, zt + .20 * s)], .030 * s, pick(12, 6, 4)))
    b.add(tube("ROPE SOCKET", "forged", [(0, -.05 * s, zt), (0, .05 * s, zt)], .060 * s, pick(18, 8, 4)))
    b.boxes = [((.8 * s, .7 * s, 1.2 * s), (0, 0, 4.4 * s))]
    return b.done()


@drawn
def weight(v):
    """The block that falls, on its rod; it runs between the frame's sides."""
    s = v.r
    out = [X.pressed("DROP WEIGHT", "castiron", [(-.31 * s, .82 * s), (.35 * s, .82 * s), (.35 * s, 2.50 * s), (-.31 * s, 2.50 * s)], .03 * s, SIDE, -.30 * s, .30 * s, .02 * s, pick(3, 1, 1), pick(2, 1, 1))]
    if X.near():
        out.append(tube("DROP WEIGHT ROD", "chrome", [(0, 0, 2.49 * s), (0, 0, 3.98 * s)], .050 * s, pick(18, 9, 5)))
        out.append(revolve("DROP WEIGHT ROD", "forged", [(0, 2.49 * s), (.12 * s, 2.49 * s), (.12 * s, 2.55 * s), (.07 * s, 2.60 * s), (0, 2.60 * s)], pick(20, 10, 6), "z"))
        out += [rbox("DROP WEIGHT SHOE", "worn", (.12 * s, .036 * s, .30 * s), (x * s, e * .315 * s, z * s), .004, 1) for e in BOTH for x in (-.20, .24) for z in (1.02, 2.30)]
        out.append(rbox("WEIGHT MARK", "white", (.004, .30 * s, .025 * s), (.351 * s, 0, 1.55 * s), 0, 0))
    return out


@drawn
def cap(v):
    """The cap on the pile's head: a cast bell under the anvil's housing; ``sizes`` = half its room."""
    s = v.r
    hx, hy = v.sizes
    hx, hy = hx + .045, hy + .045
    o = rounded([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], .09 if hx > .3 else .05, pick(6, 2, 1))
    i = K.grown(np.asarray(o), -.045)
    out = [solid("PILE CAP", "castiron", prism(cross(o) - cross(i), TOP, 0, .27 * s) if X.near() else prism(cross(o), TOP, 0, .27 * s), 32), X.slab("PILE CAP", "castiron", K.grown(np.asarray(o), .015).tolist(), TOP, .25 * s, .345 * s, pick(.008, 0, 0), seg=1)]
    out.append(X.slab("CAP WOOD", "wood", rounded([(-.30 * s, -.32 * s), (.36 * s, -.32 * s), (.36 * s, .32 * s), (-.30 * s, .32 * s)], .06 * s, pick(4, 1, 1)), TOP, .34 * s, .465 * s, 0))
    if X.near():
        for e in BOTH:
            for xx in (-.6 * hx, .6 * hx):                            # short ropes from the hammer hold it
                y = max(.44 * s, hy + .055)
                q = [(xx, e * .420 * s, .54 * s), (xx, e * (y + .015), .44 * s), (xx, e * y, .27 * s)]
                w = np.linspace(0, 1, pick(12, 6, 3))[:, None]
                q = [tuple(c) for c in (1 - w) ** 2 * np.array(q[0]) + 2 * w * (1 - w) * np.array([q[1][0], q[1][1], .47 * s]) + w * w * np.array(q[2])]
                out += [tube("CAP ROPE", "steel", q, .014 * s, pick(8, 4, 3)), rbox("CAP EYE", "forged", (.07 * s, .06 * s, .07 * s), q[0], .008, 1), rbox("CAP EYE", "castiron", (.06 * s, y - hy + .05, .04 * s), (xx, e * (y + hy) / 2, .27 * s), .006, 1)]
        out += [rbox("CAP RIB", "castiron", (.035, .030, .22 * s), (xx, e * (hy + .012), .13 * s), 0, 0) for e in BOTH for xx in (-hx * .25, hx * .25)]
    return out


@drawn
def gate(v):
    """The gate low on the mast: two arms round the pile, hinged, closed in front with a pin; 0 = on the mast's front face."""
    s = v.r
    hx, hy = v.sizes
    c = (AXIS - FACE) * s
    b = Bench(v)
    b.add(rbox("PILE GATE", "body", (.10 * s, .66 * s, .34 * s), (.135 * s, 0, 0), .010, 1))
    b.add(*few(X.screw((.185 * s, y * s, z * s), (1, 0, 0), .024 * s, "castiron") for y in (-.27, .27) for z in (-.11, .11)))
    for e in BOTH:
        y0, y1 = hy + .035, hy + .110
        o = [(.18 * s, .24 * s), (.30 * s, .24 * s), (c - hx - .02, y0), (c + hx + .035, y0), (c + hx + .035, .012), (c + hx + .115, .012), (c + hx + .115, y1), (c - hx - .05, y1), (.24 * s, .36 * s), (.18 * s, .36 * s)]
        if hy < .30 * s:                                              # a narrow pile: the arm runs straight forward
            o = [(.18 * s, .24 * s), (c - hx, y0), (c + hx + .035, y0), (c + hx + .035, .012), (c + hx + .115, .012), (c + hx + .115, y1), (c - hx, y1), (.18 * s, .33 * s)]
        for z in (-.10, .10):
            b.add(X.slab("PILE GATE ARM", "signal", rounded([(a, e * q) for a, q in o][::e], .02, pick(3, 1, 1)), TOP, (z - .018) * s, (z + .018) * s, pick(.003, 0, 0), seg=1))
        if X.near():
            b.add(tube("PILE GATE PIN", "steel", [(.225 * s, e * .295 * s, -.17 * s), (.225 * s, e * .295 * s, .17 * s)], .026 * s, pick(12, 6, 4)))
            for a, q, r in ((c + hx * .3, e * (hy + .040), .036), (c + hx + .040, e * min(.10, hy * .5), .036)):    # rollers the pile runs along
                b.add(tube("GATE ROLLER", "solid_rubber", [(a, q, -.075 * s), (a, q, .075 * s)], r, pick(16, 8, 4)))
    if X.near():
        b.add(tube("GATE PIN", "steel", [(c + hx + .075, 0, -.16 * s), (c + hx + .075, 0, .18 * s)], .018 * s, pick(10, 5, 4)))
    b.boxes = [((c + hx, .1, .2 * s), ((c + hx) / 2, e * (hy + .07), 0)) for e in BOTH]
    return b.done()


# --------------------------------------------------------------------------------------------- the piles, their heads at 0, down
@drawn
def sheet(v):
    """Two U sheet piles in each other's locks: 1.2 m wide, .42 m deep, 10 mm."""
    t, w, d = .011, .60, .21
    half = [(-.30, 0.0), (-.235, 0.0), (-.17, d), (.17, d), (.235, 0.0), (.30, 0.0)]
    out = []
    for e in BOTH:
        P = np.array([(e * (y + w / 2), e * z) for y, z in half])
        q = thick(P, t)
        out.append(solid("SHEET PILE", STEEL, prism(cross([(z, y) for y, z in q]), TOP, -v.long, 0), 32))
        if X.near():
            for y in (P[0][0], P[-1][0]):
                if abs(y) > .1:
                    out.append(rbox("PILE LOCK", STEEL, (.036, .030, v.long), (0, y, -v.long / 2), 0, 0))
    if X.near():
        out.append(rbox("PILE LOCK", STEEL, (.040, .050, v.long), (0, 0, -v.long / 2), 0, 0))
    return Model(out, boxes=[((.4, 1.2, v.long), (0, 0, -v.long / 2))])


def thick(P, t) -> list:
    """A line made ``t`` thick, as an outline."""
    d = np.diff(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    m = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]])
    m = m / np.maximum((m * np.vstack([n[:1], n])).sum(1), .3)[:, None]
    return np.vstack([P + m * t / 2, (P - m * t / 2)[::-1]]).tolist()


@drawn
def pipe(v):
    n = pick(48, 24, 10)
    return Model([revolve("STEEL TUBE PILE", STEEL, [(.242, -v.long), (.254, -v.long), (.254, 0), (.242, 0)], n, "z", closed=True) if X.near() else tube("STEEL TUBE PILE", STEEL, [(0, 0, -v.long), (0, 0, 0)], .254, 10)], boxes=[((.5, .5, v.long), (0, 0, -v.long / 2))])


@drawn
def concrete(v):
    a, c = .20, .02
    o = [(-a, -a + c), (-a + c, -a), (a - c, -a), (a, -a + c), (a, a - c), (a - c, a), (-a + c, a), (-a, a - c)]
    out = [solid("CONCRETE PILE", "concrete", prism(cross(o), TOP, -v.long, 0), 20)]
    if X.near():
        out += [tube("PILE EYE", "steel", [(a - .01, -.05, -v.long * f - .05), (a + .035, -.05, -v.long * f), (a + .035, .05, -v.long * f), (a - .01, .05, -v.long * f - .05)], .010, pick(8, 4, 3)) for f in (.22, .78)]
    return Model(out, boxes=[((.4, .4, v.long), (0, 0, -v.long / 2))])


CHOICES = (Field("pile", "Pile", (Option("tube", "Steel tube", 3), Option("sheet", "Sheet piles", 3), Option("concrete", "Concrete pile", 2), Option("none", "No pile", 1))), Number("pile_long", "Pile's length", 4.0, 14.0, .5, "m"))
STANDS = {"half": {"hammer": .5, "blow": .5}, "up": {"hammer": 1.0, "lean": 0.0, "side": 0.0, "lie": 0.0, "reach": 0.0}, "out": {"lean": 0.0, "lie": (72.0,), "side": 0.0, "reach": 0.0, "blow": 0.0}}
MODULES = (
    Arm("piling_mast", "Box mast with a hammer", None, weight=3, asks=UP, work=work, rig=rig("box"), moves=MOVES, head="hook", stands=STANDS, digs=True, fields=CHOICES),
    Arm("piling_mast_lattice", "Lattice mast with a hammer", None, weight=2, asks=UP, work=work, rig=rig("lattice"), moves=MOVES, head="hook", stands=STANDS, digs=True, fields=CHOICES),
    Shape("hammer_frame", "Hammer", frame, asks=("r",)), Shape("hammer_head", "Hammer's head", head, asks=("r", "wide")), Shape("hammer_weight", "Drop weight", weight, asks=("r",)), Shape("pile_cap", "Cap on the pile", cap, asks=("r", "sizes")),
    Shape("pile_gate", "Gate that leads the pile", gate, asks=("r", "sizes")), Shape("pile_sheet", "Sheet piles", sheet, asks=("long",)), Shape("pile_tube", "Steel tube pile", pipe, asks=("long",)), Shape("pile_concrete", "Concrete pile", concrete, asks=("long",)))
