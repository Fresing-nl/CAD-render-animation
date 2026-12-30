"""The ladder of a dredger with a cutter (task 0890e3): in the opening at her bow, on its hinge, held by ropes from a frame over it; behind it the winches: one lifts it, two pull it from side to
side. Drawn as it is asked for, up or digging; the ladder turns down and its cutter goes round. Shapes: ``cutter_gear.py``; places: ``ship_pontoon.Plan``."""
import math

import numpy as np

from .. import cutter_gear as G, cutter_head as CH, dredge_gear as D, plain as PL, reeve as RV, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from ..ship_goods import Cargo
from ..ship_pontoon import plan_of

E = np.array
GROUP = "Bow and stern"
C = D.C
ROOM = 3.55                                                             # the winches' strip of deck behind the opening, by the size of her gear


def sizes(v) -> dict:
    p = plan_of(v)
    dig = v.state == "dig"
    a = p.slope(min(v.depth, p.dig)) if dig else p.up
    x, _y, z = p.hinge
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    at = lambda q: E([x + c * q[0] + s * q[2], q[1], z - s * q[0] + c * q[2]])                       # noqa: E731
    return {"p": p, "a": a, "at": at, "hinge": E([x, 0.0, z]), "xw": -p.slot - .35 - .5 * ROOM * p.k, "dig": dig}


def _winches(p):
    """[(y, size, which way its rope goes)] of the three winches side by side: the middle one lifts the ladder."""
    k = min(.80 * p.k, (p.beam / 2 - .55) / 4.2)
    return [(-2.80 * k, k), (0.0, k), (2.80 * k, k)]


