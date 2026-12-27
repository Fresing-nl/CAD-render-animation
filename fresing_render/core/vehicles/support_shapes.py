"""The shapes of what stands between bed and load (task 0889d; drawn, no Blender scene): ``draw(piece, level, colour)`` -> ``kit.Part`` list.

A piece's own zero is the middle of its underside, x along the bed, y to the left. Its numbers (``heavy_supports.Piece.size``), metres:

    cross, along   long, high, wide, wood (the mat under it)
    stool          high (with the timber on top), d (its side), top "timber" / "rubber", sx, sy (how its top slopes), lean (its top stands so far to the left), tube
    tower          high, tonnes (its size), top, sx, sy
    saddle, cradle r (the tube's radius), up (the tube's middle above its foot), long, wide, top, wood
    trestle        high, wide, long
    stairs         high (up to the bed)"""
from __future__ import annotations

import math
import random

import numpy as np

from . import kit
from .heavy_parts._kit import bolts, slab
from .heavy_supports import TOWERS, WOOD, Piece
from .kit import FRONT, SIDE, TOP, circle, part, rbox, revolve, tube

COLOURS = {"blue": "support_blue", "yellow": "support_yellow", "grey": "support_grey", "red": "support_red"}
WOODS = ("timber", "timber_dark", "timber_pale")
TURN = np.array([[0., -1, 0], [1, 0, 0], [0, 0, 1]])                   # a thing drawn along x turned across the bed


def _near() -> bool:
    return kit.LEVEL[0] != "light"


def _i_beam(name, mat, L, h, w, z, ribs, web=.018, fl=.028) -> list:
    """An I-beam along x, its underside at ``z``, ``ribs`` = the places of the plates in its web."""
    if not _near():
        return [rbox(name, mat, (L, w, fl), (0, 0, z + fl / 2), 0, 0), rbox(name, mat, (L, w, fl), (0, 0, z + h - fl / 2), 0, 0), rbox(name, mat, (L, web * 2, h - 2 * fl), (0, 0, z + h / 2), 0, 0)]
    r = .02
    o = [(-w / 2, 0), (w / 2, 0), (w / 2, fl), (web / 2 + r, fl), (web / 2 + r * .3, fl + r * .3), (web / 2, fl + r), (web / 2, h - fl - r), (web / 2 + r * .3, h - fl - r * .3), (web / 2 + r, h - fl),
         (w / 2, h - fl), (w / 2, h), (-w / 2, h), (-w / 2, h - fl), (-web / 2 - r, h - fl), (-web / 2 - r * .3, h - fl - r * .3), (-web / 2, h - fl - r), (-web / 2, fl + r), (-web / 2 - r * .3, fl + r * .3),
         (-web / 2 - r, fl), (-w / 2, fl)]
    out = [slab(name, mat, [(y, z + q) for y, q in o], FRONT, -L / 2, L / 2, .003, sides=2)]
    a = (w - web) / 2 - .008
    for x in ribs:
        for s in (1, -1):
            y0 = s * web / 2
            P = [(y0, z + fl + .03), (y0 + s * .03, z + fl), (y0 + s * a, z + fl), (y0 + s * a, z + h - fl), (y0 + s * .03, z + h - fl), (y0, z + h - fl - .03)]
            out.append(slab("BEAM RIB", mat, P, FRONT, x - .008, x + .008))
    return out


def _wood(rng, size, at, name="TIMBER", mat=None):
    return rbox(name, mat or rng.choice(WOODS), size, at, .006, 1)


