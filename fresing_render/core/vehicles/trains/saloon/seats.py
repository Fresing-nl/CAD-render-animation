"""The seats one sits beside (task 0905h): a dished shell with thin pads (metro), sprung cushions on a long bench (round tunnel), a high shell with a grip round it (tram), a shell on a cone with a hoop
(old tram). One seat looks to +x, its back's foot at x = 0, the floor at z = 0; ``w`` = half its width."""
from __future__ import annotations

import math

import numpy as np

from ... import machine_kit as M
from ...kit import SIDE, rbox, revolve, rounded, tube
from . import _room as R


def dish(deep, wing, u0=.22, u1=.50):
    """The pan sinks in its middle, the back wraps a little round the sitter."""
    def f(t, w):
        k = np.clip((t - u0) / (u1 - u0), 0, 1)
        k = k * k * (3 - 2 * k)
        pan = -deep * (1 - w * w) * (1 - math.exp(-t * 9))
        return pan * (1 - k) + wing * k * w * w
    return f


SHELL = R.Curve([(.448, .372), (.468, .402), (.452, .432), (.40, .440), (.26, .428), (.13, .428), (.066, .462), (.036, .545), (.004, .70), (-.030, .85), (-.052, .922), (-.072, .930), (-.084, .905)])
HIGH = R.Curve([(.438, .372), (.458, .400), (.442, .430), (.39, .438), (.25, .426), (.135, .426), (.076, .462), (.046, .55), (.012, .72), (-.026, .92), (-.046, 1.03), (-.064, 1.062), (-.082, 1.050), (-.088, 1.02)])
LOWB = R.Curve([(.430, .376), (.450, .404), (.434, .434), (.38, .440), (.25, .430), (.140, .430), (.082, .464), (.050, .55), (.016, .70), (-.022, .85), (-.044, .912), (-.064, .920), (-.078, .895)])
PAN = R.Curve([(.478, .345), (.492, .372), (.480, .398), (.42, .405), (.25, .392), (.09, .380)])
BACK = R.Curve([(.080, .430), (.062, .50), (.030, .66), (-.012, .84), (-.030, .895)])


def span(C, z0, z1, pan):
    """Where along a seat's line a pad begins and ends: on the pan between two x, on the back between two heights."""
    P = C.P
    k = int(np.argmin(np.hypot(P[:, 0] - .07, P[:, 1] - .455)))
    if pan:
        q = np.arange(len(P))[:k][::-1]
        return float(np.interp(z1, P[q, 0][::1], C.s[q])), float(np.interp(z0, P[q, 0], C.s[q]))
    q = np.arange(k, int(np.argmax(P[:, 1])))
    return float(np.interp(z0, P[q, 1], C.s[q])), float(np.interp(z1, P[q, 1], C.s[q]))


def shelled(C, w, st, deep=.016, wing=.020, r=.05, pads=((.115, .415), (.52, .865)), puff=.011, ns=30, nv=15):
    """A pressed shell with a pad of cloth on the pan and one on the back, each with its welt."""
    f = dish(deep, wing)
    out = [R.sheet("ROOM SEAT SHELL", st["shell"], C, w, thick=.0055, dish=f, r=r, ns=ns, nv=nv, soft_=.02)]
    for k, (a, b) in enumerate(pads):
        s0, s1 = span(C, a, b, k == 0)
        s0, s1 = min(s0, s1), max(s0, s1)
        out += [R.sheet("ROOM SEAT PAD", st["cloth"], C, w - .034, s0, s1, thick=.004, dish=f, r=.045, lift=.0050, puff=puff, soft_=.020, ns=20, nv=15),
                R.piping("ROOM SEAT WELT", st["trim"], C, w - .033, s0 - .001, s1 + .001, r=.046, lift=.0078, thick=.0026, dish=f)]
    return out


