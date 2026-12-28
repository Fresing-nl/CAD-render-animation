"""Hopper wagons (task 0905c2): the open one for coal, ore and ballast – a tub of folded sheet over a belt, below it two long flaps on each side that open in one go – and the covered one
for grain: smooth walls between posts, funnels between the bogies, a rounded roof with hatches and a walk. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.wagons import FULL, OVER, W, dense
from . import _wagon as G
from ._kit import sized
from ._look import LIMITS, Look, drawn
from .body_tank import grating

C = "body"


@drawn
def hopper(v):
    return covered(v) if v.cover == "roof" else tub(v)


def quad(s, v, name, a, b, c, d, dent, seed, step=(.14, .34, 1.2), mat=C):
    s.put(G.patch(name, mat, a, b, c, d, dent if v.near else 0, seed=seed, step=v.pick(*step)))


# --------------------------------------------------------------------------------------------- open, with flaps
def tub(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT", "HEAP LUMPS"))
    L, z, h, w = v.length / 2, v.floor, v.high, v.wide / 2
    t = (h - z) / 2.75                                                  # everything above the frame grows with the wagon's height
    belt = z + 1.05 * t
    r, n = v.pick(.004, 0, 0), v.pick(9, 5, 4)
    dent = {"dents": .046, "new": 0}[v.used]
    # the tub: (from the middle, height, how far it reaches to the end)
    side = [(w - .17, belt + .12, L - .98), (w - .012, belt + .90 * t, L - .30), (w - .10, belt + 1.22 * t, L - .36), (w - .50, h, L - .76)]
    s.boxes.append(((2 * L - 1.0, 2 * w - .1, h - belt), (0, 0, (h + belt) / 2)))
    s.boxes.append(((2 * L - .5, 2 * w - .2, belt - .95), (0, 0, (belt + .95) / 2)))
    for i, ((y0, z0, x0), (y1, z1, x1)) in enumerate(zip(side[:-1], side[1:])):
        much = dent * (.35, .35, 1.0)[i]
        for sgn in (1, -1):
            for j, (a, b) in enumerate(((-1, 0), (0, 1))):
                p, q = ((b, a) if sgn > 0 else (a, b))
                quad(s, v, "TUB SIDE", (p * x0, sgn * y0, z0), (q * x0, sgn * y0, z0), (q * x1, sgn * y1, z1), (p * x1, sgn * y1, z1), much, 10 * i + 3 * j + sgn + 5)
        for k in (1, -1):
            quad(s, v, "TUB END", (k * x0, -k * y0, z0), (k * x0, k * y0, z0), (k * x1, k * y1, z1), (k * x1, -k * y1, z1), much * .8, 70 + 10 * i + k)
    rim(s, v, side, h, n)
    if v.fill > 0:
        level = side[0][1] + (h - .12 - side[0][1]) * min(1.0, .1 + .88 * v.fill)
        y = float(np.interp(level - .1, [q[1] for q in side], [q[0] for q in side]))
        x = float(np.interp(level - .1, [q[1] for q in side], [q[2] for q in side]))
        x -= .20 * (v.goods == "scrap")                                # long pieces keep off the leaning ends
        s.put(G.heap(v, -x + .06, x - .06, y - .06, max(side[0][1], level - .50) if G.GOODS[v.goods][1] == "scrap" else side[0][1], level, G.GOODS[v.goods][1], peaks=2, over=.20, free=.34))
    else:                                                               # the saddle everything slides down on, to both sides
        y0, z0, x0 = side[0]
        s.put(M.slab("SADDLE", "scuffed", [(-y0, belt - .75 * t), (y0, belt - .75 * t), (y0, belt - .70 * t), (.04, belt + .75 * t), (-.04, belt + .75 * t), (-y0, belt - .70 * t)], FRONT, -x0, x0, 0))
    below(s, v, L, w, z, t, belt, r, n)
    if not v.near:
        return s.ready()
    # ---- the belt: two strips with uprights between them; the tub stands on it
    y0, z0, x0 = side[0]
    for k in (-.05, .10):
        o = .055 if k < 0 else .02
        s.put(M.slab("BELT", C, rect(-L + .20 - o, belt + k, L - .20 + o, belt + k + .026, 0), SIDE, w - .16, w - .055 + o, r, seg=1), M.slab("BELT", C, rect(-L + .20 - o, belt + k, L - .20 + o, belt + k + .026, 0), SIDE, -w + .055 - o, -w + .16, r, seg=1),
              *[M.slab("BELT", C, rect(-w + .16, belt + k, w - .16, belt + k + .026, 0), FRONT, *sorted((e * (L - .20 + o), e * (L - .34))), 0) for e in (1, -1)])
    s.put(*[M.slab("BELT LID", C, rect(*sorted((e * (x0 - .04), e * (L - .30)))[:1], -w + .20, sorted((e * (x0 - .04), e * (L - .30)))[1], w - .20, 0), TOP, belt + .118, belt + .128, 0) for e in (1, -1)])      # closed on top before the tub's ends
    s.both(M.slab("BELT BACK", C, rect(-L + .30, belt - .06, L - .30, belt + .14, 0), SIDE, w - .21, w - .20, 0))
    s.put(*[M.slab("BELT BACK", C, rect(-w + .20, belt - .06, w - .20, belt + .14, 0), FRONT, *sorted((e * (L - .31), e * (L - .30))), 0) for e in (1, -1)])
    for x in np.linspace(-x0 + .1, x0 - .1, 11):
        s.both(M.slab("BELT RIB", C, [(w - .17, belt - .02), (w - .06, belt - .02), (w - .06, belt + .11), (w - .165, belt + .24)], FRONT, x - .005, x + .005, 0))
    # the joint of the two halves, a lid one looks in through beside it
    for (ya, za, _xa), (yb, zb, _xb) in zip(side[:-1], side[1:]):
        s.both(M.slab("TUB JOINT", C, [(ya - .01, za), (ya + .030, za), (yb + .030, zb), (yb - .01, zb)], FRONT, -.007, .007, 0))
    slope = lambda q: float(np.interp(q, [p[1] for p in side], [p[0] for p in side]))                                    # noqa: E731
    a, b = belt + .60 * t, belt + .86 * t
    for sgn in (1, -1):
        for x in (-.42, sgn * (L - 2.6)):
            s.put(M.slab("TUB LID", C, [(sgn * (slope(a) + .002), a), (sgn * (slope(a) + .012), a), (sgn * (slope(b) + .012), b), (sgn * (slope(b) + .002), b)], FRONT, x - .15, x + .15, r, seg=1))
    # ribs outside on the ends, a hook in the middle
    for k in (1, -1):
        (ya, za, xa), (yb, zb, xb) = side[0], side[1]
        for y in (-.48, .48, -1.02, 1.02):
            s.put(M.slab("TUB RIB", C, [(k * (xa - .01), za), (k * (xa + .075), za), (k * (xb + .03), zb - .05), (k * (xb - .01), zb)], SIDE, y - .006, y + .006, 0), M.slab("TUB RIB", C, [(k * (xa + .070), za), (k * (xa + .080), za), (k * (xb + .035), zb - .05), (k * (xb + .025), zb - .05)], SIDE, y - .04, y + .04, 0))
        s.put(M.slab("TUB HOOK", C, rect(-.09, belt + .1, .09, belt + .42, .01, 1), FRONT, *sorted((k * (L - .52), k * (L - .545))), r, seg=1))
    letter(s, v, L, w, z, t, belt)
    return s.ready()


def rim(s, v, side, h, n):
    """The upper edge, bent out of true with the sheets under it."""
    y, _z, x = side[-1]
    m = v.pick(26, 9, 1)
    g = np.random.default_rng(8)
    off = lambda k: np.concatenate([[0], g.normal(0, .010 if v.used == "dents" and v.near else 0, k - 1), [0]])            # noqa: E731
    for sgn in (1, -1):
        s.put(tube("TUB RIM", C, [(q, sgn * (y + d), h - .012 + e) for q, d, e in zip(np.linspace(-x, x, m + 1), off(m), off(m) * .6)], .028, v.pick(8, 5, 3), spline=0), tube("TUB RIM", C, [(sgn * x, -y, h - .012), (sgn * x, y, h - .012)], .028, v.pick(8, 5, 3)))
    _ = n


def below(s, v, L, w, z, t, belt, r, n):
    """Under the belt: two flaps a side with their folded lip, the gap with the lever between them, the ends with the opening one looks into, the frame's ends and its middle beam."""
    top, fold, foot = belt - .055, z - .04, z - .36
    yt, yf, yl = w - .15, w - .055, w - .17
    xe, gap = L - .34, .13
    for sgn in (1, -1):
        for j, (a, b) in enumerate(((-xe, -gap), (gap, xe))):
            p, q = (b, a) if sgn > 0 else (a, b)
            quad(s, v, "FLAP", (p, sgn * yf, fold), (q, sgn * yf, fold), (q, sgn * yt, top), (p, sgn * yt, top), 0, 120 + j + sgn, (.16, .5, 9))
            quad(s, v, "FLAP LIP", (p, sgn * yl, foot), (q, sgn * yl, foot), (q, sgn * yf, fold), (p, sgn * yf, fold), 0, 1)
            if v.near:
                for x in (a, b):                                        # the flap's ends are closed, a flange stands out
                    s.put(M.slab("FLAP END", C, [(sgn * (yl - .10), foot), (sgn * (yl + .018), foot), (sgn * (yf + .018), fold), (sgn * (yt + .018), top), (sgn * (yt - .10), top)], FRONT, x - .006, x + .006, 0))
                s.put(M.slab("FLAP FOOT", C, rect(a, foot - .012, b, foot + .012, 0), SIDE, *sorted((sgn * (yl - .06), sgn * (yl + .016))), r, seg=1))
        # behind the flaps: the slope inside, dark
        s.put(M.slab("CHUTE", "chassis", [(sgn * .30, foot - .02), (sgn * (yl - .10), foot - .02), (sgn * (yt - .06), top), (sgn * .30, top)], FRONT, -xe + .03, xe - .03, 0))
    s.box("MIDDLE BEAM", "chassis", (-L + .01, L - .01), (-.20, .20), (z - .32, z - .03), 0, 0)
    for k in (1, -1):
        e = k * (L - .30)
        # the end under the belt: two sloping cheeks, a head plate, dark inside
        s.put(M.slab("END PLATE", C, [(-w + .14, z - .02), (-.86, z - .02), (-.46, belt - .42 * t), (.46, belt - .42 * t), (.86, z - .02), (w - .14, z - .02), (w - .16, belt - .05), (-w + .16, belt - .05)], FRONT, *sorted((e, e - k * .012)), 0),
              M.slab("END DARK", "chassis", rect(-1.05, z - .02, 1.05, belt - .1, 0), FRONT, *sorted((e - k * .62, e - k * .64)), 0))
        if not v.near:
            s.put(M.slab("END BEAM", C, rect(-w + .05, z - .36, w - .05, z, 0), FRONT, *sorted((k * L, k * (L - .06))), 0))
            continue
        for q in (1, -1):
            s.put(M.slab("END EDGE", C, [(q * .86, z - .02), (q * .90, z - .02), (q * .50, belt - .42 * t + .02), (q * .46, belt - .42 * t)], FRONT, *sorted((e - k * .05, e + k * .055)), 0),
                  M.slab("END POST", C, [(q * (w - .30), z - .02), (q * (w - .12), z - .02), (q * (w - .14), belt - .05), (q * (w - .26), belt - .05)], FRONT, *sorted((e, e + k * .085)), r, seg=1),
                  tube("END STRUT", "chassis", [(e - k * .02, q * .40, belt - .45 * t), (e - k * .55, q * .62, z)], .035, n))
        s.put(M.slab("END EDGE", C, rect(-.47, belt - .43 * t, .47, belt - .40 * t, 0), FRONT, *sorted((e - k * .05, e + k * .055)), 0))
        # the platform's plate and an upright box on it
        s.put(M.slab("END FLOOR", C, rect(min(k * L, e - k * .62), -w + .12, max(k * L, e - k * .62), w - .12, 0), TOP, z - .024, z - .012, 0),
              M.slab("VALVE BOX", "castiron", rect(-.10, z, .10, z + .42, .02, 2), FRONT, *sorted((e - k * .10, e - k * .28)), v.pick(.006, 0, 0), seg=1), tube("VALVE PIPE", "castiron", [(e - k * .19, .05, z + .42), (e - k * .19, .05, z + .52), (e - k * .30, .24, z + .56), (e - k * .55, .30, z + .5)], .016, n))
        px = v.front_x if k > 0 else v.rear_x
        G.headstock(s, v, k, px, w - .06, z, L, r)
        for q in (1, -1):                                                # the shaft that turns the flaps and its lever, at the corner
            s.put(M.slab("FLAP LEVER", C, [(k * L - k * .14, z - .50), (k * L - k * .02, z - .50), (k * L - k * .04, z - .02), (k * L - k * .16, z + .06), (k * L - k * .32, z + .02), (k * L - k * .22, z - .12)], SIDE, *sorted((q * (w - .115), q * (w - .095))), r, seg=1),
                  M.turned("LEVER PIN", "castiron", [(0, 0), (.045, 0), (.045, .05), (0, .05)], v.pick(18, 9, 6)).moved(np.eye(3) if q > 0 else np.diag([-1.0, -1.0, 1.0]), (k * (L - .10), q * (w - .11), z - .43)))
            s.put(tube("END HANDLE", "tap_yellow", [(k * (L - .29), q * (w - .16), z + .30), (k * (L - .21), q * (w - .10), z + .34), (k * (L - .21), q * (w - .10), z + .82), (k * (L - .29), q * (w - .16), z + .86)], .012, n))
    if not v.near:
        return
    tube_ = lambda *P: tube("MAIN PIPE", "chassis", P, .020, n)                                                                    # noqa: E731
    s.put(tube_((-L + .02, .30, z - .30), (-L + .5, .30, z - .34), (L - .5, .30, z - .34), (L - .02, .30, z - .30)))
    for x0, long, y in ((.35, 1.15, -.42), (-1.45, .80, -.42), (.45, .95, .55)):
        s.put(revolve("AIR TANK", "chassis", [(0, 0), (.10, .012), (.155, .05), (.165, .10), (.165, long - .10), (.155, long - .05), (.10, long - .012), (0, long)], v.pick(26, 14, 6), "x").moved(t=(x0, y, z - .46)))
    for sgn in (1, -1):                                                # between the flaps: the post with the locking lever
        y = sgn * (w - .115)
        s.put(M.slab("MIDDLE POST", C, [(sgn * (w - .32), foot - .05), (y, foot - .05), (y - sgn * .06, top), (sgn * (w - .32), top)], FRONT, -.06, .06, r, seg=1),
              tube("LOCK LEVER", "tap_yellow", [(0, y + sgn * .02, z - .05), (.0, y + sgn * .06, z + .03), (-.05, y + sgn * .07, z + .34), (-.05, y + sgn * .07, z + .46)], .016, n),
              M.slab("LOCK", "tap_yellow", rect(-.075, z - .16, .075, z - .02, .02, 2), SIDE, *sorted((y, y + sgn * .055)), v.pick(.006, 0, 0), seg=1), M.slab("LOCK SIGN", "tap_yellow", rect(-.06, top - .20, .06, top - .06, .01, 1), SIDE, *sorted((y - sgn * .05, y - sgn * .038)), 0))
        for x in (-xe * .62, -xe * .28, xe * .28, xe * .62):            # rods that hold the flaps shut
            s.put(M.slab("FLAP STAY", "castiron", [(sgn * (yl - .20), foot - .16), (sgn * (yl - .02), foot - .05), (sgn * (yl + .03), foot + .02), (sgn * (yl - .06), foot + .02), (sgn * (yl - .20), foot - .06)], FRONT, x - .02, x + .02, r, seg=1))


