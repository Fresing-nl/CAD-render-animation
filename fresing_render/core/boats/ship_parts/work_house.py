"""The house of a work ship (task 0890e1): a broad white block at the bow with its corners cut off, behind it a narrower part with the lifeboats beside it, the bridge on top with open
wings to the full beam, exhausts behind it; if wanted a helicopter deck on struts out over the bow. Drawn for any breadth; floors, windows, doors and boats keep their size.
"""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..cabin import ccw
from ..model import Model, Move
from ..ship_frame import Field, House, Number, Option
from .heavy_house import BRIDGE, FLOOR, _bridge as _panes, _Like

E = np.array
G = "House"
EAVE = .07                                                              # a deck on top of walls stands out over them: two faces in one place show black
BOAT = 8.5
INSIDE = ("BRIDGE FLOOR", "BRIDGE WALL", "BRIDGE CEILING", "BRIDGE DESK", "SCREEN", "CHAIR", "CHAIR BACK", "CHAIR FOOT")


def heli(v) -> bool:
    return v.heli == "yes" and v.floors > 3


def top(v) -> float:
    """The deck the bridge stands on."""
    return (int(v.floors) - 1) * FLOOR


def plan(v) -> dict:
    """Its places: half breadths of the part behind and the block, where the block begins, the bridge, the wings, the helicopter deck."""
    l, w = v.long / 2, v.wide / 2
    out, tall = O.davit_room(BOAT)[1:]
    r = max(v.beam / 2 - .25, w)
    boats = r - out - .1 >= .30 * w and v.long > 24
    b = max(min(w - 3.0, r - out - .1), .30 * w) if boats else w - 1.6
    step = -l + max(2 * O.davit_room(BOAT)[0] + 1.8, .36 * v.long) if boats else -l + .3 * v.long
    drop = 1 if heli(v) else 0
    x1 = l - (.34 * v.long if heli(v) else 2.0)
    R = float(np.clip(.23 * v.beam, 8.0, 12.5))
    return dict(l=l, w=w, r=r, b=b, step=step, boats=boats, front=top(v) - drop * FLOOR, x0=x1 - 8.8, x1=x1, hb=min(w - 1.2, 9.6), wing0=x1 - 7.6, wing1=x1 - .8, R=R, hx=l + .28 * R, hz=top(v) + BRIDGE + 1.1, tall=tall, cut=min(.30 * w, 4.2))


def total(v) -> float:
    return plan(v)["hz"] + .3 if heli(v) else top(v) + BRIDGE + .75


# ------------------------------------------------------------------------------------------------- the block
def _outline(D, x1):
    l, w, b, s, c = x1, D["w"], D["b"], D["step"], D["cut"]
    return [(-D["l"], -b), (s, -b), (s, -w), (l - .55 * c, -w), (l, -w + c), (l, w - c), (l - .55 * c, w), (s, w), (s, b), (-D["l"], b)]


