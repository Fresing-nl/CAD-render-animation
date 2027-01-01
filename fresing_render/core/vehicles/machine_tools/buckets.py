"""Buckets (task 0891h). For loaders and telehandlers: for earth, light goods, rock, and one that opens; for diggers: digging, ditch (tilting) and sorting.
Teeth or an edge, new or worn; empty or full. A bucket is drawn from its side view: every size is its own shape."""
from __future__ import annotations

from ._kit import (BOTH, Bench, Field, FRONT, Move, Node, Number, Option, Ram, Rig, SIDE, TOP, Tool, WEAR, back_of, bits, bright, dig_scale, ears, hook, level, load_put, lugs, math, np, nut, pieces, pinned, plate,  # noqa: F401
                   plus, put, rbox, revolve, rounded, tool_scale, tube, valve)

DENSITY = {"earth": 1.6, "sand": 1.6, "gravel": 1.7}


def offset(P, t):
    """A line moved ``t`` to its left."""
    P = np.asarray(P, float)
    d = np.diff(P, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1)[:, None]
    k = np.concatenate([[1.0], 1 / np.clip((m[1:-1] * n[1:]).sum(1), .5, 1), [1.0]])
    return P + m * (k * t)[:, None]


def shell(b, name, mat, P, W, t, out=1, cheeks=True):
    """The bent sheet along ``P`` and the two cheeks; ``out`` = on which side of the line its thickness lies."""
    P = np.asarray(P, float)
    b.add(plate(name, mat, np.concatenate([P, offset(P, out * t)[::-1]]), SIDE, -W / 2 + .002, W / 2 - .002, 0))
    if cheeks:
        b.add(*(plate(name + " CHEEK", mat, P, SIDE, *sorted((q * (W / 2 - t * .9), q * W / 2)), 0) for q in BOTH))


def tooth(v, s, wear, new=1.0):
    """One tooth lying along +x, 0 = the edge's front: the holder welded on, the tip pushed over it."""
    k = {"new": 1.0, "used": .88, "worn": .62}[wear] * new
    out = [plate("TOOTH HOLDER", "castiron", [(-.16 * s, .012 * s), (-.16 * s, .040 * s), (-.02 * s, .060 * s), (.05 * s, .040 * s), (.05 * s, -.030 * s), (-.02 * s, -.040 * s), (-.10 * s, -.030 * s)], SIDE, -.038 * s, .038 * s, .003 if v.close else 0)]
    tip = rounded([(.0, .055 * s), (.06 * s, .052 * s), (.21 * s * k, .008 * s), (.21 * s * k, -.004 * s), (.06 * s, -.045 * s), (.0, -.045 * s)], [0, .01 * s, .004, .004, .01 * s, 0], 3 if v.close else 1)
    out.append(plate("BUCKET TOOTH", bright(v, wear), tip, SIDE, -.046 * s, .046 * s, .006 * s if v.near else 0))
    if v.near:
        out.append(tube("TOOTH PIN", "steel", [(.028 * s, -.052 * s, .004 * s), (.028 * s, .052 * s, .004 * s)], .010 * s, 6))
    return out