def _beam(p, mat, rng) -> list:
    s, wood = p.size, p.size.get("wood", WOOD)
    L, h, w = s["long"], s["high"], s["wide"]
    n = max(2, round(L / .9))
    ribs = [(k + .5) / n * L - L / 2 for k in range(n)]
    out = _i_beam("LOAD BEAM", mat, L, h, w, wood, ribs)
    if not _near():
        return [*out, rbox("TIMBER", "timber", (L, w, wood), (0, 0, wood / 2), 0, 0)]
    m = max(1, round(L / 2.4))
    for k in range(m):                                                # the mat: planks end to end
        l_ = L / m
        out.append(_wood(rng, (l_ - .012, w + rng.uniform(.0, .05), wood), ((k + .5) * l_ - L / 2, rng.uniform(-.01, .01), wood / 2)))
    for e in (1, -1):                                                 # end plates with a hole to lift it by, its number
        o = [(-w / 2 + .01, wood + .03), (w / 2 - .01, wood + .03), (w / 2 - .01, wood + h - .03), (-w / 2 + .01, wood + h - .03)]
        out.append(slab("END PLATE", mat, o, FRONT, e * (L / 2 - .002), e * (L / 2 + .012), .003, [circle(0, wood + h * .55, .038, 14)]))
        for q in (-1, 1):
            out.append(slab("LIFTING EYE", mat, [(e * (L / 2 - .50) - .07, wood + h), (e * (L / 2 - .50) + .07, wood + h), (e * (L / 2 - .50) + .05, wood + h + .05), (e * (L / 2 - .50) - .05, wood + h + .05)], SIDE,
                            q * w * .36 - .008, q * w * .36 + .008))
    out.append(rbox("NUMBER PLATE", "load_white", (.30, .003, .11), (L / 2 - .9, -.0105, wood + h * .55), .001, 0))
    return out


def _pack(rng, d, z0, z1, top, sx=0.0, sy=0.0) -> list:
    """What the load lies on from ``z0`` up to ``z1`` (at its middle): timbers crosswise in layers, the uppermost one cut to the load's slope, or a rubber pad on them."""
    high, out = z1 - z0, []
    drop = (abs(sx) + abs(sy)) * d / 2                                # the wedge's thin end
    if not _near():
        got = [rbox("TIMBER", "timber", (d, d, high), (0, 0, (z0 + z1) / 2), 0, 0)]
    else:
        last = min(high, .045 + drop)
        body = high - last
        n = max(0, round(body / .085))
        for k in range(n):
            t = body / n
            for q in range(3):
                w = d / 3
                at, size = (q - 1) * w, (d + rng.uniform(-.02, .05), w - .008, t - .002)
                c = (rng.uniform(-.015, .015), at, z0 + (k + .5) * t)
                out.append(_wood(rng, size if k % 2 else (size[1], size[0], size[2]), c if k % 2 else (c[1], c[0], c[2])))
        got = [rbox("LOAD PAD", "pad_rubber", (d * .94, d * .94, last), (0, 0, z1 - last / 2), .004, 1)] if top == "rubber" else \
            [_wood(rng, (d + .02, d / 2 - .006, last), (0, s * d / 4, z1 - last / 2)) for s in (1, -1)]
    if sx or sy:                                                      # its upper face follows the load
        for g in got:
            V = g.V.copy()
            up = V[:, 2] > z1 - .02 if _near() else V[:, 2] > z1 - 1e-4
            V[up, 2] = np.maximum(z0 + .004, V[up, 2] + sx * V[up, 0] + sy * V[up, 1])
            g.V = V
    return out + got