def _block(v, D, parts, many):
    l, w, b, step = D["l"], D["w"], D["b"], D["step"]
    t, zf = top(v), D["front"]
    P = _outline(D, l)
    walls = [(S.Walls(P, 0, zf - .02), range(round(zf / FLOOR)))]
    if zf < t:                                                          # the front stops a floor lower: the bridge looks out over its roof
        P2 = [(-l, -b), (step, -b), (step, -w), (D["x1"] + 1.0, -w), (D["x1"] + 1.0, w), (step, w), (step, b), (-l, b)]
        walls.append((S.Walls(P2, zf, t - .02), range(round(zf / FLOOR), round(t / FLOOR))))
    for W, floors in walls:
        for i in range(len(W.P)):
            _o, _u, n, L = W.edge(i)
            aft = n[0] < -.9
            for q in floors:
                z = q * FLOOR
                hung = []
                side, inner = abs(n[1]) > .9, D["boats"] and abs(abs(W.P[i][1]) - b) < .1
                if aft and L > 5 and q > 0:                             # nothing behind the trunk and the pipes
                    hung = [(-l, y) for y in (-.73 * b - .5, -.73 * b + .5, .78 * b, .78 * b + .7)]
                if side and not inner:                                  # nor behind the ladder to the roof and the pipes beside it
                    hung = [(l - .55 * D["cut"] - 1.6, n[1] * w), (l - .55 * D["cut"] - 3.3, n[1] * w)]
                if L > 4 and (aft or side and (q == 0 or inner and q > 2)):  # a door only where one can stand: on deck, a landing, a gallery
                    at = L * (.42 if aft else .5)
                    W.door(i, at, z + .04, .4 if q == 0 else 0)
                    hung = [*hung, tuple((W.edge(i)[0] + W.edge(i)[1] * at)[:2])]
                if n[0] > .3 and q == 0 and L > 3:                      # by the mooring winches: doors, no cabins
                    W.door(i, L * .3, .04, .4)
                    continue
                if n[0] > .9 and q == 1 and v.floors > 3:               # the day rooms look forward: broad panes in groups of three
                    k = max(1, int((L - 2.2) / 6.6))
                    for c in (np.arange(k) - (k - 1) / 2) * 6.6 + L / 2:
                        for g in (-1.75, 0, 1.75):
                            W.window(i, c + g, z + 1.72, 1.45, 1.15, .18)
                    continue
                W.row(i, z + S.SILL + S.HIGH / 2, 5 + 31 * i + 7 * q, hung, step=2.65 if n[0] > .3 else 3.2)
        aft = next(i for i in range(len(W.P)) if W.edge(i)[2][0] < -.9 and W.edge(i)[3] > 5)
        if floors[0] == 0:
            for s, z in ((.14, 1.0), (.86, 1.0)):
                W.louvre(aft, s * 2 * b, z, 2.0, 1.6)
        parts += W.parts()
        many += W.many
        if not K.light():                                               # a ledge over every floor throws the rain off; one round the block is painted
            Q = [tuple(q) for q in W.P]
            for q in floors:
                z = (q + 1) * FLOOR - .10
                if z < W.z1 - .3 or v.band != "none" and W.z0 < 1:
                    last = z > W.z1 - .3
                    c = m3.CrossSection([ccw(S.offset(Q, .05 if not last else .035))]) - m3.CrossSection([ccw(S.offset(Q, -.04))])
                    parts.append(S.extruded("HOUSE LEDGE", "upper" if not last else v.band, c, z - (0 if not last else .85), z + (.07 if not last else -.12)))
    if zf < t:
        parts += S.deck_plate(S.offset([(D["x1"] + .9, -w), (l - .55 * D["cut"], -w), (l, -w + D["cut"]), (l, w - D["cut"]), (l - .55 * D["cut"], w), (D["x1"] + .9, w)], EAVE), zf + .04, .22)
        many += K.guard([(D["x1"] + 1.1, -w + .1, zf + .04), (l - .55 * D["cut"], -w + .1, zf + .04), (l - .1, -w + D["cut"], zf + .04), (l - .1, w - D["cut"], zf + .04), (l - .55 * D["cut"], w - .1, zf + .04), (D["x1"] + 1.1, w - .1, zf + .04)])
    if K.light():
        return
    many += [("hoop", {}, [(l - .55 * D["cut"] - 1.6, s * w, z, s * math.pi / 2) for z in rungs(zf) for s in (1, -1)])]
    for s in (-1, 1):                                                   # what hangs on the walls
        x = l - .55 * D["cut"] - 3.0
        parts += S.pipes([(x, s * (w + .09), .1), (x, s * (w + .09), zf - .5)], .06, 3, .2, "upper", (-1, 0, 0)) + S.cabinet((step + 1.2, s * w, .9), (.8, .25, .9), 90 * s) + S.cabinet((l, s * .30 * w, .9), (.7, .25, 1.0), 0, "red" if s > 0 else "white")
        parts += F.lifebuoy((step + 2.6, s * w, 1.45), (0, s, 0)) + F.lifebuoy((l, s * .5 * w, 1.45), (1, 0, 0))
        parts += [PL.slab("WALL LAMP", "white", l, l + .16, s * y * w - .16, s * y * w + .16, 2.5, 2.64, 0) for y in (.2, .62)]
    landings(l, b, int(v.floors), t, parts, many)


