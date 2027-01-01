"""The shapes of what stands between bed and load (task 0889d; drawn, no Blender scene): ``draw(piece, level, colour)`` -> ``kit.Part`` list.

A piece's own zero is the middle of its underside, x along the bed, y to the left. Its numbers (``heavy_supports.Piece.size``), metres:

    cross, along   long, high, wide, wood (the mat under it)
    stool          high (with the timber on top), d (its side), top "timber" / "rubber", sx, sy (how its top slopes), lean (its top stands so far to the left), tube
    tower          high, tonnes (its size), top, sx, sy
    saddle, cradle r (the tube's radius), up (the tube's middle above its foot), long, wide, top, wood
    trestle        high, wide, long
    stairs         high (up to the bed)

Round 2: ``body`` = what it is made of, ``top`` = the layer under the load (``heavy_materials``), stool ``dx`` (its other side), ``head`` (the side of its top), ``cap`` (how thick the layer
is), beam ``web`` and ``fl`` (a rolled one), cradle ``pad`` (half a pad), saddle and cradle ``base`` (their frame's height, low on a beam)."""
from __future__ import annotations

import math
import random

import numpy as np

from . import heavy_materials as M, kit
from .heavy_parts._kit import bolts, slab
from .heavy_supports import TOWERS, WOOD, Piece
from .kit import FRONT, SIDE, TOP, circle, part, rbox, revolve, tube

COLOURS = {"blue": "support_blue", "yellow": "support_yellow", "grey": "support_grey", "red": "support_red"}
WOODS = ("timber", "timber_dark", "timber_pale")
LOGS = {"hard": WOODS, "blocks": WOODS, "soft": ("timber_new", "timber_new_pale", "timber_pale"), "mats": ("bongossi", "bongossi", "bongossi_dark")}
METALS = {"bare": "support_bare", "galv": "support_galv"}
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
    if M.body_of(p) not in M.METAL:
        out = _logs(rng, M.body_of(p), L, w, wood, wood + h)
        return [*out, *([rbox("TIMBER", "timber", (L, w, wood), (0, 0, wood / 2), 0, 0)] if not _near() else [_wood(rng, (L / 2 - .01, w, wood), (q * L / 4, 0, wood / 2)) for q in (1, -1)])]
    out = _i_beam("LOAD BEAM", mat, L, h, w, wood, ribs, s.get("web", M.WEB), s.get("fl", M.FLANGE))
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


def _logs(rng, body, L, W, z0, z1) -> list:
    """A solid beam ``L`` long along x: timbers side by side and on each other with rods through them, or one of concrete."""
    high = z1 - z0
    if body == "concrete":
        out = [rbox("CONCRETE BLOCK", "support_concrete", (L, W, high), (0, 0, z0 + high / 2), .02, 2)]
        return out + ([tube("LIFTING LOOP", "steel", [(q * (L / 2 - .02), -.06, z1 - .14), (q * (L / 2 + .035), -.05, z1 - .10), (q * (L / 2 + .035), .05, z1 - .10), (q * (L / 2 - .02), .06, z1 - .14)], .008, 6) for q in (1, -1)]
                      if _near() and L > 1 else [])
    woods = LOGS[body]
    if not _near():
        return [rbox("TIMBER", woods[0], (L, W, high), (0, 0, z0 + high / 2), 0, 0)]
    n, m = max(1, round(W / .27)), max(1, round(high / .30))
    out = []
    for i in range(n):
        for k in range(m):
            out.append(_wood(rng, (L + rng.uniform(-.03, .0), W / n - .005, high / m - .003), (rng.uniform(-.012, .012), (i + .5) * W / n - W / 2, z0 + (k + .5) * high / m), mat=rng.choice(woods)))
    for x in _even(max(.3, L - .5), 1.5):                              # rods through all of them, a plate at both ends
        for q in (1, -1):
            for k in range(m):
                out.append(rbox("TIE PLATE", "steel", (.09, .008, .09), (x, q * (W / 2 + .003), z0 + (k + .5) * high / m), .001, 0))
                out.append(revolve("TIE NUT", "steel", [(0, 0), (.02, 0), (.02, .018), (0, .018)], 6, "y", 30).moved(np.diag([1.0, q, 1.0]), (x, q * (W / 2 + .006), z0 + (k + .5) * high / m)))
    return out