def _stool(p, mat, rng) -> list:
    s = p.size
    H, d, lean = s["high"], s["d"], s.get("lean", 0.0)
    sx, sy = s.get("sx", 0.0), s.get("sy", 0.0)
    drop = (abs(sx) + abs(sy)) * d / 2
    wood = min(H, max(.06, min(.17, .4 * H)) + drop)
    z = H - wood
    if z < .16:                                                       # timber alone
        return _sheared(_pack(rng, d + .04, 0.0, H, s.get("top", "timber"), sx, sy), H, lean)
    out = []
    f = .022
    foot, b = d + .12, d - .06
    if not _near():
        out = [rbox("STOOL", mat, (b, b, z), (0, 0, z / 2), 0, 0)]
    elif s.get("tube"):
        r = b / 2
        out = [slab("STOOL FOOT", mat, circle(0, 0, foot / 2 * 1.08, 24), TOP, 0, f, .003), slab("STOOL TOP", mat, circle(0, 0, foot / 2 * 1.08, 24), TOP, z - f, z, .003),
               revolve("STOOL TUBE", mat, [(r, f), (r, z - f)], 28, "z", 40)]
        out[-1] = _outwards(out[-1])
        for k in range(8):
            a = k * math.pi / 4
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            for lo, up in ((f, 1), (z - f, -1)):
                out.append(slab("STOOL GUSSET", mat, [(r - .004, lo), (foot / 2 * 1.02, lo), (foot / 2 * 1.02, lo + up * .02), (r - .004, lo + up * .13)], SIDE, -.006, .006).moved(R))
    else:
        t = .018
        out = [slab("STOOL FOOT", mat, kit.rect(-foot / 2, -foot / 2, foot / 2, foot / 2, .02, 1), TOP, 0, f, .003), slab("STOOL TOP", mat, kit.rect(-d / 2, -d / 2, d / 2, d / 2, .02, 1), TOP, z - f, z, .003)]
        for q in (1, -1):                                             # two flanges and two webs set in from their edges
            out.append(rbox("STOOL FLANGE", mat, (b, t, z - 2 * f), (0, q * (b / 2 - t / 2), z / 2), .002, 1))
            o = [(-b / 2 + t, f), (b / 2 - t, f), (b / 2 - t, z - f), (-b / 2 + t, z - f)]
            holes = [circle(0, z / 2, .055, 14)] if z > .5 else []
            out.append(slab("STOOL WEB", mat, o, FRONT, q * (b / 2 - .07) - t / 2, q * (b / 2 - .07) + t / 2, 0, [[(y, h) for y, h in c] for c in holes]))
        for h in np.arange(.55, z - .25, .6):
            for q in (1, -1):
                out.append(rbox("STOOL RIB", mat, (.055, b - 2 * t, .012), (q * (b / 2 - .035), 0, h), 0, 0))
        for q in (1, -1):
            for e in (1, -1):
                out.append(slab("STOOL GUSSET", mat, [(q * (b / 2 - .001), f), (q * foot / 2 * .97, f), (q * foot / 2 * .97, f + .015), (q * (b / 2 - .001), f + .11)], SIDE, e * b * .34 - .006, e * b * .34 + .006))
    if _near():
        out.append(bolts("STOOL BOLTS", [(i * foot * .42, j * foot * .42, f) for i in (1, -1) for j in (1, -1)], "z", .012, .016))
        if z > .5:
            out.append(rbox("STOOL PLATE", "load_white", (.17, .003, .08), (0, -(b / 2 + .0015), min(z * .72, 1.3)), 0, 0))
    return _sheared([*out, *_pack(rng, d, z, H, s.get("top", "timber"), sx, sy)], H, lean)


def _outwards(q):
    """A shell whose faces look away from its axis (z)."""
    c = q.V[q.T].mean(1)
    n = np.cross(q.V[q.T[:, 1]] - q.V[q.T[:, 0]], q.V[q.T[:, 2]] - q.V[q.T[:, 0]])
    if (c[:, :2] * n[:, :2]).sum() < 0:
        q.T, q.N = q.T[:, ::-1], -q.N
    return q


def _sheared(parts, H, lean) -> list:
    if lean:
        for q in parts:
            V, N = q.V.copy(), q.N.copy()
            V[:, 1] += V[:, 2] / H * lean
            N[:, 2] -= N[:, 1] * lean / H
            q.V, q.N = V, N / np.linalg.norm(N, axis=1, keepdims=True)
    return parts