def _make(v):
    q = sizes(v)
    p, at, xw, a, k = q["p"], q["at"], q["xw"], q["a"], q["p"].k
    parts = []
    R = D.about((0, 1, 0), a)
    out = q["dig"] and v.wires == "yes"                                 # its side wires run out to their anchors
    own = lambda b: R.T @ (E(b, float) - q["hinge"])                    # noqa: E731
    got, hold, wires = G.ladder(p, "ladder", "cutter", pumped(v), tuple(own(_bed(v, q, s)) for s in (-1, 1)) if out else (None, None))
    parts += [m.moved(R, q["hinge"], node=m.node) for m in got]
    moves = {"ladder": Move(tuple(q["hinge"]), (0, 1, 0), "turn", p.up - a, p.slope(p.dig) - a, title="Ladder: up and down"),
             "cutter": Move(tuple(at((p.ladder, 0, 0))), tuple(R @ E([1.0, 0, 0])), "turn", on="ladder", free=True, title="Cutter: goes round")}
    # its bearings in the opening's corners
    hx, _hy, hz = q["hinge"]
    for s in (-1, 1):
        parts += [PL.slab("HINGE SEAT", D.C, -p.slot - .03, hx + .34 * k, *sorted((s * (p.gap - .10), s * (p.gap + .02))), hz - .34 * k, hz + .30 * k, .02)]
        parts += [G.across("HINGE CAP", D.C, hx, *sorted((s * (p.gap - .13), s * (p.gap + .03))), hz, .27 * k, n=22)]
        if not PL.plain() and not K.light():                            # in two halves: a joint, two studs through each side, a plate that keeps the pin in, a pipe for grease
            y = s * (p.gap - .06)
            parts += [D.cyl("CAP STUD", "steel", (hx + g * .285 * k, y, hz - .10 * k), (hx + g * .285 * k, y, hz + .34 * k), .030 * k, 8) for g in (-1, 1)] + [PL.slab("HINGE CAP", D.C, hx + g * .285 * k - .06 * k, hx + g * .285 * k + .06 * k, *sorted((s * (p.gap - .12), s * p.gap)), hz + .02, hz + .30 * k, .005) for g in (-1, 1)]
            parts += [D.tube("GREASE PIPE", "steel", [(hx, y, hz + .26 * k), (hx, y, hz + .42 * k), (-p.slot - .10, y, .06), (-p.slot - .30, y, .03)], .008, 5)]
    fr, head = G.frame(p)
    parts += fr
    # ---- ropes: one from its drum over the frame's head to the ladder, four parts; one on each side along the ladder to its anchor
    W3 = _winches(p)
    kw = W3[1][1]
    for y, size in W3:
        parts += D.hoist_winch(xw, y, size, 1) + ([] if PL.plain() or K.light() else G.laps(xw, y, size) + G.winch_ends(xw, y, size))
    drum = lambda w: (xw, w[0], 1.12 * w[1], .80 * w[1] + .02)          # noqa: E731
    d = drum(W3[1])
    parts += G.hoist(p, (d[0], .25 * kw, d[2], d[3]), at(hold), v.wires == "yes")
    if v.wires == "yes":
        for s, w, P in zip((-1, 1), (W3[0], W3[2]), wires):             # under a drum, over a wheel on her deck's edge, under a wheel in the line of the hinge, so it stays on them however the ladder hangs
            y, (x1, z1, r) = s * CH.lane(p), _lead(p)
            ri, end = CH.idler(p), p.slope(p.dig)                       # what is fast to her ends where it leaves the wheel with the ladder at its lowest; the ladder's own piece lies on round the wheel, so they never part
            d, e = drum(w), D.about((0, 1, 0), end) @ E([1.6 * k, y, -ri]) + q["hinge"]
            line = RV.plane(RV.path([(d[0], d[2], w[0] - s * .4 * w[1], d[3], 1), (x1, z1, y, r, -1), (q["hinge"][0], q["hinge"][2], y, CH.idler(p), 1), (e[0], e[2], y, 0, 0)]))
            parts += RV.rope("SIDE WIRE", line[:-1], CH.ROPE)
            t = np.radians(np.linspace(end - p.up, 0, 9))
            whole = E([at(b) for b in [(-ri * math.sin(c), y, -ri * math.cos(c)) for c in t] + [tuple(b) for b in P[1:]]])
            parts += RV.rope("SIDE WIRE", whole[:-1] if out else whole, CH.ROPE, "ladder")
            if out:
                parts += RV.rope("SIDE WIRE", whole[-2:], CH.ROPE) + _anchored(v, whole[-1], whole[-2] - whole[-1])
    if not K.light():
        for s in (-1, 1):
            y, (x1, z1, r) = s * CH.lane(p), _lead(p)
            h = .040 * k
            parts += RV.sheave((x1, y, z1), (0, 1, 0), r, CH.ROPE, h) + RV.sheave((q["hinge"][0], y, q["hinge"][2]), (0, 1, 0), CH.idler(p), CH.ROPE, h)
            parts += [K.side("WIRE BLOCK", C, [(x1 - .34 * k, 0), (x1 - .02 * k, 0), (x1 + .11 * k, z1 + .04 * k), (x1 + .06 * k, z1 + .10 * k), (x1 - .08 * k, z1 + .10 * k)], y + g * (h + .012) - .009, y + g * (h + .012) + .009) for g in (-1, 1)]
            parts += [G.across("BLOCK PIN", "steel", x1, y - h - .045, y + h + .045, z1, .05 * k, n=12), PL.slab("WIRE BLOCK", C, x1 - .38 * k, x1 - .02 * k, y - h - .05, y + h + .05, 0, .025, .005)]
    lamps = []
    if not K.light():
        parts += _fixed(v, q, W3) + _stow(v, q)
        y0, yh, lean, H, r, x0, _b = G.frame_line(p)
        x, y, z = x0 + (lean - x0) * .42, y0 + (yh - y0) * .42, .42 * k + (H - .42 * k) * .42
        for s in (-1, 1):                                               # on the tie of the frame: ahead and down to the cutter, back to the drums
            lamps.append(D.F.flood(parts, f"flood.cutter.{s}", (x + .80 * r + .16, s * .55 * y, z - .02), (1.0, -.12 * s, -.55), .30, .21))
            lamps.append(D.F.flood(parts, f"flood.drums.{s}", (x - .80 * r - .16, s * .55 * y, z - .02), (-1.0, 0, -.75), .30, .21))
            parts += [D.cyl("LAMP FOOT", "black", (x + g * (.80 * r - .02), s * .55 * y, z - .02), (x + g * (.80 * r + .16), s * .55 * y, z - .02), .022, 8) for g in (-1, 1)]
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, moves=moves))


def _far(p):
    """How far its anchors lie to each side when it digs."""
    return 1.35 * p.beam


def _ground(v, p) -> float:
    """The height of the ground she has dug down to, from her deck."""
    return -(p.tall + min(v.depth, p.dig))


def pumped(v) -> bool:
    return v.pump == "yes" and v.length >= G.TUBE


def _why(v) -> tuple:
    return (f"A pump in the ladder needs a hull of {G.TUBE:.0f} m or more: the ladder of a smaller one is a tube without room for it",) if v.pump == "yes" and v.length < G.TUBE else ()


