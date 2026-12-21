"""Route 1: made of points, worked out from the time. NumPy works out every drop's thrown path once (where it leaves
the lip, its speed, what it hits, what splashes off); ``lib2.play_tree`` plays them from the clock. No simulation, no
bake."""
import math
import os

import numpy as np

import lib2 as L
from lib2 import FOOT, G, LIP, LOOP, TOP, X0, fbm, perlin, sstep


class Ground:
    """The rocks' top as heights on a 2 cm grid (rays from above): thousands of drops tested at once."""

    def __init__(self, bvh, x0, x1, y0, y1, step=0.02):
        self.x0, self.y0, self.s = x0, y0, step
        xs, ys = np.arange(x0, x1, step), np.arange(y0, y1, step)
        self.H = np.full((len(xs), len(ys)), -50.0)
        from mathutils import Vector
        dn = Vector((0, 0, -1))
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                h = bvh.ray_cast(Vector((x, y, 6.0)), dn, 12.0)[0]
                if h is not None:
                    self.H[i, j] = h.z
        gx, gy = np.gradient(np.maximum(self.H, -5), step)
        nn = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        self.Nn = nn / np.linalg.norm(nn, axis=-1)[..., None]

    def ij(self, x, y):
        return (np.clip(((x - self.x0) / self.s + 0.5).astype(int), 0, self.H.shape[0] - 1),
                np.clip(((y - self.y0) / self.s + 0.5).astype(int), 0, self.H.shape[1] - 1))

    def at(self, x, y):
        return self.H[self.ij(x, y)]


def throw(gr, p, v, water, tmax=1.4, steps=46, skip=0.0):
    """Each thrown drop's life (s) until it meets rock or water, where, and whether it was rock."""
    n = len(p)
    life = np.full(n, tmax)
    rock = np.zeros(n, bool)
    open_ = np.ones(n, bool)
    dt = tmax / steps
    for i in range(1, steps + 1):
        t = i * dt
        if t < skip:
            continue
        ix = np.flatnonzero(open_)
        if not len(ix):
            break
        q = p[ix] + v[ix] * t
        q[:, 2] -= 0.5 * G * t * t
        h = gr.at(q[:, 0], q[:, 1])
        hr, hw = q[:, 2] < h, q[:, 2] < water
        hit = hr | hw
        life[ix[hit]] = t - dt * 0.5
        rock[ix[hit]] = (hr & (h > water))[hit]
        open_[ix[hit]] = False
    e = p + v * life[:, None]
    e[:, 2] -= 0.5 * G * life ** 2
    return life, e, rock, ~open_


# ---------------------------------------------------------------------------------------- the flow over the lip

def share(a):
    """How much water runs over the lip at a: none on the stones, more beside them, thick and thin places."""
    q = L.sstep(2.52, 2.25, np.abs(a)) * np.clip(0.80 + 0.75 * perlin(a * 1.15, 0.4, 9.1, 61), 0.12, 1.6)
    for c, hw in LIP:
        d = np.abs(a - c)
        q = q * sstep(hw * 0.75, hw * 1.25, d) * (1 + 0.45 * np.exp(-((d - hw * 1.6) / (0.4 * hw + 0.05)) ** 2))
    return q


def speeds(a):
    """The water's speed out and sideways as it leaves the lip (round the stones, by the lip's shape)."""
    vs = 1.50 + 0.55 * perlin(a * 0.8 + 4.0, 0.2, 0.2, 62) + 0.35 * (np.clip(share(a), 0, 1.3) - 0.7)
    va = 0.30 * perlin(a * 1.1, 3.2, 0.6, 63)
    for c, hw in LIP:                                       # the two arms close again below a stone
        d = a - c
        va = va - 0.55 * np.sign(d) * np.exp(-((np.abs(d) - hw) / 0.22) ** 2) * (np.abs(d) > hw * 0.6)
    return np.maximum(vs, 0.7), va


def waves(a, t0, sd):
    """Gusts the water carries along: the same for neighbours, so threads and clumps form by themselves as it falls."""
    P = LOOP
    k1, k2, k3 = round(6 * P), round(14 * P), round(30 * P)
    return (0.55 * perlin(a * 2.6, sd * 5.5, t0 * k1 / P, sd, k1) + 0.40 * perlin(a * 7.5, sd * 3.3, t0 * k2 / P, sd + 1, k2)
            + 0.22 * perlin(a * 19.0, sd * 2.2, t0 * k3 / P, sd + 2, k3))