def metro(w, st):
    """Pressed shell, thin pads, a steel frame under it that hangs from the wall's rail; nothing stands on the floor."""
    out = shelled(SHELL, w, st)
    arm = rounded([(-.060, .300), (.120, .315), (.330, .352), (.400, .388), (.400, .404), (.300, .398), (.105, .372), (.030, .420), (-.015, .60), (-.060, .60)], [.004, .06, .10, .006, .006, .1, .06, .06, .006, .006], 4)
    for y in (-.120, .120):
        out.append(M.slab("ROOM SEAT BRACKET", "room_alu", arm, SIDE, y - .006, y + .006, .002, seg=1))
        out.append(rbox("ROOM SEAT BLOCK", "room_rubber", (.044, .030, .034), (.350, y, .418), .003, 1))                 # the shell lies on them
        out.append(R.screw((.345, y, .3835), (-.35, 0, -.94)) if y < 0 else R.screw((.20, y, .3480), (0, 0, -1)))
    out.append(rbox("ROOM SEAT RAIL", "room_alu", (.040, 2 * w + .001, .060), (-.045, 0, .335), .006, 2))
    return out


def tram(w, st):
    """A higher shell with a round head; behind it a bent tube, the grip of whoever stands beside it."""
    out = shelled(HIGH, w - .012, st, deep=.015, wing=.026, r=.075, pads=((.115, .405), (.52, .985)), puff=.010)
    t = w - .030
    out += [tube("ROOM SEAT GRIP", st["post"], M.through([(-.050, -t, .52), (-.070, -t, .80), (-.105, -t + .004, 1.00), (-.122, -t + .040, 1.085), (-.126, -t + .11, 1.110), (-.126, t - .11, 1.110), (-.122, t - .040, 1.085), (-.105, t - .004, 1.00), (-.070, t, .80), (-.050, t, .52)], .03), .011, 12)]
    for k in (1, -1):
        out += [rbox("ROOM SEAT GRIP FOOT", "room_dark", (.042, .030, .085), (-.030, k * t, .545), .007, 2), tube("ROOM SEAT GRIP PAD", "room_dark", [(-.118, k * .085, 1.110), (-.128, k * .02, 1.110)], .0135, 10)]
    out.append(rbox("ROOM SEAT FRAME", "room_dark", (.300, 2 * w - .10, .032), (.185, 0, .396), .008, 2))
    return out


def old(w, st):
    """A shell on a cone that stands on the floor, a hoop over the back to hold on to."""
    out = shelled(LOWB, w - .015, st, deep=.018, wing=.030, r=.085, pads=((.12, .405), (.52, .86)), puff=.015)
    t = w - .055
    out += [tube("ROOM SEAT GRIP", "room_steel", M.through([(-.020, -t, .74), (-.062, -t, .90), (-.092, -t + .012, .985), (-.100, -t + .06, 1.010), (-.100, t - .06, 1.010), (-.092, t - .012, .985), (-.062, t, .90), (-.020, t, .74)], .03), .0125, 12)]
    for k in (1, -1):
        out.append(rbox("ROOM SEAT GRIP FOOT", "room_steel", (.012, .036, .070), (-.022, k * t, .770), .004, 1))
    out += [revolve("ROOM SEAT FOOT", st["trim"], [(0, 0), (.150, 0), (.152, .006), (.146, .012), (.105, .020), (.066, .060), (.050, .16), (.050, .32), (.075, .383), (.120, .4155), (0, .4155)], 28, "z").moved(t=(.235, 0, 0))]
    for a in np.radians((45, 135, 225, 315)):
        out += M.bolt((.235 + .125 * math.cos(a), .125 * math.sin(a), .013), (0, 0, 1), .009, "room_steel")
    return out


def bench(w, st):
    """Sprung cushions on a long box: a thick one to sit on, one for the back that leans away, welts at every edge, a line of stitching."""
    f = lambda t, q: -.010 * (1 - q * q)                                                  # noqa: E731
    out = [R.sheet("ROOM SEAT PAD", st["cloth"], PAN, w - .003, thick=.040, dish=f, r=.022, puff=.045, soft_=.040, ns=26, nv=17),
           R.sheet("ROOM SEAT PAD", st["cloth"], BACK, w - .003, thick=.020, dish=f, r=.022, puff=.046, soft_=.040, ns=24, nv=17, lift=-.012),
           R.piping("ROOM SEAT WELT", st["trim"], PAN, w - .004, .002, PAN.long - .002, r=.022, lift=.042, thick=.0032, dish=f), R.piping("ROOM SEAT WELT", st["trim"], BACK, w - .004, .002, BACK.long - .002, r=.022, lift=.010, thick=.0032, dish=f)]
    out.append(M.slab("ROOM SEAT BOARD", st["trim"], rounded([(.07, .355), (.465, .345), (.485, .375), (.42, .404), (.25, .391), (.09, .379), (.05, .42), (-.045, .90), (-.062, .895), (.03, .40)], .004, 1), SIDE, -w, w, .0015, seg=1))
    return out


