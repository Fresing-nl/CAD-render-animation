"""What a yard is full of (task 0900a, round 2): signs, lifebuoys, cables in trays, bottles, coils, weeds, puddles, chipped concrete. No kind of its own.

A maker gives the parts of one thing at 0; ``b.small("name", maker, at, turn, node)`` puts it down (nothing in the light level). Things look to −x when they
have a front. ``text`` paints letters and numbers on a flat face."""
from __future__ import annotations

import math

import numpy as np

from . import kit as S
from .spec import rotation


def text(words, h, at, look=(-1, 0, 0), up=(0, 0, 1), mat="white"):
    """Letters ``h`` high, their middle at ``at``, read from where ``look`` points to."""
    from ..boats.fit import letters
    n, u = np.asarray(look, float), np.asarray(up, float)
    n = n / np.linalg.norm(n)
    u = u - (u @ n) * n
    u /= np.linalg.norm(u)
    r = np.cross(u, n)
    f = h / .16                                                                     # drawn small and enlarged: a flat face needs no more points
    return letters(str(words).upper(), .16, lambda s, t: (np.asarray(at, float) + r * s * f + u * (t * f - h / 2), n), mat, "PAINTED TEXT")


def sign(words, w=.9, h=.45, mat="yellow", ink="black", post=0.0, size=.16):
    """A board looking to −x, its middle at 0 or ``post`` metres up on two posts; ``words`` = lines."""
    lines = [words] if isinstance(words, str) else list(words)
    z = post or 0.0
    out = [S.box("SIGN", mat, (.012, w, h), (0, 0, z), .02), S.box("SIGN EDGE", ink, (.008, w + .02, h + .02), (.004, 0, z), .02)]
    for i, t in enumerate(lines):
        zz = z + h * (.5 - (i + .5) / len(lines))
        s = min(size, h / len(lines) * .62, w * .9 / max(1, len(t)) / .72)
        out += text(t, s, (-.0065, 0, zz), mat=ink)
    if post:
        out += [S.rod("SIGN POST", "galvanised", (.03, q * w * .32, 0), (.03, q * w * .32, z + h * .45), .022, 10) for q in (1, -1)]
        out += [S.box("POST FOOT", "galvanised", (.12, .12, .010), (.03, q * w * .32, .005)) for q in (1, -1)]
    return out


def ring(r=.31, mat="buoy"):
    """A lifebuoy, flat, its axis along x."""
    a = np.arange(28) * 2 * math.pi / 28
    out = [S.tube("LIFEBUOY", mat, [(0, r * math.cos(t), r * math.sin(t)) for t in a], .055, 10, closed=True)]
    for k in range(4):
        q = np.linspace(k * math.pi / 2 - .18, k * math.pi / 2 + .18, 5)
        out.append(S.tube("BUOY BAND", "white", [(0, r * math.cos(t), r * math.sin(t)) for t in q], .058, 10))
    out.append(S.tube("BUOY LINE", "rope_soft", [(0, (r + .06 + .035 * math.cos(4 * t)) * math.cos(t), (r + .06 + .035 * math.cos(4 * t)) * math.sin(t)) for t in a], .007, 5, closed=True))
    return out


def lifebuoy():
    """A lifebuoy on its board and post, with its line in a box."""
    z = 1.25
    return [*(p.moved(t=(-.07, 0, z)) for p in ring()), S.box("BUOY BOARD", "white", (.018, .82, .95), (.0, 0, z), .03), S.rod("BUOY POST", "galvanised", (.04, 0, 0), (.04, 0, z + .4), .03, 12),
            *S.flange_plate("POST FOOT", "galvanised", (.04, 0, 0), .2, .2, .012, r=.011), S.box("LINE BOX", "red", (.13, .34, .17), (-.05, 0, .62), .02)]


def extinguisher():
    """Two fire extinguishers in a stand, and a hose reel over them."""
    out = [S.box("FIRE BOARD", "red", (.02, .9, 1.35), (.05, 0, .82), .01), *(S.rod("FIRE POST", "red", (.08, q * .36, 0), (.08, q * .36, 1.5), .022, 10) for q in (1, -1))]
    for y in (-.22, .22):
        out += [S.revolve("EXTINGUISHER", "red", [(0, .10), (.075, .10), (.082, .14), (.082, .52), (.05, .60), (.022, .62), (.022, .68), (0, .68)], 20, "z").moved(t=(-.05, y, .08)),
                S.box("VALVE", "black", (.10, .03, .03), (-.07, y, .78)), S.tube("NOZZLE HOSE", "black", [(-.05, y + .02, .76), (-.10, y + .10, .70), (-.10, y + .10, .40)], .011, 6, spline=3), S.box("LABEL", "white", (.004, .09, .16), (-.133, y, .42))]
    a = np.linspace(0, 6 * math.pi, 40)
    out += [S.box("HOSE HOOK", "red", (.07, .12, .13), (-.03, 0, 1.38), .01)]
    out += [S.tube("HOSE ROUND", "red", [(-.02 - .02 * (i % 2), (.26 - .008 * t) * math.cos(t), 1.18 + (.26 - .008 * t) * math.sin(t)) for i, t in enumerate(a)], .014, 6)]
    return out


