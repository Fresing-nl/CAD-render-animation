"""A truck's wheel (task 0883e): tyre with real tread blocks, disc wheel in six makes, hub, nuts, brake disc. Its middle at 0, the left one (outside +y).

A tread is what its axle does: ribs round it on steered and trailing axles, blocks across on driven ones, coarse blocks for sites, blocks cut fine
for winter – all pieces on the tyre's body, as deep as the grooves of a new one (14 – 22 mm). Twin wheels: the outer one's dish goes in.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import Model, Part, SIDE, circle, cross, m3, manifold, part, plate, prism, revolve, rounded, solid
from ..truck_frame import Shape
from . import _steel as S

PAINT = {"steel": "rim", "alloy": "alu", "painted": "body", "cover": "rim", "site": "dark", "old": "rim"}
LID, TREAD = "stainless", .80                                         # the covers' metal; the tread's share of the tyre's width


def turns(p: Part, count, phase=0.0, name=None) -> Part:
    """``count`` of a piece round the wheel, as one."""
    a = phase + 2 * math.pi * np.arange(count) / count
    c, s, o, i = np.cos(a), np.sin(a), 0 * a, 0 * a + 1
    R = np.stack([np.stack([c, o, -s], 1), np.stack([o, i, o], 1), np.stack([s, o, c], 1)], 1)         # x turns to z
    V = np.einsum("kij,nj->kni", R, p.V).reshape(-1, 3)
    N = np.einsum("kij,nj->kni", R, p.N).reshape(-1, 3)
    T = (p.T[None] + (np.arange(count) * len(p.V))[:, None, None]).reshape(-1, 3)
    return Part(name or p.name, p.mat, V, T, N, p.node, p.lamp, p.zone)


# --------------------------------------------------------------------------------------------- tyres
def blocks(rows, count, R, d, mat="rubber") -> Part:
    """Tread blocks: ``rows`` = [(y0, y1, share of the pitch it fills, lean in m, where it starts 0 … 1)], ``count`` round the tyre; a little
    smaller at the top."""
    out, step = [], 2 * math.pi / count
    for y0, y1, fill, lean, at in rows:
        V = []
        for r, e in ((R - d - .002, 0.0), (R, .0016)):
            half = step * fill / 2 - e / R
            for y, k in ((y0 + e, -1), (y1 - e, 1)):
                for q in (-1, 1):
                    a = step * at + q * half + k * lean / R / 2
                    V.append((r * math.cos(a), y, r * math.sin(a)))
        V = np.array(V)                                               # 0..3 below, 4..7 on top: (y0-, y0+, y1-, y1+)
        T = np.array([[4, 6, 5], [5, 6, 7], [0, 4, 1], [1, 4, 5], [2, 3, 6], [3, 7, 6], [0, 2, 4], [2, 6, 4], [1, 5, 3], [3, 5, 7]])
        c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        flip = np.einsum("ij,ij->i", c, V[T].mean(1) - V.mean(0)) < 0
        T[flip] = T[flip][:, ::-1]
        out.append(turns(part("TREAD", mat, V, T, 25), count))
    return out


def tyre(v, driven=False, coarse=False):
    """The tyre's parts. ``coarse`` = fewer corners (the inner one of a pair)."""
    R, w, bead = v.tyre_r, v.tyre_w, v.rim_r + .016
    h, b, tw = R - bead, w / 2, w * TREAD / 2
    site, winter = v.tread == "site", v.tread == "winter"
    d = .020 if site else .015
    lugs = (driven or site or winter) and (v.close or not coarse)       # (at Normal the inner tyre of a pair has ribs: it is hardly seen)
    n = v.pick(40 if not coarse else 32, 21 if not coarse else 12, 10)
    side = [(bead - .004, b * .74), (bead + .012, b * .86), (bead + .16 * h, b * .93), (bead + .24 * h, b * .965), (bead + .45 * h, b), (bead + .66 * h, b * .985), (bead + .80 * h, b * .945), (R - .085 * h - .003, b * .895)]
    if v.close and not coarse:                                        # the rim guard above the bead and the raised band the letters stand on
        side = [(bead - .004, b * .74), (bead + .010, b * .84), (bead + .020, b * .895), (bead + .030, b * .90), (bead + .038, b * .885), (bead + .20 * h, b * .945), (bead + .30 * h, b * .968), (bead + .305 * h, b * .982), (bead + .55 * h, b * 1.0), (bead + .555 * h, b * .988),
                (bead + .68 * h, b * .978), (bead + .80 * h, b * .945), (R - .085 * h - .003, b * .895)]
    if not v.near:                                                    # Traffic: bead, wall, tread
        o = [(bead, b * .80), (bead + .5 * h, b), (R, b * .82)]
        return [revolve("TYRE", "rubber", [(r, -y) for r, y in [*o, *[(r, -y) for r, y in o[::-1]]]], n, angle=42)]
    if not v.close:
        side = [(bead, b * .80), (bead + .24 * h, b * .965), (bead + .60 * h, b), (R - .085 * h - .003, b * .895)]
    base = R - d if lugs and v.near else R
    prof = [*side, (base - .004, tw + .006), (base, tw)] if lugs and v.near else [*side, (R - .012, tw + .012), (R - .003, tw + .002), (R, tw - .006)]
    if v.near and not lugs:                                           # ribs round the tyre with four grooves between them
        for y in (tw * .58, tw * .20) if v.close else (tw * .45,):
            g = .0055 if v.close else .009
            prof += [(R, y + g + .001), (R - d, y + g - .0015), (R - d, y - g + .0015), (R, y - g - .001)]
    prof = [*prof, *[(r, -y) for r, y in prof[::-1]]]
    out = [revolve("TYRE", "rubber", [(r, -y) for r, y in prof], n, angle=42)]
    if not v.near:
        return out
    if lugs:
        if site:
            rows, k = [(.30 * tw, tw + .012, .58, .020, 0.0), (-tw - .012, -.30 * tw, .58, .020, .5), (-.24 * tw, .24 * tw, .55, -.022, .25)], v.pick(24, 16, 8)
        elif winter:
            rows, k = [], v.pick(30, 15, 8)
            for y0, y1, at in ((.62, 1.02, 0.0), (.23, .57, .45), (-.18, .18, .1), (-.57, -.23, .6), (-1.02, -.62, .2)):
                q = 2 if v.close else 1                                # cut into slices
                rows += [(y0 * tw, y1 * tw, .74 / q - (.05 if q > 1 else 0), .012, at + (e - (q - 1) / 2) * .76 / q) for e in range(q)]
        else:
            rows, k = [(.56 * tw, tw + .006, .72, .014, 0.0), (.08 * tw, .50 * tw, .70, -.016, .45), (-.50 * tw, -.08 * tw, .70, .016, .45), (-tw - .006, -.56 * tw, .72, -.014, 0.0)], v.pick(36, 18, 8)
        out += blocks(rows, k, R, d)
    return out