def _stack(rng, body, dx, dy, z0, z1) -> list:
    """A stack from ``z0`` to ``z1``: timbers crosswise, mats, an open crib of blocks, concrete blocks or rubber between steel sheets."""
    high = z1 - z0
    if high < .004:
        return []
    mid = z0 + high / 2
    if not _near():
        return [rbox("TIMBER", {"concrete": "support_concrete", "rubber": "pad_rubber"}.get(body, LOGS.get(body, WOODS)[0]), (dx, dy, high), (0, 0, mid), 0, 0)]
    out = []
    if body == "concrete":
        n = max(1, math.ceil(high / .62 - .15))
        for k in range(n):
            t = high / n
            j = (rng.uniform(-.01, .01), rng.uniform(-.01, .01))
            out.append(rbox("CONCRETE BLOCK", "support_concrete", (dx, dy, t - .003), (*j, z0 + (k + .5) * t), min(.022, t / 5), 2))
            if t > .25:
                for q in (1, -1):                                     # the pockets it is lifted by
                    out.append(rbox("BLOCK POCKET", "load_inside", (.004, .13, .07), (j[0] + q * (dx / 2 + .0004), j[1], z0 + (k + .72) * t), 0, 0))
        return out
    if body == "rubber":
        n = max(1, round(high / .10))
        t = high / n
        for k in range(n):
            out.append(rbox("RUBBER BLOCK", "pad_rubber", (dx, dy, t - (.006 if k < n - 1 else 0)), (0, 0, z0 + k * t + (t - (.006 if k < n - 1 else 0)) / 2), .008, 2))
            if k < n - 1:
                out.append(rbox("STEEL SHEET", "steel", (dx - .02, dy - .02, .006), (0, 0, z0 + (k + 1) * t - .003), 0, 0))
        return out
    woods = LOGS[body]
    thick = {"hard": .15, "soft": .15, "mats": .12, "blocks": .16}[body]
    n = max(1, round(high / thick))
    t = high / n
    for k in range(n):
        along = k % 2 == 0
        a, b = (dx, dy) if along else (dy, dx)                         # a = the way this layer's timbers lie
        if body == "blocks" and n > 1:
            w = min(.18, b * .36)
            m = 2 if b < .85 else 3
            seats = [(q / (m - 1) - .5) * (b - w) for q in range(m)]
        else:
            m = max(2, round(b / (.27 if body == "mats" else .18)))
            w = b / m - .005
            seats = [(q + .5) * b / m - b / 2 for q in range(m)]
        for c in seats:
            long, slip = a + (rng.uniform(.02, .10) if body == "blocks" else rng.uniform(-.02, .02)), rng.uniform(-.015, .015)
            size, at = ((long, w, t - .002), (slip, c, z0 + (k + .5) * t)) if along else ((w, long, t - .002), (c, slip, z0 + (k + .5) * t))
            out.append(_wood(rng, size, at, mat=rng.choice(woods)))
        if body == "mats":                                             # the heads of the rods through a mat
            for e in (1, -1):
                for q in (1, -1):
                    P = (e * a * .32, q * (b / 2 - .001))
                    out.append(rbox("TIE PLATE", "steel", (.07, .008, .07) if along else (.008, .07, .07), (*P, z0 + (k + .5) * t) if along else (P[1], P[0], z0 + (k + .5) * t), .001, 0))
    return out