def outlet():
    """A pillar with sockets, a cable plugged in and laid in loops on the ground."""
    out = [S.rbox("POWER PILLAR", "grey", (.26, .42, 1.15), (0, 0, .60), .02, 1), S.box("PILLAR CAP", "yellow", (.32, .48, .05), (0, 0, 1.19), .01), S.box("PILLAR FOOT", "precast", (.45, .60, .06), (0, 0, .03), .01)]
    for i, m in enumerate(("red", "blue", "red")):
        z = .95 - i * .24
        out += [S.box("SOCKET", m, (.07, .13, .13), (-.15, (-.1, .1)[i % 2], z), .015), S.disc("SOCKET LID", m, (-.20, (-.1, .1)[i % 2], z), .05, .03, "x", 16)]
    out += [S.box("LIVE SIGN", "yellow", (.004, .11, .10), (-.132, .12, .32))]
    out += [cable([(-.23, -.1, .95), (-.42, -.12, .70), (-.45, -.15, .05), (-.7, .1, .02), (-1.3, -.2, .02)], .014), *coil(.42, .016, 5, "black", (-1.35, -.55, 0))]
    return out


def cable(P, r=.012, mat="black"):
    return S.tube("CABLE", mat, P, r, 7, spline=4)


def coil(R=.4, r=.02, n=6, mat="rope_soft", at=(0, 0, 0)):
    """A rope, hose or cable laid down in rings."""
    dice = np.random.default_rng(int(R * 1000) + n)
    a = np.arange(0, n * 2 * math.pi + .01, math.pi / 8)
    q = a / a[-1]
    P = [(at[0] + (R * (1 - .10 * math.sin(t * .37)) + dice.uniform(-.2, .2) * r) * math.cos(t), at[1] + (R * (1 - .08 * math.cos(t * .29)) + dice.uniform(-.2, .2) * r) * math.sin(t), at[2] + r * (1 + 1.6 * n * .55 * f)) for t, f in zip(a, q)]
    P.append((P[-1][0] + R * 1.1, P[-1][1] - R * .4, at[2] + r))
    return [S.tube("COIL", mat, P, r, 6)]


def bottles():
    """A rack of gas bottles for cutting, chained in, with its lifting eye."""
    out = [S.box("RACK FLOOR", "blue", (.95, 1.25, .08), (0, 0, .12), .01), *(S.box("RACK FOOT", "blue", (.95, .08, .08), (0, q * .45, .04)) for q in (1, -1))]
    out += [S.bar("RACK POST", "blue", (x, y, .1), (x, y, 1.75), .06, .06, up=(1, 0, 0)) for x in (-.45, .45) for y in (-.6, .6)]
    out += [S.bar("RACK RAIL", "blue", (-.45, y, z), (.45, y, z), .04, .06) for y in (-.6, .6) for z in (.75, 1.72)] + [S.bar("RACK RAIL", "blue", (.45, -.6, z), (.45, .6, z), .04, .06) for z in (.75, 1.72)]
    out += [S.bar("RACK EYE", "blue", (0, -.6, 1.75), (0, .6, 1.75), .05, .08), S.tube("RACK CHAIN", "galvanised", [(-.48, y, .95 - .10 * math.cos(y * 2.6)) for y in np.linspace(-.6, .6, 9)], .010, 5)]
    for i, (x, y) in enumerate((x, y) for x in (-.28, 0, .28) for y in (-.42, -.14, .14, .42)):
        m = ("grey", "grey", "red", "white")[i % 4]
        out.append(S.revolve("GAS BOTTLE", m, [(0, .16), (.112, .16), (.115, .20), (.115, 1.32), (.085, 1.46), (.04, 1.52), (.04, 1.64), (0, 1.65)], 16, "z").moved(t=(x, y, 0)))
    return out