def heap(b, mat, P, W, high, seed=3):
    """What fills it: the side view ``P`` closed by a rough heap on top; P runs from the rear rim down and to the front edge."""
    v = b.v
    P = np.asarray(P, float)
    n, m = v.pick(60, 30, 5), v.pick(56, 26, 4)
    A, B = P[0], P[-1]                                                # rear rim, edge
    rng = np.random.default_rng(seed)
    waves = [(rng.uniform(4, 30, 2) * (1 + i / 6), rng.uniform(0, 6.3), .016 / (1 + i * .35)) for i in range(12)]
    X, Y = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing="ij")
    base = A[None, None] + (B - A)[None, None] * X[..., None]
    d = B - A
    up = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    up = up if up[1] > 0 else -up
    H = high * np.sin(np.pi * np.clip(X, 0, 1)) ** .8 * np.clip(1 - np.abs(Y) ** 2.6, 0, 1) ** .7
    if v.near:
        H = H + sum(a * np.sin(k[0] * X * 3 + k[1] * Y * W + f) for k, f, a in waves) * np.minimum(1, 6 * H / max(high, 1e-6))
    top = np.stack([base[..., 0] + up[0] * H, Y * (W / 2 - .02), base[..., 1] + up[1] * H], 2)
    low = np.stack([base[..., 0] - up[0] * .02, Y * (W / 2 - .02), base[..., 1] - up[1] * .02], 2)
    V = np.concatenate([top.reshape(-1, 3), low.reshape(-1, 3)])
    i = np.arange(n * m).reshape(n, m)
    a, c, e, f = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    k = n * m
    F = [np.stack([a, c, e], 1), np.stack([a, e, f], 1), np.stack([a + k, e + k, c + k], 1), np.stack([a + k, f + k, e + k], 1)]
    for r, flip in ((i[:, 0], 0), (i[:, -1], 1), (i[0], 1), (i[-1], 0)):
        q0, q1 = r[:-1], r[1:]
        S = [np.stack([q0, q0 + k, q1 + k], 1), np.stack([q0, q1 + k, q1], 1)]
        F += [s[:, ::-1] for s in S] if flip else S
    from ..kit import part
    T = np.concatenate(F)
    vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    b.add(part("BUCKET LOAD", mat, V, T if vol > 0 else T[:, ::-1], 70))
    if v.near and mat != "sand":                                     # lumps on it
        for _q in range(v.pick(90, 34, 0)):
            x, y = rng.uniform(.15, .85), rng.uniform(-.8, .8)
            j = (min(n - 1, int(x * n)), min(m - 1, int((y + 1) / 2 * m)))
            r = rng.uniform(.012, .035)
            b.add(rbox("BUCKET LUMP", mat, (r * 2, r * 1.6, r * 1.3), top[j] + [0, 0, r * .3], r * .5, 1))


# --------------------------------------------------------------------------------------------- for loaders
def bucket_size(v) -> tuple:
    """(width, height, depth, sheet, scale)"""
    s = tool_scale(v)
    k = s ** .8 * {"light": 1.24, "rock": 1.02}.get(v.kind, 1.0)
    W = v.wide if v.wide is not None else round(v.width + (.06 if v.kind != "light" else .16), 2)
    return round(W, 2), round(.95 * k, 3), round(1.02 * k, 3), round(.012 * s, 4), s


def side_view(H, D, n):
    """From the upper rim round the back to the edge."""
    r = .40 * H
    a = np.radians(np.linspace(180, 270, n))
    return [(.10 * H, H), (.025, H * .86), (.018, .02 + r), *[(.018 + r + r * math.cos(q), .02 + r + r * math.sin(q)) for q in a[1:]], (D, .020)]


