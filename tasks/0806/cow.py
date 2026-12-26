"""Study 0806: a dairy cow made by ourselves (withers 1.45 m). The rest shape = ellipsoids along the bones melted into
one skin by Blender's voxel remesh (``build``), carried by the bones with plain skinning (``pose``). The walk: each foot
stands still on the ground for 65 % of the stride (stance measured 64 – 67 %), four feet a quarter stride apart in the order
left hind, left fore, right hind, right fore; stride 1.6 m. x forward, y left, z up, metres, origin on the ground."""

import math

import numpy as np

STRIDE, STANCE = 1.6, 0.65
ORDER = {"HL": 0.0, "FL": 0.25, "HR": 0.5, "FR": 0.75}
# bones: name -> (parent, head, tail)
B = {"body": (None, (-0.62, 0, 1.12), (0.55, 0, 1.10)),
     "neck": ("body", (0.60, 0, 1.18), (1.05, 0, 1.36)),
     "head": ("neck", (1.05, 0, 1.38), (1.50, 0, 1.10)),
     "tail": ("body", (-0.83, 0, 1.33), (-0.92, 0, 0.62))}
for s, y in (("L", 1), ("R", -1)):
    B["F1" + s] = ("body", (0.42, 0.17 * y, 0.95), (0.40, 0.17 * y, 0.70))
    B["F2" + s] = ("F1" + s, (0.40, 0.17 * y, 0.70), (0.40, 0.16 * y, 0.40))
    B["F3" + s] = ("F2" + s, (0.40, 0.16 * y, 0.40), (0.40, 0.16 * y, 0.09))
    B["H1" + s] = ("body", (-0.55, 0.17 * y, 1.02), (-0.46, 0.19 * y, 0.74))
    B["H2" + s] = ("H1" + s, (-0.46, 0.19 * y, 0.74), (-0.72, 0.17 * y, 0.50))
    B["H3" + s] = ("H2" + s, (-0.72, 0.17 * y, 0.50), (-0.66, 0.16 * y, 0.09))
NAMES = list(B)
# lumps: bone, share, dx, dy, dz, rx, ry, rz (added to the point on the bone; y mirrored for legs by the bone itself)
L = [("body", 0.00, -.02, 0, .03, .27, .245, .27), ("body", 0.18, 0, 0, -.02, .34, .31, .35), ("body", 0.30, 0, 0, -.05, .40, .335, .38), ("body", 0.42, 0, 0, -.07, .42, .35, .395), ("body", 0.55, 0, 0, -.07, .42, .34, .395),
     ("body", 0.68, 0, 0, -.06, .38, .32, .40), ("body", 0.92, 0, 0, -.03, .30, .255, .37), ("body", 1.0, .10, 0, -.06, .20, .19, .30),
     ("body", -0.06, 0, .16, .13, .14, .08, .09), ("body", -0.06, 0, -.16, .13, .14, .08, .09), ("body", 0.5, 0, 0, .24, .62, .07, .07),
     ("body", -.16, 0, .09, .05, .10, .09, .16), ("body", -.16, 0, -.09, .05, .10, .09, .16),
     ("body", 0.10, .02, 0, -.40, .20, .17, .13),
     ("neck", 0.0, 0, 0, -.08, .24, .16, .30), ("neck", 0.3, 0, 0, -.06, .22, .13, .235), ("neck", 0.65, 0, 0, -.03, .19, .108, .18),
     ("neck", 0.95, 0, 0, 0, .14, .10, .145), ("neck", .15, .10, 0, -.28, .16, .05, .13),
     ("head", 0.05, 0, 0, -.01, .13, .112, .125), ("head", 0.30, 0, 0, -.005, .13, .098, .118), ("head", 0.60, 0, 0, -.004, .12, .078, .095),
     ("head", 0.80, 0, 0, 0, .10, .072, .080), ("head", 0.93, 0, 0, 0, .074, .078, .072), ("head", .0, -.03, 0, .06, .06, .06, .05)]