# --------------------------------------------------------------------------------------------- the disc wheel
def barrel(rim, b, mat, n, old=False) -> Part:
    """The rim's ring with its two horns, 7 mm of steel, closed all round."""
    if old:
        out = [(rim + .018, b - .004), (rim + .016, b + .010), (rim - .004, b + .012), (rim - .012, b - .004), (rim - .030, b - .030), (rim - .034, -b + .03)]
    else:
        out = [(rim + .017, b - .004), (rim + .013, b + .004), (rim + .004, b + .003), (rim - .008, b - .012), (rim - .024, b - .040), (rim - .036, b - .075), (rim - .036, -b + .040)]
    if S.plain():
        return revolve("RIM", mat, [*out[::2], out[-1], (rim + .016, -b + .004)], n, angle=42)         # (its hidden side is left out)
    back = [(rim - .012, -b + .010), (rim + .010, -b), (rim + .016, -b + .006), (rim - .002, -b + .020), (rim - .026, -b + .046), (rim - .027, b - .08), (rim - .002, b - .020), (rim + .010, b - .006)]
    return revolve("RIM", mat, [*out, *back], n, closed=True, angle=42)


def disc(style, rim, k, b, dish, mat, n, near, close):
    """The wheel's disc with its holes -> (parts, y of the nuts' face)."""
    r1, r2, t = .196 * k, .1405 * k, .012
    if dish:                                                          # the deep side out: down a slope to the hub
        d0, d1 = b - .070, b - .168
        face = [(rim - .030, d0), (rim - .050, d0 - .008), (rim - .078, d0 - .034), (r1 + .010, d1 + .010), (r1, d1), (r2, d1)]
    else:                                                             # it bulges outwards
        d0, d1 = b - .085, b - .010
        face = [(rim - .030, d0), (rim - .045, d0 + .018), (rim - .072, d1 - .020), (r1 + .012, d1 - .004), (r1, d1), (r2, d1)]
    if style == "alloy":                                              # forged: thicker, a flat face
        t = .020
        if not dish:
            face = [(rim - .030, d0), (rim - .040, d0 + .030), (rim - .058, d1 - .010), (rim - .070, d1 - .004), (r1, d1), (r2, d1)]
    if S.plain():
        face = [face[0], face[2], face[-2], face[-1]]
    back = [(r, y - t) for r, y in face[::-1]]
    f = revolve("RIM", mat, [*face, *back], n, closed=True, angle=48)
    if near:
        rr, count = rim - .064 * (1 if k > .9 else .92), {"old": 6, "site": 8}.get(style, 10)
        M, cut = manifold(f), []
        for q in range(count):
            a = 2 * math.pi * (q + .5) / count
            c, s = math.cos(a), math.sin(a)
            if style in ("old", "site"):
                e = .030 if style == "site" else .070
                o = rounded([(rr - .028, -e * .7), (rr + .018, -e), (rr + .018, e), (rr - .028, e * .7)], .016, 3 if close else 2) @ np.array([[c, s], [-s, c]])
            elif style == "alloy":
                u = np.linspace(0, 2 * math.pi, 14 if close else 6, endpoint=False)
                o = np.stack([rr + .019 * k * np.cos(u), .030 * k * np.sin(u)], 1) @ np.array([[c, s], [-s, c]])
            else:
                o = circle(rr * c, rr * s, .023 * k, 14 if close else 6)
            cut.append(prism(cross(o), SIDE, -.3, .3))
        f = solid("RIM", mat, M - m3.Manifold.batch_boolean(cut, m3.OpType.Add), 36)
    return [f], d1