def d_bucket(v):
    b, (W, H, D, t, s, kind, teeth, wear) = Bench(v), v.sizes
    P = side_view(H, D, v.pick(14, 7, 4))
    back = [p for p in P[:-1] if kind != "open" or p[0] < .36 * D]    # an opening one ends early: the rest is its jaw
    if kind == "open":
        back = [(.10 * H, H), (.025, H * .86), (.018, .10 * H), (.05 * D, .020), (.34 * D, .020)]
        shell(b, "BUCKET", "body", back, W, t, -1, False)
        b.add(*(plate("BUCKET CHEEK", "body", [(.10 * H, H), (.025, H * .86), (.018, .02), (.20 * D, .02), (.30 * D, .55 * H), (.24 * D, H)], SIDE, *sorted((q * (W / 2 - t), q * W / 2)), 0) for q in BOTH))
        b.add(rbox("BUCKET EDGE", bright(v, wear), (.14 * s, W, .022 * s), (.34 * D - .05 * s, 0, .011 * s), .003, 1))
    else:
        shell(b, "BUCKET", "body", P, W, t, -1, False)
        rim = [*P, (D * .93, .10 * H), (D * .70, H * .72), (D * .50, H * .96)] if kind != "rock" else [*P, (D * .97, .12 * H), (D * .80, H * .55), (D * .48, H * .92)]
        b.add(*(plate("BUCKET CHEEK", "body", rim, SIDE, *sorted((q * (W / 2 - t * 1.2), q * W / 2)), 0) for q in BOTH))
        if v.near:                                                    # the thick rim of a cheek, the wear plates at its heel
            R = np.array(rim[len(P) - 1:])
            for q in BOTH:
                b.add(plate("CHEEK RIM", bright(v, wear) if wear != "new" else "body", np.concatenate([offset(R, -.0015), offset(R, .05 * s)[::-1]]), SIDE, *sorted((q * (W / 2 - t * 1.4), q * (W / 2 + .008 * s))), 0))
                b.add(plate("WEAR PLATE", "castiron", rounded([(.10 * D, .02), (D * .9, .02), (D * .82, .13 * H), (.22 * D, .16 * H), (.08 * D, .10 * H)], .02, 3), SIDE, *sorted((q * W / 2, q * (W / 2 + .008 * s))), 0))
        e = {"new": .17, "used": .16, "worn": .13}[wear] * s
        x = D + .05 * s - (.17 * s - e)
        o = [(D - .14 * s, .0), (x, .0), (x - .012, .010 * s), (x - .035 * s, .026 * s), (D - .14 * s, .026 * s)]
        b.add(plate("BUCKET EDGE", bright(v, wear), o, SIDE, -W / 2 - .008 * s, W / 2 + .008 * s, 0))
        if teeth == "yes":
            n = max(5, round(W / (.30 * s ** .7)))
            for y in np.linspace(-W / 2 + .05 * s, W / 2 - .05 * s, n):
                if v.near:
                    b.add(*(p.moved(t=(x, y, .012 * s)) for p in tooth(v, s * .85, wear)))
                else:
                    b.add(rbox("BUCKET TOOTH", "castiron", (.14 * s, .06 * s, .04 * s), (x + .06 * s, y, .012 * s), 0, 0))
        elif v.near:                                                  # the bolted-on edge
            b.add(*(nut((D - .06 * s, y, .026 * s), .014 * s, "z", bright(v, wear)) for y in np.linspace(-W / 2 + .10, W / 2 - .10, max(4, round(W / .30)))))
    if v.near:
        for y in np.linspace(-W / 2 + .12 * W, W / 2 - .12 * W, 4):    # wear strips under it, ribs on its back
            b.add(rbox("WEAR STRIP", "castiron", ((.60 if kind != "open" else .18) * D, .06 * s, .014), ((.56 if kind != "open" else .20) * D, y, .005), .003, 1))
        b.add(tube("BUCKET RIM", "body", [(.10 * H, -W / 2, H), (.10 * H, W / 2, H)], .024 * s, v.pick(14, 8, 5)))
        if kind == "light":                                           # the guard over its back
            b.add(*(rbox("SPILL GUARD", "body", (.02, .03, .20 * s), (.10 * H, y, H + .10 * s), .003, 1) for y in np.linspace(-W / 2 + .05, W / 2 - .05, v.pick(15, 11, 0))), tube("SPILL GUARD", "body", [(.10 * H, -W / 2 + .03, H + .20 * s), (.10 * H, W / 2 - .03, H + .20 * s)], .018 * s, 8))
    for q in BOTH:                                                    # what it hangs by
        hook(b, s, q * .28 * s, "body")
    b.add(*(rbox("BUCKET BRACE", "body", (.05 * s, .07 * s, .44 * s), (.020 * s, q * .28 * s, .25 * s), .006, 1) for q in BOTH))
    b.boxes += [((D, W, .12 * H), (D / 2, 0, .07 * H)), ((.10 * D, W, H), (.05 * D, 0, H / 2))]
    return b.done()