def _tower(p, mat, rng) -> list:
    s = p.size
    H = s["high"]
    _t, foot, (sq, one), _most = next(q for q in TOWERS if q[0] == s.get("tonnes", 127))
    base, head = .22, .16
    wood = .06 + (abs(s.get("sx", 0)) + abs(s.get("sy", 0))) * .3
    room = H - base - head - wood
    n = max(1, int(room / one))
    base += room - n * one                                            # what is left over goes into the foot
    r = sq * .085
    post = "tread"
    out = [rbox("TOWER FOOT", "support_grey", (foot[0], .20, base - .02), (0, q * (foot[1] / 2 - .10), base / 2 + .01), .012, 1) for q in (1, -1)]
    out += [rbox("TOWER FOOT", "support_grey", (.18, foot[1] - .4, base - .06), (q * (foot[0] / 2 - .12), 0, base / 2 + .01), .008, 1) for q in (1, -1)]
    out.append(rbox("TIMBER", "timber", (foot[0] + .06, foot[1] + .06, .02), (0, 0, .01), .004, 0))
    out.append(rbox("TOWER PLATE", "support_grey", (sq + .10, sq + .10, .05), (0, 0, base - .025), .004, 1))
    if not _near():
        out.append(rbox("TOWER", mat, (sq, sq, n * one), (0, 0, base + n * one / 2), 0, 0))
    else:
        for q in (1, -1):                                             # the jacks in the foot's corners
            for e in (1, -1):
                out.append(revolve("TOWER JACK", "support_red", [(0, .02), (.075, .02), (.075, base + .10), (.045, base + .12), (0, base + .12)], 14, "z", 30).moved(t=(q * (foot[0] / 2 - .14), e * (sq / 2 + .11), 0)))
        a = sq / 2 - r
        one_ = []
        for q in (1, -1):
            for e in (1, -1):
                one_.append(revolve("BARREL POST", post, [(0, .012), (r, .012), (r, one - .012), (0, one - .012)], 12, "z", 30).moved(t=(q * a, e * a, 0)))
        o = kit.rect(-sq / 2, -sq / 2, sq / 2, sq / 2, .03, 1)
        hole = kit.rect(-sq * .26, -sq * .26, sq * .26, sq * .26, .03, 1)
        one_ += [slab("BARREL PLATE", mat, o, TOP, z, z + .024, .003, [hole]) for z in (0.0, one - .024)]
        k = r * .42
        for q in (1, -1):
            for u, v in (((-a, q * a), (a, q * a)), ((q * a, -a), (q * a, a))):
                for z0, z1 in ((.04, one - .04), (one - .04, .04)):
                    one_.append(tube("BARREL BRACE", mat, [(*u, z0), (*v, z1)], k, 6))
        for i in range(n):
            out += [q.moved(t=(0, 0, base + i * one)) for q in one_]
    top = base + n * one
    out += [rbox("TOWER HEAD", mat, (sq * .9, sq * .9, .04), (0, 0, top + .02), .004, 1), revolve("TOWER HEAD BALL", "steel", [(0, top + .04), (sq * .22, top + .04), (sq * .26, top + head - .05), (0, top + head - .05)], 20, "z", 30),
            rbox("TOWER HEAD PLATE", mat, (sq * .8, sq * .8, .05), (0, 0, top + head - .025), .006, 1)]
    return [*out, *_pack(rng, sq * .7, H - wood, H, s.get("top", "timber"), s.get("sx", 0), s.get("sy", 0))]


def _arc_low(r, up, half):
    """How high the tube's underside is ``half`` beside its middle."""
    return up - math.sqrt(max(0.0, r * r - half * half))


def _base(p, mat, rng, h) -> list:
    """The frame under a saddle: two beams across on the bed's cross beams, tied together."""
    s, wood = p.size, p.size.get("wood", WOOD)
    L, W = s["long"], s["wide"]
    out, a = [], L / 2 - .15
    ribs = [(k + .5) / max(2, round(W / .9)) * W - W / 2 for k in range(max(2, round(W / .9)))]
    for q in (1, -1):
        out += [g.moved(TURN, (q * a, 0, 0)) for g in _i_beam("SADDLE BEAM", mat, W, h, .26, wood, ribs)]
        n = max(1, round(W / 2.4))
        for k in range(n):
            out.append(_wood(rng, (.28, W / n - .012, wood), (q * a, (k + .5) * W / n - W / 2, wood / 2)))
    for y in _even(W * .8, 1.6):
        out.append(rbox("SADDLE TIE", mat, (2 * a - .02, .10, h * .55), (0, y, wood + h / 2), .004, 0))
    return out


def _even(long, step) -> list:
    n = max(2, round(long / step) + 1)
    return [long * (k / (n - 1) - .5) for k in range(n)]