def welder():
    """A welding machine on wheels, its lead in loops."""
    out = [S.rbox("WELDER", "red", (.75, .42, .52), (0, 0, .48), .03, 1), S.box("WELDER FRONT", "black", (.012, .36, .42), (-.38, 0, .48), .01), S.box("WELDER SKID", "dark", (.95, .40, .05), (.05, 0, .19)),
           *(S.disc("WHEEL", "rubber", (.30, q * .25, .14), .14, .05) for q in (1, -1)), *(S.disc("WHEEL", "rubber", (-.28, q * .2, .07), .07, .04) for q in (1, -1)),
           S.tube("PUSH BAR", "galvanised", [(.40, -.19, .3), (.52, -.19, .92), (.52, .19, .92), (.40, .19, .3)], .015, 8), *(S.disc("KNOB", "white", (-.39, y, z), .025, .02, "x", 12) for y, z in ((-.1, .62), (.1, .62)))]
    out += [cable([(-.40, .1, .34), (-.62, .14, .10), (-.9, .3, .02), (-1.3, .5, .02)]), *coil(.34, .014, 6, "black", (-1.5, .35, 0)), *coil(.30, .013, 5, "red", (-1.0, -.35, 0))]
    return out


def pallet(load="timber"):
    """A pallet with wedges and boards, or with a coil of wire rope and shackles."""
    out = [S.box("PALLET BOARD", "softwood", (1.2, .10, .022), (0, y, .133)) for y in np.linspace(-.35, .35, 6)] + [S.box("PALLET BLOCK", "softwood", (.10, .8, .078), (x, 0, .06)) for x in (-.55, 0, .55)]
    out += [S.box("PALLET FOOT", "softwood", (1.2, .10, .022), (0, y, .011)) for y in (-.35, 0, .35)]
    if load == "timber":
        dice = np.random.default_rng(8)
        for k in range(4):
            for j in range(4):
                out.append(S.box("OAK BOARD", "oak", (1.25 + dice.uniform(-.1, .1), .17, .075), (dice.uniform(-.05, .05), -.29 + j * .19, .185 + k * .080)))
        w = S.K.plate("WEDGE", "oak", [(-.2, 0), (.2, 0), (.2, .09)], S.SIDE, -.05, .05)
        out += [w.moved(rotation((0, 0, 1), dice.uniform(-40, 40)), (dice.uniform(-.4, .4), dice.uniform(-.25, .25), .505)) for _ in range(6)]
    else:
        for i, y in enumerate((-.0, .02, -.01)):
            out += [p.moved(t=(0, y, .145 + i * .10)) for p in coil(.36 - .02 * i, .016, 4, "rope_wire")]
        out += [S.tube("SHACKLE", "galvanised", [(.42 + .07 * math.cos(a), .25 + .08 * math.sin(a), .175) for a in np.linspace(-.5, math.pi + .5, 10)], .017, 8), S.rod("SHACKLE PIN", "yellow", (.33, .20, .175), (.52, .20, .175), .019, 10)]
    return out


def bin_():
    """A steel waste skip, a third full of scrap."""
    o = [(-1.5, 0), (1.5, 0), (2.0, 1.25), (-2.0, 1.25)]
    i = [(-1.46, .08), (1.46, .08), (1.92, 1.27), (-1.92, 1.27)]
    M = S.prism(S.cross(o), S.SIDE, -.85, .85) - S.prism(S.cross(i), S.SIDE, -.80, .80)
    out = [S.solid("SKIP", "green", M, 25), *(S.bar("SKIP RIM", "green", (-2.0, y, 1.24), (2.0, y, 1.24), .08, .07) for y in (-.87, .87)), *(S.bar("SKIP RIB", "green", (x * .8, q * .87, .05), (x, q * .87, 1.2), .05, .09, up=(1, 0, 0)) for x in (-1.2, 0, 1.2) for q in (1, -1))]
    dice = np.random.default_rng(4)
    out += [S.box("SCRAP", ("rust", "galvanised", "old_timber", "rust")[k % 4], (dice.uniform(.3, 1.1), dice.uniform(.05, .3), .03)).moved(rotation((dice.uniform(-1, 1), dice.uniform(-1, 1), 3), dice.uniform(0, 360)), (dice.uniform(-1.1, 1.1), dice.uniform(-.45, .45), dice.uniform(.45, .75))) for k in range(16)]
    out.append(S.box("SCRAP BED", "rust", (3.3, 1.58, .4), (0, 0, .28)))
    return out


