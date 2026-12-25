"""People on board (task 0892b): one coverall in one piece with its folds, tape that goes all the way round, a life jacket, boots, gloves and a helmet.

The skeleton, the head, the hands, the boots and the helmet are ``props_detail``'s; the clothes are a distance field round its bones, drawn as one skin,
so nothing is stacked on anything. No Blender."""
from __future__ import annotations

import functools
import math

import numpy as np

from .. import props_detail as D

# (how far along the bone, half width, half depth, sideways, forward) of the cloth
_THIGH = ((-.10, .094, .100, -.012, 0), (.05, .100, .106, -.006, 0), (.45, .086, .092, 0, 0), (.85, .074, .078, 0, 0), (1.05, .069, .073, 0, 0))
_SHIN = ((-.05, .069, .073, 0, 0), (.30, .073, .080, 0, .006), (.70, .070, .076, 0, .004), (.93, .073, .080, 0, .002), (1.0, .066, .074, 0, 0))
_ARM = ((-.04, .064, .068, -.010, 0), (.10, .068, .073, 0, 0), (.45, .060, .064, 0, 0), (.80, .055, .059, 0, 0), (1.03, .053, .056, 0, 0))
_FOREARM = ((-.03, .053, .056, 0, 0), (.30, .054, .055, 0, 0), (.70, .046, .046, 0, 0), (.93, .044, .043, 0, 0), (1.03, .042, .041, 0, 0))


def _smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def _bone(P, bone, rows, sd=1.0):
    """The distance to a bone's cloth: an ellipse whose size goes along with ``rows``."""
    h, R, t = bone
    n = np.linalg.norm(t - h)
    q = (P - h) @ R                                                        # in the bone's own frame: ±z along it
    s = np.sign((R.T @ (t - h))[2])
    u = q[:, 2] * s / n
    r = np.asarray(rows, float)
    c = np.clip(u, r[0, 0], r[-1, 0])
    rx, ry, dx, dy = (np.interp(c, r[:, 0], r[:, k]) for k in range(1, 5))
    x, y, z = q[:, 0] - dx * sd, q[:, 1] + dy, (u - c) * n
    e = np.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / np.minimum(rx, ry)) ** 2)
    return (e - 1) * np.minimum(rx, ry), u, np.arctan2(y, x)


def _torso(P, sk, grow=0.0):
    """The trunk through all its rings, as one bent tube."""
    C, A, B, F, S = [], [], [], [], []
    for bn, t, rx, ry, dx, dy in D._TORSO:
        h, R, tail = sk[bn]
        C.append(h + (tail - h) * t + R @ np.array((dx, dy, 0.0)))
        wide = .020 if bn != "chest" or t < .9 else .012
        A.append(rx + wide), B.append(ry + wide + (.010 if bn in ("pelvis", "spine") else 0))
        F.append(R[:, 1]), S.append(R[:, 0])
    C, A, B, F, S = (np.asarray(v, float) for v in (C, A, B, F, S))
    best = np.full(len(P), 9.0)
    for i in range(len(C) - 1):
        d = C[i + 1] - C[i]
        t = np.clip((P - C[i]) @ d / (d @ d), 0, 1)
        q = P - C[i] - t[:, None] * d
        rx, ry = A[i] + (A[i + 1] - A[i]) * t, B[i] + (B[i + 1] - B[i]) * t
        side, fore = q @ S[i], q @ F[i]
        up = q - side[:, None] * S[i] - fore[:, None] * F[i]
        e = np.sqrt((side / rx) ** 2 + (fore / ry) ** 2 + (up ** 2).sum(1) / np.minimum(rx, ry) ** 2)
        best = np.minimum(best, (e - 1) * np.minimum(rx, ry))
    return best - grow