def rungs(high):
    """Where the 3 m lengths of a wall ladder stand so that it ends at ``high``."""
    n = max(1, math.ceil((high - .2) / 3))
    return [round(q / .3) * .3 + .2 for q in np.linspace(0, max(0.0, high - 3.1), n)]


def landings(l, b, floors, t, parts, many):
    """On a house's back wall (x = -l, half breadth b): landings with a door each, stairs that come up through an opening at their outer side, pipes, a trunk."""
    y0, y1 = -.30 * b, .62 * b
    run = max(.50 * (y1 - y0 - 1.0), min(2.3, y1 - y0 - 1.6))              # how far a flight goes along the wall
    for q in range(1, floors - 1):
        z = q * FLOOR
        a, up = (y0 + .5, 1) if q % 2 else (y1 - .5, -1)
        e = a + up * run                                                # it comes up from ``a`` to ``e``
        hole = sorted((a + up * .12 * run, e))
        P = [(-l - 1.62, y0), (-l, y0), (-l, y1), (-l - 1.62, y1)]
        c = m3.CrossSection([ccw(P)]) - m3.CrossSection([ccw([(-l - 1.55, hole[0]), (-l - .80, hole[0]), (-l - .80, hole[1]), (-l - 1.55, hole[1])])])
        parts += [S.extruded("DECK", "deck", c.offset(-.03, m3.JoinType.Miter), z - .02, z), S.extruded("DECK EDGE", "upper", c, z - .12, z - .02)]
        many += K.guard([(-l - .05, y1 - .05, z), (-l - 1.58, y1 - .05, z), (-l - 1.58, y0 + .05, z), (-l - .05, y0 + .05, z)])
        many += K.guard([(-l - 1.52, hole[0] if up > 0 else hole[1], z), (-l - .76, hole[0] if up > 0 else hole[1], z), (-l - .76, hole[1] if up > 0 else hole[0], z)])
        parts += [PL.slab("LANDING BRACKET", "upper", -l - 1.4, -l, y - .04, y + .04, z - .5, z - .12, .01) for y in (y0 + .1, y1 - .1)]
        n = 12
        parts += [PL.tube("LADDER CHEEK", "upper", [(-l - g, a, z - FLOOR + .05), (-l - g, e, z)], .045, 5) for g in (.84, 1.50)] + [PL.tube("LADDER RAIL", "rail", [(-l - g, a, z - FLOOR + .05), (-l - g, a, z - FLOOR + .95), (-l - g, e, z + .9), (-l - g, e, z)], .022, 5) for g in (.84, 1.50)]
        parts += [PL.slab("LADDER STEP", "gear", -l - 1.48, -l - .86, *sorted((a + (e - a) * h - .11, a + (e - a) * h + .11)), z - FLOOR + .05 + (FLOOR - .05) * h - .04, z - FLOOR + .05 + (FLOOR - .05) * h, 0) for h in (np.arange(n) + .5) / n]
    parts += S.pipes([(-l - .1, .78 * b, .1), (-l - .1, .78 * b, t - .4)], .07, 4, .22, "upper", (0, 1, 0)) + [PL.slab("TRUNK", "upper", -l - .55, -l, -.73 * b - .8, -.73 * b + .8, 1.95, t - .4, .03)]