def _pack(rng, d, z0, z1, top, sx=0.0, sy=0.0, dy=None, cap=None, body=None) -> list:
    """What the load lies on from ``z0`` up to ``z1`` (at its middle): timbers crosswise in layers, the uppermost one cut to the load's slope, or a layer of something else on them.
    ``body`` = what stands under the layer in their place."""
    dy = d if dy is None else dy
    high, out = z1 - z0, []
    drop = abs(sx) * d / 2 + abs(sy) * dy / 2                         # the wedge's thin end
    if top == "none":
        got, last = [], (.02 if body is None else min(.12, high)) + drop
    else:
        last = (cap or {"timber": .045, "rubber": .045, "plywood": .054, "felt": .014}[top]) + drop
    last = min(high, last)
    mats = {"rubber": "pad_rubber", "felt": "pad_felt"}
    if not _near():
        got = [rbox("TIMBER", mats.get(top, "timber"), (d, dy, high), (0, 0, (z0 + z1) / 2), 0, 0)]
    else:
        if body is None:
            n = max(0, round((high - last) / .085))
            out = _crossed(rng, d, dy, z0, z1 - last, n)
        else:
            out = _stack(rng, body, d, dy, z0, z1 - last)
        mid = z1 - last / 2
        if top in ("rubber", "felt"):
            got = [rbox("LOAD PAD", mats[top], (d * .94, dy * .94, last), (0, 0, mid), min(.004, last / 4), 1)]
        elif top == "plywood":                                        # sheets of 18 mm, light and dark plies at their edges
            n = max(1, round((last - drop) / .018))
            t = (last - drop) / n
            got = [rbox("PLYWOOD", "pad_ply" if k % 2 else "pad_ply_dark", (d, dy, t), (0, 0, z1 - last + drop + (k + .5) * t), 0, 0) for k in range(n)]
            got[0] = rbox("PLYWOOD", "pad_ply_dark", (d, dy, t + drop), (0, 0, z1 - last + (t + drop) / 2), 0, 0)
        elif top == "none":
            m = "steel" if body is None else {"concrete": "support_concrete", "rubber": "pad_rubber"}.get(body) or LOGS[body][0]
            got = [rbox("TOP PLATE", m, (d, dy, last), (0, 0, mid), .003, 1)]
        else:
            got = [_wood(rng, (d + .02, dy / 2 - .006, last), (0, s * dy / 4, mid)) for s in (1, -1)]
    if sx or sy:                                                      # its upper face follows the load
        for g in got:
            V = g.V.copy()
            if top == "plywood" and _near():
                up = V[:, 2] > z1 - last + drop / 2                    # all sheets slope, a wedge under them
            else:
                up = V[:, 2] > z1 - min(.02, last * .5) if _near() else V[:, 2] > z1 - 1e-4
            V[up, 2] = np.maximum(z0 + .004, V[up, 2] + sx * V[up, 0] + sy * V[up, 1])
            g.V = V
    return out + got


def _crossed(rng, d, dy, z0, z1, n) -> list:
    out = []
    for k in range(n):
        t = (z1 - z0) / n
        a, b = (d, dy) if k % 2 else (dy, d)
        for q in range(3):
            w = b / 3
            at, size = (q - 1) * w, (a + rng.uniform(-.02, .05), w - .008, t - .002)
            c = (rng.uniform(-.015, .015), at, z0 + (k + .5) * t)
            out.append(_wood(rng, size if k % 2 else (size[1], size[0], size[2]), c if k % 2 else (c[1], c[0], c[2])))
    return out