def weeds(seed=1, n=26, spread=.5):
    """Grass and weed out of a joint."""
    dice = np.random.default_rng(seed)
    V, T = [], []
    for k in range(n):
        x, y, a, h, lean = dice.normal(0, spread * .4), dice.normal(0, .035), dice.uniform(0, 6.28), dice.uniform(.06, .24), dice.uniform(.02, .14)
        w = dice.uniform(.004, .009)
        c, s = math.cos(a), math.sin(a)
        i = len(V)
        V += [(x - s * w, y + c * w, 0), (x + s * w, y - c * w, 0), (x + c * lean * .45 - s * w * .7, y + s * lean * .45 + c * w * .7, h * .6), (x + c * lean * .45 + s * w * .7, y + s * lean * .45 - c * w * .7, h * .6), (x + c * lean, y + s * lean, h)]
        T += [(i, i + 1, i + 3), (i, i + 3, i + 2), (i + 2, i + 3, i + 4)]
        T += [(q[0], q[2], q[1]) for q in T[-3:]]
    V, T = np.array(V, float), np.array(T)
    return [S.K.Part("WEEDS", "weeds", V, T, np.tile((0, 0, 1.0), (len(V), 1)))]


def puddle(r=.8, seed=1, mat="puddle"):
    """Water left in a dip, or a stain of oil: a thin sheet with a ragged edge."""
    dice = np.random.default_rng(seed)
    a = np.arange(30) * 2 * math.pi / 30
    q = 1 + sum(dice.uniform(.05, .22) * np.sin(a * k + dice.uniform(0, 6.28)) for k in (2, 3, 5))
    return [S.plate("PUDDLE", mat, np.stack([np.cos(a) * r * q * 1.3, np.sin(a) * r * q * .8], 1), S.TOP, .001, .004)]


def cast(name, mat, size, at=(0, 0, 0), seed=1, chips=9, big=.10):
    """A concrete block whose edges are broken away here and there; its middle at ``at``."""
    if S.light():
        return S.box(name, mat, size, at)
    dice = np.random.default_rng(seed)
    s = np.asarray(size, float) / 2
    M = S.m3.Manifold.cube(tuple(2 * s), True)
    for _ in range(chips):
        i = int(dice.integers(3))                                                   # an edge along this way
        p = np.where(dice.random(3) < .5, -1, 1) * s
        p[2] = abs(p[2]) if i != 2 else p[2]
        p[i] = dice.uniform(-1, 1) * s[i]
        d = min(big, min(s) * .8) * dice.uniform(.35, 1)
        c = S.m3.Manifold.cube((d * dice.uniform(.8, 1.6), d * dice.uniform(.8, 1.6), d * dice.uniform(.6, 1.1)), True).rotate(tuple(dice.uniform(0, 90, 3))).translate(tuple(p))
        M = M - c
    return S.solid(name, mat, M.translate(tuple(np.asarray(at, float))), 20)


def tray(long=3.0, w=.30, n=5):
    """A cable tray with its cables, along x, on short feet."""
    dice = np.random.default_rng(3)
    out = [S.box("TRAY FLOOR", "galvanised", (long, w, .006), (0, 0, .12)), *(S.box("TRAY SIDE", "galvanised", (long, .006, .07), (0, q * w / 2, .15)) for q in (1, -1)), *(S.box("TRAY FOOT", "galvanised", (.05, w + .06, .12), (x, 0, .06)) for x in (-long * .33, long * .33))]
    for i in range(n):
        y, r = (i + .5) * w / n - w / 2, dice.uniform(.012, .024)
        out.append(S.tube("TRAY CABLE", ("black", "black", "red", "black", "blue")[i % 5], [(x, y + dice.uniform(-.012, .012) * (0 < j < 6), .123 + r) for j, x in enumerate(np.linspace(-long / 2, long / 2, 7))], r, 6))
    return out


def run_tray(b, a, e, node="ground", w=.30):
    """A cable tray along x or y from a to e."""
    a, e = np.asarray(a, float), np.asarray(e, float)
    L = np.linalg.norm(e - a)
    n = max(1, round(L / 3.0))
    turn = 0 if abs(e[0] - a[0]) > abs(e[1] - a[1]) else 90
    for k in range(n):
        b.small(f"cable tray {L / n:.2f}", lambda: tray(L / n, w), a + (e - a) * (k + .5) / n, turn, node)


def trestle():
    """A steel trestle for plates and beams, with a beam on it."""
    out = [S.bar("TRESTLE TOP", "yellow", (0, -.6, .8), (0, .6, .8), .10, .10)]
    out += [S.bar("TRESTLE LEG", "yellow", (0, y, .78), (q * .28, y * 1.1, 0), .06, .06) for y in (-.5, .5) for q in (1, -1)] + [S.bar("TRESTLE TIE", "yellow", (-.17, y, .32), (.17, y, .32), .04, .04) for y in (-.53, .53)]
    return out