def _boats(v, D, parts, many, moves):
    """Beside the narrower part: a lifeboat on its davits, rafts, lockers, a rescue boat's little crane."""
    l, b, step, r = D["l"], D["b"], D["step"], D["r"]
    half, out, _h = O.davit_room(BOAT)
    x = (-l + step) / 2 - .2
    for s in (1, -1):
        n = "lifeboat_p" if s > 0 else "lifeboat_s"
        got, mv = O.davits(BOAT, n, title="Lifeboat to port" if s > 0 else "Lifeboat to starboard")
        y = r - out
        if s < 0:
            M = np.diag([1.0, -1.0, 1.0])
            got = [F.outward(p.moved(M)) if not K.light() else p.moved(M) for p in got]
        parts += [p.moved(t=(x, s * y, 0), node=p.node) for p in got]
        m = mv[n]
        moves[n] = Move((x, s * (y + m.at[1]), m.at[2]), m.axis, m.how, m.lo, m.hi, title=m.title)
        if K.light():
            continue
        for i in range(2):
            parts += F.raft((step + 1.6 + 2.2 * i, s * (D["w"] + .95), .05), 90, 1.35, .36) if r - D["w"] > 2.2 else []
        for z in [q * FLOOR for q in range(1, int(v.floors) - 1)][2:]:   # over the boats: galleries along the wall
            parts += S.deck_plate([(-l + .1, s * b), (step, s * b), (step, s * (b + 1.35)), (-l + .1, s * (b + 1.35))], z, .10)
            many += K.guard([(-l + .15, s * (b + .1), z), (-l + .15, s * (b + 1.3), z), (step - .1, s * (b + 1.3), z)])
            parts += [PL.slab("GALLERY BRACKET", "upper", q - .04, q + .04, *sorted((s * b, s * (b + 1.2))), z - .45, z - .1, .01) for q in np.linspace(-l + .5, step - .4, 4)]
        parts += S.cabinet((-l + 1.3, s * b, .8), (.9, .3, 1.3), 90 * s, "white") + [PL.slab("LOCKER", "upper", step - 2.6, step - .4, *sorted((s * (b + .05), s * (b + .85))), 0, 1.5, .03)]
        parts += [PL.slab("CABLE TRAY", "gear", -l + .2, step - .1, *sorted((s * (b + .02), s * (b + .30))), 2.45, 2.52, 0), PL.tube("FIRE MAIN", "red", [(-l + .2, s * (b + .12), 2.25), (step - .1, s * (b + .12), 2.25)], .06, 7)]