for s in ("L", "R"):
    L += [("F1" + s, 0.0, 0, 0, 0, .15, .085, .22), ("F1" + s, 0.7, 0, 0, 0, .092, .066, .16), ("F2" + s, 0.25, 0, 0, 0, .066, .055, .15),
          ("F2" + s, 0.7, 0, 0, 0, .048, .044, .13), ("F3" + s, 0.0, .01, 0, 0, .058, .052, .062), ("F3" + s, 0.4, 0, 0, 0, .037, .034, .13),
          ("F3" + s, 0.85, 0, 0, 0, .046, .044, .05), ("F3" + s, 1.0, .025, 0, -.035, .066, .054, .06),
          ("H1" + s, 0.1, -.05, 0, 0, .21, .10, .27), ("H1" + s, 0.75, .0, 0, 0, .15, .085, .18), ("H2" + s, 0.25, 0, 0, 0, .125, .062, .13),
          ("H2" + s, 0.6, 0, 0, 0, .085, .047, .10), ("H2" + s, 1.0, -.015, 0, .01, .062, .046, .072), ("H3" + s, 0.3, 0, 0, 0, .046, .038, .12),
          ("H3" + s, 0.6, 0, 0, 0, .040, .035, .11), ("H3" + s, 0.87, 0, 0, 0, .048, .044, .05), ("H3" + s, 1.0, .025, 0, -.035, .066, .054, .06)]


def lumps():
    out = []
    for b, k, dx, dy, dz, rx, ry, rz in L:
        a, c = np.array(B[b][1]), np.array(B[b][2])
        out.append((a * (1 - k) + c * k + (dx, dy, dz), (rx, ry, rz), b))
    return out


def build(bpy, voxel=0.022, smooth=12):
    """The rest skin: points, quads, bone shares (points x bones), rest colours by region (hoof, muzzle, udder, coat)."""
    import bmesh
    bm = bmesh.new()
    from mathutils import Matrix
    for p, r, b in lumps():
        bone = np.array(B[b][2]) - np.array(B[b][1])
        M = Matrix.Translation(p)
        if b[:2] in ("H1", "H2", "H3", "F1", "F2", "F3"):       # lumps of a leg lie along their bone
            M = M @ Matrix.Rotation(math.atan2(-bone[0], -bone[2]) , 4, "Y")
        if b in ("neck", "head"):
            M = M @ Matrix.Rotation(-math.atan2(bone[2], bone[0]), 4, "Y")
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0, matrix=M @ Matrix.Diagonal((*r, 1)))
    me = bpy.data.meshes.new("cow lumps")
    bm.to_mesh(me)
    ob = bpy.data.objects.new("cow lumps", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, smooth
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    P = np.empty(len(ev.vertices) * 3)
    ev.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    F = [tuple(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(ob)
    D = np.full((len(P), len(NAMES)), 1e3)
    for p, r, b in lumps():
        d = np.linalg.norm((P - p) / np.array(r), axis=1)
        j = NAMES.index(b)
        D[:, j] = np.minimum(D[:, j], d)
    for j, n in enumerate(NAMES):                    # a leg takes only its own side
        if n[-1] in "LR" and n not in ("body",):
            y = 1 if n[-1] == "L" else -1
            D[P[:, 1] * y < -0.01, j] = 1e3
    W = 1.0 / np.maximum(D, 0.15) ** 7
    W /= W.sum(1)[:, None]
    # smooth the shares over the skin (joints bend softly)
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))])
    deg = np.bincount(e.ravel(), minlength=len(P)).astype(float)
    for _ in range(12):
        N = np.zeros_like(W)
        np.add.at(N, e[:, 0], W[e[:, 1]])
        np.add.at(N, e[:, 1], W[e[:, 0]])
        W = 0.4 * W + 0.6 * N / deg[:, None]
    W /= W.sum(1)[:, None]
    # region: 0 coat, 1 hoof, 2 muzzle, 3 udder, 4 white (lower legs, blaze)
    R = np.zeros(len(P))
    R[P[:, 2] < 0.075] = 1
    R[(P[:, 2] >= 0.075) & (P[:, 2] < 0.42)] = 4
    R[(P[:, 0] > 1.455) & (P[:, 2] > 0.9)] = 2
    R[(P[:, 0] > 1.10) & (P[:, 0] <= 1.455) & (np.abs(P[:, 1]) < 0.035) & (P[:, 2] > 1.15)] = 4
    R[(np.abs(P[:, 0] + 0.48) < 0.22) & (np.abs(P[:, 1]) < 0.12) & (P[:, 2] < 0.76) & (P[:, 2] > 0.5)] = 3
    x, y, z = P.T                                     # keep the calves out of the udder's pink
    R[(R == 3) & (np.abs(y) > 0.11)] = 0
    return P, F, W, R


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _pitch(v):
    return math.atan2(-v[2], v[0])                    # the _ry angle of a direction in the x-z plane


