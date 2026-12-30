"""The ladder of a dredger with a cutter (task 0890e3): in the opening at her bow, on its hinge, held by ropes from a frame over it; behind it the winches: one lifts it, two pull it from side to
side. Drawn as it is asked for, up or digging; the ladder turns down and its cutter goes round. Shapes: ``cutter_gear.py``; places: ``ship_pontoon.Plan``."""
import math

import numpy as np

from .. import cutter_gear as G, dredge_gear as D, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from ..ship_goods import Cargo
from ..ship_pontoon import plan_of

E = np.array
GROUP = "Bow and stern"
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
    got, hold, wires = G.ladder(p, "ladder", "cutter", v.pump == "yes")
    R = D.about((0, 1, 0), a)
    parts += [m.moved(R, q["hinge"], node=m.node) for m in got]
    moves = {"ladder": Move(tuple(q["hinge"]), (0, 1, 0), "turn", p.up - a, p.slope(p.dig) - a, title="Ladder: up and down"),
             "cutter": Move(tuple(at((p.ladder, 0, 0))), tuple(R @ E([1.0, 0, 0])), "turn", on="ladder", free=True, title="Cutter: goes round")}
    # its bearings in the opening's corners
    hx, _hy, hz = q["hinge"]
    for s in (-1, 1):
        parts += [PL.slab("HINGE SEAT", D.C, -p.slot - .03, hx + .34 * k, *sorted((s * (p.gap - .10), s * (p.gap + .02))), hz - .34 * k, hz + .30 * k, .02)]
        parts += [G.across("HINGE CAP", D.C, hx, *sorted((s * (p.gap - .13), s * (p.gap + .03))), hz, .27 * k, n=22)]
    fr, head = G.frame(p)
    parts += fr
    # ---- ropes: frame to ladder, frame to its winch, winches along the ladder to the side wires' wheels
    h = at(hold)
    W3 = _winches(p)
    kw = W3[1][1]
    for y, size in W3:
        parts += D.hoist_winch(xw, y, size, 1) + ([] if PL.plain() else G.laps(xw, y, size))
    if v.wires == "yes":
        parts += [D.tube("HOIST ROPE", "steel", [h + [dx * k, y * k, 0], head + [dx * k, y * k, 0]], .022, 5) for y in (-.20, .20) for dx in (-.33, .33)]
    top = head + [-.40 * k, .0, .20 * k]
    parts += [D.tube("HOIST ROPE", "steel", [(xw + .3 * kw, .25 * kw, 1.12 * kw + .72 * kw), top], .022, 5)]
    if v.wires == "yes":
        for s, (x, y, z) in zip((-1, 1), wires):
            w = W3[0] if s < 0 else W3[2]
            y_in = s * (p.gap - .16 * k)
            foot = E([-p.slot + .25 * k, y_in, .02 * k])
            e = at((x - .30 * k, y - s * .20 * k + s * .29 * k, z + .02))
            guide = at((1.1 * k, y_in, .30 * k))
            parts += [D.tube("SIDE WIRE", "steel", [(xw + .75 * w[1], w[0] - s * .4 * w[1], 1.12 * w[1] - .3 * w[1]), foot], .020, 5), D.tube("SIDE WIRE", "steel", [foot, guide, e], .020, 5, "ladder")]
    if not K.light():
        parts += _fixed(v, q, W3)
    if q["dig"] and v.wires == "yes":
        parts += _side(v, q, wires)
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _far(p):
    """How far its anchors lie to each side when it digs."""
    return 1.35 * p.beam


def _side(v, q, wires) -> list:
    """Digging: the side wires go out to their anchors in the ground on both sides."""
    p, at, out = q["p"], q["at"], []
    for s, w in zip((-1, 1), wires):
        a = at((w[0] + .1 * p.k, w[1] - s * .05, 0))
        b = E([a[0] + .25 * p.beam, a[1] + s * _far(p), a[2] - .4])
        out.append(D.tube("SIDE WIRE", "steel", [a, b], .020, 5))
        if not K.light():
            out += [m.moved(D.about((0, 0, 1), 90 * s) @ D.about((0, 1, 0), 14), b) for m in anchor(.62 * p.k)]
    return out