KIND = {"shell": metro, "bench": bench, "back": tram, "old": old}


# --------------------------------------------------------------------------------------------- where they stand
def chairs(room, seats, benches):
    """Every seat of the car. ``seats`` = [(x, y, z, way)] looking along it, ``benches`` = {side: [(x, y, z, 1)]} with their backs to the wall."""
    from .._city import turned
    from .._inside import many
    st, w = room.st, .225
    one = KIND[room.style](w if room.style != "bench" else .225, st)
    out = many(one, seats)
    for k in (1, -1):
        out += many(turned(one, -k), benches[k])
    return out


def rows(places):
    """[(x of the first seat, of the last, y, z)] of seats that stand side by side."""
    out = []
    for x, y, z, _w in sorted(places):
        if out and abs(x - out[-1][1]) < .5 and abs(z - out[-1][3]) < .01:
            out[-1][1] = x
        else:
            out.append([x, x, y, z])
    return out


def under_benches(room, benches):
    """Below a bench: the beam on the wall that carries the seats with its brackets, a grille the warm air comes out of, end panels, arm rests."""
    out, st, W = [], room.st, .225
    for k in (1, -1):
        for x0, x1, y, z in rows(benches[k]):
            a, b, f = x0 - W, x1 + W, z
            back = y + k * .075                                                          # the lining behind them
            if room.style == "bench":                                                    # a long box: a leaning front with a grille of slots, its foot set back
                front = y - k * .400
                line = [(front, f + .345), (front + k * .012, f + .330), (front + k * .055, f + .115), (front + k * .060, f + .100), (front + k * .100, f + .098), (front + k * .102, f + .002)]
                out.append(R.run("ROOM BENCH FRONT", st["wall"], line, a, b, (0.0, None)))
                slots(out, a + .06, b - .06, front + k * .030, front + k * .048, f + .255, f + .155, k)
                out += [M.slab("ROOM BENCH END", st["wall"], rounded([(back, f + .002), (front + k * .100, f + .002), (front + k * .060, f + .10), (front, f + .345), (y, f + .38), (back, f + .92)][::k], .012, 2), R_FRONT, q - .009, q + .009, .003, seg=1) for q in (a - .009, b + .009)]
            else:
                deep = abs(k * room.wall.half(f + .335) - back) + .053                       # to the wall, wherever that stands at this height
                out.append(rbox("ROOM BENCH BEAM", "room_alu", (b - a - .02, deep, .080), ((a + b) / 2, back - k * (.051 - deep / 2), f + .335), .008, 2))
                if room.style == "back":                                                     # two arms carry each seat's frame
                    for q in np.arange(x0, x1 + .01, .45):
                        out += [M.slab("ROOM BENCH ARM", "room_alu", rounded([(back - k * .045, f + .300), (back - k * .120, f + .310), (back - k * .400, f + .365), (back - k * .400, f + .382), (back - k * .045, f + .382)][::k], .006, 2), R_FRONT, q + d - .006, q + d + .006, .002, seg=1) for d in (-.12, .12)]
                for x in np.arange(a + .12, b, .45):
                    out += M.bolt((x, back - k * .0515, f + .335), (0, -k, 0), .009, "room_steel")
                if f - room.bed < .1:                                                        # (not on the box over the wheels)
                    grille(out, room, a + .03, b - .03, back, f, k)
            arms(out, room, k, y, z, x0, x1, W)
    return out


def slots(out, x0, x1, y0, y1, z0, z1, k):
    """Rows of slots the warm air comes out of: a dark ground with lips over it."""
    out.append(M.slab("ROOM HEAT GROUND", "room_dirt", rounded([(y0 - k * .001, z0), (y1 - k * .001, z1), (y1 + k * .001, z1), (y0 + k * .001, z0)][::k], 0, 1), R_FRONT, x0, x1, 0))
    for t in np.linspace(0, 1, 6):
        y, z = y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
        out.append(rbox("ROOM HEAT LIP", "room_wall", (x1 - x0, .010, .007), ((x0 + x1) / 2, y - k * .005, z), .002, 1))


