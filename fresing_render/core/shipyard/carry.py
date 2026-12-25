"""What carries her (task 0900a): keel blocks, bilge blocks, bunks, posts with pads and slings, each set under the hull it finds. No kind of its own.

``at`` = (x, y, z): where her own zero stands in the frame that is drawn in; ``z0`` = what the blocks stand on there."""
from __future__ import annotations

import math

import numpy as np

from . import kit as S
from .spec import rotation


def over(boat, at):
    """(x, y in the frame) -> the height of her underside there, or None."""
    def f(x, y):
        z = boat.height(x - at[0], y - at[1])
        return None if z is None else z + at[2]
    return f


def spread(a, b, step, least=2):
    n = max(least, int(round((b - a) / step)) + 1)
    return np.linspace(a, b, n)


def stack(b, boat, at, x, y, z0, lx, ly, node="body", mats=("precast", "old_timber"), cap=.16, least=.25, name="KEEL BLOCK"):
    """One block with a cap that fits her; False when she is not over it or there is no room for one."""
    f = over(boat, at)
    zs = [h for u in (-lx / 2, 0, lx / 2) for v in (-ly / 2, 0, ly / 2) if (h := f(x + u, y + v)) is not None]
    if len(zs) < 5 or max(zs) - min(zs) > 1.1 * max(lx, ly):
        return False
    room = min(zs) - z0
    if room < least or room > max(1.9, 1.6 * ly):                                     # no room, or a tower under her flare
        return False
    h = max(.1, math.floor((room - cap) / .05) * .05)
    key = b.piece(f"{name} {lx:.2f}x{ly:.2f}x{h:.2f} {mats[0]}", lambda: S.block_stack(lx, ly, h, mats))
    b.put(key, (x, y, z0), 0, node)
    b.add(S.capped("CAP", boat, (x, y), lx * .97, ly * .97, f, z0 + h), node=node)
    return True


def keel_blocks(b, boat, at, z0, step, lx, ly, node="body", mats=("precast", "old_timber"), ends=.35):
    """A row under every keel; -> how many."""
    n = 0
    for k in boat.keel:
        e = min(ends * lx + lx / 2, k.length / 3)
        for x in spread(k.x0 + e, k.x1 - e, step):
            for f in (1, .7, .5, .35):                                              # a fin or a sharp keel takes smaller ones
                if stack(b, boat, at, x + at[0], k.y + at[1], z0, lx * max(f, .6), ly * f, node, mats, cap=.16 if f > .6 else .08, least=.25 if f > .6 else .12):
                    n += 1
                    break
    return n


def bilge_blocks(b, boat, at, z0, step, lx, ly, node="body", mats=("precast", "old_timber"), share=.72):
    """Rows of blocks left and right, where her bottom is still nearly flat – else where it can be wedged; -> how many."""
    n, K = 0, boat.keel[0]
    a, e = max(K.x0, boat.x0 + .16 * boat.length), min(K.x1, boat.x1 - .2 * boat.length)
    if e - a < step:
        a, e = boat.mid - .22 * boat.length, boat.mid + .22 * boat.length
    sides = (1, -1) if len(boat.keel) == 1 else ()
    for x in spread(a, e, step):
        w = boat.flat(x)
        y = max(w * share, ly) if w > ly * 1.3 else .30 * boat.beam
        for s in sides:
            n += stack(b, boat, at, x + at[0], K.y + s * y + at[1], z0, lx, ly, node, mats, name="BILGE BLOCK")
    return n


def pad_post(foot, point, normal, mat="blue", pad=.3, r=.032, screw=True):
    """A post from its foot up to her side with a pad that lies flat on her. All in the frame."""
    foot, p, n = (np.asarray(q, float) for q in (foot, point, normal))
    out, t = [], .045
    a = p + n * (t + .05)
    k = -n
    u = np.array([1.0, 0, 0]) - k[0] * k
    u /= np.linalg.norm(u)
    R = np.stack([u, np.cross(k, u), k], 1)
    out += [S.rbox("PAD", "carpet", (pad, pad, t), (0, 0, 0), .012, 1).moved(R, p + n * t / 2), S.box("PAD PLATE", "old_timber", (pad * 1.04, pad * 1.04, .03)).moved(R, p + n * (t + .015)),
            S.rod("PAD NECK", "steel", p + n * (t + .02), a + n * .05, r * .7, 10)]
    up = a + n * .05
    m = foot + (up - foot) * (.62 if screw else 1.0)
    out.append(S.rod("POST", mat, foot, m, r * 1.35, 12))
    if screw:
        out += [S.rod("SCREW", "steel", m, up, r * .72, 10), S.disc("SCREW NUT", mat, m, r * 1.9, .045, "z", 8), S.rod("SCREW HANDLE", "steel", m + (-.13, 0, .02), m + (.13, 0, .02), .009, 6)]
    return out