def letter(s, v, L, w, z, t, belt):
    """On the flaps, which lean a little: writing lies on them."""
    top, fold = belt - .055, z - .04
    yt, yf = w - .15, w - .055
    at = lambda q: yf + (yt - yf) * (q - fold) / (top - fold)                                                               # noqa: E731
    lean = np.arctan2(yf - yt, top - fold)
    for k in (1, -1):
        was = len(s.out)
        left = k * (L - .50)
        c = fold + .45 * (top - fold)
        G.load_table(s, k, left, min(c + .22, top - .30), 0, (37, 46, 54, 64))
        G.number(s, k, left - k * 1.62, c + .27, 0, high=.105, wide=1.35)
        G.write(s, k, left - k * .95, c + .06, 0, (0, 0, "FALNS" if belt > 2.2 else "FACCNS", .070), (.55, .01, f"{v.length + 1.24:.2f} M", .046))
        G.write(s, k, left, c - .02, 0, (0, .07, "24.5 T", .050), (.36, .07, "EMPTIES ITSELF", .040), (.36, 0, "BOTH SIDES", .040))
        G.owner(s, k, -k * L * .47, max(fold + .10, c - .34), 0, wide=1.3)
        G.inspection(s, k, left - k * 1.45, c - .30, 0)
        own = s.out[was:]
        del s.out[was:]
        a = lean * k                                                     # turned about x so that it lies on the sloping flap
        R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
        ref = np.array([0, 0, c])
        for q in own:
            s.out.append(q.moved(np.eye(3), -ref).moved(R, ref + [0, k * (at(c) + .001), 0]))
        s.logo.append((k, -k * L * .47, c + .10, 1.25, .62, None))          # it lies on the leaning flap