def nut_ring(k, y, mat, close, caps) -> list:
    """Ten nuts on their studs; ``caps`` = tall bright ones."""
    count, r = (10 if k > .7 else 8), .1675 * k
    if not close:
        a = np.arange(6) * math.pi / 3                                # six sides and the end
        h = np.stack([r + .018 * k * np.cos(a), 0 * a, .018 * k * np.sin(a)], 1)
        T = [(i, i + 6, (i + 1) % 6 + 6) for i in range(6)] + [(i, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)] + [(6, 6 + i + 1, 6 + i) for i in range(1, 5)]
        p = part("WHEEL NUTS", mat, np.r_[h + [0, y, 0], h + [0, y + .034, 0]], np.array(T)[:, ::-1], 30)
        return [turns(p, count, math.pi / count)]
    if caps:
        p = S.turned("NUT CAP", "chrome", [(.019, 0), (.0185, .040), (.016, .046), (0, .048)], (r, y, 0), (r, y + 1, 0), 6, 40)
        return [turns(p, count, math.pi / count)]
    stud = S.turned("WHEEL STUD", "steel", [(.0105, .022), (.0105, .040), (.0085, .042), (0, .042)], (r, y, 0), (r, y + 1, 0), 8)
    return [turns(S.bolts("WHEEL NUTS", mat, [(r, y, 0)], (0, 1, 0), .032 * k, .026), count, math.pi / count), turns(stud, count, math.pi / count)]


