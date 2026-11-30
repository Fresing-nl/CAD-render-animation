"""Prototype (study 0458, part E): the app's own shapes for lifting gear – made from numbers, no STEP.

Every item is a few swept circles and boxes (a 'tube along a path' + caps), the way ``blender/lifting_rig.py`` draws
its slings and shackles today, but closer to the real gear: a bow / D shackle with its eyes and a safety pin (nut +
cotter) or a screw pin, a grade-8 chain link (pitch 3 d, inside width 1.35 d), a master link and the quad assembly
(master link + 2 intermediate links), a self-locking hook, an eye bolt, a swivel lift point, a beam clamp, a beam
trolley and the hoists (manual chain, lever, electric). Units: m. Each function returns (verts, faces) in the item's
own frame (z = up / towards the load as said), so the build tasks can keep them as plain Python (core) and only the
mesh writing in Blender.
"""

from __future__ import annotations

import math

import numpy as np


def _frame(path):
    """Tangents and normals along a polyline (parallel transport)."""
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [np.cross(T[0], ref)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        n = N[-1] - T[i] * float(N[-1] @ T[i])
        N.append(n / np.linalg.norm(n))
    N = np.array(N)
    B = np.cross(T, N)
    return P, N, B


def tube(path, r, n=10, closed=False, r_end=None):
    """A tube of radius r (or r -> r_end along it) along a path; closed = a ring."""
    P, N, B = _frame(path)
    m = len(P)
    rs = np.linspace(r, r if r_end is None else r_end, m)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = (P[:, None, :] + rs[:, None, None] * (np.cos(a)[None, :, None] * N[:, None, :]
                                              + np.sin(a)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    F = []
    rows = m if closed else m - 1
    for i in range(rows):
        j = (i + 1) % m
        for k in range(n):
            F.append((i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k))
    if not closed:
        V = np.vstack([V, P[0], P[-1]])
        c0, c1 = len(V) - 2, len(V) - 1
        for k in range(n):
            F.append((c0, (k + 1) % n, k))
            F.append((c1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n))
    return V, F


def join(*parts):
    V, F, off = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v, float))
        F += [tuple(i + off for i in face) for face in f]
        off += len(v)
    return np.vstack(V), F


def move(part, M):
    v, f = part
    v = np.asarray(v, float)
    return (v @ M[:3, :3].T + M[:3, 3]), f


def rot(axis, ang, at=(0, 0, 0)):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = np.asarray(at, float)
    return M


def cyl(a, b, r, n=16):
    return tube([a, b], r, n)


def box(c, size):
    c, s = np.asarray(c, float), np.asarray(size, float) / 2
    V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s + c
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return V, F


def stadium(length_in, width_in, d, n_arc=10):
    """A chain link / oblong ring in the x-z plane: inside length along z, inside width along x, bar diameter d.
    The centre line: two half circles of radius (width_in + d) / 2, straights between them."""
    rc = (width_in + d) / 2
    s = max(0.0, length_in + d - 2 * rc)        # straight length of the centre line
    pts = []
    for k in range(n_arc + 1):                   # top arc
        a = math.pi * k / n_arc
        pts.append((rc * math.cos(a), 0, s / 2 + rc * math.sin(a)))
    for k in range(n_arc + 1):                   # bottom arc
        a = math.pi + math.pi * k / n_arc
        pts.append((rc * math.cos(a), 0, -s / 2 + rc * math.sin(a)))
    return tube(pts, d / 2, n=8, closed=True)


def chain_link(d):
    """Grade-8 short-link chain (EN 818-2 proportions): pitch (inside length) 3 d, inside width ~1.35 d."""
    return stadium(3.0 * d, 1.35 * d, d)


def chain_along(a, b, d, twist0=0.0):
    """Links from a to b, one per pitch, every other turned 90°: (list of 4x4 matrices, pitch)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = 3.0 * d
    L = float(np.linalg.norm(b - a))
    z = (b - a) / L
    x = np.cross(z, [0, 0, 1.0]) if abs(z[2]) < 0.99 else np.array([1.0, 0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    Ms = []
    n = max(1, int(L / p))
    for i in range(n):
        ang = twist0 + (math.pi / 2) * (i % 2)
        c = a + z * (p * (i + 0.5) + (L - n * p) / 2)
        xr = x * math.cos(ang) + y * math.sin(ang)
        yr = np.cross(z, xr)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = xr, yr, z, c
        Ms.append(M)
    return Ms, p


def shackle(pin, jaw, inside, bar, style="bow", pin_kind="safety"):
    """A shackle in its own frame: x = pin axis (the pin's middle at 0), z = towards the bow's crown (the leg)."""
    eye_r = bar * 0.95
    xe = jaw / 2 + bar / 2                       # the ears' centre lines
    A = xe * (1.55 if style == "bow" else 1.0)   # the bow's half width at its widest
    z1 = 0.45 * inside if style == "bow" else inside - xe
    path = []
    for k in range(7):                           # ear 1 straight up
        path.append((-xe, 0, z1 * k / 6))
    top = inside + bar / 2 - z1
    for k in range(1, 25):                       # the bow over the top
        a = math.pi - math.pi * k / 24
        w = A if style == "bow" else xe
        x = w * math.cos(a)
        z = z1 + top * math.sin(a)
        if style == "bow" and (k < 5 or k > 19):     # ease from the ear into the bow
            t = (k if k < 5 else 24 - k) / 5
            x = (xe + (A - xe) * t) * math.copysign(1, x)
        path.append((x, 0, z))
    for k in range(6, -1, -1):
        path.append((xe, 0, z1 * k / 6))
    body = tube(path, bar / 2, n=10)
    eyes = [move(tube([(s * xe, eye_r * math.cos(t), eye_r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]],
                      bar * 0.4, n=8, closed=True), np.eye(4)) for s in (-1, 1)]
    ext = xe + bar * 0.9
    pin_m = cyl((-ext, 0, 0), (ext, 0, 0), pin / 2)
    parts = [body, pin_m] + eyes
    if pin_kind == "safety":
        parts.append(cyl((ext, 0, 0), (ext + pin * 0.7, 0, 0), pin * 0.75, n=6))     # the nut
        parts.append(cyl((ext + pin * 0.35, -pin * 0.9, 0), (ext + pin * 0.35, pin * 0.9, 0), pin * 0.1, n=6))
        parts.append(cyl((-ext - pin * 0.35, 0, 0), (-ext, 0, 0), pin * 0.8, n=12))  # the head
    else:
        parts.append(cyl((-ext - pin * 0.5, 0, 0), (-ext, 0, 0), pin * 0.85, n=12))   # the screw pin's collar
        parts.append(tube([(-ext - pin * 0.25, pin * 0.45 * math.sin(t), pin * 1.25 + pin * 0.45 * math.cos(t))
                           for t in np.linspace(0, 2 * math.pi, 13)[:-1]], pin * 0.1, n=6, closed=True))
    return join(*parts)


def master_link(d, length_in, width_in):
    return stadium(length_in, width_in, d, 12)


def quad_assembly(d_master, d_inter, leg_d):
    """Master link + two intermediate links hanging from its bottom; returns (mesh, the two bottom points)."""
    Lm, Wm = 10.0 * leg_d, 5.6 * leg_d
    Li, Wi = 6.0 * leg_d, 3.2 * leg_d
    m = master_link(d_master, Lm, Wm)
    zb = -(Lm + d_master) / 2                    # inside bottom of the master
    parts = [m]
    bottoms = []
    for s in (-1, 1):
        x = s * Wm * 0.28
        c = (x, 0, zb - Li / 2 + d_inter * 0.2)
        parts.append(move(stadium(Li, Wi, d_inter, 10), rot((0, 0, 1), math.pi / 2, c)))
        bottoms.append(np.array([x, 0, zb - Li + d_inter * 0.2]))
    top = np.array([0, 0, (Lm + d_master) / 2])
    return join(*parts), bottoms, top


def hook(size, latch=True):
    """A self-locking-looking hook (simplified): eye on top, a C-shaped bill, z up; the load seat at (0, 0, 0)."""
    r = size
    path = [(0, 0, 2.6 * r)]
    path += [(0, 0, 2.6 * r - 0.9 * r * k / 4) for k in range(1, 5)]
    for k in range(1, 23):
        a = math.pi / 2 + (math.pi * 1.55) * k / 22
        path.append((0.9 * r * math.cos(a) + 0.9 * r * 0, 0, 0.9 * r + 0.9 * r * math.sin(a) - 0.9 * r * 0.1))
    path = [(p[0] - 0.0, p[1], p[2]) for p in path]
    bill = tube(path, 0.32 * r, n=10, r_end=0.16 * r)
    eye = move(stadium(0.6 * r, 0.6 * r, 0.25 * r), rot((0, 0, 1), math.pi / 2, (0, 0, 3.25 * r)))
    parts = [bill, eye]
    if latch:
        parts.append(cyl((-0.1 * r, 0, 1.9 * r), (0.85 * r, 0, 1.25 * r), 0.06 * r, n=6))
    return join(*parts)


def eye_bolt(m):
    """DIN-580-like eye bolt for thread M (m in metres): ring + collar + shank."""
    ring = move(tube([(0, 1.0 * m * math.cos(t), 1.25 * m + 1.0 * m * math.sin(t))
                      for t in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.32 * m, n=10, closed=True), np.eye(4))
    return join(ring, cyl((0, 0, 0), (0, 0, 0.18 * m), 1.0 * m), cyl((0, 0, -1.5 * m), (0, 0, 0), 0.5 * m))


def swivel_point(m):
    """A swivel lift point: a round base on the bolt, a bow that turns about the bolt and folds over."""
    base = cyl((0, 0, 0), (0, 0, 0.6 * m), 1.5 * m, n=20)
    bow = tube([(1.2 * m * math.cos(t), 0, 0.6 * m + 1.4 * m * math.sin(t)) for t in np.linspace(0, math.pi, 17)],
               0.3 * m, n=10)
    return join(base, bow, cyl((0, 0, -1.6 * m), (0, 0, 0), 0.5 * m))


def i_beam(length, h=0.3, b=0.15, tf=0.016, tw=0.01, axis="x"):
    parts = [box((0, 0, h / 2 - tf / 2), (length, b, tf)), box((0, 0, -h / 2 + tf / 2), (length, b, tf)),
             box((0, 0, 0), (length, tw, h - 2 * tf))]
    return join(*parts)


def beam_clamp(flange_b, flange_t):
    """A beam clamp under a flange (centre of the flange's underside at 0): two jaws and a shackle eye below."""
    w = flange_b
    parts = []
    for s in (-1, 1):
        parts.append(box((0, s * (w / 2 + 0.012), 0.008), (0.06, 0.02, flange_t + 0.05)))   # jaw lip over the flange
        parts.append(box((0, s * (w / 2 - 0.01), flange_t / 2 + 0.03), (0.06, 0.05, 0.016)))
        parts.append(box((0, s * w * 0.3, -0.04), (0.07, w * 0.5, 0.025)))
    parts.append(cyl((0, -w / 2 - 0.05, -0.04), (0, w / 2 + 0.05, -0.04), 0.01))               # the spindle
    parts.append(move(stadium(0.05, 0.04, 0.016), rot((0, 0, 1), math.pi / 2, (0, 0, -0.1))))
    return join(*parts), np.array([0, 0, -0.1 - 0.033])


def beam_trolley(flange_b, h_beam):
    parts = []
    for s in (-1, 1):
        parts.append(box((0, s * (flange_b / 2 + 0.03), -0.02), (0.26, 0.012, 0.2)))
        for x in (-0.08, 0.08):
            parts.append(cyl((x, s * (flange_b / 2 + 0.024), 0.035), (x, s * (flange_b / 2 - 0.02), 0.035), 0.035))
    parts.append(cyl((0, -flange_b / 2 - 0.04, -0.09), (0, flange_b / 2 + 0.04, -0.09), 0.016))
    parts.append(move(stadium(0.04, 0.035, 0.014), rot((0, 0, 1), 0, (0, 0, -0.13))))
    return join(*parts), np.array([0, 0, -0.16])


def chain_hoist(spec_headroom, wll, chain_out, falls=1, lift=3.0, kind="chain_hoist"):
    """A hoist hanging from its top hook's seat at (0, 0, 0): top hook, body, load chain (falls) down to the bottom
    hook block, the slack chain end and the hand chain loop (manual) / lever (lever) / motor + pendant (electric).
    Returns (dict of parts -> (verts, faces)), the bottom hook's seat, the load chain's ends."""
    s = 0.10 + 0.05 * math.sqrt(wll)             # size of the body
    out = {}
    top_h = 0.22 * spec_headroom
    out["top_hook"] = join(move(stadium(0.25 * s, 0.25 * s, 0.1 * s), rot((0, 0, 1), math.pi / 2, (0, 0, -0.1 * s))),
                           cyl((0, 0, -0.2 * s), (0, 0, -top_h), 0.12 * s))
    zc = -top_h - s * 0.9
    if kind == "electric_chain_hoist":
        body = join(box((0, 0, zc), (1.1 * s, 1.0 * s, 1.5 * s)),
                    cyl((-0.55 * s, -0.0, zc + 0.1 * s), (-1.6 * s, 0, zc + 0.1 * s), 0.45 * s, n=20),
                    box((0.75 * s, 0, zc + 0.1 * s), (0.4 * s, 0.8 * s, 1.0 * s)))
    else:
        body = join(box((0, 0, zc), (1.0 * s, 0.9 * s, 1.6 * s)),
                    cyl((0, -0.45 * s, zc), (0, -0.75 * s, zc), 0.85 * s, n=24),
                    cyl((0, 0.45 * s, zc), (0, 0.6 * s, zc), 0.7 * s, n=24))
    out["body"] = body
    zb = zc - 0.8 * s                            # where the load chain leaves the body
    hook_z = -spec_headroom - chain_out
    hook_seat = np.array([0, 0, hook_z])
    ends = []
    if falls == 1:
        ends.append((np.array([0.0, 0, zb]), np.array([0.0, 0, hook_z + 0.32 * s])))
    else:
        for i in range(falls):
            x = (i - (falls - 1) / 2) * 0.18 * s
            ends.append((np.array([x, 0, zb]), np.array([x, 0, hook_z + 0.42 * s])))
        out["block"] = join(cyl((0, -0.22 * s, hook_z + 0.42 * s), (0, 0.22 * s, hook_z + 0.42 * s), 0.3 * s, n=20),
                            box((0, 0, hook_z + 0.3 * s), (0.5 * s, 0.35 * s, 0.25 * s)))
    out["bottom_hook"] = move(hook(0.22 * s), rot((0, 0, 1), 0, hook_seat))
    slack = falls * (lift - chain_out)
    xs = 0.35 * s
    ends.append((np.array([xs, 0, zb]), np.array([xs, 0, zb - max(0.05, slack)])))       # the slack end hangs free
    if kind == "chain_hoist":                     # the hand chain loop, lift - 0.5 m below the body
        loop = max(0.6, lift - 0.5)
        ends.append((np.array([0, -0.75 * s, zc - 0.85 * s]), np.array([0, -0.75 * s, zc - loop])))
        ends.append((np.array([0, -0.75 * s, zc + 0.85 * s]), np.array([0, -0.72 * s, zc - loop])))
    elif kind == "lever_hoist":
        out["lever"] = join(cyl((0, -0.75 * s, zc), (0.0, -0.85 * s, zc - 3.2 * s), 0.12 * s),
                            cyl((0, -0.85 * s, zc - 3.2 * s), (0, -0.85 * s, zc - 3.6 * s), 0.18 * s))
    else:
        out["pendant"] = join(cyl((0.75 * s, 0, zc - 0.4 * s), (0.75 * s, 0, zc - 1.2), 0.008),
                              box((0.75 * s, 0, zc - 1.3), (0.06, 0.05, 0.22)))
    return out, hook_seat, ends
