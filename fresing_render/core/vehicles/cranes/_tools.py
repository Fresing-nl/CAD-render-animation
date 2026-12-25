"""What hangs on a loader crane (task 0883j): hook, rope block, grab, clamshell, pallet fork. The pin at the boom's end is the origin, z = up; every
tool is drawn hanging straight down, the hook and the rotator in two links so they can be laid along the boom for the road (``Work.stowed``). Sizes from a maker's list of crane tools (``tasks/0883/REF-cranes.md``)."""
from __future__ import annotations

import math

import numpy as np

from . import _numbers as N
from .. import kit
from ..kit import FRONT, SIDE, bar, part, plate, revolve, rounded, tube


def rbox(name, mat, size, at=(0, 0, 0), r=.01, seg=2):
    """A box; small round edges only where one stands beside them."""
    return kit.rbox(name, mat, size, at, r, seg if kit.LEVEL[0] == "close" or r >= .025 else 0)


def turned(parts, a):
    """The same, turned about the upright axis."""
    c, s = math.cos(a), math.sin(a)
    return [p.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])) for p in parts]


def hook_shape(w, h, mat="orange_plate", latch=True):
    """A swivel hook ``h`` high, its eye at the origin."""
    v = w.v
    n = v.pick(18, 8, 4)
    r = h * .34                                                        # the bend's middle line
    zc = -h + r + h * .07
    a = np.radians(np.linspace(75, -165, v.pick(22, 11, 6)))
    P = [(0, 0, -h * .16), (0, 0, -h * .30)] + [(r * math.cos(t) - r * .12, 0, zc + r * math.sin(t)) for t in a]
    m = len(P)
    th = np.array([.075, .080] + [h_ for h_ in np.interp(np.linspace(0, 1, m - 2), [0, .45, .8, 1], [.085, .125, .095, .035])]) * h
    out = [tube("CRANE HOOK", mat, P, th, n, flat=.72)]
    if v.near:
        out += [revolve("HOOK SWIVEL", "steel", [(0, -h * .20), (h * .13, -h * .20), (h * .13, -h * .10), (h * .09, -h * .07), (0, -h * .07)], v.pick(24, 10, 6), "z", 30)]
        if latch:
            out.append(bar("HOOK LATCH", "galv", [(-.02 * h, 0, -h * .36), (-r * .95, 0, zc + r * .10)], [(-.004, -h * .05), (.004, -h * .05), (.004, h * .05), (-.004, h * .05)], (0.3, 0, 1.0)))
    return out


def bow(w, big=False) -> tuple:
    """A shackle's half width and how thick it is; ``big`` = the one of a rotator. It goes round the fork at the boom's end."""
    r = .052 * N.tool_scale(w.S) + .010 + .03 * max(0.0, w.k - 1) if big else .050 * w.k + .022
    return r, r * .40


def pin_out(w) -> float:
    """How far the pin at the boom's end sticks out to each side: through the shackle's eyes."""
    r, t = bow(w, w.v.tool in ("grab", "fork", "clamshell"))
    return r + t + .012


def shackle(w, big=False, mat="steel"):
    """The bow that hangs on the pin -> (its pieces, how deep its inside is)."""
    v = w.v
    r, t = bow(w, big)
    if not v.near:
        return [], -2.5 * r - t
    a = np.radians(np.linspace(180, 360, v.pick(14, 7, 4)))
    P = [(0, -r, .0)] + [(0, r * math.cos(q), -r * 1.5 + r * math.sin(q)) for q in a] + [(0, r, .0)]
    out = [tube("SHACKLE", mat, P, t, v.pick(12, 6, 4))]
    out += [revolve("SHACKLE EYE", mat, [(0, s * r - t), (t * 1.8, s * r - t), (t * 1.8, s * r + t), (0, s * r + t)], v.pick(18, 8, 6), "y", 30) for s in (1, -1)]
    return out, -2.5 * r - t


# what hangs, in two links: (the shackle, where the second one hangs in it, the second one with that point as its origin)
def hook(w):
    k = w.k
    out, z = shackle(w)
    return out, z, [p.moved(t=(0, 0, .035 * k)) for p in hook_shape(w, .28 * k + .06)]