# ------------------------------------------------------------------------------------------------- the bridge's deck
def _wings(v, D, parts, many, lamps):
    """The deck round the bridge and the open wings to the full beam, on stays from the block; lamps, desks, compasses."""
    l, w, b, r, step, t = D["l"], D["w"], D["b"], D["r"], D["step"], top(v)
    x0, x1 = D["wing0"], D["wing1"]
    xf = D["x1"] + 1.3
    back = [(-l, -b), (step, -b), (step, -w), (x0, -w), (x0, -r), (x1, -r), (x1, -w), (xf, -.80 * w), (xf, .80 * w), (x1, w), (x1, r), (x0, r), (x0, w), (step, w), (step, b), (-l, b)]
    parts += S.deck_plate(S.offset(back, EAVE), t + .06, .34)
    for s in (-1, 1):
        parts += S.parapet([(x0 + .05, s * (w + .1)), (x0 + .05, s * (r - .05)), (x1 - .05, s * (r - .05)), (x1 - .05, s * (w + .05))], t + .06)
        if r - w > 2.5:
            for x in (x0 + .2, x1 - .2):
                parts += [O.beam("WING BEAM", "upper", (x, s * (w - .1), t - .52), (x, s * (r - .2), t - .46), .26, .60, .22, .40), O.beam("WING STAY", "upper", (x, s * (w - .05), t - .9 - .62 * (r - w)), (x, s * (w + .74 * (r - w)), t - .6), .34, .34, .28, .28)]
            if not K.light():
                parts += [PL.tube("WING STAY", "upper", [(x0 + .2, s * (w + .74 * (r - w)), t - .75), (x1 - .2, s * (w + .74 * (r - w)), t - .75)], .10, 10), PL.tube("WING STAY", "upper", [(x0 + .2, s * (w + .37 * (r - w)), t - .72 - .32 * (r - w)), (x1 - .2, s * (w + .37 * (r - w)), t - .72 - .32 * (r - w))], .08, 10)]
        parts += S.awning(x0 + 1.2, x1 - .8, *sorted((s * (r - 3.6), s * (r - .5))), t + .06, 2.35) if r - w > 4 else []
        if not K.light():
            parts += [PL.slab("WING BEAM", "upper", x0 + .2, x1 - .2, s * y - .05, s * y + .05, t - .62, t - .28, .01) for y in np.arange(w + 1.2, r - .4, 1.5)]
            parts += [PL.rbox("WING DESK", "upper", (.55, .8, 1.0), (x1 - 1.4, s * (r - 1.1), t + .56), .05, 1), PL.slab("SCREEN", "screen_green", x1 - 1.6, x1 - 1.2, s * (r - 1.1) - .25, s * (r - 1.1) + .25, t + 1.062, t + 1.07, 0), PL.cyl("COMPASS", "white", (x1 - 2.6, s * (r - 1.0), t), (x1 - 2.6, s * (r - 1.0), t + 1.2), .10, 12), PL.cyl("COMPASS", "white", (x1 - 2.6, s * (r - 1.0), t + 1.2), (x1 - 2.6, s * (r - 1.0), t + 1.35), .16, 14)]
            lamps.append(F.flood(parts, f"flood.wing.{s}", (x1 + .12, s * (r - .7), t + .9), (.6, s * .3, -.7), .45, .35))
            lamps.append(F.flood(parts, f"flood.deck.{s}", (-l + .2, s * (b - .8), t + 2.6), (-1, s * .2, -.7), .5, .4))
            parts.append(PL.tube("LAMP POST", "upper", [(-l + .3, s * (b - .8), t), (-l + .3, s * (b - .8), t + 2.6)], .06, 7))
        many += K.guard([(-l + .1, s * (b - .1), t + .06), (step + .1, s * (b - .1), t + .06), (step + .1, s * (w - .1), t + .06), (x0 - .1, s * (w - .1), t + .06)])
        at = (x1 - .25, s * (r + .02), t + .66)
        lamps.append(F.nav(parts, "side.L" if s > 0 else "side.R", "side_red" if s > 0 else "side_green", (at[0], s * (r + .28), at[2]), d=.24, h=.30, board=True))
        parts.append(PL.slab("LAMP ARM", "upper", at[0] - .3, at[0] + .3, *sorted((s * (r - .05), s * (r + .45))), at[2] - .22, at[2] - .16, 0))
    many += K.guard([(-l + .1, -b + .1, t + .06), (-l + .1, b - .1, t + .06)]) + K.guard([(x1 + .2, -w + .3, t + .06), (xf - .1, -w * .80, t + .06), (xf - .1, w * .80, t + .06), (x1 + .2, w - .3, t + .06)])


def bridge(v, D, t, parts, many, lamps, moves):
    """Tall panes that lean out under a coloured eyebrow, and all that one sees through them."""
    q = _Like(long=24.0, wide=2 * (D["hb"] + 2.2), floors=1, beam=0)    # the panes are those of the heavy transport ship; that bridge ends 10.3 m before its house's middle
    d = E([D["x1"] - 10.3, 0, t])
    ps, ms, ls, mv = [], [], [], {}
    _panes(q, ps, ms, ls, mv)
    from dataclasses import replace
    parts += [p.moved(t=d, node=p.node) for p in ps if p.name not in INSIDE]
    many += K.moved_many(ms, d)
    lamps += [replace(m, at=tuple(E(m.at) + d)) for m in ls]
    for n, m in mv.items():
        moves[n] = replace(m, at=tuple(E(m.at) + d))
    hf = .56 * (D["hb"] + 2.2)
    parts += [p.moved(t=(0, 0, t + .06)) for p in O.wheelhouse(D["x1"] - 8.7, D["x1"], min(D["hb"] - .2, hf + 1.4), .06, BRIDGE - .34)]