def d_fill(v):
    b, (W, H, D, t, _s, what) = Bench(v), v.sizes
    P = np.array(side_view(H, D, 6))
    P = np.concatenate([[[.12 * H, H * .93]], P[2:-1], [[D * .94, .035]]])
    heap(b, what, P, W - 4 * t, .16 * H)
    return b.done()


def d_jaw(v):
    """The front half of a bucket that opens, 0 = its hinge above the back."""
    b, (W, H, D, t, s, wear) = Bench(v), v.sizes
    hx, hz = .16 * D, H * .92
    P = [(.36 * D, .30 * H), (.34 * D, .14 * H), (.36 * D, .020), (D, .020)]
    P = [(x - hx, z - hz) for x, z in P]
    shell(b, "BUCKET JAW", "body", P, W, t, -1, False)
    cheek = [(.36 * D, .30 * H), (.35 * D, .02), (D, .02), (D * .93, .10 * H), (D * .62, H * .80), (.24 * D, H * 1.02), (.08 * D, H * 1.02), (.08 * D, H * .84), (.28 * D, H * .74)]
    b.add(*(plate("BUCKET JAW", "body", [(x - hx, z - hz) for x, z in cheek], SIDE, *sorted((q * (W / 2 + .004), q * (W / 2 + .004 + 1.4 * t))), .002 if v.close else 0) for q in BOTH))
    b.add(plate("BUCKET EDGE", bright(v, wear), [(x - hx, z - hz) for x, z in ((D - .14 * s, 0), (D + .05 * s, 0), (D + .015 * s, .026 * s), (D - .14 * s, .026 * s))], SIDE, -W / 2 - .008 * s, W / 2 + .008 * s, 0), tube("JAW PIN", "castiron", [(0, -W / 2 - .05 * s, 0), (0, W / 2 + .05 * s, 0)], .028 * s, v.pick(16, 10, 5)))
    b.boxes.append(((.64 * D, W, .10 * H), (.68 * D - hx, 0, .05 * H - hz)))
    return b.done()


def r_bucket(v, base, at):
    W, H, D, t, s = bucket_size(v)
    teeth = v.teeth if v.kind != "open" else "no"
    Q = [put("buckets", "bucket", (W, H, D, t, s, v.kind, teeth, v.wear), base, at)]
    N, M = [], []
    if v.kind == "open":
        P = plus(at, .16 * D, 0, H * .92)
        N, M = [Node("jaw", "Bucket's front half", base, P, "y", lambda p, _a: p["jaw"])], [Move("jaw", "Bucket opened", 0.0, 75.0)]
        Q.append(put("buckets", "jaw", (W, H, D, t, s, v.wear), "jaw", P))
    if v.fill != "none":
        Q.append(put("buckets", "fill", (W, H, D, t, s, v.fill), base, at))
    return Rig(M, N, Q)


def bucket_box(v):
    W, H, D, _t, s = bucket_size(v)
    return (0.0, -W / 2 - .01, 0.0), (D + (.24 * s if v.teeth == "yes" and v.kind != "open" else .05 * s), W / 2 + .01, H + (.2 * s if v.kind == "light" else .02))


def bucket_mass(v):
    return round(.10 * v.lifts * (v.wide or v.width) / v.width * {"rock": 1.3, "open": 1.4}.get(v.kind, 1.0), 3)


# --------------------------------------------------------------------------------------------- for diggers
def dig_size(v) -> tuple:
    """(width, scale)"""
    s = dig_scale(v)
    return v.wide if v.wide is not None else round({"digging": 1.15, "ditch": 1.95, "sorting": 1.25}[v._module.id] * s, 2), s


def too_wide(v, wide, most, least) -> list:
    """Why a bucket of this width does not suit this machine (``Tool.fits``)."""
    if wide < least - 1e-6:
        return [(f"A bucket of {wide:g} m is too narrow for this arm: at least {least:g} m", ("wide",))]
    return [(f"A bucket of {wide:g} m is too wide for this machine: at most {most:g} m", ("wide",))] if wide > most + 1e-6 else []


