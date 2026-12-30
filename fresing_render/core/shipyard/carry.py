"""What carries her (task 0900a): keel blocks, bilge blocks, bunks, posts with pads and slings, each set under the hull it finds. No kind of its own.

``at`` = (x, y, z): where her own zero stands in the frame that is drawn in; ``z0`` = what the blocks stand on there."""
from __future__ import annotations

import math

import numpy as np

from . import kit as S
from .spec import YardError, rotation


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
    if len(zs) < 5 or max(zs) - min(zs) > .6 * max(lx, ly):
        return False
    room = min(zs) - z0
    if room < least or room > max(1.9, 1.6 * ly):                                     # no room, or a tower under her flare
        return False
    h = max(.1, math.floor((room - cap) / .05) * .05)
    key = b.piece(f"{name} {lx:.2f}x{ly:.2f}x{h:.2f} {mats[0]}", lambda: S.block_stack(lx, ly, h, mats))
    b.put(key, (x, y, z0), 0, node)
    b.add(S.capped("CAP", boat, (x, y), lx * .97, ly * .97, f, z0 + h), node=node)
    b.holds += [(round(x - at[0] + u, 4), round(y - at[1] + v, 4)) for u in (-lx * .485, 0, lx * .485) for v in (-ly * .485, 0, ly * .485)]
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
            got = stack(b, boat, at, x + at[0], K.y + s * y + at[1], z0, lx, ly, node, mats, name="BILGE BLOCK")
            n += got
            if got and not S.light():                                             # it stands between two steel guides and is pulled in under her by a screw
                b.put(b.piece(f"bilge slide {lx:.2f} {ly:.2f}", lambda: [*(S.bar("SLIDE GUIDE", "rust", (q * (lx / 2 + .06), -ly / 2 - .25, .05), (q * (lx / 2 + .06), ly / 2 + .95, .05), .06, .10) for q in (1, -1)),
                                                                         S.box("SCREW PLATE", "rust", (lx + .24, .05, .26), (0, ly / 2 + .93, .13)), S.box("SCREW GUSSET", "rust", (.03, .20, .16), (.16, ly / 2 + 1.03, .08)), S.box("SCREW GUSSET", "rust", (.03, .20, .16), (-.16, ly / 2 + 1.03, .08)),
                                                                         S.rod("PULL SCREW", "steel", (0, ly / 2 - .02, .15), (0, ly / 2 + 1.10, .15), .022, 10), S.box("SCREW NUT", "steel", (.08, .05, .08), (0, ly / 2 + .98, .15), .01), S.rod("SCREW BAR", "steel", (-.18, ly / 2 + 1.08, .15), (.18, ly / 2 + 1.08, .15), .012, 8)]),
                      (x + at[0], K.y + s * y + at[1], z0), 0 if s > 0 else 180, node)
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
          S.rod("STAND SCREW", "steel", head + (0, 0, .02), head + (0, 0, .13), .021, 12) if not S.light() else [], S.rod("CHAIN TIE", mat, feet[1] + (head - feet[1]) * (.30 / max(.31, head[2] - z0)), feet[2] + (head - feet[2]) * (.30 / max(.31, head[2] - z0)), .012, 8), [S.box("STAND FOOT", mat, (.11, .11, .012), f + (0, 0, .006)) for f in feet], S.rod("STAND SLEEVE", mat, head - (0, 0, .10), head + (0, 0, .10), .058, 14), node=node)
    t = .30 / max(.31, head[2] - z0)
    return float(x), float((feet[1] + (head - feet[1]) * t)[1])


def chain(b, a, e, low, node):
    """A chain from the tab on one stand to the tab on the other: links one sees at both ends, a plain run on the ground between."""
    a, e = np.asarray(a, float), np.asarray(e, float)
    s = np.sign(e[1] - a[1])
    P = [a, a + (0, s * .10, (low - a[2]) * .55), a + (0, s * .24, low - a[2]), e + (0, -s * .24, low - e[2]), e + (0, -s * .10, (low - e[2]) * .55), e]
    b.add(S.tube("STAND CHAIN", "galvanised", P, .007 if not S.light() else .011, 5), node=node)
    for q, d in ((a, s), (e, -s)):
        b.add(S.box("CHAIN TAB", "galvanised", (.010, .08, .05), q + (0, -d * .02, .02)), node=node)
        if not S.light():
            for k in range(5):                                                      # links, each a quarter turn on
                c = q + (np.array((0, d * .10, (low - q[2]) * .55))) * (k + .5) / 5
                t = np.array((0, d * .10, (low - q[2]) * .55))
                t /= np.linalg.norm(t)
                w = np.array((1.0, 0, 0)) if k % 2 else np.cross(t, (1, 0, 0))
                b.add(S.tube("CHAIN LINK", "galvanised", [c + t * .025 * math.cos(v) + w * .014 * math.sin(v) for v in np.linspace(0, 2 * math.pi, 9)[:-1]], .0045, 5, closed=True), node=node)