def tower(h=6.0, l=2.5, w=1.3):
    """A scaffold tower on the ground: frames, braces, decks with rails, ladders inside; ``h`` = its top deck."""
    n = max(1, round(h / 2.0))
    s = h / n
    out = []
    for x in (-l / 2, l / 2):
        for y in (-w / 2, w / 2):
            out += [S.rod("SCAFFOLD POST", "galvanised", (x, y, .05), (x, y, h + 1.1), .024, 8), S.box("BASE PLATE", "galvanised", (.15, .15, .01), (x, y, .03)), S.box("SOLE BOARD", "old_timber", (.45, .22, .03), (x, y, .012))]
    for k in range(n + 1):
        z = .25 + k * s if k < n else h
        out += [S.rod("LEDGER", "galvanised", (-l / 2, y, z), (l / 2, y, z), .022, 6) for y in (-w / 2, w / 2)] + [S.rod("TRANSOM", "galvanised", (x, -w / 2, z), (x, w / 2, z), .022, 6) for x in (-l / 2, l / 2)]
        if k:
            out += [S.box("SCAFFOLD BOARD", "softwood", (l + .1, w / 5 - .012, .038), (0, (i + .5) * w / 5 - w / 2, z + .04)) for i in range(5)]
            out += [S.rod("GUARD RAIL", "galvanised", (-l / 2, y, z + d), (l / 2, y, z + d), .020, 6) for y in (-w / 2, w / 2) for d in (.5, 1.0)] + [S.rod("GUARD RAIL", "galvanised", (x, -w / 2, z + d), (x, w / 2, z + d), .020, 6) for x in (-l / 2, l / 2) for d in (.5, 1.0)]
            out.append(S.box("TOE BOARD", "softwood", (l, .02, .15), (0, -w / 2, z + .13)))
        if k < n:
            e = (1, -1)[k % 2]
            out += [S.rod("BRACE", "galvanised", (-l / 2 * e, y, z), (l / 2 * e, y, z + s), .018, 6) for y in (-w / 2, w / 2)]
            out.append(S.ladder((e * l * .32, 0, z + (.05 if k else -.2)), (e * l * .12, 0, z + s + .9), .36, "alu", (e, 0)))
    return out


def mast(h=24.0, n=6):
    """A floodlight mast of a big yard: a tapered pole, a ladder with hoops, a head frame with floodlights."""
    r = .10 + h * .008
    out = [S.revolve("MAST", "galvanised", [(0, 0), (r, 0), (r * .45, h), (0, h)], 20, "z"), *S.flange_plate("MAST FOOT", "galvanised", (0, 0, 0), r * 4, r * 4, .04, r=.03), S.box("MAST BASE", "precast", (r * 6, r * 6, .25), (0, 0, -.05), .02)]
    out += [S.box("MAST DOOR", "grey", (.02, .16, .5), (-r * .97, 0, 1.1)), S.ladder((r + .20, 0, 2.6), (r * .45 + .26, 0, h - .6), .36, "galvanised", (-1, 0), step=.4, cage=False)]
    out += [S.revolve("HEAD RING", "galvanised", [(1.0, h - .55), (1.06, h - .55), (1.06, h - .45), (1.0, h - .45)], 28, "z", closed=True), *(S.rod("RING ARM", "galvanised", (0, 0, h - .5), (math.cos(a), math.sin(a), h - .5), .03, 8) for a in np.arange(4) * math.pi / 2)]
    for a in np.arange(n) * 360 / n:
        R = rotation((0, 0, 1), a)
        out += [q.moved(R) for q in (S.box("FLOODLIGHT", "grey", (.16, .55, .45), (0, 0, 0), .02).moved(rotation((0, 1, 0), 32), (1.28, 0, h - .42)), S.box("FLOOD GLASS", "lamp", (.02, .48, .38), (0, 0, 0)).moved(rotation((0, 1, 0), 32), (1.36, 0, h - .47)), S.bar("FLOOD ARM", "galvanised", (1.03, 0, h - .5), (1.25, 0, h - .5), .06, .05))]
    return out