def fall_drops(gr, n=1_250_000, seed=5):
    rng = np.random.default_rng(seed)
    m = int(n * 3.2)
    a, t0 = rng.uniform(-2.55, 2.55, m), rng.uniform(0, LOOP, m)
    d = share(a) * np.exp(1.7 * waves(a, t0, 70))
    keep = rng.uniform(size=m) * np.quantile(d, 0.985) < d
    a, t0 = a[keep][:n], t0[keep][:n]
    k = len(a)
    vs, va = speeds(a)
    jit = rng.normal(size=(k, 3))
    # big threads hold together, a tail of loose drops flies wider
    loose = rng.uniform(size=k) < 0.16
    jw = np.where(loose, 0.26, 0.055)[:, None]
    v = np.stack([vs + 0.34 * waves(a, t0, 80), va + 0.40 * waves(a, t0, 85), 0.10 + 0.36 * waves(a, t0, 90)], 1) + jit * jw
    p = np.stack([X0 + L.lip_s(a) + 0.10, a + rng.normal(0, 0.006, k),
                  L.lip_z(a) + rng.uniform(0.01, 1, k) * (0.04 + 0.11 * np.clip(share(a), 0, 1.2))], 1)
    r = np.clip(rng.lognormal(math.log(0.0038), 0.45, k), 0.0015, 0.013)
    r = np.where(loose, r * 0.85, r)
    life, e, rock, hit = throw(gr, p, v, FOOT, skip=0.06)
    return dict(p=p, v=v, t0=t0, life=life, rad=r), e, rock, hit


def splash(gr, d, e, rock, hit, water, n=420_000, seed=9, up=1.0):
    """What is thrown up where the drops land: more and further off a stone, a low crown off the pool."""
    rng = np.random.default_rng(seed)
    w = hit * np.where(rock, 3.2, 1.0)
    i = rng.choice(len(w), n, p=w / w.sum())
    # bursts: neighbours in place and time go together
    b = perlin(e[i, 0] * 5, e[i, 1] * 5, (d["t0"][i] + d["life"][i]) * 8, 33)
    i = i[b > rng.uniform(-0.55, 0.45, n)]
    n = len(i)
    vin = d["v"][i].copy()
    vin[:, 2] -= G * d["life"][i]
    nn = gr.Nn[gr.ij(e[i, 0], e[i, 1])].copy()
    nn[~rock[i]] = (0, 0, 1)
    sp = np.linalg.norm(vin, axis=1)
    refl = vin - 2 * np.sum(vin * nn, 1)[:, None] * nn
    rnd = rng.normal(size=(n, 3))
    rnd /= np.linalg.norm(rnd, axis=1)[:, None]
    out = 0.30 * refl / sp[:, None] + 0.75 * rnd + 0.55 * nn + np.array([0.18, 0, 0.12])
    out /= np.linalg.norm(out, axis=1)[:, None]
    f = np.where(rock[i], 0.40, 0.27) * rng.lognormal(-0.25, 0.50, n) * up
    v = out * (sp * np.clip(f, 0.03, 0.85))[:, None]
    v[:, 2] = np.where(rock[i], v[:, 2], np.abs(v[:, 2]))
    p = e[i] + nn * 0.02
    r = np.clip(rng.lognormal(math.log(0.0031), 0.50, n), 0.0012, 0.012)
    life, _e, _r, _h = throw(gr, p, v, water - 0.01, tmax=1.1, skip=0.05)
    return dict(p=p, v=v, t0=(d["t0"][i] + d["life"][i]) % LOOP, life=life, rad=r)


def mist(e, hit, n=800, seed=3, lift=1.0, size=1.0):
    """Fine mist: many small puffs that leave the landing places, slow down and thin out."""
    rng = np.random.default_rng(seed)
    i = rng.choice(np.flatnonzero(hit), n)
    p = e[i] + rng.normal(0, 0.10, (n, 3)) + (0, 0, 0.06)
    v = np.stack([rng.normal(0.38, 0.30, n), rng.normal(0, 0.33, n), np.abs(rng.normal(0.32, 0.24, n)) * lift], 1)
    return dict(p=p, v=v, t0=rng.uniform(0, LOOP, n), life=rng.uniform(1.1, 2.9, n),
                rad=np.clip(rng.lognormal(math.log(0.22), 0.45, n), 0.08, 0.55) * size, g=0.0, slow=1.0)