def _folds(P, sk, seed):
    """Creases: across the elbows and the knees, round the ankles and the cuffs, slanting over the belly; metres."""
    r = np.random.default_rng(seed)
    out = np.zeros(len(P))
    for name, at, reach, deep, step in (("l_arm", 1, .115, .0060, .034), ("r_arm", 1, .115, .0060, .034), ("l_thigh", 1, .14, .0070, .040), ("r_thigh", 1, .14, .0070, .040), ("l_shin", .93, .12, .0075, .036), ("r_shin", .93, .12, .0075, .036),
                                        ("l_thigh", .02, .16, .0060, .050), ("r_thigh", .02, .16, .0060, .050), ("l_forearm", .90, .08, .0045, .028), ("r_forearm", .90, .08, .0045, .028), ("l_arm", .10, .12, .0050, .046), ("r_arm", .10, .12, .0050, .046)):
        h, R, t = sk[name]
        q = P - (h + (t - h) * at)
        ax = (t - h) / np.linalg.norm(t - h)
        w = np.exp(-((q ** 2).sum(1)) / (reach * .62) ** 2)
        tilt = r.normal(0, .55, 3)
        along = q @ (ax + tilt * .55)
        out += deep * w * np.sin(along / step * 6.283 + r.uniform(0, 6.28) + 1.3 * np.sin(q @ r.normal(0, 14, 3)))
    h, R, t = sk["spine"]
    q = P - h
    w = np.exp(-((q @ R[:, 2] - .02) / .15) ** 2)
    out += .0065 * w * np.sin((q @ (R[:, 2] + r.normal(0, .35, 3))) / .062 * 6.283 + 1.6 * np.sin(q @ r.normal(0, 10, 3)))
    out += .0022 * np.sin(P @ r.normal(0, 26, 3)) * np.sin(P @ r.normal(0, 30, 3) + 1)
    return out


def _clothes(P, sk, seed=0, arms=True, folds=True):
    d = _torso(P, sk)
    for sd, s in ((1.0, "l"), (-1.0, "r")):
        leg = _smin(_bone(P, sk[f"{s}_thigh"], _THIGH, sd)[0], _bone(P, sk[f"{s}_shin"], _SHIN, sd)[0], .035)
        d = _smin(d, leg, .045)
    if arms:
        for sd, s in ((1.0, "l"), (-1.0, "r")):
            arm = _smin(_bone(P, sk[f"{s}_arm"], _ARM, sd)[0], _bone(P, sk[f"{s}_forearm"], _FOREARM, sd)[0], .025)
            h, R, t = sk["chest"]
            near = np.clip(((P - h) @ R[:, 2] / np.linalg.norm(t - h) - .35) / .4, 0, 1)             # the sleeve grows out of the shoulder, not out of the ribs
            d = _smin(d, arm, .004 + .045 * near)
    return d - (_folds(P, sk, seed) if folds else 0)


def _jacket(P, sk):
    """A folded life jacket: a horseshoe that lies on the cloth, down the chest, over both shoulders and round behind the neck."""
    h, R, _t = sk["chest"]
    d = np.full(len(P), 9.0)
    half = [(.078, -.16, -.085), (.082, -.16, .03), (.092, -.13, .13), (.100, -.06, .20), (.092, .03, .225), (.060, .10, .205), (0, .12, .195)]
    for s in (1.0, -1.0):
        L = h + np.array([(x * s, y, z) for x, y, z in half]) @ R.T
        for _ in range(4):                                                   # (the line lies on the trunk)
            v = _torso(L, sk) - .020
            G = np.stack([_torso(L + e, sk) - _torso(L - e, sk) for e in np.eye(3) * .002], 1) / .004
            L = L - (v / np.maximum((G ** 2).sum(1), .3))[:, None] * G
        for p, q in zip(L[:-1], L[1:]):
            c = q - p
            t = np.clip((P - p) @ c / (c @ c), 0, 1)
            d = np.minimum(d, np.linalg.norm(P - p - t[:, None] * c, axis=1))
    return _smooth_max(_torso(P, sk) - .041, d - .056, .014)


def _smooth_max(a, b, k):
    return -_smin(-a, -b, k)