def dug(most, least=.52):
    def fits(v):
        W, s = dig_size(v)
        return too_wide(v, W, round(max(most * s, W if v.wide is None else 0), 1) + .05, math.ceil(least * s * 20) / 20)
    return fits


def dig_view(s, n, deep=1.0):
    """The side of a digging bucket, x on along the stick, open towards -z: from its rear lip round to the edge."""
    a = np.radians(np.linspace(100, 0, n))
    return [(.15 * s, -.02 * s), (.15 * s, .40 * s), *[(.68 * s + .48 * s * deep * math.cos(q), .02 * s + .50 * s * math.sin(q)) for q in a], (.68 * s + .49 * s * deep, -.44 * s)]


def d_digging(v):
    b, (W, s, wear) = Bench(v), v.sizes
    t = .016 * s
    P = dig_view(s, v.pick(18, 10, 5))
    shell(b, "BUCKET", "body", P, W, t, 1)
    x, z = P[-1]
    k = bits(s)["ear"]
    yw = .222 * s
    for q in BOTH:
        e = rounded([(-.07 * s, -.07 * s), (.17 * s, -.04 * s), (.40 * s, .36 * s), (.44 * s, .50 * s), (k[0] + .09 * s, k[1] + .075 * s), (k[0] - .07 * s, k[1] + .06 * s)], .06 * s, v.pick(6, 4, 1))
        b.add(plate("BUCKET EAR", "body", e, SIDE, *sorted((q * yw, q * (yw + .035 * s))), .003 if v.close else 0))
        b.add(plate("CHEEK RIM", bright(v, wear) if wear != "new" else "body", [(.15 * s, -.02 * s - .002), (x, z - .002), (x, z + .09 * s), (.15 * s, .05 * s)], SIDE, *sorted((q * (W / 2 - .02 * s), q * (W / 2 + .012 * s))), 0))
    b.add(pinned(v, "BUCKET PIN", (0, 0, 0), yw + .05 * s, .045 * s), pinned(v, "BUCKET PIN", (k[0], 0, k[1]), yw + .05 * s, .04 * s), rbox("BUCKET BEAM", "body", (.10 * s, W, .06 * s), (.19 * s, 0, .0), .010, 1))
    R = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)           # a tooth along +x -> along -z
    n = max(1, min(max(3, round(W / (.25 * s))), int((W - .10 * s) / (.125 * s)) + 1))
    b.add(plate("BUCKET EDGE", bright(v, wear), [(x - .012 * s, z + .16 * s), (x + .028 * s, z + .16 * s), (x + .028 * s, z - .03 * s), (x - .002 * s, z - .05 * s)], SIDE, -W / 2 - .012 * s, W / 2 + .012 * s, 0))
    for y in np.linspace(-W / 2 + .05 * s, W / 2 - .05 * s, n) if n > 1 else (0.0,):
        if v.near:
            b.add(*(p.moved(R).moved(t=(x + .010 * s, y, z - .04 * s)) for p in tooth(v, s, wear)))
        else:
            b.add(rbox("BUCKET TOOTH", "castiron", (.05 * s, .08 * s, .20 * s), (x + .01 * s, y, z - .13 * s), 0, 0))
    if v.near:
        Q = np.array(P[3:-2])
        for y in np.linspace(-W / 2 + .14 * W, W / 2 - .14 * W, max(3, round(W / (.32 * s)))):      # wear strips round its back
            o = np.concatenate([offset(Q, t), offset(Q, t + .014 * s)[::-1]])
            b.add(plate("WEAR STRIP", "castiron", o, SIDE, y - .035 * s, y + .035 * s, 0))
        b.add(*(plate("SIDE CUTTER", bright(v, wear), rounded([(x - .26 * s, z + .03 * s), (x + .02 * s, z - .06 * s), (x + .03 * s, z + .16 * s), (x - .16 * s, z + .22 * s)], .02 * s, 3), SIDE, *sorted((q * W / 2, q * (W / 2 + .022 * s))), 0) for q in BOTH))
    b.boxes = [((.9 * s, W, .8 * s), (.68 * s, 0, .05 * s))]
    return b.done()