def barrier(w=2.2):
    """A red and white fence of one bay."""
    out = [S.box("BARRIER BOARD", "white", (.03, w, .20), (0, 0, z)) for z in (.95, .50)] + [S.box("BARRIER STRIPE", "red", (.036, w / 8, .20), (0, (k + .5) * w / 4 - w / 2, z)) for k in range(4) for z in (.95, .50)]
    return out + [S.bar("BARRIER POST", "galvanised", (0, y, 0), (0, y, 1.1), .04, .04, up=(1, 0, 0)) for y in (-w * .42, w * .42)] + [S.box("BARRIER FOOT", "rubber", (.8, .28, .10), (0, y, .05), .02) for y in (-w * .42, w * .42)]


def gangway(b, a, e, node="body", w=1.0):
    """An aluminium gangway from a to e with treads, rails and a net's frame."""
    a, e = np.asarray(a, float), np.asarray(e, float)
    d = e - a
    L = np.linalg.norm(d)
    f = np.array([d[0], d[1], 0]) / max(1e-9, math.hypot(d[0], d[1]))
    s = np.array([-f[1], f[0], 0]) * w / 2
    up = np.array([0, 0, 1.0])
    out = [S.beam("GANGWAY SIDE", "alu", a + q, e + q, .24, .07) for q in (s, -s)]
    n = max(4, int(L / .33))
    out.append(S.join([S.bar("TREAD", "alu", a + d * (k + .5) / n + s + up * .07, a + d * (k + .5) / n - s + up * .07, .20 if n < 200 else .3, .02) for k in range(n)], "GANGWAY TREADS"))
    out += [S.rod("GANGWAY RAIL", "alu", a + q + up * z, e + q + up * z, .021, 8) for q in (s, -s) for z in (1.05, .58)]
    m = max(2, round(L / 1.5))
    out += [S.rod("GANGWAY POST", "alu", a + d * k / m + q, a + d * k / m + q + up * 1.05, .019, 6) for q in (s, -s) for k in range(m + 1)]
    b.add(out, node=node)


def loose(f):
    """What ``f`` puts down is carried off before the water comes (``Model.cleared``)."""
    def go(b, *a, **k):
        was, b.loose = b.loose, True
        try:
            return f(b, *a, **k)
        finally:
            b.loose = was
    go.__doc__ = f.__doc__
    return go


@loose
def clutter(b, spots, node="ground"):
    """A handful of a yard's loose things at ``spots`` = [(what, x, y, turn[, z])]."""
    make = {"lifebuoy": lifebuoy, "fire": extinguisher, "power": outlet, "bottles": bottles, "welder": welder, "timber": pallet, "wire": lambda: pallet("wire"), "skip": bin_, "trestle": trestle, "barrier": barrier, "mast": mast,
            "standpipe": standpipe, "rope": lambda: coil(.55, .035, 5), "hose": lambda: coil(.5, .03, 5, "black"), "tower": tower, "weeds": lambda: weeds(1), "weeds2": lambda: weeds(2, 40, .9), "puddle": lambda: puddle(.8, 1), "puddle2": lambda: puddle(1.7, 5), "oil": lambda: puddle(.45, 9, "oil")}
    for what, x, y, turn, *z in spots:
        b.small(what, make[what], (x, y, z[0] if z else 0), turn, node)


