"""The ropes of the cranes on a platform, wheel by wheel (task 0890c round 3; "check how the cables run for the cranes"): from each drum over its guide, along the boom, over the head and to and fro
between the wheels, to a socket at the end. Whatever the boom does, they stay on their wheels: ``core/boats/reeve.py``.

``great(p)`` for the great crane (``offshore_crane.plan``), ``small(p)`` for the crane on a post (``semi_deck.post``): (parts, moves). Counts are for a picture, not a rigging plan.
"""
import math

import numpy as np

from .. import plain as PL, reeve as RV, ship_kit as K
from ..model import Move
from ..reeve import W

E = np.array
SLEW, BOOM = "crane_slew", "crane_boom"


def xz(q) -> tuple:
    return float(q[0]), float(q[2])


def slab_at(name, mat, c, d, along, thick, deep, y, node, r=.02):
    """A plate standing in the plane of the wheels: its middle c (x, z), ``along`` long in direction d, ``deep`` the other way, ``thick`` in y."""
    d = E(d, float) / np.linalg.norm(d)
    q = PL.slab(name, mat, -along / 2, along / 2, -thick / 2, thick / 2, -deep / 2, deep / 2, 0 if PL.plain() or node == BOOM else r)
    return q.moved(E([[d[0], 0, -d[1]], [0, 1.0, 0], [d[1], 0, d[0]]]), (c[0], y, c[1]), node=node)


def lanes(first, pitch, n):
    return [first + pitch * i for i in range(n)]


def hooks(at, r, ys, k, prongs, node, mat="yellow", rope=.055, half=.17) -> list:
    """A hook block: wheels between cheeks, a cross head, the swivel, the hook; ``at`` = the wheels' middle (x, z), ``ys`` = their lanes, ``k`` = the size of the hook."""
    light, x, z = K.light(), *at
    y0, y1 = min(ys) - half * 1.5, max(ys) + half * 1.5
    ym, out = (y0 + y1) / 2, []
    if light:
        out.append(PL.slab("CRANE HOOK BLOCK", mat, x - .8 * r, x + .8 * r, y0, y1, z - .8 * r, z + .8 * r, 0, node))
    else:
        for y in ys:
            out += RV.wheel("CRANE BLOCK SHEAVE", W(at, r, 1, y), half, rope, node, pack=True)
        for y in (y0, y1):                                             # the cheeks: plates with cut corners, their edge doubled, a pin's nut on each
            q = [(-.55 * r, 1.22 * r), (.55 * r, 1.22 * r), (1.12 * r, .55 * r), (1.12 * r, -.7 * r), (.62 * r, -1.55 * r), (-.62 * r, -1.55 * r), (-1.12 * r, -.7 * r), (-1.12 * r, .55 * r)]
            t = .09 * k
            V = E([(x + a, y + e * t / 2, z + b) for e in (-1, 1) for a, b in q])
            T = [(0, i, i + 1) for i in range(1, 7)] + [(8, 8 + i + 1, 8 + i) for i in range(1, 7)] + [f for i in range(8) for f in ((i, 8 + i, 8 + (i + 1) % 8), (i, 8 + (i + 1) % 8, (i + 1) % 8))]
            from ..fit import outward
            from ...vehicles.kit import part
            out.append(outward(part("CRANE HOOK BLOCK", mat, V, E(T), 20, node)))
            s = 1 if y > ym else -1
            out.append(PL.cyl("CRANE PIN", "winch", (x, y, z), (x, y + s * .16 * k, z), .24 * r, 12, node))
            if not PL.plain():
                out += [PL.cyl("BOLT", "winch", (x + a, y, z + b), (x + a, y + s * .09 * k, z + b), .05 * k, 6, node) for a, b in ((-.45 * r, 1.05 * r), (.45 * r, 1.05 * r), (-.95 * r, -.6 * r), (.95 * r, -.6 * r))]
                out += [slab_at("CRANE KEEPER", mat, (x + e * 1.10 * r, z + .25 * r), (0, 1.0), .10 * k, y1 - y0, .06 * k, ym, node, 0) for e in (-1, 1)]       # bars that keep the rope in its groove
        if not PL.plain():                                             # stripes on the cheeks
            out += [slab_at("BLOCK STRIPE", "black", (x + a, z - 1.05 * r), (.6, .8), .9 * r, .012, .16 * r, y, node, 0) for y in (y0 - .045 * k - .008, y1 + .045 * k + .008) for a in (-.35 * r, .05 * r, .45 * r)]
    zc = z - 1.42 * r - .25 * k
    out.append(PL.rbox("CRANE HOOK BLOCK", mat, (1.15 * k, y1 - y0 + .30 * k, .80 * k), (x, ym, zc), .06, 1, node))
    c = E([x, ym, zc - .40 * k])
    out += [PL.cyl("CRANE SWIVEL", "winch", c, c - [0, 0, .22 * k], .52 * k, 20, node), PL.cyl("CRANE SWIVEL", "steel", c - [0, 0, .20 * k], c - [0, 0, .75 * k], .30 * k, 16, node)]
    c = c - [0, 0, 1.55 * k]
    P = np.linspace(0, 3.55, 5 if light else 8 if PL.plain() else 13)
    for i in range(prongs):
        for m in (1, -1) if prongs > 1 else (1,):
            g = math.pi / 2 * i
            e = E([math.cos(g) * m, math.sin(g) * m, 0])
            pts = [c + E([0, 0, .9 * k]), *[c + e * (.62 * k - .62 * k * math.cos(h)) - E([0, 0, .62 * k * math.sin(h) * 1.05]) for h in P]]
            out.append(PL.tube("CRANE HOOK", "steel", pts, [.27 * k, *np.interp(P / P[-1], [0, .45, .75, 1], [.27 * k, .35 * k, .26 * k, .10 * k])], 10, node))
    return out