def _lead(p) -> tuple:
    """The wheel at the edge of the opening a side wire runs over: (x, height, radius to the rope)"""
    return -p.slot - .06 * p.k, .30 * p.k, .19 * p.k


def _bed(v, q, s):
    """Where a side wire meets its anchor in the ground."""
    p = q["p"]
    a = q["at"]((CH.block_at(p), s * CH.lane(p), 0))
    return E([a[0] + .25 * p.beam, a[1] + s * _far(p), _ground(v, p) + .16 * p.k])


def _anchored(v, b, d) -> list:
    """An anchor in the ground at the end of a side wire; ``d`` = where the wire comes from: its shank lies that way, seen from above."""
    if K.light():
        return []
    k = plan_of(v).k
    turn = math.degrees(math.atan2(-d[1], -d[0]))
    return RV.socket(b, d, CH.ROPE) + [m.moved(D.about((0, 0, 1), turn) @ D.about((0, 1, 0), 4), b) for m in anchor(.62 * k)]


def anchor(k) -> list:
    """An anchor lying on the ground, its shank along x from its shackle at (0, 0, 0): two flukes on a cross bar, their points towards the pull."""
    w = "workpipe"
    out = RV.shackle((0, 0, 0), (1.0, 0, 0), k) + [PL.slab("SIDE ANCHOR", w, .13 * k, .50 * k, -.045 * k, .045 * k, -.10 * k, .10 * k, .01), D.beam("SIDE ANCHOR", w, (.42 * k, 0, 0), (1.9 * k, 0, 0), .16 * k, .20 * k, (0, 1.0, 0), "body", .20 * k, .28 * k)]
    out += [D.cyl("SIDE ANCHOR", w, (1.95 * k, -1.05 * k, 0), (1.95 * k, 1.05 * k, 0), .075 * k, 12)] + [D.cyl("SIDE ANCHOR", w, (1.95 * k, s * 1.05 * k, 0), (1.95 * k, s * 1.10 * k, 0), .11 * k, 12) for s in (-1, 1)]
    for s in (-1, 1):                                                   # a fluke: broad at the crown, a thicker ridge, a point
        out += [K.plate("SIDE ANCHOR", w, [(2.1 * k, s * .14 * k), (2.1 * k, s * .66 * k), (1.50 * k, s * .60 * k), (.72 * k, s * .30 * k), (.80 * k, s * .20 * k)], -.035 * k, .035 * k), D.beam("SIDE ANCHOR", w, (2.1 * k, s * .40 * k, 0), (.80 * k, s * .265 * k, 0), .10 * k, .15 * k, (0, 1.0, 0), "body", .05 * k, .08 * k)]
    return out + [PL.slab("SIDE ANCHOR", w, 1.72 * k, 2.2 * k, -.36 * k, .36 * k, -.12 * k, .12 * k, .02)]


def _spare(p):
    """(x, y) of the spare side anchors that lie on her arms; None: no room to walk past them."""
    return (G.frame_line(p)[5] - (3.7 if p.length >= G.TUBE else 3.4) * p.k, p.gap + max(1.0 * p.k, .32 * p.arm)) if p.arm > 2.5 * p.k + .5 else None