@loose
def workplace(b, x0, x1, y, side, node="ground", z=0.0, every=13.0, high=0.0, seed=0, people=True):
    """People and their gear along a ship: groups every so many metres on the line ``y``, she lies towards ``side`` (+1 = +y). ``high`` = a scaffold tower's
    deck where there is room for one."""
    if S.light() or x1 - x0 < 4:
        return
    n = max(1, int((x1 - x0) / every))
    f = 90 * side                                                                   # looking at her
    for i in range(n):
        x, g = x0 + (i + .5) * (x1 - x0) / n, (i + seed) % 5
        put = lambda *spots: clutter(b, [(w, x + dx, y - side * dy, t, z) for w, dx, dy, t in spots], node)      # noqa: E731, B023
        who = lambda pose, dx, dy, t, o="WORKSHOP", k=0: people and b.person(pose, (x + dx, y - side * dy, z), t, node, o, k)     # noqa: E731, B023
        if g == 0:
            put(("power", 0, 1.2, f + 180), ("standpipe", -1.2, 1.5, f + 180), ("welder", 2.2, .4, f + 200), ("puddle", -3, .3, 20), ("weeds", 4, 1.5, 0))
            who("KNEELING", 1.2, -1.0, f, k=i % 4)
            b.small("welding screen", lambda: barrier(1.8), (x + 3.6, y + side * .5, z), f, node)
        elif g == 1:
            put(("bottles", 0, 1.4, f + 90), ("hose", 1.7, .2, 0), ("oil", -1.6, .2, 30))
            who("STANDING", -1.6, .4, f + 25, k=(i + 1) % 4)
        elif g == 2:
            if high > 2.4:
                key = f"tower {high:.1f}"
                b.small(key, lambda: tower(high), (x, y + side * .1, z), 0, node)
                who("OPERATOR", .3, 0, f, k=(i + 2) % 4) if high > 90 else people and b.person("OPERATOR", (x + .4, y + side * .2, z + high + .06), f, node, "WORKSHOP", (i + 2) % 4)
            put(("timber", 3.0, .8, 8), ("weeds2", -2.5, 1.4, 0))
        elif g == 3:
            put(("trestle", -1.0, .6, 0), ("trestle", 1.4, .6, 0), ("wire", 3.4, 1.0, 95), ("puddle2", -4, -.5, 70))
            b.small("beam on trestles", lambda: S.beam("LOOSE BEAM", "rust", (-1.9, 0, .96), (2.4, 0, .96), .22, .20), (x, y - side * .6, z), 0, node)
            who("POINTING", .4, 1.6, f + 30, "OFFSHORE", i % 4)
            who("STANDING", 1.4, 1.9, f + 10, k=(i + 3) % 4)
        else:
            put(("skip", 0, 2.6, 0), ("fire", 3.4, 1.4, f + 180), ("weeds", -3, 1.8, 0))
            who("WALKING", 5.0, .4, 0 if i % 2 else 180, k=(i + 2) % 4)


def pedestal():
    """A jetty's own pillar: light, sockets, a tap with its hose."""
    return [S.rbox("PEDESTAL", "white", (.20, .24, .92), (0, 0, .46), .03, 2), S.box("PEDESTAL LAMP", "lamp", (.17, .21, .10), (0, 0, .97), .02), S.rbox("PEDESTAL CAP", "blue", (.22, .26, .05), (0, 0, 1.04), .02, 1),
            *(S.box("SOCKET LID", "blue", (.03, .08, .09), (-.11, y, .68), .01) for y in (-.055, .055)), S.tube("TAP", "chrome", [(-.10, 0, .42), (-.17, 0, .42), (-.18, 0, .37)], .012, 8), *(p.moved(t=(-.10, -.45, 0)) for p in coil(.18, .011, 6, "green"))]


def standpipe():
    """A water post on a plinth: valve, coupling, a hose laid ready."""
    return [S.box("POST PLINTH", "precast", (.5, .5, .10), (0, 0, .05), .02), S.rod("STANDPIPE", "blue", (0, 0, .08), (0, 0, .85), .05, 16), S.disc("PIPE CAP", "blue", (0, 0, .87), .065, .05, "z", 18), S.rod("OUTLET", "chrome", (0, 0, .62), (-.20, 0, .62), .032, 14),
            S.disc("COUPLING", "alu", (-.21, 0, .62), .052, .05, "x", 14), S.rod("VALVE STEM", "steel", (0, 0, .74), (.14, 0, .74), .012, 8), S.tube("VALVE WHEEL", "red", [(.14, .075 * math.cos(a), .74 + .075 * math.sin(a)) for a in np.arange(16) * math.pi / 8], .010, 7, closed=True), *S.hexes("PLINTH BOLT", [(x, y, .10) for x in (-.17, .17) for y in (-.17, .17)], r=.014)]


def shore_reel():
    """Shore power for a ship: a big reel of black feeder on a steel frame, its switch box beside it; the cable leaves to −x."""
    R = .75
    out = [*(S.bar("REEL SKID", "yellow", (-1.0, q * .55, .08), (1.0, q * .55, .08), .12, .16) for q in (1, -1)), *(S.bar("REEL CROSS", "yellow", (x, -.55, .08), (x, .55, .08), .10, .12) for x in (-.9, .9))]
    out += [S.bar("REEL LEG", "yellow", (d * .55, q * .55, .15), (0, q * .55, R + .30), .08, .08) for d in (1, -1) for q in (1, -1)] + [S.disc("REEL SHAFT", "steel", (0, 0, R + .28), .05, 1.26, "y", 16)]
    out += [S.disc("REEL FLANGE", "galvanised", (0, q * .36, R + .28), R, .02, "y", 40) for q in (1, -1)] + [S.disc("REEL CORE", "galvanised", (0, 0, R + .28), .34, .70, "y", 28)]
    out += [S.tube("FEEDER", "black", [(.56 * math.cos(a), -.30 + i * .075, R + .28 + .56 * math.sin(a)) for a in np.arange(24) * math.pi / 12], .037, 6, closed=True) for i in range(9)] + [S.disc("FEEDER TURNS", "black", (0, 0, R + .28), .55, .67, "y", 30)]
    return out + [S.rbox("SWITCH BOX", "grey", (.40, .34, .8), (.95, .78, .50), .02, 1), S.box("BOX FOOT", "yellow", (.34, .30, .10), (.95, .72, .06)), S.box("SWITCH", "red", (.10, .03, .14), (.95, .96, .62), .01), S.box("BOX LABEL", "amber", (.2, .004, .12), (.95, .953, .36)),
                  S.tube("FEEDER END", "black", [(-.10, .30, R - .27), (-.55, .33, .16), (-1.1, .34, .04), (-2.0, .32, .038), (-3.1, .30, .08), (-3.75, .30, .08)], .037, 8, spline=4)]