def _stool(p, mat, rng) -> list:
    s = p.size
    H, d, lean = s["high"], s["d"], s.get("lean", 0.0)
    sx, sy = s.get("sx", 0.0), s.get("sy", 0.0)
    dx, (hx, hy), top, cap, body = s.get("dx", d), M.head(p), M.top_of(p), s.get("cap"), M.body_of(p)
    drop = abs(sx) * hx / 2 + abs(sy) * hy / 2
    if body not in M.METAL:                                           # a stack from the bottom up
        if not s.get("head"):
            return _pack(rng, dx, 0.0, H, top, sx, sy, dy=d, cap=cap, body=body)
        t_ = min(H, (cap or M.TOPS[top].thick) + drop + .02)
        return [*_stack(rng, body, dx, d, 0.0, H - t_), *_pack(rng, hx, H - t_, H, top, sx, sy, dy=hy, cap=cap)]
    wood = min(H, max(.06, min(.17, .4 * H)) + drop) if top in ("timber", "rubber") and not cap else min(H, (cap or M.TOPS[top].thick) + (.02 if top == "none" else .0) + drop)
    z = H - wood
    if z < .16:                                                       # timber alone
        return _sheared(_pack(rng, max(dx, hx) + .04, 0.0, H, top, sx, sy, dy=max(d, hy) + .04, cap=cap), H, lean)
    out = []
    f = .022
    foot, b = d + .12, d - .06
    fx, bx = dx + .12, dx - .06
    if not _near():
        out = [rbox("STOOL", mat, (bx, b, z), (0, 0, z / 2), 0, 0)]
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
        out = [slab("STOOL FOOT", mat, kit.rect(-fx / 2, -foot / 2, fx / 2, foot / 2, .02, 1), TOP, 0, f, .003), slab("STOOL TOP", mat, kit.rect(-hx / 2, -hy / 2, hx / 2, hy / 2, .02, 1), TOP, z - f, z, .003)]
        for q in (1, -1):                                             # two flanges and two webs set in from their edges
            out.append(rbox("STOOL FLANGE", mat, (bx, t, z - 2 * f), (0, q * (b / 2 - t / 2), z / 2), .002, 1))
            o = [(-b / 2 + t, f), (b / 2 - t, f), (b / 2 - t, z - f), (-b / 2 + t, z - f)]
            holes = [circle(0, z / 2, .055, 14)] if z > .5 else []
            out.append(slab("STOOL WEB", mat, o, FRONT, q * (bx / 2 - .07) - t / 2, q * (bx / 2 - .07) + t / 2, 0, [[(y, h) for y, h in c] for c in holes]))
        for h in np.arange(.55, z - .25, .6):
            for q in (1, -1):
                out.append(rbox("STOOL RIB", mat, (.055, b - 2 * t, .012), (q * (bx / 2 - .035), 0, h), 0, 0))
        for q in (1, -1):
            for e in (1, -1):
                out.append(slab("STOOL GUSSET", mat, [(q * (b / 2 - .001), f), (q * foot / 2 * .97, f), (q * foot / 2 * .97, f + .015), (q * (b / 2 - .001), f + .11)], SIDE, e * bx * .34 - .006, e * bx * .34 + .006))
    if _near():
        out.append(bolts("STOOL BOLTS", [(i * fx * .42, j * foot * .42, f) for i in (1, -1) for j in (1, -1)], "z", .012, .016))
        if z > .5:
            out.append(rbox("STOOL PLATE", "load_white", (.17, .003, .08), (0, -(b / 2 + .0015), min(z * .72, 1.3)), 0, 0))
    return _sheared([*out, *_pack(rng, hx, z, H, top, sx, sy, dy=hy, cap=cap)], H, lean)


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
    wide = s.get("head") or sq * .7
    wood = max(.06, s.get("cap") or 0) + (abs(s.get("sx", 0)) + abs(s.get("sy", 0))) * wide / 2
    room = H - base - head - wood
    n = max(1, int(room / one))
    if room < one:                                                    # too low for one barrel: a short one
        one = max(.05, room)
    base += room - n * one                                            # what is left over goes into the foot
    r = sq * .085
    post = "support_tread"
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
    return [*out, *_pack(rng, wide, H - wood, H, M.top_of(p), s.get("sx", 0), s.get("sy", 0), cap=s.get("cap"))]


def _arc_low(r, up, half):
    """How high the tube's underside is ``half`` beside its middle."""
    return up - math.sqrt(max(0.0, r * r - half * half))


def _base(p, mat, rng, h) -> list:
    """The frame under a saddle: two beams across on the bed's cross beams, tied together."""
    s, wood = p.size, p.size.get("wood", WOOD)
    L, W = s["long"], s["wide"]
    out, a = [], max(.09, L / 2 - .15)
    if M.body_of(p) not in M.METAL:
        return [*_layers(rng, M.body_of(p), L, W, wood, wood + h), *_mat(rng, L, W, wood)]
    if h < .16:                                                       # hardly any room: a plate on the mat
        return [rbox("SADDLE FOOT", mat, (L, W, h), (0, 0, wood + h / 2), .004, 1), *_mat(rng, L, W, wood)]
    ribs = [(k + .5) / max(2, round(W / .9)) * W - W / 2 for k in range(max(2, round(W / .9)))]
    for q in (1, -1):
        out += [g.moved(TURN, (q * a, 0, 0)) for g in _i_beam("SADDLE BEAM", mat, W, h, min(.26, 1.7 * a), wood, ribs)]
        n = max(1, round(W / 2.4))
        for k in range(n):
            out.append(_wood(rng, (min(.28, 1.9 * a), W / n - .012, wood), (q * a, (k + .5) * W / n - W / 2, wood / 2)))
    for y in _even(W * .8, 1.6):
        out.append(rbox("SADDLE TIE", mat, (2 * a - .02, .10, h * .55), (0, y, wood + h / 2), .004, 0))
    return out


def _mat(rng, L, W, wood) -> list:
    if wood < .004:
        return []
    n = max(1, round(W / 2.4)) if _near() else 1
    return [_wood(rng, (L, W / n - .012, wood), (0, (k + .5) * W / n - W / 2, wood / 2)) for k in range(n)]