def stacks(at, n, h, parts, many, tone="funnel", wide=None):
    """A casing with ``n`` exhausts side by side that lean aft; ``at`` = the middle of its foot."""
    x, y, z = at
    w = wide or .95 * n + .5
    side = [(x - 1.5, z), (x + 1.5, z), (x + 1.5, z + .62 * h), (x + .9, z + h), (x - 1.5, z + h)]
    V, T = K.arrays(m3.CrossSection([ccw(side)]).extrude(w).rotate([90, 0, 0]).translate([0, y + w / 2, 0]))
    parts += [part("FUNNEL", tone, V, T, 30), PL.slab("FUNNEL TOP", "black", x - 1.56, x + 1.05, y - w / 2 - .05, y + w / 2 + .05, z + h - .35, z + h + .05, .02)]
    for i in range(n):
        yy = y + (i - (n - 1) / 2) * .95
        a = [(x + .2, yy, z + h - .2), (x - .1, yy, z + h + .8), (x - 1.35, yy, z + h + 2.7)]
        parts += [PL.tube("EXHAUST", "steel", F._soft(a, .4) if not K.light() else a, .34, 6 if K.light() else 20, caps=False), PL.tube("EXHAUST INSIDE", "dark", [E(a[1]) + (E(a[2]) - E(a[1])) * q for q in (.8, .97)], .32, 6 if K.light() else 16)]
        if not K.light():
            parts.append(PL.tube("EXHAUST RIM", "steel", [E(a[1]) + (E(a[2]) - E(a[1])) * q for q in (.9, 1.0)], .37, 20, caps=False))
    if K.light():
        return
    for q in np.linspace(y - w / 2 + .8, y + w / 2 - .8, max(1, int(w / 1.7))):
        parts += F.louvre((x - 1.52, q, z + .8), 1.1, 1.5, 180, 8, tone)
    many += [("hoop", {}, [(x - .8, y + w / 2 + .02, z + 3 * i, math.pi / 2) for i in range(int(h / 3) + 1)][:max(1, int(h / 3))])] + K.guard([(x - 1.4, y - w / 2 + .1, z + h + .05), (x - 1.4, y + w / 2 - .1, z + h + .05)])


def _roof(v, D, parts, many):
    """Behind the bridge: exhausts, coolers, tanks, vents."""
    t, l, b = top(v) + .06, D["l"], D["b"]
    room = D["x0"] - 1.8 + l
    if room < 3.6:
        return
    x = -l + 2.0
    stacks((x + .3, 0, t), 4, 3.2, parts, many)
    if K.light():
        return
    for s in (-1, 1):
        parts += F.vent((x - 1.2, s * .58 * b, t), .8, .14, 180) + F.vent((x - .3, s * .58 * b, t), .8, .14, 180)
        many += [("fan", {"wide": 1.1, "high": 1.5}, [(x + .4 + 2.0 * i, s * .80 * b, t, 0.0) for i in range(max(1, int(min(room, D["step"] + l) / 2.4)))])]
        if room > 6:
            parts += [PL.rbox("DECK BOX", "upper", (2.2, 1.5, 1.4), (x + 3.6, s * .42 * b, t + .7), .05, 1), PL.cyl("TANK", "upper", (x + 2.6, s * .62 * b, t + .7), (x + 4.8, s * .62 * b, t + .7), .5, 18)]