def _saddle(p, mat, rng) -> list:
    s = p.size
    r, up, L, W, wood = s["r"], s["up"], s["long"], s["wide"], s.get("wood", WOOD)
    h, lining = .38, .07
    z0 = wood + h
    out = _base(p, mat, rng, h)
    half = min(W / 2 - .04, r * math.sin(math.radians(57)), r * .985)
    R = r + lining + .02                                              # the plates' own hollow
    a = math.asin(min(.99, half / R))
    n = 22 if _near() else 8
    arc = [(R * math.sin(t), up - R * math.cos(t)) for t in np.linspace(-a, a, n)]
    foot = min(half + .05, W / 2)
    out_ = [(-foot, z0), (foot, z0), *reversed(arc)]
    ys = [y for y in _even(1.55 * half, 1.1) if up - math.sqrt(R * R - y * y) - z0 > .75]
    xs = (-L / 2 + .15, 0.0, L / 2 - .15) if _near() else (-L / 2 + .15, L / 2 - .15)
    for x in xs:
        holes = [circle(y, z0 + .42 * (up - math.sqrt(R * R - y * y) - z0), min(.16, .16 * (up - math.sqrt(R * R - y * y) - z0) + .04), 16) for y in ys if abs(y) > .2] if _near() else ()
        out.append(slab("SADDLE PLATE", mat, out_, FRONT, x - .012, x + .012, .003 if _near() else 0, holes, 2))
    path = [(-L / 2, y, z) for y, z in arc]
    nrm = [(0, y, z - up) for y, z in arc]
    out.append(_strip("SADDLE BED", mat, path, nrm, L, -.02, 0.0))
    m = max(3, round(2 * a * r / .34)) if _near() else 1
    soft = s.get("top", "timber") == "rubber"
    for k in range(m):
        t = np.linspace(-a + 2 * a * k / m + .004 / r, -a + 2 * a * (k + 1) / m - .004 / r, 3 if _near() else 8)
        q = [(-L / 2 + .02, (r + lining) * math.sin(u), up - (r + lining) * math.cos(u)) for u in t]
        out.append(_strip("SADDLE LINING", "pad_rubber" if soft else rng.choice(WOODS), q, [(0, y, z - up) for _x, y, z in q], L - .04, -lining, 0.0))
    if _near():
        for e in (1, -1):                                             # stiffeners up the outside
            for x in (-L / 4 + .04, L / 4 - .04):
                y = e * (half - .03)
                out.append(rbox("SADDLE RIB", mat, (L / 2 - .19, .016, max(.05, _arc_low(R, up, abs(y)) - z0 - .02)), (x, y, (z0 + _arc_low(R, up, abs(y)) - .02) / 2), 0, 0))
        out.append(rbox("SADDLE NUMBER", "load_white", (.003, .34, .16), (L / 2 - .15 + .0138, 0, z0 + max(.1, .5 * (up - R - z0))), 0, 0) if up - R - z0 > .24 else
                   rbox("SADDLE NUMBER", "load_white", (.003, .30, .10), (L / 2 - .15 + .13 + .0016, W / 2 - .5, wood + h / 2), 0, 0))
    return out


def _strip(name, mat, path, nrm, L, lo, hi):
    """A bent plate: ``path`` across the bed, ``L`` long along it, from ``lo`` to ``hi`` along ``nrm`` (away from the tube's middle)."""
    P, N = np.asarray(path, float), np.asarray(nrm, float)
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    k = len(P)
    a, b = P + N * lo, P + N * hi
    e = np.array([L, 0, 0])
    V = np.concatenate([a, b, a + e, b + e])
    i = np.arange(k - 1)
    quads = [(i, i + 1, i + 1 + 2 * k, i + 2 * k), (i + k, i + 3 * k, i + 1 + 3 * k, i + 1 + k), (i, i + k, i + 1 + k, i + 1), (i + 2 * k, i + 1 + 2 * k, i + 1 + 3 * k, i + 3 * k)]
    T = [np.stack(t, 1) for q in quads for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    for j in (0, k - 1):
        q = (j, j + 2 * k, j + 3 * k, j + k)
        T.append(np.array([(q[0], q[1], q[2]), (q[0], q[2], q[3])]) if j == 0 else np.array([(q[2], q[1], q[0]), (q[3], q[2], q[0])]))
    T = np.concatenate(T)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), c).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, 30)


def _cradle(p, mat, rng) -> list:
    """Two arms that lean out, a timber or rubber pad on each: a tube of any size lies between them."""
    s = p.size
    r, up, L, W, wood = s["r"], s["up"], s["long"], s["wide"], s.get("wood", WOOD)
    h, z0 = .38, wood + .38
    out = _base(p, mat, rng, h)
    a, pad = math.radians(48), .06
    for e in (1, -1):
        n = np.array([0, e * math.sin(a), -math.cos(a)])             # from the tube's middle to where it lies
        t = np.array([0, e * math.cos(a), math.sin(a)])
        c = np.array([0, 0, up]) + n * r
        q = min(.55, .55 * r + .08)
        R = np.stack([[1, 0, 0], t, np.cross([1, 0, 0], t)], 1)
        face = lambda k: n * k                                       # noqa: E731
        out.append(rbox("CRADLE PAD", "pad_rubber" if s.get("top") == "rubber" else rng.choice(WOODS), (L - .06, 2 * q, pad), (0, 0, 0), .006, 1).moved(R, c + face(pad / 2)))
        out.append(rbox("CRADLE PLATE", mat, (L, 2 * q + .04, .022), (0, 0, 0), .003, 1).moved(R, c + face(pad + .011)))
        lo, hi = c + face(pad + .022) - t * q, c + face(pad + .022) + t * q
        lo[2] = max(lo[2], z0 + .02)
        P = [(lo[1], z0), (hi[1], z0), (hi[1], hi[2]), (lo[1], lo[2])]
        P = [(y, max(z, z0)) for y, z in P]
        for x in ((-L / 2 + .15, 0.0, L / 2 - .15) if _near() else (0.0,)):
            out.append(slab("CRADLE ARM", mat, P, FRONT, x - .012, x + .012, .003 if _near() else 0, sides=2))
    return out