def _fixed(v, q, W3) -> list:
    """The flexible pipe from the ladder into her, oil lines to the winches, a box with levers, lamps on the frame's feet."""
    p, k, xw, out = q["p"], q["p"].k, q["xw"], []
    hx, _y, hz = q["hinge"]
    rp = p.pipe + .02
    wall = -p.slot                                                      # a short piece of rubber from the end of the slot; its mouth holds the ball at the ladder's pipe, in the line of the hinge
    out += [D.cyl("SUCTION HOSE", "rubber", (wall - .1, 0, hz), (hx - .55 * rp, 0, hz), rp * 1.16, 26), D.cyl("HOSE FLANGE", C, (wall, 0, hz), (wall + .04, 0, hz), rp * 1.45, 26), D.cyl("PIPE SOCKET", C, (hx - .62 * rp, 0, hz), (hx - .30 * rp, 0, hz), min(rp * 1.42, .52 * k) if p.length < G.TUBE else rp * 1.42, 26)]
    y1 = W3[2][0] + 1.45 * W3[2][1]
    x0 = xw - .5 * ROOM * k + .15
    if _spare(p):
        x_, y_ = _spare(p)
        out += [m.moved(t=(x_, s * y_, .13 * k)) for s in (-1, 1) for m in anchor(.85 * k)] + [PL.slab("ANCHOR BLOCK", "timber", x_ + e * k - .1, x_ + e * k + .1, s * y_ - .5 * k, s * y_ + .5 * k, 0, .06, 0) for s in (-1, 1) for e in (.4, 1.4)]
    if not PL.plain():
        out += [D.tube("OIL PIPE", "steel", D.bend([(x0 + .09 * i, -y1, -.02), (x0 + .09 * i, -y1, .10), (x0 + .09 * i, y1, .10), (x0 + .09 * i, y1, -.02)], .07, 4), .028, 6) for i in range(3)] + [D.cyl("PIPE SLEEVE", "steel", (x0 + .09 * i, y, 0), (x0 + .09 * i, y, .03), .040, 10) for i in range(3) for y in (-y1, y1)]
        if W3[2][1] >= .55:
            out += G.valves(x0, .5 * W3[2][0], k)
        out += [PL.slab("PIPE CLIP", "steel", x0 - .05, x0 + .25, y - .03, y + .03, 0, .14, 0) for y in np.arange(-y1 + .3, y1, 1.1)]
        out += [D.tube("OIL HOSE", "rubber", [(x0 + .09, y - .3, .10), (x0 + .22, y - .3, .30), (xw - 1.0 * s, y - .2 * s, .85 * s)], .024, 5, spline=4) for y, s in W3]
        rj = G.oil_joint(p)
        for s_ in (-1, 1):                                              # from sockets in her deck to the halves of the sleeves on the hinge's pins that stand still; their other halves turn with the ladder
            for y in G.oil_lanes(p):
                y = s_ * (y - .016)
                out += [G.across("OIL SLEEVE", "steel", hx, y - .013, y + .013, hz, rj, n=16), D.cyl("HOSE SOCKET", "steel", (wall - .45, y, 0), (wall - .45, y, .07), .030, 8)]
                out.append(D.tube("OIL HOSE", "rubber", [(wall - .45, y, .05), (wall - .36, y, .14), (wall + .02, y, .12), (wall + .16 * k, y, -.12 * k), (hx - rj - .02, y, hz + .16 * k), (hx - rj * .92, y, hz + .02)], .013, 6, spline=4))
        y1 = p.gap - .55 * k                                            # a low rail before the edge, between the ropes
        out += [D.cyl("RAIL POST", "funnel", (wall - .12, y, 0), (wall - .12, y, 1.05), .022, 8) for y in np.linspace(-y1, y1, max(2, round(2 * y1 / 1.1) + 1))] + [D.tube("RAIL WIRE", "steel", [(wall - .12, -y1, z), (wall - .12, y1, z)], .009, 5) for z in (.55, 1.03)]
    return out


def _stow_at(p) -> float:
    """How far behind her bow the links stand."""
    return (-.42 if p.slot > 5 * p.k else -.35) * p.slot


def _stow(v, q) -> list:
    """Two flat steel links that hold the ladder up on a voyage, so that no rope has to: from a bracket on each arm of her deck to an ear on the ladder. When it digs, or moves in a film, they lie
    folded back on the deck."""
    p, k, at = q["p"], q["p"].k, q["at"]
    big = p.length >= G.TUBE
    y1 = min(.70 * k, p.gap - .10 * k - .18) - .05 if big else .60 * k
    top = .80 * k if big else .50 * k                                   # the ladder's back
    x = _stow_at(p)
    c = math.cos(math.radians(q["a"]))
    out, on = [], not q["dig"] and v.wires == "yes"
    xl = (x - q["hinge"][0]) / c + math.tan(math.radians(q["a"])) * top
    y0, z0 = p.gap + .24 * k, .46 * k
    for s in (-1, 1):
        out += [K.side("STOW BRACKET", C, [(x - .30 * k, 0), (x + .30 * k, 0), (x + .10 * k, z0 + .10 * k), (x - .10 * k, z0 + .10 * k)], s * y0 + g * .075 * k - .012, s * y0 + g * .075 * k + .012) for g in (-1, 1)] + [G.across("STOW PIN", "steel", x, s * y0 - .13 * k, s * y0 + .13 * k, z0, .042 * k, n=12)]
        ear = at((xl, s * y1, top + .16 * k))
        w = _ear(xl, s * y1, top, k)
        out += [m.moved(D.about((0, 1, 0), q["a"]), q["hinge"], node="ladder") for m in w]
        a, b = E([x, s * y0, z0]), ear if on else E([x - 1.25 * k, s * y0, .10 * k])
        d = (b - a) / np.linalg.norm(b - a)
        out += [D.beam("STOW LINK", "yellow", a - d * .07 * k, b + d * .07 * k, .035 * k + .006, .11 * k, (0, 1.0, 0))]
        out += [D.cyl("STOW PIN", "steel", b - [.10 * k, 0, 0], b + [.10 * k, 0, 0], .034 * k, 10)] if on else [PL.slab("LINK REST", "timber", x - 1.12 * k, x - .92 * k, s * y0 - .12 * k, s * y0 + .12 * k, 0, .06 * k, 0)]
    return out