def eye(at, r, k) -> float:
    """The height of the hook's bowl under a block (``hooks``)."""
    return at[1] - 1.42 * r - .25 * k - .40 * k - 1.55 * k - .62 * 1.05 * k


def ball(x, y, top, r, node, k) -> list:
    """The small fast hook at the very end: a black swivel, a heavy ball, a hook."""
    h = np.linspace(-1, 1, 5 if K.light() else 9)
    out = [PL.tube("CRANE HOOK BALL", "red", [(x, y, top - .9 * k - r - r * a) for a in h], [max(.16 * r, r * math.sqrt(max(0, 1 - a * a))) for a in h], 14, node), PL.cyl("CRANE SWIVEL", "winch", (x, y, top), (x, y, top - .95 * k), .13 * k, 10, node)]
    c = E([x, y, top - .9 * k - 2 * r - .75 * k])
    P = np.linspace(0, 3.55, 5 if K.light() else 11)
    return out + [PL.tube("CRANE HOOK", "steel", [c + E([0, 0, .8 * k]), *[c + E([.36 * k - .36 * k * math.cos(h), 0, -.38 * k * math.sin(h)]) for h in P]], [.13 * k, *np.interp(P / P[-1], [0, .45, 1], [.13 * k, .18 * k, .05 * k])], 8, node)]


def drum(x, z, r, wall, rope, parts_, node=SLEW, motor=1, q=1.0) -> list:
    """A drum across the bed: flanges at every place of ``parts_`` = ((y0, y1), …) with rope on it between, the shell's grooves, bearings, a brake disc, gearbox and motor at the end ``motor`` (+1 / -1); ``q`` = the size of what stands beside it."""
    light, plain, out = K.light(), PL.plain(), []
    ys = sorted({y for q in parts_ for y in q})
    n = 12 if light else 28
    for y0, y1 in parts_:
        out += RV.coil("CRANE ROPE DRUM", x, z, y0 + .05 * q, y1 - .05 * q, r, rope, node)
    out += [PL.cyl("CRANE DRUM FLANGE", "winch", (x, y - .05 * q, z), (x, y + .05 * q, z), wall, n, node) for y in ys]
    if light:
        return out
    a, b = (ys[0], ys[-1]) if motor > 0 else (ys[-1], ys[0])
    s = motor
    out.append(PL.cyl("CRANE DRUM SHAFT", "steel", (x, a - s * .55 * q, z), (x, b + s * .55 * q, z), .20 * r, 14, node))
    for y in (a - s * .32 * q, b + s * .32 * q):                               # a stool at each end, its bearing cap on top
        out += [PL.slab("CRANE DRUM STAND", "winch", x - .8 * wall, x + .8 * wall, y - .13 * q, y + .13 * q, z - 1.1 * r - .02, z - .25 * r, .03, node), PL.slab("CRANE DRUM STAND", "winch", x - .42 * r, x + .42 * r, y - .15 * q, y + .15 * q, z - .5 * r, z + .30 * r, .05, node)]
    out += [PL.cyl("CRANE BRAKE DISC", "steel", (x, b + s * .52 * q, z), (x, b + s * .57 * q, z), .92 * wall, n, node), PL.cyl("CRANE DRUM GEAR", "winch", (x, b + s * .62 * q, z), (x, b + s * 1.15 * q, z), .60 * wall, 24, node), PL.cyl("CRANE DRUM MOTOR", "band", (x + .25 * r, b + s * 1.12 * q, z), (x + .25 * r, b + s * 2.2 * q, z), .26 * wall, 18, node)]
    if not plain:                                                      # the brake's jaws, spokes on the outer flanges, bolts round them
        out += [PL.rbox("CRANE BRAKE", "red", (.40 * r, .34 * q, .55 * r), (x + e * .86 * wall, b + s * .545 * q, z), .03, 1, node) for e in (-1, 1)] + [PL.slab("CRANE BRAKE STAND", "winch", x + e * .86 * wall - .10 * r, x + e * .86 * wall + .10 * r, b + s * .545 * q - .08 * q, b + s * .545 * q + .08 * q, z - 1.1 * r, z - .2 * r, .01, node) for e in (-1, 1)]
        for y, e in ((ys[0], -1), (ys[-1], 1)):
            out += [slab_at("CRANE DRUM RIB", "winch", (x + .60 * wall * math.cos(g), z + .60 * wall * math.sin(g)), (math.cos(g), math.sin(g)), .70 * wall, .05 * q, .07 * r, y + e * .07 * q, node, 0) for g in np.arange(8) * math.pi / 4]
    return out