def pointers(k, y) -> list:
    """Yellow pointers on the nuts, two and two at each other: a nut that turns shows."""
    count, r = (10 if k > .7 else 8), .1675 * k
    o = [(-.022, 0), (-.012, -.020), (.010, -.020), (.022, -.010), (.050, 0), (.022, .010), (.010, .020), (-.012, .020)]
    out = []
    for q in range(count):
        a, w = 2 * math.pi * (q + .5) / count, 1 if q % 2 else -1
        d = a + w * math.pi / 2                                       # along the ring, to its neighbour
        c, s = math.cos(d), math.sin(d)
        p = np.asarray(o) @ np.array([[c, s], [-s, c]]) + [r * math.cos(a), r * math.sin(a)]
        out.append(plate("NUT POINTER", "yellow_hose", p, SIDE, y + .010, y + .017, .001))
    return out


def hub(style, k, y, dish, mat, n, close, caps) -> list:
    """What comes through the wheel's middle: a bearing cap in front, the long hub of a driven axle behind it on twin wheels."""
    r = .1405 * k
    if caps:
        L = .100 if dish else .062
        return [revolve("HUB CAP", "chrome", [(0, y + L), (r * .55, y + L - .002), (r * .72, y + L - .012), (r * .80, y + L * .5), (r * .97, y + .008), (r, y), (r, y - .02)], n, angle=35)]
    if dish:
        L = .150 if style != "site" else .175
        prof = [(0, y + L), (r * .56, y + L), (r * .60, y + L - .005), (r * .60, y + L - .018), (r * .52, y + L - .022), (r * .52, y + .055), (r * .80, y + .040), (r * .96, y + .012), (r * .985, y - .03)]
        out = [revolve("HUB", "castiron", prof if close else [(0, y + L), (r * .60, y + L - .004), (r * .54, y + .052), (r * .96, y + .024), (r * .985, y - .03)], n, angle=35)]
        if close:                                                     # the half shaft's flange, bolted on
            out.append(turns(S.bolts("HUB BOLTS", "steel", [(r * .43, y + L, 0)], (0, 1, 0), .017, .012), 10))
        return out
    prof = [(0, y + .058), (r * .30, y + .058), (r * .52, y + .054), (r * .60, y + .044), (r * .62, y + .020), (r * .84, y + .012), (r * .96, y + .004), (r * .985, y - .03)]
    out = [revolve("HUB", "castiron", prof if close else [(0, y + .058), (r * .56, y + .052), (r * .64, y + .018), (r * .96, y + .004), (r * .985, y - .03)], n, angle=35)]
    if close:
        out += [turns(S.bolts("HUB BOLTS", "steel", [(r * .73, y + .014, 0)], (0, 1, 0), .015, .010), 8, .2)]
    return out


def cover(rim, b, near, close, k) -> list:
    """A smooth lid over the whole wheel, 1.5 mm, held by eight clips, with a small window for the valve."""
    n = 40 if close else 24
    face = [(.060, b + .030), (rim * .50, b + .026), (rim * .80, b + .014), (rim - .012, b + .004), (rim - .006, b - .008)]
    p = revolve("WHEEL COVER", LID, [*face, *[(r - .001, y - .003) for r, y in face[::-1]]], n, closed=True, angle=40)
    if near:
        M = manifold(p)
        cut = [prism(cross(rounded([(rim * .66, -.030), (rim * .80, -.036), (rim * .80, .036), (rim * .66, .030)], .012, 3) @ (lambda c, s: np.array([[c, s], [-s, c]]))(math.cos(a), math.sin(a))), SIDE, -.3, .3) for a in (0.0, math.pi)]
        p = solid("WHEEL COVER", LID, M - cut[0] - cut[1], 36)
    out = [p, revolve("WHEEL COVER CAP", "black", [(0, b + .040), (.045, b + .039), (.058, b + .034), (.064, b + .026), (.050, b + .020)], 24 if close else 10)]
    if close:
        out += [turns(S.rbox("WHEEL COVER RIB", LID, (rim * .42, .004, .010), (rim * .52, b + .0275, 0), .002, 1), 12, .2), turns(S.bolts("WHEEL COVER BOLT", "steel", [(rim * .90, b + .009, 0)], (0, 1, 0), .014, .006), 8, .1)]
    return out