def _ear(x, y, top, k) -> list:
    """The ear on the ladder's back a stow link is pinned to: two plates with a gap for the link."""
    return [PL.slab("STOW EAR", C, x + g * .055 * k - .010, x + g * .055 * k + .010, y - .09 * k, y + .09 * k, top - .10 * k, top + .24 * k, .005) for g in (-1, 1)]


def _distant(v) -> list:
    q = sizes(v)
    p, k, at = q["p"], q["p"].k, q["at"]
    y0, yh, lean, H, r, x0, _back = G.frame_line(p)
    w = 1.25 * k
    out = [D.beam("FAR", C, (x0, s * y0, 0), (lean, s * yh, H), 1.8 * r, 1.8 * r, (0, 1, 0)) for s in (-1, 1)] + [D.beam("FAR", C, (lean, -yh - .8 * k, H), (lean, yh + .8 * k, H), 2 * r, 2 * r)]
    out += [D.beam("FAR", "workpipe", at((0, 0, 0)), at((p.ladder - .8 * p.cutter, 0, 0)), w, w, (0, 1, 0)), D.beam("FAR", "funnel", at((p.ladder - .7 * p.cutter, 0, 0)), at((p.ladder + .6 * p.cutter, 0, 0)), 1.7 * p.cutter, 1.7 * p.cutter, (0, 1, 0), "body", .8 * p.cutter, .8 * p.cutter)]
    return out + [PL.slab("FAR", C, q["xw"] - .9 * k, q["xw"] + .9 * k, -3.6 * _winches(p)[1][1], 3.6 * _winches(p)[1][1], 0, 1.8 * k, 0)]