def d_digfill(v):
    b, (W, s, what) = Bench(v), v.sizes
    P = np.array(dig_view(s, 8))
    P = np.concatenate([[[.20 * s, .0]], P[2:-1] * .98, [[1.12 * s, -.36 * s]]])
    A, B = P[0], P[-1]
    # heaped on the open side: seen with the bucket curled up, that is "above"
    v2 = P.copy()
    b0 = len(b.out)
    heap(b, what, np.stack([v2[:, 0], -v2[:, 1]], 1), W - .05 * s, .14 * s)
    M = np.diag([1.0, 1.0, -1.0])
    for i in range(b0, len(b.out)):
        p = b.out[i]
        b.out[i] = p.moved(M) if np.linalg.det(M) > 0 else flipped(p)
    del A, B
    return b.done()


def flipped(p):
    """A part mirrored up and down."""
    from ..kit import part
    return part(p.name, p.mat, p.V * [1, 1, -1], p.T[:, ::-1], 40)


def d_tilthead(v):
    """The fixed half of a ditch bucket: the ears, a beam with the tilt pin (along z of the tool), the cylinders' eyes."""
    b, (s, W, x) = Bench(v), v.sizes
    ears(b, s, .13 * s, "body")
    b.add(rbox("TILT BEAM", "body", (.13 * s, W * .19, .17 * s), (.20 * s, 0, .30 * s), .012, 2), rbox("TILT BEAM", "body", (.12 * s, .20 * s, .56 * s), (.20 * s, 0, .17 * s), .010, 1))
    b.add(tube("TILT PIN", "castiron", [(x, 0, -.10 * s), (x, 0, .46 * s)], .040 * s, v.pick(18, 10, 5)), *(rbox("TILT BOSS", "body", (.16 * s, .13 * s, .06 * s), (x - .05 * s, 0, z), .012, 2) for z in (-.06 * s, .42 * s)))
    b.add(*(rbox("RAM FOOT", "body", (.12 * s, .07 * s, .022 * s), (.305 * s, q * W * .10, z), .004, 1) for q in BOTH for z in (.255 * s, .345 * s)))
    return b.done()


def d_ditch(v):
    """A wide, shallow bucket without teeth, 0 = its tilt pin."""
    b, (W, s, wear, x0) = Bench(v), v.sizes
    t = .014 * s
    a = np.radians(np.linspace(95, 0, v.pick(16, 8, 4)))
    P = [(.15 * s, -.05 * s), (.145 * s, .30 * s), *[(.36 * s + .34 * s * math.cos(q), .06 * s + .36 * s * math.sin(q)) for q in a], (.71 * s, -.40 * s)]
    shell(b, "BUCKET", "body", P, W, t, 1)
    x, z = P[-1]
    b.add(plate("BUCKET EDGE", bright(v, wear), [(x - .01 * s, z + .15 * s), (x + .022 * s, z + .15 * s), (x + .022 * s, z - .02 * s), (x, z - .05 * s)], SIDE, -W / 2 - .01 * s, W / 2 + .01 * s, 0))
    b.add(*(rbox("TILT LUG", "body", (.20 * s, .13 * s, .07 * s), (.06 * s, 0, zz), .010, 2) for zz in (.02 * s, .33 * s)), *(rbox("BUCKET BEAM", "body", (.09 * s, W * .22, .17 * s), (.115 * s, q * W * .39, .30 * s), .008, 1) for q in BOTH), rbox("BUCKET BEAM", "body", (.06 * s, W, .05 * s), (.15 * s, 0, -.03 * s), .008, 1))
    b.add(*(rbox("RAM EAR", "body", (.13 * s, .06 * s, .022 * s), (.030 * s, q * W * .36, zz), .003, 1) for q in BOTH for zz in (.255 * s, .345 * s)))
    if v.near:
        Q = np.array(P[2:-1])
        for y in np.linspace(-W * .42, W * .42, 5):
            b.add(plate("BUCKET RIB", "body", np.concatenate([offset(Q, t), offset(Q, t + .02 * s)[::-1]]), SIDE, y - .01 * s, y + .01 * s, 0))
        b.add(*(revolve("DRAIN HOLE", "dark", [(0, 0), (.03 * s, 0), (.03 * s, .003), (0, .003)], 14, "z").moved(np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)).moved(t=(x + t * .4 - .002, y, -.10 * s)) for y in np.linspace(-W * .38, W * .38, 6)))
    b.boxes = [((.6 * s, W, .7 * s), (.42 * s, 0, .0))]
    return b.done()