def _block(b, deep, drop, gap, top, title, lies) -> Move:
    """How a hook goes up and down. Parked under a boom at rest it is lifted with the boom, on as much rope as it hangs on; at work it keeps its height while the boom moves, and never runs into the head."""
    if lies:
        return Move((b[0], 0.0, b[1]), (0, 0, 1.0), "slide", -(b[1] + deep), drop - gap, on=top, title=title)
    return Move((b[0], 0.0, b[1]), (0, 0, 1.0), "under", -(b[1] + deep), drop - gap, on=SLEW, to=top, gap=gap, title=title)


def fall(out, moves, key, at, r, rb, ya, yb, rope, drop, back, title, gap, deep, mirror=False, lies=False) -> str:
    """A hook's own ropes under the head: wheels at ``at`` (on the boom), a block ``drop`` under them, to and fro between them. Gives the block's node. ``mirror`` = the same once more at -y."""
    top, way = f"{key}_top", f"{key}_falls"
    b = (at[0], at[1] - drop)
    moves[top] = Move((at[0], 0.0, at[1]), how="plumb", on=BOOM, to=SLEW, lo=0, hi=0)
    moves[key] = _block(b, deep, drop, gap, top, title, lies)
    moves[way] = Move((at[0], 0.0, at[1]), how="reach", on=top, to=key, lo=0, hi=0)
    for s in (1, -1) if mirror else (1,):
        out += RV.purchase("CRANE WIRE", W(at, r), W(b, rb), [s * y for y in ya], [s * y for y in yb], rope, (top, way, key), back, 1 if K.light() else 0)
    return key


def single(out, moves, at, r, y, rope, drop, gap, size, k, deep, title, half, lies) -> None:
    """The small hook on one part of rope: over the wheel at ``at`` straight down to its ball."""
    x, z = at
    zb = z - drop
    moves["crane_whip_top"] = Move((x, 0.0, z), how="plumb", on=BOOM, to=SLEW, lo=0, hi=0)
    moves["crane_whip"] = _block((x, zb), deep, drop, gap, "crane_whip_top", title, lies)
    moves["crane_whip_falls"] = Move((x, 0.0, z), how="reach", on="crane_whip_top", to="crane_whip", lo=0, hi=0)
    tip = W(at, r, 1, y)
    out.append(RV.leg("CRANE WIRE", (x + r, z), y, (x + r, zb), y, rope, "crane_whip_falls"))
    out += RV.lay("CRANE WIRE", tip, E([1.0, 0]), -85, rope, "crane_whip_top") + RV.wheel("CRANE SHEAVE", tip, half, rope, BOOM) + ball(x + r, y, zb + .02, size, "crane_whip", k)


# ------------------------------------------------------------------------------------------------- the great crane
def numbers(p):
    """Where its wheels stand; added to ``p``."""
    k = p.k
    p.over = lambda u: p.deep(u) / 2 + .95 * k                          # the ropes along the boom, over its middle line
    p.fan_a = W((p.top[0] + 1.3 * k, p.top[2] + 2.3 * k), 1.1 * k)      # the pack at the frame's head, the pack on the boom
    p.fan_b = W(xz(p.at(.765, 0, p.deep(.765) / 2 + 1.9 * k)), 1.1 * k)
    h = 9.5 * k
    p.rise = p.floor + h
    p.fx = .66 * p.R + (p.top[0] + .5 * k - .66 * p.R) * h / (p.top[2] - p.floor)        # the frame's leaning legs at that height
    p.guide = W((max(p.fx + 2.2 * k, .42 * p.R + 1.35 * k), p.rise), .8 * k)
    p.uk = .17
    p.hold = W(xz(p.at(p.uk, 0, p.over(p.uk) + .6 * k)), .6 * k, -1)
    p.main_at = xz(p.at(p.MAIN, 0, -p.deep(p.MAIN) / 2 - 1.9 * k))
    p.aux_at = xz(p.at(p.AUX, 0, -p.deep(p.AUX) / 2 - 1.35 * k))
    p.tip_at = xz(p.at(1.0, 0, 1.3 * k) + p.d * 1.5 * k)
    p.lift_lanes = {"main": .95 * k, "aux": -.35 * k, "whip": .35 * k}
    p.main_y = (lanes(.95 * k, .45 * k, 8), lanes(1.175 * k, .45 * k, 7))
    p.main_mid = 2.525 * k
    return p