def _leg(hip, a, b, target, knee):
    """Two bones a, b from ``hip`` to ``target`` (x-z plane); ``knee`` = +1 bends forward, -1 back."""
    d = np.array([target[0] - hip[0], 0, target[2] - hip[2]])
    n = min(np.linalg.norm(d), (a + b) * 0.9995)
    base = math.atan2(d[2], d[0])
    A = math.acos(np.clip((a * a + n * n - b * b) / (2 * a * n), -1, 1))
    ang = base + knee * A
    return hip + np.array([math.cos(ang) * a, 0, math.sin(ang) * a])


def foot(ph, stride=STRIDE):
    """Where the hoof is, from its rest place: (forward, up, how far it is folded) at ``ph`` of its own stride."""
    S = STANCE
    if ph < S:
        return stride * S * (0.5 - ph / S), 0.0, 0.0
    q = (ph - S) / (1 - S)
    e = q * q * (3 - 2 * q)
    return stride * S * (-0.5 + e), 0.11 * math.sin(math.pi * q) ** 1.2, math.sin(math.pi * q)


def pose(rest, phase=None, graze=0.0, sway=0.0, swish=0.0, nod=0.0, shift=None):
    """The skin of one pose. ``phase`` = walking (None = standing), ``graze`` 0 … 1 = the head down at the grass,
    ``sway`` = the head to the side (deg), ``swish`` = the tail to the side (deg)."""
    P, F, W, R = rest
    T = {}
    I = np.eye(3)
    ph = 0.0 if phase is None else phase
    walk = phase is not None
    bob = 0.012 * math.cos(4 * math.pi * ph) if walk else 0.0
    roll = 0.0
    T["body"] = (I, np.array([0.0, 0.010 * math.sin(2 * math.pi * ph) if walk else 0.0, bob - 0.015 * walk - 0.03 * graze]))
    h = {n: np.array(B[n][1], float) for n in NAMES}
    t = {n: np.array(B[n][2], float) for n in NAMES}

    def child(n, head_new, tail_new, yaw=0.0):
        """The turn that brings bone n's rest direction to the new one."""
        a = _pitch(tail_new - head_new) - _pitch(t[n] - h[n])
        Rr = _rz(yaw) @ _ry(a)
        T[n] = (Rr, head_new - Rr @ h[n])

    bt = T["body"][1]
    # neck and head
    nl, hl = np.linalg.norm(t["neck"] - h["neck"]), np.linalg.norm(t["head"] - h["head"])
    up = math.degrees(math.atan2(0.18, 0.45)) - 14 * walk + (3.5 * math.cos(4 * math.pi * ph + 0.6) if walk else 0) + nod
    na = math.radians(up * (1 - graze) + (-57 + 0.4 * nod) * graze)
    ha = math.radians((-32 + 0.4 * nod) * (1 - graze) + (-73 + nod) * graze)
    yaw = math.radians(sway)
    H0 = h["neck"] + bt
    d1 = _rz(yaw * 0.55) @ np.array([math.cos(na), 0, math.sin(na)])
    N1 = H0 + d1 * nl * (1 + 0.42 * graze)
    a1 = -na - _pitch(t["neck"] - h["neck"])
    Rn = _rz(yaw * 0.55) @ _ry(a1)
    stretch = 1 + 0.42 * graze
    ax = (t["neck"] - h["neck"]) / nl
    Sn = np.eye(3) + (stretch - 1) * np.outer(ax, ax)
    T["neck"] = (Rn @ Sn, H0 - Rn @ Sn @ h["neck"])
    Rh = _rz(yaw) @ _ry(-ha - _pitch(t["head"] - h["head"]))
    T["head"] = (Rh, N1 + np.array([0, 0, 0.02]) - Rh @ h["head"])
    # legs
    hoofs = {}
    for s in ("L", "R"):
        for g, knee in (("F", 1), ("H", -1)):
            fx, fz, fold = foot((ph - ORDER[g + s]) % 1.0) if walk else (0.0 if shift is None else shift.get(g + s, 0.0), 0.0, 0.0)
            n1, n2, n3 = g + "1" + s, g + "2" + s, g + "3" + s
            hip = h[n1] + bt
            foot_p = t[n3] + (fx, 0, fz)
            hoofs[g + s] = (np.array([fx, 0, fz]), fold)
            l1, l2, l3 = (np.linalg.norm((t[n] - h[n])[[0, 2]]) for n in (n1, n2, n3))
            if g == "F":                              # the cannon leans with the swing; elbow and knee follow
                lean = fx * 0.55 - 0.55 * fold * 0.30
                k = foot_p + np.array([-lean, 0, math.sqrt(max(l3 ** 2 - lean ** 2, 1e-6))])
                el = _leg(hip, l1, l2, k, -1)
            else:
                r = h[n3] - t[n3]
                lean = fx * 0.50 - 0.10 * fold
                k = foot_p + _ry(math.asin(np.clip(-lean / l3, -.9, .9))) @ r
                el = _leg(hip, l1, l2, k, 1)
            hip[1], el[1], k[1] = h[n1][1] + bt[1], h[n2][1] + bt[1] * .7, h[n3][1] + bt[1] * .3
            child(n1, hip, el)
            child(n2, el, k)
            child(n3, k, foot_p)
    T["tail"] = T["body"]
    out = np.zeros_like(P)
    for j, n in enumerate(NAMES):
        Rr, tr = T[n]
        out += W[:, j:j + 1] * (P @ Rr.T + tr)
    # the hoof stands flat and still while it carries; in the air its toe hangs
    k = np.clip((0.20 - P[:, 2]) / 0.11, 0, 1)
    k = k * k * (3 - 2 * k)
    for n, (off, fold) in hoofs.items():
        mine = (k > 0) & (np.sign(P[:, 1]) == (1 if n[1] == "L" else -1)) & ((P[:, 0] > 0) == (n[0] == "F"))
        c = t[n[0] + "3" + n[1]]
        q = (P[mine] - c) @ _ry(0.55 * fold).T + c + off
        out[mine] = out[mine] * (1 - k[mine])[:, None] + q * k[mine][:, None]
    # hooves do not sink: nothing below the ground
    out[:, 2] = np.maximum(out[:, 2], 0.0)
    pts, faces, reg, rest0 = [out], list(F), [R], [P]
    n = len(out)

    def add(p, f, r):
        nonlocal n
        pts.append(np.asarray(p, float))
        faces.extend(tuple(i + n for i in q) for q in f)
        reg.append(np.full(len(p), float(r)))
        rest0.append(np.asarray(p, float) * 0 + (0.3, 0.3, 3.0))
        n += len(p)

    # ears, eyes on the head; the tail hangs from the rump
    Rh, th = T["head"]
    for s in (1, -1):
        c = np.array([1.06, s * 0.10, 1.42])
        rr = np.array([[0, 0, 0.035], [0.02, s * 0.07, 0.045], [0, s * 0.175, -0.01], [0, s * 0.10, -0.045], [0, 0, -0.03], [-.03, s * .08, 0]]) + c
        add(rr @ Rh.T + th, [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5), (0, 4, 3, 2, 1)], 5)
        e = np.array([1.19, s * 0.093, 1.335])
        q = np.array([[.022, 0, 0], [0, s * .012, 0], [-.022, 0, 0], [0, 0, .016], [0, 0, -.016]]) + e
        add(q @ Rh.T + th, [(0, 1, 3), (1, 2, 3), (2, 1, 4), (1, 0, 4)], 1)
    ring = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    base = np.array([-0.845, 0, 1.36]) + bt
    TT, rad = [], [0.034, 0.026, 0.021, 0.017, 0.016, 0.034, 0.040, 0.012]
    a = math.radians(swish)
    for k, r in enumerate(rad):
        s = k / 7.0
        q = base + np.array([-0.07 * math.sin(min(1, 3 * s) * math.pi / 2), math.sin(a * s ** 0.7) * 0.86 * s, -math.cos(a * s) * 0.86 * s])
        TT.append(q + np.stack([r * np.cos(ring), r * np.sin(ring), 0 * ring], 1))
    f = [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(7) for j in range(6)]
    add(np.concatenate(TT), f, 4)
    return np.concatenate(pts), faces, np.concatenate(reg), np.concatenate(rest0)