def _trestle(p, mat, rng) -> list:
    s = p.size
    H, W, L = s["high"], s["wide"], s["long"]
    top = .10
    z = H - top
    y_mat = "support_yellow"
    out = [_wood(rng, (L + .1, W / 2 - .006, top), (0, q * W / 4, H - top / 2)) for q in (1, -1)]
    if not _near():
        return [*out, rbox("STAND", y_mat, (L, W, z), (0, 0, z / 2), 0, 0)]
    b = .12
    out += [rbox("STAND FOOT", y_mat, (L + .2, W, .04), (0, 0, .02), .004, 1), rbox("STAND HEAD", y_mat, (L, W, .05), (0, 0, z - .025), .004, 1)]
    a, c = L / 2 - b / 2 - .02, W / 2 - b / 2 - .02
    for q in (1, -1):
        for e in (1, -1):
            out.append(rbox("STAND LEG", y_mat, (b, b, z - .09), (q * a, e * c, z / 2 - .005), .008, 1))
    for q in (1, -1):
        for lo, hi in ((.10, z - .12), (z - .12, .10)):
            out.append(tube("STAND BRACE", y_mat, [(-a, q * c, lo), (a, q * c, hi)], .024, 6))
        if c > .3:
            out.append(tube("STAND BRACE", y_mat, [(q * a, -c, .10), (q * a, c, z - .12)], .024, 6))
    return out


def _stairs(p, mat, rng) -> list:
    """Steps that hang on the bed's side, climbing along it; x = 0 is the top end, it goes down to the front."""
    H, wide = p.size["high"], .70
    n = max(3, round((H - .12) / .23))
    rise, run = (H - .12) / n, .25
    out, m = [], "support_yellow"
    ends = (np.array([0, 0, H]), np.array([n * run, 0, .12]))
    for q in (1, -1):
        y = q * wide / 2
        out.append(slab("STAIR STRINGER", m, [(-.12, H + .0), (.05, H), (n * run + .10, .12 + rise * .3), (n * run + .10, .12 - .04), (n * run - .06, .12 - .04), (-.12, H - .20)], SIDE, y - .006, y + .006))
        rail = [(x + .02, y, z + 1.0) for x, _y, z in ends]
        if _near() or q == 1:
            out.append(tube("STAIR RAIL", m, rail, .021, 8))
            out.append(tube("STAIR RAIL", m, [(x, y_, z - .5) for x, y_, z in rail], .017, 6))
            for f in (.02, .5, .98):
                b = ends[0] * (1 - f) + ends[1] * f
                out.append(tube("STAIR POST", m, [(b[0] + .02, y, b[2] - .05), (b[0] + .02, y, b[2] + 1.0)], .02, 8))
    for k in range(n):
        out.append(rbox("STAIR TREAD", "tread", (.25, wide - .014, .03), ((k + .5) * run, 0, H - (k + 1) * rise + rise * .5), .003, 0))
    return out


_DRAWN = {"cross": lambda *a: [q.moved(TURN) for q in _beam(*a)], "along": _beam, "stool": _stool, "tower": _tower, "saddle": _saddle, "cradle": _cradle, "trestle": _trestle, "stairs": _stairs}
PIECES = tuple(_DRAWN)


def draw(p: Piece, level: str = "near", colour: str = "blue") -> list:
    """The parts of one piece. Two of the same numbers are the same shape."""
    seed = "".join(f"{k}{v}" for k, v in sorted(p.size.items()))
    with kit.at_level(level):
        return [q for q in _DRAWN[p.kind](p, COLOURS[colour], random.Random(p.kind + seed)) if len(q.T)]


def arrays(parts) -> tuple:
    """(numbers of one mesh as ``blender.vehicles._mesh`` takes them, lamp names)."""
    from .bake import _arrays
    return _arrays(parts, kit.Model(parts), {})