def bubbles(e, hit, level, height, n=230_000, seed=4, flow=0.75, reach=1.0):
    """Foam riding on the pool: bubbles born where the water lands, pushed out, then off with the river, in clots."""
    rng = np.random.default_rng(seed)
    per = 2 * LOOP
    i = rng.choice(np.flatnonzero(hit), n)
    c = e[i, :2] + rng.normal(0, 0.10, (n, 2))
    t0 = rng.uniform(0, per, n)
    clot = perlin(c[:, 0] * 2.2, c[:, 1] * 2.2, t0 * 2.0, 51) + 0.6 * perlin(c[:, 0] * 6, c[:, 1] * 6, t0 * 4.0, 52)
    ok = clot > rng.uniform(-0.5, 0.35, n)
    c, t0 = c[ok], t0[ok]
    n = len(c)
    ang = perlin(c[:, 0] * 1.3, c[:, 1] * 1.3, t0 * 1.5, 53) * 2.6
    sp = 0.30 + 0.22 * perlin(c[:, 0] * 2.0, c[:, 1] * 2.0, t0 * 2.0, 54)
    v = np.stack([flow + sp * np.cos(ang), 0.8 * sp * np.sin(ang), 0 * ang], 1) + rng.normal(0, 0.03, (n, 3)) * (1, 1, 0)
    life = np.clip(rng.exponential(0.55 * reach, n), 0.15, 2.6)
    p = np.stack([c[:, 0], c[:, 1], np.full(n, level + 0.004)], 1)
    return dict(p=p, v=v, t0=t0, life=life, per=per, rad=np.clip(rng.lognormal(math.log(0.0015), 0.40, n), 0.0008, 0.0035),
                g=0.0, slow=0.35)


# ---------------------------------------------------------------------------------------- the skins

def sheet(mat, tmax=0.44):
    """The unbroken water: from the river over the lip and the first part of the fall, on the same thrown paths."""
    a = np.linspace(-2.55, 2.55, 420)
    vs, va = speeds(a)
    q = share(a)
    lz, ls = L.lip_z(a), L.lip_s(a)
    th = 0.04 + 0.12 * np.clip(q, 0, 1.2)
    rows, S = [], []
    up = np.linspace(-1.6, 0, 46)
    for s in up:                                             # drawn down towards the lip
        f = sstep(-1.3, 0.0, s)
        z = (TOP + 0.012) * (1 - f) + (lz + th) * f
        rows.append(np.stack([X0 + s + ls * f + 0.10 * f, a, z], 1))
        S.append(np.stack([a, np.full_like(a, s / 2.2), np.where(s < -0.5, 1.0, np.maximum(q, sstep(-0.05, -0.5, s)))], 1))
    x1 = rows[-1]
    for tau in np.linspace(0, tmax, 110)[1:]:
        rows.append(np.stack([x1[:, 0] + vs * tau, a + va * tau, x1[:, 2] + 0.10 * tau - 0.5 * G * tau ** 2], 1))
        S.append(np.stack([a, np.full_like(a, tau), q * (1 - 0.25 * tau / 0.44) * (sstep(tmax, tmax * 0.4, tau) if tmax < 0.4 else 1)], 1))
    V = np.concatenate(rows)
    S = np.concatenate(S)
    ob = L.obj("FR2 sheet", V, L.P1.grid_faces(len(rows), len(a)), {"fr_s": S}, mat)
    wobble(ob)
    L.timed(ob)
    return ob