# ------------------------------------------------------------------------------------------------- the helicopter's deck
def helideck(at, R, foot, parts, many, lamps):
    """Eight sides, lines and letter painted on it, a net round it, green lamps at its edge, beams under it; struts from ``foot`` = [(x, y, z)] on what it stands on."""
    x, y, z = at
    a = np.arange(8) * math.pi / 4 + math.pi / 8
    P = [(x + R / math.cos(math.pi / 8) * math.cos(t), y + R / math.cos(math.pi / 8) * math.sin(t)) for t in a]
    parts += [K.plate("HELIDECK", "deck", P, z - .10, z), K.plate("HELIDECK EDGE", "upper", S.offset(P, .10), z - .42, z - .06)]
    if K.light():
        parts += [K.tube("HELIDECK STRUT", "upper", [f, (x + .5 * R * np.sign(f[0] - x) * .4, y + (f[1] - y) * 1.1, z - .4)], .25, 4) for f in foot]
        return
    lift = lambda c, m, u: S.extruded("HELIDECK MARK", m, c, z + u, z + u + .006)            # noqa: E731
    n = 64
    ring = lambda r0, r1: (m3.CrossSection.circle(r1, n) - m3.CrossSection.circle(r0, n)).translate((x, y))        # noqa: E731
    parts += [lift(ring(.50 * R, .56 * R), "yellow", .006), lift(m3.CrossSection([ccw(S.offset(P, -.25))]) - m3.CrossSection([ccw(S.offset(P, -.60))]), "white", .006)]
    H = m3.CrossSection.batch_boolean([m3.CrossSection.square((.12 * R, .52 * R), True).translate((q * .17 * R, 0)) for q in (-1, 1)] + [m3.CrossSection.square((.30 * R, .11 * R), True)], m3.OpType.Add).rotate(90).translate((x, y))
    parts.append(lift(H, "white", .006))
    for i in range(8):                                                  # net frames, lamps
        p, q = E(P[i]), E(P[(i + 1) % 8])
        u = (q - p) / np.linalg.norm(q - p)
        o = E([u[1], -u[0]])
        A, B = p + o * .1, q + o * .1
        C, Dn = A + o * 1.35 + u * -.5, B + o * 1.35 + u * .5
        parts.append(PL.tube("HELIDECK NET", "upper", [(*A, z - .25), (*C, z - .05), (*Dn, z - .05), (*B, z - .25)], .045, 6))
        m = 3 if PL.plain() else 9
        parts += [K.tube("HELIDECK NET", "rail", [(*(A + (B - A) * g), z - .25), (*(C + (Dn - C) * g), z - .05)], .022, 3) for g in np.linspace(.06, .94, m)] + [K.tube("HELIDECK NET", "rail", [(*(A + (C - A) * g), z - .25 + .2 * g), (*(B + (Dn - B) * g), z - .25 + .2 * g)], .015, 3) for g in ((.5,) if PL.plain() else (.25, .5, .75))]
        parts += [PL.cyl("HELIDECK LAMP", "gear", (*(p + (q - p) * g + o * .02), z - .05), (*(p + (q - p) * g + o * .02), z + .13), .09, 8) for g in (.25, .75)]
        lamps += [F.nav(parts, f"heli.{i}", "side_green", (*(p + (q - p) * .5 + o * .02), z + .12), d=.12, h=.12, function="deck")] if i % 2 == 0 else []
    for g in np.linspace(-.8, .8, 7):                                   # beams under it
        w = R * (1.0 if abs(g) < .41 else 1.41 - abs(g))
        parts += [PL.slab("HELIDECK BEAM", "upper", x + g * R - .08, x + g * R + .08, y - w, y + w, z - .85, z - .40, 0)]
    parts += [PL.slab("HELIDECK BEAM", "upper", x - .9 * R, x + .9 * R, y + g * R - .12, y + g * R + .12, z - 1.05, z - .40, 0) for g in (-.42, .42)]
    for f in foot:                                                      # struts in pairs that open upwards
        s = np.sign(f[1] - y) or 1.0
        for dx in (-.42, .10):
            parts += [PL.tube("HELIDECK STRUT", "upper", [f, (f[0] + (x + dx * R - f[0]) * 1.0, y + s * .42 * R, z - 1.0)], .22, 14)]
        parts.append(PL.cyl("HELIDECK FOOT", "upper", (f[0], f[1], f[2] - .05), (f[0], f[1], f[2] + .12), .5, 18))


def _make(v):
    parts, many, moves, lamps = [], [], {}, []
    D = plan(v)
    lamps.append(S.rooms_lit(parts, (0, 0, 4)))
    _block(v, D, parts, many)
    if D["boats"]:
        _boats(v, D, parts, many, moves)
    _wings(v, D, parts, many, lamps)
    bridge(v, D, top(v), parts, many, lamps, moves)
    _roof(v, D, parts, many)
    if heli(v):
        z = D["front"] + .06
        helideck((D["hx"], 0, D["hz"]), D["R"], [(D["l"] - 1.2, s * .36 * D["R"], z) for s in (-1, 1)] + [(D["l"] - 5.0, s * .36 * D["R"], z) for s in (-1, 1)], parts, many, lamps)
        if not K.light():                                              # the way up to it
            parts += O.cage_ladder((D["hx"] - .72 * D["R"], .55 * D["R"], z), (D["hx"] - .72 * D["R"], .55 * D["R"], D["hz"] + .1), (-1, 0, 0))
    return O.lean(Model(S._joined(parts), (), lamps, moves, [((D["l"] + .06, 0, .60 * D["front"]), (1, 0, 0), .9 * D["w"], .30 * D["front"])], (), K.gather([q for q in many if q[2]])))