def skin(f, lo, hi, step):
    """The surface f = 0 as (points, triangles, normals): surface nets on a grid, pulled onto the surface."""
    n = np.ceil((np.asarray(hi) - lo) / step).astype(int) + 1
    g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
    F = f(lo + g * step).reshape(n)
    s = F < 0
    c = np.zeros(n - 1, int)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c += s[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k]
    cell = np.argwhere((c > 0) & (c < 8))
    at = -np.ones(n - 1, int)
    at[tuple(cell.T)] = np.arange(len(cell))
    tot, cnt = np.zeros((len(cell), 3)), np.zeros(len(cell))
    corner = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    for a in range(8):
        for ax in range(3):
            if corner[a][ax]:
                continue
            e = np.eye(3, dtype=int)[ax]
            p, q = cell + corner[a], cell + corner[a] + e
            u, v = F[tuple(p.T)], F[tuple(q.T)]
            m = (u < 0) != (v < 0)
            tot[m] += p[m] + (u[m] / (u[m] - v[m]))[:, None] * e
            cnt[m] += 1
    V = lo + tot / cnt[:, None] * step
    T = []
    for ax in range(3):
        b1, b2 = (ax + 1) % 3, (ax + 2) % 3
        sl = [slice(None)] * 3
        sl[ax], sl[b1], sl[b2] = slice(0, n[ax] - 1), slice(1, n[b1] - 1), slice(1, n[b2] - 1)
        up = list(sl)
        up[ax] = slice(1, n[ax])
        A, B = s[tuple(sl)], s[tuple(up)]
        for inside in (True, False):
            p = np.argwhere((A != B) & (A == inside))
            p[:, b1] += 1
            p[:, b2] += 1
            e1, e2 = np.eye(3, dtype=int)[b1], np.eye(3, dtype=int)[b2]
            q = [at[tuple((p + d).T)] for d in (-e1 - e2, -e2, 0 * e1, -e1)]
            q = q if inside else q[::-1]
            T += [np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]
    T = np.concatenate(T)
    grad = lambda X: np.stack([f(X + d) - f(X - d) for d in np.eye(3) * .002], 1) / .004                                   # noqa: E731
    for _ in range(2):
        G = grad(V)
        V = V - (f(V) / np.maximum((G ** 2).sum(1), .2))[:, None] * G * .9
    return V, T, grad(V)


def _less(V, T, f, tol):
    """Fewer triangles where the cloth is flat; the normals stay the cloth's own."""
    import manifold3d as m3
    m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    if m.status() == m3.Error.NoError and tol:
        me = m.simplify(tol).to_mesh64()
        V, T = np.array(me.vert_properties)[:, :3], np.array(me.tri_verts, int)
    G = np.stack([f(V + d) - f(V - d) for d in np.eye(3) * .003], 1)
    return V, T, G / np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]


def _band(f, bone, u, wide, n, out=.004):
    """Tape round a limb or the trunk: every point found on the cloth itself."""
    h, R, t = bone
    d = t - h
    a = np.arange(n) * 2 * math.pi / n
    way = np.cos(a)[:, None] * R[:, 0] + np.sin(a)[:, None] * R[:, 1]
    rows = []
    for v in (-.5, .5):
        c = h + d * u + d / np.linalg.norm(d) * wide * v
        lo, hi = np.zeros(n), np.full(n, .26)
        for r in np.linspace(.02, .26, 25):                              # the first way out
            hi = np.where((hi > .25) & (f(c + way * r) > 0), r, hi)
        lo = hi - .0101
        for _ in range(9):
            m = (lo + hi) / 2
            o = f(c + way * m[:, None]) > 0
            hi, lo = np.where(o, m, hi), np.where(o, lo, m)
        r = hi
        for _ in range(3):                                               # (tape does not follow every crease)
            r = (r * 2 + np.roll(r, 1) + np.roll(r, -1)) / 4
        rows.append(c + way * (np.maximum(r, hi) + out)[:, None])
        rows.append(c + way * (hi - .006)[:, None])
    top, bot, inner_b, inner_t = rows[2], rows[0], rows[1], rows[3]
    V = np.concatenate([inner_b, bot, top, inner_t])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    T = np.concatenate([x for k in (range(3) if n > 12 else (1,)) for x in (np.stack([k * n + i, k * n + j, (k + 1) * n + j], 1), np.stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i], 1))])
    if ((R[:, 0] * np.cross(R[:, 1], d)).sum()) < 0:
        T = T[:, ::-1]
    use, T = np.unique(T, return_inverse=True)
    return V[use], T.reshape(-1, 3), np.concatenate([way] * 4)[use]


