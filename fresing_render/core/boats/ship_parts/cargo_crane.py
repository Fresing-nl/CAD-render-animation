"""The crane that stands between two hatches (task 0890d): a post, a tall house that turns on it with its machinery, the driver's cab beside the boom, a boom of two legs that a rope lifts, a hook block or a grab.
How it stands – how far lifted, which way turned – is chosen, and then its ropes run right; moved by hand afterwards the ropes stay where they were."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_crane as SC, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from .cranes import X, _stand

G = "Cranes"
E = np.array
C = "crane"


def _k(v) -> float:
    return float(np.clip((v.lift / 35) ** .33, .6, 2.0))


def _turned(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return E(p) @ E([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T


def _grab(v, k, o, node) -> list:
    """An open grab: two shells, their arms, the head with its sheaves."""
    out = [PL.rbox("GRAB HEAD", "yellow", (.9 * k, .7 * k, .5 * k), tuple(o), .05, 1, node), PL.rbox("GRAB BEAM", "yellow", (.7 * k, .9 * k, .35 * k), tuple(o - [0, 0, 1.5 * k]), .04, 1, node)]
    for s in (-1, 1):
        a = np.linspace(.1, 1.35, 7)
        P = [(s * 1.75 * k * math.sin(q), -1.25 * k - 1.55 * k * math.cos(q)) for q in a]
        Q = P + [(s * .25 * k, -1.45 * k)]
        out.append(K.side("GRAB SHELL", "yellow", [(o[0] + x, o[2] + z) for x, z in (Q if s > 0 else Q[::-1])], o[1] - 1.1 * k, o[1] + 1.1 * k, node))
        out += [PL.tube("GRAB ARM", "yellow", [o + [s * .35 * k, y * k, 0], o + [s * 1.62 * k, y * k, -1.55 * k]], .075 * k, 7, node) for y in (-.85, .85)]
    return out


def _crane(v):
    k, h, L, r = _k(v), v.high, v.reach, 1.15 * _k(v)
    z1 = h - 1.55 * k                                                   # the top of the post
    top = E([-.55 * k, 0, z1 + 7.0 * k])                                # the sheaves on the house
    pin = E([1.45 * k, 0, h])
    t = math.radians(v.lifted)
    d, u = E([math.cos(t), 0, math.sin(t)]), E([-math.sin(t), 0, math.cos(t)])
    on = lambda x, y, z: pin + d * x + u * z + E([0, y, 0])                                  # noqa: E731
    tip = on(L, 0, 0)
    q1, q2 = "crane_slew", "crane_boom"
    n = 10 if K.light() else 36
    parts = [PL.cyl("CRANE PEDESTAL", "upper", (0, 0, 0), (0, 0, z1 - .15), r, n), PL.cyl("CRANE FLANGE", "upper", (0, 0, z1 - .16), (0, 0, z1), r + .25 * k, n), PL.cyl("CRANE RING", "gear", (0, 0, z1), (0, 0, z1 + .22), r + .12, n)]
    slew = [K.side("CRANE HOUSE", C, [(-1.95 * k, z1 + .3), (1.15 * k, z1 + .3), (1.15 * k, h + 1.3 * k), (.15 * k, z1 + 6.2 * k), (-1.35 * k, z1 + 6.2 * k), (-1.95 * k, h + 2.0 * k)], -1.15 * k, 1.15 * k, q1), PL.cyl("CRANE FLANGE", C, (0, 0, z1 + .2), (0, 0, z1 + .36), r + .10, n, q1)]
    slew += [K.side("CRANE HEAD", C, [(top[0] - .75 * k, z1 + 6.1 * k), (top[0] + .75 * k, z1 + 6.1 * k), (top[0] + .22 * k, top[2] + .30 * k), (top[0] - .22 * k, top[2] + .30 * k)], s * .72 * k - .05, s * .72 * k + .05, q1) for s in (-1, 1)]
    slew += [PL.cyl("CRANE SHEAVE", "gear", top + [0, y * k - .036, 0], top + [0, y * k + .036, 0], .30 * k, n // 2 * 2, q1) for y in (-.5, -.30, -.14, .14, .30, .5)] + [PL.cyl("CRANE PIN", "steel", top - [0, .8 * k, 0], top + [0, .8 * k, 0], .07 * k, 10, q1)]
    slew += SC._ears("CRANE EAR", pin[0], pin[2], .30 * k, -1.32 * k, 1.32 * k, .16 * k, q1, (.95 * k, h - .2 * k)) if not K.light() else []
    boom = []
    for s in (-1, 1):
        boom.append(F._box_beam("CRANE BOOM", C, on(-.25 * k, s * .98 * k, 0), on(L * .55, s * .60 * k, 0), .36 * k, .95 * k, .34 * k, .86 * k, q2))
        boom.append(F._box_beam("CRANE BOOM", C, on(L * .55, s * .60 * k, 0), on(L, s * .34 * k, 0), .34 * k, .86 * k, .26 * k, .55 * k, q2))
    ties = (.12, .5, .95) if K.light() else (.10, .24, .38, .52, .66, .80, .93)
    boom += [F._box_beam("CRANE BOOM TIE", C, on(L * q, -np.interp(q, (0, .55, 1), (.98, .60, .34)) * k, 0), on(L * q, np.interp(q, (0, .55, 1), (.98, .60, .34)) * k, 0), .55 * k, .30 * k, .55 * k, .30 * k, q2) for q in ties]
    # Keep the original suspension point. The two sheaves share an axle
    # between the boom legs, one pitch radius behind the vertical falls.
    hang = on(L + .42 * k, 0, 0)
    wheel = hang - [.42 * k, 0, 0]
    boom += [PL.cyl("CRANE SHEAVE", "gear", wheel + [0, (y - .05) * k, 0],
                    wheel + [0, (y + .05) * k, 0], .42 * k, 20, q2) for y in (-.14, .14)]
    boom += [PL.cyl("CRANE PIN", "steel", wheel - [0, .45 * k, 0], wheel + [0, .45 * k, 0], .08 * k, 12, q2),
             PL.cyl("CRANE PIN", "steel", pin - [0, 1.4 * k, 0], pin + [0, 1.4 * k, 0], .13 * k, 14, q2)]
    for s in (-1, 1):
        y = s * .34 * k
        boom.append(PL.cyl("CRANE EAR", C, on(L - .22 * k, y, 0), wheel + [0, y, 0], .13 * k, 12, q2))
    drop = v.pick(1, 1, 1) * v.hang
    b0 = hang - [0, 0, drop]
    lift = (-.5, -.30, .30, .5)
    # A transverse pin in two cheeks on the boom legs takes the luff lines.
    luff = on(L - .9 * k, 0, .42 * k)
    boom.append(PL.cyl("CRANE PIN", "steel", luff - [0, .46 * k, 0], luff + [0, .46 * k, 0], .10 * k, 12, q2))
    for s in (-1, 1):
        y = s * .38 * k
        boom.append(PL.cyl("CRANE EAR", C, on(L - .9 * k, y, .20 * k), luff + [0, y, 0], .085 * k, 10, q2))
    slew += [PL.tube("CRANE WIRE", "steel", [top + [.2 * k, y * k, .2 * k], luff + u * .10 * k + [0, y * .55 * k, 0]], .03, 5, q1) for y in (lift[::3] if K.light() else lift)]
    boom += [PL.tube("CRANE WIRE", "steel", [hang + [0, y * k, 0], b0 + [0, y * k, 0]], .024, 5, q2) for y in (-.14, .14)]
    if v.gear == "grab":
        boom += _grab(v, k, b0 - [0, 0, .2 * k], q2)
    else:
        boom += [PL.rbox("CRANE BLOCK", "yellow", (.62 * k, .52 * k, .95 * k), tuple(b0 - [0, 0, .42 * k]), .12, 2, q2), PL.tube("CRANE HOOK", "steel", [b0 - [0, 0, .85 * k], *[b0 + E([.24 * k * math.sin(a), 0, -1.30 * k + .24 * k * math.cos(a)]) for a in np.linspace(.2, 4.2, 10)]], .065 * k, 8, q2)]
    if not K.light():
        # Common upper tangent between the two sheaves (different radii).
        span = wheel - top
        run = np.linalg.norm(span)
        along = span / run
        slope = (.30 - .42) * k / run
        normal = slope * along + math.sqrt(1 - slope ** 2) * E([-along[2], 0, along[0]])
        for y in (-.14, .14):
            lane = E([0, y * k, 0])
            slew.append(PL.tube("CRANE WIRE", "steel", [top + lane + .30 * k * normal,
                                                       wheel + lane + .42 * k * normal], .024, 5, q1))
        cab = [p.moved(t=(.30 * k, -(1.15 * k + 2.05), h - .55 * k)) for p in SC._cab(q1)]            # beside the boom, to starboard
        slew += cab
        z = h + .5 * k
        for i, s in enumerate((-1, 1)):                                 # louvres and the door of the machine room, a fan aft, seams
            slew += [p.moved(node=q1) for p in F.louvre((-1.0 * k, s * 1.16 * k, z), 1.1 * k, 1.0 * k, 90 * s, 8, C)]
            slew += [PL.slab("CRANE SEAM", C, -1.93 * k, 1.13 * k, *sorted((s * 1.15 * k, s * 1.175 * k)), h - .2 * k, h - .12 * k, 0, q1), PL.slab("CRANE SEAM", C, -1.4 * k, .4 * k, *sorted((s * 1.15 * k, s * 1.175 * k)), h + 2.9 * k, h + 2.98 * k, 0, q1)]
        slew += [PL.rbox("CRANE DOOR", C, (.05, .75, 1.75), (-1.97 * k, .3 * k, z1 + 1.35), .04, 1, q1), PL.rbox("CRANE LATCH", "steel", (.04, .05, .22), (-1.97 * k - .04, .3 * k + .28, z1 + 1.3), .01, 0, q1)]
        # a walk round the back and the driver's side with its rail
        w = 1.15 * k + .75
        for x0, x1, y0, y1 in ((-1.95 * k - .8, -1.95 * k, -w, w), (-1.95 * k, .1 * k, -w, -1.15 * k)):
            slew.append(PL.slab("CRANE WALK", "gear", x0, x1, y0, y1, z1 + .38, z1 + .43, 0, q1))
        path = [(.1 * k, -w + .03), (-1.95 * k - .77, -w + .03), (-1.95 * k - .77, w - .03), (-1.95 * k, w - .03)]
        slew += [PL.tube("CRANE RAIL", "rail", [(x, y, z1 + q) for x, y in path], .022, 6, q1) for q in (.95, 1.45)] + [PL.tube("CRANE RAIL", "rail", [(x, y, z1 + .4), (x, y, z1 + 1.45)], .022, 6, q1) for x, y in (*path, (-1.0 * k, -w + .03), (-1.95 * k - .77, 0))]
        slew += [PL.cyl("CRANE LAMP", "white", (1.15 * k, s * .8 * k, h + 1.0 * k), (1.15 * k + .22, s * .8 * k, h + .92 * k), .14, 14, q1) for s in (-1, 1)]
        slew += [p.moved(node=q1) for p in F.letters(f"SWL {v.lift:.0f} T", .55 * k, lambda s, t: ((-.75 * k - s, 1.155 * k, h + 1.75 * k + t), (0, 1, 0)), "black", "CRANE PLATE")]
        boom += [PL.slab("CRANE STRAP", C, -.06, .06, -1.06 * k, -.80 * k, -.52 * k, .52 * k, 0, q2).moved(np.stack([d, [0, 1, 0], u], 1), on(L * .02, 0, 0))]
        parts += [PL.rbox("CRANE HATCH", "upper", (.06, .75, 1.75), (-r - .01, 0, 1.15), .03, 1)] + F.ladder((0, r + .20, .2), (0, r + .20, z1 - .3), .42) + [PL.slab("LADDER BRACKET", "upper", -.2, .2, r - .03, r + .22, z, z + .05, 0) for z in np.arange(1.2, z1 - .6, 1.8)]
        for a in np.arange(8) * math.pi / 4 + .2:
            parts.append(PL.slab("CRANE KNEE", "upper", r - .03, r + .28 * k, -.02, .02, 0, .5 * k, 0).moved(E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])))
    if v.lifted < 1 and v.gear == "hook" and not K.light():              # at sea its hook is tied up under the boom
        boom += [PL.tube("HOOK LASHING", "rope", [b0 - [0, 0, 1.45 * k], on(L - 2.6 * k, y * k, -.30 * k)], .03, 5, q2) for y in (-.4, .4)]
    a = math.radians(v.turned)
    R = E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    parts += [p.moved(R, node=p.node) for p in slew + boom]
    p0 = tuple(R @ pin)
    m = Model(S._joined(parts), moves={q1: Move((0, 0, z1), (0, 0, 1), "turn", -180, 180, title="Crane: slew"), q2: Move(p0, tuple(R @ E([0, -1.0, 0])), "turn", round(-v.lifted, 1), round(78 - v.lifted, 1), on=q1, title="Crane: boom")})
    return m if K.light() else PL.trimmed(m)                             # (a lamp that shines stays where the ship is: none of those on what turns)


def _rooms(v):
    k, r = _k(v), 1.15 * _k(v)
    z1 = v.high - 1.55 * k
    t = math.radians(v.lifted)
    out = [(-r * 1.3, r * 1.3, -r * 1.3, r * 1.3, 0, z1)]

    def box(x0, x1, y0, y1, a, b):
        P = [_turned((x, y, 0), v.turned) for x in (x0, x1) for y in (y0, y1)]
        return min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P), a, b
    out.append(box(-1.95 * k - .9, 1.8 * k, -1.15 * k - 1.55, 1.35 * k + .5, z1, z1 + 7.4 * k))
    n = 1 if v.lifted < 1 and v.turned % 180 == 0 else 6
    for i in range(n):
        a, b = 1.45 * k + v.reach * math.cos(t) * i / n, 1.45 * k + v.reach * math.cos(t) * (i + 1) / n
        out.append(box(a - .5 * k, b + .5 * k, -1.2 * k, 1.2 * k, v.high + v.reach * math.sin(t) * i / n - .6 * k, v.high + v.reach * math.sin(t) * (i + 1) / n + .6 * k))
    e, g = 1.45 * k + (v.reach + .42 * k) * math.cos(t), 1.75 * k if v.gear == "grab" else .45 * k
    f = v.high + v.reach * math.sin(t)
    out.append(box(e - g, e + g, -1.15 * k, 1.15 * k, f - v.hang - (3.2 * k if v.gear == "grab" else 1.7 * k), f))
    return tuple(out)


CRANE = Thing("cargo_crane", "Crane between the hatches", _crane, normal=2.0, fine=1.3, where="crane", most=8, ships=(60, 400), weight=0, over=True, size=lambda v: (2.7 * 1.15 * _k(v), 2.7 * 1.15 * _k(v), v.high + 6 * _k(v)), rooms=_rooms, far="crane",
              mass=lambda v: 16 * _k(v) ** 3 + .30 * v.reach * _k(v) ** 2 + 1.0 * v.high, high=lambda v: v.high * .8, fields=(
                  _stand("middle"), X, Number("lift", "Lifts", 5, 200, 1, "t", True, G), Number("reach", "Reach", 8, 50, .5, "m", True, G), Number("high", "Height of the boom's pin", 4, 30, .1, "m", True, G),
                  Number("lifted", "Boom lifted", 0, 75, 1, "°", True, G), Number("turned", "Turned", -180, 180, 1, "°", True, G), Number("hang", "Hook hangs", 1, 30, .1, "m", True, G), Field("gear", "On its hook", (Option("hook", "Nothing"), Option("grab", "Grab", .5)), True, G)),
              auto={"lift": lambda f: 36, "reach": lambda f: float(np.clip(f["gap"] - 6.0 if f["gap"] > 15 else 24, 11, 32)), "high": lambda f: float(np.clip(4.5 + .037 * f["length"], 6, 14)), "lifted": lambda f: 0, "turned": lambda f: 0, "hang": lambda f: 1.0})

# --------------------------------------------------------------------------------------------- the crane for hoses
def _hose_crane(v):
    parts, moves = SC.folding((0, 0, 0), v.high, v.reach, max(1.8, .22 * v.reach), .85, rest=None)
    k = {n: (Move(m.at, m.axis, m.how, -180, 180, m.on, m.free, m.title) if n == "crane_slew" else m) for n, m in moves.items()}
    return PL.trimmed(Model(S._joined(parts), moves=k))


HOSE = Thing("hose_crane", "Crane for hoses", _hose_crane, normal=1.6, fine=1.3, where="crane", most=2, ships=(60, 400), weight=0, over=True, size=lambda v: (2.4, 2.4, v.high + 4), far="crane", mass=lambda v: 14 + 1.2 * v.reach,
             rooms=lambda v: ((-1.2, 1.2, -1.2, 1.2, 0, v.high), (-2.3, 1.2, -1.95, 1.95, v.high, v.high + 4.7), (1.0, v.reach + 1.2, -.75, .75, v.high + 1.8, v.high + 4.4), (v.reach - 1.4, v.reach + 1.3, -.7, .7, v.high - .2 - .22 * v.reach, v.high + 4.4)),
             fields=(_stand("middle"), X, Number("reach", "Reach", 6, 22, .5, "m", True, G), Number("high", "Height of its post", 2, 24, .1, "m", True, G)), auto={"reach": lambda f: float(np.clip(.44 * f["beam"], 7, 19)), "high": lambda f: float(np.clip(4.6 + .15 * f["beam"], 6, 11))})
MODULES = (CRANE, HOSE)