def d_sorting(v):
    """A digging bucket whose shell is made of bars: stones stay, sand falls through."""
    b, (W, s, wear) = Bench(v), v.sizes
    t = .020 * s
    P = np.array(dig_view(s, v.pick(16, 9, 5)))
    n = v.pick(max(7, round(W / (.10 * s))), max(6, round(W / (.13 * s))), 4)
    for i, y in enumerate(np.linspace(-W / 2, W / 2, n + 1)):
        k = .011 * s if 0 < i < n else .018 * s
        o = np.concatenate([P[1:], offset(P[1:], .045 * s)[::-1]])
        b.add(plate("SORTING BAR", "body", o, SIDE, max(-W / 2, y - k), min(W / 2, y + k), 0))
    for z in ((.12, .40, .70, .88) if v.near else (.5,)):
        p = P[1] + 0
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        p = [np.interp(z * L[-1], L, P[:, c]) for c in (0, 1)]
        b.add(tube("SORTING ROD", "body", [(p[0], -W / 2 + .003, p[1]), (p[0], W / 2 - .003, p[1])], .018 * s, v.pick(10, 7, 4)))
    o = [*P, (P[-1][0] - .05 * s, P[-1][1] + .10 * s)]
    b.add(*(plate("BUCKET CHEEK", "body", o, SIDE, *sorted((q * (W / 2 - .014 * s), q * W / 2)), 0) for q in BOTH))
    x, z = P[-1]
    k = bits(s)["ear"]
    yw = .222 * s
    for q in BOTH:
        e = rounded([(-.07 * s, -.07 * s), (.17 * s, -.04 * s), (.40 * s, .36 * s), (.44 * s, .50 * s), (k[0] + .09 * s, k[1] + .075 * s), (k[0] - .07 * s, k[1] + .06 * s)], .06 * s, v.pick(6, 4, 1))
        b.add(plate("BUCKET EAR", "body", e, SIDE, *sorted((q * yw, q * (yw + .035 * s))), 0))
    b.add(rbox("BUCKET BACK", "body", (.03 * s, W, .42 * s), (.165 * s, 0, .19 * s), .006, 1), pinned(v, "BUCKET PIN", (0, 0, 0), yw + .05 * s, .045 * s), pinned(v, "BUCKET PIN", (k[0], 0, k[1]), yw + .05 * s, .04 * s))
    b.add(plate("BUCKET EDGE", bright(v, wear), [(x - .012 * s, z + .16 * s), (x + .028 * s + t, z + .16 * s), (x + .028 * s + t, z - .03 * s), (x, z - .05 * s)], SIDE, -W / 2 - .012 * s, W / 2 + .012 * s, 0))
    b.boxes = [((.9 * s, W, .8 * s), (.68 * s, 0, .05 * s))]
    return b.done()


def r_dig(v, base, at):
    W, s = dig_size(v)
    Q = [put("buckets", v._module.id, (W, s, v.wear), base, at)]
    if getattr(v, "fill", "none") != "none":
        Q.append(put("buckets", "digfill", (W, s, v.fill), base, at))
    return Rig([], [], Q)


