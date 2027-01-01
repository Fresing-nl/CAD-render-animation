"""What hangs on a loader crane (tasks 0883j, 0897a): hook, rope block, grab, clamshell, pallet fork, brick clamp, timber and pipe grab, auger, basket, magnet. The pin at the boom's end is the origin, z = up; every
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
    r, t = bow(w, N.asked(w.v, "tool", "hook") in N.TURNED)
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


def brick(w):
    """A clamp for a pack of bricks: a beam, an arm at each end that a cylinder pulls in, a rail with rubber along each (1.00 m, opens to 1.40 m)."""
    v, f = w.v, N.tool_scale(w.S)
    out, z0 = whole(rotator(w)), under(w)
    L, H, x = 1.00 * f, 1.12 * f, .56 * f
    n = v.pick(3, 1, 0)
    top = z0 - .10 * f
    out.append(rbox("CLAMP BEAM", "body", (2 * x + .16 * f, .15 * f, .15 * f), (0, 0, top), .012, n))
    if v.near:
        out += [rbox("CLAMP HEAD", "chassis", (.26 * f, .22 * f, .10 * f), (0, 0, z0 - .02 * f), .012, n)]
        out += ram3(w, (-.42 * f, 0, top - .15 * f), (.46 * f, 0, top - .15 * f), .036 * f)
    for s in (1, -1):
        arm = rounded([(s * (x - .05 * f), top + .10 * f), (s * (x + .09 * f), top + .10 * f), (s * (x + .09 * f), top - H * .5), (s * (x + .03 * f), top - H), (s * (x - .03 * f), top - H), (s * (x - .05 * f), top - H * .5)][::s], .02 * f, v.pick(4, 1, 1))
        for y in (.09, -.09) if v.near else (0.0,):
            out.append(plate("CLAMP ARM", "body", arm, SIDE, y * f - .010, y * f + .010, .003 if v.close else 0))
        out.append(rbox("CLAMP RAIL", "chassis", (.05 * f, L, .12 * f), (s * (x - .02 * f), 0, top - H), .008, n))
        out.append(rbox("CLAMP RUBBER", "black", (.022, L - .02, .10 * f), (s * (x - .045 * f - .010), 0, top - H), .004, 1 if v.near else 0))
        if v.near:
            out += [tube("CLAMP GUARD", "chassis", [(s * (x + .02 * f), q * L * .44, top - H + .05 * f), (s * (x + .02 * f), q * L * .44, top - H * .55), (s * (x + .02 * f), q * .09 * f, top - H * .40)], .014, v.pick(10, 5, 4), spline=0) for q in (1, -1)]
    return out


def jaws(w, name, R, ys, wide, shut, mat="body"):
    """Two sides of bent arms about two shafts under a box, each side with its cylinder. ``ys`` = where the arms stand (one list per side), ``shut`` = how far
    they close, in degrees from hanging straight down."""
    v, f = w.v, N.tool_scale(w.S)
    out, z0 = whole(rotator(w)), under(w)
    out.append(rbox("GRAB HEAD", "chassis", (.34 * f, wide * f, .20 * f), (0, 0, z0 - .08 * f), .02, v.pick(3, 1, 0)))
    zp, n = z0 - .24 * f, v.pick(22, 10, 5)
    for s, at in zip((1, -1), ys):
        c = (s * .13 * f, zp)
        a = np.radians(np.linspace(52, -90 - shut, n))
        mid = np.array([(c[0] + s * (R * f * (.10 + .92 * math.cos(q))), c[1] - R * f * .92 + R * f * math.sin(q)) for q in a])       # the arm's middle line, from the shaft out, down and in
        mid = np.concatenate([[(c[0], c[1])], mid[1:]])
        d = np.gradient(mid, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        t = np.interp(np.linspace(0, 1, len(mid)), [0, .25, .7, 1], [.055, .062, .045, .012])[:, None] * f
        side = np.stack([-d[:, 1], d[:, 0]], 1)
        P = np.concatenate([mid + side * t, (mid - side * t)[::-1]])
        for y in at:
            out.append(plate(name, mat, P, SIDE, y * f - .016 * f - .004, y * f + .016 * f + .004, .003 if v.close else 0))
        if not v.near:
            continue
        out.append(tube("GRAB SHAFT", "steel", [(c[0], -wide * f * .5 - .02, c[1]), (c[0], wide * f * .5 + .02, c[1])], .034 * f, v.pick(24, 10, 6)))
        out += [plate("GRAB HANGER", "chassis", [(-.15 * f, z0 - .12 * f), (.15 * f, z0 - .12 * f), (.19 * f, zp - .05 * f), (-.19 * f, zp - .05 * f)], SIDE, y * wide * f * .40 - .009, y * wide * f * .40 + .009) for y in (1, -1)] if s > 0 else []
        i = len(mid) // 4
        out.append(tube("GRAB SHAFT", "steel", [(mid[i][0], min(at) * f - .02, mid[i][1]), (mid[i][0], max(at) * f + .02, mid[i][1])], .026 * f, v.pick(20, 8, 5)))
    if v.near:                                                         # one cylinder across, over the shafts, that pushes both sides together
        i = len(mid) // 4
        out += ram3(w, (-abs(mid[i][0]), 0, mid[i][1]), (abs(mid[i][0]), 0, mid[i][1]), .042 * f)
    return out


def timber(w):
    """A grab for logs: two arms on one side, three on the other, that pass each other when it shuts (0.39 m2 of wood)."""
    return jaws(w, "TIMBER ARM", .47, ((-.12, .12), (-.21, 0.0, .21)), .46, 18)


def pipe(w):
    """A grab for pipes: two round arms to a side, nearly shut round what they hold."""
    return jaws(w, "PIPE ARM", .44, ((-.20, .26), (-.26, .20)), .56, -8, "yellow_hose")


def auger(w):
    """An earth auger under its motor (0.35 m across; with an extension for a deeper hole)."""
    v, f = w.v, N.tool_scale(w.S)
    out, z0 = whole(rotator(w)), under(w)
    r, H, n = .175 * f, 1.35 * f, v.pick(28, 12, 6)
    z1 = z0 - .48 * f
    out.append(revolve("AUGER DRIVE", "chassis", [(0, z1), (.10 * f, z1), (.13 * f, z1 + .06 * f), (.13 * f, z0 - .16 * f), (.09 * f, z0 - .10 * f), (.09 * f, z0), (0, z0)], n, "z", 30))
    out.append(tube("AUGER SHAFT", "steel", [(0, 0, z1), (0, 0, z1 - H)], .034 * f, v.pick(16, 6, 4)))
    if not v.near:
        out.append(tube("AUGER", "steel", [(0, 0, z1 - .25 * f), (0, 0, z1 - H)], r * .8, 5, caps=False))
        return out
    m, turns = v.pick(20, 10, 6), 5
    a = np.linspace(0, 2 * math.pi * turns, m * turns + 1)
    z = z1 - .22 * f - (H - .28 * f) * a / a[-1]
    wide = r * np.interp(a / a[-1], [0, .04, .97, 1], [.4, 1, 1, .75])
    rim = lambda q, dz: np.stack([q * np.cos(a), q * np.sin(a), z + dz], 1)                                                # noqa: E731
    V = np.concatenate([rim(.03 * f, 0), rim(wide, 0), rim(wide, -.010), rim(.03 * f, -.010)])
    k, T = len(a), []
    for i in range(k - 1):
        for p, q in ((0, 1), (1, 2), (2, 3), (3, 0)):
            T += [(p * k + i, q * k + i, q * k + i + 1), (p * k + i, q * k + i + 1, p * k + i + 1)]
    T += [(0, 2 * k, k), (0, 3 * k, 2 * k), (k - 1, 2 * k - 1, 3 * k - 1), (k - 1, 3 * k - 1, 4 * k - 1)]
    out.append(part("AUGER FLIGHT", "steel", V, np.array(T), 30))
    out += [rbox("AUGER TOOTH", "steel", (.03 * f, .05 * f, .10 * f), (s * r * .62, 0, z1 - H - .03 * f), .004, 1) for s in (1, -1)]
    out.append(revolve("AUGER POINT", "steel", [(0, z1 - H - .10 * f), (.036 * f, z1 - H + .01), (0, z1 - H + .01)], v.pick(12, 6, 4), "z", 60))
    return out


def basket(w):
    """A basket for two people (1.40 x 0.70 m, 1.10 m high) on a bracket before the boom's end, always level."""
    v, f = w.v, N.tool_scale(w.S)
    n = v.pick(12, 6, 4)
    x0, L, W = .16 * f + .06, .70, 1.40
    z0, H = -1.20 * f, 1.10
    out = [rbox("BASKET BRACKET", "chassis", (.09 * f, .10 * f, 1.0 * f), (x0 - .06 * f, 0, z0 + .62 * f), .012, v.pick(3, 1, 0)),
           rbox("BASKET BRACKET", "chassis", (x0 + .02, .09 * f, .09 * f), (x0 / 2 - .03 * f, 0, -.10 * f), .010, v.pick(2, 1, 0)),
           rbox("BASKET FLOOR", "alu", (L, W, .035), (x0 + L / 2, 0, z0 + .018), .004, 1)]
    if v.near:                                                         # two plates hold it on the boom's pin
        out += [plate("BASKET HANGER", "chassis", rounded([(-.05 * f, .055 * f), (.05 * f, .055 * f), (.09 * f, -.14 * f), (-.09 * f, -.14 * f)], .02 * f, v.pick(5, 2, 1)), SIDE, s * (.030 + .024 * w.k) - .006, s * (.030 + .024 * w.k) + .006) for s in (1, -1)]
    for z in (H, H * .55) if v.near else (H,):
        out.append(tube("BASKET RAIL", "alu", [(x0, -W / 2, z0 + z), (x0 + L, -W / 2, z0 + z), (x0 + L, W / 2, z0 + z), (x0, W / 2, z0 + z), (x0, -W / 2 + .001, z0 + z)], .018, n))
    for x, y in [(x0 + a * L, b * W / 2) for a in (0, 1) for b in (-1, 0, 1)]:
        out.append(tube("BASKET POST", "alu", [(x, y, z0 + .02), (x, y, z0 + H)], .016, n))
    for x in (x0, x0 + L):
        out.append(rbox("BASKET BOARD", "alu", (.012, W, .15), (x, 0, z0 + .10), .003, 1))
    for s in (1, -1):
        out.append(rbox("BASKET BOARD", "alu", (L, .012, .15), (x0 + L / 2, s * W / 2, z0 + .10), .003, 1))
    out.append(rbox("BASKET SIGN", "yellow_hose", (.006, .46, .26), (x0 + L + .020, W * .24, z0 + .78), .002, 1))
    if v.near:
        out.append(rbox("BASKET CONTROL", "black", (.14, .30, .16), (x0 + L - .08, -W * .24, z0 + H + .05), .015, v.pick(3, 1, 0)))
    return out