def great(p) -> tuple:
    k, out, moves = p.k, [], {}
    light = K.light()
    big, thin, whip = .055 * k ** .5, .038 * k ** .5, .026 * k ** .5
    # the drums on the bed: the boom's (two ropes), the main hooks' (two), the second hook's and the small one's on one shaft
    zd = lambda r: p.floor + 1.1 * r + .06                             # noqa: E731
    r1, r2, r3 = 1.24 * k, 1.08 * k, .84 * k
    d1, d2, d3 = W((.10 * p.R, zd(r1)), r1 + 0, -1), W((.42 * p.R, zd(r2)), r2, -1), W((.68 * p.R, zd(r3)), r3, 1)
    out += drum(*d1.c, r1, 1.5 * k, big, ((-3.3 * k, -.15 * k), (.15 * k, 3.3 * k)), motor=p.side) + drum(*d2.c, r2, 1.32 * k, big, ((-2.8 * k, -.15 * k), (.15 * k, 2.8 * k)), motor=-p.side) + drum(*d3.c, r3, 1.05 * k, thin, ((-2.0 * k, -.05 * k), (.05 * k, 1.5 * k)), motor=p.side)
    # ------- what holds the boom: two ropes, each five times to and fro
    N = RV.ends(moves, "crane_fan", p.fan_a, p.fan_b, SLEW, BOOM)
    fa, fb = lanes(1.8 * k, .30 * k, 6), lanes(1.95 * k, .30 * k, 5)
    for s in (-1, 1):
        w1 = W(p.fan_a.c, p.fan_a.r, 1, s * fa[0])
        n, a, b = RV.tangent(W(d1.c, r1, -1), w1)
        out.append(RV.leg("CRANE WIRE", a, s * 1.45 * k, b, w1.y, big, SLEW))
        n1 = RV.tangent(w1, p.fan_b)[0]
        turn = RV.bend(n, n1, 1)
        out += RV.lay("CRANE WIRE", w1, n, min(50.0, turn), big, SLEW)
        out += RV.purchase("CRANE STAY WIRE", p.fan_a, p.fan_b, [s * y for y in fa], [s * y for y in fb], .0475 * k ** .5, (N["ra"], N["way"], N["rb"]), 65.0, 2 if light else 0)
        for y in fa[:5] if not light else (fa[2],):
            out += RV.wheel("CRANE SHEAVE", W(p.fan_a.c, p.fan_a.r, 1, s * y), .12 * k, .0475 * k ** .5, SLEW, pack=True)
        for y in fb if not light else (fb[2],):
            out += RV.wheel("CRANE SHEAVE", W(p.fan_b.c, p.fan_b.r, 1, s * y), .12 * k, .0475 * k ** .5, BOOM, pack=True)
        ax, az = p.fan_a.c
        z0 = p.top[2] + .7 * k
        for y in (1.55 * k, 3.48 * k):                                 # plates that carry the packs, their axles
            out.append(PL.slab("CRANE FRAME HEAD", "crane", ax - .55 * k, ax + .55 * k, *sorted((s * y - .09 * k, s * y + .09 * k)), z0, az + .45 * k, .03, SLEW))
            out.append(slab_at("CRANE BOOM BRACKET", "crane", E(p.fan_b.c) - E(xz(p.q)) * .85 * k, xz(p.q), 2.6 * k, .18 * k, 1.5 * k, s * y, BOOM))
        out += [PL.cyl("CRANE AXLE", "steel", (ax, s * 1.42 * k, az), (ax, s * 3.62 * k, az), .24 * k, 14, SLEW), PL.cyl("CRANE AXLE", "steel", (p.fan_b.c[0], s * 1.42 * k, p.fan_b.c[1]), (p.fan_b.c[0], s * 3.62 * k, p.fan_b.c[1]), .24 * k, 14, BOOM)]
        if not light:
            out.append(slab_at("CRANE BOOM BRACKET", "crane", xz(p.at(.765, 0, p.deep(.765) / 2 + .28 * k)), xz(p.d), 1.7 * k, 3.6 * k, .5 * k, s * 3.4 * k, BOOM))          # the beam under them, from chord to chord
    # ------- the hooks' ropes: up from their drums, forward over a guide on the frame, under a wheel that holds them down on the boom, over rollers to the head
    G, H = p.guide, p.hold
    M = RV.ends(moves, "crane_lead", G, H, SLEW, BOOM)
    roll = [W(xz(p.at(u, 0, p.over(u) - .28 * k)), .28 * k) for u in (.25, .50, .72)]
    up = lambda u, r, more=0.0: xz(p.at(u + more / p.L, 0, p.over(u) - r))                                          # noqa: E731
    big_way = [W(up(p.MAIN, .8 * k, .4 * k), .8 * k), W(p.main_at, 1.2 * k)]
    aux_way = [W(up(p.MAIN, .8 * k, .4 * k), .8 * k), W(up(p.AUX, .55 * k, .2 * k), .55 * k), W(p.aux_at, .75 * k)]
    tip_way = [W(up(p.MAIN, .8 * k, .4 * k), .8 * k), W(up(p.AUX, .55 * k, .2 * k), .55 * k), W(p.tip_at, .5 * k)]
    ropes = [(d2, 1.0 * k, .95 * k, big, big_way, .95 * k), (d2, -1.0 * k, -.95 * k, big, big_way, -.95 * k), (d3, -.55 * k, -.35 * k, thin, aux_way, -.45 * k), (d3, .60 * k, .35 * k, whip, tip_way, .35 * k)]
    lane = lambda w, y: W(w.c, w.r, w.s, y)                            # noqa: E731
    for dr, y0, y, rope, head, last in ropes if not light else ropes[:1]:
        g, h = lane(G, y), lane(H, y)
        n, a, b = RV.tangent(dr, g)
        out.append(RV.leg("CRANE WIRE", a, y0, b, y, rope, SLEW))
        out += RV.lay("CRANE WIRE", g, n, 45, rope, SLEW) + RV.span("CRANE WIRE", M, g, h, rope, 60, 18)
        way = [h, *[lane(w, y) for w in roll], *[lane(w, y) for w in head[:-1]], lane(head[-1], last)]
        got, first, end = RV.run("CRANE WIRE", way, rope, BOOM)
        out += got + RV.lay("CRANE WIRE", h, first, -20, rope, BOOM) + RV.lay("CRANE WIRE", way[-1], end, 45 if len(head) == 2 or head is aux_way else 80, rope, BOOM)
        if light:
            continue
        for w, u in ((g, None), (h, .17)):
            out += RV.wheel("CRANE SHEAVE", w, .12 * k, rope, SLEW if u is None else BOOM)
        for w in way[1:4]:
            out += RV.wheel("CRANE ROLLER", w, .13 * k, rope, BOOM, "steel", pack=True)
        for w in way[4:-1]:
            out += RV.wheel("CRANE SHEAVE", w, .13 * k, rope, BOOM)
    if not light:
        out += _carriers(p, roll, big_way[0], aux_way[1])
    # ------- under the head: the main hooks (two blocks of seven wheels, 14 parts each), the second hook (eight parts), the small one (one part)
    ya, yb = p.main_y
    main = fall(out, moves, "crane_main", p.main_at, 1.2 * k, 1.05 * k, ya, yb, big, p.drop[0] + 1.5 * k, 40, "Crane: main hooks", 3.2 * k, 30, True, p.lies)
    aux_y = (lanes(-.45 * k, .30 * k, 5), lanes(-.30 * k, .30 * k, 4))
    aux = fall(out, moves, "crane_aux", p.aux_at, .75 * k, .65 * k, *aux_y, thin, p.drop[1] + 1.0 * k, 40, "Crane: second hook", 2.1 * k, 30, lies=p.lies)
    for s in (-1, 1):
        for y in ya[:7] if not light else (ya[3],):
            out += RV.wheel("CRANE SHEAVE", W(p.main_at, 1.2 * k, 1, s * y), .16 * k, big, BOOM, pack=True)
        out += hooks((p.main_at[0], p.main_at[1] - p.drop[0] - 1.5 * k), 1.05 * k, [s * y for y in (yb if not light else yb[2:5])], 1.3 * k, 2, main, rope=big, half=.16 * k)
    for y in aux_y[0][:4] if not light else (0.0,):
        out += RV.wheel("CRANE SHEAVE", W(p.aux_at, .75 * k, 1, y), .11 * k, thin, BOOM, pack=True)
    out += hooks((p.aux_at[0], p.aux_at[1] - p.drop[1] - 1.0 * k), .65 * k, aux_y[1] if not light else [0.0], .8 * k, 1, aux, rope=thin, half=.11 * k)
    # the hangers of both: plates down from the lower chords, an axle through them
    dq = xz(p.q)
    for at, u, ys, wide, t, paint in ((p.main_at, p.MAIN, (-4.33 * k, -.62 * k, .62 * k, 4.33 * k), 2.0 * k, .16 * k, "crane"), (p.aux_at, p.AUX, (-.72 * k, 1.0 * k), 1.2 * k, .12 * k, "yellow")):
        top = E(xz(p.at(u, 0, -p.deep(u) / 2 + .25 * k)))
        low = E(at) - E(dq) * .35 * k
        out += [slab_at("CRANE HANGER", paint, (top + low) / 2, dq, float(np.linalg.norm(top - low)), t, wide, y, BOOM) for y in ys]
        out.append(PL.cyl("CRANE AXLE", "steel", (at[0], ys[0] - .15 * k, at[1]), (at[0], ys[-1] + .15 * k, at[1]), .26 * k * (1 if at is p.main_at else .6), 14, BOOM))
        w = max(p.wide(u) + .3 * k, 2 * abs(ys[0]))
        out += [slab_at("CRANE HANGER", "crane", top + E(xz(p.d)) * e * wide * .5, xz(p.d), .45 * k, w, .55 * k, 0, BOOM) for e in (-1, 1)]       # two beams across, from chord to chord
    # the small hook: a single part from the wheel at the very end
    y, (x, z) = .35 * k, p.tip_at
    single(out, moves, p.tip_at, .5 * k, y, whip, p.drop[2] + .6 * k, 1.2 * k, .42 * k, .8 * k, 30, "Crane: small hook", .10 * k, p.lies)
    c = (E(xz(p.at(.975, 0, .55 * k))) + E(p.tip_at) + E(xz(p.d)) * .3 * k) / 2
    n = float(np.linalg.norm(E(p.tip_at) - xz(p.at(.975, 0, .55 * k)))) + .3 * k
    out += [slab_at("CRANE BOOM HEAD", "red", c, E(p.tip_at) - xz(p.at(.975, 0, .55 * k)), n, .10 * k, .75 * k, y + e * .24 * k, BOOM) for e in (-1, 1)]
    out.append(PL.cyl("CRANE AXLE", "steel", (x, y - .4 * k, z), (x, y + .4 * k, z), .10 * k, 10, BOOM))
    return out, moves