def _layers(rng, body, L, W, z0, z1) -> list:
    """The foot of a saddle that is no steel: timbers across the bed, or one block."""
    if body == "concrete" or not _near():
        return [rbox("CONCRETE BLOCK" if body == "concrete" else "TIMBER", "support_concrete" if body == "concrete" else LOGS[body][0], (L, W, z1 - z0), (0, 0, (z0 + z1) / 2), .015 if _near() else 0, 1)]
    n, m = max(2, round(L / .28)), max(1, round((z1 - z0) / .24))
    return [_wood(rng, (L / n - .006, W + rng.uniform(-.03, .03), (z1 - z0) / m - .003), ((i + .5) * L / n - L / 2, 0, z0 + (k + .5) * (z1 - z0) / m), mat=rng.choice(LOGS[body])) for i in range(n) for k in range(m)]


def _solid(rng, name, body, outline, L) -> list:
    """A cut-out drawn across the bed, ``L`` thick: laid of timbers, or one block."""
    if body == "concrete" or not _near():
        return [slab(name, "support_concrete" if body == "concrete" else LOGS[body][0], outline, FRONT, -L / 2, L / 2, .006 if _near() else 0, sides=2)]
    n = max(2, round(L / .24))
    return [slab(name, rng.choice(LOGS[body]), outline, FRONT, -L / 2 + i * L / n + .003, -L / 2 + (i + 1) * L / n - .003, .004, sides=2) for i in range(n)]


def _lining(top, rng) -> str:
    return {"rubber": "pad_rubber", "felt": "pad_felt", "plywood": "pad_ply", "none": "steel"}.get(top) or rng.choice(WOODS)


def _even(long, step) -> list:
    n = max(2, round(long / step) + 1)
    return [long * (k / (n - 1) - .5) for k in range(n)]


def _saddle(p, mat, rng) -> list:
    s = p.size
    r, up, L, W, wood = s["r"], s["up"], s["long"], s["wide"], s.get("wood", WOOD)
    h, lining = s.get("base", .38), .07 if M.top_of(p) != "none" else .004
    z0 = wood + h
    solid = M.body_of(p) not in M.METAL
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
    if solid:
        top_ = [(y, z) for y, z in arc if z > z0 + .004]
        if len(top_) == len(arc):
            out += _solid(rng, "TIMBER SADDLE", M.body_of(p), out_, L)
    for x in xs if not solid and min(z for _y, z in arc) > z0 + .004 else ():
        holes = [circle(y, z0 + .42 * (up - math.sqrt(R * R - y * y) - z0), min(.16, .16 * (up - math.sqrt(R * R - y * y) - z0) + .04), 16) for y in ys if abs(y) > .2] if _near() else ()
        out.append(slab("SADDLE PLATE", mat, out_, FRONT, x - .012, x + .012, .003 if _near() else 0, holes, 2))
    path = [(-L / 2, y, z) for y, z in arc]
    nrm = [(0, y, z - up) for y, z in arc]
    if not solid:
        out.append(_strip("SADDLE BED", mat, path, nrm, L, -.02, 0.0))
    m = max(3, round(2 * a * r / .34)) if _near() else 1
    for k in range(m):
        t = np.linspace(-a + 2 * a * k / m + .004 / r, -a + 2 * a * (k + 1) / m - .004 / r, 3 if _near() else 8)
        q = [(-L / 2 + .02, (r + lining) * math.sin(u), up - (r + lining) * math.cos(u)) for u in t]
        out.append(_strip("SADDLE LINING", _lining(M.top_of(p), rng), q, [(0, y, z - up) for _x, y, z in q], L - .04, -lining, 0.0))
    if _near() and not solid and L > 1.0 and h > .3:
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
    h = s.get("base", .38)
    z0, body = wood + h, M.body_of(p)
    solid = body not in M.METAL
    out = _base(p, mat, rng, h)
    a, pad = math.radians(48), .06
    for e in (1, -1):
        n = np.array([0, e * math.sin(a), -math.cos(a)])             # from the tube's middle to where it lies
        t = np.array([0, e * math.cos(a), math.sin(a)])
        c = np.array([0, 0, up]) + n * r
        q = s.get("pad") or min(.55, .55 * r + .08)
        R = np.stack([[1, 0, 0], t, np.cross([1, 0, 0], t)], 1)
        face = lambda k: n * k                                       # noqa: E731
        out.append(rbox("CRADLE PAD", _lining(M.top_of(p), rng), (L - min(.06, .1 * L), 2 * q, pad), (0, 0, 0), .006, 1).moved(R, c + face(pad / 2)))
        out.append(rbox("CRADLE PLATE", mat if not solid else "steel", (L, 2 * q + .04, .022), (0, 0, 0), .003, 1).moved(R, c + face(pad + .011)))
        lo, hi = c + face(pad + .022) - t * q, c + face(pad + .022) + t * q
        lo[2] = max(lo[2], z0 + .02)
        P = [(lo[1], z0), (hi[1], z0), (hi[1], hi[2]), (lo[1], lo[2])]
        P = [(y, max(z, z0)) for y, z in P]
        if solid:
            out += _solid(rng, "TIMBER WEDGE", body, P, L)
            continue
        out.append(rbox("CRADLE FOOT", mat, (L, abs(hi[1] - lo[1]), .016), (0, (hi[1] + lo[1]) / 2, z0 + .006), .002, 0))
        for x in ((-L / 2 + min(.15, .2 * L), 0.0, L / 2 - min(.15, .2 * L)) if _near() else (0.0,)):
            out.append(slab("CRADLE ARM", mat, P, FRONT, x - .012, x + .012, .003 if _near() else 0, sides=2))
    return out