def _rooms(v):
    q = sizes(v)
    p, k, at = q["p"], q["p"].k, q["at"]
    y1 = min(_winches(p)[2][0] + 1.55 * _winches(p)[2][1], p.beam / 2)
    out = [(-p.slot - .35 - ROOM * k, -p.slot + .02, -y1, y1, 0, 2.5 * k)]
    big = p.length >= G.TUBE
    y0, yh, lean, H, r, x0, back = G.frame_line(p)
    for g in (-1, 1):                                                  # legs with their ladders, feet, where the stays are fast
        d = math.atan2(H, lean - x0)
        o = (r + .20) * np.array([-math.sin(d), math.cos(d)])
        out += G.strut((x0, g * y0, .42 * k), (lean, g * yh, H), r + .04, 8) + G.strut((x0 + 1.0 * k + o[0], g * y0, .42 * k + 1.0 * k + o[1]), (lean + o[0], g * yh, H + o[1]), .24, 8)
        out += [(x0 - .8 * k, x0 + .8 * k, *sorted((g * (y0 - 1.7 * r), g * (y0 + 1.7 * r))), 0, .8 * k), (back - .45 * k, back + .45 * k, *sorted((g * y0, g * (y0 + .56 * k))), 0, .6 * k)]
    if big:
        t = 1 - 2.15 * k / math.dist((x0, y0, .42 * k), (lean, yh, H))
        x, z = x0 + (lean - x0) * t, .42 * k + (H - .42 * k) * t
        out.append((x - .80, x + .16, -y0, y0, z - .16, z + 1.12))
    x, y, z = x0 + (lean - x0) * .42, y0 + (yh - y0) * .42, .42 * k + (H - .42 * k) * .42
    out.append((x - r - .30, x + r + .30, -y, y, z - r - .15, z + r))
    x = _stow_at(p)
    out += [(x - 1.42 * k, x + .32 * k, *sorted((g * (p.gap - .02), g * (p.gap + .40 * k))), 0, .65 * k) for g in (-1, 1)]
    out.append((lean - .6 * k, lean + .65 * k, -yh - 1.0 * k, yh + 1.0 * k, H - 1.15 * k, H + .75 * k))
    if _spare(p):
        x, y = _spare(p)
        out += [(x - .3 * k, x + 2.1 * k, *sorted((g * (y - .95 * k), g * (y + .95 * k))), 0, max(.36, .5 * k)) for g in (-1, 1)]
    m = 2 if not q["dig"] else 7
    g, R = p.gap, p.cutter
    L0, L1 = -.6 * k, p.ladder + .85 * R
    hi = (1.0 if big else .70) * k + .8 * k
    lo = -(.62 * k + 2 * p.pipe + .5 * k) if big else -(.60 * k + 2 * p.pipe + .2)
    for i in range(m):                                                 # the ladder, along its slope
        P = E([at((L0 + (L1 - L0) * t, 0, h)) for t in (i / m, (i + 1) / m) for h in ((lo, hi) if i < m - 1 else (min(lo, -1.25 * R), max(hi, 1.25 * R)))])
        w = max(g, 1.26 * R) if i == m - 1 else g
        out.append((P[:, 0].min(), P[:, 0].max(), -w - .03, w + .03, P[:, 2].min(), P[:, 2].max()))
    xb, rb = CH.block_at(p), CH.block_radius(p)                        # the blocks of the side wires, beside the ladder
    P = E([at((x, 0, h)) for x in (xb - 2.0 * rb - .95 * k, xb + 1.35 * rb) for h in (-CH.idler(p) - 2.4 * rb, .7 * k)])
    for s in (-1, 1):
        out.append((P[:, 0].min(), P[:, 0].max(), *sorted((s * .5 * g, s * (CH.lane(p) + 2.5 * rb + .1))), P[:, 2].min(), P[:, 2].max()))
    r, z = 1.55 * p.pipe + .05, p.hinge[2]
    out.append((-p.slot - .1, L0 + p.hinge[0] + .1, -r, r, z - r, z + r))                                              # the hose, out of the end of the slot
    if q["dig"]:
        a = at((p.ladder - 2.4 * R, 0, 0))
        far = g + _far(p) + 2.4 * k
        for s in (-1, 1):
            ys = sorted((s * g, s * far))
            out.append((a[0] - 1.5 * k, a[0] + .25 * p.beam + 2.4 * k, *ys, min(_ground(v, p), a[2] - .6 * k), max(a[2], _ground(v, p)) + .9 * k))
    return tuple(tuple(float(c) for c in b) for b in out)


def _mass(v) -> float:
    """Its winches and its frame; the ladder is counted where it hangs (``_cargo``)."""
    p = plan_of(v)
    return 5.5 * p.k ** 2 + .30 * p.head * p.k


def _cargo(v) -> tuple:
    p = plan_of(v)
    x, _y, z = p.hinge
    t = p.ladder * (.42 if p.length < G.TUBE else 1.25) * p.k ** 2 + 5.5 * p.cutter ** 3 + (18 * p.k ** 3 if pumped(v) else 0)
    return (Cargo(t, (x + .55 * p.ladder, 0.0, z)),)


MODULE = Thing("cutter_ladder", "Ladder with a cutter, its frame and winches", _make, limits=(75000, 15000, 1300), where="bow", ships=(14, 75), weight=0, needs=(("cuts", "A ladder with a cutter needs a hull with an opening at the bow"),),
               asks=("length", "beam", "tall", "draught", "cuts"), size=lambda v: (2 * plan_of(v).slot, plan_of(v).beam, plan_of(v).head + .4), rooms=_rooms, mass=_mass, digs=lambda v: min(v.depth, plan_of(v).dig), high=lambda v: .9, why=_why, cargo=_cargo, far="crane", distant=_distant,
               moving={"ladder": "Ladder", "cutter": "Cutter"},
               fields=(Field("state", "Where it is", (Option("up", "Lifted out of the water"), Option("dig", "Digging")), True, GROUP), Number("depth", "Digs to, below the water (as far as it reaches)", 2, 32, .5, "m", True, GROUP),
                       Field("pump", "Pump in the ladder", (Option("no", "None"), Option("yes", "One, low in the ladder: for great depths")), True, GROUP), Field("wires", "Its ropes", (Option("yes", "Shown: it hangs still"), Option("no", "None: to move it in a film")), True, GROUP)),
               auto={"depth": lambda f: round(2 * .8 * (f["cuts"][0] if f["cuts"] else 14)) / 2})