def winch(w):
    """The rope's own hook under its ball weight; the origin is where the rope ends."""
    k, v = w.k, w.v
    prof = [(0, -.20 * k), (.045 * k, -.20 * k), (.075 * k, -.15 * k), (.080 * k, -.10 * k), (.055 * k, -.03 * k), (.02, .02), (0, .02)]
    return [], 0.0, [revolve("ROPE WEIGHT", "yellow_hose", prof, v.pick(32, 14, 6), "z", 40), *(p.moved(t=(0, 0, -.17 * k)) for p in hook_shape(w, .24 * k + .05))]


def rotator(w):
    """The cross joint and the motor that turns a tool."""
    v, k = w.v, N.tool_scale(w.S)
    r, t = .085 * k, v.pick(28, 12, 6)
    out, z = shackle(w, True, "chassis")
    if not v.near:
        return out, z, [rbox("ROTATOR", "chassis", (.17 * k, .17 * k, .28 * k), (0, 0, -.14 * k), 0, 0)]
    q = -.02 * k
    body = [rbox("ROTATOR CROSS", "chassis", (.17 * k, .055 * k, .075 * k), (0, 0, q + .035 * k), .01, v.pick(2, 1, 0)),
            revolve("ROTATOR", "chassis", [(0, q - .26 * k), (r * .8, q - .26 * k), (r * 1.25, q - .24 * k), (r * 1.25, q - .20 * k), (r, q - .19 * k), (r, q - .04 * k), (r * .7, q), (0, q)], t, "z", 30)]
    if v.close:
        for i in range(8):
            a = math.radians(45 * i + 20)
            body.append(revolve("ROTATOR BOLT", "steel", [(0, 0), (.011, 0), (.011, .010), (0, .010)], 6, "z", 30).moved(t=(r * 1.12 * math.cos(a), r * 1.12 * math.sin(a), q - .20 * k)))
    return out, z, body


def whole(got) -> list:
    """Both links hanging straight down."""
    out, z, body = got
    return out + [p.moved(t=(0, 0, z)) for p in body]


def under(w):
    """Where a tool begins under its rotator."""
    r, t = bow(w, True)
    return -2.5 * r - t - .28 * N.tool_scale(w.S)


def clamshell(w):
    """Two shells about two shafts under a box, a cylinder to each (open width 1.4 – 1.8 m, 0.9 m high)."""
    v, f = w.v, N.tool_scale(w.S)
    out, z0 = whole(rotator(w)), under(w)
    B, R, t = .62 * f, .62 * f, .014
    n = v.pick(26, 12, 5)
    out.append(rbox("GRAB HEAD", "chassis", (.42 * f, B * .62, .24 * f), (0, 0, z0 - .10 * f), .02, v.pick(3, 1, 0)))
    zp = z0 - .30 * f
    for s in (1, -1):
        c = (s * .075 * f, zp)
        a = np.radians(np.linspace(-90, -8, n) if s > 0 else np.linspace(-90, -172, n))
        a = a + s * math.radians(7)                                    # a little open: one sees two shells
        arc = [(c[0] + R * math.cos(q), c[1] + R * math.sin(q)) for q in a]
        inner = [(c[0] + (R - t) * math.cos(q), c[1] + (R - t) * math.sin(q)) for q in a[::-1]]
        out.append(plate("GRAB SHELL", "body", arc + inner, SIDE, -B / 2, B / 2))
        cheek = [*arc, (c[0] + s * .10 * f, c[1] + .06 * f), (c[0] - s * .01, c[1] + .06 * f), (c[0] - s * .01, c[1] - .05 * f)]
        for y in (1, -1):
            out.append(plate("GRAB CHEEK", "body", cheek, SIDE, y * (B / 2 - .012) - .008, y * (B / 2 - .012) + .008, .003 if v.close else 0))
        if not v.near:
            continue
        # a hard edge along the bottom, teeth on it; a rib round the back
        e = a[0]
        p = (c[0] + (R - .035) * math.cos(e), c[1] + (R - .035) * math.sin(e))
        out.append(rbox("GRAB EDGE", "steel", (.026, B + .03, .10), (p[0] + s * .004, 0, p[1]), .004, 1))
        out += [rbox("GRAB TOOTH", "steel", (.030, .05, .10), (p[0], y, p[1] - .06), .006, 1) for y in np.linspace(-B * .38, B * .38, 4)]
        rib = [(c[0] + (R + d) * math.cos(q), c[1] + (R + d) * math.sin(q)) for d, aa in ((.030, a[2:]), (0, a[2:][::-1])) for q in aa]
        out += [plate("GRAB RIB", "body", rib, SIDE, y - .009, y + .009) for y in (B * .22, -B * .22)]
        for y in (1, -1):
            out.append(revolve("GRAB SHAFT", "steel", [(0, y * B / 2 - .03), (.036 * f, y * B / 2 - .03), (.036 * f, y * B / 2 + .03), (0, y * B / 2 + .03)], v.pick(24, 10, 6), "y", 30).moved(t=(c[0], 0, c[1])))
            out.append(plate("GRAB HANGER", "chassis", [(-.16 * f, z0 - .16 * f), (.16 * f, z0 - .16 * f), (.13 * f, zp - .05 * f), (-.13 * f, zp - .05 * f)], SIDE, y * B * .33 - .010, y * B * .33 + .010))
        q = a[int(len(a) * .72)]
        tip = (c[0] + R * .80 * math.cos(q), c[1] + R * .80 * math.sin(q) + .02)
        out += ram3(w, (s * .10 * f, 0, z0 - .08 * f), (tip[0], 0, max(tip[1], zp - .30 * f)), .040 * f)
        out.append(rbox("GRAB LUG", "body", (.10 * f, .10 * f, .10 * f), (tip[0] + s * .02, 0, max(tip[1], zp - .30 * f) - .02), .01, 1))
    return out