def anchor(k) -> list:
    """An anchor lying on the ground, its shank along -x to the wire at (0, 0, 0): two flukes on a cross bar."""
    out = [D.beam("SIDE ANCHOR", "workpipe", (0, 0, 0), (1.9 * k, 0, 0), .16 * k, .22 * k, (0, 1.0, 0)), D.cyl("SIDE ANCHOR", "workpipe", (1.95 * k, -1.05 * k, 0), (1.95 * k, 1.05 * k, 0), .09 * k, 12)]
    out += [K.plate("SIDE ANCHOR", "workpipe", [(2.1 * k, s * .12 * k), (2.1 * k, s * .62 * k), (.75 * k, s * .26 * k)], -.05 * k, .05 * k) for s in (-1, 1)]
    return out + [PL.slab("SIDE ANCHOR", "workpipe", 1.72 * k, 2.2 * k, -.36 * k, .36 * k, -.12 * k, .12 * k, .02)]


def _spare(p):
    """(x, y) of the spare side anchors that lie on her arms; None: no room to walk past them."""
    return (G.frame_line(p)[5] - (3.7 if p.length >= G.TUBE else 3.4) * p.k, p.gap + max(1.0 * p.k, .32 * p.arm)) if p.arm > 2.5 * p.k + .5 else None


def _fixed(v, q, W3) -> list:
    """The flexible pipe from the ladder into her, oil lines to the winches, a box with levers, lamps on the frame's feet."""
    p, k, xw, out = q["p"], q["p"].k, q["xw"], []
    hx, _y, hz = q["hinge"]
    rp = p.pipe + .02
    x, low = G.pipe_start(p)
    a, b = q["at"]((x, 0, low)), q["at"]((x - .55 * k, 0, low + .12 * k))
    z = max(-(p.tall + .85 * v.draught) + rp, min(a[2] - .15 * k, -.35 * k))
    out.append(D.tube("SUCTION HOSE", "rubber", [a, b, (-p.slot - .3, 0, z)], rp * 1.16, 26, spline=4))
    y1 = W3[2][0] + 1.45 * W3[2][1]
    x0 = xw - .5 * ROOM * k + .15
    if _spare(p):
        x_, y_ = _spare(p)
        out += [m.moved(t=(x_, s * y_, .13 * k)) for s in (-1, 1) for m in anchor(.85 * k)] + [PL.slab("ANCHOR BLOCK", "timber", x_ + e * k - .1, x_ + e * k + .1, s * y_ - .5 * k, s * y_ + .5 * k, 0, .06, 0) for s in (-1, 1) for e in (.4, 1.4)]
    if not PL.plain():
        out += [D.tube("OIL PIPE", "steel", [(x0 + .09 * i, -y1, .10), (x0 + .09 * i, y1, .10)], .028, 6) for i in range(3)]
        out += [PL.slab("PIPE CLIP", "steel", x0 - .05, x0 + .25, y - .03, y + .03, 0, .14, 0) for y in np.arange(-y1 + .3, y1, 1.1)]
        out += [D.tube("OIL HOSE", "rubber", [(x0 + .09, y - .3, .10), (x0 + .22, y - .3, .30), (xw - 1.0 * s, y - .2 * s, .85 * s)], .024, 5, spline=4) for y, s in W3]
    return out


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
    x, y, z = x0 + (lean - x0) * .42, y0 + (yh - y0) * .42, .42 * k + (H - .42 * k) * .42
    out.append((x - r, x + r, -y, y, z - r, z + r))
    out.append((lean - .6 * k, lean + .65 * k, -yh - 1.0 * k, yh + 1.0 * k, H - 1.15 * k, H + .75 * k))
    if _spare(p):
        x, y = _spare(p)
        out += [(x - .3 * k, x + 2.1 * k, *sorted((g * (y - .95 * k), g * (y + .95 * k))), 0, .5 * k) for g in (-1, 1)]
    m = 2 if not q["dig"] else 7
    g, R = p.gap, p.cutter
    L0, L1 = -.6 * k, p.ladder + .85 * R
    hi = (1.0 if big else .70) * k + .8 * k
    lo = -(.62 * k + 2 * p.pipe + .5 * k) if big else -(.60 * k + 2 * p.pipe + .2)
    for i in range(m):                                                 # the ladder, along its slope
        P = E([at((L0 + (L1 - L0) * t, 0, h)) for t in (i / m, (i + 1) / m) for h in ((lo, hi) if i < m - 1 else (min(lo, -1.25 * R), max(hi, 1.25 * R)))])
        w = max(g, 1.26 * R) if i == m - 1 else g
        out.append((P[:, 0].min(), P[:, 0].max(), -w - .03, w + .03, P[:, 2].min(), P[:, 2].max()))
    z = max(-(p.tall + .85 * v.draught) + p.pipe + .02, min(at((0, 0, G.pipe_start(p)[1]))[2] - .15 * k, -.35 * k))
    out.append((-p.slot - .35, L0 + p.hinge[0] + .1, -1.3 * p.pipe - .05, 1.3 * p.pipe + .05, z - 1.3 * p.pipe - .05, z + 1.3 * p.pipe + .05))      # the hose, into the end of the slot
    if q["dig"]:
        a = at((p.ladder - 2.4 * R, 0, 0))
        far = g + _far(p) + 2.4 * k
        for s in (-1, 1):
            ys = sorted((s * g, s * far))
            out.append((a[0] - 1.5 * k, a[0] + .25 * p.beam + 2.4 * k, *ys, a[2] - 2.2 * k, a[2] + 1.4 * k))
    return tuple(tuple(float(c) for c in b) for b in out)