def magnet(w):
    """A round lifting magnet on three chains in the hook (0.90 m across), its cable up one of them."""
    v, f = w.v, N.tool_scale(w.S)
    out = whole(hook(w))
    low = min(float(p.V[:, 2].min()) for p in out)
    ring = low + .07 * w.k + .02                                        # the ring lies in the hook's bend
    R, h, n = .45 * f, .24 * f, v.pick(40, 16, 8)
    top = ring - .55 * f
    out.append(revolve("MAGNET", "chassis", [(0, top - h), (R * .94, top - h), (R, top - h + .02), (R, top - h * .30), (R * .90, top - h * .22), (R * .55, top - h * .10), (R * .30, top), (0, top)] if v.near else [(0, top - h), (R, top - h), (R, top - h * .3), (R * .3, top), (0, top)], n, "z", 30))
    for q in range(3):
        a = math.radians(120 * q + 90)
        c, s = math.cos(a), math.sin(a)
        foot = (R * .72 * c, R * .72 * s, top - h * .10)
        if v.close:                                                    # links, each a quarter turn from the one before
            A, B = np.array([.02 * c, .02 * s, ring - .02]), np.array(foot)
            m = max(4, round(np.linalg.norm(B - A) / .075))
            d = (B - A) / np.linalg.norm(B - A)
            across = np.array([-s, c, 0.0])
            up = np.cross(d, across)
            for i in range(m):
                o, e = A + (B - A) * (i + .5) / m, across if i % 2 else up
                t = np.linspace(0, 2 * math.pi, 9)
                out.append(tube("MAGNET CHAIN", "galv", [tuple(o + d * .048 * math.cos(x) + e * .022 * math.sin(x)) for x in t], .007, 5))
        else:
            out.append(tube("MAGNET CHAIN", "galv", [(.02 * c, .02 * s, ring - .02), foot], .012, v.pick(6, 4, 3)))
        if v.near:
            out.append(rbox("MAGNET LUG", "chassis", (.05 * f, .05 * f, .08 * f), foot, .008, 1))
    if v.near:
        out.append(revolve("MAGNET RING", "steel", [(.030, ring - .012), (.052, ring - .012), (.052, ring + .010), (.030, ring + .010)], v.pick(20, 8, 6), "z", 40, closed=True).moved(t=(0, 0, -.02)))
        out.append(tube("MAGNET CABLE", "dark", [(R * .2, -R * .1, top + .01), (R * .35, -R * .30, top + .25 * f), (.05, -.07, ring + .02), (.03, -.05, -.06)], .011, v.pick(8, 5, 3), spline=v.pick(5, 2, 0)))
    return out


LINKS = {"hook": hook, "winch": winch, "rotator": rotator}
TOOLS = {"clamshell": clamshell, "grab": grab, "fork": fork, "brick": brick, "pipe": pipe, "auger": auger, "timber": timber, "basket": basket, "magnet": magnet}