def stand(b, boat, at, x, side, z0, node="body", mat="blue", spread_=.0):
    """A loose three-legged stand with a pad under her bilge. -> its foot (x, y) or None."""
    got = boat.pad(x - at[0], side)
    if got is None:
        return None
    p, n = got[0] + at, got[1]
    high = p[2] - z0
    if high < .3:
        return None
    y = p[1] + side * min(.55, .12 + high * .16)
    head = np.array([p[0], y, z0 + max(.24, high * .42)])
    b.add(pad_post(head, p, n, mat, .30 if high > .9 else .24), node=node)
    k = min(.52, max(.30, high * .34))
    feet = [head * (1, 1, 0) + (math.cos(a) * k, side * math.sin(a) * k, z0) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    b.add([S.rod("STAND LEG", mat, head + (0, 0, .05), f + (0, 0, .02), .021, 10) for f in feet], [S.rod("STAND TIE", mat, (feet[i] + head) / 2, (feet[i - 1] + head) / 2, .010, 6) for i in range(3)],
          [S.box("STAND FOOT", mat, (.11, .11, .012), f + (0, 0, .006)) for f in feet], S.rod("STAND SLEEVE", mat, head - (0, 0, .10), head + (0, 0, .10), .058, 14), node=node)
    return float(x), float(y)


def stands(b, boat, at, z0, step, node="body", mat="blue"):
    """Pairs of stands tied by a chain under her; -> how many."""
    a, e = boat.x0 + .13 * boat.length + at[0], boat.x1 - .24 * boat.length + at[0]
    n = 0
    for x in spread(a, e, step):
        got = [stand(b, boat, at, x, s, z0, node, mat) for s in (1, -1)]
        n += sum(g is not None for g in got)
        if all(got):
            (x0, y0), (_x, y1) = got
            b.add(S.tube("STAND CHAIN", "galvanised", [(x0, y0 + (y1 - y0) * t, z0 + .20 - .13 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)], .011, 5), node=node)
    return n


def bunks(b, boat, at, z0, x0, x1, node="body", mat="alu", w=.14, y=None):
    """Two (a catamaran: four) carpeted runners along her with their feet on ``z0`` at x0 and x1."""
    out, half = 0, boat.beam / 2 if len(boat.keel) == 1 else abs(boat.keel[0].y) * .5
    for i in range(2 * len(boat.keel)):
        s, k = (1, -1)[i % 2], boat.keel[i // 2]
        best = None
        for f in ((y,) if y else (.42, .36, .30, .24, .18, .12)):
            yy = k.y + s * f * half
            H = [boat.low(x - at[0], yy) for x in np.linspace(x0, x1, 9)]
            if any(h is None or h[1][2] > -.55 for h in H):
                continue
            best = yy, H
            break
        if best is None:
            continue
        yy, H = best
        xs, zs = np.linspace(x0, x1, 9), np.array([h[0] for h in H])
        keep = np.abs(zs - zs[4]) < .10 * boat.beam
        xs, zs = xs[keep], zs[keep]
        nrm = np.mean([h[1] for h, q in zip(H, keep) if q], 0)
        nrm = np.array([0, nrm[1], nrm[2]]) / np.linalg.norm(nrm[1:])
        P = [np.array([x, yy + at[1], z + at[2]]) + nrm * .052 for x, z in zip(xs, zs)]
        sec = [(-.05, -w / 2), (.05, -w / 2), (.05, w / 2), (-.05, w / 2)]
        b.add(S.K.bar("BUNK", "carpet", P, S.rounded(sec, .02, 2), up=-nrm), node=node)
        for p in (P[0] + (P[-1] - P[0]) * .12, P[-1] - (P[-1] - P[0]) * .12):
            foot = np.array([p[0], p[1], z0])
            if p[2] - .06 - z0 > .06:
                b.add(S.bar("BUNK POST", mat, foot, p + nrm * .05, .07, .07, up=(1, 0, 0)), S.box("BUNK FOOT", mat, (.18, .16, .012), foot + (0, 0, .006)), node=node)
        out += 1
    return out


def slings(b, boat, at, xs, top_z, half, node="body", w=.15, mat="sling"):
    """Slings round her at the places ``xs`` from (x, ± half, top_z); pads on her edges."""
    for x in xs:
        top = [(-half - at[1], top_z - at[2]), (half - at[1], top_z - at[2])]
        way = boat.girth(x - at[0], top)
        P = [(x, y + at[1], z + at[2] - (.008 if 0 < i < len(way) - 1 else 0)) for i, (y, z) in enumerate(way)]
        b.add(S.strap(P, w, .012, mat=mat), node=node)
        for q in (1, -2):
            if len(P) > 3:
                p, d = np.array(P[q]), np.array(P[q + 1]) - np.array(P[q])
                k = np.array(P[q]) - np.array(P[q - 1])
                e = k / np.linalg.norm(k), d / np.linalg.norm(d)
                b.add(S.strap([p - e[0] * .22, p, p + e[1] * .22], w * 1.5, .030, mat="sling_pad"), node=node)


def cradle_posts(b, boat, at, xs, z0, half, node="body", mat="yellow", pad=.34, r=.05):
    """Arms that stand on cross beams (their ends at ± half) and lean to her bilge; -> how many hold her."""
    n = 0
    for x in xs:
        for s in (1, -1):
            got = boat.pad(x - at[0], s)
            if got is None:
                continue
            p, nr = got[0] + at, got[1]
            y = s * min(half - r, max(abs(p[1]) + .12, abs(p[1] + nr[1] * (p[2] - z0) / max(.35, -nr[2]))))
            if p[2] - z0 < .25:
                continue
            foot = np.array([x, y, z0])
            b.add(pad_post(foot, p, nr, mat, pad, r), S.box("ARM FOOT", mat, (r * 5, r * 5, .02), foot + (0, 0, .01)), node=node)
            if p[2] - z0 > .9:
                q = foot + (p + nr * .1 - foot) * .55
                b.add(S.bar("ARM BRACE", mat, foot + (0, -s * min(.8, abs(y) * .5), .02), q, r * 1.2, r * 1.2), node=node)
            n += 1
    return n


def slope(degrees):
    """The frame of a slope that rises towards +x."""
    M = np.eye(4)
    M[:3, :3] = rotation((0, 1, 0), -degrees)
    return M