def r_ditch(v, base, at):
    W, s = dig_size(v)
    x = round(.34 * s, 3)
    P = plus(at, x, 0, .12 * s)
    N = [Node("ditch", "Bucket, tilted", base, P, "z", lambda p, _a: p["tilt_side"])]
    Q = [put("buckets", "tilthead", (s, W, x), base, at), put("buckets", "ditch", (W, s, v.wear, x), "ditch", plus(at, x))]
    rams = [Ram(f"tilt_{name}", f"Tilt cylinder, {name}", (base, plus(at, .335 * s, q * W * .10, .30 * s)), ("ditch", plus(at, x - .015 * s, q * W * .36, .30 * s)), .026 * s, (0.0, 0.0, 1.0)) for q, name in ((1, "left"), (-1, "right"))]
    return Rig([Move("tilt_side", "Bucket tilted to the side", -40.0, 40.0)], N, Q, rams)


def dig_box(v):
    W, s = dig_size(v)
    if v._module.id == "ditch":
        return (-.08 * s, -W / 2, -.46 * s), (1.10 * s, W / 2, .52 * s)
    return (-.07 * s, -W / 2, -.68 * s), (1.21 * s, W / 2, .54 * s)


def edge_of(v):
    """The middle of its edge – of its teeth's points –, where ``machine_stand.reach`` holds it (task 0908a)."""
    s, (x, z) = dig_size(v)[1], {"digging": (1.185, -.665), "ditch": (1.056, -.45), "sorting": (1.188, -.49)}[v._module.id]
    return x * s, 0.0, z * s


BIG = ("lifts", "width")
FILL = Field("fill", "Filled with", (Option("none", "Nothing", 3), Option("earth", "Earth", 2), Option("sand", "Sand", 1), Option("gravel", "Gravel", 1)))
KIND = Field("kind", "Made for", (Option("earth", "Earth", 4), Option("light", "Light goods", 1), Option("rock", "Rock", 1), Option("open", "It opens in front", 1)))
MODULES = (
    pieces("buckets", "Buckets", {"bucket": d_bucket, "fill": d_fill, "jaw": d_jaw, "digging": d_digging, "digfill": d_digfill, "tilthead": d_tilthead, "ditch": d_ditch, "sorting": d_sorting}),
    Tool("bucket", "Loading bucket", None, weight=3, version=2, asks=BIG, heads=("coupler",), box=bucket_box, rig=r_bucket, takes=(1.0, 30.0), fits=lambda v: too_wide(v, bucket_size(v)[0], round(1.35 * v.width + .2, 1), 0.0), mass=bucket_mass, least=lambda v: .45 * v.lifts, moves=(Move("jaw", "Bucket opened", 0.0, 75.0),),
         fields=(Number("wide", "Width of the bucket", 1.0, 4.2, .05), KIND, Field("teeth", "Teeth", (Option("no", "No", 2), Option("yes", "Yes", 1))), WEAR, FILL)),
    Tool("digging", "Digging bucket", None, weight=5, version=2, asks=("n", "lifts"), heads=("pins",), box=dig_box, fits=dug(2.1), tip=edge_of, points=(0.0, 0.0, -1.0), rig=r_dig, digs=True, fields=(Number("wide", "Width of the bucket", .2, 2.0, .05), WEAR, FILL)),
    Tool("ditch", "Ditch bucket, tilting", None, weight=2, asks=("n", "lifts"), heads=("pins",), box=dig_box, fits=dug(2.8, .8), tip=edge_of, points=(0.0, 0.0, -1.0), tip_on="ditch", rig=r_ditch, digs=True, moves=(Move("tilt_side", "Bucket tilted to the side", -40.0, 40.0),), fields=(Number("wide", "Width of the bucket", 1.0, 2.8, .05), WEAR)),
    Tool("sorting", "Sorting bucket", None, weight=1, asks=("n", "lifts"), heads=("pins",), box=dig_box, fits=dug(2.1), tip=edge_of, points=(0.0, 0.0, -1.0), rig=r_dig, digs=True, fields=(Number("wide", "Width of the bucket", .3, 2.0, .05), WEAR)))