CLOTH = ("legs", "top")


@functools.lru_cache(maxsize=32)
def figure(pose, outfit, height, look, helmet, fine, jacket, seed):
    """[(what, points, triangles, normals)] of the clothes + the shapes that stay (head, hands, boots, helmet), standing on z = 0, facing −y."""
    from .boat_kit import SITTING
    pose_ = SITTING if pose == "SITTING" else pose
    office = outfit == "OFFICE"
    shapes, sk, lift = D._raw_person(pose_, "WORKSHOP" if office else outfit, helmet, not office, look, D.DETAILED if fine else D.LIGHT)
    f = lambda P: _clothes(P, sk, seed)                                                                                         # noqa: E731
    pts = np.array([q for k, (h, _r, t) in sk.items() if k[2:] != "foot" for q in (h, t)])
    lo, hi = pts.min(0) - .20, pts.max(0) + .20
    lo[2] = max(lo[2], min(sk["l_foot"][0][2], sk["r_foot"][0][2]) - .06)
    out = []
    V, T, _n = skin(f, lo, hi, .049 if fine else .070)
    out.append(("cloth", *_less(V, T, f, .0045 if fine else .012)))
    if jacket:
        g = lambda P: _jacket(P, sk)                                                                                            # noqa: E731
        h, R, t = sk["chest"]
        V, T, _n = skin(g, h - .30, h + E3(.30, .30, .36), .033 if fine else .052)
        out.append(("jacket", *_less(V, T, g, .003 if fine else .008)))
        trunk = lambda P: _clothes(P, sk, seed, arms=False)                                                                    # noqa: E731
        out.append(("belt", *_band(trunk, sk["spine"], .95, .038, 22 if fine else 12, .009 if fine else .016)))
    n = sk["neck"]
    out.append(("cloth", *_band(lambda P: _bone(P, n, ((-1, .072, .074, 0, -.004), (1.5, .066, .068, 0, -.006)))[0], n, -.05, .055, 20 if fine else 8, .002)))      # the collar
    if not office:
        trunk = lambda P: _clothes(P, sk, seed, arms=False)                                                                    # noqa: E731
        k = 16 if fine else 9
        lift_ = .007 if fine else .018
        out.append(("tape", *_band(trunk, sk["spine"], .12, .050, k + 6, lift_ + .002)))
        for sd, s in ((1.0, "l"), (-1.0, "r")):
            limb = lambda P, s=s, sd=sd: _smin(_bone(P, sk[f"{s}_arm"], _ARM, sd)[0], _bone(P, sk[f"{s}_forearm"], _FOREARM, sd)[0], .025) - _folds(P, sk, seed)           # noqa: E731
            out.append(("tape", *_band(limb, sk[f"{s}_arm"], .62, .050, k, lift_)))
            leg = lambda P, s=s, sd=sd: _smin(_bone(P, sk[f"{s}_thigh"], _THIGH, sd)[0], _bone(P, sk[f"{s}_shin"], _SHIN, sd)[0], .035) - _folds(P, sk, seed)             # noqa: E731
            out += [("tape", *_band(leg, sk[f"{s}_shin"], u, .050, k, lift_)) for u in ((.30, .46) if fine else (.38,))]
    size = float(height) / D.REST_HEIGHT
    move = lambda V: (V + E3(0, 0, lift)) * size                                                                                # noqa: E731
    keep = [D._scaled(sh, size, lift) for sh in shapes if not sh.mat.startswith(("cloth", "trousers", "shirt", "reflective", "belt", "hivis", "denim", "coverall"))]
    return [(w, move(V), T, N) for w, V, T, N in out], keep


def E3(x, y, z):
    return np.array((x, y, z), float)