def ram3(w, a, b, r):
    """A small cylinder between any two points."""
    v = w.v
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = a + (b - a) * .62
    return [tube("GRAB CYLINDER", "chassis", [a, m], r, v.pick(20, 8, 4)), tube("CYLINDER ROD", "chrome", [m - (b - a) * .02, b], r * .55, v.pick(16, 6, 4))]


def grab(w):
    """Five claws round a hub, each with its own cylinder: for scrap, stones and branches."""
    v, f = w.v, N.tool_scale(w.S)
    out, z0 = whole(rotator(w)), under(w)
    n = v.pick(32, 14, 6)
    if not v.near:
        out.append(rbox("GRAB HUB", "chassis", (.26 * f, .26 * f, .42 * f), (0, 0, z0 - .21 * f), 0, 0))
    else:
        out.append(revolve("GRAB HUB", "chassis", [(0, z0 - .42 * f), (.10 * f, z0 - .42 * f), (.13 * f, z0 - .38 * f), (.13 * f, z0 - .10 * f), (.19 * f, z0 - .08 * f), (.19 * f, z0 - .02 * f), (.10 * f, z0), (0, z0)], n, "z", 30))
    one = []
    a = np.radians(np.linspace(38, -78, v.pick(16, 7, 3)))
    c, R = (.13 * f, z0 - .56 * f), .50 * f
    back = [(c[0] + R * math.cos(q) * .92, c[1] + R * math.sin(q)) for q in a]
    back[-1] = (.035, c[1] - R * 1.02)
    P = np.array(back)
    wide = np.interp(np.linspace(0, 1, len(P)), [0, .5, .85, 1], [.10, .30, .17, .015]) * f
    if v.near:
        # the claw: a bent shield, wide in the middle, pointed at the end; a rib on its back
        k = len(P)
        V = np.concatenate([np.stack([P[:, 0] + d, s * wide / 2, P[:, 1]], 1) for d in (0, -.016) for s in (1, -1)])
        T = []
        for q in range(k - 1):
            for (i, j) in ((0, 1), (1, 3), (3, 2), (2, 0)):
                i0, i1, j0, j1 = i * k + q, i * k + q + 1, j * k + q, j * k + q + 1
                T += [(i0, i1, j1), (i0, j1, j0)]
        for q in (0, k - 1):
            o = (0 * k + q, 1 * k + q, 3 * k + q, 2 * k + q)
            T += [(o[0], o[1], o[2]), (o[0], o[2], o[3])] if q == 0 else [(o[0], o[2], o[1]), (o[0], o[3], o[2])]
        T = np.array(T)
        vol = np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V.mean(0), V[T[:, 2]] - V.mean(0))).sum()
        one.append(part("GRAB CLAW", "body", V, T if vol > 0 else T[:, ::-1], 40))
        rib = np.concatenate([P[:-1] + [.0, 0], (P[:-1] + [.045 * f, .01])[::-1]])
        one.append(plate("CLAW RIB", "body", rib, SIDE, -.012, .012))
        one.append(rbox("CLAW POINT", "steel", (.035, .045, .10 * f), (P[-1][0] + .01, 0, P[-1][1] + .02), .008, 1))
    else:
        one.append(bar("GRAB CLAW", "body", [(x, 0, z) for x, z in P], [(-.012, -.11 * f), (.012, -.11 * f), (.012, .11 * f), (-.012, .11 * f)], (1.0, 0, .2)))
    top = P[0]
    if v.near:
        one.append(plate("CLAW ARM", "body", [(.08 * f, z0 - .34 * f), (.12 * f, z0 - .40 * f), (top[0] + .02, top[1] - .06 * f), (top[0] + .035 * f, top[1] + .03 * f), (top[0] - .06 * f, top[1] + .05 * f)], SIDE, -.024 * f, .024 * f, .003 if v.close else 0))
    if v.near:
        one += ram3(w, (.155 * f, 0, z0 - .06 * f), (P[len(P) // 4][0] + .05 * f, 0, P[len(P) // 4][1] + .02), .036 * f)
    for q in range(5):
        out += turned(one, math.radians(72 * q + 18))
    return out


def fork(w):
    """A pallet fork: two tines, an upright, an arm over the load whose eye a spring brings above the middle of what it carries."""
    v, f = w.v, N.tool_scale(w.S)
    out, z0 = whole(rotator(w)), under(w)
    H, L, half = 1.62 * f, 1.05, .33
    top, back = z0 - .10 * f, -.46
    low = top - H
    n = v.pick(3, 1, 0)
    out.append(rbox("FORK UPRIGHT", "body", (.10 * f, .13 * f, H), (back, 0, top - H / 2), .012, n))
    arm = rounded([(back - .05 * f, top - .12 * f), (back - .05 * f, top + .02 * f), (back + .10 * f, top + .10 * f), (.10 * f, top + .10 * f), (.12 * f, top - .02 * f), (back + .22 * f, top - .04 * f), (back + .05 * f, top - .26 * f)], .03 * f, v.pick(5, 2, 1))
    if v.near:
        out += [plate("FORK ARM", "body", arm, SIDE, s * .072 * f - .008, s * .072 * f + .008, .003 if v.close else 0) for s in (1, -1)]
        out.append(rbox("FORK EYE", "chassis", (.13 * f, .13 * f, .10 * f), (0, 0, top + .05 * f), .012, 1))
        out += ram3(w, (back + .02, 0, top - .62 * f), (-.16 * f, 0, top + .03 * f), .036 * f)
        out.append(plate("FORK SIGN", "yellow_hose", rounded([(-.055 * f, -.10 * f), (.055 * f, -.10 * f), (.055 * f, .10 * f), (-.055 * f, .10 * f)], .008, 2), FRONT, back - .05 * f - .003, back - .05 * f).moved(t=(0, 0, top - .55 * f)))
    else:
        out.append(plate("FORK ARM", "body", arm, SIDE, -.07 * f, .07 * f))
    out.append(rbox("FORK BAR", "body", (.09 * f, 2 * half + .24, .13 * f), (back, 0, low + .05 * f), .010, n))
    for s in (1, -1):
        P = [(back - .02, low + .20 * f), (back + .03, low + .20 * f), (back + .035, low + .045), (back + L, low + .012), (back + L, low), (back + .01, low), (back - .02, low + .03)]
        out.append(plate("FORK TINE", "steel", P, SIDE, s * half - .055, s * half + .055, .004 if v.close else 0))
        if v.near:
            out.append(rbox("TINE HOLDER", "chassis", (.13 * f, .15, .17 * f), (back - .005, s * half, low + .06 * f), .010, 1))
    if v.near:                                                         # the chain that keeps the load from sliding off
        P = [(back + .06 * f, .05, top - .75 * f), (back + .10, .06, top - .95 * f), (back + .08, .05, top - 1.2 * f)]
        out.append(tube("FORK CHAIN", "galv", P, .009, v.pick(8, 4, 3), spline=v.pick(5, 2, 0)))
    return out


LINKS = {"hook": hook, "winch": winch, "rotator": rotator}
TOOLS = {"clamshell": clamshell, "grab": grab, "fork": fork}