def _rooms(v):
    D, t = plan(v), top(v)
    l, w, b, r, step = D["l"], D["w"], D["b"], D["r"], D["step"]
    out = [(-l - 1.7, step, -b - 1.5, b + 1.5, 0, t), (step - .2, l + .45, -w - .45, w + .45, 0, t), (-l, step + 6, -w - 1.8 if r - w > 2.2 else -w, w + 1.8 if r - w > 2.2 else w, 0, 1.4)]
    if D["boats"]:
        out += [(-l - .2, step + .3, *sorted((s * (b - .1), s * (r + .3))), 0, D["tall"]) for s in (1, -1)]
    zr = t + BRIDGE + .75
    out += [(D["wing0"] - .2, D["wing1"] + .6, -r - .7, r + .7, t - 1.3 - .62 * (r - w), t + 2.6), (-l - .1, D["x1"] + 1.6, -w - .1, w + .1, t - .4, t + 3.0), (D["x0"] - 1.3, D["x1"] + 2.3, -D["hb"] - 1.9, D["hb"] + 1.9, t, zr - .16),
            (D["x1"] - 2.3, D["x1"] + 2.3, -D["hb"] - 1.9, D["hb"] + 1.9, zr - .2, zr + 1.9), *((D["x0"] - 1.3, D["x1"] + 2.3, *sorted((s * (D["hb"] + 1.9), s * (D["hb"] - .4))), zr - .2, zr + 1.2) for s in (1, -1)), (D["x0"] - 1.3, D["x0"] + .3, -D["hb"] - 1.9, D["hb"] + 1.9, zr - .2, zr + 1.2),
            (-l - .1, D["x0"] - .8, -b - .1, b + .1, t, t + 6.2)]
    if heli(v):
        R = D["R"] + 1.75
        out += [(D["hx"] - R, D["hx"] + R, -R, R, D["hz"] - 1.2, D["hz"] + .4), (D["l"] - 5.7, D["hx"] + .3 * D["R"], -.65 * D["R"], .65 * D["R"], D["front"], D["hz"])]
    return tuple(out)


def _front(v):
    """What must have deck under it: the block, not the deck for the helicopter."""
    return v.long / 2 + .3


MODULE = House("work_house", "House with boats beside it, bridge with open wings", _make, normal=1.85, places=("fore",), ships=(80, 260), share=.62, weight=0, asks=("beam",), rooms=_rooms, size=lambda v: (v.long, v.wide, total(v)), front=_front,
               roof=lambda v: (plan(v)["x0"] + .3, plan(v)["x1"] - 2.3, plan(v)["hb"] - .4, top(v) + BRIDGE + .58), eye=lambda v: (plan(v)["x1"], top(v) + 1.8), high=lambda v: .45 * total(v), mass=lambda v: .095 * v.long * v.wide * top(v) + 60,
               fields=(Number("floors", "Floors with the bridge", 3, 9, 1, "", True, G), Number("wide", "Breadth", 12, 50, .1, "m", True, G), Number("long", "Length", 14, 40, .1, "m", True, G),
                       Field("heli", "Helicopter deck over the bow", (Option("yes", "Yes"), Option("no", "No", .8)), True, G),
                       Field("band", "Stripe round the top of the house", (Option("crane", "In the cranes' colour"), Option("none", "None"), Option("hull", "In the hull's colour")), True, G)),
               auto={"floors": lambda f: 6, "wide": lambda f: min(f["wide"], .66 * f["beam"]), "long": lambda f: float(np.clip(f["bed"] - 3.2, 16, 34))})