def stands(b, boat, at, z0, step, node="body", mat="blue"):
    """Pairs of stands tied by a chain under her; -> how many."""
    a, e = boat.x0 + .13 * boat.length + at[0], boat.x1 - .24 * boat.length + at[0]
    n = 0
    for x in spread(a, e, step):
        got = [stand(b, boat, at, x, s, z0, node, mat) for s in (1, -1)]
        n += sum(g is not None for g in got)
        if all(got):
            (x0, y0), (_x, y1) = got
            chain(b, (x0, y0 - .02, z0 + .30), (x0, y1 + .02, z0 + .30), z0 + .035, node)
    return n


def bunks(b, boat, at, z0, x0, x1, node="body", mat="alu", w=.14, y=None, beams=()):
    """Two (a catamaran: four) carpeted runners along her with their feet on ``z0``; ``beams`` = where the cross beams are that carry the feet."""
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
        b.holds += [(round(float(x - at[0]), 4), round(float(yy + v), 4)) for x in xs for v in (-w / 2, 0, w / 2)]
        line = np.array(P)
        stand_ = [v for v in beams if line[0, 0] + .03 < v < line[-1, 0] - .03]
        for p in [np.array([v, np.interp(v, line[:, 0], line[:, 1]), np.interp(v, line[:, 0], line[:, 2])]) for v in stand_] or (P[0] + (P[-1] - P[0]) * .12, P[-1] - (P[-1] - P[0]) * .12):
            foot = np.array([p[0], p[1], z0])
            if p[2] - .06 - z0 > .06:
                b.add(S.bar("BUNK POST", mat, foot, p + nrm * .05, .07, .07, up=(1, 0, 0)), S.box("BUNK FOOT", mat, (.18, .16, .012), foot + (0, 0, .006)), node=node)
                if not S.light():                                                   # two ears with a tilt bolt hold the runner, two clamps the beam
                    e = p + nrm * .085
                    b.add([S.box("BUNK EAR", "galvanised", (.09, .012, .13), e + (0, d * .042, -.02)) for d in (1, -1)], S.rod("TILT BOLT", "steel", e - (0, .062, 0), e + (0, .062, 0), .010, 8),
                          S.hexes("FOOT BOLT", [foot + (u, v, .012) for u in (-.07, .07) for v in (-.06, .06)], r=.011, h=.012, mat="galvanised"), node=node)
        out += 1
    return out


def around(way, out):
    """The same way, ``out`` further from the middle: a strap lies on her, not half in her."""
    P = np.asarray(way, float)
    d = np.diff(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.stack([d[:, 1], -d[:, 0]], 1)                                           # starboard down and round to port: out is to the right
    n = np.vstack([n[:1], n[:-1] + n[1:], n[-1:]])
    k = np.linalg.norm(n, axis=1, keepdims=True)
    k[1:-1] = k[1:-1] ** 2 / 2                                                     # mitred
    return P + n / np.maximum(k, .5) * out


def sling_way(boat, x, half, top_z, w):
    """[(y, z)] of a sling ``w`` wide round her at x, in her own numbers: its edges and its middle all stay outside her."""
    top = [(-half, top_z), (half, top_z)]
    S_ = [boat.section(q) for q in (x - w / 2, x, x + w / 2)]
    if not all(S_):
        raise YardError("A sling hangs beside the boat.")
    return boat.girth(x, top, points=[p for s in S_ for p in s])


def slings(b, boat, at, xs, top_z, half, node="body", w=.15, mat="sling"):
    """Slings round her at the places ``xs`` from (x, ± half, top_z); a sleeve where one bends round her edge."""
    half = max(half, boat.beam / 2 + .06)
    for x in xs:
        way = sling_way(boat, x - at[0], half, top_z - at[2], w * 1.35)
        way = [way[0]] + [q for k, q in enumerate(way[1:-1], 1) if math.dist(q, way[k - 1]) > .012] + [way[-1]]
        line = lambda out: [(x, y + at[1], z + at[2]) for y, z in around(way, out)]               # noqa: E731, B023
        P = line(.010)
        b.add(S.strap(P, w, .012, mat=mat), node=node)
        b.holds += [(round(float(x - at[0]), 4), round(float(y), 4)) for y, _z in way[1:-1]]
        out = np.array(line(.019))
        for q in sorted({1, len(P) - 2}):
            if len(P) > 3:
                b.add(S.strap(_stretch(out, q, .24), w * 1.3, .014, mat="sling_pad"), node=node)


def _stretch(P, q, far):
    """The piece of the way ``P`` that reaches ``far`` to both sides of its point ``q``."""
    out = [P[q]]
    for step in (-1, 1):
        left, k, side = far, q, []
        while left > 1e-6 and 0 <= k + step < len(P):
            d = P[k + step] - P[k]
            n = np.linalg.norm(d)
            side.append(P[k] + d * min(1.0, left / max(n, 1e-9)))
            left -= n
            k += step
        out = side[::-1] + out if step < 0 else out + side
    return out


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
            b.holds += [(round(float(got[0][0] + u), 4), round(float(got[0][1] + v), 4)) for u in (-pad / 2, 0, pad / 2) for v in (-pad * .4, 0, pad * .4)]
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