def wobble(ob):
    """Ridges running down the sheet (true shape, from the time)."""
    import bpy
    ng = bpy.data.node_groups.new("FR2 wobble", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = L.N(ng)
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    nd = n.node("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR")
    nd.inputs["Name"].default_value = "fr_s"
    a, tau, q = n.xyz(nd.outputs[0])
    t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
    c = n.vec(n.m("MULTIPLY", a, 2.4), n.m("MULTIPLY", n.m("SUBTRACT", tau, t), 5.0), 0.0)
    w = n.m("SUBTRACT", n.noise(c, 1.0, 4, 0.55), 0.5)
    amp = n.m("ADD", 0.09, n.m("MULTIPLY", n.ramp(tau, 0.0, 0.4), 0.22))
    amp = n.m("MULTIPLY", amp, n.ramp(tau, -0.6, -0.1))
    nrm = n.node("GeometryNodeInputNormal").outputs[0]
    sp = n.node("GeometryNodeSetPosition", gi.outputs[0])
    n.put(sp.inputs["Offset"], n.scale(nrm, n.m("MULTIPLY", w, amp)))
    n.put(go.inputs[0], sp.outputs[0])
    ob.modifiers.new("FR2 wobble", "NODES").node_group = ng


def pool(mat, e, hit, level, x0, x1, half, name, amp=0.10, spread=0.42, cut=None):
    """The water at the foot: heights that heave where the fall lands (from the time), ``boil`` = how much lands there."""
    import bpy
    nx, ny = int((x1 - x0) / 0.028), int(2 * half / 0.028)
    xs, ys = np.linspace(x0, x1, nx), np.linspace(-half, half, ny)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    h, _, _ = np.histogram2d(e[hit, 0], e[hit, 1], bins=(nx, ny), range=((x0, x1), (-half, half)))

    def blur(u, m, ax):
        k = max(int(m / 0.028), 1)
        g = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / k) ** 2)
        g /= g.sum()
        return np.apply_along_axis(lambda c: np.convolve(c, g, "same"), ax, u)
    b = blur(blur(h, 0.13, 0), 0.13, 1)
    far = blur(blur(h, spread, 0), spread, 1)
    trail = far.copy()                                                # the river carries it on
    for i in range(1, nx):
        trail[i] = np.maximum(trail[i], trail[i - 1] * (1 - 0.028 / 1.5))
    b, trail = b / np.quantile(b[b > b.max() * 0.05], 0.8), trail / trail.max()
    boil = np.clip(0.75 * np.clip(b, 0, 1.2) + 0.80 * np.sqrt(trail), 0, 1.15)
    edge = sstep(x1, x1 - 1.6, X)
    V = np.stack([X.ravel(), Y.ravel(), np.full(X.size, level + 0.012)], 1)
    ob = L.obj(name, V, L.P1.grid_faces(nx, ny)[:, ::-1], {"boil": boil.ravel(), "edge": edge.ravel(),
                                                        "amp": (np.clip(boil, 0.05, 1) * edge).ravel()}, mat)
    if ob.data.polygons[0].normal.z < 0:
        ob.data.flip_normals()
    ng = bpy.data.node_groups.get("FR2 heave")
    if ng is None:
        ng = bpy.data.node_groups.new("FR2 heave", "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        n = L.N(ng)
        gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
        nd = n.node("GeometryNodeInputNamedAttribute", data_type="FLOAT")
        nd.inputs["Name"].default_value = "amp"
        t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
        x, y, z = n.xyz(n.node("GeometryNodeInputPosition").outputs[0])
        c = n.vec(n.m("SUBTRACT", x, n.m("MULTIPLY", t, 0.55)), y, n.m("MULTIPLY", t, 0.9))
        w = n.m("ADD", n.m("MULTIPLY", n.m("SUBTRACT", n.noise(c, 1.9, 3, 0.5), 0.45), 1.0),
                n.m("MULTIPLY", n.m("SUBTRACT", n.noise(c, 7.0, 4, 0.6), 0.5), 0.35))
        sp = n.node("GeometryNodeSetPosition", gi.outputs[0])
        n.put(sp.inputs["Offset"], n.vec(0.0, 0.0, n.m("MULTIPLY", n.m("MULTIPLY", w, nd.outputs[0]), 0.42)))
        n.put(go.inputs[0], sp.outputs[0])
    ob.modifiers.new("FR2 heave", "NODES").node_group = ng
    L.timed(ob)
    return ob


# ---------------------------------------------------------------------------------------- the weir

def crest_water(s, z, a, mat):
    k = np.flatnonzero((s > -3.5) & (s < 0.45))
    a = np.linspace(-3.4, 3.4, 240)                       # as wide as the river before the walls
    V = np.stack([np.repeat(L.WX + s[k], len(a)), np.tile(a, len(k)) * np.repeat(np.where(s[k] < -0.3, 1, 2.5 / 3.4), len(a)), np.repeat(z[k] + 0.016 * sstep(-1.6, -2.3, s[k]) - 0.07 * sstep(-1.4, -0.4, s[k]), len(a))], 1)
    ob = L.obj("FR2 weir crest water", V, L.P1.grid_faces(len(k), len(a))[:, ::-1],
               {"boil": np.zeros(len(V)), "edge": np.repeat(sstep(-3.4, -2.0, s[k]), len(a))}, mat)
    if ob.data.polygons[0].normal.z < 0:
        ob.data.flip_normals()
    L.timed(ob)


def weir_skin(wn, sheet_mat, pool_mat):
    """The unbroken water over the crest and down the slope; returns the way along it and the time there."""
    run, crest, toe, down = wn["run"], wn["crest"], wn["toe"], wn["down"]
    slope = (crest - toe) / run
    s_end = (crest - down) / slope
    # the skin over the crest and down the slope
    a = np.linspace(-2.5, 2.5, 330)
    prof_s = np.concatenate([np.linspace(-3.6, 0, 80), np.linspace(0, s_end + 0.15, 80)[1:]])
    H = wn["H"]
    z = np.where(prof_s <= 0, crest + H * (1 - 0.36 * sstep(-2.6, 0.1, prof_s)), crest - slope * prof_s + 0.64 * H * np.exp(-prof_s / 0.35) + 0.045 + 0.05 * sstep(0.1, 0.6, prof_s))
    v = np.where(prof_s <= 0, 1.3, np.sqrt(1.5 ** 2 + 2 * G * 0.75 * np.maximum(prof_s, 0) * slope))
    tau = np.concatenate([[0], np.cumsum(np.diff(prof_s) / (0.5 * (v[1:] + v[:-1])))])
    tau -= np.interp(0, prof_s, tau)
    Sg, A = np.meshgrid(prof_s, a, indexing="ij")
    V = np.stack([L.WX + Sg.ravel(), A.ravel(), np.repeat(z, len(a))], 1)
    S = np.stack([A.ravel(), np.repeat(tau * 0.95, len(a)), 1.6 * sstep(-3.4, -1.0, Sg.ravel())], 1)
    ob = L.obj("FR2 weir skin", V, L.P1.grid_faces(len(prof_s), len(a)), {"fr_s": S}, sheet_mat)
    wobble(ob)
    L.timed(ob)
    # the river's own dark water under it: the river's surface stops before the crest
    crest_water(prof_s, z, a, pool_mat)
    return prof_s, tau


def weir(gr, wn, drops, mist_mat, sheet_mat, pool_mat, bub, scale=1.0):
    WX, run, crest, toe, down = L.WX, wn["run"], wn["crest"], wn["toe"], wn["down"]
    slope = (crest - toe) / run
    s_end = (crest - down) / slope                                       # where the slope meets the water below
    rng = np.random.default_rng(21)
    prof_s, tau = weir_skin(wn, sheet_mat, pool_mat)
    # broken water: short hops along the slope, more and higher the further down
    n = int(900_000 * scale)
    m = n * 3
    s = s_end * np.sqrt(rng.uniform(0.02, 1, m))
    aa, t0 = rng.uniform(-2.48, 2.48, m), rng.uniform(0, LOOP, m)
    sp = np.sqrt(1.5 ** 2 + 2 * G * 0.75 * s * slope)
    lag = np.interp(s, prof_s, tau)
    clump = np.exp(1.5 * waves(aa, (t0 - lag) % LOOP, 110)) * sstep(0.10, 0.75, s / s_end)
    ok = rng.uniform(size=m) * 2.6 < clump
    s, aa, t0, sp = s[ok][:n], aa[ok][:n], t0[ok][:n], sp[ok][:n]
    k = len(s)
    c, sn = 1 / math.hypot(1, slope), slope / math.hypot(1, slope)
    hop = np.abs(rng.normal(0, 1, k)) * (0.16 + 0.34 * s / s_end) + 0.35 * np.maximum(waves(aa, (t0 - np.interp(s, prof_s, tau)) % LOOP, 115), 0)
    vv = np.stack([sp * c + hop * sn, 0.22 * waves(aa, t0, 120) + rng.normal(0, 0.10, k), -sp * sn + hop * c], 1)
    pz = crest - slope * s + 0.045 + rng.uniform(0, 0.03, k)
    p = np.stack([WX + s, aa, pz], 1)
    life = np.clip(2 * hop / (G * c), 0.05, 0.35)
    lim = (p[:, 0] + vv[:, 0] * life - WX) > s_end + 0.25
    life = np.where(lim, np.maximum((s_end + 0.25 - s) / vv[:, 0], 0.03), life)
    r = np.clip(rng.lognormal(math.log(0.0042), 0.42, k), 0.0018, 0.013)
    L.points("FR2 weir hops", dict(p=p, v=vv, t0=t0, life=life, rad=r), drops)
    # the roller at the toe: thrown up and back, falling onto the slope and forward again
    n = int(620_000 * scale)
    u = rng.uniform(size=n)
    aa, t0 = rng.uniform(-2.48, 2.48, n), rng.uniform(0, LOOP, n)
    x = s_end + 0.02 + 0.95 * u ** 1.4
    burst = perlin(aa * 2.3, x * 2.3, t0 * 5, 130, 15) + 0.6 * perlin(aa * 6, x * 6, t0 * 11, 131, 33)
    ok = burst > rng.uniform(-0.6, 0.5, n)
    aa, t0, x, burst = aa[ok], t0[ok], x[ok], burst[ok]
    n = len(aa)
    k = np.exp(-(x - s_end) / 0.55)
    vz = np.abs(rng.normal(0, 1, n)) * (0.35 + 0.75 * k) * (0.7 + 0.6 * np.clip(burst, 0, 1))
    vv = np.stack([rng.normal(0.05, 0.45, n) - 0.35 * k, rng.normal(0, 0.32, n), vz], 1)
    p = np.stack([WX + x, aa, np.full(n, down + 0.02) + 0.10 * k * rng.uniform(0, 1, n)], 1)
    life = np.clip(2 * vz / G + 0.03, 0.04, 0.6)
    r = np.clip(rng.lognormal(math.log(0.0036), 0.48, n), 0.0013, 0.012)
    L.points("FR2 weir roller", dict(p=p, v=vv, t0=t0, life=life, rad=r), drops)
    # foam on the water behind it
    m = 400_000
    e = np.stack([WX + s_end + np.abs(rng.normal(0, 0.55, m)), rng.uniform(-2.5, 2.5, m), np.full(m, down)], 1)
    hit = np.ones(m, bool)
    pool(pool_mat, e, hit, down, WX + s_end - 0.12, WX + 8.5, 3.3, "FR2 weir pool", spread=0.30)
    L.points("FR2 weir foam", bubbles(e, hit, down + 0.02, 0, int(200_000 * scale), 24, 0.8), bub)
    L.points("FR2 weir mist", mist(e[e[:, 0] < WX + s_end + 0.6], np.ones((e[:, 0] < WX + s_end + 0.6).sum(), bool), 260, 25, 0.8, 0.8), mist_mat, card=True)


def build(sc, bvh, wn, scale=1.0, parts=("fall", "weir")):
    lite = os.environ.get("FR2_LEVEL") == "simple"                       # Simple: a third of the drops, a little bigger; less mist
    if lite:
        scale *= 0.33
    big = 1.5 if lite else 1.0
    white = L.mat_drops("FR2 drops")
    spl = L.mat_drops("FR2 splash", 0.92, 0.0 if lite else 0.25)
    bub = L.mat_drops("FR2 bubbles", 0.86)
    ms, sh, pl = L.mat_mist(), L.mat_sheet(0.45 if "weir" in parts else 1.0), L.mat_pool()
    count = {}
    if "fall" in parts:
        gr = Ground(bvh, X0 - 0.8, X0 + 6.0, -3.6, 3.6)
        d, e, rock, hit = fall_drops(gr, int(1_250_000 * scale))
        d["rad"] = d["rad"] * big
        L.points("FR2 fall drops", d, white)
        s = splash(gr, d, e, rock, hit, FOOT, int(620_000 * scale))
        s["rad"] = s["rad"] * big
        L.points("FR2 splash", s, spl)
        L.points("FR2 mist", mist(e, hit, 180 if lite else 800, size=1.3 if lite else 1.0), ms, card=True)
        L.points("FR2 foam", bubbles(e, hit, FOOT + 0.02, 0, int(260_000 * scale)), bub)
        sheet(sh)
        pool(pl, e, hit, FOOT, X0 - 0.3, X0 + 9.0, 4.2, "FR2 pool")
        count.update(drops=len(d["p"]), splash=len(s["p"]), seen_drops=int((d["life"] / LOOP).sum()),
                     seen_splash=int((s["life"] / LOOP).sum()), on_rock=round(float(rock.mean()), 3))
    if "weir" in parts:
        weir(None, wn, white, ms, sh, pl, bub, scale)
    return count