def _mass(v) -> float:
    """Its winches and its frame; the ladder is counted where it hangs (``_cargo``)."""
    p = plan_of(v)
    return 5.5 * p.k ** 2 + .30 * p.head * p.k


def _cargo(v) -> tuple:
    p = plan_of(v)
    x, _y, z = p.hinge
    t = p.ladder * (.42 if p.length < G.TUBE else 1.25) * p.k ** 2 + 5.5 * p.cutter ** 3 + (18 * p.k ** 3 if v.pump == "yes" else 0)
    return (Cargo(t, (x + .55 * p.ladder, 0.0, z)),)


MODULE = Thing("cutter_ladder", "Ladder with a cutter, its frame and winches", _make, normal=5.0, fine=5.0, where="bow", ships=(14, 75), weight=0, needs=(("cuts", "A ladder with a cutter needs a hull with an opening at the bow"),),
               asks=("length", "beam", "tall", "draught", "cuts"), size=lambda v: (2 * plan_of(v).slot, plan_of(v).beam, plan_of(v).head + .4), rooms=_rooms, mass=_mass, high=lambda v: .9, cargo=_cargo, far="crane",
               moving={"ladder": "Ladder", "cutter": "Cutter"},
               fields=(Field("state", "Where it is", (Option("up", "Lifted out of the water"), Option("dig", "Digging")), True, GROUP), Number("depth", "Digs to, below the water (as far as it reaches)", 2, 32, .5, "m", True, GROUP),
                       Field("pump", "Pump in the ladder", (Option("no", "None"), Option("yes", "One, low in the ladder: for great depths")), True, GROUP), Field("wires", "Its ropes", (Option("yes", "Shown: it hangs still"), Option("no", "None: to move it in a film")), True, GROUP)),
               auto={"depth": lambda f: round(2 * .8 * (f["cuts"][0] if f["cuts"] else 14)) / 2})