def hatch_grate(l=1.2, w=.5):
    """A gutter's grating, flush with the ground, along x."""
    out = [S.box("GRATE FRAME", "rust", (l, .03, .012), (0, q * w / 2, .004)) for q in (1, -1)] + [S.box("GUTTER", "dark", (l, w, .004), (0, 0, .001))]
    return out + [S.join([S.box("GRATE BAR", "rust", (.012, w, .012), (-l / 2 + (k + .5) * .06, 0, .005)) for k in range(int(l / .06))], "GRATE BARS")]


def gutter(b, a, e, node="ground", w=.5):
    a, e = np.asarray(a, float), np.asarray(e, float)
    L = np.linalg.norm(e - a)
    n = max(1, round(L / 1.5))
    turn = 0 if abs(e[0] - a[0]) > abs(e[1] - a[1]) else 90
    for k in range(n):
        b.small(f"grating {L / n:.2f} {w:.2f}", lambda: hatch_grate(L / n - .01, w), a + (e - a) * (k + .5) / n, turn, node)


def rope_roller(k=1.0):
    """A roller on the ground that keeps a hauling rope off the concrete; the rope runs along x over 0.26 m."""
    out = [S.box("ROLLER FOOT", "rust", (.34, .62, .02), (0, 0, .01)), S.revolve("ROLLER", "rail_top", [(0, -.24), (.10, -.24), (.075, -.10), (.075, .10), (.10, .24), (0, .24)], 24).moved(t=(0, 0, .15)),
            *(S.K.plate("ROLLER CHEEK", "rust", [(-.10, .02), (.10, .02), (.04, .21), (-.04, .21)], S.SIDE, q * .28 - .008, q * .28 + .008) for q in (1, -1)), S.disc("ROLLER PIN", "steel", (0, 0, .15), .022, .62, n=10), *S.hexes("ROLLER BOLT", [(x, y, .02) for x in (-.13, .13) for y in (-.26, .26)], r=.016)]
    return out if k == 1 else [p.moved(np.eye(3) * k) for p in out]


def desk():
    """A winchman's desk with levers, dials and a lamp."""
    o = [(-.28, 0), (.28, 0), (.28, 1.12), (.02, 1.12), (-.30, .88)]
    out = [S.K.plate("DESK", "grey", o, S.SIDE, -.55, .55, .01)]
    k = np.array([.24, 0, .32]) / .4
    n = np.array([-.6, 0, .8])
    for i, y in enumerate((-.36, -.16, .16, .36)):
        p = np.array([-.17, y, .985]) + n * .0
        out += [S.rod("LEVER", "steel", p, p + n * .17, .010, 8), S.disc("LEVER KNOB", ("red", "black", "black", "green")[i], p + n * .18, .024, .045, "z", 12)]
    out += [S.box("DIALS", "black", (.02, .7, .20), (.05, 0, 1.24), .01), *(S.disc("DIAL", "white", (.036, y, 1.24), .062, .006, "x", 18) for y in (-.22, 0, .22))]
    return out + [S.disc("STOP BUTTON", "red", tuple(np.array([-.05, 0, 1.075]) + k * 0 + n * .03), .04, .04, "z", 14)]


def drum_of_grease():
    return [S.revolve("GREASE DRUM", "blue", [(0, 0), (.285, 0), (.285, .29), (.297, .30), (.285, .31), (.285, .59), (.297, .60), (.285, .61), (.285, .88), (0, .88)], 28, "z"), S.disc("GREASE", "grease", (0, 0, .875), .26, .02, "z", 28), S.box("SPATULA", "old_timber", (.05, .04, .7), (.08, .05, 1.0)).moved()]