def grille(out, room, x0, x1, y, f, k):
    """A steel cover along the wall's foot with upright slots."""
    p = y - k * .040
    out.append(M.slab("ROOM HEAT COVER", "room_alu", R.soft([(y, f + .235), (p, f + .220), (p, f + .035), (y, f + .035)], [.014, .004], 3)[::k], R_FRONT, x0, x1, .0015, seg=1))
    n = max(2, int((x1 - x0 - .08) / .022))
    V = [rbox("ROOM HEAT SLOT", "room_dirt", (.010, .0012, .125), (x, p - k * .0004, f + .125), 0, 0) for x in np.linspace(x0 + .05, x1 - .05, n)]
    out += V
    for x in np.arange(x0 + .15, x1, .60):
        out += [R.screw((x, p, f + .050), (0, -k, 0)), R.screw((x, p, f + .200), (0, -k, 0))]


def arms(out, room, k, y, z, x0, x1, W):
    """Between the seats of a bench: a bent tube every second one, or a padded rest at each."""
    from .._inside import many
    TR = np.array([[0, k, 0], [-k, 0, 0], [0, 0, 1.0]])
    n = int(round((x1 - x0) / (2 * W)))
    if room.style == "bench":
        at = [(x0 + (2 * i + 1) * W, y, z, 1) for i in range(n)] + [(x0 - W + .024, y, z, 1), (x1 + W - .024, y, z, 1)]
        one = [M.slab("ROOM ARM PAD", "room_dark", rounded([(.030, .630), (.335, .606), (.360, .618), (.350, .640), (.030, .668)], .012, 3), SIDE, -.023, .023, .008, seg=2),
               M.slab("ROOM ARM", "room_alu", rounded([(.040, .632), (.300, .612), (.330, .400), (.300, .398), (.270, .575), (.055, .592)], .02, 3), SIDE, -.007, .007, .002, seg=1)]
    else:
        at = [(x0 + (2 * i + 1) * W, y, z, 1) for i in range(1, n, 2)]
        one = [tube("ROOM ARM", "room_steel", M.through([(-.012, 0, .655), (.10, 0, .668), (.30, 0, .668), (.385, 0, .640), (.415, 0, .575), (.405, 0, .47), (.385, 0, .392)], .03), .0125, 12), rbox("ROOM ARM FOOT", "room_alu", (.040, .040, .010), (.383, 0, .394), .003, 1)]
    out += many([p.moved(TR) for p in one], at)


R_FRONT = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])


def legs(room, places, pairs):
    """What the seats in fours stand on. ``places`` = [(x of its middle, y, z, way)]: a foot at the aisle, by the wall a bracket."""
    from .._inside import many
    st = room.st
    foot = [M.slab("ROOM SEAT LEG", "room_alu", rounded([(.070, .380), (.330, .380), (.250, .30), (.232, .035), (.330, .010), (.330, 0), (.070, 0), (.070, .010), (.168, .035), (.150, .30)], [.004, .004, .06, .05, .004, .002, .002, .004, .05, .06], 4), SIDE, -.022, .022, .005, seg=2),
            *M.bolt((.10, 0, .0095), (0, 0, 1), .009, "room_steel"), *M.bolt((.30, 0, .0095), (0, 0, 1), .009, "room_steel")]
    if not st:
        return []
    beams = []
    for x, y, z, way in places:                                          # from the seat at the aisle to the bracket at the wall
        sgn = math.copysign(1, y)
        edge, wall = abs(y) - .20 + .02, room.wall.half(z + .366) - .004
        beams.append(rbox("ROOM SEAT BEAM", "room_alu", (.040, wall - edge, .036), (x, sgn * (wall + edge) / 2, z + .366), .006, 2))
        beams.append(rbox("ROOM SEAT BRACKET", "room_alu", (.070, .010, .110), (x, sgn * (wall - .004), z + .345), .004, 1))
    return many([p.moved(t=(-.20, 0, 0)) for p in foot], places) + beams


__all__ = ["chairs", "legs", "rows", "under_benches"]