def _trestle(p, mat, rng) -> list:
    s = p.size
    H, W, L = s["high"], s["wide"], s["long"]
    top = .10
    z = H - top
    body = M.body_of(p)
    y_mat = mat if body in M.METAL else LOGS[body][0]
    if body not in M.METAL and _near():
        return _wooden_trestle(rng, body, H, W, L, M.top_of(p))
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


def _wooden_trestle(rng, body, H, W, L, top) -> list:
    b, cap = .20, .20
    woods = LOGS[body]
    last = {"none": 0.0}.get(top, .03)
    out = [_wood(rng, (L + .2, b, cap), (0, q * (W / 2 - b / 2), k), mat=rng.choice(woods)) for q in (1, -1) for k in (cap / 2, H - cap / 2 - last)]
    if last:
        out.append(rbox("LOAD PAD", _lining(top, rng), (L + .1, W, last), (0, 0, H - last / 2), .004, 1))
    a, c = L / 2 - b / 2, W / 2 - b / 2
    for q in (1, -1):
        for e in (1, -1):
            out.append(_wood(rng, (b, b, H - 2 * cap - last), (q * a, e * c, (H - last) / 2), mat=rng.choice(woods)))
    z0, z1 = cap + .05, H - cap - last - .05
    if z1 - z0 > .3:
        for e in (1, -1):                                             # boards crosswise on the outside
            for s in (1, -1):
                y = e * (W / 2 + .025 + (.045 if s < 0 else 0))
                n = np.array([z1 - z0, -s * 2 * a]) / math.hypot(z1 - z0, 2 * a) * .07
                P = [(-a + n[0] * 1, (z0 if s > 0 else z1) + n[1]), (a + n[0], (z1 if s > 0 else z0) + n[1]), (a - n[0], (z1 if s > 0 else z0) - n[1]), (-a - n[0], (z0 if s > 0 else z1) - n[1])]
                out.append(slab("TIMBER BRACE", rng.choice(woods), P, SIDE, y - .02, y + .02, .002, sides=2))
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
        out.append(rbox("STAIR TREAD", "support_tread", (.25, wide - .014, .03), ((k + .5) * run, 0, H - (k + 1) * rise + rise * .5), .003, 0))
    return out


_DRAWN = {"cross": lambda *a: [q.moved(TURN) for q in _beam(*a)], "along": _beam, "stool": _stool, "tower": _tower, "saddle": _saddle, "cradle": _cradle, "trestle": _trestle, "stairs": _stairs}
PIECES = tuple(_DRAWN)


def draw(p: Piece, level: str = "near", colour: str = "blue") -> list:
    """The parts of one piece. Two of the same numbers are the same shape."""
    seed = "".join(f"{k}{v}" for k, v in sorted(p.size.items()))
    with kit.at_level(level):
        mat = METALS.get(M.body_of(p), COLOURS["yellow" if p.kind == "trestle" and colour == "blue" else colour])
        return [q for q in _DRAWN[p.kind](p, mat, random.Random(p.kind + seed)) if len(q.T)]


def arrays(parts) -> tuple:
    """(numbers of one mesh as ``blender.vehicles._mesh`` takes them, lamp names)."""
    from .bake import _arrays
    return _arrays(parts, kit.Model(parts), {})