def wheel(v):
    near, close = v.near, v.close
    rim, w, style, dish, k = v.rim_r, v.tyre_w, v.rim, v.twin, v.rim_r / .2858
    b, mat, n = w / 2 * .82, PAINT.get(style, "rim"), v.pick(40, 20, 8)
    lid = style == "cover" and not dish                               # (over the dish of a twin wheel no smooth lid fits)
    out = tyre(v, v.driven)
    if not near:
        y = b - .15 if dish else b - .01
        out.append(revolve("RIM", LID if lid else mat, [(0, y + .02), (rim * .55, y + .02), (rim + .016, b - .02)], 10, angle=45))
        return Model(out)
    out.append(barrel(rim, b, mat, n, style == "old"))
    parts, y = disc(style, rim, k, b, dish, mat, v.pick(40, 16, 8), near, close and not lid)
    out += parts
    caps = v.hubs == "caps" and not lid
    if lid:
        out += cover(rim, b, near, close, k)
    else:
        out += hub(style, k, y, dish, mat, 28 if close else 10, close, caps) + nut_ring(k, y, "steel", close, caps)
        if v.hubs == "pointers" and close or v.hubs == "pointers" and near:
            out += pointers(k, y + .004)
        if close:                                                     # the valve through one of the holes
            r = rim - .064
            out.append(S.tube("VALVE", "steel", [(r * .98, y - .02, .008), (r * .96, y + (.05 if dish else .010), .008), (r * .93, y + (.075 if dish else .030), .008)], .0045, 6))
    # behind it: the brake disc with its pot; dark beyond
    ri = rim * .74
    d = -.135 if not dish else -.055
    if dish:
        d = y - .10
    out.append(revolve("BRAKE DISC", "disc", [(.120 * k, d), (ri, d), (ri, d - .016), (ri * .97, d - .017), (ri * .97, d - .028), (ri, d - .029), (ri, d - .045), (.120 * k, d - .045)] if close else [(.120 * k, d), (ri, d), (ri, d - .045)], 32 if close else 12, closed=close, angle=35))
    out.append(revolve("BRAKE HUB", "castiron", [(r2 := .118 * k, y - .012), (r2, d - .045), (r2 * .8, d - .06)][:None if close else 2], 20 if close else 8, angle=35))
    if dish:                                                          # the inner wheel, turned round, its disc against the outer one's
        turn, at = np.diag([-1., -1., 1.]), (0, -w - .03, 0)
        out += [p.moved(turn, at) for p in tyre(v, v.driven, True)] + [barrel(rim, b, mat, 24 if close else 10, style == "old").moved(turn, at)]
    return Model(out)