def small_numbers(p):
    """The same for the crane on a post."""
    k = p.k
    p.over = lambda u: p.h(u) / 2 + .35 * k
    p.fan_a = W((p.top[0] + .1 * k, p.top[2] + .80 * k), .34 * k)
    p.fan_b = W(xz(p.at(.93, 0, p.h(.93) / 2 + .85 * k)), .34 * k)
    p.rise = p.floor + 3.4 * k
    p.fx = .7 * k + (p.top[0] + .2 * k - .7 * k) * 3.4 / 8.2
    p.guide = W((p.fx + .42 * k, p.rise), .28 * k)
    p.uk = max(.15, 6.5 * k / p.L)
    p.hold = W(xz(p.at(p.uk, 0, p.over(p.uk) + .25 * k)), .25 * k, -1)
    p.main_at = xz(p.at(.90, 0, -p.h(.90) / 2 - .62 * k))
    p.tip_at = xz(p.at(1.0, 0, .30 * k) + p.d * .30 * k)
    return p


def small(p) -> tuple:
    k, out, moves = p.k, [], {}
    light = K.light()
    rope, thin = .018 * k ** .5, .014 * k ** .5
    out += drum(-1.9 * k, p.floor + 2.6 * k + .40 * k, .34 * k, .44 * k, rope, ((-.55 * k, .55 * k),), q=.28 * k)
    out += drum(.6 * k, p.floor + .36 * k, .28 * k, .38 * k, rope, ((-.62 * k, -.04 * k), (.04 * k, .62 * k)), motor=-1, q=.28 * k)
    # the rope that holds the boom: three times to and fro, both packs between their plates
    N = RV.ends(moves, "crane_fan", p.fan_a, p.fan_b, SLEW, BOOM)
    fa, fb = lanes(-.255 * k, .17 * k, 4), lanes(-.17 * k, .17 * k, 3)
    w1 = W(p.fan_a.c, p.fan_a.r, 1, fa[0])
    n, a, b = RV.tangent(W((-1.9 * k, p.floor + 3.0 * k), .34 * k, -1), w1)
    out.append(RV.leg("CRANE WIRE", a, -.20 * k, b, w1.y, rope, SLEW))
    out += RV.lay("CRANE WIRE", w1, n, min(30.0, RV.bend(n, RV.tangent(w1, p.fan_b)[0], 1)), rope, SLEW)
    out += RV.purchase("CRANE STAY WIRE", p.fan_a, p.fan_b, fa, fb, rope, (N["ra"], N["way"], N["rb"]), 70.0, 1 if light else 0)
    for y in fa[:3] if not light else (0.0,):
        out += RV.wheel("CRANE SHEAVE", W(p.fan_a.c, p.fan_a.r, 1, y), .06 * k, rope, SLEW)
    for y in fb if not light else (0.0,):
        out += RV.wheel("CRANE SHEAVE", W(p.fan_b.c, p.fan_b.r, 1, y), .06 * k, rope, BOOM)
    (ax, az), (bx, bz), dq, dd = p.fan_a.c, p.fan_b.c, xz(p.q), xz(p.d)
    for s in (-1, 1):
        out += [PL.slab("CRANE FRAME HEAD", "crane", ax - .2 * k, ax + .2 * k, *sorted((s * .36 * k, s * .42 * k)), p.top[2] + .3 * k, az + .16 * k, .01, SLEW), slab_at("CRANE BOOM BRACKET", "red", E((bx, bz)) - E(dq) * .38 * k, dq, 1.10 * k, .06 * k, .80 * k, s * .39 * k, BOOM)]
    out += [PL.cyl("CRANE AXLE", "steel", (ax, -.46 * k, az), (ax, .46 * k, az), .07 * k, 10, SLEW), PL.cyl("CRANE AXLE", "steel", (bx, -.46 * k, bz), (bx, .46 * k, bz), .07 * k, 10, BOOM), slab_at("CRANE BOOM BRACKET", "red", xz(p.at(.93, 0, p.h(.93) / 2 + .02 * k)), dd, .55 * k, p.w(.93) + .1 * k, .20 * k, 0, BOOM)]
    # the hooks' ropes
    G, H = p.guide, p.hold
    M = RV.ends(moves, "crane_lead", G, H, SLEW, BOOM)
    lane = lambda w, y: W(w.c, w.r, w.s, y)                            # noqa: E731
    U = (.55, .78) if p.uk < .45 else (.78,)
    roll = [W(xz(p.at(u, 0, p.over(u) - .12 * k)), .12 * k) for u in U]
    head = W(xz(p.at(.90 + .045 * k / p.L, 0, p.over(.90) - .28 * k)), .28 * k)
    dr = W((.6 * k, p.floor + .36 * k), .28 * k, 1)
    for y0, y, r, last in ((-.30 * k, -.24 * k, rope, W(p.main_at, .325 * k, 1, -.24 * k)), (.25 * k, .10 * k, thin, W(p.tip_at, .25 * k, 1, .10 * k)))[:1 if light else 2]:
        g, h = lane(G, y), lane(H, y)
        n, a, b = RV.tangent(dr, g)
        out.append(RV.leg("CRANE WIRE", a, y0, b, y, r, SLEW))
        out += RV.lay("CRANE WIRE", g, n, 40, r, SLEW) + RV.span("CRANE WIRE", M, g, h, r, 60, 10)
        way = [h, *[lane(w, y) for w in roll], lane(head, y), last]
        got, first, end = RV.run("CRANE WIRE", way, r, BOOM)
        out += got + RV.lay("CRANE WIRE", h, first, -12, r, BOOM) + RV.lay("CRANE WIRE", last, end, 45 if y < 0 else 80, r, BOOM)
        if not light:
            out += RV.wheel("CRANE SHEAVE", g, .055 * k, r, SLEW) + RV.wheel("CRANE SHEAVE", h, .055 * k, r, BOOM) + RV.wheel("CRANE SHEAVE", way[-2], .055 * k, r, BOOM)
            for w in way[1:-2]:
                out += RV.wheel("CRANE ROLLER", w, .05 * k, r, BOOM, "steel", pack=True)
    if not light:                                                      # what the wheels turn in
        t = 3.4 / 8.2
        w = (1.45 - .70 * t) * k
        ys = (-.36 * k, -.07 * k, .22 * k)
        out.append(PL.slab("CRANE FRAME BEAM", "crane", p.fx - .24 * k, p.fx - .02 * k, -w, w, p.rise - .13 * k, p.rise + .13 * k, .01, SLEW))
        out += [PL.slab("CRANE GUIDE ARM", "crane", p.fx - .05 * k, G.c[0] + .14 * k, y - .025 * k, y + .025 * k, p.rise - .12 * k, p.rise + .12 * k, 0, SLEW) for y in ys] + [PL.cyl("CRANE AXLE", "steel", (G.c[0], ys[0] - .05 * k, G.c[1]), (G.c[0], ys[-1] + .05 * k, G.c[1]), .05 * k, 8, SLEW)]
        for w in (H, *roll, head):
            s = float((E(w.c) - E(xz(p.pin))) @ E(dd)) / p.L
            base = E(xz(p.at(s, 0, p.h(s) / 2)))
            up = float((E(w.c) - base) @ E(dq))
            out += [slab_at("CRANE ROLLER STAND", "crane", base + E(dq) * (up + .08 * k) / 2, dq, up + .08 * k, .03 * k, .2 * k, y, BOOM, 0) for y in ys]
            out += [slab_at("CRANE ROLLER BEAM", "crane", base, xz(p.d), .22 * k, p.w(s), .16 * k, 0, BOOM), PL.cyl("CRANE AXLE", "steel", (w.c[0], ys[0] - .05 * k, w.c[1]), (w.c[0], ys[-1] + .05 * k, w.c[1]), .045 * k, 8, BOOM)]
    # under the head: the main hook on six parts, the small one on a single part at the nose
    ya, yb = lanes(-.24 * k, .16 * k, 4), lanes(-.16 * k, .16 * k, 3)
    x, z = p.main_at
    main = fall(out, moves, "crane_main", (x, z), .325 * k, .27 * k, ya, yb, rope, p.drop, 40, "Deck crane: main hook", 1.0 * k, 25, lies=p.lies)
    for y in ya[:3] if not light else (0.0,):
        out += RV.wheel("CRANE SHEAVE", W((x, z), .325 * k, 1, y), .055 * k, rope, BOOM)
    out += hooks((x, z - p.drop), .27 * k, yb if not light else [0.0], .42 * k, 1, main, rope=rope, half=.055 * k)
    top = E(xz(p.at(.90, 0, -p.h(.90) / 2 + .05 * k)))
    low = E((x, z)) - E(dq) * .14 * k
    out += [slab_at("CRANE HANGER", "crane", (top + low) / 2, dq, float(np.linalg.norm(top - low)), .05 * k, .55 * k, y, BOOM) for y in (-.34 * k, .37 * k)] + [slab_at("CRANE HANGER", "crane", top + E(dd) * e * .2 * k, dd, .16 * k, p.w(.90) + .1 * k, .18 * k, 0, BOOM) for e in (-1, 1)] + [PL.cyl("CRANE AXLE", "steel", (x, -.40 * k, z), (x, .43 * k, z), .07 * k, 10, BOOM)]
    single(out, moves, p.tip_at, .25 * k, .10 * k, thin, 1.0 * p.drop + .5 * k, .8 * k, .20 * k, .45 * k, 25, "Deck crane: small hook", .055 * k, p.lies)
    out.append(PL.cyl("CRANE AXLE", "steel", (p.tip_at[0], -.38 * k, p.tip_at[1]), (p.tip_at[0], .38 * k, p.tip_at[1]), .06 * k, 8, BOOM))
    return out, moves