# --------------------------------------------------------------------------------------------- covered, for grain
def covered(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT",))
    L, z, h, w = v.length / 2, v.floor, v.high, v.wide / 2
    r, n = v.pick(.004, 0, 0), v.pick(9, 5, 4)
    a, yw = L - .95, w - .06
    knee, eave = z + .55, h - .50
    mid, free = (v.front_x + v.rear_x) / 2, max(1.4, v.low - .3)
    bay = 2 * a / max(6, round(2 * a / 1.15))
    m = round(2 * a / bay)
    dent = .007 if v.used == "dents" else 0
    s.boxes.append(((2 * a, 2 * w, h - knee), (0, 0, (h + knee) / 2)))
    # ---- walls between posts; at both ends the bottom slopes up over the bogies
    foot = lambda x: float(np.interp(abs(x), [0, free / 2, a], [z + .02, z + .02, z + .95]))                              # noqa: E731
    xs = sorted({round(q, 4) for q in [*(-a + bay * np.arange(m + 1)), -free / 2, free / 2]}) if v.near else [-a, -free / 2, free / 2, a]
    for sgn in (1, -1):
        for i, (p, q) in enumerate(zip(xs[:-1], xs[1:])):
            if q - p < .02:
                continue
            c, d = (q, p) if sgn > 0 else (p, q)
            quad(s, v, "HOPPER WALL", (c, sgn * yw, foot(c)), (d, sgn * yw, foot(d)), (d, sgn * yw, eave), (c, sgn * yw, eave), 0, 300 + i + 40 * sgn)
        if v.near:
            for x in -a + bay * np.arange(m + 1):
                s.put(M.slab("WALL POST", C, [(x - .055, sgn * yw), (x - .035, sgn * w), (x + .035, sgn * w), (x + .055, sgn * yw)], TOP, foot(x) - .02, eave, r, seg=1, both=False))
            P = [(-a, foot(-a)), (-free / 2, z + .02), (free / 2, z + .02), (a, foot(a))]
            s.put(*[M.slab("WALL FOOT", C, [(x0, z0 - .06), (x1, z1 - .06), (x1, z1 + .07), (x0, z0 + .07)], SIDE, *sorted((sgn * (yw - .02), sgn * (w + .012))), r, seg=1) for (x0, z0), (x1, z1) in zip(P[:-1], P[1:])])
    for k in (1, -1):
        quad(s, v, "HOPPER END", (k * a, -k * yw, foot(a)), (k * a, k * yw, foot(a)), (k * a, k * yw, eave), (k * a, -k * yw, eave), dent, 390 + k)
        quad(s, v, "END SLOPE", (k * free / 2, -k * yw, z), (k * free / 2, k * yw, z), (k * a, k * yw, foot(a)), (k * a, -k * yw, foot(a)), 0, 1)
    # ---- funnels between the bogies
    f = max(1, round(free / 2.5))
    s.put(M.slab("HOPPER FLOOR", C, rect(-free / 2, -yw, free / 2, yw, 0), TOP, z, z + .02, 0))
    for i in range(f):
        x, half, low = mid + free * ((i + .5) / f - .5), free / f / 2 - .02, .46
        up, dn = [(x + half, -yw + .02), (x + half, yw - .02), (x - half, yw - .02), (x - half, -yw + .02)], [(x + .30, -.42), (x + .30, .42), (x - .30, .42), (x - .30, -.42)]
        for j in range(4):
            q = (j + 1) % 4
            quad(s, v, "FUNNEL", (*dn[j], low), (*dn[q], low), (*up[q], z + .02), (*up[j], z + .02), 0, 1)
        if v.near:
            s.put(M.slab("SLIDE FRAME", "castiron", rect(x - .36, -.48, x + .36, .48, .02, 1), TOP, low - .05, low + .03, r, seg=1), M.slab("SLIDE", "steel", rect(x - .28, -.62, x + .28, .40, 0), TOP, low - .075, low - .055, 0))
            for sgn in (1, -1):
                s.put(tube("SLIDE SHAFT", "castiron", [(x + .20, sgn * .45, low + .03), (x + .20, sgn * (w - .30), low + .03)], .018, n), M.slab("WHEEL PLATE", C, [(x + .10, z + .01), (x + .13, low - .04), (x + .27, low - .04), (x + .30, z + .01)], SIDE, *sorted((sgn * (w - .42), sgn * (w - .41))), 0), *[tube("SLIDE WHEEL", "tap_yellow", [(x + .20 + .15 * np.cos(t), sgn * (w - .30), low + .03 + .15 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, v.pick(25, 13, 7))], .011, v.pick(7, 5, 3))],
                      *[tube("SLIDE WHEEL", "tap_yellow", [(x + .20, sgn * (w - .30), low + .03), (x + .20 + .15 * np.cos(t), sgn * (w - .30), low + .03 + .15 * np.sin(t))], .009, v.pick(6, 4, 3)) for t in (.5, 2.6, 4.7)])
                quad(s, v, "FUNNEL RIB", (x - .02, sgn * .43, low + .02), (x + .02, sgn * .43, low + .02), (x + .02, sgn * (yw + .01), z), (x - .02, sgn * (yw + .01), z), 0, 1)
    # ---- the roof: one bow, joints, hatches, a walk on both sides of them
    k_ = v.pick(17, 9, 5)
    bow = lambda d=0.0: [((w - .01 + d) * np.cos(q), eave + (h - .10 - eave + d) * np.sin(q)) for q in np.linspace(0, np.pi, k_)]                       # noqa: E731
    s.put(M.slab("ROOF", C, [*bow(), (-w + .01, eave - .06), (w - .01, eave - .06)], FRONT, -a - .03, a + .03, r, seg=1))
    hatches = max(2, round(2 * a / 3.0))
    if v.near:
        for x in -a + bay * np.arange(0, m + 1, 2):
            s.put(M.slab("ROOF JOINT", C, [*bow(.012), *bow(-.01)[::-1]], FRONT, x - .03, x + .03, 0))
        s.both(M.slab("EAVES", C, rect(-a - .04, eave - .07, a + .04, eave + .03, 0), SIDE, w - .03, w + .02, r, seg=1))
        top = h - .10
        for i in range(hatches):
            x = 2 * a * ((i + .5) / hatches - .5)
            s.put(M.slab("ROOF HATCH", C, rect(x - .55, -.30, x + .55, .30, .05, 3), TOP, top - .05, top + .05, r, seg=1), M.slab("HATCH LID", "alu", rect(x - .60, -.35, x + .60, .35, .07, 3), TOP, top + .052, top + .092, v.pick(.012, .006, 0), seg=v.pick(2, 1, 1)))
            for q in (-.4, .4):
                s.put(M.slab("HATCH STRAP", "castiron", rect(x + q - .02, -.40, x + q + .02, .40, 0), TOP, top + .092, top + .10, 0))
        for sgn in (1, -1):
            for i in range(3):
                e = 2 * a / 3
                grating(s, -a + e * i + .01, -a + e * (i + 1) - .01, *sorted((sgn * .44, sgn * .80)), top - .01)
    else:
        s.box("HATCH LID", "alu", (-a + .6, a - .6), (-.33, .33), (h - .12, h - .01), 0, 0)
    # ---- the frame's ends
    ends(s, v, L, a, w, z, h, eave, foot, r, n)
    s.box("MIDDLE BEAM", C, (-L + .01, L - .01), (-.19, .19), (z - .32, z - .03), 0, 0)
    if not v.near:
        return s.ready()
    # ---- its lettering
    for k in (1, -1):
        i = 1 if L < 6 else 2
        left = k * (a - bay * i) - k * .14
        size = min(1.6, bay - .28)
        y = yw + .002
        G.number(s, k, left - k * size / 2, z + 1.55, y, high=min(.105, size / 8.6), wide=size)
        G.owner(s, k, left - k * size / 2, z + 1.73, y, high=min(.09, size / 9), wide=size)
        G.write(s, k, left, z + 1.33, y, (0, .045, "TAGNPPS", .065), (0, -.045, f"{v.length + 1.24:.2f} M", .046), (.42, -.045, "20.0 T", .046))
        G.load_table(s, k, left, z + .98, y, (44, 52, 60, 70))
        x0 = [q for q in -a + bay * np.arange(m + 1) if abs(q) < .6 * bay]
        c = (min(x0) + bay / 2) if len(x0) else 0.0
        s.logo.append((k, c, (z + eave) / 2 + .25, bay - .16, .62, y + .002))
        G.inspection(s, k, k * (.18 + c * k), z + .30, y)
    return s.ready()


def ends(s, v, L, a, w, z, h, eave, foot, r, n):
    """Under the sloping bottom: posts, struts, the platform with its ladder up to the roof."""
    mid = (v.front_x + v.rear_x) / 2
    for k in (1, -1):
        px = v.front_x if k > 0 else v.rear_x
        for q in (1, -1):
            s.put(M.slab("END POST", C, [(k * (a - .06), z - .02), (k * (a + .06), z - .02), (k * (a + .06), foot(a) + .1), (k * (a - .06), foot(a) + .1)], SIDE, *sorted((q * (w - .20), q * (w - .08))), r, seg=1))
        if not v.near:
            s.put(M.slab("END BEAM", C, rect(-w + .05, z - .36, w - .05, z, 0), FRONT, *sorted((k * L, k * (L - .06))), 0))
            continue
        G.headstock(s, v, k, px, w - .06, z, L, r)
        s.both(M.slab("SOLE BAR", C, [(k * q, h) for q, h in ((L, z - .26), (L, z), (k * mid + v.low / 2 - .25, z), (k * mid + v.low / 2 - .25, z - .10), (abs(px) - .4, z - .26))][::k], SIDE, w - .10, w - .06, r, seg=1),
               tube("END STRUT", C, [(k * (a - .05), .55, foot(a)), (k * (abs(px) - .35), .55, z - .05)], .045, n))
        s.put(M.slab("END RIB", C, [(k * a, eave - .9), (k * (a + .07), eave - .9), (k * (a + .07), eave - .80), (k * a, eave - .80)], SIDE, -w + .08, w - .08, r, seg=1), M.slab("END RIB", C, [(k * a, foot(a) + .02), (k * (a + .07), foot(a) + .02), (k * (a + .07), foot(a) + .12), (k * a, foot(a) + .12)], SIDE, -w + .08, w - .08, r, seg=1))
        for y in (-.52, .52):
            s.put(M.slab("END RIB", C, [(k * a, y - .05), (k * (a + .065), y - .05), (k * (a + .065), y + .05), (k * a, y + .05)], TOP, foot(a), eave, r, seg=1))
        p0, p1 = sorted((k * (a + .10), k * (L - .03)))
        grating(s, p0, p1, -w + .14, w - .14, z + .03, "PLATFORM")
        y0 = -k * .92                                                      # the ladder stands left of the middle, on every end the same
        for y in (y0 - .2, y0 + .2):
            s.put(tube("END LADDER", "galv", [(k * (a + .24), y, z + .04), (k * (a + .24), y, h - .30), (k * (a + .20), y, h + .0 - .06), (k * (a - .15), y * .8, h - .02), (k * (a - .35), y * .8, h - .22)], .016, n, spline=v.pick(3, 1, 0)))
        for q in np.arange(z + .32, h - .3, .28):
            s.put(tube("LADDER RUNG", "galv", [(k * (a + .24), y0 - .2, q), (k * (a + .24), y0 + .2, q)], .011, v.pick(8, 5, 3)))
        for q in (foot(a) + .3, eave - .2):
            s.put(*[tube("LADDER STAY", "galv", [(k * a, y, q), (k * (a + .24), y, q)], .012, n) for y in (y0 - .2, y0 + .2)])
        s.put(tube("PLATFORM RAIL", "galv", [(k * (L - .05), k * .55, z), (k * (L - .05), k * .55, z + 1.0), (k * (L - .05), k * (w - .15), z + 1.0), (k * (L - .05), k * (w - .15), z)], .017, n), tube("PLATFORM RAIL", "galv", [(k * (L - .05), k * .55, z + .52), (k * (L - .05), k * (w - .15), z + .52)], .013, n))


MODULES = (
    Body("hopper", "Hopper", hopper, version=2, says=("number", "name", "mark"), zone=0, weight=4, length=(8.0, 21.0, .01, 12.54), over=2.52, holds=dense(.85), mass=lambda v: 1.1 * v.length, usual={**W, "body_across": 3.0, "body_bed": 1.25, "body_top": 4.0}, **OVER,
         **{**sized(FULL, fields=(Field("cover", "Top", (Option("open", "Open"), Option("roof", "Roof with hatches"))), G.goods_field("coal"), G.USED)), "close": True}),
)