def wheel_further(v):
    """Traffic and Distant (0885a): thinning cannot close the disc's holes, so here they are dark spots on a closed one. As round and as large as
    the one for close by; brake and nuts are not seen."""
    light = v.level == "light"
    R, rim, style, dish, k = v.tyre_r, v.rim_r, v.rim, v.twin, v.rim_r / .2858
    b, bead, n = v.tyre_w / 2, rim + .016, 20 if light else 14
    h, w, mat = R - bead, b * .82, PAINT.get(style, "rim")
    tread = R - (.006 if v.driven or v.tread in ("site", "winter") else 0.0)                  # (between the blocks and the grooves)
    side = [(bead, b * .80), (bead + .30 * h, b * .97), (bead + .62 * h, b), (R - .085 * h, b * .895)] if light else [(bead, b * .80), (bead + .5 * h, b)]
    walls = [*side, (tread, b * (.80 if light else .84)), (tread, -b * .82), (bead + .5 * h, -b)]
    out = [_round("TYRE", "rubber", walls[::-1], n)]
    if style == "cover" and not dish:
        face = [(rim + .010, w), (rim * .80, w + .012), (0, w + .028)]
        out += [_round("WHEEL COVER", LID, face, n - 4), _round("WHEEL COVER CAP", "black", [(.060, w + .030), (0, w + .042)], 7)]
    else:
        d0, d1 = (w - .070, w - .168) if dish else (w - .085, w - .010)
        r1 = .196 * k
        slope = [(rim - .034, d0), (rim - .070, d0 - .030 if dish else d1 - .012), (r1, d1)] if light else [(rim - .040, d0), (r1, d1)]
        out.append(_round("RIM", mat, [(rim + .016, w), *([(rim - .012, w - .016)] if light else []), *slope, (.10 * k, d1)], n - 4))
        rr, count = rim - .064 * (1 if k > .9 else .92), {"old": 6, "site": 8}.get(style, 10)
        r, y = np.array(slope[::-1]).T
        a = 2 * math.pi * (np.arange(count) + .5) / count
        wide, long = {"old": (.055, .028), "site": (.028, .025)}.get(style, (.024 * k, .024 * k))
        c = np.array([(-1, -.6), (1, -.6), (1, .6), (-1, .6)] if light else [(-1, -.9), (1, 0), (-1, .9)]) * (long, wide)
        q = np.array([(rr + u, np.interp(rr + u, r, y) + .007, t) for u, t in c])
        hole = part("RIM HOLES", "black", q, np.array([(0, i + 1, i) for i in range(1, len(c) - 1)]), 60)
        out.append(turns(hole, count, a[0]))
        r = .1405 * k
        L = (.150 if style != "site" else .175) if dish else .058
        bright = v.hubs == "caps"
        prof = [(r, d1 - .01), (r * .96, d1 + .02), (r * .60, d1 + L)] if light else [(r, d1), (r * .60, d1 + L)]
        out.append(_round("HUB CAP" if bright else "HUB", "chrome" if bright else "castiron", [*prof, (0, d1 + L)], 9 if light else 6))
    out.append(_round("BRAKE HUB", "dark", [(0, -b * .5), (bead, -b * .72)], 10 if light else 7))              # its inner side, closed
    if dish:                                                          # the inner one of the pair: its tread and the wall one sees under the lorry
        out.append(_round("TYRE", "rubber", [(bead, -b), (tread, -b * .82), (tread, b * .82)], 14 if light else 9).moved(t=(0, -v.tyre_w - .03, 0)))
    return Model(out)


def _round(name, mat, prof, n) -> Part:
    """``prof`` = [(radius, along)] turned round the axle with exactly ``n`` corners. A line towards the axle looks to the outside (+y), one
    away from it to the inside, one that goes outwards (+y) away from the axle."""
    a = 2 * math.pi * (np.arange(n) + .5) / n
    V, rows = [], []
    for r, y in prof:
        rows.append(np.arange(n) + len(V) if r > 0 else np.full(n, len(V)))
        V += [(r * math.cos(t), y, r * math.sin(t)) for t in a] if r > 0 else [(0.0, y, 0.0)]
    T = []
    for p, q in zip(rows, rows[1:]):
        i, j = np.arange(n), (np.arange(n) + 1) % n
        T += [np.stack([p[i], q[i], q[j]], 1), np.stack([p[i], q[j], p[j]], 1)]
    T = np.concatenate(T)
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    return part(name, mat, np.array(V, float), T, 42)


MODULE = Shape("wheel", "Wheel", wheel, light=wheel_further, distant=wheel_further, asks=("tyre_r", "tyre_w", "rim_r", "rim", "tread", "twin", "driven", "hubs"))