def _carriers(p, roll, lead, second) -> list:
    """What the wheels along the boom turn in: the guide's beam on the frame, plates on the boom."""
    k, out = p.k, []
    G, H, dq = p.guide, p.hold, xz(p.q)
    t = (p.rise - p.floor) / (p.top[2] - p.floor)
    w = (.74 - .34 * t) * p.R
    out.append(PL.slab("CRANE FRAME BEAM", "crane", p.fx - .4 * k, p.fx + .4 * k, -w, w, p.rise - .45 * k, p.rise + .45 * k, .03, SLEW))
    out += [PL.slab("CRANE GUIDE ARM", "crane", p.fx, G.c[0] + .35 * k, y - .06 * k, y + .06 * k, p.rise - .38 * k, p.rise + .38 * k, .02, SLEW) for y in (-1.22 * k, -.66 * k, 0.0, .66 * k, 1.22 * k)]
    out.append(PL.cyl("CRANE AXLE", "steel", (G.c[0], -1.4 * k, G.c[1]), (G.c[0], 1.4 * k, G.c[1]), .14 * k, 12, SLEW))
    for w, u, r in ((H, p.uk, .14), *((q, u, .09) for q, u in zip(roll, (.25, .50, .72))), (lead, p.MAIN, .15), (second, p.AUX, .12)):
        ys = (-1.22 * k, -.66 * k, 0.0, .66 * k, 1.22 * k) if w is not second else (-.62 * k, 0.0, .62 * k)
        s = float((E(w.c) - E(xz(p.pin))) @ E(xz(p.d))) / p.L          # its own place along the boom
        base = E(xz(p.at(s, 0, p.deep(s) / 2)))
        h = float((E(w.c) - base) @ E(dq))
        out += [slab_at("CRANE ROLLER STAND", "crane", base + E(dq) * (h + .20 * k) / 2, dq, h + .20 * k, .07 * k, .5 * k, y, BOOM, 0) for y in ys]
        out.append(slab_at("CRANE ROLLER BEAM", "crane", base + E(dq) * .05 * k, xz(p.d), .55 * k, p.wide(s), .42 * k, 0, BOOM))
        out.append(PL.cyl("CRANE AXLE", "steel", (w.c[0], ys[0] - .1 * k, w.c[1]), (w.c[0], ys[-1] + .1 * k, w.c[1]), r * k, 10, BOOM))
    return out

